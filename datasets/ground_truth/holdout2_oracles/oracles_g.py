"""Holdout2 G(기계 생성) 후보 Oracle — 요구사항(shop_requirements.md)에 명시된 상태코드·오류코드·필드·동작만 비교.
키 = 시드 순서(제외 규칙 적용 후) 번호 G01.. . 평가자 전용(탐지에 안 씀).
요구사항에 기대 동작이 없는 후보(응답 필드·코드가 명세에 없음)는 Oracle 없음 → §3-1 #2 제외."""
import time

import httpx

from oracles_i import ADM, B1, B2, _c, _login, _order  # noqa: F401


def _ship(c, oid, ha, to):
    for st in to:
        assert c.post(f"/api/admin/orders/{oid}/status", json={"status": st}, headers=ha).status_code == 200


def g01(u):  # REQ-PAY-01 취소 → payment.status REFUNDED
    c = _c(u); h = _login(c, B1); o = _order(c, h, 1, 1)
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=h)
    assert r.status_code == 200 and r.json()["payment"]["status"] == "REFUNDED", r.text


def g02(u):  # REQ-ACL-02(본인 주문 조회는 가능) — 본인 주문 조회 200
    c = _c(u); h = _login(c, B1); o = _order(c, h, 1, 1)
    r = c.get(f"/api/orders/{o['id']}", headers=h)
    assert r.status_code == 200 and r.json()["status"] == "PAID", r.text


def g04(u):  # REQ-STAT-02 SHIPPING 취소 → 409 INVALID_STATUS
    c = _c(u); h = _login(c, B1); ha = _login(c, ADM); o = _order(c, h, 1, 1)
    _ship(c, o["id"], ha, ["PREPARING", "SHIPPING"])
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=h)
    assert r.status_code == 409 and r.json()["code"] == "INVALID_STATUS", r.text


def g06(u):  # REQ-ORD-02 쿠폰 할인: 사과 2 (18,000) → 할인 1,800, 배송 3,000, total 19,200
    c = _c(u); h = _login(c, B1)
    o = _order(c, h, 1, 2, coupon_code="WELCOME10")
    assert o["total"] == 19200, o


def g07(u):  # REQ-SRCH-03 price_asc
    c = _c(u)
    ps = c.get("/api/products", params={"sort": "price_asc"}).json()["items"]
    pr = [p["price"] for p in ps]
    assert len(ps) == 8 and pr == sorted(pr), pr


def g08(u):  # REQ-SESS-01 30분 이내는 유효
    c = _c(u); h = _login(c, B1)
    c.post("/api/test/advance-clock", json={"seconds": 1790})
    assert c.get("/api/cart", headers=h).status_code == 200


def g09(u):  # REQ-AUTH-03 이름 21자 → 422 INVALID_NAME
    c = _c(u)
    r = c.post("/api/signup", json={"email": "g09@test.com", "password": "Passw0rd!", "name": "가" * 21})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_NAME", r.text


def g13(u):  # REQ-AUTH-04 로그인 토큰으로 이후 요청
    c = _c(u); h = _login(c, B1)
    assert c.get("/api/cart", headers=h).status_code == 200


def g14(u):  # REQ-STAT-02 PAID 고객 취소 가능
    c = _c(u); h = _login(c, B1); o = _order(c, h, 1, 1)
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=h)
    assert r.status_code == 200 and r.json()["status"] == "CANCELED", r.text


def g15(u):  # REQ-AUTH-03 이름 20자 허용
    c = _c(u)
    r = c.post("/api/signup", json={"email": "g15@test.com", "password": "Passw0rd!", "name": "가" * 20})
    assert r.status_code == 201, r.text


def g16(u):  # REQ-CART-01 qty 1 담기 성공
    c = _c(u); h = _login(c, B1)
    r = c.post("/api/cart/items", json={"product_id": 1, "qty": 1}, headers=h)
    assert r.status_code in (200, 201), r.text
    assert c.get("/api/cart", headers=h).json()["subtotal"] == 9000


def g18(u):  # REQ-SESS-01 1801초 후 401 SESSION_EXPIRED
    c = _c(u); h = _login(c, B1)
    c.post("/api/test/advance-clock", json={"seconds": 1801})
    r = c.get("/api/cart", headers=h)
    assert r.status_code == 401 and r.json()["code"] == "SESSION_EXPIRED", r.text


def g19(u):  # REQ-AUTH-03 가입된 이메일 → 409 EMAIL_TAKEN
    c = _c(u)
    r = c.post("/api/signup", json={"email": "buyer1@test.com", "password": "Passw0rd!", "name": "중복"})
    assert r.status_code == 409 and r.json()["code"] == "EMAIL_TAKEN", r.text


def g21(u):  # REQ-ORD-01 주문 201 PAID
    c = _c(u); h = _login(c, B1)
    o = _order(c, h, 1, 1)
    assert o["status"] == "PAID" and o["payment"]["status"] == "APPROVED" and o["payment"]["amount"] == o["total"], o


