#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 426 Lane 2: differential fuzz of Mapping Toolbox
geodesy (first pass).

All 27 names were absent before this step (exist == 0):
distance azimuth reckon antipode referenceEllipsoid
wgs84Ellipsoid referenceSphere geoidheight egm96geoid and the
18 spherical-distance conversions deg2km km2deg deg2nm nm2deg
deg2sm sm2deg rad2km km2rad rad2nm nm2rad rad2sm sm2rad
km2nm nm2km km2sm sm2km nm2sm sm2nm.  (rad2deg/deg2rad and
wrapTo* already existed and are not part of this pass.)

Reference: documented MathWorks contract (syntaxes and worked
examples read from the MathWorks help pages for distance,
azimuth, reckon, deg2km, egm96geoid in this step) plus
independent closed-form / numerical references coded here from
definitions, deliberately not the implementation's algorithms:
sphere great circles via 3-D unit vectors and local ENU bases
(implementation: spherical trigonometry), ellipsoid geodesics
via RK4 integration of the geodesic ODE in arc length and
shooting for the inverse problem (implementation: Vincenty
series), rhumb lines via RK4 integration at constant azimuth
(implementation: isometric-latitude / meridian-arc series),
exact unit definitions (nm = 1852 m, sm = 1609.344 m, default
sphere radius 6371 km per the deg2km page; nm2deg(600) =
9.9933 on the reckon page confirms conversions go through the
6371 km sphere, not 60 nm per degree), WGS84 a = 6378137 m,
1/f = 298.257223563, GRS80 a = 6378137 m,
1/f = 298.257222101, ellipsoid surface area / volume by
numerical quadrature (implementation: closed forms).

