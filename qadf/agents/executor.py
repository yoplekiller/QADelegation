"""Test Executor Agent: 계획을 그대로 실행하고 증빙을 남긴다.

- 계획은 읽기 전용 복사본으로 받는다. 실행 중 기대값·Assertion을 바꾸지 않는다.
- 판정은 코드 Assertion이 우선. 주관 판단(judge)은 judge 제공자가 없으면 INCONCLUSIVE.
- 실행 못 한 테스트를 PASS로 만들지 않는다: 연결 실패·전제조건 실패는 BLOCKED.
"""

from __future__ import annotations

import copy
import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from .. import dsl
from ..isolation import wrap_untrusted

STATUSES = ("PASS", "FAIL", "BLOCKED", "NOT_RUN", "INCONCLUSIVE")
BODY_LIMIT = 4000


class Blocked(Exception):
    pass


class BrowserPool:
    def __init__(self):
        self._pw = None
        self._browsers: dict[str, Any] = {}

    def page_capture(self, engine: str, url: str, shot: Path) -> dict:
        try:
            if self._pw is None:
                from playwright.sync_api import sync_playwright

                self._pw = sync_playwright().start()
            if engine not in self._browsers:
                self._browsers[engine] = getattr(self._pw, engine).launch()
            page = self._browsers[engine].new_page()
        except Exception as e:  # 브라우저 없음 = 검증 환경 부족
            raise Blocked(f"{engine} 브라우저 실행 불가: {e}") from e
        try:
            page.goto(url, timeout=15000)
            testids = page.eval_on_selector_all(
                "[data-testid]",
                "els => Object.fromEntries(els.map(e => [e.dataset.testid, "
                "(e.offsetWidth>0||e.offsetHeight>0) ? e.innerText.trim() : null]))")
            text = page.inner_text("body")
            title = page.title()
            shot.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(shot), full_page=True)
            return {"engine": engine, "title": title, "text": text, "testids": testids, "screenshot": str(shot)}
        except Exception as e:
            raise Blocked(f"페이지 열기 실패: {e}") from e
        finally:
            page.close()

    def close(self):
        for b in self._browsers.values():
            try:
                b.close()
            except Exception:
                pass
        if self._pw:
            self._pw.stop()


