# 위임 보고서 v2.1 — 실측

> 기존 Level(L1~L4) 결과는 그대로 두고 함께 산출. 정책: `config/qadf.yaml` delegation_v2. 위험 등급별 미탐 상한(단측 95%) low 10%(29개) / medium 5%(59개) / high 2%(149개) / critical 1%(299개) — 실험상 위임 판단 정책이며 실제 서비스 미탐 확률을 보장하지 않는다. 반복 PASS 횟수는 근거로 쓰지 않는다.

## 1. AI 완전 위임 가능 영역
없음

## 1-1. 위임 후보 영역 (표본 부족 — 완전 위임율에 포함 안 함)
REQ-CART-01, REQ-CART-03, REQ-NET-01, REQ-UI-01, REQ-UI-03

## 2. AI 하이브리드 위임 영역
REQ-ACL-01 (최종 승인), REQ-ACL-02 (최종 승인), REQ-AUTH-01, REQ-AUTH-02 (최종 승인), REQ-AUTH-03, REQ-AUTH-04 (최종 승인), REQ-AUTH-05 (최종 승인), REQ-CART-02, REQ-ENV-01, REQ-ORD-01 (최종 승인), REQ-ORD-02 (최종 승인), REQ-ORD-03, REQ-ORD-05, REQ-PAY-01 (최종 승인), REQ-SESS-01 (최종 승인), REQ-SESS-02 (최종 승인), REQ-SRCH-01, REQ-SRCH-03, REQ-SRCH-04, REQ-STAT-01, REQ-STAT-02, REQ-UI-02

## 3. 사람 필수 검증 영역
없음

## 4. 검증 근거 부족 영역
REQ-ACL-03 (최종 승인), REQ-NET-02, REQ-NET-03, REQ-ORD-04 (최종 승인), REQ-SRCH-02, REQ-UX-01

## 5. 사람이 수행해야 하는 테스트케이스

