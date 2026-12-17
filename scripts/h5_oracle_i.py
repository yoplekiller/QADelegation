"""Holdout5 I Oracle 확인 — prereg(holdout2 §4 준용): clean PASS 3/3 + 결함 FAIL 3/3 이면 채택."""
import json
from qadf import ROOT
from qadf.oracle_check import check, load

D = ROOT / "datasets" / "ground_truth" / "holdout5_oracles"
res = [check(fid, fn) for fid, fn in sorted(load("oracles_i", D).items())]
(D / "oracle_results_i.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
for r in res:
    bad = [m for ok, m in r["clean"] if not ok][:1]
    print(r["id"], "clean", r["clean_pass"], "/3 fault_fail", r["fault_fail"], "/3", "채택" if r["observed"] else "미관측", bad)
print("관측", sum(r["observed"] for r in res), "/", len(res))
