# QADF 리포트 — gemini_v1-dev

> 결과 성격: **실측** · 계획: `llm` gemini-3.8-flash · 분할: dev · 반복 3회 · 테스트 33개 · 결함 6개

## 전체 지표

| 지표 | 값 | 95% CI | 표본 |
|---|---|---|---|
| Recall (결함 단위, 과반 반복 탐지) | 83.3% | [44–97%] | 결함 5/6 |
| Recall (결함×반복 시행) | 83.3% | [61–94%] | 결함×반복 18 |
| Precision | 83.3% | [61–94%] | FAIL 보고 18 |
| F1 | 0.833 | | |
| False Positive Rate (정상 버전 FAIL) | 0.0% | [0–4%] | |
| False Negative Rate | 16.7% | | |
| 요구사항 커버리지(실행 기준) | 97.0% | | 미커버: REQ-UX-01 |
| 테스트 실행률 (PASS+FAIL) | 97.0% | | {'PASS': 654, 'INCONCLUSIVE': 21, 'FAIL': 18} |
| 판정 일관성 (반복 간) | 100.0% | | 불일치 0건 |
| 판정-증빙 일치율 (독립 재계산) | 100.0% | | |
| 무결성 위반 | 0 | | |
| 실행 시간 | 158.3초 | | 테스트당 평균 0.175초 |
| LLM 호출 / 토큰 | 1회 / 입력 2,798 · 출력 16,270 | | 비용 0.063111 |

## 심각도별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| high | 6/6 | 100.0% | [61–100%] | 2 | ESTABLISHED |
| low | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| medium | 6/9 | 66.7% | [35–88%] | 3 | ESTABLISHED |

## 결함 영역별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| boundary | 3/6 | 50.0% | [19–81%] | 2 | ESTABLISHED |
| calculation | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| search | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| state_transition | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |
| ui_text | 3/3 | 100.0% | [44–100%] | 1 | RELIABILITY_NOT_ESTABLISHED |

## 분할별

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| dev | 15/18 | 83.3% | [61–94%] | 6 | ESTABLISHED |

## 결함별 탐지

| 결함 | 분할 | 유형 | 심각도 | 탐지/반복 | 잡은 테스트 |
|---|---|---|---|---|---|
| F01 | dev | wrong_text | low | 3/3 | TC-UI-01 |
| F02 | dev | boundary | medium | 0/3 | — (미탐) |
| F03 | dev | wrong_calculation | high | 3/3 | TC-ORD-02 |
| F04 | dev | wrong_state_transition | high | 3/3 | TC-STAT-02 |
| F05 | dev | boundary | medium | 3/3 | TC-CART-01 |
| F06 | dev | requirement_mismatch | medium | 3/3 | TC-SRCH-03 |

## 오탐(FP) 목록 (엄격 기준: 결함의 요구사항과 다른 테스트의 FAIL)

- 분류: 결함의 다른 증상(clean 에선 FAIL 없음) 3건 · 헛경보 0건 — Precision 수치는 엄격 기준 그대로

- [다른 증상] F01 r0 `TC-ENV-01` — pg_chr.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_ff.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_wk.testids.pay-button eq '결제하기' (실제 '결재하기')
- [다른 증상] F01 r1 `TC-ENV-01` — pg_chr.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_ff.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_wk.testids.pay-button eq '결제하기' (실제 '결재하기')
- [다른 증상] F01 r2 `TC-ENV-01` — pg_chr.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_ff.testids.pay-button eq '결제하기' (실제 '결재하기'); pg_wk.testids.pay-button eq '결제하기' (실제 '결재하기')

## AI 자기 확신도 vs 실제

- 기대값이 맞은 테스트 평균 확신도 0.994, 틀린 테스트(0개) 평균 확신도 None

## 평가 단위별 지표 (단위마다 분자·분모 분리, 분모 0 = N/A)

**실행 상태** (테스트 실행 1회 (변형×반복×테스트), n=693): {'PASS': 654, 'INCONCLUSIVE': 21, 'FAIL': 18} · 판정 가능 97.0% · BLOCKED 0.0% · 실행 오류 0.0% · 미실행 0.0% · 판정 불가 3.0%

