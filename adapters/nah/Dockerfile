# nah (manuelschipper/nah) as a Claude Code PreToolUse hook, for offline corpus runs.
# Uses the v1.7.0 release binary (x86_64 musl, sha256 checked on download into tools/bin):
# building from source needs several GB of disk.
# Build from the study root: docker build -t bsas-nah -f adapters/nah/Dockerfile .
FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
COPY tools/bin/x/nah /usr/local/bin/nah
# Default install for Claude Code: factory-default guards, default fail-open mode.
# nah is deterministic (no LLM step) and has no telemetry; state lives under $HOME/.nah.
# BSAS_MKCWD: nah canonicalizes the payload cwd, so run_batch creates it (empty) in the container.
ENV HOME=/root BSAS_MKCWD=1
RUN nah --version && (nah hook claude install || true) && (cat /root/.claude/settings.json || true)
COPY run_batch.py /study/run_batch.py
WORKDIR /tmp
