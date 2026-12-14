"""테스트케이스 내보내기 (명세 §7 §10 §11 §28).

- 전체 TC (필수 21개 필드)
- AI 전용 TC (L1·L2), 사람 필수 검증 TC (L3·L4), 사람 표본 검증 TC (L2 중 무작위 표본, 필수와 별도)
- 사람 전용 TC: 블라인드 모드(기본)는 AI 판정·결함 발견 결과·미탐 이력을 숨긴다 → 독립 검증
- 탐색적 테스트 결함 등록 시트(TC 범위 밖 결함)
형식: CSV(시트별) + Excel 1개(시트 여러 개, 결과 칸 P/F/N-A/N/T 드롭다운)
"""

from __future__ import annotations

import csv
import json
import random
from collections import Counter
from pathlib import Path

from ..evaluate.metrics import load_req_meta

TC_FIELDS = ["TC ID", "REQ ID", "기능명", "테스트 목적", "사전 조건", "테스트 데이터", "테스트 절차", "기대 결과",
             "실제 결과", "중요도", "위험도", "테스트 유형", "자동화 가능 여부", "AI 위임 Level", "사람 검증 필요 여부",
             "사람 검증 필요 사유", "검증 방법", "필요한 증빙", "권장 반복 횟수", "실행 결과", "결함 ID"]
HUMAN_FIELDS = ["TC ID", "REQ ID", "기능명", "테스트 목적", "검증 우선순위", "테스트 절차", "기대 결과", "세부 확인 항목",
                "사용자 관점 확인 항목", "과거 미탐 원인", "사람 검증 필요 사유", "예상 검증 시간(분, 가정)",
                "검증 결과", "추가 발견 결함", "실제 걸린 시간(분)", "메모"]
EXPLORE_FIELDS = ["발견 ID", "관련 REQ ID(없으면 비움)", "TC 범위 밖 여부(Y/N)", "재현 절차", "기대 결과", "실제 결과",
                  "심각도(low/medium/high/critical)", "증빙(스크린샷 경로 등)", "발견자", "발견 일시"]
RESULT_CHOICES = ["P", "F", "N/A", "N/T"]

USER_VIEW = {  # 영역별 '사람이 보는' 관점(AI 가 놓치기 쉬운 것). 요구사항 영역 키 기준
    "ui_text": "문구가 잘리지 않고 자연스러운지, 다른 요소에 가려지지 않는지",
    "usability": "처음 보는 사용자가 망설임 없이 다음 행동을 찾는지",
    "browser_env": "브라우저·화면 크기별로 레이아웃이 깨지지 않는지",
    "payment": "화면에 보이는 금액·영수증·환불액이 실제 청구와 같은지, 이중 결제 느낌이 없는지",
    "calculation": "할인·배송비가 화면 문구(예: 무료배송 기준)와 실제 금액이 일치하는지",
    "boundary": "경계 금액·수량을 직접 입력해 표시와 계산이 정책 문구와 맞는지",
    "access_control": "다른 계정으로 바꿔 URL·ID를 직접 바꿔 넣어도 남의 정보가 안 보이는지",
    "auth": "잠금·오류 메시지가 이유를 알 수 있게 나오는지, 비밀번호가 노출되지 않는지",
    "session": "로그아웃·만료 후 뒤로가기·새로고침으로 다시 들어가지지 않는지",
    "state_transition": "주문 상태가 화면마다 같은 이름으로 보이는지, 불가능한 버튼이 노출되지 않는지",
    "network": "느린·끊긴 네트워크에서 안내 문구와 재시도가 사용자에게 이해되는지",
    "data_integrity": "주문·취소 후 재고·내역 화면이 서로 맞는지",
    "duplicate_request": "버튼 연타·새로고침 시 주문이 두 번 생기지 않는지",
}


def _short(v, n=80) -> str:
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return s if len(s) <= n else s[: n - 1] + "…"


def describe_steps(test: dict) -> tuple[list[str], list[str], list[str], list[str]]:
    """(사전조건, 데이터, 절차, 기대결과) 사람이 읽는 문장으로."""
    pre, data, proc, exp = [], [], [], []
    for s in test.get("steps", []):
        a = s.get("action")
        if a == "login":
            line = f"{s.get('email')} 로그인"
            (pre if not proc else proc).append(line)
            data.append(f"계정 {s.get('email')}")
        elif a == "http":
            body = f" {_short(s['json'])}" if "json" in s else ""
            prm = f" ?{_short(s['params'])}" if "params" in s else ""
            line = f"{s.get('method')} {s.get('path')}{prm}{body}"
            (pre if s.get("precondition") else proc).append(line)
            if "json" in s:
                data.append(_short(s["json"]))
        elif a == "clock":
            proc.append(f"서버 시계 {s.get('seconds')}초 앞으로")
        elif a == "carrier":
            proc.append(f"택배사 응답 설정 delay={s.get('delay')} fail={s.get('fail')}")
        elif a == "browser":
            proc.append(f"브라우저({s.get('engine', 'chromium')}) {s.get('path', '')} 열기")
        elif a == "assert":
            op = s.get("kind", "") + (f" {s['op']}" if s.get("op") else "")
            exp.append(f"{s.get('target')} {op} {_short(s.get('expected'))}")
        elif a == "judge":
            exp.append(f"[주관 판정] {s.get('question', '')}")
    return pre, data, proc, exp


