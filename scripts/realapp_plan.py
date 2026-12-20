"""STEP 2·3: Gemma 화면 테스트 계획 만들기 (실제 앱).

1차: 기획서 + 요구사항 목록 + 화면 사전 → 계획 (planner_ui_v1)
STEP 2: 1차 계획을 정상 빌드에서 1회 실행 (탐색 실행) → FAIL·BLOCKED·확인 없음 기록
2차: 실행 결과 요약(상태·BLOCKED 이유만, 정상 빌드의 실제 값은 넣지 않음) → BLOCKED/확인 없음 테스트 다시 쓰기 + 빠진 요구사항 추가
최종 계획 = 1차 중 PASS·FAIL 그대로 + 2차로 다시 쓴 것·새로 추가한 것

PASS·FAIL 테스트를 다시 쓰지 못하게 한 이유: 정상 빌드 결과에 맞춰 기대값을 고치면 계획이 정상 빌드에
맞춰지고(결함 빌드에서 미탐 쪽으로 기움), 정상 빌드에서의 FAIL 은 오탐 또는 새 이상 징후라 사람 확인 대상이다.

사용: python scripts/realapp_plan.py EOLMA g1        (계획 tag g1)
산출: plans/realapp/<app>/<tag>_r1.json, <tag>_r2.json, <tag>.json(최종), *.raw.txt, *.ledger.jsonl
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qadf.agents import planner  # noqa: E402
from qadf.cli import load_cfg, make_llm  # noqa: E402
from qadf.realapp.runner import run_realapp  # noqa: E402

STATUS_KO = {"PASS": "통과", "FAIL": "실패", "BLOCKED": "실행 안 됨(BLOCKED)", "INCONCLUSIVE": "확인 없음(INCONCLUSIVE)"}


def save(plan: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = plan.pop("raw_text", None)
    if raw is not None:
        path.with_suffix(".raw.txt").write_bytes(raw.encode("utf-8"))
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")


def feedback(plan: dict, results: list[dict], all_req_ids: list[str]) -> str:
    lines = []
    by = {r["test_id"]: r for r in results}
    for t in plan["tests"]:
        r = by.get(t["id"])
        st = r["status"] if r else "BLOCKED"
        line = f"- {t['id']} ({', '.join(t['requirement_ids'])}): {STATUS_KO.get(st, st)}"
        if st == "BLOCKED" and r:
            line += f" — {r['reason'][:200]}"   # 조작 대상 없음 등 실행 문제만. 실제 값이 든 FAIL 이유는 넣지 않음
        lines.append(line)
    covered = {q for t in plan["tests"] for q in t["requirement_ids"]}
    missing = [q for q in all_req_ids if q not in covered]
    lines.append("\n다루지 않은 요구사항 id: " + (", ".join(missing) if missing else "없음"))
    if plan.get("rejected"):
        lines.append("형식 오류로 버려진 테스트: " + "; ".join(plan["rejected"][:20]))
    return "\n".join(lines)


def main():
    app, tag = sys.argv[1].upper(), sys.argv[2]
    provider = sys.argv[3] if len(sys.argv) > 3 else "gemma"
    cfg = load_cfg(None)
    out = ROOT / "plans" / "realapp" / app.lower()
    ledger = out / f"{tag}.ledger.jsonl"
    prov = make_llm(provider, None, ledger, cfg)
    reqs = [r["id"] for r in json.loads((ROOT / "realapp" / "requirements" / f"{app.lower()}.json")
                                       .read_text(encoding="utf-8"))["requirements"]]

    t0 = time.time()
    r1 = planner.plan_ui_with_llm(prov, app)
    save(r1, out / f"{tag}_r1.json")
    print(f"1차: 테스트 {len(r1['tests'])} 거부 {len(r1['rejected'])} 건너뜀 {len(r1['skipped'])} "
          f"토큰 {r1['meta']['input_tokens']}/{r1['meta']['output_tokens']} {r1['meta']['latency_s']}초"
          + (f" 파싱 실패 {r1['parse_error']}" if r1.get("parse_error") else ""))
    if not r1["tests"]:
        sys.exit("1차 계획에 테스트가 없음 → 중단(원문 .raw.txt 확인)")

    run_id = f"step2_{app.lower()}_{tag}"
    run_realapp(r1, app, ROOT / "runs" / run_id, variants=["clean"], repeats=1)
    results = json.loads((ROOT / "runs" / run_id / "variants" / "clean" / "r0" / "results.json")
                         .read_text(encoding="utf-8"))["results"]
    from collections import Counter
    print("STEP 2 정상 빌드 1회:", dict(Counter(r["status"] for r in results)))

    fb = feedback(r1, results, reqs)
    r2 = planner.plan_ui_with_llm(prov, app, feedback=fb)
    r2["feedback"] = fb
    save(r2, out / f"{tag}_r2.json")
    print(f"2차: 테스트 {len(r2['tests'])} 거부 {len(r2['rejected'])} 건너뜀 {len(r2['skipped'])} "
          f"토큰 {r2['meta']['input_tokens']}/{r2['meta']['output_tokens']} {r2['meta']['latency_s']}초"
          + (f" 파싱 실패 {r2['parse_error']}" if r2.get("parse_error") else ""))

    status = {r["test_id"]: r["status"] for r in results}
    keep = [t for t in r1["tests"] if status.get(t["id"]) in ("PASS", "FAIL")]
    keep_ids = {t["id"] for t in keep}
    redo = [t for t in r2["tests"] if t["id"] not in keep_ids]   # 2차가 PASS·FAIL 테스트를 다시 써도 무시
    ignored = [t["id"] for t in r2["tests"] if t["id"] in keep_ids]
    dropped = [t["id"] for t in r1["tests"] if t["id"] not in keep_ids and t["id"] not in {x["id"] for x in redo}]
    final = {"meta": {"planner": "llm", "kind": "realapp_ui", "app": app, "tag": tag, "provider": r1["meta"]["provider"],
                      "model": r1["meta"]["model"], "prompt_sha": [r1["meta"]["prompt_sha"], r2["meta"]["prompt_sha"]],
                      "is_mock": r1["meta"]["is_mock"], "step2_run": run_id,
                      "step2_status": dict(Counter(status.values())),
                      "kept_from_r1": len(keep), "from_r2": len(redo), "r2_ignored_rewrites": ignored,
                      "r1_blocked_not_rewritten": dropped,
                      "tokens_in": r1["meta"]["input_tokens"] + r2["meta"]["input_tokens"],
                      "tokens_out": r1["meta"]["output_tokens"] + r2["meta"]["output_tokens"],
                      "llm_seconds": round((r1["meta"]["latency_s"] or 0) + (r2["meta"]["latency_s"] or 0), 1),
                      "total_seconds": round(time.time() - t0, 1)},
             "tests": keep + redo + [t for t in r1["tests"] if t["id"] in dropped], "rejected": r1["rejected"] + r2["rejected"],
             "skipped": r1["skipped"] + r2["skipped"]}
    save(final, out / f"{tag}.json")
    print(f"최종: 테스트 {len(final['tests'])} (1차 유지 {len(keep)}, 2차 {len(redo)}, 2차 무시 {len(ignored)}, "
          f"1차 BLOCKED 그대로 {len(dropped)})")


if __name__ == "__main__":
    main()
