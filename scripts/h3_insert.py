"""Holdout3 I 결함 스위치 삽입 (docs/HOLDOUT3_PREREG.md §2, holdout3_interpretation.md §3).

- 기존 바이트는 바꾸지 않고 **줄 삽입만** 한다. 삽입 위치(원본 바이트 오프셋)를 직접 기록해
  mutants.yaml(변형 80 + holdout2 G 20)·releases.yaml 구성요소 오프셋을 옮기고 원문 일치를 검증한다
  (holdout2 때 difflib 가 반복 줄에서 오판한 문제를 피함).
- 위치 지정: (함수 이름, 그 함수 안에서 해당 줄 strip 텍스트, before/after). 함수 안에서 유일해야 한다.
실행: PYTHONPATH=. python scripts/h3_insert.py [--dry]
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

# (함수, 기준 줄(strip), "before"|"after", 삽입 줄들 — 기준 줄과 같은 들여쓰기 기준 상대 들여쓰기는 직접 씀)
INSERTS = [
    ("api_signup", 'if body.email in STATE["users"]:', "before", [
        '    if fault("H3-B01") and body.email in STATE["users"]:',
        '        _o = STATE["users"][body.email]  # H3-B01: 중복 판단에 비밀번호·이름까지 포함',
        '        if _o["password"] == body.password and _o["name"] == body.name:',
        '            raise ApiError(409, "EMAIL_TAKEN", "이미 가입된 이메일입니다.")',
        '        STATE["users"][body.email] = dict(_o, password=body.password, name=body.name)',
        '        return {"id": _o["id"], "email": body.email, "name": body.name}',
    ]),
    ("api_login", 'u = STATE["users"].get(body.email)', "before", [
        '    if fault("H3-B02"):  # H3-B02: 실패 횟수 저장·확인·초기화를 공용 키 하나로',
        '        _u = STATE["users"].get(body.email)',
        '        if STATE["fail_count"].get("*", 0) >= LOCK_AFTER:',
        '            raise ApiError(423, "ACCOUNT_LOCKED", "로그인 5회 실패로 계정이 잠겼습니다.")',
        '        if not _u or _u["password"] != body.password:',
        '            STATE["fail_count"]["*"] = STATE["fail_count"].get("*", 0) + 1',
        '            raise ApiError(401, "INVALID_CREDENTIALS", "이메일 또는 비밀번호가 올바르지 않습니다.")',
        '        STATE["fail_count"]["*"] = 0',
        '        _t = secrets.token_hex(16)',
        '        STATE["sessions"][_t] = {"email": body.email, "issued": now()}',
        '        return {"token": _t, "user": {"id": _u["id"], "name": _u["name"], "role": _u["role"]}}',
    ]),
    ("api_login", 'STATE["fail_count"][body.email] = 0', "before", [
        '    if fault("H3-B03"):  # H3-B03: 성공 시 실패 횟수 초기화 생략',
        '        _t = secrets.token_hex(16)',
        '        STATE["sessions"][_t] = {"email": body.email, "issued": now()}',
        '        return {"token": _t, "user": {"id": u["id"], "name": u["name"], "role": u["role"]}}',
    ]),
    ("api_products", "if q:", "before", [
        '    if fault("H3-B04") and category:',
        '        q = None  # H3-B04: category 와 함께면 q 무시',
    ]),
    ("api_products", 'if sort == "price_asc":', "before", [
        '    if fault("H3-B05") and sort == "price_asc":',
        '        items.sort(key=lambda p: str(p["price"]))  # H3-B05: 가격을 문자열로 정렬',
        '        sort = None',
    ]),
    ("public_product", 'return {k: p[k] for k in ("id", "name", "category", "price", "stock", "description")} | {"sold_out": p["stock"] == 0}', "before", [
        '    if fault("H3-B06"):  # H3-B06: sold_out 을 초기 재고 기준으로',
        '        _s0 = next(x["stock"] for x in PRODUCTS_SEED if x["id"] == p["id"])',
        '        return {k: p[k] for k in ("id", "name", "category", "price", "stock", "description")} | {"sold_out": _s0 == 0}',
    ]),
    ("cart_view", '"line_total": p["price"] * qty})', "after", [
        '        if fault("H3-B07") and len(lines) > 1:',
        '            lines[-1]["line_total"] = p["price"]  # H3-B07: 두 번째 항목부터 수량 무시',
    ]),
    ("api_order", 'if key and not fault("H05"):', "before", [
        '    if key and fault("H3-B10"):  # H3-B10: 멱등성 키 조회에서 회원 구분 누락',
        '        _ex = next((v for (_uid, _k), v in STATE["idem"].items() if _k == key), None)',
        '        if _ex:',
        '            return order_view(STATE["orders"][_ex])',
    ]),
    ("api_order", 'total = cv["subtotal"] + cv["shipping_fee"] - discount', "before", [
        '    if fault("H3-B08"):  # H3-B08: 주문 시 무료배송 판단을 할인 후 금액으로',
        '        cv["shipping_fee"] = 0 if cv["subtotal"] - discount >= FREE_SHIP_MIN else SHIP_FEE',
    ]),
    ("api_order", 'if fault("H2-B08"):', "before", [
        '    if fault("H3-B09"):  # H3-B09: 결제 금액을 쿠폰 적용 전 금액으로',
        '        STATE["orders"][oid]["payment"]["amount"] = cv["subtotal"] + cv["shipping_fee"]',
    ]),
    ("api_order_cancel", "u = current_user(authorization)", "before", [
        '    if fault("H3-B14") and not authorization and oid in STATE["orders"]:  # H3-B14: 토큰 없는 취소를 소유자로 처리',
        '        _ow = next(x for x in STATE["users"].values() if x["id"] == STATE["orders"][oid]["user_id"])',
        '        _t = secrets.token_hex(16)',
        '        STATE["sessions"][_t] = {"email": _ow["email"], "issued": now()}',
        '        authorization = "Bearer " + _t',
    ]),
    ("api_order_cancel", "o = get_order_for(u, oid)", "before", [
        '    if (fault("H3-B15") and oid in STATE["orders"] and STATE["orders"][oid]["user_id"] != u["id"]',
        '            and u["role"] != "admin"):',
        '        raise ApiError(403, "FORBIDDEN", "권한이 없습니다.")  # H3-B15: 타인 주문 취소를 403 으로',
    ]),
    ("api_order_cancel", 'if o["status"] not in allowed:', "before", [
        '    if fault("H3-B12"):',
        '        allowed = {"PAID"}  # H3-B12: 고객 취소를 PAID 에서만',
    ]),
    ("api_order_cancel", 'for line in o["items"]:', "before", [
        '    if fault("H3-B13"):  # H3-B13: 첫 상품만 재고 복구',
        '        _l = o["items"][0]',
        '        STATE["products"][_l["product_id"]]["stock"] += _l["qty"]',
        '        return order_view(o)',
    ]),
    ("api_admin_status", 'if body.status not in TRANSITIONS.get(o["status"], set()) or body.status == "CANCELED":', "before", [
        '    if (fault("H3-B11") and o["status"] in _seq and body.status in _seq',
        '            and _seq.index(body.status) < _seq.index(o["status"])):',
        '        o["status"] = body.status  # H3-B11: 역방향 전이 허용',
        '        return order_view(o)',
    ]),
    ("api_estimate", r'if not re.fullmatch(r"\d{5}", zip):', "before", [
        '    if fault("H3-B16") and len(zip) == 5:  # H3-B16: 숫자로 변환되면 통과',
        '        try:',
        '            zip = str(int(float(zip)))',
        '        except ValueError:',
        '            pass',
    ]),
    ("page_shop_ua", "return html", "before", [
        '    if fault("H3-B19") and "Firefox" in ua:',
        '        html = html.replace("미니샵", "상품 목록")  # H3-B19: Firefox 에서 제목 바뀜',
    ]),
    ("page_shop", 'if fault("H2-B19"):', "before", [
        '    if fault("H3-B20") and footer:',
        '        footer = footer.replace("1588-0000", "0000-1588")  # H3-B20: 번호 순서 반대',
    ]),
]
# api_estimate 의 마지막(기본) try 블록 앞 — 같은 줄 텍스트가 함수 안에 여러 번 있어 따로 처리
EST_TAIL = [
    '    if fault("H3-B17") or fault("H3-B18"):',
    '        try:  # H3-B17: 시간 초과 코드 CARRIER_UNAVAILABLE / H3-B18: 연결 실패 코드 SERVICE_UNAVAILABLE',
    '            return await asyncio.wait_for(call_carrier(), timeout=CARRIER_TIMEOUT)',
    '        except asyncio.TimeoutError:',
    '            raise ApiError(504, "CARRIER_UNAVAILABLE" if fault("H3-B17") else "CARRIER_TIMEOUT",',
    '                           "택배사 응답이 지연되고 있습니다. 잠시 후 다시 시도해주세요.")',
    '        except RuntimeError:',
    '            raise ApiError(503, "SERVICE_UNAVAILABLE" if fault("H3-B18") else "CARRIER_UNAVAILABLE",',
    '                           "택배사 연결에 실패했습니다.")',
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
        f = funcs[fn]
        hits = [i for i in range(f.lineno - 1, f.end_lineno) if lines[i].strip() == anchor]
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
