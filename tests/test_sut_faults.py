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
    assert len(faults) == 129  # 수작업 18 + holdout2 I 16 (5ee11cc) + holdout3 I 20 + holdout4 I 25 + holdout5 I 25 + holdout6 I 25
    assert {f["split"] for f in faults} == {"dev", "holdout", "datadep", "holdout2", "holdout3", "holdout4", "holdout5", "holdout6"}
    for f in faults:
        keys = ("id", "requirement_ids", "repro", "expected", "actual", "severity", "impact", "type", "area")
        if f["split"] in ("holdout2", "holdout3", "holdout4", "holdout5", "holdout6"):   # holdout2~6 I 라벨은 impact 없이 고정됨(5ee11cc, 사후 수정 금지)
            keys = tuple(k for k in keys if k != "impact")
        for k in keys:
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


def test_d01_euckr_name(sut_client):
    """D01: EUC-KR 완성형 밖 한글 이름만 500. 흔한 이름은 결함이 켜져도 정상."""
    for faults, rare, common in (((), 201, 201), (("D01",), 500, 201)):
        c = sut_client(*faults)
        r = c.post("/api/signup", json={"email": "d01a@test.com", "password": "Password1!", "name": "김똠"})
        assert r.status_code == rare
        r = c.post("/api/signup", json={"email": "d01b@test.com", "password": "Password1!", "name": "홍길동"})
        assert r.status_code == common


def test_d02_bloom_false_positive(sut_client):
    """D02: crc32(email) % 5 == 0 인 새 이메일만 409."""
    import zlib
    hit = next(f"u{i}@test.com" for i in range(100) if zlib.crc32(f"u{i}@test.com".encode()) % 5 == 0)
    miss = next(f"u{i}@test.com" for i in range(100) if zlib.crc32(f"u{i}@test.com".encode()) % 5 != 0)
    for faults, expected in (((), 201), (("D02",), 409)):
        c = sut_client(*faults)
        assert c.post("/api/signup", json={"email": hit, "password": "Password1!", "name": "가"}).status_code == expected
        assert c.post("/api/signup", json={"email": miss, "password": "Password1!", "name": "가"}).status_code == 201
