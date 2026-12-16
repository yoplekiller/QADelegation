"""개선 3 dev 비교: AI 단독 / AI+경계 / AI+경계+패턴 (결함 단위 합집합 = 통합 run 과 같음, §1I)."""
from qadf import ROOT
from qadf.runner import load_faults
from qadf.evaluate.metrics import load_runs
from qadf.report.holdout2 import detect

F = {f["id"]: f for f in load_faults("all") if f.get("split") == "dev"}
R = ROOT / "runs"
def D(*dirs):
    _, rows, _ = load_runs([R / d for d in dirs])
    return {k for k, v in detect(rows, F).items() if v}
bnd, pat = D("rule_boundary-alldev-r1"), D("rule_pattern-alldev")
print(f"경계 단독 {len(bnd)}/63, 패턴 단독 {len(pat)}/63 {sorted(pat)}")
plans = {"v1": ("gemini_v1-dev", "gemini_v1-mutdev"), "v1c": ("gemini_v1c-dev", "gemini_v1c-mutdev"),
         "v2a": ("gemini_v2a-dev", "gemini_v2a-mutdev"), "v2b": ("gemini_v2b-dev", "gemini_v2b-mutdev"),
         "v2c": ("gemini_v2c-dev", "gemini_v2c-mutdev"), "v3a": ("gemini_v3a-alldev",),
         "v3b": ("gemini_v3b-alldev",), "v3c": ("gemini_v3c-alldev",)}
print("| 계획 | AI | AI+경계 | AI+경계+패턴 | 패턴이 더 잡은 것 | 남은 미탐 |\n|---|---|---|---|---|---|")
for n, dirs in plans.items():
    ai = D(*dirs)
    ab = ai | bnd
    abp = ab | pat
    print(f"| {n} | {len(ai)} | {len(ab)} | {len(abp)} | {sorted(abp - ab)} | {sorted(set(F) - abp)} |")
