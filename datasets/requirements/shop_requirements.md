# 미니샵 요구사항 명세 v1

테스트 대상: 로컬 미니샵 (기본 주소 `http://127.0.0.1:{port}`). 모든 API 응답은 JSON이며, 오류는 `{"code": ..., "message": ...}` 형태다.

## 테스트 환경 제어 (테스트 전용)
- `POST /api/test/reset` : 데이터 초기화. 각 테스트는 초기화 후 시작한다.
- `POST /api/test/advance-clock` `{"seconds": n}` : 서버 시계를 n초 앞당긴다.
- `POST /api/test/carrier` `{"delay": 초, "fail": bool}` : 외부 택배사 응답 지연/실패를 흉내낸다.

## 초기 데이터
- 회원: buyer1@test.com / Passw0rd! (구매자), buyer2@test.com / Passw0rd! (구매자), admin@test.com / Adm1nPass! (관리자)
- 상품(id, 이름, 카테고리, 가격, 재고)
  - 1 사과 1kg, fruit, 9,000, 50
  - 2 바나나 1송이, fruit, 4,500, 30
  - 3 한우 등심 300g, meat, 32,000, 10
  - 4 돼지 삼겹살 500g, meat, 15,000, 20
  - 5 우유 1L, dairy, 2,800, 100
  - 6 치즈 200g, dairy, 7,000, 0 (품절)
  - 7 귤 3kg, fruit, 21,000, 15
  - 8 닭가슴살 1kg, meat, 12,000, 40
- 쿠폰: WELCOME10 = 10% 할인, 최대 5,000원, 최소 주문금액 10,000원(상품금액 기준)

## 1. 회원가입·로그인·세션

| ID | 요구사항 |
|---|---|
| REQ-AUTH-01 | `POST /api/signup` `{email, password, name}`. 성공 201. 이메일 형식 오류는 422 `INVALID_EMAIL` |
| REQ-AUTH-02 | 비밀번호는 8자 이상 20자 이하. 위반 시 422 `INVALID_PASSWORD` |
| REQ-AUTH-03 | 이름은 1~20자. 위반 시 422 `INVALID_NAME`. 이미 가입된 이메일은 409 `EMAIL_TAKEN` |
| REQ-AUTH-04 | `POST /api/login` 성공 시 `token` 반환. 이후 요청은 `Authorization: Bearer {token}` |
| REQ-AUTH-05 | 로그인 실패 401 `INVALID_CREDENTIALS`. 연속 5회 실패하면 6번째부터 올바른 비밀번호여도 423 `ACCOUNT_LOCKED` |
| REQ-SESS-01 | 세션 유효시간은 30분(1800초). 지나면 401 `SESSION_EXPIRED` |
| REQ-SESS-02 | `POST /api/logout` 후 같은 토큰으로 요청하면 401 |

## 2. 상품 검색·필터·정렬

| ID | 요구사항 |
|---|---|
| REQ-SRCH-01 | `GET /api/products?q=` 상품명에 q가 포함된 상품만 반환 |
| REQ-SRCH-02 | `category`, `min_price`, `max_price` 필터는 함께 쓸 수 있고 모든 조건을 동시에 만족하는 상품만 반환(가격 경계값 포함) |
| REQ-SRCH-03 | `sort=price_asc` 가격 오름차순, `price_desc` 가격 내림차순, `name` 이름순. 그 외 값은 422 |
| REQ-SRCH-04 | 재고 0인 상품은 `sold_out: true` |

## 3. 장바구니·주문·모의 결제

| ID | 요구사항 |
|---|---|
| REQ-CART-01 | `POST /api/cart/items` `{product_id, qty}`. qty는 1~10. 위반 시 422 `INVALID_QTY` |
| REQ-CART-02 | 품절 상품은 409 `SOLD_OUT`, 장바구니 누적 수량이 재고를 넘으면 409 `INSUFFICIENT_STOCK` |
| REQ-CART-03 | `GET /api/cart` 의 subtotal = 각 상품 가격×수량 합. 배송비는 subtotal이 30,000원 **이상**이면 0원, 미만이면 3,000원 (빈 장바구니는 0원). total = subtotal + shipping_fee |
| REQ-ORD-01 | `POST /api/orders` `{coupon_code?, idempotency_key?}` 성공 201, status `PAID`, 결제 `payment.status = APPROVED`, `payment.amount = total`. 장바구니는 비워진다 |
| REQ-ORD-02 | 쿠폰 할인 = subtotal×10% (원 단위 버림), 최대 5,000원. total = subtotal + shipping_fee − discount |
| REQ-ORD-03 | 주문하면 주문 수량만큼 재고가 줄어든다 |
| REQ-ORD-04 | 같은 회원이 같은 `idempotency_key`로 다시 주문하면 새 주문을 만들지 않고 처음 주문을 그대로 반환한다 |
| REQ-ORD-05 | 빈 장바구니 주문은 409 `CART_EMPTY` |

## 4. 취소·환불·상태 전이

| ID | 요구사항 |
|---|---|
| REQ-STAT-01 | 상태 흐름: PAID → PREPARING → SHIPPING → DELIVERED. 관리자만 `POST /api/admin/orders/{id}/status` `{status}` 로 한 단계씩 변경. 건너뛰기·역방향은 409 `INVALID_TRANSITION` |
| REQ-STAT-02 | 고객 취소 `POST /api/orders/{id}/cancel` 은 PAID, PREPARING 에서만 가능. SHIPPING 이후는 409 `INVALID_STATUS` |
| REQ-PAY-01 | 취소하면 status `CANCELED`, `payment.status = REFUNDED`, `refund_amount` = 결제금액(total) 전액(배송비 포함), 재고 복구 |

## 5. 접근권한

| ID | 요구사항 |
|---|---|
| REQ-ACL-01 | 관리자가 아닌 회원이 관리자 API를 호출하면 403 `FORBIDDEN` |
| REQ-ACL-02 | 다른 회원의 주문 조회·취소는 404 `NOT_FOUND` (존재 여부를 노출하지 않음) |
| REQ-ACL-03 | 로그인하지 않은 요청은 401 |

## 6. 외부 연동·오류 처리

| ID | 요구사항 |
|---|---|
| REQ-NET-01 | `GET /api/shipping/estimate?zip=` zip은 숫자 5자리(아니면 422 `INVALID_ZIP`) |
| REQ-NET-02 | 택배사 응답이 1.5초를 넘으면 2초 안에 504 `CARRIER_TIMEOUT` 반환 |
| REQ-NET-03 | 택배사 연결 실패 시 503 `CARRIER_UNAVAILABLE` (500 금지) |

## 7. 화면 (`GET /shop`)

| ID | 요구사항 |
|---|---|
| REQ-UI-01 | 제목 "미니샵", 결제 버튼 문구는 정확히 "결제하기" |
| REQ-UI-02 | 하단에 고객센터 번호 "고객센터 1588-0000" 표시 |
| REQ-UI-03 | 품절 상품은 이름 옆에 "(품절)" 표시 |
| REQ-ENV-01 | Chrome·Firefox·Safari(WebKit) 에서 결제 버튼이 보이고 문구가 같아야 한다 |
| REQ-UX-01 | 결제 버튼은 사용자가 쉽게 찾을 수 있어야 한다 (기준 미정) |
