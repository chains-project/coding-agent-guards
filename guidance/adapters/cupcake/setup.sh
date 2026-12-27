#!/bin/sh
set -e
cd "$1"
/opt/cupcake/bin/cupcake --opa-path /opt/cupcake/bin/opa init --harness claude >/dev/null 2>&1
cp /bench/adapters/cupcake/*.rego .cupcake/policies/claude/
mkdir -p .cupcake/signals
cp /bench/adapters/cupcake/docs_read.py .cupcake/signals/
chmod +x .cupcake/signals/docs_read.py
