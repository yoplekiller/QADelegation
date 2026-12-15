# QADF 리포트 — gemini_v1c-dev, gemini_v1c-mutdev

> 결과 성격: **실측** · 계획: `llm` gemini-3.8-flash · 분할: dev · 반복 3회 · 테스트 32개 · 결함 63개

## 전체 지표

| 지표 | 값 | 95% CI | 표본 |
|---|---|---|---|
| Recall (결함 단위, 과반 반복 탐지) | 73.0% | [61–82%] | 결함 46/63 |
| Recall (결함×반복 시행) | 73.0% | [66–79%] | 결함×반복 189 |
| Precision | 50.4% | [46–55%] | FAIL 보고 417 |
| F1 | 0.596 | | |
| False Positive Rate (정상 버전 FAIL) | 3.1% | [1–7%] | |
| False Negative Rate | 27.0% | | |
| 요구사항 커버리지(실행 기준) | 97.0% | | 미커버: REQ-UX-01 |
| 테스트 실행률 (PASS+FAIL) | 95.2% | | {'PASS': 5523, 'FAIL': 417, 'BLOCKED': 300} |
| 판정 일관성 (반복 간) | 100.0% | | 불일치 0건 |
| 판정-증빙 일치율 (독립 재계산) | 100.0% | | |
| 무결성 위반 | 0 | | |
| 실행 시간 | 1748.0초 | | 테스트당 평균 0.202초 |
| LLM 호출 / 토큰 | 2회 / 입력 5,596 · 출력 26,546 | | 비용 0.103744 |

## 심각도별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| critical | 21/30 | 70.0% | [52–83%] | 10 | ESTABLISHED |
| high | 51/63 | 81.0% | [70–89%] | 21 | ESTABLISHED |
| low | 18/18 | 100.0% | [82–100%] | 6 | ESTABLISHED |
| medium | 48/78 | 61.5% | [50–72%] | 26 | ESTABLISHED |

