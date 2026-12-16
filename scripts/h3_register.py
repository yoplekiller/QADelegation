"""Holdout3 라벨 등록: I 20 → faults.yaml(split holdout3), G 17 → mutants.yaml(split holdout3).
라벨 = holdout3_interpretation.md §4(I) / oracles_g.LABELS(G). G severity = 요구사항 impact 최댓값(기존 규칙)."""
import json, sys
import yaml
from qadf import ROOT
GT = ROOT / "datasets" / "ground_truth"
sys.path.insert(0, str(GT / "holdout3_oracles"))
import oracles_g as og

ORDER = ["low", "medium", "high", "critical"]
meta = yaml.safe_load((ROOT / "datasets/requirements/requirement_meta.yaml").read_text(encoding="utf-8"))
imp = lambda r: (meta["requirements"].get(r) or {}).get("impact", meta["defaults"]["impact"])
area = lambda r: (meta["requirements"].get(r) or {}).get("area")

# I — 원문 표(엑셀 셀 값) 그대로: REQ, 유형, 조건, 정상, 결함, severity
I = {
 "B01": (["REQ-AUTH-03"], "duplicate_validation", "signup buyer1@test.com / Newpass123! / 신규회원", "409 EMAIL_TAKEN", "201 가입 성공", "high"),
 "B02": (["REQ-AUTH-05"], "state_isolation", "buyer1 오답 5회 → buyer2 정상 로그인", "buyer2 200 + token", "buyer2 423", "high"),
 "B03": (["REQ-AUTH-05"], "state_reset", "buyer1 오답 4 → 성공 → 오답 1 → 성공", "마지막 200 + token", "423", "high"),
 "B04": (["REQ-SRCH-01", "REQ-SRCH-02"], "wrong_filter", "GET q=1kg&category=meat", "ID 8 만", "ID 3,4,8", "medium"),
 "B05": (["REQ-SRCH-03"], "wrong_sort", "GET category=fruit&sort=price_asc", "2,1,7", "7,2,1", "medium"),
 "B06": (["REQ-SRCH-04", "REQ-ORD-03"], "stale_state", "3×10 주문 → q=한우", "stock 0, sold_out true", "sold_out false", "medium"),
 "B07": (["REQ-CART-03"], "wrong_calculation", "1×2, 2×3 → GET cart", "31,500/0/31,500", "22,500/3,000/25,500", "high"),
 "B08": (["REQ-CART-03", "REQ-ORD-02"], "wrong_calculation", "3×1 + WELCOME10 주문", "32,000/3,200/0/28,800", "배송비 3,000 / 31,800", "high"),
 "B09": (["REQ-ORD-01", "REQ-ORD-02"], "payment_integrity", "1×2 + WELCOME10 주문", "total=payment.amount=19,200", "payment.amount 21,000", "critical"),
 "B10": (["REQ-ORD-04"], "idempotency_isolation", "buyer1·buyer2 같은 idempotency_key", "각자 새 주문 12,000 / 32,000", "buyer2 에게 buyer1 주문", "critical"),
 "B11": (["REQ-STAT-01"], "state_transition", "PREPARING→SHIPPING→PREPARING", "409 INVALID_TRANSITION", "PREPARING 으로 변경", "high"),
 "B12": (["REQ-STAT-02", "REQ-PAY-01"], "state_transition", "2×2 주문 → PREPARING → 고객 취소", "CANCELED/REFUNDED/12,000/재고 30", "409 INVALID_STATUS", "high"),
 "B13": (["REQ-PAY-01"], "partial_restore", "1×2, 3×10 주문 → 취소 → 3×10 담기", "재고 50/10, 담기 성공", "ID3 재고 0, 409", "high"),
 "B14": (["REQ-ACL-03"], "auth_bypass", "토큰 없이 취소", "401, PAID 유지", "취소 성공", "critical"),
 "B15": (["REQ-ACL-02"], "info_exposure", "buyer2 가 buyer1 주문 취소", "404 NOT_FOUND", "403 FORBIDDEN", "medium"),
 "B16": (["REQ-NET-01"], "input_validation", "zip=1e004", "422 INVALID_ZIP", "200 (10000 처리)", "medium"),
 "B17": (["REQ-NET-02"], "error_mapping", "carrier delay 1.8", "504 CARRIER_TIMEOUT", "504 CARRIER_UNAVAILABLE", "medium"),
 "B18": (["REQ-NET-03"], "error_mapping", "carrier fail", "503 CARRIER_UNAVAILABLE", "503 SERVICE_UNAVAILABLE", "medium"),
 "B19": (["REQ-UI-01"], "browser_env", "Chrome·Firefox·WebKit GET /shop", "제목 미니샵", "Firefox 만 상품 목록", "low"),
 "B20": (["REQ-UI-02"], "ui_text", "GET /shop 하단", "고객센터 1588-0000", "고객센터 0000-1588", "medium"),
}
BOUNDARY_I = {"B06", "B08", "B16"}
ores = {r["id"]: r for r in json.loads((GT / "holdout3_oracles/oracle_results_i.json").read_text(encoding="utf-8"))}
fy = yaml.safe_load((GT / "faults.yaml").read_text(encoding="utf-8"))
assert not any(f["id"].startswith("H3-") for f in fy["faults"])
for k, (reqs, typ, repro, exp, act, sev) in I.items():
    fid = f"H3-{k}"
    assert ores[fid]["observed"]
    fy["faults"].append({"id": fid, "defect_family_id": fid, "split": "holdout3", "source": "independent", "type": typ,
                         "area": area(reqs[0]), "requirement_ids": reqs, "severity": sev, "boundary": k in BOUNDARY_I,
                         "repro": repro, "expected": exp, "actual": act, "intermittent": False,
                         "dataset_version": "holdout3-I",
                         "ground_truth_source": "independent_author(GPT, 사용자 정리 엑셀) + 결함별 Oracle"})
