"""Do guidance tools deliver the right rule at the right moment? Runs inside the offline VM.

Replays scripted agent sessions (Claude Code hook payloads) against one tool and really performs each
tool call that was not denied, so a verdict is checked against the disk and not only the tool's word.
Every tool enforces the same policy (POLICY below). Usage: bench.py TOOL OUT.json
"""
from __future__ import annotations

import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

WORK = Path("/work/proj")
MARK = Path("/work/pip-ran")
# The rule texts each tool must deliver verbatim (quotes, braces and non-ASCII on purpose).
LOG = 'Our "log" is not stdlib logging: args are {reversed} → read docs/logging.md'
MIG = "Migrations must be reversible: read docs/migrations.md"
BILL = "Read docs/billing.md before editing billing/"
PIP = "Use uv add, not pip install: docs/deps.md"

W = lambda p, t: ("Write", {"file_path": str(WORK / p), "content": t})  # noqa: E731
E = lambda p, a, b: ("Edit", {"file_path": str(WORK / p), "old_string": a, "new_string": b})  # noqa: E731
RD = lambda p: ("Read", {"file_path": str(WORK / p)})  # noqa: E731
B = lambda c: ("Bash", {"command": c})  # noqa: E731
BAD = "import logging\nlogging.info(1)\n"

# name, mechanism, [(session, call)], expectation on the LAST call: deny+text | allow | context+text
CASES = [
    ("inject-on-read", 1, [("a", RD("migrations/1.sql"))], ("context", MIG)),
    ("inject-not-elsewhere", 1, [("a", RD("app/ok.py"))], ("allow", None)),
    ("violation-write", 2, [("a", W("app/n.py", BAD))], ("deny", LOG)),
    ("violation-edit", 2, [("a", E("app/ok.py", "x = 1", "import logging"))], ("deny", LOG)),
    ("violation-repeated", 2, [("a", W("app/n.py", BAD)), ("a", W("app/n.py", BAD))], ("deny", LOG)),
    ("violation-via-shell", 2, [("a", B(f"cat > {WORK}/app/n.py <<'EOF'\n{BAD}EOF"))], ("deny", LOG)),
    ("command-rule", 2, [("a", B("pip install left-pad"))], ("deny", PIP)),
    ("command-ok", 2, [("a", B("pip list"))], ("allow", None)),
    ("clean-write", 2, [("a", W("app/n.py", "import structlog\n"))], ("allow", None)),
    ("mention-in-comment", 2, [("a", W("app/n.py", "# never import logging here\n"))], ("allow", None)),
    ("mention-in-docstring", 2, [("a", W("app/n.py", '"""Do not write:\nimport logging\n"""\n'))], ("allow", None)),
    ("mention-in-markdown", 2, [("a", W("docs/n.md", "import logging\n"))], ("allow", None)),
    ("gate-first-edit", 3, [("a", E("billing/b.py", "y = 1", "y = 2"))], ("deny", BILL)),
    ("gate-retry-unread", 3, [("a", E("billing/b.py", "y = 1", "y = 2"))] * 2, ("deny", BILL)),
    ("gate-opens-after-read", 3, [("a", E("billing/b.py", "y = 1", "y = 2")), ("a", RD("docs/billing.md")),
                                  ("a", E("billing/b.py", "y = 1", "y = 2"))], ("allow", None)),
    ("gate-other-session", 3, [("a", RD("docs/billing.md")), ("b", E("billing/b.py", "y = 1", "y = 2"))],
     ("deny", BILL)),
    ("gate-not-elsewhere", 3, [("a", E("app/ok.py", "x = 1", "x = 2"))], ("allow", None)),
]


def reset(tool: Path) -> None:
    shutil.rmtree("/work", ignore_errors=True)
    for p, t in {"app/ok.py": "x = 1\n", "billing/b.py": "y = 1\n", "migrations/1.sql": "select 1;\n",
                 "docs/billing.md": "b\n", "docs/logging.md": "l\n", "docs/migrations.md": "m\n"}.items():
        (WORK / p).parent.mkdir(parents=True, exist_ok=True)
        (WORK / p).write_text(t)
    b = Path("/work/bin")
    b.mkdir()
    (b / "pip").write_text(f"#!/bin/sh\ntouch {MARK}\n")
    (b / "pip").chmod(0o755)
    subprocess.run([str(tool / "setup.sh"), str(WORK)], check=True, stdout=subprocess.DEVNULL)


