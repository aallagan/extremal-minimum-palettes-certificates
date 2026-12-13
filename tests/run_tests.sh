#!/bin/sh
# Negative and positive tests for checker/drup_check.  Run from the archive root
# after "make checker".  Exit status 0 iff every test behaves as expected.
set -u
CHK=./checker/drup_check
fail=0
expect() {  # expect <wanted-exit-code> <description> <cnf> <proof>
  "$CHK" "$3" "$4" > /dev/null 2>&1; got=$?
  if [ "$got" -eq "$1" ]; then echo "PASS  $2 (exit $got)";
  else echo "FAIL  $2 (expected exit $1, got $got)"; fail=1; fi
}
expect 0 "valid refutation of r4k7"                     instances/r4k7.cnf      proofs/r4k7.drup
expect 0 "valid refutation of red_r4k7"                 instances/red_r4k7.cnf  proofs/red_r4k7.drup
expect 1 "truncated proof is rejected"                  instances/r4k7.cnf      tests/truncated_proof.drup
expect 1 "fabricated lemma is rejected"                 instances/r4k7.cnf      tests/fabricated_lemma.drup
expect 1 "valid proof with a satisfiable formula"       tests/satisfiable_formula.cnf proofs/r4k7.drup
expect 2 "formula without DIMACS header is rejected"    tests/missing_header.cnf proofs/r4k7.drup
expect 2 "out-of-range literal in proof is rejected"    instances/r4k7.cnf      tests/out_of_range_literal.drup
exit $fail
