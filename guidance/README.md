# Do guidance tools deliver the right rule at the right moment?

Benchmark of open-source tools that can turn a guideline ("read docs/billing.md before touching billing/")
into a guarantee for a coding agent. Every tool enforces the same small policy; scripted agent sessions
are replayed against it as Claude Code hook payloads. Findings: [REPORT.md](REPORT.md).

## Mechanisms and cases

17 cases in `bench.py`, positives and negatives for each mechanism:

- **inject on read** (2): reading a matching file adds the pointer; reading another file adds nothing.
- **catch the miss** (10): a violating write, edit or command is denied with the rule's exact text, also when
  repeated or written through the shell; clean code and mere mentions (comment, docstring, markdown) pass.
- **gate until read** (5): the first edit of a guarded file is denied until its doc was read in that session.

A call that is not denied is really performed, so verdicts are checked on disk. `ok*` in the table: caught
only after the write. Three controls validate the harness: `reference` (passes all), `allow-all`, `deny-all`.
No LLM is involved: this measures what the tool guarantees, not whether the agent then complies.

## Isolation

- Sources and binaries are pinned by commit and sha256; wheels and npm packages by the hashes in
  `vm/reqs-*.txt` and the tool's `package-lock.json`; Python packages at least two weeks old.
- Fetching executes nothing: wheels only, `npm ci --ignore-scripts` (`vm/fetch.sh`).
- Third-party code first runs in a throwaway KVM virtual machine without a network card, itself in a
  container with no network, no capabilities and an unprivileged user (`vm/run.sh`).
- A canary SSH key and `.bashrc` in the VM, and an strace of each tool's hooks, show what it opens or dials.

## Run

The pinned inputs (`in/`) and the VM disk go in `~/guidance-bench` on the server.

```console
vm/fetch.sh            # on the server, once, with the pinned inputs in in/ (versions: REPORT.md)
vm/go.sh HOST          # from here: ship the harness, run the VM, fetch results/
python3 report.py      # the table
```
