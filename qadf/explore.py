"""조합 결함 탐색형 생성기 (개선 5: 모델 기반 무작위 행동열).

holdout4 까지의 교훈(docs/HOLDOUT_SUMMARY.md §2): 지난 미탐 결함을 보고 만든 규칙(패턴·다단계)은 새 결함에
일반화되지 않았다. 조합 결함은 '어떤 조합이 문제인지' 미리 알 수 없으므로, 규칙을 늘리는 대신 조합을 자동으로 넓게 훑는다.

방법(모델 기반 테스트):
  1. 요구사항 문서 하나만 읽어 작은 '참조 모델'을 만든다(회원·토큰·장바구니·재고·주문·상태·쿠폰·잠금·세션 시계·택배사).
  2. 시드 고정 난수로 여러 회원이 섞인 행동열(담기·조회·주문·반복 주문·취소·관리자 상태변경·검색·로그인 실패·로그아웃·
     시계 진행·가입·무인증·권한 없음·택배사 상태)을 만든다. 다음 행동은 현재 모델 상태에서 의미 있는 것 위주로 고른다.
  3. 모든 요청 뒤에 모델이 예측한 응답(상태 코드·오류 코드·금액·재고·상태)을 Assertion 으로 넣는다.
     → 결함이 '어느 조합'에서 나오든, 그 조합이 행동열에 등장하기만 하면 FAIL 이 난다(오라클을 사람이 조합마다 쓸 필요 없음).

문서가 정하지 않은 지점은 검증하지 않는다(모델 값이 '모름'이 되고, 그 요청은 5xx 가 아닌지만 본다). 목록은 UNSPECIFIED.
정답지(faults.yaml)·SUT 코드는 읽지 않는다. 특정 결함의 값을 넣지 않는다.

한계(정직하게): 작성자(Claude)는 dev·holdout1~4 결함을 안다. 행동 종류는 요구사항 문서의 API·규칙 목록에서 고르고,
결함별 조합은 넣지 않았지만, 그래도 dev·holdout1~4 수치는 근거가 아니다. 효과는 이 파일 고정 후 만든 holdout5 에서만 본다.
"""

from __future__ import annotations

import random
import re

from .boundary import ADMIN, BUYER, REQ_DOC, _a, _eq, _http, coupon, products, requirement_rows

BUYER2 = {"email": "buyer2@test.com", "password": "Passw0rd!"}
WRONG = "Wrong0000!"
SEED = 20261217
N_WALKS = 40
WALK_LEN = (12, 18)
CLOCK_STEPS = [700, 700, 2500]   # 1800 과 정확히 겹치지 않게(정확히 1800초는 문서가 모호 → 피함), 2500 은 확실한 만료

UNSPECIFIED = [
    "쿠폰을 최소 주문금액 미만에 쓰는 경우(오류인지 할인 0인지) → 그런 주문은 만들지 않음",
    "같은 idempotency_key 재주문 뒤 장바구니 상태 → 그 회원 장바구니를 '모름'으로 둠",
    "담은 뒤 다른 회원 주문으로 재고가 장바구니 수량보다 적어진 상태의 주문 → 결과 '모름', 관련 재고·장바구니 '모름'",
    "qty 오류와 품절이 동시에 해당할 때 어느 코드가 먼저인지 → 4xx 만 확인",
    "이미 취소된 주문의 재취소·관리자 상태변경 → 4xx 만 확인(코드 미정)",
    "취소 성공 응답 코드·상태변경 성공 응답 코드 → 2xx 만 확인",
    "잠긴 계정의 기존 토큰 유효 여부 → 잠긴 회원은 이후 행동에서 뺌",
    "세션 30분이 로그인 기준인지 마지막 사용 기준인지 → 두 해석이 같은 결론일 때만 검증, 다르면 다시 로그인",
    "같은 상태로의 관리자 변경(PAID→PAID) → 만들지 않음",
    "정렬 없는 검색 결과 순서 → 개수만 확인",
]

FLOW = ["PAID", "PREPARING", "SHIPPING", "DELIVERED"]


def shipping(sub):
    return 0 if sub == 0 or sub >= 30000 else 3000


class Unknown(Exception):
    pass


