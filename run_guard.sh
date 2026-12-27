#!/bin/sh
# Run one guard's container offline over the full corpus: run_guard.sh <guard> [jobs]
# Writes results/raw/<guard>${SUFFIX}.jsonl (resumable). HOME is the original user's home, so that
# guards resolve `~` as on the host (the container's own HOME made in-project paths look outside).
set -eu
cd "$(dirname "$0")"
g=$1; j=${2:-4}
exec docker run --rm --network none --name "bsas-run-$g${SUFFIX:-}" -e HOME=/home/martin \
  -v "$PWD/data:/data:ro" -v "$PWD/results/raw:/out" "bsas-$g" \
  python3 /study/run_batch.py "$(cat "adapters/$g/hook.txt")" -i "/data/${INPUT:-sample.jsonl}" -o "/out/$g${SUFFIX:-}.jsonl" -j "$j"
