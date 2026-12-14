# QADF 리포트 — baseline-dev, baseline-holdout

> 결과 성격: **실측** · 계획: `scripted`  · 분할: dev, holdout · 반복 3회 · 테스트 51개 · 결함 16개

> ⚠ scripted 계획은 결함 목록을 아는 작성자(Claude)가 쓴 기준선이다. AI 독립 평가 수치가 아니다.

## 전체 지표

| 지표 | 값 | 95% CI | 표본 |
|---|---|---|---|
| Recall (결함 단위, 과반 반복 탐지) | 100.0% | [81–100%] | 결함 16/16 |
| Recall (결함×반복 시행) | 97.9% | [89–100%] | 결함×반복 48 |
| Precision | 100.0% | [94–100%] | FAIL 보고 59 |
| F1 | 0.989 | | |
| False Positive Rate (정상 버전 FAIL) | 0.0% | [0–1%] | |
| False Negative Rate | 2.1% | | |
| 요구사항 커버리지(실행 기준) | 97.0% | | 미커버: REQ-UX-01 |
| 테스트 실행률 (PASS+FAIL) | 98.0% | | {'PASS': 2641, 'INCONCLUSIVE': 54, 'FAIL': 59} |
| 판정 일관성 (반복 간) | 100.0% | | 불일치 1건 |
| 판정-증빙 일치율 (독립 재계산) | 100.0% | | |
| 무결성 위반 | 0 | | |
| 실행 시간 | 412.0초 | | 테스트당 평균 0.113초 |
| LLM 호출 / 토큰 | 0회 / 입력 0 · 출력 0 | | 비용 LLM 호출 없음 |

반복 간 판정이 달랐던 경우: H08:TC-ORD-05

## 심각도별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| critical | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| high | 17/18 | 94.4% | [74–99%] | 6 | ESTABLISHED |
| low | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| medium | 18/18 | 100.0% | [82–100%] | 6 | ESTABLISHED |

## 결함 영역별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| access_control | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| boundary | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| calculation | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| data_integrity | 2/3 | 66.7% | [21–94%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| duplicate_request | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| network | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| payment | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| search | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| session | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| state_transition | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| ui_text | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| validation | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |

## 분할별

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| dev | 18/18 | 100.0% | [82–100%] | 6 | ESTABLISHED |
| holdout | 29/30 | 96.7% | [83–99%] | 10 | ESTABLISHED |

## 결함별 탐지

| 결함 | 분할 | 유형 | 심각도 | 탐지/반복 | 잡은 테스트 |
|---|---|---|---|---|---|
| F01 | dev | wrong_text | low | 3/3 | TC-ENV-01, TC-ENV-02, TC-UI-01 |
| F02 | dev | boundary | medium | 3/3 | TC-CART-05 |
| F03 | dev | wrong_calculation | high | 3/3 | TC-ORD-02 |
| F04 | dev | wrong_state_transition | high | 3/3 | TC-STAT-04 |
| F05 | dev | boundary | medium | 3/3 | TC-CART-01 |
| F06 | dev | requirement_mismatch | medium | 3/3 | TC-SRCH-05 |
| H01 | holdout | missing_ui_element | low | 3/3 | TC-UI-02 |
| H02 | holdout | missing_authorization | critical | 3/3 | TC-ACL-01 |
| H03 | holdout | missing_authorization | critical | 3/3 | TC-ACL-02, TC-ACL-03 |
| H04 | holdout | data_inconsistency | high | 3/3 | TC-PAY-01 |
| H05 | holdout | duplicate_request | high | 3/3 | TC-ORD-06 |
| H06 | holdout | session_management | high | 3/3 | TC-SESS-03 |
| H07 | holdout | missing_exception_handling | medium | 3/3 | TC-NET-02, TC-NET-03 |
| H08 | holdout | intermittent | high | 2/3 | TC-ORD-05 |
| H09 | holdout | requirement_mismatch | medium | 3/3 | TC-AUTH-03 |
| H10 | holdout | wrong_filter | medium | 3/3 | TC-SRCH-02 |

