# 2번째 모델(Gemma 4 31B) 결과 — docs/MODEL2_PREREG.md 기준

- **결론1 위임(AI 단독 미탐)**: 충족
- **결론2 경계(holdout3)**: 충족
- **결론3 탐색(holdout5)**: 충족
- **결론3 탐색(holdout6)**: 충족

## holdout3 (결함 37)

| 계획 | AI 테스트 수 | AI 단독 | 경계 단독 | AI+경계 | 탐색 단독 | AI+경계+탐색 | Gemini 같은 v AI | Gemini AI+경계 | clean FAIL |
|---|---|---|---|---|---|---|---|---|---|
| v3a | 24 | 16/37 | 13/37 | 20/37 | 28/37 | 33/37 | 24/37 | 27/37 | TC-order-01, TC-order-04, TC-search-02, TC-state-01, TC-state-02 |
| v3b | 31 | 17/37 | 13/37 | 21/37 | 28/37 | 33/37 | 26/37 | 28/37 | TC-ord-04 |
| v3c | 24 | 16/37 | 13/37 | 21/37 | 28/37 | 33/37 | 25/37 | 27/37 | TC-acl-01, TC-cart-01, TC-order-03, TC-search-02, TC-state-01, TC-state-02 |

- 기준: {"ai_missed_all": true, "boundary_imp_pp": [10.899999999999999, 10.899999999999999, 13.599999999999994], "boundary_median_pp": 10.899999999999999, "boundary_n_improved": 3, "boundary_met": true}

## holdout5 (결함 25)

| 계획 | AI 테스트 수 | AI 단독 | 경계 단독 | AI+경계 | 탐색 단독 | AI+경계+탐색 | AI+경계+일반 | AI+경계+약한탐색 | Gemini 같은 v AI | Gemini AI+경계 | clean FAIL |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v3a | 24 | 5/25 | 6/25 | 8/25 | 8/25 | 13/25 | 9/25 | 8/25 | 8/25 | 9/25 | TC-order-01, TC-order-04, TC-search-02, TC-state-01, TC-state-02 |
| v3b | 31 | 5/25 | 6/25 | 8/25 | 8/25 | 12/25 | 9/25 | 8/25 | 8/25 | 8/25 | TC-ord-04 |
| v3c | 24 | 3/25 | 6/25 | 6/25 | 8/25 | 12/25 | 8/25 | 6/25 | 9/25 | 10/25 | TC-acl-01, TC-cart-01, TC-order-03, TC-search-02, TC-state-01, TC-state-02 |

- 기준: {"ai_missed_all": true, "explore_imp_pp": [20.0, 16.0, 24.0], "explore_median_pp": 20.0, "explore_n_improved": 3, "beat_generic": 3, "beat_weak": 3, "explore_met": true}

## holdout6 (결함 25)

| 계획 | AI 테스트 수 | AI 단독 | 경계 단독 | AI+경계 | 탐색 단독 | AI+경계+탐색 | AI+경계+일반 | AI+경계+약한탐색 | Gemini 같은 v AI | Gemini AI+경계 | clean FAIL |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v3a | 24 | 2/25 | 4/25 | 5/25 | 14/25 | 14/25 | 6/25 | 5/25 | 4/25 | 6/25 | TC-order-01, TC-order-04, TC-search-02, TC-state-01, TC-state-02 |
| v3b | 31 | 3/25 | 4/25 | 6/25 | 14/25 | 14/25 | 6/25 | 6/25 | 6/25 | 7/25 | TC-ord-04 |
| v3c | 24 | 2/25 | 4/25 | 6/25 | 14/25 | 14/25 | 6/25 | 6/25 | 5/25 | 7/25 | TC-acl-01, TC-cart-01, TC-order-03, TC-search-02, TC-state-01, TC-state-02 |

- 기준: {"ai_missed_all": true, "explore_imp_pp": [36.0, 32.0, 32.0], "explore_median_pp": 32.0, "explore_n_improved": 3, "beat_generic": 3, "beat_weak": 3, "explore_met": true}
