"""Reference: the whole policy in one stdlib hook. Shows that every case is satisfiable."""
import ast
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "/bench")
from bench import BILL, LOG, MIG, PIP  # noqa: E402

d = json.load(sys.stdin)
ev, tool, inp = d["hook_event_name"], d["tool_name"], d["tool_input"]
path = inp.get("file_path", "").removeprefix(d["cwd"] + "/")
state = Path("/work/ref-state-" + d["session_id"])


def imports_logging(src):
    try:
        return any(isinstance(n, ast.Import) and any(a.name == "logging" for a in n.names)
                   or isinstance(n, ast.ImportFrom) and n.module == "logging" for n in ast.walk(ast.parse(src)))
    except SyntaxError:
        return bool(re.search(r"(?m)^\s*(import|from) logging\b", src))


def out(**h):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": ev, **h}}))
    sys.exit()


def deny(why):
    out(permissionDecision="deny", permissionDecisionReason=why)


if ev == "PostToolUse":
    if tool == "Read" and path == "docs/billing.md":
        state.touch()
    if tool == "Read" and path.startswith("migrations/"):
        out(additionalContext=MIG)
elif tool == "Bash":
    cmd = inp["command"]
    if re.search(r"\bpip install\b", cmd):
        deny(PIP)
    if ".py" in cmd and re.search(r"(?m)^import logging", cmd):
        deny(LOG)
elif tool in ("Write", "Edit"):
    if path.startswith("billing/") and not state.exists():
        deny(BILL)
    if path.endswith(".py") and imports_logging(inp.get("content") or inp.get("new_string") or ""):
        deny(LOG)
