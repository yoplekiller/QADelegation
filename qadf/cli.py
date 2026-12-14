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
                       variants=a.variants.split(",") if a.variants else None)
    if a.split in ("holdout", "all"):
        HOLDOUT_LOG.parent.mkdir(parents=True, exist_ok=True)
        with HOLDOUT_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"run_id": run_id, "at": m["finished"], "plan_sha256": m["plan_sha256"],
                                "prompt_version": plan["meta"].get("prompt_version"),
                                "prompt_sha": plan["meta"].get("prompt_sha")}, ensure_ascii=False) + "\n")
    print(f"완료 {m['elapsed_s']}초, 무결성 위반 {len(m['violations'])}건 → {run_dir}")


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

    s = sub.add_parser("compare", help="두 report.json 비교(모델 변경)")
    s.add_argument("a")
    s.add_argument("b")

    a = p.parse_args(argv)
    cfg = load_cfg(a.config)
    {"plan": cmd_plan, "run": cmd_run, "report": cmd_report, "human-sheet": cmd_human_sheet,
     "compare": cmd_compare}[a.cmd](a, cfg)


if __name__ == "__main__":
    main()
