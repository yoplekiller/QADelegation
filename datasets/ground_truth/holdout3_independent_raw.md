<!-- 사용자 전달 원본: OneDrive/Desktop/holdout3.xlsx (2026-12-16 20:55, sha256 앞 16 12b38c0c2a1934d6). 같은 폴더 holdout3_independent_raw.xlsx 가 바이트 그대로의 사본이고, 이 파일은 셀 값을 시트 순서대로 옮긴 텍스트(수정 없음). 엑셀 '개요' 시트에 '엑셀은 원문 대체본이 아닌 구조화 기록'이라고 적혀 있음 — GPT 응답 텍스트 원문은 전달되지 않았다(§9 기록). 평가자 전용 — AI 계획·생성기 쪽에서 읽지 않는다. -->

## 실험 개요 22x5
Holdout3 | 실험 기록 |  |  |  | 
2026-12-16 · 미니샵 요구사항 v1 · 계획 및 후보 목록 기록용 (실행 결과 아님) |  |  |  | 
요구사항 장 | 본 평가용 | 예비 | 합계 | 비고
회원·세션 | 3 | 1 | 4 | 
검색·필터·정렬 | 3 | 1 | 4 | 
장바구니·주문·결제 | 4 | 1 | 5 | 
취소·환불·상태 전이 | 3 | 1 | 4 | 
접근권한 | 2 | 1 | 3 | 
외부 연동·오류 처리 | 3 | 0 | 3 | 
화면 | 2 | 0 | 2 | 
합계 | 20 | 5 | 25 | 
실험 설계 및 사전 등록 조건 |  |  |  | 
목적 | 기본 테스트로 쉽게 드러나지 않는 조건 결합 결함을 포함하여 Holdout3 평가 진행. |  |  | 
난이도 | 기본 테스트 한두 개로는 드러나지 않는 결함을 우선. 탐지 여부로 후보를 골라내지 않음. |  |  | 
중복 방지 | 기존 결함 동작 약 40개를 프롬프트에 제공. Holdout2는 25개 중 9개 중복(첨부 화면의 보고). |  |  | 
사전 등록 | GPT 답변 전체를 그대로 전달. 답변 수정·재요청 금지. 생성 전 프롬프트 커밋 고정. |  |  | 
결과 해석 | 사전 정의된 기준 이상이면 '천장이라 판단할 힘이 부족하다'는 결론을 먼저 기록. 화면 상단이 잘려 기준 수치는 확인 불가. |  |  | 
출처 | GPT_PROMPT_HOLDOUT3_PASTE.txt, 직전 GPT 생성 응답, 첨부 화면(1797413975526.jpeg). |  |  | 
주의 | 후보 25개는 실험용 가상 결함이며 실제 발견 결함 아님. 구현·Oracle·실행 결과 미확인. 엑셀은 원문 대체본이 아닌 구조화 기록. |  |  | 
## 결함 25개 29x17
Holdout3 | 가상 결함 목록 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 
출처: 직전 GPT 생성 답변의 구조화 요약. 원문을 변경·재생성하지 않고 보관하고, 실제 판정은 Claude에서 기록. |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 
Defect ID | 구분 | 장 | 제목 | Requirement ID | 결함 유형 | 발생 조건 / 요청 순서 | 정상 동작 / 기대값 | 결함 동작 | 원인 가설 | 기본 테스트에서 어려운 이유 | Severity | 제외 판정 | 판정 근거 | 결함 삽입 | Oracle 확인 | G20 선정
H3-B01 | 본 평가용 | 회원·세션 | 기존 가입 이메일로 회원가입 성공 | REQ-AUTH-03 | 중복 데이터 검증 | 초기화 → POST /api/signup: buyer1@test.com / Newpass123! / 신규회원 | 409 EMAIL_TAKEN | 201 가입 성공 | 이메일 중복 판단에 비밀번호 또는 이름까지 포함 | 모든 가입 정보가 동일한 요청만 검증 | High | 미판정 |  |  |  | 
H3-B02 | 본 평가용 | 회원·세션 | 로그인 실패 횟수가 다른 회원에게 전파됨 | REQ-AUTH-05 | 계정별 상태 격리 | buyer1 Wrong123! 로그인 5회 → buyer2 Passw0rd! 정상 로그인 | buyer2 정상 로그인 및 토큰 반환 | buyer2도 423 ACCOUNT_LOCKED | 실패 횟수 또는 잠금 상태를 회원별로 분리하지 않음 | 단일 계정으로만 잠금 검증 | High | 미판정 |  |  |  | 
H3-B03 | 본 평가용 | 회원·세션 | 로그인 성공 이후에도 이전 실패 횟수가 유지됨 | REQ-AUTH-05 | 상태 초기화 | buyer1 Wrong123! 4회 → Passw0rd! 성공 1회 → Wrong123! 1회 → Passw0rd! 재로그인 | 마지막 요청 정상 로그인 및 토큰 반환 | 423 ACCOUNT_LOCKED | 성공 시 연속 실패 횟수 미초기화 | 연속 성공/실패만 검증 | High | 미판정 |  |  |  | 
H3-B04 | 본 평가용 | 검색·필터·정렬 | 검색어와 카테고리를 함께 사용하면 검색어 조건 누락 | REQ-SRCH-01, REQ-SRCH-02 | 복합 검색 조건 | buyer1 로그인 → GET /api/products?q=1kg&category=meat | ID 8만 반환 | ID 3, 4, 8 반환 | 카테고리 필터가 검색어 조건을 덮어씀 | 검색어와 카테고리를 독립 검증 | Medium | 미판정 |  |  |  | 
H3-B05 | 본 평가용 | 검색·필터·정렬 | 가격 오름차순 정렬에서 문자열 기준으로 정렬 | REQ-SRCH-03 | 데이터 타입 및 정렬 | buyer1 로그인 → GET /api/products?category=fruit&sort=price_asc | ID 2(4,500), 1(9,000), 7(21,000) | ID 7, 2, 1 순서 | 숫자형 가격을 문자열로 정렬 | 가격 자릿수가 동일한 상품만 검증 | Medium | 미판정 |  |  |  | 
H3-B06 | 본 평가용 | 검색·필터·정렬 | 주문으로 재고가 소진된 상품의 품절 상태 미갱신 | REQ-SRCH-04, REQ-ORD-03 | 데이터 상태 동기화 | buyer1 로그인 → POST /api/cart/items: product_id=3, qty=10 → POST /api/orders → GET /api/products?q=한우 | ID 3 재고 0, sold_out=true | 재고 0인데 sold_out=false | 재고 변경 후 품절 상태 미계산 | 초기 품절 상품 ID 6 또는 재고가 남는 주문만 검증 | Medium | 미판정 |  |  |  | 
H3-B07 | 본 평가용 | 장바구니·주문·결제 | 여러 상품 주문 시 일부 상품의 수량이 소계 계산에서 누락됨 | REQ-CART-03 | 금액 집계 | buyer1 로그인 → POST /api/cart/items: ID 1×2, ID 2×3 → GET /api/cart | subtotal 31,500 / 배송비 0 / total 31,500 | subtotal 22,500 / 배송비 3,000 / total 25,500 | 첫 항목 이후의 수량 미반영 | 단일 상품 또는 각 1개만 담아 검증 | High | 미판정 |  |  |  | 
H3-B08 | 본 평가용 | 장바구니·주문·결제 | 쿠폰 할인 적용 후 무료배송 조건을 잘못 재계산함 | REQ-CART-03, REQ-ORD-02 | 복합 결제 정책 | buyer1 로그인 → ID 3×1 장바구니 추가 → POST /api/orders: coupon_code=WELCOME10 | subtotal 32,000 / discount 3,200 / 배송비 0 / total 28,800 | 배송비 3,000 / total 31,800 | 무료배송 판단에 할인 후 금액 참조 | 쿠폰과 무료배송을 따로 검증 | High | 미판정 |  |  |  | 
H3-B09 | 본 평가용 | 장바구니·주문·결제 | 주문 금액과 결제 승인 금액 불일치 | REQ-ORD-01, REQ-ORD-02 | 결제 데이터 정합성 | buyer1 로그인 → ID 1×2 추가 → POST /api/orders: coupon_code=WELCOME10 | subtotal 18,000 / 배송비 3,000 / discount 1,800 / total 및 payment.amount 19,200 / APPROVED | total 19,200, payment.amount 21,000 | 결제 승인 시 쿠폰 적용 전 금액 참조 | total만 확인하고 payment.amount 미비교 | Critical | 미판정 |  |  |  | 
H3-B10 | 본 평가용 | 장바구니·주문·결제 | 서로 다른 회원의 멱등성 키 충돌 | REQ-ORD-04 | 멱등성 및 사용자 데이터 격리 | buyer1 ID 1×1 주문 → buyer2 ID 3×1 주문; 동일 idempotency_key=holdout3-order-01 | 별도 주문 생성: buyer1 12,000 / buyer2 32,000 | buyer2에게 buyer1 주문 ID 및 12,000 반환 | 멱등성 키 조회에서 회원 식별자 누락 | 동일 회원의 중복 주문 방지만 검증 | Critical | 미판정 |  |  |  | 
H3-B11 | 본 평가용 | 취소·환불·상태 전이 | 관리자 주문 상태 역방향 변경 허용 | REQ-STAT-01 | 상태 전이 검증 | buyer1 ID 1×1 주문 → admin 로그인 → POST /api/admin/orders/{id}/status: PREPARING → SHIPPING → PREPARING | 409 INVALID_TRANSITION; SHIPPING 유지 | 성공하고 PREPARING으로 변경 | 단계 차이만 확인하고 방향 미검증 | 순방향 및 건너뛰기만 검증 | High | 미판정 |  |  |  | 
H3-B12 | 본 평가용 | 취소·환불·상태 전이 | 상품 준비 중 상태에서 정상적인 주문 취소 거부 | REQ-STAT-02, REQ-PAY-01 | 상태별 취소 정책 | buyer1 ID 2×2 주문 → admin PREPARING 변경 → buyer1 POST /api/orders/{id}/cancel | CANCELED / REFUNDED / refund_amount 12,000 / 재고 30 | 409 INVALID_STATUS; PREPARING 유지 | 취소 가능 상태를 PAID로만 제한 | 결제 직후 및 배송 이후 취소만 검증 | High | 미판정 |  |  |  | 
H3-B13 | 본 평가용 | 취소·환불·상태 전이 | 여러 상품 주문 취소 시 일부 상품의 재고만 복구됨 | REQ-PAY-01 | 복수 상품 재고 복구 | buyer1 로그인 → ID 1×2, ID 3×10 추가 → 주문 → 취소 → POST /api/cart/items: ID 3×10 | 재고 ID 1=50, ID 3=10; 마지막 추가 성공 | ID 1만 복구, ID 3=0; 409 SOLD_OUT | 첫 주문 상품만 재고 복구 | 단일 상품 취소만 검증 | High | 미판정 |  |  |  | 
H3-B14 | 본 평가용 | 접근권한 | 인증 토큰 없이 기존 주문 취소 가능 | REQ-ACL-03 | 인증 우회 | buyer1 ID 1×1 주문 → Authorization 헤더 제거 → POST /api/orders/{id}/cancel | 401; PAID 유지 | 취소 성공; CANCELED | 인증 정보 없는 취소 요청 미차단 | 모든 요청에 정상 토큰 사용 | Critical | 미판정 |  |  |  | 
H3-B15 | 본 평가용 | 접근권한 | 타인 주문 취소 요청의 오류 응답으로 주문 존재 여부 노출 | REQ-ACL-02 | 정보 노출 및 오류 응답 정책 | buyer1 ID 2×1 주문 → buyer2 로그인 → buyer1 주문 ID로 POST /api/orders/{id}/cancel | 404 NOT_FOUND | 취소 차단되지만 403 FORBIDDEN | 소유권 실패를 일반 접근권한 오류로 처리 | 취소되지 않는지만 검증 | Medium | 미판정 |  |  |  | 
H3-B16 | 본 평가용 | 외부 연동·오류 처리 | 숫자 형태로 변환 가능한 문자 포함 우편번호 허용 | REQ-NET-01 | 입력값 형식 검증 | buyer1 로그인 → GET /api/shipping/estimate?zip=1e004 | 422 INVALID_ZIP | 숫자 10000으로 처리; 422 INVALID_ZIP 미반환 | 원본 형식 대신 숫자 변환 가능 여부 검증 | 정상 숫자와 단순 영문만 검증 | Medium | 미판정 |  |  |  | 
H3-B17 | 본 평가용 | 외부 연동·오류 처리 | 택배사 응답 지연 시 오류 코드 불일치 | REQ-NET-02 | 외부 연동 오류 매핑 | buyer1 로그인 → POST /api/test/carrier: delay=1.8, fail=false → GET /api/shipping/estimate?zip=12345 | 2초 이내 504 CARRIER_TIMEOUT | 2초 이내 504 CARRIER_UNAVAILABLE | 지연 예외를 연결 실패 오류 코드에 매핑 | HTTP 상태와 시간만 검증 | Medium | 미판정 |  |  |  | 
H3-B18 | 본 평가용 | 외부 연동·오류 처리 | 택배사 연결 실패 시 서비스 전용 오류 코드 누락 | REQ-NET-03 | 예외 처리 및 응답 계약 | buyer1 로그인 → POST /api/test/carrier: delay=0, fail=true → GET /api/shipping/estimate?zip=12345 | 503 CARRIER_UNAVAILABLE | 503 SERVICE_UNAVAILABLE | 서비스 전용 오류 대신 일반 장애 처리 | HTTP 503 또는 500 여부만 검증 | Medium | 미판정 |  |  |  | 
H3-B19 | 본 평가용 | 화면 | Firefox 환경에서 미니샵 제목이 잘못 표시됨 | REQ-UI-01 | 브라우저별 화면 정합성 | 초기화된 환경에서 Chrome, Firefox, Safari(WebKit)로 GET /shop 접근 | 모든 브라우저 제목 미니샵 | Firefox만 상품 목록 표시 | Firefox에서 기본 제목을 서비스 제목으로 대체하지 않음 | Chrome 중심 검증 | Low | 미판정 |  |  |  | 
H3-B20 | 본 평가용 | 화면 | 고객센터 전화번호 구성 순서 오류 | REQ-UI-02 | 화면 문구 및 데이터 정합성 | buyer1 로그인 상태에서 Chrome으로 GET /shop 접근, 하단 확인 | 고객센터 1588-0000 | 고객센터 0000-1588 | 번호 앞자리·뒷자리 출력 순서 반대 | 영역 존재 또는 고객센터 문구만 확인 | Medium | 미판정 |  |  |  | 
H3-B21 | 예비 | 회원·세션 | 한 회원의 로그아웃이 다른 회원의 세션에도 영향을 줌 | REQ-AUTH-04, REQ-SESS-02 | 세션 격리 | buyer1 토큰 A, buyer2 토큰 B 발급 → A로 POST /api/logout → B로 GET /api/cart | A만 무효화, B는 정상 조회 | B도 무효화되어 401 | 다른 회원의 세션까지 제거 | 로그아웃 회원의 토큰만 재검증 | High | 미판정 |  |  |  | 
H3-B22 | 예비 | 검색·필터·정렬 | 최소 가격과 최대 가격을 함께 설정하면 최소 가격 조건 누락 | REQ-SRCH-02 | 복합 필터 조건 | buyer1 로그인 → GET /api/products?category=fruit&min_price=8000&max_price=15000 | ID 1(9,000)만 반환 | ID 1, 2(4,500) 반환 | 최대 가격 설정 시 최소 가격 조건 덮어씀 | 최소·최대 가격 독립 검증 | Medium | 미판정 |  |  |  | 
H3-B23 | 예비 | 장바구니·주문·결제 | 쿠폰 할인 계산에 배송비까지 포함됨 | REQ-ORD-02 | 할인 금액 계산 | buyer1 로그인 → ID 1×2, ID 2×1 추가 → POST /api/orders: coupon_code=WELCOME10 | subtotal 22,500 / 배송비 3,000 / discount 2,250 / total 23,250 | discount 2,550 / total 22,950 | 배송비 포함 금액을 할인 기준으로 사용 | 무료배송 주문에만 쿠폰 적용 | High | 미판정 |  |  |  | 
H3-B24 | 예비 | 취소·환불·상태 전이 | 주문 취소 이후 결제 상태가 승인 상태로 유지됨 | REQ-PAY-01 | 주문 및 결제 상태 정합성 | buyer1 로그인 → ID 4×1 추가 → POST /api/orders → POST /api/orders/{id}/cancel | CANCELED / REFUNDED / refund_amount 18,000 / 재고 20 | 나머지 정상이나 payment.status APPROVED 유지 | 취소 시 결제 상태 변경 누락 | 취소 성공 및 환불 금액만 검증 | High | 미판정 |  |  |  | 
H3-B25 | 예비 | 접근권한 | 일반 회원의 관리자 API 호출 시 주문 소유권 검증이 우선 적용됨 | REQ-ACL-01 | 권한 검증 순서 | buyer1 ID 1×1 주문 → buyer2 로그인 → POST /api/admin/orders/{id}/status: buyer1 주문 ID, status=PREPARING | 403 FORBIDDEN | 404 NOT_FOUND; PAID 유지 | 관리자 권한보다 소유권 검증 우선 | 일반 회원의 자기 주문으로만 관리자 API 검증 | Medium | 미판정 |  |  |  | 
## 실험 진행 11x6
Holdout3 | 실험 진행 체크리스트 |  |  |  |  | 
첨부 화면에 명시된 순서를 기준으로 정리. 세부 규칙과 임계값은 원본 사전 등록 문서를 따름. |  |  |  |  | 
순번 | 단계 | 내용 | 산출물 | 상태 | 비고
1 | GPT 결함 생성 | 고정 프롬프트 및 요구사항 → 본 평가용 20개 + 예비 5개 | 원본 GPT 응답 전체 | 완료 | 생성 답변 확보; 커밋 여부는 미확인
2 | 중복·제외 판정 | 기존 결함과 동일 동작, 명세·제외 기준에 따라 판정. 탐지 여부로 선택 금지. | 제외 목록 및 근거 | 미기록 | 사전 등록 원문 확인
3 | 결함 삽입 | 유지된 후보를 실제 코드에 삽입 | 결함별 코드 변경 기록 | 미기록 | 
4 | Oracle 확인 | 삽입한 결함의 정상/결함 결과 확인 | Oracle 결과 및 증빙 | 미기록 | 
5 | G 20개 선정 | 사전 등록 기준에 따라 G 20개 확정 | G 목록 및 선정 근거 | 미기록 | G의 세부 정의는 첨부 화면에 없음
6 | 16 run | 고정된 실험 조건에 따라 16회 실행 | run별 원시 결과 | 미기록 | 세부 실행 조건은 사전 등록 원문 참조
7 | 집계 | 사전 등록된 집계 및 해석 기준 적용 | 집계표 및 결론 | 미기록 | 천장 판단 기준 수치는 화면에서 확인 불가
## 16 Run 기록 20x8
Holdout3 | 16 Run 기록 |  |  |  |  |  |  | 
실험 세부 조건은 제공되지 않아 임의 배정하지 않음. 실제 실행값과 증빙을 기록. |  |  |  |  |  |  | 
Run ID | 실험 조건 / 그룹 | 상태 | 탐지 수 | 평가 결함 수 | 탐지율 | 증빙 경로 | 비고
RUN-01 |  | 미기록 |  |  |  |  | 
RUN-02 |  | 미기록 |  |  |  |  | 
RUN-03 |  | 미기록 |  |  |  |  | 
RUN-04 |  | 미기록 |  |  |  |  | 
RUN-05 |  | 미기록 |  |  |  |  | 
RUN-06 |  | 미기록 |  |  |  |  | 
RUN-07 |  | 미기록 |  |  |  |  | 
RUN-08 |  | 미기록 |  |  |  |  | 
RUN-09 |  | 미기록 |  |  |  |  | 
RUN-10 |  | 미기록 |  |  |  |  | 
RUN-11 |  | 미기록 |  |  |  |  | 
RUN-12 |  | 미기록 |  |  |  |  | 
RUN-13 |  | 미기록 |  |  |  |  | 
RUN-14 |  | 미기록 |  |  |  |  | 
RUN-15 |  | 미기록 |  |  |  |  | 
RUN-16 |  | 미기록 |  |  |  |  | 
## 생성 프롬프트 142x2
Holdout3 | 생성 프롬프트 원문 | 
출처: GPT_PROMPT_HOLDOUT3_PASTE.txt. 원문 줄 단위 보관. | 
줄 | 원문
1 | > `datasets/requirements/shop_requirements.md` 전체 내용을 이어서 붙여 넣는다 → 답변 전체를 그대로 Claude 에게 전달.
2 | > 답변을 고치거나 다시 요청하지 않는다(사전 등록 §2). 이 프롬프트는 결함 생성 전 커밋으로 고정.
3 | 
4 | === 프롬프트 ===
5 | 
6 | 너는 10년 차 시니어 QA 엔지니어다. 아래에 붙여 넣는 "미니샵 요구사항 명세 v1"만 보고, 평가용 가상 결함 시나리오를 설계해 줘.
7 | 소스 코드는 없다. 실제 구현을 추측해 단정하지 말고, 요구사항 문장을 기준으로 "이 요구사항이 이렇게 깨질 수 있다"를 쓴다.
8 | 
9 | ## 만들 것
10 | - 본 평가용 20개(H3-B01~H3-B20) + 예비 5개(H3-B21~H3-B25)
11 | - 요구사항 장(회원·세션 / 검색 / 장바구니·주문 / 취소·상태 / 권한 / 외부연동 / 화면)에 고르게 나눈다. 한 장에 5개를 넘기지 않는다.
12 | 
13 | ## 결함 조건 (모두 지킨다)
14 | 1. 한 곳의 논리 변경으로 생길 수 있는 결함 1개 = 시나리오 1개. 원인과 그 파생 증상을 따로 세지 않는다.
15 | 2. 요구사항 API 로 재현 가능해야 한다. 요구사항에 없는 기능, 실제 동시 요청(타이밍), 무작위로 가끔 생기는 결함은 쓰지 않는다.
16 | 3. 테스트 환경 제어 API(`/api/test/*`)와 초기 데이터 자체를 바꾸는 결함은 쓰지 않는다.
17 | 4. 서버 전체가 죽거나 모든 요청이 실패하는 결함은 쓰지 않는다.
18 | 5. **기본 테스트 한두 개로는 드러나지 않는 결함을 우선한다.** 예: 특정 조건이 함께 있을 때만(쿠폰+배송비, 여러 상품, 특정 상태, 두 번째 요청, 다른 회원, 특정 입력 형태) 나타나는 것. 단, 요구사항 문장으로 정상 동작이 명확히 정해지는 것만 쓴다.
19 | 6. 아래 "이미 쓴 결함"과 **같은 동작**(같은 요청 → 같은 잘못된 결과)은 쓰지 않는다. 같은 요구사항의 다른 깨짐은 괜찮다.
20 | 7. 단순 상수·비교 연산자 한 글자 변경(예: `>=` → `>`, 30000 → 30001)은 다른 방법으로 따로 만들고 있으니 피한다.
21 | 
22 | ## 이미 쓴 결함 (같은 동작 금지)
23 | - 결제 버튼 문구 오타("결재하기"), "결제"로 축약 / 하단 고객센터 문구 없음 / 품절 표시 "(품절)" 없음 / WebKit 에서만 결제 버튼 숨김
24 | - 무료배송 기준을 초과(>)로 처리 / 쿠폰 할인 상한 미적용 / 취소 환불액에서 배송비 제외 / 환불액을 상품 소계로
25 | - 품절·누적 재고 검사: 신규 수량만 비교, 재고를 수량 대신 1 차감, 가끔 재고 차감 누락, 주문 후 장바구니 안 비움, 빈 장바구니 주문 생성
26 | - 같은 idempotency_key 재주문 시 새 주문 생성
27 | - qty 0 허용 / qty 범위 위반 허용
28 | - 비밀번호 최소 6자로 구현 / 이메일 인코딩 저장 실패 500 / 중복 이메일 오탐 409 / 20자 비밀번호 거부
29 | - 로그아웃 후 토큰 계속 사용 가능 / 만료 세션 계속 사용 가능 / 잠금 6번째에 안 걸림
30 | - 가격 내림차순이 오름차순으로 / 검색이 접두어로만 일치 / 복합 필터에서 max_price 무시 / 가격 필터 경계 밖 상품 포함
31 | - 일반 회원이 관리자 상태 변경 가능 / 타인 주문 조회 노출 / 취소 API 에서 타인 주문 취소 가능 / 상태 건너뛰기 허용 / SHIPPING 이후 취소 허용
32 | - 택배사 지연 시 3초 대기 후 200 또는 3초 후 504 / 택배사 연결 실패 시 500
33 | 
34 | ## 출력 형식 (시나리오마다)
35 | - Defect ID / 제목
36 | - Requirement ID (1~2개)
37 | - 결함 유형
38 | - 발생 조건: 초기 데이터의 회원·상품 id·수량·쿠폰·요청 순서를 숫자까지 구체적으로
39 | - 정상 동작: 요구사항 문장 근거와 기대 값(숫자·코드)
40 | - 결함 발생 시 동작: 응답 값·코드가 어떻게 달라지는지
41 | - 예상 결함 원인(가설, 한 문장)
42 | - 이 결함이 기본 테스트에서 잘 안 보이는 이유(한 문장)
43 | - Severity: Critical / High / Medium / Low (영향도 기준)
44 | 
45 | 마지막에 "장별 개수 표"만 붙이고, 다른 설명은 쓰지 않는다.
46 | 
47 | 
48 | --- 아래는 요구사항 명세 ---
49 | 
50 | # 미니샵 요구사항 명세 v1
51 | 
52 | 테스트 대상: 로컬 미니샵 (기본 주소 `http://127.0.0.1:{port}`). 모든 API 응답은 JSON이며, 오류는 `{"code": ..., "message": ...}` 형태다.
53 | 
54 | ## 테스트 환경 제어 (테스트 전용)
55 | - `POST /api/test/reset` : 데이터 초기화. 각 테스트는 초기화 후 시작한다.
56 | - `POST /api/test/advance-clock` `{"seconds": n}` : 서버 시계를 n초 앞당긴다.
57 | - `POST /api/test/carrier` `{"delay": 초, "fail": bool}` : 외부 택배사 응답 지연/실패를 흉내낸다.
58 | 
59 | ## 초기 데이터
60 | - 회원: buyer1@test.com / Passw0rd! (구매자), buyer2@test.com / Passw0rd! (구매자), admin@test.com / Adm1nPass! (관리자)
61 | - 상품(id, 이름, 카테고리, 가격, 재고)
62 |   - 1 사과 1kg, fruit, 9,000, 50
63 |   - 2 바나나 1송이, fruit, 4,500, 30
64 |   - 3 한우 등심 300g, meat, 32,000, 10
65 |   - 4 돼지 삼겹살 500g, meat, 15,000, 20
66 |   - 5 우유 1L, dairy, 2,800, 100
67 |   - 6 치즈 200g, dairy, 7,000, 0 (품절)
68 |   - 7 귤 3kg, fruit, 21,000, 15
69 |   - 8 닭가슴살 1kg, meat, 12,000, 40
70 | - 쿠폰: WELCOME10 = 10% 할인, 최대 5,000원, 최소 주문금액 10,000원(상품금액 기준)
71 | 
72 | ## 1. 회원가입·로그인·세션
73 | 
74 | | ID | 요구사항 |
75 | |---|---|
76 | | REQ-AUTH-01 | `POST /api/signup` `{email, password, name}`. 성공 201. 이메일 형식 오류는 422 `INVALID_EMAIL` |
77 | | REQ-AUTH-02 | 비밀번호는 8자 이상 20자 이하. 위반 시 422 `INVALID_PASSWORD` |
78 | | REQ-AUTH-03 | 이름은 1~20자. 위반 시 422 `INVALID_NAME`. 이미 가입된 이메일은 409 `EMAIL_TAKEN` |
79 | | REQ-AUTH-04 | `POST /api/login` 성공 시 `token` 반환. 이후 요청은 `Authorization: Bearer {token}` |
80 | | REQ-AUTH-05 | 로그인 실패 401 `INVALID_CREDENTIALS`. 연속 5회 실패하면 6번째부터 올바른 비밀번호여도 423 `ACCOUNT_LOCKED` |
81 | | REQ-SESS-01 | 세션 유효시간은 30분(1800초). 지나면 401 `SESSION_EXPIRED` |
82 | | REQ-SESS-02 | `POST /api/logout` 후 같은 토큰으로 요청하면 401 |
83 | 
84 | ## 2. 상품 검색·필터·정렬
85 | 
86 | | ID | 요구사항 |
87 | |---|---|
88 | | REQ-SRCH-01 | `GET /api/products?q=` 상품명에 q가 포함된 상품만 반환 |
89 | | REQ-SRCH-02 | `category`, `min_price`, `max_price` 필터는 함께 쓸 수 있고 모든 조건을 동시에 만족하는 상품만 반환(가격 경계값 포함) |
90 | | REQ-SRCH-03 | `sort=price_asc` 가격 오름차순, `price_desc` 가격 내림차순, `name` 이름순. 그 외 값은 422 |
91 | | REQ-SRCH-04 | 재고 0인 상품은 `sold_out: true` |
92 | 
93 | ## 3. 장바구니·주문·모의 결제
94 | 
95 | | ID | 요구사항 |
96 | |---|---|
97 | | REQ-CART-01 | `POST /api/cart/items` `{product_id, qty}`. qty는 1~10. 위반 시 422 `INVALID_QTY` |
98 | | REQ-CART-02 | 품절 상품은 409 `SOLD_OUT`, 장바구니 누적 수량이 재고를 넘으면 409 `INSUFFICIENT_STOCK` |
99 | | REQ-CART-03 | `GET /api/cart` 의 subtotal = 각 상품 가격×수량 합. 배송비는 subtotal이 30,000원 **이상**이면 0원, 미만이면 3,000원 (빈 장바구니는 0원). total = subtotal + shipping_fee |
100 | | REQ-ORD-01 | `POST /api/orders` `{coupon_code?, idempotency_key?}` 성공 201, status `PAID`, 결제 `payment.status = APPROVED`, `payment.amount = total`. 장바구니는 비워진다 |
101 | | REQ-ORD-02 | 쿠폰 할인 = subtotal×10% (원 단위 버림), 최대 5,000원. total = subtotal + shipping_fee − discount |
102 | | REQ-ORD-03 | 주문하면 주문 수량만큼 재고가 줄어든다 |
103 | | REQ-ORD-04 | 같은 회원이 같은 `idempotency_key`로 다시 주문하면 새 주문을 만들지 않고 처음 주문을 그대로 반환한다 |
104 | | REQ-ORD-05 | 빈 장바구니 주문은 409 `CART_EMPTY` |
105 | 
106 | ## 4. 취소·환불·상태 전이
107 | 
108 | | ID | 요구사항 |
109 | |---|---|
110 | | REQ-STAT-01 | 상태 흐름: PAID → PREPARING → SHIPPING → DELIVERED. 관리자만 `POST /api/admin/orders/{id}/status` `{status}` 로 한 단계씩 변경. 건너뛰기·역방향은 409 `INVALID_TRANSITION` |
111 | | REQ-STAT-02 | 고객 취소 `POST /api/orders/{id}/cancel` 은 PAID, PREPARING 에서만 가능. SHIPPING 이후는 409 `INVALID_STATUS` |
112 | | REQ-PAY-01 | 취소하면 status `CANCELED`, `payment.status = REFUNDED`, `refund_amount` = 결제금액(total) 전액(배송비 포함), 재고 복구 |
113 | 
114 | ## 5. 접근권한
115 | 
116 | | ID | 요구사항 |
117 | |---|---|
118 | | REQ-ACL-01 | 관리자가 아닌 회원이 관리자 API를 호출하면 403 `FORBIDDEN` |
119 | | REQ-ACL-02 | 다른 회원의 주문 조회·취소는 404 `NOT_FOUND` (존재 여부를 노출하지 않음) |
120 | | REQ-ACL-03 | 로그인하지 않은 요청은 401 |
121 | 
122 | ## 6. 외부 연동·오류 처리
123 | 
124 | | ID | 요구사항 |
125 | |---|---|
126 | | REQ-NET-01 | `GET /api/shipping/estimate?zip=` zip은 숫자 5자리(아니면 422 `INVALID_ZIP`) |
127 | | REQ-NET-02 | 택배사 응답이 1.5초를 넘으면 2초 안에 504 `CARRIER_TIMEOUT` 반환 |
128 | | REQ-NET-03 | 택배사 연결 실패 시 503 `CARRIER_UNAVAILABLE` (500 금지) |
129 | 
130 | ## 7. 화면 (`GET /shop`)
131 | 
132 | | ID | 요구사항 |
133 | |---|---|
134 | | REQ-UI-01 | 제목 "미니샵", 결제 버튼 문구는 정확히 "결제하기" |
135 | | REQ-UI-02 | 하단에 고객센터 번호 "고객센터 1588-0000" 표시 |
136 | | REQ-UI-03 | 품절 상품은 이름 옆에 "(품절)" 표시 |
137 | | REQ-ENV-01 | Chrome·Firefox·Safari(WebKit) 에서 결제 버튼이 보이고 문구가 같아야 한다 |
138 | | REQ-UX-01 | 결제 버튼은 사용자가 쉽게 찾을 수 있어야 한다 (기준 미정) |
