#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 473 radar defect closure D1-D6 (Lane 1).

Contracts from MathWorks pages read 2026-12-26 (bw2rangeres,
freq2wavelen, physconst, beat2range, radareqsnr, radareqrng,
radareqpow, rcssphere, rcscylinder, rcsdisc, rcstruncone, plus
range2beat/radialspeed examples).  Documented numeric examples:
bw2rangeres(20e6)=7.4948, sonar bw2rangeres(2e3,1520)=0.38,
RangeBroadening 2.0 on [10e6 20e6] -> [29.9792 14.9896],
freq2wavelen([3e9 4e9])=[0.0999 0.0749], beat2range example
9.9931 m, radareqsnr 5.5868 dB, radareqrng 4.1057e4 and
1.9426e5 m.  CustomFactor is a documented loss (subtracts);
AtmosphericLoss/PropagationFactor are documented for
radareqsnr/radareqpow but not radareqrng; scalar
AtmosphericLoss/PropagationFactor are one-way (doubled).
RCS peaks are the literature physical-optics values (disc
4*pi*A^2/lambda^2, cylinder 2*pi*r*h^2/lambda, sphere Mie with
Rayleigh/optical limits); the default az/el grid is a house
contract, unverified against live MATLAB.
"""
import math
import unittest

import numpy as np

import mr

C = 299792458.0
NEW = ("bw2rangeres rangeres2bw freq2wavelen wavelen2freq "
       "physconst range2beat beat2range radialspeed rcssphere "
       "rcscylinder rcsdisc rcstruncone").split()
REJECTED = ("range2bw range2rngres rngres2bw dop2freq freq2dop "
            "rcsSphere rcsCylinder rcsCone rcsDisc rcsTruncCone "
            "rcsRectPlate").split()


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


class TestCompat473(unittest.TestCase):
    def test_exist_new_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEW))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0] for i in range(len(NEW))],
                         [5] * len(NEW))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_bw_rangeres_documented(self):
        e = env("a=bw2rangeres(20e6);b=bw2rangeres(2e3,1520);"
                "d=bw2rangeres([10e6,20e6],physconst('Lightspeed'),"
                "'RangeBroadening',2.0);"
                "f=rangeres2bw(a);g=rangeres2bw(0.38,1520);"
                "h=bw2rangeres(1e6,'RangeBroadening',1.3);")
        np.testing.assert_allclose(arr(e, "a"), [[7.4948]], atol=1e-4)
        np.testing.assert_allclose(arr(e, "b"), [[0.38]])
        np.testing.assert_allclose(arr(e, "d"),
                                   [[29.9792, 14.9896]], atol=1e-4)
        np.testing.assert_allclose(arr(e, "f"), [[20e6]])
        np.testing.assert_allclose(arr(e, "g"), [[2e3]])
        np.testing.assert_allclose(arr(e, "h"), [[C * 1.3 / 2e6]])

    def test_freq_wavelen_physconst(self):
        e = env("l=freq2wavelen([3e9,4e9]);"
                "[l2,c2]=freq2wavelen(4e9,3.0e8);"
                "f=wavelen2freq(l);"
                "c=physconst('LightSpeed');"
                "k=physconst('Boltzmann');"
                "r=physconst('EarthRadius');"
                "lam=physconst('LightSpeed')/1e9;")
        np.testing.assert_allclose(arr(e, "l"),
                                   [[0.0999, 0.0749]], atol=1e-4)
        np.testing.assert_allclose(arr(e, "l2"), [[0.075]])
        np.testing.assert_allclose(arr(e, "c2"), [[3e8]])
        np.testing.assert_allclose(arr(e, "f"), [[3e9, 4e9]])
        np.testing.assert_allclose(arr(e, "c"), [[C]])
        np.testing.assert_allclose(arr(e, "k"), [[1.3806504e-23]])
        np.testing.assert_allclose(arr(e, "r"), [[6371000]])
        np.testing.assert_allclose(arr(e, "lam"), [[0.2998]],
                                   atol=1e-4)

    def test_beat_and_radialspeed(self):
        e = env("slope=30e6/2e-3;r=beat2range(1e3,slope);"
                "fb=range2beat(r,slope);"
                "t=beat2range([2000 0],slope);"
                "v=radialspeed([5000;8000;0],[-30;-45;0],"
                "[1000;1000;0]);"
                "w=radialspeed([100;0;0],[10;0;0]);"
                "u=radialspeed([100;0;0;],[0;0;0],[0;0;0],"
                "[10;0;0]);")
        np.testing.assert_allclose(arr(e, "r"), [[9.9931]],
                                   atol=1e-4)
        np.testing.assert_allclose(arr(e, "fb"), [[1e3]])
        # triangular pair: (2000-0)/2 = 1000 Hz beat
        np.testing.assert_allclose(arr(e, "t"), arr(e, "r"))
        # approaching target: positive, 435000/sqrt(65e6)
        np.testing.assert_allclose(
            arr(e, "v"), [[435000 / math.sqrt(65e6)]])
        np.testing.assert_allclose(arr(e, "w"), [[-10]])
        np.testing.assert_allclose(arr(e, "u"), [[10]])

    def test_radar_eq_documented_examples(self):
        e = env("lam=physconst('LightSpeed')/10e9;"
                "mx=radareqrng(lam,6,1e6,10e-6);"
                "mx2=radareqrng(lam,6,1e6,10e-6,'Gain',40,"
                "'RCS',0.1,'Loss',3);"
                "s=radareqsnr(physconst('LightSpeed')/1e9,50e3,"
                "1e6,0.2e-6);")
        np.testing.assert_allclose(arr(e, "mx"), [[4.1057e4]],
                                   rtol=1e-4)
        np.testing.assert_allclose(arr(e, "mx2"), [[1.9426e5]],
                                   rtol=1e-4)
        np.testing.assert_allclose(arr(e, "s"), [[5.5868]],
                                   atol=1e-3)

    def test_option_contracts(self):
        e = env("a=radareqsnr(0.03,50e3,1e6,1e-6);"
                "b=radareqsnr(0.03,50e3,1e6,1e-6,"
                "'CustomFactor',2);"
                "d=radareqsnr(0.03,50e3,1e6,1e-6,"
                "'PropagationFactor',1.5);"
                "f=radareqsnr(0.03,50e3,1e6,1e-6,"
                "'AtmosphericLoss',[1 3]);"
                "g=radareqsnr(0.03,50e3,1e6,1e-6,"
                "'PropagationFactor',[1 2]);"
                "p0=radareqpow(0.03,50e3,10,1e-6);"
                "p1=radareqpow(0.03,50e3,10,1e-6,"
                "'CustomFactor',3);"
                "r0=radareqrng(0.03,6,1e6,1e-6);"
                "r1=radareqrng(0.03,6,1e6,1e-6,"
                "'CustomFactor',4);")
        # CustomFactor is a loss: SNR down, power/range worse
        np.testing.assert_allclose(arr(e, "a") - arr(e, "b"), [[2]])
        # one-way PropagationFactor doubled, added
        np.testing.assert_allclose(arr(e, "d") - arr(e, "a"), [[3]])
        # tx+rx pairs sum
        np.testing.assert_allclose(arr(e, "a") - arr(e, "f"), [[4]])
        np.testing.assert_allclose(arr(e, "g") - arr(e, "a"), [[3]])
        np.testing.assert_allclose(arr(e, "p1") / arr(e, "p0"),
                                   [[10 ** 0.3]])
        np.testing.assert_allclose(arr(e, "r1") / arr(e, "r0"),
                                   [[10 ** (-0.1)]])
        for src in ("r=radareqrng(0.03,6,1e6,1e-6,"
                    "'AtmosphericLoss',1);",
                    "r=radareqrng(0.03,6,1e6,1e-6,"
                    "'PropagationFactor',1);"):
            with self.assertRaises(mr.EvalError):
                env(src)

    def test_rcs_sphere_mie(self):
        e = env("[p,az,el]=rcssphere(0.2,299792458,4.5e9);"
                "sz=size(p);"
                "q=rcssphere(1,299792458,299792458/(2*pi)*0.01,"
                "0,0);"
                "w=rcssphere(1,299792458,299792458/(2*pi)*100,"
                "0,0);")
        self.assertEqual(arr(e, "sz").tolist(), [[181, 361]])
        self.assertEqual(arr(e, "az").shape, (1, 361))
        self.assertEqual(arr(e, "el").shape, (1, 181))
        # constant over directions
        self.assertAlmostEqual(float(np.ptp(arr(e, "p"))), 0.0)
        # Rayleigh limit sigma/(pi r^2) = 9 (kr)^4, kr=0.01
        np.testing.assert_allclose(arr(e, "q") / math.pi,
                                   [[9e-8]], rtol=1e-3)
        # optical limit sigma -> pi r^2, kr=100
        np.testing.assert_allclose(arr(e, "w") / math.pi,
                                   [[1.0]], atol=0.01)

    def test_rcs_disc_cylinder(self):
        lam = C / 4.5e9
        e = env("p=rcsdisc(0.225,299792458,4.5e9,0,90);"
                "q=rcsdisc(0.225,299792458,4.5e9,0,0);"
                "cyl=rcscylinder(0.125,0.125,1,299792458,4.5e9,"
                "0,0);"
                "ell=rcscylinder(0.125,0.09,1,299792458,4.5e9,"
                "[0 90],0);"
                "kn=rcscylinder(0.125,0.125,1,299792458,4.5e9,"
                "0,90,'model','Knott');"
                "sw=rcscylinder(0.125,0.125,1,299792458,4.5e9,"
                "0,90);")
        peak = 4 * math.pi * (math.pi * 0.225 ** 2) ** 2 / lam ** 2
        np.testing.assert_allclose(arr(e, "p"), [[peak]])
        np.testing.assert_allclose(arr(e, "q"), [[0.0]])
        np.testing.assert_allclose(
            arr(e, "cyl"), [[2 * math.pi * 0.125 / lam]])
        # elliptical curvature radius b^2/a at az=0, a^2/b at az=90
        np.testing.assert_allclose(
            arr(e, "ell"),
            [[2 * math.pi * (0.09 ** 2 / 0.125) / lam,
              2 * math.pi * (0.125 ** 2 / 0.09) / lam]])
        # Knott adds the end cap at el=90; small-wavelength is 0
        cap = 4 * math.pi * (math.pi * 0.125 ** 2) ** 2 / lam ** 2
        np.testing.assert_allclose(arr(e, "kn"), [[cap]])
        np.testing.assert_allclose(arr(e, "sw"), [[0.0]], atol=1e-12)

    def test_rcs_frustum(self):
        lam = C / 4.5e9
        e = env("[p,az,el]=rcstruncone(0.09,0.125,1,299792458,"
                "4.5e9);sz=size(p);"
                "cone=rcstruncone(0,0.2,0.5,299792458,4.5e9,0,"
                "[-90 -20 90]);"
                "cyl=rcstruncone(0.125,0.125,1,299792458,4.5e9,"
                "0,0);")
        self.assertEqual(arr(e, "sz").tolist(), [[181, 361]])
        cone = arr(e, "cone").ravel()
        self.assertAlmostEqual(cone[0], 0.0)
        # specular side near el=-atan(0.2/0.5)=-21.8 deg beats
        # the apex view; base disc peak at el=90 is analytic
        self.assertGreater(cone[1], 0.5)
        cap = 4 * math.pi * (math.pi * 0.2 ** 2) ** 2 / lam ** 2
        np.testing.assert_allclose(cone[2], cap, rtol=1e-9)
        # cylinder limit near the analytic side value (PO
        # oscillation around the geometrical-optics envelope)
        np.testing.assert_allclose(
            arr(e, "cyl"), [[2 * math.pi * 0.125 / lam]],
            rtol=0.05)

    def test_invalid(self):
        for src in ("r=bw2rangeres(0);",
                    "r=bw2rangeres(1e6,'RangeBroadening',0);",
                    "r=bw2range(1e6,'RangeBroadening',1.3);",
                    "b=rangeres2bw(-1);",
                    "l=freq2wavelen(0);",
                    "f=wavelen2freq(-0.1);",
                    "x=physconst('Planck');",
                    "fb=range2beat(100,0);",
                    "r=beat2range([1 2 3],1e13);",
                    "v=radialspeed([0;0;0],[1;0;0]);",
                    "p=rcssphere(0,299792458,4.5e9);",
                    "p=rcsdisc(0.2,299792458,4.5e9,0,91);",
                    "p=rcscylinder(0.1,0.2,1,299792458,4.5e9,0,0,"
                    "'model','Knott');",
                    "p=rcstruncone(0.1,0,1,299792458,4.5e9);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)

    def test_help_examples_run(self):
        names = NEW + ["radareqsnr", "radareqrng", "radareqpow"]
        for nm in names:
            help_text = mr.BUILTIN_HELP[nm]
            examples = [ln.split("مثال:", 1)[1].strip()
                        for ln in help_text.splitlines()
                        if "مثال:" in ln]
            self.assertTrue(examples, nm)
            for ex in examples:
                env(ex + ";")


if __name__ == "__main__":
    unittest.main()
