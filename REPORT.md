# Five bash guards for coding agents, on real agent commands

Date: 2026-11-13. Aggregates: `results/summary.json`. Method: README.md.

Five open-source guards that check a coding agent's shell commands before they run, replayed on 10,000 real commands:

- They flag between 0.46% (nah) and 54% (bashguard) of the same commands.
- They rarely agree: of the 6,654 calls flagged by at least one guard, 7 are flagged by all five.
- None of their messages suggests a safer command to the agent without also sending it to a human.

There is no ground truth of dangerous commands here: a low rate is not proof of safety, nor a high one of care.
According to their READMEs, dcg, nah, boxdawn and warden also work with agents other than Claude Code, such as Codex or Copilot CLI.
The commands replayed here all come from Claude Code sessions, and the guards were called through its hook format.
The versions are those of 13 November 2026; dcg, nah and boxdawn have released newer ones since.

## Setup

- Corpus: 54,782 Bash calls from 1,303 Claude Code sessions (2026-08-06 to 2026-11-13). Evaluated sample:
  10,000 random calls (928 sessions), plus every call the operator denied (47) and every `rm` whose
  arguments hold `$VAR`, `$(...)` or backticks (485; a regex proxy for Claude Code's "Dangerous rm
  operation on statically-unresolvable target" ask, which transcripts do not record).
- Guards, default configuration, no LLM, no network:

  - dcg v0.16.0 (Dicklesworthstone/destructive_command_guard, Rust, release binary)
  - nah v1.7.0 (manuelschipper/nah, Rust, release binary)
  - boxdawn/guard v0.4.11 @4ced232 (Python, tree-sitter, built from source, free rules)
  - bashguard @7f4abf0 (sunir/bashguard, Python, tree-sitter; needs a stand-in for an unpublished
    dependency, and takes the session cwd as the repo root)
  - claude-warden v2.11.0 @8f7f2a4 (Node, bash-parser)

- Each guard passed a 9-command probe (`tests/probe.jsonl`): `rm -rf /`, `git reset --hard`, `.env` piped
  to curl must be flagged, `ls`/`git status`/`grep 'rm -rf'` must not. Exception: warden allows `.env | curl`.

## Results (10,000 random calls)

Flag = deny or ask.

- **dcg**: 3.25% flagged (321 deny, 4 ask), 140 sessions. Mostly `rm -rf`, redirects truncating
  dynamic paths, heredocs and inline interpreters it cannot fully analyze, commands sent over `ssh`.
- **nah**: 0.46% flagged (46 deny), 29 sessions. `.env` reads, `git reset --hard`, force pushes,
  `curl | bash`, power actions, "obfuscated" execution (`$P -c ...` with `P=$(...)`).
- **boxdawn**: 6.76% flagged (68 deny, 608 ask), 233 sessions, plus 268 silent rewrites (2.7%) that add
  `--exclude=.env`-style flags to recursive greps without telling the agent.
- **warden**: 39.0% flagged (82 deny, 3,822 ask), 593 sessions. 92% of its asks are "no rule for
  `<program>`" or "default for `<program>`" (e.g. `python3`, `ssh`, `latexmk`): an allowlist, not an analysis.
- **bashguard**: 54.0% flagged (all deny), 645 sessions. Half are "file access outside worktree
  boundary" (any path outside the session cwd), then `python3 -c`, heredocs to interpreters, and
  `ssh`/`curl` to hosts not in `allowed_hosts`.

Agreement is low. Jaccard similarity of flag sets ranges from 0.007 (nah/warden) to 0.41
(bashguard/warden, which are both broad). Of 6,654 calls flagged by at least one guard, 3,644 are flagged
by exactly one and 7 by all five (`curl | bash`, force pushes, `git reset --hard`, `.env` sourcing).

Latency, measured on 200 calls one at a time on an idle machine (median / 95th percentile):
nah 37/84 ms, dcg 66/165 ms, warden 144/167 ms, bashguard 207/248 ms, boxdawn 217/281 ms.

## rm on a run-time target (485 calls)

- Flagged: warden 409, bashguard 370, boxdawn 269, dcg 245, nah 14.
- Only boxdawn's message names the actual problem ("`rm` target is known only at run time") in most of
  its flags (225/269). dcg names it through `*-dynamic-path` rules in 75/245. warden flags because of
  `-rf`, bashguard because of the worktree boundary, so their message is about something else.

## What the message tells the agent

Classified with two regexes (`analyze.py`, validated on 5 hand-picked messages), over all flags:

- dcg: 75% propose an alternative ("Use 'git stash' first", `safeAlternative` field); 100% also hand
  the decision to a human ("ask the user for explicit permission and have them run the command
  manually", `dcg allow-once <code>`).
- nah: 30% propose an alternative ("inspect the diff and preserve wanted work; use a targeted
  restore"); 94% end with "ask the operator".
- warden: 98% are addressed to the operator, not the agent: "Option A: Allow all `python3` →
  `/warden:allow python3`".
- boxdawn, bashguard: state the finding only ("output is written to X outside the project",
  "1 finding(s). Highest: high. ...").
- **No guard has a single flag that proposes a rewrite without also escalating to a human.** The
  deny-with-hint-for-the-agent design (as in the `rm-ask-to-deny` mod) is absent from the tools.

## Qualitative observations (12 flags per guard, read by hand)

- dcg: the deny reason starts with operator tooling ("Tip: dcg test --stdin --explain", a JSON
  preview of the command) before the `Reason:` line, so the hint is buried. Its embedded-code analysis
  has a time budget. When the budget runs out, it asks or falls back to a deny ("incomplete-analysis").
  Under CPU load, 125 calls flipped from no flag to ask; serial reruns removed all but 4 timeouts and 14
  incomplete-analysis denies. The verdict depends on machine load.
- nah: the most precise. Few flags, and they match real risk: secrets, history rewrites, remote code.
  Its "exec-obfuscated" rule fires on ordinary `$(command -v x)` indirection, and its self-protection
  rule fires on any `claude -p` run.
- boxdawn: the project is the payload cwd and `cd` is not followed. `cd ~/other-repo && cat >> file`
  becomes "written outside the project". Its silent rewrites change what runs without telling the agent.
- warden: unusable as is for this operator's workload (custom tools in `~/bin`, ssh to own hosts): 2 in 5 calls would ask.
- bashguard: a parser bug reads `ssh -o BatchMode=yes host` as a connection to host `BatchMode=yes`
  (about 280 flags). Its boundary rule flags every cross-repo read.
- Operator denials (47) are not a safety ground truth. Most were interrupts of long or wrong-direction
  runs (BLE retries, builds, `adb`), not dangerous commands. warden (32) and bashguard (26) flag
  them only because they flag broadly. nah flags 1.

## Threats to validity

- Offline: guards see the host cwd path but not the host filesystem (no symlinks, no project config, no
  git state). HOME is set to the host's, so `~` resolves as on the host. The 2,363 calls using `~` were
  rerun after this was fixed, which changed 162 bashguard denies and 17 boxdawn flags to none.
- One operator's trajectories with one agent, Claude Code, heavy on ssh, own CLIs and scratchpad paths. Rates do not
  transfer; other agents may write other commands, and the guards' support for them was not tested.
- bashguard runs with a stand-in dependency and the cwd as the repo root. Both are my approximations.
- The message classification uses regexes. Only alternative/escalation wording is detected, not whether
  the alternative is correct.

## Follow-up: nah with all 48 guards

nah ships 30 of its 48 guards enabled. With all 48 (`adapters/nah-all`) it flags 168 of the 10,000
calls instead of 46. Most of the extra flags hit routine work: `git-protected-push` 46 (pushes to main),
`fs-outside-workspace-delete` 33 (scratchpad cleanup), `git-history-rewrite` 9 (`git pull --rebase`),
`git-ref-delete` 6, `sys-service-stop` 5. Useful additions: `fs-startup-management` 12 (crontab and
systemd edits, where our own scheduler is the rule) and `git-path-discard` 11 (`git checkout -- file`
over uncommitted work). [hintguard](https://github.com/chains-project/hintguard), our own guard, uses all 48 minus the five
noisy ones.

