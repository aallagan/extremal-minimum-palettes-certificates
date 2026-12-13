/* drup_check.c -- separately implemented forward checker for DRUP refutations.
 *
 * Usage:   drup_check formula.cnf proof.drup
 * Output:  "s VERIFIED" (exit 0) or "s NOT VERIFIED" (exit 1); exit 2 on
 *          malformed input or resource failure.
 *
 * Method.  Every non-deletion line of the proof is a lemma.  A lemma C is
 * accepted iff it is a RUP consequence of the clauses accepted so far: setting
 * all literals of C false and running unit propagation yields a conflict.
 * Accepted lemmas are added to the clause set.  The proof is accepted iff an
 * empty lemma is accepted, or adding an accepted lemma makes unit propagation
 * at the top level (no assumptions) yield a conflict -- the latter means the
 * empty clause is itself RUP, so both conditions certify unsatisfiability.
 *
 * Soundness notes.
 *  - Deletion lines ("d ...") are ignored.  This is sound: each lemma is then
 *    checked against a superset of the clauses a DRUP checker would use, and
 *    all of these clauses are implied by the formula.
 *  - The DIMACS header "p cnf V C" is required; the formula must contain
 *    exactly C clauses, and every literal of the formula and of the proof must
 *    satisfy 1 <= |lit| <= V.
 *  - Duplicate literals are removed; a clause containing x and -x is a
 *    tautology: in the formula it is dropped, in the proof it is accepted
 *    (it is valid) and not stored.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>

static void die(const char *msg) { fprintf(stderr, "error: %s\n", msg); exit(2); }
static void *xrealloc(void *p, size_t n) { void *q = realloc(p, n ? n : 1); if (!q) die("out of memory"); return q; }

typedef struct { int *lits; int n; } Clause;
static Clause *cl; static size_t ncl, capcl;
static int V;                         /* number of variables from the header */
static signed char *val;              /* 0 unset, 1 true, -1 false */
static int *trail; static int tlen, qhead;
static int **watch; static int *wn, *wc;

static int code(int lit) { return lit > 0 ? 2 * lit : 2 * (-lit) + 1; }
static int value(int lit) { int v = val[abs(lit)]; return lit > 0 ? v : -v; }
static void assign(int lit) { val[abs(lit)] = lit > 0 ? 1 : -1; trail[tlen++] = lit; }

static void addw(int lit, int ci) {
    int c = code(lit);
    if (wn[c] == wc[c]) {
        if (wc[c] > INT_MAX / 2) die("watch list too long");
        wc[c] = wc[c] ? 2 * wc[c] : 4;
        watch[c] = xrealloc(watch[c], sizeof(int) * (size_t)wc[c]);
    }
    watch[c][wn[c]++] = ci;
}

static int propagate(void) {           /* 1 on conflict */
    while (qhead < tlen) {
        int fl = -trail[qhead++];
        int c = code(fl);
        int *ws = watch[c]; int i = 0, j = 0, n = wn[c];
        while (i < n) {
            int ci = ws[i++];
            int *L = cl[ci].lits, len = cl[ci].n;
            if (L[0] == fl) { L[0] = L[1]; L[1] = fl; }
            if (value(L[0]) == 1) { ws[j++] = ci; continue; }
            int found = 0;
            for (int k = 2; k < len; k++) if (value(L[k]) != -1) {
                L[1] = L[k]; L[k] = fl; addw(L[1], ci); found = 1; break; }
            if (found) continue;
            ws[j++] = ci;
            if (value(L[0]) == -1) { while (i < n) ws[j++] = ws[i++]; wn[c] = j; return 1; }
            assign(L[0]);
        }
        wn[c] = j;
    }
    return 0;
}
static void undo(int to) { while (tlen > to) val[abs(trail[--tlen])] = 0; qhead = to; }

/* sort, remove duplicates; return -1 for a tautology, else the new length */
static int cmpint(const void *a, const void *b) { int x = *(const int *)a, y = *(const int *)b; return (x > y) - (x < y); }
static int normalize(int *lits, int n) {
    qsort(lits, (size_t)n, sizeof(int), cmpint);
    int m = 0;
    for (int i = 0; i < n; i++) if (m == 0 || lits[i] != lits[m - 1]) lits[m++] = lits[i];
    for (int i = 0; i < m; i++) {      /* tautology check: x and -x both present */
        int key = -lits[i];
        if (bsearch(&key, lits, (size_t)m, sizeof(int), cmpint)) return -1;
    }
    return m;
}

static int add_clause(const int *lits, int n) {   /* 1 if top level becomes conflicting */
    int *L = xrealloc(NULL, sizeof(int) * (size_t)(n > 0 ? n : 1)); int m = 0, nonfalse = 0;
    for (int i = 0; i < n; i++) if (value(lits[i]) != -1) L[m++] = lits[i];
    nonfalse = m;
    for (int i = 0; i < n; i++) if (value(lits[i]) == -1) L[m++] = lits[i];
    if (nonfalse == 0) { free(L); return 1; }
    if (nonfalse == 1 && value(L[0]) == 0) { assign(L[0]); if (propagate()) { free(L); return 1; } }
    if (n == 1) { free(L); return 0; }
    if (ncl == capcl) { capcl = capcl ? 2 * capcl : 1024; cl = xrealloc(cl, sizeof(Clause) * capcl); }
    if (ncl >= (size_t)INT_MAX) die("too many clauses");
    cl[ncl].lits = L; cl[ncl].n = n;
    addw(L[0], (int)ncl); addw(L[1], (int)ncl); ncl++;
    return 0;
}

