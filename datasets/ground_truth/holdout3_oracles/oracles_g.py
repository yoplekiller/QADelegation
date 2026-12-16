"""Holdout3 G(기계 생성) 후보 Oracle — 요구사항(shop_requirements.md)에 명시된 상태코드·오류코드·필드·동작만 비교.
키 = qadf/holdout3.candidates_in_order() 에서 제외 규칙 통과한 순서 번호 G01..G21. 평가자 전용(탐지에 안 씀).
작성 시점: 어떤 계획도 holdout3 로 실행하기 전. 기대 동작이 명세에 없는 후보는 NO_ORACLE(§3-1 #2),
holdout3 I 결함과 모든 요청에서 응답이 같은 후보는 DUP_I(§3-1 #4)로 제외."""
import httpx  # noqa: F401

from oracles_i import ADM, B1, _add, _c, _login, _order


def _o(c, h, pid, qty, **kw):
    _add(c, h, pid, qty)
    return _order(c, h, **kw)


def g01(u):  # REQ-CART-03 subtotal = 가격×수량
    c = _c(u); h = _login(c, B1); _add(c, h, 1, 1)
    cv = c.get("/api/cart", headers=h).json()
    assert cv["subtotal"] == 9000 and cv["total"] == 12000, cv


def g02(u):  # REQ-CART-02 누적 수량이 재고 초과 → 409 INSUFFICIENT_STOCK
    c = _c(u); h = _login(c, B1); _add(c, h, 3, 6)
    r = c.post("/api/cart/items", json={"product_id": 3, "qty": 5}, headers=h)
    assert r.status_code == 409 and r.json()["code"] == "INSUFFICIENT_STOCK", r.text


def g03(u):  # REQ-CART-01 qty 1 허용
    c = _c(u); h = _login(c, B1)
    r = c.post("/api/cart/items", json={"product_id": 1, "qty": 1}, headers=h)
    assert r.status_code in (200, 201), r.text


def g04(u):  # REQ-AUTH-03 이름 21자 → 422 INVALID_NAME
    c = _c(u)
    r = c.post("/api/signup", json={"email": "g04@test.com", "password": "Passw0rd!", "name": "가" * 21})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_NAME", r.text


def g06(u):  # REQ-AUTH-03 이름 1자 허용
    c = _c(u)
    r = c.post("/api/signup", json={"email": "g06@test.com", "password": "Passw0rd!", "name": "가"})
    assert r.status_code == 201, r.text


def g07(u):  # REQ-AUTH-01·04 가입 후 그 계정으로 로그인
    c = _c(u)
    assert c.post("/api/signup", json={"email": "g07@test.com", "password": "Passw0rd!", "name": "새회원"}).status_code == 201
    r = c.post("/api/login", json={"email": "g07@test.com", "password": "Passw0rd!"})
    assert r.status_code == 200 and r.json().get("token"), r.text


def g09(u):  # REQ-ORD-02 사과 2(18,000)+쿠폰 → 할인 1,800, total 19,200
    c = _c(u); h = _login(c, B1)
    o = _o(c, h, 1, 2, coupon_code="WELCOME10")
    assert o["discount"] == 1800 and o["total"] == 19200, o


def g10(u):  # REQ-STAT-01 관리자 PAID → PREPARING
    c = _c(u); h = _login(c, B1); ha = _login(c, ADM); o = _o(c, h, 1, 1)
    r = c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"}, headers=ha)
    assert r.status_code == 200 and r.json()["status"] == "PREPARING", r.text
    assert c.get(f"/api/orders/{o['id']}", headers=h).json()["status"] == "PREPARING"


def g11(u):  # REQ-SRCH-02 max_price=9000 → 9,000원 이하만
    c = _c(u)
    items = c.get("/api/products", params={"max_price": 9000}).json()["items"]
    assert items and all(p["price"] <= 9000 for p in items) and {1, 2, 5, 6} == {p["id"] for p in items}, items


