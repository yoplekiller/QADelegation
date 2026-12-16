"""Holdout2 Oracle 확인 — prereg §4: clean 3/3 통과 + 결함 3/3 실패일 때만 '관측됨'으로 채택."""
from __future__ import annotations

import importlib.util
import json
import traceback

from . import ROOT
from .runner import SutServer

ORACLE_DIR = ROOT / "datasets" / "ground_truth" / "holdout2_oracles"


def load(name: str, oracle_dir=None) -> dict:
    """oracle_dir 기본 holdout2. holdout3 는 datasets/ground_truth/holdout3_oracles."""
    import sys
    d = oracle_dir or ORACLE_DIR
    if str(d) not in sys.path:
        sys.path.insert(0, str(d))
    spec = importlib.util.spec_from_file_location(name, d / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.ORACLES


def run_once(fn, url) -> tuple[bool, str]:
    try:
        fn(url)
        return True, ""
    except Exception as e:
        return False, f"{type(e).__name__}: {str(e)[:200]}" or traceback.format_exc(limit=1)


def check(fid: str, fn, mutant: dict | None = None, repeats: int = 3) -> dict:
    res = {"id": fid, "clean": [], "fault": []}
    for _ in range(repeats):
        with SutServer([]) as s:
            res["clean"].append(run_once(fn, s.url))
        with SutServer([] if mutant else [fid], mutant=mutant) as s:
            res["fault"].append(run_once(fn, s.url))
    cp = sum(ok for ok, _ in res["clean"]); ff = sum(not ok for ok, _ in res["fault"])
    res["clean_pass"], res["fault_fail"] = cp, ff
    res["observed"] = cp == repeats and ff == repeats
    return res
