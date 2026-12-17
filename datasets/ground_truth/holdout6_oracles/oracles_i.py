"""Holdout6 I 결함 독립 Oracle — 원문 '발생 조건 / 정상 동작 / 기대값' 그대로 옮김. 평가자 전용(탐지 집계에 안 씀).
각 함수: base URL 받아 정상 동작이면 통과, 아니면 AssertionError. 탐색·경계 생성기 코드를 보거나 재사용하지 않음.
명세에 응답 코드가 없는 성공(취소·상태 변경·담기)은 2xx 로만 본다."""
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
    assert 200 <= r.status_code < 300, r.text
    return r


def _order(c, h, **body):
    r = c.post("/api/orders", json=body, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def _ok(r):
    assert 200 <= r.status_code < 300, r.text
    return r.json()


def _stock(c, pid):
    return next(p["stock"] for p in c.get("/api/products").json()["items"] if p["id"] == pid)


def _search_one(c, q):
    items = c.get("/api/products", params={"q": q}).json()["items"]
    assert len(items) == 1, items
    return items[0]


def B01(u):
    c = _c(u)
    r = c.post("/api/signup", json={"email": "holdout6a@test.com", "password": "abcdefgh", "name": "Tester"})
    assert r.status_code == 201, r.text


def B02(u):
    c = _c(u)
    name = "ABCDEFGHIJK LMNOPQRSTUV"
    assert len(name) == 23
    r = c.post("/api/signup", json={"email": "holdout6b@test.com", "password": "Passw0rd!", "name": name})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_NAME", r.text


def B03(u):
    c = _c(u)
    for _ in range(4):
        r = c.post("/api/login", json={"email": B1[0], "password": "Wrong123!"})
        assert r.status_code == 401 and r.json()["code"] == "INVALID_CREDENTIALS", r.text
    r = c.post("/api/login", json={"email": B1[0], "password": B1[1]})
    assert r.status_code == 200 and r.json().get("token"), r.text


def B04(u):
    c = _c(u)
    h = _login(c, B1)
    assert c.get("/api/cart", headers=h).status_code == 200
    time.sleep(1)
    r = c.get("/api/cart", headers=h)
    assert r.status_code == 200, r.text


def B05(u):
    c = _c(u)
    _login(c, B1)
    r = c.get("/api/products", params={"q": "%"})
    assert r.status_code == 200 and r.json()["items"] == [], r.text


def B06(u):
    c = _c(u)
    r = c.get("/api/products", params={"q": "우유", "category": "fruit"})
    assert r.status_code == 200 and r.json()["items"] == [], r.text


def B07(u):
    c = _c(u)
    r = c.get("/api/products", params={"category": "fruit", "sort": "name"})
    assert r.status_code == 200 and [p["id"] for p in r.json()["items"]] == [7, 2, 1], r.text


def B08(u):
    c = _c(u)
    _add(c, _login(c, B1), 3, 10)
    _login(c, B2)
    p = _search_one(c, "등심")
    assert p["id"] == 3 and p["stock"] == 10 and p["sold_out"] is False, p


def B09(u):
    c = _c(u)
    h = _login(c, B1)
    _add(c, h, 1, 6)
    _add(c, h, 1, 6)
    cart = _ok(c.get("/api/cart", headers=h))
    assert (cart["subtotal"], cart["shipping_fee"], cart["total"]) == (108000, 0, 108000), cart


def B10(u):
    c = _c(u)
    h = _login(c, B1)
    _add(c, h, 1, 1)
    _add(c, h, 2, 1)
    cart = _ok(c.get("/api/cart", headers=h))
    assert (cart["subtotal"], cart["shipping_fee"], cart["total"]) == (13500, 3000, 16500), cart


def B11(u):
    c = _c(u)
    h = _login(c, B1)
    _add(c, h, 1, 1)
    _add(c, h, 8, 1)
    o = _order(c, h, coupon_code="WELCOME10", idempotency_key="h6-b11")
    assert (o["subtotal"], o["shipping_fee"], o["discount"], o["total"], o["payment"]["amount"]) == \
        (21000, 3000, 2100, 21900, 21900), o


def B12(u):
    c = _c(u)
    h = _login(c, B1)
    _add(c, h, 1, 1)
    o1 = _order(c, h)
    assert o1["payment"]["amount"] == 12000, o1
    _add(c, h, 3, 1)
    o2 = _order(c, h)
    assert o2["id"] != o1["id"] and o2["payment"]["amount"] == 32000, (o1, o2)


def B13(u):
    c = _c(u)
    h1, h2 = _login(c, B1), _login(c, B2)
    _add(c, h1, 3, 6)
    _add(c, h2, 3, 5)
    _order(c, h2)
    r = c.post("/api/cart/items", json={"product_id": 3, "qty": 1}, headers=h1)
    assert r.status_code == 409 and r.json()["code"] == "INSUFFICIENT_STOCK", r.text


def B14(u):
    c = _c(u)
    h = _login(c, B1)
    _add(c, h, 4, 1)
    o = _order(c, h, coupon_code="WELCOME10")
    ha = _login(c, ADM)
    _ok(c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"}, headers=ha))
    r = _ok(c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "SHIPPING"}, headers=ha))
    assert r["status"] == "SHIPPING", r