Counting: one element = one compared scalar (value or shape
entry); error instead of value mismatches every element;
invalid inputs must raise EvalError with a message other than
"undefined function" (so the before-run cannot pass
spuriously).  Tolerance 1e-9 relative unless a section states
otherwise (ellipsoid ODE reference 1e-7 relative / 1e-6 deg
absolute via the tol*(1+|exp|) form, documented rounded
examples 2e-5).
"""
import math

import numpy as np

import mr

SEEDS = [426426, 2718, 42]
STATS = {}
EXAMPLES = []
NEW_NAMES = ("distance azimuth reckon antipode "
             "referenceEllipsoid wgs84Ellipsoid "
             "referenceSphere geoidheight egm96geoid deg2km "
             "km2deg deg2nm nm2deg deg2sm sm2deg rad2km "
             "km2rad rad2nm nm2rad rad2sm sm2rad km2nm "
             "nm2km km2sm sm2km nm2sm sm2nm").split()
D2R = math.pi / 180.0


def record(section, oks, label):
    st = STATS.setdefault(section, [0, 0, 0])
    st[0] += 1
    st[1] += len(oks)
    bad = sum(1 for o in oks if not o)
    st[2] += bad
    if bad and sum(1 for e in EXAMPLES if e[0] == section) < 5:
        EXAMPLES.append((section, label, bad, len(oks)))


def run(src):
    return mr.run_source(src).env


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    rows = [" ".join(repr(float(v)) for v in row) for row in a]
    return "[" + ";".join(rows) + "]"


def cmp_arr(section, label, src, var, expected, tol=1e-9):
    exp = np.asarray(expected, dtype=float)
    if exp.ndim == 1:
        exp = exp.reshape(1, -1)
    try:
        got = np.asarray(run(src)[var], dtype=float)
    except Exception:
        record(section, [False] * (exp.size + 2), label)
        return
    oks = [got.shape == exp.shape, got.size == exp.size]
    if got.shape == exp.shape:
        oks += list(((got == exp)
                     | (np.abs(got - exp)
                        <= tol * (1 + np.abs(exp)))).ravel())
    else:
        oks += [False] * exp.size
    record(section, oks, label)


def cmp_multi(section, label, src, expected, tol=1e-9):
    total = sum(np.asarray(v).size + 2 for v in expected.values())
    try:
        env = run(src)
    except Exception:
        record(section, [False] * total, label)
        return
    oks = []
    for var, exp0 in expected.items():
        exp = np.asarray(exp0, dtype=float)
        if exp.ndim == 1:
            exp = exp.reshape(1, -1)
        try:
            got = np.asarray(env[var], dtype=float)
        except Exception:
            oks += [False] * (exp.size + 2)
            continue
        oks += [got.shape == exp.shape, got.size == exp.size]
        if got.shape == exp.shape:
            oks += list(((got == exp)
                         | (np.abs(got - exp)
                            <= tol * (1 + np.abs(exp)))).ravel())
        else:
            oks += [False] * exp.size
    record(section, oks, label)


def cmp_prop(section, label, src, fn, nelem=1):
    try:
        oks = fn(run(src))
        if isinstance(oks, bool):
            oks = [oks] * nelem
    except Exception:
        oks = [False] * nelem
    record(section, list(oks), label)


def cmp_invalid(section, label, src):
    try:
        run(src)
        ok = False
    except mr.EvalError as e:
        ok = "تعریف‌نشده" not in str(e)
    except Exception:
        ok = False
    record(section, [ok], label)


# ---------- independent references ----------
NM_KM, SM_KM, R_EARTH_KM = 1.852, 1.609344, 6371.0
WGS_A, WGS_INVF = 6378137.0, 298.257223563
GRS_INVF = 298.257222101


def wrap180(x):
    return (x + 180.0) % 360.0 - 180.0


def unit_vec(lat_d, lon_d):
    p, l = lat_d * D2R, lon_d * D2R
    return np.array([math.cos(p) * math.cos(l),
                     math.cos(p) * math.sin(l), math.sin(p)])


def sphere_gc(lat1, lon1, lat2, lon2):
    """(arclen deg, azimuth deg) via 3-D vectors / ENU basis."""
    u, v = unit_vec(lat1, lon1), unit_vec(lat2, lon2)
    ang = math.atan2(np.linalg.norm(np.cross(u, v)),
                     float(u @ v))
    p, l = lat1 * D2R, lon1 * D2R
    north = np.array([-math.sin(p) * math.cos(l),
                      -math.sin(p) * math.sin(l), math.cos(p)])
    east = np.array([-math.sin(l), math.cos(l), 0.0])
    az = math.degrees(math.atan2(float(v @ east),
                                 float(v @ north))) % 360.0
    return math.degrees(ang), az


def sphere_reckon(lat1, lon1, arclen_d, az_d):
    u = unit_vec(lat1, lon1)
    p, l = lat1 * D2R, lon1 * D2R
    north = np.array([-math.sin(p) * math.cos(l),
                      -math.sin(p) * math.sin(l), math.cos(p)])
    east = np.array([-math.sin(l), math.cos(l), 0.0])
    d = north * math.cos(az_d * D2R) + east * math.sin(az_d * D2R)
    q = u * math.cos(arclen_d * D2R) + d * math.sin(arclen_d * D2R)
    return (math.degrees(math.asin(max(-1.0, min(1.0, q[2])))),
            math.degrees(math.atan2(q[1], q[0])))


def _radii(phi, a, e2):
    s = math.sin(phi)
    w = math.sqrt(1 - e2 * s * s)
    return a * (1 - e2) / w ** 3, a / w      # M, N


def geodesic_direct_ode(lat1, lon1, s, az_d, a, invf,
                        steps=1600):
    """RK4 on dphi/ds=cos(az)/M, dlam/ds=sin(az)/(N cos phi),
    daz/ds=sin(az) tan(phi)/N.  Angles in degrees in/out,
    s and a in the same length unit."""
    f = 1.0 / invf if math.isfinite(invf) else 0.0
    e2 = 2 * f - f * f
    y = np.array([lat1 * D2R, lon1 * D2R, az_d * D2R])
    h = s / steps

    def deriv(y):
        phi, _, az = y
        m, n = _radii(phi, a, e2)
        return np.array([math.cos(az) / m,
                         math.sin(az) / (n * math.cos(phi)),
                         math.sin(az) * math.tan(phi) / n])

    for _ in range(steps):
        k1 = deriv(y)
        k2 = deriv(y + h / 2 * k1)
        k3 = deriv(y + h / 2 * k2)
        k4 = deriv(y + h * k3)
        y = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return (math.degrees(y[0]),
            wrap180(math.degrees(y[1])))


def geodesic_inverse_shoot(lat1, lon1, lat2, lon2, a, invf):
    """Newton shooting on (azimuth, arc length) with the ODE
    direct solver; returns (s, azimuth deg)."""
    arc_d, az = sphere_gc(lat1, lon1, lat2, lon2)
    s = arc_d * D2R * a
    for _ in range(30):
        la, lo = geodesic_direct_ode(lat1, lon1, s, az, a,
                                     invf, steps=700)
        r = np.array([(lat2 - la) * D2R,
                      wrap180(lon2 - lo) * D2R
                      * math.cos(lat2 * D2R)])
        if np.max(np.abs(r)) < 1e-13:
            break
        jac = np.empty((2, 2))
        for j, (ds, daz) in enumerate([(s * 1e-6 + 1e-3, 0.0),
                                       (0.0, 1e-6)]):
            la2, lo2 = geodesic_direct_ode(
                lat1, lon1, s + ds, az + daz, a, invf, steps=700)
            jac[:, j] = [(la2 - la) * D2R / (ds if ds else daz),
                         wrap180(lo2 - lo) * D2R
                         * math.cos(lat2 * D2R)
                         / (ds if ds else daz)]
        step = np.linalg.solve(jac, r)
        s += step[0]
        az = (az + step[1]) % 360.0
    return s, az


def isometric(phi, e):
    return math.log(math.tan(math.pi / 4 + phi / 2)
                    * ((1 - e * math.sin(phi))
                       / (1 + e * math.sin(phi))) ** (e / 2))


def rhumb_az(lat1, lon1, lat2, lon2, invf):
    f = 1.0 / invf if math.isfinite(invf) else 0.0
    e = math.sqrt(2 * f - f * f)
    dpsi = (isometric(lat2 * D2R, e)
            - isometric(lat1 * D2R, e))
    dlam = wrap180(lon2 - lon1) * D2R
    return math.degrees(math.atan2(dlam, dpsi)) % 360.0


def rhumb_arc_ode(lat1, lon1, lat2, lon2, a, invf, steps=4000):
    """Integrate the constant-azimuth rhumb ODE until the
    target latitude (or longitude, near east/west) is hit;
    returns arc length in units of a."""
    f = 1.0 / invf if math.isfinite(invf) else 0.0
    e2 = 2 * f - f * f
    az = rhumb_az(lat1, lon1, lat2, lon2, invf) * D2R
    phi, lam = lat1 * D2R, lon1 * D2R
    dphi_t = (lat2 - lat1) * D2R
    dlam_t = wrap180(lon2 - lon1) * D2R
    # total parameter guess from the dominant coordinate
    if abs(math.cos(az)) > 0.2:
        total = abs(dphi_t) * a / abs(math.cos(az))
        target, get = lat2 * D2R, lambda y: y[0]
        sign = 1.0 if dphi_t >= 0 else -1.0
    else:
        total = abs(dlam_t) * a * math.cos(phi) \
            / max(abs(math.sin(az)), 1e-12)
        target = lam + dlam_t
        get = lambda y: y[1]
        sign = 1.0 if dlam_t >= 0 else -1.0
    if total == 0:
        return 0.0
    y = np.array([phi, lam])
    s_done = 0.0
    h = total / steps

    def deriv(y):
        m, n = _radii(y[0], a, e2)
        return np.array([math.cos(az) / m,
                         math.sin(az) / (n * math.cos(y[0]))])

    for _ in range(steps * 2):
        k1 = deriv(y)
        k2 = deriv(y + h / 2 * k1)
        k3 = deriv(y + h / 2 * k2)
        k4 = deriv(y + h * k3)
        y_new = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        if sign * (get(y_new) - target) >= 0:
            frac = ((target - get(y))
                    / (get(y_new) - get(y)))
            return s_done + frac * h
        y = y_new
        s_done += h
    return s_done


def rhumb_reckon_ode(lat1, lon1, s, az_d, a, invf, steps=3000):
    f = 1.0 / invf if math.isfinite(invf) else 0.0
    e2 = 2 * f - f * f
    az = az_d * D2R
    y = np.array([lat1 * D2R, lon1 * D2R])
    h = s / steps

    def deriv(y):
        m, n = _radii(y[0], a, e2)
        return np.array([math.cos(az) / m,
                         math.sin(az) / (n * math.cos(y[0]))])

    for _ in range(steps):
        k1 = deriv(y)
        k2 = deriv(y + h / 2 * k1)
        k3 = deriv(y + h / 2 * k2)
        k4 = deriv(y + h * k3)
        y = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return math.degrees(y[0]), wrap180(math.degrees(y[1]))


def ellipsoid_props(a, invf):
    """[a b invf e f n meanR area volume] by quadrature."""
    f = 1.0 / invf if math.isfinite(invf) else 0.0
    b = a * (1 - f)
    e = math.sqrt(max(0.0, 1 - (b / a) ** 2))
    # surface area: 2*pi * int_0^pi rho(phi)*sqrt(...) dphi with
    # parametric latitude; Simpson on 4001 points
    t = np.linspace(0, math.pi, 20001)
    rho = a * np.sin(t)
    dz = -b * np.sin(t)
    drho = a * np.cos(t)
    integrand = rho * np.sqrt(drho ** 2 + dz ** 2)
    h_t = t[1] - t[0]
    area = 2 * math.pi * h_t / 3 * (
        integrand[0] + integrand[-1]
        + 4 * integrand[1:-1:2].sum()
        + 2 * integrand[2:-1:2].sum())
    # volume: pi * int rho(z)^2 dz, Simpson via trapezoid
    z = np.linspace(-b, b, 20001)
    vz = a * a * (1 - (z / b) ** 2)
    h_z = z[1] - z[0]
    vol = math.pi * h_z / 3 * (
        vz[0] + vz[-1] + 4 * vz[1:-1:2].sum()
        + 2 * vz[2:-1:2].sum())
    return [a, b, invf, e, f, f / (2 - f) if f else 0.0,
            (2 * a + b) / 3, area, vol]


CONV = {  # name -> (factor to km or rad handled below)
    "km2nm": 1 / NM_KM, "nm2km": NM_KM,
    "km2sm": 1 / SM_KM, "sm2km": SM_KM,
    "nm2sm": NM_KM / SM_KM, "sm2nm": SM_KM / NM_KM,
}
ANG_LEN = {  # name -> multiplier, default 6371 km sphere
    "deg2km": D2R * R_EARTH_KM, "km2deg": 1 / (D2R * R_EARTH_KM),
    "deg2nm": D2R * R_EARTH_KM / NM_KM,
    "nm2deg": NM_KM / (D2R * R_EARTH_KM),
    "deg2sm": D2R * R_EARTH_KM / SM_KM,
    "sm2deg": SM_KM / (D2R * R_EARTH_KM),
    "rad2km": R_EARTH_KM, "km2rad": 1 / R_EARTH_KM,
    "rad2nm": R_EARTH_KM / NM_KM, "nm2rad": NM_KM / R_EARTH_KM,
    "rad2sm": R_EARTH_KM / SM_KM, "sm2rad": SM_KM / R_EARTH_KM,
}


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)

        # ---- spherical-distance conversions ----
        vals = rng.uniform(-500, 500, size=(3, 10))
        for name, factor in {**CONV, **ANG_LEN}.items():
            cmp_arr("conv", name, f"x={name}({lit(vals)});",
                    "x", vals * factor)
        # explicit radius (in the length unit of the function)
        r_km = rng.uniform(1000, 9000)
        cmp_arr("conv_radius", "deg2km-r",
                f"x=deg2km({lit(vals)},{r_km!r});", "x",
                vals * D2R * r_km)
        cmp_arr("conv_radius", "km2deg-r",
                f"x=km2deg({lit(vals)},{r_km!r});", "x",
                vals / (D2R * r_km))
        cmp_arr("conv_radius", "nm2deg-r",
                f"x=nm2deg({lit(vals)},{r_km / NM_KM!r});", "x",
                vals * NM_KM / (D2R * r_km))
        cmp_arr("conv_radius", "rad2sm-r",
                f"x=rad2sm({lit(vals / 100)},{r_km / SM_KM!r});",
                "x", vals / 100 * r_km / SM_KM)
        cmp_arr("conv_radius", "deg2km-earth",
                "x=deg2km(360,'earth');", "x",
                [[360 * D2R * R_EARTH_KM]])
        cmp_arr("conv_radius", "deg2km-mars-doc",
                "x=deg2km(360,'mars');", "x", [[2.1300e4]],
                tol=2e-5)

        # ---- sphere great circle ----
        n = 48
        lat1 = rng.uniform(-80, 80, n)
        lon1 = rng.uniform(-180, 180, n)
        lat2 = np.clip(lat1 + rng.uniform(-60, 60, n), -85, 85)
        lon2 = wrap180(lon1 + rng.uniform(-120, 120, n))
        exp = [sphere_gc(*p) for p in zip(lat1, lon1, lat2, lon2)]
        arc = np.array([e[0] for e in exp]).reshape(1, -1)
        az = np.array([e[1] for e in exp]).reshape(1, -1)
        cmp_multi("sphere_gc", "distance",
                  f"[d,a]=distance({lit(lat1)},{lit(lon1)},"
                  f"{lit(lat2)},{lit(lon2)});",
                  {"d": arc, "a": az})
        cmp_arr("sphere_gc", "azimuth",
                f"x=azimuth({lit(lat1)},{lit(lon1)},"
                f"{lit(lat2)},{lit(lon2)});", "x", az)
        cmp_multi("sphere_gc", "radians",
                  f"[d,a]=distance({lit(lat1 * D2R)},"
                  f"{lit(lon1 * D2R)},{lit(lat2 * D2R)},"
                  f"{lit(lon2 * D2R)},'radians');",
                  {"d": arc * D2R, "a": az * D2R})
        pt1 = np.column_stack([lat1[:12], lon1[:12]])
        pt2 = np.column_stack([lat2[:12], lon2[:12]])
        cmp_multi("sphere_gc", "pt-form",
                  f"[d,a]=distance({lit(pt1)},{lit(pt2)});",
                  {"d": arc[0, :12].reshape(-1, 1),
                   "a": az[0, :12].reshape(-1, 1)})
        # scalar expansion: one start, many ends (column shape)
        exp_s = [sphere_gc(lat1[0], lon1[0], la, lo)
                 for la, lo in zip(lat2[:9], lon2[:9])]
        cmp_multi("sphere_gc", "scalar-expand",
                  f"[d,a]=distance({lat1[0]!r},{lon1[0]!r},"
                  f"{lit(lat2[:9].reshape(-1, 1))},"
                  f"{lit(lon2[:9].reshape(-1, 1))});",
                  {"d": np.array([e[0] for e in exp_s])
                   .reshape(-1, 1),
                   "a": np.array([e[1] for e in exp_s])
                   .reshape(-1, 1)})

        # ---- sphere rhumb ----
        lat2r = np.clip(lat1 + rng.uniform(-40, 40, n), -80, 80)
        lon2r = wrap180(lon1 + rng.uniform(-70, 70, n))
        az_r = np.array([rhumb_az(*p, math.inf) for p in
                         zip(lat1, lon1, lat2r, lon2r)])
        arc_r = np.array([rhumb_arc_ode(*p, 1.0, math.inf)
                          for p in zip(lat1, lon1, lat2r, lon2r)])
        cmp_multi("sphere_rh", "distance-rh",
                  f"[d,a]=distance('rh',{lit(lat1)},{lit(lon1)},"
                  f"{lit(lat2r)},{lit(lon2r)});",
                  {"d": np.degrees(arc_r).reshape(1, -1),
                   "a": az_r.reshape(1, -1)}, tol=1e-7)
        cmp_arr("sphere_rh", "azimuth-rh",
                f"x=azimuth('rh',{lit(lat1)},{lit(lon1)},"
                f"{lit(lat2r)},{lit(lon2r)});", "x",
                az_r.reshape(1, -1))

        # ---- reckon sphere (gc and rh) ----
        arc_in = rng.uniform(0.1, 120, n)
        az_in = rng.uniform(0, 360, n)
        exp_rec = [sphere_reckon(*p) for p in
                   zip(lat1, lon1, arc_in, az_in)]
        cmp_multi("reckon_gc", "reckon",
                  f"[la,lo]=reckon({lit(lat1)},{lit(lon1)},"
                  f"{lit(arc_in)},{lit(az_in)});",
                  {"la": np.array([e[0] for e in exp_rec])
                   .reshape(1, -1),
                   "lo": np.array([e[1] for e in exp_rec])
                   .reshape(1, -1)})
        cmp_multi("reckon_gc", "reckon-radians",
                  f"[la,lo]=reckon({lit(lat1 * D2R)},"
                  f"{lit(lon1 * D2R)},{lit(arc_in * D2R)},"
                  f"{lit(az_in * D2R)},'radians');",
                  {"la": np.array([e[0] for e in exp_rec])
                   .reshape(1, -1) * D2R,
                   "lo": np.array([e[1] for e in exp_rec])
                   .reshape(1, -1) * D2R})
        # ellipsoid vector that is a sphere: linear arclen
        cmp_multi("reckon_gc", "reckon-sphere-vec",
                  f"[la,lo]=reckon({lit(lat1[:16])},"
                  f"{lit(lon1[:16])},"
                  f"{lit(arc_in[:16] * D2R * 6371.0)},"
                  f"{lit(az_in[:16])},[6371 0]);",
                  {"la": np.array([e[0] for e in exp_rec[:16]])
                   .reshape(1, -1),
                   "lo": np.array([e[1] for e in exp_rec[:16]])
                   .reshape(1, -1)})
        # bounded so the rhumb line cannot reach a pole
        # (a rhumb line spirals into the pole; crossing it is
        # undefined and not fuzzed)
        arc_rh = rng.uniform(0.1, 25, n)
        lat_rh = rng.uniform(-60, 60, n)
        exp_rh = [rhumb_reckon_ode(la, lo, s * D2R, a, 1.0,
                                   math.inf)
                  for la, lo, s, a in zip(lat_rh, lon1, arc_rh,
                                          az_in)]
        cmp_multi("reckon_rh", "reckon-rh",
                  f"[la,lo]=reckon('rh',{lit(lat_rh)},{lit(lon1)},"
                  f"{lit(arc_rh)},{lit(az_in)});",
                  {"la": np.array([e[0] for e in exp_rh])
                   .reshape(1, -1),
                   "lo": np.array([e[1] for e in exp_rh])
                   .reshape(1, -1)}, tol=1e-7)

        # ---- ellipsoid inverse (WGS84 vector, km) ----
        m = 20
        elat1 = rng.uniform(-70, 70, m)
        elon1 = rng.uniform(-180, 180, m)
        elat2 = np.clip(elat1 + rng.uniform(-45, 45, m), -80, 80)
        elon2 = wrap180(elon1 + rng.uniform(-70, 70, m))
        e_wgs = math.sqrt(2 / WGS_INVF - 1 / WGS_INVF ** 2)
        inv = [geodesic_inverse_shoot(*p, 6378.137, WGS_INVF)
               for p in zip(elat1, elon1, elat2, elon2)]
        cmp_multi("ellipsoid_inv", "distance-wgs84-vec",
                  f"[d,a]=distance({lit(elat1)},{lit(elon1)},"
                  f"{lit(elat2)},{lit(elon2)},"
                  f"[6378.137 {e_wgs!r}]);",
                  {"d": np.array([v[0] for v in inv])
                   .reshape(1, -1),
                   "a": np.array([v[1] for v in inv])
                   .reshape(1, -1)}, tol=1e-7)
        cmp_arr("ellipsoid_inv", "azimuth-wgs84-struct",
                f"w=wgs84Ellipsoid('km');"
                f"x=azimuth({lit(elat1)},{lit(elon1)},"
                f"{lit(elat2)},{lit(elon2)},w);", "x",
                np.array([v[1] for v in inv]).reshape(1, -1),
                tol=1e-7)
        # rhumb on ellipsoid
        az_er = np.array([rhumb_az(*p, WGS_INVF) for p in
                          zip(elat1, elon1, elat2, elon2)])
        arc_er = np.array([rhumb_arc_ode(*p, 6378.137, WGS_INVF)
                           for p in zip(elat1, elon1, elat2,
                                        elon2)])
        cmp_multi("ellipsoid_rh", "distance-rh-wgs84",
                  f"w=wgs84Ellipsoid('km');"
                  f"[d,a]=distance('rh',{lit(elat1)},"
                  f"{lit(elon1)},{lit(elat2)},{lit(elon2)},w);",
                  {"d": arc_er.reshape(1, -1),
                   "a": az_er.reshape(1, -1)}, tol=1e-7)

        # ---- ellipsoid direct (reckon) ----
        s_in = rng.uniform(10, 6000, m)
        az_d = rng.uniform(0, 360, m)
        exp_dir = [geodesic_direct_ode(la, lo, s, a, 6378.137,
                                       WGS_INVF)
                   for la, lo, s, a in zip(elat1, elon1, s_in,
                                           az_d)]
        cmp_multi("ellipsoid_dir", "reckon-wgs84",
                  f"w=wgs84Ellipsoid('km');"
                  f"[la,lo]=reckon({lit(elat1)},{lit(elon1)},"
                  f"{lit(s_in)},{lit(az_d)},w);",
                  {"la": np.array([e[0] for e in exp_dir])
                   .reshape(1, -1),
                   "lo": np.array([e[1] for e in exp_dir])
                   .reshape(1, -1)}, tol=1e-7)
        exp_rhd = [rhumb_reckon_ode(la, lo, s, a, 6378.137,
                                    WGS_INVF)
                   for la, lo, s, a in zip(elat1, elon1,
                                           s_in / 3, az_d)]
        cmp_multi("ellipsoid_rh", "reckon-rh-wgs84",
                  f"w=wgs84Ellipsoid('km');"
                  f"[la,lo]=reckon('rh',{lit(elat1)},"
                  f"{lit(elon1)},{lit(s_in / 3)},{lit(az_d)},w);",
                  {"la": np.array([e[0] for e in exp_rhd])
                   .reshape(1, -1),
                   "lo": np.array([e[1] for e in exp_rhd])
                   .reshape(1, -1)}, tol=1e-7)

        # ---- antipode ----
        cmp_multi("antipode", "antipode",
                  f"[la,lo]=antipode({lit(lat1)},{lit(lon1)});",
                  {"la": (-lat1).reshape(1, -1),
                   "lo": wrap180(lon1 + 180).reshape(1, -1)})

        # ---- ellipsoid / sphere objects ----
        fields = ("[e.SemimajorAxis e.SemiminorAxis "
                  "e.InverseFlattening e.Eccentricity "
                  "e.Flattening e.ThirdFlattening e.MeanRadius "
                  "e.SurfaceArea e.Volume]")
        cmp_arr("ellipsoid_obj", "wgs84-m",
                f"e=wgs84Ellipsoid();x={fields};", "x",
                [ellipsoid_props(WGS_A, WGS_INVF)], tol=1e-9)
        cmp_arr("ellipsoid_obj", "wgs84-km",
                f"e=wgs84Ellipsoid('km');x={fields};", "x",
                [ellipsoid_props(6378.137, WGS_INVF)], tol=1e-9)
        cmp_arr("ellipsoid_obj", "referenceEllipsoid-wgs84-nm",
                f"e=referenceEllipsoid('wgs84','nm');"
                f"x={fields};", "x",
                [ellipsoid_props(WGS_A / 1852.0, WGS_INVF)],
                tol=1e-9)
        cmp_arr("ellipsoid_obj", "referenceEllipsoid-grs80",
                f"e=referenceEllipsoid('grs80');x={fields};",
                "x", [ellipsoid_props(WGS_A, GRS_INVF)],
                tol=1e-9)
        cmp_arr("ellipsoid_obj", "referenceEllipsoid-code7030",
                f"e=referenceEllipsoid(7030,'km');x={fields};",
                "x", [ellipsoid_props(6378.137, WGS_INVF)],
                tol=1e-9)
        cmp_arr("ellipsoid_obj", "referenceEllipsoid-unit",
                f"e=referenceEllipsoid();x={fields};", "x",
                [ellipsoid_props(1.0, math.inf)], tol=1e-9)
        cmp_arr("ellipsoid_obj", "referenceSphere-earth-km",
                f"e=referenceSphere('earth','km');"
                f"x=[e.Radius {fields[1:]};", "x",
                [[6371.0] + ellipsoid_props(6371.0, math.inf)],
                tol=1e-9)
        cmp_arr("ellipsoid_obj", "referenceSphere-unit",
                f"e=referenceSphere();x=[e.Radius e.Eccentricity "
                f"e.Flattening];", "x", [[1.0, 0.0, 0.0]])

        # ---- documented examples (rounded) ----
        cmp_arr("doc", "distance-ny-paris",
                "x=distance(40.71,-74.01,48.86,2.35);", "x",
                [[52.4971]], tol=2e-5)
        cmp_arr("doc", "distance-rh-ny-paris",
                "x=distance('rh',40.71,-74.01,48.86,2.35);",
                "x", [[54.6718]], tol=2e-5)
        cmp_arr("doc", "distance-wgs84-ny-paris",
                "w=wgs84Ellipsoid('m');"
                "x=distance(40.71,-74.01,48.86,2.35,w);", "x",
                [[5.8531e6]], tol=2e-5)
        cmp_arr("doc", "azimuth-parallel",
                "x=azimuth(10,10,10,40);", "x", [[87.3360]],
                tol=2e-5)
        cmp_arr("doc", "azimuth-rh-parallel",
                "x=azimuth('rh',10,10,10,40);", "x", [[90.0]])
        cmp_arr("doc", "azimuth-munich-madrid",
                "w=wgs84Ellipsoid('km');"
                "x=azimuth(48.155,11.4716,41.6427,-5.1327,w);",
                "x", [[247.1825]], tol=2e-5)
        cmp_multi("doc", "reckon-london",
                  "[la,lo]=reckon(51.5,0,nm2deg(600),315);",
                  {"la": [[57.8999]], "lo": [[-13.3507]]},
                  tol=2e-5)
        cmp_multi("doc", "reckon-london-wgs84",
                  "w=wgs84Ellipsoid('nm');"
                  "[la,lo]=reckon(51.5,0,600,315,w);",
                  {"la": [[57.8953]], "lo": [[-13.3015]]},
                  tol=2e-5)
        cmp_arr("doc", "nm2deg-600", "x=nm2deg(600);", "x",
                [[9.9933]], tol=2e-5)
        cmp_arr("doc", "deg2km-360", "x=deg2km(360);", "x",
                [[4.0030e4]], tol=2e-5)

        # ---- catalogue: data tables not present ----
        # D1 EGM96 geoid grid (documented examples)
        cmp_arr("catalogue_d1", "egm96geoid-everest",
                "x=egm96geoid(27.988056,86.925278);", "x",
                [[-28.7444]], tol=2e-5)
        cmp_arr("catalogue_d1", "egm96geoid-florida",
                "x=egm96geoid(26,-81);", "x", [[-26.254]],
                tol=2e-5)
        cmp_arr("catalogue_d1", "geoidheight-florida",
                "x=geoidheight(26,-81);", "x", [[-26.25]],
                tol=2e-5)
        # D2 solar-system sphere radii beyond earth/mars
        for body in ("moon", "mercury", "venus", "jupiter"):
            cmp_prop("catalogue_d2", f"deg2km-{body}",
                     f"x=deg2km(360,'{body}');",
                     lambda e: bool(np.all(np.isfinite(e["x"]))
                                    and np.all(e["x"] > 0)),
                     nelem=3)
        # D3 EPSG ellipsoid table beyond wgs84/grs80
        cmp_arr("catalogue_d3", "referenceEllipsoid-clarke66",
                "e=referenceEllipsoid('clarke66');"
                "x=e.SemimajorAxis;", "x", [[6378206.4]])
        cmp_arr("catalogue_d3", "referenceEllipsoid-bessel",
                "e=referenceEllipsoid('bessel');"
                "x=e.SemimajorAxis;", "x", [[6377397.155]])

        # ---- invalid inputs must raise EvalError ----
        invalids = [
            "x=distance(91,0,0,0);",
            "x=distance(0,0,-91,0);",
            "x=distance('xx',0,0,0,0);",
            "x=distance(0,0,1,1,'grads');",
            "x=distance(0,0,1,1,[-6371 0]);",
            "x=distance(0,0,1,1,[6371 1.5]);",
            "x=distance(0,0,1,1,[6371 0 0]);",
            "x=distance([0 1],[0 1 2],[0 1],[0 1]);",
            "x=distance('a',0,0,0);",
            "x=distance([0 0 0],[1 1 1]);",
            "x=azimuth(0,0,95,0);",
            "x=azimuth('gc',0,0,1);",
            "[la,lo]=reckon(95,0,10,45);",
            "[la,lo]=reckon(0,0,10,45,'bogus');",
            "[la,lo]=reckon(0,0,[10 20],[45 46 47]);",
            "[la,lo]=antipode(100,0);",
            "x=deg2km('a');",
            "x=deg2km(1,-6371);",
            "x=deg2km(1,'pluto2');",
            "x=km2deg(1,0);",
            "x=nm2km(1,2);",
            "x=km2nm([1 2],'km');",
            "e=referenceEllipsoid('bogus');",
            "e=referenceEllipsoid('wgs84','furlong');",
            "e=wgs84Ellipsoid('furlong');",
            "e=referenceSphere('bogus');",
            "x=egm96geoid('a',0);",
            "x=egm96geoid([0 1],[0 1 2]);",
            "x=geoidheight(0,'a');",
            "x=geoidheight(0,0,'bogus');",
        ]
        for src in invalids:
            cmp_invalid("invalid", src, src)

    total_cases = sum(s[0] for s in STATS.values())
    total_elem = sum(s[1] for s in STATS.values())
    total_bad = sum(s[2] for s in STATS.values())
    print(f"builtins={len(mr.BUILTINS)}")
    for name in sorted(STATS):
        c, e, b = STATS[name]
        print(f"{name:32s} cases={c:5d} elements={e:7d} "
              f"mismatch={b:7d}")
    print(f"TOTAL cases={total_cases} elements={total_elem} "
          f"mismatch={total_bad}")
    for ex in EXAMPLES:
        print("EX", ex)


if __name__ == "__main__":
    main()
