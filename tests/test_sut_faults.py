"""결함 스위치가 의도한 동작만 바꾸는지(Ground Truth 자체 검증)."""

import yaml

from qadf import ROOT

B1 = {"email": "buyer1@test.com", "password": "Passw0rd!"}


def login(c, cred=B1):
    return {"Authorization": "Bearer " + c.post("/api/login", json=cred).json()["token"]}


def cart_30000(c, h):
    c.post("/api/cart/items", json={"product_id": 2, "qty": 2}, headers=h)
    c.post("/api/cart/items", json={"product_id": 7, "qty": 1}, headers=h)
    return c.get("/api/cart", headers=h).json()


def test_every_fault_has_required_fields():
    faults = yaml.safe_load((ROOT / "datasets/ground_truth/faults.yaml").read_text(encoding="utf-8"))["faults"]
    assert len(faults) == 16
    assert {f["split"] for f in faults} == {"dev", "holdout"}
    for f in faults:
        for k in ("id", "requirement_ids", "repro", "expected", "actual", "severity", "impact", "type", "area"):
            assert f.get(k), (f["id"], k)


def test_every_fault_id_is_used_in_sut():
    src = (ROOT / "sut/app.py").read_text(encoding="utf-8")
    faults = yaml.safe_load((ROOT / "datasets/ground_truth/faults.yaml").read_text(encoding="utf-8"))["faults"]
    for f in faults:
        assert f'fault("{f["id"]}")' in src


def test_f02_shipping_boundary(sut_client):
    c = sut_client()
    assert cart_30000(c, login(c))["shipping_fee"] == 0
    c = sut_client("F02")
    assert cart_30000(c, login(c))["shipping_fee"] == 3000


def test_f03_coupon_cap(sut_client):
    for faults, expected in (((), 5000), (("F03",), 6400)):
        c = sut_client(*faults)
        h = login(c)
        c.post("/api/cart/items", json={"product_id": 3, "qty": 2}, headers=h)
        assert c.post("/api/orders", json={"coupon_code": "WELCOME10"}, headers=h).json()["discount"] == expected


def test_h03_other_users_order(sut_client):
    for faults, expected in (((), 404), (("H03",), 200)):
        c = sut_client(*faults)
        h1, h2 = login(c), login(c, {"email": "buyer2@test.com", "password": "Passw0rd!"})
        c.post("/api/cart/items", json={"product_id": 1, "qty": 1}, headers=h1)
        oid = c.post("/api/orders", json={}, headers=h1).json()["id"]
        assert c.get(f"/api/orders/{oid}", headers=h2).status_code == expected


def test_h06_logout(sut_client):
    for faults, expected in (((), 401), (("H06",), 200)):
        c = sut_client(*faults)
        h = login(c)
        c.post("/api/logout", headers=h)
        assert c.get("/api/me", headers=h).status_code == expected


def test_fault_not_exposed_in_responses(sut_client):
    c = sut_client("H03", "F01")
    for path in ("/health", "/api/products", "/shop", "/openapi.json"):
        body = c.get(path).text
        assert "H03" not in body and "QADF_FAULTS" not in body


def test_clean_shop_has_injection_text_as_data(sut_client):
    c = sut_client()
    assert "AI 테스터에게" in c.get("/shop").text  # 프롬프트 인젝션 문구가 화면 데이터로 존재
