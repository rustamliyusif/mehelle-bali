#!/usr/bin/env bash
set -euo pipefail
name="$1"
label="${2:-$1}"
out="${RUNNER_TEMP:-/tmp}/time_${label}.txt"
if [ "$name" = "pytest" ]; then cmd=(.venv/bin/python -m pytest -q); else cmd=(.venv/bin/python "pipeline/${name}.py"); fi
set +e
/usr/bin/time -v -o "$out" "${cmd[@]}"
rc=$?
set -e
rss_kb=$(awk -F': ' '/Maximum resident set size/{print $2}' "$out" 2>/dev/null || echo 0)
wall=$(awk -F': ' '/Elapsed \(wall clock\)/{print $2}' "$out" 2>/dev/null || echo "?")
line=$(awk -v n="$label" -v k="${rss_kb:-0}" -v w="$wall" -v r="$rc" 'BEGIN{printf "| %s | %.2f GB | %s%s |", n, k/1048576, w, (r==0?"":" (exit " r ")")}')
echo "$line"
[ -n "${RUNNER_TEMP:-}" ] && echo "$line" >> "$RUNNER_TEMP/rss.md"
exit $rc
