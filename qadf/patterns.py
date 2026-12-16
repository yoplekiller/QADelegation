"""규칙 패턴 테스트 생성기 (개선 3: '프롬프트로 부탁하지 말고 코드로 강제').

v3 프롬프트 점검표 K~O 를 AI 가 지키지 않는 일이 있었다(§1M: 배송비 0원 주문으로 환불 검증).
같은 점검을 요구사항 문장 형태에 맞춰 기계적으로 만든다. 입력은 요구사항 문서 하나, 정답지는 읽지 않는다.

  패턴                문장 형태                                         만드는 테스트
  L 결과물 써 보기     "`token` 반환. 이후 요청은 `Authorization`"        로그인 성공 assert → 그 토큰으로 인증 API 즉시 호출
  M 포함 검색          "상품명에 q가 포함된 상품만"                       상품명 중간 글자로 검색 → 그 상품 포함 + 전 결과가 q 포함
  정렬 값마다          "`sort=a` 가격 오름차순, `b` 내림차순, `c` 이름순"   값마다 해당 필드 정렬 assert
  N 항이 다 0 아닌 금액 "total = subtotal + shipping_fee − discount",      배송비·할인이 모두 0 이 아닌 주문으로 payment.amount,
                      "refund_amount = 결제금액(total) 전액(배송비 포함)"    취소 후 refund_amount 를 정확한 숫자로
  재고 = 수량 주문     "주문하면 주문 수량만큼 재고가 줄어든다"            재고와 같은 수량 주문 → 성공 + 재고 0

한계(정직하게): 작성자(Claude)는 dev·holdout2 결함을 본 뒤 이 패턴을 골랐다. 그래서 dev 효과는 근거가 아니고,
효과는 이 파일 고정 후 만든 holdout3 에서만 평가한다. 문서에 없는 엔드포인트는 쓰지 않는다(/api/cart 는 문서에 있음).
"""

from __future__ import annotations

import re

from .boundary import REQ_DOC, _a, _eq, _http, _login, coupon, products, requirement_rows