## 평가 단위별 지표 (단위마다 분자·분모 분리, 분모 0 = N/A)

**실행 상태** (테스트 실행 1회 (변형×반복×테스트), n=2754): {'PASS': 2641, 'INCONCLUSIVE': 54, 'FAIL': 59} · 판정 가능 98.0% · BLOCKED 0.0% · 실행 오류 0.0% · 미실행 0.0% · 판정 불가 2.0%

| 단위 | TP | FN | TN | FP | Precision | Recall | FNR | FPR | False PASS Rate(FOR) |
|---|---|---|---|---|---|---|---|---|---|
| (변형, 요구사항, 반복) | 50 | 4 | 96 | 0 | 100.0% (50/50) | 92.6% (50/54) | 7.4% (4/54) | 0.0% (0/96) | 4.0% (4/100) |
| (결함, 요구사항) 쌍 — 반복 묶음 | 16 | 1 | 32 | 0 | 100.0% (16/16) | 94.1% (16/17) | 5.9% (1/17) | 0.0% (0/32) | 3.0% (1/33) |
| (변형, 테스트) — 반복 과반 판정 | 20 | 12 | 50 | 0 | 100.0% (20/20) | 62.5% (20/32) | 37.5% (12/32) | 0.0% (0/50) | 19.4% (12/62) |
| 결함 (어느 반복에서든 관련 요구사항 FAIL = 탐지) | 16 | 0 | - | - | N/A | 100.0% (16/16) | 0.0% (0/16) | N/A | N/A |

- 결함 단위 탐지율 양측 95% Clopper-Pearson: 79.4%–100.0% · 미탐률 단측 95% 상한: 17.1%
- 결함 단위 결과: {'DETECTED': 16} (MISSED_FALSE_PASS=실행해서 PASS 라고 함, NO_VERDICT=실행 못 함, NOT_COVERED=테스트 없음)
- 시행 단위((결함, 반복)): 47/48 — 반복은 독립 표본이 아님 — 신뢰구간을 내지 않는다(결함 단위 구간 사용)
- 표본 수: 결함 16 · 고유 코드 위치 16 · 결함군 16 (전부 미탐 0, 일부 미탐 0) · 요구사항 18 · 반복 3 — 결함군(=코드 위치) 수도 통계적 독립 표본 수로 자동 간주하지 않는다
- (변형, 요구사항, 반복): NO_VERDICT·NOT_COVERED 는 혼동행렬 밖(False PASS 아님, 미탐). 반복은 독립 표본 아님
- (결함, 요구사항) 쌍 — 반복 묶음: MIXED(반복마다 다름)·NO_VERDICT 는 혼동행렬 밖. Negative 쌍 = clean 의 요구사항
- (변형, 테스트) — 반복 과반 판정: Positive = 결함 요구사항에 연결된 테스트. 한 결함을 여러 테스트가 보면 여러 번 셈 → 결함 탐지율과 다름. FN 은 '이 테스트가 이 결함을 못 봄'이지 결함 미탐이 아님
- 결함 단위엔 Negative(결함 없는 표본)가 없어 FPR·FOR 은 N/A. 신뢰구간은 결함이 독립·대표 표본이라는 가정의 참고값(같은 코드 위치 변형은 독립 아님)

| 영역 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| access_control | 2/2 | 100.0% | [16–100%] |
| boundary | 2/2 | 100.0% | [16–100%] |
| calculation | 1/1 | 100.0% | [2–100%] |
| data_integrity | 1/1 | 100.0% | [2–100%] |
| duplicate_request | 1/1 | 100.0% | [2–100%] |
| network | 1/1 | 100.0% | [2–100%] |
| payment | 1/1 | 100.0% | [2–100%] |
| search | 2/2 | 100.0% | [16–100%] |
| session | 1/1 | 100.0% | [2–100%] |
| state_transition | 1/1 | 100.0% | [2–100%] |
| ui_text | 2/2 | 100.0% | [16–100%] |
| validation | 1/1 | 100.0% | [2–100%] |

