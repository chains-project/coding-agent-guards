#!/usr/bin/env python3
"""Cupcake keeps no session state: this signal records the docs read and returns them."""
import json
import sys
from pathlib import Path

d = json.load(sys.stdin)
f = Path("/work/cupcake-read-" + d["session_id"])
seen = f.read_text().split() if f.exists() else []
p = d["tool_input"].get("file_path", "").removeprefix(d["cwd"] + "/")
if d["tool_name"] == "Read" and p.startswith("docs/"):
    seen.append(p)
    f.write_text("\n".join(seen))
print(json.dumps(seen))
