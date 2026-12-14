# QA Delegation Framework (QADF)

AI가 수행한 테스트 결과를 **얼마나 믿을 수 있는지 측정**하고, 테스트마다 **AI에게 맡겨도 되는지, 사람이 봐야 하는지**를 근거와 함께 정하는 프레임워크입니다.

이 프로젝트가 답하려는 질문은 다음과 같습니다.

- AI 테스트 결과는 얼마나 믿을 수 있는가?
- AI가 못 찾는 결함은 무엇인가?
- 어떤 테스트를 완전히 맡길 수 있는가?
- 사람이 5~10%만 봐도 되는가?

5~10%는 **검증할 가설**입니다. 달성한 성과가 아닙니다.

> 실측 결과는 [RESULTS.md](RESULTS.md)에 있습니다. 숫자는 실제 실행한 것만 적었습니다. 시뮬레이션과 가정값은 표시를 붙여 구분했습니다.

## 구성

| 구성 | 위치 |
|---|---|
| 테스트 대상 미니샵 (FastAPI, 메모리 DB, 결함 스위치 16개) | `sut/` |
| 요구사항 33개 + 위험 메타 / 결함 Ground Truth 16개 (dev 6 · holdout 10) | `datasets/` |
| Planner · Executor · Independent Reviewer | `qadf/agents/` |
| 무결성 검사 / AI 컨텍스트 격리 | `qadf/guard.py`, `qadf/isolation.py` |
| 신뢰성 평가 / 위임 분류 / 사람 개입 실험 / 리포트 | `qadf/evaluate`, `qadf/delegation`, `qadf/experiments`, `qadf/report` |
| 분류 기준·임계값 설정 | `config/qadf.yaml` |
| 기준선 테스트 계획 (51개) | `plans/scripted_baseline.yaml` |

구조는 [ARCHITECTURE.md](ARCHITECTURE.md), 지표 정의는 [EVALUATION.md](EVALUATION.md)에 정리했습니다.

## 설치

```bash
pip install -r requirements.txt
python -m playwright install chromium firefox webkit
```

## 실행

```bash
# 1) 계획 실행: clean + 결함 변형마다 서버를 새로 띄워 같은 계획을 반복 실행
python -m qadf run --plan plans/scripted_baseline.yaml --split dev --repeats 3 --run-id baseline-dev
python -m qadf run --plan plans/scripted_baseline.yaml --split holdout --repeats 3 --run-id baseline-holdout

# 2) 평가 + 누락 분석 + 체계적 False PASS + 위임 분류 + 사람 개입 실험 + 배포 권고
#    + 리포트(JSON/CSV/MD/HTML) + TC 내보내기(reports/<name>/testcases/: CSV 5종 + testcases.xlsx)
#    사람 TC 는 기본 블라인드(AI 판정·미탐 이력 숨김). 보이려면 --show-ai-history
python -m qadf report --runs runs/baseline-dev runs/baseline-holdout --out reports/baseline

# 3) LLM이 계획 생성 (mock: 파이프라인 확인용 / gemini: 실측, GEMINI_API_KEY 필요·유료)
#    유료 호출 누적이 config llm.budget.max_total_krw(기본 1,000원)를 넘을 것 같으면 호출하지 않고 멈춤
python -m qadf plan --provider mock --out plans/generated/mock.json
python -m qadf plan --provider gemini --prompt-version v1 --out plans/generated/gemini_v1.json
python -m qadf run --plan plans/generated/gemini_v1.json --split dev --repeats 3

# 4) 사람 실측 검증(블라인드): 시트엔 AI 판정·Level·결함 여부가 없음. human_status(PASS/FAIL 또는 P/F)·minutes·evidence 입력
#    평가자 전용 대응표 human.csv.key.json 은 검증자에게 주지 않는다. 결과가 없으면 HUMAN_VALIDATION_PENDING
python -m qadf human-sheet --runs runs/baseline-dev --ratio 0.1 --strategy combined --out human.csv
python -m qadf report --runs runs/baseline-dev --out reports/with-human --human human.csv

# 5) 변형(mutation) 결함: 생성 → 검증 계획으로 정답 확정 → 메타데이터(결함군·위치·연산자·관측 가능성)
python -m qadf mutants generate && python -m qadf mutants verify && python -m qadf mutants annotate
python -m qadf run --plan plans/generated/gemini_v1.json --split dev --fault-set mutation --repeats 3 --run-id gemini_v1-mutdev

# 6) 계획 정적 검증(실행 전, LLM·정답 미사용) / LLM 계획 등록부(모델·프롬프트·해시·비용·성공 여부)
python -m qadf lint --plan plans/generated/gemini_v1.json --out reports/gemini_v1-mutdev/plan_lint.json
python -m qadf registry

# 7) 같은 결함 기준 비교(v1→v2 전이·회귀·McNemar). holdout 결과는 LLM 계획이면 봉인 — v2 고정 후 --unseal-holdout
python -m qadf compare reports/gemini_v1-mutdev/report.json reports/gemini_v2-mutdev/report.json --out reports/compare_v1_v2.md

# 8) 요구사항 단위 위임 이력 기록(runs/delegation_history.jsonl, 추가만). 근거 없는 자동 상향은 UPGRADE_HELD
python -m qadf report --runs runs/gemini_v1-mutdev --out reports/gemini_v1-mutdev --record-history

# 테스트
python -m pytest
```

