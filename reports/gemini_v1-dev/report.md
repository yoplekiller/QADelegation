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
| low | 3/3 | 100.0% | [44–100%] | 1 | UNESTABLISHED |
| medium | 6/9 | 66.7% | [35–88%] | 3 | ESTABLISHED |

## 결함 영역별 탐지율

| 구분 | 탐지/시행 | Recall | 95% CI | 결함 종류 수 | 신뢰성 |
|---|---|---|---|---|---|
| boundary | 3/6 | 50.0% | [19–81%] | 2 | ESTABLISHED |
| calculation | 3/3 | 100.0% | [44–100%] | 1 | UNESTABLISHED |
| search | 3/3 | 100.0% | [44–100%] | 1 | UNESTABLISHED |
| state_transition | 3/3 | 100.0% | [44–100%] | 1 | UNESTABLISHED |
| ui_text | 3/3 | 100.0% | [44–100%] | 1 | UNESTABLISHED |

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

## 위임 Level

| Level | 테스트 수 |
|---|---|
| AI_AUTONOMOUS | 0 |
| AI_WITH_SAMPLING | 20 |
| AI_WITH_HUMAN_REVIEW | 12 |
| HUMAN_REQUIRED | 1 |

- AI 완전 위임 비율: 0.0%
- 강제 승격 규칙 적용 횟수: {'unestablished_reliability': 33, 'high_impact': 11, 'security_or_critical': 10, 'hard_recovery': 4, 'high_env_gap': 2, 'no_objective_criterion': 1, 'subjective': 1, 'low_clarity': 1}

