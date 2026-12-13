# Technical notes on the computational verification

These notes complement Appendix A of "Extremal List Assignments on Minimum
Palettes" (Allagan, Voloshin, Pereyra, Bobga Jr., Gao). Theorem and lemma numbers
refer to the article.

## 1. Setting

For q = 2 the minimum palette has n = k + 2 colors, the deficiency is
δ = 3r − k − 2 and s = δ − 1. For part i, G_i is the *transversal graph*: its
edges are the pairs of colors meeting every list of part i, so |A_i| = C(n,2) − |G_i|.
The small transversals of part i are

* the empty set, of deficit 3, exactly when G_i is complete (part i has no list);
* a singleton {v}, of deficit 2, exactly when v has degree n − 1 in G_i;
* an edge of G_i, of deficit 1.

By Theorem 2.2 the assignment is bad if and only if no packing of pairwise
disjoint small transversals of distinct parts has total deficit at least δ.

## 2. Full formulation (`encoders/encode_q2.py r k lb`)

Variables: e(i,{u,v}) ⇔ {u,v} ∈ G_i; auxiliary f(i,v) ⇔ deg_{G_i}(v) = n − 1,
defined by f → e(i,{v,u}) for every u and (∧_u e(i,{v,u})) → f.

Clauses:

1. For each part i, G_i is not complete (so A_i ≠ ∅ and ∅ is not a transversal).
2. For each **minimal forbidden packing**: for each a ≥ 0, with b = max{0, δ − 2a},
   and, if a > 0, 2(a − 1) + b < δ; each set of a colors (singletons) and b pairwise
   disjoint pairs avoiding them; and each injective assignment of these a + b
   items to distinct parts, the clause
   ¬f(i_1,v_1) ∨ … ∨ ¬f(i_a,v_a) ∨ ¬e(j_1,P_1) ∨ … ∨ ¬e(j_b,P_b).
3. |G_i| ≥ lb for every part, by the sequential-counter encoding (Sinz 2005) of PySAT.

**Lemma.** Every packing of total deficit at least δ consisting of singletons and
edges contains a minimal forbidden packing. *Proof.* Let it have a′ singletons and
b′ edges, 2a′ + b′ ≥ δ. Put a = min{a′, ⌈δ/2⌉} and b = max{0, δ − 2a}. If a = a′,
then b ≤ b′ since 2a′ + b′ ≥ δ; if a = ⌈δ/2⌉ < a′, then b = 0. In both cases
2a + b ≥ δ, and if a > 0 then 2(a − 1) + b < δ: when b > 0 this is δ − 2 < δ, and
when b = 0 it follows from a ≤ ⌈δ/2⌉. □

Hence the clauses 1–2 express exactly the badness of the assignment, and the
formula with lb = η(n,s) + 1 is satisfiable if and only if a bad assignment with
fewer than C(n,2) − η(n,s) lists in every part exists. No symmetry breaking is used.

## 3. Reduced formulation (`encoders/encode_reduced.py r k`)

By Theorem 4.6(c) (which uses Lemma 4.5 and (R1)), N_r(k;n) = p(k,r;n) is
equivalent to: every r graphs on n vertices with maximum degree at most n − 2 and
more than η(n,s) edges have a rainbow matching of size s + 1. The reduced formula
asserts the negation:

* for every part and vertex, not all pairs at the vertex are present (Δ ≤ n − 2);
* |G_i| ≥ η(n,s) + 1;
* for every matching of size s + 1 and every injective assignment of its edges to
  parts, not all those edges are present.

Symmetry breaking, each step valid as stated:

* **(R1).** If s + 1 of the graphs had more than em_2(n,s) edges they would contain a
  rainbow matching of size s + 1 (Akiyama–Frankl; valid as n ≥ 2(s + 1)). So at most s
  graphs exceed em_2(n,s), at least r − s do not, and by permuting parts the last
  r − s graphs (indices s, …, r − 1) may be assumed to have at most em_2(n,s) edges.
* **Lemma 4.2.** A graph with maximum degree at most n − 2 and more than η(n,s)
  edges has a matching of size s + 1; relabeling colors, graph 0 contains
  {0,1},{2,3},…,{2s,2s+1}. Relabeling colors commutes with the other constraints.

## 4. Solving

Formulas were solved with Glucose 4.1 as bundled in PySAT 1.9.dev27, which emitted
DRUP refutations (text format). Solve times on one core: about 6 s (r4k7), < 1 s
(red_r4k7) and 38 s (red_r5k9). The full formulation for (5,9) (2,504,035 clauses)
was not solved within 50 minutes and is not used.

## 5. The bundled checker (`checker/drup_check.c`)

* Requires the DIMACS header `p cnf V C`; the formula must have exactly C clauses,
  and every literal in formula and proof must satisfy 1 ≤ |lit| ≤ V.
* Removes duplicate literals; tautological formula clauses are dropped, tautological
  lemmas are accepted (they are valid) and not stored.
* A lemma is accepted iff assigning all its literals false and running unit
  propagation yields a conflict (reverse unit propagation). Accepted lemmas are
  added to the clause set.
* The proof is accepted when an empty lemma is accepted, or when unit propagation
  without assumptions becomes conflicting after adding an accepted lemma; then the
  empty clause is itself a RUP consequence.
* Deletion lines are ignored. This is sound: each lemma is checked against a
  superset of the clauses a DRUP checker would use, all implied by the formula.
* All allocations are checked; the code compiles without warnings under
  `-Wall -Wextra`.

The checker is independent of the solver but is not formally verified; the
repository therefore also replays the proofs with the upstream DRAT-trim
(`scripts/verify_external.sh`, GitHub Actions workflow).

Tests (`tests/run_tests.sh`): two valid refutations are accepted; a truncated
proof, a fabricated lemma and a valid proof paired with a satisfiable formula are
rejected (exit 1); a formula without header and a proof with an out-of-range
literal are rejected as malformed (exit 2).

## 6. Controls

`solve_q2.py r k η` (full formulation, lb = η) is satisfiable for (4,7) and (5,9).
The model is decoded and checked to be bad by an exhaustive search over packings
(empty transversals included), independently of the encoding. Recovered common
cores: {4,8} for (4,7); {0,3,10} for (5,9), with five different optimal covers in
the five parts. These witnesses show that common-core extremal assignments exist;
they do not show that every extremal assignment has this form.
