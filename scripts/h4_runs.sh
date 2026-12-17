#!/bin/sh
# holdout4 통합 실행 16개(순차, 반복 1 — prereg §1·§3). 끝난 run 은 건너뜀(중단 후 재실행 가능)
cd "$(dirname "$0")/.."
for v in v1 v1c v2a v2b v2c v3a v3b v3c; do
  for k in m n; do
    id="h4_${v}+${k}"
    [ -f "runs/$id/manifest.json" ] && grep -q '"finished": "' "runs/$id/manifest.json" && continue
    rm -rf "runs/$id"
    PYTHONPATH=. python -m qadf run --plan "plans/holdout4/${v}+${k}.json" --split holdout4 --repeats 1 --fault-set all --run-id "$id" > "runs/$id.log" 2>&1
    echo "$id exit $? $(date +%H:%M)" >> runs/h4_progress.log
  done
done
echo ALLDONE >> runs/h4_progress.log