static int rup(const int *lits, int n) {          /* 1 if RUP */
    int save = tlen, conflict = 0;
    for (int i = 0; i < n && !conflict; i++) {
        int v = value(lits[i]);
        if (v == 1) conflict = 1; else if (v == 0) assign(-lits[i]);
    }
    if (!conflict) conflict = propagate();
    undo(save);
    return conflict;
}

/* read one clause; returns 1 on success, 0 at EOF */
static int readclause(FILE *f, int **buf, int *cap, int *n, int *isdel, int *header, long *hv, long *hc) {
    int c; long x; *n = 0; *isdel = 0;
    for (;;) {
        c = fgetc(f);
        while (c == ' ' || c == '\n' || c == '\r' || c == '\t') c = fgetc(f);
        if (c == EOF) return 0;
        if (c == 'c') { while (c != '\n' && c != EOF) c = fgetc(f); continue; }
        if (c == 'p') {
            if (!header) die("unexpected 'p' line");
            if (fscanf(f, " cnf %ld %ld", hv, hc) != 2) die("bad header");
            *header = 1; continue;
        }
        if (c == 'd') *isdel = 1; else ungetc(c, f);
        break;
    }
    for (;;) {
        if (fscanf(f, "%ld", &x) != 1) die("parse error or unterminated clause");
        if (x == 0) return 1;
        if (x > V || x < -V) die("literal out of range");
        if (*n == *cap) { if (*cap > INT_MAX / 2) die("clause too long"); *cap = *cap ? 2 * *cap : 64; *buf = xrealloc(*buf, sizeof(int) * (size_t)*cap); }
        (*buf)[(*n)++] = (int)x;
    }
}

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: %s formula.cnf proof.drup\n", argv[0]); return 2; }
    FILE *f = fopen(argv[1], "r"), *p = fopen(argv[2], "r");
    if (!f || !p) die("cannot open input");
    /* header */
    long hv = -1, hc = -1; int seen = 0;
    { int c; while ((c = fgetc(f)) != EOF) {
        if (c == 'c') { while (c != '\n' && c != EOF) c = fgetc(f); continue; }
        if (c == ' ' || c == '\n' || c == '\r' || c == '\t') continue;
        if (c != 'p' || fscanf(f, " cnf %ld %ld", &hv, &hc) != 2) die("missing or bad DIMACS header");
        seen = 1; break; } }
    if (!seen || hv < 1 || hv > (INT_MAX - 2) / 2 || hc < 0) die("bad header values");
    V = (int)hv;
    val = xrealloc(NULL, (size_t)V + 1); memset(val, 0, (size_t)V + 1);
    trail = xrealloc(NULL, sizeof(int) * ((size_t)V + 1));
    watch = xrealloc(NULL, sizeof(int *) * (2 * (size_t)V + 2));
    wn = xrealloc(NULL, sizeof(int) * (2 * (size_t)V + 2)); wc = xrealloc(NULL, sizeof(int) * (2 * (size_t)V + 2));
    for (size_t i = 0; i < 2 * (size_t)V + 2; i++) { watch[i] = NULL; wn[i] = wc[i] = 0; }

    int *buf = NULL, cap = 0, n, del, nohdr = 0; long dummy1, dummy2;
    long nf = 0, nl = 0, nd = 0; int done = 0;
    while (readclause(f, &buf, &cap, &n, &del, &nohdr, &dummy1, &dummy2)) {
        if (del) die("deletion line in formula");
        nf++;
        int m = normalize(buf, n);
        if (m < 0) continue;                         /* tautology */
        if (!done && add_clause(buf, m)) done = 1;
    }
    if (nf != hc) die("clause count differs from header");
    if (!done && propagate()) done = 1;
    if (done) { printf("c formula refuted by top-level unit propagation\ns VERIFIED\n"); return 0; }
    while (readclause(p, &buf, &cap, &n, &del, &nohdr, &dummy1, &dummy2)) {
        if (del) { nd++; continue; }
        nl++;
        int m = normalize(buf, n);
        if (m < 0) continue;                         /* tautological lemma: valid, not stored */
        if (!rup(buf, m)) { printf("c lemma %ld is not RUP\ns NOT VERIFIED\n", nl); return 1; }
        if (m == 0 || add_clause(buf, m)) { done = 1; break; }
    }
    printf("c formula: %ld clauses, %d variables; lemmas checked %ld; deletions ignored %ld\n", nf, V, nl, nd);
    if (done) { printf("c empty clause (or top-level conflict) reached\ns VERIFIED\n"); return 0; }
    printf("c no top-level conflict reached\ns NOT VERIFIED\n"); return 1;
}