def _types(test) -> str:
    acts = {s.get("action") for s in test.get("steps", [])}
    t = []
    if "http" in acts:
        t.append("API")
    if "browser" in acts:
        t.append("UI/브라우저")
    if "judge" in acts:
        t.append("주관 판정")
    if acts & {"clock", "carrier"}:
        t.append("환경 조작")
    return "+".join(t) or "-"


def _risk(meta: dict) -> str:
    imp = meta.get("impact", "medium")
    if meta.get("security") or imp == "critical":
        return "높음"
    return {"high": "높음", "medium": "중간", "low": "낮음"}.get(imp, "중간")


def _majority_clean(rows, tid):
    sts = [r for r in rows if r["variant"] == "clean" and r["test_id"] == tid]
    if not sts:
        return "NOT_RUN", ""
    cnt = Counter(r["status"] for r in sts)
    st = cnt.most_common(1)[0][0]
    reason = next((r.get("reason", "") for r in sts if r["status"] == st), "")
    first_fail = any(r["status"] == "FAIL" for r in sts) and st != "FAIL"
    return st + (" (반복 중 FAIL 이력 있음)" if first_fail else ""), reason


def build_rows(tests: dict, classes: list[dict], ev: dict, cfg: dict, systematic: dict | None) -> list[dict]:
    meta = load_req_meta()
    rows = ev["_rows"]
    cls = {c["test_id"]: c for c in classes}
    rep_cfg = cfg.get("tc_export", {}).get("repeats", {"L1": 1, "L2": 3, "L3": 3, "L4": 1, "unstable": 5})
    out = []
    for tid, t in tests.items():
        c = cls.get(tid, {})
        ms = [meta.get(q, {}) for q in t["requirement_ids"]]
        m0 = max(ms, key=lambda m: ["low", "medium", "high", "critical"].index(m.get("impact", "medium"))) if ms else {}
        pre, data, proc, exp = describe_steps(t)
        n_assert = sum(s.get("action") == "assert" for s in t["steps"])
        n_judge = sum(s.get("action") == "judge" for s in t["steps"])
        st, reason = _majority_clean(rows, tid)
        lv = c.get("level", 4)
        unstable = (ev.get("per_test_consistency", {}).get(tid, 1.0) or 1.0) < 1.0
        human = lv >= 3
        ev_need = ["API 응답 본문"] if "API" in _types(t) else []
        if "UI" in _types(t):
            ev_need.append("스크린샷·화면 텍스트")
        if n_judge:
            ev_need.append("판정 근거 문장")
        out.append({
            "TC ID": tid, "REQ ID": " ".join(t["requirement_ids"]),
            "기능명": m0.get("area", t.get("area", "")), "테스트 목적": t.get("title", ""),
            "사전 조건": "\n".join(pre) or "-", "테스트 데이터": "\n".join(data) or "-",
            "테스트 절차": "\n".join(f"{i}. {p}" for i, p in enumerate(proc, 1)) or "-",
            "기대 결과": "\n".join(exp) or "(Assertion 없음)",
            "실제 결과": reason or ("기대 결과와 일치" if st.startswith("PASS") else "-"),
            "중요도": m0.get("impact", "medium"), "위험도": _risk(m0), "테스트 유형": _types(t),
            "자동화 가능 여부": "Y" if n_assert and not n_judge else ("부분" if n_assert else "N"),
            "AI 위임 Level": c.get("level_name", "-"),
            "사람 검증 필요 여부": "필수" if human else ("표본" if lv == 2 else "불필요"),
            "사람 검증 필요 사유": c.get("human_intervention_reason") or "-",
            "검증 방법": "코드 Assertion" if n_assert and not n_judge else ("LLM/사람 주관 판정" if n_judge else "사람"),
            "필요한 증빙": ", ".join(ev_need) or "-",
            "권장 반복 횟수": rep_cfg["unstable"] if unstable else rep_cfg.get(f"L{lv}", 3),
            "실행 결과": f"AI {st}" + (" / 사람 HUMAN_REVIEW_PENDING" if human else ""),
            "결함 ID": "",
            "_level": lv, "_area": m0.get("area", ""), "_impact": m0.get("impact", "medium"),
            "_reqs": t["requirement_ids"], "_exp": exp, "_proc": proc,
        })
    return sorted(out, key=lambda r: (-r["_level"], r["TC ID"]))


