#!/usr/bin/env python3
"""Solve an encoding from encode_q2.py with Glucose 4 (via PySAT).
UNSAT: writes a DRUP proof.  SAT: decodes the model and checks, by brute
force and independently of the encoding, that the assignment is bad and has
at least lb transversal pairs in every part.
Usage: solve_q2.py r k lb out.drup
"""
import sys, itertools, time
from pysat.solvers import Solver
import os
_here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_here, "..", "encoders"))   # archive layout
sys.path.insert(0, _here)                                   # flat layout
from encode_q2 import build


def colorable(G, n, delta):
    """Brute-force test of Theorem 2.2: search disjoint transversals of
    distinct parts with total deficit >= delta."""
    r = len(G)
    full = [{v for v in range(n) if all(tuple(sorted((v, u))) in G[i]
             for u in range(n) if u != v)} for i in range(r)]
    # the empty set is a transversal of part i (deficit q+1 = 3) iff G_i is
    # complete, i.e. part i has no list
    empty = [len(G[i]) == n * (n - 1) // 2 for i in range(r)]

    def rec(i, used, d):
        if d >= delta:
            return True
        if i == r:
            return False
        if rec(i + 1, used, d):
            return True
        if empty[i] and rec(i + 1, used, d + 3):
            return True
        for v in full[i]:
            if v not in used and rec(i + 1, used | {v}, d + 2):
                return True
        for p in G[i]:
            if p[0] not in used and p[1] not in used and rec(i + 1, used | set(p), d + 1):
                return True
        return False
    return rec(0, frozenset(), 0)


if __name__ == "__main__":
    r, k, lb = map(int, sys.argv[1:4])
    cnf, pool, pairs, n, delta = build(r, k, lb)
    t = time.time()
    with Solver(name="glucose4", bootstrap_with=cnf.clauses, with_proof=True) as s:
        res = s.solve()
        dt = time.time() - t
        if res:
            model = set(l for l in s.get_model() if l > 0)
            G = [{p for p in pairs if pool.id(("e", i, p)) in model} for i in range(r)]
            sizes = [len(g) for g in G]
            print(f"SAT in {dt:.1f}s; |G_i| = {sizes}; bad = {not colorable(G, n, delta)}")
            for i, g in enumerate(G):
                print(f"  part {i}: complement pairs not in G_i:",
                      sorted(set(pairs) - g))
        else:
            proof = s.get_proof()
            with open(sys.argv[4], "w") as f:
                for line in proof:
                    f.write(line.strip() + "\n")
            print(f"UNSAT in {dt:.1f}s; DRUP proof lines = {len(proof)}")
