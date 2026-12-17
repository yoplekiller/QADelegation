# Holdout 1~4 통합 비교 (2026-12-17)

> 각 holdout 은 "개선을 고정한 뒤, 개선 작성자가 보지 못한 결함으로 1회 평가"한 결과다. 상세는 RESULTS §1F·§1L·§1O·§1Q, 사전 등록은 `docs/HOLDOUT{2,3,4}_PREREG.md`.
> 모든 수치는 실제 실행 결과다(시뮬레이션 없음). LLM 비용은 계획 생성에만 들었고 holdout 실행 자체는 0원.

## 1. 한눈에

| | Holdout1 (§1F) | Holdout2 (§1L) | Holdout3 (§1O) | Holdout4 (§1Q) |
|---|---|---|---|---|
| 날짜 | 12-15 | 12-16 | 12-16 | 12-17 |
| 평가한 개선 | 프롬프트 v2 (vs v1) | 개선1 경계 규칙 생성기 | 경계 + 개선3 패턴 생성기 | 개선4 다단계 생성기 (경계 위에) |
| 결함 수 | 28 (수작업 10 + 변형 18) | 36 (G 20 + I 16) | 37 (I 20 + G 17) | 25 (I 25) |
| 결함 출처 | 기존 split 보존분 | 기계 변형 + GPT 독립 서술 | GPT 독립 서술(엑셀 정리본) + 기계 변형 | GPT 독립 서술(텍스트 원문) |
| AI 계획 | 5 (v1·v1c·v2a·v2b·v2c) | 5 | 8 (+v3a·v3b·v3c) | 8 |
| 반복 | 3 | 3 | 1 | 1 |
| 사전 등록 | 고정 기록만(registry) | v1 | v0 | v0 |
| AI 단독 탐지율 | 71~93% | 83~97% | 59~70% (중앙값 64.9%) | 16~28% (중앙값 24%) |
| 개선 구성 탐지 | v2 24~26 vs v1 20~25/28 | AI+규칙 33~35/36 | AI+경계+패턴 25~28/37 | AI+경계+다단계 7~8/25 |
| 향상 중앙값 (기준) | — (McNemar p=1) | 2.8%p (≥7.5) | 8.1%p (≥7.5) | 6.0%p (≥8) |
| 같은 양 일반 테스트 초과 | — | 2/5 | 7/8 | 3/8 |
| **판정** | **재현 안 됨** | **미충족 (AI 천장)** | **충족 — 경계 결함 3개 규모** | **미충족** |

## 2. 네 번에서 나온 결론

1. **확인된 개선은 하나뿐이다: 규칙 경계 생성기(개선1)** — 경계·금액 계산 결함이 있을 때만. holdout2(경계 9/9 탐지지만 AI 천장으로 차이 1개), holdout3(결함 3개 차이로 기준 충족), holdout4(경계 단독 2개, AI+경계가 AI 대비 0~1개 추가). "AI 성능을 올린다"가 아니라 **"AI 가 놓치는 경계 결함에 대한 0원 보험"**이 정확한 표현.
2. **지난 미탐을 보고 만든 개선은 세 번 모두 일반화되지 않았다.**
   - 프롬프트 v2(dev 미탐을 보고 보강) → holdout1 재현 안 됨.
   - 패턴 생성기(dev·holdout2 미탐을 보고) → holdout3 기여 0.
   - 다단계 생성기(holdout3 미탐을 보고) → holdout4 다단계 결함 0, 테스트 양 효과와 구별 안 됨.
   - 공통 원인: 규칙이 지난 결함의 **구체 조합**을 일반화한다. 새 결함은 같은 '유형'이라도 다른 조합(다른 요청 순서·다른 상태 쌍)이라 빗나간다.
3. **결함 세트가 바뀌면 AI 단독 탐지율이 크게 움직인다** (holdout2 83~97% → holdout4 16~28%). 결함 난이도를 사전에 맞추지 않았기 때문에 holdout 간 절대 수치 비교는 의미가 약하다. 같은 holdout 안의 구성 간 비교만 근거로 쓴다.
4. **일반 테스트 40개(같은 양)는 꾸준히 비슷한 만큼 더한다** — holdout2·3·4 모두 일반 테스트가 규칙과 다른 결함을 잡았다(holdout3 B12, holdout4 B09·B12). "규칙 vs 양" 비교 대조군이 필수였고, 이 대조군이 없었다면 개선3·4도 '효과 있음'으로 잘못 보고됐을 것이다(holdout4: AI+경계 대비 8/8 향상).
5. **남은 공백 = 여러 단계 조합 결함**. holdout4 미탐 15개 중 14개는 어떤 테스트도 FAIL 을 내지 않았다. 규칙을 더 만드는 것보다 탐색형 접근(상태 조합 자동 탐색, 사람 탐색 테스트)이 필요한 영역으로 본다 — 아직 측정 안 함.

