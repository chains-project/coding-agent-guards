# dcg (Dicklesworthstone/destructive_command_guard) as a Claude Code PreToolUse hook, offline.
# Uses the v0.16.0 release binary (x86_64 musl, sha256 checked on download into tools/bin):
# building from source needs several GB of disk. Source of the same version: tools/destructive_command_guard.
# Build from the study root: docker build -t bsas-dcg -f adapters/dcg/Dockerfile .
FROM python:3.12-slim-bookworm
COPY tools/bin/x/dcg /usr/local/bin/dcg
COPY run_batch.py /study/run_batch.py
# Default install for Claude Code = hook command "/abs/path/dcg", no config file
# (default packs: core.filesystem, core.git, system.disk). History is opt-in (off);
# update checks never run in hook mode; DCG_NO_UPDATE_CHECK makes that explicit.
ENV HOME=/home/user DCG_NO_UPDATE_CHECK=1 NO_COLOR=1 BSAS_MKCWD=1
RUN mkdir -p /home/user && chmod 777 /home/user && dcg --version
WORKDIR /tmp
