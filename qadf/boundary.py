"""규칙 기반 경계값 테스트 생성기 (개선 1: '경계값은 규칙으로, 나머지는 AI').

입력은 요구사항 문서(datasets/requirements/shop_requirements.md) 하나뿐이다. 정답지(ground_truth)는 읽지 않는다.
문서의 숫자 제약을 정규식으로 뽑고, 정해진 규칙으로 기계적으로 경계 테스트를 만든다.

  제약 유형           뽑는 문장 예                                  만드는 값
  길이 범위           "비밀번호는 8자 이상 20자 이하", "이름은 1~20자"   lo-1, lo, hi, hi+1
  정수 범위           "qty는 1~10"                                  lo-1, lo, hi, hi+1
  금액 기준(이상/미만) "subtotal이 30,000원 이상이면 0원, 미만이면 3,000원" 기준과 같은 금액, 바로 아래, 바로 위
  쿠폰 상한·최소금액   "10% 할인, 최대 5,000원, 최소 주문금액 10,000원"   상한이 걸리는 금액(=상한/율) 같은·아래·위, 최소금액 같은 값
  시간                "유효시간은 30분(1800초). 지나면 401 X"          T-1 정상, T+1 만료 (T 정각은 '지나면'이 모호 → 질문)
  횟수                "연속 5회 실패하면 6번째부터 ... 423 X"           N-1회 실패 뒤 정상, N회 실패 뒤 잠김
  자릿수              "zip은 숫자 5자리(아니면 422 X)"                n-1, n, n+1 자리, n 자리 비숫자
  시간 제한           "1.5초를 넘으면 2초 안에 504 X"                  T-0.2 정상, T+0.2 → 504 이고 응답 2초 미만
  필터 경계 포함       "min_price, max_price ... (가격 경계값 포함)"     가격과 같은 min/max 는 포함, +1/-1 은 제외

금액 기준은 문서의 상품 가격·재고로 '정확히 그 금액이 되는 장바구니'를 계산한다(cart_combo).
문서의 숫자 중 어떤 규칙에도 쓰이지 않은 것은 coverage()['unused'] 로 드러낸다(조용히 빠뜨리지 않음).
문서가 정하지 않은 결과(예: 최소 주문금액 미만 쿠폰)는 테스트로 만들지 않고 questions 로 남긴다.

한계(정직하게): 정규식은 이 문서의 문장 형식에 맞춰 썼다. 한글 필드명→API 필드 매핑(FIELD_ALIASES)과
응답 모양(검색 결과의 `items`)은 문서에 명시돼 있지 않아 AI 계획과 같은 가정을 쓴다.
작성자(Claude)는 결함 목록을 알고 있으므로, 규칙은 '모든 숫자 제약에 같은 규칙을 일괄 적용'으로만 정하고
특정 결함을 겨냥한 값은 넣지 않았다.
"""

from __future__ import annotations

import re
from . import ROOT

REQ_DOC = ROOT / "datasets" / "requirements" / "shop_requirements.md"
FIELD_ALIASES = {"비밀번호": "password", "이름": "name", "이메일": "email"}
BUYER = {"email": "buyer1@test.com", "password": "Passw0rd!"}
ADMIN = {"email": "admin@test.com", "password": "Adm1nPass!"}


# ───────────────────────── 문서 파싱 ─────────────────────────

def requirement_rows(text: str) -> dict[str, str]:
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"^\|\s*(REQ-[A-Z]+-\d+)\s*\|\s*(.+?)\s*\|\s*$", text, re.M)}


def products(text: str) -> list[dict]:
    out = []
    for m in re.finditer(r"^\s*-\s*(\d+)\s+(.+?),\s*(\w+),\s*([\d,]+),\s*(\d+)", text, re.M):
        out.append({"id": int(m.group(1)), "name": m.group(2), "category": m.group(3),
                    "price": int(m.group(4).replace(",", "")), "stock": int(m.group(5))})
    return out


