"""Holdout4 I 결함 독립 Oracle — 원문 '발생 조건 / 정상 동작 / 기대값' 그대로 옮김. 평가자 전용(탐지 집계에 안 씀).
각 함수: base URL 받아 정상 동작이면 통과, 아니면 AssertionError. 규칙(경계·다단계) 생성기 코드를 보거나 재사용하지 않음.
명세에 없는 응답 형태(오류 코드 등)는 원문이 '정의되어 있지 않다'고 한 대로 단정하지 않는다(B11·B14·B15)."""
import time

import httpx

B1 = ("buyer1@test.com", "Passw0rd!")
B2 = ("buyer2@test.com", "Passw0rd!")
ADM = ("admin@test.com", "Adm1nPass!")


def _c(u):
    c = httpx.Client(base_url=u, timeout=10)
    assert c.post("/api/test/reset").status_code == 200
    return c


def _login(c, who):
    r = c.post("/api/login", json={"email": who[0], "password": who[1]})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _add(c, h, pid, qty):
    r = c.post("/api/cart/items", json={"product_id": pid, "qty": qty}, headers=h)
    assert r.status_code in (200, 201), r.text
    return r


def _order(c, h, **body):
    r = c.post("/api/orders", json=body, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def _stock(c, pid):
    return next(p["stock"] for p in c.get("/api/products").json()["items"] if p["id"] == pid)


def B01(u):
    c = _c(u)
    r = c.post("/api/signup", json={"email": "newbuyer@test.com@other.com", "password": "Newpass123!", "name": "신규회원"})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_EMAIL", r.text


def B02(u):
    c = _c(u)
    r = c.post("/api/signup", json={"email": "newbuyer@test.com", "password": "Newpass123!", "name": "가나다라마바사아"})
    assert r.status_code == 201, r.text


def B03(u):
    c = _c(u)
    r = c.post("/api/login", json={"email": "buyer1@test.com", "password": "Adm1nPass!"})
    assert r.status_code == 401 and r.json()["code"] == "INVALID_CREDENTIALS", r.text


def B04(u):
    c = _c(u)
    _login(c, B1)
    assert c.post("/api/test/advance-clock", json={"seconds": 1200}).status_code == 200
    hb = _login(c, B2)
    assert c.post("/api/test/advance-clock", json={"seconds": 601}).status_code == 200
    r = c.get("/api/cart", headers=hb)
    assert r.status_code == 200, r.text


def B05(u):
    c = _c(u); _login(c, B1)
    r = c.get("/api/products", params={"category": "fruit", "min_price": 8000, "max_price": 15000})
    assert r.status_code == 200 and [p["id"] for p in r.json()["items"]] == [1], r.text


def B06(u):
    c = _c(u); _login(c, B1)
    r = c.get("/api/products", params={"q": "1kg 사과"})
    assert r.status_code == 200 and r.json()["items"] == [], r.text


def B07(u):
    c = _c(u); _login(c, B1)
    r = c.get("/api/products", params={"category": "fruit", "sort": "name"})
    assert r.status_code == 200 and [p["id"] for p in r.json()["items"]] == [7, 2, 1], r.text


def B08(u):
    c = _c(u); _login(c, B1)
    r = c.get("/api/products", params={"category": "fruit", "sort": "price_ascending"})
    assert r.status_code == 422, r.text


def B09(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 1)
    assert c.get("/api/cart", headers=h).json()["shipping_fee"] == 3000
    _order(c, h)
    j = c.get("/api/cart", headers=h).json()
    assert (j["items"], j["subtotal"], j["shipping_fee"], j["total"]) == ([], 0, 0, 0), j


def B10(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 8)
    r = c.post("/api/cart/items", json={"product_id": 3, "qty": 3}, headers=h)
    assert r.status_code in (200, 201), r.text
    j = c.get("/api/cart", headers=h).json()
    assert j["subtotal"] == 168000 and j["shipping_fee"] == 0, j


def B11(u):
    """정상: 상품금액 9,000 < 최소 10,000 → 할인 적용 금지. 주문 거부 여부·코드는 명세 밖 → 주문이 생기면 discount 0, total 12,000."""
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 1)
    r = c.post("/api/orders", json={"coupon_code": "WELCOME10"}, headers=h)
    if r.status_code == 201:
        j = r.json()
        assert j["discount"] == 0 and j["total"] == 12000, j
    else:
        assert r.status_code >= 400, r.text


def B12(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 4, 1)
    o1 = _order(c, h, idempotency_key="holdout4-order-01")
    r = c.post("/api/orders", json={"idempotency_key": "holdout4-order-01"}, headers=h)
    assert r.status_code in (200, 201), r.text
    assert r.json()["id"] == o1["id"] and r.json()["total"] == 18000, r.text
    assert _stock(c, 4) == 19


