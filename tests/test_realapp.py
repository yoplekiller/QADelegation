"""페이즈 R1: 실제 앱 UI 실행기·작업 폴더. 노드 없이 정적 페이지(tests/fixtures/realapp_static)로 검증."""

import json
import shutil
import difflib
from pathlib import Path

import pytest

from qadf import dsl
from qadf.realapp import apps as apps_mod
from qadf.realapp import executor as ex_mod
from qadf.realapp.apps import AppSpec
from qadf.realapp.executor import UIExecutor, first_number, to_clock
from qadf.realapp.workspace import AppServer, fingerprint, prepare

FIX = Path(__file__).parent / "fixtures" / "realapp_static"


@pytest.fixture
def env(tmp_path, monkeypatch):
    src = tmp_path / "src_app"
    shutil.copytree(FIX, src)
    rdir = tmp_path / "realapp"
    (rdir / "fixtures").mkdir(parents=True)
    (rdir / "fixtures" / "fixed.json").write_text('{"v": 42}', encoding="utf-8")
    (rdir / "patches").mkdir()
    monkeypatch.setattr(apps_mod, "REALAPP_DIR", rdir)
    monkeypatch.setattr(ex_mod, "REALAPP_DIR", rdir)
    monkeypatch.setenv("QADF_REALAPP_WORK", str(tmp_path / "work"))
    monkeypatch.setenv("QADF_APP_DIR_TSTAPP", str(src))
    app = AppSpec("TSTAPP", "정적", "unused", kind="static",
                  routes=(("https://api.example.com/fixed", "fixed.json"),))
    return app, src, rdir, tmp_path


def _run(app, ws_dir, tests, out, faults=()):
    with AppServer(app, Path(ws_dir), list(faults)) as srv:
        ex = UIExecutor(app=app, base_url=srv.url, evidence_dir=out)
        try:
            return {r["test_id"]: r for r in ex.run_plan(tests)}
        finally:
            ex.close()


FLOW = {"id": "T1", "requirement_ids": ["R"], "steps": [
    {"action": "ui.open", "path": "/index.html", "clock": "2026-03-10T12:00"},
    {"action": "ui.fill", "target": {"placeholder": "금액"}, "value": "10000"},
    {"action": "ui.click", "target": {"role": "button", "name": "계산"}},
    {"action": "ui.read", "target": {"css": "#out"}, "save": "out"},
    {"action": "ui.read", "target": {"css": "#today"}, "save": "today"},
    {"action": "ui.read", "target": {"css": "#ext"}, "save": "ext"},
    {"action": "assert", "kind": "eq", "target": "out.number", "expected": 3333},
    {"action": "assert", "kind": "eq", "target": "today.text", "expected": "2026-03-10"},
    {"action": "assert", "kind": "eq", "target": "ext.text", "expected": "ext:42"},
]}


def test_helpers():
    assert to_clock("2026-03-10") == "2026-03-10T09:00:00+09:00"
    assert to_clock("2026-03-10T12:00") == "2026-03-10T12:00:00+09:00"
    assert first_number("예산을 -220,000원 초과") == -220000
    assert first_number("하루 3,333.5원") == 3333.5
    assert first_number(None) is None and first_number("없음") is None


def test_validate_ui_plan_separate_from_shop():
    ok, probs = dsl.validate_plan({"tests": [FLOW]}, ui=True)
    assert len(ok) == 1 and not probs
    ok, probs = dsl.validate_plan({"tests": [FLOW]})            # 쇼핑몰 계획엔 ui.* 금지
    assert not ok and "알 수 없는 action" in probs[0]
    bad = {"id": "B", "requirement_ids": ["R"], "steps": [
        {"action": "http", "path": "/x"}, {"action": "ui.click", "target": {"foo": 1}}]}
    ok, probs = dsl.validate_plan({"tests": [bad]}, ui=True)
    assert not ok and "http" in probs[0] and "target 오류" in probs[0]


def test_prepare_does_not_touch_source_and_reuses(env):
    app, src, _, _ = env
    before = fingerprint(app)
    ws = prepare(app)
    assert not ws["reused"] and Path(ws["dir"], "index.html").exists()
    assert fingerprint(app) == before
    assert prepare(app)["reused"]


def test_clean_flow_pass_clock_and_fixture_route(env, tmp_path):
    app, *_ = env
    ws = prepare(app)
    res = _run(app, ws["dir"], [FLOW], tmp_path / "ev")
    assert res["T1"]["status"] == "PASS", res["T1"]["reason"]
    ev = json.loads(Path(res["T1"]["evidence_file"]).read_text(encoding="utf-8"))
    assert any("blocked.example.org" in u for u in ev["meta"]["blocked_requests"])  # 외부 요청 차단
    assert Path(ev["meta"]["end_screenshot"]).exists()


def test_patch_applied_only_in_workspace(env, tmp_path):
    app, src, rdir, _ = env
    orig = (src / "index.html").read_text(encoding="utf-8")
    changed = orig.replace('"__FAULT__"', '"on"')
    diff = "".join(difflib.unified_diff(orig.splitlines(True), changed.splitlines(True),
                                        "a/index.html", "b/index.html"))
    (rdir / "patches" / "tstapp.diff").write_text(diff, encoding="utf-8")
    ws = prepare(app)
    assert '"on"' in Path(ws["dir"], "index.html").read_text(encoding="utf-8")
    assert '"__FAULT__"' in (src / "index.html").read_text(encoding="utf-8")   # 원본 그대로
    res = _run(app, ws["dir"], [FLOW], tmp_path / "ev")
    assert res["T1"]["status"] == "FAIL" and "out.number" in res["T1"]["reason"]


def test_missing_target_blocked_and_dialog_recorded(env, tmp_path):
    app, *_ = env
    ws = prepare(app)
    tests = [
        {"id": "M", "requirement_ids": ["R"], "steps": [
            {"action": "ui.open", "path": "/index.html"},
            {"action": "ui.click", "target": {"role": "button", "name": "없는버튼"}},
            {"action": "assert", "kind": "eq", "target": "dialogs", "expected": []}]},
        {"id": "D", "requirement_ids": ["R"], "steps": [
            {"action": "ui.open", "path": "/index.html"},
            {"action": "ui.click", "target": {"role": "button", "name": "삭제"}},
            {"action": "ui.read", "target": {"css": "#out"}, "save": "out"},
            {"action": "ui.read", "target": {"text": "절대없는글자"}, "save": "none", "timeout_ms": 300},
            {"action": "assert", "kind": "eq", "target": "dialogs", "expected": ["삭제할까요?"]},
            {"action": "assert", "kind": "eq", "target": "out.text", "expected": "삭제됨"},
            {"action": "assert", "kind": "eq", "target": "none.count", "expected": 0}]},
    ]
    res = _run(app, ws["dir"], tests, tmp_path / "ev")
    assert res["M"]["status"] == "BLOCKED" and "없는버튼" in res["M"]["reason"]
    assert res["D"]["status"] == "PASS", res["D"]["reason"]