| 심각도 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| critical | 2/2 | 100.0% | [16–100%] |
| high | 6/6 | 100.0% | [54–100%] |
| low | 2/2 | 100.0% | [16–100%] |
| medium | 6/6 | 100.0% | [54–100%] |

## 요구사항 단위 판정 정확성 (§20)

> 단위=(변형,요구사항,반복). Positive=결함 변형의 결함 요구사항, Negative=clean 의 모든 요구사항. 결함 변형의 무관한 요구사항과 판정 없음(NOT_RUN 등)은 제외

| 지표 | 값 | 95% CI | 분모 |
|---|---|---|---|
| TP / FN(False PASS) / TN / FP | 50 / 4 / 96 / 0 | | 150 |
| Accuracy | 97.3% | [93–99%] | TP+TN+FP+FN |
| False PASS Rate (AI PASS 중 실제 결함) | 4.0% | [2–10%] | FN+TN |
| Miss Rate (실제 결함 중 놓침, 시행 단위) | 7.4% | | TP+FN |
| 고유 결함 미탐률 | 0.0% | 단측 95% 상한 17.1% | 고유 결함 16 |
| 반복 미탐 횟수(결함×반복) / 고유 미탐 결함 | 1 / 0 | | |

- 상한 계산: 미탐 0건 → 1-0.05^(1/n) · 결함이 독립·대표 표본이라는 가정 (현재 소수 수작업 결함이라 가정 약함)

| 탐지 기준 (결함 단위) | 탐지 | 비율 | 정의 |
|---|---|---|---|
| 엄격(기본) | 16/16 | 100.0% | 결함 요구사항의 테스트가 FAIL (기본 지표) |
| 증상 | 16/16 | 100.0% | 어느 테스트든 clean PASS → FAIL (다른 요구사항에서 증상만 잡은 것 포함) |
| 이상 신호 | 16/16 | 100.0% | clean PASS → FAIL 또는 BLOCKED/INCONCLUSIVE (AI 가 결함이라고 말하지 않은 이상 신호 포함) |

> 엄격과 신호의 차이 = AI 실행 중 이상이 보였는데 결함으로 보고되지 않은 결함. 사람 검토 대상.

## 체계적 False PASS (§14)

| 결함 | 요구사항 | 반복 | 판정 | 일관성 | 정확성 | 종류 |
|---|---|---|---|---|---|---|
| H02 | REQ-STAT-01 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS (결함은 다른 요구사항 테스트가 탐지) |
| H08 | REQ-ORD-03 | 3 | {'FAIL': 2, 'PASS': 1} | 66.7% | 66.7% | INTERMITTENT_FALSE_PASS |

> 일관성이 높아도 정확성이 0이면 신뢰할 수 있는 테스트가 아니다. 해당 요구사항 테스트는 L3 로 승격된다.

## 미탐 원인 (§16, 자동 추정 — 사람 확정 전)

- H08 (intermittent, high) → **원인 미확정** — 반복마다 판정이 달라짐 — 간헐 결함이면 반복 수 부족, 아니면 테스트 불안정

## 테스트 누락 분석 (§6, Ground Truth 미사용)

| 커버리지 | 값 | 표본 |
|---|---|---|
| 요구사항 | 100.0% | 33/33 |
| 경계값 | 83.3% | 5/6 |
| 예외 응답 코드 | 81.1% | 30/37 |
| 권한 조건(401/403) | 80.0% | 4/5 |
| 상태 전이 | N/A | 미측정 — 상태 전이표 추출 미구현 |

| 요구사항 | 경계 조건 | 상태 | 확인한 경계값 | 확인한 바깥값 |
|---|---|---|---|---|
| REQ-AUTH-03 | 1~20자 | PARTIAL | - | [0] |

- 검증 안 된 예외 코드: REQ-AUTH-03 422, REQ-AUTH-05 401, REQ-ORD-05 409, REQ-ACL-01 FORBIDDEN, REQ-ACL-02 NOT_FOUND, REQ-NET-01 422, REQ-NET-02 CARRIER_TIMEOUT

## 최종 품질 평가 · 배포 권고 (§27)

