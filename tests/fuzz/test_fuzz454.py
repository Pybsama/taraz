#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 454 Bioinformatics Toolbox core fuzz (Lane 2).

Differential fuzz (three seeds 454454, 2718, 42): 474 cases,
13,493 elements vs the documented MathWorks contract and
independent references in fuzz_454.py (integer orders, NCBI
genetic codes, BLOSUM50, NW/SW dynamic programming, pK charge
formula, residue compositions).  13,493 mismatched before (all
28 names absent), 0 after adding the 28 names in
ext_fuzz454.py.  base2int, int2base and seqalign are not
documented Bioinformatics functions and were rejected (exist
stays 0); the documented forms are nt2int/int2nt.  Alignment
cell-vs-char, absent documented neighbours, bare lookup
names, named scoring matrices beyond BLOSUM50/NUC44, and the
isoelectric PKVals file were catalogued D1-D5 in
fuzz454-fa.md.  Step 457 closed D2-D5 (compat457-fa.md);
D1 stays expectedFailure: the house has no multi-row char
matrix type, so alignment stays a 3x1 cell of rows.
"""
import os
import tempfile
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


NAMES = ("aa2int aa2nt dna2rna rna2dna int2aa int2nt nt2aa "
         "nt2int seqcomplement seqrcomplement seqreverse "
         "aacount basecount codoncount dimercount nmercount "
         "codonbias cpgisland seqwordcount aminolookup "
         "baselookup geneticcode revgeneticcode atomiccomp "
         "molweight isoelectric nwalign swalign").split()

NEIGHBOURS = ("oligoprop ntdensity blosum dayhoff gonnet "
              "nuc44 pam localalign seqconsensus seqprofile "
              "palindromes restrict cleave cleavelookup "
              "randseq seq2regexp seqmatch seqshoworfs "
              "proteinplot isotopicdist seqlogo seqdisp"
              ).split()


class TestNewNames454(unittest.TestCase):
    def test_exist_all_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += ("x=exist('base2int');y=exist('int2base');"
                "z=exist('seqalign');")
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))
        # rejected: not documented Bioinformatics functions
        self.assertEqual(
            [e[k][0, 0] for k in "xyz"], [0, 0, 0])

    def test_conversions(self):
        e = env("o1=aa2int('ARND');o2=nt2int('ACGTRY');"
                "a=seqcomplement('ATCG');"
                "b=seqrcomplement('ATCG');"
                "c=seqreverse('ATCG');"
                "d=dna2rna('ACGT');f=rna2dna('ACGU');"
                "g=int2aa([1 2 24 25]);h=int2nt([1 5 16]);")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[1, 2, 3, 4]])
        np.testing.assert_allclose(arr(e, "o2"),
                                   [[1, 2, 3, 4, 5, 6]])
        self.assertEqual(e["a"], "TAGC")
        self.assertEqual(e["b"], "CGAT")
        self.assertEqual(e["c"], "GCTA")
        self.assertEqual(e["d"], "ACGU")
        self.assertEqual(e["f"], "ACGT")
        self.assertEqual(e["g"], "AR*-")
        self.assertEqual(e["h"], "AR-")

    def test_translation_documented(self):
        e = env(
            "a=nt2aa('TTATGACGTTATTCTACTTTGATTGTGCGA');"
            "c=nt2aa('TTATGACGTTATTCTACTTTGATTGTGCGA',"
            "'Frame','all','GeneticCode',3);"
            "b=nt2aa('TTGATC');"
            "d=nt2aa('TTGATC','AlternativeStartCodons',"
            "false);"
            "g=geneticcode(1);r=revgeneticcode(1);"
            "o1=[strcmp(g.ATG,'M') strcmp(g.TAA,'*') "
            "numel(r.Ala) numel(r.END)];")
        self.assertEqual(e["a"], "L*RYSTLIVR")
        self.assertEqual(e["b"], "MI")
        self.assertEqual(e["d"], "LI")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[1, 1, 4, 3]])

    def test_aa2nt_roundtrip(self):
        e = env("n=aa2nt('MWKQAE*');"
                "o1=[length(n) strcmp(nt2aa(n,"
                "'AlternativeStartCodons',false),"
                "'MWKQAE*')];")
        np.testing.assert_allclose(arr(e, "o1"), [[21, 1]])

    def test_counts_documented(self):
        e = env(
            "b=basecount('TAGCTGGCCAAGCGAGCTTG');"
            "o1=[b.A b.C b.G b.T];"
            "b=basecount('ABCDGGCCAAGCGAGCTTG',"
            "'Ambiguous','individual');"
            "o2=[b.A b.C b.G b.T b.B b.D];"
            "o3=[seqwordcount('GCTATAACGTATATATAT','TATA') "
            "seqwordcount('GCTAGTAACGTATATATAAT','BART')];"
            "d=dimercount('TAG-TGGCCAAGCGAGCTTG');"
            "o4=[d.AA d.AG d.GC d.TG d.Others];"
            "[cs,ca]=codoncount('ATGGCTTAA');"
            "o5=[cs.ATG cs.GCT cs.TAA];o6=ca(1,4,3);")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[4, 5, 7, 4]])
        np.testing.assert_allclose(arr(e, "o2"),
                                   [[4, 5, 6, 2, 1, 1]])
        np.testing.assert_allclose(arr(e, "o3"), [[3, 2]])
        np.testing.assert_allclose(arr(e, "o4"),
                                   [[1, 3, 3, 2, 2]])
        np.testing.assert_allclose(arr(e, "o5"),
                                   [[1, 1, 1]])
        np.testing.assert_allclose(arr(e, "o6"), [[1]])

    def test_lookup(self):
        e = env("a=aminolookup('MWKQAEDIRDIYDF');"
                "b=aminolookup('MetTrpLys');"
                "c=aminolookup('Code','R');"
                "d=baselookup('Complement',"
                "'TAGCTGRCCAAGGCCAAGCGAGCTTN');")
        self.assertEqual(
            e["a"], "MetTrpLysGlnAlaGluAspIleArgAspIle"
                    "TyrAspPhe")
        self.assertEqual(e["b"], "MWK")
        self.assertEqual(e["c"], "Arg\tArginine\n\n")
        self.assertTrue(e["d"].startswith("ATCGACYGGT"))

    def test_protein(self):
        e = env("a=atomiccomp('A');"
                "o1=[a.C a.H a.N a.O a.S];"
                "o2=molweight('A');"
                "[p,c]=isoelectric('ARNDCQ','Charge',7.2);"
                "o3=[p c];")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[3, 7, 1, 2, 0]])
        self.assertAlmostEqual(arr(e, "o2")[0, 0], 89.09408,
                               places=4)
        self.assertAlmostEqual(arr(e, "o3")[0, 0], 6.1612,
                               places=3)

    def test_alignment_documented(self):
        e = env("o1=swalign('VSPAGMASGYD','IPGKASYD');"
                "[sc,al,st]=swalign('HEAGAWGHEE','PAWHEAE',"
                "'Scale',log(2));"
                "o2=[sc st(1) st(2)];"
                "a=al{1};b=al{2};c=al{3};")
        self.assertAlmostEqual(arr(e, "o1")[0, 0], 8.6667,
                               places=3)
        np.testing.assert_allclose(
            arr(e, "o2"), [[6.4694, 5, 2]], atol=1e-3)
        self.assertEqual(e["a"], "AWGHE")
        self.assertEqual(e["b"], "|| ||")
        self.assertEqual(e["c"], "AW-HE")

    def test_invalid_raises_evalerror(self):
        for src in ("o=aa2int('AR?D');",
                    "o=nt2aa('ACG','GeneticCode',7);",
                    "o=basecount('ACGJ');",
                    "o=nwalign('ARND','ARND','GapOpen',-1);",
                    "o=atomiccomp('ARX');"):
            with self.assertRaises(mr.EvalError) as cm:
                mr.run_source(src)
            self.assertNotIn("تعریف‌نشده", str(cm.exception))

    # ---- catalogued defects, pinned ----

    @unittest.expectedFailure
    def test_d1_alignment_char_matrix(self):
        # documented 3xN char; house returns 3x1 cell
        e = env("[sc,al]=swalign('HEAGAWGHEE','PAWHEAE',"
                "'Scale',log(2));o=size(al);")
        np.testing.assert_allclose(arr(e, "o"), [[3, 5]])

    def test_d2_documented_neighbours_absent(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEIGHBOURS))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0]
             for i in range(len(NEIGHBOURS))],
            [5] * len(NEIGHBOURS))

    def test_d3_bare_lookup_names(self):
        # bare names call the zero-argument form (step 457)
        out = mr.run_source("aminolookup").output
        self.assertTrue(any("Alanine" in str(x) for x in out))
        out = mr.run_source("baselookup").output
        self.assertTrue(out)
        mr.run_source("geneticcode")

    def test_d4_named_scoring_matrices(self):
        # documented PAM250 example, score 8
        e = env("o=swalign('HEAGAWGHEE','PAWHEAE',"
                "'ScoringMatrix','pam250','GapOpen',5);")
        self.assertAlmostEqual(arr(e, "o")[0, 0], 8.0,
                               places=6)

    def test_d5_isoelectric_pkvals_file(self):
        # Emboss .pK format file (step 457); a missing file
        # is a named error, as in MATLAB
        pk = ("N_term 7.5\nK 10.0\nR 12.0\nH 6.0\n"
              "D 4.5\nE 4.5\nC 8.0\nY 10.0\n"
              "C_term 3.0\n")
        fd, path = tempfile.mkstemp(suffix=".pK")
        try:
            with os.fdopen(fd, "w") as fh:
                fh.write(pk)
            e = env("[p,c]=isoelectric('ARNDCQ','PKVals',"
                    f"'{path}');o=p;")
            # independent Henderson-Hasselbalch root
            seq = "ARNDCQ"
            pos = [(7.5, 1), (10.0, seq.count("K")),
                   (12.0, seq.count("R")),
                   (6.0, seq.count("H"))]
            neg = [(4.5, seq.count("D")),
                   (4.5, seq.count("E")),
                   (8.0, seq.count("C")),
                   (10.0, seq.count("Y")), (3.0, 1)]

            def charge(p):
                return (sum(n / (1 + 10 ** (p - k))
                            for k, n in pos)
                        - sum(n / (1 + 10 ** (k - p))
                              for k, n in neg))

            lo, hi = 0.0, 14.0
            for _ in range(200):
                mid = (lo + hi) / 2
                if charge(mid) > 0:
                    lo = mid
                else:
                    hi = mid
            self.assertAlmostEqual(arr(e, "o")[0, 0],
                                   (lo + hi) / 2, places=6)
        finally:
            os.unlink(path)
        with self.assertRaises(mr.EvalError):
            mr.run_source("[p,c]=isoelectric('ARNDCQ',"
                          "'PKVals','no-such.pK');")


if __name__ == "__main__":
    unittest.main()
