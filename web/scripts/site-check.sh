#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
L=${RUNNER_TEMP:-/tmp}/site
OUT=${GITHUB_STEP_SUMMARY:-/dev/null}
mkdir -p "$L"

npm ci --no-audit --no-fund
npm i --no-save --no-audit --no-fund playwright@1.63.0 lighthouse@13
npx playwright install --with-deps chromium
npm run build
npx next start -p 3000 > "$L/next.log" 2>&1 &
server=$!
trap 'kill $server || true' EXIT
curl -s --retry 20 --retry-connrefused --retry-delay 1 -o /dev/null http://localhost:3000

flows=$(sed -n 's/.*const flows = \[//p' e2e/main-flow.cjs | sed 's/\.\.\.([A-Z_]* ? \[\([^]]*\)\] : \[\])/\1/g; s/, \.\.\..*//; s/\].*//; s/ //g')
IFS=, read -ra all <<< "$flows,staticData"
echo "${#all[@]} axın: ${all[*]}"
part() {
  local list=""
  for ((i = $1; i < ${#all[@]}; i += 3)); do list="$list,${all[i]}"; done
  E2E_ONLY=${list#,} SHOTS=0 node e2e/main-flow.cjs > "$L/e2e_$1.log" 2>&1
}
fail=0
pids=()
for s in 0 1 2; do part $s & pids+=($!); done
for p in "${pids[@]}"; do wait "$p" || fail=1; done
node e2e/a11y.cjs > "$L/a11y.log" 2>&1 || fail=1
cat "$L"/e2e_*.log "$L/a11y.log"

CHROME_PATH=$(node -e 'console.log(require("playwright").chromium.executablePath())')
export CHROME_PATH
for path in / /mehelle /mehelle/bine $([ "$(node -p 'require("./server-data/coverage.json").sumqayit')" = true ] && echo /mehelle/sumqayit); do
  for n in 1 2 3; do
    npx lighthouse "http://localhost:3000$path" --quiet --output=json --output-path="$L/lh$(tr / _ <<< "$path")_$n.json" --chrome-flags="--headless=new --no-sandbox"
  done
done
node scripts/site-report.mjs "$L" | tee -a "$OUT" || fail=1
exit $fail
