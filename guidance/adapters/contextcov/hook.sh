#!/bin/sh
[ "$1" = PostToolUse ] || exit 0
exec /opt/venv-contextcov/bin/python /bench/adapters/contextcov/post.py