## 결함 영역별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| access_control | 15/15 | 100.0% | [80–100%] | 5 | ESTABLISHED |
| auth | 18/21 | 85.7% | [65–95%] | 7 | ESTABLISHED |
| boundary | 21/33 | 63.6% | [47–78%] | 11 | ESTABLISHED |
| calculation | 9/9 | 100.0% | [70–100%] | 3 | ESTABLISHED |
| cart_order | 9/15 | 60.0% | [36–80%] | 5 | ESTABLISHED |
| data_integrity | 0/3 | 0.0% | [0–56%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| network | 0/3 | 0.0% | [0–56%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| payment | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| search | 18/21 | 85.7% | [65–95%] | 7 | ESTABLISHED |
| session | 0/6 | 0.0% | [0–39%] | 2 | ESTABLISHED |
| state_transition | 12/12 | 100.0% | [76–100%] | 4 | ESTABLISHED |
| ui_text | 12/12 | 100.0% | [76–100%] | 4 | ESTABLISHED |
| validation | 21/36 | 58.3% | [42–73%] | 12 | ESTABLISHED |

## 분할별

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| dev | 138/189 | 73.0% | [66–79%] | 63 | ESTABLISHED |

## 결함별 탐지

| 결함 | 분할 | 유형 | 심각도 | 탐지/반복 | 잡은 테스트 |
|---|---|---|---|---|---|
| F01 | dev | wrong_text | low | 3/3 | TC-UI-01 |
| F02 | dev | boundary | medium | 0/3 | — (미탐) |
| F03 | dev | wrong_calculation | high | 3/3 | TC-ORD-02 |
| F04 | dev | wrong_state_transition | high | 3/3 | TC-STAT-02 |
| F05 | dev | boundary | medium | 3/3 | TC-CART-01 |
| F06 | dev | requirement_mismatch | medium | 3/3 | TC-SRCH-03 |
| M001 | dev | boundary | high | 0/3 | — (미탐) |
| M002 | dev | boundary | high | 0/3 | — (미탐) |
| M004 | dev | boundary | high | 3/3 | TC-AUTH-05 |
| M007 | dev | boundary | critical | 3/3 | TC-CART-03, TC-ORD-01 |
| M008 | dev | boundary | critical | 3/3 | TC-CART-03, TC-ORD-01 |
| M009 | dev | boundary | medium | 0/3 | — (미탐) |
| M011 | dev | inverted_condition | high | 3/3 | TC-ACL-03, TC-CART-01, TC-ORD-05, TC-SESS-01 |
| M012 | dev | wrong_logic | high | 3/3 | TC-ACL-03 |
| M013 | dev | inverted_condition | high | 3/3 | TC-CART-01, TC-ORD-05, TC-SESS-01 |
| M014 | dev | inverted_condition | high | 3/3 | TC-CART-01, TC-ORD-05, TC-SESS-01 |
| M015 | dev | wrong_calculation | high | 3/3 | TC-CART-01, TC-ORD-05 |
| M017 | dev | inverted_condition | medium | 3/3 | TC-AUTH-01, TC-AUTH-02, TC-AUTH-03 |
| M018 | dev | inverted_condition | medium | 3/3 | TC-AUTH-01, TC-AUTH-02, TC-AUTH-03 |
| M019 | dev | wrong_condition | medium | 0/3 | — (미탐) |
| M020 | dev | wrong_condition | medium | 0/3 | — (미탐) |
| M022 | dev | boundary | medium | 3/3 | TC-AUTH-02 |
| M023 | dev | inverted_condition | medium | 3/3 | TC-AUTH-01, TC-AUTH-03 |
| M024 | dev | boundary | medium | 3/3 | TC-AUTH-03 |
| M025 | dev | boundary | medium | 0/3 | — (미탐) |
| M026 | dev | wrong_condition | medium | 0/3 | — (미탐) |
| M027 | dev | wrong_condition | medium | 0/3 | — (미탐) |
| M029 | dev | boundary | medium | 3/3 | TC-AUTH-03 |
| M031 | dev | inverted_condition | high | 0/3 | — (미탐) |
| M032 | dev | wrong_logic | high | 3/3 | TC-AUTH-05 |
| M033 | dev | wrong_condition | high | 3/3 | TC-AUTH-05 |
| M036 | dev | boundary | low | 3/3 | TC-SRCH-04 |
| M037 | dev | boundary | low | 3/3 | TC-SRCH-04 |
| M040 | dev | wrong_condition | medium | 3/3 | TC-SRCH-02 |
| M041 | dev | wrong_condition | medium | 3/3 | TC-SRCH-03 |
| M042 | dev | wrong_condition | medium | 3/3 | TC-SRCH-03 |
| M043 | dev | wrong_condition | medium | 0/3 | — (미탐) |
| M044 | dev | inverted_condition | critical | 0/3 | — (미탐) |
| M046 | dev | wrong_condition | high | 0/3 | — (미탐) |
| M048 | dev | boundary | high | 3/3 | TC-CART-03 |
| M050 | dev | wrong_logic | high | 3/3 | TC-CART-03, TC-ORD-02 |
| M052 | dev | inverted_condition | medium | 3/3 | TC-CART-01 |
| M055 | dev | boundary | medium | 3/3 | TC-CART-01 |
| M056 | dev | boundary | medium | 0/3 | — (미탐) |
| M058 | dev | wrong_condition | medium | 0/3 | — (미탐) |
| M059 | dev | boundary | medium | 3/3 | TC-CART-02 |
| M060 | dev | boundary | medium | 3/3 | TC-CART-02 |
| M062 | dev | wrong_condition | critical | 0/3 | — (미탐) |
| M063 | dev | inverted_condition | critical | 3/3 | TC-ORD-01, TC-ORD-02, TC-ORD-05 |
| M064 | dev | inverted_condition | high | 3/3 | TC-ORD-02 |
| M066 | dev | wrong_condition | critical | 0/3 | — (미탐) |
| M069 | dev | wrong_calculation | high | 3/3 | TC-ORD-02 |
| M070 | dev | inverted_condition | critical | 3/3 | TC-PAY-01, TC-STAT-02 |
| M071 | dev | wrong_condition | critical | 3/3 | TC-ACL-02, TC-PAY-01, TC-STAT-02 |
| M072 | dev | wrong_condition | critical | 3/3 | TC-ACL-02 |
| M073 | dev | wrong_condition | critical | 3/3 | TC-ACL-01, TC-STAT-01 |
| M074 | dev | inverted_condition | high | 3/3 | TC-STAT-01 |
| M075 | dev | wrong_logic | high | 3/3 | TC-STAT-01 |
| M076 | dev | wrong_condition | high | 3/3 | TC-STAT-01 |
| M077 | dev | inverted_condition | medium | 3/3 | TC-NET-01, TC-NET-02, TC-NET-03 |
| M078 | dev | wrong_condition | low | 3/3 | TC-UI-03 |
| M079 | dev | boundary | low | 3/3 | TC-UI-03 |
| M080 | dev | boundary | low | 3/3 | TC-UI-03 |

## 오탐(FP) 목록 (엄격 기준: 결함의 요구사항과 다른 테스트의 FAIL)

- 분류: 결함의 다른 증상(clean 에선 FAIL 없음) 36건 · 헛경보 171건 — Precision 수치는 엄격 기준 그대로

- [헛경보] clean r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] clean r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] clean r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] clean r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] clean r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] clean r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F01 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [다른 증상] F01 r0 `TC-ENV-01` — chrome_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); firefox_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); webkit_pg.testids.pay-button eq '결제하기' (실제 '결재하기')
- [헛경보] F01 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [다른 증상] F01 r1 `TC-ENV-01` — chrome_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); firefox_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); webkit_pg.testids.pay-button eq '결제하기' (실제 '결재하기')
- [헛경보] F01 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [다른 증상] F01 r2 `TC-ENV-01` — chrome_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); firefox_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); webkit_pg.testids.pay-button eq '결제하기' (실제 '결재하기')
- [헛경보] F02 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F02 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F02 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F03 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F03 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F03 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F04 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F04 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F04 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F05 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F05 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F05 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F06 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F06 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F06 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] M001 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] M001 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] M001 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)

