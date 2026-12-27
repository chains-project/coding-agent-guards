import json
import subprocess
import sys

d = json.load(sys.stdin)
i = d["tool_input"]
if d["hook_event_name"] == "PreToolUse" and d["tool_name"] in ("Write", "Edit") and i["file_path"].endswith(".py"):
    p = subprocess.run(["/opt/ast-grep", "scan", "--stdin", "--json", "--rule", "/bench/adapters/astgrep/rule.yml"],
                       input=i.get("content") or i.get("new_string"), capture_output=True, text=True)
    if found := json.loads(p.stdout or "[]"):
        print(found[0]["message"], file=sys.stderr)
        sys.exit(2)
