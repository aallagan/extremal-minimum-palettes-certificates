#!/usr/bin/env python3
"""CNF encoding of: a bad list assignment on the minimum palette with q = 2,
in which every part has at least `lb` transversal pairs.

Parts i = 0..r-1, colors 0..n-1.  Variable e[i][{u,v}] is true iff {u,v} is a
transversal pair of part i, i.e. {u,v} is in G_i (equivalently S minus {u,v}
is NOT a list of part i).  By Theorem 2.2 the assignment is colorable iff
there are pairwise disjoint transversals of distinct parts, each of size at
most two, with total deficit >= delta, where a singleton {v} (deficit 2) is a
transversal of part i iff v is adjacent to all other colors in G_i, a pair has
deficit 1, and the empty set (deficit 3) is a transversal iff G_i is complete.

Badness is encoded by one clause per minimal forbidden packing.  The lower
bound |G_i| >= lb is a sequential-counter encoding (Sinz 2005) from PySAT.
Usage: encode_q2.py r k lb out.cnf
"""
import sys, itertools
from pysat.card import CardEnc, EncType
from pysat.formula import CNF, IDPool


def build(r, k, lb):
    n = k + 2
    delta = 3 * r - k - 2
    assert n == (r * (k - 1)) // (r - 1) + 1, "palette is not minimum"
    assert 1 <= delta <= r - 1, "q != 2"
    pool = IDPool()
    pairs = list(itertools.combinations(range(n), 2))
    E = lambda i, p: pool.id(("e", i, p))
    F = lambda i, v: pool.id(("f", i, v))
    for i in range(r):
        for p in pairs:
            E(i, p)
    for i in range(r):
        for v in range(n):
            F(i, v)
    cnf = CNF()
    inc = {v: [p for p in pairs if v in p] for v in range(n)}
    # f[i][v] <-> all pairs through v are in G_i
    for i in range(r):
        for v in range(n):
            for p in inc[v]:
                cnf.append([-F(i, v), E(i, p)])
            cnf.append([F(i, v)] + [-E(i, p) for p in inc[v]])
        # A_i nonempty: G_i is not complete
        cnf.append([-E(i, p) for p in pairs])

    def matchings(verts, size):
        verts = sorted(verts)
        if size == 0:
            yield []
            return
        if len(verts) < 2 * size:
            return
        a = verts[0]
        # matchings that avoid a
        yield from matchings(verts[1:], size)
        # matchings that use a
        for b in verts[1:]:
            rest = [x for x in verts[1:] if x != b]
            for m in matchings(rest, size - 1):
                yield [(a, b)] + m

    # minimal forbidden packings: a singletons and b edges, 2a + b >= delta
    for a in range(0, delta // 2 + 2):
        b = max(0, delta - 2 * a)
        if 2 * (a - 1) + b >= delta and a > 0:
            continue  # not minimal
        if a + b > r or 2 * a + b < delta:
            continue
        for sing in itertools.combinations(range(n), a):
            rest = [x for x in range(n) if x not in sing]
            for m in matchings(rest, b):
                items = [("f", v) for v in sing] + [("e", p) for p in m]
                for parts in itertools.permutations(range(r), a + b):
                    cl = []
                    for (kind, x), i in zip(items, parts):
                        cl.append(-F(i, x) if kind == "f" else -E(i, x))
                    cnf.append(cl)
    # cardinality: |G_i| >= lb
    for i in range(r):
        lits = [E(i, p) for p in pairs]
        card = CardEnc.atleast(lits=lits, bound=lb, vpool=pool,
                               encoding=EncType.seqcounter)
        cnf.extend(card.clauses)
    return cnf, pool, pairs, n, delta


if __name__ == "__main__":
    r, k, lb = map(int, sys.argv[1:4])
    cnf, pool, pairs, n, delta = build(r, k, lb)
    cnf.to_file(sys.argv[4])
    print(f"r={r} k={k} n={n} delta={delta} lb={lb} vars={cnf.nv} clauses={len(cnf.clauses)}")
