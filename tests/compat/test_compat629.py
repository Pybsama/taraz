#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 629 Phased Array / Radar compatibility
(D1-D8 of step 626).  Six overrides in ext_compat629.py
(effearthradius, horizonrange, rangeangle, cart2sphvec,
sph2cartvec, npwgnthresh), zero new names; azelaxes (D7)
and shnidman (D2) code untouched.  Independent witnesses:
five documented MathWorks effearthradius CRPL examples,
documented rangeangle refaxes example, analytic two-ray
mirror geometry, analytic horizon tangents, analytic
spherical basis pages, orientation-axes identity for
azelaxes, elementwise npwgnthresh against the scalar form.
Remainder pinned expectedFailure: shnidman C2 documented
value (D2).
"""
import math
import unittest

import numpy as np

import mr

OVERRIDES = ("effearthradius horizonrange rangeangle "
             "cart2sphvec sph2cartvec npwgnthresh").split()
REJECTED = ("albersheim2 shnidmanSNR rocCurve "
            "npwgnThreshold pulseIntegrate fsplDb "
            "apertureGain gainAperture horizonDist "
            "azelToUv rangeAngle2 matchingGainDb").split()
R_EARTH = 6371000.0


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


class TestCompat629(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in OVERRIDES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_d1_documented_examples(self):
        cases = [
            ("s=effearthradius([100e3,200e3],[0],"
             "[8e3,9e3]);", [7.4342e6, 7.3525e6]),
            ("s=effearthradius([100e3,200e3],[0,0],"
             "[8e3,9e3],'SurfaceRefractivity',100);",
             [6.3582e6, 6.3582e6]),
            ("s=effearthradius([100e3,200e3],[0,0],"
             "[8e3,9e3],'SurfaceRefractivity',350,"
             "'BreakPointAltitude',10000);",
             [7.5877e6, 7.4917e6]),
            ("s=effearthradius([100e3,200e3],0,[8e3,9e3],"
             "'SurfaceRefractivity',375,"
             "'BreakPointAltitude',10e3,"
             "'BreakPointRefractivity',300);",
             [6.6962e6, 6.6930e6]),
            ("s=effearthradius([100e3,200e3],[0,0],"
             "[8e3,9e3],'SurfaceRefractivity',350,"
             "'BreakPointAltitude',1000,"
             "'BreakPointRefractivity',300);",
             [7.7113e6, 7.5724e6]),
        ]
        for src, want in cases:
            np.testing.assert_allclose(
                get(env(src)).ravel(), want, atol=5e2)
        e = env("[r,k]=effearthradius([100e3,200e3],[0,0],"
                "[8e3,9e3],'SurfaceRefractivity',350,"
                "'BreakPointAltitude',1000,"
                "'BreakPointRefractivity',300); s=k;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1.2104, 1.1886],
                                   atol=5e-4)
        # gradient form unchanged from step 626
        e = env("s=effearthradius();")
        self.assertAlmostEqual(get(e).ravel()[0], 8.4774e6,
                               delta=5e2)

    @unittest.expectedFailure
    def test_d2_shnidman_documented(self):
        # C2 correction not recoverable from the single
        # documented value; residual 0.008 dB at step 626.
        s = get(env("s=shnidman(0.9,1e-6,10,2);"))
        self.assertAlmostEqual(s.ravel()[0], 6.1583,
                               delta=1e-4)

    def test_d3_rangeangle_refaxes(self):
        e = env("targetpos=[1000;2000;50];"
                " origin=[100;100;10];"
                " refaxes=[1/sqrt(2) -1/sqrt(2) 0;"
                "1/sqrt(2) 1/sqrt(2) 0;0 0 1];"
                " [r,a]=rangeangle(targetpos,origin,"
                "refaxes); s=[r;a];")
        np.testing.assert_allclose(
            get(e).ravel(), [2102.8, 19.6538, 1.0900],
            atol=5e-2)
        e = env("ax(:,:,1)=eye(3);"
                " ax(:,:,2)=[0 -1 0;1 0 0;0 0 1];"
                " [r,a]=rangeangle([1000 1000;0 0;0 0],"
                "[0;0;0],ax); s=a;")
        np.testing.assert_allclose(
            get(e), [[0, -90], [0, 0]], atol=1e-9)

    def test_d4_rangeangle_tworay(self):
        e = env("[r,a]=rangeangle([1000;0;10],[0;0;10],"
                "'two-ray'); s=[r;a];")
        want_r = [1000.0, math.hypot(1000, 20)]
        want_el = [0.0, math.degrees(math.atan2(-20, 1000))]
        np.testing.assert_allclose(get(e)[0], want_r,
                                   atol=1e-9)
        np.testing.assert_allclose(get(e)[2], want_el,
                                   atol=1e-9)
        e = env("[r,a]=rangeangle([1000;0;10],[0;0;10],"
                "'freespace'); s=size(r,2);")
        self.assertEqual(get(e).ravel()[0], 1)

    def test_d5_horizonrange_options(self):
        e = env("s=horizonrange(100,"
                "'EffectiveEarthRadius',6371000);")
        self.assertAlmostEqual(
            get(e).ravel()[0],
            math.sqrt(2 * R_EARTH * 100 + 100 ** 2),
            delta=1e-6)
        re = R_EARTH / (1 - 39e-9 * R_EARTH)
        e = env("s=horizonrange(100,50,"
                "'SurfaceHeight',10);")
        want = (math.sqrt((re + 100) ** 2 - (re + 10) ** 2)
                + math.sqrt((re + 50) ** 2
                            - (re + 10) ** 2))
        self.assertAlmostEqual(get(e).ravel()[0], want,
                               delta=1e-6)
        # default form unchanged from step 626
        e = env("s=horizonrange(100);")
        self.assertAlmostEqual(
            get(e).ravel()[0],
            math.sqrt(2 * re * 100 + 100 ** 2), delta=1e-6)

    def test_d6_sphvec_pages(self):
        e = env("vs(:,:,1)=[1 0;0 1;0 0];"
                " vs(:,:,2)=[1 0;0 1;0 0];"
                " vr=sph2cartvec(vs,[20 90],[2 35]);"
                " s=vr(:,:,1); t=vr(:,:,2);")
        az, el = math.radians(20), math.radians(2)
        e_az = [-math.sin(az), math.cos(az), 0]
        e_el = [-math.sin(el) * math.cos(az),
                -math.sin(el) * math.sin(az), math.cos(el)]
        np.testing.assert_allclose(
            get(e), np.column_stack([e_az, e_el]), atol=1e-12)
        np.testing.assert_allclose(
            get(e, "t"),
            [[-1, 0], [0, -math.sin(math.radians(35))],
             [0, math.cos(math.radians(35))]], atol=1e-12)
        e = env("v(:,:,1)=[1 2;3 4;5 6];"
                " v(:,:,2)=[6 5;4 3;2 1];"
                " s=size(cart2sphvec(v,[0 45],[45 45]));"
                " w=sph2cartvec(cart2sphvec(v,[0 45],"
                "[45 45]),[0 45],[45 45]);"
                " t=w(:,:,2);")
        np.testing.assert_allclose(get(e).ravel(), [3, 2, 2])
        np.testing.assert_allclose(
            get(e, "t"), [[6, 5], [4, 3], [2, 1]],
            atol=1e-12)

    def test_d7_azelaxes_order(self):
        e = env("s=azelaxes(0,0);")
        np.testing.assert_allclose(get(e), np.eye(3),
                                   atol=1e-12)
        e = env("s=azelaxes(90,0);")
        np.testing.assert_allclose(
            get(e), [[0, -1, 0], [1, 0, 0], [0, 0, 1]],
            atol=1e-12)
        e = env("s=azelaxes(30,20);")
        m = get(e)
        np.testing.assert_allclose(m @ m.T, np.eye(3),
                                   atol=1e-12)
        self.assertAlmostEqual(np.linalg.det(m), 1.0,
                               delta=1e-12)

    def test_d8_npwgnthresh_vector(self):
        e = env("s=npwgnthresh([0.01 0.001;0.1 0.0001],"
                "3,'noncoherent');")
        want = np.array([[get(env(
            f"s=npwgnthresh({p!r},3,'noncoherent');")
        ).ravel()[0] for p in row]
            for row in ([0.01, 0.001], [0.1, 0.0001])])
        np.testing.assert_allclose(get(e), want, atol=1e-12)
        e = env("s=npwgnthresh([0.6 0.9],1,'real',"
                "'linear');")
        self.assertEqual(get(e).size, 2)
        self.assertTrue(np.all(get(e) >= 0))

    def test_d8_npwgnthresh_db_high_pfa(self):
        # dB at pfa>=0.5 loses the erfcinv sign (documented
        # as invalid, 'linear' is the documented route);
        # vector form must still match the scalar form.
        e = env("s=npwgnthresh([0.6 0.9],1,'real');")
        want = [get(env(f"s=npwgnthresh({p},1,'real');")
                    ).ravel()[0] for p in (0.6, 0.9)]
        np.testing.assert_allclose(get(e).ravel(), want,
                                   atol=1e-12)


if __name__ == "__main__":
    unittest.main()