def g12(u):  # REQ-AUTH-05 5회 실패 후 6번째 올바른 비밀번호 → 423
    c = _c(u)
    for _ in range(5):
        assert c.post("/api/login", json={"email": "buyer1@test.com", "password": "Wrong123!"}).status_code == 401
    r = c.post("/api/login", json={"email": "buyer1@test.com", "password": "Passw0rd!"})
    assert r.status_code == 423 and r.json()["code"] == "ACCOUNT_LOCKED", r.text


def g13(u):  # REQ-STAT-01 관리자 PAID → PREPARING (g10 과 같은 조건, 다른 후보)
    g10(u)


def g14(u):  # REQ-PAY-01 취소 → status CANCELED
    c = _c(u); h = _login(c, B1); o = _o(c, h, 1, 1)
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=h)
    assert r.status_code == 200 and r.json()["status"] == "CANCELED", r.text


def g15(u):  # REQ-ORD-03 주문 수량만큼 재고 감소
    c = _c(u); h = _login(c, B1); _o(c, h, 1, 2)
    assert c.get("/api/products", params={"q": "사과"}).json()["items"][0]["stock"] == 48


def g16(u):  # REQ-AUTH-05 로그인 실패 401 INVALID_CREDENTIALS
    c = _c(u)
    r = c.post("/api/login", json={"email": "buyer1@test.com", "password": "Wrong123!"})
    assert r.status_code == 401 and r.json()["code"] == "INVALID_CREDENTIALS", r.text


def g17(u):  # REQ-PAY-01 취소 → payment.status REFUNDED
    c = _c(u); h = _login(c, B1); o = _o(c, h, 1, 1)
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=h)
    assert r.status_code == 200 and r.json()["payment"]["status"] == "REFUNDED", r.text


def g18(u):  # REQ-AUTH-05 5회 실패 후 6번째 → 423 (g12 와 같은 조건, 다른 후보)
    g12(u)


def g21(u):  # REQ-AUTH-01 이메일 형식 오류 → 422 INVALID_EMAIL
    c = _c(u)
    r = c.post("/api/signup", json={"email": "not-an-email", "password": "Passw0rd!", "name": "테스트"})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_EMAIL", r.text


# 요구사항 근거 · 경계 여부(prereg §6: 숫자 제약 값 또는 그 비교 대상을 바꿈 — holdout2 B05·B06 선례) — Oracle 실행 전 고정
LABELS = {
    1: (["REQ-CART-03"], False), 2: (["REQ-CART-02"], True), 3: (["REQ-CART-01"], True),
    4: (["REQ-AUTH-03"], True), 6: (["REQ-AUTH-03"], True), 7: (["REQ-AUTH-01", "REQ-AUTH-04"], False),
    9: (["REQ-ORD-02"], False), 10: (["REQ-STAT-01"], False), 11: (["REQ-SRCH-02"], True),
    12: (["REQ-AUTH-05"], False), 13: (["REQ-STAT-01"], False), 14: (["REQ-PAY-01"], False),
    15: (["REQ-ORD-03"], False), 16: (["REQ-AUTH-05"], False), 17: (["REQ-PAY-01"], False),
    18: (["REQ-AUTH-05"], True), 21: (["REQ-AUTH-01"], False),
}
NO_ORACLE = {  # §3-1 #2: 바뀌는 것이 명세에 없는 응답 요소
    5: "주문 시점 재고 재확인 — 장바구니에 담긴 뒤 재고가 줄었을 때 주문 동작이 명세에 없음",
    8: "장바구니 줄의 price 필드 — 명세는 subtotal·shipping_fee·total 만 규정(line_total 정상)",
    19: "없는 쿠폰 오류 코드 — 요구사항에 없음",
}
DUP_I = {  # §3-1 #4: holdout3 I 결함과 도달 가능한 모든 요청에서 응답이 같음
    20: "H3-B17(택배사 시간 초과 시 504 + CARRIER_UNAVAILABLE)과 동일",
}
ORACLES = {f"G{k:02d}": globals()[f"g{k:02d}"] for k in LABELS}
