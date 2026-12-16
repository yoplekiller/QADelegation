"""다단계 시나리오 규칙 생성기 (개선 4: '한 번의 요청으로는 안 보이는 결함을 규칙으로').

holdout3 에서 AI·경계·패턴·일반 어떤 구성도 못 잡은 결함 7개는 공통적으로 '요청 하나'가 아니라
'요청 여러 개의 순서·주체·조합'에서만 드러났다. 그 결함을 본뜨지 않고, 요구사항 문장 형태 → 다단계 규칙으로 일반화한다.
입력은 요구사항 문서 하나, 정답지는 읽지 않는다.

  규칙                   문장 형태(근거)                                     만드는 테스트
  S1 주체 격리            회원별 상태가 생기는 문장("연속 N회 실패", 장바구니)    두 회원이 번갈아 같은 상태를 쌓아도 서로 섞이지 않음
  S2 '연속'의 끊김        "연속 N회"                                         N-1 실패 → 성공 → N-1 실패 → 성공(끊기면 다시 셈)
  S3 같은 요청 반복 축     "같은 회원이 같은 X로 다시 …"                        (같은 회원·같은 X) / (다른 회원·같은 X) / (같은 회원·다른 X)
  S4 여러 건 일괄 효과     "각 상품 …", "주문 수량만큼 재고", "재고 복구"          서로 다른 상품 3개 · 서로 다른 수량으로 각각의 효과 확인
  S5 필터 짝 조합          "함께 쓸 수 있고 모든 조건을 동시에"                   q·category·min/max·sort 두 개씩 조합, 기대 결과 집합을 상품표로 계산
  S6 상태 × 동작 표        "상태 흐름: A → B → C → D", "X, Y 에서만 가능"        상태마다 가능한/불가능한 동작을 전부 시도
  S7 인증 없음·남의 것     "로그인하지 않은 요청은 401", "다른 회원의 … 404"      회원 전용 API 전부를 토큰 없이/남의 토큰으로, 그 뒤 원래 주인이 정상 처리되는지
  S8 환경 행렬            "Chrome·Firefox·Safari 에서 … 같아야"                 엔진마다 화면 고정 문구 전부 확인

한계(정직하게): 작성자(Claude)는 holdout3 미탐 결함(B02·B03·B04·B10·B13·B14·B19)을 보고 이 규칙들을 골랐다.
그래서 dev·holdout2·holdout3 수치는 근거가 아니고, 효과는 이 파일 고정 후 만든 holdout4 에서만 평가한다.
특정 결함의 값을 넣지 않고 '문장 형태마다 같은 규칙을 일괄 적용'으로만 만든다. 문서에 경로가 없는 API 는 쓰지 않는다.
'회원 전용' API 는 문서가 목록을 주지 않아, 경로에 cart·orders·logout·admin 이 들어간 것으로 정했다(가정).
"""

from __future__ import annotations

import itertools
import re

from .boundary import ADMIN, BUYER, REQ_DOC, _a, _eq, _http, _login, coupon, products, requirement_rows

BUYER2 = {"email": "buyer2@test.com", "password": "Passw0rd!"}
WRONG = "Wrong0000!"
ENGINE_OF = {"Chrome": "chromium", "Firefox": "firefox", "Safari": "webkit", "WebKit": "webkit"}


def _bad_login(who, save):
    return _http("POST", "/api/login", save, json={"email": who["email"], "password": WRONG})


def _good_login(who, save):
    return _http("POST", "/api/login", save, json={"email": who["email"], "password": who["password"]})


def _stock_of(p, save):
    """문서에 있는 검색 API 로 상품 하나의 현재 재고를 읽는다(이름이 고유하다는 것을 생성 시점에 확인)."""
    return _http("GET", "/api/products", save, params={"q": p["name"]})


