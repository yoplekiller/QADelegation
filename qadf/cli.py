"""실험 실행 CLI.

python -m qadf plan    --planner llm --provider gemini --out plans/generated/gemini_v1.json
python -m qadf run     --plan plans/scripted_baseline.yaml --split dev --repeats 3
python -m qadf report  --runs runs/<dev> runs/<holdout> --out reports/<name>
python -m qadf human-sheet --runs ... --ratio 0.1 --strategy combined --out human.csv
python -m qadf compare reports/a/report.json reports/b/report.json
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import shutil
import sys
import time
from pathlib import Path

import yaml

from . import dsl as dsl

from . import ROOT
from .agents import planner as planner_mod
from .dsl import validate_plan

HOLDOUT_LOG = ROOT / "runs" / "holdout_log.jsonl"


def load_cfg(path: str | None) -> dict:
    return yaml.safe_load(Path(path or ROOT / "config" / "qadf.yaml").read_text(encoding="utf-8"))


def load_plan(path: Path) -> dict:
    if path.suffix in (".yaml", ".yml"):
        return planner_mod.load_scripted(path)
    plan = json.loads(path.read_text(encoding="utf-8"))
    tests, problems = validate_plan(plan)
    return plan | {"tests": tests, "rejected": plan.get("rejected", []) + problems}


def make_llm(name: str, model: str | None, ledger: Path | None, cfg: dict):
    from .llm import make_provider

    mock = None
    if name == "mock":
        mock = {"요구사항 문서": (ROOT / "tests" / "fixtures" / "mock_plan.json").read_text(encoding="utf-8"),
                "질문": '{"verdict":"UNSURE","confidence":0.5,"reason":"mock"}'}
    return make_provider(name, model, ledger, cfg["llm"]["prices"].get(name), mock)


def spent_krw() -> tuple[float, int]:
    """지금까지 기록된 실제(LLM, mock 제외) 호출 비용 합계(원, 추정)."""
    # run 폴더의 llm_ledger.jsonl 은 계획 원장을 복사해 둔 것이라 같은 호출이 여러 번 나온다 → 호출 단위로 중복 제거
    # (2026-12-14 이전엔 중복 합산으로 실제 약 251원이 645원으로 잡혔음)
    total, seen = 0.0, set()
    for led in list((ROOT / "plans").rglob("*.ledger.jsonl")) + list((ROOT / "runs").rglob("llm_ledger.jsonl")):
        for line in led.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            c = json.loads(line)
            if c.get("is_mock"):
                continue
            key = (c.get("at"), c.get("purpose"), c.get("model"), c.get("input_tokens"), c.get("output_tokens"))
            if key in seen:
                continue
            seen.add(key)
            total += c.get("cost_krw_est") or 0.0
    return round(total, 1), len(seen)


def _check_budget(cfg, provider):
    """§31 유료 API 비용 상한. 상한을 넘을 것 같으면 호출하지 않는다."""
    if provider in ("mock", "gemma"):  # gemma = 무료 등급 전용(유료 청구 없음)
        return
    b = cfg.get("llm", {}).get("budget", {})
    cap, est = b.get("max_total_krw"), b.get("est_krw_per_plan_call", 0)
    if cap is None:
        return
    spent, n = spent_krw()
    print(f"유료 호출 누적 {n}회 약 {spent}원 / 상한 {cap}원 (이번 호출 예상 약 {est}원)")
    if spent + est > cap:
        sys.exit(f"비용 상한 초과 예상 — 호출 안 함. config llm.budget.max_total_krw 를 사용자가 올려야 진행")


def cmd_plan(a, cfg):
    out = Path(a.out)
    ledger = out.with_suffix(".ledger.jsonl")
    if a.planner != "llm":
        sys.exit("plan 명령은 --planner llm 용 (scripted 는 YAML 파일을 그대로 run 에 넘김)")
    text, sha = planner_mod.prompt_info(a.prompt_version)
    if HOLDOUT_LOG.exists():
        for line in HOLDOUT_LOG.read_text(encoding="utf-8").splitlines():
            h = json.loads(line)
            if h.get("prompt_version") == a.prompt_version and h.get("prompt_sha") not in (None, sha):
                print(f"⚠ holdout 오염 경고: {a.prompt_version} 프롬프트가 holdout 평가({h['at']}) 이후 수정됨. "
                      "새 버전 이름(v2 등)으로 저장하고 holdout 은 다시 평가할 것.")
    _check_budget(cfg, a.provider)
    prov = make_llm(a.provider, a.model, ledger, cfg)
    plan = planner_mod.plan_with_llm(prov, a.prompt_version)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".raw.txt").write_bytes((plan.pop("raw_text", "") or "").encode("utf-8"))
    if plan.get("parse_error"):
        print(f"⚠ 응답 JSON 파싱 실패: {plan['parse_error']} → 원문 {out.with_suffix('.raw.txt')}")
    out.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"계획 저장: {out}  테스트 {len(plan['tests'])}개, 거부 {len(plan['rejected'])}개, "
          f"건너뜀 {len(plan['skipped'])}개, 토큰 in {plan['meta']['input_tokens']} / out {plan['meta']['output_tokens']}"
          + ("  [MOCK]" if plan["meta"]["is_mock"] else ""))


def cmd_run(a, cfg):
    from .runner import run_experiment

    plan_path = Path(a.plan)
    plan = load_plan(plan_path)
    run_id = a.run_id or time.strftime("%Y%m%d-%H%M%S") + f"-{plan['meta'].get('planner')}-{a.split}"
    run_dir = ROOT / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    ledger_src = plan_path.with_suffix(".ledger.jsonl")
    if ledger_src.exists():
        shutil.copy(ledger_src, run_dir / "llm_ledger.jsonl")
    judge = None if a.judge == "none" else make_llm(a.judge, a.model, run_dir / "llm_ledger.jsonl", cfg)
    print(f"run {run_id}: 테스트 {len(plan['tests'])}개, split={a.split}, 반복 {a.repeats}회")
    extra = None
    if a.releases:
        from .releases import load_releases
        extra = load_releases()
    m = run_experiment(plan, a.split, a.repeats, run_dir, judge=judge,
                       variants=a.variants.split(",") if a.variants else None, fault_set=a.fault_set,
                       data_seed=a.data_seed, extra_variants=extra)
    if a.split in ("holdout", "all"):
        HOLDOUT_LOG.parent.mkdir(parents=True, exist_ok=True)
        with HOLDOUT_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"run_id": run_id, "at": m["finished"], "plan_sha256": m["plan_sha256"],
                                "prompt_version": plan["meta"].get("prompt_version"),
                                "prompt_sha": plan["meta"].get("prompt_sha")}, ensure_ascii=False) + "\n")
    print(f"완료 {m['elapsed_s']}초, 무결성 위반 {len(m['violations'])}건 → {run_dir}")


OP_TYPE = {"ROR": "wrong_condition", "CRP": "boundary", "LCR": "wrong_logic", "UOI": "inverted_condition",
           "AOR": "wrong_calculation"}
IMPACT_SEV = {"low": "low", "medium": "medium", "high": "high", "critical": "critical"}


def cmd_mutants(a, cfg):
    """변형 결함 생성/정답 검증. 검증 = 검증용 계획(oracle)으로 clean 과 동작이 다른지 실제로 확인."""
    if a.action == "annotate":
        from collections import Counter as _C

        from . import mutation as _mu
        from .runner import MUTANTS_PATH as _MP
        d = yaml.safe_load(_MP.read_text(encoding="utf-8"))
        before = [(m["id"], m.get("verified"), m.get("split"), m.get("requirement_ids"), m.get("severity")) for m in d["mutants"]]
        d = _mu.annotate(d)
        after = [(m["id"], m.get("verified"), m.get("split"), m.get("requirement_ids"), m.get("severity")) for m in d["mutants"]]
        assert before == after, "정답 라벨이 바뀌면 안 됨"
        _MP.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
        vs = [m for m in d["mutants"] if m.get("verified")]
        conf = [m["id"] for m in vs if m["family_split_conflict"]]
        print(f"메타데이터 추가: 검증 {len(vs)}개, 결함군 {len({m['defect_family_id'] for m in vs})}개, "
              f"dev·holdout 양쪽에 걸친 결함 {len(conf)}개 ({_C(m['split'] for m in vs if m['family_split_conflict'])})")
        return
    from collections import Counter
    from dataclasses import asdict

    from . import mutation
    from .evaluate.metrics import load_req_meta
    from .runner import MUTANTS_PATH, run_experiment

    if a.action == "generate":
        ms = mutation.generate()
        data = {"note": "Ground Truth — AI 에게 노출 금지. verify 전에는 평가에 쓰지 않음",
                "source_sha": mutation.source_sha(), "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "holdout_share": a.holdout_share, "oracle": None,
                "mutants": [asdict(m) | {"split": mutation.split_for(m.id, a.holdout_share), "source": "mutation",
                                         "type": OP_TYPE[m.op], "verified": None, "intermittent": False}
                            for m in ms]}
        MUTANTS_PATH.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
        print(f"변형 {len(ms)}개 생성 {dict(Counter(m.op for m in ms))} → {MUTANTS_PATH} (verify 필요)")
        return
    # verify
    data = yaml.safe_load(MUTANTS_PATH.read_text(encoding="utf-8"))
    if data["source_sha"] != mutation.source_sha():
        sys.exit("sut/app.py 가 바뀜 — generate 부터 다시")
    plan = load_plan(Path(a.plan))
    for extra in (a.extra_plan or []):
        ep = load_plan(Path(extra))
        plan = plan | {"tests": plan["tests"] + ep["tests"]}
    run_dir = ROOT / "runs" / "_mutant_verify"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    ids = [m["id"] for m in data["mutants"]]
    if a.only:
        ids = [i for i in ids if i in a.only.split(",")]
    print(f"정답 검증: 변형 {len(ids)}개 × 검증 계획 {len(plan['tests'])}개 (반복 {a.repeats})")
    run_experiment(plan, "all", a.repeats, run_dir, variants=["clean"] + ids, fault_set="hand",
                   include_unverified_mutants=True)
    meta = load_req_meta()

    def statuses(v):
        out = {}
        for rf in sorted((run_dir / "variants" / v).glob("r*/results.json")):
            for r in json.loads(rf.read_text(encoding="utf-8"))["results"]:
                out.setdefault(r["test_id"], []).append((r["status"], r["requirement_ids"]))
        return out

    clean = statuses("clean")
    clean_ok = {t for t, v in clean.items() if all(s == "PASS" for s, _ in v)}
    n_ok = 0
    for m in data["mutants"]:
        if m["id"] not in ids:
            continue
        st = statuses(m["id"])
        changed_fail = sorted(t for t, v in st.items() if t in clean_ok and any(s == "FAIL" for s, _ in v))
        changed_other = sorted(t for t, v in st.items() if t in clean_ok and t not in changed_fail
                               and any(s != "PASS" for s, _ in v))
        tests = changed_fail or changed_other
        reqs = sorted({q for t in tests for q in st[t][0][1]})
        m["oracle_failing_tests"] = changed_fail
        m["oracle_other_changed_tests"] = changed_other
        m["verified"] = bool(tests)
        if tests:
            n_ok += 1
            m["requirement_ids"] = reqs
            imps = [meta.get(q, {}).get("impact", "medium") for q in reqs]
            worst = max(imps, key=["low", "medium", "high", "critical"].index)
            m["severity"] = IMPACT_SEV[worst]
            m["area"] = meta.get(reqs[0], {}).get("area", "unknown")
            m["expected"] = "clean 과 같은 동작(요구사항대로)"
            m["actual"] = f"{m['context']} 에서 {m['original']!r}→{m['replacement']!r}"
        else:
            m["requirement_ids"] = []
            m["exclude_reason"] = "검증 계획으로 동작 차이 관측 안 됨(동등 변형이거나 검증 계획이 못 보는 곳)"
    data["oracle"] = {"plan": str(a.plan), "extra_plans": a.extra_plan or [], "plan_sha256": dsl.plan_hash({"tests": plan["tests"]}),
                      "repeats": a.repeats, "verified_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                      "note": "검증 계획은 결함을 아는 작성자(Claude)가 쓴 scripted 기준선. 이 계획이 못 보는 결함은 정답에서 빠진다(편향)."}
    MUTANTS_PATH.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
    vs = [m for m in data["mutants"] if m.get("verified")]
    print(f"검증 완료: 채택 {n_ok} / {len(ids)}  · split {dict(Counter(m['split'] for m in vs))} "
          f"· 영역 {dict(Counter(m['area'] for m in vs))}")


def _evaluate_all(a, cfg):
    from .delegation.classifier import classify, summarize
    from .evaluate.metrics import evaluate, load_runs
    from .experiments import sampling

    from .analysis.gaps import analyze
    from .evaluate.systematic import evaluate_systematic
    from .runner import load_faults

    run_dirs = [Path(r) if Path(r).is_absolute() else ROOT / r for r in a.runs]
    for rd in run_dirs:
        m = json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
        llm_plan = (m.get("plan_meta") or {}).get("planner") == "llm"
        if m.get("split") in ("holdout", "all") and llm_plan and not getattr(a, "unseal_holdout", False):
            sys.exit(f"{rd.name}: LLM 계획의 holdout 결과는 봉인됨 — v2 계획·평가 기준을 고정(plans/registry.yaml frozen)한 뒤 "
                     "--unseal-holdout 으로만 연다(개선에 쓰지 않기 위해)")
    ev = evaluate(run_dirs, cfg)
    _, _, tests = load_runs(run_dirs)
    ev["gaps"] = analyze({"tests": list(tests.values())})
    fmap = {f["id"]: f for f in load_faults()}
    ev["systematic"] = evaluate_systematic(ev, fmap, ev["gaps"], cfg["evaluation"]["ci_z"])
    from .evaluate.units import evaluate_units
    ev["units"] = evaluate_units(ev["_rows"], fmap, set(ev.get("clean_failing_tests", [])))
    classes = classify(ev, tests, cfg, ev["systematic"])
    cs = summarize(classes)
    exp = sampling.run(ev, tests, classes, cfg)
    return ev, tests, classes, cs, exp


def cmd_report(a, cfg):
    from .experiments import sampling
    from .report.export import write_all

    ev, tests, classes, cs, exp = _evaluate_all(a, cfg)
    human = None
    if a.human:
        key = json.loads(Path(a.human + ".key.json").read_text(encoding="utf-8"))
        alias = key.get("alias", key)
        ai = key.get("ai", {})
        with open(a.human, encoding="utf-8-sig") as f:
            hrows = [r | {"variant": alias[r["variant"]],
                          "ai_status": (ai.get(f"{r['variant']}|{r['repeat']}|{r['test_id']}") or {}).get("ai_status")}
                     for r in csv.DictReader(f)]
        human = sampling.ingest_human(ev, tests, hrows)
    from .report.release import recommend
    from .report.tcs import write_tc_exports

    out = Path(a.out) if Path(a.out).is_absolute() else ROOT / a.out
    ev["release"] = recommend(ev, classes, ev["systematic"], ev["gaps"], human)
    files = write_all(out, ev, classes, cs, exp, human)
    files += write_tc_exports(out / "testcases", tests, classes, ev, cfg, ev["systematic"],
                              blind=not getattr(a, "show_ai_history", False))
    # 요구사항 단위 위임 + 이력
    from .delegation.history import by_requirement, record
    from .evaluate.metrics import load_req_meta
    from .mutation import source_sha
    from .runner import load_faults as _lf
    fmap = {f["id"]: f for f in _lf()}
    rq = by_requirement(classes, sorted(load_req_meta()), ev["systematic"], ev["units"], fmap)
    rp = out / "delegation_by_requirement.csv"
    with open(rp, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["requirement_id", "level", "level_name", "tests", "related_faults", "related_detected",
                    "related_missed", "systematic_false_pass", "reasons", "constraints"])
        for r in rq:
            w.writerow([r["requirement_id"], r["level"], r["level_name"], " ".join(r["tests"]), r["related_faults"],
                        r["related_detected"], " ".join(r["related_missed"]), " ".join(r["systematic_false_pass"]),
                        " | ".join(r["reasons"]), " | ".join(r["constraints"])])
    files.append(rp)
    # 위임 유형 v2 (기존 Level 결과와 별도 파일)
    from .delegation import types as dtypes
    d2 = dtypes.build(classes, tests, ev, cfg, fmap)
    files += dtypes.write(out, d2, ev["label"])
    if getattr(a, "record_history", False):
        ch2 = dtypes.record_types(d2, {"evidence_run_id": ",".join(ev["runs"]), "model_version": ev["plan"].get("model"),
                                       "prompt_version": ev["plan"].get("prompt_version"), "plan_hash": ev["plan_sha256"],
                                       "application_version": source_sha()}, cfg)
        print(f"위임 유형 이력 기록 {len(ch2)}건 → runs/delegation_type_history.jsonl")
    if getattr(a, "record_history", False):
        used = {fmap[v].get("dataset_version") for v in {r["variant"] for r in ev["_rows"]} if v in fmap}
        ch = record(rq, {"evidence_run_id": ",".join(ev["runs"]), "model_version": ev["plan"].get("model"),
                         "prompt_version": ev["plan"].get("prompt_version"), "plan_hash": ev["plan_sha256"],
                         "dataset_version": "+".join(sorted(x for x in used if x)), "application_version": source_sha()})
        print(f"위임 이력 기록 {len(ch)}건 → runs/delegation_history.jsonl")
    o = ev["overall"]
    print(f"[{ev['label']}] Recall {o['recall']} Precision {o['precision']} FPR {o['false_positive_rate']} "
          f"일관성 {o['verdict_consistency']} 증빙일치 {o['evidence_agreement']}")
    print(f"Level: {cs['levels']}")
    sy = ev["systematic"]
    print(f"Accuracy {sy['accuracy']} False PASS Rate {sy['false_pass_rate']} 고유 미탐 {sy['unique_missed_faults']} "
          f"체계적 False PASS {len(sy['systematic_false_pass'])}건 → 배포 권고 {ev['release']['recommendation']}")
    for p in files:
        print(f"  {p}")


def cmd_human_sheet(a, cfg):
    from .evaluate.metrics import load_req_meta
    from .experiments.sampling import order_tests

    ev, tests, classes, cs, exp = _evaluate_all(a, cfg)
    cmap = {c["test_id"]: c for c in classes}
    by_vr = {}
    for r in ev["_rows"]:
        by_vr.setdefault((r["variant"], r["repeat"]), []).append(r)
    n = max(1, round(a.ratio * len(tests)))
    req_meta = load_req_meta()
    # 결함 ID는 사람 검증자에게도 숨긴다: 서버 이름을 S01.. 로 바꾸고 대응표는 평가자 전용 파일에 둔다
    alias = {v: f"S{i:02d}" for i, v in enumerate(sorted({v for v, _ in by_vr}), 1)}
    hidden = {}  # 평가자 전용: AI 판정·Level (사람 시트에는 노출 안 함)
    with open(a.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["variant", "repeat", "test_id", "title", "requirement_ids",
                    "human_status", "minutes", "evidence", "notes"])
        for (v, k), rs in sorted(by_vr.items()):
            if k != 0:
                continue
            pick = order_tests(a.strategy, rs, tests, req_meta, ev["per_test_consistency"], cmap,
                               random.Random(cfg["experiment"]["seed"]))[:n]
            for tid in pick:
                r = next(x for x in rs if x["test_id"] == tid)
                w.writerow([alias[v], k, tid, tests[tid].get("title", ""), " ".join(tests[tid]["requirement_ids"]),
                            "", "", "", ""])
                hidden[f"{alias[v]}|{k}|{tid}"] = {"ai_status": r["status"], "level": cmap[tid]["level"]}
    Path(a.out + ".key.json").write_text(json.dumps({"alias": {s: v for v, s in alias.items()}, "ai": hidden},
                                                    ensure_ascii=False), encoding="utf-8")
    print(f"사람 검증 시트(블라인드: AI 판정·Level·결함 여부 숨김): {a.out}\n"
          f"human_status 에 PASS/FAIL(또는 P/F), minutes 에 실제 걸린 분, evidence 에 증빙 입력 후 report --human. "
          f"평가자 전용 대응표: {a.out}.key.json (검증자에게 주지 말 것)")


def cmd_releases(a, cfg):
    from . import releases as rl

    if a.action == "build":
        d = rl.build()
        for r in d["releases"]:
            print(f"{r['id']} {r['title']} — 변경 {len(r['components'])}개, 회귀 {[g['id'] for g in r['regressions']]}")
        return
    res = rl.evaluate(Path(a.run), Path(a.alone_report) if a.alone_report else None)
    md = rl.render(res)
    print(md)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(md, encoding="utf-8")
        Path(a.out).with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


def cmd_timing(a, cfg):
    from .report import timing
    out = Path(a.dir) if Path(a.dir).is_absolute() else ROOT / a.dir
    if a.cmd == "timing-sheet":
        for f in timing.make_sheets(ROOT / a.plan, ROOT / a.report_dir, out, a.seed, ai=not a.no_ai):
            print(f"  {f}")
        print("안내.md 를 먼저 읽어 주세요. 키 파일(.timing_key.json)은 두 세션이 끝날 때까지 열지 않습니다.")
    elif a.cmd == "timing-serve":
        timing.serve(out, a.build, a.port)
    else:
        r = timing.report(out)
        print((out / "timing_report.md").read_text(encoding="utf-8"))


def cmd_repeats(a, cfg):
    from .evaluate.metrics import load_runs
    from .evaluate.repeats import compare_ab, per_fault_repeat_detection, render_ab
    from .runner import load_faults

    faults = {f["id"]: f for f in load_faults()}

    def det(rd):
        _, rows, _ = load_runs([Path(rd)])
        from collections import Counter as _C
        cl = [r for r in rows if r["variant"] == "clean"]
        n = len({r["repeat"] for r in cl}) or 1
        bad = {t for t, k in _C(r["test_id"] for r in cl if r["status"] == "FAIL").items() if k / n > 0.5}
        return per_fault_repeat_detection(rows, faults, bad, signal=a.signal)

    r = compare_ab(det(a.a), det(a.b))
    r["basis_label"] = "신호(요구사항 무관 FAIL)" if a.signal else "엄격"
    md = render_ab(f"{Path(a.a).name} vs {Path(a.b).name}", r)
    print(md)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(md, encoding="utf-8")
        Path(a.out).with_suffix(".json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")


def cmd_boundary(a, cfg):
    """개선 1: 요구사항 문서 → 규칙 기반 경계 테스트(LLM·정답 미사용). merge 는 AI 계획 + 경계 테스트."""
    from . import boundary as bd

    if a.action == "generate":
        plan = bd.generate()
        out = Path(a.out or ROOT / "plans" / "generated" / "rule_boundary.json")
        out.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"경계 테스트 {len(plan['tests'])}개 → {out}")
        for q in plan["questions"]:
            print(f"  질문/메모 {q['requirement_id']}: {q.get('question') or q.get('note')}")
        for u in plan["coverage"]["unused"]:
            print(f"  규칙에 안 쓰인 숫자 {u['requirement_id']}: {u['number']}")
    else:
        base = json.loads(Path(a.plan).read_text(encoding="utf-8"))
        extra = json.loads(Path(a.rules or ROOT / "plans" / "generated" / "rule_boundary.json").read_text(encoding="utf-8"))
        merged = bd.merge(base, extra)
        Path(a.out).write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"AI {merged['meta']['n_ai_tests']} + 규칙 {merged['meta']['n_rule_tests']} → {a.out}")


def cmd_combine(a, cfg):
    from .evaluate.combine import clean_false_fails, combine, detected
    from .runner import load_faults

    faults = {f["id"]: f for f in load_faults()}
    rule = detected([Path(x) for x in a.rules], faults)
    L = ["| 계획 | 결함 | AI 단독 | 규칙 단독 | AI+규칙 | 규칙만 잡은 것 | AI만 잡은 것 | 둘 다 놓침 |", "|---|---|---|---|---|---|---|---|"]
    res = {}
    for spec in a.ai:
        name, _, dirs = spec.partition("=")
        r = combine(detected([Path(x) for x in dirs.split(",")], faults), rule, faults)
        res[name] = r
        L.append(f"| {name} | {r['n']} | {r['ai']} | {r['rule']} | **{r['union']}** | {', '.join(r['only_rule']) or '-'} | "
                 f"{', '.join(r['only_ai']) or '-'} | {', '.join(r['missed_by_both']) or '-'} |")
    L.append(f"\n규칙 run clean FAIL 테스트 수: {sum(clean_false_fails(Path(x)) for x in a.rules)}")
    md = "\n".join(L)
    print(md)
    if a.out:
        Path(a.out).write_text(md, encoding="utf-8")
        Path(a.out).with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


def cmd_lint(a, cfg):
    from .analysis.lint import lint_plan

    for pp in a.plan:
        path = Path(pp)
        plan = json.loads(path.read_text(encoding="utf-8")) if path.suffix == ".json" else yaml.safe_load(path.read_text(encoding="utf-8"))
        r = lint_plan(plan)
        print(f"== {pp}: 테스트 {r['n_tests']}개, 오류 {r['errors']} · 경고 {r['warnings']} · 참고 {r['infos']} {r['counts']}")
        for i in [x for x in r["issues"] if x["severity"] != "info" or a.verbose]:
            print(f"  [{i['severity']}] {i['kind']} {i['test_id'] or ''} {i['req_id'] or ''} — {i['message']}")
        if a.out:
            Path(a.out).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")


def cmd_registry(a, cfg):
    """plans/generated 의 LLM 계획을 등록부(plans/registry.yaml)로 기록. 계획 파일·해시는 바꾸지 않는다."""
    from .evaluate.metrics import load_req_meta

    all_reqs = set(load_req_meta())
    run_hash = {}
    for mf in (ROOT / "runs").glob("*/manifest.json"):
        m = json.loads(mf.read_text(encoding="utf-8"))
        run_hash.setdefault(m["plan_sha256"], []).append(m["run_id"])
    old = {}
    reg_path = ROOT / "plans" / "registry.yaml"
    if reg_path.exists():
        old = {e["plan_file"]: e for e in (yaml.safe_load(reg_path.read_text(encoding="utf-8")) or {}).get("plans", [])}
    entries = []
    for pf in sorted((ROOT / "plans" / "generated").glob("*.json")):
        p = json.loads(pf.read_text(encoding="utf-8"))
        led = pf.with_suffix(".ledger.jsonl")
        calls = [json.loads(x) for x in led.read_text(encoding="utf-8").splitlines() if x.strip()] if led.exists() else []
        meta = p["meta"]
        tests = p["tests"]
        reqs = {q for t_ in tests for q in t_["requirement_ids"]} & all_reqs
        h = dsl.plan_hash({"tests": tests}) if tests else None
        rel = pf.relative_to(ROOT).as_posix()
        e = {"plan_file": rel, "model": meta.get("model"), "provider": meta.get("provider"),
             "prompt_version": meta.get("prompt_version"), "prompt_sha": meta.get("prompt_sha"),
             "plan_sha256": h, "generated_at": calls[0]["at"] if calls else None,
             "cost_usd": meta.get("cost_usd"), "cost_krw_est": sum(c_.get("cost_krw_est") or 0 for c_ in calls),
             "cost_note": "토큰×설정 단가×가정 환율 추정(청구서 대조 아님)",
             "is_mock": meta.get("is_mock"), "generation_success": bool(tests) and not p.get("parse_error"),
             "json_valid": not p.get("parse_error"), "parse_error": p.get("parse_error"),
             "n_tests": len(tests), "n_rejected": len(p.get("rejected", [])), "n_skipped": len(p.get("skipped", [])),
             "requirement_coverage": f"{len(reqs)}/{len(all_reqs)}",
             "runs": sorted(set(run_hash.get(h, []))) if h else [],
             "frozen": old.get(rel, {}).get("frozen", meta.get("prompt_version") == "v1"),
             "role": old.get(rel, {}).get("role", "v1 기준선(개선 전) — 수정 금지" if meta.get("prompt_version") == "v1" else "")}
        entries.append(e)
    reg_path.write_text(yaml.safe_dump({"note": "LLM 테스트 계획 등록부. frozen=true 계획은 파일·해시를 바꾸지 않는다",
                                        "plans": entries}, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
    for e in entries:
        print(f"{e['plan_file']}: {e['prompt_version']} 성공={e['generation_success']} 테스트 {e['n_tests']} "
              f"커버 {e['requirement_coverage']} 해시 {str(e['plan_sha256'])[:12]} 약 {e['cost_krw_est']}원 runs={e['runs']}")


def cmd_compare(a, cfg):
    from .report.export import compare, compare_faults, render_compare_faults
    from .runner import load_faults

    ra = json.loads(Path(a.a).read_text(encoding="utf-8"))
    rb = json.loads(Path(a.b).read_text(encoding="utf-8"))
    if ra["evaluation"].get("units") and rb["evaluation"].get("units"):
        r = compare_faults(ra, rb, {f["id"]: f for f in load_faults()})
        md = render_compare_faults(ra, rb, r)
        print(md)
        if a.out:
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            Path(a.out).write_text(md + "\n\n" + compare(ra, rb), encoding="utf-8")
            Path(a.out).with_suffix(".json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        return
    print(compare(ra, rb))


def cmd_realapp(a, cfg):
    """페이즈 R: 실제 앱 작업 폴더 준비(prepare) / 계획 실행(run)."""
    from .realapp.apps import get_app
    from .realapp.runner import run_realapp
    from .realapp.workspace import prepare
    app = get_app(a.app)
    if a.action == "prepare":
        print(json.dumps(prepare(app, force=a.force), ensure_ascii=False, indent=1))
        return
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    run_id = a.run_id or f"realapp_{app.key.lower()}_{time.strftime('%Y%m%d_%H%M%S')}"
    m = run_realapp(plan, app.key, ROOT / "runs" / run_id,
                    variants=a.variants.split(",") if a.variants else None, repeats=a.repeats)
    print(f"완료 {run_id}: {m['elapsed_s']}초, 무결성 위반 {len(m['violations'])}건")


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="qadf")
    p.add_argument("--config")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("plan", help="LLM 으로 테스트 계획 생성")
    s.add_argument("--planner", default="llm")
    s.add_argument("--provider", default="mock", choices=["mock", "gemini", "gemma"])
    s.add_argument("--model")
    s.add_argument("--prompt-version", default="v1")
    s.add_argument("--out", required=True)

    s = sub.add_parser("run", help="계획을 clean + 결함 변형에 실행")
    s.add_argument("--plan", required=True)
    s.add_argument("--split", default="dev", choices=["dev", "holdout", "datadep", "holdout2", "holdout3", "holdout4", "holdout5", "holdout6", "all"])
    s.add_argument("--repeats", type=int, default=3)
    s.add_argument("--judge", default="none", choices=["none", "mock", "gemini"])
    s.add_argument("--model")
    s.add_argument("--variants")
    s.add_argument("--run-id")
    s.add_argument("--data-seed", type=int, help="반복 유형 B: 반복 k 마다 seed+k 로 입력 데이터 동치 치환")
    s.add_argument("--releases", action="store_true", help="반복 유형 E: 릴리스 시나리오 변형 추가(--variants 로 골라 실행)")
    s.add_argument("--fault-set", default="all", choices=["hand", "mutation", "all"],
                   help="hand=수작업 결함 16개, mutation=검증된 변형, all=둘 다")

    for name in ("report", "human-sheet"):
        s = sub.add_parser(name)
        s.add_argument("--runs", nargs="+", required=True)
        s.add_argument("--out", required=True)
        if name == "report":
            s.add_argument("--human", help="사람이 채운 human-sheet CSV")
            s.add_argument("--record-history", action="store_true", help="요구사항 위임 수준 변경 이력 기록")
            s.add_argument("--unseal-holdout", action="store_true", help="LLM 계획 holdout 결과 열기(v2 고정 후에만)")
            s.add_argument("--show-ai-history", action="store_true",
                           help="사람 TC 에 과거 미탐 원인 표시(기본은 블라인드: 독립 검증용으로 숨김)")
        else:
            s.add_argument("--ratio", type=float, default=0.1)
            s.add_argument("--strategy", default="combined", choices=["random", "risk", "reliability", "combined"])

    s = sub.add_parser("mutants", help="변형 결함 생성(generate) / 정답 검증(verify)")
    s.add_argument("action", choices=["generate", "verify", "annotate"])
    s.add_argument("--plan", default="plans/scripted_baseline.yaml", help="verify 에 쓸 검증 계획")
    s.add_argument("--repeats", type=int, default=1)
    s.add_argument("--holdout-share", type=float, default=0.4)
    s.add_argument("--only", help="쉼표 구분 변형 ID (verify 일부만)")
    s.add_argument("--extra-plan", action="append", default=["plans/oracle_supplement.yaml"],
                   help="정답 검증 보강 계획(평가자 전용)")
    sub.add_parser("registry", help="LLM 계획 등록부(plans/registry.yaml) 갱신")
    s = sub.add_parser("releases", help="반복 유형 E: 릴리스 시나리오 생성(build) / 평가(evaluate)")
    s.add_argument("action", choices=["build", "evaluate"])
    s.add_argument("--run")
    s.add_argument("--alone-report", help="같은 계획의 반복 A 변형 dev report.json (가림 판정용)")
    s.add_argument("--out")
    s = sub.add_parser("timing-sheet", help="사람 테스트 시간 실측 양식(A 전체 수동 vs B AI+사람 핵심) 생성")
    s.add_argument("--plan", required=True)
    s.add_argument("--report-dir", required=True, help="delegation_v2 보고서 폴더(human_tcs_v2.csv)")
    s.add_argument("--dir", required=True)
    s.add_argument("--seed", type=int, default=20261215)
    s.add_argument("--no-ai", action="store_true", help="B 빌드 AI 실행 생략(시험용)")
    s = sub.add_parser("timing-serve", help="실측용 빌드 서버 실행")
    s.add_argument("--dir", required=True)
    s.add_argument("--build", required=True, choices=["X", "Y"])
    s.add_argument("--port", type=int, default=8765)
    s = sub.add_parser("timing-report", help="기록된 실측 시트 집계")
    s.add_argument("--dir", required=True)
    s = sub.add_parser("repeats", help="반복 유형 A vs B 비교 + 적정 반복 횟수")
    s.add_argument("--a", required=True, help="반복 A run 디렉터리")
    s.add_argument("--signal", action="store_true", help="요구사항 연결 무관, 같은 반복 clean 대비 새 FAIL 이면 탐지(보조 지표)")
    s.add_argument("--b", required=True, help="반복 B run 디렉터리")
    s.add_argument("--out")
    s = sub.add_parser("boundary", help="규칙 기반 경계 테스트 생성(generate) / AI 계획과 합치기(merge)")
    s.add_argument("action", choices=["generate", "merge"])
    s.add_argument("--plan", help="merge: AI 계획 json")
    s.add_argument("--rules", help="merge: 경계 테스트 json (기본 plans/generated/rule_boundary.json)")
    s.add_argument("--out")
    s = sub.add_parser("combine", help="AI 단독 vs 규칙 경계 단독 vs 합집합 비교")
    s.add_argument("--ai", nargs="+", required=True, help="이름=run1,run2 (같은 계획의 run 여러 개)")
    s.add_argument("--rules", nargs="+", required=True)
    s.add_argument("--out")
    s = sub.add_parser("lint", help="계획 정적 검증(LLM·정답 미사용)")
    s.add_argument("--plan", nargs="+", required=True)
    s.add_argument("--out")
    s.add_argument("--verbose", action="store_true", help="참고(info) 항목도 출력")
    s = sub.add_parser("realapp", help="페이즈 R: 실제 앱 작업 폴더 준비(prepare) / UI 계획 실행(run)")
    s.add_argument("action", choices=["prepare", "run"])
    s.add_argument("--app", required=True, help="EOLMA | OMIP | MGMK")
    s.add_argument("--plan")
    s.add_argument("--variants", help="쉼표 구분(기본: clean + 등록된 결함 전부)")
    s.add_argument("--repeats", type=int, default=1)
    s.add_argument("--run-id")
    s.add_argument("--force", action="store_true", help="prepare: 지문이 같아도 다시 만들기")
    s = sub.add_parser("compare", help="두 report.json 비교(모델 변경)")
    s.add_argument("a")
    s.add_argument("b")
    s.add_argument("--out", help="비교 보고서 .md 경로")

    a = p.parse_args(argv)
    cfg = load_cfg(a.config)
    {"plan": cmd_plan, "run": cmd_run, "report": cmd_report, "human-sheet": cmd_human_sheet, "mutants": cmd_mutants,
     "compare": cmd_compare, "registry": cmd_registry, "lint": cmd_lint, "boundary": cmd_boundary, "combine": cmd_combine,
     "releases": cmd_releases, "repeats": cmd_repeats, "realapp": cmd_realapp,
     "timing-sheet": cmd_timing, "timing-serve": cmd_timing, "timing-report": cmd_timing}[a.cmd](a, cfg)


if __name__ == "__main__":
    main()
