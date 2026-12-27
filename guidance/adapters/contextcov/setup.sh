#!/bin/sh
set -e
cd /opt/contextcov
/opt/venv-contextcov/bin/python -m src.setup_shims --mapping /bench/adapters/contextcov/mapping.json --contextcov-dir "$1/.contextcov"
