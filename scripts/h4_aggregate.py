"""holdout4 집계 실행: PYTHONPATH=. python scripts/h3_aggregate.py → reports/holdout4/{report.md,result.json}"""
import json
from qadf import ROOT
from qadf.runner import load_faults
from qadf.report.holdout4 import analyse, render
res = analyse(ROOT / "runs", {f["id"]: f for f in load_faults("all")})
out = ROOT / "reports" / "holdout4"; out.mkdir(parents=True, exist_ok=True)
(out / "report.md").write_text(render(res), encoding="utf-8")
(out / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("written", out)
