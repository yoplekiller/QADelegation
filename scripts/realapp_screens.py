"""화면 사전 만들기: 화면 순회(realapp/walkthrough/<app>.json) 실행 결과에서 화면별 글자와 조작 요소를 뽑아
AI 계획 입력 realapp/ai_inputs/<app>_screens.md 로 쓴다.

- 정상 빌드에서 한 번 순회한 결과다. 화면 글자 안의 숫자는 '#'으로 가린다(정상 빌드의 계산값을
  AI가 기대값으로 베끼지 않게). 입력칸 안내 문구(placeholder)·id·버튼 이름은 그대로 둔다(조작에 필요).
- 앱인토스 개발 도구 버튼(AIT)은 뺀다.

사용: python -m qadf realapp run --app EOLMA --plan realapp/walkthrough/eolma.json --variants clean --run-id walk_eolma
      python scripts/realapp_screens.py EOLMA walk_eolma
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEV_TOOL = {"AIT"}


def mask(s: str) -> str:
    return re.sub(r"\d", "#", s)


def control_line(c: dict) -> str | None:
    name = (c.get("name") or "").replace("\n", " ").strip()
    if name in DEV_TOOL:
        return None
    if c["tag"] in ("input", "textarea", "select"):
        bits = [f"{c['tag']}"]
        if c.get("type"):
            bits.append(f"type={c['type']}")
        if c.get("id"):
            bits.append(f"id={c['id']}")
        if c.get("placeholder"):
            bits.append(f"placeholder=\"{c['placeholder']}\"")
        return "- 입력칸 " + " ".join(bits)
    if not name:
        return None
    return f"- {c.get('role') or c['tag']} \"{mask(name)}\""


def build(app: str, run_id: str) -> str:
    ev = ROOT / "runs" / run_id / "variants" / "clean" / "r0" / "evidence"
    plan = json.loads((ROOT / "realapp" / "walkthrough" / f"{app.lower()}.json").read_text(encoding="utf-8"))
    out = [f"# 화면 사전 — {app}",
           "",
           "정상 빌드를 한 번 순회하며 기록한 화면별 글자와 조작 요소다. 숫자는 #으로 가렸다.",
           "조작 대상 지정 예: 버튼 {\"role\":\"button\",\"name\":\"<이름>\"}, 입력칸 {\"placeholder\":\"<안내 문구>\"} 또는 "
           "{\"css\":\"input#<id>\"}, 글자 {\"text\":\"<글자>\"}.",
           "버튼 이름에 #(가린 숫자)이 있으면 # 앞부분만 쓰고 \"exact\":false 로 지정한다(예: \"외출 시간\").",
           ""]
    notes = plan.get("screen_notes", {})
    seen = set()
    for t in plan["tests"]:
        d = json.loads((ev / f"{t['id']}.json").read_text(encoding="utf-8"))
        for entry in d["log"]:
            if entry["action"] != "ui.page" or entry["save"] in seen:
                continue
            seen.add(entry["save"])
            lines = [mask(x.strip()) for x in entry["text"].splitlines() if x.strip() and x.strip() not in DEV_TOOL]
            ctrls = [c for c in (control_line(c) for c in entry["controls"]) if c]
            out += [f"## {entry['save']}", "", "화면 글자:", "", "```", *lines, "```", "", "조작 요소:", "",
                    *dict.fromkeys(ctrls), ""]
            if entry["save"] in notes:
                out += [f"조작 메모: {notes[entry['save']]}", ""]
    return "\n".join(out)


def main():
    app, run_id = sys.argv[1].upper(), sys.argv[2]
    md = build(app, run_id)
    p = ROOT / "realapp" / "ai_inputs" / f"{app.lower()}_screens.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(md, encoding="utf-8", newline="\n")
    print(f"{p.relative_to(ROOT)}: {len(md)}자")


if __name__ == "__main__":
    main()
