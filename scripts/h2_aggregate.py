import json
from pathlib import Path
from qadf import ROOT
from qadf.runner import load_faults
from qadf.report.holdout2 import analyse, render
faults = {f["id"]: f for f in load_faults("all")}
res = analyse(ROOT / "runs", faults)
md = render(res)
(ROOT / "runs" / "h2_report.md").write_text(md, encoding="utf-8")
(ROOT / "runs" / "h2_result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=list), encoding="utf-8")
print("written runs/h2_report.md")
