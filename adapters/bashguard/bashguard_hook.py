"""`bashguard hook` without the data-grammar CLI framework.

bashguard's CLI (bashguard/cli.py) dispatches argv through `data_grammar`, a dependency that
pyproject.toml resolves from a sibling path (`../data-grammar`) and that is not published
(not on PyPI, no public GitHub repo as of 2026-11-13). For `hook`, the grammar maps the token
to `Entry.hook_mode()` and writes `str(Output)` to stdout. This script does exactly that and
then applies cli.main()'s exit-code mapping, so the verdict comes from bashguard's own code
(bashguard.types._gates_output -> rules, policy, approval cache, credentials, seatbelt).
The stub only provides the two base classes bashguard.types subclasses.
"""
from __future__ import annotations

import json
import sys
import types

_dg = types.ModuleType("data_grammar")


class _Base:
    def __init__(self, **kwargs):
        pass


_dg.Document = _Base
_dg.Output = _Base
sys.modules.setdefault("data_grammar", _dg)


def main() -> int:
    try:
        import io

        import bashguard.context
        from bashguard.types import Entry

        raw = sys.stdin.read()
        # Study default: the payload cwd is taken as the git worktree root. In real use bashguard
        # runs `git rev-parse --show-toplevel` in its own cwd (the session's project dir, usually
        # the repo root), which enables content.outside_boundary (HIGH -> deny for absolute/~ paths
        # outside the repo). Offline, the original host path does not exist in the container.
        cwd = (json.loads(raw) or {}).get("cwd") if raw.strip() else None
        if cwd:
            bashguard.context._git_worktree_root = lambda _cwd: cwd
        sys.stdin = io.StringIO(raw)

        output = str(Entry().hook_mode())
        sys.stdout.write(output)
        # Same mapping as bashguard.cli.main()
        if output.strip():
            try:
                data = json.loads(output)
                if data.get("permissionDecision") == "deny":
                    return 2
            except (json.JSONDecodeError, AttributeError, ValueError):
                pass
        return 0
    except Exception as e:  # cli.main(): "Unexpected error" -> exit 1
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
