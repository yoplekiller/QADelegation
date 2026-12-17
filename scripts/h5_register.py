"""Holdout5 라벨 등록: I 25 → faults.yaml(split holdout5). G 없음(사전 등록 §2). B19 제외·예비 B26 사용.
라벨 = 원문 requirement·severity(holdout5_independent_raw.md) + 다단계 라벨(holdout5_interpretation.md §3, run 전 고정)."""
import json
import yaml
from qadf import ROOT
GT = ROOT / "datasets" / "ground_truth"
meta = yaml.safe_load((ROOT / "datasets/requirements/requirement_meta.yaml").read_text(encoding="utf-8"))
area = lambda r: (meta["requirements"].get(r) or {}).get("area")

# (REQ, 유형, 조건, 정상, 결함, severity) — 원문 그대로 요약
I = {
 "B01": (["REQ-AUTH-01", "REQ-AUTH-02"], "input_validation", "signup password 21자(Abcd1234567890123456!)", "422 INVALID_PASSWORD", "201(20자로 절삭)", "medium"),
 "B02": (["REQ-AUTH-01", "REQ-AUTH-03"], "input_validation", "signup name=\"\"", "422 INVALID_NAME", "201(기본 이름)", "medium"),
 "B03": (["REQ-AUTH-01", "REQ-AUTH-04"], "auth_response", "가입 → 같은 계정 로그인", "200 + token", "200, token 없음", "high"),
 "B04": (["REQ-AUTH-04", "REQ-SESS-02"], "state_isolation", "buyer1·buyer2 로그인 → buyer1 로그아웃 → buyer2 GET cart", "200", "401", "high"),
 "B05": (["REQ-SRCH-01"], "wrong_filter", "GET q=fruit", "빈 결과", "ID 1,2,7", "medium"),
 "B06": (["REQ-SRCH-02"], "wrong_filter", "GET category=meat&min_price=14000&max_price=35000", "ID 3,4", "ID 3,4,8", "medium"),
 "B07": (["REQ-SRCH-01", "REQ-SRCH-03"], "wrong_sort", "GET q=kg&sort=price_desc", "7,8,1", "1,7,8", "medium"),
 "B08": (["REQ-SRCH-04", "REQ-PAY-01"], "stale_state", "3×10 주문 → 취소 → q=등심", "stock 10, sold_out false", "sold_out true", "high"),
 "B09": (["REQ-CART-02", "REQ-CART-03"], "wrong_calculation", "1×2 담기 → 1×3 담기 → GET cart", "45,000/0/45,000", "27,000/3,000/30,000", "high"),
 "B10": (["REQ-CART-03"], "wrong_calculation", "7×1 + 8×1 → GET cart", "33,000/0/33,000", "배송비 3,000 / 36,000", "high"),
 "B11": (["REQ-ORD-01", "REQ-ORD-02"], "wrong_calculation", "4×1 + WELCOME10 주문", "total 16,500", "16,200", "high"),
 "B12": (["REQ-ORD-04"], "idempotency", "4×1 주문(key) → 8×1 담고 쿠폰+같은 key", "같은 주문, amount 18,000", "amount 13,800", "high"),
 "B13": (["REQ-ORD-03"], "wrong_calculation", "3×2 + 4×3 주문", "재고 8 / 17", "6 / 14", "high"),
 "B14": (["REQ-STAT-02"], "state_transition", "1×1 주문 → 취소", "CANCELED", "409 INVALID_STATUS", "high"),
 "B15": (["REQ-PAY-01"], "payment_integrity", "4×1+쿠폰 주문 → PREPARING → 취소", "REFUNDED, refund 16,500", "payment APPROVED", "high"),
 "B16": (["REQ-STAT-01"], "state_transition", "3×1 주문 → PREPARING → SHIPPING → DELIVERED", "DELIVERED", "409 INVALID_TRANSITION", "high"),
 "B17": (["REQ-ACL-03", "REQ-CART-01"], "auth_bypass", "토큰 없이 POST cart/items", "401", "2xx(손님 장바구니)", "high"),
 "B18": (["REQ-ACL-01"], "error_mapping", "buyer1 토큰으로 관리자 상태 변경", "403 FORBIDDEN", "401", "medium"),
 "B20": (["REQ-NET-01"], "input_validation", "zip=12345ABC", "422 INVALID_ZIP", "200", "medium"),
 "B21": (["REQ-NET-03"], "error_masking", "택배사 정상 조회 → fail=true → zip=54321", "503 CARRIER_UNAVAILABLE", "200(이전 결과)", "high"),
 "B22": (["REQ-NET-02", "REQ-NET-03"], "error_mapping", "carrier delay 1.8", "504 CARRIER_TIMEOUT", "503 CARRIER_UNAVAILABLE", "medium"),
 "B23": (["REQ-UI-01", "REQ-ENV-01"], "browser_env", "1·4 담기 → Chrome·Firefox·WebKit GET /shop", "버튼 보임·결제하기", "Chrome 만 숨김", "high"),
 "B24": (["REQ-UI-02"], "ui_layout", "Chrome GET /shop", "고객센터 하단", "상단에만", "low"),
 "B25": (["REQ-SRCH-04", "REQ-UI-03"], "ui_mapping", "Chrome GET /shop", "(품절) 6 만", "5·6 모두", "high"),
 "B26": (["REQ-AUTH-05"], "error_mapping", "login buyer1 password=\"\"", "401 INVALID_CREDENTIALS", "422 INVALID_PASSWORD", "medium"),
}
MULTISTEP = {"B03", "B04", "B08", "B09", "B10", "B12", "B13", "B15", "B16", "B21", "B23"}
SCREEN = {"B23", "B24", "B25"}
ores = {r["id"]: r for r in json.loads((GT / "holdout5_oracles/oracle_results_i.json").read_text(encoding="utf-8"))}
fy = yaml.safe_load((GT / "faults.yaml").read_text(encoding="utf-8"))
assert not any(f["id"].startswith("H5-") for f in fy["faults"])
assert len(I) == 25 and set(ores) == {f"H5-{k}" for k in I}
for k, (reqs, typ, repro, exp, act, sev) in I.items():
    fid = f"H5-{k}"
    assert ores[fid]["observed"]
    fy["faults"].append({"id": fid, "defect_family_id": fid, "split": "holdout5", "source": "independent", "type": typ,
                         "area": area(reqs[0]), "requirement_ids": reqs, "severity": sev,
                         "multistep": k in MULTISTEP, "screen": k in SCREEN, "repro": repro, "expected": exp, "actual": act,
                         "intermittent": False, "dataset_version": "holdout5-I",
                         "ground_truth_source": "independent_author(GPT 텍스트 원문) + 결함별 Oracle"})
(GT / "faults.yaml").write_text(yaml.safe_dump(fy, allow_unicode=True, sort_keys=False), encoding="utf-8")
print("등록", len(I), "다단계", len(MULTISTEP))
