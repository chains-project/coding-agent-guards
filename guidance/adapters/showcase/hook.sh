#!/bin/sh
# The two hooks its settings.json registers for edits and for the Skill tool.
case $1 in PreToolUse) h=skill-verification-guard.sh ;; *) h=skill-activation-tracker.sh ;; esac
exec env SKIP_PRETOOLUSE_AI=true .claude/hooks/$h
