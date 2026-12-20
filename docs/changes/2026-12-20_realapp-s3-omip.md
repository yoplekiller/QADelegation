# 2026-12-20 페이즈 R S3 — 오늘뭐입지(OMIP) 실제 버그 복원 + Oracle

## 왜
R0 후보 O01·O02·O03을 결함 스위치로 되살리고, 결함마다 정답 테스트(Oracle)를 만들어 R2 채택 기준을 확인한다.

## 무엇을
- `realapp/patches/omip.diff` — `src/qadfFaults.ts` 추가 + 스위치 4곳(2개 파일, 원본 앱 폴더는 안 건드림)
  - O01 `selectWindow`: 구간이 비면 앞/뒤 데이터로 대신 추정하던 처리 제거
  - O02 `hasRain`: 대표 상태(weather_code) "비" 조건 제거 → 강수확률 40%만
  - O03 자외선: 등급 분류·양산 판단을 반올림 전 원본값으로(표시는 반올림 그대로)
- `realapp/fixtures/omip_forecast.json`, `omip_air.json` — 합성 고정 응답
  - 2026-06-15: 비 없음, 자외선 최대 5.6 (O03용)
  - 2026-06-16: 14·15시 weather_code 61(비), 강수확률 30% (O02용)
  - 대기질은 "좋음"으로 고정(마스크가 끼어들지 않게)
- `realapp/faults/omip.json` — 결함 3개, 근거·누설 표시
- `realapp/oracles/omip.json` — Oracle 2개(OR-O02, OR-O03). 기본 외출 시간 09~18시를 그대로 써서 시간 휠 조작 없음

## 기획서 근거 확인 (기준 4)
| ID | 근거 | 판단 |
|---|---|---|
| O01 | 없음. SPEC-OMIP-02 §3 "구간 예보 0건이면 오류 처리"가 버그 동작을 정답으로 둠 | 제외 |
| O02 | 충돌. §2는 대표 상태 "비"를 표시하지만, §4-4와 SPEC-OMIP-03 §4-1은 "비 예보 = 강수확률 40% 이상"만 정의 → 글자 그대로면 버그 동작이 기획서와 맞음 | **채택, 근거 "해석 필요"로 따로 집계** (사용자 결정 12-20) |
| O03 | SPEC-OMIP-03 §4-2 "모두 반올림한 값으로 판정 (예: 5.6 → 6·높음 + 양산)" | 있음, **누설** |

## 검증
| 항목 | 결과 |
|---|---|
| 패치 적용 복사본 tsc | 오류 1개 파일 `src/components/__tests__/timeWheelLogic.test.ts`. 패치와 무관(원본 앱의 테스트-코드 불일치) |
| vitest | 175 통과 / 13 실패. 실패 13개 모두 같은 `timeWheelLogic.test.ts`(패치 안 건드림). 도메인 테스트(weatherAnalysis·recommendation·uv) 전부 통과 |
| 원본 e2e(스위치 끔) | 41/41 통과. 이 e2e는 실제 Open-Meteo·지역검색 프록시를 호출함 |
| Oracle `oracle_omip_r3` (3회, 무결성 위반 0) | clean 2/2 ×3 통과 |
| O01 | Oracle 없음, 전부 통과 → 1시간 간격 데이터에선 관측 불가 확인 |
| O02 | OR-O02 3회 모두 "umbrella.count eq 1 (실제 0)" |
| O03 | OR-O03 3회 모두 "'자외선 최대 6 · 보통', parasol.count 0" — 기록된 증상과 같은 문구 |

## 남은 일
- (완료) O02 채택 — 근거 "해석 필요"
- 기준 5(증상이 기록과 일치) 사용자 확인
- 먹은만큼 M05
