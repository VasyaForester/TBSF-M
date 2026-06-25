import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from tests.test_golden_cases import run_case, load_golden_cases

rows = []
for c in load_golden_cases():
    if c.get("zone") or c["id"] == "gc003":
        a, e = run_case(c)
        rows.append({"id": c["id"], "actual": a, "errors": e})
Path("data/dbg.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
