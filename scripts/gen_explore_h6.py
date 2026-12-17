"""holdout6 용 추가 대조군: 시드 2·3 탐색의 '약한' 판(같은 요청, 500 아님만).

qadf/explore.py 는 holdout5 고정 그대로 쓴다(코드 변경 없음). 출력:
  rule_explore_weak_s2.json (TC-EXW2-*), rule_explore_weak_s3.json (TC-EXW3-*)
--check N : 결함 없는 SUT 에서 N 회 실행, FAIL/BLOCKED 0 확인.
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

bad = 0
for i in (2, 3):
    plan = weaken(generate(seed=SEED + i - 1))
    for t in plan["tests"]:
        t["id"] = t["id"].replace("TC-EXW-", f"TC-EXW{i}-")
    raw = json.dumps(plan, ensure_ascii=False, indent=1)
    out = Path("plans/generated") / f"rule_explore_weak_s{i}.json"
    out.write_bytes(raw.encode("utf-8"))
    http = sum(s["action"] == "http" for t in plan["tests"] for s in t["steps"])
    print(out.name, len(plan["tests"]), "tests", http, "http", "sha256[:16](LF)", hashlib.sha256(raw.encode()).hexdigest()[:16])
    for k in range(args.check):
        with SutServer([]) as s, tempfile.TemporaryDirectory() as d:
            ex = Executor(s.url, Path(d))
            res = ex.run_plan(plan["tests"])
            ex.close()
        print(f"  clean #{k + 1}:", dict(Counter(r["status"] for r in res)))
        for r in res:
            if r["status"] != "PASS":
                bad += 1
                print("    ", r["test_id"], r["status"], r["reason"][:300])
sys.exit(1 if bad else 0)