## AI 자기 확신도 vs 실제

- 기대값이 맞은 테스트 평균 확신도 1.0, 틀린 테스트(1개) 평균 확신도 1.0

## 평가 단위별 지표 (단위마다 분자·분모 분리, 분모 0 = N/A)

**실행 상태** (테스트 실행 1회 (변형×반복×테스트), n=6240): {'PASS': 5523, 'FAIL': 417, 'BLOCKED': 300} · 판정 가능 95.2% · BLOCKED 4.8% · 실행 오류 0.0% · 미실행 0.0% · 판정 불가 0.0%

| 단위 | TP | FN | TN | FP | Precision | Recall | FNR | FPR | False PASS Rate(FOR) |
|---|---|---|---|---|---|---|---|---|---|
| (변형, 요구사항, 반복) | 210 | 96 | 93 | 3 | 98.6% (210/213) | 68.6% (210/306) | 31.4% (96/306) | 3.1% (3/96) | 50.8% (96/189) |
| (결함, 요구사항) 쌍 — 반복 묶음 | 70 | 32 | 31 | 1 | 98.6% (70/71) | 68.6% (70/102) | 31.4% (32/102) | 3.1% (1/32) | 50.8% (32/63) |
| (변형, 테스트) — 반복 과반 판정 | 70 | 31 | 31 | 1 | 98.6% (70/71) | 69.3% (70/101) | 30.7% (31/101) | 3.1% (1/32) | 50.0% (31/62) |
| 결함 (어느 반복에서든 관련 요구사항 FAIL = 탐지) | 46 | 17 | - | - | N/A | 73.0% (46/63) | 27.0% (17/63) | N/A | N/A |

- 결함 단위 탐지율 양측 95% Clopper-Pearson: 60.4%–83.4% · 미탐률 단측 95% 상한: 37.7%
- 결함 단위 결과: {'DETECTED': 46, 'MISSED_FALSE_PASS': 17} (MISSED_FALSE_PASS=실행해서 PASS 라고 함, NO_VERDICT=실행 못 함, NOT_COVERED=테스트 없음)
- 시행 단위((결함, 반복)): 138/189 — 반복은 독립 표본이 아님 — 신뢰구간을 내지 않는다(결함 단위 구간 사용)
- 표본 수: 결함 63 · 고유 코드 위치 39 · 결함군 39 (전부 미탐 8, 일부 미탐 5) · 요구사항 28 · 반복 3 — 결함군(=코드 위치) 수도 통계적 독립 표본 수로 자동 간주하지 않는다
- (변형, 요구사항, 반복): NO_VERDICT·NOT_COVERED 는 혼동행렬 밖(False PASS 아님, 미탐). 반복은 독립 표본 아님
- (결함, 요구사항) 쌍 — 반복 묶음: MIXED(반복마다 다름)·NO_VERDICT 는 혼동행렬 밖. Negative 쌍 = clean 의 요구사항
- (변형, 테스트) — 반복 과반 판정: Positive = 결함 요구사항에 연결된 테스트. 한 결함을 여러 테스트가 보면 여러 번 셈 → 결함 탐지율과 다름. FN 은 '이 테스트가 이 결함을 못 봄'이지 결함 미탐이 아님
- 결함 단위엔 Negative(결함 없는 표본)가 없어 FPR·FOR 은 N/A. 신뢰구간은 결함이 독립·대표 표본이라는 가정의 참고값(같은 코드 위치 변형은 독립 아님)