def coupon(text: str) -> dict | None:
    m = re.search(r"쿠폰:\s*(\w+)\s*=\s*(\d+)%\s*할인,\s*최대\s*([\d,]+)원,\s*최소 주문금액\s*([\d,]+)원", text)
    if not m:
        return None
    return {"code": m.group(1), "rate": int(m.group(2)), "cap": int(m.group(3).replace(",", "")),
            "min_order": int(m.group(4).replace(",", ""))}


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def _code(row: str, status: int) -> str | None:
    m = re.search(rf"{status}\s*`([A-Z_]+)`", row)
    return m.group(1) if m else None


# ───────────────────────── 장바구니 금액 계산 ─────────────────────────

def cart_combo(prods: list[dict], target: int, mode: str, max_qty: int = 10) -> list[tuple[int, int]] | None:
    """mode: exact(정확히 target) | below(target 미만 중 최대) | above(target 초과 중 최소).
    같은 금액이면 상품 종류·수량이 적은 조합. 반환 [(product_id, qty), ...]"""
    avail = [p for p in prods if p["stock"] > 0]
    best: dict[int, list[tuple[int, int]]] = {0: []}
    for p in avail:
        nxt = dict(best)
        for amt, combo in best.items():
            for q in range(1, min(max_qty, p["stock"]) + 1):
                a = amt + p["price"] * q
                if a > target * 2:
                    break
                cand = combo + [(p["id"], q)]
                if a not in nxt or (len(cand), sum(x[1] for x in cand)) < (len(nxt[a]), sum(x[1] for x in nxt[a])):
                    nxt[a] = cand
        best = nxt
    if mode == "exact":
        return best.get(target)
    pool = [a for a in best if (a < target if mode == "below" else a > target) and a > 0]
    if not pool:
        return None
    a = max(pool) if mode == "below" else min(pool)
    return best[a]


def _amount(prods, combo):
    price = {p["id"]: p["price"] for p in prods}
    return sum(price[i] * q for i, q in combo)


# ───────────────────────── 스텝 도우미 ─────────────────────────

def _http(method, path, save, *, auth=None, json=None, params=None, **kw):
    s = {"action": "http", "method": method, "path": path, "save": save}
    if auth:
        s["auth"] = auth
    if json is not None:
        s["json"] = json
    if params is not None:
        s["params"] = params
    return s | kw


def _eq(target, expected):
    return {"action": "assert", "kind": "eq", "target": target, "expected": expected}


def _a(kind, target, expected, **kw):
    return {"action": "assert", "kind": kind, "target": target, "expected": expected} | kw


def _login(who=BUYER, save="u"):
    return {"action": "login", "email": who["email"], "password": who["password"], "save": save}


def _fill_cart(combo, auth="u"):
    return [_http("POST", "/api/cart/items", f"add{i}", auth=auth, json={"product_id": pid, "qty": q})
            for i, (pid, q) in enumerate(combo)]


def _len_str(field: str, n: int) -> str:
    if field == "name":
        return "가" * n
    if field == "password":
        base = "Pw1!abcdefghijklmnopqrstuvwxyz0123456789"
        return (base * 3)[:n]
    return "x" * n


VALID_SIGNUP = {"password": "Passw0rd!", "name": "테스트"}


# ───────────────────────── 생성기 ─────────────────────────

