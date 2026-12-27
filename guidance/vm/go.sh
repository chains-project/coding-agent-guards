#!/bin/sh
# From the workstation: ship the harness, rerun the VM, fetch the results. usage: go.sh HOST
set -e
cd "$(dirname "$0")/.."
rsync -a vm "$1":guidance-bench/
rsync -a bench.py adapters vm/init.sh "$1":guidance-bench/bench/
ssh -o BatchMode=yes -o ClearAllForwardings=yes "$1" 'cd ~/guidance-bench && setsid nohup vm/run.sh > run.log 2>&1 < /dev/null & wait $!'
rsync -a "$1":guidance-bench/results .