class PatternGen:
    def __init__(self, text: str):
        self.rows = requirement_rows(text)
        self.prods = products(text)
        self.coupon = coupon(text)
        self.tests: list[dict] = []
        self.notes: list[dict] = []
        self.seq = 0

    def add(self, reqs, title, steps, area):
        self.seq += 1
        self.tests.append({"id": f"TC-PAT-{self.seq:02d}", "title": title, "requirement_ids": list(reqs),
                           "area": area, "source": "rule-pattern", "steps": steps})

    def _find(self, pattern):
        return [(r, row) for r, row in self.rows.items() if re.search(pattern, row)]

    # L: 발급된 토큰을 바로 써 보기
    def use_token(self):
        for req, row in self._find(r"`token`\s*반환.*Authorization"):
            self.add([req], "로그인 성공 → 받은 토큰으로 인증 API 즉시 호출 성공", [
                _http("POST", "/api/login", "r", json={"email": "buyer1@test.com", "password": "Passw0rd!"}),
                _a("lt", "r.status", 300), _a("ne", "r.json.token", None),
                {"action": "login", "email": "buyer1@test.com", "password": "Passw0rd!", "save": "u"},
                _http("GET", "/api/cart", "c", auth="u"), _a("lt", "c.status", 300)], area="auth")
        for req, row in self._find(r"세션 유효시간"):
            self.add([req], "로그인 직후(시계 이동 없음) 세션 유효", [
                _login(), _http("GET", "/api/cart", "c", auth="u"), _a("lt", "c.status", 300)], area="session")

    # M: 포함 검색 — 앞이 아닌 중간 글자
    def contains_search(self):
        for req, row in self._find(r"q\s*가?\s*포함된"):
            names = [p["name"] for p in self.prods]
            for p in self.prods:
                word = p["name"].split()[0]
                if len(word) < 2:
                    continue
                q = word[1:]                               # 첫 글자를 뺀 나머지 = 이름 중간
                if sum(q in n for n in names) != 1 or any(n.startswith(q) for n in names):
                    continue
                self.add([req], f"상품명 중간 글자 '{q}' 검색 → '{p['name']}' 포함, 모든 결과가 '{q}' 포함", [
                    _http("GET", "/api/products", "r", params={"q": q}), _a("lt", "r.status", 300),
                    _a("contains", "r.json.items[*].id", p["id"]),
                    _a("all", "r.json.items[*].name", q, op="contains")], area="search")
                break

    # 정렬 값마다
    def sort_values(self):
        for req, row in self._find(r"sort="):
            for val, desc in re.findall(r"`(?:sort=)?(\w+)`\s*(가격 오름차순|가격 내림차순|이름순)", row):
                field = "name" if desc == "이름순" else "price"
                order = "desc" if "내림" in desc else "asc"
                self.add([req], f"sort={val} → {desc}", [
                    _http("GET", "/api/products", "r", params={"sort": val}), _a("lt", "r.status", 300),
                    _a("sorted", f"r.json.items[*].{field}", order)], area="search")

    # N: 배송비·할인이 모두 0 이 아닌 주문으로 금액 정확히
    def nonzero_terms(self):
        ship = self.rows.get("REQ-CART-03", "")
        m = re.search(r"([\d,]+)원\s*\*?\*?이상\*?\*?이면 0원, 미만이면 ([\d,]+)원", ship)
        if not m or not self.coupon:
            self.notes.append({"note": "배송비 기준 또는 쿠폰 문장을 못 찾아 금액 패턴 생략"})
            return
        free_min, fee = int(m.group(1).replace(",", "")), int(m.group(2).replace(",", ""))
        c = self.coupon
        # 쿠폰 최소금액 이상·배송비 기준 미만·재고 있는 단일 상품 1개 → 배송비>0, 할인>0
        cands = [p for p in self.prods if c["min_order"] <= p["price"] < free_min and p["stock"] > 0]
        if not cands:
            self.notes.append({"note": "배송비·할인이 동시에 생기는 단일 상품 없음"})
            return
        p = min(cands, key=lambda x: x["price"])
        disc = min(p["price"] * c["rate"] // 100, c["cap"])
        total = p["price"] + fee - disc
        pay = [r for r in self.rows if "payment.amount" in self.rows[r]]
        ref = [r for r, row in self.rows.items() if "refund_amount" in row]
        disc_req = [r for r, row in self.rows.items() if "쿠폰 할인" in row]
        base = [_login(), _http("POST", "/api/cart/items", "a", auth="u", json={"product_id": p["id"], "qty": 1}),
                _http("POST", "/api/orders", "o", auth="u", json={"coupon_code": c["code"]}), _a("lt", "o.status", 300)]
        self.add(pay + disc_req, f"'{p['name']}' 1개+쿠폰: 소계 {p['price']:,}·배송비 {fee:,}·할인 {disc:,} → 결제 {total:,}",
                 base + [_eq("o.json.shipping_fee", fee), _eq("o.json.discount", disc), _eq("o.json.total", total),
                         _eq("o.json.payment.amount", total)], area="calculation")
        if ref:
            self.add(ref, f"배송비 붙은 주문 취소 → 환불 {total:,}원(배송비 포함, 소계 {p['price']:,}와 다름)",
                     base + [_http("POST", "/api/orders/{{o.json.id}}/cancel", "x", auth="u"), _a("lt", "x.status", 300),
                             _eq("x.json.refund_amount", total)], area="payment")

    # 재고와 같은 수량 주문
    def order_full_stock(self):
        for req, row in self._find(r"주문 수량만큼 재고가 줄어든다"):
            qmax = 10
            m = re.search(r"qty는\s*(\d+)~(\d+)", self.rows.get("REQ-CART-01", ""))
            if m:
                qmax = int(m.group(2))
            cands = [p for p in self.prods if 1 <= p["stock"] <= qmax]
            if not cands:
                continue
            p = max(cands, key=lambda x: x["stock"])
            order_req = [r for r, rw in self.rows.items() if "POST /api/orders" in rw and "성공" in rw]
            self.add(order_req + [req], f"재고 {p['stock']}개 상품을 정확히 {p['stock']}개 주문 → 성공, 재고 0", [
                _login(), _http("POST", "/api/cart/items", "a", auth="u", json={"product_id": p["id"], "qty": p["stock"]}),
                _http("POST", "/api/orders", "o", auth="u", json={}), _a("lt", "o.status", 300),
                _http("GET", "/api/products", "r", params={"q": p["name"].split()[0]}),
                _eq("r.json.items.0.id", p["id"]), _eq("r.json.items.0.stock", 0)], area="cart_order")

    def run(self) -> dict:
        for g in (self.use_token, self.contains_search, self.sort_values, self.nonzero_terms, self.order_full_stock):
            g()
        return {"meta": {"planner": "rule-pattern", "provider": None, "is_mock": False, "cost_usd": 0},
                "tests": self.tests, "notes": self.notes, "rejected": [], "skipped": []}


def generate(text: str | None = None) -> dict:
    return PatternGen(text or REQ_DOC.read_text(encoding="utf-8")).run()
