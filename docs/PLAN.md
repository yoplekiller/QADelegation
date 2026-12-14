# 구현 계획 (2026-12-14)

## 0. 기존 저장소 분석 결과

| 저장소 | 재사용할 것 | 재사용하지 않는 이유 / 방식 |
|---|---|---|
| CommerceQAToolkit | 커머스 도메인 규칙(배송비·쿠폰·상태 전이·판매자 권한) 설계 경험 | 공개 데모로 운영 중인 코드에 결함 스위치를 넣으면 운영 코드가 오염된다. → 같은 도메인 규칙을 축소한 **격리된 테스트 대상 앱(sut/)** 을 새로 둔다 |
| AutoUIQA | LLM 비용 기록 방식(가격 미설정이면 토큰만 기록, 추정값을 청구액으로 쓰지 않음) | 그대로 같은 원칙 적용 |
| AutoTC | Gemini 호출(OpenAI 호환 엔드포인트, `GEMINI_API_KEY`) | 의존성 없이 httpx로 같은 엔드포인트 호출 |
| DefectLens / PlaywrightQA | Playwright 증빙(스크린샷) 수집 | 실행기에서 chromium/firefox/webkit 사용 |

## 1. MVP 범위 (이번에 실제로 만들고 돌리는 것)

1. `sut/` 테스트 대상 미니샵 (FastAPI, 메모리 저장). 결함은 환경변수 `QADF_FAULTS`로만 켠다.
2. `datasets/requirements/` AI에게 보이는 요구사항 문서 + 요구사항 위험 메타.
3. `datasets/ground_truth/faults.yaml` 결함 16개(dev 6 / holdout 10). 실행 엔진은 이 경로를 읽지 않는다(코드로 차단·테스트).
4. `qadf/` 엔진: 계획(Planner) → 실행(Executor, 코드 Assertion 우선) → 독립 검증(Reviewer) → 무결성 검사(Guard) → 평가(Metrics) → 위임 분류(Classifier) → 사람 개입 실험(Sampling) → 리포트(CSV/JSON/MD/HTML).
5. LLM 제공자: `mock`(파이프라인 검증용, 성능으로 기록 금지), `gemini`(실제 측정, 사용자 승인 후).
6. CLI: `python -m qadf run | evaluate | classify | experiment | report | compare | human-sheet`.

## 2. 하지 않는 것 (MVP 밖)

- 실제 운영 서비스 대상 테스트
- 사람 수동 테스트 결과 생성(사람이 실제로 한 결과만 `human-ingest`로 넣는다)
- 여러 LLM 동시 비교 실측(구조만, 실측은 승인 후 1개 모델부터)

## 3. 순서

1. SUT + 요구사항 + Ground Truth
2. 실행기 + DSL + 증빙
3. 평가·분류·실험·리포트
4. 단위·통합 테스트
5. scripted 기준선으로 전체 파이프라인 실제 실행 → RESULTS.md
6. (승인 후) Gemini 계획 생성 실측
