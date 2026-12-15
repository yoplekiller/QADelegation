import csv

from qadf import ROOT
from qadf.report import timing


def _fill(p, minutes):
    rows = list(csv.DictReader(p.open(encoding="utf-8-sig")))
    for r in rows:
        r["소요(분)"] = str(minutes)
        r["결과(P/F/N-A/N-T)"] = "P"
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return len(rows)


def test_timing_no_fabrication_and_reduction(tmp_path):
    out = tmp_path / "s"
    timing.make_sheets(ROOT / "plans/generated/gemini_v2a.json", ROOT / "reports/delegation_v2/gemini_v2a-alldev",
                       out, ai=False)
    r = timing.report(out)
    assert r["A_full_manual"]["total_minutes"] is None and r["manual_qa_reduction"] is None   # 빈 칸 → N/A
    na = _fill(out / "A_전체수동_빌드X.csv", 5)
    nb = _fill(out / "B_하이브리드_빌드Y.csv", 5)
    r = timing.report(out)
    assert r["A_full_manual"]["total_minutes"] == 5 * na
    assert r["manual_qa_reduction"] == round(1 - (5 * nb) / (5 * na), 3)
