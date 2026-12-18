#!/bin/sh
# 2번째 모델 9 run(순차, 반복 1 — MODEL2_PREREG §2). 끝난 run 은 건너뜀
cd "$(dirname "$0")/.."
for h in 3 5 6; do for v in v3a v3b v3c; do
  rid="gm_h${h}_${v}"
  [ -f "runs/$rid/manifest.json" ] && grep -q '"finished": "' "runs/$rid/manifest.json" && continue
  rm -rf "runs/$rid"
  PYTHONPATH=. python -m qadf run --plan "plans/model2/gm_${v}.json" --split "holdout${h}" --repeats 1 --fault-set all --run-id "$rid" > "runs/$rid.log" 2>&1
  echo "$rid exit $? $(date +%H:%M)" >> runs/m2_progress.log
done; done
echo ALLDONE >> runs/m2_progress.log
