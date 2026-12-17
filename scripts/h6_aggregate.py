"""holdout6 집계 실행: PYTHONPATH=. python scripts/h6_aggregate.py → reports/holdout6/{report.md,result.json}"""
import json
from qadf import ROOT
from qadf.runner import load_faults
from qadf.report.holdout6 import analyse, render
prev = json.loads((ROOT / "reports" / "holdout5" / "result.json").read_text(encoding="utf-8"))
res = analyse(ROOT / "runs", {f["id"]: f for f in load_faults("all")}, prev=prev)
out = ROOT / "reports" / "holdout6"; out.mkdir(parents=True, exist_ok=True)
(out / "report.md").write_text(render(res), encoding="utf-8")
(out / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("written", out)