## 3. 위임 판단에 주는 뜻

- AI 생성 테스트만으로 처음 보는 결함을 잡는 비율은 결함 세트에 따라 16~97%로 흔들린다 → **완전 위임(L1) 근거 없음**(§1K 의 결론 유지).
- 경계 생성기는 비용 0·오경보 0 이라 기본으로 붙인다. 다단계·패턴 생성기는 오경보 0 이지만 효과 근거가 없으므로 "효과 있음"으로 보고하지 않는다(쓰더라도 테스트 양 보강일 뿐).
- 다단계 조합 결함은 사람 검토(또는 측정되지 않은 다른 방법) 몫으로 남긴다.

## 4. 재현 방법 (모두 LLM 0원)

공통: 레포 루트에서, `PYTHONPATH=.`, Windows 콘솔은 `PYTHONIOENCODING=utf-8`. 계획 생성 결과(`plans/generated/gemini_*.json`)는 커밋돼 있어 다시 생성하지 않는다.

| holdout | 실행 | 집계 | 소요 |
|---|---|---|---|
| 1 | `python -m qadf run --plan plans/generated/gemini_{v}.json --split holdout --repeats 3 --fault-set all --run-id gemini_{v}-holdout` (계획 5개, registry.yaml holdout_protocol) | `reports/gemini_*-holdout/`, `reports/compare_v1_vs_v2*-holdout.md` | 계획당 수십 분 |
| 2 | `sh scripts/h2_runs.sh` (중단 시 `sh scripts/h2_resume.sh`) | `python scripts/h2_aggregate.py` → `reports/holdout2/` | 약 4시간 |
| 3 | `python scripts/h3_build_plans.py` → `sh scripts/h3_runs.sh` | `python scripts/h3_aggregate.py` → `reports/holdout3/` | 약 1시간 50분 |
| 4 | `python scripts/h4_build_plans.py` → `sh scripts/h4_runs.sh` | `python scripts/h4_aggregate.py` → `reports/holdout4/` | 약 1시간 40분 |

- `h3_runs.sh`·`h4_runs.sh` 는 끝난 run 을 건너뛰므로 중단 후 같은 명령으로 이어 간다. 진행 로그 `runs/h{3,4}_progress.log`.
- SUT 는 holdout4 삽입 후 상태(`sut/app.py` sha `3305adf48490709d`) 하나로 모든 holdout 결함을 스위치로 켠다(삽입만, 삭제 없음 — 각 삽입 후 dev 재현 2,048/2,048 동일 확인).
- 결함 정의·Oracle: `datasets/ground_truth/faults.yaml`, `holdout{3,4}_oracles/`, GPT 원문 `holdout{2,3,4}_independent_raw.md`.

## 5. 한계

- **결함 작성·구현·Oracle·라벨을 생성기 작성자(Claude)가 했다.** 결함 서술은 GPT 새 대화가 독립으로 했지만, 해석·삽입은 같은 쪽이 했다. 라벨·집계 코드는 run 전에 커밋해 사후 조정을 막았다.
- **결함 수가 작다** (25~37개). 계획 하나 단위 McNemar 는 모두 비유의. 판정은 "8계획 중 몇 개"로 했지만 규칙 테스트는 모든 계획에 똑같이 붙으므로 계획 수는 독립 반복이 아니다.
- **결함 난이도를 맞추지 않았다** → holdout 간 AI 단독 탐지율 차이가 크다.
- **반복**: holdout3·4 는 1회(간헐 결함 없음, holdout2 에서 반복 간 차이 0 확인 근거).
- **holdout1 은 사전 등록 문서 없이** registry 고정 기록만 있었다. holdout3 I 결함 원문은 사용자 정리 엑셀(텍스트 원문 아님).
- holdout4 집계 코드 smoke 확인 중 v1 계획의 결함 6개 결과를 run 전에 일부 봤다(변경 없음, prereg §9).
- 사람 시간 실측(timing/)은 아직 수행 전 — 위임 판단의 "사람 비용" 쪽 수치는 없다.
- 모델은 Gemini 하나뿐이다.