def B13(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 2)
    assert _order(c, h, coupon_code="WELCOME10")["total"] == 19200
    _add(c, h, 4, 1)
    j = _order(c, h)
    assert (j["subtotal"], j["shipping_fee"], j["discount"], j["total"]) == (15000, 3000, 0, 18000), j


def B14(u):
    """정상: 재취소 불허(코드는 명세 밖), 재고 10 유지."""
    c = _c(u); h = _login(c, B1)
    _add(c, h, 3, 2)
    o = _order(c, h)
    r1 = c.post(f"/api/orders/{o['id']}/cancel", headers=h)
    assert r1.status_code == 200 and r1.json()["status"] == "CANCELED" and r1.json()["refund_amount"] == 64000, r1.text
    assert _stock(c, 3) == 10
    r2 = c.post(f"/api/orders/{o['id']}/cancel", headers=h)
    assert r2.status_code >= 400, r2.text
    assert _stock(c, 3) == 10


def B15(u):
    """정상: CANCELED → PREPARING 거부, CANCELED 유지(코드는 단정하지 않음)."""
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 1)
    o = _order(c, h)
    assert c.post(f"/api/orders/{o['id']}/cancel", headers=h).status_code == 200
    ha = _login(c, ADM)
    r = c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"}, headers=ha)
    assert r.status_code >= 400, r.text
    assert c.get(f"/api/orders/{o['id']}", headers=h).json()["status"] == "CANCELED"


def B16(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 2)
    o = _order(c, h, coupon_code="WELCOME10")
    assert (o["subtotal"], o["shipping_fee"], o["discount"], o["total"]) == (18000, 3000, 1800, 19200), o
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=h)
    assert r.status_code == 200 and r.json()["refund_amount"] == 19200, r.text


def B18(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 1)
    o = _order(c, h)
    r = c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"})
    assert r.status_code == 401, r.text
    assert c.get(f"/api/orders/{o['id']}", headers=h).json()["status"] == "PAID"


def B19(u):
    c = _c(u)
    r = c.get("/api/cart", headers={"Authorization": "Bearer holdout4-unissued-token"})
    assert r.status_code == 401, r.text


def B20(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 4, 1)
    o = _order(c, h)
    ha = _login(c, ADM)
    for s in ("PREPARING", "SHIPPING"):
        assert c.post(f"/api/admin/orders/{o['id']}/status", json={"status": s}, headers=ha).status_code == 200
    hb = _login(c, B2)
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=hb)
    assert r.status_code == 404 and r.json()["code"] == "NOT_FOUND", r.text


def B21(u):
    c = _c(u); _login(c, B1)
    c.post("/api/test/carrier", json={"delay": 0, "fail": False})
    r = c.get("/api/shipping/estimate", params={"zip": "01234"})
    assert r.status_code == 200, r.text


def B22(u):
    c = _c(u); _login(c, B1)
    c.post("/api/test/carrier", json={"delay": 1.8, "fail": False})
    t = time.monotonic()
    r = c.get("/api/shipping/estimate", params={"zip": "12345"})
    el = time.monotonic() - t
    assert r.status_code == 504 and r.json()["code"] == "CARRIER_TIMEOUT", r.text
    assert el < 2.0, el


def B23(u):
    c = _c(u); _login(c, B1)
    c.post("/api/test/carrier", json={"delay": 0, "fail": True})
    r = c.get("/api/shipping/estimate", params={"zip": "1234"})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_ZIP", r.text


def B25(u):
    """정상: Chrome·Firefox·Safari(WebKit) 모두 결제 버튼 보이고 문구 정확히 '결제하기'. Playwright 실제 브라우저."""
    from playwright.sync_api import sync_playwright
    httpx.post(f"{u}/api/test/reset")
    with sync_playwright() as p:
        for bt in (p.chromium, p.firefox, p.webkit):
            b = bt.launch()
            try:
                pg = b.new_page()
                pg.goto(f"{u}/shop")
                btn = pg.locator('[data-testid="pay-button"]')
                assert btn.is_visible(), bt.name
                assert btn.inner_text().strip() == "결제하기", (bt.name, btn.inner_text())
            finally:
                b.close()


def B26(u):
    c = _c(u)
    r1 = c.post("/api/login", json={"email": "buyer1@test.com", "password": "Wrong123!"})
    r2 = c.post("/api/login", json={"email": "unregistered@test.com", "password": "Wrong123!"})
    for r in (r1, r2):
        assert r.status_code == 401 and r.json()["code"] == "INVALID_CREDENTIALS", r.text


def B27(u):
    c = _c(u); _login(c, B1)
    r = c.get("/api/products", params={"sort": "price_asc"})
    assert r.status_code == 200 and [p["id"] for p in r.json()["items"]] == [5, 2, 6, 1, 8, 4, 7, 3], r.text


ORACLES = {f"H4-{k}": v for k, v in dict(globals()).items() if k[:1] == "B" and k[1:].isdigit() and len(k) == 3}
