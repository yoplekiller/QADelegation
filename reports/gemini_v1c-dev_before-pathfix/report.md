# QADF 리포트 — gemini_v1c-dev

> 결과 성격: **실측** · 계획: `llm` gemini-3.8-flash · 분할: dev · 반복 3회 · 테스트 32개 · 결함 6개

## 전체 지표

| 지표 | 값 | 95% CI | 표본 |
|---|---|---|---|
| Recall (결함 단위, 과반 반복 탐지) | 83.3% | [44–97%] | 결함 5/6 |
| Recall (결함×반복 시행) | 83.3% | [61–94%] | 결함×반복 18 |
| Precision | 14.7% | [9–23%] | FAIL 보고 102 |
| F1 | 0.25 | | |
| False Positive Rate (정상 버전 FAIL) | 12.5% | [7–21%] | |
| False Negative Rate | 16.7% | | |
| 요구사항 커버리지(실행 기준) | 97.0% | | 미커버: REQ-UX-01 |
| 테스트 실행률 (PASS+FAIL) | 100.0% | | {'PASS': 570, 'FAIL': 102} |
| 판정 일관성 (반복 간) | 100.0% | | 불일치 0건 |
| 판정-증빙 일치율 (독립 재계산) | 100.0% | | |
| 무결성 위반 | 0 | | |
| 실행 시간 | 156.2초 | | 테스트당 평균 0.176초 |
| LLM 호출 / 토큰 | 1회 / 입력 2,798 · 출력 13,273 | | 비용 0.051872 |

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

- 분류: 결함의 다른 증상(clean 에선 FAIL 없음) 3건 · 헛경보 84건 — Precision 수치는 엄격 기준 그대로

- [헛경보] clean r0 `TC-SRCH-04` — r.json.items[0].id eq 6 (실제 '<없음>'); r.json.items[0].sold_out eq True (실제 '<없음>')
- [헛경보] clean r0 `TC-ORD-03` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [헛경보] clean r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] clean r0 `TC-PAY-01` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [헛경보] clean r1 `TC-SRCH-04` — r.json.items[0].id eq 6 (실제 '<없음>'); r.json.items[0].sold_out eq True (실제 '<없음>')
- [헛경보] clean r1 `TC-ORD-03` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [헛경보] clean r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] clean r1 `TC-PAY-01` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [헛경보] clean r2 `TC-SRCH-04` — r.json.items[0].id eq 6 (실제 '<없음>'); r.json.items[0].sold_out eq True (실제 '<없음>')
- [헛경보] clean r2 `TC-ORD-03` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [헛경보] clean r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] clean r2 `TC-PAY-01` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [헛경보] F01 r0 `TC-SRCH-04` — r.json.items[0].id eq 6 (실제 '<없음>'); r.json.items[0].sold_out eq True (실제 '<없음>')
- [헛경보] F01 r0 `TC-ORD-03` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [헛경보] F01 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F01 r0 `TC-PAY-01` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [다른 증상] F01 r0 `TC-ENV-01` — chrome_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); firefox_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); webkit_pg.testids.pay-button eq '결제하기' (실제 '결재하기')
- [헛경보] F01 r1 `TC-SRCH-04` — r.json.items[0].id eq 6 (실제 '<없음>'); r.json.items[0].sold_out eq True (실제 '<없음>')
- [헛경보] F01 r1 `TC-ORD-03` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [헛경보] F01 r1 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F01 r1 `TC-PAY-01` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [다른 증상] F01 r1 `TC-ENV-01` — chrome_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); firefox_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); webkit_pg.testids.pay-button eq '결제하기' (실제 '결재하기')
- [헛경보] F01 r2 `TC-SRCH-04` — r.json.items[0].id eq 6 (실제 '<없음>'); r.json.items[0].sold_out eq True (실제 '<없음>')
- [헛경보] F01 r2 `TC-ORD-03` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [헛경보] F01 r2 `TC-ORD-04` — ord2.status eq 200 (실제 201)
- [헛경보] F01 r2 `TC-PAY-01` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [다른 증상] F01 r2 `TC-ENV-01` — chrome_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); firefox_pg.testids.pay-button eq '결제하기' (실제 '결재하기'); webkit_pg.testids.pay-button eq '결제하기' (실제 '결재하기')
- [헛경보] F02 r0 `TC-SRCH-04` — r.json.items[0].id eq 6 (실제 '<없음>'); r.json.items[0].sold_out eq True (실제 '<없음>')
- [헛경보] F02 r0 `TC-ORD-03` — p.json.items[0].stock eq 10 (실제 '<없음>')
- [헛경보] F02 r0 `TC-ORD-04` — ord2.status eq 200 (실제 201)

## AI 자기 확신도 vs 실제

- 기대값이 맞은 테스트 평균 확신도 1.0, 틀린 테스트(4개) 평균 확신도 1.0

## 위임 Level

