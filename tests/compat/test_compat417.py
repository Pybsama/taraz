import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 417 guard: wavelet defects D1-D8 of fuzz414-fa.md.

Witness: fuzz414_wavelet.py went 963 -> 9 mismatched of
18,774 elements; the 9 are bior3.5 (3 per seed), whose
coefficients have no source on this machine and stay
catalogued rather than invented.  Filter-bank checks here are
independent properties (orthonormal even shifts, vanishing
moments, perfect reconstruction), not copies of the code.
"""
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def val(src):
    return env(src)["x"]


class TestFilters417(unittest.TestCase):
    def test_db2_matlab_order(self):
        e = env("[a,b,c,d]=wfilters('db2');")
        s = np.sqrt(3.0)
        lod = np.array([1 - s, 3 - s, 3 + s, 1 + s]) \
            / (4 * np.sqrt(2))
        np.testing.assert_allclose(e["a"], [lod], atol=1e-15)
        np.testing.assert_allclose(e["c"], [lod[::-1]],
                                   atol=1e-15)

    def test_family_properties(self):
        # (name, vanishing moments) -- orthonormal even shifts
        # and wavelet moments are the defining properties
        for wname, vm in [("db3", 3), ("db4", 4), ("db5", 5),
                          ("db10", 10), ("sym4", 4),
                          ("coif1", 2)]:
            lod = val(f"x=wfilters('{wname}');") \
                if False else env(
                    f"[x,b,c,d]=wfilters('{wname}');")["x"] \
                .ravel()
            lf = len(lod)
            self.assertAlmostEqual(lod.sum(), np.sqrt(2),
                                   places=12, msg=wname)
            for k in range(lf // 2):
                got = np.dot(lod[:lf - 2 * k], lod[2 * k:])
                self.assertAlmostEqual(
                    got, 1.0 if k == 0 else 0.0, places=10,
                    msg=f"{wname} shift {k}")
            hid = np.array([-((-1.0) ** i) * lod[lf - 1 - i]
                            for i in range(lf)])
            for m in range(vm):
                # scipy daub coefficients are numeric; the
                # db10 ninth moment residual is ~9e-7
                self.assertAlmostEqual(
                    float(np.sum(np.arange(lf) ** m * hid)),
                    0.0, places=5 if vm >= 8 else 7,
                    msg=f"{wname} moment {m}")

    def test_coif1_scaling_moment(self):
        lod = env("[x,b,c,d]=wfilters('coif1');")["x"].ravel()
        self.assertAlmostEqual(
            float(np.dot(np.arange(6), lod)), 3 * np.sqrt(2),
            places=10)

    def test_bior_built_step509(self):
        # step 509 closed the bior family from the analytic
        # CDF construction; the explicit-error pin is retired
        e = env("[a,d]=dwt([1 2 3 4],'bior3.5');")
        self.assertGreater(e["a"].size, 0)
        e = env("[a,b,c,d]=biorfilt('bior3.5');")
        self.assertGreater(e["a"].size, 0)


class TestDwt417(unittest.TestCase):
    def test_haar_odd_half_point(self):
        e = env("[a,d]=dwt([1 2 3 4 5],'haar');")
        np.testing.assert_allclose(
            e["a"], [[3, 7, 10] / np.sqrt(2)], atol=1e-12)
        np.testing.assert_allclose(
            e["d"], [[-1, -1, 0] / np.sqrt(2)], atol=1e-12)

    def test_dwtmode_effect_and_restore(self):
        e = env("dwtmode('zpd');[a,d]=dwt([1 2 3 4 5],'haar');"
                "dwtmode('sym');[a2,d2]=dwt([1 2 3 4 5],"
                "'haar');")
        self.assertAlmostEqual(e["a"][0, 2], 5 / np.sqrt(2),
                               places=12)
        self.assertAlmostEqual(e["a2"][0, 2], 5 * np.sqrt(2),
                               places=12)

    def test_perfect_reconstruction_all_modes(self):
        rng = np.random.default_rng(417)
        for mode in ("sym", "symw", "zpd", "sp0", "sp1",
                     "asym", "asymw", "ppd", "per"):
            for n in (5, 8, 9, 16):
                x = rng.normal(size=n)
                lit = "[" + " ".join(repr(v) for v in x) + "]"
                e = env(
                    f"dwtmode('{mode}');"
                    f"[a,d]=dwt({lit},'db3');"
                    f"y=idwt(a,d,'db3',{n});dwtmode('sym');")
                np.testing.assert_allclose(
                    e["y"].ravel(), x, atol=1e-10,
                    err_msg=f"{mode} n={n}")

    def test_wavedec_db4_roundtrip(self):
        rng = np.random.default_rng(7)
        x = rng.normal(size=37)
        lit = "[" + " ".join(repr(v) for v in x) + "]"
        e = env(f"[C,L]=wavedec({lit},3,'db4');"
                "y=waverec(C,L,'db4');")
        np.testing.assert_allclose(e["y"].ravel(), x,
                                   atol=1e-10)
        self.assertEqual(e["L"][0, -1], 37)

    def test_matrix_columns_and_filters(self):
        e = env("[LoD,HiD,LoR,HiR]=wfilters('db3');"
                "[a,d]=dwt([1 10;2 20;3 30;4 40;5 50],LoD,HiD);"
                "x=idwt(a,d,LoR,HiR,5);")
        np.testing.assert_allclose(
            e["x"], [[1, 10], [2, 20], [3, 30], [4, 40],
                     [5, 50]], atol=1e-10)


class TestD6Names417(unittest.TestCase):
    def test_exist_all_twelve(self):
        for name in ("biorfilt", "wbmpen", "wdcbm", "cwt",
                     "icwt", "wavemngr", "wnoise", "wdenoise",
                     "dwtfilterbank", "cwtfilterbank",
                     "wpsplt", "wpjoin"):
            self.assertEqual(
                val(f"x=exist('{name}');")[0, 0], 5, name)

    def test_wnoise_heavisine_formula(self):
        e = env("[x,xn]=wnoise(3,8,3,42);")
        t = np.arange(1, 9) / 8
        want = 4 * np.sin(4 * np.pi * t) - np.sign(t - 0.3) \
            - np.sign(0.72 - t)
        np.testing.assert_allclose(e["x"].ravel(), want,
                                   atol=1e-12)
        e2 = env("[x,xn]=wnoise(3,8,3,42);")
        np.testing.assert_allclose(e["xn"], e2["xn"],
                                   atol=0)

    def test_cwt_mexh_peak_at_bump(self):
        # Mexican hat at scale 2 peaks where the bump sits
        src = ("t=0:99; x=exp(-((t-50).^2)/18);"
               "c=cwt(x,[1 2 4],'mexh');"
               "[m,i]=max(c(2,:));")
        e = env(src)
        self.assertEqual(int(e["i"][0, 0]), 51)  # 1-based

    def test_wdenoise_reduces_mse(self):
        rng = np.random.default_rng(3)
        t = np.arange(512)
        clean = np.sin(2 * np.pi * t / 64)
        noisy = clean + 0.5 * rng.standard_normal(512)
        lit = "[" + " ".join(repr(v) for v in noisy) + "]"
        y = val(f"x=wdenoise({lit});").ravel()
        self.assertLess(np.mean((y - clean) ** 2),
                        np.mean((noisy - clean) ** 2))

    def test_wpsplt_wpjoin_roundtrip(self):
        e = env("t=wpdec([1 2 3 4 5 6 7 8],1,'haar');"
                "t2=wpsplt(t,1);c=wpcoef(t2,3);"
                "t3=wpjoin(t2,1);d=t3.depth;")
        # node 3 = approx of approx: pairs of pairs /2
        np.testing.assert_allclose(
            e["c"], [[(1 + 2 + 3 + 4) / 2,
                      (5 + 6 + 7 + 8) / 2]], atol=1e-12)
        self.assertEqual(e["d"][0, 0], 1)

    def test_class_wptree_and_banks(self):
        e = env("t=wpdec([1 2 3 4],1,'haar');c=class(t);"
                "tf=isa(t,'wptree');ob=isobject(t);"
                "fb=dwtfilterbank('SignalLength',64,"
                "'Wavelet','db4');cf=class(fb);"
                "cb=cwtfilterbank('SignalLength',64);"
                "cc=class(cb);")
        self.assertEqual(e["c"], "wptree")
        self.assertTrue(bool(e["tf"][0, 0]))
        self.assertTrue(bool(e["ob"][0, 0]))
        self.assertEqual(e["cf"], "dwtfilterbank")
        self.assertEqual(e["cc"], "cwtfilterbank")
        # FIS class override from step 413 still chains
        e2 = env("f=mamfis();c=class(f);")
        self.assertEqual(e2["c"], "mamfis")

    def test_wbmpen_wdcbm_shapes(self):
        e = env("[C,L]=wavedec([1 2 3 4 5 6 7 8],2,'db2');"
                "thr=wbmpen(C,L,1,1.5);th2=wdcbm(C,L,1.5);")
        self.assertGreater(e["thr"][0, 0], 0)
        self.assertEqual(e["th2"].shape, (1, 2))

    def test_wavemngr_read(self):
        e = env("w=wavemngr('read');n=numel(w);")
        self.assertEqual(e["n"][0, 0], 13)
        with self.assertRaises(mr.EvalError):
            env("w=wavemngr('add','mywave');")


if __name__ == "__main__":
    unittest.main()
