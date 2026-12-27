#!/bin/sh
cat >/dev/null
[ "$1" = PostToolUse ] || { echo no >&2; exit 2; }
