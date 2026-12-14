# QADF 리포트 — gemini_v1c-holdout

> 결과 성격: **실측** · 계획: `llm` gemini-3.8-flash · 분할: holdout · 반복 3회 · 테스트 32개 · 결함 28개

## 전체 지표

| 지표 | 값 | 95% CI | 표본 |
|---|---|---|---|
| Recall (결함 단위, 과반 반복 탐지) | 67.9% | [49–82%] | 결함 19/28 |
| Recall (결함×반복 시행) | 69.0% | [58–78%] | 결함×반복 84 |
| Precision | 46.9% | [39–55%] | FAIL 보고 162 |
| F1 | 0.558 | | |
| False Positive Rate (정상 버전 FAIL) | 3.1% | [1–9%] | |
| False Negative Rate | 31.0% | | |
| 요구사항 커버리지(실행 기준) | 97.0% | | 미커버: REQ-UX-01 |
| 테스트 실행률 (PASS+FAIL) | 98.3% | | {'PASS': 2574, 'FAIL': 162, 'BLOCKED': 48} |
| 판정 일관성 (반복 간) | 99.9% | | 불일치 2건 |
| 판정-증빙 일치율 (독립 재계산) | 100.0% | | |
| 무결성 위반 | 0 | | |
| 실행 시간 | 681.5초 | | 테스트당 평균 0.183초 |
| LLM 호출 / 토큰 | 1회 / 입력 2,798 · 출력 13,273 | | 비용 0.051872 |

반복 간 판정이 달랐던 경우: H08:TC-ORD-03, H08:TC-PAY-01

## 심각도별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| critical | 15/15 | 100.0% | [80–100%] | 5 | ESTABLISHED |
| high | 19/30 | 63.3% | [46–78%] | 10 | ESTABLISHED |
| low | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| medium | 18/33 | 54.5% | [38–70%] | 11 | ESTABLISHED |

## 결함 영역별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| access_control | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| auth | 9/9 | 100.0% | [70–100%] | 3 | ESTABLISHED |
| boundary | 9/18 | 50.0% | [29–71%] | 6 | ESTABLISHED |
| cart_order | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| data_integrity | 1/3 | 33.3% | [6–79%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| duplicate_request | 0/3 | 0.0% | [0–56%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| network | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| payment | 3/6 | 50.0% | [19–81%] | 2 | ESTABLISHED |
| search | 9/12 | 75.0% | [47–91%] | 4 | ESTABLISHED |
| session | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| ui_text | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| validation | 3/9 | 33.3% | [12–65%] | 3 | ESTABLISHED |

## 분할별

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| holdout | 58/84 | 69.0% | [58–78%] | 28 | ESTABLISHED |

## 결함별 탐지

| 결함 | 분할 | 유형 | 심각도 | 탐지/반복 | 잡은 테스트 |
|---|---|---|---|---|---|
| H01 | holdout | missing_ui_element | low | 3/3 | TC-UI-02 |
| H02 | holdout | missing_authorization | critical | 3/3 | TC-ACL-01 |
| H03 | holdout | missing_authorization | critical | 3/3 | TC-ACL-02 |
| H04 | holdout | data_inconsistency | high | 0/3 | — (미탐) |
| H05 | holdout | duplicate_request | high | 0/3 | — (미탐) |
| H06 | holdout | session_management | high | 3/3 | TC-SESS-02 |
| H07 | holdout | missing_exception_handling | medium | 3/3 | TC-NET-02, TC-NET-03 |
| H08 | holdout | intermittent | high | 1/3 | TC-ORD-03 |
| H09 | holdout | requirement_mismatch | medium | 3/3 | TC-AUTH-02 |
| H10 | holdout | wrong_filter | medium | 0/3 | — (미탐) |
| M003 | holdout | boundary | high | 3/3 | TC-AUTH-05 |
| M006 | holdout | boundary | high | 0/3 | — (미탐) |
| M010 | holdout | boundary | medium | 3/3 | TC-NET-02 |
| M021 | holdout | boundary | medium | 0/3 | — (미탐) |
| M028 | holdout | boundary | medium | 0/3 | — (미탐) |
| M030 | holdout | wrong_condition | high | 3/3 | TC-AUTH-05 |
| M034 | holdout | wrong_calculation | high | 3/3 | TC-AUTH-05 |
| M035 | holdout | wrong_condition | low | 3/3 | TC-SRCH-04 |
| M038 | holdout | wrong_condition | medium | 3/3 | TC-SRCH-02 |
| M039 | holdout | wrong_condition | medium | 3/3 | TC-SRCH-02 |
| M047 | holdout | wrong_condition | critical | 3/3 | TC-CART-03, TC-ORD-01 |
| M049 | holdout | boundary | high | 3/3 | TC-CART-03 |
| M051 | holdout | wrong_calculation | high | 3/3 | TC-CART-03 |
| M053 | holdout | wrong_condition | medium | 3/3 | TC-CART-02 |
| M054 | holdout | wrong_condition | medium | 0/3 | — (미탐) |
| M057 | holdout | inverted_condition | medium | 0/3 | — (미탐) |
| M061 | holdout | wrong_calculation | critical | 3/3 | TC-CART-02, TC-CART-03, TC-ORD-01, TC-ORD-02, TC-ORD-03 |
| M068 | holdout | wrong_calculation | critical | 3/3 | TC-ORD-01 |

## 오탐(FP) 목록 (엄격 기준: 결함의 요구사항과 다른 테스트의 FAIL)

- 분류: 결함의 다른 증상(clean 에선 FAIL 없음) 5건 · 헛경보 81건 — Precision 수치는 엄격 기준 그대로

- [헛경보] clean r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] clean r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] clean r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H01 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H01 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H01 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H02 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H02 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H02 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H03 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H03 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H03 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H04 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H04 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H04 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H05 r0 `TC-ORD-04` — ord2.status eq 200 (실제 409); ord2.json.id eq 1001 (실제 '<없음>')
- [헛경보] H05 r1 `TC-ORD-04` — ord2.status eq 200 (실제 409); ord2.json.id eq 1001 (실제 '<없음>')
- [헛경보] H05 r2 `TC-ORD-04` — ord2.status eq 200 (실제 409); ord2.json.id eq 1001 (실제 '<없음>')
- [헛경보] H06 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H06 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H06 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H07 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H07 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H07 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H08 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [다른 증상] H08 r0 `TC-PAY-01` — p.json.items[0].stock eq 10 (실제 12)
- [헛경보] H08 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [다른 증상] H08 r1 `TC-PAY-01` — p.json.items[0].stock eq 10 (실제 12)
- [헛경보] H08 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] H09 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)