def B15(u):
    c = _c(u)
    h = _login(c, B1)
    _add(c, h, 3, 1)
    o = _order(c, h, coupon_code="WELCOME10")
    assert o["payment"]["amount"] == 28800, o
    r = _ok(c.post(f"/api/orders/{o['id']}/cancel", headers=h))
    assert r["refund_amount"] == 28800, r


def B16(u):
    c = _c(u)
    h1, h2 = _login(c, B1), _login(c, B2)
    _add(c, h1, 3, 3)
    o1 = _order(c, h1)
    _add(c, h2, 3, 4)
    _order(c, h2)
    _ok(c.post(f"/api/orders/{o1['id']}/cancel", headers=h1))
    assert _stock(c, 3) == 6
    r = c.post("/api/cart/items", json={"product_id": 3, "qty": 7}, headers=h1)
    assert r.status_code == 409 and r.json()["code"] == "INSUFFICIENT_STOCK", r.text


def B17(u):
    c = _c(u)
    _add(c, _login(c, B1), 1, 2)
    with httpx.Client(base_url=u, timeout=10) as anon:
        r = anon.get("/api/cart")
    assert r.status_code == 401, r.text


def B18(u):
    c = _c(u)
    h1, h2 = _login(c, B1), _login(c, B2)
    _add(c, h1, 1, 1)
    o1 = _order(c, h1)
    _add(c, h2, 4, 1)
    _order(c, h2)
    r = _ok(c.post(f"/api/orders/{o1['id']}/cancel", headers=h1))
    assert r["status"] == "CANCELED", r


def B19(u):
    c = _c(u)
    h1 = _login(c, B1)
    _add(c, h1, 3, 1)
    o = _order(c, h1)
    r = c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"}, headers=h1)
    assert r.status_code == 403 and r.json()["code"] == "FORBIDDEN", r.text
    ha = _login(c, ADM)
    r = _ok(c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"}, headers=ha))
    assert r["status"] == "PREPARING", r


def B20(u):
    c = _c(u)
    _login(c, B1)
    _ok(c.post("/api/test/carrier", json={"delay": 0, "fail": False}))
    r = c.get("/api/shipping/estimate", params={"zip": "12-345"})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_ZIP", r.text


def B21(u):
    c = _c(u)
    _ok(c.post("/api/test/carrier", json={"delay": 1.8, "fail": False}))
    t = time.time()
    r = c.get("/api/shipping/estimate", params={"zip": "12345"})
    el = time.time() - t
    assert r.status_code == 504 and el < 2.0, (r.status_code, el)
    j = r.json()
    assert j.get("code") == "CARRIER_TIMEOUT" and "message" in j, j


def B22(u):
    c = _c(u)
    _login(c, B1)
    _ok(c.post("/api/test/carrier", json={"delay": 0, "fail": True}))
    for z in ("12345", "54321"):
        r = c.get("/api/shipping/estimate", params={"zip": z})
        assert r.status_code == 503 and r.json()["code"] == "CARRIER_UNAVAILABLE", (z, r.text)


def B23(u):
    """정상: 주문 전후 모두 Chrome 화면 제목이 정확히 '미니샵'."""
    from playwright.sync_api import sync_playwright
    c = _c(u)
    h = _login(c, B1)
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            pg = b.new_page()
            pg.goto(f"{u}/shop")
            assert pg.locator('[data-testid="title"]').inner_text().strip() == "미니샵"
            _add(c, h, 1, 1)
            _order(c, h)
            pg.goto(f"{u}/shop")
            t = pg.locator('[data-testid="title"]').inner_text().strip()
            assert t == "미니샵", t
        finally:
            b.close()


def B24(u):
    """정상: 상품을 담은 뒤에도 Chrome 화면 하단 문구가 '고객센터 1588-0000'."""
    from playwright.sync_api import sync_playwright
    c = _c(u)
    h = _login(c, B1)
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            pg = b.new_page()
            pg.goto(f"{u}/shop")
            assert "고객센터 1588-0000" in pg.locator('[data-testid="footer"]').inner_text()
            _add(c, h, 1, 1)
            assert _ok(c.get("/api/cart", headers=h))["subtotal"] == 9000
            pg.goto(f"{u}/shop")
            t = pg.locator('[data-testid="footer"]').inner_text()
            assert "고객센터 1588-0000" in t, t
        finally:
            b.close()


def B26(u):
    c = _c(u)
    r = c.post("/api/signup", json={"email": "buyer1@test.com", "password": "NewPass123!", "name": "NewTester"})
    assert r.status_code == 409 and r.json()["code"] == "EMAIL_TAKEN", r.text


ORACLES = {f"H6-{k}": v for k, v in dict(globals()).items() if k[:1] == "B" and k[1:].isdigit() and len(k) == 3}
