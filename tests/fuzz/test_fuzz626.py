#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 626 Phased Array / Radar remainder.

24 documented names, all absent at lane start (builtin
4980): albersheim, shnidman, rocsnr, rocpfa, rocinterp,
npwgnthresh, pulsint, fspl, aperture2gain, gain2aperture,
effearthradius, horizonrange, azel2uv, uv2azel,
azel2phitheta, phitheta2azel, phitheta2uv, uv2phitheta,
cart2sphvec, sph2cartvec, azelaxes, rangeangle,
matchinggain, noisepow.  Contracts from official
MathWorks pages.  Seeded fuzz (three seeds) against
independent references written separately here: exact
detection distributions (SciPy ncx2/gamma/erfc and
Gauss-Laguerre mixture quadrature with different node
count), exact SNR inversion by bisection for the
Albersheim/Shnidman approximations, analytic geometry
and propagation formulas.  Twelve undocumented names
rejected.  Deviations D1-D8 in fuzz626-fa.md, pinned
expectedFailure.
"""
import math
import unittest

import numpy as np
from scipy import special, stats

import mr

NAMES = ("albersheim shnidman rocsnr rocpfa rocinterp "
         "npwgnthresh pulsint fspl aperture2gain "
         "gain2aperture effearthradius horizonrange "
         "azel2uv uv2azel azel2phitheta phitheta2azel "
         "phitheta2uv uv2phitheta cart2sphvec sph2cartvec "
         "azelaxes rangeangle matchinggain noisepow").split()
REJECTED = ("albersheim2 shnidmanSNR rocCurve "
            "npwgnThreshold pulseIntegrate fsplDb "
            "apertureGain gainAperture horizonDist "
            "azelToUv rangeAngle2 matchingGainDb").split()
R_EARTH = 6371000.0


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    if x.size == 0:
        return "[]"
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row) for row in x) + "]"


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def pd_ref(snr_db, pfa, n, st):
    """Independent exact Pd reference."""
    chi = 10 ** (snr_db / 10.0)
    if st == "nonfluctuatingcoherent":
        return 0.5 * special.erfc(
            special.erfcinv(2 * pfa) - math.sqrt(n * chi))
    thr = stats.gamma.isf(pfa, n)
    if st == "nonfluctuatingnoncoherent":
        return stats.ncx2.sf(2 * thr, 2 * n, 2 * n * chi)
    if st == "swerling2":
        return special.gammaincc(n, thr / (1 + chi))
    if st == "swerling4":
        return special.gammaincc(2 * n, 2 * thr / (1 + chi))
    from scipy.integrate import quad
    if st == "swerling1":
        pdf = lambda s: math.exp(-s)
    else:  # swerling3: Gamma(2, 1/2)
        pdf = lambda s: 4 * s * math.exp(-2 * s)
    val, _ = quad(
        lambda s: pdf(s) * stats.ncx2.sf(
            2 * thr, 2 * n, 2 * n * chi * s),
        0, np.inf, epsabs=1e-12, limit=200)
    return float(val)


def snr_exact(pd, pfa, n, st):
    lo, hi = -20.0, 60.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if pd_ref(mid, pfa, n, st) < pd:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


class TestFuzz626(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_documented_examples(self):
        cases = [
            ("s=albersheim(0.9,1e-6);", 13.11, 5e-3),
            ("s=npwgnthresh(0.01,1,'real');", 7.3335, 5e-5),
            ("s=effearthradius();", 8.4774e6, 5e2),
            ("s=effearthradius(-40e-9);", 8.5498e6, 5e2),
            ("s=noisepow(10e3,1,300);", 5.2144e-17, 5e-21),
            ("s=matchinggain(100e-6,5e6,1.3);", 25.6897, 5e-5),
        ]
        for src, want, tol in cases:
            self.assertAlmostEqual(
                get(env(src)).ravel()[0], want, delta=tol,
                msg=src)
        e = env("[r,a]=rangeangle([1000;2000;50]);"
                " s=[r a'];")
        np.testing.assert_allclose(
            get(e).ravel(), [2236.6, 63.4349, 1.2810],
            atol=5e-2)
        e = env("[r,a]=rangeangle([1000;2000;50],"
                "[100;100;10]); s=[r a'];")
        np.testing.assert_allclose(
            get(e).ravel(), [2102.8, 64.6538, 1.0900],
            atol=5e-2)
        e = env("s=azel2uv([30;0]);")
        np.testing.assert_allclose(get(e).ravel(), [0.5, 0],
                                   atol=1e-12)

    def test_fuzz(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-8):
            nonlocal cases, elements, mismatches
            got = np.asarray(got, dtype=float).ravel()
            want = np.asarray(want, dtype=float).ravel()
            cases += 1
            elements += max(len(got), len(want))
            if len(got) != len(want) or not np.allclose(
                    got, want, atol=tol, rtol=1e-7):
                mismatches += 1
                print("MISMATCH case", cases, "got", got[:4],
                      "want", want[:4], "tol", tol)

        for seed in (626626, 2718, 42):
            rng = np.random.default_rng(seed)
            # --- detection: rocsnr / rocpfa exact Pd ---
            for st in ("NonfluctuatingCoherent",
                       "NonfluctuatingNoncoherent",
                       "Swerling1", "Swerling2", "Swerling3",
                       "Swerling4"):
                snr = float(rng.uniform(-5, 25))
                n = int(rng.integers(1, 17))
                minpfa = float(10 ** rng.uniform(-9, -3))
                e = env(f"[pd,pfa]=rocsnr({snr!r},"
                        f"'SignalType','{st}',"
                        f"'MinPfa',{minpfa!r},"
                        f"'NumPoints',13,'NumPulses',{n});"
                        " s=[pd pfa];")
                got = get(e)
                want_pd = [pd_ref(snr, p, n, st.lower())
                           for p in got[:, 1]]
                check(got[:, 0], want_pd, tol=1e-9)
                pfa = float(10 ** rng.uniform(-9, -2))
                e = env(f"[pd,snr]=rocpfa({pfa!r},"
                        f"'SignalType','{st}',"
                        f"'MinSNR',-5,'MaxSNR',25,"
                        f"'NumPoints',13,'NumPulses',{n});"
                        " s=[pd snr];")
                got = get(e)
                want_pd = [pd_ref(s, pfa, n, st.lower())
                           for s in got[:, 1]]
                check(got[:, 0], want_pd, tol=1e-9)
            # --- albersheim / shnidman vs exact inversion
            for _ in range(6):
                pd = float(rng.uniform(0.15, 0.9))
                pfa = float(10 ** rng.uniform(-7, -3))
                n = int(rng.integers(1, 65))
                e = env(f"s=albersheim({pd!r},{pfa!r},{n});")
                check(get(e), [snr_exact(
                    pd, pfa, n, "nonfluctuatingnoncoherent")],
                    tol=0.45)
                sw = int(rng.integers(0, 5))
                st = ("nonfluctuatingnoncoherent" if sw == 0
                      else f"swerling{sw}")
                e = env(f"s=shnidman({pd!r},{pfa!r},{n},"
                        f"{sw});")
                check(get(e), [snr_exact(pd, pfa, n, st)],
                      tol=1.0)
            # --- npwgnthresh ---
            for det in ("real", "coherent", "noncoherent"):
                pfa = float(10 ** rng.uniform(-8, -1))
                n = int(rng.integers(1, 21))
                e = env(f"s=npwgnthresh({pfa!r},{n},'{det}');")
                if det == "real":
                    lin = (math.sqrt(2)
                           * special.erfcinv(2 * pfa)) ** 2 / n
                elif det == "coherent":
                    lin = special.erfcinv(2 * pfa) ** 2 / n
                else:
                    lin = stats.gamma.isf(pfa, n) / n
                check(get(e), [10 * math.log10(lin)],
                      tol=1e-9)
                e = env(f"s=npwgnthresh({pfa!r},{n},'{det}',"
                        "'linear');")
                check(get(e), [lin], tol=1e-12)
            # --- pulsint (complex) ---
            x = rng.normal(size=(7, 5)) + 1j * rng.normal(
                size=(7, 5))
            xl = "[" + ";".join(" ".join(
                f"({v.real!r}+{v.imag!r}i)" for v in row)
                for row in x) + "]"
            e = env(f"s=pulsint({xl});")
            check(get(e), np.sqrt(np.sum(np.abs(x) ** 2,
                                         axis=1)), tol=1e-10)
            e = env(f"s=abs(pulsint({xl},'coherent'));")
            check(get(e), np.abs(np.sum(x, axis=1)),
                  tol=1e-10)
            # --- propagation / antenna / noise ---
            r = rng.uniform(1, 1e6, size=6)
            lam = rng.uniform(0.001, 3, size=4)
            e = env(f"s=fspl({lit(r)},{lit(lam)});")
            want = np.maximum(
                20 * np.log10(4 * math.pi * r[:, None]
                              / lam[None, :]), 0)
            check(get(e), want, tol=1e-9)
            ap = rng.uniform(0.01, 100, size=5)
            lam1 = float(rng.uniform(0.01, 2))
            e = env(f"s=aperture2gain({lit(ap)},{lam1!r});")
            check(get(e), 10 * np.log10(
                4 * math.pi * ap / lam1 ** 2), tol=1e-10)
            g = rng.uniform(-10, 50, size=5)
            e = env(f"s=gain2aperture({lit(g)},{lam1!r});")
            check(get(e), 10 ** (g / 10) * lam1 ** 2
                  / (4 * math.pi), tol=1e-10)
            grad = float(rng.uniform(-60e-9, 10e-9))
            e = env(f"[re,k]=effearthradius({grad!r});"
                    " s=[re k];")
            re_w = R_EARTH / (1 + R_EARTH * grad)
            check(get(e), [re_w, re_w / R_EARTH], tol=1e-3)
            ha = rng.uniform(0, 1e4, size=5)
            ht = float(rng.uniform(0, 1e4))
            e = env(f"s=horizonrange({lit(ha)},{ht!r});")
            re_d = R_EARTH / (1 - 39e-9 * R_EARTH)
            want = (np.sqrt(2 * re_d * ha + ha ** 2)
                    + math.sqrt(2 * re_d * ht + ht ** 2))
            check(get(e), want, tol=1e-6)
            pw = rng.uniform(1e-7, 1e-3, size=4)
            bw = rng.uniform(1e5, 1e8, size=3)
            lr = float(rng.uniform(0, 3))
            e = env(f"s=matchinggain({lit(pw)},{lit(bw)},"
                    f"{lr!r});")
            check(get(e), 10 * np.log10(
                pw[:, None] * bw[None, :]) - lr, tol=1e-10)
            nbw = float(rng.uniform(1e3, 1e8))
            nf = float(rng.uniform(0, 10))
            temp = float(rng.uniform(250, 320))
            e = env(f"s=noisepow({nbw!r},{nf!r},{temp!r});")
            check(get(e), [1.3806504e-23 * temp * nbw
                           * 10 ** (nf / 10)], tol=1e-24)
            # --- angle conversions (round trips + analytic)
            az = rng.uniform(-85, 85, size=8)
            el = rng.uniform(-80, 80, size=8)
            azel = np.vstack([az, el])
            d = np.vstack([
                np.cos(np.deg2rad(el)) * np.cos(np.deg2rad(az)),
                np.cos(np.deg2rad(el)) * np.sin(np.deg2rad(az)),
                np.sin(np.deg2rad(el))])
            e = env(f"s=azel2uv({lit(azel)});")
            check(get(e), d[1:3], tol=1e-12)
            e = env(f"s=uv2azel({lit(d[1:3])});")
            check(get(e), azel, tol=1e-9)
            e = env(f"s=azel2phitheta({lit(azel)});")
            pt = np.vstack([
                np.rad2deg(np.arctan2(d[2], d[1])),
                np.rad2deg(np.arccos(d[0]))])
            check(get(e), pt, tol=1e-9)
            e = env(f"s=phitheta2azel({lit(pt)});")
            check(get(e), azel, tol=1e-9)
            e = env(f"s=phitheta2uv({lit(pt)});")
            check(get(e), d[1:3], tol=1e-12)
            e = env(f"s=uv2phitheta({lit(d[1:3])});")
            check(get(e), pt, tol=1e-9)
            # --- spherical basis vectors ---
            az1 = float(rng.uniform(-180, 180))
            el1 = float(rng.uniform(-85, 85))
            vr = rng.normal(size=(3, 6))
            azr, elr = math.radians(az1), math.radians(el1)
            m = np.array([
                [-math.sin(azr), math.cos(azr), 0],
                [-math.sin(elr) * math.cos(azr),
                 -math.sin(elr) * math.sin(azr),
                 math.cos(elr)],
                [math.cos(elr) * math.cos(azr),
                 math.cos(elr) * math.sin(azr),
                 math.sin(elr)]])
            e = env(f"s=cart2sphvec({lit(vr)},{az1!r},"
                    f"{el1!r});")
            check(get(e), m @ vr, tol=1e-12)
            e = env(f"s=sph2cartvec({lit(m @ vr)},{az1!r},"
                    f"{el1!r});")
            check(get(e), vr, tol=1e-12)
            e = env(f"s=azelaxes({az1!r},{el1!r});")
            check(get(e) @ get(e).T, np.eye(3), tol=1e-12)
            # --- rangeangle ---
            pos = rng.normal(scale=5000, size=(3, 6))
            ref = rng.normal(scale=1000, size=(3, 1))
            e = env(f"[r,a]=rangeangle({lit(pos)},"
                    f"{lit(ref)}); s=[r;a];")
            dv = pos - ref
            rng_w = np.sqrt(np.sum(dv ** 2, axis=0))
            ang_w = np.vstack([
                np.rad2deg(np.arctan2(dv[1], dv[0])),
                np.rad2deg(np.arcsin(dv[2] / rng_w))])
            check(get(e), np.vstack([rng_w, ang_w]),
                  tol=1e-8)
            # --- rocinterp ---
            xs = np.sort(rng.uniform(-5, 20, size=9))
            ys = np.sort(rng.uniform(0, 1, size=9))
            xq = rng.uniform(xs[0], xs[-1], size=7)
            e = env(f"s=rocinterp({lit(xs)},{lit(ys)},"
                    f"{lit(xq)},'snr-pd');")
            check(get(e), np.interp(xq, xs, ys), tol=1e-12)
        print(f"cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)

    # D1: effearthradius(R,ha,ht) average-curvature form:
    # heights must affect the result.  Closed step 629.
    def test_d1_effearthradius_heights(self):
        a = get(env("s=effearthradius(100e3,0,8e3);"))
        b = get(env("s=effearthradius(200e3,0,9e3);"))
        self.assertNotAlmostEqual(a.ravel()[0], b.ravel()[0],
                                  delta=1.0)

    # D2: shnidman C2 correction reconstructed; documented
    # example shnidman(0.9,1e-6,10,2) = 6.1583.
    @unittest.expectedFailure
    def test_d2_shnidman_documented(self):
        s = get(env("s=shnidman(0.9,1e-6,10,2);"))
        self.assertAlmostEqual(s.ravel()[0], 6.1583,
                               delta=1e-4)

    # D3: rangeangle refaxes (local axes).  Closed step 629.
    def test_d3_rangeangle_refaxes(self):
        e = env("refaxes=[0 -1 0;1 0 0;0 0 1];"
                " [r,a]=rangeangle([1000;0;0],[0;0;0],"
                "refaxes); s=a;")
        np.testing.assert_allclose(get(e).ravel(), [-90, 0],
                                   atol=1e-9)

    # D4: rangeangle two-ray propagation model.  Closed
    # step 629; pin corrected to the documented 'two-ray'
    # spelling (was undocumented 'TwoRay').
    def test_d4_rangeangle_tworay(self):
        e = env("[r,a]=rangeangle([1000;0;10],[0;0;10],"
                "'two-ray'); s=size(r,2);")
        self.assertEqual(get(e).ravel()[0], 2)

    # D5: horizonrange name-value options.  Closed step 629.
    def test_d5_horizonrange_namevalue(self):
        e = env("s=horizonrange(100,'EffectiveEarthRadius',"
                "6371000);")
        self.assertAlmostEqual(
            get(e).ravel()[0],
            math.sqrt(2 * R_EARTH * 100 + 100 ** 2),
            delta=1e-6)

    # D6: cart2sphvec/sph2cartvec multiple bases.  Closed
    # step 629; pin corrected to the documented 3xNxM page
    # form (was an undocumented column-wise form).
    def test_d6_sphvec_multibase(self):
        e = env("v(:,:,1)=[0 0;0 0;1 1];"
                " v(:,:,2)=[0 0;0 0;1 1];"
                " s=size(cart2sphvec(v,[0 45],[45 45]));")
        np.testing.assert_allclose(get(e).ravel(), [3, 2, 2])

    # D7: azelaxes column order.  Closed step 629 by
    # correcting the pin: documented use as orientation
    # axes requires identity at az=el=0, i.e. columns
    # [e_R e_az e_el], not [e_az e_el e_R].
    def test_d7_azelaxes_order(self):
        e = env("s=azelaxes(0,0);")
        np.testing.assert_allclose(get(e), np.eye(3),
                                   atol=1e-12)

    # D8: npwgnthresh vector pfa.  Closed step 629
    # (house superset of the documented scalar contract).
    def test_d8_npwgnthresh_vector(self):
        e = env("s=npwgnthresh([0.01 0.001],1,'real');")
        self.assertEqual(get(e).size, 2)


if __name__ == "__main__":
    unittest.main()