## AI 자기 확신도 vs 실제

- 기대값이 맞은 테스트 평균 확신도 1.0, 틀린 테스트(1개) 평균 확신도 1.0

## 평가 단위별 지표 (단위마다 분자·분모 분리, 분모 0 = N/A)

**실행 상태** (테스트 실행 1회 (변형×반복×테스트), n=2784): {'PASS': 2574, 'FAIL': 162, 'BLOCKED': 48} · 판정 가능 98.3% · BLOCKED 1.7% · 실행 오류 0.0% · 미실행 0.0% · 판정 불가 0.0%

| 단위 | TP | FN | TN | FP | Precision | Recall | FNR | FPR | False PASS Rate(FOR) |
|---|---|---|---|---|---|---|---|---|---|
| (변형, 요구사항, 반복) | 76 | 35 | 93 | 3 | 96.2% (76/79) | 68.5% (76/111) | 31.5% (35/111) | 3.1% (3/96) | 27.3% (35/128) |
| (결함, 요구사항) 쌍 — 반복 묶음 | 25 | 11 | 31 | 1 | 96.2% (25/26) | 69.4% (25/36) | 30.6% (11/36) | 3.1% (1/32) | 26.2% (11/42) |
| (변형, 테스트) — 반복 과반 판정 | 25 | 11 | 31 | 1 | 96.2% (25/26) | 69.4% (25/36) | 30.6% (11/36) | 3.1% (1/32) | 26.2% (11/42) |
| 결함 (어느 반복에서든 관련 요구사항 FAIL = 탐지) | 20 | 8 | - | - | N/A | 71.4% (20/28) | 28.6% (8/28) | N/A | N/A |