## 판정 상태

판정은 `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`, `INCONCLUSIVE` 다섯 가지입니다. 실행하지 못했거나 검증 기준이 없는 테스트는 PASS가 되지 않습니다. 사람 검증이 필수인 테스트(L3·L4)는 TC 내보내기에서 `HUMAN_REVIEW_PENDING`으로 표시됩니다.

## 평가 지표

- 결함 탐지: Precision, Recall(결함 단위 / 결함×반복), F1, FPR, FNR
- 세부 탐지율: 심각도별, 영역별, dev/holdout별
- 실행 품질: 요구사항 커버리지, 실행률, 반복 판정 일관성, 판정-증빙 일치율, 무결성 위반 수
- 비용: 실행 시간, LLM 토큰·비용
- 판정 정확성(요구사항 단위): TP/TN/FP/FN, Accuracy, **False PASS Rate**, Miss Rate, 고유 결함 미탐률과 단측 95% 상한
- 체계적 False PASS: 반복 전부 PASS인데 실제 결함 → 일관성 100%·정확성 0%로 따로 표시
- 누락 분석(정답지 미사용): 요구사항·경계값·예외 코드·권한 커버리지
- 신뢰도 표시: 모든 비율에 Wilson 95% CI를 붙이고, 표본이 기준 미달이면 `RELIABILITY_NOT_ESTABLISHED`로 표시합니다.

## 위임 분류 기준

| Level | 의미 |
|---|---|
| L1 `AI_AUTONOMOUS` | 객관 기준 있음, 신뢰성 확립, 위험 허용 범위 |
| L2 `AI_WITH_SAMPLING` | AI 전체 수행 + 사람 표본 검증 |
| L3 `AI_WITH_HUMAN_REVIEW` | 사람 독립 재검증 필수 |
| L4 `HUMAN_REQUIRED` | 기준 모호·주관 판단·검증 기준 없음 |

- 종합 점수(가중치·임계값은 설정 파일)보다 **강제 승격 규칙이 우선**합니다.
- 강제 승격 대상: 보안, critical 영향, 심각 결함 미탐 이력, 증빙 불일치, 신뢰성 미확립 등.
- 테스트마다 판단 근거와 사람 개입 이유, 위임 확대에 필요한 추가 검증이 함께 출력됩니다.
- L1은 점수 외에 §21 후보 기준(탐지율 99%, 미탐 상한 1% 등)을 모두 채워야 합니다. 미탐 0건으로 상한 1%를 보이려면 독립 결함이 299개 필요해서, 지금 데이터로는 L1이 나오지 않습니다.
- 명세 v2 대비 구현 현황: `docs/SPEC_V2_GAP.md`

## 제약 사항

- 결함이 16개라 영역별 표본이 작습니다. 그래서 대부분 영역이 `UNESTABLISHED`이고, 지금 데이터로는 L1이 나오지 않는 것이 정상입니다.
- `plans/scripted_baseline.yaml`은 결함 목록을 아는 작성자(Claude)가 썼습니다. 이 기준선 수치는 AI 독립 평가가 아닙니다. AI 성능은 LLM Planner 실측으로만 기록합니다.
- 사람 개입 비율 실험은 사람 실측이 없어 **시뮬레이션(완벽한 사람 가정 = 상한)**입니다. 사람 시간도 가정값입니다.
- 실제 LLM 실행에는 `GEMINI_API_KEY`가 필요합니다(유료). mock 결과는 모델 성능으로 기록하지 않습니다.
- 운영 서비스가 아닌 로컬 격리 서버만 대상으로 합니다.