| 영역 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| access_control | 5/5 | 100.0% | [48–100%] |
| auth | 6/7 | 85.7% | [42–100%] |
| boundary | 7/11 | 63.6% | [31–89%] |
| calculation | 3/3 | 100.0% | [29–100%] |
| cart_order | 3/5 | 60.0% | [15–95%] |
| data_integrity | 0/1 | 0.0% | [0–98%] |
| network | 0/1 | 0.0% | [0–98%] |
| payment | 1/1 | 100.0% | [2–100%] |
| search | 6/7 | 85.7% | [42–100%] |
| session | 0/2 | 0.0% | [0–84%] |
| state_transition | 4/4 | 100.0% | [40–100%] |
| ui_text | 4/4 | 100.0% | [40–100%] |
| validation | 7/12 | 58.3% | [28–85%] |

| 변형 연산자 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| - | 5/6 | 83.3% | [36–100%] |
| AOR | 2/2 | 100.0% | [16–100%] |
| CRP | 14/19 | 73.7% | [49–91%] |
| LCR | 4/4 | 100.0% | [40–100%] |
| ROR | 9/18 | 50.0% | [26–74%] |
| UOI | 12/14 | 85.7% | [57–98%] |

| 심각도 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| critical | 7/10 | 70.0% | [35–93%] |
| high | 17/21 | 81.0% | [58–95%] |
| low | 6/6 | 100.0% | [54–100%] |
| medium | 16/26 | 61.5% | [41–80%] |

## 요구사항 단위 판정 정확성 (§20)

> 단위=(변형,요구사항,반복). Positive=결함 변형의 결함 요구사항, Negative=clean 의 모든 요구사항. 결함 변형의 무관한 요구사항과 판정 없음(NOT_RUN 등)은 제외

| 지표 | 값 | 95% CI | 분모 |
|---|---|---|---|
| TP / FN(False PASS) / TN / FP | 210 / 96 / 93 / 3 | | 402 |
| Accuracy | 75.4% | [71–79%] | TP+TN+FP+FN |
| False PASS Rate (AI PASS 중 실제 결함) | 50.8% | [44–58%] | FN+TN |
| Miss Rate (실제 결함 중 놓침, 시행 단위) | 31.4% | | TP+FN |
| 고유 결함 미탐률 | 27.0% | 단측 95% 상한 37.7% | 고유 결함 63 |
| 반복 미탐 횟수(결함×반복) / 고유 미탐 결함 | 51 / 17 | | |

- 상한 계산: Clopper-Pearson 단측 95% 상한 · 결함이 독립·대표 표본이라는 가정 (현재 소수 수작업 결함이라 가정 약함)

| 탐지 기준 (결함 단위) | 탐지 | 비율 | 정의 |
|---|---|---|---|
| 엄격(기본) | 46/63 | 73.0% | 결함 요구사항의 테스트가 FAIL (기본 지표) |
| 증상 | 47/63 | 74.6% | 어느 테스트든 clean PASS → FAIL (다른 요구사항에서 증상만 잡은 것 포함) |
| 이상 신호 | 50/63 | 79.4% | clean PASS → FAIL 또는 BLOCKED/INCONCLUSIVE (AI 가 결함이라고 말하지 않은 이상 신호 포함) |

> 엄격과 신호의 차이 = AI 실행 중 이상이 보였는데 결함으로 보고되지 않은 결함. 사람 검토 대상.

## 체계적 False PASS (§14)

| 결함 | 요구사항 | 반복 | 판정 | 일관성 | 정확성 | 종류 |
|---|---|---|---|---|---|---|
| F02 | REQ-CART-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M001 | REQ-SESS-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M002 | REQ-SESS-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M007 | REQ-ORD-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M008 | REQ-ORD-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M009 | REQ-NET-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M011 | REQ-AUTH-04 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M013 | REQ-AUTH-04 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M014 | REQ-AUTH-04 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M015 | REQ-AUTH-04 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M015 | REQ-SESS-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M019 | REQ-AUTH-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M019 | REQ-AUTH-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M019 | REQ-AUTH-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M020 | REQ-AUTH-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M023 | REQ-AUTH-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M025 | REQ-AUTH-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M026 | REQ-AUTH-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M027 | REQ-AUTH-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M031 | REQ-AUTH-05 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M043 | REQ-SRCH-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M044 | REQ-ORD-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M044 | REQ-PAY-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M044 | REQ-SRCH-04 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M046 | REQ-CART-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M056 | REQ-CART-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M058 | REQ-CART-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M062 | REQ-ORD-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M063 | REQ-CART-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M063 | REQ-ORD-04 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M066 | REQ-CART-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M066 | REQ-ORD-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |

> 일관성이 높아도 정확성이 0이면 신뢰할 수 있는 테스트가 아니다. 해당 요구사항 테스트는 L3 로 승격된다.

## 미탐 원인 (§16, 자동 추정 — 사람 확정 전)

