"""A3 변형 결함(dev 세트) — TS 소스에 '연산자 한 곳만 바꾼' 변형을 결함 스위치로 넣는다.

후보 찾기는 ts_mutants.cjs(TypeScript AST, 앱 작업 폴더의 typescript 사용).
스위치 형태: `원래식` → `(qadfFault("D07") ? (바꾼식) : (원래식))`. 스위치를 끄면 원래 코드와 같다.
겹치는 위치(바깥 식 안에 안쪽 식)는 안쪽부터 감싸서, 바깥 변형을 켜도 안쪽은 원래대로 동작한다.

정답 확인(verify): 변형마다 앱 자체 단위 테스트(vitest)를 스위치를 켜고 돌려, 하나라도 실패하면
'관측 가능'으로 본다. 통과하면 '동등 변형 또는 관측 불가'로 dev 세트에서 뺀다.
이 파일은 결함 위치를 알고 있으므로 AI 쪽(qadf/agents, prompts)에서 읽지 않는다.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find(app_dir: Path, files: list[str]) -> list[dict]:
    r = subprocess.run(["node", str(HERE / "ts_mutants.cjs"), str(app_dir), *files],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(r.stdout)


def select(cands: list[dict], app_dir: Path) -> list[dict]:
    """기존 결함 스위치가 있는 줄은 빼고, 같은 위치·같은 결과의 중복을 없앤 뒤 D01.. 번호를 붙인다."""
    keep, seen = [], set()
    for c in cands:
        line = (app_dir / c["file"]).read_bytes().decode("utf-8").split("\n")[c["line"] - 1]
        if "qadfFault" in line:
            continue
        key = (c["file"], c["start"], c["end"], c["mutated"])
        if key in seen:
            continue
        seen.add(key)
        keep.append(c)
    keep.sort(key=lambda c: (c["file"], c["start"], -c["end"]))
    for i, c in enumerate(keep, 1):
        c["id"] = f"D{i:02d}"
    return keep


def _mutated_text(c: dict, cur: str) -> str:
    """현재(안쪽이 이미 감싸진) 글자에서 바꾼 식을 만든다."""
    if c["op"] == "CRP":
        return c["mutated"]
    if c["op"] == "UOI":
        assert cur.startswith("!")
        return f"Boolean({cur[1:]})"
    # 이항 연산자: 원래 식의 연산자 위치를 기준으로 바꾼다(안쪽이 감싸지면 그만큼 밀린다)
    i = c["_op_at"]
    assert cur[i:i + len(c["from"])] == c["from"], (c["id"], cur[i:i + 8], c["from"])
    return cur[:i] + c["to"] + cur[i + len(c["from"]):]


def apply(app_dir: Path, muts: list[dict]) -> dict[str, str]:
    """스위치를 넣은 파일 내용을 돌려준다(파일에 쓰지는 않음)."""
    out: dict[str, str] = {}
    for f in sorted({m["file"] for m in muts}):
        s = (app_dir / f).read_bytes().decode("utf-8")
        ms = [dict(m) for m in muts if m["file"] == f]
        for m in ms:
            assert s[m["start"]:m["end"]] == m["orig"], (m["id"], m["orig"][:40])
            if m["op"] in ("ROR", "AOR", "LCR"):
                m["_op_at"] = m["op_at"]   # 식 시작 기준 연산자 위치(ts_mutants.cjs)
        # 짧은(안쪽) 것부터 감싼다
        for m in sorted(ms, key=lambda m: m["end"] - m["start"]):
            cur = s[m["start"]:m["end"]]
            new = f'(qadfFault("{m["id"]}") ? ({_mutated_text(m, cur)}) : ({cur}))'
            delta = len(new) - len(cur)
            s = s[:m["start"]] + new + s[m["end"]:]
            for o in ms:
                if o is m:
                    continue
                if o["start"] <= m["start"] and o["end"] >= m["end"]:   # 바깥 식
                    if o.get("_op_at") is not None and o["start"] + o["_op_at"] >= m["end"]:
                        o["_op_at"] += delta
                    o["end"] += delta
                elif o["start"] >= m["end"]:
                    o["start"] += delta
                    o["end"] += delta
        if 'from "../qadfFaults"' not in s:
            lines = s.split("\n")
            last = max((i for i, l in enumerate(lines) if l.startswith("import ") or l.startswith('} from "')),
                       default=-1)
            lines.insert(last + 1, 'import { qadfFault } from "../qadfFaults";')
            s = "\n".join(lines)
        out[f] = s
    return out


def verify(app_dir: Path, ids: list[str], test_path: str = "src", log=print, timeout_s: int = 180,
           save: Path | None = None) -> dict[str, dict]:
    """변형마다 vitest 를 스위치 켜고 돌린다. 실패한 테스트가 있으면 관측 가능.

    timeout_s 를 넘기면(무한 반복 등) 그 변형은 timeout 으로 기록하고 프로세스 트리를 끝낸다.
    save 를 주면 변형마다 저장하고, 이미 저장된 변형은 건너뛴다(이어서 실행).
    """
    import os
    res = json.loads(save.read_text(encoding="utf-8")) if save and save.exists() else {}
    for mid in ids:
        if mid in res:
            continue
        env = os.environ.copy() | {"VITE_QADF_FAULTS": mid}
        p = subprocess.Popen("npx vitest run " + test_path + " --reporter=json", cwd=app_dir, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                             errors="replace", shell=True)
        try:
            out, _ = p.communicate(timeout=timeout_s)
            timed_out = False
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"] if os.name == "nt" else ["kill", "-9", str(p.pid)],
                           capture_output=True)
            out, _ = p.communicate()
            timed_out = True
        try:
            j = json.loads(out[out.index("{"):])
            failed = [a["title"] for t in j["testResults"] for a in t["assertionResults"] if a["status"] == "failed"]
            ok = True
        except Exception:
            failed, ok = [], False
        res[mid] = {"killed": bool(failed), "n_failed": len(failed), "failed_tests": failed[:5],
                    "run_ok": ok, "exit": p.returncode, "timeout": timed_out}
        if save:
            save.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        log(f"  {mid}: {'관측' if failed else '통과(관측 안 됨)'} {len(failed)}")
    return res
