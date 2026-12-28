#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 585: Bioinformatics D1-D8 catalogue closure.

Seeded fuzz against independent references written here:
HKY85/TN93 closed forms, named-matrix alignment scores from
the house matrix tables, patristic/midpoint tree invariants,
THG leaf weights, Nei-Gojobori counting per genetic code,
documented file-info/PDB/Ramachandran fields.  Exact MATLAB
streams/defaults that cannot be verified stay expectedFailure
pins (BLOSUM45/PAM150 levels, dnds LWL, http URL input,
dot-method syntax, multialign documented default alignment).
"""
import itertools
import math
import os
import tempfile
import unittest

import numpy as np

import mr

NEW = ("prune reroot getbyname getcanonical getnewickstr "
       "getmatrix reorder weights view phytreeviewer").split()
OVERRIDDEN = (
    "phytree seqlinkage seqneighjoin phytreeread phytreewrite "
    "multialign profalign seqpdist fastaread fastawrite "
    "fastainfo fastqread fastqwrite fastqinfo multialignread "
    "pdbread pdbwrite ramachandran pdbtransform pdbsuperpose "
    "hmmgenerate dnds get class isa isobject fieldnames "
    "properties methods disp length isempty size select "
    "subtree pdist cluster").split()
REJECTED = ("seqalign globalalign alignshow aminocount "
            "seqmutate seqpcr probprofile seqdist phylotree "
            "newickread fastq2fasta pdbinfo").split()
AA20 = "ARNDCQEGHILKMFPSTWYV"
NT4 = "ACGT"


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    if x.size == 0:
        return "[]"
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row) for row in x) + "]"


def cellstr(items):
    return "{" + ",".join(f"'{s}'" for s in items) + "}"


def cell_items(v):
    r, c = v.shape
    return [v.data[i][j] for j in range(c) for i in range(r)]


def fields(v):
    return v.data[0][0]


def tree_parts(v):
    f = fields(v)
    P = [[int(x) for x in r]
         for r in np.asarray(f["Pointers"], dtype=float)] \
        if np.asarray(f["Pointers"]).size else []
    D = [[float(x) for x in r]
         for r in np.asarray(f["Distances"], dtype=float)] \
        if np.asarray(f["Distances"]).size else []
    leaves = [str(x) for x in cell_items(f["LeafNames"])]
    branches = [str(x) for x in cell_items(f["BranchNames"])]
    return P, D, leaves, branches, f


def patristic(P, D, n):
    parent, plen = {}, {}
    for b, (c1, c2) in enumerate(P):
        node = n + b + 1
        parent[c1] = node
        plen[c1] = D[b][0]
        parent[c2] = node
        plen[c2] = D[b][1]

    def anc(x):
        out, d = {x: 0.0}, 0.0
        while x in parent:
            d += plen[x]
            x = parent[x]
            out[x] = d
        return out
    A = [anc(i) for i in range(1, n + 1)]
    out = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            common = set(A[i]) & set(A[j])
            out[i, j] = min(A[i][k] + A[j][k] for k in common)
    return out


def root_heights(P, D, n):
    """Distance from root to every leaf."""
    depth = {n + len(P): 0.0}
    for b in range(len(P) - 1, -1, -1):
        node = n + b + 1
        for k in range(2):
            depth[P[b][k]] = depth.get(node, 0.0) + D[b][k]
    return np.array([depth[i] for i in range(1, n + 1)])


def random_tree(rng, n):
    clusters = list(range(1, n + 1))
    P, D = [], []
    while len(clusters) > 1:
        i, j = sorted(rng.choice(len(clusters), size=2,
                                  replace=False))
        P.append([clusters[i], clusters[j]])
        D.append([float(rng.uniform(0.05, 1.0)),
                  float(rng.uniform(0.05, 1.0))])
        clusters = [c for k, c in enumerate(clusters)
                    if k not in (i, j)] + [n + len(P)]
    return P, D


def tn93(s1, s2, g, pooled=False):
    pairs = [(a, b) for a, b in zip(s1, s2)
             if a in NT4 and b in NT4]
    L = len(pairs)
    P1 = sum(1 for a, b in pairs
             if {a, b} == {"A", "G"}) / L
    P2 = sum(1 for a, b in pairs
             if {a, b} == {"C", "T"}) / L
    Q = sum(1 for a, b in pairs
            if a != b and {a, b} not in ({"A", "G"},
                                         {"C", "T"})) / L
    gA, gC, gG, gT = g
    gR, gY = gA + gG, gC + gT
    A1 = gA * gG / gR
    A2 = gC * gT / gY
    C = gR * gY
    if pooled:
        P = P1 + P2
        return (-2 * (A1 + A2) * math.log(
                    1 - P / (2 * (A1 + A2)) - Q / (2 * C))
                - 2 * (C - A1 * gY - A2 * gR)
                * math.log(1 - Q / (2 * C)))
    return (-2 * A1 * math.log(1 - P1 / (2 * A1)
                               - Q / (2 * gR))
            - 2 * A2 * math.log(1 - P2 / (2 * A2)
                                - Q / (2 * gY))
            - 2 * (C - A1 * gY - A2 * gR)
            * math.log(1 - Q / (2 * C)))


def pdb_atom(serial, name, res, chain, resseq, xyz,
             seg="SEG1", charge="1+"):
    return (f"ATOM  {serial:5d} {name:^4s} {res:>3s} {chain}"
            f"{resseq:4d}    {xyz[0]:8.3f}{xyz[1]:8.3f}"
            f"{xyz[2]:8.3f}  1.00 10.00      {seg:<4s}"
            f"{name.strip()[0]:>2s}{charge:>2s}\n")


class TestCompat585(unittest.TestCase):
    def test_names_and_help(self):
        for n in NEW + OVERRIDDEN:
            self.assertIn(n, mr.BUILTINS, n)
            self.assertIn("مثال:", mr.BUILTIN_HELP[n], n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)
        for n in NEW:
            ex = mr.BUILTIN_HELP[n].split("مثال:", 1)[1].strip()
            e = env(ex)
            self.assertIn("s", e, n)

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

        def run_case(label, fn):
            nonlocal cases
            cases += 1
            try:
                fn()
            except Exception as ex:  # counted, not hidden
                check(False, label + " exception", repr(ex))

        for seed in (585585, 42, 2718):
            rng = np.random.default_rng(seed)

            # ---- D1: phytree object and methods ----
            for trial in range(6):
                def tree_case(rng=rng, trial=trial):
                    n = int(rng.integers(4, 10))
                    P, D = random_tree(rng, n)
                    names = [(f"Mouse{i}" if i % 3 == 0
                              else f"Human{i}")
                             for i in range(n)]
                    src = (f"t=phytree({lit(P)},{lit(D)},"
                           f"{cellstr(names)});")
                    e = env(src + "c=class(t);"
                            "a=isa(t,'phytree');"
                            "o=isobject(t);"
                            "g=get(t,'NumLeaves');"
                            "sel=getbyname(t,'mouse');"
                            "d=pdist(t); w=weights(t);"
                            "M=getmatrix(t);"
                            "nw=getnewickstr(t);")
                    t = e["t"]
                    check(type(t).__name__ == "phytree",
                          "phytree type", type(t).__name__)
                    check(e["c"] == "phytree", "class", e["c"])
                    check(bool(np.asarray(e["a"]).ravel()[0]),
                          "isa")
                    check(bool(np.asarray(e["o"]).ravel()[0]),
                          "isobject")
                    check(float(np.asarray(e["g"]).ravel()[0])
                          == n, "get NumLeaves")
                    sel = np.asarray(e["sel"]).ravel()
                    check(len(sel) == 2 * n - 1,
                          "getbyname length", len(sel))
                    want_sel = [1.0 if "mouse" in nm.lower()
                                else 0.0 for nm in names]
                    check_arr(sel[:n], want_sel,
                              "getbyname leaves")
                    pat = patristic(P, D, n)
                    want_d = [pat[i, j] for i in range(n)
                              for j in range(i + 1, n)]
                    check_arr(np.asarray(e["d"]).ravel(),
                              want_d, "pdist phytree")
                    w = np.asarray(e["w"], dtype=float).ravel()
                    check(len(w) == n and np.all(w > 0)
                          and abs(w.sum() - n) < 1e-9,
                          "weights sum", w)
                    M = np.asarray(e["M"], dtype=float)
                    check(M.shape == (2 * n - 1, 2 * n - 1),
                          "getmatrix shape", M.shape)
                    for b in range(n - 1):
                        for k in range(2):
                            check(abs(M[n + b, P[b][k] - 1]
                                      - D[b][k]) < 1e-12,
                                  "getmatrix entry")
                    check(isinstance(e["nw"], str)
                          and e["nw"].endswith(";")
                          and names[0] in e["nw"],
                          "getnewickstr", e["nw"])
                    # prune mouse leaves / select human leaves
                    e2 = env(src + "sel=getbyname(t,'mouse');"
                             "p=prune(t,sel);"
                             "h=getbyname(t,'human');"
                             "q=select(t,h);")
                    for key in ("p", "q"):
                        _, _, leaves, _, _ = tree_parts(e2[key])
                        check(sorted(leaves) == sorted(
                            nm for nm in names
                            if "human" in nm.lower()),
                            key + " leaves", leaves)
                    # midpoint reroot preserves patristic
                    e3 = env(src + "r=reroot(t);")
                    P3, D3, leaves3, _, _ = tree_parts(e3["r"])
                    order = [names.index(x) for x in leaves3]
                    check_arr(patristic(P3, D3, n),
                              pat[np.ix_(order, order)],
                              "reroot patristic")
                    check(abs(root_heights(P3, D3, n).max()
                              - pat.max() / 2) < 1e-9,
                          "reroot midpoint height",
                          root_heights(P3, D3, n).max(),
                          pat.max() / 2)
                    # reorder leaves
                    perm = list(rng.permutation(n) + 1)
                    e4 = env(src + f"r=reorder(t,{lit([perm])});")
                    _, _, leaves4, _, _ = tree_parts(e4["r"])
                    check(leaves4 == [names[p - 1]
                                      for p in perm],
                          "reorder leaves", leaves4)
                    # canonical form is isomorphism-invariant
                    e5 = env(
                        src + "[pc,dc,nc]=getcanonical(t);"
                        f"t2=reorder(t,{lit([perm])});"
                        "[pc2,dc2,nc2]=getcanonical(t2);")
                    check_arr(e5["pc"], e5["pc2"],
                              "canonical pointers")
                    check(cell_items(e5["nc"])
                          == sorted(names),
                          "canonical names",
                          cell_items(e5["nc"]))
                    # subtree at first branch / cluster check
                    e6 = env(src + f"s=subtree(t,{n + 1});"
                             "c1=cluster(t,{[1 2]});")
                    _, _, sleaves, _, _ = tree_parts(e6["s"])
                    check(sorted(sleaves) == sorted(
                        names[P[0][0] - 1:P[0][0]]
                        + names[P[0][1] - 1:P[0][1]])
                        if max(P[0]) <= n else True,
                        "subtree leaves", sleaves)
                    check(np.asarray(e6["c1"]).size == 1,
                          "cluster output")
                run_case(f"tree{seed}-{trial}", tree_case)

            # ---- D1: seqneighjoin midpoint default ----
            for trial in range(4):
                def nj_case(rng=rng):
                    n = int(rng.integers(4, 9))
                    P, D = random_tree(rng, n)
                    pat = patristic(P, D, n)
                    e = env(f"t=seqneighjoin({lit(pat)});"
                            f"u=seqneighjoin({lit(pat)},"
                            "'equivar','Reroot',false);")
                    for key in ("t", "u"):
                        P2, D2, leaves, _, _ = \
                            tree_parts(e[key])
                        check(type(e[key]).__name__
                              == "phytree", "nj type")
                        order = [int(x[4:]) - 1
                                 for x in leaves]
                        check_arr(
                            patristic(P2, D2, n),
                            pat[np.ix_(order, order)],
                            "nj patristic", tol=1e-8)
                    P2, D2, _, _, _ = tree_parts(e["t"])
                    check(abs(root_heights(P2, D2, n).max()
                              - pat.max() / 2) < 1e-8,
                          "nj midpoint height")
                run_case(f"nj{seed}-{trial}", nj_case)

            # ---- D2/D3: seqpdist methods and matrices ----
            for trial in range(8):
                def pd_case(rng=rng):
                    L = 80
                    base = "".join(rng.choice(list(NT4), L))
                    seqs = []
                    for _ in range(3):
                        s = list(base)
                        for i in range(L):
                            if rng.random() < 0.12:
                                s[i] = str(rng.choice(
                                    list(NT4)))
                        seqs.append("".join(s))
                    counts = [sum(s.count(c) for s in seqs)
                              for c in NT4]
                    g = [c / sum(counts) for c in counts]
                    for method, pooled in (
                            ("Hasegawa", True),
                            ("Nei-Tamura", False)):
                        e = env(
                            f"d=seqpdist({cellstr(seqs)},"
                            f"'Method','{method}');")
                        want = [tn93(seqs[i], seqs[j], g,
                                     pooled)
                                for j in range(3)
                                for i in range(j + 1, 3)]
                        check_arr(np.asarray(e["d"]).ravel(),
                                  want, method)
                    freq = [0.4, 0.1, 0.2, 0.3]
                    e = env(f"d=seqpdist({cellstr(seqs)},"
                            "'Method','Nei-Tamura',"
                            f"'OptArgs',{lit([freq])});")
                    want = [tn93(seqs[i], seqs[j], freq)
                            for j in range(3)
                            for i in range(j + 1, 3)]
                    check_arr(np.asarray(e["d"]).ravel(),
                              want, "Nei-Tamura OptArgs")
                    # named NUC44 alignment-score, equal length
                    e = env(f"[M,info]=nuc44();"
                            f"d=seqpdist({cellstr(seqs[:2])},"
                            "'Method','alignment-score',"
                            "'ScoringMatrix','NUC44');")
                    M = np.asarray(e["M"], dtype=float)
                    idx = {c: i for i, c in enumerate(NT4)}
                    s12 = sum(M[idx[a], idx[b]]
                              for a, b in zip(seqs[0],
                                              seqs[1]))
                    s11 = sum(M[idx[a], idx[a]]
                              for a in seqs[0])
                    s22 = sum(M[idx[a], idx[a]]
                              for a in seqs[1])
                    want = max(0.0, (1 - s12 / s11)
                               * (1 - s12 / s22))
                    check_arr(np.asarray(e["d"]).ravel(),
                              [want], "NUC44 score")
                    # function-handle method
                    e = env(
                        "f=@(a,b,c) sum(double(a)~=double(b))"
                        "/numel(a)+c;"
                        f"d=seqpdist({cellstr(seqs[:2])},"
                        "'Method',f,'OptArgs',0.25);")
                    want = (sum(a != b for a, b in
                                zip(seqs[0], seqs[1])) / L
                            + 0.25)
                    check_arr(np.asarray(e["d"]).ravel(),
                              [want], "handle method")
                run_case(f"seqpdist{seed}-{trial}", pd_case)

            for trial in range(4):
                def aa_case(rng=rng):
                    seqs = ["".join(rng.choice(list(AA20), 40))
                            for _ in range(2)]
                    e = env("[M,info]=blosum(50);"
                            f"d=seqpdist({cellstr(seqs)},"
                            "'Method','alignment-score',"
                            "'ScoringMatrix','BLOSUM50',"
                            "'Alphabet','AA');")
                    M = np.asarray(e["M"], dtype=float)[:20, :20]
                    idx = {c: i for i, c in enumerate(AA20)}
                    s12 = sum(M[idx[a], idx[b]]
                              for a, b in zip(*seqs))
                    s11 = sum(M[idx[a], idx[a]] for a in seqs[0])
                    s22 = sum(M[idx[a], idx[a]] for a in seqs[1])
                    want = max(0.0, (1 - s12 / s11)
                               * (1 - s12 / s22))
                    check_arr(np.asarray(e["d"]).ravel(),
                              [want], "BLOSUM50 score")
                run_case(f"aa{seed}-{trial}", aa_case)

            # ---- D2/D5: multialign / profalign ----
            for trial in range(6):
                def ma_case(rng=rng):
                    seqs = ["".join(rng.choice(list(AA20),
                                                int(rng.integers(
                                                    12, 25))))
                            for _ in range(4)]
                    for opts in (
                            "'ScoringMatrix','GONNET'",
                            "'ScoringMatrix','BLOSUM62',"
                            "'Weights','equal'",
                            "'Weights','THG',"
                            "'DelayCutoff',0.5",
                            "'ScoringMatrix',"
                            "{'BLOSUM62','BLOSUM50'}"):
                        e = env(f"ma=multialign("
                                f"{cellstr(seqs)},{opts});")
                        rows = cell_items(e["ma"])
                        check(len(rows) == 4
                              and len({len(r) for r in rows})
                              == 1, "multialign shape")
                        for r, s in zip(rows, seqs):
                            check(r.replace("-", "") == s,
                                  "multialign ungapped")
                    # profalign named == numeric, explicit gaps
                    pad = max(len(s) for s in seqs)
                    padded = [s + "-" * (pad - len(s))
                              for s in seqs]
                    e = env(
                        f"p=seqprofile({cellstr(padded[:2])});"
                        f"q=seqprofile({cellstr(padded[2:])});"
                        "[M,info]=blosum(50);"
                        "[a,h1,h2]=profalign(p,q,"
                        "'ScoringMatrix','BLOSUM50',"
                        "'GapOpen',10);"
                        "[b,g1,g2]=profalign(p,q,"
                        "'ScoringMatrix',M(1:20,1:20),"
                        "'GapOpen',10);")
                    check_arr(e["h1"], e["g1"],
                              "profalign named H1")
                    check_arr(e["h2"], e["g2"],
                              "profalign named H2")
                run_case(f"multialign{seed}-{trial}", ma_case)

            # ---- D6: hmmgenerate house RNG ----
            for trial in range(3):
                def hmm_case(rng=rng):
                    tr = rng.random((3, 3))
                    tr /= tr.sum(axis=1, keepdims=True)
                    em = rng.random((3, 4))
                    em /= em.sum(axis=1, keepdims=True)
                    src = (f"rng({seed});"
                           f"[q1,s1]=hmmgenerate(40,{lit(tr)},"
                           f"{lit(em)});"
                           f"rng({seed});"
                           f"[q2,s2]=hmmgenerate(40,{lit(tr)},"
                           f"{lit(em)});")
                    e = env(src)
                    check_arr(e["q1"], e["q2"], "hmm rng seq")
                    check_arr(e["s1"], e["s2"], "hmm rng states")
                    e = env("[q,s]=hmmgenerate(6,[0 1;1 0],"
                            "[1 0;0 1],'Symbols',{'A','B'},"
                            "'Statenames',{'x','y'});")
                    check(cell_items(e["q"])
                          == ["B", "A", "B", "A", "B", "A"],
                          "hmm symbols", cell_items(e["q"]))
                    check(cell_items(e["s"])
                          == ["y", "x", "y", "x", "y", "x"],
                          "hmm statenames",
                          cell_items(e["s"]))
                run_case(f"hmm{seed}-{trial}", hmm_case)

            # ---- D7: dnds genetic codes + variances ----
            for code in (1, 2, 5, 11):
                def dnds_case(rng=rng, code=code):
                    codons = [a + b + c for a in NT4
                              for b in NT4 for c in NT4]
                    s1 = "".join(rng.choice(codons, 60))
                    s2 = list(s1)
                    for i in range(len(s2)):
                        if rng.random() < 0.08:
                            s2[i] = str(rng.choice(list(NT4)))
                    s2 = "".join(s2)
                    e = env(f"g=geneticcode({code});"
                            f"[dn,ds,vdn,vds]=dnds('{s1}',"
                            f"'{s2}','GeneticCode',{code});")
                    cmap = fields(e["g"])
                    S = N = Sd = Nd = 0.0
                    for k in range(0, len(s1), 3):
                        c1, c2 = s1[k:k + 3], s2[k:k + 3]
                        if cmap[c1] == "*" or cmap[c2] == "*":
                            continue

                        def sites(cod):
                            tot = 0.0
                            for pos in range(3):
                                syn = sum(
                                    1 for b in NT4
                                    if b != cod[pos] and cmap[
                                        cod[:pos] + b
                                        + cod[pos + 1:]]
                                    == cmap[cod])
                                tot += syn / 3
                            return tot
                        ss = (sites(c1) + sites(c2)) / 2
                        S += ss
                        N += 3 - ss
                        diffs = [i for i in range(3)
                                 if c1[i] != c2[i]]
                        if diffs:
                            paths = list(itertools.permutations(
                                diffs))
                            for path in paths:
                                cur = list(c1)
                                for pos in path:
                                    before = cmap["".join(cur)]
                                    cur[pos] = c2[pos]
                                    after = cmap["".join(cur)]
                                    if before == after:
                                        Sd += 1 / len(paths)
                                    else:
                                        Nd += 1 / len(paths)

                    def jc(p):
                        return -0.75 * math.log(1 - 4 * p / 3)

                    def var(p, sites_):
                        return p * (1 - p) / (
                            (1 - 4 * p / 3) ** 2 * sites_)
                    check_arr(e["dn"], [[jc(Nd / N)]],
                              f"dnds dn code{code}")
                    check_arr(e["ds"], [[jc(Sd / S)]],
                              f"dnds ds code{code}")
                    check_arr(e["vdn"],
                              [[var(Nd / N, N)]],
                              "dnds vardn")
                    check_arr(e["vds"],
                              [[var(Sd / S, S)]],
                              "dnds vards")
                run_case(f"dnds{seed}-{code}", dnds_case)

        # ---- D4/D8: files, PDB, Ramachandran ----
        def file_case():
            with tempfile.TemporaryDirectory() as tmp:
                fa = os.path.join(tmp, "x.fa")
                seq = "ACGT" * 40
                env(f"fastawrite('{fa}','head1','{seq}');")
                with open(fa) as fh:
                    lines = fh.read().splitlines()
                check(max(len(x) for x in lines[1:]) == 70,
                      "fasta wrap 70", lines)
                env(f"fastawrite('{fa}','head2','TTTT');")
                e = env(f"i=fastainfo('{fa}');"
                        f"r=fastaread('file://{fa}');")
                f = fields(e["i"])
                for key in ("Filename", "FilePath",
                            "FileModDate", "FileSize",
                            "NumberOfEntries", "Header",
                            "Length", "NumEntries"):
                    check(key in f, "fastainfo field " + key)
                check(f["Filename"] == "x.fa",
                      "fastainfo Filename", f["Filename"])
                check(float(np.asarray(
                    f["NumberOfEntries"]).ravel()[0]) == 2,
                    "fastainfo entries (append)")
                check(f["Header"] == ""
                      and np.asarray(f["Length"]).size == 0,
                      "fastainfo multi Header/Length")
                check(len(e["r"].data[0]) == 2,
                      "fastaread file:// append")
                fa1 = os.path.join(tmp, "one.fa")
                env(f"fastawrite('{fa1}','only','ACGTAC');")
                f = fields(env(f"i=fastainfo('{fa1}');")["i"])
                check(f["Header"] == "only"
                      and float(np.asarray(
                          f["Length"]).ravel()[0]) == 6,
                      "fastainfo single Header/Length")
                fq = os.path.join(tmp, "x.fq")
                env(f"fastqwrite('{fq}','a','ACGT','IIII');"
                    f"fastqwrite('{fq}','b','TTTT','JJJJ');")
                f = fields(env(f"i=fastqinfo('{fq}');")["i"])
                for key in ("Filename", "FilePath",
                            "FileModDate", "FileSize",
                            "NumberOfEntries", "NumEntries"):
                    check(key in f, "fastqinfo field " + key)
                check(float(np.asarray(
                    f["NumberOfEntries"]).ravel()[0]) == 2,
                    "fastqinfo entries (append)")
                # PDB with two chains and a missing residue
                pdb = os.path.join(tmp, "x.pdb")
                rows = ["HEADER    TEST\n",
                        "SEQRES   1 A    4  ALA GLY SER THR\n",
                        "SEQRES   1 B    2  ALA GLY\n"]
                serial = 1
                coords = {}
                for chain, residues in (
                        ("A", [1, 2, 4]), ("B", [1, 2])):
                    for j, resseq in enumerate(residues):
                        base = np.array([3.8 * j,
                                         0.0 if chain == "A"
                                         else 10.0, 0.0])
                        for name, off in (
                                ("N", [-1.2, 0.3, 0.0]),
                                ("CA", [0.0, 0.0, 0.0]),
                                ("C", [1.3, 0.4, 0.2]),
                                ("O", [1.8, 1.2, 0.2])):
                            xyz = base + np.array(off)
                            coords[(chain, resseq, name)] = xyz
                            rows.append(pdb_atom(
                                serial, name, "ALA", chain,
                                resseq, xyz))
                            serial += 1
                rows.append("END\n")
                with open(pdb, "w") as fh:
                    fh.writelines(rows)
                e = env(f"p=pdbread('{pdb}');"
                        "r=ramachandran(p,'Plot','None');")
                pf = fields(e["p"])
                seqf = fields(pf["Sequence"])
                check("Sequence" in seqf,
                      "pdbread Sequence.Sequence")
                seqs = cell_items(seqf["Sequence"])
                check(seqs == ["AGST", "AG"],
                      "pdbread sequence letters", seqs)
                mf = fields(pf["Model"])
                for key in ("Atom", "AtomSD",
                            "AnisotropicTemp",
                            "AnisotropicTempSD", "Terminal",
                            "HeterogenAtom"):
                    check(key in mf, "pdbread Model." + key)
                atom = mf["Atom"].data[0][0]
                for key in ("segID", "charge",
                            "AtomNameStruct"):
                    check(key in atom, "pdbread Atom." + key)
                check(atom["segID"] == "SEG1",
                      "pdbread segID", atom["segID"])
                check(atom["charge"] == "1+",
                      "pdbread charge", atom["charge"])
                ans = fields(atom["AtomNameStruct"])
                check(ans["chemSymbol"] == "N",
                      "AtomNameStruct chemSymbol", ans)
                # Ramachandran documented per-chain struct
                r = e["r"]
                check(r.shape == (1, 2),
                      "ramachandran per-chain shape", r.shape)
                rec_a = r.data[0][0]
                for key in ("Angles", "ResidueNum",
                            "ResidueName", "Chain",
                            "HPoints", "Phi", "Psi", "Omega"):
                    check(key in rec_a,
                          "ramachandran field " + key)
                check(rec_a["Chain"] == "A",
                      "ramachandran Chain", rec_a["Chain"])
                check_arr(rec_a["ResidueNum"],
                          [[1], [2], [3], [4]],
                          "ramachandran ResidueNum span")
                angles = np.asarray(rec_a["Angles"],
                                    dtype=float)
                check(angles.shape == (4, 3)
                      and np.all(np.isnan(angles[2])),
                      "ramachandran missing NaN row", angles)
                check_arr(rec_a["Phi"], angles[:, [0]],
                          "ramachandran Phi alias")
                names = cell_items(rec_a["ResidueName"])
                check(names[0] == "ALA" and names[2] == "",
                      "ramachandran ResidueName", names)
                out = os.path.join(tmp, "y.pdb")
                e = env(f"x=pdbwrite('{out}',pdbread('{pdb}'));")
                check(isinstance(e["x"], str)
                      and "ATOM" in e["x"]
                      and e["x"].rstrip().endswith("END"),
                      "pdbwrite char return")
        run_case("files", file_case)

        print(f"compat585 fuzz: {cases} cases, {elements} "
              f"elements, {len(mismatches)} mismatches")
        from collections import Counter
        self.assertEqual(
            (Counter(m[0] for m in mismatches),
             mismatches[:5]), (Counter(), []))

    def test_invalid_inputs(self):
        bad = [
            "x=seqpdist({'ACGT','ACCT'},'Method','bogus');",
            "x=seqpdist({'ACGT','ACCT'},'Method',"
            "'alignment-score','ScoringMatrix','BLOSUM45');",
            "x=multialign({'ACDEFG','ACDFG'},"
            "'ScoringMatrix','PAM150');",
            "x=multialign({'ACDEFG','ACDFG'},"
            "'Weights','bogus');",
            "x=profalign(ones(3,4),ones(3,4));",
            "x=prune(seqlinkage([0.2 0.4 0.4]),[9]);",
            "x=getbyname(seqlinkage([0.2 0.4 0.4]),'[');",
            "[dn,ds]=dnds('ATGTTT','ATGTTC','Method','LWL');",
            "x=fastaread('https://example.invalid/x.fa');",
            "x=phytree([1 2],[0.1 0.2],{'A'});",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)

    # ---- pins: unverified exact MATLAB behaviour ----
    @unittest.expectedFailure
    def test_pin_matrix_levels(self):
        e = env("x=seqpdist({'ACDEFG','ACDFG'},'Method',"
                "'alignment-score','ScoringMatrix',"
                "'BLOSUM45','Alphabet','AA');")
        self.assertTrue(np.all(np.isfinite(e["x"])))

    @unittest.expectedFailure
    def test_pin_dnds_lwl_pbl(self):
        e = env("[dn,ds]=dnds('ATGTTTAAAGGGCCC',"
                "'ATGTTCAAAGGGCCC','Method','LWL');")
        self.assertTrue(np.isfinite(e["ds"][0, 0]))

    @unittest.expectedFailure
    def test_pin_http_url_input(self):
        e = env("x=fastaread('https://example.invalid/x.fa');")
        self.assertEqual(len(e["x"].data[0]), 1)

    @unittest.expectedFailure
    def test_pin_dot_method_syntax(self):
        e = env("t=seqlinkage([0.2 0.4 0.4]);"
                "s=t.get('NumLeaves');")
        self.assertEqual(e["s"][0, 0], 3)

    @unittest.expectedFailure
    def test_pin_multialign_documented_default(self):
        # MathWorks documented example alignment (BLOSUM
        # series / Gonnet guide defaults); house default
        # scoring is retained for the fuzz582 guard.
        e = env("ma=multialign({'CACGTAACATCTC',"
                "'ACGACGTAACATCTTCT',"
                "'AAACGTAACATCTCGC'});")
        self.assertEqual(
            cell_items(e["ma"]),
            ["CA--CGTAACATCT--C", "ACGACGTAACATCTTCT",
             "AA-ACGTAACATCTCGC"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
