# QA Delegation Framework (QADF)

**AI가 만든 테스트를 어디까지 믿을 수 있는지** 실측하는 프레임워크입니다.
가상 쇼핑몰(SUT)에 결함을 스위치로 심고, LLM이 요구사항만 보고 만든 테스트 계획을 돌려 무엇을 잡고 무엇을 놓치는지 결함 단위로 잽니다.
평가에 쓰는 결함은 개선을 고정한 뒤 한 번만 씁니다(holdout). 판정 기준은 결과를 보기 전에 문서로 고정했습니다(사전 등록).

> 모든 숫자는 실제 실행 결과입니다. 상세: [RESULTS.md](RESULTS.md) · holdout 1~6 통합: [docs/HOLDOUT_SUMMARY.md](docs/HOLDOUT_SUMMARY.md)
> LLM 비용은 계획 생성에만 들었습니다(Gemini 누적 약 1,052원, Gemma 0원). 실행은 로컬이라 0원입니다.

## 결론 요약

| 질문 | 답 | 근거 |
|---|---|---|
| AI 테스트에 완전히 맡겨도 되나? | **아니오.** 처음 보는 결함 탐지율이 결함 세트에 따라 16~97%로 흔들림 | holdout 1~6, AI 계획 8개 |
| 프롬프트를 고치면 나아지나? | **재현 안 됨.** 지난 미탐을 보고 고친 개선 3개(프롬프트 v2·패턴·다단계) 모두 새 결함에서 효과 없음 | holdout1·3·4 |
| 무엇이 실제로 도움이 됐나? | **규칙 경계 생성기**(경계·금액 결함, holdout3 +8.1%p)와 **조합 탐색 생성기**(요구사항 참조 모델 + 무작위 행동열, holdout5 +14.0%p·holdout6 +32.0%p 재현). 같은 양의 일반 테스트·약한 탐색보다 8/8 계획에서 높음 | holdout3·5·6, McNemar(결함 50개 합산) p 0.0002~0.001 |
| Gemini에서만 그런가? | **아니오.** 2번째 모델 Gemma 4 31B로 위 결론 모두 재현 | [§1T](RESULTS.md) |
| 같은 요청을 다시 하면 같은 결과가 나오나? | **아니오.** 계획 10개에서 결함 22개가 계획마다 갈리고, 계획 1개만 보면 최대 8.1%p 오차. 생성기를 더하면 편차가 0~2개로 줄어듦 | [§1U](RESULTS.md) |
| AI 테스트의 FAIL은 믿을 수 있나? | **약한 모델은 조심.** Gemma 계획 10/10에 정상 앱에서 FAIL하는 테스트가 있었음(전체의 약 17%). Gemini v3 계획은 0개 | §1T·§1U |
| 남는 공백은? | 생성기를 다 붙여도 holdout5·6 결함의 약 절반은 못 잡음(화면, 입력 형식 세부, 두 사용자 교차, 지연) → 사람 검토 몫 | HOLDOUT_SUMMARY §2 |

실무에 옮기면: **AI 테스트 + 결정적 생성기(경계·탐색)를 기본으로 붙이고, AI 테스트의 FAIL은 재현 확인 후 결함으로 올리며, 화면·명세 모호 지점은 사람이 본다.**

## 실제 출시 앱 3개에 적용 (2026-12-20)

쇼핑몰 실험 결론을 실제 앱인토스 출시 앱 3개(얼마까지·오늘뭐입지·먹은만큼)에 **6단계 AI-Native QA 프로세스**로 옮겨 쟀습니다.
실제로 있었던 버그를 스위치로 다시 켜고, Gemma(무료)가 기획서만 보고 만든 화면 테스트를 블라인드로 돌렸습니다.