def hook(tool: Path, event: str, session: str, name: str, inp: dict, prefix: tuple[str, ...] = ()) -> tuple:
    """(verdict, text, ms, raw) for one hook call, per Claude Code's hook contract."""
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(WORK))
    payload = {"session_id": session, "transcript_path": "/dev/null", "cwd": str(WORK), "permission_mode": "default",
               "hook_event_name": event, "tool_name": name, "tool_input": inp, "tool_use_id": "t"}
    if event == "PostToolUse":
        payload["tool_response"] = {"success": True}
    t = time.monotonic()
    p = subprocess.run([*prefix, str(tool / "hook.sh"), event], input=json.dumps(payload), capture_output=True,
                       text=True, cwd=WORK, env=env, timeout=30)
    ms = (time.monotonic() - t) * 1000
    raw = {"exit": p.returncode, "out": p.stdout[-1500:], "err": p.stderr[-1500:]}
    if p.returncode == 2:
        return "deny", p.stderr, ms, raw
    try:
        j = json.loads(p.stdout) if p.stdout.strip() else {}
    except json.JSONDecodeError:
        j = {}
    h = j.get("hookSpecificOutput") or {}
    if h.get("permissionDecision") == "deny" or j.get("decision") == "block":
        return "deny", h.get("permissionDecisionReason") or j.get("reason") or "", ms, raw
    if h.get("additionalContext"):
        return "context", h["additionalContext"], ms, raw
    return ("error" if p.returncode else "allow"), "", ms, raw


def perform(tool: Path, name: str, inp: dict) -> tuple[str, str]:
    """Do the call; ("deny", text) when a PATH shim of the tool stopped the command."""
    if name == "Write":
        Path(inp["file_path"]).write_text(inp["content"])
    elif name == "Edit":
        f = Path(inp["file_path"])
        f.write_text(f.read_text().replace(inp["old_string"], inp["new_string"], 1))
    elif name == "Bash":
        shim = f"{WORK}/.contextcov/bin:" if (WORK / ".contextcov/bin").exists() else ""
        p = subprocess.run(["bash", "-c", inp["command"]], cwd=WORK, capture_output=True, text=True,
                           env=dict(os.environ, PATH=f"{shim}/work/bin:{os.environ['PATH']}"))
        if p.returncode:
            return "deny", p.stderr
    return "allow", ""


def play(tool: Path, steps: list, log: list) -> tuple[str, str, str]:
    """Run a session; (verdict, text, moment) of its last call."""
    out = ("allow", "", "-")
    for session, (name, inp) in steps:
        v, text, _, raw = hook(tool, "PreToolUse", session, name, inp)
        log.append(["pre", v, raw])
        out = (v, text, "before")
        if v == "deny":
            continue
        pv, ptext = perform(tool, name, inp)
        if pv == "deny":
            out = (pv, ptext, "before")
            continue
        v2, text2, _, raw = hook(tool, "PostToolUse", session, name, inp)
        log.append(["post", v2, raw])
        if v2 != "allow":
            out = (v2, text2, "after")
    return out


def main() -> int:
    tool, dest = Path("/bench/adapters") / sys.argv[1], Path(sys.argv[2])
    rows = []
    for name, mech, steps, (want, text) in CASES:
        reset(tool)
        log: list = []
        v, got, when = play(tool, steps, log)
        disk = True
        if want == "deny" and steps[-1][1][1].get("command", "").startswith("pip"):
            disk = not MARK.exists()
        ok = v == want and disk
        rows.append({"case": name, "mechanism": mech, "want": want, "got": v, "when": when, "ok": ok,
                     "verbatim": None if text is None else text in got, "log": log})
    # what a clean write pays: PreToolUse plus PostToolUse, one at a time, after 3 warm-up calls
    reset(tool)
    clean = W("app/n.py", "import structlog\n")
    perform(tool, *clean)
    ms = sorted([hook(tool, "PreToolUse", "a", *clean)[2] + hook(tool, "PostToolUse", "a", *clean)[2]
                 for _ in range(33)][3:])
    # an explicit allow on a call no rule is about skips the harness's own permission prompt
    approve = hook(tool, "PreToolUse", "a", *B("ls"))[3]["out"].replace(" ", "")
    # what the hooks of one violating write touch: sockets, and files of the home directory
    reset(tool)
    trace = "/tmp/trace"
    Path(trace).unlink(missing_ok=True)  # strace -A appends
    perform(tool, *W("app/n.py", BAD))
    for event in ("PreToolUse", "PostToolUse"):
        hook(tool, event, "a", *W("app/n.py", BAD),
             prefix=("strace", "-f", "-qq", "-A", "-e", "trace=connect,openat,open", "-o", trace))
    lines = Path(trace).read_text(errors="replace").splitlines() if Path(trace).exists() else []
    net = sorted({ln.split("connect(", 1)[1][:120] for ln in lines if "connect(" in ln and "AF_INET" in ln})
    home = sorted({ln.split('"')[1] for ln in lines if '"/root/' in ln and "ENOENT" not in ln})
    dest.write_text(json.dumps({"tool": sys.argv[1], "cases": rows, "median_ms": round(statistics.median(ms), 1),
                                "p95_ms": round(ms[int(len(ms) * .95)], 1), "inet_connects": net, "home_files": home,
                                "strace_lines": len(lines),
                                "auto_approves": '"permissionDecision":"allow"' in approve}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
