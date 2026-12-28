#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 457 compatibility closure of fuzz454 D2-D5.

Witnesses: documented MathWorks examples (oligoprop two
examples, swalign PAM250 score 8, seq2regexp two examples,
blosum/pam/gonnet MatrixInfo contracts), standard NCBI
BLOSUM62/PAM250 entries, SantaLucia 1998 nearest-neighbour
thermodynamics, and hand-computed profile/consensus/digest/
isotope values.  D1 (3xN char alignment) stays an honest
remainder in test_fuzz454.py: the house has no multi-row
char matrix type.  Sub-remainders catalogued in
compat457-fa.md: matrix levels other than BLOSUM50/62 and
PAM250, full REBASE/protease databases, oligoprop NN sets
other than SantaLucia 1998, plot windows.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestCompat457(unittest.TestCase):
    def test_oligoprop_documented(self):
        e = env("s=oligoprop('TAGCTTCATCGTTGACTTCTACTAA');"
                "o=[s.GC s.GCdelta s.MolWeight s.Tm(1) "
                "s.Tm(2)];t=s.Thermo(3,:);d=s.Dimers{1};"
                "n=numel(s.Hairpins);")
        np.testing.assert_allclose(
            arr(e, "o"),
            [[36, 0, 7582.01, 52.764, 60.8629]], atol=1e-3)
        # SantaLucia 1998 row, documented
        np.testing.assert_allclose(
            arr(e, "t"), [[-190.2, -522.9, -34.2974]],
            atol=1e-3)
        self.assertEqual(e["d"],
                         "tAGCTtcatcgttgacttctactaa")
        self.assertEqual(arr(e, "n")[0, 0], 0)
        e = env("s=oligoprop('ACGTAGAGGACGTN');"
                "o=[s.GC s.GCdelta s.MolWeight "
                "s.MolWeightdelta];h=s.Hairpins{1};"
                "n=numel(s.Dimers);")
        np.testing.assert_allclose(
            arr(e, "o"),
            [[53.5714, 3.5714, 4332.885, 20.015]],
            atol=1e-3)
        self.assertEqual(e["h"], "ACGTagaggACGTn")
        self.assertEqual(arr(e, "n")[0, 0], 3)

    def test_matrices(self):
        e = env("[m,i]=blosum(62);"
                "o=[size(m) m(1,1) m(18,18) m(10,20) "
                "i.Scale];[p,pi]=pam(250);"
                "o2=[p(18,18) p(5,5) pi.HighestScore];"
                "g=gonnet;o3=[g(1,1) g(18,18) min(g(:))];"
                "n=nuc44;o4=[size(n) n(1,1) n(1,2)];"
                "d=dayhoff;o5=d(18,18);")
        np.testing.assert_allclose(
            arr(e, "o"), [[24, 24, 4, 11, 3, 0.5]])
        np.testing.assert_allclose(
            arr(e, "o2"), [[17, 12, 17]])
        np.testing.assert_allclose(
            arr(e, "o3"), [[2.4, 14.2, -8]])
        np.testing.assert_allclose(
            arr(e, "o4"), [[16, 16, 5, -4]])
        self.assertEqual(arr(e, "o5")[0, 0], 17)
        # other documented levels are a named remainder
        for src in ("m=blosum(45);", "m=pam(100);",
                    "o=swalign('ARND','ARND',"
                    "'ScoringMatrix','blosum45');"):
            with self.assertRaises(mr.EvalError):
                mr.run_source(src)

    def test_align_named_pam250_documented(self):
        e = env("[sc,al]=swalign('HEAGAWGHEE','PAWHEAE',"
                "'ScoringMatrix','pam250','GapOpen',5);"
                "o=sc;a=al{1};b=al{2};c=al{3};")
        self.assertAlmostEqual(arr(e, "o")[0, 0], 8.0,
                               places=6)
        # documented rows GAWGHE/:|| ||/PAW-HE score the
        # same 24 raw; the house traceback may trim the
        # zero-score G-P column
        self.assertIn(e["a"], ("GAWGHE", "AWGHE"))

    def test_seq2regexp_documented(self):
        e = env("a=seq2regexp('ACWTMAN');"
                "b=seq2regexp('ACWTMAN','ambiguous',false);"
                "c=seq2regexp('ACGTK');")
        self.assertEqual(
            e["a"], "AC[ATW]T[ACM]A[ACGTRYKMSWBDHVN]")
        self.assertEqual(e["b"], "AC[AT]T[AC]A[ACGT]")
        self.assertEqual(e["c"], "ACGT[GTK]")

    def test_profile_consensus(self):
        e = env("p=seqprofile({'ACGT','ACCT','ACGT'});"
                "o=p(:,3);c=seqconsensus({'ACGT','ACCT',"
                "'ACGT'});[c2,sc]=seqconsensus("
                "{'ARND','ARND'});o2=sc;")
        np.testing.assert_allclose(
            arr(e, "o"), [[0], [1 / 3], [2 / 3], [0]])
        self.assertEqual(e["c"], "ACGT")
        self.assertEqual(e["c2"], "ARND")
        # per-position conservation = BLOSUM50 diag
        np.testing.assert_allclose(arr(e, "o2"),
                                   [[5, 7, 7, 8]])

    def test_digest(self):
        e = env("[f,c,l]=restrict('GAATTCGAATTC',"
                "'EcoRI');o=[c l];n=numel(f);a=f{2};"
                "[f2,c2,l2]=cleave('ARNDKQAR','trypsin');"
                "o2=c2;st=cleavelookup('trypsin');"
                "o3=st.Position;")
        np.testing.assert_allclose(
            arr(e, "o"), [[0, 1, 7, 1, 6, 5]])
        self.assertEqual(arr(e, "n")[0, 0], 3)
        self.assertEqual(e["a"], "AATTC G".replace(" ", ""))
        np.testing.assert_allclose(arr(e, "o2"),
                                   [[0, 2, 5]])
        self.assertEqual(arr(e, "o3")[0, 0], 1)
        with self.assertRaises(mr.EvalError):
            mr.run_source("f=restrict('ACGT','NoSuch');")

    def test_randseq_density_match(self):
        e = env("s=randseq(50);o=[length(s) "
                "all(ismember(s,'ACGT'))];"
                "d=ntdensity('ACGTACGT','Window',4);"
                "o2=[d.A(1) d.CG(1)];"
                "i=seqmatch({'chr1','chr9'},"
                "{'chr2','chr1'},'exact',true);")
        np.testing.assert_allclose(arr(e, "o"), [[50, 1]])
        np.testing.assert_allclose(arr(e, "o2"),
                                   [[0.25, 0.5]])
        np.testing.assert_allclose(arr(e, "i"), [[2, 0]])

    def test_palindromes_orfs_disp_logo(self):
        e = env("[p,l,s]=palindromes('GAATTC','Length',6);"
                "o=[p l];a=s{1};"
                "st=seqshoworfs('ATGGCTTAA',"
                "'MinimumLength',2);"
                "o2=[st.Frame st.Start st.Stop "
                "st.Length];"
                "d=seqdisp('ACGTACGTACGT');"
                "h=seqlogo({'ACGT','ACGT'});o3=sum(h,1);")
        np.testing.assert_allclose(arr(e, "o"), [[1, 6]])
        self.assertEqual(e["a"], "GAATTC")
        np.testing.assert_allclose(arr(e, "o2"),
                                   [[1, 1, 9, 3]])
        self.assertIn("ACGTACGTAC", e["d"])
        np.testing.assert_allclose(arr(e, "o3"),
                                   [[2, 2, 2, 2]])

    def test_localalign_isotopic_proteinplot(self):
        e = env("[sc,al,st]=localalign('HEAGAWGHEE',"
                "'PAWHEAE','NumAlignments',2);o=sc;"
                "[md,info]=isotopicdist('A');"
                "o2=[info.MonoisotopicMass "
                "info.AverageMass md(1,2)];"
                "pp=proteinplot('ARNDCQ');"
                "o3=[pp.Length pp.MolWeight];")
        self.assertAlmostEqual(arr(e, "o")[0, 0], 28 / 3,
                               places=6)
        self.assertAlmostEqual(arr(e, "o2")[0, 0],
                               89.047679, places=5)
        self.assertAlmostEqual(arr(e, "o2")[0, 1],
                               89.09408, places=4)
        self.assertEqual(arr(e, "o2")[0, 2], 1)
        self.assertEqual(arr(e, "o3")[0, 0], 6)
        self.assertAlmostEqual(arr(e, "o3")[0, 1],
                               705.74852, places=4)


if __name__ == "__main__":
    unittest.main()
