"""실험 하네스(평가자 쪽). AI 역할이 아니다.

변형(variant)마다 테스트 대상 서버를 새로 띄운다: clean(결함 없음) + 결함 1개씩 켠 버전.
AI 실행기는 서버 주소만 받는다. 어떤 결함이 켜졌는지는 manifest(평가자 전용)에만 적힌다.
"""

from __future__ import annotations

import copy
import json
import os
import platform
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import yaml

from . import ROOT, __version__, dsl, guard
from .agents import reviewer
from .agents.executor import Executor

GT_PATH = ROOT / "datasets" / "ground_truth" / "faults.yaml"


def load_faults() -> list[dict]:
    return yaml.safe_load(GT_PATH.read_text(encoding="utf-8"))["faults"]


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class SutServer:
    def __init__(self, faults: list[str]):
        self.faults = faults
        self.port = free_port()
        self.proc = None

    def __enter__(self):
        env = os.environ.copy() | {"QADF_FAULTS": ",".join(self.faults)}
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "sut.app:app", "--port", str(self.port), "--log-level", "warning"],
            cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                if httpx.get(f"{self.url}/health", timeout=1).status_code == 200:
                    return self
            except httpx.TransportError:
                time.sleep(0.1)
        self.__exit__()
        raise RuntimeError("테스트 대상 서버 기동 실패")

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def __exit__(self, *a):
        if self.proc:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()


def git_sha() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, timeout=5).stdout.strip() or None
    except Exception:
        return None


def run_experiment(plan: dict, split: str, repeats: int, run_dir: Path, judge=None,
                   variants: list[str] | None = None, log=print) -> dict:
    faults = [f for f in load_faults() if split == "all" or f["split"] == split]
    variant_ids = ["clean"] + [f["id"] for f in faults]
    if variants:
        variant_ids = [v for v in variant_ids if v in variants]
    locked_tests = copy.deepcopy(plan["tests"])
    locked_hash = dsl.plan_hash({"tests": locked_tests})
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    manifest = {
        "run_id": run_dir.name, "qadf_version": __version__, "git_sha": git_sha(),
        "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "split": split, "repeats": repeats,
        "variants": variant_ids, "plan_meta": plan.get("meta", {}), "plan_sha256": locked_hash,
        "n_tests": len(locked_tests), "rejected_tests": plan.get("rejected", []),
        "skipped_requirements": plan.get("skipped", []),
        "judge": None if judge is None else {"provider": judge.name, "model": judge.model, "is_mock": judge.is_mock},
        "environment": {"python": platform.python_version(), "os": platform.platform()},
        "is_mock": bool(plan.get("meta", {}).get("is_mock")) or bool(judge and judge.is_mock),
    }
    t_run = time.time()
    all_violations = []
    for v in variant_ids:
        fault_ids = [] if v == "clean" else [v]
        with SutServer(fault_ids) as sut:
            for k in range(repeats):
                out_dir = run_dir / "variants" / v / f"r{k}"
                ex = Executor(base_url=sut.url, evidence_dir=out_dir / "evidence", judge=judge)
                t0 = time.time()
                try:
                    results = ex.run_plan(plan["tests"])
                finally:
                    ex.close()
                elapsed = round(time.time() - t0, 2)
                reviews = {}
                for t in locked_tests:
                    res = next((r for r in results if r["test_id"] == t["id"]), None)
                    if res:
                        rv = reviewer.recompute(t, Path(res["evidence_file"]))
                        reviews[t["id"]] = rv
                        res["review_verdict"] = rv["verdict"]
                        res["evidence_agrees"] = reviewer.agree(res["status"], rv)
                violations = guard.check(locked_tests, locked_hash, plan["tests"], results, reviews)
                all_violations += [x | {"variant": v, "repeat": k} for x in violations]
                (out_dir / "results.json").write_text(json.dumps(
                    {"variant": v, "repeat": k, "elapsed_s": elapsed, "results": results,
                     "violations": violations}, ensure_ascii=False, indent=1), encoding="utf-8")
                counts = {s: sum(r["status"] == s for r in results) for s in
                          ("PASS", "FAIL", "BLOCKED", "NOT_RUN", "INCONCLUSIVE")}
                log(f"  {v:6} r{k}  {elapsed:6.1f}s  " + " ".join(f"{s}={n}" for s, n in counts.items() if n))
    manifest["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    manifest["elapsed_s"] = round(time.time() - t_run, 1)
    manifest["violations"] = all_violations
    (run_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest
