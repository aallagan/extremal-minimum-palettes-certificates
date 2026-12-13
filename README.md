# Computational supplement to "Extremal List Assignments on Minimum Palettes"

Julian Allagan, Vitaly Voloshin, Kevin Pereyra, Benkam Bobga Jr. and Shanzhen Gao.

This repository contains the encodings, unsatisfiability certificates, checker,
tests and logs supporting Appendix A of the article, which establishes

    N_4(7;9) = p(7,4;9) = 22    and    N_5(9;11) = p(9,5;11) = 30.

The mathematical reduction is stated in Appendix A of the article; implementation
details are in [`docs/TECHNICAL_NOTES.md`](docs/TECHNICAL_NOTES.md).

## What is certified

Here q = 2, n = k + 2, δ = 3r − k − 2, s = δ − 1 and
η(n,s) = max{ C(2s+1,2), C(s,2) + s(n−s) − ⌈s/2⌉ }, so η(9,2) = 14 and η(11,3) = 25.
The value p(k,r;n) = C(n,2) − η(n,s) is Theorem 4.3 (analytic). Each formula
below is unsatisfiable, which gives N_r(k;n) ≥ C(n,2) − η(n,s).

| case | n | δ | formulation | formula asserts | certificate depends on |
|---|---|---|---|---|---|
| r4k7 | 9 | 3 | full | a bad assignment with ≥ η+1 transversal pairs per part | Theorem 2.2 only |
| red_r4k7 | 9 | 3 | reduced | failure of the rainbow statement of Theorem 4.6(c) | Thm 2.2, Lemmas 4.2, 4.5, (R1) |
| red_r5k9 | 11 | 4 | reduced | same | Thm 2.2, Lemmas 4.2, 4.5, (R1) |

Symmetry breaking in the reduced formulation: the last r − s graphs have at most
em_2(n,s) edges (by (R1), at most s graphs exceed this bound), and graph 0 contains
the matching {0,1},{2,3},…,{2s,2s+1} (by Lemma 4.2 and relabeling of colors).

## Repository layout

```
encoders/    encode_q2.py (full), encode_reduced.py (reduced)
solvers/     solve_q2.py (full; also brute-force checks control models), solve_cnf.py
checker/     drup_check.c  (separately implemented forward RUP checker)
instances/   *.cnf.xz      (DIMACS formulas, xz-compressed)
proofs/      *.drup.xz     (DRUP refutations, xz-compressed)
witnesses/   satisfiable control runs at the extremal threshold
tests/       run_tests.sh and fixtures for the checker
logs/        bundled-checker output for the three proofs
scripts/     verify_external.sh (replay with upstream DRAT-trim)
docs/        TECHNICAL_NOTES.md
.github/workflows/verify-certificates.yml   (GitHub Actions replay)
Makefile, requirements.txt, SHA256SUMS, SHA256SUMS.unpacked, CITATION.cff,
.zenodo.json, LICENSE
```

`SHA256SUMS` covers every tracked file; `SHA256SUMS.unpacked` covers the six
decompressed formulas and proofs.

## Reproduction (Linux, macOS or WSL)

Requirements: `make`, `xz`, a C compiler. Python ≥ 3.9 with `python-sat==1.9.dev27`
(see `requirements.txt`) is needed only for `regenerate` and `controls`.

```
sha256sum -c SHA256SUMS     # integrity of the repository
make unpack                 # decompress and check SHA256SUMS.unpacked
make test                   # 7 checker tests, all must print PASS
make verify                 # replay the 3 proofs with the bundled checker (~3 min)
make external               # replay with upstream DRAT-trim (needs git + network)
pip install -r requirements.txt
make regenerate             # rebuild formulas byte-identically, re-solve, re-verify
make controls               # satisfiable control runs
```

Expected output of `make verify` (each block ends with `s VERIFIED`):

| instance | variables | clauses | lemmas checked | deletions ignored | time |
|---|---|---|---|---|---|
| r4k7 | 1,440 | 36,520 | 171,108 | 181,969 | ~20 s |
| red_r4k7 | 2,034 | 34,047 | 426 | 26 | < 1 s |
| red_r5k9 | 5,557 | 2,089,610 | 172,637 | 1,289,054 | ~140 s |

## Replay on GitHub Actions

The workflow `.github/workflows/verify-certificates.yml` (Actions tab →
"External certificate replay" → "Run workflow") checks the manifests, runs the
checker tests, replays all three proofs with the bundled checker and with the
upstream DRAT-trim, and uploads the logs as the artifact `external-replay-logs`.
The workflow is launched manually to avoid runs during partial uploads. A second required job regenerates the formulas with the pinned PySAT and reruns the controls.
After the first successful run, the DRAT-trim commit recorded in
`environment.txt` can be pinned by setting the repository variable
`DRAT_TRIM_COMMIT` (Settings → Secrets and variables → Actions → Variables).

Status of the external DRAT-trim replay: **all three certificates VERIFIED**
(GitHub Actions run #5, 2026-12-13; upstream commit
`2e3b2dc0ecf938addbd779d42877b6ed69d9a985`). Original logs are archived in
`logs/external-replay/`. The run reported failure because carriage returns
preceded the success markers; the replay script now normalizes these for
status detection without altering the raw logs. The upstream commit is pinned
by default. A fresh workflow run is required to confirm the corrected wrapper.

## Controls

With η in place of η + 1 the full formulas are satisfiable; `solve_q2.py` decodes
the model and checks badness by exhaustive search over packings. Both witnesses
have a common core: {4,8} for (4,7), and {0,3,10} for (5,9) with different optimal
covers in different parts.

## Version note

An earlier draft of `encode_reduced.py` bounded the last s graphs instead of the
last r − s; for (5,9) this was not justified by (R1). The present files use the
corrected constraint; the (5,9) formula and proof were regenerated and re-verified.

## License and citation

MIT License (see `LICENSE`). Please cite the article and this supplement; the
version DOI is shown on the Zenodo record created from the GitHub release
(see `CITATION.cff`).
