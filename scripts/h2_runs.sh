#!/bin/sh
# holdout2 통합 실행 10개(순차, 실행 시간 실측을 위해 병렬 안 함)
cd "$(dirname "$0")/.."
for v in v1 v1c v2a v2b v2c; do
  for k in rules generic; do
    id="h2_${v}+${k}"
    [ -f "runs/$id/manifest.json" ] && grep -q '"finished": "' "runs/$id/manifest.json" && continue
    python -m qadf run --plan "plans/holdout2/${v}+${k}.json" --split holdout2 --repeats 3 --fault-set all --run-id "$id" > "runs/$id.log" 2>&1
    echo "$id exit $?" >> runs/h2_progress.log
  done
done
echo ALLDONE >> runs/h2_progress.log