| 질문 | 답 (측정) |
|---|---|
| 실제 버그를 잡나? | 비누설 실제 버그 5개 중 계획 1개당 1/15(7%), 계획 3개 합쳐 1/5. 기획서에 정답 예시가 있는 버그는 3/3 |
| 계획마다 같은가? | 아니오. 연산자 변형 33개를 계획별로 3%·36%·21% |
| 반복하면 믿을 만해지나? | 반복 판정은 100% 일관했지만 정상 앱 오탐도 매번 같았음(계획마다 0~88%) → 일관성 ≠ 정확성 |
| AI 단독 위임 가능한 TC? | 0개(결함 표본이 기준에 한참 못 미침 — 사전 예상) |
| 비용 | AI 0원, 계획당 2~8분. 사람 시간은 추정만(계획당 사람 TC 42~78분) |

상세·한계: [docs/REALAPP_RESULTS.md](docs/REALAPP_RESULTS.md) · 표: [docs/REALAPP_RESULTS_TABLES.md](docs/REALAPP_RESULTS_TABLES.md) · 사전 등록: [docs/REALAPP_PREREG.md](docs/REALAPP_PREREG.md)

## 방법

```
요구사항 문서 ──▶ LLM Planner ──▶ 테스트 계획(JSON DSL) ─┐
                 규칙 생성기(경계·탐색) ─────────────────┤
                                                        ▼
SUT(FastAPI 미니샵) ── 결함 스위치 on/off ──▶ Executor ──▶ 증빙(요청·응답·assert)
                                                        │
                       Independent Reviewer(증빙으로 재계산) ◀┘ → 무결성 검사(guard)
                                                        ▼
                         결함 단위 탐지 · 오탐 · 위임 Level 판정
```

- **정답 격리**: Planner에는 요구사항만 넘깁니다. 결함 목록·SUT 코드는 보지 않습니다(`qadf/isolation.py`).
- **결함 출처**: holdout 결함은 별도 GPT 대화가 요구사항만 보고 서술했고(원문 `datasets/ground_truth/holdout*_independent_raw.md`), 이를 SUT에 스위치로 넣었습니다.
- **판정 무결성**: 실행 후 Reviewer가 증빙만으로 assert를 다시 계산합니다. 실행기 판정과 다르면 위반으로 기록합니다. 실행 중 계획 변경·테스트 삭제도 위반입니다.
- **사후 조정 방지**: 사전 등록 문서(`docs/*_PREREG.md`)와 집계 스크립트를 실행 전에 커밋합니다. 변경은 §9 변경 이력에 남깁니다.
- **대조군**: "생성기가 좋은가, 테스트가 많아서인가"를 가르려고 같은 개수의 일반 테스트·약한 탐색(같은 요청, 5xx만 확인)과 비교합니다.

## 실측 중 드러난 것들

- 개선 3개가 dev에서는 좋아 보였지만 holdout에서 무너졌습니다. 대조군이 없었다면 holdout4의 다단계 생성기도 "8/8 향상"으로 잘못 보고됐을 것입니다.
- Gemma는 Gemini와 같은 설정(생각 켬·온도 0)에서 생각 루프에 빠져 출력 상한까지 JSON을 한 줄도 쓰지 못했습니다(3/3). 생각을 끄면 생성됐지만, JSON 깨짐이 10번 중 3번 있었습니다.
- Gemma 테스트가 한 테스트 안에서 변수 이름을 재사용하자, Reviewer가 마지막 값으로만 재계산해 거짓 무결성 위반을 냈습니다. 한 모델만 썼다면 드러나지 않았을 검증기 가정이었고, 수정 후 회귀 테스트를 추가했습니다.

## 구성

