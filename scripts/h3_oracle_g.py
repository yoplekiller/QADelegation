"""Holdout3 G Oracle 확인: clean PASS 3/3 + 변형 FAIL 3/3 이면 채택. 번호 = holdout3.candidates_in_order 의 통과 순서."""
import json
from qadf import ROOT
from qadf.holdout3 import candidates_in_order
from qadf.oracle_check import check, load

D = ROOT / "datasets" / "ground_truth" / "holdout3_oracles"
import sys; sys.path.insert(0, str(D))
import oracles_g as og
ok = [r for r in candidates_in_order() if not r["skip"]]
res = []
for k, r in enumerate(ok, 1):
    gid = f"H3-G{k:02d}"
    if k in og.NO_ORACLE or k in og.DUP_I:
        res.append({"id": gid, "cand": r, "excluded": og.NO_ORACLE.get(k) or og.DUP_I.get(k)}); continue
    m = dict(r, id=gid)
    x = check(gid, og.ORACLES[f"G{k:02d}"], mutant=m)
    x["cand"] = r
    res.append(x)
    print(gid, r["op"], r["func"], "clean", x["clean_pass"], "fault_fail", x["fault_fail"], "채택" if x["observed"] else "미관측", (x["fault"][0][1] or "")[:80])
(D / "oracle_results_g.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("관측", sum(bool(x.get("observed")) for x in res), "/", sum("observed" in x for x in res))
