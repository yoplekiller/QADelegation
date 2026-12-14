# GPT 검토 요구사항(Phase 1~11) 반영 현황 — 2026-12-14

상태: **VERIFIED**(구현 + 실제 데이터로 실행·확인) · **IMPLEMENTED**(구현 + 단위 테스트, 실측 전) · **PARTIAL** · **NOT_RUN** · **NOT_IMPLEMENTED** · **HUMAN_VALIDATION_PENDING**
구현 완료와 효과 검증 완료는 다르다. 정합성 점검 결과는 `docs/AUDIT_2026-12-14.md`.

| Phase | 항목 | 상태 | 위치 / 비고 |
|---|---|---|---|
| 1-1 | 단위별 TP/TN/FP/FN·Precision·Recall·FNR·FPR·False PASS Rate(FOR) 분리, 분모 0 = N/A | VERIFIED | `evaluate/units.py`, report.md "평가 단위별 지표" (5개 단위) |
| 1-1 | 판정 가능·BLOCKED·실행 오류·미실행·판정 불가 비율 | VERIFIED | 같은 표 상단. 과거 결과는 BLOCKED 사유로 EXECUTION_ERROR 파생 |
| 1-2 | 실행 상태 / 실제 결함 / 평가 결과 분리 | PARTIAL | 평가 시 outcome(TP/FALSE_PASS/NO_VERDICT/NOT_COVERED) 분리. 결과 파일의 status 필드 자체는 기존 5종 유지(실행기 변경은 새 run 부터 필요) |
| 1-2 | CONFIRMED/SUSPECTED_DEFECT | PARTIAL | AI FAIL = 미확정(배포 권고 REVIEW_REQUIRED), 확정은 사람 입력(confirmed_defects) — 입력 UI 없음 |
| 1-2 | Strict / Symptom / Signal 3기준, 신호는 결함으로 집계 안 함 | VERIFIED | systematic.detection_views |
| 1-3 | Clopper-Pearson 단측 상한·양측 구간, 0건 1-0.05^(1/n), scipy 대조 | VERIFIED | `tests/test_units.py` 회귀(0/16 17.1%, 11/57 29.9%, 16/57 39.5%, 299→≤1%) |
| 1-3 | 반올림으로 n=298 이 L1 통과하던 버그 | VERIFIED(수정) | 6자리 반올림 |
| 1-3 | 결함군(코드 위치) 수 표시, 독립성 제한 문구 | VERIFIED | samples 블록 |
| 1-4 | 기존 실측 정합성 7항목 | VERIFIED | AUDIT 문서. 문서 오류 2건 정정(영역 단위 혼합, 제외 사유 과장) |
| 2-1 | 결함 메타데이터(family·위치·연산자·원인·관측 가능성·GT 출처·버전) | VERIFIED | `mutants annotate`, 수작업 결함은 로더 기본값 |
| 2-2 | DEV/Holdout 결함군 겹침 점검 | VERIFIED | 41곳 중 8곳 겹침, holdout 18개 중 10개 형제 변형이 dev 에 있음. 분할은 유지, 보고 시 분리 예정 |
| 2-2 | AI 입력 격리 검증 | VERIFIED | `tests/test_isolation_v2.py`: 정답·변형·검증 계획·SUT 소스 차단, 변형 ID(M###) 프롬프트 차단 |
| 3-1 | v1 계획 보존·등록부 | VERIFIED | `plans/registry.yaml` (모델·프롬프트 해시·계획 해시·생성 시각·비용·JSON 성공·커버리지·사용 run) |
| 3-2 | v2 프롬프트 | IMPLEMENTED | `qadf/prompts/planner_v2.md` (sha 82744a455ca0). **생성 NOT_RUN — 유료, 승인 대기** |
| 3-3 | 계획 정적 검증 | VERIFIED | `qadf lint`: 스키마·JSON·중복·미정의 참조·요구사항/Assertion/경계/예외/권한 누락·명세 근거 없는 오류 코드·성공 코드 불일치·검증 대상의 전제조건화. 상태 전이 누락은 NOT_IMPLEMENTED |
| 4-1 | 반복 유형 A | VERIFIED | 기존 |
| 4-1 | B(데이터 변경)·E(회귀)·C·D | NOT_IMPLEMENTED | C 는 유료(계획 재생성). 현재 C 표본 = v1 계획 2개 |
| 4-2 | 로컬 테스트 데이터 생성기·seed | NOT_IMPLEMENTED | |
| 4-3 | 체계적 False PASS 유형 | PARTIAL | 전부/일부 반복 미탐·계획 간 미탐(compare)·원인 자동 추정(confirmed=False). 데이터 변화·환경 원인은 B·D 필요 |
| 5 | v1/v2 비교 구조(전이·회귀·McNemar·단위별 지표) | VERIFIED | `qadf compare --out`, v1 vs v1c 로 실행 확인 |
| 5 | holdout 봉인 | IMPLEMENTED | LLM 계획 holdout run 은 `--unseal-holdout` 없이 report 거부 |
| 5 | v2 dev/holdout 실측 | NOT_RUN | 승인 대기 |
| 6-1 | 요구사항 단위 위임 | VERIFIED | `delegation_by_requirement.csv` (테스트 없는 요구사항 = L4) |
| 6-2 | L1 기준 유지 | VERIFIED | 완화 없음 |
| 6-3 | 사람 확인 영역 항목별 분류 | PARTIAL | 기존 강제 규칙(주관·보안·영향도·미탐 이력). 검증 항목 단위 분해는 미구현 |
| 6-4 | 위임 변경 이력·자동 상향 제한 | IMPLEMENTED | `--record-history` → `runs/delegation_history.jsonl`. 재평가 트리거 자동 감지는 미구현 |
| 7 | 블라인드 사람 시트·H1 비교 | IMPLEMENTED / HUMAN_VALIDATION_PENDING | 시트에서 AI 판정·Level 제거(기존 위반 수정). 사람 실측 0건 |
| 7 | H2(설계 능력 비교) | NOT_IMPLEMENTED | |
| 8 | 리소스 절감 지표 | IMPLEMENTED(N/A 표시) | 실측 없음 → 절감률 N/A. 'AI 실행 TC 비율'을 절감률로 쓰지 않음 |
| 9 | 결함 데이터셋 확장(결제·환불·멱등성·동시성…) | NOT_IMPLEMENTED | P2 |
| 10 | 전체 프로세스 | PARTIAL | 2(Figma)·13(사람 실행)·14 미실측. Figma·UI 렌더링 검증은 미지원(브라우저 텍스트 확인만) |
| 11 | 보고서 | PARTIAL | 분석·통계(AUDIT)·비교·위임·사람 필수 목록·비용 있음. holdout·사람 비교·리소스 보고서는 미실행 |
| 비용 | 상한 1,000원 유지, 누적 집계 | VERIFIED(수정) | 중복 합산 버그 수정: 645.2원 → 실제 추정 250.6원(3회), 남은 749.4원 |