def g22(u):  # REQ-CART-01 qty 11 → 422 INVALID_QTY
    c = _c(u); h = _login(c, B1)
    r = c.post("/api/cart/items", json={"product_id": 5, "qty": 11}, headers=h)
    assert r.status_code == 422 and r.json()["code"] == "INVALID_QTY", r.text


def g23(u):  # REQ-CART-03 30,000 미만 배송비 3,000
    c = _c(u); h = _login(c, B1)
    c.post("/api/cart/items", json={"product_id": 1, "qty": 1}, headers=h)
    cv = c.get("/api/cart", headers=h).json()
    assert cv["shipping_fee"] == 3000 and cv["total"] == 12000, cv


def g24(u):  # REQ-CART-02 품절 상품 → 409 SOLD_OUT
    c = _c(u); h = _login(c, B1)
    r = c.post("/api/cart/items", json={"product_id": 6, "qty": 1}, headers=h)
    assert r.status_code == 409 and r.json()["code"] == "SOLD_OUT", r.text


def g25(u):  # REQ-CART-03 장바구니 조회
    c = _c(u); h = _login(c, B1)
    r = c.get("/api/cart", headers=h)
    assert r.status_code == 200 and r.json()["subtotal"] == 0 and r.json()["shipping_fee"] == 0, r.text


def g26(u):  # REQ-CART-01·03 담은 상품이 장바구니에 반영
    c = _c(u); h = _login(c, B1)
    c.post("/api/cart/items", json={"product_id": 4, "qty": 2}, headers=h)
    cv = c.get("/api/cart", headers=h).json()
    assert cv["subtotal"] == 30000 and cv["shipping_fee"] == 0, cv


def g27(u):  # REQ-PAY-01 취소 후 주문 상태 CANCELED
    c = _c(u); h = _login(c, B1); o = _order(c, h, 1, 1)
    c.post(f"/api/orders/{o['id']}/cancel", headers=h)
    assert c.get(f"/api/orders/{o['id']}", headers=h).json()["status"] == "CANCELED"


def g28(u):  # REQ-AUTH-01·04 가입 후 로그인
    c = _c(u)
    assert c.post("/api/signup", json={"email": "g28@test.com", "password": "Passw0rd!", "name": "새회원"}).status_code == 201
    assert c.post("/api/login", json={"email": "g28@test.com", "password": "Passw0rd!"}).status_code == 200


def g29(u):  # REQ-STAT-01 PAID → PREPARING 한 단계
    c = _c(u); h = _login(c, B1); ha = _login(c, ADM); o = _order(c, h, 1, 1)
    r = c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"}, headers=ha)
    assert r.status_code == 200 and r.json()["status"] == "PREPARING", r.text


# 요구사항 근거 · 경계 여부(prereg §6: 숫자 제약 값 또는 그 비교를 바꿈) — Oracle 실행 전 고정
LABELS = {
    1: (["REQ-PAY-01"], False), 2: (["REQ-ACL-02"], False), 4: (["REQ-STAT-02"], False),
    6: (["REQ-ORD-02"], False), 7: (["REQ-SRCH-03"], False), 8: (["REQ-SESS-01"], True),
    9: (["REQ-AUTH-03"], False), 13: (["REQ-AUTH-04"], False), 14: (["REQ-STAT-02", "REQ-PAY-01"], False),
    15: (["REQ-AUTH-03"], True), 16: (["REQ-CART-01"], False), 18: (["REQ-SESS-01"], True),
    19: (["REQ-AUTH-03"], False), 21: (["REQ-ORD-01"], False), 22: (["REQ-CART-01"], True),
    23: (["REQ-CART-03"], False), 24: (["REQ-CART-02"], False), 25: (["REQ-CART-03"], False),
    26: (["REQ-CART-01", "REQ-CART-03"], False), 27: (["REQ-PAY-01"], False), 28: (["REQ-AUTH-01", "REQ-AUTH-04"], False),
    29: (["REQ-STAT-01"], False),
}
NO_ORACLE = {  # §3-1 #2: 바뀌는 것이 명세에 없는 응답 요소
    3: "로그인 안 한 요청의 오류 코드(REQ-ACL-03 은 401 만 규정) — 401 유지",
    5: "만료 세션 삭제 생략 — 이후에도 계속 401 SESSION_EXPIRED, 관측 차이 없음",
    10: "/api/me 응답 — 요구사항에 없음",
    11: "장바구니 줄의 price 필드 — 명세는 subtotal 만 규정(line_total 정상이라 subtotal 정상)",
    12: "주문 시점 재고 재확인 — 장바구니 재고 초과 후 주문 동작이 명세에 없음",
    17: "상품 상세 404 오류 코드 — 요구사항에 없음",
    20: "로그인 응답의 user 필드 — 명세는 token 만 규정",
}
ORACLES = {f"G{k:02d}": globals()[f"g{k:02d}"] for k in LABELS}
