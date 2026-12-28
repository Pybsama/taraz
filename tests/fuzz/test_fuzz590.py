#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 590 Mapping Toolbox remainder.

Core geodesy was already covered (step 426: distance, azimuth,
reckon, reference ellipsoids, spherical distance conversions);
the computational Mapping remainder was absent (4,661 builtins
at lane start).  This step builds track, track1, track2,
departure, meridianarc, gc2sc, scircle1, scircle2, areaint,
areaquad, oblateSpheroid, earthRadius, rsphere, convertlat,
rcurve, axes2ecc, majaxis, minaxis, ecc2flat, flat2ecc, ecc2n,
n2ecc, distdim, unitsratio, validateLengthUnit, meanm, stdm,
stdist, newpole, rotatem, degrees2dm, dm2degrees, degrees2dms,
dms2degrees.

Contracts from official MathWorks pages: track defaults to
'rh' with npts 30 per segment; track1/track2/scircle1/
scircle2 default to 'gc' with npts 100; departure is distance
along a parallel (N cos(phi) dLambda on an ellipsoid);
meridianarc takes radian latitudes and a required ellipsoid
and is signed; gc2sc radius is 90 degrees; areaint is a
fraction of the unit sphere or squared semimajor units;
areaquad is the lat/lon quadrangle area; earthRadius is
6371000 metres; distdim 'ft' is the U.S. survey foot;
unitsratio argument order is (target, original); meanm is the
authalic-sphere geographic mean; stdm normalizes by n-1 with
londev from departure distances; stdist is the mean distance
from the mean point; rotatem defaults to radians.  Seeded
fuzz (three seeds) against independent references written
separately here: vector slerp and cross/dot spherical
geometry, geodesic ODE integration with shooting (scipy),
quadrature for meridian arc and quadrangle area, Girard/
l'Huilier spherical excess, and direct definitions.  Twelve
undocumented names rejected.  Deviations D1-D8 in
fuzz590-fa.md; D3 and D6 pinned expectedFailure, D2, D4, D5
recorded conventions without pins; D1, D7 and D8 pins were
removed at step 593 (ext_compat593.py) where the pinned
propositions now genuinely hold.
"""
import math
import unittest

import numpy as np
from scipy.integrate import quad, solve_ivp
from scipy.optimize import brentq

import mr

NAMES = ("track track1 track2 departure meridianarc gc2sc "
         "scircle1 scircle2 areaint areaquad oblateSpheroid "
         "earthRadius rsphere convertlat rcurve axes2ecc "
         "majaxis minaxis ecc2flat flat2ecc ecc2n n2ecc "
         "distdim unitsratio validateLengthUnit meanm stdm "
         "stdist newpole rotatem degrees2dm dm2degrees "
         "degrees2dms dms2degrees").split()
REJECTED = ("meridianfwd angledim sc2gc covmean covm varcovm "
            "geod2aut aut2geod trackPoints greatCircleTrack "
            "meanLatLon earthCircumference").split()

WGS_A = 6378137.0
WGS_F = 1.0 / 298.257223563
WGS_E = math.sqrt(2 * WGS_F - WGS_F ** 2)


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row) for row in x) + "]"


def col(x):
    return lit(np.asarray(x, dtype=float).reshape(-1, 1))


def row(x):
    return lit(np.asarray(x, dtype=float).reshape(1, -1))


# ---------- independent references ----------
def ref_vec(lat, lon):
    la, lo = np.deg2rad(lat), np.deg2rad(lon)
    return np.array([np.cos(la) * np.cos(lo),
                     np.cos(la) * np.sin(lo), np.sin(la)])


def ref_latlon(v):
    v = v / np.linalg.norm(v)
    return (np.rad2deg(np.arcsin(v[2])),
            (np.rad2deg(np.arctan2(v[1], v[0])) + 180) % 360
            - 180)


def ref_gc(lat1, lon1, lat2, lon2):
    """(arc deg, azimuth deg) from cross/dot products."""
    p, q = ref_vec(lat1, lon1), ref_vec(lat2, lon2)
    arc = np.rad2deg(np.arctan2(np.linalg.norm(np.cross(p, q)),
                                np.dot(p, q)))
    north = np.array([0.0, 0.0, 1.0])
    t_north = north - np.dot(north, p) * p
    t_north /= np.linalg.norm(t_north)
    t_east = np.cross(t_north, p)
    d = q - np.dot(q, p) * p
    az = np.rad2deg(np.arctan2(np.dot(d, t_east),
                               np.dot(d, t_north))) % 360
    return arc, az


def ref_slerp(lat1, lon1, lat2, lon2, npts):
    p, q = ref_vec(lat1, lon1), ref_vec(lat2, lon2)
    omega = np.arccos(np.clip(np.dot(p, q), -1, 1))
    out = []
    for t in np.linspace(0, 1, npts):
        if omega == 0:
            v = p
        else:
            v = (np.sin((1 - t) * omega) * p
                 + np.sin(t * omega) * q) / np.sin(omega)
        out.append(ref_latlon(v))
    return np.array(out)


def ref_isometric(phi, e):
    return (np.log(np.tan(np.pi / 4 + phi / 2))
            - e / 2 * np.log((1 + e * np.sin(phi))
                             / (1 - e * np.sin(phi))))


def ref_rhumb_points(lat1, lon1, lat2, lon2, npts, e=0.0):
    """Rhumb points equally spaced in arc length: latitude
    linear in meridian arc, longitude linear in isometric
    latitude (sphere: latitude linear)."""
    psi1 = ref_isometric(np.deg2rad(lat1), e)
    psi2 = ref_isometric(np.deg2rad(lat2), e)
    dlam = (lon2 - lon1 + 180) % 360 - 180
    out = []
    for t in np.linspace(0, 1, npts):
        if e == 0.0:
            lat = lat1 + t * (lat2 - lat1)
        else:
            target = ref_meridian_arc(np.deg2rad(lat1), 1.0, e) \
                + t * (ref_meridian_arc(np.deg2rad(lat2), 1.0, e)
                       - ref_meridian_arc(np.deg2rad(lat1),
                                          1.0, e))
            lat = np.rad2deg(brentq(
                lambda p: ref_meridian_arc(p, 1.0, e) - target,
                -np.pi / 2, np.pi / 2))
        if abs(psi2 - psi1) < 1e-14:
            lon = lon1 + t * dlam
        else:
            psi = ref_isometric(np.deg2rad(lat), e)
            frac = (psi - psi1) / (psi2 - psi1)
            lon = lon1 + frac * dlam
        out.append((lat, (lon + 180) % 360 - 180))
    return np.array(out)


def ref_meridian_arc(phi, a, e):
    val, _ = quad(
        lambda p: a * (1 - e ** 2)
        / (1 - (e * np.sin(p)) ** 2) ** 1.5,
        0.0, phi, epsabs=1e-9 * a)
    return val


def ref_geodesic_direct(lat1, lon1, s, az_deg, a, e):
    """Geodesic ODE in (phi, lambda, alpha) vs arc length."""
    e2 = e ** 2

    def rhs(_s, y):
        phi, _lam, al = y
        m = a * (1 - e2) / (1 - e2 * np.sin(phi) ** 2) ** 1.5
        n = a / np.sqrt(1 - e2 * np.sin(phi) ** 2)
        return [np.cos(al) / m,
                np.sin(al) / (n * np.cos(phi)),
                np.sin(al) * np.tan(phi) / n]

    sol = solve_ivp(rhs, (0, s),
                    [np.deg2rad(lat1), np.deg2rad(lon1),
                     np.deg2rad(az_deg)],
                    rtol=1e-11, atol=1e-13, method="DOP853")
    phi, lam, _al = sol.y[:, -1]
    return np.rad2deg(phi), (np.rad2deg(lam) + 180) % 360 - 180


def ref_geodesic_inverse(lat1, lon1, lat2, lon2, a, e):
    """Two-dimensional Newton shooting on (azimuth, arc
    length) against the geodesic ODE endpoint."""
    arc0, az0 = ref_gc(lat1, lon1, lat2, lon2)
    az = az0
    s = np.deg2rad(arc0) * a

    def resid(az_v, s_v):
        la, lo = ref_geodesic_direct(lat1, lon1, s_v, az_v,
                                     a, e)
        return np.array([la - lat2,
                         (lo - lon2 + 180) % 360 - 180])

    for _ in range(30):
        r = resid(az, s)
        if np.max(np.abs(r)) < 1e-11:
            break
        d_az = 1e-6
        d_s = max(1.0, s * 1e-7)
        jac = np.column_stack([
            (resid(az + d_az, s) - r) / d_az,
            (resid(az, s + d_s) - r) / d_s])
        step = np.linalg.solve(jac, r)
        az -= step[0]
        s -= step[1]
    return s, az


def ref_authalic(phi, e):
    if e == 0:
        return phi

    def q(p):
        s = np.sin(p)
        return (1 - e ** 2) * (s / (1 - e ** 2 * s ** 2)
                               + np.arctanh(e * s) / e)

    return np.arcsin(q(phi) / q(np.pi / 2))


def ref_mean(lat, lon, e=0.0):
    vs = []
    for la, lo in zip(lat, lon):
        beta = np.rad2deg(ref_authalic(np.deg2rad(la), e))
        vs.append(ref_vec(beta, lo))
    beta_bar, lon_bar = ref_latlon(np.sum(vs, axis=0))
    if e == 0:
        return beta_bar, lon_bar
    phi = brentq(lambda p: ref_authalic(p, e)
                 - np.deg2rad(beta_bar), -np.pi / 2, np.pi / 2)
    return np.rad2deg(phi), lon_bar


def ref_polygon_fraction(lat, lon):
    """Girard excess via l'Huilier on a fan triangulation."""
    pts = list(zip(lat, lon))
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    total = 0.0
    for i in range(1, len(pts) - 1):
        tri = [pts[0], pts[i], pts[i + 1]]
        sides = []
        for j in range(3):
            a1 = tri[j]
            a2 = tri[(j + 1) % 3]
            sides.append(np.deg2rad(ref_gc(
                a1[0], a1[1], a2[0], a2[1])[0]))
        s = sum(sides) / 2
        prod = (np.tan(s / 2)
                * np.tan((s - sides[0]) / 2)
                * np.tan((s - sides[1]) / 2)
                * np.tan((s - sides[2]) / 2))
        excess = 4 * np.arctan(np.sqrt(max(prod, 0.0)))
        # sign from orientation
        v = [ref_vec(la, lo) for la, lo in tri]
        if np.dot(v[0], np.cross(v[1], v[2])) < 0:
            excess = -excess
        total += excess
    return abs(total) / (4 * np.pi)