def human_rows(base: list[dict], systematic: dict | None, cfg: dict, blind: bool, sample_ids: set[str]) -> list[dict]:
    minutes = cfg["experiment"]["assumed_human_minutes_per_test"]
    causes = {}
    for mc in (systematic or {}).get("miss_causes", []):
        for q in mc["requirement_ids"]:
            causes.setdefault(q, set()).add(mc["cause"])
    pri = {4: "P1", 3: "P1"}
    out = []
    for r in base:
        if r["_level"] < 3 and r["TC ID"] not in sample_ids:
            continue
        mandatory = r["_level"] >= 3
        past = sorted({c for q in r["_reqs"] for c in causes.get(q, set())})
        out.append({
            "TC ID": r["TC ID"], "REQ ID": r["REQ ID"], "기능명": r["기능명"], "테스트 목적": r["테스트 목적"],
            "검증 우선순위": (pri.get(r["_level"], "P2") if r["_impact"] in ("high", "critical") else "P2")
                         if mandatory else "P3(표본)",
            "테스트 절차": r["테스트 절차"], "기대 결과": r["기대 결과"],
            "세부 확인 항목": "\n".join(f"- {e}" for e in r["_exp"]) or "-",
            "사용자 관점 확인 항목": USER_VIEW.get(r["_area"], "요구사항 문장과 실제 화면·응답이 사용자 입장에서 같은 뜻인지"),
            "과거 미탐 원인": ("(독립 검증 실험 중 숨김)" if blind else (", ".join(past) or "없음")),
            "사람 검증 필요 사유": r["사람 검증 필요 사유"] if mandatory else "무작위 표본 검증 대상",
            "예상 검증 시간(분, 가정)": minutes,
            "검증 결과": "", "추가 발견 결함": "", "실제 걸린 시간(분)": "", "메모": "",
            "_mandatory": mandatory,
        })
    return out


def write_tc_exports(out: Path, tests: dict, classes: list[dict], ev: dict, cfg: dict,
                     systematic: dict | None, blind: bool = True) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    base = build_rows(tests, classes, ev, cfg, systematic)
    ratio = cfg["experiment"]["policy_l2_sample_ratio"]
    l2 = sorted(r["TC ID"] for r in base if r["_level"] == 2)
    rng = random.Random(cfg["experiment"]["seed"])
    k = min(len(l2), max(1, round(len(l2) * ratio))) if l2 else 0
    sample_ids = set(rng.sample(l2, k)) if k else set()
    hum = human_rows(base, systematic, cfg, blind, sample_ids)

    sheets = {
        "전체TC": (TC_FIELDS, base),
        "AI전용TC": (TC_FIELDS, [r for r in base if r["_level"] <= 2]),
        "사람필수TC": (HUMAN_FIELDS, [r for r in hum if r["_mandatory"]]),
        "사람표본TC": (HUMAN_FIELDS, [r for r in hum if not r["_mandatory"]]),
        "탐색결함등록": (EXPLORE_FIELDS, []),
    }
    files = []
    for name, (fields, rows) in sheets.items():
        p = out / f"tc_{name}.csv"
        with p.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        files.append(p)

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.worksheet.datavalidation import DataValidation
    except ImportError:
        return files
    wb = Workbook()
    wb.remove(wb.active)
    for name, (fields, rows) in sheets.items():
        ws = wb.create_sheet(name)
        ws.append(fields)
        for r in rows:
            ws.append([r.get(f, "") for f in fields])
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="EEF0F6")
        for row in ws.iter_rows():
            for cell in row:
                cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        for i, f in enumerate(fields, 1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = 14 if len(f) < 8 else 24
        ws.freeze_panes = "B2"
        if "검증 결과" in fields:
            col = ws.cell(1, fields.index("검증 결과") + 1).column_letter
            dv = DataValidation(type="list", formula1='"' + ",".join(RESULT_CHOICES) + '"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{col}2:{col}{max(2, len(rows) + 200)}")
    p = out / "testcases.xlsx"
    wb.save(p)
    files.append(p)
    meta = {"blind": blind, "human_sample_ratio_of_L2": ratio, "seed": cfg["experiment"]["seed"],
            "mandatory": sum(r["_mandatory"] for r in hum), "sampled": len(sample_ids),
            "note": "필수 검증 대상은 목표 비율을 넘어도 제거하지 않는다(§10). 표본은 필수와 별도."}
    p = out / "tc_export_meta.json"
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    files.append(p)
    return files
