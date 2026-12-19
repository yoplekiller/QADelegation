"""S1: 기획서에서 요구사항 단위를 기계적으로 추출 + 사용자 위험등급 시트(S2) 생성.

해석을 넣지 않는다: §2 화면 흐름 번호 항목, §3 유효성 표 행, §4 정책 글머리, §5 예외 번호 항목을
원문 그대로 한 줄씩 요구사항으로 만든다. 결함 정보는 쓰지 않는다.

사용: python scripts/realapp_requirements.py EOLMA [--sheet 경로.xlsx]
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC_DIR = Path(os.environ.get("QADF_SPEC_DIR", ROOT.parent / "AutoTC" / "specs" / "demo"))
SECTIONS = {"2": "화면흐름", "3": "유효성", "4": "정책", "5": "예외"}


def extract(path: Path) -> list[dict]:
    key = re.search(r"SPEC-([A-Z]+-\d+)", path.name).group(1)
    out, sec, n = [], None, 0
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^##\s+(\d+)\.", line)
        if m:
            sec, n = m.group(1), 0
            continue
        if sec not in SECTIONS:
            continue
        text = None
        if re.match(r"^\s+[-*]\s", line) and out and out[-1]["id"].startswith(f"{key}-S{sec}-"):
            out[-1]["text"] += " · " + re.sub(r"^\s+[-*]\s*", "", line).replace("**", "").strip()
            continue
        if sec in ("2", "5") and re.match(r"^\d+\.\s", line):
            text = re.sub(r"^\d+\.\s*", "", line)
        elif sec == "3" and line.startswith("|") and not re.match(r"^\|\s*(항목|-)", line):
            cells = [c.strip() for c in line.strip("|").split("|")]
            text = " / ".join(c for c in cells if c and c != "-")
        elif sec == "4" and line.startswith("- "):
            text = line[2:]
        elif sec == "3" and line.startswith("- "):   # 표 아래 규칙 글머리
            text = line[2:]
        if text:
            n += 1
            out.append({"id": f"{key}-S{sec}-{n:02d}", "spec": f"SPEC-{key}", "section": f"§{sec} {SECTIONS[sec]}",
                        "text": text.replace("**", "").strip()})
    return out


def write_sheet(reqs: list[dict], path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "위험등급"
    head = ["ID", "기획서", "절", "요구사항(원문)", "위험등급", "결함 영향도", "복구 난이도",
            "기대결과 명확?", "웹에서 관측 가능?", "메모(판정 기준 등)"]
    ws.append(head)
    for r in reqs:
        ws.append([r["id"], r["spec"], r["section"], r["text"], None, None, None, None, None, None])
    widths = [16, 15, 11, 70, 11, 11, 11, 13, 15, 40]
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    fill = PatternFill("solid", fgColor="FFF2CC")
    for c in ws[1]:
        c.font = Font(bold=True)
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(horizontal="center" if c.column != 4 and c.column != 10 else "left",
                                    vertical="center", wrap_text=True)
            if c.row > 1 and c.column >= 5:
                c.fill = fill
    n = len(reqs) + 1
    for col, opts in (("E", "low,medium,high,critical"), ("F", "low,medium,high,critical"),
                      ("G", "쉬움,어려움"), ("H", "명확,불명확"), ("I", "가능,실기기만,불가")):
        dv = DataValidation(type="list", formula1=f'"{opts}"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{n}")
    ws.freeze_panes = "E2"
    g = wb.create_sheet("안내")
    for line in [
        "AI 결과를 보기 전에 채우는 시트입니다(사전 등록 S2). 노란 칸만 채우세요.",
        "위험등급: 이 요구사항이 틀리면 사용자·비즈니스에 얼마나 큰일인가 (critical = 금전 손실·데이터 유실·신뢰 붕괴)",
        "결함 영향도: 실제로 결함이 났을 때 피해 범위 / 복구 난이도: 사용자가 되돌릴 수 있나",
        "기대결과 명확?: 기획서만 보고 '정답'이 하나로 정해지나 (애매하면 불명확 + 메모에 이유)",
        "웹에서 관측 가능?: 데스크톱 브라우저 화면에서 결과를 볼 수 있나 (토스 실기기에서만 보이면 실기기만)",
        "critical / 불명확 / 실기기만 은 측정 결과와 무관하게 사람 필수(Human Required)로 분류됩니다.",
        "등급 기준표(위험등급별 필요한 결함 수): low 29 / medium 59 / high 149 / critical 299 — 등급이 높을수록 AI 위임 근거가 어려워집니다.",
    ]:
        g.append([line])
    g.column_dimensions["A"].width = 120
    wb.save(path)


GUIDE = [
    "AI 결과를 보기 전에 채우는 시트입니다(사전 등록 S2). 노란 칸만 채우세요.",
    "위험등급: 이 요구사항이 틀리면 사용자·비즈니스에 얼마나 큰일인가 (critical = 금전 손실·데이터 유실·신뢰 붕괴)",
    "결함 영향도: 실제로 결함이 났을 때 피해 범위 / 복구 난이도: 사용자가 되돌릴 수 있나",
    "기대결과 명확?: 기획서만 보고 '정답'이 하나로 정해지나 (애매하면 불명확 + 메모에 이유)",
    "웹에서 관측 가능?: 데스크톱 브라우저 화면에서 결과를 볼 수 있나 (토스 실기기에서만 보이면 실기기만)",
    "critical / 불명확 / 실기기만 은 측정 결과와 무관하게 사람 필수(Human Required)로 분류됩니다.",
    "등급별 필요한 독립 결함 수: low 29 / medium 59 / high 149 / critical 299 — 등급이 높을수록 AI 위임 근거가 어려워집니다.",
    "다 채우면 알려주세요. 값을 레포에 JSON으로 저장·커밋한 뒤에 AI 실행을 시작합니다.",
]
HEAD = ["ID", "기획서", "절", "요구사항(원문)", "위험등급", "결함 영향도", "복구 난이도",
        "기대결과 명확?", "웹에서 관측 가능?", "메모(판정 기준 등)"]
CHOICES = [(4, ["low", "medium", "high", "critical"]), (5, ["low", "medium", "high", "critical"]),
           (6, ["쉬움", "어려움"]), (7, ["명확", "불명확"]), (8, ["가능", "실기기만", "불가"])]


def _gclient():
    import os
    import gspread
    from google.oauth2.service_account import Credentials
    cred = os.environ["QADF_GSPREAD_CREDS"]  # 서비스 계정 키 경로 (레포 밖)
    return gspread.authorize(Credentials.from_service_account_file(cred, scopes=[
        "https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]))


def write_gsheet(reqs: list[dict], key: str) -> None:
    sh = _gclient().open_by_key(key)
    ws = sh.sheet1
    ws.update_title("위험등급")
    n = len(reqs) + 1
    ws.resize(rows=n, cols=len(HEAD))
    ws.update([HEAD] + [[r["id"], r["spec"], r["section"], r["text"]] + [""] * 6 for r in reqs], "A1")
    try:
        g = sh.worksheet("안내")
    except Exception:
        g = sh.add_worksheet("안내", rows=len(GUIDE), cols=1)
    g.update([[x] for x in GUIDE], "A1")
    sid = ws.id
    rng = lambda c0, c1, r0=0, r1=n: {"sheetId": sid, "startRowIndex": r0, "endRowIndex": r1,
                                      "startColumnIndex": c0, "endColumnIndex": c1}
    widths = [130, 120, 80, 480, 90, 90, 90, 100, 120, 280]
    reqs_ = [{"updateSheetProperties": {"properties": {"sheetId": sid, "gridProperties": {
        "frozenRowCount": 1, "frozenColumnCount": 4}}, "fields": "gridProperties.frozenRowCount,gridProperties.frozenColumnCount"}}]
    reqs_ += [{"updateDimensionProperties": {"range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": i,
               "endIndex": i + 1}, "properties": {"pixelSize": w}, "fields": "pixelSize"}} for i, w in enumerate(widths)]
    fmt = lambda r, h, extra=None: {"repeatCell": {"range": r, "cell": {"userEnteredFormat": {
        "horizontalAlignment": h, "verticalAlignment": "MIDDLE", "wrapStrategy": "WRAP", **(extra or {})}},
        "fields": "userEnteredFormat(horizontalAlignment,verticalAlignment,wrapStrategy" + (
            "," + ",".join(extra) if extra else "") + ")"}}
    reqs_ += [fmt(rng(0, 10), "CENTER"), fmt(rng(3, 4, 1), "LEFT"), fmt(rng(9, 10, 1), "LEFT"),
              fmt(rng(4, 10, 1), "CENTER", {"backgroundColor": {"red": 1, "green": 0.949, "blue": 0.8}}),
              fmt(rng(9, 10, 1), "LEFT", {"backgroundColor": {"red": 1, "green": 0.949, "blue": 0.8}}),
              fmt(rng(0, 10, 0, 1), "CENTER", {"textFormat": {"bold": True}})]
    reqs_ += [{"setDataValidation": {"range": rng(c, c + 1, 1), "rule": {"condition": {"type": "ONE_OF_LIST",
               "values": [{"userEnteredValue": v} for v in opts]}, "strict": True, "showCustomUi": True}}}
              for c, opts in CHOICES]
    reqs_ += [{"updateDimensionProperties": {"range": {"sheetId": g.id, "dimension": "COLUMNS", "startIndex": 0,
               "endIndex": 1}, "properties": {"pixelSize": 900}, "fields": "pixelSize"}},
              {"repeatCell": {"range": {"sheetId": g.id}, "cell": {"userEnteredFormat": {"verticalAlignment": "MIDDLE",
               "horizontalAlignment": "LEFT", "wrapStrategy": "WRAP"}},
               "fields": "userEnteredFormat(horizontalAlignment,verticalAlignment,wrapStrategy)"}}]
    sh.batch_update({"requests": reqs_})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app")
    ap.add_argument("--sheet")
    ap.add_argument("--gsheet", help="구글 스프레드시트 key (서비스 계정에 편집자 공유 필요)")
    a = ap.parse_args()
    reqs = []
    for p in sorted(SPEC_DIR.glob(f"SPEC-{a.app.upper()}-*.md")):
        reqs += extract(p)
    out = ROOT / "realapp" / "requirements" / f"{a.app.lower()}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"source_dir": "AutoTC/specs/demo", "requirements": reqs}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"{len(reqs)}개 → {out.relative_to(ROOT)}")
    from collections import Counter
    print(dict(Counter((r["spec"], r["section"]) for r in reqs)))
    if a.sheet:
        write_sheet(reqs, Path(a.sheet))
        print("시트:", a.sheet)
    if a.gsheet:
        write_gsheet(reqs, a.gsheet)
        print("구글시트 기록 완료")


if __name__ == "__main__":
    main()
