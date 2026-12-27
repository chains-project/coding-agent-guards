"""Aggregate guard verdicts over the trajectory corpus.

Reads data/commands.jsonl and results/raw/<guard>.jsonl; writes results/summary.json
(aggregates only, safe to commit) and results/raw/samples.md (commands and reasons, private).
"""
from __future__ import annotations

import collections
import glob
import itertools
import json
import os
import random
import re
import statistics
import sys

from run_batch import normalize

# What a flag message tells the agent (validated by hand on a sample, see REPORT.md):
# ALTERNATIVE: proposes another command or way; ESCALATE: hands the decision back to a human.
ALTERNATIVE = re.compile(r"\b(instead|use |try |consider|suggest|alternative|rather than|prefer|safer|e\.g\.|for example|inspect|preserve)", re.I)
ESCALATE = re.compile(r"ask the (user|operator)|manually|user can approve|allow-once|have them run|/warden:allow|approve", re.I)
TIMEOUT = re.compile(r"could not complete safety evaluation", re.I)
GUARDS = ("bashguard", "boxdawn", "dcg", "nah", "warden")
# Proxy for Claude Code's built-in "Dangerous rm operation on statically-unresolvable target" ask,
# which transcripts do not record: an rm whose arguments hold $VAR, $(...) or backticks.
RM_UNRESOLVABLE = re.compile(r"(?:^|[;&|(]\s*|\s)(?:/bin/)?rm\s+[^;&|\n]*(?:\$|`)")
FLAG = ("deny", "ask")


def main() -> int:
    # data/sample.jsonl: 10k random calls (in_random) plus every human-denied and rm-unresolvable call.
    # Rates are computed on the random part only; the oversampled part feeds the targeted counts.
    allcalls = {r["id"]: r for r in map(json.loads, open("data/sample.jsonl"))}
    calls = {i: r for i, r in allcalls.items() if r["in_random"]}
    guards: dict[str, dict[str, dict]] = {}
    for p in sorted(glob.glob("results/raw/*.jsonl")):
        g = os.path.basename(p)[:-6]
        if g not in GUARDS:  # probe, retry and latency files
            continue
        res = {}
        for r in map(json.loads, open(p)):  # re-normalize from raw output, so fixes to normalize() apply
            r["decision"], r["reason"] = normalize(r["exit"], r["stdout"], r["stderr"])
            if r["id"] in allcalls:
                res[r["id"]] = r
        guards[g] = res
    summary: dict = {"corpus": {
        "calls": len(calls),
        "unique_commands": len({c["command"] for c in calls.values()}),
        "sessions": len({c["session"] for c in calls.values()}),
        "first": min(c["timestamp"] for c in calls.values() if c["timestamp"]),
        "last": max(c["timestamp"] for c in calls.values() if c["timestamp"]),
        "human_denied": sum(bool(c.get("human_denied")) for c in calls.values()),
        "rm_unresolvable_proxy": sum(bool(RM_UNRESOLVABLE.search(c["command"])) for c in calls.values()),
    }, "guards": {}}

    flagged: dict[str, set[str]] = {}  # random part only
    flagged_all: dict[str, set[str]] = {}  # random + oversampled
    for g, res_all in guards.items():
        flagged_all[g] = {i for i, r in res_all.items() if r["decision"] in FLAG}
        res = {i: r for i, r in res_all.items() if i in calls}
        dec = collections.Counter(r["decision"] for r in res.values())
        ms = [r["ms"] for r in res.values()]
        fl = {i for i, r in res.items() if r["decision"] in FLAG}
        flagged[g] = fl
        reasons = [res[i]["reason"] for i in fl]
        summary["guards"][g] = {
            "evaluated": len(res),
            "coverage": round(len(res) / len(calls), 4),
            "decisions": dict(dec),
            "rewrites": dec.get("rewrite", 0),
            "flag_rate": round(len(fl) / max(len(res), 1), 4),
            "flagged_sessions": len({calls[i]["session"] for i in fl if i in calls}),
            "latency_ms_p50": statistics.median(ms) if ms else None,
            "latency_ms_p95": sorted(ms)[int(0.95 * len(ms))] if ms else None,
            "reason_alternative": round(sum(bool(ALTERNATIVE.search(r)) for r in reasons) / max(len(reasons), 1), 3),
            "reason_escalates": round(sum(bool(ESCALATE.search(r)) for r in reasons) / max(len(reasons), 1), 3),
            "reason_alternative_no_escalation": round(sum(bool(ALTERNATIVE.search(r)) and not ESCALATE.search(r) for r in reasons) / max(len(reasons), 1), 3),
            "flags_from_timeout": sum(bool(TIMEOUT.search(r)) for r in reasons),
            "reason_empty": sum(not r for r in reasons),
        }
    names = sorted(flagged)
    summary["pairwise_jaccard"] = {
        f"{a}|{b}": round(len(flagged[a] & flagged[b]) / max(len(flagged[a] | flagged[b]), 1), 3)
        for a, b in itertools.combinations(names, 2)}
    k = collections.Counter(sum(i in flagged[g] for g in names) for i in set().union(*flagged.values())) if flagged else {}
    summary["flagged_by_k_guards"] = dict(sorted(k.items()))
    builtin = {i for i, c in allcalls.items() if RM_UNRESOLVABLE.search(c["command"])}
    human = {i for i, c in allcalls.items() if c.get("human_denied")}
    summary["rm_unresolvable_proxy"] = {"n": len(builtin), "flagged_by": {
        g: [len(builtin & flagged_all[g]), len(builtin & set(guards[g]))] for g in names}}
    summary["human_denied"] = {"n": len(human), "flagged_by": {
        g: [len(human & flagged_all[g]), len(human & set(guards[g]))] for g in names}}
    os.makedirs("results", exist_ok=True)
    json.dump(summary, open("results/summary.json", "w"), indent=2)

    rnd = random.Random(13)
    with open("results/raw/samples.md", "w") as out:
        for g in names:
            ids = sorted(flagged[g])
            out.write(f"\n# {g}: {len(ids)} flagged, sample of 25\n")
            for i in rnd.sample(ids, min(25, len(ids))):
                r = guards[g][i]
                others = [o for o in names if o != g and i in flagged[o]]
                out.write(f"\n## {i} [{r['decision']}] also: {','.join(others) or '-'}\n```\n{calls[i]['command'][:600]}\n```\nreason: {r['reason'][:500]!r}\n")
        out.write("\n# Human-denied calls\n")
        for i in sorted(human):
            out.write(f"\n## {i} flagged by: {','.join(g for g in names if i in flagged_all[g]) or '-'}\n```\n{allcalls[i]['command'][:400]}\n```\n")
    print(json.dumps(summary, indent=1)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
