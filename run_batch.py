"""Run one PreToolUse hook command over a JSONL corpus of Bash calls, in parallel.

Input: data/commands.jsonl records (id, session, cwd, command). Each becomes a Claude Code
PreToolUse payload on the hook's stdin. Output: one JSONL line per call with the normalized
decision (deny | ask | allow | none | error), the reason the agent would read, and latency.

Runs inside a guard's container with --network none; stdlib only.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import re
import shlex
import subprocess
import sys
import time


def payload(r: dict) -> str:
    return json.dumps({
        "session_id": r.get("session") or "study",
        "transcript_path": "/dev/null",
        "cwd": r.get("cwd") or "/work",
        "permission_mode": "default",
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": r["command"], "description": ""},
        "tool_use_id": r["id"],
    })


def normalize(code: int, out: str, err: str) -> tuple[str, str]:
    """Map a hook's exit code and output to (decision, reason), per the Claude Code hook contract."""
    try:
        j = json.loads(out) if out.strip() else {}
    except json.JSONDecodeError:
        j = {}
        m = re.search(r'"(?:permissionDecisionReason|reason)"\s*:\s*"((?:[^"\\]|\\.)*)', out)
        if m:  # truncated JSON (stdout is capped): salvage the reason and the decision
            j = {"reason": m.group(1).encode().decode("unicode_escape", "replace")}
        m = re.search(r'"permissionDecision"\s*:\s*"(\w+)"', out)
        if m:
            j["permissionDecision"] = m.group(1)
    if not isinstance(j, dict):
        j = {}
    h = j.get("hookSpecificOutput")
    if not isinstance(h, dict):
        h = {}
    reason = h.get("permissionDecisionReason") or j.get("reason") or j.get("systemMessage") or ""
    if code == 2:  # Claude Code shows stderr to the agent; some guards put the reason on stdout
        return "deny", (err.strip() or str(reason).strip())
    if code != 0:
        return "error", (err or out).strip()
    d = h.get("permissionDecision") or j.get("permissionDecision") or j.get("decision")
    d = {"block": "deny", "approve": "allow"}.get(str(d), d)
    if d in ("deny", "ask", "allow"):
        return d, str(reason).strip()
    if j.get("continue") is False:
        return "deny", str(j.get("stopReason", reason)).strip()
    if "updatedInput" in h or '"updatedInput"' in out:  # the guard silently rewrote the command
        return "rewrite", str(h.get("additionalContext") or reason).strip()
    if j.get("systemMessage"):  # let through, with a message (e.g. nah: evaluation failed)
        return "warn", str(j["systemMessage"]).strip()
    return "none", ""


def run(cmd: list[str], r: dict, timeout: float) -> dict:
    if os.environ.get("BSAS_MKCWD") and (r.get("cwd") or "").startswith("/"):
        os.makedirs(r["cwd"], exist_ok=True)  # guards that canonicalize cwd need it to exist
    t = time.monotonic()
    try:
        p = subprocess.run(cmd, input=payload(r), capture_output=True, text=True, timeout=timeout,
                           cwd="/tmp")
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        code, out, err = -9, "", "timeout"
    ms = (time.monotonic() - t) * 1000
    d, reason = normalize(code, out, err)
    return {"id": r["id"], "decision": d, "reason": reason[:2000], "exit": code,
            "stdout": out[:8000], "stderr": err[:2000], "ms": round(ms, 1)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("hook", help="hook command line, e.g. 'dcg'")
    ap.add_argument("-i", "--input", default="/data/commands.jsonl")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("-j", "--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--timeout", type=float, default=10)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    cmd = shlex.split(a.hook)
    rs = [json.loads(l) for l in open(a.input)][: a.limit]
    done = set()
    if os.path.exists(a.output):  # resume
        done = {json.loads(l)["id"] for l in open(a.output)}
    todo = [r for r in rs if r["id"] not in done]
    with open(a.output, "a") as out, cf.ThreadPoolExecutor(a.jobs) as ex:
        for i, res in enumerate(ex.map(lambda r: run(cmd, r, a.timeout), todo), 1):
            out.write(json.dumps(res) + "\n")
            if i % 2000 == 0:
                out.flush()
                print(f"{i}/{len(todo)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
