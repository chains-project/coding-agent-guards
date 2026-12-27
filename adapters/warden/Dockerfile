# claude-warden (banyudu/claude-warden) PreToolUse hook, rebuilt from the pinned clone in tools/claude-warden.
# Build from the study root: docker build -t bsas-warden -f adapters/warden/Dockerfile .
FROM node:22-bookworm-slim AS build
RUN corepack enable && corepack prepare pnpm@10.12.1 --activate
WORKDIR /src
COPY tools/claude-warden/package.json tools/claude-warden/pnpm-lock.yaml tools/claude-warden/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY tools/claude-warden/ ./
# Discard the shipped dist; rebuild it from src (tsup bundles bash-parser and yaml into the .cjs files).
RUN rm -rf dist && pnpm run build

FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*
COPY --from=build /src/dist /opt/claude-warden/dist
COPY --from=build /src/config /opt/claude-warden/config
COPY --from=build /src/package.json /opt/claude-warden/package.json
# Default plugin install: no ~/.claude/warden.yaml, so only the built-in defaults (src/defaults.ts) apply.
# HOME is fixed so the user-config lookup (~/.claude/warden.{yaml,json}) finds an empty, known directory.
ENV HOME=/home/warden
RUN mkdir -p /home/warden/.claude
COPY run_batch.py /study/run_batch.py
