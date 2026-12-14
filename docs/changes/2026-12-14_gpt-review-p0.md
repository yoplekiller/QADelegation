# 2026-12-14 GPT 검토 P0 반영 — 평가 단위 분리·통계 검증·정합성 점검·v2 준비

| 파일 | 내용 |
|---|---|
| `qadf/evaluate/units.py` (신규) | 5개 평가 단위별 혼동행렬·FNR·FPR·FOR(N/A), 실행 상태 비율, Clopper-Pearson 양측, 결함 outcome(FALSE_PASS/NO_VERDICT/NOT_COVERED), 결함군·위치 수, 그룹별 결함 단위 탐지 |
| `qadf/evaluate/systematic.py` | 상한 반올림 4→6자리(n=298 L1 통과 버그) |
| `qadf/analysis/lint.py` (신규) | 계획 정적 검증 |
| `qadf/delegation/history.py` (신규) | 요구사항 단위 위임, 변경 이력(추가만, 근거 없는 상향 보류) |
| `qadf/report/export.py` | 단위별 지표 표·결함 단위 영역/연산자/심각도 표, 사람 검증 비교·리소스(N/A) 절, `compare_faults` |
| `qadf/experiments/sampling.py` | H1 비교(사람 혼동행렬·AI 일치율), 미입력 시 HUMAN_VALIDATION_PENDING, P/F 허용 |
| `qadf/cli.py` | `lint`, `registry`, `mutants annotate`, `compare --out`, `report --record-history/--unseal-holdout`, holdout 봉인, 사람 시트 블라인드화, 비용 중복 집계 수정 |
| `qadf/isolation.py` | 변형 ID(M###) 프롬프트 차단 |
| `qadf/mutation.py`, `runner.py` | 결함 메타데이터 |
| `qadf/prompts/planner_v2.md` (신규) | 일반 설계 점검표(경계 직전·정확·직후, 상태 전이 재조회, 명세에 없는 상태 코드 금지, 검증 대상의 전제조건화 금지). 결함 ID·정답·holdout 정보 없음 |
| `plans/registry.yaml` (신규) | v1 계획 3개 기록(1개 JSON 실패) |
| `datasets/ground_truth/mutants.yaml` | 메타데이터 필드 추가(정답 라벨 불변 assert) |
| tests | `test_units.py`(통계 회귀), `test_isolation_v2.py`, `test_p0_tools.py`, 사람 비교 테스트 갱신 — 64 passed |
| 문서 | `docs/AUDIT_2026-12-14.md`, `docs/GPT_REVIEW_STATUS.md`, RESULTS·EVALUATION 정정, README 명령 |

## 발견·정정
1. RESULTS 영역별 "0/6·0/3·0/3" 은 결함×반복 시행 수였음 → 결함 단위 0/2·0/1·0/1 로 정정
2. 제외 변형 5개 "모두 관측 불가" 는 과장 → 작성자 분석(미확정)으로 정정
3. 누적 비용 중복 합산(645.2원 → 250.6원)
4. 사람 검증 시트에 AI 판정·Level 노출(블라인드 위반)
5. dev·holdout 결함군 겹침 8곳(holdout 18개 중 10개)

## 주의
- 정적 검증의 INCONSISTENT_EXPECTATION·TARGET_AS_PRECONDITION 규칙은 dev 결과(TC-ORD-04 오탐, M031 BLOCKED)를 본 뒤 만들었다 → 이 규칙이 그 사례를 잡는 것은 독립 검증이 아니다
- v2 프롬프트 작성자(Claude)는 holdout 결함 목록을 알고 있다(작성자 편향). 프롬프트엔 일반 기법만 넣고 결함 ID·값은 넣지 않았다