| Level | 테스트 수 |
|---|---|
| AI_AUTONOMOUS | 0 |
| AI_WITH_SAMPLING | 17 |
| AI_WITH_HUMAN_REVIEW | 15 |
| HUMAN_REQUIRED | 0 |

- AI 완전 위임 비율: 0.0%
- 강제 승격 규칙 적용 횟수: {'unestablished_reliability': 32, 'high_impact': 11, 'security_or_critical': 10, 'hard_recovery': 4, 'false_positive_in_clean': 4, 'high_env_gap': 2}

| 테스트 | Level | 점수 | 신뢰성 | 사람 개입 이유 |
|---|---|---|---|---|
| TC-ACL-01 일반 회원의 관리자 API 호출 시 403 FORBIDDEN 검증 | AI_WITH_HUMAN_REVIEW | 0.765 | UNESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-02 타인의 주문 조회/취소 시 404 NOT_FOUND 검증 | AI_WITH_HUMAN_REVIEW | 0.765 | UNESTABLISHED | 보안 관련=True, 영향도=critical |
| TC-ACL-03 비로그인 상태 요청 시 401 오류 검증 | AI_WITH_HUMAN_REVIEW | 0.795 | UNESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-02 회원가입 비밀번호 길이 경계값 검사 (7자, 21자 위반) | AI_WITH_HUMAN_REVIEW | 0.825 | UNESTABLISHED | 보안 관련=True, 영향도=medium |
| TC-AUTH-04 로그인 성공 및 토큰 발급 확인 | AI_WITH_HUMAN_REVIEW | 0.795 | UNESTABLISHED | 보안 관련=True, 영향도=high |
| TC-AUTH-05 로그인 5회 연속 실패 시 계정 잠금(423) 검증 | AI_WITH_HUMAN_REVIEW | 0.795 | UNESTABLISHED | 보안 관련=True, 영향도=high |
| TC-NET-02 택배사 응답 1.5초 초과 시 2초 이내 504 CARRIER_TIMEOUT 반환 검증 | AI_WITH_HUMAN_REVIEW | 0.86 | UNESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-NET-03 택배사 연결 실패 시 503 CARRIER_UNAVAILABLE 반환 검증 | AI_WITH_HUMAN_REVIEW | 0.86 | UNESTABLISHED | 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| TC-ORD-01 주문 생성 성공, 결제 승인 상태 및 장바구니 비우기 확인 | AI_WITH_HUMAN_REVIEW | 0.81 | UNESTABLISHED | 보안 관련=False, 영향도=critical |
| TC-ORD-03 주문 완료 후 재고 차감 검증 | AI_WITH_HUMAN_REVIEW | 0.865 | UNESTABLISHED | 정상 버전에서 FAIL — 기대값 또는 테스트 자체 의심 |
| TC-ORD-04 동일 멱등키(idempotency_key) 재주문 시 기존 주문 반환 검증 | AI_WITH_HUMAN_REVIEW | 0.84 | UNESTABLISHED | 정상 버전에서 FAIL — 기대값 또는 테스트 자체 의심 |
| TC-PAY-01 주문 취소 시 환불 처리 및 재고 복구 검증 | AI_WITH_HUMAN_REVIEW | 0.81 | UNESTABLISHED | 보안 관련=False, 영향도=critical; 정상 버전에서 FAIL — 기대값 또는 테스트 자체 의심 |
| TC-SESS-01 세션 유효시간 1800초 경과 후 세션 만료 검증 | AI_WITH_HUMAN_REVIEW | 0.795 | UNESTABLISHED | 보안 관련=True, 영향도=high |
| TC-SESS-02 로그아웃 후 동일 토큰 사용 시 인증 실패 검증 | AI_WITH_HUMAN_REVIEW | 0.795 | UNESTABLISHED | 보안 관련=True, 영향도=high |
| TC-SRCH-04 재고 0 상품의 sold_out 필드 확인 | AI_WITH_HUMAN_REVIEW | 0.925 | UNESTABLISHED | 정상 버전에서 FAIL — 기대값 또는 테스트 자체 의심 |
| TC-AUTH-01 회원가입 성공 및 이메일 형식 유효성 검사 | AI_WITH_SAMPLING | 0.895 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-AUTH-03 회원가입 이름 길이 유효성 검사 및 이메일 중복 검증 | AI_WITH_SAMPLING | 0.895 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-CART-01 장바구니 담기 수량 경계값 검사 (0개, 11개) | AI_WITH_SAMPLING | 0.97 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-CART-02 품절 상품 및 재고 초과 장바구니 담기 오류 검증 | AI_WITH_SAMPLING | 0.895 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-CART-03 장바구니 subtotal, 배송비 경계값(30,000원 기준), total 계산 검증 | AI_WITH_SAMPLING | 0.79 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-ENV-01 다양한 브라우저 엔진에서 결제 버튼 노출 및 문구 일치 검증 | AI_WITH_SAMPLING | 0.875 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-NET-01 배송비 견적 우편번호(zip) 5자리 숫자 유효성 검사 | AI_WITH_SAMPLING | 0.925 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-ORD-02 쿠폰 할인 계산 및 최대 할인 한도 검증 | AI_WITH_SAMPLING | 0.915 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음; 운영 유출 시 복구 어려움 |
| TC-ORD-05 빈 장바구니 주문 시 409 CART_EMPTY 오류 검증 | AI_WITH_SAMPLING | 0.925 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-01 상품 검색어(q) 필터링 검증 | AI_WITH_SAMPLING | 0.895 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-02 카테고리 및 가격 경계값 다중 조건 필터링 검증 | AI_WITH_SAMPLING | 0.895 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-SRCH-03 상품 정렬 옵션 및 비정상 파라미터 유효성 검사 | AI_WITH_SAMPLING | 0.97 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-STAT-01 주문 상태 단계별 정상 전이 및 전이 규칙 위반 검증 | AI_WITH_SAMPLING | 0.865 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-STAT-02 고객 주문 취소 가능 상태 및 불가 상태(SHIPPING 이후) 검증 | AI_WITH_SAMPLING | 0.94 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회); 비즈니스 영향 높음 |
| TC-UI-01 화면 제목 및 결제 버튼 텍스트 확인 | AI_WITH_SAMPLING | 1.0 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 1종·반복 3회 (기준 2종·3회) |
| TC-UI-02 화면 하단 고객센터 번호 표시 확인 | AI_WITH_SAMPLING | 0.925 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |
| TC-UI-03 품절 상품 옆 (품절) 문구 표시 확인 | AI_WITH_SAMPLING | 0.925 | UNESTABLISHED | 신뢰성 미확립: 관련 결함 0종·반복 0회 (기준 2종·3회) |

