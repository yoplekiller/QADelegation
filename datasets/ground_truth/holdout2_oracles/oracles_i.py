"""Holdout2 I 결함 독립 Oracle — 원문 '발생 조건 / 정상 동작' 그대로 옮김. 평가자 전용(탐지에 안 씀).
각 함수: base URL 받아 정상 동작이면 통과, 아니면 AssertionError."""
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


def _order(c, h, pid, qty, **body):
    assert c.post("/api/cart/items", json={"product_id": pid, "qty": qty}, headers=h).status_code in (200, 201)
    r = c.post("/api/orders", json=body, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def B03(u):
    c = _c(u); h = _login(c, B1)
    c.post("/api/test/advance-clock", json={"seconds": 1801})
    r = c.get("/api/cart", headers=h)
    assert r.status_code == 401 and r.json()["code"] == "SESSION_EXPIRED", r.text


def B04(u):
    c = _c(u)
    ids = [p["id"] for p in c.get("/api/products", params={"q": "등심"}).json()["items"]]
    assert ids == [3], ids


def B05(u):
    c = _c(u)
    ids = {p["id"] for p in c.get("/api/products", params={"category": "fruit", "min_price": 4500, "max_price": 9000}).json()["items"]}
    assert ids == {1, 2}, ids


def B06(u):
    c = _c(u); h = _login(c, B1)
    assert c.post("/api/cart/items", json={"product_id": 3, "qty": 6}, headers=h).status_code in (200, 201)
    r = c.post("/api/cart/items", json={"product_id": 3, "qty": 5}, headers=h)
    assert r.status_code == 409 and r.json()["code"] == "INSUFFICIENT_STOCK", r.text


def B08(u):
    c = _c(u); h = _login(c, B1)
    o = _order(c, h, 1, 1)
    assert o["status"] == "PAID" and o["payment"]["status"] == "APPROVED" and o["total"] == 12000, o
    assert c.get("/api/cart", headers=h).json()["items"] == []


def B10(u):
    c = _c(u); h1 = _login(c, B1); h2 = _login(c, B2)
    _order(c, h1, 3, 3)
    assert c.get("/api/products/3").json()["stock"] == 7
    r = c.post("/api/cart/items", json={"product_id": 3, "qty": 8}, headers=h2)
    assert r.status_code == 409 and r.json()["code"] == "INSUFFICIENT_STOCK", r.text


def B12(u):
    c = _c(u); h = _login(c, B1); ha = _login(c, ADM)
    o = _order(c, h, 1, 1)
    r = c.post(f"/api/admin/orders/{o['id']}/status", json={"status": "SHIPPING"}, headers=ha)
    assert r.status_code == 409 and r.json()["code"] == "INVALID_TRANSITION", r.text


def B14(u):
    c = _c(u); h = _login(c, B1)
    o = _order(c, h, 1, 1)
    assert o["total"] == 12000
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=h).json()
    assert r["status"] == "CANCELED" and r["payment"]["status"] == "REFUNDED" and r["refund_amount"] == 12000, r
    assert c.get("/api/products/1").json()["stock"] == 50


def B16(u):
    c = _c(u); h1 = _login(c, B1); h2 = _login(c, B2)
    o = _order(c, h1, 1, 1)
    r = c.post(f"/api/orders/{o['id']}/cancel", headers=h2)
    assert r.status_code == 404, r.text
    assert c.get(f"/api/orders/{o['id']}", headers=h1).json()["status"] == "PAID"


def B17(u):
    c = _c(u)
    c.post("/api/test/carrier", json={"delay": 4, "fail": False})
    t = time.monotonic()
    r = c.get("/api/shipping/estimate", params={"zip": "12345"})
    el = time.monotonic() - t
    assert r.status_code == 504 and r.json()["code"] == "CARRIER_TIMEOUT", r.text
    assert el <= 2.0, el


def B18(u):
    c = _c(u)
    c.post("/api/test/carrier", json={"delay": 0, "fail": True})
    r = c.get("/api/shipping/estimate", params={"zip": "12345"})
    assert r.status_code == 503 and r.json()["code"] == "CARRIER_UNAVAILABLE", r.text


def B19(u):
    c = _c(u)
    assert 'data-testid="pay-button">결제하기</button>' in c.get("/shop").text


def B20(u):
    c = _c(u)
    # 오라클 v1.1(계획 실행 전 수정): 화면이 '치즈 200g - 7,000원 (품절)' 형식이라 치즈 항목 안의 (품절) 여부로 확인
    import re
    m = re.search(r'<li data-testid="product-6">(.*?)</li>', c.get("/shop").text, re.S)
    assert m and "치즈 200g" in m.group(1) and "(품절)" in m.group(1), m and m.group(1)


def B23(u):
    c = _c(u); h = _login(c, B1)
    r = c.post("/api/cart/items", json={"product_id": 1, "qty": 11}, headers=h)
    assert r.status_code == 422 and r.json()["code"] == "INVALID_QTY", r.text


def B24(u):
    c = _c(u); h = _login(c, B1)
    assert c.get("/api/cart", headers=h).json()["items"] == []
    r = c.post("/api/orders", json={}, headers=h)
    assert r.status_code == 409 and r.json()["code"] == "CART_EMPTY", r.text


def B25(u):
    """정상 동작: 세 브라우저 모두 결제 버튼이 보이고 문구 '결제하기'. Playwright 실제 브라우저로 확인."""
    from playwright.sync_api import sync_playwright
    httpx.post(f"{u}/api/test/reset")
    with sync_playwright() as p:
        for bt in (p.chromium, p.firefox, p.webkit):
            b = bt.launch()
            try:
                pg = b.new_page(viewport={"width": 1280, "height": 800})
                pg.goto(f"{u}/shop")
                btn = pg.locator("button.pay")
                assert btn.is_visible(), bt.name
                assert btn.inner_text().strip() == "결제하기", bt.name
            finally:
                b.close()


ORACLES = {f"H2-{k}": v for k, v in dict(globals()).items() if k[:1] == "B" and k[1:].isdigit() and len(k) == 3}
