"""Holdout6 I 결함 스위치 삽입 (docs/HOLDOUT6_PREREG.md §2, holdout6_interpretation.md §4).

h5_insert.py 와 같은 방식: 기존 바이트는 바꾸지 않고 줄 삽입만, 삽입 위치로 mutants.yaml·releases.yaml 오프셋을 옮기고 원문 일치 검증.
위치 지정: (함수 이름 또는 "<module>", 기준 줄(strip), before/after). 범위 안에서 유일해야 한다.
실행: PYTHONPATH=. python scripts/h6_insert.py [--dry]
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
    ("current_user", 'return STATE["users"][s["email"]]', "before", [
        '    if fault("H6-B04"):',
        '        if s.get("h6b04"):  # H6-B04: 토큰 두 번째 사용부터 만료 처리',
        '            STATE["sessions"].pop(token, None)',
        '            raise ApiError(401, "SESSION_EXPIRED", "세션이 만료되었습니다.")',
        '        s["h6b04"] = True',
    ]),
    ("api_signup", 'min_len = 6 if fault("H09") else 8', "before", [
        '    if fault("H6-B01") and not re.search(r"[^A-Za-z]", body.password):',
        '        raise ApiError(422, "INVALID_PASSWORD", "비밀번호는 8~20자여야 합니다.")  # H6-B01: 영문자만이면 거부',
    ]),
    ("api_signup", 'if not (1 <= len(body.name.strip()) <= 20):', "before", [
        '    _h6b02 = None',
        '    if fault("H6-B02") and len(body.name.split()) > 1:',
        '        _h6b02, body.name = body.name, body.name.split()[0]  # H6-B02: 첫 단어만 길이 검사',
    ]),
    ("api_signup", 'raise ApiError(422, "INVALID_NAME", "이름은 1~20자여야 합니다.")', "after", [
        '    if _h6b02 is not None:',
        '        body.name = _h6b02',
    ]),
    ("api_signup", 'if body.email in STATE["users"]:', "before", [
        '    if fault("H6-B26") and body.email in STATE["users"]:',
        '        raise ApiError(422, "INVALID_EMAIL", "올바른 이메일 형식이 아닙니다.")  # H6-B26: 중복을 형식 오류로',
    ]),
    ("api_login", 'if STATE["fail_count"].get(body.email, 0) >= LOCK_AFTER:', "before", [
        '    if fault("H6-B03") and STATE["fail_count"].get(body.email, 0) + 1 >= LOCK_AFTER:',
        '        raise ApiError(423, "ACCOUNT_LOCKED", "로그인 5회 실패로 계정이 잠겼습니다.")  # H6-B03: 이번 요청을 미리 실패로 셈',
    ]),
    ("public_product", 'if fault("H5-B08") and p["id"] in STATE.get("h5b08", set()):  # H5-B08: 한 번 품절됐던 상품은 계속 품절', "before", [
        '    if fault("H6-B08"):  # H6-B08: 장바구니에 담긴 수량까지 빼고 품절 판단',
        '        _inc = sum(c.get(p["id"], 0) for c in STATE["carts"].values())',
        '        return {k: p[k] for k in ("id", "name", "category", "price", "stock", "description")} | {"sold_out": p["stock"] - _inc <= 0}',
    ]),
    ("api_products", "if q:", "before", [
        '    if fault("H6-B05") and q and "%" in q:',
        '        _pat = "".join(".*" if ch == "%" else re.escape(ch) for ch in q)  # H6-B05: % 를 와일드카드로',
        '        items = [p for p in items if re.search(_pat, p["name"])]',
        '        q = None',
        '    if fault("H6-B06") and q and category:',
        '        items = [p for p in items if q in p["name"] or p["category"] == category]  # H6-B06: q 와 category 를 OR 로',
        '        q = category = None',
    ]),
    ("api_products", 'if sort == "price_asc":', "before", [
        '    if fault("H6-B07") and category and sort == "name":',
        '        items.sort(key=lambda p: p["id"])  # H6-B07: category 와 함께면 이름순을 id 순으로',
        '        sort = None',
    ]),
    ("cart_view", 'return {"items": lines, "subtotal": subtotal, "shipping_fee": shipping, "total": subtotal + shipping}', "before", [
        '    if fault("H6-B10") and shipping and len(lines) > 1:  # H6-B10: 배송비를 상품 줄마다 더함',
        '        return {"items": lines, "subtotal": subtotal, "shipping_fee": shipping, "total": subtotal + shipping * len(lines)}',
    ]),
    ("api_cart", "u = current_user(authorization)", "before", [
        '    if fault("H6-B17") and not authorization:',
        '        return {"items": [], "subtotal": 0, "shipping_fee": 0, "total": 0}  # H6-B17: 토큰 없는 조회에 빈 장바구니',
    ]),
    ("api_cart_add", 'if fault("H5-B09") and new_qty <= p["stock"]:', "before", [
        '    if fault("H6-B09") and new_qty > 10:',
        '        raise ApiError(422, "INVALID_QTY", "수량은 1~10개만 담을 수 있습니다.")  # H6-B09: 누적 수량에 1~10 적용',
    ]),
    ("api_cart_add", 'if fault("H2-B06"):', "before", [
        '    if fault("H6-B13"):  # H6-B13: 처음 담을 때의 재고로 누적 검사',
        '        _r = STATE.setdefault("h6b13", {})',
        '        if cart.get(body.product_id, 0) == 0:',
        '            _r[(u["id"], body.product_id)] = p["stock"]',
        '        if new_qty > _r[(u["id"], body.product_id)]:',
        '            raise ApiError(409, "INSUFFICIENT_STOCK", "재고가 부족합니다.")',
        '        cart[body.product_id] = new_qty',
        '        return cart_view(u["id"])',
    ]),
    ("api_order", "key = body.idempotency_key", "after", [
        '    if fault("H6-B12") and not key:',
        '        key = "__none__"  # H6-B12: 키 없는 주문을 공통 키로',
    ]),
    ("api_order", 'if not fault("F03"):', "before", [
        '        if fault("H6-B11"):',
        '            discount = cv["items"][0]["line_total"] * c["rate"] // 100  # H6-B11: 첫 상품에만 할인',
    ]),
    ("api_order_cancel", "o = get_order_for(u, oid)", "before", [
        '    if fault("H6-B18") and STATE["orders"] and u["role"] != "admin":  # H6-B18: 최근 주문 소유자로 판단',
        '        if STATE["orders"][max(STATE["orders"])]["user_id"] != u["id"]:',
        '            raise ApiError(404, "NOT_FOUND", "주문이 없습니다.")',
        '        u = dict(u, role="admin")',
    ]),
    ("api_order_cancel", 'o["refund_amount"] = o["total"] - (o["shipping_fee"] if fault("H04") else 0)', "after", [
        '    if fault("H6-B15"):',
        '        o["refund_amount"] -= o["discount"]  # H6-B15: 할인액을 한 번 더 뺌',
    ]),
    ("api_order_cancel", 'if fault("H3-B13"):  # H3-B13: 첫 상품만 재고 복구', "before", [
        '    if fault("H6-B16"):  # H6-B16: 재고를 초기 재고로 되돌림',
        '        for line in o["items"]:',
        '            STATE["products"][line["product_id"]]["stock"] = next(',
        '                x["stock"] for x in PRODUCTS_SEED if x["id"] == line["product_id"])',
        '        return order_view(o)',
    ]),
    ("api_admin_status", 'if u["role"] != "admin" and not fault("H02"):', "before", [
        '    if fault("H6-B19"):  # H6-B19: 비관리자 시도 결과를 주문 단위로 재사용',
        '        if u["role"] != "admin":',
        '            STATE.setdefault("h6b19", set()).add(oid)',
        '        elif oid in STATE.get("h6b19", set()):',
        '            raise ApiError(403, "FORBIDDEN", "관리자만 사용할 수 있습니다.")',
    ]),
    ("api_admin_status", 'if body.status not in TRANSITIONS.get(o["status"], set()) or body.status == "CANCELED":', "before", [
        '    if fault("H6-B14") and o["status"] == "PREPARING" and body.status == "SHIPPING" and o["discount"] > 0:',
        '        raise ApiError(409, "INVALID_TRANSITION", "PREPARING → SHIPPING 변경 불가")  # H6-B14: 쿠폰 주문 제외',
    ]),
    ("api_estimate", 'if not re.fullmatch(r"\\d{5}", zip):', "before", [
        '    if fault("H6-B20"):',
        '        zip = re.sub(r"[-\\s]", "", zip)  # H6-B20: 구분 기호 제거 후 검사',
    ]),
    ("page_shop_ua", "return html", "before", [
        '    if fault("H6-B23") and STATE["orders"]:  # H6-B23: 주문 뒤 제목 바뀜',
        '        html = html.replace("<title>미니샵</title>", "<title>주문 완료</title>").replace(',
        '            \'data-testid="title">미니샵<\', \'data-testid="title">주문 완료<\')',
    ]),
    ("page_shop", 'if fault("H3-B20") and footer:', "before", [
        '    if fault("H6-B24") and footer:  # H6-B24: 고객센터 번호 자리에 장바구니 소계',
        '        _sub = next((cart_view(_u)["subtotal"] for _u, _c in STATE["carts"].items() if _c), 0)',
        '        if _sub:',
        '            footer = footer.replace("1588-0000", str(_sub))',
    ]),
]
# api_estimate 의 마지막(기본) try 블록 앞
EST_TAIL = [
    '    if fault("H6-B21") or fault("H6-B22"):',
    '        try:  # H6-B21: 시간 초과 본문에 message 없음 / H6-B22: 연속 연결 실패 2번째부터 429',
    '            _r = await asyncio.wait_for(call_carrier(), timeout=CARRIER_TIMEOUT)',
    '            STATE["h6b22"] = 0',
    '            return _r',
    '        except asyncio.TimeoutError:',
    '            if fault("H6-B21"):',
    '                return JSONResponse(status_code=504, content={"code": "CARRIER_TIMEOUT"})',
    '            raise ApiError(504, "CARRIER_TIMEOUT", "택배사 응답이 지연되고 있습니다. 잠시 후 다시 시도해주세요.")',
    '        except RuntimeError:',
    '            STATE["h6b22"] = STATE.get("h6b22", 0) + 1',
    '            if fault("H6-B22") and STATE["h6b22"] >= 2:',
    '                raise ApiError(429, "TOO_MANY_REQUESTS", "요청이 너무 많습니다.")',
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