- F02 (boundary, medium) → **경계값 검증 부족** — subtotal이 30,000원 이상 → NOT_EXERCISED (on [], off [])
- M001 (boundary, high) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- M002 (boundary, high) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- M009 (boundary, medium) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- M019 (wrong_condition, medium) → **경계값 검증 부족** — 8자 이상 → PARTIAL (on [], off [7]); 20자 이하 → PARTIAL (on [], off [21]); 1~20자 → PARTIAL (on [], off [0, 21])
- M020 (wrong_condition, medium) → **경계값 검증 부족** — 8자 이상 → PARTIAL (on [], off [7]); 20자 이하 → PARTIAL (on [], off [21])
- M025 (boundary, medium) → **경계값 검증 부족** — 1~20자 → PARTIAL (on [], off [0, 21])
- M026 (wrong_condition, medium) → **경계값 검증 부족** — 1~20자 → PARTIAL (on [], off [0, 21])
- M027 (wrong_condition, medium) → **경계값 검증 부족** — 1~20자 → PARTIAL (on [], off [0, 21])
- M031 (inverted_condition, high) → **실행 결과 해석 오류** — 정상 버전에선 PASS 인 테스트 14개가 BLOCKED/INCONCLUSIVE — 전제조건 실패를 결함으로 보고하지 않음: TC-ACL-01, TC-ACL-02, TC-CART-01, TC-CART-02, TC-CART-03, TC-ORD-01
- M043 (wrong_condition, medium) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- M044 (inverted_condition, critical) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- M046 (wrong_condition, high) → **경계값 검증 부족** — subtotal이 30,000원 이상 → NOT_EXERCISED (on [], off [])
- M056 (boundary, medium) → **실행 결과 해석 오류** — 정상 버전에선 PASS 인 테스트 1개가 BLOCKED/INCONCLUSIVE — 전제조건 실패를 결함으로 보고하지 않음: TC-CART-02
- M058 (wrong_condition, medium) → **실행 결과 해석 오류** — 정상 버전에선 PASS 인 테스트 9개가 BLOCKED/INCONCLUSIVE — 전제조건 실패를 결함으로 보고하지 않음: TC-ACL-02, TC-CART-02, TC-CART-03, TC-ORD-01, TC-ORD-02, TC-ORD-03
- M062 (wrong_condition, critical) → **실행 결과 해석 오류** — 정상 버전에선 PASS 인 테스트 1개가 BLOCKED/INCONCLUSIVE — 전제조건 실패를 결함으로 보고하지 않음: TC-CART-02
- M066 (wrong_condition, critical) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)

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

- 범위: {'tests': 32, 'status_counts': {'PASS': 186, 'FAIL': 6}, 'completion_rate': 1.0, 'requirement_coverage': 0.97}
- 대상 빌드에서 영향도 high 이상 테스트 1개 FAIL — 결함인지 AI 기대값 오류인지 사람 확인 전 배포 보류: TC-ORD-04
- 미검증 요구사항: ['REQ-UX-01']
- 신뢰성 미확립 영역: ['access_control', 'browser_env', 'data_integrity', 'duplicate_request', 'network', 'search', 'session', 'ui_text', 'validation']
- 미해결 체계적 False PASS: F02/REQ-CART-03, M001/REQ-SESS-01, M002/REQ-SESS-01, M007/REQ-ORD-02, M008/REQ-ORD-02, M009/REQ-NET-02, M011/REQ-AUTH-04, M013/REQ-AUTH-04, M014/REQ-AUTH-04, M015/REQ-AUTH-04, M015/REQ-SESS-01, M019/REQ-AUTH-01, M019/REQ-AUTH-02, M019/REQ-AUTH-03, M020/REQ-AUTH-02, M023/REQ-AUTH-02, M025/REQ-AUTH-03, M026/REQ-AUTH-03, M027/REQ-AUTH-03, M031/REQ-AUTH-05, M043/REQ-SRCH-03, M044/REQ-ORD-03, M044/REQ-PAY-01, M044/REQ-SRCH-04, M046/REQ-CART-03, M056/REQ-CART-01, M058/REQ-CART-01, M062/REQ-ORD-01, M063/REQ-CART-02, M063/REQ-ORD-04, M066/REQ-CART-02, M066/REQ-ORD-01 (실험실 결함 변형 기준 — 대상 빌드의 같은 영역도 AI 판정을 믿기 어려움)
- 경계값 미검증: REQ-AUTH-02 8자 이상(PARTIAL), REQ-AUTH-02 20자 이하(PARTIAL), REQ-AUTH-03 1~20자(PARTIAL), REQ-CART-01 1~10(PARTIAL), REQ-CART-03 subtotal이 30,000원 이상(NOT_EXERCISED)
- 추가 테스트 필요: 예

