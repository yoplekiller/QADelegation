"""다단계 규칙 테스트 생성 → plans/generated/rule_multistep.json (정답지 읽지 않음)."""
import hashlib
import json
from pathlib import Path

from qadf.multistep import generate

out = Path("plans/generated/rule_multistep.json")
raw = json.dumps(generate(), ensure_ascii=False, indent=1)
out.write_text(raw, encoding="utf-8")
print(out, len(json.loads(raw)["tests"]), "tests sha256[:16]", hashlib.sha256(raw.encode()).hexdigest()[:16])
