#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 250 Lane 2 scratch: signal family differential fuzz.

References: independent Welch/periodogram encoding (Hamming
periodic, datawrap folding, onesided doubling, psd/power
scales), scipy.signal.hilbert, polynomial lstsq (detrend),
moving-window definitions (smoothdata/isoutlier), documented
MathWorks contract for forms/defaults (pages read 2026-12-24:
envelope mean removal + [upper,lower] + fl/methods + matrix
columns; hilbert(x,n) + matrix + complex imag ignored; cpsd
Hamming/8 segments/rad-sample/f-vector/freqrange/matrix;
periodogram/pwelch f-vector two-sided + datawrap + reassigned).
"""
import collections
import math
import sys

import numpy as np
from scipy import signal, stats

import mr

CATS = collections.Counter()
BAD = collections.Counter()
EXAMPLES = {}


def lit(v):
    v = np.asarray(v)
    if v.ndim == 2:
        return "[" + ";".join(
            " ".join(lit1(z) for z in row) for row in v) + "]"
    return "[" + " ".join(lit1(z) for z in v.ravel()) + "]"


def lit1(z):
    if isinstance(z, (bool, np.bool_)):
        return "true" if z else "false"
    if np.iscomplexobj(z) or isinstance(z, complex):
        return f"({z.real:.17g}+{z.imag:.17g}i)"
    if np.isnan(z):
        return "NaN"
    if np.isinf(z):
        return "Inf" if z > 0 else "-Inf"
    return f"{float(z):.17g}"


def run(src):
    return mr.run_source(src).env


def check(cat, src, expected, var="x", tol=1e-8):
    CATS[cat] += 1
    try:
        got = np.asarray(run(src)[var])
    except Exception as exc:  # noqa: BLE001
        BAD[cat] += 1
        EXAMPLES.setdefault(cat, (src, "expected array",
                                  f"ERROR {exc}"))
        return
    exp = np.asarray(expected)
    ok = got.shape == exp.shape and np.allclose(
        got.astype(complex), exp.astype(complex),
        rtol=tol, atol=tol * max(1.0, float(np.max(np.abs(exp)))
                                 if exp.size else 1.0),
        equal_nan=True)
    if not ok:
        BAD[cat] += 1
        if cat not in EXAMPLES:
            EXAMPLES[cat] = (
                src,
                f"shape {exp.shape} first {exp.ravel()[:4]}",
                f"shape {got.shape} first {got.ravel()[:4]}")


def check_err(cat, src):
    CATS[cat] += 1
    try:
        run(src)
    except Exception:  # noqa: BLE001
        return
    BAD[cat] += 1
    EXAMPLES.setdefault(cat, (src, "error", "no error"))


def check_form(cat, src):
    """Documented form must at least run and return x."""
    CATS[cat] += 1
    try:
        run(src)
    except Exception as exc:  # noqa: BLE001
        BAD[cat] += 1
        EXAMPLES.setdefault(cat, (src, "runs", f"ERROR {exc}"))


# ---------- independent spectral reference ----------
def hamming_periodic(m):
    return 0.54 - 0.46 * np.cos(2 * np.pi * np.arange(m) / m)


def seg_dft(x, win, noverlap, nfft):
    """Windowed DFT of segments; datawrap folding if nfft < m."""
    m = len(win)
    starts = list(range(0, len(x) - m + 1, m - noverlap)) or [0]
    out = []
    for s in starts:
        seg = x[s:s + m] * win
        if nfft < m:
            folded = np.zeros(nfft, dtype=complex)
            np.add.at(folded, np.arange(m) % nfft, seg)
            out.append(np.fft.fft(folded))
        else:
            out.append(np.fft.fft(seg, n=nfft))
    return np.array(out).T  # nfft x nseg


def shape_psd(spec, win, fs_eff, power=False, mode="one"):
    scale = 1.0 / np.sum(win) ** 2 if power else \
        1.0 / (fs_eff * np.sum(win ** 2))
    nfft = spec.shape[0]
    if mode == "one":
        rows = nfft // 2 + 1
        p = np.abs(spec[:rows]) ** 2 * scale
        if rows > 2:
            p[1:-1] *= 2
        elif rows == 2 and nfft % 2 == 1:
            p[1] *= 2
        f = np.arange(rows) / nfft * fs_eff
        return p.mean(axis=1), f
    p = (np.abs(spec) ** 2 * scale).mean(axis=1)
    f = np.arange(nfft) / nfft * fs_eff
    if mode == "centered":
        p = np.fft.fftshift(p)
        f = (np.arange(nfft) - nfft // 2) / nfft * fs_eff \
            if nfft % 2 == 0 else \
            (np.arange(nfft) - (nfft - 1) // 2) / nfft * fs_eff
    return p, f


def welch_ref(x, win, noverlap, nfft, fs, power=False,
              mode="one"):
    fs_eff = fs if fs is not None else 2 * np.pi
    spec = seg_dft(np.asarray(x, dtype=complex), win, noverlap,
                   nfft)
    return shape_psd(spec, win, fs_eff, power, mode)


def cross_ref(x, y, win, noverlap, nfft, fs, mode="one",
              coh=False):
    fs_eff = fs if fs is not None else 2 * np.pi
    sx = seg_dft(np.asarray(x, complex), win, noverlap, nfft)
    sy = seg_dft(np.asarray(y, complex), win, noverlap, nfft)
    scale = 1.0 / (fs_eff * np.sum(win ** 2))
    pxy = (np.conj(sx) * sy).mean(axis=1) * scale
    if coh:
        pxx = (np.abs(sx) ** 2).mean(axis=1)
        pyy = (np.abs(sy) ** 2).mean(axis=1)
        pxy = np.abs(pxy) ** 2 / (pxx * pyy * scale ** 2)
        pxy = np.real(pxy)
    if mode == "one":
        rows = nfft // 2 + 1
        p = pxy[:rows].copy()
        if not coh:
            if rows > 2:
                p[1:-1] *= 2
            elif rows == 2 and nfft % 2 == 1:
                p[1] *= 2
        return p, np.arange(rows) / nfft * fs_eff
    f = np.arange(nfft) / nfft * fs_eff
    if mode == "centered":
        return np.fft.fftshift(pxy), \
            (np.arange(nfft) - nfft // 2) / nfft * fs_eff
    return pxy, f


def default_seg(n):
    m = max(1, int(2 * n / 9))
    return hamming_periodic(m), m // 2


def default_nfft(m):
    return max(256, 1 << int(np.ceil(np.log2(max(m, 1)))))


def quantile_matlab(v, p):
    # MathWorks plotting positions: sorted k at (k-0.5)/n
    xs = np.sort(np.asarray(v, float))
    pos = np.clip(np.asarray(p, float) * len(xs) - 0.5,
                  0, len(xs) - 1)
    lo = np.floor(pos).astype(int)
    hi = np.minimum(lo + 1, len(xs) - 1)
    return xs[lo] + (pos - lo) * (xs[hi] - xs[lo])


MAD_C = 1.4826022185056018


def detect_ref(x, method, factor=None, threshold=None, win=None):
    x = np.asarray(x, float)
    good = ~np.isnan(x)
    vals = x[good]
    if method in ("movmedian", "movmean"):
        k = 3.0 if factor is None else factor
        kb, kf = win // 2, win - 1 - win // 2
        tf = np.zeros(len(x), bool)
        L = np.full(len(x), np.nan)
        U = L.copy()
        C = L.copy()
        for i in range(len(x)):
            w = x[max(0, i - kb):min(len(x), i + kf + 1)]
            w = w[~np.isnan(w)]
            if method == "movmedian":
                c = np.median(w)
                s = MAD_C * np.median(np.abs(w - c))
            else:
                c = np.mean(w)
                s = np.std(w, ddof=1) if len(w) > 1 else 0.0
            C[i], L[i], U[i] = c, c - k * s, c + k * s
            tf[i] = good[i] and (x[i] < L[i] or x[i] > U[i])
        return tf, L, U, C
    if method == "median":
        k = 3.0 if factor is None else factor
        c = np.median(vals)
        s = MAD_C * np.median(np.abs(vals - c))
        lo, hi = c - k * s, c + k * s
    elif method == "mean":
        k = 3.0 if factor is None else factor
        c = np.mean(vals)
        s = np.std(vals, ddof=1)
        lo, hi = c - k * s, c + k * s
    elif method == "quartiles":
        k = 1.5 if factor is None else factor
        q1, q3 = quantile_matlab(vals, [0.25, 0.75])
        c = np.median(vals)
        lo, hi = q1 - k * (q3 - q1), q3 + k * (q3 - q1)
    elif method == "percentiles":
        lo, hi = quantile_matlab(
            vals, [threshold[0] / 100, threshold[1] / 100])
        c = np.median(vals)
    else:
        raise ValueError(method)
    return good & ((x < lo) | (x > hi)), lo, hi, c


def grubbs_ref(x, alpha=0.05, gesd=False, maxnum=None):
    x = np.asarray(x, float)
    alive = list(range(len(x)))
    tf = np.zeros(len(x), bool)

    def crit(n):
        t = stats.t.ppf(1 - alpha / (2 * n), n - 2)
        return (n - 1) / math.sqrt(n) * math.sqrt(
            t * t / (n - 2 + t * t))

    if not gesd:
        while len(alive) >= 3:
            cur = x[alive]
            sd = np.std(cur, ddof=1)
            if sd == 0:
                break
            j = int(np.argmax(np.abs(cur - cur.mean())))
            if abs(cur[j] - cur.mean()) / sd > crit(len(alive)):
                tf[alive[j]] = True
                alive.pop(j)
            else:
                break
        return tf
    cap = maxnum if maxnum is not None else int(round(0.1 * len(x)))
    removed, stats_list = [], []
    cur_alive = list(alive)
    for _ in range(min(cap, max(len(x) - 2, 0))):
        cur = x[cur_alive]
        if len(cur) < 3 or np.std(cur, ddof=1) == 0:
            break
        j = int(np.argmax(np.abs(cur - cur.mean())))
        r = abs(cur[j] - cur.mean()) / np.std(cur, ddof=1)
        stats_list.append((r, crit(len(cur))))
        removed.append(cur_alive[j])
        cur_alive.pop(j)
    keep = 0
    for i, (r, lam) in enumerate(stats_list):
        if r > lam:
            keep = i + 1
    for j in removed[:keep]:
        tf[j] = True
    return tf


def mov_ref(x, method, win, omitnan=True, pts=None):
    x = np.asarray(x, float)
    n = len(x)
    out = np.full(n, np.nan)
    if isinstance(win, (list, tuple)):
        kb, kf = win
    else:
        kb, kf = win // 2, win - 1 - win // 2
    for i in range(n):
        if pts is not None:
            # span window [t-w/2, t+w/2)
            idx = np.nonzero((pts >= pts[i] - win / 2)
                             & (pts < pts[i] + win / 2))[0]
            vals = x[idx]
        else:
            vals = x[max(0, i - kb):min(n, i + kf + 1)]
        if not omitnan and np.any(np.isnan(vals)):
            continue
        vals = vals[~np.isnan(vals)]
        if len(vals) == 0:
            continue
        out[i] = np.mean(vals) if method == "movmean" \
            else np.median(vals)
    return out


def fuzz_seed(seed):
    rng = np.random.default_rng(seed)
    for trial in range(30):
        n = int(rng.integers(40, 400))
        t = np.arange(n)
        x = (rng.normal(size=n)
             + rng.uniform(0, 2) * np.sin(2 * np.pi * rng.uniform(0.01, 0.3) * t)
             + rng.uniform(-1, 1))
        y = 0.7 * np.roll(x, int(rng.integers(0, 5))) \
            + rng.normal(scale=0.5, size=n)
        fs = float(rng.choice([1.0, 10.0, 100.0, 256.0]))
        m = int(rng.integers(16, max(17, n // 2)))
        nov = int(rng.integers(0, m))
        nfft = int(rng.choice([64, 128, 255, 256, 512]))
        win = hamming_periodic(m)
        xl, yl = lit(x.reshape(-1, 1)), lit(y.reshape(-1, 1))

        # periodogram basic: default / window / nfft / fs / power
        p, f = welch_ref(x, np.ones(n), 0, default_nfft(n), None)
        check("periodogram-basic",
              f"[pxx,fr]=periodogram({xl});x=[pxx fr];",
              np.column_stack([p, f]))
        wvec = rng.uniform(0.2, 1.0, size=n)
        p, f = welch_ref(x, wvec, 0, nfft, fs)
        check("periodogram-basic" if nfft >= n
              else "periodogram-wrap",
              f"[pxx,fr]=periodogram({xl},{lit(wvec.reshape(-1,1))},"
              f"{nfft},{fs});x=[pxx fr];",
              np.column_stack([p, f]))
        p, f = welch_ref(x, np.ones(n), 0, nfft, fs, power=True)
        check("periodogram-basic" if nfft >= n
              else "periodogram-wrap",
              f"[pxx,fr]=periodogram({xl},[],{nfft},{fs},'power');"
              "x=[pxx fr];", np.column_stack([p, f]))
        xc = x + 1j * rng.normal(size=n)
        p, f = welch_ref(xc, np.ones(n), 0, nfft, fs, mode="two")
        check("periodogram-basic" if nfft >= n
              else "periodogram-wrap",
              f"[pxx,fr]=periodogram({lit(xc.reshape(-1,1))},[],"
              f"{nfft},{fs});x=[pxx fr];",
              np.column_stack([p, f]))
        p, f = welch_ref(x, np.ones(n), 0, nfft, fs,
                         mode="centered")
        check("periodogram-basic" if nfft >= n
              else "periodogram-wrap",
              f"[pxx,fr]=periodogram({xl},[],{nfft},{fs},"
              "'centered');x=[pxx fr];",
              np.column_stack([p, f]))
        # matrix columns
        X = np.column_stack([x, y])
        p1, f = welch_ref(x, np.ones(n), 0, nfft, fs)
        p2, _ = welch_ref(y, np.ones(n), 0, nfft, fs)
        check("periodogram-basic" if nfft >= n
              else "periodogram-wrap",
              f"[pxx,fr]=periodogram({lit(X)},[],{nfft},{fs});"
              "x=[pxx fr];", np.column_stack([p1, p2, f]))
        # f-vector (two-sided per docs) + wrap + reassigned form
        fv = np.sort(rng.uniform(0, fs, size=5))
        spec = np.array([np.sum(x * np.exp(-2j * np.pi * ff / fs
                                           * t)) for ff in fv])
        pexp = np.abs(spec) ** 2 / (fs * n)
        check("periodogram-fvec",
              f"[pxx,fr]=periodogram({xl},[],{lit(fv)},{fs});"
              "x=[pxx fr];", np.column_stack([pexp, fv]))
        wv = np.sort(rng.uniform(0, 2 * np.pi, size=5))
        spec = np.array([np.sum(x * np.exp(-1j * ww * t))
                         for ww in wv])
        pexp = np.abs(spec) ** 2 / (2 * np.pi * n)
        check("periodogram-fvec",
              f"[pxx,fr]=periodogram({xl},[],{lit(wv)});"
              "x=[pxx fr];", np.column_stack([pexp, wv]))
        small = int(rng.choice([8, 16, 32]))
        if small < n:
            p, f = welch_ref(x, np.ones(n), 0, small, fs)
            check("periodogram-wrap",
                  f"[pxx,fr]=periodogram({xl},[],{small},{fs});"
                  "x=[pxx fr];", np.column_stack([p, f]))
        check_form("periodogram-reassigned",
                   f"[pxx,fr]=periodogram({xl},[],256,{fs},"
                   "'reassigned');x=pxx;")

        # pwelch basic
        dw, dnov = default_seg(n)
        p, f = welch_ref(x, dw, dnov, default_nfft(len(dw)), None)
        check("pwelch-basic",
              f"[pxx,fr]=pwelch({xl});x=[pxx fr];",
              np.column_stack([p, f]))
        p, f = welch_ref(x, win, nov, nfft, fs)
        check("pwelch-basic" if nfft >= m else "pwelch-wrap",
              f"[pxx,fr]=pwelch({xl},{m},{nov},{nfft},{fs});"
              "x=[pxx fr];", np.column_stack([p, f]))
        wvec2 = rng.uniform(0.2, 1.0, size=m)
        p, f = welch_ref(x, wvec2, nov, nfft, fs, power=True)
        check("pwelch-basic" if nfft >= m else "pwelch-wrap",
              f"[pxx,fr]=pwelch({xl},{lit(wvec2.reshape(-1,1))},"
              f"{nov},{nfft},{fs},'power');x=[pxx fr];",
              np.column_stack([p, f]))
        p, f = welch_ref(x, win, nov, nfft, fs, mode="two")
        check("pwelch-basic" if nfft >= m else "pwelch-wrap",
              f"[pxx,fr]=pwelch({xl},{m},{nov},{nfft},{fs},"
              "'twosided');x=[pxx fr];",
              np.column_stack([p, f]))
        p1, f = welch_ref(x, win, nov, nfft, fs)
        p2, _ = welch_ref(y, win, nov, nfft, fs)
        check("pwelch-basic" if nfft >= m else "pwelch-wrap",
              f"[pxx,fr]=pwelch({lit(X)},{m},{nov},{nfft},{fs});"
              "x=[pxx fr];", np.column_stack([p1, p2, f]))
        fv = np.sort(rng.uniform(0, fs, size=5))
        # two-sided at f: mean over segments, no doubling
        starts = list(range(0, n - m + 1, m - nov))
        vals = []
        for ff in fv:
            s = [np.sum(x[s0:s0 + m] * win
                        * np.exp(-2j * np.pi * ff / fs
                                 * np.arange(m)))
                 for s0 in starts]
            vals.append(np.mean(np.abs(s) ** 2)
                        / (fs * np.sum(win ** 2)))
        check("pwelch-fvec",
              f"[pxx,fr]=pwelch({xl},{m},{nov},{lit(fv)},{fs});"
              "x=[pxx fr];", np.column_stack([vals, fv]))
        small = max(4, m // 2)
        p, f = welch_ref(x, win, nov, small, fs)
        check("pwelch-wrap",
              f"[pxx,fr]=pwelch({xl},{m},{nov},{small},{fs});"
              "x=[pxx fr];", np.column_stack([p, f]))

        # cpsd / mscohere explicit
        p, f = cross_ref(x, y, win, nov, nfft, fs)
        check("cpsd-explicit",
              f"[pxy,fr]=cpsd({xl},{yl},{m},{nov},{nfft},{fs});"
              "x=[pxy fr];", np.column_stack([p, f]))
        wvec2 = rng.uniform(0.2, 1.0, size=m)
        p, f = cross_ref(x, y, wvec2, nov, nfft, fs)
        check("cpsd-explicit",
              f"[pxy,fr]=cpsd({xl},{yl},"
              f"{lit(wvec2.reshape(-1,1))},{nov},{nfft},{fs});"
              "x=[pxy fr];", np.column_stack([p, f]))
        c, f = cross_ref(x, y, win, nov, nfft, fs, coh=True)
        check("mscohere-explicit",
              f"[cxy,fr]=mscohere({xl},{yl},{m},{nov},{nfft},"
              f"{fs});x=[cxy fr];", np.column_stack([c, f]))
        # defaults / no fs (rad/sample, Hamming 8 seg)
        p, f = cross_ref(x, y, dw, dnov, default_nfft(len(dw)),
                         None)
        check("cpsd-default",
              f"[pxy,fr]=cpsd({xl},{yl});x=[pxy fr];",
              np.column_stack([p, f]))
        p, f = cross_ref(x, y, win, nov, nfft, None)
        check("cpsd-default",
              f"[pxy,fr]=cpsd({xl},{yl},{m},{nov},{nfft});"
              "x=[pxy fr];", np.column_stack([p, f]))
        c, f = cross_ref(x, y, dw, dnov, default_nfft(len(dw)),
                         None, coh=True)
        check("mscohere-default",
              f"[cxy,fr]=mscohere({xl},{yl});x=[cxy fr];",
              np.column_stack([c, f]))
        # forms: [] placeholders, twosided/centered, matrix, fvec,
        # complex two-sided
        p, f = cross_ref(x, y, dw, dnov, default_nfft(len(dw)),
                         fs)
        check("cpsd-forms",
              f"[pxy,fr]=cpsd({xl},{yl},[],[],[],{fs});"
              "x=[pxy fr];", np.column_stack([p, f]))
        p, f = cross_ref(x, y, win, nov, nfft, fs, mode="two")
        check("cpsd-forms",
              f"[pxy,fr]=cpsd({xl},{yl},{m},{nov},{nfft},{fs},"
              "'twosided');x=[pxy fr];",
              np.column_stack([p, f]))
        p, f = cross_ref(x, y, win, nov, nfft, fs,
                         mode="centered")
        check("cpsd-forms",
              f"[pxy,fr]=cpsd({xl},{yl},{m},{nov},{nfft},{fs},"
              "'centered');x=[pxy fr];",
              np.column_stack([p, f]))
        Y = np.column_stack([y, x])
        p1, f = cross_ref(x, y, win, nov, nfft, fs)
        p2, _ = cross_ref(y, x, win, nov, nfft, fs)
        check("cpsd-forms",
              f"[pxy,fr]=cpsd({lit(X)},{lit(Y)},{m},{nov},"
              f"{nfft},{fs});x=[pxy fr];",
              np.column_stack([p1, p2, f]))
        fv = np.sort(rng.uniform(0, fs, size=4))
        starts = list(range(0, n - m + 1, m - nov))
        vals = []
        for ff in fv:
            e = np.exp(-2j * np.pi * ff / fs * np.arange(m))
            sx = [np.sum(x[s0:s0 + m] * win * e) for s0 in starts]
            sy = [np.sum(y[s0:s0 + m] * win * e) for s0 in starts]
            vals.append(np.mean(np.conj(sx) * sy)
                        / (fs * np.sum(win ** 2)))
        check("cpsd-forms",
              f"[pxy,fr]=cpsd({xl},{yl},{m},{nov},{lit(fv)},"
              f"{fs});x=[pxy fr];", np.column_stack([vals, fv]))
        c, f = cross_ref(x, y, win, nov, nfft, fs, mode="two",
                         coh=True)
        check("mscohere-forms",
              f"[cxy,fr]=mscohere({xl},{yl},{m},{nov},{nfft},"
              f"{fs},'twosided');x=[cxy fr];",
              np.column_stack([c, f]))
        check_form("mscohere-forms",
                   f"[cxy,fr]=mscohere({xl},{yl},[],[],[],{fs});"
                   "x=cxy;")
        check_form("pwelch-ci",
                   f"[pxx,fr,pxxc]=pwelch({xl},{m},{nov},{nfft},"
                   f"{fs});x=pxxc;")
        check_form("periodogram-ci",
                   f"[pxx,fr,pxxc]=periodogram({xl},[],256,{fs});"
                   "x=pxxc;")

        # hilbert
        z = signal.hilbert(x)
        check("hilbert-basic", f"x=hilbert({xl});",
              z.reshape(-1, 1))
        check("hilbert-basic", f"x=hilbert({lit(x)});",
              z.reshape(1, -1))
        nn = int(rng.choice([n // 2, n + 37, 2 * n]))
        z = signal.hilbert(x, N=nn)
        check("hilbert-forms", f"x=hilbert({xl},{nn});",
              z.reshape(-1, 1))
        z = signal.hilbert(X, axis=0)
        check("hilbert-forms", f"x=hilbert({lit(X)});", z)
        z = signal.hilbert(x)
        check("hilbert-forms",
              f"x=hilbert({lit((x+3j).reshape(-1,1))});",
              z.reshape(-1, 1))

        # envelope: mean removed, upper/lower, matrix, methods
        mu = x.mean()
        mag = np.abs(signal.hilbert(x - mu))
        check("envelope-analytic", f"x=envelope({xl});",
              (mu + mag).reshape(-1, 1))
        check("envelope-forms",
              f"[up,lo]=envelope({xl});x=[up lo];",
              np.column_stack([mu + mag, mu - mag]))
        magX = np.abs(signal.hilbert(X - X.mean(axis=0), axis=0))
        check("envelope-forms", f"x=envelope({lit(X)});",
              X.mean(axis=0) + magX)
        check_form("envelope-forms",
                   f"[up,lo]=envelope({xl},50,'analytic');x=up;")
        check_form("envelope-forms",
                   f"[up,lo]=envelope({xl},40,'rms');x=up;")
        check_form("envelope-forms",
                   f"[up,lo]=envelope({xl},10,'peak');x=up;")
        check_form("envelope-forms",
                   f"[up,lo]=envelope({xl},50);x=up;")

        # detrend
        k = int(rng.integers(12, 60))
        d = rng.normal(size=k) + np.linspace(0, 3, k)
        dl = lit(d.reshape(-1, 1))
        for deg in (0, 1, 2, 3):
            A = np.vander(np.arange(1, k + 1, dtype=float),
                          deg + 1, increasing=True)
            coef, *_ = np.linalg.lstsq(A, d, rcond=None)
            check("detrend-basic",
                  f"x=detrend({dl},{deg});",
                  (d - A @ coef).reshape(-1, 1))
        D = np.column_stack([d, d ** 2 / 10])
        A = np.vander(np.arange(1, k + 1, dtype=float), 2,
                      increasing=True)
        coef, *_ = np.linalg.lstsq(A, D, rcond=None)
        check("detrend-basic", f"x=detrend({lit(D)});",
              D - A @ coef)
        dn = d.copy()
        dn[::7] = np.nan
        keep = ~np.isnan(dn)
        coef, *_ = np.linalg.lstsq(A[keep], dn[keep],
                                   rcond=None)
        exp = dn - A @ coef
        exp[~keep] = np.nan
        check("detrend-basic",
              f"x=detrend({lit(dn.reshape(-1,1))},1,'omitnan');",
              exp.reshape(-1, 1))
        pts = np.sort(rng.uniform(0, 10, size=k))
        A = np.vander(pts, 2, increasing=True)
        coef, *_ = np.linalg.lstsq(A, d, rcond=None)
        check("detrend-basic",
              f"x=detrend({dl},1,'SamplePoints',"
              f"{lit(pts.reshape(-1,1))});",
              (d - A @ coef).reshape(-1, 1))
        bp = k // 2
        tt = np.arange(1, k + 1, dtype=float)
        for deg in (0, 1, 2):
            cols = [tt ** p for p in range(deg + 1)]
            if deg >= 1:
                cols.append(np.maximum(0, tt - bp) ** deg)
            A = np.column_stack(cols)
            coef, *_ = np.linalg.lstsq(A, d, rcond=None)
            check("detrend-bp",
                  f"x=detrend({dl},{deg},{bp});",
                  (d - A @ coef).reshape(-1, 1))
        # discontinuous: segments tt<bp, tt>=bp, degree 1
        A = np.zeros((k, 4))
        for j, mask in enumerate([tt < bp, tt >= bp]):
            A[mask, 2 * j] = 1
            A[mask, 2 * j + 1] = tt[mask]
        coef, *_ = np.linalg.lstsq(A, d, rcond=None)
        check("detrend-bp",
              f"x=detrend({dl},1,{bp},'Continuous',false);",
              (d - A @ coef).reshape(-1, 1))
        logbp = np.zeros(k, bool)
        logbp[bp - 1] = True
        cols = [np.ones(k), tt, np.maximum(0, tt - bp)]
        A = np.column_stack(cols)
        coef, *_ = np.linalg.lstsq(A, d, rcond=None)
        check("detrend-bp",
              f"x=detrend({dl},1,{lit(logbp.reshape(-1,1))});",
              (d - A @ coef).reshape(-1, 1))

        # smoothdata
        k = int(rng.integers(15, 80))
        d = rng.normal(size=k)
        dl = lit(d.reshape(-1, 1))
        for method in ("movmean", "movmedian"):
            for w in (3, 4, 5, 8):
                check("smoothdata-mov",
                      f"x=smoothdata({dl},'{method}',{w});",
                      mov_ref(d, method, w).reshape(-1, 1))
            check("smoothdata-mov",
                  f"x=smoothdata({dl},'{method}',[2 1]);",
                  mov_ref(d, method, (2, 1)).reshape(-1, 1))
        dn = d.copy()
        dn[::6] = np.nan
        check("smoothdata-mov",
              f"x=smoothdata({lit(dn.reshape(-1,1))},'movmean',5);",
              mov_ref(dn, "movmean", 5, True).reshape(-1, 1))
        check("smoothdata-mov",
              f"x=smoothdata({lit(dn.reshape(-1,1))},'movmean',5,"
              "'includenan');",
              mov_ref(dn, "movmean", 5, False).reshape(-1, 1))
        D = np.column_stack([d, -d])
        check("smoothdata-forms",
              f"x=smoothdata({lit(D)},2,'movmean',5);",
              np.row_stack([mov_ref(D[i], "movmean", 5)
                            for i in range(k)]))
        pts = np.cumsum(rng.uniform(0.5, 2, size=k))
        check("smoothdata-forms",
              f"x=smoothdata({dl},'movmean',4,'SamplePoints',"
              f"{lit(pts.reshape(-1,1))});",
              mov_ref(d, "movmean", 4, True, pts).reshape(-1, 1))
        check("smoothdata-forms",
              f"[b,w]=smoothdata({dl},'movmean',5);x=w;",
              np.array([[5.0]]))
        # sgolay vs scipy savgol (interp endpoints)
        for w, deg in ((5, 2), (7, 2), (9, 3)):
            exp = signal.savgol_filter(d, w, deg, mode="interp")
            check("smoothdata-sgolay",
                  f"x=smoothdata({dl},'sgolay',{w},'Degree',"
                  f"{deg});", exp.reshape(-1, 1))
        # polynomial reproduction: lowess linear, loess quad
        tt = np.arange(k, dtype=float)
        lin = 2 + 0.3 * tt
        check("smoothdata-poly",
              f"x=smoothdata({lit(lin.reshape(-1,1))},'lowess',9);",
              lin.reshape(-1, 1), tol=1e-7)
        quad = 1 - 0.2 * tt + 0.01 * tt ** 2
        check("smoothdata-poly",
              f"x=smoothdata({lit(quad.reshape(-1,1))},'loess',"
              "11);", quad.reshape(-1, 1), tol=1e-7)
        check_form("smoothdata-forms",
                   f"x=smoothdata({dl},'gaussian',5);")
        check_form("smoothdata-forms",
                   f"[b,w]=smoothdata({dl});x=b;")

        # isoutlier / filloutliers
        k = int(rng.integers(20, 70))
        d = rng.normal(loc=10, scale=2, size=k)
        d[rng.choice(k, size=3, replace=False)] += \
            rng.choice([-1, 1], size=3) * rng.uniform(15, 40, 3)
        dl = lit(d.reshape(-1, 1))
        for method, extra, kw in (
                ("median", "", {}),
                ("mean", "", {}),
                ("quartiles", "", {}),
                ("median", ",'ThresholdFactor',2",
                 {"factor": 2.0}),
                ("mean", ",'ThresholdFactor',2.5",
                 {"factor": 2.5}),
                ("quartiles", ",'ThresholdFactor',3",
                 {"factor": 3.0}),
                ("percentiles", ",[5 95]",
                 {"threshold": (5, 95)})):
            tf, lo, hi, c = detect_ref(d, method, **kw)
            check("isoutlier-methods",
                  f"[tf,L,U,C]=isoutlier({dl},'{method}'{extra});"
                  "x=[double(tf) L*ones(size(tf)) "
                  "U*ones(size(tf)) C*ones(size(tf))];",
                  np.column_stack([tf.astype(float),
                                   np.full(k, lo), np.full(k, hi),
                                   np.full(k, c)]))
        for method in ("movmedian", "movmean"):
            tf, L, U, C = detect_ref(d, method, win=7)
            check("isoutlier-mov",
                  f"[tf,L,U,C]=isoutlier({dl},'{method}',7);"
                  "x=[double(tf) L U C];",
                  np.column_stack([tf.astype(float), L, U, C]))
        tf = grubbs_ref(d)
        check("isoutlier-grubbs",
              f"x=double(isoutlier({dl},'grubbs'));",
              tf.astype(float).reshape(-1, 1))
        tf = grubbs_ref(d, gesd=True, maxnum=5)
        check("isoutlier-grubbs",
              f"x=double(isoutlier({dl},'gesd',"
              "'MaxNumOutliers',5));",
              tf.astype(float).reshape(-1, 1))
        D = np.column_stack([d, d[::-1]])
        tf1, lo1, hi1, c1 = detect_ref(d, "median")
        tf2, lo2, hi2, c2 = detect_ref(d[::-1], "median")
        check("isoutlier-methods",
              f"[tf,L,U,C]=isoutlier({lit(D)});"
              "x=[double(tf);L;U;C];",
              np.vstack([np.column_stack([tf1, tf2]).astype(float),
                         [lo1, lo2], [hi1, hi2], [c1, c2]]))
        # fills (interior outliers only for interp reference)
        tf, lo, hi, c = detect_ref(d, "median")
        good = ~tf
        fills = {
            "center": np.where(tf, c, d),
            "clip": np.clip(d, lo, hi),
            "previous": d.copy(),
            "next": d.copy(),
            "nearest": d.copy(),
            "linear": d.copy(),
        }
        gi = np.nonzero(good)[0]
        for i in np.nonzero(tf)[0]:
            prev = gi[gi < i]
            nxt = gi[gi > i]
            fills["previous"][i] = d[prev[-1]] if len(prev) \
                else d[gi[0]]
            fills["next"][i] = d[nxt[0]] if len(nxt) else d[gi[-1]]
            dist = np.abs(gi - i)
            fills["nearest"][i] = d[gi[dist == dist.min()][-1]]
        # interpolation fill extrapolates at the ends
        # (fillmissing EndValues default 'extrap')
        ti = np.nonzero(tf)[0]
        vals = np.interp(ti, gi, d[gi])
        if len(gi) >= 2:
            slope_l = (d[gi[1]] - d[gi[0]]) / (gi[1] - gi[0])
            slope_r = (d[gi[-1]] - d[gi[-2]]) / (gi[-1] - gi[-2])
            vals = np.where(ti < gi[0],
                            d[gi[0]] + slope_l * (ti - gi[0]),
                            vals)
            vals = np.where(ti > gi[-1],
                            d[gi[-1]] + slope_r * (ti - gi[-1]),
                            vals)
        fills["linear"][tf] = vals
        for name, exp in fills.items():
            check("filloutliers-fills",
                  f"x=filloutliers({dl},'{name}');",
                  exp.reshape(-1, 1))
        check("filloutliers-fills",
              f"x=filloutliers({dl},-999);",
              np.where(tf, -999.0, d).reshape(-1, 1))
        check("filloutliers-fills",
              f"[b,tf,L,U,C]=filloutliers({dl},'clip','mean');"
              "x=[b double(tf)];",
              np.column_stack([
                  np.clip(d, *detect_ref(d, "mean")[1:3]),
                  detect_ref(d, "mean")[0].astype(float)]))
        for name in ("spline", "pchip", "makima"):
            check_form("filloutliers-fills",
                       f"x=filloutliers({dl},'{name}');")

    # error contract (once per seed)
    errs = [
        "x=periodogram([]);",
        "x=pwelch([1 2 3]',64);",
        "x=pwelch(ones(64,1),32,32);",
        "x=pwelch(ones(64,1),32,16,64,-1);",
        "[a,b]=cpsd([1 2 3 4]',[1 2 3]');",
        "[a,b]=mscohere(ones(64,1),ones(64,1),32,32);",
        "x=hilbert([1 2 3]',0);",
        "x=envelope([1 2 3]',10,'bogus');",
        "x=detrend([1 2 3]',-1);",
        "x=smoothdata([1 2 3]','bogus',3);",
        "x=isoutlier([1 2 3]','bogus');",
        "x=filloutliers([1 2 3]','bogus');",
        "x=isoutlier([1 2 3]','percentiles',[90 10]);",
    ]
    for src in errs:
        check_err("error-contract", src)


def main():
    seeds = [250250, 2718, 42]
    per_seed = []
    for seed in seeds:
        before_c = dict(CATS)
        before_b = dict(BAD)
        fuzz_seed(seed)
        dc = sum(CATS.values()) - sum(before_c.values())
        db = sum(BAD.values()) - sum(before_b.values())
        per_seed.append((seed, dc, db))
        print(f"seed {seed}: cases {dc} mismatches {db}")
    print(f"TOTAL cases {sum(CATS.values())} "
          f"mismatches {sum(BAD.values())}")
    for cat in sorted(CATS):
        print(f"{cat}: {BAD[cat]}/{CATS[cat]}")
        if cat in EXAMPLES and BAD[cat]:
            src, exp, got = EXAMPLES[cat]
            print(f"  eg {src[:160]}")
            print(f"     exp {exp} | got {got}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
