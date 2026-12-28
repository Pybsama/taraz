#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 470 radar/Phased Array core fuzz (Lane 2).

Differential fuzz (three seeds 470470, 2718, 42) vs documented
MathWorks formulas and independent linear-domain physics in
fuzz_470.py (two-way t=2R/c, c/(2B), one-way Doppler, point-target
radar equation solved for SNR/Pt/R): 1,548 cases, 14,004 elements,
14,004 mismatches before (all 8 built names absent, exist=0) to 0
after.  Eleven undocumented candidate names were rejected
(range2bw, range2rngres, rngres2bw, dop2freq, freq2dop, rcsSphere,
rcsCylinder, rcsCone, rcsDisc, rcsTruncCone, rcsRectPlate; the
documented forms are bw2rangeres, rangeres2bw, rcssphere,
rcscylinder, rcsdisc, rcstruncone).  Defects D1-D6 catalogued in
fuzz470-fa.md were closed at step 473 (ext_compat473.py, see
compat473-fa.md): the eight neighbours and four RCS patterns
exist, radareqrng rejects the undocumented AtmosphericLoss (its
CustomFactor is documented and is a loss, so it subtracts), the
output is a J-by-1 column, scalar AtmosphericLoss is one-way and
doubled per the MathWorks page, and RangeBroadening belongs to
bw2rangeres/rangeres2bw only, not the deprecated bw2range.
"""
import math
import unittest

import numpy as np

import mr

C = 299792458.0
NAMES = ("range2time time2range bw2range dop2speed speed2dop "
         "radareqsnr radareqrng radareqpow").split()
REJECTED = ("range2bw range2rngres rngres2bw dop2freq freq2dop "
            "rcsSphere rcsCylinder rcsCone rcsDisc rcsTruncCone "
            "rcsRectPlate").split()
NEIGHBOURS = ("bw2rangeres rangeres2bw freq2wavelen wavelen2freq "
              "physconst range2beat beat2range radialspeed").split()
RCS_SHAPES = "rcssphere rcscylinder rcsdisc rcstruncone".split()


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestRadar470(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0] for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_conversions(self):
        e = env("t=range2time(1500);r=time2range(t);"
                "b=bw2range(1e6,3e8);"
                "d=speed2dop(35.76,299792458/24.15e9);"
                "v=dop2speed(d,299792458/24.15e9);")
        np.testing.assert_allclose(arr(e, "t"), [[3000 / C]])
        np.testing.assert_allclose(arr(e, "r"), [[1500]])
        np.testing.assert_allclose(arr(e, "b"), [[150]])
        np.testing.assert_allclose(arr(e, "d"), [[2880.7]], atol=0.05)
        np.testing.assert_allclose(arr(e, "v"), [[35.76]])

    def test_documented_examples(self):
        e = env("s=radareqsnr(299792458/1e9,50e3,1e6,0.2e-6);"
                "p=radareqpow(299792458/10e9,50e3,10,1e-6,"
                "'RCS',0.5,'Gain',30,'Ts',300,'Loss',3);"
                "q=radareqpow(299792458/10e9,[50e3 75e3],6,10e-6,"
                "'Gain',[40 20]);")
        np.testing.assert_allclose(arr(e, "s"), [[5.5868]], atol=1e-3)
        np.testing.assert_allclose(arr(e, "p"), [[2.2809e6]],
                                   rtol=1e-3)
        np.testing.assert_allclose(arr(e, "q"), [[4.9492e4]],
                                   rtol=1e-3)

    def test_eq_vector_units_roundtrip(self):
        e = env("s=radareqsnr(0.03,[50e3;100e3],1e6,1e-6,"
                "'RCS',[1 0.5]);"
                "r=radareqrng(0.03,s(1),1e6,1e-6,'UnitStr','km');"
                "p=radareqpow(0.03,50e3,s(1),1e-6);")
        self.assertEqual(arr(e, "s").shape, (2, 1))
        # SNR drops 40log10(2) dB plus 10log10(0.5) for RCS halving
        drop = 40 * math.log10(2) + 10 * math.log10(2)
        np.testing.assert_allclose(arr(e, "s")[0, 0]
                                   - arr(e, "s")[1, 0], drop)
        np.testing.assert_allclose(arr(e, "r"), [[50]], rtol=1e-9)
        np.testing.assert_allclose(arr(e, "p"), [[1e6]], rtol=1e-9)

    def test_invalid(self):
        for src in ("t=range2time(-1);", "r=bw2range(0);",
                    "v=dop2speed(100,0);",
                    "s=radareqsnr(0.03,50e3,1e6,1e-6,'Bogus',1);",
                    "r=radareqrng(0.03,6,1e6,1e-6,'UnitStr','ft');",
                    "p=radareqpow(0.03,[50e3;60e3],[1 2 3],1e-6);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    # D1 closed step 473: documented neighbours exist
    def test_d1_neighbours(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEIGHBOURS))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NEIGHBOURS))],
            [5] * len(NEIGHBOURS))

    # D2 closed step 473: documented RCS shape patterns exist
    def test_d2_rcs_shapes(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(RCS_SHAPES))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(RCS_SHAPES))],
            [5] * len(RCS_SHAPES))

    # D3 closed step 473: AtmosphericLoss is not documented for
    # radareqrng (only RCS/Ts/Gain/Loss/CustomFactor/UnitStr)
    def test_d3_rng_option_superset(self):
        with self.assertRaises(mr.EvalError):
            env("r=radareqrng(0.03,6,1e6,1e-6,"
                "'AtmosphericLoss',1);")

    # D4 closed step 473: output is a J-by-1 column (documented
    # column output of the radareq* family)
    def test_d4_output_shape(self):
        e = env("r=radareqrng(0.03,[6 10 14],1e6,1e-6);")
        self.assertEqual(arr(e, "r").shape, (3, 1))

    # D5 closed step 473: scalar AtmosphericLoss is the one-way
    # loss per MathWorks, so SNR drops by twice the scalar
    def test_d5_atmospheric_scalar(self):
        e = env("a=radareqsnr(0.03,50e3,1e6,1e-6);"
                "b=radareqsnr(0.03,50e3,1e6,1e-6,"
                "'AtmosphericLoss',2);")
        np.testing.assert_allclose(arr(e, "a") - arr(e, "b"), [[4]])

    # D6 closed step 473: RangeBroadening is documented on
    # bw2rangeres/rangeres2bw; deprecated bw2range has no option
    def test_d6_range_broadening(self):
        e = env("r=bw2rangeres(1e6,'RangeBroadening',1.3);"
                "b=rangeres2bw(r,'RangeBroadening',1.3);")
        np.testing.assert_allclose(arr(e, "r"),
                                   [[C * 1.3 / 2e6]])
        np.testing.assert_allclose(arr(e, "b"), [[1e6]])
        with self.assertRaises(mr.EvalError):
            env("r=bw2range(1e6,'RangeBroadening',1.3);")

if __name__ == "__main__":
    unittest.main()
