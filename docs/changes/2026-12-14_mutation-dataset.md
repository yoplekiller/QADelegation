# 2026-12-14 변형(mutation) 결함 데이터셋 + 신호 기준 탐지

| 파일 | 내용 |
|---|---|
| `qadf/mutation.py` (신규) | sut/app.py 기능 코드 한 곳 변형 생성(ROR·CRP·LCR·UOI·AOR), 결함 스위치·테스트 엔드포인트·초기 데이터 제외, 바이트 오프셋 치환·컴파일 확인, ID 해시 분할 |
| `qadf/runner.py` | `load_faults(fault_set)`·`load_mutants`(source_sha 불일치 시 거부), 변형 소스를 `runs/_mutant_src/` 에 써서 uvicorn 기동 |
| `qadf/cli.py` | `mutants generate|verify`(검증 계획으로 정답 확정), `run --fault-set hand|mutation|all` |
| `plans/oracle_supplement.yaml` (신규) | 정답 검증 보강 계획 6개(이름 길이·세션 1800.5초·재고=수량·이름순·빈 장바구니·1.2초 응답). 평가자 전용 |
| `datasets/ground_truth/mutants.yaml` (신규) | 변형 80개, 검증 75개(dev 57 / holdout 18), 요구사항·심각도·영역은 검증 계획 관측으로 확정 |
| `qadf/evaluate/systematic.py` | 보조 탐지 지표(엄격/증상/이상 신호), 미탐 원인 '실행 결과 해석 오류'(BLOCKED 폭증), 증상만 잡은 경우 근거 표시, 경계 원인 추정에 ROR·CRP 변형 포함 |
| `qadf/report/export.py` | 탐지 기준 3종 표 |
| tests | `test_mutation.py` 6개, `test_spec2.py` 신호 테스트 1개 (46 passed) |
| 문서 | EVALUATION §1 변형 정답 절차·편향, RESULTS §1D, SPEC_V2_GAP §18·§19 |

## 측정 중 발견
- `not (...)` 제거 변형이 괄호를 깨뜨림 → 'not ' 만 제거하도록 수정
- 1차 정답 검증 64/80: 기준선 계획이 이름 길이·세션 직후 등 경계를 안 봐서 실제 결함이 정답에서 빠짐 → 보강 계획 추가 후 75/80
- M031(로그인 실패)에서 AI 테스트가 BLOCKED 로만 끝나 엄격 미탐 → 신호 기준 보조 지표와 원인 분류 추가(엄격 지표는 그대로)

## 실측
- 정답 검증 2회(각 약 10분), Gemini 계획 2개 × 변형 dev 57개 × 3회(각 약 27분). LLM 호출 0원.