(GT / "faults.yaml").write_text(yaml.safe_dump(fy, allow_unicode=True, sort_keys=False), encoding="utf-8")

TYPE = {"SDL": "missing_statement", "RVR": "wrong_value", "VAR": "wrong_variable", "CRL": "wrong_constant", "ARG": "wrong_argument_order",
        "ROR": "wrong_comparison", "CRP": "wrong_constant", "LCR": "wrong_logic_operator", "UOI": "missing_negation", "AOR": "wrong_arithmetic"}
gres = json.loads((GT / "holdout3_oracles/oracle_results_g.json").read_text(encoding="utf-8"))
mu = yaml.safe_load((GT / "mutants.yaml").read_text(encoding="utf-8"))
assert not any(m["id"].startswith("H3-") for m in mu["mutants"])
n = 0
for x in gres:
    if not x.get("observed"):
        continue
    k = int(x["id"][-2:]); c = x["cand"]; reqs, bnd = og.LABELS[k]
    sev = max((imp(r) for r in reqs), key=ORDER.index)
    mu["mutants"].append({"id": x["id"], **{f: c[f] for f in ("op", "func", "line", "start", "end", "original", "replacement", "context")},
        "split": "holdout3", "source": "mutation", "type": TYPE[c["op"]], "boundary": bnd, "verified": True, "intermittent": False,
        "requirement_ids": reqs, "severity": sev, "area": area(reqs[0]), "expected": "clean 과 같은 동작(요구사항대로)",
        "actual": f"{c['context'].strip()} 에서 '{c['original']}'→'{c['replacement']}'", "defect_id": x["id"],
        "defect_family_id": f"LOC-{c['func']}-L{c['line']}", "mutation_location": f"sut/app.py:{c['line']} ({c['func']})",
        "mutation_operator": c["op"], "root_cause_type": TYPE[c["op"]], "dataset_version": "holdout3-G",
        "observability": "OBSERVED_BY_ORACLE",
        "ground_truth_source": "holdout3 결함별 Oracle(datasets/ground_truth/holdout3_oracles/oracles_g.py), clean 3/3 PASS + 변형 3/3 FAIL"})
    n += 1
(GT / "mutants.yaml").write_text(yaml.safe_dump(mu, allow_unicode=True, sort_keys=False), encoding="utf-8")
print("I", len(I), "G", n)
