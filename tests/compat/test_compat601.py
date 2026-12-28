#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 601: Aerospace D1-D8 from step 598 closed
or half-closed in ext_compat601.py.

Witnesses are external where the catalogue allows it: the
documented MathWorks correctairspeed TableLookup, Mars and
Earth gravityzonal, and WMM2025 wrldmagm examples; the NOAA
WMM2025 published test values (2025.0, heights on the WGS84
ellipsoid); TableLookup against the Equation method over the
documented recommended speed-of-sound/pressure ranges with a
seeded sample (measured max error printed); spherical-
harmonic Custom gravity against point-mass and zonal-J2
analytic values and a finite-difference gradient of the
stated potential coded here with scipy Legendre functions;
IGRF-14 secular variation against a centred time difference
of the field itself.  Four new names: gravityspherical-
harmonic, igrfmagm, wrldmagm, decyear.  Pins removed in
test_fuzz598.py: D1-D6 (now genuinely passing); D7 kept
there because atmosnonstd is still absent.  Remainders
pinned here: named spherical-harmonic coefficient tables,
older WMM epochs, IGRF generations 11-13, the MIL/NRLMSISE/
HWM climate and wind models, and planetEphemeris.
"""
import math
import os
import tempfile
import unittest

import numpy as np
from scipy.special import lpmv

import mr


def env(src):
    return mr.run_source(src).env


def val(src, name="s"):
    return env(src)[name]


def num(src):
    return float(np.asarray(val(src), dtype=float).ravel()[0])


class TestCompat601(unittest.TestCase):
    # ---------- D1 ----------
    def test_d1_table_lookup_documented_example(self):
        got = val("s=correctairspeed([25.7222;10.2889;3.0867],"
                  "336.4,89874.6,'TAS','CAS','TableLookup');")
        np.testing.assert_allclose(
            got.ravel(), [24.5077, 9.8024, 2.9407], atol=5e-5)

    def test_d1_table_lookup_vs_equation(self):
        rng = np.random.default_rng(601)
        pairs = [("TAS", "CAS"), ("CAS", "TAS"), ("EAS", "CAS"),
                 ("CAS", "EAS"), ("TAS", "EAS"), ("EAS", "TAS")]
        worst = 0.0
        for in_ty, out_ty in pairs:
            v = rng.uniform(0, 600, 200)
            a = rng.uniform(200, 350, 200)
            p = 10 ** rng.uniform(math.log10(1000),
                                  math.log10(106500), 200)
            base = (f"v={list(v)}'; a={list(a)}'; "
                    f"p={list(p)}';")
            table = val(base + "s=correctairspeed(v,a,p,"
                        f"'{in_ty}','{out_ty}','TableLookup');")
            equation = val(base + "s=correctairspeed(v,a,p,"
                           f"'{in_ty}','{out_ty}','Equation');")
            err = np.max(np.abs(table - equation)
                         / np.maximum(1.0, np.abs(equation)))
            worst = max(worst, float(err))
        print(f"compat601 TableLookup vs Equation: "
              f"1200 cases, max scaled error {worst:.3e}")
        self.assertLess(worst, 1e-4)

    def test_d1_identity_and_invalid(self):
        np.testing.assert_allclose(
            val("s=correctairspeed([10;20],300,50000,'CAS',"
                "'CAS','TableLookup');").ravel(), [10, 20])
        for src in ("s=correctairspeed(10,300,50000,'TAS',"
                    "'CAS','Bogus');",
                    "s=correctairspeed(-1,300,50000,'TAS',"
                    "'CAS','TableLookup');",
                    "s=correctairspeed(10,300,-5,'TAS','CAS',"
                    "'TableLookup');"):
            with self.assertRaises(Exception) as cm:
                env(src)
            self.assertNotIn("undefined", str(cm.exception))

    # ---------- D2 ----------
    def test_d2_documented_examples(self):
        e = env("p=[2412.648e3 -2412.648e3 0;0 0 3376.2e3];"
                "[gx,gy,gz]=gravityzonal(p,'Mars',2,'Warning');")
        np.testing.assert_allclose(e["gx"].ravel(),
                                   [-2.6089, 0], atol=5e-5)
        np.testing.assert_allclose(e["gy"].ravel(),
                                   [2.6089, 0], atol=5e-5)
        np.testing.assert_allclose(e["gz"].ravel(),
                                   [0, -3.7349], atol=5e-5)
        self.assertAlmostEqual(
            num("s=gravityzonal([-6378.1363e3 0 0]);"),
            9.8142, delta=5e-5)

    def test_d2_all_planets_and_defaults(self):
        # name, Re, GM, J list, default degree (MathWorks table)
        planets = [
            ("Mercury", 2.4397e6, 2.20320804864179e13,
             [50.3e-6], 2),
            ("Venus", 6.0518e6, 3.248585988264598e14,
             [4.458e-6], 2),
            ("Earth", 6378137.0, 3.986004418e14,
             [1.08262617385222e-3, -2.53241051856772e-6,
              -1.61989759991697e-6], 4),
            ("Moon", 1.7381e6, 4.902801076e12, [202.7e-6], 2),
            ("Mars", 3.3962e6, 4.2828314258067e13,
             [1960.45e-6, 0.000036], 3),
            ("Jupiter", 7.1492e7, 1.267127678577960e17,
             [14736e-6, 0.0, -0.00058], 4),
            ("Saturn", 6.0268e7, 3.794062606113729e16,
             [16298e-6, 0.0, -0.001], 4),
            ("Uranus", 2.5559e7, 5.794549007071873e15,
             [3343.43e-6], 2),
            ("Neptune", 2.4764e7, 6.836534063879261e15,
             [3411e-6], 2),
        ]
        for name, re, gm, jvals, degree in planets:
            pos = np.array([re, 0.0, 0.0])
            # independent potential gradient by finite difference
            def potential(p):
                r = np.linalg.norm(p)
                s = p[2] / r
                total = gm / r
                leg = {2: 0.5 * (3 * s * s - 1),
                       3: 0.5 * (5 * s ** 3 - 3 * s),
                       4: (35 * s ** 4 - 30 * s * s + 3) / 8}
                for k, jn in enumerate(jvals[:degree - 1]):
                    n = k + 2
                    total -= gm * jn * re ** n / r ** (n + 1) \
                        * leg[n]
                return total
            grad = np.array([
                (potential(pos + np.eye(3)[i] * 10.0)
                 - potential(pos - np.eye(3)[i] * 10.0)) / 20.0
                for i in range(3)])
            e = env(f"[gx,gy,gz]=gravityzonal([{re} 0 0],"
                    f"'{name}','None'); s=[gx,gy,gz];")
            np.testing.assert_allclose(
                e["s"].ravel(), grad, rtol=1e-6, atol=1e-9,
                err_msg=name)
            e2 = env(f"[gx,gy,gz]=gravityzonal([{re} 0 0],"
                     f"'{name}',{degree},'None'); s=[gx,gy,gz];")
            np.testing.assert_allclose(e["s"], e2["s"],
                                       err_msg=name)

    def test_d2_centrifugal_planets(self):
        rates = {"Earth": 7.292115146706979e-5,
                 "Mars": 7.088218e-5, "Jupiter": 1.7585336e-4,
                 "Moon": 2.66166e-6, "Venus": -2.99244942e-7}
        for name, omega in rates.items():
            got = num(f"s=gravitycentrifugal([1e7 0 0],"
                      f"'{name}','None');")
            self.assertAlmostEqual(got, omega ** 2 * 1e7,
                                   delta=1e-12, msg=name)
        for src in ("s=gravityzonal([1e7 0 0],'Pluto');",
                    "s=gravitycentrifugal([1e7 0 0],'Sun');"):
            with self.assertRaises(Exception) as cm:
                env(src)
            self.assertNotIn("undefined", str(cm.exception))

    # ---------- D3 ----------
    def test_d3_quaternion_class_input(self):
        self.assertAlmostEqual(
            num("q=quaternion([1 0 1 0]); s=quatmod(q);"),
            math.sqrt(2), delta=1e-12)
        cases = [
            ("quat2angle", "q", "m"),
            ("quat2dcm", "q", "m"),
            ("quat2rod", "q", "m"),
            ("quatconj", "q", "m"),
            ("quatexp", "q", "m"),
            ("quatinv", "q", "m"),
            ("quatlog", "q", "m"),
            ("quatnormalize", "q", "m"),
            ("quatdivide", "q,q", "m,m"),
            ("quatmultiply", "q,q", "m,m"),
            ("quatinterp", "q,q,0.3", "m,m,0.3"),
            ("quatrotate", "q,[1 2 3]", "m,[1 2 3]"),
        ]
        for fn, obj_args, mat_args in cases:
            base = "m=[0.5 0.5 0.5 0.5]; q=quaternion(m); "
            a = val(base + f"s={fn}({obj_args});")
            b = val(base + f"s={fn}({mat_args});")
            np.testing.assert_allclose(
                np.asarray(a, dtype=float),
                np.asarray(b, dtype=float), atol=1e-12, err_msg=fn)

    # ---------- D4 ----------
    def test_d4_rod_singularity(self):
        for src in ("s=quat2rod([0 1 0 0]);",
                    "s=angle2rod(pi,0,0,'ZYX');",
                    "s=dcm2rod(diag([1,-1,-1]));"):
            got = np.asarray(val(src), dtype=float)
            self.assertTrue(np.any(np.isinf(got)), src)
        np.testing.assert_allclose(
            val("s=rod2quat([Inf 0 0]);").ravel(), [0, 1, 0, 0])
        got = np.asarray(val("s=quat2rod([1 0 0 0]);"),
                         dtype=float)
        np.testing.assert_allclose(got.ravel(), [0, 0, 0])
        with self.assertRaises(Exception):
            env("s=quat2rod([0 0 0 0]);")

    # ---------- D5 ----------
    def test_d5_mjuliandate_forms(self):
        self.assertAlmostEqual(
            num("s=mjuliandate('24-May-2005','dd-mmm-yyyy');"),
            53514.0, delta=1e-9)
        self.assertAlmostEqual(
            num("s=mjuliandate(datetime(2005,5,24));"),
            53514.0, delta=1e-9)
        self.assertAlmostEqual(
            num("s=mjuliandate(datetime(2005,5,24,12,0,0));"),
            53514.5, delta=1e-9)
        np.testing.assert_allclose(
            val("s=mjuliandate({'24-May-2005';'25-May-2005'},"
                "'dd-mmm-yyyy');").ravel(), [53514, 53515])
        self.assertAlmostEqual(
            num("s=mjuliandate(2005,5,24);"), 53514.0,
            delta=1e-9)

    def test_d5_decimal_action_and_decyear(self):
        e = env("lastwarn(''); s=mjuliandate(2005.7,5,24);"
                "[m,i]=lastwarn;")
        self.assertAlmostEqual(float(e["s"].ravel()[0]), 53514.0)
        self.assertTrue(str(e["i"]).strip())
        with self.assertRaises(Exception):
            env("s=mjuliandate(2005.7,5,24,'Action','Error');")
        self.assertAlmostEqual(
            num("s=mjuliandate(2005.7,5,24,'Action','None');"),
            53514.0, delta=1e-9)
        expected = 2016 + 34 / 366
        for src in ("s=decyear(2016,2,4);",
                    "s=decyear(datetime(2016,2,4));",
                    "s=decyear('04-Feb-2016','dd-mmm-yyyy');",
                    "s=decyear([2016 2 4]);"):
            self.assertAlmostEqual(num(src), expected,
                                   delta=1e-12, msg=src)
        self.assertAlmostEqual(num("s=decyear(2015,7,4);"),
                               2015 + 184 / 365, delta=1e-12)

    # ---------- D6 ----------
    def _sh_env(self, c_src, s_src, degree, pos_src):
        return env(
            "Re=6378137; GM=3.986004418e14; "
            f"degree={degree}; C={c_src}; S={s_src}; "
            "f=[tempname '.mat']; "
            "save(f,'Re','GM','degree','C','S'); "
            f"[gx,gy,gz]=gravitysphericalharmonic({pos_src},"
            f"'Custom',{degree},{{f,@load}},'None'); "
            "s=[gx,gy,gz]; delete(f);")

    def test_d6_custom_point_mass_and_j2(self):
        e = self._sh_env("1", "0", 0, "[6378137 0 0]")
        np.testing.assert_allclose(
            e["s"].ravel(),
            [-3.986004418e14 / 6378137.0 ** 2, 0, 0], rtol=1e-12)
        j2 = 1.08262617385222e-3
        e = self._sh_env(
            f"[1 0 0;0 0 0;{-j2 / math.sqrt(5)} 0 0]",
            "zeros(3)", 2,
            "[6378137 0 0;0 0 6378137;4000000 3000000 4000000]")
        z = env("pos=[6378137 0 0;0 0 6378137;"
                "4000000 3000000 4000000];"
                "[gx,gy,gz]=gravityzonal(pos,'Earth',2,'None');"
                "s=[gx,gy,gz];")
        np.testing.assert_allclose(e["s"], z["s"], atol=1e-12)

    def test_d6_custom_tesseral_vs_potential_gradient(self):
        re, gm = 6378137.0, 3.986004418e14
        C = np.zeros((4, 4)); S = np.zeros((4, 4))
        C[0, 0] = 1.0
        C[2, 0], C[2, 2], S[2, 2] = -4.8e-4, 2.4e-6, -1.4e-6
        C[3, 1], S[3, 1] = 2.0e-6, 0.25e-6
        pos = np.array([4500000.0, 2500000.0, 3800000.0])

        def potential(p):
            r = np.linalg.norm(p)
            sin_phi = p[2] / r
            lam = math.atan2(p[1], p[0])
            total = 0.0
            for n in range(4):
                for m in range(n + 1):
                    if C[n, m] == 0 and S[n, m] == 0:
                        continue
                    un = ((-1) ** m) * lpmv(m, n, sin_phi)
                    k = 1 if m == 0 else 2
                    pbar = math.sqrt(
                        k * (2 * n + 1)
                        * math.factorial(n - m)
                        / math.factorial(n + m)) * un
                    total += (re / r) ** n * pbar * (
                        C[n, m] * math.cos(m * lam)
                        + S[n, m] * math.sin(m * lam))
            return gm / r * total

        grad = np.array([
            (potential(pos + np.eye(3)[i] * 5.0)
             - potential(pos - np.eye(3)[i] * 5.0)) / 10.0
            for i in range(3)])
        c_src = "[" + ";".join(
            " ".join(repr(v) for v in row) for row in C) + "]"
        s_src = "[" + ";".join(
            " ".join(repr(v) for v in row) for row in S) + "]"
        e = self._sh_env(c_src, s_src, 3,
                         "[4500000 2500000 3800000]")
        np.testing.assert_allclose(e["s"].ravel(), grad,
                                   rtol=1e-6, atol=1e-9)

    @unittest.expectedFailure
    def test_d6_named_model_table_remainder(self):
        # Documented default EGM2008 example; the coefficient
        # table is not embedded, so this stays pinned.
        self.assertAlmostEqual(
            num("s=gravitysphericalharmonic([-6378.137e3 0 0]);"),
            9.8143, delta=5e-5)

    def test_d6_named_model_validation(self):
        for src in ("s=gravitysphericalharmonic([1e7 0 0],"
                    "'EGM96',361);",
                    "s=gravitysphericalharmonic([1e7 0 0],"
                    "'Bogus');"):
            with self.assertRaises(Exception) as cm:
                env(src)
            self.assertNotIn("undefined", str(cm.exception))

    # ---------- D7 ----------
    def test_d7_wrldmagm_documented_example(self):
        e = env("[XYZ,H,D,I,F]=wrldmagm(1000,42.283,-71.35,"
                "decyear(2028,7,4),'2025');")
        np.testing.assert_allclose(
            e["XYZ"].ravel(),
            [2.0139e4, -0.4905e4, 4.6532e4], atol=1.0)
        self.assertAlmostEqual(float(e["H"].ravel()[0]),
                               2.0727e4, delta=1.0)
        self.assertAlmostEqual(float(e["D"].ravel()[0]),
                               -13.6891, delta=1e-3)
        self.assertAlmostEqual(float(e["I"].ravel()[0]),
                               65.9899, delta=1e-3)
        self.assertAlmostEqual(float(e["F"].ravel()[0]),
                               5.0940e4, delta=1.0)

    def test_d7_wrldmagm_noaa_test_values(self):
        # NOAA WMM2025 published test values, 2025.0, height
        # above the WGS84 ellipsoid.
        rows = [(0, 80, 0, [6521.6, 145.9, 54791.5], 83.21,
                 1.28),
                (0, 0, 120, [39677.8, -109.6, -10580.2],
                 -14.93, -0.16),
                (0, -80, 240, [6117.5, 15751.9, -52022.5],
                 -72.00, 68.78),
                (100000, 80, 0, [6216.0, 92.4, 52598.8],
                 83.26, 0.85)]
        for h, lat, lon, xyz, inc, dec in rows:
            e = env(f"[XYZ,H,D,I,F]=wrldmagm({h},{lat},{lon},"
                    "2025.0);")
            np.testing.assert_allclose(e["XYZ"].ravel(), xyz,
                                       atol=0.1)
            self.assertAlmostEqual(float(e["I"].ravel()[0]),
                                   inc, delta=0.01)
            self.assertAlmostEqual(float(e["D"].ravel()[0]),
                                   dec, delta=0.01)

    def test_d7_wrldmagm_custom_cof(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "WMM.COF")
            import ext_compat601
            content = ("2025.0 WMM-2025\n"
                       + ext_compat601._WMM2025.strip()
                       + "\n9999999999999999999999999999999999999999\n")
            with open(path, "w") as fh:
                fh.write(content)
            e = env(f"[XYZ,H,D,I,F]=wrldmagm(0,80,0,2025.0,"
                    f"'Custom','{path}');")
            np.testing.assert_allclose(
                e["XYZ"].ravel(), [6521.6, 145.9, 54791.5],
                atol=0.1)

    def test_d7_igrfmagm_shapes_and_secular(self):
        e = env("[XYZ,H,D,I,F,DX,DH,DD,DI,DF]="
                "igrfmagm(1000,42.283,-71.35,2025.5,14);")
        self.assertEqual(np.asarray(e["XYZ"]).shape, (1, 3))
        self.assertEqual(np.asarray(e["DX"]).shape, (1, 3))
        # secular variation vs centred time difference
        before = env("[XYZ,H,D,I,F]=igrfmagm(1000,42.283,"
                     "-71.35,2025.5-0.01,14);")["XYZ"]
        after = env("[XYZ,H,D,I,F]=igrfmagm(1000,42.283,"
                    "-71.35,2025.5+0.01,14);")["XYZ"]
        np.testing.assert_allclose(
            np.asarray(e["DX"], dtype=float),
            (np.asarray(after, dtype=float)
             - np.asarray(before, dtype=float)) / 0.02,
            atol=1e-6)
        e2 = env("[XYZ,H,D,I,F]=igrfmagm([0,10000000],"
                 "[38.957114,38.957114],[-95.253997,-95.253997],"
                 "[2018.36,2018.36],14);")
        self.assertEqual(np.asarray(e2["XYZ"]).shape, (2, 3))
        self.assertEqual(np.asarray(e2["H"]).shape, (2, 1))
        # IGRF-14 and WMM2025 at the same point agree to the
        # scale of their independent coefficient sets.
        w = env("[XYZ,H,D,I,F]=wrldmagm(1000,42.283,-71.35,"
                "2025.5,'2025');")
        diff = np.max(np.abs(np.asarray(e["XYZ"], dtype=float)
                             - np.asarray(w["XYZ"],
                                          dtype=float).T))
        print(f"compat601 IGRF-14 vs WMM2025 max component "
              f"difference {diff:.1f} nT")
        self.assertLess(diff, 200.0)
        with self.assertRaises(Exception):
            env("s=igrfmagm(0,0,0,1899.0,14);")

    @unittest.expectedFailure
    def test_d7_older_epochs_remainder(self):
        env("[XYZ,H,D,I,F]=wrldmagm(1000,42.283,-71.35,"
            "decyear(2023,7,4),'2020'); s=F;")

    @unittest.expectedFailure
    def test_d7_igrf_generation13_remainder(self):
        # Documented IGRF-13 example; generation 13 table is
        # not embedded, so this stays pinned.
        e = env("[XYZ,H,D,I,F]=igrfmagm(1000,42.283,-71.35,"
                "decyear(2015,7,4),13);")
        np.testing.assert_allclose(
            e["XYZ"].ravel(),
            [1.9471e4, -0.5086e4, 4.8177e4], atol=1.0)

    @unittest.expectedFailure
    def test_d7_climate_models_remainder(self):
        self.assertIn("atmosnonstd", mr.BUILTINS)
        self.assertIn("atmosnrlmsise00", mr.BUILTINS)
        self.assertIn("atmoshwm", mr.BUILTINS)

    # ---------- D8 ----------
    def test_d8_warning_action(self):
        cases = [
            ("[T,a,P,rho]=atmoscoesa(90000);", True),
            ("[T,a,P,rho]=atmoscoesa(90000,'None');", False),
            ("[T,a,P,rho]=atmoscoesa(1000,'Warning');", False),
            ("h=atmospalt(200000);", True),
            ("h=atmospalt(200000,'None');", False),
            ("[gx,gy,gz]=gravityzonal([1000 0 0],'Earth',2,"
             "'Warning');", True),
            ("[gx,gy,gz]=gravityzonal([1000 0 0],'Earth',2,"
             "'None');", False),
            ("[gx,gy,gz]=gravitycentrifugal([1000 0 0],"
             "'Earth','Warning');", True),
        ]
        for src, warned in cases:
            e = env("lastwarn(''); " + src + " [m,i]=lastwarn;")
            self.assertEqual(bool(str(e["i"]).strip()), warned,
                             src)
        with self.assertRaises(Exception):
            env("[gx,gy,gz]=gravityzonal([1000 0 0],'Earth',2,"
                "'Error');")

    @unittest.expectedFailure
    def test_d8_planet_ephemeris_remainder(self):
        self.assertIn("planetEphemeris", mr.BUILTINS)

    def test_new_names_help_and_rejected(self):
        for name in ("gravitysphericalharmonic", "igrfmagm",
                     "wrldmagm", "decyear"):
            self.assertIn(name, mr.BUILTINS)
            help_text = mr.BUILTIN_HELP[name]
            self.assertIn("مثال:", help_text)
            example = help_text.split("مثال:")[-1].strip()
            e = env(example)
            self.assertIn("s", e, name)
        for name in ("equivalentairspeed", "tas2cas", "cas2tas",
                     "eas2tas", "tas2eas", "windspeed",
                     "speedOfSound", "dynamicPressure",
                     "atmosDensity", "atmosPressure",
                     "liftCoefficient", "dragCoefficient"):
            self.assertNotIn(name, mr.BUILTINS)


if __name__ == "__main__":
    unittest.main()
