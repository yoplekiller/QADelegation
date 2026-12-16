"""Holdout3 I 결함 독립 Oracle — 원문 '발생 조건 / 정상 동작 / 기대값' 그대로 옮김. 평가자 전용(탐지 집계에 안 씀).
각 함수: base URL 받아 정상 동작이면 통과, 아니면 AssertionError. 규칙·패턴 생성기 코드를 보거나 재사용하지 않음."""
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


def _order(c, h, **body):
    r = c.post("/api/orders", json=body, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def B01(u):
    c = _c(u)
    r = c.post("/api/signup", json={"email": "buyer1@test.com", "password": "Newpass123!", "name": "신규회원"})
    assert r.status_code == 409 and r.json()["code"] == "EMAIL_TAKEN", r.text


def B02(u):
    c = _c(u)
    for _ in range(5):
        r = c.post("/api/login", json={"email": "buyer1@test.com", "password": "Wrong123!"})
        assert r.status_code == 401, r.text
    r = c.post("/api/login", json={"email": "buyer2@test.com", "password": "Passw0rd!"})
    assert r.status_code == 200 and r.json().get("token"), r.text


def B03(u):
    c = _c(u)
    bad = {"email": "buyer1@test.com", "password": "Wrong123!"}
    good = {"email": "buyer1@test.com", "password": "Passw0rd!"}
    for _ in range(4):
        assert c.post("/api/login", json=bad).status_code == 401
    assert c.post("/api/login", json=good).status_code == 200
    assert c.post("/api/login", json=bad).status_code == 401
    r = c.post("/api/login", json=good)
    assert r.status_code == 200 and r.json().get("token"), r.text


def B04(u):
    c = _c(u); _login(c, B1)
    ids = [p["id"] for p in c.get("/api/products", params={"q": "1kg", "category": "meat"}).json()["items"]]
    assert ids == [8], ids


def B05(u):
    c = _c(u); _login(c, B1)
    ids = [p["id"] for p in c.get("/api/products", params={"category": "fruit", "sort": "price_asc"}).json()["items"]]
    assert ids == [2, 1, 7], ids


def B06(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 3, 10)
    _order(c, h)
    items = [p for p in c.get("/api/products", params={"q": "한우"}).json()["items"] if p["id"] == 3]
    assert items and items[0]["stock"] == 0 and items[0]["sold_out"] is True, items


def B07(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 2); _add(c, h, 2, 3)
    cart = c.get("/api/cart", headers=h).json()
    assert (cart["subtotal"], cart["shipping_fee"], cart["total"]) == (31500, 0, 31500), cart


def B08(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 3, 1)
    o = _order(c, h, coupon_code="WELCOME10")
    assert (o["subtotal"], o["discount"], o["shipping_fee"], o["total"]) == (32000, 3200, 0, 28800), o


def B09(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 2)
    o = _order(c, h, coupon_code="WELCOME10")
    assert (o["subtotal"], o["shipping_fee"], o["discount"], o["total"]) == (18000, 3000, 1800, 19200), o
    assert o["payment"]["amount"] == 19200 and o["payment"]["status"] == "APPROVED", o


def B10(u):
    c = _c(u); h1 = _login(c, B1); h2 = _login(c, B2)
    _add(c, h1, 1, 1)
    o1 = _order(c, h1, idempotency_key="holdout3-order-01")
    _add(c, h2, 3, 1)
    o2 = _order(c, h2, idempotency_key="holdout3-order-01")
    assert o1["total"] == 12000 and o2["total"] == 32000 and o1["id"] != o2["id"], (o1, o2)


def B11(u):
    c = _c(u); h = _login(c, B1); ha = _login(c, ADM)
    _add(c, h, 1, 1)
    o = _order(c, h)
    for st in ("PREPARING", "SHIPPING"):
        assert c.post(f"/api/admin/orders/{o['id']}/status", json={"status": st}, headers=ha).status_code == 200
    r = c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"}, headers=ha)
    assert r.status_code == 409 and r.json()["code"] == "INVALID_TRANSITION", r.text
    assert c.get(f"/api/orders/{o['id']}", headers=h).json()["status"] == "SHIPPING"


def B12(u):
    c = _c(u); h = _login(c, B1); ha = _login(c, ADM)
    _add(c, h, 2, 2)
    o = _order(c, h)
    assert c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"}, headers=ha).status_code == 200
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=h)
    assert r.status_code == 200, r.text
    x = r.json()
    assert x["status"] == "CANCELED" and x["payment"]["status"] == "REFUNDED" and x["refund_amount"] == 12000, x
    assert c.get("/api/products/2").json()["stock"] == 30


def B13(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 2); _add(c, h, 3, 10)
    o = _order(c, h)
    assert c.post(f"/api/orders/{o['id']}/cancel", headers=h).status_code == 200
    assert c.get("/api/products/1").json()["stock"] == 50
    assert c.get("/api/products/3").json()["stock"] == 10
    r = c.post("/api/cart/items", json={"product_id": 3, "qty": 10}, headers=h)
    assert r.status_code in (200, 201), r.text


def B14(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 1)
    o = _order(c, h)
    r = c.post(f"/api/orders/{o['id']}/cancel")
    assert r.status_code == 401, r.text
    assert c.get(f"/api/orders/{o['id']}", headers=h).json()["status"] == "PAID"


def B15(u):
    c = _c(u); h1 = _login(c, B1); h2 = _login(c, B2)
    _add(c, h1, 2, 1)
    o = _order(c, h1)
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=h2)
    assert r.status_code == 404 and r.json()["code"] == "NOT_FOUND", r.text


def B16(u):
    c = _c(u); _login(c, B1)
    r = c.get("/api/shipping/estimate", params={"zip": "1e004"})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_ZIP", r.text


def B17(u):
    c = _c(u); _login(c, B1)
    c.post("/api/test/carrier", json={"delay": 1.8, "fail": False})
    t = time.monotonic()
    r = c.get("/api/shipping/estimate", params={"zip": "12345"})
    el = time.monotonic() - t
    assert r.status_code == 504 and r.json()["code"] == "CARRIER_TIMEOUT", r.text
    assert el < 2.0, el


def B18(u):
    c = _c(u); _login(c, B1)
    c.post("/api/test/carrier", json={"delay": 0, "fail": True})
    r = c.get("/api/shipping/estimate", params={"zip": "12345"})
    assert r.status_code == 503 and r.json()["code"] == "CARRIER_UNAVAILABLE", r.text


def B19(u):
    """정상: Chrome·Firefox·Safari(WebKit) 모두 제목 '미니샵'. Playwright 실제 브라우저."""
    from playwright.sync_api import sync_playwright
    httpx.post(f"{u}/api/test/reset")
    with sync_playwright() as p:
        for bt in (p.chromium, p.firefox, p.webkit):
            b = bt.launch()
            try:
                pg = b.new_page()
                pg.goto(f"{u}/shop")
                assert pg.title() == "미니샵", (bt.name, pg.title())
                assert pg.locator('[data-testid="title"]').inner_text().strip() == "미니샵", bt.name
            finally:
                b.close()


def B20(u):
    c = _c(u); _login(c, B1)
    assert '<footer data-testid="footer">고객센터 1588-0000</footer>' in c.get("/shop").text


ORACLES = {f"H3-{k}": v for k, v in dict(globals()).items() if k[:1] == "B" and k[1:].isdigit() and len(k) == 3}
