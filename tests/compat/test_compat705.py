#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 705 Radar Toolbox compatibility (Lane 1).

Closes/half-closes D1-D8 of fuzz702-fa.md in
ext_compat705.py: 9 overrides, 3 new documented names
(radarScenario, ap2beamwidth, depressionang; absence
verified against mr.BUILTINS at 5569 before building).
Contracts from official MathWorks pages: aperture2swath
r-by-lambda matrix, flat Earth; sarlen(v,t) matrix,
spotlight CoherentIntegrationAngle, stripmap
AzimuthBroadening (documented 216.6667); sarinttime
(v,synlen) and (r,lambda,v,azres) (1.4990);
sarpointdopbw/sarbeamwidth name-values and second
output (0.0172/0.0191); ap2beamwidth 180*lambda/(pi*d);
grazingang/depressionang (H,R,MODEL,Re) with
TargetHeight name-value only; radareqsar* path terms
scalar/J-by-1 one-way or 1-by-2/J-by-2 transmit+receive;
radarScenario IsEarthCentered/UpdateRate/StopTime.
Undocumented names rejected and pinned.  Seeded fuzz
(three seeds) against an independent pure-Python
analytic reference; fuzz702 basket re-run separately.
Remainder pins D1-D8 expectedFailure below.
"""
import math
import random
import unittest

import numpy as np

import mr

NEW = "radarScenario ap2beamwidth depressionang".split()
OVERRIDES = ("aperture2swath sarlen sarinttime "
             "sarpointdopbw sarbeamwidth grazingang "
             "radareqsarsnr radareqsarpow "
             "radareqsarrng").split()
REJECTED = ("radarTransceiver eclipsingloss "
            "arrayscanloss beamdwellfactor matchingloss "
            "landroughness radarpropfactor aperture2Swath "
            "sarLen depressionAng radarscenario").split()
C = 299792458.0
KB = 1.380649e-23
RE_EFF = 8477361.54596417


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def ref_sar_snr(r, lam, pt, tau, rg, ag, gain=20.0,
                rcs=1.0, ts=290.0, adj=0.0):
    return 10 * math.log10(
        pt * tau * (10 ** (gain / 10)) ** 2 * lam ** 2
        * rcs / ((4 * math.pi) ** 3 * KB * ts * r ** 4)
        * 10 ** ((rg + ag + adj) / 10))


def ref_angles(h, rng, tgt=0.0, re=RE_EFF):
    rs, rt = re + h, re + tgt
    theta = math.acos((rt ** 2 + rs ** 2 - rng ** 2)
                      / (2 * rt * rs))
    graz = math.degrees(math.atan2(
        rs * math.cos(theta) - rt, rs * math.sin(theta)))
    dep = math.degrees(math.atan2(
        rs - rt * math.cos(theta), rt * math.sin(theta)))
    return graz, dep


class TestCompat705(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 3)
        self.assertEqual(len(OVERRIDES), 9)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 11)  # platform: documented in Sensor Fusion, added step 706
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW + OVERRIDES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        e = env(
            "s=[sarlen(10e3,0.05,3,'AzimuthBroadening',"
            "1.3) sarinttime(10e3,0.0299792458,100,1) "
            "grazingang(300,1e3)]; "
            "[h,f]=sarbeamwidth(0.05,75,"
            "'AzimuthBroadening',0.9); w=[h f]; "
            "[a,b]=aperture2swath([5e3;10e3],"
            "[0.03 0.05],[1 2],30); m=a; n=b; "
            "sc=radarScenario('UpdateRate',100,"
            "'StopTime',1.2); u=sc.UpdateRate;")
        np.testing.assert_allclose(
            get(e).ravel(), [216.6667, 1.4990, 17.4544],
            rtol=2e-4, atol=2e-4)
        np.testing.assert_allclose(
            get(e, "w").ravel(), [0.0172, 0.0191],
            atol=1e-4)
        self.assertEqual(get(e, "m").shape, (2, 2))
        np.testing.assert_allclose(
            get(e, "m"),
            np.outer([5e3, 10e3], [0.03, 0.05])
            / math.sin(math.radians(30)))
        np.testing.assert_allclose(
            get(e, "n"),
            np.outer([5e3, 10e3], [0.03, 0.05]) / 2)
        self.assertEqual(float(get(e, "u").ravel()[0]), 100)
        # Jx2 path terms: tx+rx per row; 1x2 broadcast
        e = env(
            "s=radareqsarsnr([50e3;60e3],0.03,5e3,1e-6,"
            "10,10,'AtmosphericLoss',[1 2;3 4],"
            "'PropagationFactor',[0.5 0.25]);")
        base1 = ref_sar_snr(50e3, 0.03, 5e3, 1e-6, 10, 10)
        base2 = ref_sar_snr(60e3, 0.03, 5e3, 1e-6, 10, 10)
        np.testing.assert_allclose(
            get(e).ravel(),
            [base1 - 3 + 0.75, base2 - 7 + 0.75],
            rtol=1e-12)
        # validation errors
        for src in (
                "s=sarlen(10e3);",
                "s=grazingang(300,1e3,'Curved',8500000,10);",
                "s=grazingang([300 400],[1e3;2e3]);",
                "s=depressionang(300,100);",
                "s=ap2beamwidth(-1,0.03);",
                "s=radarScenario('Bogus',1);",
                "s=radareqsarsnr([50e3;60e3],0.03,5e3,"
                "1e-6,10,10,'AtmosphericLoss',[1 2 3]);",
                "s=sarbeamwidth(0.03,150,'Bogus',1);"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        for seed in (705, 1705, 2705):
            rng = random.Random(seed)
            for _case in range(120):
                r1, r2 = (rng.uniform(2e3, 3e5)
                          for _ in range(2))
                lam1, lam2 = (rng.uniform(0.01, 0.3)
                              for _ in range(2))
                v = rng.uniform(20, 8000)
                t = rng.uniform(0.01, 5)
                daz = rng.uniform(0.5, 6)
                azb = rng.uniform(0.8, 1.5)
                azres = rng.uniform(0.3, 5)
                length = rng.uniform(10, 2000)
                h = rng.uniform(100, 20000)
                rng_m = h + rng.uniform(100, 2e5)
                tgt = rng.uniform(0, 50)
                graz = rng.uniform(5, 80)
                a1, a2 = (rng.uniform(0, 3) for _ in range(2))
                e = env(
                    f"[a,b]=aperture2swath([{r1!r};{r2!r}],"
                    f"[{lam1!r} {lam2!r}],[{daz!r} "
                    f"{daz * 2!r}],{graz!r}); "
                    f"s=[sarlen({v!r},{t!r}) "
                    f"sarlen({r1!r},{lam1!r},{daz!r},"
                    f"'AzimuthBroadening',{azb!r}) "
                    f"sarinttime({v!r},{length!r}) "
                    f"sarinttime({r1!r},{lam1!r},{v!r},"
                    f"{azres!r}) "
                    f"sarpointdopbw({v!r},{azres!r},"
                    f"'AzimuthBroadening',{azb!r}) "
                    f"ap2beamwidth({daz!r},{lam1!r}) "
                    f"grazingang({h!r},{rng_m!r},"
                    f"'TargetHeight',{tgt!r}) "
                    f"depressionang({h!r},{rng_m!r},"
                    f"'TargetHeight',{tgt!r})]; "
                    f"[hp,fn]=sarbeamwidth({lam1!r},"
                    f"{length!r},'AzimuthBroadening',"
                    f"{azb!r}); w=[hp fn]; "
                    f"q=radareqsarsnr([{r1!r};{r2!r}],"
                    f"{lam1!r},5e3,1e-6,10,10,"
                    f"'AtmosphericLoss',[{a1!r} {a2!r};"
                    f"{a2!r} {a1!r}]);")
                graz_w, dep_w = ref_angles(h, rng_m, tgt)
                want = np.array([
                    v * t,
                    azb * r1 * lam1 / daz,
                    length / v,
                    r1 * lam1 / (2 * v * azres),
                    azb * v / azres,
                    180 * lam1 / (math.pi * daz),
                    graz_w, dep_w])
                fnbw = math.degrees(lam1 / (2 * length))
                pairs = (
                    (get(e, "a"),
                     np.outer([r1, r2], [lam1, lam2])
                     / (daz * math.sin(
                         math.radians(graz)))),
                    (get(e, "b"),
                     np.outer([r1, r2], [lam1, lam2])
                     / (2 * daz)),
                    (get(e).ravel(), want),
                    (get(e, "w").ravel(),
                     np.array([azb * fnbw, fnbw])),
                    (get(e, "q").ravel(),
                     np.array([
                         ref_sar_snr(r1, lam1, 5e3, 1e-6,
                                     10, 10,
                                     adj=-(a1 + a2)),
                         ref_sar_snr(r2, lam1, 5e3, 1e-6,
                                     10, 10,
                                     adj=-(a1 + a2))])))
                cases += 1
                for got, exp in pairs:
                    elements += exp.size
                    if got.shape != exp.shape or not \
                            np.allclose(got, exp, rtol=1e-9,
                                        atol=1e-9):
                        mismatches += 1
        print(f"fuzz705 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 remainder pins ----
    @unittest.expectedFailure
    def test_d1_equation_matrix_broadcast(self):
        e = env("s=radareqsarsnr([50e3;60e3],0.03,"
                "[5e3 6e3],1e-6,10,10);")
        self.assertEqual(get(e).shape, (2, 2))

    @unittest.expectedFailure
    def test_d2_sarlen_spotlight_default(self):
        e = env("s=sarlen(10e3);")
        self.assertGreater(float(get(e).ravel()[0]), 0)

    @unittest.expectedFailure
    def test_d3_cone_angle_sin1(self):
        e = env("s=sarchirprate(10e3,0.03,100,60);")
        np.testing.assert_allclose(
            get(e).ravel(),
            [2 * 100 ** 2 / (0.03 * 10e3)
             * math.sin(math.radians(60))])

    @unittest.expectedFailure
    def test_d4_eclipsing_energy_square(self):
        e = env("s=eclipsingfactor(1000,0.1,1000);")
        ru = C / 2000
        frac = min(1.0, 1000 / (0.1 * ru))
        np.testing.assert_allclose(
            get(e).ravel(), [20 * math.log10(frac)])

    @unittest.expectedFailure
    def test_d5_grazingang_positional_target(self):
        e = env("s=grazingang(300,1e3,'Curved',8500000,10);")
        np.testing.assert_allclose(get(e).ravel(), [17.0],
                                   atol=0.01)

    @unittest.expectedFailure
    def test_d6_aperture2swath_curved(self):
        e = env("[a,b]=aperture2swath(600e3,0.03,[1 5],"
                "30); s=a;")
        flat = 600e3 * 0.03 / math.sin(math.radians(30))
        self.assertNotAlmostEqual(float(get(e).ravel()[0]),
                                  flat, places=3)

    @unittest.expectedFailure
    def test_d7_platform_engine(self):
        e = env("sc=radarScenario(); p=platform(sc); s=1;")
        np.testing.assert_allclose(get(e).ravel(), [1])

    @unittest.expectedFailure
    def test_d8_search_path_term_jx2(self):
        e = env("s=radareqsearchsnr([50e3;60e3],3e6,1,10,"
                "'AtmosphericLoss',[1 2;3 4]);")
        self.assertEqual(get(e).shape, (2, 1))


if __name__ == "__main__":
    unittest.main()