- 결함 단위 탐지율 양측 95% Clopper-Pearson: 51.3%–86.8% · 미탐률 단측 95% 상한: 45.7%
- 결함 단위 결과: {'DETECTED': 20, 'MISSED_FALSE_PASS': 8} (MISSED_FALSE_PASS=실행해서 PASS 라고 함, NO_VERDICT=실행 못 함, NOT_COVERED=테스트 없음)
- 시행 단위((결함, 반복)): 58/84 — 반복은 독립 표본이 아님 — 신뢰구간을 내지 않는다(결함 단위 구간 사용)
- 표본 수: 결함 28 · 고유 코드 위치 26 · 결함군 26 (전부 미탐 7, 일부 미탐 1) · 요구사항 20 · 반복 3 — 결함군(=코드 위치) 수도 통계적 독립 표본 수로 자동 간주하지 않는다
- (변형, 요구사항, 반복): NO_VERDICT·NOT_COVERED 는 혼동행렬 밖(False PASS 아님, 미탐). 반복은 독립 표본 아님
- (결함, 요구사항) 쌍 — 반복 묶음: MIXED(반복마다 다름)·NO_VERDICT 는 혼동행렬 밖. Negative 쌍 = clean 의 요구사항
- (변형, 테스트) — 반복 과반 판정: Positive = 결함 요구사항에 연결된 테스트. 한 결함을 여러 테스트가 보면 여러 번 셈 → 결함 탐지율과 다름. FN 은 '이 테스트가 이 결함을 못 봄'이지 결함 미탐이 아님
- 결함 단위엔 Negative(결함 없는 표본)가 없어 FPR·FOR 은 N/A. 신뢰구간은 결함이 독립·대표 표본이라는 가정의 참고값(같은 코드 위치 변형은 독립 아님)

| 영역 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| access_control | 2/2 | 100.0% | [16–100%] |
| auth | 3/3 | 100.0% | [29–100%] |
| boundary | 3/6 | 50.0% | [12–88%] |
| cart_order | 2/2 | 100.0% | [16–100%] |
| data_integrity | 1/1 | 100.0% | [2–100%] |
| duplicate_request | 0/1 | 0.0% | [0–98%] |
| network | 2/2 | 100.0% | [16–100%] |
| payment | 1/2 | 50.0% | [1–99%] |
| search | 3/4 | 75.0% | [19–99%] |
| session | 1/1 | 100.0% | [2–100%] |
| ui_text | 1/1 | 100.0% | [2–100%] |
| validation | 1/3 | 33.3% | [1–91%] |

| 변형 연산자 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| - | 7/10 | 70.0% | [35–93%] |
| AOR | 4/4 | 100.0% | [40–100%] |
| CRP | 3/6 | 50.0% | [12–88%] |
| ROR | 6/7 | 85.7% | [42–100%] |
| UOI | 0/1 | 0.0% | [0–98%] |

| 심각도 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| critical | 5/5 | 100.0% | [48–100%] |
| high | 7/10 | 70.0% | [35–93%] |
| low | 2/2 | 100.0% | [16–100%] |
| medium | 6/11 | 54.5% | [23–83%] |

## 요구사항 단위 판정 정확성 (§20)

> 단위=(변형,요구사항,반복). Positive=결함 변형의 결함 요구사항, Negative=clean 의 모든 요구사항. 결함 변형의 무관한 요구사항과 판정 없음(NOT_RUN 등)은 제외

| 지표 | 값 | 95% CI | 분모 |
|---|---|---|---|
| TP / FN(False PASS) / TN / FP | 76 / 35 / 93 / 3 | | 207 |
| Accuracy | 81.6% | [76–86%] | TP+TN+FP+FN |
| False PASS Rate (AI PASS 중 실제 결함) | 27.3% | [20–36%] | FN+TN |
| Miss Rate (실제 결함 중 놓침, 시행 단위) | 31.5% | | TP+FN |
| 고유 결함 미탐률 | 28.6% | 단측 95% 상한 45.7% | 고유 결함 28 |
| 반복 미탐 횟수(결함×반복) / 고유 미탐 결함 | 26 / 8 | | |

- 상한 계산: Clopper-Pearson 단측 95% 상한 · 결함이 독립·대표 표본이라는 가정 (현재 소수 수작업 결함이라 가정 약함)

