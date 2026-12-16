"""Holdout3 G(기계 생성) 결함 선정 — docs/HOLDOUT3_PREREG.md §2 (나머지 규칙은 holdout2 §3 준용).

후보 = 고정 SUT 에서 mutation(ROR·CRP·LCR·UOI·AOR) + mutation2(SDL·RVR·VAR·CRL·ARG) 전체를 다시 추출,
(start, end, replacement) 같은 것은 하나로. 결정적 순서 → random.Random(20261216).shuffle → 앞에서부터.
제외: §3-1#1 결함 스위치 코드(holdout2·holdout3 I 삽입 줄 포함) / #3 기존 변형(mut-v1 80 + holdout2 G 20)과
같은 위치·같은 바뀐 값 / 연산자 상한 5. Oracle(#2)·#4(holdout3 I 와 같은 동작)·#5 는 Oracle 단계에서.
"""
from __future__ import annotations

import random
import subprocess

import yaml

from . import ROOT
from .holdout2 import fault_switch_lines, fault_switch_spans, inserted_lines
from .mutation import generate as gen1
from .mutation2 import candidates as gen2

SEED = 20261216
PER_OP_CAP = 5
H3_INSERT_BASE = "f921052"   # holdout3 I 삽입 직전 커밋


def h3_inserted_lines() -> set[int]:
    out = subprocess.run(["git", "diff", "-U0", H3_INSERT_BASE, "--", "sut/app.py"], cwd=ROOT,
                         capture_output=True, text=True, encoding="utf-8").stdout
    lines = set()
    for ln in out.splitlines():
        if ln.startswith("@@"):
            a, _, n = ln.split("+")[1].split(" ")[0].partition(",")
            n = int(n) if n else 1
            lines |= set(range(int(a), int(a) + n))
    return lines


def all_candidates() -> list[dict]:
    seen, out = set(), []
    for g in list(gen1()) + list(gen2()):
        k = (g.start, g.end, g.replacement)
        if k in seen:
            continue
        seen.add(k)
        out.append({"op": g.op, "func": g.func, "line": g.line, "start": g.start, "end": g.end,
                    "original": g.original, "replacement": g.replacement, "context": g.context})
    out.sort(key=lambda r: (r["start"], r["end"], r["op"], r["replacement"]))
    return out


def candidates_in_order() -> list[dict]:
    muts = yaml.safe_load((ROOT / "datasets" / "ground_truth" / "mutants.yaml").read_text(encoding="utf-8"))["mutants"]
    existing = {(m["start"], m["end"], m["replacement"]) for m in muts}
    skip = inserted_lines() | h3_inserted_lines() | fault_switch_lines()
    spans = fault_switch_spans()
    c = all_candidates()
    random.Random(SEED).shuffle(c)
    cnt = {}
    for r in c:
        why = None
        if (any(l in skip for l in range(r["line"], r["line"] + r["original"].count("\n") + 1))
                or any(a <= r["start"] and r["end"] <= b for a, b in spans)):
            why = "§3-1#1 결함 스위치 코드"
        elif (r["start"], r["end"], r["replacement"]) in existing:
            why = "§3-1#3 기존 변형과 동일"
        elif cnt.get(r["op"], 0) >= PER_OP_CAP:
            why = "연산자 상한"
        r["skip"] = why
        if not why:
            cnt[r["op"]] = cnt.get(r["op"], 0) + 1
    return c
