#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 478 differential fuzzer: Mapping 3-D coordinate transforms
(geodetic/ECEF/ENU/NED/AER, vector rotations) + utmzone.

Three seeds (478478, 2718, 42). References are independent of the
Taraz implementation: forward ECEF by rotating a meridian-plane
point about the polar axis (implementation: direct components),
local frames by explicit east/north/up basis vectors dotted with
the ECEF offset (implementation: component trig), AER by atan2
arrangements, inverses witnessed by generating points from known
geodetic/ENU/AER inputs and requiring recovery, UTM by the band
table and zone definition. Documented MathWorks examples pinned:
Paris geodetic2ecef (wgs84 km), utmzone(42.3013,-71.3782)='19T',
utmzone(0,100)='47N', utmzone('19F') limits. Nothing here calls
the Taraz implementation; the Taraz side is driven only through
mr.run_source. Invalid inputs pass only on EvalError without an
undefined-name marker. Eight undocumented candidate names
(geo2utm, utm2geo, latlon2utm, utm2latlon, geodetic2utm,
utm2geodetic, enu2ned, ned2enu) are rejected and pinned in the
guard, not fuzzed; documented neighbours ecefOffset,
lookAtSpheroid, utmgeoid, mfwdtran, minvtran, projfwd, projinv,
lla2ecef, ecef2lla remain for a later step.
"""
import math

import numpy as np

import mr

SEEDS = (478478, 2718, 42)
stats = {}
A_KM, E_WGS = 6378.137, 0.0818191908426215
BANDS = "CDEFGHJKLMNPQRSTUVWX"  # 8-degree bands from -80, X to 84


def rec(section, n_elem, bad):
    c, e, b = stats.get(section, (0, 0, 0))
    stats[section] = (c + 1, e + n_elem, b + bad)


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(" ".join("%.17g" % x for x in row)
                          for row in a) + "]"


def run(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


def cmp(section, got, want, tol=1e-9):
    got = np.asarray(got, dtype=float)
    want = np.asarray(want, dtype=float)
    if got.shape != want.shape:
        rec(section, max(want.size, 1), max(want.size, 1))
        return
    bad = int(np.sum(np.abs(got - want) >
                     tol * np.maximum(1.0, np.abs(want))))
    rec(section, want.size, bad)


def cmp_angle(section, got, want, tol=1e-9):
    """Compare degrees modulo 360 (longitude/azimuth wrap)."""
    got = np.asarray(got, dtype=float)
    want = np.asarray(want, dtype=float)
    if got.shape != want.shape:
        rec(section, max(want.size, 1), max(want.size, 1))
        return
    d = (got - want + 180.0) % 360.0 - 180.0
    rec(section, want.size, int(np.sum(np.abs(d) > tol)))


def invalid(section, src):
    try:
        run(src)
        rec(section, 1, 1)
    except mr.EvalError as e:
        rec(section, 1, 1 if "تعریف‌نشده" in str(e) else 0)


# ---------- independent references ----------
def ref_ecef(lat, lon, h, a=A_KM, e=E_WGS):
    """Meridian-plane point rotated about the polar axis."""
    phi, lam = np.radians(lat), np.radians(lon)
    n = a / np.sqrt(1.0 - e * e * np.sin(phi) ** 2)
    p = (n + h) * np.cos(phi)
    z = (n * (1.0 - e * e) + h) * np.sin(phi)
    return p * np.cos(lam), p * np.sin(lam), z


def ref_basis(lat0, lon0):
    phi, lam = math.radians(lat0), math.radians(lon0)
    east = np.array([-math.sin(lam), math.cos(lam), 0.0])
    north = np.array([-math.sin(phi) * math.cos(lam),
                      -math.sin(phi) * math.sin(lam), math.cos(phi)])
    up = np.array([math.cos(phi) * math.cos(lam),
                   math.cos(phi) * math.sin(lam), math.sin(phi)])
    return east, north, up


def ref_enu(lat, lon, h, lat0, lon0, h0):
    p = np.array(ref_ecef(lat, lon, h))
    p0 = np.array(ref_ecef(lat0, lon0, h0))
    basis = np.array(ref_basis(lat0, lon0))
    d = basis @ (p - p0[:, None])
    return d[0], d[1], d[2]


def ref_aer_from_enu(east, north, up):
    rng = np.sqrt(east ** 2 + north ** 2 + up ** 2)
    az = np.degrees(np.arctan2(east, north)) % 360.0
    el = np.degrees(np.arcsin(np.where(rng > 0, up / np.maximum(rng, 1e-300), 0.0)))
    return az, el, rng


def ref_enu_from_aer(az, el, rng):
    a, e = np.radians(az), np.radians(el)
    return (rng * np.cos(e) * np.sin(a),
            rng * np.cos(e) * np.cos(a), rng * np.sin(e))


def ref_utmzone(lat, lon):
    zone = int(math.floor((lon + 180.0) / 6.0)) + 1
    zone = min(zone, 60)
    band = BANDS[min(int((lat + 80.0) // 8), len(BANDS) - 1)]
    return f"{zone}{band}"


SPH = "s=wgs84Ellipsoid('kilometer');"


def main():
    # documented examples (once)
    try:
        e = run(SPH + "[x,y,z]=geodetic2ecef(s,48.8562,2.3508,0.0674);"
                "[la,lo,h]=ecef2geodetic(s,x,y,z);"
                "z1=utmzone(42.3013,-71.3782);z2=utmzone(0,100);"
                "[ll,oo]=utmzone('19F');")
        cmp("examples", [arr(e, "x")[0, 0], arr(e, "y")[0, 0],
                         arr(e, "z")[0, 0]],
            [4201.0, 172.4603, 4780.1], tol=2e-5)
        cmp("examples", [arr(e, "la")[0, 0], arr(e, "lo")[0, 0],
                         arr(e, "h")[0, 0]],
            [48.8562, 2.3508, 0.0674], tol=1e-9)
        for name, want in (("z1", "19T"), ("z2", "47N")):
            rec("examples", len(want), 0 if e[name] == want else len(want))
        cmp("examples", arr(e, "ll"), [[-56, -48]])
        cmp("examples", arr(e, "oo"), [[-72, -66]])
    except Exception:
        rec("examples", 16, 16)

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for _ in range(24):
            n = 16
            lat = rng.uniform(-89, 89, n)
            lon = rng.uniform(-180, 180, n)
            h = rng.uniform(-0.1, 20, n)
            lat0, lon0, h0 = (rng.uniform(-80, 80),
                              rng.uniform(-180, 180),
                              rng.uniform(0, 2))
            src = (SPH + f"la={lit(lat)};lo={lit(lon)};h={lit(h)};"
                   "[x,y,z]=geodetic2ecef(s,la,lo,h);"
                   "[la2,lo2,h2]=ecef2geodetic(s,x,y,z);"
                   f"[xe,yn,zu]=geodetic2enu(la,lo,h,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);"
                   f"[la3,lo3,h3]=enu2geodetic(xe,yn,zu,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);"
                   f"[xn,ye,zd]=geodetic2ned(la,lo,h,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);"
                   f"[la4,lo4,h4]=ned2geodetic(xn,ye,zd,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);")
            try:
                e = run(src)
            except Exception:
                for sec in ("ecef", "ecef_inv", "enu", "enu_inv",
                            "ned", "ned_inv"):
                    rec(sec, 3 * n, 3 * n)
                continue
            x, y, z = ref_ecef(lat, lon, h)
            cmp("ecef", np.c_[arr(e, "x").ravel(), arr(e, "y").ravel(),
                              arr(e, "z").ravel()],
                np.c_[x, y, z], tol=1e-10)
            cmp("ecef_inv", arr(e, "la2").ravel(), lat, tol=1e-10)
            cmp_angle("ecef_inv", arr(e, "lo2").ravel(), lon, tol=1e-9)
            cmp("ecef_inv", arr(e, "h2").ravel(), h, tol=1e-9)
            xe, yn, zu = ref_enu(lat, lon, h, lat0, lon0, h0)
            cmp("enu", np.c_[arr(e, "xe").ravel(), arr(e, "yn").ravel(),
                             arr(e, "zu").ravel()],
                np.c_[xe, yn, zu], tol=1e-10)
            cmp("enu_inv", arr(e, "la3").ravel(), lat, tol=1e-10)
            cmp_angle("enu_inv", arr(e, "lo3").ravel(), lon, tol=1e-9)
            cmp("enu_inv", arr(e, "h3").ravel(), h, tol=1e-9)
            cmp("ned", np.c_[arr(e, "xn").ravel(), arr(e, "ye").ravel(),
                             arr(e, "zd").ravel()],
                np.c_[yn, xe, -zu], tol=1e-10)
            cmp("ned_inv", arr(e, "la4").ravel(), lat, tol=1e-10)
            cmp_angle("ned_inv", arr(e, "lo4").ravel(), lon, tol=1e-9)
            cmp("ned_inv", arr(e, "h4").ravel(), h, tol=1e-9)

        for _ in range(24):
            n = 16
            az = rng.uniform(-720, 720, n)
            el = rng.uniform(-89, 89, n)
            rg = rng.uniform(0.001, 500, n)
            lat0, lon0, h0 = (rng.uniform(-80, 80),
                              rng.uniform(-180, 180),
                              rng.uniform(0, 2))
            src = (SPH + f"az={lit(az)};el={lit(el)};rg={lit(rg)};"
                   "[xe,yn,zu]=aer2enu(az,el,rg);"
                   "[az2,el2,rg2]=enu2aer(xe,yn,zu);"
                   "[xn,ye,zd]=aer2ned(az,el,rg);"
                   "[az3,el3,rg3]=ned2aer(xn,ye,zd);"
                   f"[la,lo,h]=aer2geodetic(az,el,rg,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);"
                   f"[az4,el4,rg4]=geodetic2aer(la,lo,h,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);"
                   f"[x,y,z]=aer2ecef(az,el,rg,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);"
                   f"[az5,el5,rg5]=ecef2aer(x,y,z,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);"
                   f"[xe2,yn2,zu2]=ecef2enu(x,y,z,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);"
                   f"[x2,y2,z2]=enu2ecef(xe2,yn2,zu2,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);"
                   f"[xn2,ye2,zd2]=ecef2ned(x,y,z,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);"
                   f"[x3,y3,z3]=ned2ecef(xn2,ye2,zd2,{lat0:.17g},"
                   f"{lon0:.17g},{h0:.17g},s);")
            try:
                e = run(src)
            except Exception:
                for sec, k in (("aer_local", 12),
                               ("aer_global", 6),
                               ("ecef_local", 15)):
                    rec(sec, k * n, k * n)
                continue
            xe, yn, zu = ref_enu_from_aer(az, el, rg)
            cmp("aer_local", np.c_[arr(e, "xe").ravel(),
                                   arr(e, "yn").ravel(),
                                   arr(e, "zu").ravel()],
                np.c_[xe, yn, zu], tol=1e-10)
            cmp_angle("aer_local", arr(e, "az2").ravel(), az % 360,
                      tol=1e-9)
            cmp("aer_local", arr(e, "el2").ravel(), el, tol=1e-10)
            cmp("aer_local", arr(e, "rg2").ravel(), rg, tol=1e-10)
            cmp("aer_local", np.c_[arr(e, "xn").ravel(),
                                   arr(e, "ye").ravel(),
                                   arr(e, "zd").ravel()],
                np.c_[yn, xe, -zu], tol=1e-10)
            cmp_angle("aer_local", arr(e, "az3").ravel(), az % 360,
                      tol=1e-9)
            cmp("aer_local", arr(e, "el3").ravel(), el, tol=1e-10)
            cmp("aer_local", arr(e, "rg3").ravel(), rg, tol=1e-10)
            for pre in ("az4", "az5"):
                cmp_angle("aer_global", arr(e, pre).ravel(), az % 360,
                          tol=1e-8)
            for pre in ("el4", "el5"):
                cmp("aer_global", arr(e, pre).ravel(), el, tol=1e-9)
            for pre in ("rg4", "rg5"):
                cmp("aer_global", arr(e, pre).ravel(), rg, tol=1e-9)
            # ECEF point from basis-vector reference
            basis = np.array(ref_basis(lat0, lon0))
            p0 = np.array(ref_ecef(lat0, lon0, h0))
            p = p0[:, None] + basis.T @ np.vstack([xe, yn, zu])
            cmp("ecef_local", np.c_[arr(e, "x").ravel(),
                                    arr(e, "y").ravel(),
                                    arr(e, "z").ravel()],
                p.T, tol=1e-10)
            cmp("ecef_local", np.c_[arr(e, "xe2").ravel(),
                                    arr(e, "yn2").ravel(),
                                    arr(e, "zu2").ravel()],
                np.c_[xe, yn, zu], tol=1e-10)
            cmp("ecef_local", np.c_[arr(e, "x2").ravel(),
                                    arr(e, "y2").ravel(),
                                    arr(e, "z2").ravel()],
                p.T, tol=1e-10)
            cmp("ecef_local", np.c_[arr(e, "xn2").ravel(),
                                    arr(e, "ye2").ravel(),
                                    arr(e, "zd2").ravel()],
                np.c_[yn, xe, -zu], tol=1e-10)
            cmp("ecef_local", np.c_[arr(e, "x3").ravel(),
                                    arr(e, "y3").ravel(),
                                    arr(e, "z3").ravel()],
                p.T, tol=1e-10)

        for _ in range(16):
            n = 16
            u, v, w = (rng.normal(0, 10, n) for _ in range(3))
            lat0, lon0 = rng.uniform(-89, 89), rng.uniform(-180, 180)
            src = (f"u={lit(u)};v={lit(v)};w={lit(w)};"
                   f"[ue,vn,wu]=ecef2enuv(u,v,w,{lat0:.17g},"
                   f"{lon0:.17g});"
                   f"[u2,v2,w2]=enu2ecefv(ue,vn,wu,{lat0:.17g},"
                   f"{lon0:.17g});"
                   f"[un,ve,wd]=ecef2nedv(u,v,w,{lat0:.17g},"
                   f"{lon0:.17g});"
                   f"[u3,v3,w3]=ned2ecefv(un,ve,wd,{lat0:.17g},"
                   f"{lon0:.17g});")
            try:
                e = run(src)
            except Exception:
                rec("vectors", 12 * n, 12 * n)
                continue
            basis = np.array(ref_basis(lat0, lon0))
            loc = basis @ np.vstack([u, v, w])
            cmp("vectors", np.c_[arr(e, "ue").ravel(),
                                 arr(e, "vn").ravel(),
                                 arr(e, "wu").ravel()],
                loc.T, tol=1e-11)
            cmp("vectors", np.c_[arr(e, "u2").ravel(),
                                 arr(e, "v2").ravel(),
                                 arr(e, "w2").ravel()],
                np.c_[u, v, w], tol=1e-11)
            cmp("vectors", np.c_[arr(e, "un").ravel(),
                                 arr(e, "ve").ravel(),
                                 arr(e, "wd").ravel()],
                np.c_[loc[1], loc[0], -loc[2]], tol=1e-11)
            cmp("vectors", np.c_[arr(e, "u3").ravel(),
                                 arr(e, "v3").ravel(),
                                 arr(e, "w3").ravel()],
                np.c_[u, v, w], tol=1e-11)

        # radians angleUnit + legacy radians form + [a e] vector
        for _ in range(8):
            n = 8
            lat = rng.uniform(-89, 89, n)
            lon = rng.uniform(-180, 180, n)
            h = rng.uniform(0, 5, n)
            src = (SPH + f"la={lit(np.radians(lat))};"
                   f"lo={lit(np.radians(lon))};h={lit(h)};"
                   "[x,y,z]=geodetic2ecef(s,la,lo,h,'radians');"
                   "[la2,lo2,h2]=ecef2geodetic(s,x,y,z,'radians');"
                   "[x2,y2,z2]=geodetic2ecef(la,lo,h,s);"
                   f"[x3,y3,z3]=geodetic2ecef(la,lo,h,"
                   f"[{A_KM:.17g} {E_WGS:.17g}]);")
            try:
                e = run(src)
            except Exception:
                rec("radians", 12 * n, 12 * n)
                continue
            x, y, z = ref_ecef(lat, lon, h)
            for pre in ("x", "x2", "x3"):
                cmp("radians", arr(e, pre).ravel(), x, tol=1e-10)
            for pre in ("y", "y2", "y3"):
                cmp("radians", arr(e, pre).ravel(), y, tol=1e-10)
            for pre in ("z", "z2", "z3"):
                cmp("radians", arr(e, pre).ravel(), z, tol=1e-10)
            cmp("radians", arr(e, "la2").ravel(),
                np.radians(lat), tol=1e-11)
            d = (arr(e, "lo2").ravel() - np.radians(lon)
                 + math.pi) % (2 * math.pi) - math.pi
            rec("radians", n, int(np.sum(np.abs(d) > 1e-11)))
            cmp("radians", arr(e, "h2").ravel(), h, tol=1e-9)

        # utmzone points + limits
        for _ in range(40):
            lat = rng.uniform(-79.9, 83.9)
            lon = rng.uniform(-179.9, 179.9)
            # avoid Norway/Svalbard exception boxes (catalogued D2)
            if (56 <= lat < 64 and 3 <= lon < 12) or \
                    (72 <= lat < 84 and 0 <= lon < 42):
                continue
            want = ref_utmzone(lat, lon)
            try:
                e = run(f"z=utmzone({lat:.17g},{lon:.17g});")
                rec("utmzone", len(want),
                    0 if e["z"] == want else len(want))
            except Exception:
                rec("utmzone", len(want), len(want))
        for _ in range(20):
            zone = int(rng.integers(1, 61))
            band = BANDS[int(rng.integers(0, len(BANDS)))]
            i = BANDS.index(band)
            latlim = [-80 + 8 * i, 84 if band == "X" else -72 + 8 * i]
            lonlim = [-180 + 6 * (zone - 1), -174 + 6 * (zone - 1)]
            try:
                e = run(f"[a,b]=utmzone('{zone}{band}');")
                cmp("utm_limits", arr(e, "a"), [latlim])
                cmp("utm_limits", arr(e, "b"), [lonlim])
            except Exception:
                rec("utm_limits", 4, 4)

        bad = [
            SPH + "[x,y,z]=geodetic2ecef(s,91,0,0);",
            SPH + "[x,y,z]=geodetic2ecef(s,0,0,0,'gradians');",
            SPH + "[la,lo,h]=ecef2geodetic(s,0,0,0);",
            "[xe,yn,zu]=aer2enu(0,91,10);",
            "[xe,yn,zu]=aer2enu(0,0,-1);",
            "[az,el,rg]=enu2aer(1,2);",
            SPH + "[xe,yn,zu]=geodetic2enu([0 1],[0 1 2],0,0,0,0,s);",
            SPH + "[xe,yn,zu]=geodetic2enu(0,0,0,95,0,0,s);",
            "z=utmzone(85,0);",
            "z=utmzone(-81,0);",
            "z=utmzone(0,181);",
            "[a,b]=utmzone('61T');",
            "[a,b]=utmzone('19I');",
            "[ue,vn,wu]=ecef2enuv(1,2,3,95,0);",
        ]
        for src in bad:
            invalid("invalid", src)

    tot_c = tot_e = tot_b = 0
    for sec in sorted(stats):
        c, e, b = stats[sec]
        print(f"{sec:14s} cases={c:5d} elements={e:7d} bad={b:7d}")
        tot_c += c
        tot_e += e
        tot_b += b
    print(f"{'TOTAL':14s} cases={tot_c:5d} elements={tot_e:7d} "
          f"bad={tot_b:7d}")


if __name__ == "__main__":
    main()