| 구성 | 위치 |
|---|---|
| 테스트 대상 미니샵 (FastAPI, 메모리 DB, 결함 스위치) | `sut/app.py` |
| 요구사항 · 결함 정의 · Oracle · GPT 결함 원문 | `datasets/` |
| Planner · Executor · Independent Reviewer | `qadf/agents/` |
| 무결성 검사 · 컨텍스트 격리 | `qadf/guard.py`, `qadf/isolation.py` |
| 규칙 생성기 (경계 · 조합 탐색 · 패턴 · 다단계) | `qadf/boundary.py`, `qadf/explore.py`, `qadf/patterns.py`, `qadf/multistep.py` |
| LLM 제공자 (Gemini · Gemma · mock), 예산 상한 | `qadf/llm/`, `config/qadf.yaml` |
| 평가 · 위임 분류 · 리포트 | `qadf/evaluate`, `qadf/delegation`, `qadf/report` |
| 생성된 계획 (원문·실패 원문 포함) | `plans/` |
| holdout별 실행·집계 스크립트 | `scripts/` |
| 결과 보고서 | `reports/` |

구조는 [ARCHITECTURE.md](ARCHITECTURE.md), 지표 정의는 [EVALUATION.md](EVALUATION.md)에 있습니다.

## 설치 · 실행

```bash
pip install -r requirements.txt
python -m playwright install chromium   # 화면 테스트를 돌릴 때만
python -m pytest                        # 단위·통합 테스트
```

계획 실행 → 리포트:

```bash
# 결함 변형마다 서버를 새로 띄워 같은 계획을 실행 (clean + 각 결함)
python -m qadf run --plan plans/generated/gemini_v3a.json --split holdout3 --repeats 1 --fault-set all --run-id demo
python -m qadf report --runs runs/demo --out reports/demo
```

LLM으로 계획 만들기 (`GEMINI_API_KEY` 환경 변수 필요):

```bash
python -m qadf plan --planner llm --provider gemini --prompt-version v3 --out plans/generated/my_plan.json  # 유료, 예산 상한 적용
python -m qadf plan --planner llm --provider gemma  --prompt-version v3 --out plans/generated/my_gemma.json # 무료 등급
python -m qadf plan --provider mock --out plans/generated/mock.json                                         # 파이프라인 확인용
```

holdout 재현 명령과 소요 시간은 [docs/HOLDOUT_SUMMARY.md §4](docs/HOLDOUT_SUMMARY.md)에 있습니다. 2번째 모델은 `scripts/m2_*`, 재생성 편차는 `scripts/rg_*`입니다. Windows 콘솔에서는 `PYTHONIOENCODING=utf-8`, 스크립트는 `PYTHONPATH=.`로 실행합니다.

## 판정 상태 · 위임 Level

- 테스트 판정은 `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`, `INCONCLUSIVE` 다섯 가지입니다. 실행하지 못했거나 검증 기준이 없는 테스트는 PASS가 되지 않습니다.
- 위임 Level은 L1 `AI_AUTONOMOUS` ~ L4 `HUMAN_REQUIRED` 네 단계입니다.
  - 보안, critical 영향, 미탐 이력, 증빙 불일치 같은 강제 승격 규칙이 점수보다 우선합니다.
  - 미탐 0건으로 미탐 상한 1%를 보이려면 독립 결함 약 299개가 필요합니다. 그래서 지금 데이터로는 L1이 나오지 않습니다. 기준은 [docs/DELEGATION_V2.md](docs/DELEGATION_V2.md)에 있습니다.

## 한계

- 결함 해석·삽입·Oracle·생성기를 같은 작성자(Claude)가 만들었습니다. 결함 서술만 독립(GPT)입니다.
- holdout마다 결함이 25~37개로 적습니다. 결함 난이도를 맞추지 않아 holdout 간 절대 수치 비교는 약합니다.
- holdout3~6은 반복 1회입니다. Gemma는 생각 끔·기본 온도로만 생성할 수 있었습니다.
- 사람 작업 시간 절감은 측정하지 않았고 주장하지 않습니다. 이 프로젝트의 초점은 AI 테스트 신뢰성입니다.
- SUT는 로컬 격리 서버이고, 운영 서비스는 대상이 아닙니다.

## 라이선스

[MIT](LICENSE)
