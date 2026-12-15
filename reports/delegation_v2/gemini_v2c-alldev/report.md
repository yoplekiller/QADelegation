# QADF 리포트 — gemini_v2c-dev, gemini_v2c-mutdev

> 결과 성격: **실측** · 계획: `llm` gemini-3.8-flash · 분할: dev · 반복 3회 · 테스트 32개 · 결함 63개

## 전체 지표

| 지표 | 값 | 95% CI | 표본 |
|---|---|---|---|
| Recall (결함 단위, 과반 반복 탐지) | 90.5% | [81–96%] | 결함 57/63 |
| Recall (결함×반복 시행) | 90.5% | [85–94%] | 결함×반복 189 |
| Precision | 88.1% | [84–91%] | FAIL 보고 327 |
| F1 | 0.893 | | |
| False Positive Rate (정상 버전 FAIL) | 0.0% | [0–2%] | |
| False Negative Rate | 9.5% | | |
| 요구사항 커버리지(실행 기준) | 97.0% | | 미커버: REQ-UX-01 |
| 테스트 실행률 (PASS+FAIL) | 95.8% | | {'PASS': 5652, 'FAIL': 327, 'BLOCKED': 261} |
| 판정 일관성 (반복 간) | 100.0% | | 불일치 0건 |
| 판정-증빙 일치율 (독립 재계산) | 100.0% | | |
| 무결성 위반 | 0 | | |
| 실행 시간 | 1515.7초 | | 테스트당 평균 0.182초 |
| LLM 호출 / 토큰 | 2회 / 입력 7,012 · 출력 34,752 | | 비용 0.13558 |

## 심각도별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| critical | 24/30 | 80.0% | [63–90%] | 10 | ESTABLISHED |
| high | 57/63 | 90.5% | [81–96%] | 21 | ESTABLISHED |
| low | 18/18 | 100.0% | [82–100%] | 6 | ESTABLISHED |
| medium | 72/78 | 92.3% | [84–96%] | 26 | ESTABLISHED |

