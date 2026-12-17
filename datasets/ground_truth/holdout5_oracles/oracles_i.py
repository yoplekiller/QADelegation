"""Holdout5 I 결함 독립 Oracle — 원문 '발생 조건 / 정상 동작 / 기대값' 그대로 옮김. 평가자 전용(탐지 집계에 안 씀).
각 함수: base URL 받아 정상 동작이면 통과, 아니면 AssertionError. 탐색·경계 생성기 코드를 보거나 재사용하지 않음.
명세에 응답 코드가 없는 성공(취소·상태 변경·담기)은 2xx 로만 본다. B01 은 원문 끝의 정정(21자) 값을 쓴다."""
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
    pw = "Abcd1234567890123456!"
    assert len(pw) == 21
    r = c.post("/api/signup", json={"email": "holdout5@test.com", "password": pw, "name": "Tester"})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_PASSWORD", r.text


def B02(u):
    c = _c(u)
    r = c.post("/api/signup", json={"email": "holdout5@test.com", "password": "Passw0rd!", "name": ""})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_NAME", r.text


def B03(u):
    c = _c(u)
    r = c.post("/api/signup", json={"email": "holdout5@test.com", "password": "Passw0rd!", "name": "Tester"})
    assert r.status_code == 201, r.text
    r = c.post("/api/login", json={"email": "holdout5@test.com", "password": "Passw0rd!"})
    assert r.status_code == 200 and r.json().get("token"), r.text
    assert c.get("/api/cart", headers={"Authorization": f"Bearer {r.json()['token']}"}).status_code == 200


def B04(u):
    c = _c(u)
    h1, h2 = _login(c, B1), _login(c, B2)
    _ok(c.post("/api/logout", headers=h1))
    assert c.get("/api/cart", headers=h1).status_code == 401
    r = c.get("/api/cart", headers=h2)
    assert r.status_code == 200, r.text


def B05(u):
    c = _c(u)
    r = c.get("/api/products", params={"q": "fruit"})
    assert r.status_code == 200 and r.json()["items"] == [], r.text


def B06(u):
    c = _c(u)
    r = c.get("/api/products", params={"category": "meat", "min_price": 14000, "max_price": 35000})
    assert r.status_code == 200 and sorted(p["id"] for p in r.json()["items"]) == [3, 4], r.text


def B07(u):
    c = _c(u)
    r = c.get("/api/products", params={"q": "kg", "sort": "price_desc"})
    assert r.status_code == 200 and [p["id"] for p in r.json()["items"]] == [7, 8, 1], r.text


def B08(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 3, 10)
    o = _order(c, h)
    p = _search_one(c, "등심")
    assert p["stock"] == 0 and p["sold_out"] is True, p
    _ok(c.post(f"/api/orders/{o['id']}/cancel", headers=h))
    p = _search_one(c, "등심")
    assert p["stock"] == 10 and p["sold_out"] is False, p


def B09(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 2)
    _add(c, h, 1, 3)
    j = c.get("/api/cart", headers=h).json()
    assert (j["subtotal"], j["shipping_fee"], j["total"]) == (45000, 0, 45000), j


def B10(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 7, 1)
    _add(c, h, 8, 1)
    j = c.get("/api/cart", headers=h).json()
    assert (j["subtotal"], j["shipping_fee"], j["total"]) == (33000, 0, 33000), j


def B11(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 4, 1)
    o = _order(c, h, coupon_code="WELCOME10", idempotency_key="h5-b11")
    assert o["total"] == 16500 and o["payment"]["amount"] == 16500, o


def B12(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 4, 1)
    o1 = _order(c, h, idempotency_key="h5-b12")
    assert o1["payment"]["amount"] == 18000, o1
    _add(c, h, 8, 1)
    r = c.post("/api/orders", json={"coupon_code": "WELCOME10", "idempotency_key": "h5-b12"}, headers=h)
    o2 = _ok(r)
    assert o2["id"] == o1["id"] and o2["payment"]["amount"] == 18000, o2


def B13(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 3, 2)
    _add(c, h, 4, 3)
    _order(c, h, idempotency_key="h5-b13")
    assert (_stock(c, 3), _stock(c, 4)) == (8, 17)


def B14(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 1)
    o = _order(c, h)
    j = _ok(c.post(f"/api/orders/{o['id']}/cancel", headers=h))
    assert j["status"] == "CANCELED", j


