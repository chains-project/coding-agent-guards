#!/bin/sh
[ "$1" = PreToolUse ] || exit 0
exec /opt/venv-hintguard/bin/hintguard hook