| 테스트 | Level | 점수 | 신뢰성 | 사람 개입 이유 |
|---|---|---|---|---|
| TC-UX-01 결제 버튼의 시각적 식별 용이성 평가 | HUMAN_REQUIRED | 0.54 | UNESTABLISHED | 코드로 비교할 검증 기준(Assertion)이 없음; 주관적 사용성 판단이 필요한 요구사항; 요구사항 기준이 모호함 |
| TC-ACL-01 비관리자 사용자의 관리자 API 접근 시 403 FORBIDDEN 검증 | AI_WITH_HUMAN_REVIEW | 0.765 | UNESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-02 타 사용자의 주문 조회 및 취소 시도 시 404 NOT_FOUND 검증 | AI_WITH_HUMAN_REVIEW | 0.765 | UNESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-03 비인증 요청 시 401 응답 검증 | AI_WITH_HUMAN_REVIEW | 0.795 | UNESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-02 비밀번호 길이 경계값 검사 (8자~20자) | AI_WITH_HUMAN_REVIEW | 0.825 | UNESTABLISHED | 보안 관련=True, 영향도=medium |
| TC-AUTH-04 로그인 성공 및 Bearer 토큰 인증 확인 | AI_WITH_HUMAN_REVIEW | 0.795 | UNESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-05 로그인 실패 5회 초과 시 계정 잠금 (ACCOUNT_LOCKED) | AI_WITH_HUMAN_REVIEW | 0.795 | UNESTABLISHED | 보안 관련=True, 영향도=high |
| TC-NET-02 택배사 응답 지연 시 2초 이내 타임아웃(504 CARRIER_TIMEOUT) 반환 | AI_WITH_HUMAN_REVIEW | 0.86 | UNESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-NET-03 택배사 연결 실패 시 503 CARRIER_UNAVAILABLE 반환 (500 금지) | AI_WITH_HUMAN_REVIEW | 0.86 | UNESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-ORD-01 주문 생성 및 결제 승인, 장바구니 비움 처리 확인 | AI_WITH_HUMAN_REVIEW | 0.81 | UNESTABLISHED | 보안 관련=False, 영향도=critical |
| TC-PAY-01 고객 주문 취소 시 환불 처리 및 재고 복구 검증 | AI_WITH_HUMAN_REVIEW | 0.885 | UNESTABLISHED | 보안 관련=False, 영향도=critical |
| TC-SESS-01 세션 유효시간 만료(1800초 경과) 시 401 SESSION_EXPIRED | AI_WITH_HUMAN_REVIEW | 0.795 | UNESTABLISHED | 보안 관련=True, 영향도=high |
| TC-SESS-02 로그아웃 후 기존 토큰으로 요청 시 401 응답 | AI_WITH_HUMAN_REVIEW | 0.795 | UNESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-01 회원가입 성공 및 이메일 형식 유효성 검사 | AI_WITH_SAMPLING | 0.895 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-AUTH-03 이름 길이 유효성 및 중복 이메일 검사 | AI_WITH_SAMPLING | 0.895 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-CART-01 장바구니 담기 수량 유효성(1~10) 경계값 검사 | AI_WITH_SAMPLING | 0.97 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-CART-02 품절 상품 담기 시 SOLD_OUT 및 재고 초과 시 INSUFFICIENT_STOCK 검사 | AI_WITH_SAMPLING | 0.895 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-CART-03 장바구니 금액 및 배송비 계산 검증 (빈 장바구니, 30,000원 미만, 30,000원 이상) | AI_WITH_SAMPLING | 0.79 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-ENV-01 다양한 브라우저 엔진(Chromium, Firefox, WebKit) 결제 버튼 노출 및 문구 호환성 검증 | AI_WITH_SAMPLING | 0.875 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-NET-01 우편번호 유효성 검사 (숫자 5자리 경계값 검증) | AI_WITH_SAMPLING | 0.925 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-ORD-02 쿠폰 할인 금액 계산 및 최대 5000원 제한 검증 | AI_WITH_SAMPLING | 0.915 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음; 운영 유출 시 복구 어려움 |
| TC-ORD-03 주문 완료 시 주문 수량만큼 상품 재고 차감 검증 | AI_WITH_SAMPLING | 0.865 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-ORD-04 동일 회원의 동일 idempotency_key 중복 주문 시 기존 주문 반환 | AI_WITH_SAMPLING | 0.84 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회); 비즈니스 영향 높음; 운영 유출 시 복구 어려움 |
| TC-ORD-05 빈 장바구니 주문 시 409 CART_EMPTY 응답 | AI_WITH_SAMPLING | 0.925 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-01 상품 검색어(q) 포함 상품 조회 | AI_WITH_SAMPLING | 0.895 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-02 상품 카테고리 및 가격 경계값 동시 필터링 | AI_WITH_SAMPLING | 0.895 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-03 상품 정렬 옵션 및 허용되지 않은 정렬값 422 검사 | AI_WITH_SAMPLING | 0.97 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-SRCH-04 재고 0 상품의 sold_out: true 표시 검증 | AI_WITH_SAMPLING | 0.925 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-STAT-01 관리자 주문 상태 순차 전이 및 건너뛰기/역방향 방지 검증 | AI_WITH_SAMPLING | 0.865 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-STAT-02 배송중(SHIPPING) 이후 주문에 대한 고객 취소 시 409 INVALID_STATUS 검증 | AI_WITH_SAMPLING | 0.94 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-UI-01 화면 제목 및 결제 버튼 텍스트 정확도 검증 | AI_WITH_SAMPLING | 1.0 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-UI-02 하단 고객센터 번호 표시 검증 | AI_WITH_SAMPLING | 0.925 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-UI-03 품절 상품에 대한 (품절) 문구 표시 검증 | AI_WITH_SAMPLING | 0.925 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |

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
| Level 정책 (L3·L4 전부 + L2 일부) | SIMULATED | 15 | 0.0% | 0.0% | 75 |
| 사람 중심 수동 테스트 | 미실시 | - | - | - | 사람이 실제로 수행한 결과가 없어 기록하지 않음 (human-ingest 로 실측 입력 시 계산) |
