"""기존 QA 기준선: 앱에 원래 있던 자동 테스트(단위 vitest + e2e playwright)를 정상·결함 빌드에 돌려 탐지 여부를 본다.

- 작업 복사본(~/.qadf_realapp/<KEY>/app)에서만 실행. 원본 앱 폴더는 건드리지 않는다.
- 결함 스위치는 환경변수 VITE_QADF_FAULTS 로 켠다. e2e 는 임시 설정 playwright.qadf.config.ts(포트 고정, 서버 재사용 안 함)를 쓰고 끝나면 지운다.
- 주의(오염): 기존 테스트에는 버그를 고친 뒤 추가한 회귀 테스트가 섞여 있다 → 기존 QA 탐지율은 실제 출시 전보다 높게 나온다.

사용: python scripts/realapp_baseline.py EOLMA [변형 ...]   (기본: clean + real·leak·interp 결함)
산출: runs/baseline_<app>/baseline.json
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qadf.realapp.apps import get_app  # noqa: E402
from qadf.realapp.runner import load_faults  # noqa: E402
from qadf.realapp.workspace import prepare  # noqa: E402

PORTS = {"EOLMA": 5287, "OMIP": 5288, "MGMK": 5289}
CFG = """import base from "./playwright.config";
export default {{ ...base, reporter: [["json"]], retries: 0, workers: 2,
  use: {{ ...(base.use || {{}}), baseURL: "http://localhost:{port}" }},
  webServer: {{ command: "npx vite --config vite.qadf.config.ts --port {port} --strictPort", url: "http://localhost:{port}",
    reuseExistingServer: false, timeout: 60000 }} }};
"""


def npx(args, cwd, env, timeout=900):
    return subprocess.run(["npx", *args], cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, shell=os.name == "nt")


def vitest(cwd, env):
    r = npx(["vitest", "run", "src", "--reporter=json"], cwd, env)
    try:
        d = json.loads(r.stdout[r.stdout.index("{"):])
    except ValueError:
        return {"error": (r.stderr or r.stdout)[-300:]}
    failed = [a["fullName"] for s in d["testResults"] for a in s["assertionResults"] if a["status"] == "failed"]
    return {"total": d["numTotalTests"], "failed": len(failed), "failed_names": failed[:20]}


def e2e(cwd, env, port):
    cfg = Path(cwd) / "playwright.qadf.config.ts"
    cfg.write_text(CFG.format(port=port), encoding="utf-8")
    try:
        r = npx(["playwright", "test", "--config", cfg.name], cwd, env, timeout=1800)
    finally:
        cfg.unlink(missing_ok=True)
    try:
        d = json.loads(r.stdout[r.stdout.index("{"):])
    except ValueError:
        return {"error": (r.stderr or r.stdout)[-300:]}
    names, failed = [], []

    def walk(s, path):
        for sp in s.get("specs", []):
            for t in sp["tests"]:
                st = t["results"][-1]["status"] if t["results"] else "skipped"
                names.append(sp["title"])
                if st not in ("passed", "skipped"):
                    failed.append(f"{path}{sp['title']}")
        for c in s.get("suites", []):
            walk(c, f"{path}{c['title']} > ")
    for s in d["suites"]:
        walk(s, f"{s['title']} > ")
    return {"total": len(names), "failed": len(failed), "failed_names": failed[:20]}


def main():
    key = sys.argv[1].upper()
    app = get_app(key)
    faults = [f for f in load_faults(key) if f.get("set") in ("real", "leak", "interp")]
    variants = sys.argv[2:] or ["clean"] + [f["id"] for f in faults]
    sets = {f["id"]: f["set"] for f in load_faults(key)}
    ws = prepare(app)
    cwd = ws["dir"]
    out = {"app": key, "note": "기존 테스트에 수정 후 추가된 회귀 테스트 포함(오염) → 기존 QA 탐지율 과대", "variants": {}}
    for v in variants:
        env = os.environ | {"VITE_QADF_FAULTS": "" if v == "clean" else v, "CI": ""}
        t0 = time.time()
        u = vitest(cwd, env)
        e = e2e(cwd, env, PORTS[key])
        out["variants"][v] = {"set": sets.get(v, "clean"), "unit": u, "e2e": e, "seconds": round(time.time() - t0, 1)}
        print(f"{v:6} unit 실패 {u.get('failed')}/{u.get('total')}  e2e 실패 {e.get('failed')}/{e.get('total')}  "
              f"{out['variants'][v]['seconds']}초" + (f"  오류 {u.get('error') or e.get('error')}" if 'error' in u or 'error' in e else ""))
    base = out["variants"].get("clean")
    if base:
        bu = set(base["unit"].get("failed_names", []))
        be = set(base["e2e"].get("failed_names", []))
        for v, r in out["variants"].items():
            if v == "clean":
                continue
            new_u = [n for n in r["unit"].get("failed_names", []) if n not in bu]
            new_e = [n for n in r["e2e"].get("failed_names", []) if n not in be]
            r["detected"] = {"unit": bool(new_u), "e2e": bool(new_e), "any": bool(new_u or new_e)}
    p = ROOT / "runs" / f"baseline_{key.lower()}" / "baseline.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(p)


if __name__ == "__main__":
    main()
