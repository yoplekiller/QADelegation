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
    total, n = 0.0, 0
    for led in list((ROOT / "plans").rglob("*.ledger.jsonl")) + list((ROOT / "runs").rglob("llm_ledger.jsonl")):
        for line in led.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            c = json.loads(line)
            if c.get("is_mock"):
                continue
            n += 1
            total += c.get("cost_krw_est") or 0.0
    return round(total, 1), n


def _check_budget(cfg, provider):
    """§31 유료 API 비용 상한. 상한을 넘을 것 같으면 호출하지 않는다."""
    if provider == "mock":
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
    m = run_experiment(plan, a.split, a.repeats, run_dir, judge=judge,
                       variants=a.variants.split(",") if a.variants else None, fault_set=a.fault_set)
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
    ev = evaluate(run_dirs, cfg)
    _, _, tests = load_runs(run_dirs)
    ev["gaps"] = analyze({"tests": list(tests.values())})
    ev["systematic"] = evaluate_systematic(ev, {f["id"]: f for f in load_faults()}, ev["gaps"], cfg["evaluation"]["ci_z"])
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
        with open(a.human, encoding="utf-8-sig") as f:
            hrows = [r | {"variant": key[r["variant"]]} for r in csv.DictReader(f)]
        human = sampling.ingest_human(ev, tests, hrows)
    from .report.release import recommend
    from .report.tcs import write_tc_exports

    out = Path(a.out) if Path(a.out).is_absolute() else ROOT / a.out
    ev["release"] = recommend(ev, classes, ev["systematic"], ev["gaps"], human)
    files = write_all(out, ev, classes, cs, exp, human)
    files += write_tc_exports(out / "testcases", tests, classes, ev, cfg, ev["systematic"],
                              blind=not getattr(a, "show_ai_history", False))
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
    Path(a.out + ".key.json").write_text(json.dumps({s: v for v, s in alias.items()}), encoding="utf-8")
    with open(a.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["variant", "repeat", "test_id", "title", "requirement_ids", "ai_status", "level",
                    "human_status", "minutes", "notes"])
        for (v, k), rs in sorted(by_vr.items()):
            if k != 0:
                continue
            pick = order_tests(a.strategy, rs, tests, req_meta, ev["per_test_consistency"], cmap,
                               random.Random(cfg["experiment"]["seed"]))[:n]
            for tid in pick:
                r = next(x for x in rs if x["test_id"] == tid)
                w.writerow([alias[v], k, tid, tests[tid].get("title", ""), " ".join(tests[tid]["requirement_ids"]),
                            r["status"], cmap[tid]["level"], "", "", ""])
    print(f"사람 검증 시트: {a.out} (human_status 에 PASS/FAIL, minutes 에 실제 걸린 분 입력 후 report --human)")


def cmd_compare(a, cfg):
    from .report.export import compare

    ra = json.loads(Path(a.a).read_text(encoding="utf-8"))
    rb = json.loads(Path(a.b).read_text(encoding="utf-8"))
    print(compare(ra, rb))


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="qadf")
    p.add_argument("--config")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("plan", help="LLM 으로 테스트 계획 생성")
    s.add_argument("--planner", default="llm")
    s.add_argument("--provider", default="mock", choices=["mock", "gemini"])
    s.add_argument("--model")
    s.add_argument("--prompt-version", default="v1")
    s.add_argument("--out", required=True)

    s = sub.add_parser("run", help="계획을 clean + 결함 변형에 실행")
    s.add_argument("--plan", required=True)
    s.add_argument("--split", default="dev", choices=["dev", "holdout", "all"])
    s.add_argument("--repeats", type=int, default=3)
    s.add_argument("--judge", default="none", choices=["none", "mock", "gemini"])
    s.add_argument("--model")
    s.add_argument("--variants")
    s.add_argument("--run-id")
    s.add_argument("--fault-set", default="all", choices=["hand", "mutation", "all"],
                   help="hand=수작업 결함 16개, mutation=검증된 변형, all=둘 다")

    for name in ("report", "human-sheet"):
        s = sub.add_parser(name)
        s.add_argument("--runs", nargs="+", required=True)
        s.add_argument("--out", required=True)
        if name == "report":
            s.add_argument("--human", help="사람이 채운 human-sheet CSV")
            s.add_argument("--show-ai-history", action="store_true",
                           help="사람 TC 에 과거 미탐 원인 표시(기본은 블라인드: 독립 검증용으로 숨김)")
        else:
            s.add_argument("--ratio", type=float, default=0.1)
            s.add_argument("--strategy", default="combined", choices=["random", "risk", "reliability", "combined"])

    s = sub.add_parser("mutants", help="변형 결함 생성(generate) / 정답 검증(verify)")
    s.add_argument("action", choices=["generate", "verify"])
    s.add_argument("--plan", default="plans/scripted_baseline.yaml", help="verify 에 쓸 검증 계획")
    s.add_argument("--repeats", type=int, default=1)
    s.add_argument("--holdout-share", type=float, default=0.4)
    s.add_argument("--only", help="쉼표 구분 변형 ID (verify 일부만)")
    s.add_argument("--extra-plan", action="append", default=["plans/oracle_supplement.yaml"],
                   help="정답 검증 보강 계획(평가자 전용)")
    s = sub.add_parser("compare", help="두 report.json 비교(모델 변경)")
    s.add_argument("a")
    s.add_argument("b")

    a = p.parse_args(argv)
    cfg = load_cfg(a.config)
    {"plan": cmd_plan, "run": cmd_run, "report": cmd_report, "human-sheet": cmd_human_sheet, "mutants": cmd_mutants,
     "compare": cmd_compare}[a.cmd](a, cfg)


if __name__ == "__main__":
    main()
