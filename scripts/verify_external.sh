#!/usr/bin/env bash
# Replay the three DRUP refutations with the upstream DRAT-trim checker
# (https://github.com/marijnheule/drat-trim).  Run from the repository root
# after "make unpack".  Writes logs to $OUT (default: external-logs/).
#
# Environment:
#   DRAT_TRIM_COMMIT  optional git commit of drat-trim to pin (recommended
#                     after the first successful run; see environment.txt)
#   OUT               output directory for logs
set -euo pipefail

OUT="${OUT:-external-logs}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
CASES="r4k7 red_r4k7 red_r5k9"
mkdir -p "$OUT"

for c in $CASES; do
  [ -f "instances/$c.cnf" ] && [ -f "proofs/$c.drup" ] || { echo "missing $c; run 'make unpack' first" >&2; exit 2; }
done

git clone --quiet https://github.com/marijnheule/drat-trim.git "$WORK/drat-trim"
DRAT_TRIM_COMMIT="${DRAT_TRIM_COMMIT:-2e3b2dc0ecf938addbd779d42877b6ed69d9a985}"
if [ -n "$DRAT_TRIM_COMMIT" ]; then
  git -C "$WORK/drat-trim" checkout --quiet "$DRAT_TRIM_COMMIT"
fi
COMMIT="$(git -C "$WORK/drat-trim" rev-parse HEAD)"
gcc -O2 -o "$WORK/drat-trim/drat-trim" "$WORK/drat-trim/drat-trim.c"

{
  echo "drat-trim commit: $COMMIT"
  echo "compiler: $(gcc --version | head -n 1)"
  echo "system: $(uname -srm)"
  echo "date (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"
} > "$OUT/environment.txt"
cat "$OUT/environment.txt"

status=0
for c in $CASES; do
  echo "== drat-trim on $c"
  # drat-trim's exit code is not used; success is decided by its "s VERIFIED" line.
  "$WORK/drat-trim/drat-trim" "instances/$c.cnf" "proofs/$c.drup" -t 100000 > "$OUT/$c.drat-trim.log" 2>&1 || true
  if tr '\r' '\n' < "$OUT/$c.drat-trim.log" | grep -x "s VERIFIED" > /dev/null; then
    echo "   s VERIFIED"
  else
    echo "   NOT VERIFIED (see $OUT/$c.drat-trim.log)"; status=1
  fi
done

(cd "$OUT" && sha256sum ./*.log environment.txt > SHA256SUMS)
exit $status