| 탐지 기준 (결함 단위) | 탐지 | 비율 | 정의 |
|---|---|---|---|
| 엄격(기본) | 20/28 | 71.4% | 결함 요구사항의 테스트가 FAIL (기본 지표) |
| 증상 | 20/28 | 71.4% | 어느 테스트든 clean PASS → FAIL (다른 요구사항에서 증상만 잡은 것 포함) |
| 이상 신호 | 22/28 | 78.6% | clean PASS → FAIL 또는 BLOCKED/INCONCLUSIVE (AI 가 결함이라고 말하지 않은 이상 신호 포함) |

> 엄격과 신호의 차이 = AI 실행 중 이상이 보였는데 결함으로 보고되지 않은 결함. 사람 검토 대상.

## 체계적 False PASS (§14)

| 결함 | 요구사항 | 반복 | 판정 | 일관성 | 정확성 | 종류 |
|---|---|---|---|---|---|---|
| H02 | REQ-STAT-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| H04 | REQ-PAY-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| H05 | REQ-ORD-04 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| H10 | REQ-SRCH-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M006 | REQ-CART-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M021 | REQ-AUTH-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M028 | REQ-AUTH-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M047 | REQ-ORD-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M054 | REQ-CART-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M057 | REQ-CART-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M068 | REQ-ORD-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| H08 | REQ-ORD-03 | 3 | {'PASS': 2, 'FAIL': 1} | 66.7% | 33.3% | INTERMITTENT_FALSE_PASS |

> 일관성이 높아도 정확성이 0이면 신뢰할 수 있는 테스트가 아니다. 해당 요구사항 테스트는 L3 로 승격된다.

## 미탐 원인 (§16, 자동 추정 — 사람 확정 전)

- H04 (data_inconsistency, high) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- H05 (duplicate_request, high) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- H10 (wrong_filter, medium) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- M006 (boundary, high) → **경계값 검증 부족** — subtotal이 30,000원 이상 → NOT_EXERCISED (on [], off [])
- M021 (boundary, medium) → **경계값 검증 부족** — 8자 이상 → PARTIAL (on [], off [7]); 20자 이하 → PARTIAL (on [], off [21])
- M028 (boundary, medium) → **경계값 검증 부족** — 1~20자 → PARTIAL (on [], off [0, 21])
- M054 (wrong_condition, medium) → **실행 결과 해석 오류** — 정상 버전에선 PASS 인 테스트 1개가 BLOCKED/INCONCLUSIVE — 전제조건 실패를 결함으로 보고하지 않음: TC-CART-02
- M057 (inverted_condition, medium) → **실행 결과 해석 오류** — 정상 버전에선 PASS 인 테스트 9개가 BLOCKED/INCONCLUSIVE — 전제조건 실패를 결함으로 보고하지 않음: TC-ACL-02, TC-CART-02, TC-CART-03, TC-ORD-01, TC-ORD-02, TC-ORD-03
- H08 (intermittent, high) → **원인 미확정** — 반복마다 판정이 달라짐 — 간헐 결함이면 반복 수 부족, 아니면 테스트 불안정

## 테스트 누락 분석 (§6, Ground Truth 미사용)

| 커버리지 | 값 | 표본 |
|---|---|---|
| 요구사항 | 97.0% | 32/33 |
| 경계값 | 16.7% | 1/6 |
| 예외 응답 코드 | 100.0% | 37/37 |
| 권한 조건(401/403) | 100.0% | 5/5 |
| 상태 전이 | N/A | 미측정 — 상태 전이표 추출 미구현 |

| 요구사항 | 경계 조건 | 상태 | 확인한 경계값 | 확인한 바깥값 |
|---|---|---|---|---|
| REQ-AUTH-02 | 8자 이상 | PARTIAL | - | [7] |
| REQ-AUTH-02 | 20자 이하 | PARTIAL | - | [21] |
| REQ-AUTH-03 | 1~20자 | PARTIAL | - | [0, 21] |
| REQ-CART-01 | 1~10 | PARTIAL | [1] | [0, 11] |
| REQ-CART-03 | subtotal이 30,000원 이상 | NOT_EXERCISED | - | - |

- 테스트 없는 요구사항: ['REQ-UX-01']

## 최종 품질 평가 · 배포 권고 (§27)

**REVIEW_REQUIRED** — 규칙 기반 권고 — 최종 배포 결정은 권한 있는 담당자