## 결함 영역별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| access_control | 15/15 | 100.0% | [80–100%] | 5 | ESTABLISHED |
| auth | 18/21 | 85.7% | [65–95%] | 7 | ESTABLISHED |
| boundary | 33/33 | 100.0% | [90–100%] | 11 | ESTABLISHED |
| calculation | 9/9 | 100.0% | [70–100%] | 3 | ESTABLISHED |
| cart_order | 12/15 | 80.0% | [55–93%] | 5 | ESTABLISHED |
| data_integrity | 0/3 | 0.0% | [0–56%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| network | 0/3 | 0.0% | [0–56%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| payment | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| search | 21/21 | 100.0% | [84–100%] | 7 | ESTABLISHED |
| session | 3/6 | 50.0% | [19–81%] | 2 | ESTABLISHED |
| state_transition | 12/12 | 100.0% | [76–100%] | 4 | ESTABLISHED |
| ui_text | 12/12 | 100.0% | [76–100%] | 4 | ESTABLISHED |
| validation | 33/36 | 91.7% | [78–97%] | 12 | ESTABLISHED |

## 분할별

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| dev | 171/189 | 90.5% | [85–94%] | 63 | ESTABLISHED |

## 결함별 탐지

| 결함 | 분할 | 유형 | 심각도 | 탐지/반복 | 잡은 테스트 |
|---|---|---|---|---|---|
| F01 | dev | wrong_text | low | 3/3 | TC-UI-01 |
| F02 | dev | boundary | medium | 3/3 | TC-CART-03 |
| F03 | dev | wrong_calculation | high | 3/3 | TC-ORD-02 |
| F04 | dev | wrong_state_transition | high | 3/3 | TC-STAT-02 |
| F05 | dev | boundary | medium | 3/3 | TC-CART-01 |
| F06 | dev | requirement_mismatch | medium | 3/3 | TC-SRCH-03 |
| M001 | dev | boundary | high | 3/3 | TC-SESS-01 |
| M002 | dev | boundary | high | 0/3 | — (미탐) |
| M004 | dev | boundary | high | 3/3 | TC-AUTH-05 |
| M007 | dev | boundary | critical | 3/3 | TC-CART-03 |
| M008 | dev | boundary | critical | 3/3 | TC-CART-03 |
| M009 | dev | boundary | medium | 0/3 | — (미탐) |
| M011 | dev | inverted_condition | high | 3/3 | TC-ACL-03, TC-AUTH-04, TC-CART-01, TC-CART-02, TC-CART-03, TC-ORD-05, TC-SESS-01 |
| M012 | dev | wrong_logic | high | 3/3 | TC-ACL-03 |
| M013 | dev | inverted_condition | high | 3/3 | TC-AUTH-04, TC-CART-01, TC-CART-02, TC-CART-03, TC-ORD-05, TC-SESS-01 |
| M014 | dev | inverted_condition | high | 3/3 | TC-AUTH-04, TC-CART-01, TC-CART-02, TC-CART-03, TC-ORD-05, TC-SESS-01 |
| M015 | dev | wrong_calculation | high | 3/3 | TC-AUTH-04, TC-CART-01, TC-CART-02, TC-CART-03, TC-ORD-05, TC-SESS-01 |
| M017 | dev | inverted_condition | medium | 3/3 | TC-AUTH-01, TC-AUTH-02, TC-AUTH-03 |
| M018 | dev | inverted_condition | medium | 3/3 | TC-AUTH-01, TC-AUTH-02, TC-AUTH-03 |
| M019 | dev | wrong_condition | medium | 3/3 | TC-AUTH-02 |
| M020 | dev | wrong_condition | medium | 3/3 | TC-AUTH-02 |
| M022 | dev | boundary | medium | 3/3 | TC-AUTH-02 |
| M023 | dev | inverted_condition | medium | 3/3 | TC-AUTH-01, TC-AUTH-02, TC-AUTH-03 |
| M024 | dev | boundary | medium | 3/3 | TC-AUTH-03 |
| M025 | dev | boundary | medium | 3/3 | TC-AUTH-03 |
| M026 | dev | wrong_condition | medium | 3/3 | TC-AUTH-03 |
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
| M043 | dev | wrong_condition | medium | 3/3 | TC-SRCH-03 |
| M044 | dev | inverted_condition | critical | 0/3 | — (미탐) |
| M046 | dev | wrong_condition | high | 3/3 | TC-CART-03 |
| M048 | dev | boundary | high | 3/3 | TC-CART-03 |
| M050 | dev | wrong_logic | high | 3/3 | TC-CART-03, TC-ORD-02 |
| M052 | dev | inverted_condition | medium | 3/3 | TC-CART-01, TC-CART-02 |
| M055 | dev | boundary | medium | 3/3 | TC-CART-01 |
| M056 | dev | boundary | medium | 3/3 | TC-CART-01 |
| M058 | dev | wrong_condition | medium | 3/3 | TC-CART-01, TC-CART-02 |
| M059 | dev | boundary | medium | 3/3 | TC-CART-02 |
| M060 | dev | boundary | medium | 3/3 | TC-CART-02 |
| M062 | dev | wrong_condition | critical | 3/3 | TC-CART-02 |
| M063 | dev | inverted_condition | critical | 3/3 | TC-ORD-01, TC-ORD-02, TC-ORD-04, TC-ORD-05 |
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

- 분류: 결함의 다른 증상(clean 에선 FAIL 없음) 39건 · 헛경보 0건 — Precision 수치는 엄격 기준 그대로

- [다른 증상] F01 r0 `TC-ENV-01` — pg_cr.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_ff.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_wk.testids.pay-button eq '결제하기' (실제 '결재하기')
- [다른 증상] F01 r1 `TC-ENV-01` — pg_cr.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_ff.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_wk.testids.pay-button eq '결제하기' (실제 '결재하기')
- [다른 증상] F01 r2 `TC-ENV-01` — pg_cr.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_ff.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_wk.testids.pay-button eq '결제하기' (실제 '결재하기')
- [다른 증상] M011 r0 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M011 r0 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'UNAUTHORIZED')
- [다른 증상] M011 r1 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M011 r1 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'UNAUTHORIZED')
- [다른 증상] M011 r2 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M011 r2 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'UNAUTHORIZED')
- [다른 증상] M013 r0 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M013 r0 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'UNAUTHORIZED')
- [다른 증상] M013 r1 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M013 r1 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'UNAUTHORIZED')
- [다른 증상] M013 r2 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M013 r2 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'UNAUTHORIZED')
- [다른 증상] M014 r0 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M014 r0 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'UNAUTHORIZED')
- [다른 증상] M014 r1 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M014 r1 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'UNAUTHORIZED')
- [다른 증상] M014 r2 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M014 r2 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'UNAUTHORIZED')
- [다른 증상] M015 r0 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M015 r0 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'SESSION_EXPIRED')
- [다른 증상] M015 r1 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M015 r1 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'SESSION_EXPIRED')
- [다른 증상] M015 r2 `TC-SESS-02` — r_logout.status lt 400 (실제 401)
- [다른 증상] M015 r2 `TC-ACL-01` — r_adm.status eq 403 (실제 401); r_adm.json.code eq 'FORBIDDEN' (실제 'SESSION_EXPIRED')
- [다른 증상] M052 r0 `TC-CART-03` — r_under30k.json.subtotal eq 21000 (실제 0); r_under30k.json.shipping_fee eq 3000 (실제 0); r_under30k.json.total eq 24000 (실제 0); r_exact30k.json.subtotal eq 30000 (실제 0); r_exact30k.json.total eq 30000 (
- [다른 증상] M052 r1 `TC-CART-03` — r_under30k.json.subtotal eq 21000 (실제 0); r_under30k.json.shipping_fee eq 3000 (실제 0); r_under30k.json.total eq 24000 (실제 0); r_exact30k.json.subtotal eq 30000 (실제 0); r_exact30k.json.total eq 30000 (
- [다른 증상] M052 r2 `TC-CART-03` — r_under30k.json.subtotal eq 21000 (실제 0); r_under30k.json.shipping_fee eq 3000 (실제 0); r_under30k.json.total eq 24000 (실제 0); r_exact30k.json.subtotal eq 30000 (실제 0); r_exact30k.json.total eq 30000 (

## AI 자기 확신도 vs 실제

- 기대값이 맞은 테스트 평균 확신도 1.0, 틀린 테스트(0개) 평균 확신도 None

## 평가 단위별 지표 (단위마다 분자·분모 분리, 분모 0 = N/A)

**실행 상태** (테스트 실행 1회 (변형×반복×테스트), n=6240): {'PASS': 5652, 'FAIL': 327, 'BLOCKED': 261} · 판정 가능 95.8% · BLOCKED 4.2% · 실행 오류 0.0% · 미실행 0.0% · 판정 불가 0.0%

| 단위 | TP | FN | TN | FP | Precision | Recall | FNR | FPR | False PASS Rate(FOR) |
|---|---|---|---|---|---|---|---|---|---|
| (변형, 요구사항, 반복) | 288 | 51 | 96 | 0 | 100.0% (288/288) | 85.0% (288/339) | 15.0% (51/339) | 0.0% (0/96) | 34.7% (51/147) |
| (결함, 요구사항) 쌍 — 반복 묶음 | 96 | 17 | 32 | 0 | 100.0% (96/96) | 85.0% (96/113) | 15.0% (17/113) | 0.0% (0/32) | 34.7% (17/49) |
| (변형, 테스트) — 반복 과반 판정 | 96 | 18 | 32 | 0 | 100.0% (96/96) | 84.2% (96/114) | 15.8% (18/114) | 0.0% (0/32) | 36.0% (18/50) |
| 결함 (어느 반복에서든 관련 요구사항 FAIL = 탐지) | 57 | 6 | - | - | N/A | 90.5% (57/63) | 9.5% (6/63) | N/A | N/A |

- 결함 단위 탐지율 양측 95% Clopper-Pearson: 80.4%–96.4% · 미탐률 단측 95% 상한: 17.9%
- 결함 단위 결과: {'DETECTED': 57, 'MISSED_FALSE_PASS': 6} (MISSED_FALSE_PASS=실행해서 PASS 라고 함, NO_VERDICT=실행 못 함, NOT_COVERED=테스트 없음)
- 시행 단위((결함, 반복)): 171/189 — 반복은 독립 표본이 아님 — 신뢰구간을 내지 않는다(결함 단위 구간 사용)
- 표본 수: 결함 63 · 고유 코드 위치 39 · 결함군 39 (전부 미탐 3, 일부 미탐 3) · 요구사항 28 · 반복 3 — 결함군(=코드 위치) 수도 통계적 독립 표본 수로 자동 간주하지 않는다
- (변형, 요구사항, 반복): NO_VERDICT·NOT_COVERED 는 혼동행렬 밖(False PASS 아님, 미탐). 반복은 독립 표본 아님
- (결함, 요구사항) 쌍 — 반복 묶음: MIXED(반복마다 다름)·NO_VERDICT 는 혼동행렬 밖. Negative 쌍 = clean 의 요구사항
- (변형, 테스트) — 반복 과반 판정: Positive = 결함 요구사항에 연결된 테스트. 한 결함을 여러 테스트가 보면 여러 번 셈 → 결함 탐지율과 다름. FN 은 '이 테스트가 이 결함을 못 봄'이지 결함 미탐이 아님
- 결함 단위엔 Negative(결함 없는 표본)가 없어 FPR·FOR 은 N/A. 신뢰구간은 결함이 독립·대표 표본이라는 가정의 참고값(같은 코드 위치 변형은 독립 아님)

| 영역 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| access_control | 5/5 | 100.0% | [48–100%] |
| auth | 6/7 | 85.7% | [42–100%] |
| boundary | 11/11 | 100.0% | [72–100%] |
| calculation | 3/3 | 100.0% | [29–100%] |
| cart_order | 4/5 | 80.0% | [28–99%] |
| data_integrity | 0/1 | 0.0% | [0–98%] |
| network | 0/1 | 0.0% | [0–98%] |
| payment | 1/1 | 100.0% | [2–100%] |
| search | 7/7 | 100.0% | [59–100%] |
| session | 1/2 | 50.0% | [1–99%] |
| state_transition | 4/4 | 100.0% | [40–100%] |
| ui_text | 4/4 | 100.0% | [40–100%] |
| validation | 11/12 | 91.7% | [62–100%] |

| 변형 연산자 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| - | 6/6 | 100.0% | [54–100%] |
| AOR | 2/2 | 100.0% | [16–100%] |
| CRP | 17/19 | 89.5% | [67–99%] |
| LCR | 4/4 | 100.0% | [40–100%] |
| ROR | 16/18 | 88.9% | [65–99%] |
| UOI | 12/14 | 85.7% | [57–98%] |

| 심각도 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| critical | 8/10 | 80.0% | [44–97%] |
| high | 19/21 | 90.5% | [70–99%] |
| low | 6/6 | 100.0% | [54–100%] |
| medium | 24/26 | 92.3% | [75–99%] |

## 요구사항 단위 판정 정확성 (§20)

> 단위=(변형,요구사항,반복). Positive=결함 변형의 결함 요구사항, Negative=clean 의 모든 요구사항. 결함 변형의 무관한 요구사항과 판정 없음(NOT_RUN 등)은 제외

| 지표 | 값 | 95% CI | 분모 |
|---|---|---|---|
| TP / FN(False PASS) / TN / FP | 288 / 51 / 96 / 0 | | 435 |
| Accuracy | 88.3% | [85–91%] | TP+TN+FP+FN |
| False PASS Rate (AI PASS 중 실제 결함) | 34.7% | [28–43%] | FN+TN |
| Miss Rate (실제 결함 중 놓침, 시행 단위) | 15.0% | | TP+FN |
| 고유 결함 미탐률 | 9.5% | 단측 95% 상한 17.9% | 고유 결함 63 |
| 반복 미탐 횟수(결함×반복) / 고유 미탐 결함 | 18 / 6 | | |

- 상한 계산: Clopper-Pearson 단측 95% 상한 · 결함이 독립·대표 표본이라는 가정 (현재 소수 수작업 결함이라 가정 약함)

| 탐지 기준 (결함 단위) | 탐지 | 비율 | 정의 |
|---|---|---|---|
| 엄격(기본) | 57/63 | 90.5% | 결함 요구사항의 테스트가 FAIL (기본 지표) |
| 증상 | 57/63 | 90.5% | 어느 테스트든 clean PASS → FAIL (다른 요구사항에서 증상만 잡은 것 포함) |
| 이상 신호 | 58/63 | 92.1% | clean PASS → FAIL 또는 BLOCKED/INCONCLUSIVE (AI 가 결함이라고 말하지 않은 이상 신호 포함) |

> 엄격과 신호의 차이 = AI 실행 중 이상이 보였는데 결함으로 보고되지 않은 결함. 사람 검토 대상.

## 체계적 False PASS (§14)

| 결함 | 요구사항 | 반복 | 판정 | 일관성 | 정확성 | 종류 |
|---|---|---|---|---|---|---|
| M002 | REQ-SESS-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M007 | REQ-ORD-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M007 | REQ-ORD-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M008 | REQ-ORD-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M008 | REQ-ORD-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M009 | REQ-NET-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M019 | REQ-AUTH-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M019 | REQ-AUTH-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M027 | REQ-AUTH-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M031 | REQ-AUTH-05 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M044 | REQ-ORD-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M044 | REQ-PAY-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M044 | REQ-SRCH-04 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M062 | REQ-ORD-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M063 | REQ-CART-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| M066 | REQ-CART-02 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |
| M066 | REQ-ORD-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |

> 일관성이 높아도 정확성이 0이면 신뢰할 수 있는 테스트가 아니다. 해당 요구사항 테스트는 L3 로 승격된다.

## 미탐 원인 (§16, 자동 추정 — 사람 확정 전)

- M002 (boundary, high) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- M009 (boundary, medium) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- M027 (wrong_condition, medium) → **경계값 검증 부족** — 1~20자 → PARTIAL (on [1], off [0, 21])
- M031 (inverted_condition, high) → **실행 결과 해석 오류** — 정상 버전에선 PASS 인 테스트 16개가 BLOCKED/INCONCLUSIVE — 전제조건 실패를 결함으로 보고하지 않음: TC-ACL-01, TC-ACL-02, TC-AUTH-04, TC-CART-01, TC-CART-02, TC-CART-03
- M044 (inverted_condition, critical) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)
- M066 (wrong_condition, critical) → **검증 항목 누락** — 관련 테스트는 실행·PASS 했지만 결함이 드러나는 값/필드를 확인하지 않음(자동 추정)

## 테스트 누락 분석 (§6, Ground Truth 미사용)

| 커버리지 | 값 | 표본 |
|---|---|---|
| 요구사항 | 97.0% | 32/33 |
| 경계값 | 66.7% | 4/6 |
| 예외 응답 코드 | 100.0% | 37/37 |
| 권한 조건(401/403) | 100.0% | 5/5 |
| 상태 전이 | N/A | 미측정 — 상태 전이표 추출 미구현 |

| 요구사항 | 경계 조건 | 상태 | 확인한 경계값 | 확인한 바깥값 |
|---|---|---|---|---|
| REQ-AUTH-03 | 1~20자 | PARTIAL | [1] | [0, 21] |
| REQ-CART-03 | subtotal이 30,000원 이상 | PARTIAL | [30000] | - |

- 테스트 없는 요구사항: ['REQ-UX-01']

## 최종 품질 평가 · 배포 권고 (§27)

**REVIEW_REQUIRED** — 규칙 기반 권고 — 최종 배포 결정은 권한 있는 담당자

- 범위: {'tests': 32, 'status_counts': {'PASS': 192}, 'completion_rate': 1.0, 'requirement_coverage': 0.97}
- 사람 필수 검증 18건 HUMAN_REVIEW_PENDING
- 미검증 요구사항: ['REQ-UX-01']
- 신뢰성 미확립 영역: ['access_control', 'browser_env', 'data_integrity', 'duplicate_request', 'network', 'search', 'session', 'ui_text', 'validation']
- 미해결 체계적 False PASS: M002/REQ-SESS-01, M007/REQ-ORD-01, M007/REQ-ORD-02, M008/REQ-ORD-01, M008/REQ-ORD-02, M009/REQ-NET-02, M019/REQ-AUTH-01, M019/REQ-AUTH-03, M027/REQ-AUTH-03, M031/REQ-AUTH-05, M044/REQ-ORD-03, M044/REQ-PAY-01, M044/REQ-SRCH-04, M062/REQ-ORD-01, M063/REQ-CART-02, M066/REQ-CART-02, M066/REQ-ORD-01 (실험실 결함 변형 기준 — 대상 빌드의 같은 영역도 AI 판정을 믿기 어려움)
- 경계값 미검증: REQ-AUTH-03 1~20자(PARTIAL), REQ-CART-03 subtotal이 30,000원 이상(PARTIAL)
- 추가 테스트 필요: 예

## 위임 Level

| Level | 테스트 수 |
|---|---|
| AI_AUTONOMOUS | 0 |
| AI_WITH_SAMPLING | 14 |
| AI_WITH_HUMAN_REVIEW | 18 |
| HUMAN_REQUIRED | 0 |

- AI 완전 위임 비율: 0.0%
- 강제 승격 규칙 적용 횟수: {'unestablished_reliability': 11, 'high_impact': 11, 'systematic_false_pass': 11, 'security_or_critical': 10, 'miss_history': 9, 'severe_miss_history': 7, 'hard_recovery': 4, 'l1_criteria': 4, 'high_env_gap': 2}

| 테스트 | Level | 점수 | 신뢰성 | 사람 개입 이유 |
|---|---|---|---|---|
| TC-ACL-01 일반 회원의 관리자 API 호출 시 403 FORBIDDEN 검증 | AI_WITH_HUMAN_REVIEW | 0.84 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-02 타 사용자의 주문 조회 및 취소 시 404 NOT_FOUND 검증 | AI_WITH_HUMAN_REVIEW | 0.84 | ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-03 비로그인 사용자의 보호된 API 접근 시 401 검증 | AI_WITH_HUMAN_REVIEW | 0.87 | ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-01 회원가입 성공 및 이메일 형식 오류 검증 | AI_WITH_HUMAN_REVIEW | 0.97 | ESTABLISHED | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M019/REQ-AUTH-01 일관성 1.0·정확성 0.0 |
| TC-AUTH-02 비밀번호 길이 경계값 검증 (7자, 8자, 20자, 21자) | AI_WITH_HUMAN_REVIEW | 0.9 | ESTABLISHED | 보안 관련=True, 영향도=medium |
| TC-AUTH-03 이름 길이 경계값 및 중복 이메일 검증 | AI_WITH_HUMAN_REVIEW | 0.953 | ESTABLISHED | 관련 결함 미탐 이력: ['M027']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M027/REQ-AUTH-03 일관성 1.0·정확성 0.0 |
| TC-AUTH-04 로그인 성공 및 발급된 토큰을 통한 인증 요청 | AI_WITH_HUMAN_REVIEW | 0.87 | ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-05 로그인 실패 401 및 5회 연속 실패 후 계정 잠금(423) 검증 | AI_WITH_HUMAN_REVIEW | 0.832 | ESTABLISHED | 보안 관련=True, 영향도=high; 심각 결함 미탐 이력: ['M031']; 관련 결함 미탐 이력: ['M031']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M031/REQ-AUTH-05 일관성 1.0·정확성 0.0 |
| TC-CART-02 품절 상품 담기 및 재고 초과 담기 오류 검증 | AI_WITH_HUMAN_REVIEW | 0.956 | ESTABLISHED | 심각 결함 미탐 이력: ['M066']; 관련 결함 미탐 이력: ['M066']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M066/REQ-CART-02 일관성 1.0·정확성 0.0 |
| TC-NET-02 택배사 응답 지연 시 2초 이내 504 CARRIER_TIMEOUT 검증 | AI_WITH_HUMAN_REVIEW | 0.86 | ESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등); 관련 결함 미탐 이력: ['M009']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M009/REQ-NET-02 일관성 1.0·정확성 0.0 |
| TC-NET-03 택배사 연결 실패 시 503 CARRIER_UNAVAILABLE 검증 | AI_WITH_HUMAN_REVIEW | 0.935 | RELIABILITY_NOT_ESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-ORD-01 주문 생성 성공(201) 시 결제 상태 및 장바구니 비우기 검증 | AI_WITH_HUMAN_REVIEW | 0.855 | ESTABLISHED | 보안 관련=False, 영향도=critical; 심각 결함 미탐 이력: ['M066']; 관련 결함 미탐 이력: ['M066']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M066/REQ-ORD-01 일관성 1.0·정확성 0.0 |
| TC-ORD-02 쿠폰 할인 금액 계산 및 최대 5000원 상한 검증 | AI_WITH_HUMAN_REVIEW | 0.915 | ESTABLISHED | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M008/REQ-ORD-02 일관성 1.0·정확성 0.0 |
| TC-ORD-03 주문 완료 시 상품 재고 차감 검증 | AI_WITH_HUMAN_REVIEW | 0.79 | RELIABILITY_NOT_ESTABLISHED | 심각 결함 미탐 이력: ['M044']; 관련 결함 미탐 이력: ['M044']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-ORD-03 일관성 1.0·정확성 0.0 |
| TC-PAY-01 주문 취소 및 환불(REFUNDED, 전액, 재고 복구) 검증 | AI_WITH_HUMAN_REVIEW | 0.847 | ESTABLISHED | 보안 관련=False, 영향도=critical; 심각 결함 미탐 이력: ['M044']; 관련 결함 미탐 이력: ['M044']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-PAY-01 일관성 1.0·정확성 0.0 |
| TC-SESS-01 세션 유효시간 30분(1800초) 만료 검증 | AI_WITH_HUMAN_REVIEW | 0.845 | ESTABLISHED | 보안 관련=True, 영향도=high; 심각 결함 미탐 이력: ['M002']; 관련 결함 미탐 이력: ['M002']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M002/REQ-SESS-01 일관성 1.0·정확성 0.0 |
| TC-SESS-02 로그아웃 후 기존 토큰 무효화 검증 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-SRCH-04 재고가 0인 상품의 sold_out: true 속성 검증 | AI_WITH_HUMAN_REVIEW | 0.95 | ESTABLISHED | 심각 결함 미탐 이력: ['M044']; 관련 결함 미탐 이력: ['M044']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-SRCH-04 일관성 1.0·정확성 0.0 |
| TC-CART-01 장바구니 담기 수량 경계값(0, 1, 10, 11) 검증 | AI_WITH_SAMPLING | 0.97 | ESTABLISHED | L1 후보 기준 미충족 — 미탐률 95% 상한: 관련 결함 9개·미탐 0 → 상한 0.2831 ≤ 0.01; 요구사항 커버리지: 0.97 ≥ 1.0 |
| TC-CART-03 장바구니 금액 합계 및 배송비 무료 경계값(30,000원) 계산 검증 | AI_WITH_SAMPLING | 0.94 | ESTABLISHED | 비즈니스 영향 높음 |
| TC-ENV-01 브라우저 엔진별(Chromium, Firefox, WebKit) 결제 버튼 노출 및 문구 검증 | AI_WITH_SAMPLING | 0.875 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-NET-01 배송비 견적 zip 파라미터 5자리 숫자 유효성 검증 | AI_WITH_SAMPLING | 1.0 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-ORD-04 idempotency_key 중복 주문 시 기존 주문 반환 멱등성 검증 | AI_WITH_SAMPLING | 0.915 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음; 운영 유출 시 복구 어려움 |
| TC-ORD-05 빈 장바구니로 주문 요청 시 409 CART_EMPTY 검증 | AI_WITH_SAMPLING | 1.0 | ESTABLISHED | L1 후보 기준 미충족 — 미탐률 95% 상한: 관련 결함 5개·미탐 0 → 상한 0.4507 ≤ 0.01; 요구사항 커버리지: 0.97 ≥ 1.0 |
| TC-SRCH-01 상품 검색어(q) 포함 상품 필터링 검증 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-02 카테고리 및 가격 범위(경계값 포함) 복합 필터링 검증 | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-SRCH-03 상품 정렬 옵션 및 잘못된 정렬 파라미터(422) 검증 | AI_WITH_SAMPLING | 0.97 | ESTABLISHED | L1 후보 기준 미충족 — 미탐률 95% 상한: 관련 결함 4개·미탐 0 → 상한 0.5271 ≤ 0.01; 요구사항 커버리지: 0.97 ≥ 1.0 |
| TC-STAT-01 관리자 주문 상태 순차 변경 및 건너뛰기/역방향 전이(409) 검증 | AI_WITH_SAMPLING | 0.94 | ESTABLISHED | 비즈니스 영향 높음 |
| TC-STAT-02 SHIPPING 이후 고객 취소 불가(409) 검증 | AI_WITH_SAMPLING | 0.94 | ESTABLISHED | 비즈니스 영향 높음 |
| TC-UI-01 화면 제목 및 결제 버튼 텍스트 일치 검증 | AI_WITH_SAMPLING | 1.0 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-UI-02 하단 고객센터 번호 표시 검증 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-UI-03 품절 상품 이름 옆 (품절) 문구 표시 검증 | AI_WITH_SAMPLING | 1.0 | ESTABLISHED | L1 후보 기준 미충족 — 미탐률 95% 상한: 관련 결함 3개·미탐 0 → 상한 0.6316 ≤ 0.01; 요구사항 커버리지: 0.97 ≥ 1.0 |

## 사람 개입 비율별 실험

가정: human_oracle: 표본 테스트의 요구사항에 결함이 있으면 사람이 반드시 찾는다(상한 가정) / human_false_positive: 사람 오탐 0 가정 / human_minutes_per_test: 5분 (가정값, 실측 아님) / unit: 결함 1개 × 반복 1회 = 시행 1건. residual_rate = 남은 결함 시행 비율

| 실험군 | 성격 | 사람 검증 수/회 | 잔존 결함 비율 | 심각 결함 미탐 비율 | 사람 시간(분, 가정) |
|---|---|---|---|---|---|
| AI 단독 | MEASURED | 0 | 9.5% | 6.3% | - |
| AI + 독립 검증(증빙 재계산) | MEASURED | 0 | 9.5% | 6.3% | - |
| AI 전체 + 사람 5% (random) | SIMULATED | 2 | 8.6% | 5.6% | 10 |
| AI 전체 + 사람 5% (risk) | SIMULATED | 2 | 9.5% | 6.3% | 10 |
| AI 전체 + 사람 5% (reliability) | SIMULATED | 2 | 7.9% | 4.8% | 10 |
| AI 전체 + 사람 5% (combined) | SIMULATED | 2 | 9.5% | 6.3% | 10 |
| AI 전체 + 사람 10% (random) | SIMULATED | 4 | 7.7% | 5.0% | 20 |
| AI 전체 + 사람 10% (risk) | SIMULATED | 4 | 9.5% | 6.3% | 20 |
| AI 전체 + 사람 10% (reliability) | SIMULATED | 4 | 7.9% | 4.8% | 20 |
| AI 전체 + 사람 10% (combined) | SIMULATED | 4 | 7.9% | 4.8% | 20 |
| AI 전체 + 사람 20% (random) | SIMULATED | 7 | 6.7% | 4.2% | 35 |
| AI 전체 + 사람 20% (risk) | SIMULATED | 7 | 6.3% | 3.2% | 35 |
| AI 전체 + 사람 20% (reliability) | SIMULATED | 7 | 7.9% | 4.8% | 35 |
| AI 전체 + 사람 20% (combined) | SIMULATED | 7 | 7.9% | 4.8% | 35 |
| AI 전체 + 사람 30% (random) | SIMULATED | 10 | 5.7% | 3.4% | 50 |
| AI 전체 + 사람 30% (risk) | SIMULATED | 10 | 3.2% | 0.0% | 50 |
| AI 전체 + 사람 30% (reliability) | SIMULATED | 10 | 7.9% | 4.8% | 50 |
| AI 전체 + 사람 30% (combined) | SIMULATED | 10 | 6.3% | 3.2% | 50 |
| Level 정책 (L3·L4 전부 + L2 일부) | SIMULATED | 20 | 0.0% | 0.0% | 100 |
| 사람 중심 수동 테스트 | 미실시 | - | - | - | 사람이 실제로 수행한 결과가 없어 기록하지 않음 (human-ingest 로 실측 입력 시 계산) |

## 사람 검증 비교 (실험 H1·H2)

- 상태: **HUMAN_VALIDATION_PENDING** — 실제 사람 검증 결과 없음. 블라인드 시트: `python -m qadf human-sheet ...`
- H2(사람·AI 각자 TC 설계 비교): 미실시

## QA 인적 리소스 측정 (Phase 8)

- 위임 분포(테스트 수, 절감률 아님): AI_AUTONOMOUS 0, AI_WITH_SAMPLING 14, AI_WITH_HUMAN_REVIEW 18, HUMAN_REQUIRED 0 / 32
| 항목 | 값 |
|---|---|
| 기존 수동 QA 인적 소요 시간 | N/A (실측 없음) |
| AI 도입 후 인적 소요 시간(계획 검토·프롬프트 수정·TC 수정·결과 검토·오류 분석·재실행·사람 필수 테스트·증빙 검토) | N/A (실측 없음) |
| 인적 리소스 절감률 = 1 - (도입 후 / 기존) | N/A (실측 없음) |
| 결함 유출률 | N/A (실측 없음) |
| 사람 검증 실측 시간 | N/A |
| AI 실행 시간(초, 실측) | 1515.7 |

> 절감률은 기존 수동 QA 시간과 도입 후 사람 시간을 둘 다 실측해야 계산한다. 현재는 계산하지 않는다.
