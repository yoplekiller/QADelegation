# 위임 보고서 v2.1 — 실측

> 기존 Level(L1~L4) 결과는 그대로 두고 함께 산출. 정책: `config/qadf.yaml` delegation_v2. 위험 등급별 미탐 상한(단측 95%) low 10%(29개) / medium 5%(59개) / high 2%(149개) / critical 1%(299개) — 실험상 위임 판단 정책이며 실제 서비스 미탐 확률을 보장하지 않는다. 반복 PASS 횟수는 근거로 쓰지 않는다.

## 1. AI 완전 위임 가능 영역
없음

## 1-1. 위임 후보 영역 (표본 부족 — 완전 위임율에 포함 안 함)
REQ-CART-01, REQ-NET-01, REQ-UI-01, REQ-UI-03

## 2. AI 하이브리드 위임 영역
REQ-ACL-01 (최종 승인), REQ-ACL-02 (최종 승인), REQ-AUTH-01, REQ-AUTH-02 (최종 승인), REQ-AUTH-03, REQ-AUTH-04 (최종 승인), REQ-AUTH-05 (최종 승인), REQ-CART-02, REQ-CART-03, REQ-ENV-01, REQ-ORD-01 (최종 승인), REQ-ORD-02 (최종 승인), REQ-ORD-03, REQ-ORD-05, REQ-PAY-01 (최종 승인), REQ-SESS-01 (최종 승인), REQ-SESS-02 (최종 승인), REQ-SRCH-01, REQ-SRCH-03, REQ-SRCH-04, REQ-STAT-01, REQ-STAT-02, REQ-UI-02

## 3. 사람 필수 검증 영역
REQ-UX-01

## 4. 검증 근거 부족 영역
REQ-ACL-03 (최종 승인), REQ-NET-02, REQ-NET-03, REQ-ORD-04 (최종 승인), REQ-SRCH-02

## 5. 사람이 수행해야 하는 테스트케이스