class MultiStepGen:
    def __init__(self, text: str):
        self.text = text
        self.rows = requirement_rows(text)
        self.prods = products(text)
        self.coupon = coupon(text)
        self.tests: list[dict] = []
        self.notes: list[dict] = []
        self.seq = 0

    def add(self, reqs, title, steps, area, rule):
        reqs = [r for r in reqs if r]
        self.seq += 1
        self.tests.append({"id": f"TC-MS-{self.seq:02d}", "title": title, "requirement_ids": sorted(set(reqs)),
                           "area": area, "source": "rule-multistep", "rule": rule, "steps": steps})

    def _find(self, pattern):
        return [(r, row) for r, row in self.rows.items() if re.search(pattern, row)]

    def _in_stock(self):
        return [p for p in self.prods if p["stock"] > 0]

    # S1·S2: '연속 N회 실패' — 주체 격리와 연속의 끊김
    def consecutive_counter(self):
        for req, row in self._find(r"연속\s*(\d+)\s*회"):
            n = int(re.search(r"연속\s*(\d+)\s*회", row).group(1))
            codes = re.findall(r"(\d{3})\s*`([A-Z_]+)`", row[row.index("연속"):])   # '연속 N회' 뒤에 나오는 코드 = 잠금
            lock = int(codes[0][0]) if codes else None
            # S1: A 가 N-1 회, B 가 1 회 실패 → A 는 아직 N 회가 아니다
            steps = [_bad_login(BUYER, f"a{i}") for i in range(n - 1)] + [_bad_login(BUYER2, "b0"),
                     _good_login(BUYER, "ok"), _eq("ok.status", 200), _a("ne", "ok.json.token", None)]
            self.add([req], f"S1 다른 회원 실패는 섞이지 않음: buyer1 {n-1}회 + buyer2 1회 실패 → buyer1 로그인 200",
                     steps, "auth", "S1")
            # S1: A 가 잠겨도 B 는 영향 없음
            steps = [_bad_login(BUYER, f"a{i}") for i in range(n)] + [_good_login(BUYER, "locked")]
            if lock:
                steps.append(_eq("locked.status", lock))
            steps += [_good_login(BUYER2, "ok"), _eq("ok.status", 200)]
            self.add([req], f"S1 buyer1 {n}회 실패로 잠겨도 buyer2 로그인 200", steps, "auth", "S1")
            # S2: 성공이 끼면 '연속'이 끊긴다
            steps = ([_bad_login(BUYER, f"a{i}") for i in range(n - 1)] + [_good_login(BUYER, "mid"), _eq("mid.status", 200)]
                     + [_bad_login(BUYER, f"c{i}") for i in range(n - 1)] + [_good_login(BUYER, "ok"), _eq("ok.status", 200)])
            self.add([req], f"S2 {n-1}회 실패 → 성공 → {n-1}회 실패 → 로그인 200 (연속 끊김)", steps, "auth", "S2")

    # S1: 회원별 장바구니
    def cart_isolation(self):
        rows = self._find(r"GET /api/cart")
        p = self._in_stock()[0]
        for req, row in rows:
            self.add([req], "S1 buyer1 장바구니에 담아도 buyer2 장바구니는 비어 있음(소계 0)", [
                _login(BUYER, "u"), _login(BUYER2, "v"),
                _http("POST", "/api/cart/items", "a", auth="u", json={"product_id": p["id"], "qty": 2}),
                _a("lt", "a.status", 300),
                _http("GET", "/api/cart", "c2", auth="v"), _eq("c2.status", 200),
                _a("len_eq", "c2.json.items", 0), _eq("c2.json.subtotal", 0),
                _http("GET", "/api/cart", "c1", auth="u"), _eq("c1.json.subtotal", p["price"] * 2)], "cart_order", "S1")

    # S3: 같은 요청 반복 — 주체·키 두 축
    def repeat_key(self):
        for req, row in self._find(r"같은 회원이 같은 `(\w+)`"):
            key = re.search(r"같은 회원이 같은 `(\w+)`", row).group(1)
            p, q = self._in_stock()[0], self._in_stock()[1]
            order_req = [r for r, rw in self.rows.items() if "`POST /api/orders`" in rw]
            stock_req = [r for r, rw in self.rows.items() if "주문 수량만큼 재고" in rw]

            def cart(auth, prod, qty, save):
                return _http("POST", "/api/cart/items", save, auth=auth, json={"product_id": prod["id"], "qty": qty})

            self.add([req] + stock_req, f"S3 같은 회원·같은 {key} 두 번 → 같은 주문, 재고는 한 번만 감소", [
                _login(BUYER, "u"), cart("u", p, 2, "a1"),
                _http("POST", "/api/orders", "o1", auth="u", json={key: "K-MS-1"}), _eq("o1.status", 201),
                cart("u", p, 1, "a2"),
                _http("POST", "/api/orders", "o2", auth="u", json={key: "K-MS-1"}), _a("lt", "o2.status", 300),
                _eq("o2.json.id", "{{o1.json.id}}"), _eq("o2.json.total", "{{o1.json.total}}"),
                _stock_of(p, "s"), _eq("s.json.items.0.stock", p["stock"] - 2)], "cart_order", "S3")
            self.add([req] + order_req, f"S3 다른 회원이 같은 {key} 로 주문 → 각자 새 주문(남의 주문 반환 금지)", [
                _login(BUYER, "u"), _login(BUYER2, "v"),
                cart("u", p, 1, "a1"), _http("POST", "/api/orders", "o1", auth="u", json={key: "K-MS-2"}),
                _eq("o1.status", 201),
                cart("v", q, 1, "a2"), _http("POST", "/api/orders", "o2", auth="v", json={key: "K-MS-2"}),
                _eq("o2.status", 201), _a("ne", "o2.json.id", "{{o1.json.id}}"),
                _eq("o2.json.items.0.product_id", q["id"]), _eq("o2.json.subtotal", q["price"]),
                _http("GET", "/api/cart", "c", auth="v"), _a("len_eq", "c.json.items", 0)], "cart_order", "S3")
            self.add([req] + order_req, f"S3 같은 회원·다른 {key} → 두 번째도 새 주문", [
                _login(BUYER, "u"), cart("u", p, 1, "a1"),
                _http("POST", "/api/orders", "o1", auth="u", json={key: "K-MS-3a"}), _eq("o1.status", 201),
                cart("u", q, 1, "a2"),
                _http("POST", "/api/orders", "o2", auth="u", json={key: "K-MS-3b"}), _eq("o2.status", 201),
                _a("ne", "o2.json.id", "{{o1.json.id}}"), _eq("o2.json.subtotal", q["price"])], "cart_order", "S3")

    # S4: 여러 상품 · 서로 다른 수량
    def multi_item(self):
        picks = sorted(self._in_stock(), key=lambda x: x["price"])[:3]      # 싼 것 3개(배송비 기준과 무관하게 금액 계산)
        if len(picks) < 3:
            self.notes.append({"note": "재고 있는 상품이 3개 미만이라 S4 생략"})
            return
        qtys = [2, 1, 3]
        lines = list(zip(picks, qtys))
        sub = sum(p["price"] * q for p, q in lines)
        add = [_http("POST", "/api/cart/items", f"a{i}", auth="u", json={"product_id": p["id"], "qty": q})
               for i, (p, q) in enumerate(lines)]
        cart_req = [r for r, rw in self.rows.items() if "subtotal = 각 상품" in rw]
        if cart_req:
            st = [_login(BUYER, "u")] + add + [_http("GET", "/api/cart", "c", auth="u"), _a("len_eq", "c.json.items", 3),
                                               _eq("c.json.subtotal", sub)]
            for i, (p, q) in enumerate(lines):
                st.append(_eq(f"c.json.items.{i}.line_total", p["price"] * q))
            self.add(cart_req, f"S4 서로 다른 상품 3개(수량 2·1·3) → 줄마다 가격×수량, 소계 {sub:,}", st, "calculation", "S4")
        order = [_http("POST", "/api/orders", "o", auth="u", json={}), _eq("o.status", 201)]
        for req, row in self._find(r"주문 수량만큼 재고가 줄어든다"):
            st = [_login(BUYER, "u")] + add + order
            for i, (p, q) in enumerate(lines):
                st += [_stock_of(p, f"s{i}"), _eq(f"s{i}.json.items.0.stock", p["stock"] - q)]
            self.add([req], "S4 3개 상품 주문 → 상품마다 주문 수량만큼 재고 감소", st, "cart_order", "S4")
        for req, row in self._find(r"재고 복구"):
            st = [_login(BUYER, "u")] + add + order + [
                _http("POST", "/api/orders/{{o.json.id}}/cancel", "x", auth="u"), _eq("x.status", 200)]
            for i, (p, q) in enumerate(lines):
                st += [_stock_of(p, f"s{i}"), _eq(f"s{i}.json.items.0.stock", p["stock"])]
            self.add([req], "S4 3개 상품 주문 취소 → 상품마다 재고가 처음 값으로 복구", st, "payment", "S4")

    # S5: 필터 두 개씩 조합
    def filter_pairs(self):
        srch = self.rows
        q_req = [r for r, rw in srch.items() if re.search(r"q\s*가?\s*포함", rw)]
        f_req = [r for r, rw in srch.items() if "함께 쓸 수 있고" in rw]
        s_req = [r for r, rw in srch.items() if "sort=" in rw]
        if not (q_req and f_req):
            return
        names = [p["name"] for p in self.prods]
        if len(set(names)) != len(names):
            self.notes.append({"note": "상품명 중복 — S5 생략"})
            return
        # q: 두 카테고리 이상에 걸치는 부분 문자열 중 가장 많이 걸리는 것(같으면 사전순)
        cands = {}
        for n in names:
            for i in range(len(n) - 1):
                s = n[i:i + 2]
                if " " in s or any(ch.isdigit() for ch in s):   # 숫자 조각은 실제 검색어답지 않아 제외
                    continue
                hit = [p for p in self.prods if s in p["name"]]
                cats = {p["category"] for p in hit}
                if len(cats) >= 2 and len(hit) < len(self.prods):
                    cands[s] = (len(cats), len(hit))
        if not cands:
            self.notes.append({"note": "두 카테고리에 걸치는 검색어 없음 — S5 q 조합 생략"})
            return
        q = sorted(cands, key=lambda s: (-cands[s][0], -cands[s][1], s))[0]
        hitq = [p for p in self.prods if q in p["name"]]
        cat = sorted({p["category"] for p in hitq}, key=lambda c: (-sum(p["category"] == c for p in hitq), c))[0]
        prices = sorted({p["price"] for p in hitq})
        mid = prices[len(prices) // 2]

        def check(params, expect, extra=()):
            st = [_http("GET", "/api/products", "r", params=params), _eq("r.status", 200),
                  _a("len_eq", "r.json.items", len(expect))]
            st += [_a("contains", "r.json.items[*].id", p["id"]) for p in expect]
            return st + list(extra)

        combos = [
            ({"q": q, "category": cat}, lambda p: q in p["name"] and p["category"] == cat, q_req + f_req),
            ({"q": q, "min_price": mid}, lambda p: q in p["name"] and p["price"] >= mid, q_req + f_req),
            ({"q": q, "max_price": mid}, lambda p: q in p["name"] and p["price"] <= mid, q_req + f_req),
        ]
        for params, pred, reqs in combos:
            exp = [p for p in self.prods if pred(p)]
            self.add(reqs, f"S5 {params} → {sorted(p['id'] for p in exp)} 만", check(params, exp), "search", "S5")
        if s_req:
            for sort, field, order in (("price_asc", "price", "asc"), ("name", "name", "asc")):
                for params, pred in (({"q": q, "sort": sort}, lambda p: q in p["name"]),
                                     ({"category": cat, "sort": sort}, lambda p: p["category"] == cat)):
                    exp = [p for p in self.prods if pred(p)]
                    if len(exp) < 2:
                        continue
                    self.add(q_req + f_req + s_req if "q" in params else f_req + s_req,
                             f"S5 {params} → {sorted(p['id'] for p in exp)} 를 {field} {order} 정렬",
                             check(params, exp, [_a("sorted", f"r.json.items[*].{field}", order)]), "search", "S5")

    # S6: 상태 × 동작 표
    def state_table(self):
        flow_req = self._find(r"상태 흐름:\s*([A-Z_ →]+)")
        if not flow_req:
            return
        req, row = flow_req[0]
        flow = re.findall(r"[A-Z]{3,}", re.search(r"상태 흐름:\s*([A-Z_ →]+)", row).group(1))
        bad = re.search(r"(\d{3})\s*`([A-Z_]+)`", row)
        path = re.search(r"`POST (/api/admin/orders/\{id\}/status)`", row).group(1).replace("{id}", "{{o.json.id}}")
        p = self._in_stock()[0]

        def setup(to_index):
            st = [_login(BUYER, "u"), _login(ADMIN, "adm"),
                  _http("POST", "/api/cart/items", "a", auth="u", json={"product_id": p["id"], "qty": 1}),
                  _http("POST", "/api/orders", "o", auth="u", json={}), _eq("o.status", 201)]
            for k in range(1, to_index + 1):
                st += [_http("POST", path, f"t{k}", auth="adm", json={"status": flow[k]}), _eq(f"t{k}.status", 200)]
            return st

        # 관리자: 각 상태에서 다음 단계 외 모든 상태는 거부
        for i, cur in enumerate(flow):
            others = [s for j, s in enumerate(flow) if j not in (i, i + 1)]
            if not others:
                continue
            st = setup(i)
            for k, s in enumerate(others):
                st += [_http("POST", path, f"x{k}", auth="adm", json={"status": s}),
                       _eq(f"x{k}.status", int(bad.group(1)))]
                if bad:
                    st.append(_eq(f"x{k}.json.code", bad.group(2)))
            if i + 1 < len(flow):
                st += [_http("POST", path, "nx", auth="adm", json={"status": flow[i + 1]}), _eq("nx.status", 200),
                       _eq("nx.json.status", flow[i + 1])]
            nxt = f" 후 {flow[i+1]} 는 허용" if i + 1 < len(flow) else ""
            self.add([req], f"S6 {cur} 에서 {others} 로 변경 거부{nxt}",
                     st, "status", "S6")
        # 고객 취소: 상태마다 허용/거부
        for creq, crow in self._find(r"고객 취소.*에서만 가능"):
            allowed = set(re.findall(r"[A-Z]{3,}", re.search(r"은\s*([A-Z, ]+)\s*에서만", crow).group(1)))
            deny = re.search(r"(\d{3})\s*`([A-Z_]+)`", crow)
            cpath = re.search(r"`POST (/api/orders/\{id\}/cancel)`", crow).group(1).replace("{id}", "{{o.json.id}}")
            for i, cur in enumerate(flow):
                st = setup(i) + [_http("POST", cpath, "c", auth="u")]
                if cur in allowed:
                    st += [_eq("c.status", 200), _eq("c.json.status", "CANCELED")]
                elif deny:
                    st += [_eq("c.status", int(deny.group(1))), _eq("c.json.code", deny.group(2))]
                self.add([creq], f"S6 {cur} 상태에서 고객 취소 → {'허용' if cur in allowed else '거부'}",
                         st, "status", "S6")

    # S7: 인증 없음 · 남의 토큰
    def auth_matrix(self):
        acl3 = [r for r, rw in self.rows.items() if "로그인하지 않은 요청은 401" in rw]
        acl2 = [r for r, rw in self.rows.items() if re.search(r"다른 회원의 주문.*404", rw)]
        eps = []
        for m in re.finditer(r"`(GET|POST) (/api/[^`\s?]+)", self.text):
            meth, path = m.group(1), m.group(2)
            if not re.search(r"cart|orders|logout|admin", path) or (meth, path) in eps:
                continue
            eps.append((meth, path))
        p = self._in_stock()[0]
        order = [_login(BUYER, "u"),
                 _http("POST", "/api/cart/items", "a", auth="u", json={"product_id": p["id"], "qty": 1}),
                 _http("POST", "/api/orders", "o", auth="u", json={}), _eq("o.status", 201)]
        body = {"/api/cart/items": {"product_id": p["id"], "qty": 1}}
        for meth, path in eps:
            reqs = acl3 + [r for r, rw in self.rows.items() if f"`{meth} {path}`" in rw and r not in acl3][:1]
            has_id = "{id}" in path
            rp = path.replace("{id}", "{{o.json.id}}")
            st = (order if has_id else []) + [_http(meth, rp, "n", json=body.get(path, {"status": "PREPARING"} if "admin" in path else {}) if meth == "POST" else None),
                                               _eq("n.status", 401)]
            if has_id and "cancel" in path:   # 막혔다면 주인은 그 뒤 정상 취소 가능
                st += [_http(meth, rp, "own", auth="u"), _eq("own.status", 200), _eq("own.json.status", "CANCELED")]
            self.add(reqs, f"S7 토큰 없이 {meth} {path} → 401" + (" · 그 뒤 주인 취소 200" if "cancel" in path else ""),
                     st, "acl", "S7")
            if has_id and "admin" not in path and acl2:
                st = order + [_login(BUYER2, "v"), _http(meth, rp, "n", auth="v"), _eq("n.status", 404)]
                if "cancel" in path:
                    st += [_http(meth, rp, "own", auth="u"), _eq("own.status", 200), _eq("own.json.status", "CANCELED")]
                self.add(acl2, f"S7 다른 회원 토큰으로 {meth} {path} → 404 · 그 뒤 주인 처리 정상", st, "acl", "S7")

    # S8: 환경 행렬
    def env_matrix(self):
        env = self._find(r"Chrome|Firefox|Safari")
        if not env:
            return
        req, row = env[0]
        engines = []
        for word, eng in ENGINE_OF.items():
            if word in row and eng not in engines:
                engines.append(eng)
        ui = [(r, rw) for r, rw in self.rows.items() if r.startswith("REQ-UI")]
        texts = []
        for r, rw in ui:
            for s in re.findall(r"\"([^\"]+)\"", rw):
                texts.append((r, s))
        title = re.search(r"제목\s*\"([^\"]+)\"", " ".join(rw for _, rw in ui))
        for eng in engines:
            st = [{"action": "browser", "engine": eng, "path": "/shop", "save": "pg"}]
            if title:
                st.append(_eq("pg.title", title.group(1)))
            st += [_a("contains", "pg.text", s) for _, s in texts]
            self.add([req] + sorted({r for r, _ in texts}), f"S8 {eng} 에서 화면 고정 문구 {len(texts)}개 전부 표시",
                     st, "ui", "S8")

    def run(self) -> dict:
        for g in (self.consecutive_counter, self.cart_isolation, self.repeat_key, self.multi_item,
                  self.filter_pairs, self.state_table, self.auth_matrix, self.env_matrix):
            g()
        return {"meta": {"planner": "rule-multistep", "provider": None, "is_mock": False, "cost_usd": 0},
                "tests": self.tests, "notes": self.notes, "rejected": [], "skipped": []}


def generate(text: str | None = None) -> dict:
    return MultiStepGen(text or REQ_DOC.read_text(encoding="utf-8")).run()
