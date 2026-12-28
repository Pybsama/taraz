#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Plan-2 step 246 (Lane 2): control-system family
differential fuzz.  Reference: SciPy (cont2discrete,
solve_continuous_are, expm, lyapunov) plus independent
analytic encodings of the documented MathWorks contract
(margin crossover search, stepinfo/lsiminfo definitions,
matched pole-zero, discrete damp via s=log(p)/Ts,
pid/pidstd formulas, gensig/chirp/square/sawtooth).
Run: python3 fuzz_246.py [seed ...]"""
import sys
from collections import Counter, defaultdict

import numpy as np
from scipy import linalg, signal

import mr

TALLY = Counter()
MISS = Counter()
EXAMPLES = defaultdict(list)


def fmt(v):
    v = np.asarray(v, dtype=complex) if np.iscomplexobj(v) \
        else np.asarray(v, dtype=float)
    if v.size == 0:
        return "[]"
    rows = []
    for r in np.atleast_2d(v):
        cells = []
        for x in r:
            if np.iscomplexobj(v) and x.imag != 0:
                cells.append(f"({x.real:.17g}{x.imag:+.17g}i)")
            else:
                cells.append(f"{x.real:.17g}")
        rows.append(" ".join(cells))
    return "[" + "; ".join(rows) + "]"


def close(a, b, tol):
    a = np.asarray(a, dtype=complex).ravel()
    b = np.asarray(b, dtype=complex).ravel()
    if a.shape != b.shape:
        return False
    for x, y in zip(a, b):
        if np.isnan(y.real) or np.isnan(y.imag):
            if not (np.isnan(x.real) or np.isnan(x.imag)):
                return False
        elif np.isinf(y):
            if x != y:
                return False
        elif not np.isfinite(x) or \
                abs(x - y) > tol * max(1.0, abs(y)):
            return False
    return True


def record(cls, ok, detail=""):
    TALLY[cls] += 1
    if not ok:
        MISS[cls] += 1
        if len(EXAMPLES[cls]) < 3:
            EXAMPLES[cls].append(detail)


def run(src):
    return mr.run_source(src).env


def check(cls, src, expected, tol=1e-8, sort=False):
    try:
        got = np.asarray(run(src)["x"], dtype=complex)
    except Exception as e:
        record(cls, False, f"{src} -> {type(e).__name__}: {e}")
        return
    exp = np.asarray(expected, dtype=complex)
    if sort:
        got = np.array(sorted(got.ravel(),
                              key=lambda z: (round(z.real, 6),
                                             round(z.imag, 6))))
        exp = np.array(sorted(exp.ravel(),
                              key=lambda z: (round(z.real, 6),
                                             round(z.imag, 6))))
    record(cls, close(got, exp, tol),
           f"{src} -> {got.ravel()} want {exp.ravel()}")


def check_err(cls, src):
    try:
        run(src)
        record(cls, False, f"{src} -> no error")
    except mr.EvalError:
        record(cls, True)
    except Exception as e:
        record(cls, False,
               f"{src} -> leaked {type(e).__name__}: {e}")


def strip(p):
    p = np.asarray(p, dtype=float).ravel()
    nz = np.nonzero(np.abs(p) > 0)[0]
    return p[nz[0]:] if len(nz) else np.array([0.0])


def norm_sys(num, den):
    num, den = strip(num), strip(den)
    return num / den[0], den / den[0]


def check_sys(cls, src, num, den, ts=0.0, tol=1e-8):
    """src assigns sys; compare num/den (monic-den form) + Ts."""
    try:
        env = run(src + " x=[sys.Numerator]; y=[sys.Denominator];"
                        " z=sys.Ts;")
        gn = np.asarray(env["x"], dtype=float).ravel()
        gd = np.asarray(env["y"], dtype=float).ravel()
        gt = float(np.asarray(env["z"]).ravel()[0])
    except Exception as e:
        record(cls, False, f"{src} -> {type(e).__name__}: {e}")
        return
    en, ed = norm_sys(num, den)
    gn2, gd2 = norm_sys(gn, gd)
    # pad numerator comparison to same length (delay zeros)
    n = max(len(en), len(gn2))
    en = np.pad(en, (n - len(en), 0))
    gn2 = np.pad(gn2, (n - len(gn2), 0))
    ok = close(gn2, en, tol) and close(gd2, ed, tol) \
        and abs(gt - ts) < 1e-12
    record(cls, ok, f"{src} -> num {gn} den {gd} Ts {gt} "
                    f"want num {en} den {ed} Ts {ts}")


# ---------- independent references ----------
def resp(num, den, w, ts=0.0):
    w = np.asarray(w, dtype=float)
    s = np.exp(1j * w * ts) if ts > 0 else 1j * w
    return np.polyval(num, s) / np.polyval(den, s)


def margin_ref(num, den, ts=0.0):
    if ts > 0:
        w = np.linspace(1e-9, np.pi / ts, 40001)
    else:
        w = np.logspace(-6, 6, 60001)
    h = resp(num, den, w, ts)
    mag, ph = np.abs(h), np.degrees(np.unwrap(np.angle(h)))

    def bisect(f, a, b):
        fa = f(a)
        for _ in range(80):
            m = np.sqrt(a * b) if ts == 0 else 0.5 * (a + b)
            if (f(m) > 0) == (fa > 0):
                a, fa = m, f(m)
            else:
                b = m
        return np.sqrt(a * b) if ts == 0 else 0.5 * (a + b)

    gms, pms = [], []
    for k in range(len(w) - 1):
        for lvl in (-180.0, -540.0, 180.0):
            if (ph[k] - lvl) * (ph[k + 1] - lvl) < 0:
                f = lambda x, lvl=lvl: np.degrees(np.angle(
                    resp(num, den, [x], ts)[0]
                    * np.exp(-1j * np.radians(lvl + 180)))) \
                    if False else None
                # phase crossing via unwrapped interpolation
                frac = (lvl - ph[k]) / (ph[k + 1] - ph[k])
                wc = w[k] * (w[k + 1] / w[k]) ** frac \
                    if ts == 0 else w[k] + frac * (w[k + 1] - w[k])
                gms.append((1.0 / abs(resp(num, den, [wc], ts)[0]),
                            wc))
        if (mag[k] - 1) * (mag[k + 1] - 1) < 0:
            wc = bisect(lambda x: abs(resp(num, den, [x], ts)[0]) - 1,
                        w[k], w[k + 1])
            p = np.degrees(np.angle(resp(num, den, [wc], ts)[0]))
            pm = 180 + p if p <= 0 else p - 180
            pms.append((pm, wc))
    gm, wcg = min(gms, key=lambda t: abs(np.log10(t[0]))) \
        if gms else (np.inf, np.nan)
    pm, wcp = min(pms, key=lambda t: abs(t[0])) \
        if pms else (np.inf, np.nan)
    return gm, pm, wcg, wcp


def ss_of(num, den):
    num, den = norm_sys(num, den)
    if len(den) == 1:
        return (np.zeros((0, 0)), np.zeros((0, 1)),
                np.zeros((1, 0)), np.array([[num[-1] / den[0]
                                              if len(num) else 0]]))
    return signal.tf2ss(num, den)


def sim_cont(num, den, u, t, x0=None, foh=False):
    A, B, C, D = ss_of(num, den)
    n = A.shape[0]
    x = np.zeros(n) if x0 is None else np.asarray(x0, float).copy()
    y = np.empty(len(t))
    for k in range(len(t)):
        y[k] = (C @ x)[0] + D[0, 0] * u[k] if n else D[0, 0] * u[k]
        if k + 1 < len(t) and n:
            dt = t[k + 1] - t[k]
            if foh:
                aug = np.zeros((n + 2, n + 2))
                aug[:n, :n] = A * dt
                aug[:n, n] = B[:, 0] * dt
                aug[n, n + 1] = dt
                e = linalg.expm(aug)
                x = e[:n, :n] @ x + e[:n, n] * u[k] \
                    + e[:n, n + 1] * (u[k + 1] - u[k]) / dt
            else:
                aug = np.zeros((n + 1, n + 1))
                aug[:n, :n] = A * dt
                aug[:n, n] = B[:, 0] * dt
                e = linalg.expm(aug)
                x = e[:n, :n] @ x + e[:n, n] * u[k]
    return y


def sim_disc(num, den, u):
    num, den = norm_sys(num, den)
    num = np.pad(num, (len(den) - len(num), 0))
    y = np.zeros(len(u))
    for k in range(len(u)):
        acc = sum(num[i] * u[k - i] for i in range(len(num))
                  if k - i >= 0)
        acc -= sum(den[i] * y[k - i] for i in range(1, len(den))
                   if k - i >= 0)
        y[k] = acc / den[0]
    return y


def stepinfo_ref(y, t, yfinal=None, yinit=0.0, st=0.02,
                 rt=(0.1, 0.9)):
    y = np.asarray(y, float)
    t = np.asarray(t, float)
    if yfinal is None:
        yfinal = y[-1]
    gap = yfinal - yinit

    def cross(level):
        sgn = np.sign(gap) if gap != 0 else 1.0
        for k in range(len(y)):
            if sgn * (y[k] - level) >= 0:
                if k == 0:
                    return t[0]
                f = (level - y[k - 1]) / (y[k] - y[k - 1])
                return t[k - 1] + f * (t[k] - t[k - 1])
        return np.nan

    tlo = cross(yinit + rt[0] * gap)
    thi = cross(yinit + rt[1] * gap)
    rise = thi - tlo if np.isfinite(tlo) and np.isfinite(thi) \
        else np.nan
    band = st * abs(gap)
    outside = np.nonzero(np.abs(y - yfinal) > band)[0]
    if len(outside) == 0:
        settle = t[0]
    elif outside[-1] == len(y) - 1:
        settle = np.nan
    else:
        k = outside[-1]
        edge = yfinal + np.sign(y[k] - yfinal) * band
        f = (edge - y[k]) / (y[k + 1] - y[k])
        settle = t[k] + f * (t[k + 1] - t[k])
    dev = y - yinit
    pk = np.argmax(np.abs(dev))
    peak, peakt = abs(dev[pk]), t[pk]
    sgn = np.sign(gap) if gap != 0 else 1.0
    over = max(0.0, 100 * (sgn * dev.max() - abs(gap))
               / abs(gap)) if gap != 0 else 0.0
    under = max(0.0, 100 * (-sgn * dev.min()) / abs(gap)) \
        if gap != 0 else 0.0
    return rise, settle, over, under, peak, peakt, yfinal


def rand_sys(rng, discrete=False, stable=None):
    order = int(rng.integers(0, 5))
    poles = []
    while len(poles) < order:
        if rng.random() < 0.45 and len(poles) + 2 <= order:
            re = rng.uniform(-3, 0.5 if stable is False else -0.1)
            im = rng.uniform(0.3, 4)
            if discrete:
                r = rng.uniform(0.1, 0.95 if stable is not False
                                else 1.4)
                th = rng.uniform(0.2, 2.8)
                poles += [r * np.exp(1j * th), r * np.exp(-1j * th)]
            else:
                poles += [re + 1j * im, re - 1j * im]
        else:
            if discrete:
                poles.append(rng.uniform(
                    -0.95, 0.95) if stable is not False
                    else rng.uniform(-1.5, 1.5))
            else:
                poles.append(rng.uniform(-4, -0.05)
                             if stable is not False
                             else rng.uniform(-4, 2))
    nz = int(rng.integers(0, order + 1)) if order else 0
    zeros = []
    while len(zeros) < nz:
        if rng.random() < 0.4 and len(zeros) + 2 <= nz:
            re, im = rng.uniform(-3, 1), rng.uniform(0.3, 3)
            if discrete:
                r, th = rng.uniform(0.1, 1.2), rng.uniform(0.2, 2.8)
                zeros += [r * np.exp(1j * th), r * np.exp(-1j * th)]
            else:
                zeros += [re + 1j * im, re - 1j * im]
        else:
            zeros.append(rng.uniform(-3, 1.5) if not discrete
                         else rng.uniform(-1.3, 1.3))
    gain = float(rng.uniform(0.2, 8) * rng.choice([-1, 1]))
    den = np.poly(poles).real if poles else np.array([1.0])
    num = gain * (np.poly(zeros).real if zeros else np.array([1.0]))
    return num, den, np.array(poles, complex), \
        np.array(zeros, complex), gain


def sys_src(num, den, ts=0.0):
    if ts > 0:
        return f"tf({fmt(num)},{fmt(den)},{ts:.17g})"
    return f"tf({fmt(num)},{fmt(den)})"


def run_seed(seed):
    rng = np.random.default_rng(seed)
    # ---- continuous systems ----
    for _ in range(46):
        num, den, poles, zeros, gain = rand_sys(rng)
        S = sys_src(num, den)
        check_sys("ctor-tf", f"sys={S};", num, den)
        check("pole-zero", f"x=pole({S});", poles, 1e-6, sort=True)
        check("pole-zero", f"x=zero({S});", zeros, 1e-6, sort=True)
        dc = np.polyval(num, 0) / np.polyval(den, 0) \
            if np.polyval(den, 0) != 0 else np.inf
        check("dcgain-order-stable", f"x=dcgain({S});", [dc], 1e-8)
        check("dcgain-order-stable", f"x=order({S});",
              [len(den) - 1])
        check("dcgain-order-stable", f"x=isstable({S});",
              [bool(np.all(poles.real < 0)) if len(poles) else True])
        w = np.sort(rng.uniform(0, 20, 5))
        h = resp(num, den, w)
        check("bode-nyquist-nichols-sigma",
              f"[m,p,ww]=bode({S},{fmt(w)}); x=[m' p'];",
              np.r_[np.abs(h),
                    np.degrees(np.unwrap(np.angle(h)))], 1e-8)
        check("bode-nyquist-nichols-sigma",
              f"[re,im,ww]=nyquist({S},{fmt(w)}); x=[re' im'];",
              np.r_[h.real, h.imag], 1e-8)
        check("bode-nyquist-nichols-sigma",
              f"[m,p,ww]=nichols({S},{fmt(w)}); x=[m' p'];",
              np.r_[20 * np.log10(np.abs(h)),
                    np.degrees(np.unwrap(np.angle(h)))], 1e-8)
        check("freqresp-evalfr",
              f"x=freqresp({S},{fmt(w)});", h, 1e-8)
        s0 = complex(rng.normal(), rng.normal())
        check("freqresp-evalfr",
              f"x=evalfr({S},{fmt([s0])});",
              [np.polyval(num, s0) / np.polyval(den, s0)], 1e-8)
        gm, pm, wcg, wcp = margin_ref(num, den)
        if dc < 0:
            check("margin-cont",
                  f"[a,b,c,d]=margin({S}); x=[a c d];",
                  [gm, wcg, wcp], 2e-3)
        else:
            check("margin-cont",
                  f"[a,b,c,d]=margin({S}); x=[a b c d];",
                  [gm, pm, wcg, wcp], 2e-3)
        t = np.sort(rng.uniform(0, 6, 6))
        t[0] = 0.0
        check("step-impulse-cont",
              f"[y,tt]=step({S},{fmt(t)}); x=y';",
              sim_cont(num, den, np.ones_like(t), t), 1e-8)
        if len(num) < len(den):
            A, B, C, D = ss_of(num, den)
            yi = [float(C @ linalg.expm(A * tk) @ B) if len(A)
                  else 0.0 for tk in t]
            check("step-impulse-cont",
                  f"[y,tt]=impulse({S},{fmt(t)}); x=y';", yi, 1e-8)
        u = rng.normal(size=len(t))
        check("lsim-cont",
              f"[y,tt]=lsim({S},{fmt(u)},{fmt(t)}); x=y';",
              sim_cont(num, den, u, t, foh=True), 1e-8)
        # interconnections with a second system / gain
        num2, den2, *_ = rand_sys(rng)
        S2 = sys_src(num2, den2)
        check_sys("series-parallel-feedback",
                  f"sys=series({S},{S2});",
                  np.polymul(num, num2), np.polymul(den, den2))
        check_sys("series-parallel-feedback",
                  f"sys=parallel({S},{S2});",
                  np.polyadd(np.polymul(num, den2),
                             np.polymul(num2, den)),
                  np.polymul(den, den2))
        check_sys("series-parallel-feedback",
                  f"sys=feedback({S},{S2});",
                  np.polymul(num, den2),
                  np.polyadd(np.polymul(den, den2),
                             np.polymul(num, num2)))
        check_sys("series-parallel-feedback",
                  f"sys=feedback({S},{S2},1);",
                  np.polymul(num, den2),
                  np.polyadd(np.polymul(den, den2),
                             -np.polymul(num, num2)))
        k = float(rng.uniform(-3, 3))
        check_sys("series-parallel-feedback",
                  f"sys=feedback({S},{k:.17g});", num,
                  np.polyadd(den, k * np.pad(
                      num, (len(den) - len(num), 0))))
        # c2d
        ts = float(rng.choice([0.01, 0.05, 0.1, 0.25]))
        for meth, sm in [("zoh", "zoh"), ("foh", "foh"),
                         ("impulse", "impulse"),
                         ("tustin", "bilinear")]:
            if meth == "impulse" and len(num) >= len(den):
                continue
            dn, dd, _ = signal.cont2discrete((num, den), ts,
                                             method=sm)
            check_sys("c2d", f"sys=c2d({S},{ts},'{meth}');",
                      dn.ravel(), dd.ravel(), ts, 1e-7)
        wp = float(rng.uniform(0.5, 5))
        # prewarp: s = c (z-1)/(z+1), c = wp/tan(wp ts/2)
        c = wp / np.tan(wp * ts / 2)
        dn, dd = bilinear_sub(num, den, c)
        check_sys("c2d-prewarp-matched",
                  f"sys=c2d({S},{ts},'prewarp',{wp:.17g});",
                  dn, dd, ts, 1e-7)
        dn, dd = matched_ref(num, den, poles, zeros, gain, ts)
        check_sys("c2d-prewarp-matched",
                  f"sys=c2d({S},{ts},'matched');", dn, dd, ts, 1e-7)
        # damp / bandwidth / peak / norms (stable only for some)
        if len(poles):
            wn = np.abs(poles)
            zeta = -poles.real / wn
            check("damp-cont",
                  f"[a,b,p]=damp({S}); x=[a' b'];",
                  np.r_[np.sort(wn),
                        zeta[np.argsort(wn)]], 1e-8)
        if np.all(poles.real < 0) and abs(dc) > 1e-9 \
                and np.isfinite(dc):
            bw = bandwidth_ref(num, den, 0.0)
            check("sysbandwidth", f"x=sysbandwidth({S});", [bw],
                  2e-3)
            check("bandwidth-overload", f"x=bandwidth({S});",
                  [bw], 2e-3)
        if np.all(poles.real < 0):
            gpk, fpk = peak_ref(num, den, 0.0)
            if len(num) == len(den) and \
                    abs(num[0] / den[0]) >= gpk * (1 - 1e-9):
                gpk, fpk = abs(num[0] / den[0]), np.inf
            check("getPeakGain",
                  f"[g,f]=getPeakGain({S}); x=[g f];",
                  [gpk, fpk], 2e-3)
            check("norm-sys", f"x=norm({S},inf);", [gpk],
                  2e-3)
            if len(num) < len(den):
                A, B, C, D = ss_of(num, den)
                Wc = linalg.solve_continuous_lyapunov(
                    A, -B @ B.T)
                h2 = np.sqrt(max(0.0, float(C @ Wc @ C.T)))
                check("norm-sys", f"x=norm({S},2);",
                      [h2], 1e-7)
                Wo = linalg.solve_continuous_lyapunov(
                    A.T, -C.T @ C)
                hsv = np.sqrt(np.sort(np.linalg.eigvals(
                    Wc @ Wo).real)[::-1])
                check("hsvd",
                      f"x=hsvd(ss({fmt(A)},{fmt(B)},{fmt(C)},"
                      f"{fmt(D)}));", hsv, 1e-7)
                check("hankelsv",
                      f"x=hankelsv(ss({fmt(A)},{fmt(B)},{fmt(C)},"
                      f"{fmt(D)}));", hsv, 1e-7)
                check("gram-sys",
                      f"x=gram(ss({fmt(A)},{fmt(B)},{fmt(C)},"
                      f"{fmt(D)}),'c');", Wc, 1e-7)
                check("gram-sys",
                      f"x=gram(ss({fmt(A)},{fmt(B)},{fmt(C)},"
                      f"{fmt(D)}),'o');", Wo, 1e-7)
        # minreal with a planted cancellation
        r0 = float(rng.uniform(-3, -0.2))
        check_sys("minreal",
                  f"sys=minreal({sys_src(np.polymul(num,[1,-r0]), np.polymul(den,[1,-r0]))});",
                  num, den, 0.0, 1e-6)
        # zpk / ss construction + data roundtrips
        if len(poles) and np.all(np.abs(poles.imag) < 1e-12) \
                and np.all(np.abs(zeros.imag) < 1e-12):
            check_sys("ctor-zpk-ss-pid",
                      f"sys=zpk({fmt(zeros.real)},{fmt(poles.real)},"
                      f"{gain:.17g});", num, den, 0.0, 1e-8)
        A, B, C, D = ss_of(num, den)
        if len(A):
            check_sys("ctor-zpk-ss-pid",
                      f"sys=tf(ss({fmt(A)},{fmt(B)},{fmt(C)},"
                      f"{fmt(D)}));", num, den, 0.0, 1e-7)
            check("data-roundtrip",
                  f"[a,b,c,d]=ssdata({S}); x=[a(:)' b' c d];",
                  np.r_[A.ravel(order="F"), B.ravel(), C.ravel(),
                        D.ravel()], 1e-7)
        check("data-roundtrip",
              f"[n,d]=tfdata({S},'v'); x=[n d];",
              np.r_[strip(num), strip(den)], 1e-9)
        check("data-roundtrip",
              f"[z,p,k]=zpkdata({S},'v'); x=z';",
              zeros, 1e-6, sort=True)
        check("data-roundtrip",
              f"[z,p,k]=zpkdata({S},'v'); x=p';",
              poles, 1e-6, sort=True)
        check("data-roundtrip",
              f"[z,p,k]=zpkdata({S},'v'); x=k;", [gain], 1e-9)
        # operator arithmetic
        check_sys("sys-operators", f"sys={S}*{S2};",
                  np.polymul(num, num2), np.polymul(den, den2))
        check_sys("sys-operators", f"sys={S}+{S2};",
                  np.polyadd(np.polymul(num, den2),
                             np.polymul(num2, den)),
                  np.polymul(den, den2))
        check_sys("sys-operators", f"sys=-{S};", -num, den)
        check_sys("sys-operators", f"sys=2.5*{S};", 2.5 * num, den)
        if len(num) == len(den):
            check_sys("sys-operators", f"sys=inv({S});", den, num)
            check_sys("sys-operators", f"sys={S}^-1;", den, num)

    # ---- discrete systems ----
    for _ in range(30):
        num, den, poles, zeros, gain = rand_sys(rng, discrete=True)
        ts = float(rng.choice([0.01, 0.05, 0.1, 0.2]))
        S = sys_src(num, den, ts)
        check_sys("ctor-tf", f"sys={S};", num, den, ts)
        dc = np.polyval(num, 1) / np.polyval(den, 1)
        check("dcgain-order-stable", f"x=dcgain({S});", [dc], 1e-8)
        check("dcgain-order-stable", f"x=isstable({S});",
              [bool(np.all(np.abs(poles) < 1)) if len(poles)
               else True])
        check("dcgain-order-stable", f"x=isdt({S});", [True])
        w = np.sort(rng.uniform(0, np.pi / ts, 5))
        h = resp(num, den, w, ts)
        check("bode-disc",
              f"[m,p,ww]=bode({S},{fmt(w)}); x=[m' p'];",
              np.r_[np.abs(h),
                    np.degrees(np.unwrap(np.angle(h)))], 1e-8)
        check("nyquist-disc",
              f"[re,im,ww]=nyquist({S},{fmt(w)}); x=[re' im'];",
              np.r_[h.real, h.imag], 1e-8)
        check("freqresp-evalfr", f"x=freqresp({S},{fmt(w)});",
              h, 1e-8)
        gm, pm, wcg, wcp = margin_ref(num, den, ts)
        if dc < 0:
            check("margin-disc",
                  f"[a,b,c,d]=margin({S}); x=[a c d];",
                  [gm, wcg, wcp], 2e-3)
        else:
            check("margin-disc",
                  f"[a,b,c,d]=margin({S}); x=[a b c d];",
                  [gm, pm, wcg, wcp], 2e-3)
        kk = np.arange(8)
        t = kk * ts
        check("step-impulse-disc",
              f"[y,tt]=step({S},{fmt(t)}); x=y';",
              sim_disc(num, den, np.ones(8)), 1e-8)
        u = np.zeros(8)
        u[0] = 1.0 / ts
        check("step-impulse-disc",
              f"[y,tt]=impulse({S},{fmt(t)}); x=y';",
              sim_disc(num, den, u), 1e-8)
        u = rng.normal(size=8)
        check("lsim-disc",
              f"[y,tt]=lsim({S},{fmt(u)},{fmt(t)}); x=y';",
              sim_disc(num, den, u), 1e-8)
        if len(poles):
            s = np.log(poles.astype(complex)) / ts
            wn, zeta = np.abs(s), -s.real / np.abs(s)
            check("damp-disc", f"[a,b,p]=damp({S}); x=[a' b'];",
                  np.r_[np.sort(wn), zeta[np.argsort(wn)]], 1e-8)
        if np.all(np.abs(poles) < 1) and abs(dc) > 1e-9:
            check("sysbandwidth", f"x=sysbandwidth({S});",
                  [bandwidth_ref(num, den, ts)], 2e-3)
        # d2c tustin inverse + d2d
        cn, cd = bilinear_sub(num, den, 2.0 / ts, inverse=True)
        check_sys("d2c-d2d", f"sys=d2c({S},'tustin');", cn, cd,
                  0.0, 1e-7)
        ts2 = ts / 2
        # d2d via zoh-equivalent resample: use ss log/exp
        A, B, C, D = ss_of(num, den)
        if len(A) and np.all(np.abs(poles) > 1e-9):
            Ac = linalg.logm(A) / ts
            if np.all(np.abs(Ac.imag) < 1e-8):
                Ac = Ac.real
                aug = np.zeros((len(A) + 1, len(A) + 1))
                aug[:len(A), :len(A)] = Ac * ts
                aug[:len(A), len(A)] = (np.linalg.solve(
                    A - np.eye(len(A)), B[:, 0])) * 1.0
                # Bc from Ad,Bd: Bd = Ac^-1 (Ad-I) Bc
                Bc = np.linalg.solve(
                    np.linalg.solve(Ac, A - np.eye(len(A))), B)
                Ad2 = linalg.expm(Ac * ts2)
                Bd2 = np.linalg.solve(Ac, Ad2 - np.eye(len(A))) @ Bc
                dn, dd = signal.ss2tf(Ad2, Bd2, C, D)
                check_sys("d2c-d2d", f"sys=d2d({S},{ts2});",
                          dn.ravel(), dd.ravel(), ts2, 1e-6)

    # ---- pid / pidstd ----
    for _ in range(24):
        kp, ki, kd = rng.uniform(-3, 5, 3)
        tf_ = float(rng.uniform(0, 1))
        if tf_ > 0:
            num = [kd + kp * tf_, kp + ki * tf_, ki]
            den = [tf_, 1, 0]
        else:
            num, den = [kd, kp, ki], [1, 0]
        check_sys("ctor-zpk-ss-pid",
                  f"sys=pid({kp:.17g},{ki:.17g},{kd:.17g},"
                  f"{tf_:.17g});", num, den)
        check("piddata-pidstd",
              f"[a,b,c,d,e]=piddata(pid({kp:.17g},{ki:.17g},"
              f"{kd:.17g},{tf_:.17g})); x=[a b c d e];",
              [kp, ki, kd, tf_, 0.0], 1e-9)
        ti = float(rng.uniform(0.2, 5))
        td = float(rng.uniform(0, 2))
        nn = float(rng.uniform(2, 50))
        # C = kp(1 + 1/(ti s) + td s/((td/nn)s+1))
        if td > 0:
            num = kp * np.array([td * (1 + 1 / nn) + td / (nn * ti),
                                 1 + td / ti + 1 / nn, 1 / ti])
            # derive exactly by polynomial algebra instead:
            a1 = np.array([td / nn, 1.0])          # filter den
            num = kp * np.polyadd(
                np.polymul(np.array([1.0, 0.0]), a1),
                np.polyadd(np.polymul(np.array([1 / ti]), a1),
                           np.array([td, 0.0, 0.0])))
            den = np.polymul(np.array([1.0, 0.0]), a1)
        else:
            num = kp * np.array([1.0, 1 / ti])
            den = np.array([1.0, 0.0])
        check_sys("piddata-pidstd",
                  f"sys=pidstd({kp:.17g},{ti:.17g},{td:.17g},"
                  f"{nn:.17g});", num, den, 0.0, 1e-9)
        check("piddata-pidstd",
              f"[a,b,c,d,e]=pidstddata(pidstd({kp:.17g},"
              f"{ti:.17g},{td:.17g},{nn:.17g})); x=[a b c d e];",
              [kp, ti, td, nn, 0.0], 1e-9)
        if ki != 0 and kp != 0 and tf_ > 0:
            check("piddata-pidstd",
                  f"[a,b,c,d,e]=pidstddata(pid({kp:.17g},"
                  f"{ki:.17g},{kd:.17g},{tf_:.17g}));"
                  f" x=[a b c d e];",
                  [kp, kp / ki, kd / kp, (kd / kp) / tf_, 0.0],
                  1e-9)

    # ---- stepinfo / lsiminfo on data ----
    for _ in range(40):
        t = np.linspace(0, rng.uniform(2, 10), int(rng.integers(8, 40)))
        wn, zeta = rng.uniform(0.5, 4), rng.uniform(0.05, 1.5)
        wd = wn * np.sqrt(abs(1 - zeta ** 2))
        if zeta < 1:
            y = 1 - np.exp(-zeta * wn * t) * (
                np.cos(wd * t) + zeta * wn / wd * np.sin(wd * t))
        else:
            y = 1 - np.exp(-wn * t) * (1 + wn * t)
        y = y * rng.uniform(0.5, 3) + rng.normal(0, 0.001, len(t))
        ref = stepinfo_ref(y, t)
        check("stepinfo-data",
              f"s=stepinfo({fmt(y)},{fmt(t)}); x=[s.RiseTime "
              f"s.SettlingTime s.Overshoot s.Undershoot s.Peak "
              f"s.PeakTime s.SteadyState];", ref, 1e-7)
        yf = float(y[-1] * rng.uniform(0.9, 1.1))
        ref = stepinfo_ref(y, t, yfinal=yf)
        check("stepinfo-forms",
              f"s=stepinfo({fmt(y)},{fmt(t)},{yf:.17g});"
              f" x=[s.RiseTime s.SettlingTime s.Overshoot];",
              ref[:3], 1e-7)
        ref = stepinfo_ref(y, t, st=0.05, rt=(0.05, 0.95))
        check("stepinfo-forms",
              f"s=stepinfo({fmt(y)},{fmt(t)},'SettlingTimeThreshold',"
              f"0.05,'RiseTimeLimits',[0.05 0.95]);"
              f" x=[s.RiseTime s.SettlingTime];",
              [ref[0], ref[1]], 1e-7)
        check("lsiminfo",
              f"s=lsiminfo({fmt(y)},{fmt(t)}); x=[s.SettlingTime "
              f"s.Min s.MinTime s.Max s.MaxTime];",
              [stepinfo_ref(y, t)[1], y.min(), t[np.argmin(y)],
               y.max(), t[np.argmax(y)]], 1e-7)

    # ---- design: lqr/place/acker/ctrb/obsv ----
    for _ in range(24):
        n = int(rng.integers(1, 4))
        A = rng.normal(size=(n, n)) - np.eye(n)
        B = rng.normal(size=(n, 1))
        C = rng.normal(size=(1, n))
        Q = np.eye(n) * rng.uniform(0.5, 3)
        R = np.array([[rng.uniform(0.3, 3)]])
        P = linalg.solve_continuous_are(A, B, Q, R)
        K = np.linalg.solve(R, B.T @ P)
        check("design-lqr-place",
              f"[K,S,e]=lqr({fmt(A)},{fmt(B)},{fmt(Q)},{fmt(R)});"
              f" x=K;", K, 1e-7)
        check("design-lqr-place",
              f"x=ctrb({fmt(A)},{fmt(B)});",
              np.hstack([np.linalg.matrix_power(A, i) @ B
                         for i in range(n)]), 1e-9)
        check("design-lqr-place",
              f"x=obsv({fmt(A)},{fmt(C)});",
              np.vstack([C @ np.linalg.matrix_power(A, i)
                         for i in range(n)]), 1e-9)
        poles_w = -rng.uniform(0.5, 5, n)
        if n > 1 and rng.random() < 0.5:
            poles_w = poles_w.astype(complex)
            poles_w[0] = -1 + 2j
            poles_w[1] = -1 - 2j
        try:
            Kref = signal.place_poles(A, B, poles_w).gain_matrix
        except Exception:
            continue
        check("design-lqr-place",
              f"x=place({fmt(A)},{fmt(B)},{fmt(np.atleast_2d(poles_w))});",
              Kref, 1e-6)
        if n <= 3:
            check("design-lqr-place",
                  f"x=acker({fmt(A)},{fmt(B)},"
                  f"{fmt(np.atleast_2d(poles_w))});", Kref, 1e-6)
        # sys forms
        check("design-sys-forms",
              f"x=lqr(ss({fmt(A)},{fmt(B)},{fmt(C)},0),"
              f"{fmt(Q)},{fmt(R)});", K, 1e-7)

    # ---- gensig / chirp / square / sawtooth ----
    for _ in range(16):
        per, dur, ts = rng.uniform(0.5, 4), rng.uniform(2, 8), 0.25
        t = np.arange(0, dur + 1e-9, ts)
        check("gensig-waveforms",
              f"[u,tt]=gensig('sin',{per:.17g},{dur:.17g},{ts});"
              f" x=u';", np.sin(2 * np.pi * t / per), 1e-9)
        check("gensig-waveforms",
              f"[u,tt]=gensig('square',{per:.17g},{dur:.17g},{ts});"
              f" x=u';",
              np.sign(np.round(np.sin(2 * np.pi * t / per), 9)),
              1e-9)
        check("gensig-waveforms",
              f"[u,tt]=gensig('pulse',{per:.17g},{dur:.17g},{ts});"
              f" x=u';",
              np.where(np.mod(t, per) < ts, 1.0, 0.0), 1e-9)
        tt = np.sort(rng.uniform(0, 5, 6))
        f0, f1, t1 = rng.uniform(0, 5), rng.uniform(5, 20), 5.0
        phase = 2 * np.pi * (f0 * tt + (f1 - f0) / (2 * t1)
                             * tt ** 2)
        check("gensig-waveforms",
              f"x=chirp({fmt(tt)},{f0:.17g},{t1},{f1:.17g});",
              np.cos(phase), 1e-9)
        check("gensig-waveforms", f"x=square({fmt(tt)});",
              np.where(np.mod(tt, 2 * np.pi) < np.pi, 1.0, -1.0),
              1e-9)
        check("gensig-waveforms", f"x=sawtooth({fmt(tt)});",
              2 * np.mod(tt / (2 * np.pi), 1.0) - 1, 1e-9)

    # ---- documented constructor / call forms ----
    forms = [
        ("ctor-forms", "sys=tf('s');", [1, 0], [1], 0.0),
        ("ctor-forms", "sys=tf('z',0.1);", [1, 0], [1], 0.1),
        ("ctor-forms", "sys=tf([1 0],1);", [1, 0], [1], 0.0),
        ("ctor-forms", "sys=tf(1,[1 1],-1);", [1], [1, 1], -1.0),
        ("ctor-forms", "sys=zpk([],[],3);", [3], [1], 0.0),
        ("ctor-forms", "sys=ss([],[],[],3);", [3], [1], 0.0),
        ("ctor-forms", "sys=tf(1,[1 1],'InputDelay',2);",
         [1], [1, 1], 0.0),
    ]
    for cls, src, num, den, ts in forms:
        check_sys(cls, src, num, den, ts)
    check("ctor-forms", "x=hasdelay(tf(1,[1 1],'InputDelay',2));",
          [True])
    check("ctor-forms", "x=totaldelay(tf(1,[1 1],'InputDelay',2));",
          [2.0])
    check("ctor-forms", "x=hasdelay(tf(1,[1 1]));", [False])
    check("ctor-forms", "x=totaldelay(tf(1,[1 1]));", [0.0])
    check("ctor-forms", "x=tf([1+1i],[1 1]).Numerator;",
          [1 + 1j], 1e-9)
    # step/impulse Tfinal + options + state output
    tref = None
    try:
        env = run("[y,t]=step(tf(1,[1 1]),5); x=[t(end) y(end)];")
        got = np.asarray(env["x"], float).ravel()
        record("step-forms",
               abs(got[0] - 5) < 1e-9
               and abs(got[1] - (1 - np.exp(-5))) < 1e-6,
               f"step Tfinal -> {got}")
    except Exception as e:
        record("step-forms", False, f"step Tfinal -> {e}")
    check("step-forms",
          "[y,t]=step(tf(1,[1 1]),[0 1],"
          "stepDataOptions('StepAmplitude',2)); x=y';",
          [0, 2 * (1 - np.exp(-1))], 1e-9)
    check("step-forms",
          "[y,t,xs]=step(ss(-1,1,1,0),[0 1]); x=xs';",
          [0, 1 - np.exp(-1)], 1e-9)
    check("step-forms",
          "s=stepinfo(tf(1,[1 1]),'SettlingTimeThreshold',0.05);"
          " x=s.SettlingTime;", [-np.log(0.05)], 0.02)
    # margin from bode data
    w = np.logspace(-2, 2, 200)
    h = resp([10], [1, 3, 3, 1], w)
    gm, pm, wcg, wcp = margin_ref([10], [1, 3, 3, 1])
    check("margin-data-form",
          f"[a,b,c,d]=margin({fmt(np.abs(h))},"
          f"{fmt(np.degrees(np.unwrap(np.angle(h))))},"
          f"{fmt(w)}); x=[a b c d];", [gm, pm, wcg, wcp], 0.02)
    # get/set, ss2ss, dss, connect
    check("get-set-ss2ss-dss", "x=get(tf(1,[1 1],0.1),'Ts');",
          [0.1])
    check_sys("get-set-ss2ss-dss",
              "sys=set(tf(1,[1 1]),'Ts',0.1);", [1], [1, 1], 0.1)
    A = np.array([[-1.0, 1.0], [0.0, -2.0]])
    B = np.array([[1.0], [1.0]])
    C = np.array([[1.0, 0.0]])
    T = np.array([[1.0, 1.0], [0.0, 1.0]])
    check("get-set-ss2ss-dss",
          f"sys=ss2ss(ss({fmt(A)},{fmt(B)},{fmt(C)},0),{fmt(T)});"
          f" x=[sys.A(:)' sys.B' sys.C];",
          np.r_[(T @ A @ np.linalg.inv(T)).ravel(order="F"),
                (T @ B).ravel(), (C @ np.linalg.inv(T)).ravel()],
          1e-9)
    check_sys("get-set-ss2ss-dss",
              "sys=dss(-2,2,1,0,2);", [1], [1, 1], 0.0)
    check("connect-missing",
          "sys=connect(tf(1,[1 1]),1,1); x=dcgain(sys);", [1.0])
    # c2dOptions / stepDataOptions objects accepted by c2d/step
    check_sys("options-objects",
              "sys=c2d(tf(1,[1 1]),0.1,"
              "c2dOptions('Method','tustin'));",
              *bilinear_sub([1], [1, 1], 20.0), 0.1, 1e-9)

    # ---- error contract ----
    errs = [
        "x=tf([1 NaN],[1 1]);", "x=tf([1 Inf],[1 1]);",
        "x=tf(1,[0 0]);", "x=tf([],[]);", "x=tf(1,[]);",
        "x=tf([1 2;3 4],[1 1]);", "x=tf(1,[1 1],-2);",
        "x=c2d(tf(1,[1 1]),-0.1);", "x=c2d(tf(1,[1 1],0.1),0.1);",
        "x=d2c(tf(1,[1 1]));",
        "x=series(tf(1,[1 1]),tf(1,[1 -0.5],0.1));",
        "[y,t]=step(tf(1,[1 1]),[2 1]);",
        "[y,t]=step(tf(1,[1 1]),[0 NaN]);",
        "[y,t]=lsim(tf(1,[1 1]),[1 1 1],[0 1]);",
        "[m,p,w]=bode(tf(1,[1 1]),[-1 1]);",
        "x=pid(1,2,3,-0.5);", "x=zpk([1],[1 1],'x');",
        "x=ss([1 2],[1],[1],0);", "x=margin(tf(1,[1 1]),[1 2]);",
        "x=stepinfo([1 2],[0]);", "x=gensig('bogus',1,2,0.1);",
        "x=place([-1 1;0 -2],[1;1],[-3]);",
        "x=lqr(-1,1,-1,1);",
    ]
    for src in errs:
        check_err("error-contract", src)


def bilinear_sub(num, den, c, inverse=False):
    """Substitute s=c(z-1)/(z+1) (or inverse z=(1+s/c')/(1-s/c')
    with c=2/Ts) into num/den by polynomial algebra."""
    num = np.asarray(num, float)
    den = np.asarray(den, float)
    n = max(len(num), len(den)) - 1

    def subst(p):
        p = np.pad(p, (n + 1 - len(p), 0))
        out = np.zeros(n + 1)
        for i, coef in enumerate(p):
            power = n - i
            if inverse:
                # z^power = ((c+s)/(c-s))^power ; common den
                # (c-s)^n: term coef (c+s)^power (c-s)^(n-power)
                term = np.polymul(
                    np.poly1d([1.0, c]) ** power
                    if power else np.poly1d([1.0]),
                    np.poly1d([-1.0, c]) ** (n - power)
                    if n - power else np.poly1d([1.0]))
            else:
                term = np.polymul(
                    np.poly1d([c, -c]) ** power
                    if power else np.poly1d([1.0]),
                    np.poly1d([1.0, 1.0]) ** (n - power)
                    if n - power else np.poly1d([1.0]))
            out = np.polyadd(out, coef * np.asarray(term))
        return out
    return subst(num), subst(den)


def matched_ref(num, den, poles, zeros, gain, ts):
    zp = np.exp(poles * ts)
    zz = list(np.exp(zeros * ts))
    rel = len(poles) - len(zeros)
    zz += [-1.0] * rel
    dn = np.poly(zz).real if zz else np.array([1.0])
    dd = np.poly(zp).real if len(zp) else np.array([1.0])
    # gain match at DC (z=1) unless integrator
    if abs(np.polyval(den, 0)) > 1e-12 and \
            abs(np.polyval(dd, 1)) > 1e-12:
        k = (np.polyval(num, 0) / np.polyval(den, 0)) \
            / (np.polyval(dn, 1) / np.polyval(dd, 1))
    else:
        k = gain
    return k * dn, dd


def bandwidth_ref(num, den, ts):
    dc = abs(resp(num, den, [0.0], ts)[0])
    target = dc / np.sqrt(2)
    hi = np.pi / ts if ts > 0 else 1e6
    w = np.linspace(1e-9, hi, 20001) if ts > 0 \
        else np.logspace(-6, 6, 40001)
    mag = np.abs(resp(num, den, w, ts))
    below = np.nonzero(mag < target)[0]
    if len(below) == 0:
        return np.inf
    if below[0] == 0:
        return np.nan
    k = below[0]
    a, b = w[k - 1], w[k]
    for _ in range(80):
        m = np.sqrt(a * b) if ts == 0 else 0.5 * (a + b)
        if abs(resp(num, den, [m], ts)[0]) > target:
            a = m
        else:
            b = m
    return np.sqrt(a * b) if ts == 0 else 0.5 * (a + b)


def peak_ref(num, den, ts):
    w = np.logspace(-6, 6, 60001)
    mag = np.abs(resp(num, den, w, ts))
    k = int(np.argmax(mag))
    if k == 0:
        return float(mag[0]), 0.0
    a, b = w[k - 1], w[min(k + 1, len(w) - 1)]
    for _ in range(100):
        m1 = a + 0.382 * (b - a)
        m2 = a + 0.618 * (b - a)
        if abs(resp(num, den, [m1], ts)[0]) \
                < abs(resp(num, den, [m2], ts)[0]):
            a = m1
        else:
            b = m2
    f = 0.5 * (a + b)
    return float(abs(resp(num, den, [f], ts)[0])), float(f)


def main():
    seeds = [int(s) for s in sys.argv[1:]] or [246246, 2718, 42]
    for s in seeds:
        run_seed(s)
    tot, miss = sum(TALLY.values()), sum(MISS.values())
    for cls in sorted(TALLY):
        print(f"{cls:32s} {MISS[cls]:5d}/{TALLY[cls]:5d}")
        for ex in EXAMPLES[cls]:
            print(f"    {ex[:220]}")
    print(f"TOTAL {miss}/{tot} mismatches, seeds {seeds}")


if __name__ == "__main__":
    main()
