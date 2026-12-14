# 결함 기준 비교: gemini_v1-holdout → gemini_v2a-holdout

- 계획 해시 A 25eab6b52031 / B cc231d622167 · 프롬프트 v1 → v2
- 공통 결함 28개 (A에만 0, B에만 0)

| 지표 | A | B |
|---|---|---|
| 엄격 탐지(결함) | 25/28 | 24/28 |
| 양측 95% CP | [0.7177, 0.9773] | [0.6733, 0.9597] |
| 미탐 단측 95% 상한 | 25.4% | 29.8% |
| 증상 탐지 | 25/28 | 25/28 |
| 이상 신호 | 25/28 | 25/28 |
| FNR (요구사항×반복) | 12.3% (14/114) | 24.3% (27/111) |
| False PASS Rate (요구사항×반복) | 12.7% (14/110) | 22.0% (27/123) |
| FPR (요구사항×반복) | 0.0% (0/96) | 0.0% (0/96) |
| 체계적 False PASS (결함,요구사항) | 4 | 9 |
| BLOCKED 비율 | 1.4% | 1.7% |
| TC 수 | 33 | 32 |
| 실행 시간(초) | 689.4 | 680.2 |
| 요구사항 커버리지(실행) | 97.0% | 97.0% |

## 같은 결함 기준 전이

| 전이 | 개수 | 결함 |
|---|---|---|
| A 미탐 → B 탐지 | 2 | M006, M028 |
| A 탐지 → B 미탐 (회귀) | 3 | H04, H08, M068 |
| 둘 다 탐지 | 22 | - |
| 둘 다 미탐 | 1 | H10 |

- McNemar exact 양측 p = 1.0 (불일치 쌍만 사용)

| 연산자/유형 | A미탐→B탐지 | 회귀 | 둘 다 탐지 | 둘 다 미탐 |
|---|---|---|---|---|
| AOR | 0 | 1 | 3 | 0 |
| CRP | 2 | 0 | 4 | 0 |
| ROR | 0 | 0 | 7 | 0 |
| UOI | 0 | 0 | 1 | 0 |
| data_inconsistency | 0 | 1 | 0 | 0 |
| duplicate_request | 0 | 0 | 1 | 0 |
| intermittent | 0 | 1 | 0 | 0 |
| missing_authorization | 0 | 0 | 2 | 0 |
| missing_exception_handling | 0 | 0 | 1 | 0 |
| missing_ui_element | 0 | 0 | 1 | 0 |
| requirement_mismatch | 0 | 0 | 1 | 0 |
| session_management | 0 | 0 | 1 | 0 |
| wrong_filter | 0 | 0 | 0 | 1 |

> 계획 1개씩 비교면 프롬프트 효과와 계획 생성 편차를 구분할 수 없다(일반화 금지)

# 모델 비교: gemini-3.8-flash → gemini-3.8-flash

| 지표 | 기존 | 신규 |
|---|---|---|
| recall | 0.869 | 0.857 |
| precision | 0.926 | 0.903 |
| f1 | 0.897 | 0.879 |
| false_positive_rate | 0.0 | 0.0 |
| requirement_coverage_executed | 0.97 | 0.97 |
| verdict_consistency | 0.999 | 1.0 |
| evidence_agreement | 1.0 | 1.0 |

## Level 변경 추천

- TC-AUTH-03: L3→L2 보류 (전체 지표 퇴보)
- TC-CART-03: L3→L2 보류 (전체 지표 퇴보)
- TC-ORD-02: L2→L3 사람 개입 강화

⚠ 신규 결과가 기존보다 Recall 이 낮거나 FPR 이 높다 → 해당 영역 사람 개입 비중 상향