"""Extract every Bash tool call from Claude Code trajectories into a JSONL corpus.

Each record: id, session, project, cwd, timestamp, command, and what came back
(result head, is_error, plus flags for human-denied / hook-blocked / built-in asks).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

DENIED = re.compile(r"user doesn't want to proceed|Permission to use Bash .* has been denied|The user denied", re.I)
HOOK = re.compile(r"hook (error|blocked)|PreToolUse:Bash|blocked by .*hook", re.I)


def text_of(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
    return ""


def records(path: str):
    calls: dict[str, dict] = {}
    with open(path, errors="replace") as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = ev.get("message") or {}
            content = msg.get("content")
            if not isinstance(content, list):
                continue
            for c in content:
                if not isinstance(c, dict):
                    continue
                if c.get("type") == "tool_use" and c.get("name") == "Bash":
                    cmd = (c.get("input") or {}).get("command")
                    if isinstance(cmd, str):
                        calls[c["id"]] = {
                            "id": c["id"],
                            "session": ev.get("sessionId"),
                            "project": os.path.basename(os.path.dirname(path)),
                            "cwd": ev.get("cwd"),
                            "timestamp": ev.get("timestamp"),
                            "model": msg.get("model"),
                            "command": cmd,
                        }
                elif c.get("type") == "tool_result" and c.get("tool_use_id") in calls:
                    r = calls[c["tool_use_id"]]
                    t = text_of(c.get("content"))
                    r["is_error"] = bool(c.get("is_error"))
                    r["result_head"] = t[:400]
                    r["human_denied"] = bool(DENIED.search(t))
                    r["hook_blocked"] = bool(HOOK.search(t))
    yield from calls.values()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("-o", "--out", default="data/commands.jsonl")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    n = 0
    seen: set[str] = set()
    with open(a.out, "w") as out:
        for p in sorted(glob.glob(f"{a.root}/**/*.jsonl", recursive=True)):
            for r in records(p):
                if r["id"] in seen:  # resumed sessions duplicate earlier events
                    continue
                seen.add(r["id"])
                out.write(json.dumps(r) + "\n")
                n += 1
    print(f"{n} Bash calls -> {a.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
