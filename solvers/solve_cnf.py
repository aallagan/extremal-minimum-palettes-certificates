#!/usr/bin/env python3
"""Solve a DIMACS CNF with Glucose 4 (PySAT); on UNSAT write the DRUP proof.
Usage: solve_cnf.py in.cnf out.drup"""
import sys, time
from pysat.formula import CNF
from pysat.solvers import Solver
cnf = CNF(from_file=sys.argv[1]); t = time.time()
with Solver(name="glucose4", bootstrap_with=cnf.clauses, with_proof=True) as s:
    res = s.solve(); dt = time.time() - t
    if res:
        print(f"SAT in {dt:.1f}s")
    else:
        pr = s.get_proof()
        with open(sys.argv[2], "w") as f:
            for line in pr: f.write(line.strip() + "\n")
        print(f"UNSAT in {dt:.1f}s; proof lines {len(pr)}")