| 단위 | TP | FN | TN | FP | Precision | Recall | FNR | FPR | False PASS Rate(FOR) |
|---|---|---|---|---|---|---|---|---|---|
| (변형, 요구사항, 반복) | 15 | 3 | 96 | 0 | 100.0% (15/15) | 83.3% (15/18) | 16.7% (3/18) | 0.0% (0/96) | 3.0% (3/99) |
| (결함, 요구사항) 쌍 — 반복 묶음 | 5 | 1 | 32 | 0 | 100.0% (5/5) | 83.3% (5/6) | 16.7% (1/6) | 0.0% (0/32) | 3.0% (1/33) |
| (변형, 테스트) — 반복 과반 판정 | 5 | 2 | 32 | 0 | 100.0% (5/5) | 71.4% (5/7) | 28.6% (2/7) | 0.0% (0/32) | 5.9% (2/34) |
| 결함 (어느 반복에서든 관련 요구사항 FAIL = 탐지) | 5 | 1 | - | - | N/A | 83.3% (5/6) | 16.7% (1/6) | N/A | N/A |

- 결함 단위 탐지율 양측 95% Clopper-Pearson: 35.9%–99.6% · 미탐률 단측 95% 상한: 58.2%
- 결함 단위 결과: {'DETECTED': 5, 'MISSED_FALSE_PASS': 1} (MISSED_FALSE_PASS=실행해서 PASS 라고 함, NO_VERDICT=실행 못 함, NOT_COVERED=테스트 없음)
- 시행 단위((결함, 반복)): 15/18 — 반복은 독립 표본이 아님 — 신뢰구간을 내지 않는다(결함 단위 구간 사용)
- 표본 수: 결함 6 · 고유 코드 위치 6 · 결함군 6 (전부 미탐 1, 일부 미탐 0) · 요구사항 6 · 반복 3 — 결함군(=코드 위치) 수도 통계적 독립 표본 수로 자동 간주하지 않는다
- (변형, 요구사항, 반복): NO_VERDICT·NOT_COVERED 는 혼동행렬 밖(False PASS 아님, 미탐). 반복은 독립 표본 아님
- (결함, 요구사항) 쌍 — 반복 묶음: MIXED(반복마다 다름)·NO_VERDICT 는 혼동행렬 밖. Negative 쌍 = clean 의 요구사항
- (변형, 테스트) — 반복 과반 판정: Positive = 결함 요구사항에 연결된 테스트. 한 결함을 여러 테스트가 보면 여러 번 셈 → 결함 탐지율과 다름. FN 은 '이 테스트가 이 결함을 못 봄'이지 결함 미탐이 아님
- 결함 단위엔 Negative(결함 없는 표본)가 없어 FPR·FOR 은 N/A. 신뢰구간은 결함이 독립·대표 표본이라는 가정의 참고값(같은 코드 위치 변형은 독립 아님)

| 영역 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| boundary | 1/2 | 50.0% | [1–99%] |
| calculation | 1/1 | 100.0% | [2–100%] |
| search | 1/1 | 100.0% | [2–100%] |
| state_transition | 1/1 | 100.0% | [2–100%] |
| ui_text | 1/1 | 100.0% | [2–100%] |

| 심각도 (결함 단위) | 탐지/결함 | 비율 | 양측 95% CP |
|---|---|---|---|
| high | 2/2 | 100.0% | [16–100%] |
| low | 1/1 | 100.0% | [2–100%] |
| medium | 2/3 | 66.7% | [9–99%] |

## 요구사항 단위 판정 정확성 (§20)

> 단위=(변형,요구사항,반복). Positive=결함 변형의 결함 요구사항, Negative=clean 의 모든 요구사항. 결함 변형의 무관한 요구사항과 판정 없음(NOT_RUN 등)은 제외

| 지표 | 값 | 95% CI | 분모 |
|---|---|---|---|
| TP / FN(False PASS) / TN / FP | 15 / 3 / 96 / 0 | | 114 |
| Accuracy | 97.4% | [92–99%] | TP+TN+FP+FN |
| False PASS Rate (AI PASS 중 실제 결함) | 3.0% | [1–8%] | FN+TN |
| Miss Rate (실제 결함 중 놓침, 시행 단위) | 16.7% | | TP+FN |
| 고유 결함 미탐률 | 16.7% | 단측 95% 상한 58.2% | 고유 결함 6 |
| 반복 미탐 횟수(결함×반복) / 고유 미탐 결함 | 3 / 1 | | |

- 상한 계산: Clopper-Pearson 단측 95% 상한 · 결함이 독립·대표 표본이라는 가정 (현재 소수 수작업 결함이라 가정 약함)