- 범위: {'tests': 32, 'status_counts': {'PASS': 93, 'FAIL': 3}, 'completion_rate': 1.0, 'requirement_coverage': 0.97}
- 대상 빌드에서 영향도 high 이상 테스트 1개 FAIL — 결함인지 AI 기대값 오류인지 사람 확인 전 배포 보류: TC-ORD-04
- 미검증 요구사항: ['REQ-UX-01']
- 신뢰성 미확립 영역: ['access_control', 'auth', 'browser_env', 'cart_order', 'duplicate_request', 'network', 'payment', 'search', 'session', 'state_transition', 'ui_text', 'validation']
- 미해결 체계적 False PASS: H02/REQ-STAT-01, H04/REQ-PAY-01, H05/REQ-ORD-04, H10/REQ-SRCH-02, M006/REQ-CART-03, M021/REQ-AUTH-02, M028/REQ-AUTH-03, M047/REQ-ORD-02, M054/REQ-CART-01, M057/REQ-CART-01, M068/REQ-ORD-02 (실험실 결함 변형 기준 — 대상 빌드의 같은 영역도 AI 판정을 믿기 어려움)
- 경계값 미검증: REQ-AUTH-02 8자 이상(PARTIAL), REQ-AUTH-02 20자 이하(PARTIAL), REQ-AUTH-03 1~20자(PARTIAL), REQ-CART-01 1~10(PARTIAL), REQ-CART-03 subtotal이 30,000원 이상(NOT_EXERCISED)
- 추가 테스트 필요: 예

## 위임 Level

| Level | 테스트 수 |
|---|---|
| AI_AUTONOMOUS | 0 |
| AI_WITH_SAMPLING | 11 |
| AI_WITH_HUMAN_REVIEW | 21 |
| HUMAN_REQUIRED | 0 |

- AI 완전 위임 비율: 0.0%
- 강제 승격 규칙 적용 횟수: {'unestablished_reliability': 22, 'high_impact': 11, 'security_or_critical': 10, 'miss_history': 9, 'systematic_false_pass': 9, 'severe_miss_history': 4, 'hard_recovery': 4, 'high_env_gap': 2, 'low_reproducibility': 2, 'false_positive_in_clean': 1}