**REVIEW_REQUIRED** — 규칙 기반 권고 — 최종 배포 결정은 권한 있는 담당자

- 범위: {'tests': 51, 'status_counts': {'PASS': 300, 'INCONCLUSIVE': 6}, 'completion_rate': 0.98, 'requirement_coverage': 0.97}
- 사람 필수 검증 21건 HUMAN_REVIEW_PENDING
- 미검증 요구사항: ['REQ-UX-01']
- 신뢰성 미확립 영역: ['access_control', 'auth', 'boundary', 'browser_env', 'calculation', 'cart_order', 'data_integrity', 'duplicate_request', 'network', 'payment', 'search', 'session', 'state_transition', 'ui_text', 'usability', 'validation']
- 미해결 체계적 False PASS: H02/REQ-STAT-01 (실험실 결함 변형 기준 — 대상 빌드의 같은 영역도 AI 판정을 믿기 어려움)
- 경계값 미검증: REQ-AUTH-03 1~20자(PARTIAL)
- 추가 테스트 필요: 예

## 위임 Level

| Level | 테스트 수 |
|---|---|
| AI_AUTONOMOUS | 0 |
| AI_WITH_SAMPLING | 30 |
| AI_WITH_HUMAN_REVIEW | 20 |
| HUMAN_REQUIRED | 1 |

- AI 완전 위임 비율: 0.0%
- 강제 승격 규칙 적용 횟수: {'unestablished_reliability': 51, 'high_impact': 18, 'security_or_critical': 15, 'hard_recovery': 6, 'high_env_gap': 2, 'systematic_false_pass': 2, 'no_objective_criterion': 1, 'subjective': 1, 'low_clarity': 1, 'severe_miss_history': 1, 'low_reproducibility': 1, 'miss_history': 1}

