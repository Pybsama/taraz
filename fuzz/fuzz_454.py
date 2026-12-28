#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 454 differential fuzzer: Bioinformatics Toolbox core (Lane 2).

Three seeds (454454, 2718, 42).  References are independent
implementations of the documented MathWorks contracts and the
standard tables they rest on (amino-acid / nucleotide integer
orders from aminolookup/baselookup, NCBI genetic-code tables,
BLOSUM50 in 1/3-bit units, Needleman-Wunsch / Smith-Waterman
dynamic programming, Henderson-Hasselbalch charge with the
documented pK values, residue atomic compositions).  Nothing
here calls the Taraz implementation under test; the Taraz side
is driven only through mr.run_source, with text/struct/cell
outputs encoded numerically (double(...), field vectors,
strcmp) so every element is one compared scalar.
"""
import itertools
import math
import sys

import numpy as np

import mr

SEEDS = (454454, 2718, 42)

AA = "ARNDCQEGHILKMFPSTWYVBZX*-"
AA20 = AA[:20]
NT = "ACGTRYKMWSBDHVN-"  # int order; U=4, X=15
BASES = "ACGT"
AMB = {"R": "AG", "Y": "CT", "K": "GT", "M": "AC", "S": "CG",
       "W": "AT", "B": "CGT", "D": "AGT", "H": "ACT",
       "V": "ACG", "N": "ACGT", "X": "ACGT"}
COMP = {"A": "T", "C": "G", "G": "C", "T": "A", "U": "A",
        "R": "Y", "Y": "R", "K": "M", "M": "K", "S": "S",
        "W": "W", "B": "V", "D": "H", "H": "D", "V": "B",
        "N": "N", "X": "N", "-": "-"}
ABBR = ("Ala Arg Asn Asp Cys Gln Glu Gly His Ile Leu Lys Met "
        "Phe Pro Ser Thr Trp Tyr Val Asx Glx Xaa END GAP").split()
AANAME = ["Alanine", "Arginine", "Asparagine", "Aspartic acid",
          "Cysteine", "Glutamine", "Glutamic acid", "Glycine",
          "Histidine", "Isoleucine", "Leucine", "Lysine",
          "Methionine", "Phenylalanine", "Proline", "Serine",
          "Threonine", "Tryptophan", "Tyrosine", "Valine",
          "Asparagine or Aspartic acid",
          "Glutamine or Glutamic acid", "Any amino acid",
          "Termination codon", "Gap of unknown length"]
NTNAME = {"A": "Adenine", "C": "Cytosine", "G": "Guanine",
          "T": "Thymine", "U": "Uracil", "R": "Purine",
          "Y": "Pyrimidine", "K": "Keto", "M": "Amino",
          "S": "Strong", "W": "Weak", "B": "Not A",
          "D": "Not C", "H": "Not G", "V": "Not T",
          "N": "Any nucleotide", "-": "Gap"}

# NCBI genetic codes: codon order Base1 T*16 C*16 A*16 G*16,
# Base2 (TTTTCCCCAAAAGGGG)*4, Base3 (TCAG)*16.
_B1 = "T" * 16 + "C" * 16 + "A" * 16 + "G" * 16
_B2 = "TTTTCCCCAAAAGGGG" * 4
_B3 = "TCAG" * 16
CODONS_NCBI = [a + b + c for a, b, c in zip(_B1, _B2, _B3)]
GCODES = {
    1: ("FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRR"
        "VVVVAAAADDEEGGGG",
        "---M------**--*----M---------------M------------"
        "----------------"),
    2: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIMMTTTTNNKKSS**"
        "VVVVAAAADDEEGGGG",
        "----------**--------------------MMMM----------**"
        "---M------------"),
    3: ("FFLLSSSSYY**CCWWTTTTPPPPHHQQRRRRIIMMTTTTNNKKSSRR"
        "VVVVAAAADDEEGGGG",
        "----------**----------------------MM-------------"
        "--M------------"),
    4: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRR"
        "VVVVAAAADDEEGGGG",
        "--MM------**-------M------------MMMM-------------"
        "--M------------"),
    5: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIMMTTTTNNKKSSSS"
        "VVVVAAAADDEEGGGG",
        "---M------**--------------------MMMM-------------"
        "--M------------"),
    6: ("FFLLSSSSYYQQCC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRR"
        "VVVVAAAADDEEGGGG",
        "--------------*--------------------M------------"
        "----------------"),
    9: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIIMTTTTNNNKSSSS"
        "VVVVAAAADDEEGGGG",
        "----------**-----------------------M-------------"
        "--M------------"),
    10: ("FFLLSSSSYY**CCCWLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRR"
         "VVVVAAAADDEEGGGG",
         "----------**-----------------------M------------"
         "----------------"),
    11: ("FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRR"
         "VVVVAAAADDEEGGGG",
         "---M------**--*----M------------MMMM-------------"
         "--M------------"),
    12: ("FFLLSSSSYY**CC*WLLLSPPPPHHQQRRRRIIIMTTTTNNKKSSRR"
         "VVVVAAAADDEEGGGG",
         "----------**--*----M---------------M------------"
         "----------------"),
    13: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIMMTTTTNNKKSSGG"
         "VVVVAAAADDEEGGGG",
         "---M------**----------------------MM-------------"
         "--M------------"),
    14: ("FFLLSSSSYYY*CCWWLLLLPPPPHHQQRRRRIIIMTTTTNNNKSSSS"
         "VVVVAAAADDEEGGGG",
         "-----------*-----------------------M------------"
         "----------------"),
    15: ("FFLLSSSSYY*QCC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRR"
         "VVVVAAAADDEEGGGG",
         "----------*---*--------------------M------------"
         "----------------"),
    16: ("FFLLSSSSYY*LCC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRR"
         "VVVVAAAADDEEGGGG",
         "----------*---*--------------------M------------"
         "----------------"),
    21: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIMMTTTTNNNKSSSS"
         "VVVVAAAADDEEGGGG",
         "----------**-----------------------M-------------"
         "--M------------"),
    22: ("FFLLSS*SYY*LCC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRR"
         "VVVVAAAADDEEGGGG",
         "------*---*---*--------------------M------------"
         "----------------"),
    23: ("FF*LSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRR"
         "VVVVAAAADDEEGGGG",
         "--*-------**--*-----------------M--M-------------"
         "--M------------"),
}


def code_map(num):
    aas, starts = GCODES[num]
    return {c: a for c, a in zip(CODONS_NCBI, aas)}, \
        {c for c, s in zip(CODONS_NCBI, starts) if s == "M"}


def translate(seq, code=1, frame=1, alt=True):
    cmap, starts = code_map(code)
    s = seq.upper().replace("U", "T")[frame - 1:]
    out = []
    for i in range(0, len(s) - 2, 3):
        cod = s[i:i + 3]
        if cod == "---":
            out.append("-")
            continue
        opts = [cmap["".join(p)] for p in itertools.product(
            *[AMB.get(ch, ch) for ch in cod])]
        aa = opts[0] if len(set(opts)) == 1 else "X"
        if i == 0 and alt and cod in starts:
            aa = "M"
        out.append(aa)
    return "".join(out)


# BLOSUM50, order ARNDCQEGHILKMFPSTWYVBZX*, 1/3-bit units.
BLOSUM50 = np.array([
    [5, -2, -1, -2, -1, -1, -1, 0, -2, -1, -2, -1, -1, -3, -1, 1, 0, -3, -2, 0, -2, -1, -1, -5],
    [-2, 7, -1, -2, -4, 1, 0, -3, 0, -4, -3, 3, -2, -3, -3, -1, -1, -3, -1, -3, -1, 0, -1, -5],
    [-1, -1, 7, 2, -2, 0, 0, 0, 1, -3, -4, 0, -2, -4, -2, 1, 0, -4, -2, -3, 4, 0, -1, -5],
    [-2, -2, 2, 8, -4, 0, 2, -1, -1, -4, -4, -1, -4, -5, -1, 0, -1, -5, -3, -4, 5, 1, -1, -5],
    [-1, -4, -2, -4, 13, -3, -3, -3, -3, -2, -2, -3, -2, -2, -4, -1, -1, -5, -3, -1, -3, -3, -2, -5],
    [-1, 1, 0, 0, -3, 7, 2, -2, 1, -3, -2, 2, 0, -4, -1, 0, -1, -1, -1, -3, 0, 4, -1, -5],
    [-1, 0, 0, 2, -3, 2, 6, -3, 0, -4, -3, 1, -2, -3, -1, -1, -1, -3, -2, -3, 1, 5, -1, -5],
    [0, -3, 0, -1, -3, -2, -3, 8, -2, -4, -4, -2, -3, -4, -2, 0, -2, -3, -3, -4, -1, -2, -2, -5],
    [-2, 0, 1, -1, -3, 1, 0, -2, 10, -4, -3, 0, -1, -1, -2, -1, -2, -3, 2, -4, 0, 0, -1, -5],
    [-1, -4, -3, -4, -2, -3, -4, -4, -4, 5, 2, -3, 2, 0, -3, -3, -1, -3, -1, 4, -4, -3, -1, -5],
    [-2, -3, -4, -4, -2, -2, -3, -4, -3, 2, 5, -3, 3, 1, -4, -3, -1, -2, -1, 1, -4, -3, -1, -5],
    [-1, 3, 0, -1, -3, 2, 1, -2, 0, -3, -3, 6, -2, -4, -1, 0, -1, -3, -2, -3, 0, 1, -1, -5],
    [-1, -2, -2, -4, -2, 0, -2, -3, -1, 2, 3, -2, 7, 0, -3, -2, -1, -1, 0, 1, -3, -1, -1, -5],
    [-3, -3, -4, -5, -2, -4, -3, -4, -1, 0, 1, -4, 0, 8, -4, -3, -2, 1, 4, -1, -4, -4, -2, -5],
    [-1, -3, -2, -1, -4, -1, -1, -2, -2, -3, -4, -1, -3, -4, 10, -1, -1, -4, -3, -3, -2, -1, -2, -5],
    [1, -1, 1, 0, -1, 0, -1, 0, -1, -3, -3, 0, -2, -3, -1, 5, 2, -4, -2, -2, 0, 0, -1, -5],
    [0, -1, 0, -1, -1, -1, -1, -2, -2, -1, -1, -1, -1, -2, -1, 2, 5, -3, -2, 0, 0, -1, 0, -5],
    [-3, -3, -4, -5, -5, -1, -3, -3, -3, -3, -2, -3, -1, 1, -4, -4, -3, 15, 2, -3, -5, -2, -3, -5],
    [-2, -1, -2, -3, -3, -1, -2, -3, 2, -1, -1, -2, 0, 4, -3, -2, -2, 2, 8, -1, -3, -2, -1, -5],
    [0, -3, -3, -4, -1, -3, -3, -4, -4, 4, 1, -3, 1, -1, -3, -2, 0, -3, -1, 5, -4, -3, -1, -5],
    [-2, -1, 4, 5, -3, 0, 1, -1, 0, -4, -4, 0, -3, -4, -2, 0, 0, -5, -3, -4, 5, 2, -1, -5],
    [-1, 0, 0, 1, -3, 4, 5, -2, 0, -3, -3, 1, -1, -4, -1, 0, -1, -2, -2, -3, 2, 5, -1, -5],
    [-1, -1, -1, -1, -2, -1, -1, -2, -1, -1, -1, -1, -1, -2, -2, -1, 0, -3, -1, -1, -1, -1, -1, -5],
    [-5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, 1],
], float)

# free amino-acid atomic compositions (C,H,N,O,S)
FORMULA = {
    "A": (3, 7, 1, 2, 0), "R": (6, 14, 4, 2, 0),
    "N": (4, 8, 2, 3, 0), "D": (4, 7, 1, 4, 0),
    "C": (3, 7, 1, 2, 1), "Q": (5, 10, 2, 3, 0),
    "E": (5, 9, 1, 4, 0), "G": (2, 5, 1, 2, 0),
    "H": (6, 9, 3, 2, 0), "I": (6, 13, 1, 2, 0),
    "L": (6, 13, 1, 2, 0), "K": (6, 14, 2, 2, 0),
    "M": (5, 11, 1, 2, 1), "F": (9, 11, 1, 2, 0),
    "P": (5, 9, 1, 2, 0), "S": (3, 7, 1, 3, 0),
    "T": (4, 9, 1, 3, 0), "W": (11, 12, 2, 2, 0),
    "Y": (9, 11, 1, 3, 0), "V": (5, 11, 1, 2, 0),
}
ATOMW = np.array([12.011, 1.00794, 14.0067, 15.9994, 32.065])


def atomic_ref(seq):
    tot = np.zeros(5)
    for ch in seq:
        tot += FORMULA[ch]
    tot -= (len(seq) - 1) * np.array([0, 2, 0, 1, 0], float)
    return tot


def charge_ref(seq, ph):
    pos = [(8.6, 1), (10.8, seq.count("K")),
           (12.5, seq.count("R")), (6.5, seq.count("H"))]
    neg = [(3.9, seq.count("D")), (4.1, seq.count("E")),
           (8.5, seq.count("C")), (10.1, seq.count("Y")),
           (3.6, 1)]
    return (sum(n / (1 + 10 ** (ph - pk)) for pk, n in pos)
            - sum(n / (1 + 10 ** (pk - ph)) for pk, n in neg))


def pi_ref(seq):
    lo, hi = 0.0, 14.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if charge_ref(seq, mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def align_ref(s1, s2, score, gap_open, gap_ext=None,
              local=False, glocal=False):
    """Gotoh DP; tie preference diagonal > gap-in-s2 > gap-in-s1.
    Returns (score, row1, symbols, row3, start1, start2)."""
    n, m = len(s1), len(s2)
    ext = gap_open if gap_ext is None else gap_ext
    NEG = -1e18
    M = np.full((n + 1, m + 1), NEG)
    X = np.full((n + 1, m + 1), NEG)   # consume s1, gap in s2
    Y = np.full((n + 1, m + 1), NEG)   # consume s2, gap in s1
    M[0, 0] = 0.0
    if local or glocal:
        M[0, :] = 0.0
        M[:, 0] = 0.0
    else:
        for i in range(1, n + 1):
            X[i, 0] = -(gap_open + (i - 1) * ext)
            M[i, 0] = X[i, 0]
        for j in range(1, m + 1):
            Y[0, j] = -(gap_open + (j - 1) * ext)
            M[0, j] = Y[0, j]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            X[i, j] = max(M[i - 1, j] - gap_open,
                          X[i - 1, j] - ext)
            Y[i, j] = max(M[i, j - 1] - gap_open,
                          Y[i, j - 1] - ext)
            M[i, j] = max(M[i - 1, j - 1]
                          + score(s1[i - 1], s2[j - 1]),
                          X[i, j], Y[i, j])
            if local:
                M[i, j] = max(M[i, j], 0.0)
    if local:
        i, j = np.unravel_index(np.argmax(M), M.shape)
        best = M[i, j]
    elif glocal:
        cand = [(M[n, j], n, j) for j in range(m + 1)] + \
               [(M[i, m], i, m) for i in range(n)]
        best, i, j = max(cand, key=lambda t: t[0])
    else:
        i, j, best = n, m, M[n, m]
    r1, r3 = [], []
    while (i > 0 or j > 0):
        if local and M[i, j] == 0:
            break
        if glocal and (i == 0 or j == 0):
            break
        if i > 0 and j > 0 and M[i, j] == M[i - 1, j - 1] \
                + score(s1[i - 1], s2[j - 1]):
            r1.append(s1[i - 1]); r3.append(s2[j - 1])
            i -= 1; j -= 1
        elif i > 0 and M[i, j] == X[i, j]:
            # walk the X run back to its opening
            while True:
                r1.append(s1[i - 1]); r3.append("-")
                if X[i, j] == M[i - 1, j] - gap_open:
                    i -= 1
                    break
                i -= 1
        elif j > 0 and M[i, j] == Y[i, j]:
            while True:
                r1.append("-"); r3.append(s2[j - 1])
                if Y[i, j] == M[i, j - 1] - gap_open:
                    j -= 1
                    break
                j -= 1
        else:
            break
    r1 = "".join(reversed(r1))
    r3 = "".join(reversed(r3))
    sym = "".join(
        "|" if a == b else
        ":" if a != "-" and b != "-" and score(a, b) >= 0
        else " " for a, b in zip(r1, r3))
    return best, r1, sym, r3, i + 1, j + 1


def codes(s):
    return np.array([[ord(c) for c in s]], float) \
        if s else np.zeros((1, 0))


def row(a):
    return "[" + " ".join(repr(float(v)) for v in a) + "]"


class Runner:
    def __init__(self):
        self.sections = {}

    def add(self, section, src, expected, tol=1e-8, atol=1e-10):
        st = self.sections.setdefault(section, [0, 0, 0])
        st[0] += 1
        if expected == "error":
            st[1] += 1
            try:
                mr.run_source(src)
                st[2] += 1
            except mr.EvalError as e:
                if "تعریف‌نشده" in str(e):
                    st[2] += 1
            except Exception:
                st[2] += 1
            return
        elems = sum(int(np.asarray(e).size) for e in expected)
        st[1] += elems
        try:
            env = mr.run_source(src).env
        except Exception:
            st[2] += elems
            return
        for i, exp in enumerate(expected):
            exp = np.asarray(exp, dtype=float)
            got = env.get(f"o{i + 1}")
            if got is None:
                st[2] += exp.size
                continue
            got = np.asarray(got, dtype=float)
            if got.shape != exp.shape:
                st[2] += exp.size
                continue
            bad = ~np.isclose(got, exp, rtol=tol, atol=atol,
                              equal_nan=True)
            if bad.any() and getattr(self, "shown", 0) < 8:
                self.shown = getattr(self, "shown", 0) + 1
                idx = np.argwhere(bad)[:4]
                print("MISMATCH", section, "o", i + 1,
                      [(tuple(j), float(got[tuple(j)]),
                        float(exp[tuple(j)])) for j in idx],
                      src[:200])
            st[2] += int(bad.sum())

    def report(self):
        tot = [0, 0, 0]
        for name in sorted(self.sections):
            c, e, m = self.sections[name]
            print(f"{name:16s} cases={c:4d} elems={e:6d} "
                  f"mismatch={m:6d}")
            tot[0] += c; tot[1] += e; tot[2] += m
        print(f"{'TOTAL':16s} cases={tot[0]:4d} "
              f"elems={tot[1]:6d} mismatch={tot[2]:6d}")
        return tot


def rand_seq(rng, alphabet, lo=4, hi=40):
    n = int(rng.integers(lo, hi))
    return "".join(rng.choice(list(alphabet), size=n))


def run():
    R = Runner()
    for seed in SEEDS:
        rng = np.random.default_rng(seed)

        # ---- conversions ----
        for _ in range(8):
            nt = rand_seq(rng, "ACGTURYKMSWBDHVN-")
            aa = rand_seq(rng, AA)
            dna = rand_seq(rng, "ACGT")
            rna = dna.replace("T", "U")
            comp = "".join(COMP[c] for c in nt)
            if "U" in nt:
                comp = comp.replace("T", "U") \
                    if False else comp
            # pinned: A complements to U iff U present, else T
            comp = "".join(
                ("U" if c == "A" and "U" in nt else COMP[c])
                for c in nt)
            src = (
                f"o1=nt2int('{nt}');"
                f"o2=double(int2nt(o1));"
                f"o3=aa2int('{aa}');"
                f"o4=double(int2aa(o3));"
                f"o5=double(seqcomplement('{nt}'));"
                f"o6=double(seqrcomplement('{nt}'));"
                f"o7=double(seqreverse('{nt}'));"
                f"o8=double(dna2rna('{dna}'));"
                f"o9=double(rna2dna('{rna}'));")
            nt_back = nt.replace("U", "T").replace("X", "N")
            R.add("convert", src, [
                np.array([[4 if c == "U" else
                           NT.index(c) + 1
                           for c in nt]], float),
                codes(nt_back),
                np.array([[AA.index(c) + 1 for c in aa]],
                         float),
                codes(aa), codes(comp),
                codes(comp[::-1]), codes(nt[::-1]),
                codes(rna), codes(dna)])
        # struct / integer-vector input forms
        nt = rand_seq(rng, "ACGT", 6, 20)
        src = (f"s=struct('Sequence','{nt}');"
               f"o1=double(seqcomplement(s));"
               f"o2=seqcomplement(nt2int('{nt}'));"
               f"o3=double(seqreverse(s));"
               f"o4=nt2int(s);")
        comp = "".join(COMP[c] for c in nt)
        R.add("convert", src, [
            codes(comp),
            np.array([[NT.index(c) + 1 for c in comp]],
                     float),
            codes(nt[::-1]),
            np.array([[NT.index(c) + 1 for c in nt]], float)])
        # aa2int Unknown option
        R.add("convert",
              "o1=aa2int('AR?D','Unknown',23);"
              "o2=aa2int('AR?D','Unknown','X');",
              [np.array([[1, 2, 23, 4]], float)] * 2)

        # ---- translation ----
        for _ in range(8):
            nt = rand_seq(rng, "ACGT", 12, 60)
            code = int(rng.choice(list(GCODES)))
            frame = int(rng.integers(1, 4))
            alt = bool(rng.integers(0, 2))
            exp = translate(nt, code, frame, alt)
            src = (f"o1=double(nt2aa('{nt}','GeneticCode',"
                   f"{code},'Frame',{frame},"
                   f"'AlternativeStartCodons',"
                   f"{'true' if alt else 'false'}));")
            R.add("translate", src, [codes(exp)])
            # all frames, standard code
            src = (f"c=nt2aa('{nt}','Frame','all');"
                   f"o1=double(c{{1}});o2=double(c{{2}});"
                   f"o3=double(c{{3}});o4=size(c);")
            R.add("translate", src, [
                codes(translate(nt, 1, 1, True)),
                codes(translate(nt, 1, 2, True)),
                codes(translate(nt, 1, 3, True)),
                np.array([[3, 1]], float)])
        # documented examples
        R.add("translate",
              "o1=double(nt2aa("
              "'TTATGACGTTATTCTACTTTGATTGTGCGA'));",
              [codes("L*RYSTLIVR")])
        R.add("translate",
              "c=nt2aa('TTATGACGTTATTCTACTTTGATTGTGCGA',"
              "'Frame','all','GeneticCode',3);"
              "o1=double(c{1});o2=double(c{2});"
              "o3=double(c{3});",
              [codes("LWRYSTLIVR"), codes("YDVITTWLC"),
               codes("MTLFYFDCA")])
        R.add("translate",
              "o1=double(nt2aa('TTGATC'));"
              "o2=double(nt2aa('TTGATC',"
              "'AlternativeStartCodons',false));"
              "o3=double(nt2aa('ACT---TGA'));",
              [codes("MI"), codes("LI"), codes("T-*")])
        # ambiguous codons resolve or X; error flag
        R.add("translate",
              "o1=double(nt2aa('GGNAAN'));",
              [codes("GX")])
        # aa2nt: random codon choice -> length + round trip
        for _ in range(6):
            aa = rand_seq(rng, AA20 + "*", 3, 20)
            code = int(rng.choice([1, 2, 11]))
            src = (f"n=aa2nt('{aa}','GeneticCode',{code});"
                   f"o1=[length(n) strcmp(nt2aa(n,"
                   f"'GeneticCode',{code},"
                   f"'AlternativeStartCodons',false),"
                   f"'{aa}')];"
                   f"o2=double(aa2nt('A-','Alphabet','RNA'))"
                   f"(4:6);")
            R.add("translate", src, [
                np.array([[3 * len(aa), 1]], float),
                codes("---")])
        # geneticcode / revgeneticcode pinned shapes
        for code in (1, 2, 6):
            cmap, _ = code_map(code)
            codons = sorted(cmap)
            src = f"g=geneticcode({code});o1=[" + " ".join(
                f"double(g.{c})" for c in codons) + "];"
            R.add("translate", src, [np.array(
                [[ord(cmap[c]) for c in codons]], float)])
            src = (f"r=revgeneticcode({code});"
                   f"o1=[numel(r.Ala) numel(r.END) "
                   f"strcmp(r.Ala{{1}},'GCA') "
                   f"strcmp(r.Met{{end}},'ATG')];")
            n_ala = sum(1 for c in codons if cmap[c] == "A")
            n_end = sum(1 for c in codons if cmap[c] == "*")
            R.add("translate", src, [np.array(
                [[n_ala, n_end, 1, 1]], float)])

        # ---- counts ----
        for _ in range(6):
            nt = rand_seq(rng, "ACGTURYKMSWBDHVN-", 10, 60)
            plain = nt.replace("U", "T")
            base = [plain.count(b) for b in BASES]
            amb = [c for c in nt if c in AMB and c != "X"]
            gaps = nt.count("-")
            pror = list(map(float, base))
            for c in amb:
                for b in AMB[c]:
                    pror[BASES.index(b)] += 1 / len(AMB[c])
            indiv = [nt.count(c) for c in "RYKMSWBDHVN"]
            src = (
                f"b=basecount('{nt}');"
                f"o1=[b.A b.C b.G b.T];"
                f"b=basecount('{nt}','Ambiguous','bundle',"
                f"'Gaps',true);"
                f"o2=[b.A b.C b.G b.T b.Ambiguous b.Gaps];"
                f"b=basecount('{nt}','Ambiguous','prorate');"
                f"o3=[b.A b.C b.G b.T];"
                f"b=basecount('{nt}','Ambiguous',"
                f"'individual');"
                f"o4=[b.R b.Y b.K b.M b.S b.W b.B b.D b.H "
                f"b.V b.N];")
            R.add("counts", src, [
                np.array([base], float),
                np.array([base + [len(amb), gaps]], float),
                np.array([pror], float),
                np.array([indiv], float)])
            aa = rand_seq(rng, AA, 10, 60)
            cnt = [aa.count(c) for c in AA20]
            pror_aa = list(map(float, cnt))
            for c in aa:
                if c == "B":
                    pror_aa[AA20.index("N")] += 0.5
                    pror_aa[AA20.index("D")] += 0.5
                elif c == "Z":
                    pror_aa[AA20.index("Q")] += 0.5
                    pror_aa[AA20.index("E")] += 0.5
                elif c == "X":
                    pror_aa = [v + 1 / 20 for v in pror_aa]
            fields = " ".join(f"a.{c}" for c in AA20)
            src = (f"a=aacount('{aa}');o1=[{fields}];"
                   f"a=aacount('{aa}','Ambiguous','bundle',"
                   f"'Gaps',true);"
                   f"o2=[a.Ambiguous a.Gaps];"
                   f"a=aacount('{aa}','Ambiguous','prorate');"
                   f"o3=[{fields}];")
            R.add("counts", src, [
                np.array([cnt], float),
                np.array([[aa.count("B") + aa.count("Z")
                           + aa.count("X"), aa.count("-")]],
                         float),
                np.array([pror_aa], float)])
            # dimercount
            dimers = [a + b for a in BASES for b in BASES]
            dc = [plain.count(d) if False else
                  sum(1 for i in range(len(plain) - 1)
                      if plain[i:i + 2] == d) for d in dimers]
            others = sum(1 for i in range(len(plain) - 1)
                          if plain[i:i + 2] not in dimers)
            src = ("d=dimercount('" + nt + "');o1=["
                   + " ".join(f"d.{d}" for d in dimers)
                   + " d.Others];")
            R.add("counts", src,
                  [np.array([dc + [others]], float)])
        # documented examples
        R.add("counts",
              "b=basecount('TAGCTGGCCAAGCGAGCTTG');"
              "o1=[b.A b.C b.G b.T];"
              "b=basecount('ABCDGGCCAAGCGAGCTTG',"
              "'Ambiguous','individual');"
              "o2=[b.A b.C b.G b.T b.B b.D];",
              [np.array([[4, 5, 7, 4]], float),
               np.array([[4, 5, 6, 2, 1, 1]], float)])
        # codoncount + codonbias
        for _ in range(6):
            nt = rand_seq(rng, "ACGT", 30, 90)
            frame = int(rng.integers(1, 4))
            rev = bool(rng.integers(0, 2))
            s = nt
            if rev:
                s = "".join(COMP[c] for c in nt)[::-1]
            s = s[frame - 1:]
            codons = [s[i:i + 3]
                      for i in range(0, len(s) - 2, 3)]
            allc = ["".join(p) for p in
                    itertools.product(BASES, repeat=3)]
            cc = [codons.count(c) for c in allc]
            arr = np.zeros((4, 4, 4))
            for c in codons:
                arr[BASES.index(c[0]), BASES.index(c[1]),
                    BASES.index(c[2])] += 1
            src = (f"[cs,ca]=codoncount('{nt}','Frame',"
                   f"{frame},'Reverse',"
                   f"{'true' if rev else 'false'});"
                   f"o1=[" + " ".join(f"cs.{c}" for c in allc)
                   + "];o2=ca(:,:,1);o3=ca(:,:,4);")
            R.add("counts", src, [np.array([cc], float),
                                  arr[:, :, 0], arr[:, :, 3]])
            # codonbias: Ala and Leu codon percentages
            cmap, _ = code_map(1)
            bias = {}
            for target in "AL":
                mine = [c for c in allc if cmap[c] == target]
                tot = sum(codons.count(c) for c in mine)
                bias[target] = [
                    100 * codons.count(c) / tot if tot else 0
                    for c in mine]
            src = (f"cb=codonbias('{nt}','Frame',{frame},"
                   f"'Reverse',{'true' if rev else 'false'});"
                   f"o1=cb.Ala.Freq';o2=cb.Leu.Freq';"
                   f"o3=[strcmp(cb.Ala.Codon{{1}},'GCA') "
                   f"numel(cb.Ala.Codon)];")
            R.add("counts", src, [
                np.array([bias["A"]], float),
                np.array([bias["L"]], float),
                np.array([[1, 4]], float)])
        # nmercount pinned: observed, lexicographic, counts
        for _ in range(6):
            nt = rand_seq(rng, "ACGT", 10, 40)
            k = int(rng.integers(2, 5))
            words = sorted({nt[i:i + k]
                            for i in range(len(nt) - k + 1)})
            cnts = [sum(1 for i in range(len(nt) - k + 1)
                        if nt[i:i + k] == w) for w in words]
            src = (f"t=nmercount('{nt}',{k});"
                   f"o1=size(t);"
                   f"o2=cell2mat(t(:,2))';"
                   f"o3=[strcmp(t{{1,1}},'{words[0]}') "
                   f"strcmp(t{{end,1}},'{words[-1]}')];")
            R.add("counts", src, [
                np.array([[len(words), 2]], float),
                np.array([cnts], float),
                np.array([[1, 1]], float)])
        # seqwordcount documented + random
        R.add("counts",
              "o1=[seqwordcount('GCTATAACGTATATATAT','TATA') "
              "seqwordcount('GCTAGTAACGTATATATAAT','BART')];",
              [np.array([[3, 2]], float)])
        for _ in range(6):
            nt = rand_seq(rng, "ACGT", 10, 50)
            word = rand_seq(rng, "ACGTRYKMWSBDHVN", 2, 5)
            cnt, i = 0, 0
            while i + len(word) <= len(nt):
                if all(nt[i + j] in AMB.get(word[j], word[j])
                       for j in range(len(word))):
                    cnt += 1
                    i += len(word)
                else:
                    i += 1
            R.add("counts",
                  f"o1=seqwordcount('{nt}','{word}');",
                  [np.array([[cnt]], float)])
        # cpgisland synthetic: GC-rich block in AT sea
        for _ in range(3):
            block = "".join(rng.choice(list("CG"), size=300))
            seq = "AT" * 150 + block + "AT" * 150
            win, isl = 100, 200
            marked = np.zeros(len(seq), bool)
            for i in range(len(seq) - win + 1):
                w = seq[i:i + win]
                nc, ng = w.count("C"), w.count("G")
                cpg = w.count("CG")
                if (nc + ng) / win > 0.5 and nc and ng and \
                        cpg * win / (nc * ng) > 0.6:
                    marked[i:i + win] = True
            runs, i = [], 0
            while i < len(seq):
                if marked[i]:
                    j = i
                    while j < len(seq) and marked[j]:
                        j += 1
                    if j - i >= isl:
                        runs.append((i + 1, j))
                    i = j
                else:
                    i += 1
            src = (f"c=cpgisland('{seq}');"
                   f"o1=[c.Starts c.Stops];")
            exp = np.array([[v for r in runs for v in r]],
                           float) if runs else \
                np.zeros((1, 0))
            R.add("counts", src, [exp])

        # ---- lookup ----
        aa = rand_seq(rng, AA20, 3, 15)
        three = "".join(ABBR[AA.index(c)] for c in aa)
        src = (f"o1=double(aminolookup('{aa}'));"
               f"o2=double(aminolookup('{three}'));"
               f"o3=double(aminolookup('Code','R'));"
               f"o4=double(aminolookup('Integer',1));"
               f"o5=double(aminolookup('Abbreviation',"
               f"'asn'));"
               f"o6=double(aminolookup('Name','proline'));")
        R.add("lookup", src, [
            codes(three), codes(aa),
            codes("Arg\tArginine\n\n"),
            codes("A\tAla\tAlanine\n\n"),
            codes("N\tAsparagine\n\n"),
            codes("P\tPro\n\n")])
        nt = rand_seq(rng, "ACGTURYKMSWBDHVN-", 6, 25)
        comp = "".join(
            ("U" if c == "A" and "U" in nt else COMP[c])
            for c in nt)
        src = (f"o1=double(baselookup('Complement','{nt}'));"
               f"o2=double(baselookup('Code','R'));"
               f"o3=double(baselookup('Integer',2));"
               f"o4=double(baselookup('Name','guanine'));")
        R.add("lookup", src, [
            codes(comp), codes("Purine\tY\n\n"),
            codes("C\tCytosine\tG\n\n"),
            codes("G\tC\n\n")])
        R.add("lookup",
              "o1=double(aminolookup('MWKQAEDIRDIYDF'));",
              [codes("MetTrpLysGlnAlaGluAspIleArgAspIle"
                     "TyrAspPhe")])

        # ---- protein properties ----
        for _ in range(6):
            aa = rand_seq(rng, AA20, 3, 60)
            comp = atomic_ref(aa)
            mw = float(comp @ ATOMW)
            ph = float(rng.uniform(2, 12))
            src = (f"a=atomiccomp('{aa}');"
                   f"o1=[a.C a.H a.N a.O a.S];"
                   f"o2=molweight('{aa}');"
                   f"[pi_,ch]=isoelectric('{aa}','Charge',"
                   f"{ph!r});o3=[pi_ ch];")
            R.add("protein", src, [
                comp.reshape(1, -1), np.array([[mw]]),
                np.array([[pi_ref(aa),
                           charge_ref(aa, ph)]])],
                tol=1e-9, atol=1e-9)

        # ---- alignment ----
        def aa_score(a, b):
            return BLOSUM50[AA.index(a), AA.index(b)]

        for _ in range(6):
            s1 = rand_seq(rng, AA20, 5, 18)
            s2 = rand_seq(rng, AA20, 5, 18)
            go = float(rng.choice([5, 8, 11]))
            ext = float(rng.choice([1, 2])) \
                if rng.integers(0, 2) else None
            for fn, local in (("nwalign", False),
                              ("swalign", True)):
                sc, r1, sym, r3, st1, st2 = align_ref(
                    s1, s2, aa_score, go, ext, local)
                opts = f"'GapOpen',{go}"
                if ext is not None:
                    opts += f",'ExtendGap',{ext}"
                src = (f"[sc,al,st]={fn}('{s1}','{s2}',"
                       f"{opts});"
                       f"o1=[sc st(1) st(2) length(al{{1}})];"
                       f"o2=double(al{{1}});"
                       f"o3=double(al{{2}});"
                       f"o4=double(al{{3}});")
                R.add("align", src, [
                    np.array([[sc / 3, st1, st2, len(r1)]]),
                    codes(r1), codes(sym), codes(r3)],
                    tol=1e-9)
            # glocal
            sc, r1, sym, r3, st1, st2 = align_ref(
                s1, s2, aa_score, 8, None, glocal=True)
            src = (f"[sc,al,st]=nwalign('{s1}','{s2}',"
                   f"'Glocal',true);"
                   f"o1=[sc st(1) st(2)];o2=double(al{{1}});"
                   f"o3=double(al{{3}});")
            R.add("align", src, [
                np.array([[sc / 3, st1, st2]]),
                codes(r1), codes(r3)], tol=1e-9)
            # custom NT matrix, Scale
            n1 = rand_seq(rng, "ACGT", 5, 16)
            n2 = rand_seq(rng, "ACGT", 5, 16)
            mat = np.array([[2, -1, -1, -1], [-1, 2, -1, -1],
                            [-1, -1, 2, -1], [-1, -1, -1, 2]],
                           float)
            def nt_score(a, b, mat=mat):
                return mat[BASES.index(a), BASES.index(b)]
            sc, r1, sym, r3, st1, st2 = align_ref(
                n1, n2, nt_score, 3, 1)
            msrc = "[2 -1 -1 -1;-1 2 -1 -1;-1 -1 2 -1;" \
                   "-1 -1 -1 2]"
            src = (f"[sc,al,st]=nwalign('{n1}','{n2}',"
                   f"'Alphabet','NT','ScoringMatrix',{msrc},"
                   f"'GapOpen',3,'ExtendGap',1,'Scale',2);"
                   f"o1=[sc st(1) st(2)];o2=double(al{{1}});"
                   f"o3=double(al{{2}});o4=double(al{{3}});")
            R.add("align", src, [
                np.array([[2 * sc, st1, st2]]),
                codes(r1), codes(sym), codes(r3)])
        # documented examples
        R.add("align",
              "o1=swalign('VSPAGMASGYD','IPGKASYD');",
              [np.array([[8.6666666667]])], tol=1e-6)
        R.add("align",
              "[sc,al,st]=swalign('HEAGAWGHEE','PAWHEAE',"
              "'Scale',log(2));"
              "o1=[sc st(1) st(2)];o2=double(al{1});"
              "o3=double(al{2});o4=double(al{3});",
              [np.array([[6.4694, 5, 2]]), codes("AWGHE"),
               codes("|| ||"), codes("AW-HE")], tol=1e-4)

        # ---- invalid inputs ----
        bad = [
            "o1=aa2int('AR?D');",
            "o1=aa2int([1 99]);",
            "o1=int2aa(26);",
            "o1=int2nt(0);",
            "o1=nt2int('ACGJ');",
            "o1=dna2rna('ACGU');",
            "o1=rna2dna('ACGT');",
            "o1=seqcomplement('ACGJ');",
            "o1=nt2aa('ACG','Frame',4);",
            "o1=nt2aa('ACG','GeneticCode',7);",
            "o1=nt2aa('AC-ACG');",
            "o1=aa2nt('AR?');",
            "o1=aa2nt('AR','Alphabet','XX');",
            "o1=basecount('ACGJ');",
            "o1=basecount('ACG','Ambiguous','bogus');",
            "o1=aacount('AR?');",
            "o1=codoncount('ACG','Frame',0);",
            "o1=nmercount('ACGT',0);",
            "o1=nmercount('ACGT',9);",
            "o1=seqwordcount('ACGT','');",
            "o1=cpgisland('ACGT','Window',0);",
            "o1=cpgisland('ACGT','CGThreshold',2);",
            "o1=aminolookup('Code','?');",
            "o1=aminolookup('Integer',99);",
            "o1=baselookup('Code','J');",
            "o1=geneticcode(7);",
            "o1=atomiccomp('ARX');",
            "o1=molweight('AR-');",
            "o1=isoelectric('AR','Charge',99);",
            "o1=nwalign('ARND','ARND','GapOpen',-1);",
            "o1=nwalign('ARND','ARND','Alphabet','XX');",
            "o1=swalign('ARND','ARND','ScoringMatrix',"
            "'PAM250');",
            "o1=nwalign('AR?D','ARND');",
            "o1=seqreverse(42.5);",
        ]
        for src in bad:
            R.add("invalid", src, "error")

    return R.report()


if __name__ == "__main__":
    tot = run()
    sys.exit(0 if tot[2] == 0 else 1)
