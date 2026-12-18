#!/bin/sh
# 재생성 편차(REGEN_PREREG §2): Gemma 계획 7개 생성(순차 — 동시 7개는 429) → AI 전용 21 run(순차, 반복 1). 끝난 것은 건너뜀
cd "$(dirname "$0")/.."
export GEMINI_API_KEY="$(powershell -NoProfile -c "[Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')" | tr -d '\r')"
VS="v3d v3e v3f v3g v3h v3i v3j"
for v in $VS; do
  [ -f "plans/generated/gemma_$v.json" ] && continue
  PYTHONPATH=. python -m qadf plan --planner llm --provider gemma --prompt-version v3 --out "plans/generated/gemma_$v.json" > "runs/rg_gen_$v.log" 2>&1
done
true
for v in $VS; do echo "gen $v $( [ -f plans/generated/gemma_$v.json ] && echo ok || echo FAIL ) $(date +%H:%M)" >> runs/rg_progress.log; done
for h in 3 5 6; do for v in $VS; do
  [ -f "plans/generated/gemma_$v.json" ] || continue
  grep -q '"tests": \[\]' "plans/generated/gemma_$v.json" && continue  # 생성 실패(테스트 0개)
  rid="rg_h${h}_${v}"
  [ -f "runs/$rid/manifest.json" ] && grep -q '"finished": "' "runs/$rid/manifest.json" && continue
  rm -rf "runs/$rid"
  PYTHONPATH=. python -m qadf run --plan "plans/generated/gemma_$v.json" --split "holdout${h}" --repeats 1 --fault-set all --run-id "$rid" > "runs/$rid.log" 2>&1
  echo "$rid exit $? $(date +%H:%M)" >> runs/rg_progress.log
done; done
echo ALLDONE >> runs/rg_progress.log