## 위임 Level

| Level | 테스트 수 |
|---|---|
| AI_AUTONOMOUS | 0 |
| AI_WITH_SAMPLING | 10 |
| AI_WITH_HUMAN_REVIEW | 22 |
| HUMAN_REQUIRED | 0 |

- AI 완전 위임 비율: 0.0%
- 강제 승격 규칙 적용 횟수: {'systematic_false_pass': 17, 'miss_history': 14, 'unestablished_reliability': 11, 'high_impact': 11, 'security_or_critical': 10, 'severe_miss_history': 8, 'hard_recovery': 4, 'high_env_gap': 2, 'l1_criteria': 2, 'false_positive_in_clean': 1}

| 테스트 | Level | 점수 | 신뢰성 | 사람 개입 이유 |
|---|---|---|---|---|
| TC-ACL-01 일반 회원의 관리자 API 호출 시 403 FORBIDDEN 검증 | AI_WITH_HUMAN_REVIEW | 0.84 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-02 타인의 주문 조회/취소 시 404 NOT_FOUND 검증 | AI_WITH_HUMAN_REVIEW | 0.84 | ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-03 비로그인 상태 요청 시 401 오류 검증 | AI_WITH_HUMAN_REVIEW | 0.87 | ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-01 회원가입 성공 및 이메일 형식 유효성 검사 | AI_WITH_HUMAN_REVIEW | 0.932 | ESTABLISHED | 관련 결함 미탐 이력: ['M019']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M019/REQ-AUTH-01 일관성 1.0·정확성 0.0 |
| TC-AUTH-02 회원가입 비밀번호 길이 경계값 검사 (7자, 21자 위반) | AI_WITH_HUMAN_REVIEW | 0.85 | ESTABLISHED | 보안 관련=True, 영향도=medium; 관련 결함 미탐 이력: ['M019', 'M020']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M023/REQ-AUTH-02 일관성 1.0·정확성 0.0 |
| TC-AUTH-03 회원가입 이름 길이 유효성 검사 및 이메일 중복 검증 | AI_WITH_HUMAN_REVIEW | 0.903 | ESTABLISHED | 관련 결함 미탐 이력: ['M019', 'M025', 'M026', 'M027']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M027/REQ-AUTH-03 일관성 1.0·정확성 0.0 |
| TC-AUTH-04 로그인 성공 및 토큰 발급 확인 | AI_WITH_HUMAN_REVIEW | 0.87 | ESTABLISHED | 보안 관련=True, 영향도=high; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M015/REQ-AUTH-04 일관성 1.0·정확성 0.0 |
| TC-AUTH-05 로그인 5회 연속 실패 시 계정 잠금(423) 검증 | AI_WITH_HUMAN_REVIEW | 0.832 | ESTABLISHED | 보안 관련=True, 영향도=high; 심각 결함 미탐 이력: ['M031']; 관련 결함 미탐 이력: ['M031']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M031/REQ-AUTH-05 일관성 1.0·정확성 0.0 |
| TC-CART-01 장바구니 담기 수량 경계값 검사 (0개, 11개) | AI_WITH_HUMAN_REVIEW | 0.937 | ESTABLISHED | 관련 결함 미탐 이력: ['M056', 'M058']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M058/REQ-CART-01 일관성 1.0·정확성 0.0 |
| TC-CART-02 품절 상품 및 재고 초과 장바구니 담기 오류 검증 | AI_WITH_HUMAN_REVIEW | 0.929 | ESTABLISHED | 심각 결함 미탐 이력: ['M062', 'M066']; 관련 결함 미탐 이력: ['M058', 'M062', 'M066']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M066/REQ-CART-02 일관성 1.0·정확성 0.0 |
| TC-CART-03 장바구니 subtotal, 배송비 경계값(30,000원 기준), total 계산 검증 | AI_WITH_HUMAN_REVIEW | 0.91 | ESTABLISHED | 심각 결함 미탐 이력: ['M046']; 관련 결함 미탐 이력: ['F02', 'M046']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M046/REQ-CART-03 일관성 1.0·정확성 0.0 |
| TC-NET-02 택배사 응답 1.5초 초과 시 2초 이내 504 CARRIER_TIMEOUT 반환 검증 | AI_WITH_HUMAN_REVIEW | 0.86 | ESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등); 관련 결함 미탐 이력: ['M009']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M009/REQ-NET-02 일관성 1.0·정확성 0.0 |
| TC-NET-03 택배사 연결 실패 시 503 CARRIER_UNAVAILABLE 반환 검증 | AI_WITH_HUMAN_REVIEW | 0.935 | RELIABILITY_NOT_ESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-ORD-01 주문 생성 성공, 결제 승인 상태 및 장바구니 비우기 확인 | AI_WITH_HUMAN_REVIEW | 0.825 | ESTABLISHED | 보안 관련=False, 영향도=critical; 심각 결함 미탐 이력: ['M062', 'M066']; 관련 결함 미탐 이력: ['M062', 'M066']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M066/REQ-ORD-01 일관성 1.0·정확성 0.0 |
| TC-ORD-02 쿠폰 할인 계산 및 최대 할인 한도 검증 | AI_WITH_HUMAN_REVIEW | 0.915 | ESTABLISHED | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M008/REQ-ORD-02 일관성 1.0·정확성 0.0 |
| TC-ORD-03 주문 완료 후 재고 차감 검증 | AI_WITH_HUMAN_REVIEW | 0.79 | RELIABILITY_NOT_ESTABLISHED | 심각 결함 미탐 이력: ['M044']; 관련 결함 미탐 이력: ['M044']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-ORD-03 일관성 1.0·정확성 0.0 |
| TC-ORD-04 동일 멱등키(idempotency_key) 재주문 시 기존 주문 반환 검증 | AI_WITH_HUMAN_REVIEW | 0.915 | RELIABILITY_NOT_ESTABLISHED | 정상 버전에서 FAIL — 기대값 또는 테스트 자체 의심; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M063/REQ-ORD-04 일관성 1.0·정확성 0.0 |
| TC-PAY-01 주문 취소 시 환불 처리 및 재고 복구 검증 | AI_WITH_HUMAN_REVIEW | 0.835 | ESTABLISHED | 보안 관련=False, 영향도=critical; 심각 결함 미탐 이력: ['M044']; 관련 결함 미탐 이력: ['M044']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-PAY-01 일관성 1.0·정확성 0.0 |
| TC-SESS-01 세션 유효시간 1800초 경과 후 세션 만료 검증 | AI_WITH_HUMAN_REVIEW | 0.82 | ESTABLISHED | 보안 관련=True, 영향도=high; 심각 결함 미탐 이력: ['M001', 'M002']; 관련 결함 미탐 이력: ['M001', 'M002']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M015/REQ-SESS-01 일관성 1.0·정확성 0.0 |
| TC-SESS-02 로그아웃 후 동일 토큰 사용 시 인증 실패 검증 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-SRCH-03 상품 정렬 옵션 및 비정상 파라미터 유효성 검사 | AI_WITH_HUMAN_REVIEW | 0.932 | ESTABLISHED | 관련 결함 미탐 이력: ['M043']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M043/REQ-SRCH-03 일관성 1.0·정확성 0.0 |
| TC-SRCH-04 재고 0 상품의 sold_out 필드 확인 | AI_WITH_HUMAN_REVIEW | 0.95 | ESTABLISHED | 심각 결함 미탐 이력: ['M044']; 관련 결함 미탐 이력: ['M044']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-SRCH-04 일관성 1.0·정확성 0.0 |
| TC-ENV-01 다양한 브라우저 엔진에서 결제 버튼 노출 및 문구 일치 검증 | AI_WITH_SAMPLING | 0.875 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-NET-01 배송비 견적 우편번호(zip) 5자리 숫자 유효성 검사 | AI_WITH_SAMPLING | 1.0 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-ORD-05 빈 장바구니 주문 시 409 CART_EMPTY 오류 검증 | AI_WITH_SAMPLING | 1.0 | ESTABLISHED | L1 후보 기준 미충족 — 미탐률 95% 상한: 관련 결함 5개·미탐 0 → 상한 0.4507 ≤ 0.01; 오탐률: 0.031 ≤ 0.02; 요구사항 커버리지: 0.97 ≥ 1.0 |
| TC-SRCH-01 상품 검색어(q) 필터링 검증 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-02 카테고리 및 가격 경계값 다중 조건 필터링 검증 | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-STAT-01 주문 상태 단계별 정상 전이 및 전이 규칙 위반 검증 | AI_WITH_SAMPLING | 0.94 | ESTABLISHED | 비즈니스 영향 높음 |
| TC-STAT-02 고객 주문 취소 가능 상태 및 불가 상태(SHIPPING 이후) 검증 | AI_WITH_SAMPLING | 0.94 | ESTABLISHED | 비즈니스 영향 높음 |
| TC-UI-01 화면 제목 및 결제 버튼 텍스트 확인 | AI_WITH_SAMPLING | 1.0 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-UI-02 화면 하단 고객센터 번호 표시 확인 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-UI-03 품절 상품 옆 (품절) 문구 표시 확인 | AI_WITH_SAMPLING | 1.0 | ESTABLISHED | L1 후보 기준 미충족 — 미탐률 95% 상한: 관련 결함 3개·미탐 0 → 상한 0.6316 ≤ 0.01; 오탐률: 0.031 ≤ 0.02; 요구사항 커버리지: 0.97 ≥ 1.0 |