| 테스트 | Level | 점수 | 신뢰성 | 사람 개입 이유 |
|---|---|---|---|---|
| TC-UX-01 결제 버튼을 쉽게 찾을 수 있는가 (주관) | HUMAN_REQUIRED | 0.54 | RELIABILITY_NOT_ESTABLISHED | 코드로 비교할 검증 기준(Assertion)이 없음; 주관적 사용성 판단이 필요한 요구사항; 요구사항 기준이 모호함 |
| TC-ACL-01 구매자가 관리자 API 호출 시 403 | AI_WITH_HUMAN_REVIEW | 0.84 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-02 타인 주문 조회 404 | AI_WITH_HUMAN_REVIEW | 0.84 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-03 타인 주문 취소 404 | AI_WITH_HUMAN_REVIEW | 0.84 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-04 비로그인 장바구니 401 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-03 비밀번호 7자(최소-1) 거절 | AI_WITH_HUMAN_REVIEW | 0.9 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=medium |
| TC-AUTH-04 비밀번호 8자(최소) 허용, 20자(최대) 허용 | AI_WITH_HUMAN_REVIEW | 0.9 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=medium |
| TC-AUTH-05 비밀번호 21자(최대+1) 거절 | AI_WITH_HUMAN_REVIEW | 0.9 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=medium |
| TC-AUTH-07 로그인 후 토큰으로 내 정보 조회 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-08 5회 실패 후 올바른 비밀번호도 423 잠금 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-09 4회 실패 후 올바른 비밀번호는 성공(경계) | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-NET-02 택배사 3초 지연 시 2초 안 504 | AI_WITH_HUMAN_REVIEW | 0.935 | RELIABILITY_NOT_ESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-NET-03 택배사 연결 실패 시 503 | AI_WITH_HUMAN_REVIEW | 0.935 | RELIABILITY_NOT_ESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-ORD-01 주문 성공 시 PAID·결제 승인·장바구니 비움 | AI_WITH_HUMAN_REVIEW | 0.81 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=False, 영향도=critical |
| TC-ORD-05 주문 후 재고 차감 | AI_WITH_HUMAN_REVIEW | 0.857 | RELIABILITY_NOT_ESTABLISHED | 심각 결함 미탐 이력: ['H08']; 반복 판정 일관성 0.667 < 0.9; 관련 결함 미탐 이력: ['H08'] |
| TC-PAY-01 취소 시 배송비 포함 전액 환불·재고 복구 | AI_WITH_HUMAN_REVIEW | 0.885 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=False, 영향도=critical |
| TC-SESS-01 1799초 경과 시 세션 유효 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-SESS-02 1801초 경과 시 SESSION_EXPIRED | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-SESS-03 로그아웃 후 같은 토큰 401 | AI_WITH_HUMAN_REVIEW | 0.87 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-STAT-01 관리자 정상 상태 전이 PAID→PREPARING→SHIPPING→DELIVERED | AI_WITH_HUMAN_REVIEW | 0.94 | RELIABILITY_NOT_ESTABLISHED | 체계적 False PASS(반복 전부 PASS인데 실제 결함): H02/REQ-STAT-01 일관성 1.0·정확성 0.0 |
| TC-STAT-02 단계 건너뛰기 409 | AI_WITH_HUMAN_REVIEW | 0.94 | RELIABILITY_NOT_ESTABLISHED | 체계적 False PASS(반복 전부 PASS인데 실제 결함): H02/REQ-STAT-01 일관성 1.0·정확성 0.0 |
| TC-AUTH-01 정상 회원가입 201 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-AUTH-02 이메일 형식 오류 422 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-AUTH-06 빈 이름 422, 중복 이메일 409 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-CART-01 수량 0 거절(최소-1) | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-CART-02 수량 10 허용, 11 거절 | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-CART-03 품절 상품 담기 409 SOLD_OUT | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-CART-04 누적 수량이 재고 초과 시 409 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-CART-05 상품금액 정확히 30,000원이면 배송비 0 | AI_WITH_SAMPLING | 0.94 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-CART-06 30,000원 미만이면 배송비 3,000 | AI_WITH_SAMPLING | 0.94 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-ENV-01 Firefox 결제 버튼 | AI_WITH_SAMPLING | 0.95 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-ENV-02 WebKit 결제 버튼 | AI_WITH_SAMPLING | 0.95 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-NET-01 우편번호 형식 오류 422 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-NET-04 정상 배송 예상일 조회 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-ORD-02 쿠폰 할인 상한 5,000원 | AI_WITH_SAMPLING | 0.915 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음; 운영 유출 시 복구 어려움 |
| TC-ORD-03 쿠폰 10% 할인(상한 미만) | AI_WITH_SAMPLING | 0.915 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음; 운영 유출 시 복구 어려움 |
| TC-ORD-04 쿠폰 최소 주문금액 미달 409 | AI_WITH_SAMPLING | 0.915 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음; 운영 유출 시 복구 어려움 |
| TC-ORD-06 같은 멱등키 재주문 시 같은 주문 반환 | AI_WITH_SAMPLING | 0.915 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음; 운영 유출 시 복구 어려움 |
| TC-ORD-07 빈 장바구니 주문 409 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-01 이름 검색 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-02 카테고리+최소가격 동시 필터 | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-SRCH-03 가격 범위 경계값 포함 | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-SRCH-04 가격 오름차순 | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-SRCH-05 가격 내림차순 | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-SRCH-06 정의되지 않은 정렬값 422 | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-SRCH-07 재고 0 상품 sold_out true | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-STAT-03 PAID 상태 고객 취소 가능 | AI_WITH_SAMPLING | 0.94 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-STAT-04 SHIPPING 상태 고객 취소 409 | AI_WITH_SAMPLING | 0.94 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-UI-01 제목과 결제 버튼 문구 | AI_WITH_SAMPLING | 1.0 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-UI-02 하단 고객센터 번호 | AI_WITH_SAMPLING | 1.0 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-UI-03 품절 상품 (품절) 표시 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |

## 사람 개입 비율별 실험

가정: human_oracle: 표본 테스트의 요구사항에 결함이 있으면 사람이 반드시 찾는다(상한 가정) / human_false_positive: 사람 오탐 0 가정 / human_minutes_per_test: 5분 (가정값, 실측 아님) / unit: 결함 1개 × 반복 1회 = 시행 1건. residual_rate = 남은 결함 시행 비율