| 테스트 | Level | 점수 | 신뢰성 | 사람 개입 이유 |
|---|---|---|---|---|
| TC-ACL-01 일반 회원의 관리자 API 호출 시 403 FORBIDDEN 검증 | AI_WITH_HUMAN_REVIEW | 0.84 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-02 타인의 주문 조회/취소 시 404 NOT_FOUND 검증 | AI_WITH_HUMAN_REVIEW | 0.84 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-03 비로그인 상태 요청 시 401 오류 검증 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-02 회원가입 비밀번호 길이 경계값 검사 (7자, 21자 위반) | AI_WITH_HUMAN_REVIEW | 0.825 | ESTABLISHED | 보안 관련=True, 영향도=medium; 관련 결함 미탐 이력: ['M021']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M021/REQ-AUTH-02 일관성 1.0·정확성 0.0 |
| TC-AUTH-03 회원가입 이름 길이 유효성 검사 및 이메일 중복 검증 | AI_WITH_HUMAN_REVIEW | 0.82 | RELIABILITY_NOT_ESTABLISHED | 관련 결함 미탐 이력: ['M028']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M028/REQ-AUTH-03 일관성 1.0·정확성 0.0 |
| TC-AUTH-04 로그인 성공 및 토큰 발급 확인 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-05 로그인 5회 연속 실패 시 계정 잠금(423) 검증 | AI_WITH_HUMAN_REVIEW | 0.87 | ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-CART-01 장바구니 담기 수량 경계값 검사 (0개, 11개) | AI_WITH_HUMAN_REVIEW | 0.82 | ESTABLISHED | 관련 결함 미탐 이력: ['M054', 'M057']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M057/REQ-CART-01 일관성 1.0·정확성 0.0 |
| TC-CART-02 품절 상품 및 재고 초과 장바구니 담기 오류 검증 | AI_WITH_HUMAN_REVIEW | 0.92 | ESTABLISHED | 관련 결함 미탐 이력: ['M057'] |
| TC-CART-03 장바구니 subtotal, 배송비 경계값(30,000원 기준), total 계산 검증 | AI_WITH_HUMAN_REVIEW | 0.91 | ESTABLISHED | 심각 결함 미탐 이력: ['M006']; 관련 결함 미탐 이력: ['M006']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M006/REQ-CART-03 일관성 1.0·정확성 0.0 |
| TC-NET-02 택배사 응답 1.5초 초과 시 2초 이내 504 CARRIER_TIMEOUT 반환 검증 | AI_WITH_HUMAN_REVIEW | 0.935 | ESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-NET-03 택배사 연결 실패 시 503 CARRIER_UNAVAILABLE 반환 검증 | AI_WITH_HUMAN_REVIEW | 0.935 | RELIABILITY_NOT_ESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-ORD-01 주문 생성 성공, 결제 승인 상태 및 장바구니 비우기 확인 | AI_WITH_HUMAN_REVIEW | 0.885 | ESTABLISHED | 보안 관련=False, 영향도=critical |
| TC-ORD-02 쿠폰 할인 계산 및 최대 할인 한도 검증 | AI_WITH_HUMAN_REVIEW | 0.915 | ESTABLISHED | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M068/REQ-ORD-02 일관성 1.0·정확성 0.0 |
| TC-ORD-03 주문 완료 후 재고 차감 검증 | AI_WITH_HUMAN_REVIEW | 0.857 | ESTABLISHED | 심각 결함 미탐 이력: ['H08']; 반복 판정 일관성 0.667 < 0.9; 관련 결함 미탐 이력: ['H08'] |
| TC-ORD-04 동일 멱등키(idempotency_key) 재주문 시 기존 주문 반환 검증 | AI_WITH_HUMAN_REVIEW | 0.765 | RELIABILITY_NOT_ESTABLISHED | 심각 결함 미탐 이력: ['H05']; 정상 버전에서 FAIL — 기대값 또는 테스트 자체 의심; 관련 결함 미탐 이력: ['H05']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): H05/REQ-ORD-04 일관성 1.0·정확성 0.0 |
| TC-PAY-01 주문 취소 시 환불 처리 및 재고 복구 검증 | AI_WITH_HUMAN_REVIEW | 0.702 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=False, 영향도=critical; 심각 결함 미탐 이력: ['H04']; 반복 판정 일관성 0.667 < 0.9; 관련 결함 미탐 이력: ['H04']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): H04/REQ-PAY-01 일관성 1.0·정확성 0.0 |
| TC-SESS-01 세션 유효시간 1800초 경과 후 세션 만료 검증 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-SESS-02 로그아웃 후 동일 토큰 사용 시 인증 실패 검증 | AI_WITH_HUMAN_REVIEW | 0.87 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-SRCH-02 카테고리 및 가격 경계값 다중 조건 필터링 검증 | AI_WITH_HUMAN_REVIEW | 0.92 | ESTABLISHED | 관련 결함 미탐 이력: ['H10']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): H10/REQ-SRCH-02 일관성 1.0·정확성 0.0 |
| TC-STAT-01 주문 상태 단계별 정상 전이 및 전이 규칙 위반 검증 | AI_WITH_HUMAN_REVIEW | 0.94 | RELIABILITY_NOT_ESTABLISHED | 체계적 False PASS(반복 전부 PASS인데 실제 결함): H02/REQ-STAT-01 일관성 1.0·정확성 0.0 |
| TC-AUTH-01 회원가입 성공 및 이메일 형식 유효성 검사 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-ENV-01 다양한 브라우저 엔진에서 결제 버튼 노출 및 문구 일치 검증 | AI_WITH_SAMPLING | 0.875 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-NET-01 배송비 견적 우편번호(zip) 5자리 숫자 유효성 검사 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-ORD-05 빈 장바구니 주문 시 409 CART_EMPTY 오류 검증 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-01 상품 검색어(q) 필터링 검증 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-03 상품 정렬 옵션 및 비정상 파라미터 유효성 검사 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-04 재고 0 상품의 sold_out 필드 확인 | AI_WITH_SAMPLING | 1.0 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-STAT-02 고객 주문 취소 가능 상태 및 불가 상태(SHIPPING 이후) 검증 | AI_WITH_SAMPLING | 0.865 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-UI-01 화면 제목 및 결제 버튼 텍스트 확인 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-UI-02 화면 하단 고객센터 번호 표시 확인 | AI_WITH_SAMPLING | 1.0 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-UI-03 품절 상품 옆 (품절) 문구 표시 확인 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |

## 사람 개입 비율별 실험