## 사람 개입 비율별 실험

가정: human_oracle: 표본 테스트의 요구사항에 결함이 있으면 사람이 반드시 찾는다(상한 가정) / human_false_positive: 사람 오탐 0 가정 / human_minutes_per_test: 5분 (가정값, 실측 아님) / unit: 결함 1개 × 반복 1회 = 시행 1건. residual_rate = 남은 결함 시행 비율

| 실험군 | 성격 | 사람 검증 수/회 | 잔존 결함 비율 | 심각 결함 미탐 비율 | 사람 시간(분, 가정) |
|---|---|---|---|---|---|
| AI 단독 | MEASURED | 0 | 27.0% | 11.1% | - |
| AI + 독립 검증(증빙 재계산) | MEASURED | 0 | 27.0% | 11.1% | - |
| AI 전체 + 사람 5% (random) | SIMULATED | 2 | 24.5% | 9.9% | 10 |
| AI 전체 + 사람 5% (risk) | SIMULATED | 2 | 27.0% | 11.1% | 10 |
| AI 전체 + 사람 5% (reliability) | SIMULATED | 2 | 23.8% | 7.9% | 10 |
| AI 전체 + 사람 5% (combined) | SIMULATED | 2 | 27.0% | 11.1% | 10 |
| AI 전체 + 사람 10% (random) | SIMULATED | 4 | 22.2% | 8.9% | 20 |
| AI 전체 + 사람 10% (risk) | SIMULATED | 4 | 27.0% | 11.1% | 20 |
| AI 전체 + 사람 10% (reliability) | SIMULATED | 4 | 23.8% | 7.9% | 20 |
| AI 전체 + 사람 10% (combined) | SIMULATED | 4 | 23.8% | 7.9% | 20 |
| AI 전체 + 사람 20% (random) | SIMULATED | 7 | 19.3% | 7.6% | 35 |
| AI 전체 + 사람 20% (risk) | SIMULATED | 7 | 22.2% | 6.3% | 35 |
| AI 전체 + 사람 20% (reliability) | SIMULATED | 7 | 23.8% | 7.9% | 35 |
| AI 전체 + 사람 20% (combined) | SIMULATED | 7 | 20.6% | 4.8% | 35 |
| AI 전체 + 사람 30% (random) | SIMULATED | 10 | 16.6% | 6.4% | 50 |
| AI 전체 + 사람 30% (risk) | SIMULATED | 10 | 14.3% | 1.6% | 50 |
| AI 전체 + 사람 30% (reliability) | SIMULATED | 10 | 22.2% | 7.9% | 50 |
| AI 전체 + 사람 30% (combined) | SIMULATED | 10 | 19.0% | 3.2% | 50 |
| Level 정책 (L3·L4 전부 + L2 일부) | SIMULATED | 23 | 0.0% | 0.0% | 115 |
| 사람 중심 수동 테스트 | 미실시 | - | - | - | 사람이 실제로 수행한 결과가 없어 기록하지 않음 (human-ingest 로 실측 입력 시 계산) |

