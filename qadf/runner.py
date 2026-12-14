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
MUTANTS_PATH = ROOT / "datasets" / "ground_truth" / "mutants.yaml"
MUTANT_SRC_DIR = ROOT / "runs" / "_mutant_src"


def load_mutants(verified_only: bool = True) -> list[dict]:
    if not MUTANTS_PATH.exists():
        return []
    data = yaml.safe_load(MUTANTS_PATH.read_text(encoding="utf-8"))
    from .mutation import source_sha
    if data.get("source_sha") != source_sha():
        raise RuntimeError("sut/app.py 가 mutants.yaml 생성 이후 바뀜 — `qadf mutants generate` + `verify` 다시 실행 필요")
    ms = data["mutants"]
    return [m for m in ms if m.get("verified")] if verified_only else ms


def load_faults(fault_set: str = "all") -> list[dict]:
    """fault_set: hand(수작업 결함) | mutation(검증된 변형) | all"""
    hand = yaml.safe_load(GT_PATH.read_text(encoding="utf-8"))["faults"]
    for f in hand:
        f.setdefault("source", "hand")
        f.setdefault("defect_id", f["id"])
        f.setdefault("defect_family_id", f"HAND-{f['id']}")
        f.setdefault("feature_category", f.get("area"))
        f.setdefault("root_cause_type", f.get("type"))
        f.setdefault("dataset_version", "hand-v1")
        f.setdefault("observability", "DESIGNED")
        f.setdefault("ground_truth_source", "manual_injection")
    if fault_set == "hand":
        return hand
    muts = load_mutants()
    return muts if fault_set == "mutation" else hand + muts


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class SutServer:
    def __init__(self, faults: list[str], mutant: dict | None = None):
        self.faults = faults
        self.mutant = mutant
        self.port = free_port()
        self.proc = None

    def __enter__(self):
        env = os.environ.copy() | {"QADF_FAULTS": ",".join(self.faults)}
        if self.mutant:
            from .mutation import write_mutant_app
            app_dir = write_mutant_app(self.mutant, MUTANT_SRC_DIR)
            target = ["mutant_app:app", "--app-dir", str(app_dir)]
        else:
            target = ["sut.app:app"]
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", *target, "--port", str(self.port), "--log-level", "warning"],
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
                   variants: list[str] | None = None, log=print, fault_set: str = "all",
                   include_unverified_mutants: bool = False, data_seed: int | None = None,
                   extra_variants: list[dict] | None = None) -> dict:
    """data_seed: 반복 유형 B — 반복 k 마다 seed=data_seed+k 로 입력 데이터 동치 치환(datavary).
    extra_variants: 반복 유형 E — 여러 변형을 합친 '릴리스' 변형({id, components:[변형...], ...})."""
    pool = load_faults(fault_set)
    if include_unverified_mutants:          # 정답 검증 단계 전용
        pool = [f for f in pool if f.get("source") != "mutation"] + load_mutants(verified_only=False)
    faults = [f for f in pool if split == "all" or f.get("split") == split]
    by_id = {f["id"]: f for f in faults}
    for ev in (extra_variants or []):
        faults.append(ev)
        by_id[ev["id"]] = ev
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
        "variants": variant_ids, "fault_set": fault_set, "plan_meta": plan.get("meta", {}), "plan_sha256": locked_hash,
        "n_tests": len(locked_tests), "rejected_tests": plan.get("rejected", []),
        "skipped_requirements": plan.get("skipped", []),
        "judge": None if judge is None else {"provider": judge.name, "model": judge.model, "is_mock": judge.is_mock},
        "environment": {"python": platform.python_version(), "os": platform.platform()},
        "is_mock": bool(plan.get("meta", {}).get("is_mock")) or bool(judge and judge.is_mock),
        "repeat_type": "B" if data_seed is not None else ("E" if extra_variants else "A"),
        "data_seed": data_seed,
    }
    vary_logs = {}
    tests_by_repeat = {}
    for k in range(repeats):
        if data_seed is None:
            tests_by_repeat[k] = (locked_tests, locked_hash)
        else:
            from .datavary import vary_plan
            vt, lg = vary_plan(locked_tests, data_seed + k)
            tests_by_repeat[k] = (vt, lg["plan_sha256"])
            vary_logs[k] = lg
    if vary_logs:
        manifest["data_variation"] = {str(k): {kk: v for kk, v in lg.items()} for k, lg in vary_logs.items()}
    t_run = time.time()
    all_violations = []
    for v in variant_ids:
        f = by_id.get(v)
        is_mut = bool(f and f.get("source") in ("mutation", "release"))
        fault_ids = [] if v == "clean" or is_mut else [v]
        with SutServer(fault_ids, mutant=f if is_mut else None) as sut:
            for k in range(repeats):
                k_tests, k_hash = tests_by_repeat[k]
                out_dir = run_dir / "variants" / v / f"r{k}"
                ex = Executor(base_url=sut.url, evidence_dir=out_dir / "evidence", judge=judge)
                t0 = time.time()
                try:
                    run_tests = copy.deepcopy(k_tests)
                    results = ex.run_plan(run_tests)
                finally:
                    ex.close()
                elapsed = round(time.time() - t0, 2)
                reviews = {}
                for t in k_tests:
                    res = next((r for r in results if r["test_id"] == t["id"]), None)
                    if res:
                        rv = reviewer.recompute(t, Path(res["evidence_file"]))
                        reviews[t["id"]] = rv
                        res["review_verdict"] = rv["verdict"]
                        res["evidence_agrees"] = reviewer.agree(res["status"], rv)
                violations = guard.check(k_tests, k_hash, run_tests, results, reviews)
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