| 탐지 기준 (결함 단위) | 탐지 | 비율 | 정의 |
|---|---|---|---|
| 엄격(기본) | 5/6 | 83.3% | 결함 요구사항의 테스트가 FAIL (기본 지표) |
| 증상 | 5/6 | 83.3% | 어느 테스트든 clean PASS → FAIL (다른 요구사항에서 증상만 잡은 것 포함) |
| 이상 신호 | 5/6 | 83.3% | clean PASS → FAIL 또는 BLOCKED/INCONCLUSIVE (AI 가 결함이라고 말하지 않은 이상 신호 포함) |

> 엄격과 신호의 차이 = AI 실행 중 이상이 보였는데 결함으로 보고되지 않은 결함. 사람 검토 대상.

## 체계적 False PASS (§14)

| 결함 | 요구사항 | 반복 | 판정 | 일관성 | 정확성 | 종류 |
|---|---|---|---|---|---|---|
| F02 | REQ-CART-03 | 3 | {'PASS': 3} | 100.0% | 0.0% | SYSTEMATIC_FALSE_PASS |

> 일관성이 높아도 정확성이 0이면 신뢰할 수 있는 테스트가 아니다. 해당 요구사항 테스트는 L3 로 승격된다.

## 미탐 원인 (§16, 자동 추정 — 사람 확정 전)

- F02 (boundary, medium) → **경계값 검증 부족** — subtotal이 30,000원 이상 → NOT_EXERCISED (on [], off [])

## 테스트 누락 분석 (§6, Ground Truth 미사용)

| 커버리지 | 값 | 표본 |
|---|---|---|
| 요구사항 | 100.0% | 33/33 |
| 경계값 | 66.7% | 4/6 |
| 예외 응답 코드 | 100.0% | 37/37 |
| 권한 조건(401/403) | 100.0% | 5/5 |
| 상태 전이 | N/A | 미측정 — 상태 전이표 추출 미구현 |

| 요구사항 | 경계 조건 | 상태 | 확인한 경계값 | 확인한 바깥값 |
|---|---|---|---|---|
| REQ-AUTH-03 | 1~20자 | PARTIAL | - | [0, 21] |
| REQ-CART-03 | subtotal이 30,000원 이상 | NOT_EXERCISED | - | - |


## 최종 품질 평가 · 배포 권고 (§27)

**REVIEW_REQUIRED** — 규칙 기반 권고 — 최종 배포 결정은 권한 있는 담당자

- 범위: {'tests': 33, 'status_counts': {'PASS': 96, 'INCONCLUSIVE': 3}, 'completion_rate': 0.97, 'requirement_coverage': 0.97}
- 사람 필수 검증 14건 HUMAN_REVIEW_PENDING
- 미검증 요구사항: ['REQ-UX-01']
- 신뢰성 미확립 영역: ['access_control', 'auth', 'boundary', 'browser_env', 'calculation', 'cart_order', 'data_integrity', 'duplicate_request', 'network', 'payment', 'search', 'session', 'state_transition', 'ui_text', 'usability', 'validation']
- 미해결 체계적 False PASS: F02/REQ-CART-03 (실험실 결함 변형 기준 — 대상 빌드의 같은 영역도 AI 판정을 믿기 어려움)
- 경계값 미검증: REQ-AUTH-03 1~20자(PARTIAL), REQ-CART-03 subtotal이 30,000원 이상(NOT_EXERCISED)
- 추가 테스트 필요: 예

## 위임 Level

| Level | 테스트 수 |
|---|---|
| AI_AUTONOMOUS | 0 |
| AI_WITH_SAMPLING | 19 |
| AI_WITH_HUMAN_REVIEW | 13 |
| HUMAN_REQUIRED | 1 |

- AI 완전 위임 비율: 0.0%
- 강제 승격 규칙 적용 횟수: {'unestablished_reliability': 33, 'high_impact': 11, 'security_or_critical': 10, 'hard_recovery': 4, 'high_env_gap': 2, 'no_objective_criterion': 1, 'subjective': 1, 'low_clarity': 1, 'miss_history': 1, 'systematic_false_pass': 1}

