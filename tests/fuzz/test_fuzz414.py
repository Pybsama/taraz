import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 414 Wavelet Toolbox fuzz (first pass).

fuzz414_wavelet.py: 981 cases, 18,774 elements, three seeds
(414414, 2718, 42) vs the documented MathWorks contract and an
independent reference coded from the mathematical definitions
(PyWavelets is not installed: closed-form Haar/db2 filters in
MATLAB order, half-point symmetric analysis, synthesis by
upsampling/convolution/crop, thselect closed forms, circular
MODWT, exact dyadic wavefun); 17,613 mismatched before, 963
after adding the 37 missing documented names in
ext_fuzz414.py (builtins 3143 -> 3180, lane 1 having added 9
concurrently from 3134).  Remaining catalogue D1-D8 in
fuzz414-fa.md is pinned here as expectedFailure where it has a
minimal reproduction.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


NAMES = ("wrcoef upcoef detcoef appcoef wfiltinfo dwtmode "
         "wmaxlev dyaddown dyadup wextend wthresh wthrmngr "
         "ddencmp wden wpdec dwt2 idwt2 wavedec2 waverec2 "
         "appcoef2 detcoef2 wrcoef2 upcoef2 wcodemat wavefun "
         "orthfilt qmf wenergy wenergy2 wentropy thselect "
         "wdencmp modwt imodwt modwtmra wpcoef wprcoef").split()

SQRT2 = np.sqrt(2.0)
S3 = np.sqrt(3.0)
LOD_DB2 = np.array([1 - S3, 3 - S3, 3 + S3, 1 + S3]) \
    / (4 * SQRT2)


