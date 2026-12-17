"""Holdout5 I 결함 스위치 삽입 (docs/HOLDOUT5_PREREG.md §2, holdout5_interpretation.md §4).

h4_insert.py 와 같은 방식: 기존 바이트는 바꾸지 않고 줄 삽입만, 삽입 위치로 mutants.yaml·releases.yaml 오프셋을 옮기고 원문 일치 검증.
위치 지정: (함수 이름 또는 "<module>", 기준 줄(strip), before/after). 범위 안에서 유일해야 한다.
실행: PYTHONPATH=. python scripts/h5_insert.py [--dry]
"""
from __future__ import annotations

import ast
import hashlib
import sys

import yaml

from qadf import ROOT

SUT = ROOT / "sut" / "app.py"
MUT = ROOT / "datasets" / "ground_truth" / "mutants.yaml"
REL = ROOT / "datasets" / "ground_truth" / "releases.yaml"

INSERTS = [
    ("api_signup", 'min_len = 6 if fault("H09") else 8', "before", [
        '    if fault("H5-B01") and len(body.password) > 20:',
        '        body.password = body.password[:20]  # H5-B01: 길이 검사 전에 20자로 절삭',
    ]),
    ("api_signup", 'if fault("H4-B02") and not (1 <= len(body.name.strip().encode("utf-8")) <= 20):', "before", [
        '    if fault("H5-B02") and not body.name.strip():',
        '        body.name = "회원"  # H5-B02: 빈 이름을 기본 이름으로 대체',
    ]),
    ("api_login", 'if not u or u["password"] != body.password:', "before", [
        '    if fault("H5-B26") and not (8 <= len(body.password) <= 20):',
        '        raise ApiError(422, "INVALID_PASSWORD", "비밀번호는 8~20자여야 합니다.")  # H5-B26: 가입용 길이 검사 재사용',
    ]),
    ("api_login", 'STATE["fail_count"][body.email] = 0', "before", [
        '    if fault("H5-B03") and u["id"] >= 100:',
        '        STATE["fail_count"][body.email] = 0',
        '        STATE["sessions"][secrets.token_hex(16)] = {"email": body.email, "issued": now()}',
        '        return {"user": {"id": u["id"], "name": u["name"], "role": u["role"]}}  # H5-B03: 신규 회원 응답에 token 누락',
    ]),
    ("api_logout", 'if not fault("H06"):', "before", [
        '    if fault("H5-B04"):',
        '        STATE["sessions"].clear()  # H5-B04: 로그아웃이 모든 세션 무효화',
    ]),
    ("public_product", 'if fault("H3-B06"):  # H3-B06: sold_out 을 초기 재고 기준으로', "before", [
        '    if fault("H5-B08") and p["id"] in STATE.get("h5b08", set()):  # H5-B08: 한 번 품절됐던 상품은 계속 품절',
        '        return {k: p[k] for k in ("id", "name", "category", "price", "stock", "description")} | {"sold_out": True}',
    ]),
    ("api_products", "if q:", "before", [
        '    if fault("H5-B05") and q:',
        '        items = [p for p in items if q in p["name"] or q in p["category"]]  # H5-B05: 카테고리도 검색 대상',
        '        q = None',
    ]),
    ("api_products", 'if min_price is not None and not (fault("H10") and category):', "before", [
        '    if fault("H5-B06") and category and min_price is not None and max_price is not None:',
        '        min_price = None  # H5-B06: category+min+max 이면 min 누락',
    ]),
    ("api_products", 'if sort == "price_asc":', "before", [
        '    if fault("H5-B07") and q and sort == "price_desc":',
        '        sort = None  # H5-B07: 검색어가 있으면 내림차순 정렬 생략',
    ]),
    ("cart_view", 'if fault("H3-B07") and len(lines) > 1:', "before", [
        '        if fault("H5-B09"):',
        '            lines[-1]["line_total"] = p["price"] * STATE.get("h5b09", {}).get((uid, pid), qty)  # H5-B09: 마지막 담기 수량',
    ]),
    ("cart_view", "shipping = 0 if (subtotal == 0 or free) else SHIP_FEE", "before", [
        '    if fault("H5-B10"):',
        '        free = any(line["line_total"] >= FREE_SHIP_MIN for line in lines)  # H5-B10: 줄 금액으로 무료배송 판단',
    ]),
    ("api_cart_add", "u = current_user(authorization)", "before", [
        '    if fault("H5-B17") and not authorization:  # H5-B17: 토큰 없는 담기를 손님 회원으로 처리',
        '        STATE["users"].setdefault("guest@h5b17.local", {"id": 0, "email": "guest@h5b17.local",',
        '                                  "password": secrets.token_hex(8), "name": "손님", "role": "buyer"})',
        '        STATE["sessions"]["h5b17"] = {"email": "guest@h5b17.local", "issued": now()}',
        '        authorization = "Bearer h5b17"',
    ]),
    ("api_cart_add", 'if fault("H4-B10") and sum(cart.values()) + body.qty > p["stock"]:', "before", [
        '    if fault("H5-B09") and new_qty <= p["stock"]:',
        '        STATE.setdefault("h5b09", {})[(u["id"], body.product_id)] = body.qty  # H5-B09: 마지막 담기 수량 기억',
    ]),
    ("api_order", 'existing = STATE["idem"].get((u["id"], key))', "after", [
        '        if fault("H5-B12") and existing and STATE["carts"].get(u["id"]):  # H5-B12: 재요청 금액으로 덮어씀',
        '            _cv, _c = cart_view(u["id"]), COUPONS.get(body.coupon_code or "")',
        '            _d = min(_cv["subtotal"] * _c["rate"] // 100, _c["cap"]) if _c and _cv["subtotal"] >= _c["min_order"] else 0',
        '            STATE["orders"][existing]["payment"]["amount"] = _cv["total"] - _d',
    ]),
    ("api_order", 'if not fault("F03"):', "before", [
        '        if fault("H5-B11"):',
        '            discount = (cv["subtotal"] + cv["shipping_fee"]) * c["rate"] // 100  # H5-B11: 할인 기준에 배송비 포함',
    ]),
    ("api_order", 'if fault("H2-B10"):', "before", [
        '    if fault("H5-B13") and len(cv["items"]) > 1:',
        '        for line in cv["items"]:  # H5-B13: 여러 상품이면 재고 차감 반복',
        '            STATE["products"][line["product_id"]]["stock"] -= line["qty"]',
    ]),
    ("api_order", 'if fault("H3-B08"):  # H3-B08: 주문 시 무료배송 판단을 할인 후 금액으로', "before", [
        '    if fault("H5-B08"):',
        '        STATE.setdefault("h5b08", set()).update(',
        '            line["product_id"] for line in cv["items"] if STATE["products"][line["product_id"]]["stock"] <= 0)',
    ]),
    ("api_order_cancel", 'if fault("H3-B12"):', "before", [
        '    if fault("H5-B14"):',
        '        allowed = allowed - {"PAID"}  # H5-B14: PAID 취소 거부',
    ]),
    ("api_order_cancel", 'o["status"] = "CANCELED"', "before", [
        '    _h5b15 = fault("H5-B15") and o["status"] == "PREPARING"',
    ]),
    ("api_order_cancel", 'o["payment"]["status"] = "REFUNDED"', "after", [
        '    if _h5b15:',
        '        o["payment"]["status"] = "APPROVED"  # H5-B15: PREPARING 취소에서 결제 상태 갱신 누락',
    ]),
    ("api_admin_status", 'if u["role"] != "admin" and not fault("H02"):', "before", [
        '    if fault("H5-B18") and u["role"] != "admin":',
        '        raise ApiError(401, "UNAUTHORIZED", "로그인이 필요합니다.")  # H5-B18: 권한 부족을 인증 실패로',
    ]),
    ("api_admin_status", 'if body.status not in TRANSITIONS.get(o["status"], set()) or body.status == "CANCELED":', "before", [
        '    if fault("H5-B16") and o["status"] == "SHIPPING" and body.status == "DELIVERED":',
        '        raise ApiError(409, "INVALID_TRANSITION", "SHIPPING → DELIVERED 변경 불가")  # H5-B16',
    ]),
    ("api_estimate", 'if not re.fullmatch(r"\\d{5}", zip):', "before", [
        '    if fault("H5-B20") and re.match(r"\\d{5}", zip):',
        '        zip = zip[:5]  # H5-B20: 숫자 5자리로 시작하면 통과',
    ]),
    ("page_shop_ua", "return html", "before", [
        '    if fault("H5-B23") and "Chrome" in ua and any(len(c) >= 2 for c in STATE["carts"].values()):',
        '        html = html.replace(\'<button class="pay"\', \'<button class="pay" style="display:none"\')  # H5-B23',
    ]),
    ("page_shop", 'if fault("H2-B20"):', "before", [
        '    if fault("H5-B25"):  # H5-B25: 품절 상품과 같은 카테고리 전부 (품절)',
        '        _soc = {p["category"] for p in STATE["products"].values() if p["stock"] == 0}',
        '        items = "".join(',
        '            f\'<li data-testid="product-{p["id"]}">{p["name"]} - {p["price"]:,}원\'',
        '            f\'{" (품절)" if p["category"] in _soc else ""}<br><small>{p["description"]}</small></li>\'',
        '            for p in STATE["products"].values())',
    ]),
    ("page_shop", 'if fault("H2-B19"):', "before", [
        '    if fault("H5-B24") and footer:  # H5-B24: 고객센터를 하단 대신 상단에',
        '        _top = footer.replace("<footer", "<header").replace("</footer>", "</header>")',
        '        _pg = PAGE.format(items=items, pay="결재하기" if fault("F01") else "결제하기", footer="")',
        '        return _pg.replace("<body>\\n", "<body>\\n" + _top + "\\n", 1)',
    ]),
]
# api_estimate 의 마지막(기본) try 블록 앞
EST_TAIL = [
    '    if fault("H5-B21") or fault("H5-B22"):',
    '        try:  # H5-B21: 연결 실패 시 직전 성공 결과 재사용 / H5-B22: 시간 초과를 503 으로',
    '            _r = await asyncio.wait_for(call_carrier(), timeout=CARRIER_TIMEOUT)',
    '            STATE["h5b21"] = _r',
    '            return _r',
    '        except asyncio.TimeoutError:',
    '            if fault("H5-B22"):',
    '                raise ApiError(503, "CARRIER_UNAVAILABLE", "택배사 연결에 실패했습니다.")',
    '            raise ApiError(504, "CARRIER_TIMEOUT", "택배사 응답이 지연되고 있습니다. 잠시 후 다시 시도해주세요.")',
    '        except RuntimeError:',
    '            if fault("H5-B21") and STATE.get("h5b21"):',
    '                return STATE["h5b21"]',
    '            raise ApiError(503, "CARRIER_UNAVAILABLE", "택배사 연결에 실패했습니다.")',
]

