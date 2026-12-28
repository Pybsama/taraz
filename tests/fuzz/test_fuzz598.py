#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 598 Aerospace Toolbox core, second pass.

All 34 names were absent at lane start (4,748 builtins; the
step-422 first pass already existed and is untouched):
atmoslapse, atmoscoesa, atmospalt, correctairspeed,
alphabeta, dpressure, rrdelta, rrsigma, rrtheta, angle2quat,
quat2angle, quatdivide, quatmod, quatexp, quatlog,
quatinterp, angle2rod, rod2angle, dcm2rod, rod2dcm,
quat2rod, rod2quat, gravityzonal, gravitycentrifugal,
geocradius, geoc2geod, geod2geoc, lla2ned, ned2lla, lla2enu,
enu2lla, lla2flat, flat2lla, mjuliandate.

Contracts from official MathWorks pages: COESA 1976 to
84,852 m geopotential with Warning/Error/None action and
linear-temperature/log-pressure extrapolation; atmoslapse
ten positional inputs plus optional height0 with held
temperature/pressure below height0 and above the tropopause;
atmospalt inverse COESA over 0.3961..101325 Pa;
correctairspeed TAS/CAS/EAS Equation method (TableLookup is
deviation D1); alphabeta/dpressure and the relative ratios
rrdelta/rrsigma/rrtheta against sea-level denominators with
isentropic total values; scalar-first passive quaternions
(step-422 convention) with all twelve rotation sequences,
quatdivide = q * inv(r), quatmod = root sum of squares,
quatinterp slerp/lerp/nlerp; Euler-Rodrigues vector =
quaternion vector part over scalar part; gravityzonal Earth
degree 4 default plus Custom, gravitycentrifugal Earth rate;
geocradius/geoc2geod/geod2geoc WGS84 default plus custom
(flattening, Re); lla/ned/enu flat or ellipsoid methods and
lla2flat/flat2lla with psio degrees clockwise from north and
href positive down; mjuliandate from calendar components or
a date vector.  Seeded fuzz (three seeds) against independent
references written separately here (layered hydrostatic
integration, scipy brentq impact-pressure solve, scipy
Rotation for angle/quaternion extraction, numerical gradient
of the zonal potential, ECEF geodesy, datetime ordinals).
Twelve undocumented names rejected.  Deviations D1-D8 in
fuzz598-fa.md; D1-D7 pinned expectedFailure at step 598,
D8 recorded without a pin.  Step 601 (ext_compat601.py)
genuinely fixed D1-D6, so those six pins were removed;
D7 stays pinned because atmosnonstd is still absent even
though igrfmagm now exists.
"""
import datetime
import math
import unittest

import numpy as np
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation

import mr

NAMES = ("atmoslapse atmoscoesa atmospalt correctairspeed "
         "alphabeta dpressure rrdelta rrsigma rrtheta "
         "angle2quat quat2angle quatdivide quatmod quatexp "
         "quatlog quatinterp angle2rod rod2angle dcm2rod "
         "rod2dcm quat2rod rod2quat gravityzonal "
         "gravitycentrifugal geocradius geoc2geod geod2geoc "
         "lla2ned ned2lla lla2enu enu2lla lla2flat flat2lla "
         "mjuliandate").split()
REJECTED = ("equivalentairspeed tas2cas cas2tas eas2tas "
            "tas2eas windspeed speedOfSound dynamicPressure "
            "atmosDensity atmosPressure liftCoefficient "
            "dragCoefficient").split()
SEQS = ("ZYX", "ZYZ", "ZXY", "ZXZ", "YXZ", "YXY", "YZX",
        "YZY", "XYZ", "XYX", "XZY", "XZX")


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def col(x):
    return lit(np.asarray(x, dtype=float).reshape(-1, 1))


def row(x):
    return lit(np.asarray(x, dtype=float).reshape(1, -1))


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


# ---------- independent references ----------
R_AIR, G0, P_SEA = 287.05287, 9.80665, 101325.0
LAYERS = [(0.0, 288.15, -0.0065), (11000.0, 216.65, 0.0),
          (20000.0, 216.65, 0.001), (32000.0, 228.65, 0.0028),
          (47000.0, 270.65, 0.0), (51000.0, 270.65, -0.0028),
          (71000.0, 214.65, -0.002), (84852.0, None, None)]


def ref_coesa(h):
    # hydrostatic integration layer by layer from sea level
    if h < 0:
        t = 288.15 - 0.0065 * h
        return t, P_SEA * (t / 288.15) ** (G0 / (R_AIR * 0.0065))
    p = P_SEA
    for i in range(len(LAYERS) - 1):
        hb, tb, lapse = LAYERS[i]
        top = LAYERS[i + 1][0]
        hh = min(h, top)
        t = tb + lapse * (hh - hb)
        if lapse == 0:
            p *= math.exp(-G0 * (hh - hb) / (R_AIR * tb))
        else:
            p *= (t / tb) ** (-G0 / (R_AIR * lapse))
        if h <= top:
            return t, p
    t_top = 214.65 - 0.002 * (84852.0 - 71000.0)
    t = t_top - 0.002 * (h - 84852.0)
    return t, p * (t / t_top) ** (G0 / (R_AIR * 0.002))


def ref_impact(mach):
    g = 1.4
    if mach <= 1:
        return (1 + 0.2 * mach ** 2) ** 3.5 - 1
    return ((2.4 ** 2 * mach ** 2)
            / (5.6 * mach ** 2 - 0.8)) ** 3.5 \
        * ((2.8 * mach ** 2 - 0.4) / 2.4) - 1


def ref_correct(v, sos, p, in_ty, out_ty):
    a0 = math.sqrt(1.4 * R_AIR * 288.15)
    rho = 1.4 * p / sos ** 2
    if in_ty == "TAS":
        tas = v
    elif in_ty == "EAS":
        tas = v * math.sqrt(1.225 / rho)
    else:
        qc = P_SEA * ref_impact(v / a0)
        tas = brentq(lambda m: ref_impact(m) - qc / p,
                     0, 20) * sos
    if out_ty == "TAS":
        return tas
    if out_ty == "EAS":
        return tas * math.sqrt(rho / 1.225)
    qc = p * ref_impact(tas / sos)
    return brentq(lambda m: ref_impact(m) - qc / P_SEA,
                  0, 20) * a0


def ref_passive_dcm(angs, seq):
    d = np.eye(3)
    for axis, ang in zip(seq, angs):
        c, s = math.cos(ang), math.sin(ang)
        if axis == "X":
            m = [[1, 0, 0], [0, c, s], [0, -s, c]]
        elif axis == "Y":
            m = [[c, 0, -s], [0, 1, 0], [s, 0, c]]
        else:
            m = [[c, s, 0], [-s, c, 0], [0, 0, 1]]
        d = np.array(m, float) @ d
    return d


def ref_quat_dcm(q):
    q = np.asarray(q, float)
    q = q / np.linalg.norm(q)
    # active matrix from scipy, transposed for passive DCM
    return Rotation.from_quat(
        [q[1], q[2], q[3], q[0]]).as_matrix().T


def ref_angles_from_quat(q, seq):
    # active matrix A1 A2 A3; scipy intrinsic euler in seq
    # order returns the three angles in seq order
    a = ref_quat_dcm(q).T
    return Rotation.from_matrix(a).as_euler(seq)


def ref_qmul(q, r):
    w1, v1 = q[0], np.asarray(q[1:], float)
    w2, v2 = r[0], np.asarray(r[1:], float)
    return np.concatenate([[w1 * w2 - v1 @ v2],
                           w1 * v2 + w2 * v1
                           + np.cross(v1, v2)])


WGS_A, WGS_F = 6378137.0, 1 / 298.257223563
WGS_E2 = WGS_F * (2 - WGS_F)


def ref_ecef(lat, lon, h):
    phi, lam = math.radians(lat), math.radians(lon)
    n = WGS_A / math.sqrt(1 - WGS_E2 * math.sin(phi) ** 2)
    return np.array([(n + h) * math.cos(phi) * math.cos(lam),
                     (n + h) * math.cos(phi) * math.sin(lam),
                     (n * (1 - WGS_E2) + h) * math.sin(phi)])


def ref_geodetic(xyz):
    x, y, z = xyz
    lon = math.atan2(y, x)
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1 - WGS_E2))
    for _ in range(50):
        n = WGS_A / math.sqrt(1 - WGS_E2 * math.sin(lat) ** 2)
        h = p / math.cos(lat) - n
        lat = math.atan2(z, p * (1 - WGS_E2 * n / (n + h)))
    n = WGS_A / math.sqrt(1 - WGS_E2 * math.sin(lat) ** 2)
    return np.array([math.degrees(lat), math.degrees(lon),
                     p / math.cos(lat) - n])


def ref_local(lla, lla0, enu, method):
    lat, lon, alt = lla
    lat0, lon0, alt0 = lla0
    if method == "ellipsoid":
        d = ref_ecef(lat, lon, alt) - ref_ecef(lat0, lon0, alt0)
        phi, lam = math.radians(lat0), math.radians(lon0)
        north = np.array([-math.sin(phi) * math.cos(lam),
                          -math.sin(phi) * math.sin(lam),
                          math.cos(phi)])
        east = np.array([-math.sin(lam), math.cos(lam), 0])
        up = np.array([math.cos(phi) * math.cos(lam),
                       math.cos(phi) * math.sin(lam),
                       math.sin(phi)])
        neu = np.array([d @ north, d @ east, d @ up])
    else:
        phi0 = math.radians(lat0)
        den = 1 - WGS_E2 * math.sin(phi0) ** 2
        rm = WGS_A * (1 - WGS_E2) / den ** 1.5
        rn = WGS_A / math.sqrt(den)
        neu = np.array([math.radians(lat - lat0) * rm,
                         math.radians(lon - lon0) * rn
                         * math.cos(phi0),
                         alt - alt0])
    return np.array([neu[1], neu[0], neu[2]]) if enu \
        else np.array([neu[0], neu[1], -neu[2]])


def ref_zonal_potential(pos, re, gm, jvals):
    r = np.linalg.norm(pos)
    s = pos[2] / r
    leg = {2: (3 * s * s - 1) / 2,
           3: (5 * s ** 3 - 3 * s) / 2,
           4: (35 * s ** 4 - 30 * s * s + 3) / 8}
    u = gm / r
    for k, jn in enumerate(jvals):
        n = k + 2
        u -= gm * jn * (re / r) ** n * leg[n] / r
    return u


class TestFuzz598(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)
            e = env(f"s=exist('{n}');")
            self.assertEqual(float(get(e).ravel()[0]), 0.0, n)

    def test_documented_examples(self):
        # alphabeta / dpressure MathWorks examples
        e = env("[alpha,beta]=alphabeta("
                "[84.3905 33.7562 10.1269]); s=[alpha beta];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.1194, 0.3780], atol=5e-5)
        e = env("s=dpressure([25.7222 10.2889 3.0867],"
                "[1.225 0.3639]);")
        np.testing.assert_allclose(
            get(e).ravel(), [475.9252, 141.3789], atol=5e-5)
        # relative-ratio examples
        e = env("s=rrdelta([101325 22632.0672 4328.1393],"
                "0.5,1.4);")
        np.testing.assert_allclose(
            get(e).ravel(), [1.1862, 0.2650, 0.0507], atol=5e-5)
        e = env("s=rrsigma([1.225 0.3639 0.0953],0.5,1.4);")
        np.testing.assert_allclose(
            get(e).ravel(), [1.1297, 0.3356, 0.0879], atol=5e-5)
        e = env("s=rrtheta([273.15 310.9278 373.15],0.5,1.4);")
        np.testing.assert_allclose(
            get(e).ravel(), [0.9953, 1.1330, 1.3597], atol=5e-5)
        # atmospalt / geoc2geod / geod2geoc / lla2flat / lla2enu
        e = env("s=atmospalt([101325 26436],'Error');")
        np.testing.assert_allclose(get(e).ravel(), [0, 10000],
                                   atol=0.1)
        e = env("[gd,h]=geoc2geod([0 45 90],6379136,'WGS84');"
                "s=[gd;h];")
        np.testing.assert_allclose(
            get(e), [[0, 45.1921, 90],
                     [999, 11718, 22384]], atol=0.6)
        e = env("[gc,r]=geod2geoc([0 45 90],[1000 0 2000],"
                "'WGS84'); s=[gc;r];")
        np.testing.assert_allclose(
            get(e), [[0, 44.8076, 90],
                     [6379137, 6367490, 6358752]], atol=60)
        e = env("s=lla2flat([0.1 44.95 1000],[0 45],5,-100);")
        np.testing.assert_allclose(
            get(e).ravel(), [10530, -6509, -900], atol=1.0)
        e = env("s=lla2enu([45.976 7.658 4531],"
                "[46.017 7.750 1673],'flat');")
        np.testing.assert_allclose(
            get(e).ravel(), [-7124.4, -4557.2, 2858.0],
            atol=0.05)
        # quat2angle / quat2rod / rod2angle examples
        e = env("[yaw,pitch,roll]=quat2angle([1 0 1 0]);"
                "s=[yaw pitch roll];")
        np.testing.assert_allclose(
            get(e).ravel(), [0, math.pi / 2, 0], atol=1e-12)
        e = env("s=quat2rod([-0.7071 0 0.7071 0]);")
        np.testing.assert_allclose(get(e).ravel(), [0, -1, 0],
                                   atol=1e-4)

    def test_fuzz(self):
        cases = 0
        elements = 0
        mismatches = []

        def check(cond, label):
            if not cond:
                mismatches.append(label)

        def close(got, want, label, tol=1e-8):
            nonlocal elements
            got = np.asarray(got, dtype=float)
            want = np.asarray(want, dtype=float)
            elements += want.size
            scale = np.maximum(1.0, np.abs(want))
            check(got.shape == want.shape
                  and np.all(np.abs(got - want)
                             <= tol * scale),
                  f"{label}: got {got} want {want}")

        for seed in (598598, 2718, 42):
            rng = np.random.default_rng(seed)

            # ---- atmosphere ----
            for trial in range(5):
                cases += 1
                h = rng.uniform(-2000, 90000, 6)
                e = env("[T,a,P,rho]=atmoscoesa(" + row(h)
                        + "); s=[T;a;P;rho];")
                want = np.empty((4, 6))
                for i, hh in enumerate(h):
                    t, p = ref_coesa(hh)
                    want[:, i] = [t, math.sqrt(1.4 * R_AIR * t),
                                  p, p / (R_AIR * t)]
                close(get(e), want, f"atmoscoesa {seed}",
                      tol=1e-9)
                p_in = want[2]
                e = env("s=atmospalt(" + row(p_in) + ");")
                close(get(e), h.reshape(1, -1),
                      f"atmospalt {seed}", tol=1e-7)
            for trial in range(4):
                cases += 1
                lapse = rng.uniform(0.003, 0.009)
                t0 = rng.uniform(270, 305)
                p0 = rng.uniform(90000, 105000)
                h_tropo = rng.uniform(9000, 13000)
                h_trop = h_tropo + rng.uniform(5000, 12000)
                h = rng.uniform(-1000, h_trop + 5000, 5)
                e = env("[T,a,P,rho]=atmoslapse(" + row(h)
                        + f",9.80665,1.4,287.0531,{lapse!r},"
                        f"{h_tropo!r},{h_trop!r},1.225,"
                        f"{p0!r},{t0!r}); s=[T;a;P;rho];")
                want = np.empty((4, 5))
                t_tr = t0 - lapse * h_tropo
                p_tr = p0 * (t_tr / t0) ** (G0 / (287.0531
                                                  * lapse))
                for i, hh in enumerate(h):
                    if hh <= 0:
                        t, p = t0, p0
                    elif hh <= h_tropo:
                        t = t0 - lapse * hh
                        p = p0 * (t / t0) ** (G0 / (287.0531
                                                    * lapse))
                    elif hh <= h_trop:
                        t = t_tr
                        p = p_tr * math.exp(
                            -G0 * (hh - h_tropo)
                            / (287.0531 * t_tr))
                    else:
                        t = t_tr
                        p = p_tr * math.exp(
                            -G0 * (h_trop - h_tropo)
                            / (287.0531 * t_tr))
                    want[:, i] = [t, math.sqrt(1.4 * 287.0531
                                               * t),
                                  p, p / (287.0531 * t)]
                close(get(e), want, f"atmoslapse {seed}",
                      tol=1e-9)

            # ---- flight parameters ----
            for trial in range(6):
                cases += 1
                vel = rng.normal(0, 60, (4, 3))
                vel[:, 0] = np.abs(vel[:, 0]) + 20
                rho = rng.uniform(0.1, 1.3, 4)
                e = env("[alpha,beta]=alphabeta(" + lit(vel)
                        + "); s=[alpha beta];")
                spd = np.linalg.norm(vel, axis=1)
                want = np.column_stack([
                    np.arctan2(vel[:, 2], vel[:, 0]),
                    np.arcsin(vel[:, 1] / spd)])
                close(get(e), want, f"alphabeta {seed}")
                e = env("s=dpressure(" + lit(vel) + ","
                        + row(rho) + ");")
                close(get(e), (0.5 * rho * spd ** 2)
                      .reshape(-1, 1), f"dpressure {seed}")
                mach = rng.uniform(0, 2.5, 4)
                g = rng.uniform(1.2, 1.67, 4)
                p0 = rng.uniform(1000, 101325, 4)
                factor = 1 + (g - 1) / 2 * mach ** 2
                e = env("s=rrdelta(" + row(p0) + "," + row(mach)
                        + "," + row(g) + ");")
                close(get(e), ((p0 / P_SEA)
                               * factor ** (g / (g - 1)))
                      .reshape(1, -1), f"rrdelta {seed}")
                e = env("s=rrsigma(" + row(rho) + ","
                        + row(mach) + "," + row(g) + ");")
                close(get(e), ((rho / 1.225)
                               * factor ** (1 / (g - 1)))
                      .reshape(1, -1), f"rrsigma {seed}")
                t0 = rng.uniform(200, 320, 4)
                e = env("s=rrtheta(" + row(t0) + ","
                        + row(mach) + "," + row(g) + ");")
                close(get(e), ((t0 / 288.15) * factor)
                      .reshape(1, -1), f"rrtheta {seed}")
            for trial in range(6):
                cases += 1
                v = rng.uniform(10, 500, 3)
                sos = rng.uniform(290, 345, 3)
                p = rng.uniform(5000, 101325, 3)
                in_ty, out_ty = [("TAS", "CAS"), ("CAS", "TAS"),
                                 ("EAS", "TAS"), ("TAS", "EAS"),
                                 ("CAS", "EAS"),
                                 ("EAS", "CAS")][trial]
                e = env("s=correctairspeed(" + col(v) + ","
                        + col(sos) + "," + col(p)
                        + f",'{in_ty}','{out_ty}','Equation');")
                want = np.array([ref_correct(v[i], sos[i], p[i],
                                             in_ty, out_ty)
                                 for i in range(3)]) \
                    .reshape(-1, 1)
                close(get(e), want,
                      f"correctairspeed {in_ty}->{out_ty} {seed}",
                      tol=1e-9)

            # ---- rotations ----
            for trial in range(8):
                cases += 1
                seq = SEQS[trial % len(SEQS)] if trial < 6 \
                    else SEQS[rng.integers(0, 12)]
                angs = rng.uniform(-1.2, 1.2, 3)
                if seq[0] == seq[2]:
                    angs[1] = rng.uniform(0.2, 2.8)
                src_angs = ",".join(repr(float(x)) for x in angs)
                e = env(f"s=angle2quat({src_angs},'{seq}');")
                q = get(e).ravel()
                # DCM equivalence against the passive product
                close(ref_quat_dcm(q),
                      ref_passive_dcm(angs, seq),
                      f"angle2quat dcm {seq} {seed}", tol=1e-10)
                e = env(f"[a1,a2,a3]=quat2angle({row(q)},"
                        f"'{seq}'); s=[a1 a2 a3];")
                close(get(e).ravel(),
                      ref_angles_from_quat(q, seq),
                      f"quat2angle {seq} {seed}", tol=1e-9)
                e = env(f"s=angle2rod({src_angs},'{seq}');")
                rod = get(e).ravel()
                close(rod, q[1:] / q[0],
                      f"angle2rod {seq} {seed}", tol=1e-9)
                e = env(f"[a1,a2,a3]=rod2angle({row(rod)},"
                        f"'{seq}'); s=[a1 a2 a3];")
                close(get(e).ravel(),
                      ref_angles_from_quat(q, seq),
                      f"rod2angle {seq} {seed}", tol=1e-9)
                e = env(f"s=rod2dcm({row(rod)});")
                got_dcm = get(e)
                if got_dcm.ndim == 3:
                    got_dcm = got_dcm[:, :, 0]
                close(got_dcm, ref_passive_dcm(angs, seq),
                      f"rod2dcm {seq} {seed}", tol=1e-10)
                e = env("s=dcm2rod("
                        + lit(ref_passive_dcm(angs, seq))
                        + ");")
                close(get(e).ravel(), rod,
                      f"dcm2rod {seq} {seed}", tol=1e-9)
                e = env(f"s=rod2quat({row(rod)});")
                qq = np.concatenate([[1.0], rod])
                close(get(e).ravel(),
                      qq / np.linalg.norm(qq),
                      f"rod2quat {seq} {seed}", tol=1e-10)
                e = env(f"s=quat2rod({row(q)});")
                close(get(e).ravel(), rod,
                      f"quat2rod {seq} {seed}", tol=1e-10)
            for trial in range(6):
                cases += 1
                q = rng.normal(0, 1, (3, 4))
                r = rng.normal(0, 1, (3, 4))
                e = env("s=quatdivide(" + lit(q) + ","
                        + lit(r) + ");")
                want = np.array([
                    ref_qmul(q[i], np.concatenate(
                        [[r[i, 0]], -r[i, 1:]])
                        / np.sum(r[i] ** 2))
                    for i in range(3)])
                close(get(e), want, f"quatdivide {seed}")
                e = env("s=quatmod(" + lit(q) + ");")
                close(get(e), np.linalg.norm(q, axis=1)
                      .reshape(-1, 1), f"quatmod {seed}")
                e = env("s=quatexp(" + lit(q) + ");")
                want = np.empty_like(q)
                for i in range(3):
                    th = np.linalg.norm(q[i, 1:])
                    want[i, 0] = math.exp(q[i, 0]) * math.cos(th)
                    want[i, 1:] = math.exp(q[i, 0]) \
                        * math.sin(th) / th * q[i, 1:]
                close(get(e), want, f"quatexp {seed}")
                e = env("s=quatlog(" + lit(q) + ");")
                want = np.empty_like(q)
                for i in range(3):
                    n = np.linalg.norm(q[i])
                    vn = np.linalg.norm(q[i, 1:])
                    th = math.acos(q[i, 0] / n)
                    want[i, 0] = math.log(n)
                    want[i, 1:] = th / vn * q[i, 1:]
                close(get(e), want, f"quatlog {seed}")
                # interp between unit quaternions
                p = q / np.linalg.norm(q, axis=1,
                                       keepdims=True)
                qq = r / np.linalg.norm(r, axis=1,
                                        keepdims=True)
                f = rng.uniform(0, 1, 3)
                for method in ("slerp", "lerp", "nlerp"):
                    e = env("s=quatinterp(" + lit(p) + ","
                            + lit(qq) + "," + col(f)
                            + f",'{method}');")
                    want = np.empty_like(p)
                    for i in range(3):
                        a_, b_ = p[i], qq[i].copy()
                        if method == "lerp":
                            want[i] = (1 - f[i]) * a_ + f[i] * b_
                            continue
                        dot = a_ @ b_
                        if dot < 0:
                            b_, dot = -b_, -dot
                        if method == "nlerp":
                            w = (1 - f[i]) * a_ + f[i] * b_
                            want[i] = w / np.linalg.norm(w)
                        else:
                            om = math.acos(min(1.0, dot))
                            want[i] = (math.sin((1 - f[i]) * om)
                                       * a_
                                       + math.sin(f[i] * om)
                                       * b_) / math.sin(om)
                    close(get(e), want,
                          f"quatinterp {method} {seed}",
                          tol=1e-9)

            # ---- gravity / geodesy ----
            for trial in range(5):
                cases += 1
                pos = rng.normal(0, 1, (3, 3))
                pos = pos / np.linalg.norm(pos, axis=1,
                                           keepdims=True) \
                    * rng.uniform(6.4e6, 2e7, (3, 1))
                degree = [2, 3, 4][trial % 3]
                jvals = [1.08262668e-3, -2.53265648e-6,
                         -1.61962159e-6][:degree - 1]
                e = env("[gx,gy,gz]=gravityzonal(" + lit(pos)
                        + f",'Earth',{degree}); s=[gx gy gz];")
                want = np.empty_like(pos)
                step = 10.0
                for i in range(3):
                    for k in range(3):
                        dp = pos[i].copy()
                        dm = pos[i].copy()
                        dp[k] += step
                        dm[k] -= step
                        want[i, k] = (
                            ref_zonal_potential(
                                dp, WGS_A, 3.986004418e14,
                                jvals)
                            - ref_zonal_potential(
                                dm, WGS_A, 3.986004418e14,
                                jvals)) / (2 * step)
                close(get(e), want, f"gravityzonal {seed}",
                      tol=1e-7)
                e = env("[gx,gy,gz]=gravitycentrifugal("
                        + lit(pos) + "); s=[gx gy gz];")
                want = 7.292115e-5 ** 2 * np.column_stack(
                    [pos[:, 0], pos[:, 1], np.zeros(3)])
                close(get(e), want,
                      f"gravitycentrifugal {seed}")
                lat = rng.uniform(-89, 89, 4)
                e = env("s=geocradius(" + row(lat) + ");")
                b = WGS_A * (1 - WGS_F)
                phi = np.radians(lat)
                want = np.sqrt(
                    ((WGS_A ** 2 * np.cos(phi)) ** 2
                     + (b ** 2 * np.sin(phi)) ** 2)
                    / ((WGS_A * np.cos(phi)) ** 2
                       + (b * np.sin(phi)) ** 2))
                close(get(e), want.reshape(1, -1),
                      f"geocradius {seed}")
                h = rng.uniform(0, 50000, 4)
                e = env("[gc,r]=geod2geoc(" + row(lat) + ","
                        + row(h) + "); s=[gc;r];")
                want = np.empty((2, 4))
                for i in range(4):
                    xyz = ref_ecef(lat[i], 0, h[i])
                    want[0, i] = math.degrees(math.atan2(
                        xyz[2], math.hypot(xyz[0], xyz[1])))
                    want[1, i] = np.linalg.norm(xyz)
                close(get(e), want, f"geod2geoc {seed}",
                      tol=1e-9)
                e = env("[gd,hh]=geoc2geod(" + row(want[0])
                        + "," + row(want[1]) + "); s=[gd;hh];")
                close(get(e), np.vstack([lat, h]),
                      f"geoc2geod {seed}", tol=1e-8)

            # ---- local coordinates ----
            for trial in range(6):
                cases += 1
                lla0 = np.array([rng.uniform(-70, 70),
                                 rng.uniform(-170, 170),
                                 rng.uniform(0, 3000)])
                lla = lla0 + np.array(
                    [rng.uniform(-0.5, 0.5),
                     rng.uniform(-0.5, 0.5),
                     rng.uniform(-500, 5000)])
                method = "ellipsoid" if trial % 2 == 0 \
                    else "flat"
                for fn, enu in (("lla2ned", False),
                                ("lla2enu", True)):
                    e = env(f"s={fn}({row(lla)},{row(lla0)},"
                            f"'{method}');")
                    close(get(e).ravel(),
                          ref_local(lla, lla0, enu, method),
                          f"{fn} {method} {seed}", tol=1e-8)
                xyz = ref_local(lla, lla0, False, method)
                e = env(f"s=ned2lla({row(xyz)},{row(lla0)},"
                        f"'{method}');")
                if method == "ellipsoid":
                    want = ref_geodetic(
                        ref_ecef(*lla0)
                        + xyz[0] * np.array([
                            -math.sin(math.radians(lla0[0]))
                            * math.cos(math.radians(lla0[1])),
                            -math.sin(math.radians(lla0[0]))
                            * math.sin(math.radians(lla0[1])),
                            math.cos(math.radians(lla0[0]))])
                        + xyz[1] * np.array([
                            -math.sin(math.radians(lla0[1])),
                            math.cos(math.radians(lla0[1])), 0])
                        - xyz[2] * np.array([
                            math.cos(math.radians(lla0[0]))
                            * math.cos(math.radians(lla0[1])),
                            math.cos(math.radians(lla0[0]))
                            * math.sin(math.radians(lla0[1])),
                            math.sin(math.radians(lla0[0]))]))
                else:
                    want = lla
                close(get(e).ravel(), want,
                      f"ned2lla {method} {seed}", tol=1e-8)
                xyz_e = ref_local(lla, lla0, True, method)
                e = env(f"s=enu2lla({row(xyz_e)},{row(lla0)},"
                        f"'{method}');")
                close(get(e).ravel(), lla if method == "flat"
                      else want, f"enu2lla {method} {seed}",
                      tol=1e-8)
                # flat Earth frame
                psio = rng.uniform(-180, 180)
                href = rng.uniform(-500, 500)
                e = env(f"s=lla2flat({row(lla)},"
                        f"{row(lla0[:2])},{psio!r},{href!r});")
                neu = ref_local(lla, [lla0[0], lla0[1], 0],
                                False, "flat")
                psi = math.radians(psio)
                want = np.array([
                    neu[0] * math.cos(psi)
                    + neu[1] * math.sin(psi),
                    -neu[0] * math.sin(psi)
                    + neu[1] * math.cos(psi),
                    -lla[2] - href])
                close(get(e).ravel(), want,
                      f"lla2flat {seed}", tol=1e-8)
                e = env(f"s=flat2lla({row(want)},"
                        f"{row(lla0[:2])},{psio!r},{href!r});")
                close(get(e).ravel(), lla, f"flat2lla {seed}",
                      tol=1e-8)

            # ---- modified Julian date ----
            for trial in range(4):
                cases += 1
                dates = []
                for _ in range(3):
                    y = int(rng.integers(1900, 2100))
                    mo = int(rng.integers(1, 13))
                    d = int(rng.integers(1, 29))
                    hh = rng.uniform(0, 24)
                    dates.append((y, mo, d, hh))
                vec = np.array([[y, mo, d, int(hh),
                                 int((hh % 1) * 60),
                                 ((hh % 1) * 60 % 1) * 60]
                                for y, mo, d, hh in dates])
                e = env("s=mjuliandate(" + lit(vec) + ");")
                want = []
                for y, mo, d, hh in dates:
                    ordinal = datetime.date(y, mo, d).toordinal()
                    want.append(ordinal - 678576 + hh / 24)
                close(get(e), np.array(want).reshape(-1, 1),
                      f"mjuliandate {seed}", tol=1e-9)

        print(f"fuzz598: {cases} cases, {elements} elements, "
              f"{len(mismatches)} mismatches")
        self.assertEqual(mismatches, [])

    def test_invalid_inputs(self):
        bad = [
            "s=atmoscoesa(90000,'Error');",
            "s=atmoscoesa(1000,'Bogus');",
            "s=atmoslapse(1000,9.8,1.4,287,0.0065,20000,"
            "11000,1.225,101325,288.15);",
            "s=atmospalt(-5);",
            "s=atmospalt(200000,'Error');",
            "s=correctairspeed(100,340,101325,'IAS','TAS');",
            "s=correctairspeed(-1,340,101325,'TAS','CAS');",
            "s=correctairspeed(100,340,101325,'TAS','CAS',"
            "'Bogus');",
            "[a,b]=alphabeta([0 0 0]); s=a;",
            "s=dpressure([1 2],[1 1]);",
            "s=rrdelta(101325,0.5,1);",
            "s=rrsigma(-1,0.5,1.4);",
            "s=angle2quat(0.1,0.2,0.3,'ZZZ');",
            "[a,b,c]=quat2angle([0 0 0 0]); s=a;",
            "s=quatdivide([1 0 0 0],[0 0 0 0]);",
            "s=quatmod([1 2 3]);",
            "s=quatlog([0 0 0 0]);",
            "s=quatinterp([1 0 0 0],[1 0 0 0],0.5,'cubic');",
            "s=angle2rod(0.1,0.2);",
            "[gx,gy,gz]=gravityzonal([0 0 0]); s=gx;",
            "[gx,gy,gz]=gravityzonal([6378137 0 0],'Earth',5);"
            " s=gx;",
            "s=geocradius(45,'Moon');",
            "[gd,h]=geoc2geod(45,-1); s=gd;",
            "s=lla2ned([46 8 0],[46 8 0],'spherical');",
            "s=lla2enu([100 8 0],[46 8 0],'flat');",
            "s=lla2flat([0 45 0],[0 45 0],0,0);",
            "s=mjuliandate(2024,13,1);",
            "s=mjuliandate(2024,2,30,25,0,0);",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src) as cm:
                env(src)
            self.assertNotIn("undefined", str(cm.exception),
                             src)

    def test_help_examples(self):
        for n in NAMES:
            example = mr.BUILTIN_HELP[n].split("مثال:")[-1] \
                .strip()
            e = env(example)
            self.assertIn("s", e, n)

    # ---------- deviation pins ----------
    def test_d1_correctairspeed_table_lookup(self):  # pin removed step 601
        # MATLAB TableLookup method returns a value.
        e = env("s=correctairspeed([25.7222;10.2889;3.0867],"
                "336.4,89874.6,'TAS','CAS','TableLookup');")
        self.assertTrue(np.all(np.isfinite(get(e))))

    def test_d2_gravity_planet_models(self):  # pin removed step 601
        # MATLAB gravityzonal supports Mars and other planets.
        e = env("[gx,gy,gz]=gravityzonal([3396200 0 0],"
                "'Mars',2,'Warning'); s=gx;")
        self.assertTrue(np.isfinite(float(get(e).ravel()[0])))

    def test_d3_quaternion_class_input(self):  # pin removed step 601
        # MATLAB quaternion math accepts quaternion objects.
        e = env("q=quaternion([1 0 1 0]); s=quatmod(q);")
        self.assertAlmostEqual(float(get(e).ravel()[0]),
                               math.sqrt(2), delta=1e-12)

    def test_d4_rod_180_degree_singularity(self):  # pin removed step 601
        # MATLAB quat2rod at 180 degrees returns Inf entries.
        e = env("s=quat2rod([0 1 0 0]);")
        self.assertTrue(np.any(np.isinf(get(e))))

    def test_d5_mjuliandate_string_input(self):  # pin removed step 601
        # MATLAB mjuliandate accepts date strings with format.
        e = env("s=mjuliandate('24-May-2005','dd-mmm-yyyy');")
        self.assertAlmostEqual(float(get(e).ravel()[0]),
                               53514.0, delta=1e-9)

    def test_d6_spherical_harmonic_gravity(self):  # pin removed step 601
        # MATLAB gravitysphericalharmonic (EGM2008) exists.
        self.assertIn("gravitysphericalharmonic", mr.BUILTINS)

    @unittest.expectedFailure
    def test_d7_magnetic_and_climate_models(self):
        # MATLAB igrfmagm / atmosnonstd data models exist.
        self.assertIn("igrfmagm", mr.BUILTINS)
        self.assertIn("atmosnonstd", mr.BUILTINS)


if __name__ == "__main__":
    unittest.main()