## 사람 개입 비율별 실험

가정: human_oracle: 표본 테스트의 요구사항에 결함이 있으면 사람이 반드시 찾는다(상한 가정) / human_false_positive: 사람 오탐 0 가정 / human_minutes_per_test: 5분 (가정값, 실측 아님) / unit: 결함 1개 × 반복 1회 = 시행 1건. residual_rate = 남은 결함 시행 비율

| 실험군 | 성격 | 사람 검증 수/회 | 잔존 결함 비율 | 심각 결함 미탐 비율 | 사람 시간(분, 가정) |
|---|---|---|---|---|---|
| AI 단독 | MEASURED | 0 | 16.7% | 0.0% | - |
| AI + 독립 검증(증빙 재계산) | MEASURED | 0 | 16.7% | 0.0% | - |
| AI 전체 + 사람 5% (random) | SIMULATED | 2 | 15.3% | 0.0% | 10 |
| AI 전체 + 사람 5% (risk) | SIMULATED | 2 | 16.7% | 0.0% | 10 |
| AI 전체 + 사람 5% (reliability) | SIMULATED | 2 | 16.7% | 0.0% | 10 |
| AI 전체 + 사람 5% (combined) | SIMULATED | 2 | 16.7% | 0.0% | 10 |
| AI 전체 + 사람 10% (random) | SIMULATED | 4 | 14.5% | 0.0% | 20 |
| AI 전체 + 사람 10% (risk) | SIMULATED | 4 | 16.7% | 0.0% | 20 |
| AI 전체 + 사람 10% (reliability) | SIMULATED | 4 | 0.0% | 0.0% | 20 |
| AI 전체 + 사람 10% (combined) | SIMULATED | 4 | 16.7% | 0.0% | 20 |
| AI 전체 + 사람 20% (random) | SIMULATED | 7 | 13.2% | 0.0% | 35 |
| AI 전체 + 사람 20% (risk) | SIMULATED | 7 | 16.7% | 0.0% | 35 |
| AI 전체 + 사람 20% (reliability) | SIMULATED | 7 | 0.0% | 0.0% | 35 |
| AI 전체 + 사람 20% (combined) | SIMULATED | 7 | 16.7% | 0.0% | 35 |
| AI 전체 + 사람 30% (random) | SIMULATED | 10 | 11.2% | 0.0% | 50 |
| AI 전체 + 사람 30% (risk) | SIMULATED | 10 | 16.7% | 0.0% | 50 |
| AI 전체 + 사람 30% (reliability) | SIMULATED | 10 | 0.0% | 0.0% | 50 |
| AI 전체 + 사람 30% (combined) | SIMULATED | 10 | 16.7% | 0.0% | 50 |
| Level 정책 (L3·L4 전부 + L2 일부) | SIMULATED | 17 | 0.0% | 0.0% | 85 |
| 사람 중심 수동 테스트 | 미실시 | - | - | - | 사람이 실제로 수행한 결과가 없어 기록하지 않음 (human-ingest 로 실측 입력 시 계산) |