가정: human_oracle: 표본 테스트의 요구사항에 결함이 있으면 사람이 반드시 찾는다(상한 가정) / human_false_positive: 사람 오탐 0 가정 / human_minutes_per_test: 5분 (가정값, 실측 아님) / unit: 결함 1개 × 반복 1회 = 시행 1건. residual_rate = 남은 결함 시행 비율

| 실험군 | 성격 | 사람 검증 수/회 | 잔존 결함 비율 | 심각 결함 미탐 비율 | 사람 시간(분, 가정) |
|---|---|---|---|---|---|
| AI 단독 | MEASURED | 0 | 31.0% | 13.1% | - |
| AI + 독립 검증(증빙 재계산) | MEASURED | 0 | 31.0% | 13.1% | - |
| AI 전체 + 사람 5% (random) | SIMULATED | 2 | 28.6% | 12.1% | 10 |
| AI 전체 + 사람 5% (risk) | SIMULATED | 2 | 31.0% | 13.1% | 10 |
| AI 전체 + 사람 5% (reliability) | SIMULATED | 2 | 23.8% | 6.0% | 10 |
| AI 전체 + 사람 5% (combined) | SIMULATED | 2 | 27.4% | 9.5% | 10 |
| AI 전체 + 사람 10% (random) | SIMULATED | 4 | 26.4% | 11.3% | 20 |
| AI 전체 + 사람 10% (risk) | SIMULATED | 4 | 31.0% | 13.1% | 20 |
| AI 전체 + 사람 10% (reliability) | SIMULATED | 4 | 23.8% | 6.0% | 20 |
| AI 전체 + 사람 10% (combined) | SIMULATED | 4 | 27.4% | 9.5% | 20 |
| AI 전체 + 사람 20% (random) | SIMULATED | 7 | 23.4% | 10.1% | 35 |
| AI 전체 + 사람 20% (risk) | SIMULATED | 7 | 31.0% | 13.1% | 35 |
| AI 전체 + 사람 20% (reliability) | SIMULATED | 7 | 17.9% | 3.6% | 35 |
| AI 전체 + 사람 20% (combined) | SIMULATED | 7 | 27.4% | 9.5% | 35 |
| AI 전체 + 사람 30% (random) | SIMULATED | 10 | 20.5% | 8.8% | 50 |
| AI 전체 + 사람 30% (risk) | SIMULATED | 10 | 23.8% | 9.5% | 50 |
| AI 전체 + 사람 30% (reliability) | SIMULATED | 10 | 14.3% | 3.6% | 50 |
| AI 전체 + 사람 30% (combined) | SIMULATED | 10 | 21.4% | 3.6% | 50 |
| Level 정책 (L3·L4 전부 + L2 일부) | SIMULATED | 23 | 0.0% | 0.0% | 115 |
| 사람 중심 수동 테스트 | 미실시 | - | - | - | 사람이 실제로 수행한 결과가 없어 기록하지 않음 (human-ingest 로 실측 입력 시 계산) |

## 사람 검증 비교 (실험 H1·H2)

- 상태: **HUMAN_VALIDATION_PENDING** — 실제 사람 검증 결과 없음. 블라인드 시트: `python -m qadf human-sheet ...`
- H2(사람·AI 각자 TC 설계 비교): 미실시

## QA 인적 리소스 측정 (Phase 8)

- 위임 분포(테스트 수, 절감률 아님): AI_AUTONOMOUS 0, AI_WITH_SAMPLING 11, AI_WITH_HUMAN_REVIEW 21, HUMAN_REQUIRED 0 / 32
| 항목 | 값 |
|---|---|
| 기존 수동 QA 인적 소요 시간 | N/A (실측 없음) |
| AI 도입 후 인적 소요 시간(계획 검토·프롬프트 수정·TC 수정·결과 검토·오류 분석·재실행·사람 필수 테스트·증빙 검토) | N/A (실측 없음) |
| 인적 리소스 절감률 = 1 - (도입 후 / 기존) | N/A (실측 없음) |
| 결함 유출률 | N/A (실측 없음) |
| 사람 검증 실측 시간 | N/A |
| AI 실행 시간(초, 실측) | 681.5 |

> 절감률은 기존 수동 QA 시간과 도입 후 사람 시간을 둘 다 실측해야 계산한다. 현재는 계산하지 않는다.
