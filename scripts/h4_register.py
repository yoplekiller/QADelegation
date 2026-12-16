"""Holdout4 라벨 등록: I 25 → faults.yaml(split holdout4). G 없음(사전 등록 §2).
라벨 = 원문 requirement·severity(holdout4_independent_raw.md) + 다단계 라벨(holdout4_interpretation.md §3, run 전 고정)."""
import json
import yaml
from qadf import ROOT
GT = ROOT / "datasets" / "ground_truth"
meta = yaml.safe_load((ROOT / "datasets/requirements/requirement_meta.yaml").read_text(encoding="utf-8"))
area = lambda r: (meta["requirements"].get(r) or {}).get("area")

# (REQ, 유형, 조건, 정상, 결함, severity) — 원문 그대로 요약
I = {
 "B01": (["REQ-AUTH-01"], "input_validation", "signup email=newbuyer@test.com@other.com", "422 INVALID_EMAIL", "201", "medium"),
 "B02": (["REQ-AUTH-03"], "input_validation", "signup name=가나다라마바사아(8자)", "201", "422 INVALID_NAME(24바이트)", "medium"),
 "B03": (["REQ-AUTH-04", "REQ-AUTH-05"], "auth_integrity", "login buyer1 / Adm1nPass!", "401 INVALID_CREDENTIALS", "200 + buyer1 token", "critical"),
 "B04": (["REQ-SESS-01"], "state_isolation", "buyer1 로그인 → +1200s → buyer2 로그인 → +601s → buyer2 GET cart", "200", "401 SESSION_EXPIRED", "high"),
 "B05": (["REQ-SRCH-02"], "wrong_filter", "GET category=fruit&min_price=8000&max_price=15000", "ID 1 만", "ID 1,4,8", "medium"),
 "B06": (["REQ-SRCH-01"], "wrong_filter", "GET q=1kg 사과", "빈 결과", "ID 1", "medium"),
 "B07": (["REQ-SRCH-03"], "wrong_sort", "GET category=fruit&sort=name", "7,2,1", "2,1,7", "medium"),
 "B08": (["REQ-SRCH-02", "REQ-SRCH-03"], "input_validation", "GET category=fruit&sort=price_ascending", "422", "200 목록", "medium"),
 "B09": (["REQ-CART-03", "REQ-ORD-01"], "stale_state", "1×1 담기 → 주문 → GET cart", "0/0/0", "배송비 3,000 / total 3,000", "high"),
 "B10": (["REQ-CART-02"], "wrong_calculation", "1×8 담기 → 3×3 담기", "성공, 168,000 / 배송비 0", "409 INSUFFICIENT_STOCK", "high"),
 "B11": (["REQ-CART-03", "REQ-ORD-02"], "wrong_condition", "1×1 + WELCOME10 주문", "할인 0(주문 시 total 12,000)", "discount 900 / total 11,100", "high"),
 "B12": (["REQ-ORD-04", "REQ-ORD-05"], "wrong_order_of_checks", "4×1 주문(key) → 빈 장바구니로 같은 key 재주문", "처음 주문 반환 18,000, 재고 19", "409 CART_EMPTY", "high"),
 "B13": (["REQ-ORD-01", "REQ-ORD-02"], "stale_state", "1×2+쿠폰 주문 → 4×1 쿠폰 없이 주문", "15,000/3,000/0/18,000", "할인 1,500 / 16,500", "high"),
 "B14": (["REQ-STAT-02", "REQ-PAY-01"], "state_transition", "3×2 주문 → 취소 → 재취소", "재취소 거부, 재고 10", "재취소 성공, 재고 12", "critical"),
 "B15": (["REQ-STAT-01", "REQ-PAY-01"], "state_transition", "1×1 주문 → 취소 → 관리자 PREPARING", "거부, CANCELED 유지", "PREPARING 으로 변경", "high"),
 "B16": (["REQ-ORD-02", "REQ-PAY-01"], "payment_integrity", "1×2+쿠폰 주문 → 취소", "refund 19,200", "refund 21,000", "critical"),
 "B18": (["REQ-ACL-01", "REQ-ACL-03"], "wrong_order_of_checks", "토큰 없이 관리자 상태 변경", "401, PAID 유지", "403 FORBIDDEN", "medium"),
 "B19": (["REQ-AUTH-04", "REQ-ACL-03"], "auth_bypass", "Bearer holdout4-unissued-token 으로 GET cart", "401", "200", "high"),
 "B20": (["REQ-ACL-02", "REQ-STAT-02"], "info_exposure", "buyer1 주문 SHIPPING → buyer2 취소", "404 NOT_FOUND", "409 INVALID_STATUS", "high"),
 "B21": (["REQ-NET-01"], "input_validation", "zip=01234", "200(형식 통과)", "422 INVALID_ZIP", "medium"),
 "B22": (["REQ-NET-02"], "timeout_policy", "carrier delay 1.8", "504 CARRIER_TIMEOUT (2초 안)", "200 (약 1.8초)", "high"),
 "B23": (["REQ-NET-01", "REQ-NET-03"], "wrong_order_of_checks", "carrier fail + zip=1234", "422 INVALID_ZIP", "503 CARRIER_UNAVAILABLE", "medium"),
 "B25": (["REQ-UI-01", "REQ-ENV-01"], "browser_env", "Chrome·Firefox·WebKit GET /shop", "버튼 결제하기", "Firefox 만 주문하기", "low"),
 "B26": (["REQ-AUTH-05"], "error_mapping", "login unregistered@test.com", "401 INVALID_CREDENTIALS", "404 USER_NOT_FOUND", "medium"),
 "B27": (["REQ-SRCH-03"], "wrong_sort", "GET sort=price_asc", "5,2,6,1,8,4,7,3", "2,1,7,8,4,3,5,6", "medium"),
}
MULTISTEP = {"B04", "B09", "B10", "B12", "B13", "B14", "B15", "B20", "B25"}
ores = {r["id"]: r for r in json.loads((GT / "holdout4_oracles/oracle_results_i.json").read_text(encoding="utf-8"))}
fy = yaml.safe_load((GT / "faults.yaml").read_text(encoding="utf-8"))
assert not any(f["id"].startswith("H4-") for f in fy["faults"])
assert len(I) == 25 and set(ores) == {f"H4-{k}" for k in I}
for k, (reqs, typ, repro, exp, act, sev) in I.items():
    fid = f"H4-{k}"
    assert ores[fid]["observed"]
    fy["faults"].append({"id": fid, "defect_family_id": fid, "split": "holdout4", "source": "independent", "type": typ,
                         "area": area(reqs[0]), "requirement_ids": reqs, "severity": sev,
                         "multistep": k in MULTISTEP, "repro": repro, "expected": exp, "actual": act,
                         "intermittent": False, "dataset_version": "holdout4-I",
                         "ground_truth_source": "independent_author(GPT 텍스트 원문) + 결함별 Oracle"})
(GT / "faults.yaml").write_text(yaml.safe_dump(fy, allow_unicode=True, sort_keys=False), encoding="utf-8")
print("등록", len(I), "다단계", len(MULTISTEP))
