#!/bin/sh
# Runs one of the plugin's Python hook scripts with the first Python 3 found on PATH.
# Usage: sh hook.sh <script.py>   (stdin = the hook's JSON input, passed through)
# A missing Python never breaks Claude Code: the hook exits 0, and at session start Claude is told once.
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
    exec "$c" "$DIR/$1"
  fi
done
echo "proven-lessons: Python 3.9+ not found on PATH; the plugin is inactive until you install it (https://www.python.org/downloads/)" >&2
if [ "$1" = "check.py" ] && grep -q '"SessionStart"' 2>/dev/null; then
  printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"The proven-lessons plugin is installed but inactive: Python 3.9 or newer was not found on PATH. Tell the user once, in one line, that they need python3 on PATH (or can uninstall the plugin with /plugin)."}}'
fi
exit 0
