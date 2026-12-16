"""v3 dev 비교: 계획별 dev 63 결함 엄격 탐지(holdout2 집계와 같은 detect)."""
import json, sys
from pathlib import Path
from qadf import ROOT
from qadf.runner import load_faults
from qadf.evaluate.metrics import load_runs
from qadf.report.holdout2 import detect, ai_outcome

F = {f["id"]: f for f in load_faults("all") if f.get("split") == "dev"}
R = ROOT / "runs"
sets = {
    "v1": ["gemini_v1-dev", "gemini_v1-mutdev"], "v1c": ["gemini_v1c-dev", "gemini_v1c-mutdev"],
    "v2a": ["gemini_v2a-dev", "gemini_v2a-mutdev"], "v2b": ["gemini_v2b-dev", "gemini_v2b-mutdev"],
    "v2c": ["gemini_v2c-dev", "gemini_v2c-mutdev"],
    "v2a(재실행)": ["regress_h2insert_v2a-alldev"],
}
for a in sys.argv[1:]:
    sets[a] = [f"gemini_{a}-alldev"]
out = {}
for name, dirs in sets.items():
    dirs = [R / d for d in dirs if (R / d).exists()]
    if not dirs:
        continue
    _, rows, _ = load_runs(dirs)
    d = detect(rows, F)
    o = ai_outcome(rows, F, {r["test_id"] for r in rows})
    det = sorted(f for f, x in d.items() if x)
    out[name] = det
    miss = sorted(f for f in F if f not in det)
    print(f"{name}: {len(det)}/{len(F)}  미탐 {miss}  FALSE_PASS {sorted(f for f,x in o.items() if x=='FALSE_PASS')}")
