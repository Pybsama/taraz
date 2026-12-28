#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 422 Lane 2: differential fuzz of Aerospace Toolbox
(first pass).

All 26 names were absent before this step (exist == 0):
convang convvel convacc convlength convmass convforce convtemp
convpres convdensity convangvel convangacc atmosisa atmoscira
gravitywgs84 machnumber airspeed dcm2angle angle2dcm
quatmultiply quatinv quatconj quatnorm quatnormalize quatrotate
quat2dcm dcm2quat.

Reference: documented MathWorks contract (unit lists and worked
examples read from the MathWorks help pages for each conv*
function, atmosisa, atmoscira, machnumber, airspeed, angle2dcm,
quatmultiply, quatnorm, quatrotate) plus independent closed-form
references coded here from definitions: exact unit definitions
(ft = 0.3048 m, in = 0.0254 m, mi = 1609.344 m, naut mi = 1852 m,
lbm = 0.45359237 kg, lbf = 4.4482216152605 N, atm = 101325 Pa,
G's = 9.80665 m/s^2), ISA/US76 layered atmosphere integrated
hydrostatically layer by layer, WGS84 Somigliana normal gravity
with the Moritz height series (gamma_e = 9.7803253359,
gamma_p = 9.8321849378), passive (inertial-to-body) DCMs as
products of passive principal rotations, Hamilton quaternion
algebra scalar-first (quatnorm = sum of squares, per the
documented example quatnorm([.5 -.5 .5 0]) = 0.75; quatrotate is
the passive rotation q* (x) r (x) q, per the documented example
quatrotate([1 0 1 0],[1 1 1]) = [-1 1 1]).

Counting: one element = one compared scalar (value or shape
entry); error instead of value mismatches every element; invalid
inputs must raise EvalError with a message other than
"undefined function" (so the before-run cannot pass spuriously).
Tolerance 1e-9 relative unless a section states otherwise
(gravity CloseApprox/Exact 1e-6, documented rounded examples
5e-4, tangential gravity property/approximation band).
"""
import math

import numpy as np

import mr

SEEDS = [422422, 2718, 42]
STATS = {}
EXAMPLES = []
NEW_NAMES = ("convang convvel convacc convlength convmass "
             "convforce convtemp convpres convdensity convangvel "
             "convangacc atmosisa atmoscira gravitywgs84 "
             "machnumber airspeed dcm2angle angle2dcm "
             "quatmultiply quatinv quatconj quatnorm "
             "quatnormalize quatrotate quat2dcm dcm2quat").split()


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
        oks += list(np.abs(got - exp).ravel()
                    <= tol * (1 + np.abs(exp).ravel()))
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
            oks += list(np.abs(got - exp).ravel()
                        <= tol * (1 + np.abs(exp).ravel()))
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
FT, IN, MI, NMI = 0.3048, 0.0254, 1609.344, 1852.0
LBM, LBF, ATM, G0 = 0.45359237, 4.4482216152605, 101325.0, 9.80665
SLUG = LBF / FT            # kg: lbf*s^2/ft
CONV = {
    "convang": {"deg": math.pi / 180, "rad": 1.0,
                "rev": 2 * math.pi},
    "convangvel": {"deg/s": math.pi / 180, "rad/s": 1.0,
                   "rpm": 2 * math.pi / 60},
    "convangacc": {"deg/s^2": math.pi / 180, "rad/s^2": 1.0,
                   "rpm/s": 2 * math.pi / 60},
    "convlength": {"ft": FT, "m": 1.0, "km": 1000.0, "in": IN,
                   "mi": MI, "naut mi": NMI},
    "convvel": {"ft/s": FT, "m/s": 1.0, "km/s": 1000.0,
                "in/s": IN, "km/h": 1000 / 3600,
                "mph": MI / 3600, "kts": NMI / 3600,
                "ft/min": FT / 60},
    "convacc": {"ft/s^2": FT, "m/s^2": 1.0, "km/s^2": 1000.0,
                "in/s^2": IN, "km/h-s": 1000 / 3600,
                "mph/s": MI / 3600, "G's": G0},
    "convmass": {"lbm": LBM, "kg": 1.0, "slug": SLUG},
    "convforce": {"lbf": LBF, "N": 1.0},
    "convpres": {"psi": LBF / IN ** 2, "Pa": 1.0,
                 "psf": LBF / FT ** 2, "atm": ATM},
    "convdensity": {"lbm/ft^3": LBM / FT ** 3, "kg/m^3": 1.0,
                    "slug/ft^3": SLUG / FT ** 3,
                    "lbm/in^3": LBM / IN ** 3},
}


def convtemp_ref(v, a, b):
    k = {"K": v, "C": v + 273.15,
         "F": (v - 32) * 5 / 9 + 273.15, "R": v * 5 / 9}[a]
    return {"K": k, "C": k - 273.15,
            "F": (k - 273.15) * 9 / 5 + 32, "R": k * 9 / 5}[b]


# ISA / US76 layers: (base geopotential height, base T, lapse K/m)
ISA_LAYERS = [(-5000.0, 320.65, -0.0065), (0.0, 288.15, -0.0065),
              (11000.0, 216.65, 0.0), (20000.0, 216.65, 0.001),
              (32000.0, 228.65, 0.0028), (47000.0, 270.65, 0.0),
              (51000.0, 270.65, -0.0028),
              (71000.0, 214.65, -0.002)]
R_AIR = 287.05287


def isa_ref(h):
    """T, a, P, rho, nu at geopotential height h (one scalar)."""
    # integrate pressure from sea level layer by layer
    def layer_p(hb, tb, lapse, pb, h):
        t = tb + lapse * (h - hb)
        if lapse == 0:
            return t, pb * math.exp(-G0 * (h - hb) / (R_AIR * tb))
        return t, pb * (t / tb) ** (-G0 / (R_AIR * lapse))

    if h < 0:
        t, p = layer_p(0.0, 288.15, -0.0065, ATM, h)
    else:
        hb, tb, lapse, pb = 0.0, 288.15, -0.0065, ATM
        t = p = None
        for i in range(1, len(ISA_LAYERS)):
            top = (ISA_LAYERS[i + 1][0]
                   if i + 1 < len(ISA_LAYERS) else 84852.0)
            hb, tb, lapse = ISA_LAYERS[i]
            if h <= top or i == len(ISA_LAYERS) - 1:
                t, p = layer_p(hb, tb, lapse, pb, h)
                break
            _, pb = layer_p(hb, tb, lapse, pb, top)
    rho = p / (R_AIR * t)
    a = math.sqrt(1.4 * R_AIR * t)
    mu = 1.458e-6 * t ** 1.5 / (t + 110.4)   # Sutherland, US76
    return t, a, p, rho, mu / rho


# WGS84 normal gravity: Somigliana + Moritz height series
WGS_A, WGS_F = 6378137.0, 1 / 298.257223563
GAMMA_E, GAMMA_P = 9.7803253359, 9.8321849378
OMEGA = 7.292115e-5
WGS_B = WGS_A * (1 - WGS_F)
WGS_M = OMEGA ** 2 * WGS_A ** 2 * WGS_B / 3.986004418e14


def gravity_ref(h, lat_deg):
    phi = math.radians(lat_deg)
    c, s = math.cos(phi), math.sin(phi)
    g0 = (WGS_A * GAMMA_E * c * c + WGS_B * GAMMA_P * s * s) \
        / math.sqrt(WGS_A ** 2 * c * c + WGS_B ** 2 * s * s)
    return g0 * (1 - (2 * h / WGS_A)
                 * (1 + WGS_F + WGS_M - 2 * WGS_F * s * s)
                 + 3 * (h / WGS_A) ** 2)


def passive(axis, ang):
    c, s = math.cos(ang), math.sin(ang)
    if axis == "X":
        return np.array([[1, 0, 0], [0, c, s], [0, -s, c]],
                        dtype=float)
    if axis == "Y":
        return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]],
                        dtype=float)
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]],
                    dtype=float)


def dcm_ref(angles, seq):
    d = np.eye(3)
    for axis, ang in zip(seq, angles):
        d = passive(axis, ang) @ d
    return d


def qmul(q, r):
    q, r = np.asarray(q, float), np.asarray(r, float)
    return np.concatenate(
        [[q[0] * r[0] - q[1:] @ r[1:]],
         q[0] * r[1:] + r[0] * q[1:] + np.cross(q[1:], r[1:])])


def quat2dcm_ref(q):
    q = np.asarray(q, float)
    q = q / np.linalg.norm(q)
    w, x, y, z = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y + w * z),
         2 * (x * z - w * y)],
        [2 * (x * y - w * z), 1 - 2 * (x * x + z * z),
         2 * (y * z + w * x)],
        [2 * (x * z + w * y), 2 * (y * z - w * x),
         1 - 2 * (x * x + y * y)]])


SEQS = ["ZYX", "ZYZ", "ZXY", "ZXZ", "YXZ", "YXY", "YZX", "YZY",
        "XYZ", "XYX", "XZY", "XZX"]


def anchors():
    # documented MathWorks worked examples (rounded in the docs)
    cmp_arr("doc-examples", "convmass",
            "x=convmass([3 1 5],'lbm','kg');", "x",
            [[1.3608, 0.4536, 2.2680]], tol=5e-4)
    cmp_arr("doc-examples", "convforce",
            "x=convforce([120 1 5],'lbf','N');", "x",
            [[533.7866, 4.4482, 22.2411]], tol=5e-4)
    cmp_arr("doc-examples", "convtemp",
            "x=convtemp([0 100 15],'C','F');", "x",
            [[32.0, 212.0, 59.0]], tol=5e-4)
    cmp_arr("doc-examples", "convpres",
            "x=convpres([14.696 35],'psi','atm');", "x",
            [[1.0, 2.3816]], tol=5e-4)
    cmp_arr("doc-examples", "convdensity",
            "x=convdensity([0.3 0.1 0.5],'lbm/ft^3','kg/m^3');",
            "x", [[4.8055, 1.6018, 8.0092]], tol=5e-4)
    cmp_arr("doc-examples", "convacc",
            "x=convacc([3 10 20],'ft/s^2','m/s^2');", "x",
            [[0.9144, 3.0480, 6.0960]], tol=5e-4)
    cmp_arr("doc-examples", "convlength",
            "x=convlength([3 10 20],'ft','m');", "x",
            [[0.9144, 3.0480, 6.0960]], tol=5e-4)
    cmp_arr("doc-examples", "convvel",
            "x=convvel([30 100 250],'ft/min','m/s');", "x",
            [[0.1524, 0.5080, 1.2700]], tol=5e-4)
    cmp_multi("doc-examples", "atmosisa1000",
              "[t,a,p,r]=atmosisa(1000);",
              {"t": [[281.65]], "a": [[336.4341]],
               "p": [[8.9875e4]], "r": [[1.1116]]}, tol=5e-4)
    cmp_multi("doc-examples", "atmosisa-extended",
              "[t,a,p,r]=atmosisa([1000 11000 20000],"
              "'extended',true);",
              {"t": [[281.65, 216.65, 216.65]],
               "a": [[336.4340, 295.0695, 295.0695]],
               "p": [[8.9875e4, 2.2632e4, 0.5475e4]],
               "r": [[1.1116, 0.3639, 0.0880]]}, tol=5e-4)
    cmp_arr("doc-examples", "gravitywgs84-5000-55",
            "x=gravitywgs84(5000,55,'TaylorSeries','Error');",
            "x", [[9.7997]], tol=5e-4)
    cmp_arr("doc-examples", "airspeed",
            "x=airspeed([50 20 6;5 0.5 2]);", "x",
            [[54.1849], [5.4083]], tol=5e-4)
    cmp_arr("doc-examples", "machnumber-row",
            "x=machnumber([25.7222 10.2889 3.0867],"
            "[340.2941 295.0696]);", "x",
            [[0.0819, 0.0945]], tol=5e-4)
    cmp_arr("doc-examples", "machnumber-col",
            "x=machnumber([50 20 6;5 0.5 2],[661.4789 573.5694]);",
            "x", [[0.0819], [0.0094]], tol=5e-4)
    cmp_arr("doc-examples", "quatnorm",
            "x=quatnorm([.5 -.5 .5 0]);", "x", [[0.75]])
    cmp_arr("doc-examples", "quatmultiply",
            "x=quatmultiply([1 0 1 0],[1 0.5 0.5 0.75]);", "x",
            [[0.5, 1.25, 1.5, 0.25]])
    cmp_arr("doc-examples", "quatmultiply-self",
            "x=quatmultiply([1 0 1 0]);", "x", [[0, 0, 2, 0]])
    cmp_arr("doc-examples", "quatmultiply-broadcast",
            "x=quatmultiply([1 0 1 0],"
            "[1 0.5 0.5 0.75;2 1 0.1 0.1]);", "x",
            [[0.5, 1.25, 1.5, 0.25], [1.9, 1.1, 2.1, -0.9]])
    cmp_arr("doc-examples", "quatrotate",
            "x=quatrotate([1 0 1 0],[1 1 1;2 3 4]);", "x",
            [[-1, 1, 1], [-4, 3, 2]])
    # CIRA-86 documented examples: the data table is the contract
    cmp_multi("atmoscira", "doc-pressure-jan",
              "[t,alt,zw]=atmoscira(45,'Pressure',101300);",
              {"t": [[280.6]], "alt": [[-18.0]], "zw": [[3.3]]},
              tol=5e-4)
    cmp_multi("atmoscira", "doc-gpheight-oct",
              "[t,p,zw]=atmoscira(45,'GPHeight',20000,"
              "'Monthly',10);",
              {"t": [[215.85]], "p": [[5.5227e3]], "zw": [[9.5]]},
              tol=5e-4)
    cmp_multi("atmoscira", "doc-annual",
              "[t,alt,zw]=atmoscira(45,'Pressure',2000,'Annual');",
              {"t": [[221.9596]], "alt": [[2.6465e4]],
               "zw": [[4.6099]]}, tol=5e-4)


def main():
    anchors()
    for seed in SEEDS:
        rng = np.random.default_rng(seed)

        # ---- unit conversions: every documented unit pair ----
        for fn, units in CONV.items():
            for u_from, f_from in units.items():
                for u_to, f_to in units.items():
                    v = rng.normal(size=(4, 4)) * 10
                    src = (f"x={fn}({lit(v)},"
                           f"'{u_from.replace(chr(39), chr(39)*2)}',"
                           f"'{u_to.replace(chr(39), chr(39)*2)}');")
                    cmp_arr(fn, f"{u_from}->{u_to}", src, "x",
                            v * f_from / f_to)
        for u_from in "KCFR":
            for u_to in "KCFR":
                v = rng.uniform(0, 400, size=(4, 4))
                cmp_arr("convtemp", f"{u_from}->{u_to}",
                        f"x=convtemp({lit(v)},'{u_from}','{u_to}');",
                        "x", convtemp_ref(v, u_from, u_to))

        # ---- atmosisa ----
        for label, heights, ext in (
                ("clip-default",
                 np.array([[-3000.0, 0.0, 5000.0, 11000.0,
                            20000.0, 30000.0]]), False),
                ("extended",
                 np.array([[-5000.0, -1000.0, 0.0, 15000.0,
                            32000.0, 47000.0, 60000.0, 84852.0]]),
                 True),
                ("random",
                 rng.uniform(0, 20000, size=(6, 8)), False),
                ("random-extended",
                 rng.uniform(-5000, 84852, size=(5, 8)), True)):
            lo, hi = (-5000.0, 84852.0) if ext else (0.0, 20000.0)
            refs = [isa_ref(float(np.clip(h, lo, hi)))
                    for h in heights.ravel()]
            exp = {k: np.array([r[i] for r in refs])
                   .reshape(heights.shape)
                   for i, k in enumerate("taprn")}
            arg = ",'extended',true" if ext else ""
            cmp_multi("atmosisa", label,
                      f"[t,a,p,r,n]=atmosisa({lit(heights)}{arg});",
                      exp)
        # sea-level defining values + perfect-gas consistency
        cmp_prop("atmosisa", "sea-level",
                 "[t,a,p,r,n]=atmosisa(0);",
                 lambda e: [abs(e["t"][0, 0] - 288.15) < 1e-9,
                            abs(e["p"][0, 0] - 101325.0) < 1e-6,
                            abs(e["r"][0, 0]
                                - 101325 / (R_AIR * 288.15)) < 1e-9,
                            abs(e["a"][0, 0] ** 2
                                - 1.4 * R_AIR * 288.15) < 1e-6],
                 nelem=4)

        # ---- gravitywgs84 ----
        hs = rng.uniform(0, 20000, size=(1, 24))
        lats = rng.uniform(-90, 90, size=(1, 24))
        exp = np.array([[gravity_ref(h, la)
                         for h, la in zip(hs.ravel(),
                                          lats.ravel())]])
        cmp_arr("gravitywgs84", "taylor-row",
                f"x=gravitywgs84({lit(hs)},{lit(lats)});",
                "x", exp)
        cmp_arr("gravitywgs84", "taylor-method",
                f"x=gravitywgs84({lit(hs)},{lit(lats)},"
                "'TaylorSeries','Error');", "x", exp)
        lons = rng.uniform(-180, 180, size=(1, 24))
        cmp_arr("gravitywgs84", "closeapprox",
                f"x=gravitywgs84({lit(hs)},{lit(lats)},"
                f"{lit(lons)},'CloseApprox');", "x", exp, tol=1e-6)
        # Exact: normal component + tangential properties
        def exact_prop(e, hs=hs, lats=lats):
            gn = np.asarray(e["gn"]).ravel()
            gt = np.asarray(e["gt"]).ravel()
            ref = np.array([gravity_ref(h, la) for h, la in
                            zip(hs.ravel(), lats.ravel())])
            approx = -8.1e-9 * hs.ravel() \
                * np.sin(2 * np.radians(lats.ravel()))
            return list(np.abs(gn - ref) <= 1e-6 * ref) \
                + list(np.abs(gt - approx)
                       <= 0.05 * np.abs(approx) + 2e-7)
        cmp_prop("gravitywgs84", "exact",
                 f"[gn,gt]=gravitywgs84({lit(hs)},{lit(lats)},"
                 f"{lit(lons)},'Exact',[0 0 0 0]);",
                 exact_prop, nelem=48)
        cmp_prop("gravitywgs84", "exact-surface-tangential-zero",
                 "[gn,gt]=gravitywgs84([0 0 0],[-45 0 45],"
                 "[0 0 0],'Exact',[0 0 0 0]);",
                 lambda e: list(np.abs(np.asarray(e["gt"]).ravel())
                                < 1e-9)
                 + [abs(e["gn"][0, 1] - GAMMA_E) < 1e-7],
                 nelem=4)
        # nocent: centrifugal term removed (equator anchor)
        cmp_arr("gravitywgs84", "exact-nocent-equator",
                "[gn,gt]=gravitywgs84(0,0,0,'Exact',[0 1 0 0]);"
                "x=gn;", "x",
                [[GAMMA_E + OMEGA ** 2 * WGS_A]], tol=1e-6)
        # documented flags this lane cannot honour: catalogue
        for label, flags in (("noatm", "[1 0 0 0]"),
                             ("prec", "[0 0 1 2451545]")):
            cmp_prop("gravity-flags-unimplemented", label,
                     f"[gn,gt]=gravitywgs84(1000,45,20,'Exact',"
                     f"{flags});",
                     lambda e: [np.all(np.isfinite(e["gn"])),
                                np.all(np.isfinite(e["gt"]))],
                     nelem=2)

        # ---- airspeed / machnumber ----
        vel = rng.normal(size=(20, 3)) * 100
        spd = np.linalg.norm(vel, axis=1)
        cmp_arr("airspeed", "rows", f"x=airspeed({lit(vel)});",
                "x", spd.reshape(-1, 1))
        sos = rng.uniform(250, 360, size=20)
        cmp_arr("machnumber", "rows",
                f"x=machnumber({lit(vel)},{lit(sos)});",
                "x", (spd / sos).reshape(-1, 1))
        cmp_arr("machnumber", "scalar-sos",
                f"x=machnumber({lit(vel)},340.0);",
                "x", (spd / 340.0).reshape(-1, 1))

        # ---- angle2dcm / dcm2angle, all 12 sequences ----
        for seq in SEQS:
            proper = seq[0] == seq[2]
            m = 12
            a1 = rng.uniform(-np.pi + 0.05, np.pi - 0.05, m)
            a2 = (rng.uniform(0.05, np.pi - 0.05, m) if proper
                  else rng.uniform(-np.pi / 2 + 0.05,
                                   np.pi / 2 - 0.05, m))
            a3 = rng.uniform(-np.pi + 0.05, np.pi - 0.05, m)
            exp = np.stack([dcm_ref([a1[i], a2[i], a3[i]], seq)
                            for i in range(m)], axis=2)
            cmp_arr("angle2dcm", seq,
                    f"x=angle2dcm({lit(a1.reshape(-1,1))},"
                    f"{lit(a2.reshape(-1,1))},"
                    f"{lit(a3.reshape(-1,1))},'{seq}');",
                    "x", exp)
            cmp_multi("dcm2angle", seq + "-roundtrip",
                      f"[a,b,c]=dcm2angle(angle2dcm("
                      f"{lit(a1.reshape(-1,1))},"
                      f"{lit(a2.reshape(-1,1))},"
                      f"{lit(a3.reshape(-1,1))},'{seq}'),'{seq}');",
                      {"a": a1.reshape(-1, 1),
                       "b": a2.reshape(-1, 1),
                       "c": a3.reshape(-1, 1)})
        # default sequence is ZYX; single DCM input to dcm2angle
        ang = rng.uniform(-1, 1, size=3)
        cmp_arr("angle2dcm", "default-zyx",
                f"x=angle2dcm({ang[0]!r},{ang[1]!r},{ang[2]!r});",
                "x", dcm_ref(ang, "ZYX").reshape(3, 3, 1))
        d1 = dcm_ref(ang, "ZYX")
        cmp_multi("dcm2angle", "single",
                  f"[a,b,c]=dcm2angle({lit(d1)});",
                  {"a": [[ang[0]]], "b": [[ang[1]]],
                   "c": [[ang[2]]]})

        # ---- quaternions ----
        q = rng.normal(size=(24, 4))
        r = rng.normal(size=(24, 4))
        cmp_arr("quatmultiply", "rows",
                f"x=quatmultiply({lit(q)},{lit(r)});", "x",
                np.array([qmul(q[i], r[i]) for i in range(24)]))
        cmp_arr("quatmultiply", "broadcast-left",
                f"x=quatmultiply({lit(q[:1])},{lit(r)});", "x",
                np.array([qmul(q[0], r[i]) for i in range(24)]))
        cmp_arr("quatconj", "rows", f"x=quatconj({lit(q)});", "x",
                q * [1, -1, -1, -1])
        cmp_arr("quatnorm", "rows", f"x=quatnorm({lit(q)});", "x",
                np.sum(q ** 2, axis=1).reshape(-1, 1))
        cmp_arr("quatnormalize", "rows",
                f"x=quatnormalize({lit(q)});", "x",
                q / np.linalg.norm(q, axis=1, keepdims=True))
        cmp_arr("quatinv", "rows", f"x=quatinv({lit(q)});", "x",
                (q * [1, -1, -1, -1])
                / np.sum(q ** 2, axis=1, keepdims=True))
        vec = rng.normal(size=(24, 3))
        exp_rot = []
        for i in range(24):
            qn = q[i] / np.linalg.norm(q[i])
            qc = qn * [1, -1, -1, -1]
            exp_rot.append(qmul(qmul(qc, np.concatenate(
                [[0.0], vec[i]])), qn)[1:])
        cmp_arr("quatrotate", "rows",
                f"x=quatrotate({lit(q)},{lit(vec)});", "x",
                np.array(exp_rot))
        cmp_arr("quatrotate", "broadcast-q",
                f"x=quatrotate({lit(q[:1])},{lit(vec)});", "x",
                np.array([quat2dcm_ref(q[0]) @ v for v in vec]))
        exp_dcm = np.stack([quat2dcm_ref(q[i]) for i in range(24)],
                           axis=2)
        cmp_arr("quat2dcm", "rows", f"x=quat2dcm({lit(q)});",
                "x", exp_dcm)
        # dcm2quat: property (recomposition + canonical sign)
        pages = ",".join(lit(exp_dcm[:, :, i]) for i in range(24))
        cmp_prop("dcm2quat", "recompose",
                 f"y=dcm2quat(cat(3,{pages}));x=quat2dcm(y);",
                 lambda e: list(
                     (np.abs(np.asarray(e["x"]) - exp_dcm)
                      < 1e-9).ravel())
                 + list(np.asarray(e["y"])[:, 0] >= 0),
                 nelem=24 * 9 + 24)
        cmp_arr("dcm2quat", "doc-example",
                "x=dcm2quat([0 1 0;-1 0 0;0 0 1]);", "x",
                [[math.sqrt(0.5), 0, 0, math.sqrt(0.5)]])

        # ---- invalid inputs must raise EvalError ----
        invalids = [
            "x=convang(1,'deg','bogus');",
            "x=convang(1,'degree','rad');",
            "x=convvel([1 2],'kts');",
            "x=convacc(1,'G','m/s^2');",
            "x=convlength(1,'yd','m');",
            "x=convmass(1,'lb','kg');",
            "x=convforce(1,'lb','N');",
            "x=convtemp(1,'c','f');",
            "x=convpres(1,'bar','Pa');",
            "x=convdensity(1,'g/cm^3','kg/m^3');",
            "x=convangvel(1,'hz','rpm');",
            "x=convangacc(1,'rpm','rad/s^2');",
            "x=convang('a','deg','rad');",
            "[t,a]=atmosisa('x');",
            "[t,a]=atmosisa(1000,'bogus',true);",
            "[t,a]=atmosisa(90000,'extended',true,'action',"
            "'Error');",
            "[t,p,z]=atmoscira(45,'Bogus',20000);",
            "[t,p,z]=atmoscira(45,'GPHeight',20000,'Monthly',13);",
            "[t,p,z]=atmoscira(45,'GPHeight',20000,'Yearly');",
            "x=gravitywgs84(1000,91);",
            "x=gravitywgs84(1000,-91);",
            "x=gravitywgs84(1000,45,20,'Bogus');",
            "x=gravitywgs84([1 2],[45 46 47]);",
            "x=airspeed([1 2]);",
            "x=airspeed([1 2 3 4]);",
            "x=machnumber([1 2 3;4 5 6],[340 341 342]);",
            "x=machnumber([1 2 3],0);",
            "x=machnumber([1 2 3],-340);",
            "x=angle2dcm(0.1,0.2,0.3,'ZZZ');",
            "x=angle2dcm([0.1;0.2],[0.1],[0.1;0.2;0.3]);",
            "[a,b,c]=dcm2angle(eye(2));",
            "[a,b,c]=dcm2angle(eye(3),'ABC');",
            "x=quatmultiply([1 0 0],[1 0 0 0]);",
            "x=quatmultiply([1 0 0 0;0 1 0 0],"
            "[1 0 0 0;0 1 0 0;0 0 1 0]);",
            "x=quatinv([0 0 0 0]);",
            "x=quatnormalize([0 0 0 0]);",
            "x=quatrotate([0 0 0 0],[1 2 3]);",
            "x=quatrotate([1 0 0 0],[1 2]);",
            "x=quatconj([1 2 3]);",
            "x=quatnorm('abcd');",
            "x=quat2dcm([1 0 0]);",
            "x=dcm2quat(eye(4));",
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