class TestFuzz590(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)
            got = env(f"x=exist('{n}');")["x"]
            self.assertEqual(float(np.asarray(got).ravel()[0]),
                             0.0, n)

    def test_documented_examples(self):
        cases = [
            ("s=departure(0,10,0);", 10.0, 1e-12),
            ("s=departure(0,10,60);", 5.0, 1e-12),
            ("e=wgs84Ellipsoid('nm');"
             "s=departure(0,10,0,e);", 601.0772, 1e-4),
            ("e=wgs84Ellipsoid('nm');"
             "s=departure(0,10,60,e);", 301.2959, 1e-4),
            ("[la,lo,r]=gc2sc(-25,-70,45);s=la;",
             -39.8557, 1e-4),
            ("[la,lo,r]=gc2sc(-25,-70,45);s=lo;",
             42.9098, 1e-4),
            ("[la,lo,r]=gc2sc(0,-70,270);s=la;", 90.0, 1e-12),
            ("[la,lo,r]=gc2sc(0,-70,270);s=lo;", 0.0, 1e-12),
            ("s=earthRadius();", 6371000.0, 0),
            ("s=earthRadius('km');", 6371.0, 1e-12),
            ("s=distdim(100,'km','nm');", 53.9957, 1e-4),
            ("s=unitsratio('meter','feet');", 0.3048, 1e-15),
            ("o=newpole(60,180);s=o(1);", 30.0, 1e-12),
            ("o=newpole(60,180);s=o(2);", 0.0, 1e-12),
            ("[la,lo]=rotatem(-23,-43,newpole(41,-74),"
             "'forward','degrees');s=la;", 19.8247, 1e-4),
            ("[la,lo]=rotatem(-23,-43,newpole(41,-74),"
             "'forward','degrees');s=lo;", -149.7375, 1e-4),
            ("s=areaquad(0,0,90,360);", 0.5, 1e-15),
            ("s=areaquad(-90,0,90,360,[6000 0]);",
             4.5239e8, 1e4),
            ("s=rcurve('transverse',wgs84Ellipsoid('km'),45,"
             "'degrees');", 6388.8, 0.05),
            ("s=rcurve('meridian',wgs84Ellipsoid('km'),45);",
             6367.4, 0.05),
            ("s=rcurve('parallel',wgs84Ellipsoid('km'),45);",
             4502.4, 0.05),
            ("s=rsphere('biaxial',wgs84Ellipsoid('km'));",
             6367.4, 0.05),
            ("s=rsphere('triaxial',wgs84Ellipsoid('km'));",
             6371.0, 0.05),
            ("d=degrees2dm(rad2deg(-1));s=d(1);", -57.0, 0),
            ("d=degrees2dm(rad2deg(-1));s=d(2);",
             17.7468, 1e-4),
            ("d=degrees2dms(rad2deg(-1));s=d(3);",
             44.8062, 1e-4),
            ("s=meridianarc(0,pi/2,wgs84Ellipsoid());",
             10001965.729, 0.01),
        ]
        lat = "[48.87 51.52 41.93 40.43 52.43 38.02]"
        lon = "[2.41 -0.13 12.5 -3.68 13.08 23.52]"
        cases += [
            (f"[la,lo]=stdm({lat},{lon});s=la;", 6.1805, 1e-4),
            (f"[la,lo]=stdm({lat},{lon});s=lo;", 7.5871, 1e-4),
            (f"s=stdist({lat},{lon});", 8.1833, 1e-4),
            (f"[la,lo]=stdm({lat},{lon},"
             "wgs84Ellipsoid('km'));s=la;", 688.0321, 1e-4),
            (f"[la,lo]=stdm({lat},{lon},"
             "wgs84Ellipsoid('km'));s=lo;", 845.8243, 1e-4),
        ]
        for src, want, tol in cases:
            got = float(np.asarray(env(src)["s"]).ravel()[0])
            self.assertAlmostEqual(got, want, delta=max(tol,
                                                       1e-9),
                                   msg=src)
        self.assertEqual(env("s=validateLengthUnit('feet');")
                         ["s"], "foot")
        self.assertEqual(
            env("s=validateLengthUnit('international feet');")
            ["s"], "foot")
        self.assertEqual(env("s=validateLengthUnit('km');")
                         ["s"], "kilometer")
        self.assertEqual(
            env("s=validateLengthUnit('Clarke''s foot');")
            ["s"], "Clarke's foot")

    # ---------- fuzz ----------
    def test_fuzz(self):
        cases = 0
        elements = 0
        mismatches = []

        def check(cond, label, got=None, want=None):
            nonlocal elements
            elements += 1
            if not cond:
                mismatches.append((label, got, want))

        def check_arr(got, want, label, tol=1e-7):
            got = np.atleast_2d(np.asarray(got, dtype=float))
            want = np.atleast_2d(np.asarray(want, dtype=float))
            if got.shape != want.shape:
                check(False, label + " shape", got.shape,
                      want.shape)
                return
            for a, b in zip(got.ravel(), want.ravel()):
                ok = (math.isnan(a) and math.isnan(b)) or \
                    abs(a - b) <= tol * max(1.0, abs(b))
                check(ok, label, a, b)

        def check_lon(got, want, label, tol=1e-7):
            got = np.asarray(got, dtype=float).ravel()
            want = np.asarray(want, dtype=float).ravel()
            if got.shape != want.shape:
                check(False, label + " shape", got.shape,
                      want.shape)
                return
            for a, b in zip(got, want):
                d = abs((a - b + 180) % 360 - 180)
                check(d <= tol * 360, label, a, b)

        for seed in (590590, 2718, 42):
            rng = np.random.default_rng(seed)

            def rand_lat(lo=-70, hi=70):
                return float(rng.uniform(lo, hi))

            def rand_lon():
                return float(rng.uniform(-180, 180))

            # ===== track2 sphere gc/rh =====
            for _ in range(8):
                la1, lo1, la2, lo2 = (rand_lat(), rand_lon(),
                                      rand_lat(), rand_lon())
                if ref_gc(la1, lo1, la2, lo2)[0] > 170:
                    continue
                cases += 1
                e = env(f"[la,lo]=track2({la1!r},{lo1!r},"
                        f"{la2!r},{lo2!r},'degrees',25);")
                want = ref_slerp(la1, lo1, la2, lo2, 25)
                check_arr(e["la"], want[:, 0].reshape(-1, 1),
                          "track2 gc lat", 1e-9)
                check_lon(e["lo"], want[:, 1], "track2 gc lon",
                          1e-9)
                cases += 1
                e = env(f"[la,lo]=track2('rh',{la1!r},{lo1!r},"
                        f"{la2!r},{lo2!r},'degrees',25);")
                want = ref_rhumb_points(la1, lo1, la2, lo2, 25)
                check_arr(e["la"], want[:, 0].reshape(-1, 1),
                          "track2 rh lat", 1e-9)
                check_lon(e["lo"], want[:, 1], "track2 rh lon",
                          1e-9)

            # ===== track2 ellipsoid vs geodesic ODE =====
            for _ in range(3):
                la1, lo1 = rand_lat(-60, 60), rand_lon()
                la2 = la1 + float(rng.uniform(-25, 25))
                lo2 = lo1 + float(rng.uniform(-25, 25))
                cases += 1
                e = env("[la,lo]=track2("
                        f"{la1!r},{lo1!r},{la2!r},{lo2!r},"
                        "wgs84Ellipsoid(),'degrees',9);")
                s_ref, az_ref = ref_geodesic_inverse(
                    la1, lo1, la2, lo2, WGS_A, WGS_E)
                want = np.array([
                    ref_geodesic_direct(la1, lo1, s_ref * t,
                                        az_ref, WGS_A, WGS_E)
                    for t in np.linspace(0, 1, 9)])
                check_arr(e["la"], want[:, 0].reshape(-1, 1),
                          "track2 ell lat", 1e-7)
                check_lon(e["lo"], want[:, 1],
                          "track2 ell lon", 1e-7)

            # ===== track1 sphere =====
            for _ in range(6):
                la0, lo0 = rand_lat(), rand_lon()
                az = float(rng.uniform(0, 360))
                arc = float(rng.uniform(1, 120))
                cases += 1
                e = env(f"[la,lo]=track1({la0!r},{lo0!r},"
                        f"{az!r},{arc!r},'degrees',17);")
                p = ref_vec(la0, lo0)
                north = np.array([0.0, 0.0, 1.0])
                t_n = north - np.dot(north, p) * p
                t_n /= np.linalg.norm(t_n)
                t_e = np.cross(t_n, p)
                tang = (np.cos(np.deg2rad(az)) * t_n
                        + np.sin(np.deg2rad(az)) * t_e)
                want = np.array([
                    ref_latlon(np.cos(np.deg2rad(d)) * p
                               + np.sin(np.deg2rad(d)) * tang)
                    for d in np.linspace(0, arc, 17)])
                check_arr(e["la"], want[:, 0].reshape(-1, 1),
                          "track1 gc lat", 1e-9)
                check_lon(e["lo"], want[:, 1], "track1 gc lon",
                          1e-9)
                # every point at its arc distance and azimuth
                for i in range(17):
                    d_i, az_i = ref_gc(
                        la0, lo0, float(np.asarray(e["la"])
                                        .ravel()[i]),
                        float(np.asarray(e["lo"]).ravel()[i]))
                    check(abs(d_i - arc * i / 16) < 1e-7,
                          "track1 dist", d_i, arc * i / 16)

            # ===== track1 ellipsoid vs ODE direct =====
            for _ in range(3):
                la0, lo0 = rand_lat(-60, 60), rand_lon()
                az = float(rng.uniform(0, 360))
                s = float(rng.uniform(1e5, 3e6))
                cases += 1
                e = env(f"[la,lo]=track1({la0!r},{lo0!r},"
                        f"{az!r},{s!r},wgs84Ellipsoid(),"
                        "'degrees',9);")
                want = np.array([
                    ref_geodesic_direct(la0, lo0, s * t, az,
                                        WGS_A, WGS_E)
                    for t in np.linspace(0, 1, 9)])
                check_arr(e["la"], want[:, 0].reshape(-1, 1),
                          "track1 ell lat", 1e-7)
                check_lon(e["lo"], want[:, 1],
                          "track1 ell lon", 1e-7)

            # ===== track waypoints =====
            for method in ("rh", "gc"):
                wpts = [(rand_lat(-50, 50), rand_lon())
                        for _ in range(4)]
                cases += 1
                e = env(f"[la,lo]=track('{method}',"
                        f"{lit(np.array(wpts))});")
                la = np.asarray(e["la"], dtype=float).ravel()
                lo = np.asarray(e["lo"], dtype=float).ravel()
                check(la.size == 30 * 3 - 2, "track count",
                      la.size, 88)
                for i, (wla, wlo) in enumerate(wpts):
                    j = 0 if i == 0 else 29 * i
                    check(abs(la[j] - wla) < 1e-9,
                          "track waypoint lat", la[j], wla)
                    check(abs((lo[j] - wlo + 180) % 360 - 180)
                          < 1e-9, "track waypoint lon",
                          lo[j], wlo)
                seg = ref_rhumb_points(*wpts[0], *wpts[1], 30) \
                    if method == "rh" else ref_slerp(
                        *wpts[0], *wpts[1], 30)
                check_arr(la[:30].reshape(-1, 1),
                          seg[:, 0].reshape(-1, 1),
                          f"track {method} seg lat", 1e-9)
                check_lon(lo[:30], seg[:, 1],
                          f"track {method} seg lon", 1e-9)

            # ===== scircle1 / scircle2 =====
            for _ in range(6):
                la0, lo0 = rand_lat(-60, 60), rand_lon()
                rad = float(rng.uniform(1, 40))
                cases += 1
                e = env(f"[la,lo]=scircle1({la0!r},{lo0!r},"
                        f"{rad!r},[],'degrees',36);")
                la = np.asarray(e["la"], dtype=float).ravel()
                lo = np.asarray(e["lo"], dtype=float).ravel()
                check(la.size == 36, "scircle1 count", la.size,
                      36)
                check(abs(la[0] - la[-1]) < 1e-9
                      and abs((lo[0] - lo[-1] + 180) % 360
                              - 180) < 1e-9,
                      "scircle1 closure")
                for i in range(36):
                    d_i, _az = ref_gc(la0, lo0, la[i], lo[i])
                    check(abs(d_i - rad) < 1e-7,
                          "scircle1 radius", d_i, rad)
                # arc sector endpoints at the given azimuths
                cases += 1
                e = env(f"[la,lo]=scircle1({la0!r},{lo0!r},"
                        f"{rad!r},[30 120],'degrees',10);")
                la = np.asarray(e["la"], dtype=float).ravel()
                lo = np.asarray(e["lo"], dtype=float).ravel()
                _d, az_first = ref_gc(la0, lo0, la[0], lo[0])
                _d, az_last = ref_gc(la0, lo0, la[-1], lo[-1])
                check(abs(az_first - 30) < 1e-7,
                      "scircle1 arc az1", az_first, 30)
                check(abs(az_last - 120) < 1e-7,
                      "scircle1 arc az2", az_last, 120)
                # scircle2 through a known point
                cases += 1
                p_lat = la0 + rad * 0.6
                e = env(f"[la,lo]=scircle2({la0!r},{lo0!r},"
                        f"{p_lat!r},{lo0!r},[],'degrees',24);")
                la = np.asarray(e["la"], dtype=float).ravel()
                lo = np.asarray(e["lo"], dtype=float).ravel()
                want_r = ref_gc(la0, lo0, p_lat, lo0)[0]
                for i in range(24):
                    d_i, _az = ref_gc(la0, lo0, la[i], lo[i])
                    check(abs(d_i - want_r) < 1e-7,
                          "scircle2 radius", d_i, want_r)

            # scircle1 ellipsoid vs ODE direct
            for _ in range(2):
                la0, lo0 = rand_lat(-50, 50), rand_lon()
                s = float(rng.uniform(2e5, 1.5e6))
                cases += 1
                e = env(f"[la,lo]=scircle1({la0!r},{lo0!r},"
                        f"{s!r},[],wgs84Ellipsoid(),"
                        "'degrees',12);")
                want = np.array([
                    ref_geodesic_direct(la0, lo0, s, az,
                                        WGS_A, WGS_E)
                    for az in np.linspace(0, 360, 12)])
                check_arr(e["la"], want[:, 0].reshape(-1, 1),
                          "scircle1 ell lat", 1e-7)
                check_lon(e["lo"], want[:, 1],
                          "scircle1 ell lon", 1e-7)

            # ===== departure / meridianarc / gc2sc =====
            for _ in range(8):
                lo1, lo2, la = rand_lon(), rand_lon(), rand_lat()
                cases += 1
                got = float(np.asarray(env(
                    f"s=departure({lo1!r},{lo2!r},{la!r});")
                    ["s"]).ravel()[0])
                want = abs((lo2 - lo1 + 180) % 360 - 180) \
                    * np.cos(np.deg2rad(la))
                check(abs(got - want) < 1e-10, "departure",
                      got, want)
                cases += 1
                got = float(np.asarray(env(
                    f"s=departure({lo1!r},{lo2!r},{la!r},"
                    "wgs84Ellipsoid('km'));")["s"]).ravel()[0])
                phi = np.deg2rad(la)
                n = 6378.137 / np.sqrt(
                    1 - (WGS_E * np.sin(phi)) ** 2)
                want = n * np.cos(phi) * np.deg2rad(
                    abs((lo2 - lo1 + 180) % 360 - 180))
                check(abs(got - want) < 1e-9,
                      "departure ellipsoid", got, want)
            for _ in range(6):
                p1 = float(rng.uniform(-1.4, 1.4))
                p2 = float(rng.uniform(-1.4, 1.4))
                cases += 1
                got = float(np.asarray(env(
                    f"s=meridianarc({p1!r},{p2!r},"
                    "wgs84Ellipsoid());")["s"]).ravel()[0])
                want = ref_meridian_arc(p2, WGS_A, WGS_E) \
                    - ref_meridian_arc(p1, WGS_A, WGS_E)
                check(abs(got - want) < 0.01, "meridianarc",
                      got, want)
            for _ in range(8):
                la0, lo0 = rand_lat(), rand_lon()
                az = float(rng.uniform(0, 360))
                cases += 1
                e = env(f"[la,lo,r]=gc2sc({la0!r},{lo0!r},"
                        f"{az!r});")
                cla = float(np.asarray(e["la"]).ravel()[0])
                clo = float(np.asarray(e["lo"]).ravel()[0])
                check(abs(float(np.asarray(e["r"]).ravel()[0])
                          - 90) < 1e-12, "gc2sc radius")
                d_i, az_i = ref_gc(la0, lo0, cla, clo)
                check(abs(d_i - 90) < 1e-9, "gc2sc centre dist",
                      d_i, 90)
                check(abs((az_i - az - 90 + 180) % 360 - 180)
                      < 1e-7, "gc2sc centre az", az_i, az + 90)

            # ===== areaint / areaquad =====
            for _ in range(6):
                cla, clo = rand_lat(-50, 50), rand_lon()
                rad = float(rng.uniform(5, 35))
                azs = np.sort(rng.uniform(0, 360, 9))
                pts = []
                p = ref_vec(cla, clo)
                north = np.array([0.0, 0.0, 1.0])
                t_n = north - np.dot(north, p) * p
                t_n /= np.linalg.norm(t_n)
                t_e = np.cross(t_n, p)
                for az in azs:
                    tang = (np.cos(np.deg2rad(az)) * t_n
                            + np.sin(np.deg2rad(az)) * t_e)
                    pts.append(ref_latlon(
                        np.cos(np.deg2rad(rad)) * p
                        + np.sin(np.deg2rad(rad)) * tang))
                lat_p = [q[0] for q in pts]
                lon_p = [q[1] for q in pts]
                cases += 1
                got = float(np.asarray(env(
                    f"s=areaint({row(lat_p)},{row(lon_p)});")
                    ["s"]).ravel()[0])
                want = ref_polygon_fraction(lat_p, lon_p)
                check(abs(got - want) < 1e-10, "areaint",
                      got, want)
                cases += 1
                got = float(np.asarray(env(
                    f"s=areaint({row(lat_p)},{row(lon_p)},"
                    "wgs84Ellipsoid('km'));")["s"]).ravel()[0])
                lat_a = [np.rad2deg(ref_authalic(
                    np.deg2rad(q[0]), WGS_E)) for q in pts]
                frac = ref_polygon_fraction(lat_a, lon_p)
                area = 2 * np.pi * 6378.137 ** 2 * (
                    1 + (1 - WGS_E ** 2) / WGS_E
                    * np.arctanh(WGS_E))
                want = frac * area
                check(abs(got - want) < 1e-6 * want,
                      "areaint ellipsoid", got, want)
            for _ in range(8):
                la1, la2 = sorted([rand_lat(-85, 85),
                                   rand_lat(-85, 85)])
                lo1 = rand_lon()
                dlon = float(rng.uniform(1, 300))
                lo2 = lo1 + dlon
                cases += 1
                got = float(np.asarray(env(
                    f"s=areaquad({la1!r},{lo1!r},{la2!r},"
                    f"{lo2!r});")["s"]).ravel()[0])
                want = np.deg2rad(dlon) * (
                    np.sin(np.deg2rad(la2))
                    - np.sin(np.deg2rad(la1))) / (4 * np.pi)
                check(abs(got - want) < 1e-12, "areaquad",
                      got, want)
                cases += 1
                got = float(np.asarray(env(
                    f"s=areaquad({la1!r},{lo1!r},{la2!r},"
                    f"{lo2!r},wgs84Ellipsoid('km'));")
                    ["s"]).ravel()[0])
                val, _ = quad(
                    lambda p: (6378.137 ** 2
                               * (1 - WGS_E ** 2)
                               / (1 - (WGS_E * np.sin(p)) ** 2)
                               ** 2 * np.cos(p)),
                    np.deg2rad(la1), np.deg2rad(la2))
                want = np.deg2rad(dlon) * val
                check(abs(got - want) < 1e-6 * want,
                      "areaquad ellipsoid", got, want)

            # ===== convertlat / rcurve / rsphere =====
            lat_types = ("geodetic authalic conformal "
                         "geocentric isometric parametric "
                         "rectifying").split()
            for _ in range(10):
                phi = float(rng.uniform(-80, 80))
                for kind in lat_types:
                    cases += 1
                    got = float(np.asarray(env(
                        "s=convertlat(wgs84Ellipsoid(),"
                        f"{phi!r},'geodetic','{kind}',"
                        "'degrees');")["s"]).ravel()[0])
                    back = float(np.asarray(env(
                        "s=convertlat(wgs84Ellipsoid(),"
                        f"{got!r},'{kind}','geodetic',"
                        "'degrees');")["s"]).ravel()[0])
                    check(abs(back - phi) < 1e-9,
                          f"convertlat {kind} roundtrip",
                          back, phi)
                # definitions
                cases += 1
                e2 = WGS_E ** 2
                got = float(np.asarray(env(
                    "s=convertlat(wgs84Ellipsoid(),"
                    f"{phi!r},'geodetic','geocentric',"
                    "'degrees');")["s"]).ravel()[0])
                want = np.rad2deg(np.arctan(
                    (1 - e2) * np.tan(np.deg2rad(phi))))
                check(abs(got - want) < 1e-10,
                      "convertlat geocentric", got, want)
                got = float(np.asarray(env(
                    "s=convertlat(wgs84Ellipsoid(),"
                    f"{phi!r},'geodetic','authalic',"
                    "'degrees');")["s"]).ravel()[0])
                want = np.rad2deg(ref_authalic(np.deg2rad(phi),
                                               WGS_E))
                check(abs(got - want) < 1e-10,
                      "convertlat authalic", got, want)
                got = float(np.asarray(env(
                    "s=convertlat(wgs84Ellipsoid(),"
                    f"{np.deg2rad(phi)!r},'geodetic',"
                    "'isometric','radians');")["s"])
                    .ravel()[0])
                want = ref_isometric(np.deg2rad(phi), WGS_E)
                check(abs(got - want) < 1e-10,
                      "convertlat isometric", got, want)
            for _ in range(8):
                phi = float(rng.uniform(-85, 85))
                p = np.deg2rad(phi)
                m_r = 6378.137 * (1 - WGS_E ** 2) / (
                    1 - (WGS_E * np.sin(p)) ** 2) ** 1.5
                n_r = 6378.137 / np.sqrt(
                    1 - (WGS_E * np.sin(p)) ** 2)
                b = 6378.137 * (1 - WGS_F)
                par = b * np.cos(p) / np.sqrt(
                    1 - (WGS_E * np.cos(p)) ** 2)
                for kind, want in (("meridian", m_r),
                                   ("transverse", n_r),
                                   ("parallel", par)):
                    cases += 1
                    got = float(np.asarray(env(
                        f"s=rcurve('{kind}',"
                        f"wgs84Ellipsoid('km'),{phi!r});")
                        ["s"]).ravel()[0])
                    check(abs(got - want) < 1e-9,
                          f"rcurve {kind}", got, want)
                cases += 1
                got = float(np.asarray(env(
                    "s=rsphere('curve',wgs84Ellipsoid('km'),"
                    f"{phi!r});")["s"]).ravel()[0])
                check(abs(got - (m_r + n_r) / 2) < 1e-9,
                      "rsphere curve", got, (m_r + n_r) / 2)
            cases += 1
            a_km, b_km = 6378.137, 6378.137 * (1 - WGS_F)
            area = 2 * np.pi * a_km ** 2 * (
                1 + (1 - WGS_E ** 2) / WGS_E
                * np.arctanh(WGS_E))
            for kind, want in (
                    ("biaxial", (a_km + b_km) / 2),
                    ("triaxial", (2 * a_km + b_km) / 3),
                    ("eqavol", (a_km ** 2 * b_km) ** (1 / 3)),
                    ("authalic", np.sqrt(area / (4 * np.pi))),
                    ("rectifying",
                     2 * ref_meridian_arc(np.pi / 2, a_km,
                                          WGS_E) / np.pi)):
                got = float(np.asarray(env(
                    f"s=rsphere('{kind}',"
                    "wgs84Ellipsoid('km'));")["s"]).ravel()[0])
                check(abs(got - want) < 1e-6 * want,
                      f"rsphere {kind}", got, want)

            # ===== ellipse helpers =====
            for _ in range(10):
                a_ax = float(rng.uniform(1, 10))
                b_ax = float(rng.uniform(0.1, a_ax))
                ecc = math.sqrt(1 - (b_ax / a_ax) ** 2)
                cases += 1
                for src, want in (
                        (f"s=axes2ecc({a_ax!r},{b_ax!r});", ecc),
                        (f"s=majaxis({b_ax!r},{ecc!r});", a_ax),
                        (f"s=minaxis({a_ax!r},{ecc!r});", b_ax),
                        (f"s=ecc2flat({ecc!r});",
                         1 - b_ax / a_ax),
                        (f"s=flat2ecc({1 - b_ax / a_ax!r});",
                         ecc)):
                    got = float(np.asarray(env(src)["s"])
                                .ravel()[0])
                    check(abs(got - want) < 1e-10, src,
                          got, want)
                n_third = float(np.asarray(env(
                    f"s=ecc2n({ecc!r});")["s"]).ravel()[0])
                f_flat = 1 - b_ax / a_ax
                check(abs(n_third - f_flat / (2 - f_flat))
                      < 1e-12, "ecc2n", n_third,
                      f_flat / (2 - f_flat))
                back = float(np.asarray(env(
                    f"s=n2ecc({n_third!r});")["s"]).ravel()[0])
                check(abs(back - ecc) < 1e-12, "n2ecc", back,
                      ecc)

            # ===== units =====
            unit_metres = {
                "meter": 1.0, "km": 1000.0, "cm": 0.01,
                "mm": 0.001, "micron": 1e-6, "nm": 1852.0,
                "feet": 0.3048, "inch": 0.0254, "yard": 0.9144,
                "mile": 1609.344,
                "U.S. survey foot": 1200 / 3937,
                "survey mile": 5280 * 1200 / 3937,
            }
            keys = list(unit_metres)
            for _ in range(10):
                u1, u2 = rng.choice(keys, 2, replace=False)
                cases += 1
                got = float(np.asarray(env(
                    f"s=unitsratio('{u1}','{u2}');")
                    ["s"]).ravel()[0])
                want = unit_metres[u2] / unit_metres[u1]
                check(abs(got - want) < 1e-12 * want,
                      "unitsratio", got, want)
                got = float(np.asarray(env(
                    f"s=earthRadius('{u1}');")["s"]).ravel()[0])
                want = 6371000.0 / unit_metres[u1]
                check(abs(got - want) < 1e-9 * want,
                      "earthRadius", got, want)
            for _ in range(8):
                deg = float(rng.uniform(0.1, 90))
                cases += 1
                got = float(np.asarray(env(
                    f"s=distdim({deg!r},'degrees','km');")
                    ["s"]).ravel()[0])
                want = np.deg2rad(deg) * 6371.0
                check(abs(got - want) < 1e-9, "distdim deg-km",
                      got, want)
                back = float(np.asarray(env(
                    f"s=distdim({got!r},'km','degrees');")
                    ["s"]).ravel()[0])
                check(abs(back - deg) < 1e-10,
                      "distdim roundtrip", back, deg)
                # distdim ft is the survey foot
                got = float(np.asarray(env(
                    "s=distdim(1,'ft','m');")["s"]).ravel()[0])
                check(abs(got - 1200 / 3937) < 1e-15,
                      "distdim survey ft", got, 1200 / 3937)

            # ===== meanm / stdm / stdist =====
            for _ in range(6):
                k = int(rng.integers(3, 10))
                cla, clo = rand_lat(-50, 50), rand_lon()
                lat = cla + rng.normal(0, 5, k)
                lon = clo + rng.normal(0, 5, k)
                for ell, e_val, a_val in (
                        ("", 0.0, 1.0),
                        (",wgs84Ellipsoid('km')", WGS_E,
                         6378.137)):
                    cases += 1
                    e = env(f"[la,lo]=meanm({row(lat)},"
                            f"{row(lon)}{ell});")
                    mlat, mlon = ref_mean(lat, lon, e_val)
                    check(abs(float(np.asarray(e["la"])
                                    .ravel()[0]) - mlat) < 1e-9,
                          "meanm lat", e["la"], mlat)
                    check(abs((float(np.asarray(e["lo"])
                                     .ravel()[0]) - mlon + 180)
                               % 360 - 180) < 1e-9,
                          "meanm lon", e["lo"], mlon)
                    e = env(f"[la,lo]=stdm({row(lat)},"
                            f"{row(lon)}{ell});")
                    lat_rms = math.sqrt(
                        float(np.sum((lat - mlat) ** 2))
                        / (k - 1))
                    if e_val == 0.0:
                        want_la = lat_rms
                        dep = np.abs((lon - mlon + 180) % 360
                                     - 180) \
                            * np.cos(np.deg2rad(lat))
                        want_lo = math.sqrt(
                            float(np.sum(dep ** 2)) / (k - 1))
                    else:
                        want_la = np.deg2rad(lat_rms) * a_val
                        phi = np.deg2rad(lat)
                        n_r = a_val / np.sqrt(
                            1 - (e_val * np.sin(phi)) ** 2)
                        dep = n_r * np.cos(phi) * np.deg2rad(
                            np.abs((lon - mlon + 180) % 360
                                   - 180))
                        want_lo = math.sqrt(
                            float(np.sum(dep ** 2)) / (k - 1))
                    check(abs(float(np.asarray(e["la"])
                                    .ravel()[0]) - want_la)
                          < 1e-9 * max(1, want_la),
                          "stdm latdev", e["la"], want_la)
                    check(abs(float(np.asarray(e["lo"])
                                    .ravel()[0]) - want_lo)
                          < 1e-9 * max(1, want_lo),
                          "stdm londev", e["lo"], want_lo)
                    if e_val == 0.0:
                        got = float(np.asarray(env(
                            f"s=stdist({row(lat)},{row(lon)});")
                            ["s"]).ravel()[0])
                        want = float(np.mean([
                            ref_gc(mlat, mlon, la_i, lo_i)[0]
                            for la_i, lo_i in zip(lat, lon)]))
                        check(abs(got - want) < 1e-9, "stdist",
                              got, want)

            # ===== newpole / rotatem =====
            for _ in range(6):
                plat, plon = rand_lat(-80, 80), rand_lon()
                cases += 1
                e = env(f"o=newpole({plat!r},{plon!r});")
                origin = np.asarray(e["o"], dtype=float).ravel()
                check(origin.size == 3
                      and origin[2] in (0.0, 180.0),
                      "newpole shape", origin)
                # pole point maps to new north pole; origin
                # point maps to (0,0)
                e = env(f"[la,lo]=rotatem({plat!r},{plon!r},"
                        f"{row(origin)},'forward','degrees');")
                check(abs(float(np.asarray(e["la"]).ravel()[0])
                          - 90) < 1e-9, "rotatem pole",
                      e["la"], 90)
                e = env(f"[la,lo]=rotatem({origin[0]!r},"
                        f"{origin[1]!r},{row(origin)},"
                        "'forward','degrees');")
                check(abs(float(np.asarray(e["la"]).ravel()[0]))
                      < 1e-9, "rotatem origin lat", e["la"], 0)
                check(abs(float(np.asarray(e["lo"]).ravel()[0]))
                      < 1e-9, "rotatem origin lon", e["lo"], 0)
                # roundtrip on random points, radians default
                pts_lat = rng.uniform(-80, 80, 5)
                pts_lon = rng.uniform(-180, 180, 5)
                e = env(f"[la,lo]=rotatem("
                        f"{col(np.deg2rad(pts_lat))},"
                        f"{col(np.deg2rad(pts_lon))},"
                        f"{row(np.deg2rad(origin))},'forward');"
                        "[la2,lo2]=rotatem(la,lo,"
                        f"{row(np.deg2rad(origin))},'inverse');")
                check_arr(np.rad2deg(np.asarray(
                    e["la2"], dtype=float)),
                    pts_lat.reshape(-1, 1),
                    "rotatem roundtrip lat", 1e-9)
                check_lon(np.rad2deg(np.asarray(
                    e["lo2"], dtype=float).ravel()), pts_lon,
                    "rotatem roundtrip lon", 1e-9)
                # orientation: azimuth from origin to true
                # north pole in the new system equals theta
                theta = float(rng.uniform(0, 360))
                org = [origin[0], origin[1], theta]
                e = env("[la,lo]=rotatem(90,0,"
                        f"{row(org)},'forward','degrees');")
                nla = float(np.asarray(e["la"]).ravel()[0])
                nlo = float(np.asarray(e["lo"]).ravel()[0])
                _d, az_n = ref_gc(0, 0, nla, nlo)
                check(abs((az_n - theta + 180) % 360 - 180)
                      < 1e-7, "rotatem orientation", az_n, theta)

            # ===== DM / DMS =====
            for _ in range(10):
                vals = rng.uniform(-180, 180, 6)
                cases += 1
                e = env(f"d=degrees2dm({col(vals)});"
                        "b=dm2degrees(d);")
                check_arr(e["b"], vals.reshape(-1, 1),
                          "dm roundtrip", 1e-10)
                d = np.asarray(e["d"], dtype=float)
                check(np.all(np.abs(d[:, 1]) < 60),
                      "dm minutes range")
                e = env(f"d=degrees2dms({col(vals)});"
                        "b=dms2degrees(d);")
                check_arr(e["b"], vals.reshape(-1, 1),
                          "dms roundtrip", 1e-10)
                d = np.asarray(e["d"], dtype=float)
                check(np.all(np.abs(d[:, 1]) < 60)
                      and np.all(np.abs(d[:, 2]) < 60),
                      "dms range")
                check(np.all(d[:, 1] == np.floor(d[:, 1])),
                      "dms integer minutes")

            # ===== oblateSpheroid =====
            cases += 1
            e = env("e=oblateSpheroid();s=e.SemimajorAxis;")
            check(float(np.asarray(e["s"]).ravel()[0]) == 1.0,
                  "oblateSpheroid a")
            e = env("e=oblateSpheroid();s=e.Eccentricity;")
            check(float(np.asarray(e["s"]).ravel()[0]) == 0.0,
                  "oblateSpheroid e")
            e = env("e=oblateSpheroid();s=e.SurfaceArea;")
            check(abs(float(np.asarray(e["s"]).ravel()[0])
                      - 4 * np.pi) < 1e-12,
                  "oblateSpheroid area")

        print(f"fuzz590: {cases} cases, {elements} elements, "
              f"{len(mismatches)} mismatches")
        self.assertEqual(mismatches, [])

    def test_invalid_inputs(self):
        bad = [
            "s=track2('xx',0,0,10,10);",
            "s=track2(95,0,10,10);",
            "s=track1(0,0,90,10,'degrees',1);",
            "s=track([0 0]);",
            "s=departure(0,10,95);",
            "s=meridianarc(0,1);",
            "s=meridianarc(0,2,wgs84Ellipsoid());",
            "s=gc2sc(95,0,45);",
            "s=scircle1(0,0,-5);",
            "s=scircle1(0,0,10,30);",
            "s=areaint([0 0],[0 10]);",
            "s=areaquad(95,0,10,10);",
            "s=earthRadius('furlong');",
            "s=rsphere('bogus',wgs84Ellipsoid());",
            "s=rcurve('bogus',wgs84Ellipsoid(),45);",
            "s=convertlat(wgs84Ellipsoid(),45,'geodetic',"
            "'bogus');",
            "s=axes2ecc(3,5);",
            "s=majaxis(3,1);",
            "s=ecc2flat(1.5);",
            "s=flat2ecc(-0.1);",
            "s=distdim(1,'furlong','km');",
            "s=unitsratio('meter','degrees');",
            "s=validateLengthUnit('furlong');",
            "s=meanm([0 10],[0]);",
            "[la,lo]=stdm(10,20);",
            "s=newpole(95,0);",
            "[la,lo]=rotatem(0,0,[0 0 0],'sideways',"
            "'degrees');",
            "d=degrees2dm([1 2]);",
            "s=dm2degrees([1 60]);",
            "s=dms2degrees([1 30.5 0]);",
            "s=dms2degrees([1 -30 0]);",
            "s=dms2degrees([0 -30 -5]);",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src) as cm:
                env(src)
            self.assertNotIn("undefined", str(cm.exception),
                             src)

    def test_help_examples(self):
        for n in NAMES:
            example = mr.BUILTIN_HELP[n].split("مثال:")[-1].strip()
            e = env(example)
            self.assertIn("s", e, n)

    # ---------- deviation pins ----------
    def test_d1_oblate_spheroid_interrelated(self):
        # MATLAB: setting SemimajorAxis and InverseFlattening
        # updates SemiminorAxis and Eccentricity.
        e = env("e=oblateSpheroid();"
                "e.SemimajorAxis=6378137;"
                "e.InverseFlattening=298.257222101;"
                "s=e.SemiminorAxis;")
        self.assertAlmostEqual(
            float(np.asarray(e["s"]).ravel()[0]),
            6356752.3141, delta=0.01)

    @unittest.expectedFailure
    def test_d3_areaint_matlab_origin_anomaly(self):
        # MATLAB Answers reports areaint of the [-1,1]x[-1,1]
        # rectangle on the earth ellipsoid as 7.7333e10,
        # about pi/2 times the quadrangle area; Taraz returns
        # the geodesic-polygon area instead.
        e = env("s=areaint([-1 -1 1 1 -1],[1 -1 -1 1 1],"
                "wgs84Ellipsoid());")
        got = float(np.asarray(e["s"]).ravel()[0])
        self.assertAlmostEqual(got, 7.7333e10,
                               delta=7.7333e7)

    @unittest.expectedFailure
    def test_d6_indian_foot_definition(self):
        # Taraz uses the EPSG Indian foot; the 1962 definition
        # is 0.3047996 m exactly.
        got = float(np.asarray(env(
            "s=unitsratio('meter','Indian foot');")["s"])
            .ravel()[0])
        self.assertAlmostEqual(got, 0.3047996, delta=1e-12)

    def test_d7_distdim_planet_table(self):
        # MATLAB distdim accepts every planet name; Taraz has
        # earth and mars only and errors explicitly.
        e = env("s=distdim(1,'degrees','km','moon');")
        self.assertTrue(np.isfinite(
            float(np.asarray(e["s"]).ravel()[0])))

    def test_d8_bare_earth_radius(self):
        # MATLAB: bare earthRadius calls the function.
        e = env("s=earthRadius;")
        self.assertEqual(float(np.asarray(e["s"]).ravel()[0]),
                         6371000.0)


if __name__ == "__main__":
    unittest.main()
