"""UI 단계 실행기(실제 앱용).

테스트 1개 = 새 브라우저 컨텍스트 1개(저장소 비어 있음). 앱인토스 devtools mock 저장소는
새로고침하면 비워지므로, 상태는 화면 흐름으로 만든다(ui.storage 사전 주입은 쓰지 않음).

단계(action):
  ui.open   {path="/", clock?}            페이지 열기. clock = 앱이 보는 현재 시각(KST, 'YYYY-MM-DDTHH:MM[:SS]')
  ui.clock  {set}                          앱 시각 변경(페이지 유지)
  ui.fill   {target, value}                입력
  ui.click  {target}                       클릭
  ui.press  {key, target?}                 키 입력(Enter 등)
  ui.read   {target, save, timeout_ms?}    요소 읽기 → {text, number, count, visible, value}. 없으면 count 0
                                           text 대상에 숫자가 없으면 같은 묶음(부모)에서 라벨 뒤 숫자를 number 로
  ui.page   {save="page"}                  화면 전체 글자 + 스크린샷
  ui.wait   {ms}
  ui.reload / ui.back
  assert / judge                           쇼핑몰 실행기와 같음
target: {role, name?, exact?} | {placeholder} | {label} | {text, exact?} | {css}  (+ nth)

원칙은 쇼핑몰 실행기와 같다: 계획은 읽기 전용, 조작 대상이 없으면 BLOCKED(PASS 금지),
실행기 오류도 BLOCKED. window.confirm 같은 대화상자는 수락하고 문구를 ctx['dialogs']에 남긴다.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .. import dsl
from ..agents.executor import BODY_LIMIT, Blocked
from .apps import REALAPP_DIR, AppSpec

MOBILE = {"width": 390, "height": 844}
# ui.page 가 함께 남기는 화면 조작 요소 목록(버튼 이름·입력칸 안내 문구·id·type). 계획 생성 입력(화면 사전)용
CONTROLS_JS = """() => {
  const vis = (e) => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const out = [];
  for (const e of document.querySelectorAll('button,[role=button],a[href],input,textarea,select')) {
    if (!vis(e)) continue;
    const tag = e.tagName.toLowerCase();
    const item = {tag, role: e.getAttribute('role') || (tag === 'button' ? 'button' : null),
      name: (e.getAttribute('aria-label') || e.innerText || '').trim().slice(0, 40)};
    if (tag === 'input' || tag === 'textarea' || tag === 'select') {
      Object.assign(item, {type: e.getAttribute('type'), placeholder: e.getAttribute('placeholder'),
        id: e.id || null, value: e.value === undefined ? null : String(e.value).slice(0, 30)});
    }
    out.push(item);
  }
  return out;
}"""
ACTION_TIMEOUT_MS = 3000
READ_TIMEOUT_MS = 2000
NUM_RE = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def to_clock(s: str) -> str:
    """'2026-03-10T09:00' → '2026-03-10T09:00:00+09:00' (앱 시각은 KST 고정)."""
    s = str(s)
    if len(s) == 10:
        s += "T09:00"
    if len(s) == 16:
        s += ":00"
    if not re.search(r"(Z|[+-]\d\d:\d\d)$", s):
        s += "+09:00"
    return s


def first_number(text: str | None) -> float | int | None:
    if not text:
        return None
    m = NUM_RE.search(text)
    if not m:
        return None
    v = float(m.group().replace(",", ""))
    return int(v) if v.is_integer() else v


def locate(page, t: dict):
    if not isinstance(t, dict):
        raise Blocked(f"target 형식 오류: {t!r}")
    exact = t.get("exact")
    if "role" in t:
        loc = page.get_by_role(t["role"], name=t.get("name"), exact=exact) if t.get("name") is not None \
            else page.get_by_role(t["role"])
    elif "placeholder" in t:
        loc = page.get_by_placeholder(t["placeholder"], exact=exact)
    elif "label" in t:
        loc = page.get_by_label(t["label"], exact=exact)
    elif "text" in t:
        loc = page.get_by_text(t["text"], exact=exact)
    elif "css" in t:
        loc = page.locator(t["css"])
    else:
        raise Blocked(f"target 에 찾는 방법이 없음: {t!r}")
    return loc, int(t.get("nth", 0))


@dataclass
class UIExecutor:
    app: AppSpec
    base_url: str
    evidence_dir: Path
    judge: Any = None
    _pw: Any = None
    _browser: Any = None
    _fixtures: dict = field(default_factory=dict)

    # ------------------------------------------------------------------
    def _ensure_browser(self):
        if self._browser is None:
            try:
                from playwright.sync_api import sync_playwright
                self._pw = sync_playwright().start()
                self._browser = self._pw.chromium.launch()
            except Exception as e:
                raise Blocked(f"chromium 실행 불가: {e}") from e

    def _fixture(self, name: str) -> bytes | None:
        if name not in self._fixtures:
            p = REALAPP_DIR / "fixtures" / name
            self._fixtures[name] = p.read_bytes() if p.exists() else None
        return self._fixtures[name]

    def _new_context(self, ctx_log: dict):
        self._ensure_browser()
        opts: dict[str, Any] = {"viewport": MOBILE, "locale": "ko-KR", "timezone_id": "Asia/Seoul"}
        if self.app.geolocation:
            opts |= {"geolocation": self.app.geolocation, "permissions": ["geolocation"]}
        bctx = self._browser.new_context(**opts)
        base = self.base_url

        def guard(route):  # 외부 요청 차단 → 결정적 실행. 앱 서버(127.0.0.1)만 통과
            url = route.request.url
            if url.startswith(base) or url.startswith("data:") or url.startswith("blob:"):
                route.continue_()
            else:
                ctx_log.setdefault("blocked_requests", []).append(url[:200])
                route.abort()

        bctx.route("**/*", guard)
        for glob, name in self.app.routes:   # 나중 등록이 먼저 적용됨
            bctx.route(glob, self._fixture_handler(name, ctx_log))
        return bctx

    def _fixture_handler(self, name: str, ctx_log: dict):
        # 주의: Playwright 는 처리 함수에 (route, request) 를 넘긴다 → 기본값 인자로 묶으면 덮어써짐
        body = self._fixture(name)

        def fx(route, *_):
            if body is None:
                ctx_log.setdefault("missing_fixtures", []).append(name)
                route.abort()
            else:
                ctx_log.setdefault("fixtures_used", []).append(name)
                route.fulfill(status=200, content_type="application/json", body=body,
                              headers={"access-control-allow-origin": "*"})
        return fx

    def warmup(self) -> None:
        """vite 의존성 최적화가 첫 테스트 도중 페이지를 다시 읽게 만들지 않도록 한 번 열어 둔다."""
        bctx = self._new_context({})
        try:
            page = bctx.new_page()
            page.goto(self.base_url + "/", timeout=60000, wait_until="networkidle")
            page.wait_for_timeout(500)
            page.reload(wait_until="networkidle")
        finally:
            bctx.close()

    def run_plan(self, tests: list[dict]) -> list[dict]:
        return [self.run_test(t) for t in copy.deepcopy(tests)]

    def close(self):
        try:
            if self._browser:
                self._browser.close()
        finally:
            if self._pw:
                self._pw.stop()

    # ------------------------------------------------------------------
    def run_test(self, test: dict) -> dict:
        t0 = time.time()
        ctx: dict[str, Any] = {"dialogs": []}
        meta: dict[str, Any] = {}
        log: list[dict] = []
        asserts: list[dict] = []
        judges: list[dict] = []
        status, reason = None, ""
        saves = [s.get("save") for s in test["steps"] if s.get("save")]
        reuse = len(saves) != len(set(saves))
        bctx = page = None
        try:
            bctx = self._new_context(meta)
            page = bctx.new_page()
            page.set_default_timeout(ACTION_TIMEOUT_MS)
            page.on("dialog", lambda d: (ctx["dialogs"].append(d.message), d.accept()))
            for i, step in enumerate(test["steps"]):
                a = step["action"]
                if a == "ui.open":
                    if step.get("clock"):
                        page.clock.install(time=to_clock(step["clock"]))
                    page.goto(self.base_url + step.get("path", "/"), wait_until="networkidle", timeout=20000)
                    log.append({"step": i, "action": a, "path": step.get("path", "/"), "clock": step.get("clock")})
                elif a == "ui.clock":
                    page.clock.set_system_time(to_clock(step["set"]))
                    log.append({"step": i, "action": a, "set": step["set"]})
                elif a in ("ui.fill", "ui.click", "ui.press"):
                    self._act(page, i, step, log)
                elif a == "ui.read":
                    val = self._read(page, step)
                    ctx[step["save"]] = val
                    log.append({"step": i, "action": a, "target": step["target"], **val})
                elif a == "ui.page":
                    shot = self.evidence_dir / "shots" / f"{test['id']}_{i}.png"
                    shot.parent.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=str(shot), full_page=True)
                    cap = {"text": page.inner_text("body"), "title": page.title(), "screenshot": str(shot),
                           "controls": page.evaluate(CONTROLS_JS)}
                    ctx[step.get("save", "page")] = cap
                    log.append({"step": i, "action": a, "text": cap["text"][:BODY_LIMIT], "screenshot": str(shot),
                                "controls": cap["controls"], "save": step.get("save", "page")})
                elif a == "ui.wait":
                    page.wait_for_timeout(int(step.get("ms", 300)))
                    log.append({"step": i, "action": a, "ms": step.get("ms", 300)})
                elif a == "ui.reload":
                    page.reload(wait_until="networkidle")
                    log.append({"step": i, "action": a})
                elif a == "ui.back":
                    page.go_back(wait_until="networkidle")
                    log.append({"step": i, "action": a})
                elif a == "assert":
                    actual = dsl.resolve(ctx, step["target"])
                    expected = dsl.render(step.get("expected"), ctx)
                    ok = dsl.compare(step["kind"], actual, expected, step.get("op"))
                    asserts.append({"step": i, "kind": step["kind"], "target": step["target"], "op": step.get("op"),
                                    "expected": expected, "actual": dsl.json_safe(actual), "passed": ok,
                                    "note": step.get("note", "")})
                    if reuse:
                        asserts[-1]["ctx"] = copy.deepcopy(ctx)
                elif a == "judge":
                    judges.append(self._judge(step, ctx))
                else:
                    raise Blocked(f"실제 앱 실행기가 모르는 단계 {a!r}")
        except Blocked as e:
            status, reason = "BLOCKED", str(e)
        except Exception as e:
            status, reason = "BLOCKED", f"실행 오류: {type(e).__name__}: {str(e)[:300]}"
        finally:
            if page is not None:
                try:
                    shot = self.evidence_dir / "shots" / f"{test['id']}_end.png"
                    shot.parent.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=str(shot), full_page=True)
                    meta["end_screenshot"] = str(shot)
                except Exception:
                    pass
            if bctx is not None:
                try:
                    bctx.close()
                except Exception:
                    pass

        if status is None:
            failed = [x for x in asserts if not x["passed"]]
            jfail = [j for j in judges if j["verdict"] == "FAIL"]
            junsure = [j for j in judges if j["verdict"] not in ("PASS", "FAIL")]
            if failed or jfail:
                status = "FAIL"
                reason = "; ".join(f"{x['target']} {x['kind']} {x['expected']!r} (실제 {x['actual']!r})"
                                   for x in failed)[:500] or jfail[0]["reason"]
            elif junsure:
                status, reason = "INCONCLUSIVE", junsure[0]["reason"]
            elif not asserts and not judges:
                status, reason = "INCONCLUSIVE", "검증 기준(Assertion) 없음"
            else:
                status, reason = "PASS", f"assert {len(asserts)}개 통과"

        evidence = {"test_id": test["id"], "requirement_ids": test["requirement_ids"], "log": log,
                    "assertions": asserts, "judges": judges, "saved": ctx, "meta": meta}
        ev_path = self.evidence_dir / f"{test['id']}.json"
        ev_path.parent.mkdir(parents=True, exist_ok=True)
        raw = json.dumps(evidence, ensure_ascii=False, indent=1, default=str)
        ev_path.write_bytes(raw.encode("utf-8"))
        conf = [j["confidence"] for j in judges if j.get("confidence") is not None]
        return {"test_id": test["id"], "title": test.get("title", ""), "requirement_ids": test["requirement_ids"],
                "area": test.get("area", ""), "status": status, "reason": reason,
                "n_assert": len(asserts), "n_judge": len(judges), "assert_passed": sum(x["passed"] for x in asserts),
                "self_confidence": min(conf) if conf else None,
                "duration_s": round(time.time() - t0, 3), "evidence_file": str(ev_path),
                "evidence_sha256": hashlib.sha256(raw.encode()).hexdigest()}

    # ------------------------------------------------------------------
    def _act(self, page, i: int, step: dict, log: list) -> None:
        a = step["action"]
        t = step.get("target")
        if a == "ui.press" and t is None:
            page.keyboard.press(step["key"])
            log.append({"step": i, "action": a, "key": step["key"]})
            return
        loc, nth = locate(page, t)
        try:
            loc.nth(nth).wait_for(state="visible", timeout=ACTION_TIMEOUT_MS)
        except Exception:
            raise Blocked(f"{a} 대상 없음/안 보임: {json.dumps(t, ensure_ascii=False)}")
        count = loc.count()
        el = loc.nth(nth)
        if a == "ui.fill":
            el.fill(str(dsl.render(step.get("value", ""), {})))
        elif a == "ui.click":
            el.click()
        else:
            el.press(step["key"])
        log.append({"step": i, "action": a, "target": t, "matched": count,
                    **({"value": step.get("value")} if a == "ui.fill" else {}),
                    **({"key": step.get("key")} if a == "ui.press" else {})})

    def _read(self, page, step: dict) -> dict:
        loc, nth = locate(page, step["target"])
        try:
            loc.nth(nth).wait_for(state="attached", timeout=int(step.get("timeout_ms", READ_TIMEOUT_MS)))
        except Exception:
            return {"text": None, "number": None, "count": 0, "visible": False, "value": None}
        el = loc.nth(nth)
        text = el.inner_text().strip()
        try:
            value = el.input_value()
        except Exception:
            value = None
        number = first_number(value if value not in (None, "") else text)
        near = None
        if number is None and "text" in step["target"]:
            # 화면 글자(라벨)로 찾았는데 숫자가 없으면, 같은 묶음(부모 요소, 최대 3단계 위)에서 라벨 뒤 첫 숫자를 읽는다.
            # 예: <p>오늘 사용 가능</p><p>14,285원</p> → number 14285. 계획은 화면 글자만 보므로 요소 구조를 알 수 없다(2026-12-20).
            near = el.evaluate("""(e) => { const label = (e.innerText || '').trim(); let p = e.parentElement;
                for (let i = 0; i < 3 && p; i++, p = p.parentElement) {
                  const t = (p.innerText || ''); const k = t.indexOf(label);
                  const rest = k >= 0 ? t.slice(k + label.length) : t;
                  if (/\\d/.test(rest)) return rest.trim().slice(0, 80); }
                return null; }""")
            number = first_number(near) if near else None
        return {"text": text, "number": number, "count": loc.count(), "visible": el.is_visible(), "value": value,
                **({"number_from_near": near} if near else {})}

    def _judge(self, step: dict, ctx: dict) -> dict:
        if self.judge is None:
            return {"question": step["question"], "verdict": "UNSURE", "confidence": None,
                    "reason": "주관 판단 필요 — 판단 제공자 없음(사람 검증 대상)"}
        from ..agents.executor import Executor
        return Executor(base_url=self.base_url, evidence_dir=self.evidence_dir, judge=self.judge)._judge(step, ctx)
