# Reproduction targets for the computational verification (Appendix A) of
# "Extremal List Assignments on Minimum Palettes".  Run from the repository root.
CC     ?= gcc
CFLAGS ?= -O2 -Wall -Wextra
PY     ?= python3
CASES  := r4k7 red_r4k7 red_r5k9

.PHONY: all unpack checker test verify external controls regenerate checksums clean

all: unpack checker test verify

# Decompress the formulas and proofs (stored as .xz) and check their content hashes.
unpack:
	@for c in $(CASES); do \
	  [ -f instances/$$c.cnf ] || xz -dk instances/$$c.cnf.xz; \
	  [ -f proofs/$$c.drup ]   || xz -dk proofs/$$c.drup.xz; \
	done
	sha256sum -c SHA256SUMS.unpacked

checker: checker/drup_check

checker/drup_check: checker/drup_check.c
	$(CC) $(CFLAGS) -o $@ $<

# Positive and negative tests of the bundled checker.
test: unpack checker
	sh tests/run_tests.sh

# Replay the three DRUP refutations with the bundled checker (about 3 minutes).
verify: unpack checker
	@for c in $(CASES); do \
	  echo "== $$c"; ./checker/drup_check instances/$$c.cnf proofs/$$c.drup || exit 1; \
	done

# Replay the three refutations with the upstream DRAT-trim checker
# (needs git and network access; see scripts/verify_external.sh).
external: unpack
	bash scripts/verify_external.sh

# Satisfiable control runs (requires python-sat); compare with witnesses/.
controls:
	$(PY) solvers/solve_q2.py 4 7 14 /dev/null
	$(PY) solvers/solve_q2.py 5 9 25 /dev/null

# Regenerate the formulas (byte-identical to instances/), re-solve and re-verify.
regenerate: unpack checker
	mkdir -p regen
	$(PY) encoders/encode_q2.py      4 7 15 regen/r4k7.cnf
	$(PY) encoders/encode_reduced.py 4 7    regen/red_r4k7.cnf
	$(PY) encoders/encode_reduced.py 5 9    regen/red_r5k9.cnf
	cmp regen/r4k7.cnf     instances/r4k7.cnf
	cmp regen/red_r4k7.cnf instances/red_r4k7.cnf
	cmp regen/red_r5k9.cnf instances/red_r5k9.cnf
	$(PY) solvers/solve_q2.py  4 7 15 regen/r4k7.drup
	$(PY) solvers/solve_cnf.py regen/red_r4k7.cnf regen/red_r4k7.drup
	$(PY) solvers/solve_cnf.py regen/red_r5k9.cnf regen/red_r5k9.drup
	./checker/drup_check regen/r4k7.cnf     regen/r4k7.drup
	./checker/drup_check regen/red_r4k7.cnf regen/red_r4k7.drup
	./checker/drup_check regen/red_r5k9.cnf regen/red_r5k9.drup

# Manifest of every tracked file (excluding unpacked and generated files).
checksums: clean
	find . -type f ! -path './.git/*' ! -name SHA256SUMS \
	  ! -path './instances/*.cnf' ! -path './proofs/*.drup' \
	  | sort | xargs sha256sum > SHA256SUMS

clean:
	rm -rf regen external-logs checker/drup_check encoders/__pycache__ solvers/__pycache__
	rm -f $(addprefix instances/,$(addsuffix .cnf,$(CASES))) $(addprefix proofs/,$(addsuffix .drup,$(CASES)))
