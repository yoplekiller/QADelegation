"""실제 앱 실행: 변형(clean + 결함 스위치)마다 서버를 띄워 계획을 돌린다.

결과 폴더 구조·results.json·manifest 형식은 쇼핑몰 runner 와 같다(집계 코드 재사용).
결함 목록은 realapp/faults/<key>.json ({"faults":[{id, title, leak, ...}]}).
"""

from __future__ import annotations

import copy
import json
import platform
import time
from pathlib import Path

from .. import __version__, dsl, guard
from ..agents import reviewer
from ..runner import git_sha
from .apps import REALAPP_DIR, get_app
from .executor import UIExecutor
from .workspace import AppServer, prepare


def load_faults(app_key: str) -> list[dict]:
    """실제 버그(<key>.json) + 연산자 변형 dev 세트(<key>_dev.json, 있으면). 각 결함의 set 으로 구분."""
    out = []
    for name in (f"{app_key.lower()}.json", f"{app_key.lower()}_dev.json"):
        p = REALAPP_DIR / "faults" / name
        if p.exists():
            out += json.loads(p.read_text(encoding="utf-8"))["faults"]
    return out


def run_realapp(plan: dict, app_key: str, run_dir: Path, variants: list[str] | None = None,
                repeats: int = 1, judge=None, log=print) -> dict:
    app = get_app(app_key)
    tests, problems = dsl.validate_plan(plan, ui=True)
    faults = load_faults(app.key)
    variant_ids = ["clean"] + [f["id"] for f in faults]
    if variants:
        unknown = [v for v in variants if v not in variant_ids]
        if unknown:
            raise SystemExit(f"등록 안 된 변형: {unknown}")
        variant_ids = [v for v in variant_ids if v in variants]
    else:   # 기본: 정상 + 실제 버그. 채택 제외·dev 변형은 이름을 적어야 실행
        skip = {f["id"] for f in faults if f.get("set") in ("excluded", "dev")}
        variant_ids = [v for v in variant_ids if v not in skip]
    ws = prepare(app)
    locked = copy.deepcopy(tests)
    locked_hash = dsl.plan_hash({"tests": locked})
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    manifest = {
        "run_id": run_dir.name, "qadf_version": __version__, "git_sha": git_sha(), "kind": "realapp",
        "app": app.key, "app_fingerprint": ws["fingerprint"], "patch_sha": ws["patch_sha"],
        "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "repeats": repeats, "variants": variant_ids,
        "plan_meta": plan.get("meta", {}), "plan_sha256": locked_hash, "n_tests": len(locked),
        "rejected_tests": problems + plan.get("rejected", []),
        "judge": None if judge is None else {"provider": judge.name, "model": judge.model, "is_mock": judge.is_mock},
        "environment": {"python": platform.python_version(), "os": platform.platform()},
        "is_mock": bool(plan.get("meta", {}).get("is_mock")),
    }
    t_run = time.time()
    all_violations = []
    for v in variant_ids:
        with AppServer(app, Path(ws["dir"]), [] if v == "clean" else [v]) as srv:
            for k in range(repeats):
                out_dir = run_dir / "variants" / v / f"r{k}"
                ex = UIExecutor(app=app, base_url=srv.url, evidence_dir=out_dir / "evidence", judge=judge)
                t0 = time.time()
                try:
                    ex.warmup()
                    run_tests = copy.deepcopy(locked)
                    results = ex.run_plan(run_tests)
                finally:
                    ex.close()
                elapsed = round(time.time() - t0, 2)
                reviews = {}
                for t in locked:
                    res = next((r for r in results if r["test_id"] == t["id"]), None)
                    if res:
                        rv = reviewer.recompute(t, Path(res["evidence_file"]))
                        reviews[t["id"]] = rv
                        res["review_verdict"] = rv["verdict"]
                        res["evidence_agrees"] = reviewer.agree(res["status"], rv)
                violations = guard.check(locked, locked_hash, run_tests, results, reviews)
                all_violations += [x | {"variant": v, "repeat": k} for x in violations]
                (out_dir / "results.json").write_text(json.dumps(
                    {"variant": v, "repeat": k, "elapsed_s": elapsed, "results": results,
                     "violations": violations}, ensure_ascii=False, indent=1), encoding="utf-8")
                counts = {s: sum(r["status"] == s for r in results) for s in
                          ("PASS", "FAIL", "BLOCKED", "NOT_RUN", "INCONCLUSIVE")}
                log(f"  {v:8} r{k}  {elapsed:6.1f}s  " + " ".join(f"{s}={n}" for s, n in counts.items() if n))
    manifest["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    manifest["elapsed_s"] = round(time.time() - t_run, 1)
    manifest["violations"] = all_violations
    (run_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest
