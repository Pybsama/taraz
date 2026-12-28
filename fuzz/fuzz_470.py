#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 470 differential fuzzer: radar / Phased Array core.

Three seeds (470470, 2718, 42). References are independent physics
written in the linear domain here: two-way propagation t=2R/c with
c=299792458, range resolution c/(2B), one-way Doppler v=dps*lambda,
and the point-target radar equation
SNR = Pt*tau*Gt*Gr*lambda^2*RCS / ((4pi)^3 k Ts Rtx^2 Rrx^2 L)
with k=1.380649e-23, solved for SNR / Pt / R directly (the Taraz
side works in dB, so the algebra path differs). Documented
MathWorks examples (radareqsnr 5.5868 dB, radareqpow 2.2809e6 W
and bistatic 4.9492e4 W, speed2dop 2880.7 Hz, bw2range 150 m at
c=3e8, time2range(1.1e-5)=1648.9 m) are pinned as fixed cases.
Nothing here calls the Taraz implementation; the Taraz side is
driven only through mr.run_source. Invalid inputs pass only on
EvalError without an undefined-name marker.  Eleven undocumented
candidate names (range2bw, range2rngres, rngres2bw, dop2freq,
freq2dop, rcsSphere, rcsCylinder, rcsCone, rcsDisc, rcsTruncCone,
rcsRectPlate) are rejected and pinned in the guard, not fuzzed.
"""
import math

import numpy as np

import mr

SEEDS = (470470, 2718, 42)
C = 299792458.0
K = 1.380649e-23
stats = {}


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
        rec(section, want.size, want.size)
        return
    bad = int(np.sum(np.abs(got - want) >
                     tol * np.maximum(1.0, np.abs(want))))
    rec(section, want.size, bad)


def invalid(section, src):
    try:
        run(src)
        rec(section, 1, 1)
    except mr.EvalError as e:
        rec(section, 1, 1 if "تعریف‌نشده" in str(e) else 0)


# ---------- independent references (linear domain) ----------
def snr_ref(lam, rtx, rrx, pt, tau, rcs=1.0, ts=290.0, gain=20.0,
            loss=0.0, atm=0.0, custom=0.0):
    gt, gr = gain if isinstance(gain, tuple) else (gain, gain)
    lin = (pt * tau * 10 ** (gt / 10) * 10 ** (gr / 10) * lam ** 2
           * np.asarray(rcs, float)
           / ((4 * math.pi) ** 3 * K * ts
              * np.asarray(rtx, float) ** 2
              * np.asarray(rrx, float) ** 2))
    return (10 * np.log10(lin) - np.asarray(loss, float)
            - np.asarray(atm, float) + np.asarray(custom, float))


def pow_ref(lam, rtx, rrx, snr_db, tau, rcs=1.0, ts=290.0,
            gain=20.0, loss=0.0, atm=0.0, custom=0.0):
    gt, gr = gain if isinstance(gain, tuple) else (gain, gain)
    need = 10 ** ((np.asarray(snr_db, float)
                   + np.asarray(loss, float)
                   + np.asarray(atm, float)
                   - np.asarray(custom, float)) / 10)
    return (need * (4 * math.pi) ** 3 * K * ts
            * np.asarray(rtx, float) ** 2
            * np.asarray(rrx, float) ** 2
            / (tau * 10 ** (gt / 10) * 10 ** (gr / 10) * lam ** 2
               * np.asarray(rcs, float)))


def rng_ref(lam, snr_db, pt, tau, rcs=1.0, ts=290.0, gain=20.0,
            loss=0.0, atm=0.0, custom=0.0):
    gt, gr = gain if isinstance(gain, tuple) else (gain, gain)
    need = 10 ** ((np.asarray(snr_db, float)
                   + np.asarray(loss, float)
                   + np.asarray(atm, float)
                   - np.asarray(custom, float)) / 10)
    return (pt * tau * 10 ** (gt / 10) * 10 ** (gr / 10) * lam ** 2
            * np.asarray(rcs, float)
            / ((4 * math.pi) ** 3 * K * ts * need)) ** 0.25


def main():
    # ---- documented MathWorks examples (fixed) ----
    e = run("s=radareqsnr(299792458/1e9,50e3,1e6,0.2e-6);")
    cmp("examples", arr(e, "s"), [[5.5868]], tol=2e-4)
    e = run("p=radareqpow(299792458/10e9,50e3,10,1e-6,'RCS',0.5,"
            "'Gain',30,'Ts',300,'Loss',3);")
    cmp("examples", arr(e, "p"), [[2.2809e6]], tol=2e-4)
    e = run("p=radareqpow(299792458/10e9,[50e3 75e3],6,10e-6,"
            "'Gain',[40 20]);")
    cmp("examples", arr(e, "p"), [[4.9492e4]], tol=2e-4)
    e = run("d=speed2dop(35.76,299792458/24.15e9);"
            "v=dop2speed(2880,299792458/24.15e9);")
    cmp("examples", arr(e, "d"), [[2880.7]], tol=2e-4)
    cmp("examples", arr(e, "v"), [[2880 * C / 24.15e9]])
    e = run("r=bw2range(1e6,3e8);m=time2range(1.1e-5);"
            "t=range2time(100e3,3e8);")
    cmp("examples", arr(e, "r"), [[150.0]])
    cmp("examples", arr(e, "m"), [[1648.9]], tol=2e-4)
    cmp("examples", arr(e, "t"), [[2e5 / 3e8]])

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for trial in range(24):
            # range <-> time, default and custom c, matrices
            R = rng.uniform(0, 3e5, size=(4, 5))
            c = float(rng.uniform(1e8, 3e8))
            e = run(f"t=range2time({lit(R)});"
                    f"u=range2time({lit(R)},{c!r});"
                    f"b=time2range(t);d=time2range(u,{c!r});")
            cmp("range_time", arr(e, "t"), 2 * R / C)
            cmp("range_time", arr(e, "u"), 2 * R / c)
            cmp("range_time", arr(e, "b"), R)
            cmp("range_time", arr(e, "d"), R)
            # bandwidth -> range resolution
            B = 10 ** rng.uniform(4, 9, size=(3, 6))
            e = run(f"r=bw2range({lit(B)});"
                    f"s=bw2range({lit(B)},{c!r});")
            cmp("bw", arr(e, "r"), C / (2 * B))
            cmp("bw", arr(e, "s"), c / (2 * B))
            # Doppler <-> speed (one-way), signed
            lam = float(10 ** rng.uniform(-2.5, 0.5))
            dps = rng.normal(scale=5e3, size=(4, 4))
            vel = rng.normal(scale=300, size=(4, 4))
            e = run(f"v=dop2speed({lit(dps)},{lam!r});"
                    f"d=speed2dop({lit(vel)},{lam!r});"
                    f"w=dop2speed(d,{lam!r});")
            cmp("doppler", arr(e, "v"), dps * lam)
            cmp("doppler", arr(e, "d"), vel / lam)
            cmp("doppler", arr(e, "w"), vel)
            # radar equation: monostatic scalar, full options
            lam = float(10 ** rng.uniform(-2, 0))
            R1 = float(10 ** rng.uniform(3, 5.5))
            pt = float(10 ** rng.uniform(2, 6.5))
            tau = float(10 ** rng.uniform(-6.5, -4))
            rcs = float(10 ** rng.uniform(-2, 2))
            ts = float(rng.uniform(200, 1200))
            gain = float(rng.uniform(0, 45))
            loss = float(rng.uniform(0, 10))
            atm1 = float(rng.uniform(0, 3))
            cust = float(rng.uniform(-6, 2))
            e = run(f"s=radareqsnr({lam!r},{R1!r},{pt!r},{tau!r},"
                    f"'RCS',{rcs!r},'Ts',{ts!r},'Gain',{gain!r},"
                    f"'Loss',{loss!r},'AtmosphericLoss',{atm1!r},"
                    f"'CustomFactor',{cust!r});")
            cmp("eq_snr", arr(e, "s"),
                [[snr_ref(lam, R1, R1, pt, tau, rcs, ts, gain,
                          loss, 2 * atm1, cust)]])
            snr_db = float(rng.uniform(-5, 25))
            e = run(f"p=radareqpow({lam!r},{R1!r},{snr_db!r},"
                    f"{tau!r},'RCS',{rcs!r},'Ts',{ts!r},"
                    f"'Gain',{gain!r},'Loss',{loss!r},"
                    f"'AtmosphericLoss',{atm1!r},"
                    f"'CustomFactor',{cust!r});")
            cmp("eq_pow", arr(e, "p"),
                [[pow_ref(lam, R1, R1, snr_db, tau, rcs, ts, gain,
                          loss, 2 * atm1, cust)]])
            unit, div = [("m", 1.0), ("km", 1e3), ("mi", 1609.344),
                         ("nmi", 1852.0)][trial % 4]
            e = run(f"r=radareqrng({lam!r},{snr_db!r},{pt!r},"
                    f"{tau!r},'RCS',{rcs!r},'Ts',{ts!r},"
                    f"'Gain',{gain!r},'Loss',{loss!r},"
                    f"'AtmosphericLoss',{atm1!r},"
                    f"'CustomFactor',{cust!r},"
                    f"'UnitStr','{unit}');")
            cmp("eq_rng", arr(e, "r"),
                [[rng_ref(lam, snr_db, pt, tau, rcs, ts, gain,
                          loss, 2 * atm1, cust) / div]])
            # defaults only
            e = run(f"s=radareqsnr({lam!r},{R1!r},{pt!r},{tau!r});"
                    f"r=radareqrng({lam!r},6,{pt!r},{tau!r});"
                    f"p=radareqpow({lam!r},{R1!r},6,{tau!r});")
            cmp("eq_defaults", arr(e, "s"),
                [[snr_ref(lam, R1, R1, pt, tau)]])
            cmp("eq_defaults", arr(e, "r"),
                [[rng_ref(lam, 6, pt, tau)]])
            cmp("eq_defaults", arr(e, "p"),
                [[pow_ref(lam, R1, R1, 6, tau)]])
            # vector targets: Jx1 mono and Jx2 bistatic, vector NV
            J = int(rng.integers(3, 9))
            rtx = 10 ** rng.uniform(3, 5.5, size=J)
            rrx = 10 ** rng.uniform(3, 5.5, size=J)
            rcsv = 10 ** rng.uniform(-2, 2, size=J)
            lossv = rng.uniform(0, 10, size=J)
            atmv = rng.uniform(0, 3, size=(J, 2))
            gt, gr = rng.uniform(0, 45, size=2)
            e = run(f"s=radareqsnr({lam!r},{lit(rtx.reshape(-1,1))},"
                    f"{pt!r},{tau!r},'RCS',{lit(rcsv)},"
                    f"'Loss',{lit(lossv)});")
            cmp("eq_vector", arr(e, "s"),
                snr_ref(lam, rtx, rtx, pt, tau, rcsv, 290.0, 20.0,
                        lossv).reshape(-1, 1))
            e = run(f"s=radareqsnr({lam!r},"
                    f"{lit(np.c_[rtx, rrx])},{pt!r},{tau!r},"
                    f"'RCS',{lit(rcsv)},'Gain',[{gt!r} {gr!r}],"
                    f"'AtmosphericLoss',{lit(atmv)});")
            cmp("eq_vector", arr(e, "s"),
                snr_ref(lam, rtx, rrx, pt, tau, rcsv, 290.0,
                        (gt, gr), 0.0,
                        atmv.sum(1)).reshape(-1, 1))
            snrv = rng.uniform(-5, 25, size=J)
            e = run(f"p=radareqpow({lam!r},{lit(np.c_[rtx, rrx])},"
                    f"{lit(snrv)},{tau!r},'RCS',{lit(rcsv)},"
                    f"'Gain',[{gt!r} {gr!r}]);"
                    f"r=radareqrng({lam!r},{lit(snrv)},{pt!r},"
                    f"{tau!r},'RCS',{lit(rcsv)},"
                    f"'Gain',[{gt!r} {gr!r}],'UnitStr','km');")
            cmp("eq_vector", arr(e, "p"),
                pow_ref(lam, rtx, rrx, snrv, tau, rcsv, 290.0,
                        (gt, gr)).reshape(-1, 1))
            cmp("eq_vector", arr(e, "r"),
                (rng_ref(lam, snrv, pt, tau, rcsv, 290.0,
                         (gt, gr)) / 1e3).reshape(-1, 1))
            # equation round-trip through Taraz: snr -> rng = R,
            # snr -> pow = Pt (known ground truth)
            e = run(f"s=radareqsnr({lam!r},{R1!r},{pt!r},{tau!r},"
                    f"'RCS',{rcs!r},'Gain',{gain!r},"
                    f"'Loss',{loss!r});"
                    f"r=radareqrng({lam!r},s,{pt!r},{tau!r},"
                    f"'RCS',{rcs!r},'Gain',{gain!r},"
                    f"'Loss',{loss!r});"
                    f"p=radareqpow({lam!r},{R1!r},s,{tau!r},"
                    f"'RCS',{rcs!r},'Gain',{gain!r},"
                    f"'Loss',{loss!r});")
            cmp("eq_roundtrip", arr(e, "r"), [[R1]])
            cmp("eq_roundtrip", arr(e, "p"), [[pt]])

    bad = [
        "t=range2time(-1);", "t=range2time(10,0);",
        "t=range2time('x');", "t=range2time(1,2,3);",
        "r=time2range(-1e-6);", "r=time2range(1e-6,-3e8);",
        "r=bw2range(0);", "r=bw2range(-1e6);",
        "v=dop2speed(100,0);", "v=dop2speed(100);",
        "d=speed2dop(10,-0.03);", "d=speed2dop('x',0.03);",
        "s=radareqsnr(0,50e3,1e6,1e-6);",
        "s=radareqsnr(0.03,-50e3,1e6,1e-6);",
        "s=radareqsnr(0.03,50e3,0,1e-6);",
        "s=radareqsnr(0.03,50e3,1e6,0);",
        "s=radareqsnr(0.03,50e3,1e6,1e-6,'RCS',0);",
        "s=radareqsnr(0.03,50e3,1e6,1e-6,'Ts',0);",
        "s=radareqsnr(0.03,50e3,1e6,1e-6,'Gain',[1 2 3]);",
        "s=radareqsnr(0.03,[1 2 3],1e6,1e-6);",
        "s=radareqsnr(0.03,50e3,1e6,1e-6,'Bogus',1);",
        "s=radareqsnr(0.03,50e3,1e6,1e-6,'RCS');",
        "r=radareqrng(0.03,6,1e6,1e-6,'UnitStr','ft');",
        "r=radareqrng(0.03,6,-1e6,1e-6);",
        "p=radareqpow(0.03,50e3,10,-1e-6);",
        "p=radareqpow(0.03,[50e3;60e3],[1 2 3],1e-6);",
        "s=radareqsnr(0.03,[50e3;60e3],1e6,1e-6,'RCS',[1 2 3]);",
        "t=range2time([1 -2]);",
    ]
    for src in bad:
        invalid("invalid", src)

    tot_c = tot_e = tot_b = 0
    for sec in sorted(stats):
        c, e, b = stats[sec]
        print(f"{sec:14s} cases={c:5d} elements={e:7d} bad={b}")
        tot_c += c
        tot_e += e
        tot_b += b
    print(f"TOTAL cases={tot_c} elements={tot_e} bad={tot_b}")


if __name__ == "__main__":
    main()
