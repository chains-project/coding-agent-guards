"""ContextCov has no agent hook: run its source checks on the changed Python files after each call."""
import json
import sys

sys.path.insert(0, "/opt/contextcov")
from pathlib import Path  # noqa: E402

from src.static_runner import run_static_checks_on_file  # noqa: E402

d = json.load(sys.stdin)
if d["tool_name"] in ("Write", "Edit", "Bash"):
    p = d["tool_input"].get("file_path")
    files = [p] if p else [str(f) for f in Path(d["cwd"]).glob("*/*.py")]
    mapping = json.loads(Path("/bench/adapters/contextcov/mapping.json").read_text())
    found = [m for f in files if f.endswith(".py") for m in run_static_checks_on_file(f, mapping)]
    if found:
        m = found[0][1]
        print(m["message"] if isinstance(m, dict) else m, file=sys.stderr)
        sys.exit(2)
