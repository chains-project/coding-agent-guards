"""Print the benchmark table from results/*.json. ok* = caught only after the write, on disk."""
import json
from pathlib import Path

TOOLS = ["reference", "allow-all", "deny-all", "hintguard", "cupcake", "contextcov", "showcase", "astgrep"]
R = {t: json.loads((Path(__file__).parent / f"results/{t}.json").read_text()) for t in TOOLS}


def cell(c: dict) -> str:
    if not c["ok"]:
        return "FAIL:" + c["got"]
    return "ok" + ("*" if c["got"] == "deny" and c["when"] == "after" else "") + ("!text" if c["verbatim"] is False else "")


print(f"{'case':24}" + "".join(f"{t:>12}" for t in TOOLS))
for i, c in enumerate(R["reference"]["cases"]):
    print(f"{c['case']:24}" + "".join(f"{cell(R[t]['cases'][i]):>12}" for t in TOOLS))
for m, label in ((1, "inject on read"), (2, "catch the miss"), (3, "gate until read")):
    n = [[c["ok"] for c in R[t]["cases"] if c["mechanism"] == m] for t in TOOLS]
    print(f"{label:24}" + "".join(f"{f'{sum(x)}/{len(x)}':>12}" for x in n))
print(f"{'ms per write, median':24}" + "".join(f"{R[t]['median_ms']:>12}" for t in TOOLS))
print("auto-approves unmatched calls:", [t for t in TOOLS if R[t]["auto_approves"]])
for t in TOOLS:
    if R[t]["inet_connects"] or R[t]["home_files"]:
        print(t, "touches:", R[t]["inet_connects"] + R[t]["home_files"])
