#!/bin/bash
# On the server: download the locked dependencies. Nothing downloaded is executed: wheels only, and npm
# without install scripts; integrity comes from the hashes in reqs-*.txt and package-lock.json.
set -euo pipefail
cd "$(dirname "$0")/.."
u="$(id -u):$(id -g)"
for t in contextcov hintguard; do
  cp "vm/reqs-$t.txt" in/
  docker run --rm --cap-drop ALL --security-opt no-new-privileges --user "$u" -e HOME=/tmp -v "$PWD/in:/in" python:3.12-slim-bookworm \
    pip download -q --only-binary=:all: --no-deps --require-hashes -r "/in/reqs-$t.txt" -d "/in/wheels-$t" &
done
docker run --rm --cap-drop ALL --security-opt no-new-privileges --user "$u" -e HOME=/tmp -v "$PWD/in/showcase/.claude/hooks:/h" -w /h \
  node:22-bookworm-slim npm ci --ignore-scripts --no-audit --no-fund --loglevel=error &
wait -n; wait -n; wait -n
