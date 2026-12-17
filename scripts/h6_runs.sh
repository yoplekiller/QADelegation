#!/bin/sh
# holdout6 실행 17개(순차, 반복 1 — prereg §1·§3). 끝난 run 은 건너뜀(중단 후 재실행 가능)
cd "$(dirname "$0")/.."
for id in w $(for v in v1 v1c v2a v2b v2c v3a v3b v3c; do echo "$v+x $v+y"; done); do
  rid="h6_${id}"
  [ -f "runs/$rid/manifest.json" ] && grep -q '"finished": "' "runs/$rid/manifest.json" && continue
  rm -rf "runs/$rid"
  PYTHONPATH=. python -m qadf run --plan "plans/holdout6/${id}.json" --split holdout6 --repeats 1 --fault-set all --run-id "$rid" > "runs/$rid.log" 2>&1
  echo "$rid exit $? $(date +%H:%M)" >> runs/h6_progress.log
done
echo ALLDONE >> runs/h6_progress.log