| 우선 | TC | REQ | 위임 유형 | TC/기능 위험 | 사람 검증 유형 | AI 결과 | 사유 |
|---|---|---|---|---|---|---|---|
| P1 | TC-ACL-01 비관리자 사용자의 관리자 API 접근 시 403 F | REQ-ACL-01 | 하이브리드 | critical/critical | 고위험 핵심 검증 | PASS | REQ-ACL-01 영향도 critical·보안 True 핵심 시나리오 — AI PASS 여도 확인 |
| P1 | TC-ACL-02 타 사용자의 주문 조회 및 취소 시도 시 404 N | REQ-ACL-02 | 하이브리드 | critical/critical | 고위험 핵심 검증 | PASS | REQ-ACL-02 영향도 critical·보안 True 핵심 시나리오 — AI PASS 여도 확인 |
| P1 | TC-ACL-03 비인증 요청 시 401 응답 검증 | REQ-ACL-03 | 검증 근거 부족 | high/critical | 실험 근거 부족 | PASS | 독립 결함군 1개 → 미탐 상한 0.95, high 기준 0.02 충족에 149개 필요 |
| P1 | TC-AUTH-04 로그인 성공 및 Bearer 토큰 인증 확인 | REQ-AUTH-04 | 하이브리드 | high/high | 고위험 핵심 검증 | PASS | REQ-AUTH-04 영향도 high·보안 True 핵심 시나리오 — AI PASS 여도 확인 |
| P1 | TC-AUTH-05 로그인 실패 5회 초과 시 계정 잠금 (ACCOUN | REQ-AUTH-05 | 하이브리드 | high/high | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M031'] / 관련 결함 미탐 이력: ['M031'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M031/REQ-AUTH-05 일관성 1.0·정 |
| P1 | TC-CART-02 품절 상품 담기 시 SOLD_OUT 및 재고 초과  | REQ-CART-02 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M066'] / 관련 결함 미탐 이력: ['M066'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M066/REQ-CART-02 일관성 1.0·정 |
| P1 | TC-CART-03 장바구니 금액 및 배송비 계산 검증 (빈 장바구니, | REQ-CART-03 | 하이브리드 | high/high | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M046'] / 관련 결함 미탐 이력: ['F02', 'M046'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M046/REQ-CART-03 일관 |
| P1 | TC-ORD-01 주문 생성 및 결제 승인, 장바구니 비움 처리 확인 | REQ-ORD-01 | 하이브리드 | critical/critical | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M066'] / 관련 결함 미탐 이력: ['M066'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M066/REQ-ORD-01 일관성 1.0·정확 |
| P1 | TC-ORD-03 주문 완료 시 주문 수량만큼 상품 재고 차감 검증 | REQ-ORD-03 | 하이브리드 | high/high | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M044'] / 관련 결함 미탐 이력: ['M044'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-ORD-03 일관성 1.0·정확 |
| P1 | TC-PAY-01 고객 주문 취소 시 환불 처리 및 재고 복구 검증 | REQ-PAY-01 REQ-STAT-02 | 하이브리드 | critical/critical | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M044'] / 관련 결함 미탐 이력: ['M044'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-PAY-01 일관성 1.0·정확 |
| P1 | TC-SESS-01 세션 유효시간 만료(1800초 경과) 시 401 S | REQ-SESS-01 | 하이브리드 | high/high | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M001', 'M002'] / 관련 결함 미탐 이력: ['M001', 'M002'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M015/REQ-S |
| P1 | TC-SESS-02 로그아웃 후 기존 토큰으로 요청 시 401 응답 | REQ-SESS-02 | 하이브리드 | high/high | 고위험 핵심 검증 | PASS | REQ-SESS-02 영향도 high·보안 True 핵심 시나리오 — AI PASS 여도 확인 |
| P1 | TC-SRCH-04 재고 0 상품의 sold_out: true 표시 검 | REQ-SRCH-04 | 하이브리드 | low/medium | AI 미탐지 이력 | PASS | 심각 결함 미탐 이력: ['M044'] / 관련 결함 미탐 이력: ['M044'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M044/REQ-SRCH-04 일관성 1.0·정 |
| P2 | TC-AUTH-01 회원가입 성공 및 이메일 형식 유효성 검사 | REQ-AUTH-01 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 체계적 False PASS(반복 전부 PASS인데 실제 결함): M019/REQ-AUTH-01 일관성 1.0·정확성 0.0 |
| P2 | TC-AUTH-03 이름 길이 유효성 및 중복 이메일 검사 | REQ-AUTH-03 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 관련 결함 미탐 이력: ['M025', 'M026', 'M027'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M027/REQ-AUTH-03 일관성 1.0·정확성 0.0 |
| P2 | TC-NET-02 택배사 응답 지연 시 2초 이내 타임아웃(504 C | REQ-NET-02 | 검증 근거 부족 | medium/medium | 운영 환경에서만 확인 가능 / AI 미탐지 이력 | PASS | 테스트 환경이 모의(외부 연동 등) — 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) / 관련 결함 미탐 이력: ['M009'] / 체계적 False PASS(반복 전부 PASS인데 실제  |
| P2 | TC-NET-03 택배사 연결 실패 시 503 CARRIER_UNAV | REQ-NET-03 | 검증 근거 부족 | medium/medium | 운영 환경에서만 확인 가능 | PASS | 테스트 환경이 모의(외부 연동 등) — 테스트 환경과 운영 환경 차이 큼(모의 외부 연동 등) |
| P2 | TC-ORD-02 쿠폰 할인 금액 계산 및 최대 5000원 제한 검증 | REQ-ORD-02 | 위임 후보 | high/high | 실험 근거 부족 | PASS | High 위임 후보 — 표본 확보 전까지 사람 확인 |
| P2 | TC-ORD-04 동일 회원의 동일 idempotency_key 중복 | REQ-ORD-04 | 검증 근거 부족 | high/high | 실험 근거 부족 | PASS | 독립 결함군 1개 → 미탐 상한 0.95, high 기준 0.02 충족에 149개 필요 |
| P2 | TC-SRCH-02 상품 카테고리 및 가격 경계값 동시 필터링 | REQ-SRCH-02 | 검증 근거 부족 | medium/medium | 실험 근거 부족 | PASS | 독립 결함군 1개 → 미탐 상한 0.95, medium 기준 0.05 충족에 59개 필요 |
| P2 | TC-SRCH-03 상품 정렬 옵션 및 허용되지 않은 정렬값 422 검 | REQ-SRCH-03 | 하이브리드 | medium/medium | AI 미탐지 이력 | PASS | 관련 결함 미탐 이력: ['M043'] / 체계적 False PASS(반복 전부 PASS인데 실제 결함): M043/REQ-SRCH-03 일관성 1.0·정확성 0.0 |
| P2 | TC-STAT-01 관리자 주문 상태 순차 전이 및 건너뛰기/역방향 방 | REQ-STAT-01 | 하이브리드 | high/high | 고위험 핵심 검증 | PASS | REQ-STAT-01 영향도 high·보안 False 핵심 시나리오 — AI PASS 여도 확인 |
| P2 | TC-UX-01 결제 버튼의 시각적 식별 용이성 평가 | REQ-UX-01 | 사람 필수 | medium/medium | 주관적 판단 / AI FAIL·불확실 결과 확인 | INCONCLUSIVE | 코드로 비교할 검증 기준(Assertion)이 없음; 주관적 사용성 판단이 필요한 요구사항 / AI 결과 INCONCLUSIVE — 결함인지 AI 오판인지 확인 |

상세(사전 조건·절차·기대 결과·세부 확인 항목·예상 시간): `human_tcs_v2.csv`

## 6. AI 위임·협업 적용률

| 지표 | 값 |
|---|---|
| 전체 TC | 33 |
| AI 완전 위임율 (확정) | 0.0% (0) |
| 위임 후보 비율 (확정 아님) | 18.2% (6) |
| 하이브리드 위임율 | 63.6% (21) |
| AI 위임·협업 적용률 (완전+하이브리드) | 63.6% |
| 사람 중심 검증 비율 | 3.0% (1) |
| 검증 근거 부족 비율 | 15.2% (5) |
| 사람 수행 TC 수 (하이브리드 중) | 23 (16) |
| 사람 수행 TC 유형별 | 주관적 판단 1, AI FAIL·불확실 결과 확인 1, 실험 근거 부족 4, AI 미탐지 이력 12, 운영 환경에서만 확인 가능 2, 고위험 핵심 검증 5 |
| 수동 테스트 생략 가능 TC 수 | 10 |
| AI 테스트 실행 커버리지 | 97.0% |

**TC 위험 등급별 유형**: low: {'HYBRID': 3, 'AI_DELEGATION_CANDIDATE': 3}; medium: {'HUMAN_REQUIRED': 1, 'HYBRID': 6, 'AI_DELEGATION_CANDIDATE': 2, 'INSUFFICIENT_EVIDENCE': 3}; high: {'INSUFFICIENT_EVIDENCE': 2, 'HYBRID': 8, 'AI_DELEGATION_CANDIDATE': 1}; critical: {'HYBRID': 4}

**검증 종류별 유형**: 계산: {'HYBRID': 3, 'AI_DELEGATION_CANDIDATE': 1}; 문구 일치: {'HYBRID': 2, 'AI_DELEGATION_CANDIDATE': 2}; 상태·권한·흐름: {'HYBRID': 11, 'INSUFFICIENT_EVIDENCE': 3}; 시간·외부 연동: {'INSUFFICIENT_EVIDENCE': 2, 'HYBRID': 1}; 입력값 검증: {'HYBRID': 3, 'AI_DELEGATION_CANDIDATE': 3}; 정렬: {'HYBRID': 1}; 주관·기타: {'HUMAN_REQUIRED': 1}

> 적용률(완전+하이브리드)은 수동 테스트 절감률이 아니다. 위임 후보는 완전 위임율에 넣지 않는다.

## 6-1. 테스트 방식별 신뢰도

| 방식 | TC | 관련 결함 반복 중 탐지 | clean 오경보 TC |
|---|---|---|---|
| LLM 계획 + 코드 Assertion 판정 | 32 | 153/189 (81.0%) | 0 |
| LLM 결과 판정 포함 | 1 | 0/0 (N/A) | 0 |

> 규칙 기반이라고 정확하다고 보지 않는다 — 같은 미탐 상한 기준을 적용한다. LLM 판정 TC 는 사람 판정과 비교한 정확도 근거가 생기기 전까지 하이브리드 상한.

## 7. 실제 수동 테스트 절감률

**N/A — 실측 없음.** python -m qadf timing-sheet → 사람이 직접 수행·기록 → python -m qadf timing-report
- 실측: AI 실행 1759.9초, LLM 비용 176.7원
- 추정(가정): 사람 수행 TC 23개 × 가정 시간 = 190분
- 미측정: 기존 전체 수동 테스트 소요 시간, AI 완전 위임에 따른 실제 절감 시간, 하이브리드 사람 수행 실측 시간, AI 결과·증빙 검토 시간, 자동화 유지보수 시간, 전체 QA 수행 시간, 실제 수동 QA 리소스 절감률

## 8. 위임 분류에 따른 잔여 위험

- 결함 탐지 51/63 (81.0%, 95% CI (0.6909, 0.8975)), 미탐 단측 95% 상한 0.2903
- 표본: 결함 63개 = 독립 결함군 39개 (결함 수와 독립 결함군 수(같은 코드 위치 파생 변형 = 1)를 구분. 반복 실행 횟수는 표본이 아님)
- 미탐 결함: F02, M001, M002, M009, M025, M026, M027, M031, M043, M044, M046, M066 · Critical/High 미탐: M001, M002, M031, M044, M046, M066
- 정상 버전 오경보율 0.0 · 판정 일관성 1.0 (반복 판정 일관성은 정확도가 아니다(체계적 False PASS = 일관성 100%·정확도 0%)) · Flaky TC 0.0%
- clean 과반 FAIL 테스트 제외 전/후 반복 탐지율: 81.0% → 81.0% (제외 0개: -)
- 위임 유형별 결함 탐지(관련 요구사항 유형 기준): 위임 후보 42/42, 하이브리드 123/156, 검증 근거 부족 15/18
- 최종 승인 필요 요구사항: REQ-ACL-01, REQ-ACL-02, REQ-ACL-03, REQ-AUTH-02, REQ-AUTH-04, REQ-AUTH-05, REQ-ORD-01, REQ-ORD-02, REQ-ORD-04, REQ-PAY-01, REQ-SESS-01, REQ-SESS-02

## 9. AI 가 PASS 했지만 실제 결함이 존재했던 사례

- 12/63 결함 (19.0%) — 결함 요구사항의 AI 테스트가 실행돼 PASS 했는데 정답 데이터셋(독립 Oracle)상 결함 존재
- 결함: F02, M001, M002, M009, M025, M026, M027, M031, M043, M044, M046, M066
- 체계적 False PASS(반복 전부 PASS): F02/REQ-CART-03, M001/REQ-SESS-01, M002/REQ-SESS-01, M009/REQ-NET-02, M015/REQ-SESS-01, M019/REQ-AUTH-01, M019/REQ-AUTH-03, M025/REQ-AUTH-03, M026/REQ-AUTH-03, M027/REQ-AUTH-03, M031/REQ-AUTH-05, M043/REQ-SRCH-03, M044/REQ-ORD-03, M044/REQ-PAY-01, M044/REQ-SRCH-04, M046/REQ-CART-03, M062/REQ-ORD-01, M063/REQ-CART-02, M066/REQ-CART-02, M066/REQ-ORD-01

## 10. 위임 수준을 높이기 위해 추가로 필요한 검증

- medium 위임 후보 2개: 요구사항별 독립 결함군 최소 3~6개 → 미탐 0건으로 59개 필요
- low 위임 후보 3개: 요구사항별 독립 결함군 최소 1~1개 → 미탐 0건으로 29개 필요
- high 위임 후보 1개: 요구사항별 독립 결함군 최소 6~6개 → 미탐 0건으로 149개 필요
- 미탐 이력 TC: 원인 개선 후 새 독립 결함(holdout)으로 재검증
- LLM 판정 TC: 사람 판정과 비교(H1)해 판정 정확도 근거 확보
- 사람 시간 실측(A: 전체 수동 vs B: AI+사람 핵심) — `qadf timing-sheet`