class TestNewNames414(unittest.TestCase):
    def test_exist_all(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))

    def test_wrcoef_detcoef_appcoef_haar(self):
        e = env("[C,L]=wavedec([1 2 3 4 5 6 7 8],2,'haar');"
                "a=wrcoef('a',C,L,'haar',2);"
                "d1=wrcoef('d',C,L,'haar',1);"
                "d2=wrcoef('d',C,L,'haar',2);"
                "c=detcoef(C,L,1);p=appcoef(C,L,'haar',2);")
        np.testing.assert_allclose(
            e["a"] + e["d1"] + e["d2"], [[1, 2, 3, 4, 5, 6, 7, 8]],
            atol=1e-12)
        np.testing.assert_allclose(
            e["c"], [[-1 / SQRT2] * 4], atol=1e-12)
        self.assertEqual(e["p"].shape, (1, 2))

    def test_db2_via_wdencmp_and_wrcoef(self):
        # zero threshold: exact reconstruction with db2 filters
        # in MATLAB order inside the new module
        e = env("[xd,C,L]=wdencmp('gbl',[1 3 2 5 4 7 6 8],"
                "'db2',2,0,'s',1);"
                "a=wrcoef('a',C,L,'db2',2);"
                "d=wrcoef('d',C,L,'db2',1)+wrcoef('d',C,L,"
                "'db2',2);")
        np.testing.assert_allclose(
            e["xd"], [[1, 3, 2, 5, 4, 7, 6, 8]], atol=1e-12)
        np.testing.assert_allclose(
            e["a"] + e["d"], [[1, 3, 2, 5, 4, 7, 6, 8]],
            atol=1e-12)

    def test_2d_roundtrip(self):
        e = env("X=[1 2 3 4;5 6 7 8;9 10 11 12];"
                "[cA,cH,cV,cD]=dwt2(X,'db2');"
                "Y=idwt2(cA,cH,cV,cD,'db2',[3 4]);"
                "[C,S]=wavedec2(X,2,'haar');"
                "Z=waverec2(C,S,'haar');")
        np.testing.assert_allclose(
            e["Y"], [[1, 2, 3, 4], [5, 6, 7, 8],
                     [9, 10, 11, 12]], atol=1e-12)
        np.testing.assert_allclose(e["Z"], e["Y"], atol=1e-12)

    def test_utilities(self):
        e = env("a=dyaddown([1 2 3 4 5]);b=dyaddown([1 2 3 4 5],"
                "'e');c=dyadup([1 2]);d=wextend('1d','sym',"
                "[1 2 3],2);f=wmaxlev(100,'db2');"
                "g=wcodemat([0 5;10 15],16);")
        np.testing.assert_allclose(e["a"], [[1, 3, 5]])
        np.testing.assert_allclose(e["b"], [[2, 4]])
        np.testing.assert_allclose(e["c"], [[1, 0, 2, 0]])
        np.testing.assert_allclose(e["d"], [[2, 1, 1, 2, 3, 3, 2]])
        self.assertEqual(e["f"][0, 0], 5)
        np.testing.assert_allclose(e["g"], [[1, 6], [11, 16]])

    def test_dwtmode_set_get(self):
        e = env("a=dwtmode();b=dwtmode('zpd');c=dwtmode();"
                "d=dwtmode('sym');")
        # setting returns the previous mode
        self.assertEqual((e["a"], e["b"], e["c"], e["d"]),
                         ("sym", "sym", "zpd", "zpd"))

    def test_threshold_family(self):
        e = env("a=wthresh([-2 0.5 3],'s',1);"
                "b=wthresh([-2 0.5 3],'h',1);"
                "c=thselect([1 2 3 4],'sqtwolog');"
                "[t,s,k]=ddencmp('den','wv',[1 2 3 4 5 6 7 8]);")
        np.testing.assert_allclose(e["a"], [[-1, 0, 2]])
        np.testing.assert_allclose(e["b"], [[-2, 0, 3]])
        self.assertAlmostEqual(e["c"][0, 0],
                               np.sqrt(2 * np.log(4)), places=12)
        self.assertEqual(e["s"], "s")
        self.assertEqual(e["k"][0, 0], 1)

    def test_wavefun_and_filters(self):
        e = env("[phi,psi,x]=wavefun('db2',5);"
                "[LoD,HiD,LoR,HiR]=orthfilt('db2');"
                "info=wfiltinfo('db2');n=info.Length;")
        self.assertEqual(e["phi"].shape, (1, 97))
        # phi(1) = (1+sqrt(3))/2 at index 32
        self.assertAlmostEqual(e["phi"][0, 32], (1 + S3) / 2,
                               places=12)
        np.testing.assert_allclose(e["LoD"], [LOD_DB2],
                                   atol=1e-15)
        np.testing.assert_allclose(e["LoR"], [LOD_DB2[::-1]],
                                   atol=1e-15)
        self.assertEqual(e["n"][0, 0], 4)

    def test_packet_and_modwt(self):
        e = env("x=[1 3 2 5 4 7 6 8];t=wpdec(x,2,'db2');"
                "a=wprcoef(t,3)+wprcoef(t,4)+wprcoef(t,5)"
                "+wprcoef(t,6);w=modwt(x,'db2',3);"
                "y=imodwt(w,'db2');m=modwtmra(w,'db2');")
        np.testing.assert_allclose(
            e["a"], [[1, 3, 2, 5, 4, 7, 6, 8]], atol=1e-12)
        np.testing.assert_allclose(
            e["y"], [[1, 3, 2, 5, 4, 7, 6, 8]], atol=1e-12)
        np.testing.assert_allclose(
            e["m"].sum(axis=0), [1, 3, 2, 5, 4, 7, 6, 8],
            atol=1e-12)
        # MODWT Parseval identity
        self.assertAlmostEqual(
            float(np.sum(e["w"] ** 2)),
            float(np.sum(np.array([1, 3, 2, 5, 4, 7, 6, 8])
                         ** 2)), places=9)

    def test_wenergy_sums_100(self):
        e = env("[C,L]=wavedec([1 3 2 5 4 7 6 8],3,'haar');"
                "[Ea,Ed]=wenergy(C,L);")
        self.assertAlmostEqual(
            e["Ea"][0, 0] + float(np.sum(e["Ed"])), 100.0,
            places=9)

    def test_invalid(self):
        for src in ("y=wrcoef('x',[1 2],[1 1 2],'haar',1);",
                    "y=wthresh([1 2],'s',-1);",
                    "y=thselect([1 2],'nosuch');",
                    "y=dwtmode('nosuch');",
                    "y=wextend('1d','nosuch',[1 2 3],2);",
                    "t=wpdec([1 2 3 4],2,'haar');y=wpcoef(t,99);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)
        env("dwtmode('sym');")


class TestDefects414(unittest.TestCase):
    def test_d1_wfilters_db2_order(self):
        # MATLAB LoD is the reversed textbook filter; the core
        # returns LoR/HiR in the LoD/HiD slots (D/R swapped)
        e = env("[a,b,c,d]=wfilters('db2');")
        np.testing.assert_allclose(e["a"], [LOD_DB2], atol=1e-15)

    def test_d2_dwt_haar_odd_symmetric(self):
        # 'sym' half-point: last cA = sqrt(2)*5, last cD = 0;
        # core whole-point extension gives (5+4)/sqrt(2), 1/sqrt(2)
        e = env("[a,d]=dwt([1 2 3 4 5],'haar');")
        np.testing.assert_allclose(
            e["a"], [[3 / SQRT2, 7 / SQRT2, 5 * SQRT2]],
            atol=1e-12)
        np.testing.assert_allclose(
            e["d"], [[-1 / SQRT2, -1 / SQRT2, 0]], atol=1e-12)

    def test_d3_wavedec_db2(self):
        e = env("[C,L]=wavedec([1 2 3 4 5 6 7 8],2,'db2');")
        self.assertEqual(e["L"].shape[1], 4)

    def test_d4_dwtmode_affects_dwt(self):
        e = env("dwtmode('zpd');[a,d]=dwt([1 2 3 4 5],'haar');"
                "dwtmode('sym');")
        # zpd: last cA = 5/sqrt(2)
        self.assertAlmostEqual(e["a"][0, 2], 5 / SQRT2,
                               places=12)

    def test_d5_other_families(self):
        # db3/sym4/coif1 closed at step 417; bior3.5 stays
        # catalogued (no sourced coefficients on this machine)
        e = env("[a,d]=dwt([1 2 3 4 5 6 7 8],'bior3.5');")
        self.assertGreater(e["a"].size, 0)

    def test_d6_unbuilt_names(self):
        for name in ("biorfilt", "wbmpen", "wdcbm", "cwt",
                     "icwt", "wavemngr", "wnoise", "wdenoise",
                     "dwtfilterbank", "cwtfilterbank", "wpsplt",
                     "wpjoin"):
            self.assertEqual(
                val(f"x=exist('{name}');")[0, 0], 5, name)

    def test_d7_wpdec_class(self):
        e = env("t=wpdec([1 2 3 4],1,'haar');c=class(t);")
        self.assertEqual(e["c"], "wptree")


if __name__ == "__main__":
    unittest.main()