| 우선 | TC | REQ | 위임 유형 | TC/기능 위험 | 사람 검증 유형 | AI 결과 | 사유 |
|---|---|---|---|---|---|---|---|
| P1 | TC-ACL-01 일반 회원의 관리자 API 호출 시 403 FORB | REQ-ACL-01 | 하이브리드 | critical/critical | 고위험 핵심 검증 | PASS | REQ-ACL-01 영향도 critical·보안 True 핵심 시나리오 — AI PASS 여도 확인 |
| P1 | TC-ACL-02 타인의 주문 조회/취소 시 404 NOT_FOUND | REQ-ACL-02 | 하이브리드 | critical/critical | 고위험 핵심 검증 | PASS | REQ-ACL-02 영향도 critical·보안 True 핵심 시나리오 — AI PASS 여도 확인 |
| P1 | TC-ACL-03 비로그인 상태 요청 시 401 오류 검증 | REQ-ACL-03 | 검증 근거 부족 | high/critical | 실험 근거 부족 | PASS | 독립 결함군 1개 → 미탐 상한 0.95, high 기준 0.02 충족에 149개 필요 |
| P1 | TC-AUTH-05 로그인 5회 연속 실패 시 계정 잠금(423) 검증 | REQ-AUTH-05 | 하이브리드 | high/high | 고위험 핵심 검증 | PASS | REQ-AUTH-05 영향도 high·보안 True 핵심 시나리오 — AI PASS 여도 확인 |
| P1 | TC-BND-20 로그인 1799초 뒤 세션 유효 | REQ-SESS-01 | 하이브리드 | high/high | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M002'] / 관련 결함 미탐 이력: ['M002'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M002/REQ-SESS-01 일관성 1.0·정 |
| P1 | TC-BND-21 로그인 1801초 뒤 세션 만료 | REQ-SESS-01 | 하이브리드 | high/high | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M002'] / 관련 결함 미탐 이력: ['M002'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M002/REQ-SESS-01 일관성 1.0·정 |
| P1 | TC-BND-35 초기 재고 0개 '치즈 200g' → sold_ou | REQ-SRCH-04 | 하이브리드 | low/medium | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M044'] / 관련 결함 미탐 이력: ['M044'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-SRCH-04 일관성 1.0·정 |
| P1 | TC-BND-36 초기 재고 50개 '사과 1kg' → sold_ou | REQ-SRCH-04 | 하이브리드 | low/medium | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M044'] / 관련 결함 미탐 이력: ['M044'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-SRCH-04 일관성 1.0·정 |
| P1 | TC-BND-37 재고 10개 상품을 모두 주문 → sold_out  | REQ-SRCH-04 | 하이브리드 | low/medium | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M044'] / 관련 결함 미탐 이력: ['M044'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-SRCH-04 일관성 1.0·정 |
| P1 | TC-BND-38 재고 10개 상품을 9개 주문 → sold_out  | REQ-SRCH-04 | 하이브리드 | low/medium | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M044'] / 관련 결함 미탐 이력: ['M044'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-SRCH-04 일관성 1.0·정 |
| P1 | TC-BND-39 재고 10개 상품을 정확히 10개 담기 → 허용 | REQ-CART-02 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M066'] / 관련 결함 미탐 이력: ['M066'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M066/REQ-CART-02 일관성 1.0·정 |
| P1 | TC-BND-40 재고 10개 상품을 10개 담은 뒤 1개 더 → 4 | REQ-CART-02 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M066'] / 관련 결함 미탐 이력: ['M066'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M066/REQ-CART-02 일관성 1.0·정 |
| P1 | TC-CART-02 품절 상품 및 재고 초과 장바구니 담기 오류 검증 | REQ-CART-02 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M066'] / 관련 결함 미탐 이력: ['M066'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M066/REQ-CART-02 일관성 1.0·정 |
| P1 | TC-ORD-01 주문 생성 성공, 결제 승인 상태 및 장바구니 비우 | REQ-ORD-01 | 하이브리드 | critical/critical | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M066'] / 관련 결함 미탐 이력: ['M066'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M066/REQ-ORD-01 일관성 1.0·정확 |
| P1 | TC-ORD-03 주문 완료 후 재고 차감 검증 | REQ-ORD-03 | 하이브리드 | high/high | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M044'] / 관련 결함 미탐 이력: ['M044'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-ORD-03 일관성 1.0·정확 |
| P1 | TC-PAY-01 주문 취소 시 환불 처리 및 재고 복구 검증 | REQ-PAY-01 | 하이브리드 | critical/critical | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M044'] / 관련 결함 미탐 이력: ['M044'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-PAY-01 일관성 1.0·정확 |
| P1 | TC-SESS-01 세션 유효시간 1800초 경과 후 세션 만료 검증 | REQ-SESS-01 | 하이브리드 | high/high | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M002'] / 관련 결함 미탐 이력: ['M002'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M002/REQ-SESS-01 일관성 1.0·정 |
| P1 | TC-SESS-02 로그아웃 후 동일 토큰 사용 시 인증 실패 검증 | REQ-SESS-02 | 하이브리드 | high/high | 고위험 핵심 검증 | PASS | REQ-SESS-02 영향도 high·보안 True 핵심 시나리오 — AI PASS 여도 확인 |
| P1 | TC-SRCH-04 재고 0 상품의 sold_out 필드 확인 | REQ-SRCH-04 | 하이브리드 | low/medium | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M044'] / 관련 결함 미탐 이력: ['M044'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-SRCH-04 일관성 1.0·정 |
| P2 | TC-AUTH-01 회원가입 성공 및 이메일 형식 유효성 검사 | REQ-AUTH-01 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M019/REQ-AUTH-01 일관성 1.0·정확성 0.0 |
| P2 | TC-AUTH-03 회원가입 이름 길이 유효성 검사 및 이메일 중복 검 | REQ-AUTH-03 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M019/REQ-AUTH-03 일관성 1.0·정확성 0.0 |
| P2 | TC-AUTH-04 로그인 성공 및 토큰 발급 확인 | REQ-AUTH-04 | 하이브리드 | high/high | AI 미탐지 이력 | PASS | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M015/REQ-AUTH-04 일관성 1.0·정확성 0.0 |
| P2 | TC-BND-05 이름 0자 (거부, 범위 1~20) | REQ-AUTH-03 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M019/REQ-AUTH-03 일관성 1.0·정확성 0.0 |
| P2 | TC-BND-06 이름 1자 (허용, 범위 1~20) | REQ-AUTH-03 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M019/REQ-AUTH-03 일관성 1.0·정확성 0.0 |
| P2 | TC-BND-07 이름 20자 (허용, 범위 1~20) | REQ-AUTH-03 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M019/REQ-AUTH-03 일관성 1.0·정확성 0.0 |
| P2 | TC-BND-08 이름 21자 (거부, 범위 1~20) | REQ-AUTH-03 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M019/REQ-AUTH-03 일관성 1.0·정확성 0.0 |
| P2 | TC-BND-13 subtotal 30,000원 → 배송비 0원 (기 | REQ-CART-03 | 위임 후보 | high/high | 실험 근거 부족 | PASS | High 위임 후보 — 표본 확보 전까지 사람 확인 |
| P2 | TC-BND-14 subtotal 29,800원 → 배송비 3,000 | REQ-CART-03 | 위임 후보 | high/high | 실험 근거 부족 | PASS | High 위임 후보 — 표본 확보 전까지 사람 확인 |
| P2 | TC-BND-15 subtotal 30,300원 → 배송비 0원 (기 | REQ-CART-03 | 위임 후보 | high/high | 실험 근거 부족 | PASS | High 위임 후보 — 표본 확보 전까지 사람 확인 |
| P2 | TC-BND-16 쿠폰 상품금액 50,000원 → 할인 5,000원  | REQ-ORD-02 | 위임 후보 | high/high | 실험 근거 부족 | PASS | High 위임 후보 — 표본 확보 전까지 사람 확인 |
| P2 | TC-BND-17 쿠폰 상품금액 49,800원 → 할인 4,980원  | REQ-ORD-02 | 위임 후보 | high/high | 실험 근거 부족 | PASS | High 위임 후보 — 표본 확보 전까지 사람 확인 |
| P2 | TC-BND-18 쿠폰 상품금액 50,200원 → 할인 5,000원  | REQ-ORD-02 | 위임 후보 | high/high | 실험 근거 부족 | PASS | High 위임 후보 — 표본 확보 전까지 사람 확인 |
| P2 | TC-BND-19 쿠폰 상품금액 10,100원 → 할인 1,010원  | REQ-ORD-02 | 위임 후보 | high/high | 실험 근거 부족 | PASS | High 위임 후보 — 표본 확보 전까지 사람 확인 |
| P2 | TC-BND-28 택배사 지연 1.3초 → 정상 응답 | REQ-NET-02 | 검증 근거 부족 | medium/medium | 운영 환경에서만 확인 가능 | PASS | 테스트 환경이 모의(외부 연동 등) — 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| P2 | TC-BND-29 택배사 지연 1.7초 → 504 CARRIER_TI | REQ-NET-02 | 검증 근거 부족 | medium/medium | 운영 환경에서만 확인 가능 | PASS | 테스트 환경이 모의(외부 연동 등) — 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| P2 | TC-BND-30 가격 필터 {'min_price': 12000} → | REQ-SRCH-02 | 검증 근거 부족 | medium/medium | 실험 근거 부족 | PASS | 독립 결함군 1개 → 미탐 상한 0.95, medium 기준 0.05 충족에 59개 필요 |
| P2 | TC-BND-31 가격 필터 {'max_price': 12000} → | REQ-SRCH-02 | 검증 근거 부족 | medium/medium | 실험 근거 부족 | PASS | 독립 결함군 1개 → 미탐 상한 0.95, medium 기준 0.05 충족에 59개 필요 |
| P2 | TC-BND-32 가격 필터 {'min_price': 12001} → | REQ-SRCH-02 | 검증 근거 부족 | medium/medium | 실험 근거 부족 | PASS | 독립 결함군 1개 → 미탐 상한 0.95, medium 기준 0.05 충족에 59개 필요 |
| P2 | TC-BND-33 가격 필터 {'max_price': 11999} → | REQ-SRCH-02 | 검증 근거 부족 | medium/medium | 실험 근거 부족 | PASS | 독립 결함군 1개 → 미탐 상한 0.95, medium 기준 0.05 충족에 59개 필요 |
| P2 | TC-BND-34 가격 필터 {'min_price': 12000, ' | REQ-SRCH-02 | 검증 근거 부족 | medium/medium | 실험 근거 부족 | PASS | 독립 결함군 1개 → 미탐 상한 0.95, medium 기준 0.05 충족에 59개 필요 |
| P2 | TC-CART-03 장바구니 subtotal, 배송비 경계값(30,00 | REQ-CART-03 | 위임 후보 | high/high | 실험 근거 부족 | PASS | High 위임 후보 — 표본 확보 전까지 사람 확인 |
| P2 | TC-NET-02 택배사 응답 1.5초 초과 시 2초 이내 504 C | REQ-NET-02 | 검증 근거 부족 | medium/medium | 운영 환경에서만 확인 가능 | PASS | 테스트 환경이 모의(외부 연동 등) — 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| P2 | TC-NET-03 택배사 연결 실패 시 503 CARRIER_UNAV | REQ-NET-03 | 검증 근거 부족 | medium/medium | 운영 환경에서만 확인 가능 | PASS | 테스트 환경이 모의(외부 연동 등) — 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| P2 | TC-ORD-02 쿠폰 할인 계산 및 최대 할인 한도 검증 | REQ-ORD-02 | 위임 후보 | high/high | 실험 근거 부족 | PASS | High 위임 후보 — 표본 확보 전까지 사람 확인 |
| P2 | TC-ORD-04 동일 멱등키(idempotency_key) 재주문  | REQ-ORD-04 | 검증 근거 부족 | high/high | 실험 근거 부족 / AI 미탐지 이력 / AI FAIL·불확실 결과 확인 | FAIL | 정상 버전에서 FAIL — 기대값 또는 테스트 자체 의심 / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M063/REQ-ORD-04 일관성 1.0·정확성 0.0 / AI 결과  |
| P2 | TC-SRCH-02 카테고리 및 가격 경계값 다중 조건 필터링 검증 | REQ-SRCH-02 | 검증 근거 부족 | medium/medium | 실험 근거 부족 | PASS | 독립 결함군 1개 → 미탐 상한 0.95, medium 기준 0.05 충족에 59개 필요 |
| P2 | TC-SRCH-03 상품 정렬 옵션 및 비정상 파라미터 유효성 검사 | REQ-SRCH-03 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 관련 결함 미탐 이력: ['M043'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M043/REQ-SRCH-03 일관성 1.0·정확성 0.0 |
| P2 | TC-STAT-01 주문 상태 단계별 정상 전이 및 전이 규칙 위반 검 | REQ-STAT-01 | 하이브리드 | high/high | 고위험 핵심 검증 | PASS | REQ-STAT-01 영향도 high·보안 False 핵심 시나리오 — AI PASS 여도 확인 |
| P2 | TC-STAT-02 고객 주문 취소 가능 상태 및 불가 상태(SHIPP | REQ-STAT-02 | 하이브리드 | high/high | 고위험 핵심 검증 | PASS | REQ-STAT-02 영향도 high·보안 False 핵심 시나리오 — AI PASS 여도 확인 |

상세(사전 조건·절차·기대 결과·세부 확인 항목·예상 시간): `human_tcs_v2.csv`

## 6. AI 위임·협업 적용률

| 지표 | 값 |
|---|---|
| 전체 TC | 72 |
| AI 완전 위임율 (확정) | 0.0% (0) |
| 위임 후보 비율 (확정 아님) | 36.1% (26) |
| 하이브리드 위임율 | 47.2% (34) |
| AI 위임·협업 적용률 (완전+하이브리드) | 47.2% |
| 사람 중심 검증 비율 | 0.0% (0) |
| 검증 근거 부족 비율 | 16.7% (12) |
| 사람 수행 TC 수 (하이브리드 중) | 49 (28) |
| 사람 수행 TC 유형별 | 실험 근거 부족 17, AI 미탐지 이력 23, 운영 환경에서만 확인 가능 4, AI FAIL·불확실 결과 확인 1, 고위험 핵심 검증 6 |
| 수동 테스트 생략 가능 TC 수 | 23 |
| AI 테스트 실행 커버리지 | 100.0% |

**TC 위험 등급별 유형**: low: {'HYBRID': 7, 'AI_DELEGATION_CANDIDATE': 7}; medium: {'HYBRID': 12, 'AI_DELEGATION_CANDIDATE': 10, 'INSUFFICIENT_EVIDENCE': 10}; high: {'INSUFFICIENT_EVIDENCE': 2, 'HYBRID': 11, 'AI_DELEGATION_CANDIDATE': 9}; critical: {'HYBRID': 4}

**검증 종류별 유형**: 계산: {'HYBRID': 2, 'AI_DELEGATION_CANDIDATE': 9}; 문구 일치: {'HYBRID': 2, 'AI_DELEGATION_CANDIDATE': 2}; 상태·권한·흐름: {'HYBRID': 17, 'INSUFFICIENT_EVIDENCE': 8}; 시간·외부 연동: {'HYBRID': 3, 'INSUFFICIENT_EVIDENCE': 4}; 입력값 검증: {'HYBRID': 9, 'AI_DELEGATION_CANDIDATE': 15}; 정렬: {'HYBRID': 1}

> 적용률(완전+하이브리드)은 수동 테스트 절감률이 아니다. 위임 후보는 완전 위임율에 넣지 않는다.

## 6-1. 테스트 방식별 신뢰도

| 방식 | TC | 관련 결함 반복 중 탐지 | clean 오경보 TC |
|---|---|---|---|
| 규칙 기반 결정론적 | 40 | 40/46 (87.0%) | 0 |
| LLM 계획 + 코드 Assertion 판정 | 32 | 46/63 (73.0%) | TC-ORD-04 |

> 규칙 기반이라고 정확하다고 보지 않는다 — 같은 미탐 상한 기준을 적용한다. LLM 판정 TC 는 사람 판정과 비교한 정확도 근거가 생기기 전까지 하이브리드 상한.

## 7. 실제 수동 테스트 절감률

**N/A — 실측 없음.** python -m qadf timing-sheet → 사람이 직접 수행·기록 → python -m qadf timing-report
- 실측: AI 실행 696.5초, LLM 비용 72.6원
- 추정(가정): 사람 수행 TC 49개 × 가정 시간 = 370분
- 미측정: 기존 전체 수동 테스트 소요 시간, AI 완전 위임에 따른 실제 절감 시간, 하이브리드 사람 수행 실측 시간, AI 결과·증빙 검토 시간, 자동화 유지보수 시간, 전체 QA 수행 시간, 실제 수동 QA 리소스 절감률

## 8. 위임 분류에 따른 잔여 위험

- 결함 탐지 59/63 (93.7%, 95% CI (0.8453, 0.9824)), 미탐 단측 95% 상한 0.1394
- 표본: 결함 63개 = 독립 결함군 39개 (결함 수와 독립 결함군 수(같은 코드 위치 파생 변형 = 1)를 구분. 반복 실행 횟수는 표본이 아님)
- 미탐 결함: M002, M043, M044, M066 · Critical/High 미탐: M002, M044, M066
- 정상 버전 오경보율 0.014 · 판정 일관성 None (반복 판정 일관성은 정확도가 아니다(체계적 False PASS = 일관성 100%·정확도 0%)) · Flaky TC N/A
- clean 과반 FAIL 테스트 제외 전/후 반복 탐지율: 93.7% → 93.7% (제외 1개: TC-ORD-04)
- 위임 유형별 결함 탐지(관련 요구사항 유형 기준): 위임 후보 20/20, 하이브리드 45/49, 검증 근거 부족 6/6
- 최종 승인 필요 요구사항: REQ-ACL-01, REQ-ACL-02, REQ-ACL-03, REQ-AUTH-02, REQ-AUTH-04, REQ-AUTH-05, REQ-ORD-01, REQ-ORD-02, REQ-ORD-04, REQ-PAY-01, REQ-SESS-01, REQ-SESS-02

## 9. AI 가 PASS 했지만 실제 결함이 존재했던 사례

- 4/63 결함 (6.3%) — 결함 요구사항의 AI 테스트가 실행돼 PASS 했는데 정답 데이터셋(독립 Oracle)상 결함 존재
- 결함: M002, M043, M044, M066
- 체계적 False PASS(반복 전부 PASS): M002/REQ-SESS-01, M011/REQ-AUTH-04, M013/REQ-AUTH-04, M014/REQ-AUTH-04, M015/REQ-AUTH-04, M019/REQ-AUTH-01, M019/REQ-AUTH-03, M043/REQ-SRCH-03, M044/REQ-ORD-03, M044/REQ-PAY-01, M044/REQ-SRCH-04, M062/REQ-ORD-01, M063/REQ-CART-02, M063/REQ-ORD-04, M066/REQ-CART-02, M066/REQ-ORD-01

## 10. 위임 수준을 높이기 위해 추가로 필요한 검증

- medium 위임 후보 10개: 요구사항별 독립 결함군 최소 3~6개 → 미탐 0건으로 59개 필요
- high 위임 후보 9개: 요구사항별 독립 결함군 최소 6~7개 → 미탐 0건으로 149개 필요
- low 위임 후보 7개: 요구사항별 독립 결함군 최소 1~1개 → 미탐 0건으로 29개 필요
- 미탐 이력 TC: 원인 개선 후 새 독립 결함(holdout)으로 재검증
- LLM 판정 TC: 사람 판정과 비교(H1)해 판정 정확도 근거 확보
- 사람 시간 실측(A: 전체 수동 vs B: AI+사람 핵심) — `qadf timing-sheet`
