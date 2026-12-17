"""탐색형(모델 기반 행동열) 테스트 생성 (정답지·SUT 코드 읽지 않음).

  rule_explore.json       본 세트(SEED, 40 행동열)
  rule_explore_weak.json  대조군: 같은 행동열, '5xx 아님'만 검증
  rule_explore_s2/s3.json 시드 민감도 보고용(SEED+1, SEED+2)
--check N : 결함 없는 SUT 에서 각 세트를 N 회 실행해 FAIL/BLOCKED 가 0 인지 확인.
"""
import argparse
import hashlib
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from qadf.agents.executor import Executor
from qadf.explore import SEED, generate, weaken
from qadf.runner import SutServer

ap = argparse.ArgumentParser()
ap.add_argument("--check", type=int, default=0)
args = ap.parse_args()

main = generate()
sets = {"rule_explore.json": main, "rule_explore_weak.json": weaken(main),
        "rule_explore_s2.json": generate(seed=SEED + 1), "rule_explore_s3.json": generate(seed=SEED + 2)}
for i, k in ((2, "rule_explore_s2.json"), (3, "rule_explore_s3.json")):
    for t in sets[k]["tests"]:
        t["id"] = t["id"].replace("TC-EX-", f"TC-EX{i}-")
bad = 0
for name, plan in sets.items():
    out = Path("plans/generated") / name
    raw = json.dumps(plan, ensure_ascii=False, indent=1)
    out.write_bytes(raw.encode("utf-8"))
    steps = sum(len(t["steps"]) for t in plan["tests"])
    http = sum(s["action"] == "http" for t in plan["tests"] for s in t["steps"])
    asserts = sum(s["action"] == "assert" for t in plan["tests"] for s in t["steps"])
    reqs = sorted({r for t in plan["tests"] for r in t["requirement_ids"]})
    print(name, len(plan["tests"]), "tests", steps, "steps", http, "http", asserts, "asserts", len(reqs), "reqs",
          "sha256[:16](LF)", hashlib.sha256(raw.encode()).hexdigest()[:16])
    for k in range(args.check):
        with SutServer([]) as s, tempfile.TemporaryDirectory() as d:
            ex = Executor(s.url, Path(d))
            res = ex.run_plan(plan["tests"])
            ex.close()
        print(f"  clean #{k + 1}:", dict(Counter(r["status"] for r in res)), f"{sum(r['duration_s'] for r in res):.0f}s")
        for r in res:
            if r["status"] != "PASS":
                bad += 1
                print("    ", r["test_id"], r["status"], r["reason"][:300])
sys.exit(1 if bad else 0)
