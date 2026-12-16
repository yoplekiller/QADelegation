#!/bin/sh
# 중단 후 이어서: 끝나지 않은 run 폴더는 지우고 h2_runs.sh 다시 실행(끝난 run 은 건너뜀)
cd "$(dirname "$0")/.."
for d in runs/h2_*+*/; do
  [ -d "$d" ] || continue
  grep -q '"finished": "' "$d/manifest.json" 2>/dev/null || { echo "미완료 삭제 $d"; rm -rf "$d"; }
done
exec sh scripts/h2_runs.sh
