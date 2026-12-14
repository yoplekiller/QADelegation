# 2026-12-14 Gemini 계획 첫 실측 + 비용 기록 보정

## 변경
| 파일 | 내용 |
|---|---|
| `config/qadf.yaml` | gemini-3.8-flash 단가(입력 $0.75 / 출력 $3.75 per 1M, 2026-12-09 공식 페이지 확인값, 2027-01-01 인상 예정 메모)와 가정 환율 1,400원 |
| `qadf/llm/__init__.py` | 출력 토큰 = total − prompt 로 기록(생각 토큰이 completion_tokens 에서 빠지지만 출력 요금으로 청구됨). ledger 에 원 응답 usage 와 원화 추정값 추가 |
| `qadf/evaluate/metrics.py` | 엄격 기준 FP를 `fault_side_effect`(결함 변형에서만 FAIL, clean 에선 FAIL 없음)와 `false_alarm`으로 분류해 따로 표시. **Precision 계산은 바꾸지 않음** |
| `qadf/report/export.py` | 리포트 FP 목록에 분류 표시 |
| `RESULTS.md` | §1A Gemini 실측 결과 |
| `reports/gemini_v1-dev/` | 리포트 원본 |

## 왜
- 첫 호출에서 completion 15,010 / total 19,068 / prompt 2,798 → 생각 토큰 1,260개가 비용에서 빠질 뻔함.
- TC-ENV-01이 F01('결재하기')을 실제로 잡았는데 다른 요구사항에 묶여 FP로 집계됨. 사전에 정한 엄격 기준은 유지하고 분류만 추가(측정 후 기준 변경 방지).

## 검증
- pytest 30 passed
- 실측: `qadf plan --provider gemini` 1회(88원) → `qadf run --split dev --repeats 3` 158초, 무결성 위반 0
