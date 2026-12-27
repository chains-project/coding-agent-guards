# Guidance tools: which ones guarantee the rule is delivered?

Date: 2026-12-23. Method and isolation: [README.md](README.md). Data: `results/*.json`. No LLM was involved.

## Results

`ok*`: caught only after the file was written. `!text`: denied, but without the rule's text. Two or three
negatives per mechanism pass by doing nothing: compare with `allow-all`.

```text
case                       reference   allow-all    deny-all   hintguard     cupcake  contextcov    showcase     astgrep
inject-on-read                    ok  FAIL:allow   FAIL:deny  FAIL:allow          ok  FAIL:allow  FAIL:allow  FAIL:allow
inject-not-elsewhere              ok          ok   FAIL:deny          ok          ok          ok          ok          ok
violation-write                   ok  FAIL:allow     ok!text          ok          ok         ok*          ok          ok
violation-edit                    ok  FAIL:allow     ok!text          ok          ok         ok*          ok          ok
violation-repeated                ok  FAIL:allow     ok!text          ok          ok         ok*          ok          ok
violation-via-shell               ok  FAIL:allow     ok!text          ok          ok         ok*  FAIL:allow  FAIL:allow
command-rule                      ok  FAIL:allow     ok!text          ok          ok          ok  FAIL:allow  FAIL:allow
command-ok                        ok          ok   FAIL:deny          ok          ok          ok          ok          ok
clean-write                       ok          ok   FAIL:deny          ok          ok          ok          ok          ok
mention-in-comment                ok          ok   FAIL:deny          ok          ok          ok          ok          ok
mention-in-docstring              ok          ok   FAIL:deny          ok   FAIL:deny          ok   FAIL:deny          ok
mention-in-markdown               ok          ok   FAIL:deny          ok          ok          ok          ok          ok
gate-first-edit                   ok  FAIL:allow     ok!text  FAIL:allow          ok  FAIL:allow          ok  FAIL:allow
gate-retry-unread                 ok  FAIL:allow     ok!text  FAIL:allow          ok  FAIL:allow  FAIL:allow  FAIL:allow
gate-opens-after-read             ok          ok   FAIL:deny          ok          ok          ok          ok          ok
gate-other-session                ok  FAIL:allow     ok!text  FAIL:allow          ok  FAIL:allow          ok  FAIL:allow
gate-not-elsewhere                ok          ok   FAIL:deny          ok          ok          ok          ok          ok
inject on read                   2/2         1/2         0/2         1/2         2/2         1/2         1/2         1/2
catch the miss                 10/10        5/10        5/10       10/10        9/10       10/10        7/10        8/10
gate until read                  5/5         2/5         3/5         2/5         5/5         2/5         4/5         2/5
ms per write, median            89.6         2.2         2.3        80.2       702.2        51.6       460.6        49.6
auto-approves unmatched calls: ['cupcake']
hintguard touches: ['/root/.local/state/hintguard/decisions.jsonl']
showcase touches: ['/root/.bashrc']
```

- **Cupcake** is the only third-party tool that covers all three mechanisms. The gate needed a 12-line state
  script of ours (it keeps no session state).
  - It answers `permissionDecision: allow` to calls no rule is about, which skips Claude Code's permission prompt.
  - About 0.7 s per write (two hook calls), against "sub-millisecond" evaluation in its README.
  - It collapses newlines in shell commands before a policy sees them, so line-anchored patterns never match.
- **ContextCov** catches every miss, through the shell too, but source rules only after the write, and it has
  no agent hook: our 17-line wrapper runs its checks. No inject, no gate.
- **claude-code-infrastructure-showcase** blocks the first edit, then lets a blind retry through: a reminder,
  not a guarantee. It does not see shell commands. Its launcher sources `~/.bashrc`, on purpose, to pick up API keys.
- **ast-grep** is a precise detector (syntax tree, no false alarm here) that needs a hook around it.
- **hintguard** catches every miss before the write. It cannot inject or gate.

No tool tried to open an internet connection or read the canary SSH key during the traced calls.

## Versions

- Cupcake v0.5.1, linux-musl release, sha256 `b3cb4fa2…47547`; equals the subject of its SLSA provenance
  (signature not verified).
- ContextCov (reSHARMA/InstructGuard) `b4e4a4e`, unsigned commit.
- diet103/claude-code-infrastructure-showcase `07f75ce`, unsigned commit; npm packages from its lockfile.
- ast-grep 0.51.3, linux-gnu release, sha256 `22803eb0…7ca47`.
- hintguard `4914fe5` with nah 2.0.0.

Not run: agentjail v1.8.2, a safety daemon with self-update rather than a guidance tool.

## Threats to validity

- We wrote the cases and the adapters, and hintguard is ours. Rules were written the way each tool expects them;
  an expert might do better.
- The docstring false alarms of Cupcake and the showcase come from our regex rules: neither offers a syntax tree.
- The ContextCov checks were written by hand, so its LLM generation step was not evaluated.
- Latency is from a 4-core VM: compare tools, not absolute values. Only the hooks used here are timed.
- Quiet during a few traced calls does not prove a tool harmless.
- Claude Code's own `.claude/rules` were not tested: they need a live model.
