# Guards for coding agents

Offline evaluation of five open-source bash guards for coding agents: hooks that statically analyze each shell
command before the agent runs it. They are replayed on 10,000 commands of our own past sessions, all with Claude Code.
Findings: [REPORT.md](REPORT.md).

## Pipeline

```console
python3 extract.py                       # ~/.claude/projects/**/*.jsonl -> data/commands.jsonl (private)
docker build -t bsas-<g> -f adapters/<g>/Dockerfile .   # g in bashguard boxdawn dcg nah warden
INPUT=probe.jsonl ...                    # see adapters: probe = tests/probe.jsonl (known +/-/boundary)
./run_guard.sh <g> [jobs]                # offline (--network none) over data/sample.jsonl -> results/raw/<g>.jsonl
python3 analyze.py                       # -> results/summary.json (aggregates) + results/raw/samples.md (private)
```

- `run_batch.py`: generic driver; feeds each call as a Claude Code PreToolUse payload to the guard and
  normalizes its exit code / hook JSON to `deny | ask | allow | rewrite | warn | none | error`.
- `data/`, `tools/` (guard sources and release binaries) and `results/raw/` are gitignored: they hold
  trajectory content, which can contain secrets.
- Guards run with `--network none` and `HOME=/home/martin`, so `~` resolves as on the host.

## Guidance tools

[`guidance/`](guidance/README.md) benchmarks tools that deliver a guideline at the right moment (inject, deny,
gate until read), in an offline VM. Findings: [guidance/REPORT.md](guidance/REPORT.md).
