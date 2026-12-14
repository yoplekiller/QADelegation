# 2026-12-14 Gemini 계획 생성 편차 측정 + 경로 해석 버그 수정

## 변경
| 파일 | 내용 |
|---|---|
| `qadf/dsl.py` | `items[0]` 형식을 `items.0` 과 같게 해석. 이전엔 값이 있어도 `<없음>` → 거짓 FAIL |
| `tests/test_dsl.py` | 대괄호 인덱스 해석 테스트 추가 (pytest 31) |
| `qadf/agents/planner.py`, `qadf/cli.py` | LLM 응답 원문을 `<계획>.raw.txt` 로 저장, 파싱 실패 시 경고 |
| `RESULTS.md` | §1B 계획 3회 생성 결과 |
| `reports/gemini_v1c-dev/`, `reports/gemini_v1c-dev_before-pathfix/` | 수정 후/전 리포트 |

## 왜
- v1c 계획이 `items[0]` 를 써서 정상 앱에서 테스트 3개가 거짓 FAIL. AI 성능이 아니라 도구 문제였다.
- v1b 응답 JSON 이 깨졌는데 원문이 없어 원인 확인 불가(재호출은 비용).

## 실측
- Gemini 호출 2회(90원 + 73원). v1b 파싱 실패, v1c 32개.
- v1c dev 3회: 결함 5/6(F02 미탐), 헛경보 TC-ORD-04 1개(재주문 응답코드 200 가정, 요구사항 미정의).