class Gen:
    def __init__(self, text: str):
        self.text = text
        self.rows = requirement_rows(text)
        self.prods = products(text)
        self.tests: list[dict] = []
        self.used: set[tuple[str, str]] = set()   # (REQ id, 숫자 문자열)
        self.questions: list[dict] = []
        self.seq = 0

    def add(self, req, title, steps, area="boundary"):
        self.seq += 1
        self.tests.append({"id": f"TC-BND-{self.seq:02d}", "title": title, "requirement_ids": [req],
                           "area": area, "source": "rule-boundary", "steps": steps})

    def use(self, req, *nums):
        for n in nums:
            self.used.add((req, str(n).replace(",", "")))

    # 길이 범위 (signup 필드)
    def length_ranges(self):
        for req, row in self.rows.items():
            for m in re.finditer(r"(비밀번호|이름|이메일)\S*\s+(\d+)자 이상\s*(\d+)자 이하|(비밀번호|이름|이메일)\S*\s+(\d+)~(\d+)자", row):
                ko = m.group(1) or m.group(4)
                lo, hi = int(m.group(2) or m.group(5)), int(m.group(3) or m.group(6))
                field = FIELD_ALIASES[ko]
                err = _code(row, 422)
                self.use(req, lo, hi)
                for n in sorted({max(lo - 1, 0), lo, hi, hi + 1}):
                    ok = lo <= n <= hi
                    body = dict(VALID_SIGNUP) | {"email": f"bnd-{field}{n}@test.com", field: _len_str(field, n)}
                    steps = [_http("POST", "/api/signup", "r", json=body), _eq("r.status", 201 if ok else 422)]
                    if not ok and err:
                        steps.append(_eq("r.json.code", err))
                    self.add(req, f"{ko} {n}자 ({'허용' if ok else '거부'}, 범위 {lo}~{hi})", steps)

    # 정수 범위 (장바구니 qty)
    def int_ranges(self):
        for req, row in self.rows.items():
            m = re.search(r"(\w+)는\s*(\d+)~(\d+)\.", row)
            if not m or "자" in row[m.end():m.end() + 1]:
                continue
            field, lo, hi = m.group(1), int(m.group(2)), int(m.group(3))
            ep = re.search(r"`(POST)\s+(/api/[\w/]+)`", row)
            if not ep:
                continue
            err = _code(row, 422)
            prod = next(p for p in self.prods if p["stock"] >= hi + 1)
            self.use(req, lo, hi)
            for n in (lo - 1, lo, hi, hi + 1):
                ok = lo <= n <= hi
                steps = [_login(), _http(ep.group(1), ep.group(2), "r", auth="u", json={"product_id": prod["id"], field: n})]
                if ok:
                    steps += [_a("lt", "r.status", 300), _http("GET", "/api/cart", "c", auth="u"),
                              _eq("c.json.items.0.qty", n)]
                else:
                    steps += [_eq("r.status", 422)] + ([_eq("r.json.code", err)] if err else [])
                self.add(req, f"{field}={n} ({'허용' if ok else '거부'}, 범위 {lo}~{hi})", steps)

    # 금액 기준 (배송비)
    def amount_thresholds(self):
        for req, row in self.rows.items():
            m = re.search(r"(\w+)이\s*([\d,]+)원\s*\**이상\**이면\s*([\d,]+)원,\s*미만이면\s*([\d,]+)원", row)
            if not m:
                continue
            field, t, over, under = m.group(1), int(_num(m.group(2))), int(_num(m.group(3))), int(_num(m.group(4)))
            self.use(req, t, over, under)
            for mode in ("exact", "below", "above"):
                combo = cart_combo(self.prods, t, mode)
                if not combo:
                    self.questions.append({"requirement_id": req, "question": f"{mode} {t} 조합 없음"})
                    continue
                amt = _amount(self.prods, combo)
                fee = over if amt >= t else under
                steps = [_login(), *_fill_cart(combo), _http("GET", "/api/cart", "c", auth="u"),
                         _eq(f"c.json.{field}", amt), _eq("c.json.shipping_fee", fee), _eq("c.json.total", amt + fee)]
                self.add(req, f"{field} {amt:,}원 → 배송비 {fee:,}원 (기준 {t:,}원 이상)", steps, area="calculation")

    # 쿠폰 상한·최소 주문금액
    def coupon_bounds(self):
        c = coupon(self.text)
        req = next((r for r, row in self.rows.items() if "쿠폰 할인" in row), None)
        if not c or not req:
            return
        ship = self.rows.get("REQ-CART-03", "")
        ms = re.search(r"([\d,]+)원\s*\**이상\**이면\s*([\d,]+)원,\s*미만이면\s*([\d,]+)원", ship)
        t, over, under = (int(_num(ms.group(1))), int(_num(ms.group(2))), int(_num(ms.group(3)))) if ms else (0, 0, 0)
        self.use(req, c["rate"], c["cap"], c["min_order"])
        cap_at = c["cap"] * 100 // c["rate"]
        cases = [(cap_at, m) for m in ("exact", "below", "above")] + [(c["min_order"], "exact")]
        for target, mode in cases:
            combo = cart_combo(self.prods, target, mode)
            if not combo and mode == "exact":
                # 정확히 맞는 조합이 없으면 바로 위 금액으로 대신하고 기록
                combo = cart_combo(self.prods, target, "above")
                self.questions.append({"requirement_id": req, "note": f"{target:,}원 정확 조합 없음 → 바로 위 금액으로 대체"})
            if not combo:
                continue
            amt = _amount(self.prods, combo)
            disc = min(amt * c["rate"] // 100, c["cap"])
            fee = over if amt >= t else under
            steps = [_login(), *_fill_cart(combo),
                     _http("POST", "/api/orders", "o", auth="u", json={"coupon_code": c["code"]}),
                     _eq("o.status", 201), _eq("o.json.subtotal", amt), _eq("o.json.discount", disc),
                     _eq("o.json.total", amt + fee - disc), _eq("o.json.payment.amount", amt + fee - disc)]
            self.add(req, f"쿠폰 상품금액 {amt:,}원 → 할인 {disc:,}원 (상한 {c['cap']:,}, 최소 {c['min_order']:,})", steps,
                     area="calculation")
        self.questions.append({"requirement_id": req,
                               "question": f"상품금액이 최소 주문금액({c['min_order']:,}원) 미만일 때 쿠폰 결과(오류 코드? 할인 0?)가 문서에 없음"})

    # 시간 (세션 만료)
    def time_limits(self):
        for req, row in self.rows.items():
            m = re.search(r"\((\d+)초\)\.\s*지나면\s*401\s*`(\w+)`", row)
            if not m:
                continue
            t, code = int(m.group(1)), m.group(2)
            self.use(req, t, 30)
            self.add(req, f"로그인 {t - 1}초 뒤 세션 유효", [_login(), {"action": "clock", "seconds": t - 1},
                                                      _http("GET", "/api/me", "r", auth="u"), _eq("r.status", 200)],
                     area="session")
            self.add(req, f"로그인 {t + 1}초 뒤 세션 만료", [_login(), {"action": "clock", "seconds": t + 1},
                                                      _http("GET", "/api/me", "r", auth="u"), _eq("r.status", 401),
                                                      _eq("r.json.code", code)], area="session")
            self.questions.append({"requirement_id": req, "question": f"정확히 {t}초일 때 유효/만료가 문서상 모호('지나면')"})

    # 횟수 (로그인 잠금)
    def count_limits(self):
        for req, row in self.rows.items():
            m = re.search(r"연속\s*(\d+)회 실패하면\s*(\d+)번째부터.*?(\d{3})\s*`(\w+)`", row)
            if not m:
                continue
            n, code_status, code = int(m.group(1)), int(m.group(3)), m.group(4)
            self.use(req, n, m.group(2), code_status)
            for k, locked in ((n - 1, False), (n, True)):
                wrong = [_http("POST", "/api/login", f"f{i}", json={"email": BUYER["email"], "password": "Wrong123!"})
                         for i in range(k)]
                steps = wrong + [_http("POST", "/api/login", "r", json=BUYER)]
                steps += [_eq("r.status", code_status), _eq("r.json.code", code)] if locked else [_eq("r.status", 200)]
                self.add(req, f"로그인 {k}회 연속 실패 뒤 올바른 비밀번호 → {'잠김' if locked else '성공'}", steps, area="auth")

    # 자릿수 (zip)
    def digit_lengths(self):
        for req, row in self.rows.items():
            m = re.search(r"`GET\s+(/api/[\w/]+)\?(\w+)=`\s*\w+은 숫자\s*(\d+)자리.*?422\s*`(\w+)`", row)
            if not m:
                continue
            path, field, n, code = m.group(1), m.group(2), int(m.group(3)), m.group(4)
            self.use(req, n)
            cases = [("1" * (n - 1), False), ("1" * n, True), ("1" * (n + 1), False), ("1" * (n - 1) + "a", False)]
            for v, ok in cases:
                steps = [_http("GET", path, "r", params={field: v})]
                steps += [_a("lt", "r.status", 300)] if ok else [_eq("r.status", 422), _eq("r.json.code", code)]
                self.add(req, f"{field}='{v}' ({'허용' if ok else '거부'}, 숫자 {n}자리)", steps, area="validation")

    # 시간 제한 (택배사 timeout)
    def timeouts(self):
        for req, row in self.rows.items():
            m = re.search(r"([\d.]+)초를 넘으면\s*([\d.]+)초 안에\s*(\d{3})\s*`(\w+)`", row)
            if not m:
                continue
            t, limit, st, code = float(m.group(1)), float(m.group(2)), int(m.group(3)), m.group(4)
            path = next((re.search(r"`GET\s+(/api/[\w/]+)\?(\w+)=`", r) for r in self.rows.values()
                         if re.search(r"`GET\s+/api/shipping", r)), None)
            if not path:
                continue
            self.use(req, m.group(1), m.group(2), st)
            q = {path.group(2): "12345"}
            self.add(req, f"택배사 지연 {t - 0.2:.1f}초 → 정상 응답", [
                {"action": "carrier", "delay": round(t - 0.2, 1), "fail": False},
                _http("GET", path.group(1), "r", params=q, timeout=5), _a("lt", "r.status", 300)], area="network")
            self.add(req, f"택배사 지연 {t + 0.2:.1f}초 → {st} {code}, {limit}초 안", [
                {"action": "carrier", "delay": round(t + 0.2, 1), "fail": False},
                _http("GET", path.group(1), "r", params=q, timeout=5), _eq("r.status", st), _eq("r.json.code", code),
                _a("lt", "r.elapsed", limit)], area="network")

    # 필터 경계 포함 (가격)
    def inclusive_filters(self):
        for req, row in self.rows.items():
            if "경계값 포함" not in row or "min_price" not in row:
                continue
            path = "/api/products"
            prices = sorted({p["price"] for p in self.prods})
            p = prices[len(prices) // 2]
            ids = sorted(x["id"] for x in self.prods if x["price"] == p)
            self.use(req, "경계")
            for params, inc in (({"min_price": p}, True), ({"max_price": p}, True),
                                ({"min_price": p + 1}, False), ({"max_price": p - 1}, False),
                                ({"min_price": p, "max_price": p}, True)):
                steps = [_http("GET", path, "r", params=params), _a("lt", "r.status", 300)]
                steps += [_a("contains" if inc else "not_contains", "r.json.items[*].id", ids[0])]
                if "min_price" in params:
                    steps.append(_a("all", "r.json.items[*].price", params["min_price"], op="gte"))
                if "max_price" in params:
                    steps.append(_a("all", "r.json.items[*].price", params["max_price"], op="lte"))
                self.add(req, f"가격 필터 {params} → 가격 {p:,}원 상품 {'포함' if inc else '제외'}", steps, area="search")

    # 재고 경계 (품절 표시, 누적 수량 > 재고)
    def stock_bounds(self):
        for req, row in self.rows.items():
            m = re.search(r"누적 수량이 재고를 넘으면\s*(\d{3})\s*`(\w+)`", row)
            if m:
                st, code = int(m.group(1)), m.group(2)
                p = min((x for x in self.prods if 2 <= x["stock"] <= 10), key=lambda x: x["stock"])
                add = lambda n, sv: _http("POST", "/api/cart/items", sv, auth="u", json={"product_id": p["id"], "qty": n})
                self.add(req, f"재고 {p['stock']}개 상품을 정확히 {p['stock']}개 담기 → 허용",
                         [_login(), add(p["stock"], "r"), _a("lt", "r.status", 300)], area="cart_order")
                self.add(req, f"재고 {p['stock']}개 상품을 {p['stock']}개 담은 뒤 1개 더 → {st} {code}",
                         [_login(), add(p["stock"], "r0"), add(1, "r"), _eq("r.status", st), _eq("r.json.code", code)],
                         area="cart_order")
            if re.search(r"재고 0인 상품은\s*`sold_out:\s*true`", row):
                self.use(req, 0)
                # 초기 데이터: 재고 0 상품 → true, 재고 있는 상품 1개 → false (상품명으로 검색해 첫 결과 확인)
                for x in [y for y in self.prods if y["stock"] == 0] + [next(y for y in self.prods if y["stock"] > 0)]:
                    q = x["name"].split()[0]
                    self.add(req, f"초기 재고 {x['stock']}개 '{x['name']}' → sold_out {x['stock'] == 0}",
                             [_http("GET", "/api/products", "r", params={"q": q}), _eq("r.json.items.0.id", x["id"]),
                              _eq("r.json.items.0.sold_out", x["stock"] == 0)], area="search")
                # 재고를 정확히 0으로 만드는 주문 뒤 품절로 바뀌는지 (재고 ≤ 10 인 상품)
                p = min((x for x in self.prods if 1 <= x["stock"] <= 10), key=lambda x: x["stock"])
                self.add(req, f"재고 {p['stock']}개 상품을 모두 주문 → sold_out true",
                         [_login(), _http("POST", "/api/cart/items", "a", auth="u", json={"product_id": p["id"], "qty": p["stock"]}),
                          _http("POST", "/api/orders", "o", auth="u", json={}), _eq("o.status", 201),
                          _http("GET", "/api/products", "r", params={"q": p["name"].split()[0]}),
                          _eq("r.json.items.0.id", p["id"]), _eq("r.json.items.0.sold_out", True)], area="search")
                self.add(req, f"재고 {p['stock']}개 상품을 {p['stock'] - 1}개 주문 → sold_out false",
                         [_login(), _http("POST", "/api/cart/items", "a", auth="u", json={"product_id": p["id"], "qty": p["stock"] - 1}),
                          _http("POST", "/api/orders", "o", auth="u", json={}), _eq("o.status", 201),
                          _http("GET", "/api/products", "r", params={"q": p["name"].split()[0]}),
                          _eq("r.json.items.0.id", p["id"]), _eq("r.json.items.0.sold_out", False)], area="search")

    def run(self) -> dict:
        for g in (self.length_ranges, self.int_ranges, self.amount_thresholds, self.coupon_bounds, self.time_limits,
                  self.count_limits, self.digit_lengths, self.timeouts, self.inclusive_filters, self.stock_bounds):
            g()
        return {"meta": {"planner": "rule-boundary", "provider": None, "is_mock": False, "cost_usd": 0,
                         "source": str(REQ_DOC.relative_to(ROOT))},
                "tests": self.tests, "questions": self.questions, "coverage": self.coverage(),
                "rejected": [], "skipped": []}

    def coverage(self) -> dict:
        """요구사항 행의 숫자 중 규칙에 쓰이지 않은 것(누락 후보). 코드·ID·HTTP 상태는 제외."""
        unused = []
        for req, row in self.rows.items():
            clean = re.sub(r"`[^`]*`|\"[^\"]*\"", "", row)
            for n in re.findall(r"(?<![\w-])(\d[\d,]*(?:\.\d+)?)", clean):
                v = n.replace(",", "")
                if re.fullmatch(r"[1-5]\d\d", v) and int(v) in (200, 201, 401, 403, 404, 409, 422, 423, 500, 503, 504):
                    continue
                if (req, v) not in self.used and (req, v.rstrip("0").rstrip(".")) not in self.used:
                    unused.append({"requirement_id": req, "number": n})
        return {"used": len(self.used), "unused": unused}


def generate(text: str | None = None) -> dict:
    return Gen(text or REQ_DOC.read_text(encoding="utf-8")).run()


def merge(base: dict, extra: dict) -> dict:
    """AI 계획 + 규칙 경계 테스트. ID 충돌 시 규칙 쪽에 접미사. 원본 계획 메타는 보존."""
    ids = {t["id"] for t in base["tests"]}
    add = []
    for t in extra["tests"]:
        t = dict(t)
        while t["id"] in ids:
            t["id"] += "b"
        ids.add(t["id"])
        add.append(t)
    meta = dict(base.get("meta", {}))
    meta["merged_with"] = extra.get("meta", {}).get("planner")
    meta["n_ai_tests"] = len(base["tests"])
    meta["n_rule_tests"] = len(add)
    return base | {"meta": meta, "tests": base["tests"] + add}


__all__ = ["generate", "merge", "cart_combo", "requirement_rows", "products", "coupon"]
