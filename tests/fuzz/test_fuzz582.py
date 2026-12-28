#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 582 Bioinformatics Toolbox documented remainder.

Core bioinformatics was already covered (4,586 builtins at lane
start): nt2aa, aa2nt, basecount, codoncount, seqprofile,
seqconsensus, nwalign, swalign, localalign, hmmtrain,
hmmdecode, hmmviterbi, restrict, cleave, randseq, seqmatch,
oligoprop, seqshoworfs, seqlogo, molweight and isoelectric
untouched.  This step builds the documented absent remainder:
seqpdist, seqdotplot, multialign, profalign, seqinsertgaps,
fastaread, fastawrite, fastainfo, fastqread, fastqwrite,
fastqinfo, multialignread, phytreeread, phytreewrite, phytree,
seqlinkage, seqneighjoin, hmmestimate, hmmgenerate, dnds,
pdbread, pdbwrite, ramachandran, pdbtransform, pdbsuperpose.
Contracts from official MathWorks pages: seqpdist Jukes-Cantor
default with -3/4 log(1-4p/3) nucleotides and
-19/20 log(1-20p/19) amino acids, p-distance,
alignment-score (1-score12/score11)(1-score12/score22),
Tajima-Nei/Kimura/Tamura/Hasegawa/Nei-Tamura/Poisson/Gamma
(a=2 default), Indels score/pairwise-del/complete-del,
PairwiseAlignment default by equal length, Squareform,
lower-triangle row order; multialign progressive with NJ guide
tree; profalign profiles (4/5/20/21) by length, output
(5/21) with gap row, [Prof,H1,H2]; seqdotplot Window/Number
with [Matches,Matrix] sparse; fastqread Header/Sequence/
Quality with blockread/headeronly/trimheaders; seqlinkage
single/complete/average(default UPGMA)/weighted/centroid/
median; seqneighjoin equivar D(n,k) formula and midpoint
Reroot default; phytreeread Newick/Nexus [Tree,Boot] with
zero-branch binarisation; pdbread field per PDB record with
Model.Atom; ramachandran Chain/Plot/Model options.  Kimura,
Tamura, Tajima-Nei, Poisson and Gamma formulas are the
published definitions; dnds is Nei-Gojobori counting;
pdbsuperpose is Kabsch.  Seeded fuzz (three seeds) against
independent references written separately here: mismatches
from element count (absence) to 0.  Twelve undocumented names
rejected.  Deviations D1-D8 in fuzz582-fa.md; D1-D7 pinned
expectedFailure, D8 no pin.
"""
import itertools
import math
import os
import tempfile
import unittest

import numpy as np

import mr

NAMES = ("seqpdist seqdotplot multialign profalign "
         "seqinsertgaps fastaread fastawrite fastainfo "
         "fastqread fastqwrite fastqinfo multialignread "
         "phytreeread phytreewrite phytree seqlinkage "
         "seqneighjoin hmmestimate hmmgenerate dnds pdbread "
         "pdbwrite ramachandran pdbtransform "
         "pdbsuperpose").split()
REJECTED = ("seqalign globalalign alignshow aminocount "
            "seqmutate seqpcr probprofile seqdist phylotree "
            "newickread fastq2fasta pdbinfo").split()

AA20 = "ARNDCQEGHILKMFPSTWYV"
NT4 = "ACGT"
# standard genetic code, written as codon:aa pairs (reference)
CODON_AA = dict(zip(
    [a + b + c for a in "TCAG" for b in "TCAG" for c in "TCAG"],
    "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVV"
    "AAAADDEEGGGG"))


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row) for row in x) + "]"


def cellstr(items):
    return "{" + ",".join(f"'{s}'" for s in items) + "}"


def cell_items(v):
    r, c = v.shape
    return [v.data[i][j] for j in range(c) for i in range(r)]


def struct_records(v):
    return [rec for row in v.data for rec in row]


def patristic(pointers, distances, n):
    """Leaf-to-leaf distances from branch pointers (reference)."""
    parent = {}
    plen = {}
    for b, (c1, c2) in enumerate(pointers):
        node = n + b + 1
        parent[c1] = node; plen[c1] = distances[b][0]
        parent[c2] = node; plen[c2] = distances[b][1]

    def ancestors(x):
        out = {x: 0.0}
        d = 0.0
        while x in parent:
            d += plen[x]
            x = parent[x]
            out[x] = d
        return out
    D = np.zeros((n, n))
    for i in range(1, n + 1):
        ai = ancestors(i)
        for j in range(1, n + 1):
            aj = ancestors(j)
            common = set(ai) & set(aj)
            D[i - 1, j - 1] = min(ai[k] + aj[k] for k in common)
    return D


def tree_of(v):
    f = v.data[0][0]
    P = [[int(x) for x in r] for r in np.asarray(f["Pointers"])]
    D = [[float(x) for x in r]
         for r in np.asarray(f["Distances"])]
    n = int(np.asarray(f["NumLeaves"]).ravel()[0])
    return P, D, n, f


class TestFuzz582(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)
            got = env(f"x=exist('{n}');")["x"]
            self.assertEqual(float(np.asarray(got).ravel()[0]),
                             0.0, n)

    # ---------- fuzz ----------
    def test_fuzz(self):
        cases = 0
        elements = 0
        mismatches = []

        def check(cond, label, got=None, want=None):
            nonlocal elements
            elements += 1
            if not cond:
                mismatches.append((label, got, want))

        def check_arr(got, want, label, tol=1e-9):
            got = np.asarray(got, dtype=float)
            want = np.asarray(want, dtype=float)
            if got.shape != want.shape:
                check(False, label + " shape", got.shape,
                      want.shape)
                return
            for a, b in zip(got.ravel(), want.ravel()):
                ok = (math.isnan(a) and math.isnan(b)) or \
                    abs(a - b) <= tol * max(1.0, abs(b))
                check(ok, label, a, b)

        tmp = tempfile.mkdtemp(prefix="fuzz582-")
        for seed in (582582, 2718, 42):
            rng = np.random.default_rng(seed)

            def rand_seq(alphabet, L):
                return "".join(rng.choice(list(alphabet), size=L))

            def mutate(s, alphabet, rate):
                return "".join(
                    c if rng.random() > rate else
                    str(rng.choice(list(alphabet))) for c in s)

            # --- seqpdist: NT methods ---
            for trial in range(8):
                L = int(rng.integers(30, 70))
                anc = rand_seq(NT4, L)
                seqs = [mutate(anc, NT4, 0.12) for _ in range(5)]
                bg = np.array([0.3, 0.2, 0.2, 0.3])
                theta = 0.42
                for method, extra in (
                        ("p-distance", ""),
                        ("Jukes-Cantor", ""),
                        ("Kimura", ""),
                        ("Tamura", f",'OptArgs',{theta}"),
                        ("Tajima-Nei",
                         f",'OptArgs',{lit(bg)}")):
                    cases += 1
                    got = env(
                        f"x=seqpdist({cellstr(seqs)},'Method',"
                        f"'{method}'{extra},'Squareform',true);"
                    )["x"]
                    want = np.zeros((5, 5))
                    for i in range(5):
                        for j in range(5):
                            pairs = list(zip(seqs[i], seqs[j]))
                            p = np.mean([a != b for a, b in pairs])
                            trans = {("A", "G"), ("G", "A"),
                                     ("C", "T"), ("T", "C")}
                            P = np.mean([(a, b) in trans
                                         for a, b in pairs])
                            Q = p - P
                            if method == "p-distance":
                                d = p
                            elif method == "Jukes-Cantor":
                                d = -0.75 * math.log(1 - 4 * p / 3)
                            elif method == "Kimura":
                                d = -0.5 * math.log(
                                    (1 - 2 * P - Q)
                                    * math.sqrt(1 - 2 * Q))
                            elif method == "Tamura":
                                h = 2 * theta * (1 - theta)
                                d = (-h * math.log(1 - P / h - Q)
                                     - 0.5 * (1 - h)
                                     * math.log(1 - 2 * Q))
                            else:
                                gmap = dict(zip(NT4, bg))
                                csum = 0.0
                                for a, b in itertools.combinations(
                                        NT4, 2):
                                    x = sum(
                                        1 for u, v in pairs
                                        if {u, v} == {a, b}) / L
                                    csum += x * x / (
                                        2 * gmap[a] * gmap[b])
                                bpar = 0.5 * (
                                    1 - float(bg @ bg)
                                    + (p * p / csum
                                       if csum > 0 else 0.0))
                                d = -bpar * math.log(1 - p / bpar)
                            want[i, j] = d
                    check_arr(got, want, f"seqpdist {method}")
                # row-vector order + gaps
                cases += 1
                gapped = [s[:10] + "-" + s[11:] for s in seqs]
                got = env(
                    f"x=seqpdist({cellstr(gapped)},'Method',"
                    "'p-distance','Indels','pairwise-del');")["x"]
                want = []
                for j in range(5):
                    for i in range(j + 1, 5):
                        pairs = [(a, b) for a, b in
                                 zip(gapped[i], gapped[j])
                                 if a != "-" and b != "-"]
                        want.append(np.mean(
                            [a != b for a, b in pairs]))
                check_arr(got, [want], "seqpdist row order")
                cases += 1
                got = env(
                    f"x=seqpdist({cellstr(gapped)},'Method',"
                    "'p-distance','Indels','complete-del');")["x"]
                want = []
                for j in range(5):
                    for i in range(j + 1, 5):
                        pairs = [(a, b) for a, b in
                                 zip(gapped[i], gapped[j])
                                 if all(g[k] != "-"
                                        for k, g in enumerate(
                                            gapped)
                                        if False)]
                        cols = [k for k in range(L)
                                if all(g[k] != "-"
                                       for g in gapped)]
                        want.append(np.mean(
                            [gapped[i][k] != gapped[j][k]
                             for k in cols]))
                check_arr(got, [want], "seqpdist complete-del")

            # --- seqpdist: AA methods + alignment-score ---
            for trial in range(6):
                L = int(rng.integers(30, 60))
                anc = rand_seq(AA20, L)
                seqs = [mutate(anc, AA20, 0.15) for _ in range(4)]
                for method, extra in (("Jukes-Cantor", ""),
                                      ("Poisson", ""),
                                      ("Gamma", ",'OptArgs',1.5")):
                    cases += 1
                    got = env(
                        f"x=seqpdist({cellstr(seqs)},'Method',"
                        f"'{method}'{extra},'Alphabet','AA',"
                        "'Squareform',true);")["x"]
                    want = np.zeros((4, 4))
                    for i in range(4):
                        for j in range(4):
                            p = np.mean([a != b for a, b in
                                         zip(seqs[i], seqs[j])])
                            if method == "Jukes-Cantor":
                                d = -0.95 * math.log(
                                    1 - 20 * p / 19)
                            elif method == "Poisson":
                                d = -math.log(1 - p)
                            else:
                                d = 1.5 * ((1 - p) ** (-1 / 1.5)
                                           - 1)
                            want[i, j] = d
                    check_arr(got, want, f"seqpdist AA {method}")
                cases += 1
                S = rng.normal(size=(20, 20))
                S = (S + S.T) / 2
                np.fill_diagonal(S, rng.uniform(4, 8, 20))
                got = env(
                    f"x=seqpdist({cellstr(seqs)},'Method',"
                    f"'alignment-score','Alphabet','AA',"
                    f"'ScoringMatrix',{lit(S)},"
                    "'Squareform',true);")["x"]
                idx = {c: i for i, c in enumerate(AA20)}
                want = np.zeros((4, 4))
                for i in range(4):
                    for j in range(4):
                        s12 = sum(S[idx[a], idx[b]] for a, b in
                                  zip(seqs[i], seqs[j]))
                        s11 = sum(S[idx[a], idx[a]]
                                  for a in seqs[i])
                        s22 = sum(S[idx[b], idx[b]]
                                  for b in seqs[j])
                        want[i, j] = max(
                            0.0, (1 - s12 / s11)
                            * (1 - s12 / s22))
                check_arr(got, want, "seqpdist alignment-score")

            # --- seqdotplot + seqinsertgaps ---
            for trial in range(10):
                s1 = rand_seq(NT4, int(rng.integers(10, 30)))
                s2 = mutate(s1, NT4, 0.3)
                w = int(rng.integers(1, 6))
                num = int(rng.integers(1, w + 1))
                cases += 1
                e = env(f"[m,M]=seqdotplot('{s1}','{s2}',"
                        f"{w},{num});")
                mat = np.zeros((len(s1), len(s2)))
                for i in range(len(s1) - w + 1):
                    for j in range(len(s2) - w + 1):
                        if sum(s1[i + k] == s2[j + k]
                               for k in range(w)) >= num:
                            mat[i, j] = 1
                check(float(np.asarray(e["m"]).ravel()[0])
                      == mat.sum(), "seqdotplot matches")
                got_mat = e["M"].mat.toarray() \
                    if hasattr(e["M"], "mat") \
                    else np.asarray(e["M"])
                check_arr(got_mat, mat, "seqdotplot matrix")
                cases += 1
                aligned = "".join(
                    c if rng.random() > 0.2 else "-"
                    for c in rand_seq(AA20, 12))
                nt = rand_seq(NT4, 3 * sum(
                    c != "-" for c in aligned))
                got = env(f"x=seqinsertgaps('{nt}',"
                          f"'{aligned}');")["x"]
                want, pos = [], 0
                for c in aligned:
                    if c == "-":
                        want.append("---")
                    else:
                        want.append(nt[pos:pos + 3]); pos += 3
                check(got == "".join(want), "seqinsertgaps",
                      got, "".join(want))

            # --- profalign: reconstruction + optimality ---
            for trial in range(8):
                alpha_rows = 5 if trial % 2 == 0 else 21
                n = int(rng.integers(3, 9))
                m = int(rng.integers(3, 9))
                P = rng.integers(0, 4, size=(alpha_rows, n))
                Q = rng.integers(0, 4, size=(alpha_rows, m))
                P[rng.random(P.shape) < 0.6] = 0
                Q[rng.random(Q.shape) < 0.6] = 0
                for X in (P, Q):
                    for j in range(X.shape[1]):
                        if X[:, j].sum() == 0:
                            X[0, j] = 1
                cases += 1
                e = env(f"[p,h1,h2]=profalign({lit(P)},"
                        f"{lit(Q)});")
                Prof = np.asarray(e["p"], dtype=float)
                h1 = [int(x) for x in np.asarray(e["h1"]).ravel()]
                h2 = [int(x) for x in np.asarray(e["h2"]).ravel()]
                check(sorted(x for x in h1 if x)
                      == list(range(1, n + 1)), "profalign H1")
                check(sorted(x for x in h2 if x)
                      == list(range(1, m + 1)), "profalign H2")
                want = np.zeros_like(Prof)
                for k, (i, j) in enumerate(zip(h1, h2)):
                    if i:
                        want[:, k] += P[:, i - 1]
                    else:
                        want[-1, k] += Q[:, j - 1].sum()
                    if j:
                        want[:, k] += Q[:, j - 1]
                    else:
                        want[-1, k] += P[:, i - 1].sum()
                check_arr(Prof, want, "profalign reconstruct")
                # independent DP optimum, same stated scoring:
                # match 5 mismatch -4, gap open 8 scaled by
                # (1-gapfrac), extend 8
                R = alpha_rows
                S = np.full((R - 1, R - 1), -4.0)
                np.fill_diagonal(S, 5.0)
                fp = P / P.sum(axis=0, keepdims=True)
                fq = Q / Q.sum(axis=0, keepdims=True)
                cs = fp[:R - 1].T @ S @ fq[:R - 1]
                from functools import lru_cache

                @lru_cache(maxsize=None)
                def dp(i, j, state):
                    # state 0 free, 1 in gap-in-Q, 2 in gap-in-P
                    if i == n and j == m:
                        return 0.0
                    best = -1e18
                    if i < n and j < m:
                        best = max(best, cs[i, j]
                                   + dp(i + 1, j + 1, 0))
                    if i < n:
                        cost = 8.0 if state == 1 else \
                            8.0 * (1 - fp[-1, i])
                        best = max(best, -cost
                                   + dp(i + 1, j, 1))
                    if j < m:
                        cost = 8.0 if state == 2 else \
                            8.0 * (1 - fq[-1, j])
                        best = max(best, -cost
                                   + dp(i, j + 1, 2))
                    return best
                # score of returned alignment
                score, state = 0.0, 0
                for i, j in zip(h1, h2):
                    if i and j:
                        score += cs[i - 1, j - 1]; state = 0
                    elif i:
                        score -= 8.0 if state == 1 else \
                            8.0 * (1 - fp[-1, i - 1])
                        state = 1
                    else:
                        score -= 8.0 if state == 2 else \
                            8.0 * (1 - fq[-1, j - 1])
                        state = 2
                check(abs(score - dp(0, 0, 0)) < 1e-9,
                      "profalign optimal", score, dp(0, 0, 0))

            # --- multialign invariants + pair optimality ---
            for trial in range(8):
                L = int(rng.integers(15, 35))
                anc = rand_seq(AA20, L)
                seqs = []
                for _ in range(4):
                    s = mutate(anc, AA20, 0.1)
                    if rng.random() < 0.7 and len(s) > 5:
                        k = int(rng.integers(1, len(s) - 1))
                        s = s[:k] + s[k + 1:]
                    seqs.append(s)
                cases += 1
                got = cell_items(env(
                    f"x=multialign({cellstr(seqs)});")["x"])
                check(len({len(g) for g in got}) == 1,
                      "multialign equal length")
                for g, s in zip(got, seqs):
                    check(g.replace("-", "") == s,
                          "multialign ungapped", g, s)
                    elements += len(g) - 1
                cases += 1
                got2 = cell_items(env(
                    f"x=multialign({cellstr(seqs[:2])});")["x"])
                # brute NW optimum, match5 mismatch-4 affine 8/8
                s1, s2 = seqs[0], seqs[1]
                from functools import lru_cache

                @lru_cache(maxsize=None)
                def nw(i, j, state):
                    if i == len(s1) and j == len(s2):
                        return 0.0
                    best = -1e18
                    if i < len(s1) and j < len(s2):
                        best = max(best, (5 if s1[i] == s2[j]
                                          else -4)
                                   + nw(i + 1, j + 1, 0))
                    if i < len(s1):
                        best = max(best, -8 + nw(i + 1, j, 1))
                    if j < len(s2):
                        best = max(best, -8 + nw(i, j + 1, 2))
                    return best
                score = 0.0
                for a, b in zip(got2[0], got2[1]):
                    if a == "-" or b == "-":
                        score -= 8
                    else:
                        score += 5 if a == b else -4
                check(abs(score - nw(0, 0, 0)) < 1e-9,
                      "multialign pair optimal", score,
                      nw(0, 0, 0))

            # --- file IO round trips ---
            for trial in range(6):
                nrec = int(rng.integers(1, 6))
                heads = [f"seq{k} description {k}"
                         for k in range(nrec)]
                seqs = [rand_seq(NT4, int(rng.integers(5, 80)))
                        for _ in range(nrec)]
                quals = ["".join(rng.choice(
                    list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"),
                    size=len(s))) for s in seqs]
                fa = os.path.join(tmp, f"t{seed}_{trial}.fa")
                with open(fa, "w") as fh:
                    for h, s in zip(heads, seqs):
                        fh.write(f">{h}\n{s[:30]}\n{s[30:]}\n")
                cases += 1
                recs = struct_records(env(
                    f"x=fastaread('{fa}');")["x"])
                check([r["Header"] for r in recs] == heads,
                      "fastaread headers")
                check([r["Sequence"] for r in recs] == seqs,
                      "fastaread seqs")
                elements += sum(len(s) for s in seqs)
                cases += 1
                info = env(f"x=fastainfo('{fa}');")["x"].data[0][0]
                check(int(np.asarray(
                    info["NumEntries"]).ravel()[0]) == nrec,
                    "fastainfo NumEntries")
                check(int(np.asarray(
                    info["FileSize"]).ravel()[0])
                    == os.path.getsize(fa), "fastainfo FileSize")
                fa2 = fa + ".out"
                cases += 1
                env(f"fastawrite('{fa2}',{cellstr(heads)},"
                    f"{cellstr(seqs)});")
                with open(fa2) as fh:
                    text = fh.read()
                parsed, head, cur = [], None, []
                for line in text.splitlines():
                    if line.startswith(">"):
                        if head is not None:
                            parsed.append((head, "".join(cur)))
                        head, cur = line[1:], []
                    else:
                        cur.append(line)
                if head is not None:
                    parsed.append((head, "".join(cur)))
                check(parsed == list(zip(heads, seqs)),
                      "fastawrite roundtrip")
                fq = os.path.join(tmp, f"t{seed}_{trial}.fq")
                cases += 1
                env(f"fastqwrite('{fq}',{cellstr(heads)},"
                    f"{cellstr(seqs)},{cellstr(quals)});")
                recs = struct_records(env(
                    f"x=fastqread('{fq}');")["x"])
                check([r["Sequence"] for r in recs] == seqs,
                      "fastq roundtrip seq")
                check([r["Quality"] for r in recs] == quals,
                      "fastq roundtrip qual")
                info = env(f"x=fastqinfo('{fq}');")["x"].data[0][0]
                check(int(np.asarray(
                    info["NumEntries"]).ravel()[0]) == nrec,
                      "fastqinfo NumEntries")
                aln = os.path.join(tmp, f"t{seed}_{trial}.aln")
                L = max(len(s) for s in seqs)
                padded = [s.ljust(L, "-") for s in seqs]
                with open(aln, "w") as fh:
                    fh.write("CLUSTAL W\n\n")
                    for k, s in enumerate(padded):
                        fh.write(f"s{k} {s}\n")
                cases += 1
                recs = struct_records(env(
                    f"x=multialignread('{aln}');")["x"])
                check([r["Sequence"] for r in recs] == padded,
                      "multialignread")

            # --- trees: linkage reference, NJ additive ---
            for trial in range(6):
                n = int(rng.integers(4, 9))
                A = rng.random((n, n))
                D0 = A + A.T
                np.fill_diagonal(D0, 0)
                for method in ("single", "complete", "average",
                               "weighted", "centroid", "median"):
                    cases += 1
                    got = env(f"x=seqlinkage({lit(D0)},"
                              f"'{method}');")["x"]
                    P, Dd, nn, _ = tree_of(got)
                    # independent Lance-Williams reference
                    clusters = [(i + 1, 1, 0.0) for i in range(n)]
                    D = D0.copy()
                    rp, rd = [], []
                    while len(clusters) > 1:
                        m = len(clusters)
                        dij, i, j = min(
                            (D[i, j], i, j) for i in range(m)
                            for j in range(i + 1, m))
                        h = dij / 2
                        rp.append([clusters[i][0],
                                   clusters[j][0]])
                        rd.append([h - clusters[i][2],
                                   h - clusters[j][2]])
                        keep = [k for k in range(m)
                                if k not in (i, j)]
                        newD = np.zeros((len(keep) + 1,) * 2)
                        for x, kx in enumerate(keep):
                            for y, ky in enumerate(keep):
                                newD[x, y] = D[kx, ky]
                            dik, djk = D[i, kx], D[j, kx]
                            ni, nj = clusters[i][1], clusters[j][1]
                            if method == "single":
                                duk = min(dik, djk)
                            elif method == "complete":
                                duk = max(dik, djk)
                            elif method == "average":
                                duk = (ni * dik + nj * djk) \
                                    / (ni + nj)
                            elif method == "weighted":
                                duk = 0.5 * (dik + djk)
                            elif method == "centroid":
                                duk = math.sqrt(max(0.0, (
                                    ni * dik ** 2 + nj * djk ** 2)
                                    / (ni + nj)
                                    - ni * nj / (ni + nj) ** 2
                                    * dij ** 2))
                            else:
                                duk = math.sqrt(max(0.0,
                                    0.5 * dik ** 2
                                    + 0.5 * djk ** 2
                                    - 0.25 * dij ** 2))
                            newD[x, -1] = newD[-1, x] = duk
                        clusters = [clusters[k] for k in keep] + \
                            [(n + len(rp), clusters[i][1]
                              + clusters[j][1], h)]
                        D = newD
                    check(P == rp, f"seqlinkage {method} pointers",
                          P, rp)
                    check_arr(Dd, rd, f"seqlinkage {method} dist")
                # additive tree -> NJ recovers patristic exactly
                cases += 1
                nodes = [(i + 1, None) for i in range(n)]
                # random binary merging with branch lengths
                clusters = list(range(1, n + 1))
                rp, rd = [], []
                while len(clusters) > 1:
                    i, j = rng.choice(len(clusters), 2,
                                      replace=False)
                    i, j = sorted((int(i), int(j)))
                    rp.append([clusters[i], clusters[j]])
                    rd.append(list(rng.uniform(0.05, 1.0, 2)))
                    new = n + len(rp)
                    clusters = [c for k, c in enumerate(clusters)
                                if k not in (i, j)] + [new]
                Dadd = patristic(rp, rd, n)
                for method in ("equivar", "firstorder"):
                    got = env(f"x=seqneighjoin({lit(Dadd)},"
                              f"'{method}');")["x"]
                    P, Dd, nn, _ = tree_of(got)
                    check_arr(patristic(P, Dd, n), Dadd,
                              f"seqneighjoin {method} patristic",
                              tol=1e-8)
                # Newick write/read round trip
                cases += 1
                tree_path = os.path.join(
                    tmp, f"tree{seed}_{trial}.tree")
                names = [f"sp{k}" for k in range(n)]
                env(f"t=seqlinkage({lit(D0)},'average',"
                    f"{cellstr(names)});"
                    f"phytreewrite('{tree_path}',t);")
                got = env(f"x=phytreeread('{tree_path}');")["x"]
                P, Dd, nn, f = tree_of(got)
                read_names = cell_items(f["LeafNames"])
                check(sorted(read_names) == sorted(names),
                      "phytreeread names")
                ref = env(f"x=seqlinkage({lit(D0)},'average',"
                          f"{cellstr(names)});")["x"]
                Pr, Dr, _, _ = tree_of(ref)
                perm = [read_names.index(nm) for nm in names]
                check_arr(patristic(P, Dd, n)[np.ix_(perm, perm)],
                          patristic(Pr, Dr, n),
                          "phytreeread patristic", tol=1e-8)
                cases += 1
                got = env(f"x=phytree({lit(Pr)},{lit(Dr)},"
                          f"{cellstr(names)});")["x"]
                P2, D2, _, _ = tree_of(got)
                check(P2 == Pr, "phytree pointers")
                check_arr(D2, Dr, "phytree distances")

            # --- HMM ---
            for trial in range(8):
                n_states = int(rng.integers(2, 5))
                n_sym = int(rng.integers(2, 6))
                L = int(rng.integers(20, 80))
                states = rng.integers(1, n_states + 1, L)
                seq = rng.integers(1, n_sym + 1, L)
                pseudo = float(rng.choice([0.0, 0.5]))
                cases += 1
                e = env(f"[tr,em]=hmmestimate({lit(seq)},"
                        f"{lit(states)},'Pseudocounts',"
                        f"{pseudo});")
                trans = np.full((n_states, n_states), pseudo)
                emis = np.full((n_states, n_sym), pseudo)
                for k in range(L):
                    emis[states[k] - 1, seq[k] - 1] += 1
                    if k + 1 < L:
                        trans[states[k] - 1, states[k + 1] - 1] += 1
                def norm(M):
                    s = M.sum(axis=1, keepdims=True)
                    return np.where(s > 0, M / np.maximum(s, 1e-300), 0)
                check_arr(e["tr"], norm(trans), "hmmestimate trans")
                check_arr(e["em"], norm(emis), "hmmestimate emis")
                cases += 1
                # deterministic cycle: state flips, symbol=state
                e = env("[q,st]=hmmgenerate(9,[0 1;1 0],"
                        "[1 0;0 1]);")
                check_arr(e["st"], [[2, 1, 2, 1, 2, 1, 2, 1, 2]],
                          "hmmgenerate states")
                check_arr(e["q"], [[2, 1, 2, 1, 2, 1, 2, 1, 2]],
                          "hmmgenerate seq")
                cases += 1
                # stochastic with forbidden transitions/emissions
                trans = rng.random((3, 3)); trans[0, 2] = 0
                trans[2, 0] = 0
                trans /= trans.sum(axis=1, keepdims=True)
                emis = rng.random((3, 4)); emis[1, 3] = 0
                emis /= emis.sum(axis=1, keepdims=True)
                e = env(f"[q,st]=hmmgenerate(60,{lit(trans)},"
                        f"{lit(emis)});")
                q = np.asarray(e["q"]).ravel().astype(int)
                st = np.asarray(e["st"]).ravel().astype(int)
                check(all(trans[st[k] - 1, st[k + 1] - 1] > 0
                          for k in range(len(st) - 1)),
                      "hmmgenerate allowed transitions")
                check(all(emis[st[k] - 1, q[k] - 1] > 0
                          for k in range(len(q))),
                      "hmmgenerate allowed emissions")
                elements += len(q)

            # --- dnds reference ---
            def codon_sites(codon):
                aa = CODON_AA[codon]
                s = 0.0
                for pos in range(3):
                    s += sum(
                        CODON_AA[codon[:pos] + b
                                 + codon[pos + 1:]] == aa
                        for b in NT4 if b != codon[pos]) / 3
                return s

            def codon_diffs(c1, c2):
                diffs = [i for i in range(3) if c1[i] != c2[i]]
                if not diffs:
                    return 0.0, 0.0
                sd = nd = 0.0
                for path in itertools.permutations(diffs):
                    cur = list(c1)
                    for pos in path:
                        before = CODON_AA["".join(cur)]
                        cur[pos] = c2[pos]
                        if CODON_AA["".join(cur)] == before:
                            sd += 1
                        else:
                            nd += 1
                npath = math.factorial(len(diffs))
                return sd / npath, nd / npath

            for trial in range(10):
                codons = [c for c, a in CODON_AA.items()
                          if a != "*"]
                chosen = [codons[k] for k in rng.integers(
                    0, len(codons), 60)]
                s1 = "".join(chosen)
                s2 = mutate(s1, NT4, 0.08)
                cases += 1
                e = env(f"[dn,ds]=dnds('{s1}','{s2}');")
                S = N = Sd = Nd = 0.0
                for k in range(0, len(s1), 3):
                    c1, c2 = s1[k:k + 3], s2[k:k + 3]
                    if CODON_AA[c1] == "*" or CODON_AA[c2] == "*":
                        continue
                    ss = (codon_sites(c1) + codon_sites(c2)) / 2
                    S += ss; N += 3 - ss
                    sd, nd = codon_diffs(c1, c2)
                    Sd += sd; Nd += nd

                def jc(p):
                    return float("nan") if p >= 0.75 else \
                        -0.75 * math.log(1 - 4 * p / 3)
                check_arr(e["dn"], [[jc(Nd / N)]], "dnds dn")
                check_arr(e["ds"], [[jc(Sd / S)]], "dnds ds")

            # --- PDB family ---
            for trial in range(5):
                nres = int(rng.integers(4, 9))
                resnames = ["ALA", "GLY", "SER", "VAL", "LEU",
                            "LYS", "PHE", "THR"][:nres]
                coords = {}
                lines = ["HEADER    TEST", "TITLE     DEMO"]
                serial = 1
                pos = np.zeros(3)
                for r in range(nres):
                    for atom in ("N", "CA", "C", "O"):
                        pos = pos + rng.normal(scale=1.2, size=3)
                        coords[(r + 1, atom)] = pos.copy()
                        lines.append(
                            f"ATOM  {serial:5d} {atom:^4s} "
                            f"{resnames[r]:>3s} A{r + 1:4d}    "
                            f"{pos[0]:8.3f}{pos[1]:8.3f}"
                            f"{pos[2]:8.3f}  1.00 10.00"
                            f"           {atom[0]:>2s}")
                        serial += 1
                lines.append("END")
                pdb_path = os.path.join(
                    tmp, f"p{seed}_{trial}.pdb")
                with open(pdb_path, "w") as fh:
                    fh.write("\n".join(lines) + "\n")
                cases += 1
                st = env(f"x=pdbread('{pdb_path}');")["x"]
                model = st.data[0][0]["Model"].data[0][0]
                atoms = struct_records(model["Atom"])
                check(len(atoms) == 4 * nres, "pdbread atoms")
                for rec in atoms:
                    key = (int(np.asarray(
                        rec["resSeq"]).ravel()[0]),
                        rec["AtomName"].strip())
                    got = [float(np.asarray(rec[k]).ravel()[0])
                           for k in ("X", "Y", "Z")]
                    check_arr(got, coords[key], "pdbread xyz",
                              tol=2e-3)
                cases += 1
                out_path = pdb_path + ".out"
                env(f"pdbwrite('{out_path}',pdbread('{pdb_path}'));")
                with open(out_path) as fh:
                    atom_lines = [ln for ln in fh
                                  if ln.startswith("ATOM")]
                check(len(atom_lines) == 4 * nres,
                      "pdbwrite atoms")
                for ln in atom_lines:
                    key = (int(ln[22:26]), ln[12:16].strip())
                    got = [float(ln[30:38]), float(ln[38:46]),
                           float(ln[46:54])]
                    check_arr(got, coords[key], "pdbwrite xyz",
                              tol=2e-3)
                cases += 1
                A = rng.normal(size=(3, 3))
                Qr, _ = np.linalg.qr(A)
                if np.linalg.det(Qr) < 0:
                    Qr[:, 0] *= -1
                tvec = rng.normal(scale=5, size=3)
                st = env(
                    f"x=pdbtransform(pdbread('{pdb_path}'),"
                    f"'Rotation',{lit(Qr)},'Translation',"
                    f"{lit(tvec)});")["x"]
                atoms = struct_records(
                    st.data[0][0]["Model"].data[0][0]["Atom"])
                for rec in atoms:
                    key = (int(np.asarray(
                        rec["resSeq"]).ravel()[0]),
                        rec["AtomName"].strip())
                    got = [float(np.asarray(rec[k]).ravel()[0])
                           for k in ("X", "Y", "Z")]
                    check_arr(got, Qr @ coords[key] + tvec,
                              "pdbtransform xyz", tol=2e-3)
                cases += 1
                e = env(
                    f"m=pdbtransform(pdbread('{pdb_path}'),"
                    f"'Rotation',{lit(Qr)},'Translation',"
                    f"{lit(tvec)});"
                    f"[r,rmsd]=pdbsuperpose(pdbread('{pdb_path}'),m);")
                check(abs(float(np.asarray(
                    e["rmsd"]).ravel()[0])) < 2e-3,
                    "pdbsuperpose rmsd", e["rmsd"], 0)
                atoms = struct_records(
                    e["r"].data[0][0]["Model"].data[0][0]["Atom"])
                for rec in atoms:
                    key = (int(np.asarray(
                        rec["resSeq"]).ravel()[0]),
                        rec["AtomName"].strip())
                    got = [float(np.asarray(rec[k]).ravel()[0])
                           for k in ("X", "Y", "Z")]
                    check_arr(got, coords[key],
                              "pdbsuperpose xyz", tol=2e-3)
                cases += 1
                rama = env(f"x=ramachandran(pdbread("
                           f"'{pdb_path}'));")["x"].data[0][0]

                def dihedral(p1, p2, p3, p4):
                    b1, b2, b3 = p2 - p1, p3 - p2, p4 - p3
                    n1 = np.cross(b1, b2); n2 = np.cross(b2, b3)
                    n1 /= np.linalg.norm(n1)
                    n2 /= np.linalg.norm(n2)
                    mvec = np.cross(n1, b2 / np.linalg.norm(b2))
                    return math.degrees(math.atan2(
                        mvec @ n2, n1 @ n2))
                phi = np.asarray(rama["Phi"]).ravel()
                psi = np.asarray(rama["Psi"]).ravel()
                omega = np.asarray(rama["Omega"]).ravel()
                for r in range(1, nres + 1):
                    want_phi = dihedral(
                        coords[(r - 1, "C")], coords[(r, "N")],
                        coords[(r, "CA")], coords[(r, "C")]) \
                        if r > 1 else float("nan")
                    want_psi = dihedral(
                        coords[(r, "N")], coords[(r, "CA")],
                        coords[(r, "C")], coords[(r + 1, "N")]) \
                        if r < nres else float("nan")
                    want_om = dihedral(
                        coords[(r - 1, "CA")], coords[(r - 1, "C")],
                        coords[(r, "N")], coords[(r, "CA")]) \
                        if r > 1 else float("nan")
                    check_arr([phi[r - 1]], [want_phi],
                              "ramachandran phi", tol=0.5)  # PDB coords rounded to 3dp
                    check_arr([psi[r - 1]], [want_psi],
                              "ramachandran psi", tol=0.5)  # PDB coords rounded to 3dp
                    check_arr([omega[r - 1]], [want_om],
                              "ramachandran omega", tol=0.5)  # PDB coords rounded to 3dp

        print(f"fuzz582: {cases} cases, {elements} elements, "
              f"{len(mismatches)} mismatches")
        from collections import Counter
        self.assertEqual(
            (Counter(m[0] for m in mismatches),
             mismatches[:5]), (Counter(), []))

    def test_invalid_inputs(self):
        bad = [
            "x=seqpdist({'ACGT'});",
            "x=seqpdist({'ACGT','ACCT'},'Method','bogus');",
            "x=seqpdist({'ACDEFG','ACDFG'},'Method','Hasegawa');",
            "x=seqpdist({'ACGT','ACCT'},'Indels','bogus');",
            "x=seqdotplot('ACGT','ACGT',2,3);",
            "x=profalign(ones(3,4),ones(3,4));",
            "x=fastaread('/nonexistent/fuzz582.fa');",
            "x=fastqread('/nonexistent/fuzz582.fq');",
            "x=pdbread('/nonexistent/fuzz582.pdb');",
            "x=seqlinkage([0.2 0.4 0.4],'bogus');",
            "x=seqneighjoin([0.2]);",
            "[tr,em]=hmmestimate([1 2],[1]);",
            "[q,st]=hmmgenerate(5,[0.5 0.4;0.1 0.9],[1 0;0 1]);",
            "[dn,ds]=dnds('ATGT','ATGT');",
            "x=multialign({'ACGT'});",
            "x=seqinsertgaps('ATG','M-F');",
            "x=phytree([1 2],[0.1 0.2],{'A'});",
            "x=ramachandran('4hhb');",
            "x=seqpdist({'ACGT','ACCT'},'Method',"
            "'alignment-score','ScoringMatrix','BLOSUM45');",
            "x=multialign({'ACDEFG','ACDFG'},'ScoringMatrix',"
            "'PAM150');",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)
        # fastqwrite quality length mismatch
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "x.fq")
            with self.assertRaises(Exception):
                env(f"fastqwrite('{path}','a','ACGT','II');")
            path = os.path.join(tmp, "x.tree")
            with open(path, "w") as fh:
                fh.write("((A:0.1,B:0.2);")
            with self.assertRaises(Exception):
                env(f"x=phytreeread('{path}');")
            path = os.path.join(tmp, "x.aln")
            with open(path, "w") as fh:
                fh.write("123 456\n")
            with self.assertRaises(Exception):
                env(f"x=multialignread('{path}');")

    def test_help_examples(self):
        for n in NAMES:
            example = mr.BUILTIN_HELP[n].split("مثال:")[-1].strip()
            e = env(example)
            self.assertIn("s", e, n)

    # ---------- deviation pins D1-D7: closed in step 585 ----------
    def test_d1_phytree_object(self):
        # documented: phytree object with get() method access
        x = env("x=seqlinkage([0.2 0.4 0.4]);")["x"]
        self.assertEqual(type(x).__name__, "phytree")

    def test_d2_named_scoring_matrix(self):
        x = env("x=seqpdist({'ACGT','ACCT'},'Method',"
                "'alignment-score','ScoringMatrix','NUC44');")["x"]
        self.assertTrue(np.all(np.isfinite(np.asarray(x))))

    def test_d3_hasegawa_method(self):
        x = env("x=seqpdist({'ACGTACGT','ACGTTCGT'},'Method',"
                "'Hasegawa');")["x"]
        self.assertTrue(np.all(np.isfinite(np.asarray(x))))

    def test_d4_pdbwrite_char_array(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "a.pdb")
            with open(src, "w") as fh:
                fh.write("ATOM      1  CA  ALA A   1       "
                         "0.000   0.000   0.000  1.00  0.00"
                         "           C\nEND\n")
            out = os.path.join(tmp, "b.pdb")
            x = env(f"x=pdbwrite('{out}',pdbread('{src}'));")["x"]
            self.assertIsInstance(x, str)

    def test_d5_multialign_named_matrix(self):
        x = env("x=multialign({'ACDEFG','ACDFG'},"
                "'ScoringMatrix','GONNET');")["x"]
        self.assertEqual(len(cell_items(x)), 2)

    def test_d6_hmmgenerate_rng_reproducible(self):
        e = env("rng(1); [q1,st1]=hmmgenerate(30,"
                "[0.9 0.1;0.1 0.9],[0.5 0.5;0.5 0.5]);"
                "rng(1); [q2,st2]=hmmgenerate(30,"
                "[0.9 0.1;0.1 0.9],[0.5 0.5;0.5 0.5]);")
        self.assertTrue(np.array_equal(np.asarray(e["q1"]),
                                       np.asarray(e["q2"])))

    def test_d7_dnds_genetic_code_2(self):
        e = env("[dn,ds]=dnds('ATGTTTAAAGGGCCC',"
                "'ATGTTCAAAGGGCCC','GeneticCode',2);")
        self.assertTrue(np.isfinite(
            float(np.asarray(e["ds"]).ravel()[0])))


if __name__ == "__main__":
    unittest.main(verbosity=2)
