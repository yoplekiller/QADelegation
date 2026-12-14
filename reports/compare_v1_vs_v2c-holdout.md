# 결함 기준 비교: gemini_v1-holdout → gemini_v2c-holdout

- 계획 해시 A 25eab6b52031 / B d06cb95ce018 · 프롬프트 v1 → v2
- 공통 결함 28개 (A에만 0, B에만 0)

| 지표 | A | B |
|---|---|---|
| 엄격 탐지(결함) | 25/28 | 25/28 |
| 양측 95% CP | [0.7177, 0.9773] | [0.7177, 0.9773] |
| 미탐 단측 95% 상한 | 25.4% | 25.4% |
| 증상 탐지 | 25/28 | 25/28 |
| 이상 신호 | 25/28 | 25/28 |
| FNR (요구사항×반복) | 12.3% (14/114) | 21.1% (24/114) |
| False PASS Rate (요구사항×반복) | 12.7% (14/110) | 20.0% (24/120) |
| FPR (요구사항×반복) | 0.0% (0/96) | 0.0% (0/96) |
| 체계적 False PASS (결함,요구사항) | 4 | 8 |
| BLOCKED 비율 | 1.4% | 1.3% |
| TC 수 | 33 | 32 |
| 실행 시간(초) | 689.4 | 672.1 |
| 요구사항 커버리지(실행) | 97.0% | 97.0% |

## 같은 결함 기준 전이

| 전이 | 개수 | 결함 |
|---|---|---|
| A 미탐 → B 탐지 | 1 | M006 |
| A 탐지 → B 미탐 (회귀) | 1 | M068 |
| 둘 다 탐지 | 24 | - |
| 둘 다 미탐 | 2 | H10, M028 |

- McNemar exact 양측 p = 1.0 (불일치 쌍만 사용)

| 연산자/유형 | A미탐→B탐지 | 회귀 | 둘 다 탐지 | 둘 다 미탐 |
|---|---|---|---|---|
| AOR | 0 | 1 | 3 | 0 |
| CRP | 1 | 0 | 4 | 1 |
| ROR | 0 | 0 | 7 | 0 |
| UOI | 0 | 0 | 1 | 0 |
| data_inconsistency | 0 | 0 | 1 | 0 |
| duplicate_request | 0 | 0 | 1 | 0 |
| intermittent | 0 | 0 | 1 | 0 |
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
| recall | 0.869 | 0.893 |
| precision | 0.926 | 0.874 |
| f1 | 0.897 | 0.883 |
| false_positive_rate | 0.0 | 0.0 |
| requirement_coverage_executed | 0.97 | 0.97 |
| verdict_consistency | 0.999 | 1.0 |
| evidence_agreement | 1.0 | 1.0 |

## Level 변경 추천

- TC-CART-03: L3→L2 추천
- TC-ORD-02: L2→L3 사람 개입 강화
- TC-ORD-03: L3→L2 추천