def B15(u):
    c = _c(u); h = _login(c, B1); ha = _login(c, ADM)
    _add(c, h, 4, 1)
    o = _order(c, h, coupon_code="WELCOME10")
    _ok(c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"}, headers=ha))
    j = _ok(c.post(f"/api/orders/{o['id']}/cancel", headers=h))
    assert j["status"] == "CANCELED" and j["payment"]["status"] == "REFUNDED" and j["refund_amount"] == 16500, j
    assert _stock(c, 4) == 20


def B16(u):
    c = _c(u); h = _login(c, B1); ha = _login(c, ADM)
    _add(c, h, 3, 1)
    o = _order(c, h)
    for s in ("PREPARING", "SHIPPING", "DELIVERED"):
        j = _ok(c.post(f"/api/admin/orders/{o['id']}/status", json={"status": s}, headers=ha))
        assert j["status"] == s, j


def B17(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 1)
    r = c.post("/api/cart/items", json={"product_id": 1, "qty": 2})
    assert r.status_code == 401, r.text
    j = c.get("/api/cart", headers=h).json()
    assert [(i["product_id"], i["qty"]) for i in j["items"]] == [(1, 1)], j


def B18(u):
    c = _c(u); h = _login(c, B1)
    _add(c, h, 3, 1)
    o = _order(c, h)
    r = c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "PREPARING"}, headers=h)
    assert r.status_code == 403 and r.json()["code"] == "FORBIDDEN", r.text


def B20(u):
    c = _c(u)
    c.post("/api/test/carrier", json={"delay": 0, "fail": False})
    r = c.get("/api/shipping/estimate", params={"zip": "12345ABC"})
    assert r.status_code == 422 and r.json()["code"] == "INVALID_ZIP", r.text


def B21(u):
    c = _c(u)
    c.post("/api/test/carrier", json={"delay": 0, "fail": False})
    assert c.get("/api/shipping/estimate", params={"zip": "12345"}).status_code == 200
    c.post("/api/test/carrier", json={"delay": 0, "fail": True})
    r = c.get("/api/shipping/estimate", params={"zip": "54321"})
    assert r.status_code == 503 and r.json()["code"] == "CARRIER_UNAVAILABLE", r.text


def B22(u):
    c = _c(u)
    c.post("/api/test/carrier", json={"delay": 1.8, "fail": False})
    t = time.monotonic()
    r = c.get("/api/shipping/estimate", params={"zip": "12345"})
    el = time.monotonic() - t
    assert r.status_code == 504 and r.json()["code"] == "CARRIER_TIMEOUT", r.text
    assert el < 2.0, el


def B23(u):
    """정상: 상품 1·4 를 담은 뒤에도 Chrome·Firefox·Safari(WebKit) 모두 결제 버튼 보이고 문구 정확히 '결제하기'."""
    from playwright.sync_api import sync_playwright
    c = _c(u); h = _login(c, B1)
    _add(c, h, 1, 1)
    _add(c, h, 4, 1)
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


def B24(u):
    """정상: '고객센터 1588-0000' 이 화면 하단(상품 목록·결제 버튼 뒤)에 있고, 그 앞(상단)에는 없음. Chrome."""
    from playwright.sync_api import sync_playwright
    _c(u)
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            pg = b.new_page()
            pg.goto(f"{u}/shop")
            text = pg.locator("body").inner_text()
            i_cs, i_pay = text.find("고객센터 1588-0000"), text.find("결제하기")
            assert i_cs > i_pay >= 0, text[:200]
        finally:
            b.close()


def B25(u):
    """정상: API sold_out 은 5 false·6 true, 화면에서 '(품절)' 은 상품 6 에만. Chrome."""
    from playwright.sync_api import sync_playwright
    c = _c(u)
    items = {p["id"]: p for p in c.get("/api/products", params={"category": "dairy"}).json()["items"]}
    assert items[5]["sold_out"] is False and items[6]["sold_out"] is True, items
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            pg = b.new_page()
            pg.goto(f"{u}/shop")
            assert "(품절)" not in pg.locator('[data-testid="product-5"]').inner_text()
            assert "(품절)" in pg.locator('[data-testid="product-6"]').inner_text()
        finally:
            b.close()


def B26(u):
    c = _c(u)
    r = c.post("/api/login", json={"email": "buyer1@test.com", "password": ""})
    assert r.status_code == 401 and r.json()["code"] == "INVALID_CREDENTIALS", r.text


ORACLES = {f"H5-{k}": v for k, v in dict(globals()).items() if k[:1] == "B" and k[1:].isdigit() and len(k) == 3}