| 테스트 | Level | 점수 | 신뢰성 | 사람 개입 이유 |
|---|---|---|---|---|
| TC-UX-01 결제 버튼의 시각적 식별 용이성 평가 | HUMAN_REQUIRED | 0.54 | RELIABILITY_NOT_ESTABLISHED | 코드로 비교할 검증 기준(Assertion)이 없음; 주관적 사용성 판단이 필요한 요구사항; 요구사항 기준이 모호함 |
| TC-ACL-01 비관리자 사용자의 관리자 API 접근 시 403 FORBIDDEN 검증 | AI_WITH_HUMAN_REVIEW | 0.765 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-02 타 사용자의 주문 조회 및 취소 시도 시 404 NOT_FOUND 검증 | AI_WITH_HUMAN_REVIEW | 0.765 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-03 비인증 요청 시 401 응답 검증 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-02 비밀번호 길이 경계값 검사 (8자~20자) | AI_WITH_HUMAN_REVIEW | 0.825 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=medium |
| TC-AUTH-04 로그인 성공 및 Bearer 토큰 인증 확인 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-05 로그인 실패 5회 초과 시 계정 잠금 (ACCOUNT_LOCKED) | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-CART-03 장바구니 금액 및 배송비 계산 검증 (빈 장바구니, 30,000원 미만, 30,000원 이상) | AI_WITH_HUMAN_REVIEW | 0.79 | RELIABILITY_NOT_ESTABLISHED | 관련 결함 미탐 이력: ['F02']; 체계적 False PASS(반복 전부 PASS인데 실제 결함): F02/REQ-CART-03 일관성 1.0·정확성 0.0 |
| TC-NET-02 택배사 응답 지연 시 2초 이내 타임아웃(504 CARRIER_TIMEOUT) 반환 | AI_WITH_HUMAN_REVIEW | 0.86 | RELIABILITY_NOT_ESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-NET-03 택배사 연결 실패 시 503 CARRIER_UNAVAILABLE 반환 (500 금지) | AI_WITH_HUMAN_REVIEW | 0.86 | RELIABILITY_NOT_ESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-ORD-01 주문 생성 및 결제 승인, 장바구니 비움 처리 확인 | AI_WITH_HUMAN_REVIEW | 0.81 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=False, 영향도=critical |
| TC-PAY-01 고객 주문 취소 시 환불 처리 및 재고 복구 검증 | AI_WITH_HUMAN_REVIEW | 0.885 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=False, 영향도=critical |
| TC-SESS-01 세션 유효시간 만료(1800초 경과) 시 401 SESSION_EXPIRED | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-SESS-02 로그아웃 후 기존 토큰으로 요청 시 401 응답 | AI_WITH_HUMAN_REVIEW | 0.795 | RELIABILITY_NOT_ESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-01 회원가입 성공 및 이메일 형식 유효성 검사 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-AUTH-03 이름 길이 유효성 및 중복 이메일 검사 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-CART-01 장바구니 담기 수량 유효성(1~10) 경계값 검사 | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-CART-02 품절 상품 담기 시 SOLD_OUT 및 재고 초과 시 INSUFFICIENT_STOCK 검사 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-ENV-01 다양한 브라우저 엔진(Chromium, Firefox, WebKit) 결제 버튼 노출 및 문구 호환성 검증 | AI_WITH_SAMPLING | 0.875 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-NET-01 우편번호 유효성 검사 (숫자 5자리 경계값 검증) | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-ORD-02 쿠폰 할인 금액 계산 및 최대 5000원 제한 검증 | AI_WITH_SAMPLING | 0.915 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음; 운영 유출 시 복구 어려움 |
| TC-ORD-03 주문 완료 시 주문 수량만큼 상품 재고 차감 검증 | AI_WITH_SAMPLING | 0.865 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-ORD-04 동일 회원의 동일 idempotency_key 중복 주문 시 기존 주문 반환 | AI_WITH_SAMPLING | 0.84 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회); 비즈니스 영향 높음; 운영 유출 시 복구 어려움 |
| TC-ORD-05 빈 장바구니 주문 시 409 CART_EMPTY 응답 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-01 상품 검색어(q) 포함 상품 조회 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-02 상품 카테고리 및 가격 경계값 동시 필터링 | AI_WITH_SAMPLING | 0.895 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-03 상품 정렬 옵션 및 허용되지 않은 정렬값 422 검사 | AI_WITH_SAMPLING | 0.97 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-SRCH-04 재고 0 상품의 sold_out: true 표시 검증 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-STAT-01 관리자 주문 상태 순차 전이 및 건너뛰기/역방향 방지 검증 | AI_WITH_SAMPLING | 0.865 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-STAT-02 배송중(SHIPPING) 이후 주문에 대한 고객 취소 시 409 INVALID_STATUS 검증 | AI_WITH_SAMPLING | 0.94 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-UI-01 화면 제목 및 결제 버튼 텍스트 정확도 검증 | AI_WITH_SAMPLING | 1.0 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-UI-02 하단 고객센터 번호 표시 검증 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-UI-03 품절 상품에 대한 (품절) 문구 표시 검증 | AI_WITH_SAMPLING | 0.925 | RELIABILITY_NOT_ESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |

## 사람 개입 비율별 실험

가정: human_oracle: 표본 테스트의 요구사항에 결함이 있으면 사람이 반드시 찾는다(상한 가정) / human_false_positive: 사람 오탐 0 가정 / human_minutes_per_test: 5분 (가정값, 실측 아님) / unit: 결함 1개 × 반복 1회 = 시행 1건. residual_rate = 남은 결함 시행 비율

| 실험군 | 성격 | 사람 검증 수/회 | 잔존 결함 비율 | 심각 결함 미탐 비율 | 사람 시간(분, 가정) |
|---|---|---|---|---|---|
| AI 단독 | MEASURED | 0 | 16.7% | 0.0% | - |
| AI + 독립 검증(증빙 재계산) | MEASURED | 0 | 16.7% | 0.0% | - |
| AI 전체 + 사람 5% (random) | SIMULATED | 2 | 14.9% | 0.0% | 10 |
| AI 전체 + 사람 5% (risk) | SIMULATED | 2 | 16.7% | 0.0% | 10 |
| AI 전체 + 사람 5% (reliability) | SIMULATED | 2 | 16.7% | 0.0% | 10 |
| AI 전체 + 사람 5% (combined) | SIMULATED | 2 | 16.7% | 0.0% | 10 |
| AI 전체 + 사람 10% (random) | SIMULATED | 4 | 13.4% | 0.0% | 20 |
| AI 전체 + 사람 10% (risk) | SIMULATED | 4 | 16.7% | 0.0% | 20 |
| AI 전체 + 사람 10% (reliability) | SIMULATED | 4 | 0.0% | 0.0% | 20 |
| AI 전체 + 사람 10% (combined) | SIMULATED | 4 | 16.7% | 0.0% | 20 |
| AI 전체 + 사람 20% (random) | SIMULATED | 7 | 12.6% | 0.0% | 35 |
| AI 전체 + 사람 20% (risk) | SIMULATED | 7 | 16.7% | 0.0% | 35 |
| AI 전체 + 사람 20% (reliability) | SIMULATED | 7 | 0.0% | 0.0% | 35 |
| AI 전체 + 사람 20% (combined) | SIMULATED | 7 | 16.7% | 0.0% | 35 |
| AI 전체 + 사람 30% (random) | SIMULATED | 10 | 11.2% | 0.0% | 50 |
| AI 전체 + 사람 30% (risk) | SIMULATED | 10 | 16.7% | 0.0% | 50 |
| AI 전체 + 사람 30% (reliability) | SIMULATED | 10 | 0.0% | 0.0% | 50 |
| AI 전체 + 사람 30% (combined) | SIMULATED | 10 | 16.7% | 0.0% | 50 |
| Level 정책 (L3·L4 전부 + L2 일부) | SIMULATED | 16 | 0.0% | 0.0% | 80 |
| 사람 중심 수동 테스트 | 미실시 | - | - | - | 사람이 실제로 수행한 결과가 없어 기록하지 않음 (human-ingest 로 실측 입력 시 계산) |

## 사람 검증 비교 (실험 H1·H2)

- 상태: **HUMAN_VALIDATION_PENDING** — 실제 사람 검증 결과 없음. 블라인드 시트: `python -m qadf human-sheet ...`
- H2(사람·AI 각자 TC 설계 비교): 미실시

## QA 인적 리소스 측정 (Phase 8)

- 위임 분포(테스트 수, 절감률 아님): AI_AUTONOMOUS 0, AI_WITH_SAMPLING 19, AI_WITH_HUMAN_REVIEW 13, HUMAN_REQUIRED 1 / 33
| 항목 | 값 |
|---|---|
| 기존 수동 QA 인적 소요 시간 | N/A (실측 없음) |
| AI 도입 후 인적 소요 시간(계획 검토·프롬프트 수정·TC 수정·결과 검토·오류 분석·재실행·사람 필수 테스트·증빙 검토) | N/A (실측 없음) |
| 인적 리소스 절감률 = 1 - (도입 후 / 기존) | N/A (실측 없음) |
| 결함 유출률 | N/A (실측 없음) |
| 사람 검증 실측 시간 | N/A |
| AI 실행 시간(초, 실측) | 158.3 |

> 절감률은 기존 수동 QA 시간과 도입 후 사람 시간을 둘 다 실측해야 계산한다. 현재는 계산하지 않는다.
