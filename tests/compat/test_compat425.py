import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 425 (Lane 1): Aerospace defects D1-D2 of
fuzz422-fa.md.

D1 atmoscira: the CIRA-86 Barnett ASCII tables are public
at CEDA (OGL v3) and embedded in ext_compat425.py;
reference here is the documented MathWorks example set
(all five worked examples on the atmoscira help page) plus
table-grid anchors read from the published tables.
D2 gravitywgs84 noatm/prec: reference is NIMA TR8350.2
Table 3.2 (GM without atmosphere 3986000.9e8, atmospheric
GM_A 3.5e8, precessing omega* = 7292115.8553e-11 +
4.3e-15*T_U) checked through independent spherical /
centrifugal estimates and the documented examples.
fuzz422_aero.py: 39/24,257 mismatched before, 9 after --
the 9 are the fuzzer's annual-shape expectation (1x1 per
output) against the documented 1x7 annual output; the
first-column values match the documented example.
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


class TestAtmoscira425(unittest.TestCase):
    def test_documented_pressure_january(self):
        e = env("[t,alt,zw]=atmoscira(45,'Pressure',101300);")
        self.assertAlmostEqual(e["t"][0, 0], 280.6, places=9)
        self.assertAlmostEqual(e["alt"][0, 0], -18.0, places=9)
        self.assertAlmostEqual(e["zw"][0, 0], 3.3, places=9)

    def test_documented_gpheight_october(self):
        e = env("[t,p,zw]=atmoscira(45,'GPHeight',20000,"
                "'Monthly',10);"
                "[t2,p2,zw2]=atmoscira([45 -30],'GPHeight',"
                "20000,10,'error');")
        self.assertAlmostEqual(e["t"][0, 0], 215.85, places=9)
        self.assertAlmostEqual(e["p"][0, 0], 5522.7, delta=0.1)
        self.assertAlmostEqual(e["zw"][0, 0], 9.5, places=9)
        np.testing.assert_allclose(e["t2"].ravel(),
                                   [215.85, 213.9], atol=1e-9)
        np.testing.assert_allclose(e["p2"].ravel(),
                                   [5522.7, 5655.0], atol=0.1)
        np.testing.assert_allclose(e["zw2"].ravel(),
                                   [9.5, 4.3], atol=1e-9)

    def test_documented_september_pair(self):
        e = env("[t,alt,zw]=atmoscira([45 -30],'Pressure',"
                "[2000 101300],9);")
        np.testing.assert_allclose(e["t"].ravel(),
                                   [223.5395, 290.9], atol=0.01)
        np.testing.assert_allclose(e["alt"].ravel(),
                                   [26692.0, 58.0], atol=5.0)
        np.testing.assert_allclose(e["zw"].ravel(),
                                   [0.63, -1.1], atol=0.01)

    def test_documented_annual_shape_and_values(self):
        e = env("[t,alt,zw]=atmoscira(45,'Pressure',2000,"
                "'Annual');")
        for k in ("t", "alt", "zw"):
            self.assertEqual(e[k].shape, (1, 7), k)
        np.testing.assert_allclose(
            e["t"].ravel(),
            [221.9596, 5.0998, 6.53, 1.9499, 1.3, 1.0499, 1.3],
            atol=0.01)
        # documented alt row is 1e4*[2.6465 0.0417 0.0007
        # 0.0087 0.0001 0.0015 0.0002]; phase entries are
        # table values 7.1/1.5/1.56 at display rounding
        np.testing.assert_allclose(
            e["alt"].ravel(),
            [26465.0, 417.0, 7.1, 87.0, 1.5, 15.0, 1.56],
            atol=2.0)
        np.testing.assert_allclose(
            e["zw"].ravel(),
            [4.6099, 14.7496, 0.6, 1.6499, 4.6, 0.53, 1.4],
            atol=0.01)

    def test_latitude_interpolation_midpoint(self):
        # January surface table: 45N 280.6, 50N 278.1
        e = env("[t,alt,zw]=atmoscira(47.5,'Pressure',101300);")
        self.assertAlmostEqual(e["t"][0, 0],
                               (280.6 + 278.1) / 2, places=9)

    def test_missing_and_undefined_are_nan(self):
        e = env("[t,alt,zw]=atmoscira(-80,'Pressure',101300);"
                "[t2,p2,zw2]=atmoscira(45,'GPHeight',10000,"
                "'Monthly',10);"
                "[t3,alt3,zw3]=atmoscira(-45,'Pressure',2000,"
                "'Annual');")
        self.assertTrue(np.isnan(e["t"][0, 0]))
        # pressure undefined below 20 km in GPHeight mode,
        # temperature and wind still defined
        self.assertTrue(np.isfinite(e["t2"][0, 0]))
        self.assertTrue(np.isnan(e["p2"][0, 0]))
        # annual height is northern-hemisphere only
        self.assertTrue(np.all(np.isnan(e["alt3"])))
        self.assertTrue(np.all(np.isfinite(e["t3"])))

    def test_clipping_and_error_action(self):
        e = env("[t,alt,zw]=atmoscira(85,'Pressure',101300);"
                "[t2,alt2,zw2]=atmoscira(80,'Pressure',101300);")
        self.assertAlmostEqual(e["t"][0, 0], e["t2"][0, 0],
                               places=12)
        with self.assertRaises(mr.EvalError):
            env("[t,alt,zw]=atmoscira(85,'Pressure',101300,"
                "'Monthly',1,'Error');")

    def test_invalid(self):
        for src in ("[t,a,z]=atmoscira(45,'GPHeight',20000,"
                    "'Annual');",
                    "[t,a,z]=atmoscira(45,'Pressure',-5);",
                    "[t,a,z]=atmoscira(45,'Pressure',101300,"
                    "'Monthly',13);",
                    "[t,a,z]=atmoscira(45,'Bogus',20000);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestGravityFlags425(unittest.TestCase):
    def test_documented_noatm_prec_examples(self):
        e = env("x=gravitywgs84(15000,45,120,'CloseApprox',"
                "[true false true 2451545],'Error');"
                "y=gravitywgs84(15000,45,120,'Exact',"
                "[true false true 2451545],'Error');"
                "[gn,gt]=gravitywgs84(1000,0,20,'Exact',"
                "[false false true 2451545],'Warning');")
        self.assertAlmostEqual(e["x"][0, 0], 9.7601, delta=5e-4)
        self.assertAlmostEqual(e["y"][0, 0], 9.7601, delta=5e-4)
        self.assertAlmostEqual(e["gn"][0, 0], 9.7772, delta=5e-4)
        self.assertAlmostEqual(e["gt"][0, 0], 0.0, places=12)

    def test_noatm_delta_vs_spherical_estimate(self):
        # independent estimate: removing the atmosphere
        # removes GM_A/r^2 of attraction (NIMA GM_A=3.5e8)
        e = env("[a,b]=gravitywgs84(0,0,0,'Exact',[0 0 0 0]);"
                "[c,d]=gravitywgs84(0,0,0,'Exact',[1 0 0 0]);"
                "[f,g]=gravitywgs84(1000,45,20,'Exact',"
                "[0 0 0 0]);"
                "[h,i]=gravitywgs84(1000,45,20,'Exact',"
                "[1 0 0 0]);")
        est = -3.5e8 / 6378137.0 ** 2
        self.assertAlmostEqual(e["c"][0, 0] - e["a"][0, 0],
                               est, delta=0.02 * abs(est))
        self.assertLess(e["h"][0, 0], e["f"][0, 0])
        self.assertAlmostEqual(e["h"][0, 0] - e["f"][0, 0],
                               est, delta=0.05 * abs(est))

    def test_prec_delta_sign_magnitude_and_jd(self):
        # omega* > omega, so centrifugal relief grows and
        # normal gravity falls; pure-centrifugal estimate
        # at the equator is -2*omega*domega*a = -7.96e-9,
        # the full-potential substitution is the same order
        e = env("[a,b]=gravitywgs84(0,0,0,'Exact',[0 0 0 0]);"
                "[c,d]=gravitywgs84(0,0,0,'Exact',"
                "[0 0 1 2451545]);"
                "[f,g]=gravitywgs84(0,0,0,'Exact',"
                "[0 0 1 2488070]);")
        d0 = e["c"][0, 0] - e["a"][0, 0]
        d1 = e["f"][0, 0] - e["a"][0, 0]
        self.assertLess(d0, 0)
        self.assertGreater(d0, -2e-8)
        self.assertLess(d1, d0)  # later jd, larger omega*

    def test_flags_combine_with_nocent(self):
        e = env("[a,b]=gravitywgs84(0,0,0,'Exact',[0 1 0 0]);"
                "[c,d]=gravitywgs84(0,0,0,'Exact',[1 1 1 "
                "2451545]);")
        self.assertTrue(np.all(np.isfinite(e["c"])))
        self.assertLess(e["c"][0, 0], e["a"][0, 0])

    def test_invalid(self):
        for src in ("x=gravitywgs84(1000,45,20,"
                    "'TaylorSeries',[1 0 0 0]);",
                    "[gn,gt]=gravitywgs84(1000,45,20,'Exact',"
                    "[0 0 1 0]);",
                    "[gn,gt]=gravitywgs84(1000,45,20,'Exact',"
                    "[1 0 0]);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
