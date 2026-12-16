"""Holdout4 I 결함 스위치 삽입 (docs/HOLDOUT4_PREREG.md §2, holdout4_interpretation.md §4).

h3_insert.py 와 같은 방식: 기존 바이트는 바꾸지 않고 줄 삽입만, 삽입 위치로 mutants.yaml·releases.yaml 오프셋을 옮기고 원문 일치 검증.
위치 지정: (함수 이름 또는 "<module>", 기준 줄(strip), before/after). 범위 안에서 유일해야 한다.
실행: PYTHONPATH=. python scripts/h4_insert.py [--dry]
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
    ("current_user", "token = authorization[7:]", "after", [
        '    if fault("H4-B19") and token and token not in STATE["sessions"]:',
        '        return {"id": 0, "email": "", "name": "", "role": "buyer"}  # H4-B19: 발급되지 않은 토큰 통과(손님 사용자)',
    ]),
    ("current_user", 'if now() - s["issued"] > SESSION_TTL:', "before", [
        '    if fault("H4-B04") and now() - min(x["issued"] for x in STATE["sessions"].values()) > SESSION_TTL:',
        '        STATE["sessions"].pop(token, None)  # H4-B04: 가장 먼저 발급된 세션 시각으로 만료 판단',
        '        raise ApiError(401, "SESSION_EXPIRED", "세션이 만료되었습니다.")',
    ]),
    ("api_signup", "if not EMAIL_RE.match(body.email):", "before", [
        '    _h4b01 = None',
        '    if fault("H4-B01") and re.search(r"[^@\\s]+@[^@\\s]+\\.[a-zA-Z]{2,}", body.email):',
        '        _h4b01, body.email = body.email, "ok@h4b01.com"  # H4-B01: 형식을 부분 문자열로만 확인(전체 일치 검사 우회)',
    ]),
    ("api_signup", 'min_len = 6 if fault("H09") else 8', "before", [
        '    if _h4b01 is not None:',
        '        body.email = _h4b01',
    ]),
    ("api_signup", "if not (1 <= len(body.name.strip()) <= 20):", "before", [
        '    if fault("H4-B02") and not (1 <= len(body.name.strip().encode("utf-8")) <= 20):',
        '        raise ApiError(422, "INVALID_NAME", "이름은 1~20자여야 합니다.")  # H4-B02: 글자 수를 UTF-8 바이트로',
    ]),
    ("api_login", 'if not u or u["password"] != body.password:', "before", [
        '    if fault("H4-B26") and not u:',
        '        raise ApiError(404, "USER_NOT_FOUND", "가입되지 않은 이메일입니다.")  # H4-B26: 미가입 이메일 응답 분리',
        '    if fault("H4-B03") and u and body.password in {x["password"] for x in STATE["users"].values()}:',
        '        u = dict(u, password=body.password)  # H4-B03: 비밀번호를 전체 회원 중에서 확인',
    ]),
    ("<module>", '@app.get("/api/products")', "before", [
        'if fault("H4-B08"):',
        '    @app.middleware("http")',
        '    async def _h4b08(request: Request, call_next):',
        '        if request.url.path == "/api/products":  # H4-B08: category 가 있으면 sort 값 검증 생략',
        '            _qs = dict(request.query_params)',
        '            if _qs.get("category") and _qs.get("sort") not in (None, "price_asc", "price_desc", "name"):',
        '                from urllib.parse import urlencode',
        '                _qs.pop("sort")',
        '                request.scope["query_string"] = urlencode(_qs).encode()',
        '        return await call_next(request)',
        '',
        '',
    ]),
    ("api_products", "if q:", "before", [
        '    if fault("H4-B06") and q and " " in q.strip():',
        '        _ws = q.split()  # H4-B06: 공백으로 나눈 단어가 각각 포함되면 일치',
        '        items = [p for p in items if all(w in p["name"] for w in _ws)]',
        '        q = None',
    ]),
    ("api_products", "if category:", "before", [
        '    if fault("H4-B05") and min_price is not None and max_price is not None:',
        '        category = None  # H4-B05: 최소·최대 가격을 함께 쓰면 카테고리 조건 누락',
    ]),
    ("api_products", 'if sort == "price_asc":', "before", [
        '    if fault("H4-B07") and sort == "name":',
        '        sort = "price_asc"  # H4-B07: 이름순을 가격 오름차순으로 연결',
        '    if fault("H4-B27") and sort == "price_asc":',
        '        _cats = list(dict.fromkeys(p["category"] for p in items))  # H4-B27: 카테고리 안에서만 가격 정렬',
        '        items.sort(key=lambda p: (_cats.index(p["category"]), p["price"]))',
        '        sort = None',
    ]),
    ("cart_view", 'return {"items": lines, "subtotal": subtotal, "shipping_fee": shipping, "total": subtotal + shipping}', "before", [
        '    if fault("H4-B09") and not lines and uid in STATE.get("h4b09", {}):',
        '        shipping = STATE["h4b09"][uid]  # H4-B09: 주문 뒤 빈 장바구니에 이전 배송비',
    ]),
    ("api_cart_add", 'if fault("H2-B06"):', "before", [
        '    if fault("H4-B10") and sum(cart.values()) + body.qty > p["stock"]:',
        '        raise ApiError(409, "INSUFFICIENT_STOCK", "재고가 부족합니다.")  # H4-B10: 장바구니 전체 수량을 재고와 비교',
    ]),
    ("api_order", 'if key and fault("H3-B10"):  # H3-B10: 멱등성 키 조회에서 회원 구분 누락', "before", [
        '    if fault("H4-B12") and not STATE["carts"].get(u["id"]):',
        '        raise ApiError(409, "CART_EMPTY", "장바구니가 비어 있습니다.")  # H4-B12: 멱등 조회보다 빈 장바구니 검사 먼저',
    ]),
    ("api_order", "discount = 0", "before", [
        '    if fault("H4-B13") and not body.coupon_code and STATE.get("h4b13", {}).get(u["id"]):',
        '        body.coupon_code = STATE["h4b13"][u["id"]]  # H4-B13: 이전 주문 쿠폰이 다음 주문에 적용',
    ]),
    ("api_order", 'if cv["subtotal"] < c["min_order"]:', "before", [
        '        if fault("H4-B11") and cv["subtotal"] < c["min_order"] <= cv["subtotal"] + cv["shipping_fee"]:',
        '            c = dict(c, min_order=0)  # H4-B11: 최소 주문금액을 배송비 포함 금액으로 판단',
    ]),
    ("api_order", 'STATE["carts"][u["id"]] = {}', "before", [
        '    if fault("H4-B09"):',
        '        STATE.setdefault("h4b09", {})[u["id"]] = cv["shipping_fee"]',
        '    if fault("H4-B13") and body.coupon_code:',
        '        STATE.setdefault("h4b13", {})[u["id"]] = body.coupon_code',
    ]),
    ("api_order_cancel", "o = get_order_for(u, oid)", "before", [
        '    if fault("H4-B20") and oid in STATE["orders"] and STATE["orders"][oid]["status"] not in {"PAID", "PREPARING"}:',
        '        raise ApiError(409, "INVALID_STATUS", "배송이 시작된 주문은 취소할 수 없습니다.")  # H4-B20: 소유권보다 상태 먼저',
    ]),
    ("api_order_cancel", 'if o["status"] not in allowed:', "before", [
        '    if fault("H4-B14"):',
        '        allowed = allowed | {"CANCELED"}  # H4-B14: 취소된 주문 재취소 허용',
    ]),
    ("api_order_cancel", 'o["payment"]["status"] = "REFUNDED"', "before", [
        '    if fault("H4-B16"):',
        '        o["refund_amount"] = o["subtotal"] + o["shipping_fee"]  # H4-B16: 환불액을 할인 전 금액으로',
    ]),
    ("api_admin_status", "u = current_user(authorization)", "before", [
        '    if fault("H4-B18") and not authorization:',
        '        raise ApiError(403, "FORBIDDEN", "관리자만 사용할 수 있습니다.")  # H4-B18: 인증 확인 전에 권한 검사',
    ]),
    ("api_admin_status", 'if body.status not in TRANSITIONS.get(o["status"], set()) or body.status == "CANCELED":', "before", [
        '    if fault("H4-B15") and o["status"] == "CANCELED" and body.status == "PREPARING":',
        '        o["status"] = body.status  # H4-B15: 취소된 주문을 PAID 처럼 취급',
        '        return order_view(o)',
    ]),
    ("api_estimate", 'if fault("H3-B16") and len(zip) == 5:  # H3-B16: 숫자로 변환되면 통과', "before", [
        '    if fault("H4-B23") and STATE["carrier"]["fail"]:',
        '        raise ApiError(503, "CARRIER_UNAVAILABLE", "택배사 연결에 실패했습니다.")  # H4-B23: 형식 검사보다 택배사 호출 먼저',
    ]),
    ("api_estimate", 'if not re.fullmatch(r"\\d{5}", zip):', "before", [
        '    if fault("H4-B21") and zip.isdigit():',
        '        zip = str(int(zip))  # H4-B21: 정수 변환 후 자릿수 검사',
    ]),
    ("page_shop_ua", "return html", "before", [
        '    if fault("H4-B25") and "Firefox" in ua:',
        '        html = html.replace(">결제하기</button>", ">주문하기</button>")  # H4-B25: Firefox 에서 결제 버튼 문구',
    ]),
]
# api_estimate 의 마지막(기본) try 블록 앞
EST_TAIL = [
    '    if fault("H4-B22"):',
    '        try:  # H4-B22: 택배사 대기 제한 2초',
    '            return await asyncio.wait_for(call_carrier(), timeout=2.0)',
    '        except asyncio.TimeoutError:',
    '            raise ApiError(504, "CARRIER_TIMEOUT", "택배사 응답이 지연되고 있습니다. 잠시 후 다시 시도해주세요.")',
    '        except RuntimeError:',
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