def main(dry: bool) -> None:
    old = SUT.read_bytes()
    text = old.decode("utf-8")
    lines = text.splitlines(keepends=True)
    starts = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln.encode("utf-8")))
    tree = ast.parse(old)
    funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}

    ins: list[tuple[int, str]] = []   # (원본 줄 index — 이 줄 앞에 삽입, 텍스트)
    for fn, anchor, where, body in INSERTS:
        rng = range(len(lines)) if fn == "<module>" else range(funcs[fn].lineno - 1, funcs[fn].end_lineno)
        hits = [i for i in rng if lines[i].strip() == anchor]
        if len(hits) != 1:
            raise SystemExit(f"{fn}: '{anchor}' 일치 {len(hits)}개")
        i = hits[0] + (1 if where == "after" else 0)
        ins.append((i, "".join(b + "\n" for b in body)))
    f = funcs["api_estimate"]
    tries = [i for i in range(f.lineno - 1, f.end_lineno) if lines[i].rstrip("\n") == "    try:"]
    ins.append((tries[-1], "".join(b + "\n" for b in EST_TAIL)))

    ins.sort()
    out, pos = [], []
    prev = 0
    for i, t in ins:
        out.append("".join(lines[prev:i]))
        out.append(t)
        pos.append((starts[i], len(t.encode("utf-8"))))
        prev = i
    out.append("".join(lines[prev:]))
    new = "".join(out).encode("utf-8")
    ast.parse(new)

    def shift(p: int, is_end: bool) -> int:
        return p + sum(n for q, n in pos if q < p or (q == p and not is_end))

    def rebase(items, label):
        moved = 0
        for m in items:
            if any(m["start"] < q < m["end"] for q, _ in pos):
                raise SystemExit(f"{label} {m.get('id')}: 변형 구간 안에 삽입")
            s, e = shift(m["start"], False), shift(m["end"], True)
            if new[s:e].decode("utf-8") != m["original"]:
                raise SystemExit(f"{label} {m.get('id')}: 옮긴 위치 원문 불일치")
            moved += (s, e) != (m["start"], m["end"])
            m["start"], m["end"] = s, e
        return moved

    mut = yaml.safe_load(MUT.read_text(encoding="utf-8"))
    rel = yaml.safe_load(REL.read_text(encoding="utf-8"))
    sha_old = hashlib.sha256(old).hexdigest()[:16]
    assert mut["source_sha"] == sha_old == rel["source_sha"], "기존 sha 불일치"
    n1 = rebase(mut["mutants"], "mutant")
    n2 = rebase([c for r in rel["releases"] for c in r.get("components", [])], "release")
    sha_new = hashlib.sha256(new).hexdigest()[:16]
    print(f"삽입 {len(ins)}곳, {len(new) - len(old)} 바이트, 줄 +{new.count(b'\n') - old.count(b'\n')}")
    print(f"변형 {len(mut['mutants'])}개 중 위치 이동 {n1}, 릴리스 구성요소 이동 {n2}, 원문 일치 전부 확인")
    print(f"SUT sha {sha_old} → {sha_new}")
    if dry:
        return
    SUT.write_bytes(new)
    mut["source_sha"] = rel["source_sha"] = sha_new
    MUT.write_text(yaml.safe_dump(mut, allow_unicode=True, sort_keys=False), encoding="utf-8")
    REL.write_text(yaml.safe_dump(rel, allow_unicode=True, sort_keys=False), encoding="utf-8")


if __name__ == "__main__":
    main("--dry" in sys.argv)
