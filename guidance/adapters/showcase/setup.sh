#!/bin/sh
set -e
mkdir -p "$1/.claude/skills"
mkdir -p "$1/.claude/hooks"
cd /opt/showcase/.claude/hooks
for f in *; do [ "$f" = node_modules ] || cp -r "$f" "$1/.claude/hooks/"; done
ln -s /opt/showcase/.claude/hooks/node_modules "$1/.claude/hooks/node_modules"
cp /bench/adapters/showcase/skill-rules.json "$1/.claude/skills/"
