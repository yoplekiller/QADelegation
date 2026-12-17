"""삽입 전후 dev 재현 비교: 두 run 의 (변형, 테스트)별 반복 다수결 상태가 같은지. 무결성 위반 수도 출력.
실행: PYTHONPATH=. python scripts/regress_compare.py runs/<이전> runs/<이후>"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

from qadf.evaluate.metrics import load_runs


def majority(run: Path) -> dict:
    man, rows, _ = load_runs([run])
    print(run.name, "무결성 위반", sum(len(m.get("violations", [])) for m in man))
    st = defaultdict(list)
    for r in rows:
        st[(r["variant"], r["test_id"])].append(r["status"])
    return {k: Counter(v).most_common(1)[0][0] for k, v in st.items()}


a, b = majority(Path(sys.argv[1])), majority(Path(sys.argv[2]))
keys = sorted(set(a) | set(b))
diff = [k for k in keys if a.get(k) != b.get(k)]
print(f"(변형, 테스트) {len(keys)}개 중 동일 {len(keys) - len(diff)}, 차이 {len(diff)}")
for k in diff[:20]:
    print("  ", k, a.get(k), "→", b.get(k))
