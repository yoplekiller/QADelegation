"""Holdout6 라벨 등록: I 25 → faults.yaml(split holdout6). G 없음(사전 등록 §2). B25 제외·예비 B26 사용.
라벨 = 원문 requirement·severity(holdout6_independent_raw.md) + 다단계 라벨(holdout6_interpretation.md §3, run 전 고정)."""
import json
import yaml
from qadf import ROOT
GT = ROOT / "datasets" / "ground_truth"
meta = yaml.safe_load((ROOT / "datasets/requirements/requirement_meta.yaml").read_text(encoding="utf-8"))
area = lambda r: (meta["requirements"].get(r) or {}).get("area")

# (REQ, 유형, 조건, 정상, 결함, severity) — 원문 그대로 요약
I = {
 "B01": (["REQ-AUTH-01", "REQ-AUTH-02"], "input_validation", "signup password=abcdefgh", "201", "422 INVALID_PASSWORD", "medium"),
 "B02": (["REQ-AUTH-03"], "input_validation", "signup name='ABCDEFGHIJK LMNOPQRSTUV'(23자)", "422 INVALID_NAME", "201", "medium"),
 "B03": (["REQ-AUTH-05"], "wrong_counter", "buyer1 오답 4회 → 정답", "200 + token", "423 ACCOUNT_LOCKED", "high"),
 "B04": (["REQ-AUTH-04", "REQ-SESS-01"], "session", "로그인 → GET cart 2번", "200, 200", "200, 401 SESSION_EXPIRED", "high"),
 "B05": (["REQ-SRCH-01"], "wrong_filter", "GET q=%", "빈 결과", "8개 전부", "medium"),
 "B06": (["REQ-SRCH-01", "REQ-SRCH-02"], "wrong_filter", "GET q=우유&category=fruit", "빈 결과", "ID 1,2,5,7", "medium"),
 "B07": (["REQ-SRCH-02", "REQ-SRCH-03"], "wrong_sort", "GET category=fruit&sort=name", "7,2,1", "1,2,7", "medium"),
 "B08": (["REQ-SRCH-04", "REQ-ORD-03"], "stale_state", "buyer1 3×10 담기 → q=등심", "sold_out false", "sold_out true", "high"),
 "B09": (["REQ-CART-01", "REQ-CART-02"], "input_validation", "1×6 담기 → 1×6 담기", "108,000/0/108,000", "422 INVALID_QTY", "medium"),
 "B10": (["REQ-CART-03"], "wrong_calculation", "1×1 + 2×1 → GET cart", "13,500/3,000/16,500", "total 19,500", "high"),
 "B11": (["REQ-ORD-01", "REQ-ORD-02"], "wrong_calculation", "1×1 + 8×1 + WELCOME10 주문", "discount 2,100 / 21,900", "900 / 23,100", "high"),
 "B12": (["REQ-ORD-01", "REQ-ORD-04"], "idempotency", "1×1 주문{} → 3×1 주문{}", "새 주문 32,000", "O1 반환(12,000)", "high"),
 "B13": (["REQ-CART-02", "REQ-ORD-03"], "stale_state", "b1 3×6 담기 → b2 3×5 주문 → b1 3×1 담기", "409 INSUFFICIENT_STOCK", "2xx", "high"),
 "B14": (["REQ-STAT-01"], "state_transition", "4×1+쿠폰 주문 → PREPARING → SHIPPING", "SHIPPING", "409 INVALID_TRANSITION", "high"),
 "B15": (["REQ-ORD-02", "REQ-PAY-01"], "payment_integrity", "3×1+쿠폰 주문 → 취소", "refund 28,800", "25,600", "high"),
 "B16": (["REQ-ORD-03", "REQ-PAY-01"], "stale_state", "b1 3×3 주문 → b2 3×4 주문 → b1 취소 → b1 3×7 담기", "재고 6, 409", "재고 10, 2xx", "high"),
 "B17": (["REQ-ACL-03"], "auth_bypass", "토큰 없이 GET cart", "401", "200 빈 장바구니", "medium"),
 "B18": (["REQ-ACL-02", "REQ-STAT-02"], "access_control", "b1 주문 → b2 주문 → b1 O1 취소", "CANCELED", "404 NOT_FOUND", "high"),
 "B19": (["REQ-ACL-01", "REQ-STAT-01"], "access_control", "b1 주문 → b1 관리자 API(403) → admin PREPARING", "PREPARING", "403 FORBIDDEN", "high"),
 "B20": (["REQ-NET-01"], "input_validation", "zip=12-345", "422 INVALID_ZIP", "200", "medium"),
 "B21": (["REQ-NET-02"], "error_format", "carrier delay 1.8", "504 {code, message}", "message 없음", "medium"),
 "B22": (["REQ-NET-03"], "error_mapping", "fail=true → zip 2번 조회", "503, 503", "503, 429", "medium"),
 "B23": (["REQ-UI-01"], "ui_text", "Chrome /shop → 주문 → /shop", "제목 미니샵", "주문 완료", "low"),
 "B24": (["REQ-UI-02"], "ui_mapping", "Chrome: 1×1 담기 → /shop", "고객센터 1588-0000", "고객센터 9000", "medium"),
 "B26": (["REQ-AUTH-01", "REQ-AUTH-03"], "error_mapping", "signup buyer1@test.com(중복)", "409 EMAIL_TAKEN", "422 INVALID_EMAIL", "medium"),
}
MULTISTEP = {"B03", "B04", "B09", "B10", "B11", "B12", "B13", "B14", "B16", "B18", "B19", "B22"}
SCREEN = {"B23", "B24"}
ores = {r["id"]: r for r in json.loads((GT / "holdout6_oracles/oracle_results_i.json").read_text(encoding="utf-8"))}
fy = yaml.safe_load((GT / "faults.yaml").read_text(encoding="utf-8"))
assert not any(f["id"].startswith("H6-") for f in fy["faults"])
assert len(I) == 25 and set(ores) == {f"H6-{k}" for k in I}
for k, (reqs, typ, repro, exp, act, sev) in I.items():
    fid = f"H6-{k}"
    assert ores[fid]["observed"]
    fy["faults"].append({"id": fid, "defect_family_id": fid, "split": "holdout6", "source": "independent", "type": typ,
                         "area": area(reqs[0]), "requirement_ids": reqs, "severity": sev,
                         "multistep": k in MULTISTEP, "screen": k in SCREEN, "repro": repro, "expected": exp, "actual": act,
                         "intermittent": False, "dataset_version": "holdout6-I",
                         "ground_truth_source": "independent_author(GPT 텍스트 원문) + 결함별 Oracle"})
(GT / "faults.yaml").write_text(yaml.safe_dump(fy, allow_unicode=True, sort_keys=False), encoding="utf-8")
print("등록", len(I), "다단계", len(MULTISTEP), "화면", len(SCREEN))
