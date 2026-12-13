#!/usr/bin/env python3
"""Reduced encoding of the negation of the rainbow statement in
Theorem 4.6(c) (q = 2): graphs G_0..G_{r-1} on n vertices, each with maximum
degree at most n-2 and at least lb = eta(n,s)+1 edges, with no rainbow
matching of size s+1.  Symmetry breaking (each step justified in the paper):
  * parts s..r-1 (that is, r-s parts) have at most em_2(n,s) edges
    [(R1): at most s graphs can exceed em_2(n,s), so at least r-s graphs do
    not; by the symmetry of the parts they may be taken to be the last r-s];
  * G_0 contains the matching {0,1},{2,3},...,{2s,2s+1}  [Lemma 4.2:
    a graph with max degree <= n-2 and more than eta(n,s) edges has a matching
    of size s+1; the vertex relabelling does not affect the other constraints].
Usage: encode_reduced.py r k out.cnf
"""
import sys, itertools
from math import comb
from pysat.card import CardEnc, EncType
from pysat.formula import CNF, IDPool


def eta(n, s):
    return max(comb(2 * s + 1, 2), comb(s, 2) + s * (n - s) - (s + 1) // 2)


def em2(n, s):
    return max(comb(2 * s + 1, 2), comb(s, 2) + s * (n - s))


def build(r, k):
    n = k + 2
    delta = 3 * r - k - 2
    s = delta - 1
    lb, ub = eta(n, s) + 1, em2(n, s)
    pool = IDPool()
    pairs = list(itertools.combinations(range(n), 2))
    E = lambda i, p: pool.id((i, p))
    for i in range(r):
        for p in pairs:
            E(i, p)
    cnf = CNF()
    for i in range(r):
        for v in range(n):  # degree of v at most n-2
            cnf.append([-E(i, p) for p in pairs if v in p])

    def matchings(verts, size):
        if size == 0:
            yield []
            return
        if len(verts) < 2 * size:
            return
        a = verts[0]
        yield from matchings(verts[1:], size)
        for b in verts[1:]:
            rest = [x for x in verts[1:] if x != b]
            for m in matchings(rest, size - 1):
                yield [(a, b)] + m

    for m in matchings(list(range(n)), s + 1):
        for parts in itertools.permutations(range(r), s + 1):
            cnf.append([-E(i, p) for p, i in zip(m, parts)])
    for i in range(r):
        lits = [E(i, p) for p in pairs]
        cnf.extend(CardEnc.atleast(lits, bound=lb, vpool=pool,
                                   encoding=EncType.seqcounter).clauses)
        if i >= s:  # the last r-s parts
            cnf.extend(CardEnc.atmost(lits, bound=ub, vpool=pool,
                                      encoding=EncType.seqcounter).clauses)
    for j in range(s + 1):
        cnf.append([E(0, (2 * j, 2 * j + 1))])
    return cnf, n, s, lb, ub


if __name__ == "__main__":
    r, k = map(int, sys.argv[1:3])
    cnf, n, s, lb, ub = build(r, k)
    cnf.to_file(sys.argv[3])
    print(f"r={r} k={k} n={n} s={s} eta+1={lb} em2={ub} vars={cnf.nv} clauses={len(cnf.clauses)}")