## 사람 검증 비교 (실험 H1·H2)

- 상태: **HUMAN_VALIDATION_PENDING** — 실제 사람 검증 결과 없음. 블라인드 시트: `python -m qadf human-sheet ...`
- H2(사람·AI 각자 TC 설계 비교): 미실시

## QA 인적 리소스 측정 (Phase 8)

- 위임 분포(테스트 수, 절감률 아님): AI_AUTONOMOUS 0, AI_WITH_SAMPLING 10, AI_WITH_HUMAN_REVIEW 22, HUMAN_REQUIRED 0 / 32
| 항목 | 값 |
|---|---|
| 기존 수동 QA 인적 소요 시간 | N/A (실측 없음) |
| AI 도입 후 인적 소요 시간(계획 검토·프롬프트 수정·TC 수정·결과 검토·오류 분석·재실행·사람 필수 테스트·증빙 검토) | N/A (실측 없음) |
| 인적 리소스 절감률 = 1 - (도입 후 / 기존) | N/A (실측 없음) |
| 결함 유출률 | N/A (실측 없음) |
| 사람 검증 실측 시간 | N/A |
| AI 실행 시간(초, 실측) | 1748.0 |

> 절감률은 기존 수동 QA 시간과 도입 후 사람 시간을 둘 다 실측해야 계산한다. 현재는 계산하지 않는다.