@dataclass
class Executor:
    base_url: str
    evidence_dir: Path
    judge: Any = None  # LLMProvider 또는 None
    browsers: BrowserPool = field(default_factory=BrowserPool)

    def run_plan(self, tests: list[dict]) -> list[dict]:
        frozen = copy.deepcopy(tests)
        results = []
        with httpx.Client(base_url=self.base_url, timeout=10) as client:
            for t in frozen:
                results.append(self.run_test(client, t))
        return results

    def close(self):
        self.browsers.close()

    # ------------------------------------------------------------------
    def run_test(self, client: httpx.Client, test: dict) -> dict:
        t0 = time.time()
        ctx: dict[str, Any] = {}
        log: list[dict] = []
        asserts: list[dict] = []
        judges: list[dict] = []
        status, reason = None, ""
        saves = [s.get("save", "session" if s["action"] == "login" else "page" if s["action"] == "browser" else None)
                 for s in test["steps"]]
        saves = [x for x in saves if x]
        reuse = len(saves) != len(set(saves))
        try:
            if test.get("reset", True):
                self._http(client, {"method": "POST", "path": "/api/test/reset"}, ctx, log, required=True)
            for i, step in enumerate(test["steps"]):
                a = step["action"]
                if a == "login":
                    r = self._http(client, {"method": "POST", "path": "/api/login",
                                            "json": {"email": step["email"], "password": step["password"]}},
                                   ctx, log, required=True)
                    if r["status"] != 200:
                        raise Blocked(f"전제조건 로그인 실패({step['email']}): {r['status']}")
                    ctx[step.get("save", "session")] = {"token": r["json"]["token"], "json": r["json"]}
                elif a == "http":
                    self._http(client, step, ctx, log, required=bool(step.get("precondition")))
                elif a == "clock":
                    self._http(client, {"method": "POST", "path": "/api/test/advance-clock",
                                        "json": {"seconds": step["seconds"]}}, ctx, log, required=True)
                elif a == "carrier":
                    self._http(client, {"method": "POST", "path": "/api/test/carrier",
                                        "json": {"delay": step.get("delay", 0), "fail": step.get("fail", False)}},
                               ctx, log, required=True)
                elif a == "browser":
                    shot = self.evidence_dir / "shots" / f"{test['id']}_{i}_{step.get('engine', 'chromium')}.png"
                    cap = self.browsers.page_capture(step.get("engine", "chromium"),
                                                     self.base_url + step.get("path", "/shop"), shot)
                    ctx[step.get("save", "page")] = cap
                    log.append({"step": i, "action": "browser", "engine": cap["engine"], "title": cap["title"],
                                "testids": cap["testids"], "text": cap["text"][:BODY_LIMIT],
                                "screenshot": cap["screenshot"]})
                elif a == "assert":
                    actual = dsl.resolve(ctx, step["target"])
                    expected = dsl.render(step.get("expected"), ctx)
                    ok = dsl.compare(step["kind"], actual, expected, step.get("op"))
                    asserts.append({"step": i, "kind": step["kind"], "target": step["target"], "op": step.get("op"),
                                    "expected": expected, "actual": dsl.json_safe(actual), "passed": ok,
                                    "note": step.get("note", "")})
                    if reuse:  # 같은 save 이름을 다시 쓰는 테스트: 검증기가 이 시점 값으로 재계산하도록 스냅샷
                        asserts[-1]["ctx"] = copy.deepcopy(ctx)
                elif a == "judge":
                    judges.append(self._judge(step, ctx))
        except Blocked as e:
            status, reason = "BLOCKED", str(e)
        except Exception as e:  # 실행기 자체 오류도 PASS 처리 금지
            status, reason = "BLOCKED", f"실행 오류: {type(e).__name__}: {e}"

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
                    "assertions": asserts, "judges": judges, "saved": ctx}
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

    def _http(self, client, step, ctx, log, required=False) -> dict:
        method = step.get("method", "GET").upper()
        path = dsl.render(step["path"], ctx)
        headers = {}
        if step.get("auth"):
            sess = ctx.get(step["auth"])
            if not sess:
                raise Blocked(f"인증 세션 {step['auth']!r} 없음")
            headers["Authorization"] = f"Bearer {sess['token']}"
        kwargs: dict[str, Any] = {"headers": headers}
        if "json" in step:
            kwargs["json"] = dsl.render(step["json"], ctx)
        if "params" in step:
            kwargs["params"] = dsl.render(step["params"], ctx)
        if step.get("timeout"):
            kwargs["timeout"] = step["timeout"]
        t0 = time.time()
        try:
            resp = client.request(method, path, **kwargs)
            elapsed = round(time.time() - t0, 3)
            try:
                body = resp.json()
            except ValueError:
                body = None
            rec = {"status": resp.status_code, "json": body, "text": resp.text[:BODY_LIMIT], "elapsed": elapsed,
                   "timeout": False}
        except httpx.TimeoutException:
            rec = {"status": None, "json": None, "text": "", "elapsed": round(time.time() - t0, 3), "timeout": True}
        except httpx.TransportError as e:
            raise Blocked(f"테스트 대상 연결 실패: {e}") from e
        if required and (rec["status"] is None or rec["status"] >= 400):
            raise Blocked(f"전제조건 요청 실패 {method} {path}: {rec['status']}")
        log.append({"action": "http", "method": method, "path": path, "request": kwargs.get("json") or
                    kwargs.get("params"), "auth": step.get("auth"), **{k: rec[k] for k in ("status", "elapsed", "timeout")},
                    "body": rec["text"][:BODY_LIMIT]})
        if step.get("save"):
            ctx[step["save"]] = rec
        return rec

    def _judge(self, step: dict, ctx: dict) -> dict:
        if self.judge is None:
            return {"question": step["question"], "verdict": "UNSURE", "confidence": None,
                    "reason": "주관 판단 필요 — 판단 제공자 없음(사람 검증 대상)"}
        target = ctx.get(step.get("target", "page"), {})
        material = json.dumps({k: target.get(k) for k in ("title", "testids", "text")}, ensure_ascii=False)[:6000]
        system = ("너는 소프트웨어 테스트 판정자다. 요구사항 질문에 대해 증거만 보고 판정한다. "
                  'JSON만 출력: {"verdict":"PASS|FAIL|UNSURE","confidence":0~1,"reason":"..."}')
        user = f"질문: {step['question']}\n증거:\n{wrap_untrusted(material)}"
        r = self.judge.complete(system, user, purpose="judge")
        try:
            out = json.loads(r.text.strip().strip("`").removeprefix("json"))
            return {"question": step["question"], "verdict": out.get("verdict", "UNSURE"),
                    "confidence": out.get("confidence"), "reason": out.get("reason", ""), "is_mock": r.is_mock}
        except (ValueError, AttributeError):
            return {"question": step["question"], "verdict": "UNSURE", "confidence": None,
                    "reason": "판정 응답 해석 불가"}