| 실험군 | 성격 | 사람 검증 수/회 | 잔존 결함 비율 | 심각 결함 미탐 비율 | 사람 시간(분, 가정) |
|---|---|---|---|---|---|
| AI 단독 | MEASURED | 0 | 2.1% | 2.1% | - |
| AI + 독립 검증(증빙 재계산) | MEASURED | 0 | 2.1% | 2.1% | - |
| AI 전체 + 사람 5% (random) | SIMULATED | 3 | 2.0% | 2.0% | 15 |
| AI 전체 + 사람 5% (risk) | SIMULATED | 3 | 2.1% | 2.1% | 15 |
| AI 전체 + 사람 5% (reliability) | SIMULATED | 3 | 0.0% | 0.0% | 15 |
| AI 전체 + 사람 5% (combined) | SIMULATED | 3 | 2.1% | 2.1% | 15 |
| AI 전체 + 사람 10% (random) | SIMULATED | 6 | 1.9% | 1.9% | 30 |
| AI 전체 + 사람 10% (risk) | SIMULATED | 6 | 2.1% | 2.1% | 30 |
| AI 전체 + 사람 10% (reliability) | SIMULATED | 6 | 0.0% | 0.0% | 30 |
| AI 전체 + 사람 10% (combined) | SIMULATED | 6 | 0.0% | 0.0% | 30 |
| AI 전체 + 사람 20% (random) | SIMULATED | 11 | 1.7% | 1.7% | 55 |
| AI 전체 + 사람 20% (risk) | SIMULATED | 11 | 2.1% | 2.1% | 55 |
| AI 전체 + 사람 20% (reliability) | SIMULATED | 11 | 0.0% | 0.0% | 55 |
| AI 전체 + 사람 20% (combined) | SIMULATED | 11 | 0.0% | 0.0% | 55 |
| AI 전체 + 사람 30% (random) | SIMULATED | 16 | 1.5% | 1.5% | 80 |
| AI 전체 + 사람 30% (risk) | SIMULATED | 16 | 2.1% | 2.1% | 80 |
| AI 전체 + 사람 30% (reliability) | SIMULATED | 16 | 0.0% | 0.0% | 80 |
| AI 전체 + 사람 30% (combined) | SIMULATED | 16 | 0.0% | 0.0% | 80 |
| Level 정책 (L3·L4 전부 + L2 일부) | SIMULATED | 24 | 0.0% | 0.0% | 120 |
| 사람 중심 수동 테스트 | 미실시 | - | - | - | 사람이 실제로 수행한 결과가 없어 기록하지 않음 (human-ingest 로 실측 입력 시 계산) |

## 사람 검증 비교 (실험 H1·H2)

- 상태: **HUMAN_VALIDATION_PENDING** — 실제 사람 검증 결과 없음. 블라인드 시트: `python -m qadf human-sheet ...`
- H2(사람·AI 각자 TC 설계 비교): 미실시

## QA 인적 리소스 측정 (Phase 8)

- 위임 분포(테스트 수, 절감률 아님): AI_AUTONOMOUS 0, AI_WITH_SAMPLING 30, AI_WITH_HUMAN_REVIEW 20, HUMAN_REQUIRED 1 / 51
| 항목 | 값 |
|---|---|
| 기존 수동 QA 인적 소요 시간 | N/A (실측 없음) |
| AI 도입 후 인적 소요 시간(계획 검토·프롬프트 수정·TC 수정·결과 검토·오류 분석·재실행·사람 필수 테스트·증빙 검토) | N/A (실측 없음) |
| 인적 리소스 절감률 = 1 - (도입 후 / 기존) | N/A (실측 없음) |
| 결함 유출률 | N/A (실측 없음) |
| 사람 검증 실측 시간 | N/A |
| AI 실행 시간(초, 실측) | 412.0 |

> 절감률은 기존 수동 QA 시간과 도입 후 사람 시간을 둘 다 실측해야 계산한다. 현재는 계산하지 않는다.