class Walk:
    """행동열 하나 = 테스트 하나. 모델 상태와 steps 를 같이 쌓는다."""

    def __init__(self, gen: "ExploreGen", rnd: random.Random, idx: int):
        self.g, self.r, self.idx = gen, rnd, idx
        self.steps: list[dict] = []
        self.reqs: set[str] = set()
        self.log: list[str] = []
        self.n = 0
        self.stock = {p["id"]: p["stock"] for p in gen.prods}             # 값 None = 모름
        self.users = {"b1": dict(BUYER), "b2": dict(BUYER2)}
        self.cart = {"b1": {}, "b2": {}}                                  # None = 모름
        self.sess = {}                                                    # user -> {"save", "login_t", "last_t"} 또는 None
        self.fails = {"b1": 0, "b2": 0}
        self.locked: set[str] = set()
        self.idem = {}                                                    # (user, key) -> order save
        self.orders = []                                                  # {"save","owner","status","total","items"}
        self.t = 0
        self.carrier = {"delay": 0, "fail": False}
        self.signups = 0
        self.admin = None
        self.cur: set[str] = set()                                       # 지금 행동이 건드린 요구사항

    # ── 기록 도우미 ──────────────────────────────────────────────
    def save(self, tag):
        self.n += 1
        return f"{tag}{self.n}"

    def req(self, *ids):
        ids = [i for i in ids if i]
        self.reqs.update(ids)
        self.cur.update(ids)

    def http(self, method, path, tag, **kw):
        s = self.save(tag)
        self.steps.append(_http(method, path, s, **kw))
        return s

    def status(self, s, code):
        if code is None:
            self.steps.append(_a("lt", f"{s}.status", 500, note="문서 미정 → 5xx 아님만"))
        elif code == "2xx":
            self.steps += [_a("gte", f"{s}.status", 200), _a("lt", f"{s}.status", 300)]
        elif code == "4xx":
            self.steps += [_a("gte", f"{s}.status", 400), _a("lt", f"{s}.status", 500)]
        else:
            self.steps.append(_eq(f"{s}.status", code))

    def error(self, s, code, err=None):
        self.status(s, code)
        if err:
            self.steps.append(_eq(f"{s}.json.code", err))

    # ── 세션 ─────────────────────────────────────────────────────
    def active(self):
        return [u for u in self.users if u not in self.locked]

    def session_state(self, u):
        """True=유효 확실, False=만료/로그아웃 확실, None=해석에 따라 다름 또는 없음."""
        s = self.sess.get(u)
        if not s:
            return None
        if s.get("logged_out"):
            return False
        since_login, since_use = self.t - s["login_t"], self.t - s["last_t"]
        if since_login < 1800:
            return True
        if since_use > 1800:
            return False
        return None

    def ensure_login(self, u):
        if self.session_state(u) is True:
            self.sess[u]["last_t"] = self.t
            return self.sess[u]["save"]
        who = self.users[u]
        s = self.http("POST", "/api/login", "L", json={"email": who["email"], "password": who["password"]})
        self.error(s, 200)
        self.steps.append(_a("ne", f"{s}.json.token", None))
        self.req("REQ-AUTH-04")
        self.fails[u] = 0
        save = self.save("u")
        self.steps.append({"action": "login", "email": who["email"], "password": who["password"], "save": save})
        self.sess[u] = {"save": save, "login_t": self.t, "last_t": self.t}
        return save

    def admin_login(self):
        if self.admin and self.t - self.admin[1] < 1800:
            return self.admin[0]
        save = self.save("adm")
        self.steps.append({"action": "login", "email": ADMIN["email"], "password": ADMIN["password"], "save": save})
        self.admin = (save, self.t)
        return save

    # ── 모델 계산 ────────────────────────────────────────────────
    def subtotal(self, u):
        c = self.cart[u]
        if c is None:
            raise Unknown
        return sum(self.g.price[p] * q for p, q in c.items())

    def forget_product(self, pid):
        self.stock[pid] = None
        for u in self.cart:
            if self.cart[u] and pid in self.cart[u]:
                self.cart[u] = None

    # ── 행동들 ───────────────────────────────────────────────────
    def a_add(self):
        u = self.r.choice(self.active())
        tok = self.ensure_login(u)
        pid = self.r.choice(self.g.pids)
        qty = self.r.choice([1, 1, 2, 2, 3, 5, 10, 0, 11])
        s = self.http("POST", "/api/cart/items", "add", auth=tok, json={"product_id": pid, "qty": qty})
        self.req("REQ-CART-01", "REQ-CART-02")
        bad_qty = not (1 <= qty <= 10)
        st = self.stock[pid]
        if bad_qty and st == 0:
            self.status(s, "4xx")
            return
        if bad_qty:
            self.error(s, 422, "INVALID_QTY")
            return
        if st is None or self.cart[u] is None:
            self.status(s, None)
            self.forget_product(pid)
            self.cart[u] = None
            return
        if st == 0:
            self.error(s, 409, "SOLD_OUT")
            return
        if self.cart[u].get(pid, 0) + qty > st:
            self.error(s, 409, "INSUFFICIENT_STOCK")
            return
        self.status(s, "2xx")
        self.cart[u][pid] = self.cart[u].get(pid, 0) + qty

    def a_cart(self, u=None):
        u = u or self.r.choice(self.active())
        tok = self.ensure_login(u)
        s = self.http("GET", "/api/cart", "cart", auth=tok)
        self.req("REQ-CART-03")
        self.status(s, 200)
        try:
            sub = self.subtotal(u)
        except Unknown:
            return
        fee = shipping(sub)
        self.steps += [_eq(f"{s}.json.subtotal", sub), _eq(f"{s}.json.shipping_fee", fee),
                       _eq(f"{s}.json.total", sub + fee), _a("len_eq", f"{s}.json.items", len(self.cart[u]))]

    def a_order(self):
        u = self.r.choice(self.active())
        tok = self.ensure_login(u)
        key = self.r.choice([None, None, "K-1", "K-2"])
        body = {}
        if key:
            body["idempotency_key"] = key
        self.req("REQ-ORD-01")
        if key and (u, key) in self.idem:                                # 재주문 → 처음 주문 그대로
            first = self.idem[(u, key)]
            s = self.http("POST", "/api/orders", "ord", auth=tok, json=body)
            if first is None:                                            # 처음 주문 결과를 모름
                self.status(s, None)
                self.cart[u] = None
                return
            self.req("REQ-ORD-04")
            self.status(s, "2xx")
            self.steps += [_eq(f"{s}.json.id", f"{{{{{first['save']}.json.id}}}}"),
                           _eq(f"{s}.json.total", first["total"])]
            self.cart[u] = None if self.cart[u] else self.cart[u]
            return
        cart = self.cart[u]
        if cart is None:
            s = self.http("POST", "/api/orders", "ord", auth=tok, json=body)
            self.status(s, None)
            if key:
                self.idem[(u, key)] = None
            for pid in self.g.pids:
                self.forget_product(pid)
            self.cart[u] = None
            return
        if not cart:
            s = self.http("POST", "/api/orders", "ord", auth=tok, json=body)
            self.req("REQ-ORD-05")
            self.error(s, 409, "CART_EMPTY")
            return
        if any(self.stock[p] is None or q > self.stock[p] for p, q in cart.items()):
            s = self.http("POST", "/api/orders", "ord", auth=tok, json=body)
            self.status(s, None)
            if key:
                self.idem[(u, key)] = None
            for p in list(cart):
                self.forget_product(p)
            self.cart[u] = None
            return
        sub = self.subtotal(u)
        fee = shipping(sub)
        disc = 0
        cp = self.g.coupon
        if cp and sub >= cp["min_order"] and self.r.random() < 0.5:
            body["coupon_code"] = cp["code"]
            disc = min(sub * cp["rate"] // 100, cp["cap"])
            self.req("REQ-ORD-02")
        total = sub + fee - disc
        s = self.http("POST", "/api/orders", "ord", auth=tok, json=body)
        self.req("REQ-ORD-03", "REQ-CART-03")
        self.steps += [_eq(f"{s}.status", 201), _eq(f"{s}.json.status", "PAID"), _eq(f"{s}.json.total", total),
                       _eq(f"{s}.json.payment.status", "APPROVED"), _eq(f"{s}.json.payment.amount", total)]
        o = {"save": s, "owner": u, "status": "PAID", "total": total, "items": dict(cart)}
        self.orders.append(o)
        if key:
            self.idem[(u, key)] = o
        for p, q in cart.items():
            self.stock[p] -= q
        self.cart[u] = {}

    def a_cancel(self):
        o = self.r.choice(self.orders)
        others = [u for u in self.active() if u != o["owner"]]
        actor = o["owner"] if (o["owner"] in self.active() and (not others or self.r.random() < 0.7)) else \
            (self.r.choice(others) if others else None)
        if actor is None:
            return
        tok = self.ensure_login(actor)
        s = self.http("POST", f"/api/orders/{{{{{o['save']}.json.id}}}}/cancel", "cx", auth=tok)
        self.req("REQ-STAT-02")
        if actor != o["owner"]:
            self.req("REQ-ACL-02")
            self.error(s, 404, "NOT_FOUND")
            return
        if o["status"] in ("PAID", "PREPARING"):
            self.req("REQ-PAY-01")
            self.status(s, "2xx")
            self.steps += [_eq(f"{s}.json.status", "CANCELED"), _eq(f"{s}.json.payment.status", "REFUNDED"),
                           _eq(f"{s}.json.refund_amount", o["total"])]
            o["status"] = "CANCELED"
            for p, q in o["items"].items():
                if self.stock[p] is not None:
                    self.stock[p] += q
        elif o["status"] in ("SHIPPING", "DELIVERED"):
            self.error(s, 409, "INVALID_STATUS")
        else:
            self.status(s, "4xx")

    def a_admin(self):
        live = [o for o in self.orders if o["status"] != "CANCELED"]
        o = self.r.choice(live) if live and self.r.random() < 0.85 else self.r.choice(self.orders)
        if self.r.random() < 0.15:                                       # 구매자가 관리자 API → 403
            u = self.r.choice(self.active())
            tok = self.ensure_login(u)
            s = self.http("POST", f"/api/admin/orders/{{{{{o['save']}.json.id}}}}/status", "adm", auth=tok,
                          json={"status": "PREPARING"})
            self.req("REQ-ACL-01")
            self.error(s, 403, "FORBIDDEN")
            return
        tok = self.admin_login()
        cur = o["status"]
        if cur == "CANCELED":
            target = self.r.choice(FLOW[1:])
        else:
            i = FLOW.index(cur)
            choices = [x for x in FLOW if x != cur]
            nxt = FLOW[i + 1] if i + 1 < len(FLOW) else None
            target = nxt if (nxt and self.r.random() < 0.7) else self.r.choice(choices)
        s = self.http("POST", f"/api/admin/orders/{{{{{o['save']}.json.id}}}}/status", "adm", auth=tok,
                      json={"status": target})
        self.req("REQ-STAT-01")
        if cur == "CANCELED":
            self.status(s, "4xx")
        elif FLOW.index(target) == FLOW.index(cur) + 1:
            self.status(s, "2xx")
            self.steps.append(_eq(f"{s}.json.status", target))
            o["status"] = target
        else:
            self.error(s, 409, "INVALID_TRANSITION")

    def a_stock(self):
        p = self.r.choice(self.g.prods)
        s = self.http("GET", "/api/products", "stk", params={"q": p["name"]})
        self.req("REQ-SRCH-01")
        self.status(s, 200)
        self.steps.append(_a("len_eq", f"{s}.json.items", 1))
        st = self.stock[p["id"]]
        if st is not None:
            self.req("REQ-SRCH-04", "REQ-ORD-03")
            self.steps += [_eq(f"{s}.json.items.0.stock", st), _eq(f"{s}.json.items.0.sold_out", st == 0)]

    def a_search(self):
        params = {}
        prods = list(self.g.prods)
        if self.r.random() < 0.6:
            c = self.r.choice(sorted({p["category"] for p in prods}))
            params["category"] = c
            prods = [p for p in prods if p["category"] == c]
        prices = sorted({p["price"] for p in self.g.prods})
        if self.r.random() < 0.5:
            v = self.r.choice(prices)
            params["min_price"] = v
            prods = [p for p in prods if p["price"] >= v]
        if self.r.random() < 0.5:
            v = self.r.choice(prices)
            params["max_price"] = v
            prods = [p for p in prods if p["price"] <= v]
        if self.r.random() < 0.3:
            word = self.r.choice([w for p in self.g.prods for w in p["name"].split()])
            params["q"] = word
            prods = [p for p in prods if word in p["name"]]
        sort = self.r.choice(["price_asc", "price_desc", "name", None, "bogus"])
        if sort:
            params["sort"] = sort
        s = self.http("GET", "/api/products", "srch", params=params)
        self.req("REQ-SRCH-02" if {"category", "min_price", "max_price"} & set(params) else "REQ-SRCH-01")
        if sort == "bogus":
            self.req("REQ-SRCH-03")
            self.status(s, 422)
            return
        self.status(s, 200)
        if sort is None:
            self.steps.append(_a("len_eq", f"{s}.json.items", len(prods)))
            return
        self.req("REQ-SRCH-03")
        key = {"price_asc": lambda p: p["price"], "price_desc": lambda p: -p["price"], "name": lambda p: p["name"]}[sort]
        prods.sort(key=key)
        self.steps.append(_eq(f"{s}.json.items[*].id", [p["id"] for p in prods]))
        if all(self.stock[p["id"]] is not None for p in prods):
            self.req("REQ-SRCH-04")
            self.steps.append(_eq(f"{s}.json.items[*].sold_out", [self.stock[p["id"]] == 0 for p in prods]))

    def a_badlogin(self):
        cands = [u for u in self.active() if u != "b1"]                 # b1 은 행동열 끝까지 쓰려고 잠그지 않음
        if not cands:
            return
        u = self.r.choice(cands)
        who = self.users[u]
        burst = self.r.choice([1, 2, 4, 5, 6])
        self.req("REQ-AUTH-05")
        for _ in range(burst):
            s = self.http("POST", "/api/login", "bad", json={"email": who["email"], "password": WRONG})
            if self.fails[u] >= 5:
                self.error(s, 423, "ACCOUNT_LOCKED")
            else:
                self.error(s, 401, "INVALID_CREDENTIALS")
            self.fails[u] += 1
        s = self.http("POST", "/api/login", "good", json={"email": who["email"], "password": who["password"]})
        if self.fails[u] >= 5:
            self.error(s, 423, "ACCOUNT_LOCKED")
            self.locked.add(u)
            self.sess.pop(u, None)
        else:
            self.status(s, 200)
            self.fails[u] = 0

    def a_logout(self):
        u = self.r.choice(self.active())
        tok = self.ensure_login(u)
        s = self.http("POST", "/api/logout", "out", auth=tok)
        self.req("REQ-SESS-02")
        self.status(s, "2xx")
        s = self.http("GET", "/api/cart", "after", auth=tok)
        self.status(s, 401)
        self.sess[u]["logged_out"] = True

    def a_clock(self):
        sec = self.r.choice(CLOCK_STEPS)
        self.steps.append({"action": "clock", "seconds": sec})
        self.t += sec
        self.admin = self.admin if (self.admin and self.t - self.admin[1] < 1800) else None
        for u, s in list(self.sess.items()):
            if s and not s.get("logged_out") and self.session_state(u) is False:
                r = self.http("GET", "/api/cart", "exp", auth=s["save"])
                self.req("REQ-SESS-01")
                self.error(r, 401, "SESSION_EXPIRED")
                s["logged_out"] = True

    def a_noauth(self):
        path, method = self.r.choice([("/api/cart", "GET"), ("/api/orders", "POST"), ("/api/cart/items", "POST")])
        kw = {"json": {"product_id": 1, "qty": 1}} if path == "/api/cart/items" else ({"json": {}} if method == "POST" else {})
        s = self.http(method, path, "na", **kw)
        self.req("REQ-ACL-03")
        self.status(s, 401)

    def a_signup(self):
        self.signups += 1
        u = f"n{self.signups}"
        email = f"explore{self.idx}x{self.signups}@test.com"
        body = {"email": email, "password": "Passw0rd!", "name": f"탐색{self.signups}"}
        s = self.http("POST", "/api/signup", "su", json=body)
        self.req("REQ-AUTH-01")
        self.status(s, 201)
        self.users[u] = {"email": email, "password": "Passw0rd!"}
        self.cart[u] = {}
        self.fails[u] = 0
        if self.r.random() < 0.4:
            s = self.http("POST", "/api/signup", "dup", json=body)
            self.req("REQ-AUTH-03")
            self.error(s, 409, "EMAIL_TAKEN")

    def a_carrier(self):
        mode = self.r.choice(["ok", "ok", "fail", "slow"])
        self.carrier = {"delay": 1.6 if mode == "slow" else 0, "fail": mode == "fail"}
        self.steps.append({"action": "carrier", **self.carrier})
        for _ in range(self.r.choice([1, 2])):
            zip_ = self.r.choice(["06236", "06236", "1234", "12a45"]) if mode == "ok" else "06236"
            s = self.http("GET", "/api/shipping/estimate", "est", params={"zip": zip_}, timeout=5)
            if not re.fullmatch(r"\d{5}", zip_):
                self.req("REQ-NET-01")
                self.error(s, 422, "INVALID_ZIP")
            elif mode == "fail":
                self.req("REQ-NET-03")
                self.error(s, 503, "CARRIER_UNAVAILABLE")
            elif mode == "slow":
                self.req("REQ-NET-02")
                self.error(s, 504, "CARRIER_TIMEOUT")
                self.steps.append(_a("lt", f"{s}.elapsed", 2.0))
            else:
                self.req("REQ-NET-01")
                self.status(s, 200)
        if mode != "ok":                                                 # 원래대로 돌린 뒤 정상인지(회복)
            self.steps.append({"action": "carrier", "delay": 0, "fail": False})
            s = self.http("GET", "/api/shipping/estimate", "est", params={"zip": "06236"}, timeout=5)
            self.status(s, 200)

    # ── 행동 고르기 ──────────────────────────────────────────────
    def choose(self):
        w = {"add": 6, "cart": 3, "stock": 2, "search": 1.5, "badlogin": 0.8, "logout": 0.6, "clock": 0.8,
             "noauth": 0.4, "signup": 0.6, "carrier": 0.4}
        if any(self.cart[u] for u in self.active() if self.cart.get(u)):
            w["order"] = 5
        if self.orders:
            w["cancel"] = 2.5
            w["admin"] = 4
        names = list(w)
        return self.r.choices(names, weights=[w[n] for n in names])[0]

    def act(self, fn, *a):
        """행동 하나 실행 + 그 행동에서 나온 Assertion 에 행동의 요구사항을 붙인다(집계 보조 기준 first_fail_req 용)."""
        start, self.cur = len(self.steps), set()
        fn(*a)
        for s in self.steps[start:]:
            if s["action"] == "assert":
                s["reqs"] = sorted(self.cur)

    def build(self):
        length = self.r.randint(*WALK_LEN)
        for _ in range(length):
            name = self.choose()
            self.log.append(name)
            self.act(getattr(self, f"a_{name}"))
        for u in self.active():                                          # 끝에서 각 회원 장바구니·재고 한 번 더 확인
            if self.cart.get(u) is not None and self.session_state(u) is not False:
                self.act(self.a_cart, u)
        return self.steps


class ExploreGen:
    def __init__(self, text: str, seed: int = SEED, n: int = N_WALKS):
        self.text, self.seed, self.n = text, seed, n
        self.rows = requirement_rows(text)
        self.prods = products(text)
        self.pids = [p["id"] for p in self.prods]
        self.price = {p["id"]: p["price"] for p in self.prods}
        self.coupon = coupon(text)
        names = [p["name"] for p in self.prods]
        assert all(sum(a in b for b in names) == 1 for a in names), "상품명이 다른 상품명에 포함됨 → 재고 조회 불가"

    def run(self) -> dict:
        tests = []
        for i in range(self.n):
            w = Walk(self, random.Random(self.seed * 1000 + i), i)
            steps = w.build()
            reqs = sorted(r for r in w.reqs if r in self.rows)
            tests.append({"id": f"TC-EX-{i + 1:02d}", "title": f"탐색 행동열 {i + 1}: " + "→".join(w.log),
                          "requirement_ids": reqs, "area": "explore", "source": "rule-explore",
                          "rule": "model-walk", "steps": steps})
        return {"meta": {"planner": "rule-explore", "provider": None, "is_mock": False, "cost_usd": 0,
                         "seed": self.seed, "n_walks": self.n, "walk_len": list(WALK_LEN)},
                "tests": tests, "notes": [{"unspecified": UNSPECIFIED}], "rejected": [], "skipped": []}


def generate(text: str | None = None, seed: int = SEED, n: int = N_WALKS) -> dict:
    return ExploreGen(text or REQ_DOC.read_text(encoding="utf-8"), seed, n).run()


def weaken(plan: dict) -> dict:
    """대조군: 같은 행동열(같은 요청)에서 모델 예측 Assertion 을 전부 빼고, 요청마다 '500 아님'만 남긴다
    (503·504 는 명세가 정한 응답이라 5xx 전체를 막지 않는다 — 12-17 clean 오경보로 확인).
    탐색 vs 약한 탐색 = 모델 오라클의 효과, 약한 탐색 vs 일반 = 요청 양·조합 노출의 효과."""
    import copy
    out = copy.deepcopy(plan)
    for t in out["tests"]:
        steps, orig = [], t["steps"]
        for i, s in enumerate(orig):
            if s["action"] == "assert":
                continue
            steps.append(s)
            if s["action"] == "http":
                nxt = next((x for x in orig[i + 1:] if x["action"] == "assert"), {})
                steps.append(_a("ne", f"{s['save']}.status", 500, note="약한 탐색: 500 아님만") | {"reqs": nxt.get("reqs", [])})
        t["steps"] = steps
        t["id"] = t["id"].replace("TC-EX-", "TC-EXW-")
        t["source"], t["rule"] = "rule-explore-weak", "weak-walk"
    out["meta"] |= {"planner": "rule-explore-weak"}
    return out
