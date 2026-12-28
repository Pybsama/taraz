#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 450 differential fuzzer: Audio Toolbox core (Lane 2).

Three seeds (450450, 2718, 42).  References are independent
numpy implementations of the documented MathWorks formulas
(spectral descriptors from the Spectral Descriptors page,
melSpectrogram triangular mel filter bank, harmonicRatio
normalized autocorrelation with parabolic interpolation,
zerocrossrate difference/comparison counting, pitch against
the known ground-truth f0 of synthetic harmonic tones,
audioFeatureExtractor feature order/lengths/parameter
defaults from the info/audioFeatureExtractor pages).
Nothing here calls the Taraz implementation under test; the
Taraz side is driven only through mr.run_source.
"""
import math
import sys

import numpy as np

import mr

SEEDS = (450450, 2718, 42)
SPEC = ["spectralCentroid", "spectralCrest",
        "spectralDecrease", "spectralEntropy",
        "spectralFlatness", "spectralFlux",
        "spectralKurtosis", "spectralRolloffPoint",
        "spectralSkewness", "spectralSlope",
        "spectralSpread"]


def mat(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 1:
        a = a.reshape(-1, 1)
    if a.size == 0:
        return f"zeros({a.shape[0]},{a.shape[1]})"
    rows = [" ".join(repr(float(v)) for v in row)
            for row in a]
    return "[" + ";".join(rows) + "]"


def row(a):
    a = np.asarray(a, dtype=float).ravel()
    return "[" + " ".join(repr(float(v)) for v in a) + "]"


# ---------- independent references ----------

def desc_ref(name, S, f, threshold=0.95, norm=2, init=None):
    """S: bins x frames x channels; f: bin frequencies."""
    S = np.asarray(S, float)
    if S.ndim == 2:
        S = S[:, :, None]
    L, M, N = S.shape
    out = np.zeros((M, N))
    extra = []
    for ch in range(N):
        prev = None if init is None else init[:, ch]
        for t in range(M):
            s = S[:, t, ch]
            tot = s.sum()
            cen = (f * s).sum() / tot if tot > 0 else 0.0
            var = ((f - cen) ** 2 * s).sum() / tot \
                if tot > 0 else 0.0
            spread = math.sqrt(max(var, 0.0))
            if name == "spectralCentroid":
                out[t, ch] = cen
            elif name == "spectralSpread":
                out[t, ch] = spread
            elif name == "spectralSkewness":
                out[t, ch] = (((f - cen) ** 3 * s).sum()
                              / (spread ** 3 * tot)
                              if tot > 0 and spread > 0 else 0.0)
            elif name == "spectralKurtosis":
                out[t, ch] = (((f - cen) ** 4 * s).sum()
                              / (spread ** 4 * tot)
                              if tot > 0 and spread > 0 else 0.0)
            elif name == "spectralEntropy":
                if tot > 0 and L > 1:
                    p = s / tot
                    p = p[p > 0]
                    out[t, ch] = -(p * np.log(p)).sum() \
                        / math.log(L)
            elif name == "spectralFlatness":
                if tot > 0 and np.all(s > 0):
                    out[t, ch] = math.exp(np.log(s).mean()) \
                        / s.mean()
            elif name == "spectralCrest":
                out[t, ch] = s.max() / s.mean() if tot > 0 else 0.0
            elif name == "spectralSlope":
                df = f - f.mean()
                out[t, ch] = (df * (s - s.mean())).sum() \
                    / (df * df).sum() if L > 1 else 0.0
            elif name == "spectralDecrease":
                if L > 1 and s[1:].sum() > 0:
                    k = np.arange(1, L)
                    out[t, ch] = (((s[1:] - s[0]) / k).sum()
                                  / s[1:].sum())
            elif name == "spectralRolloffPoint":
                if tot > 0:
                    i = int(np.searchsorted(
                        np.cumsum(s), threshold * tot))
                    out[t, ch] = f[min(i, L - 1)]
            elif name == "spectralFlux":
                base = s if prev is None else prev
                out[t, ch] = np.sum(np.abs(s - base) ** norm) \
                    ** (1.0 / norm)
                prev = s
    if name == "spectralSpread":
        extra = [desc_ref("spectralCentroid", S, f)[0]]
    elif name in ("spectralSkewness", "spectralKurtosis"):
        extra = [desc_ref("spectralSpread", S, f)[0],
                 desc_ref("spectralCentroid", S, f)[0]]
    elif name == "spectralCrest":
        extra = [S.max(axis=0), S.mean(axis=0)]
    elif name == "spectralFlux":
        extra = [S[:, -1, :]]
    return [out] + extra


def frames(x, win, overlap):
    hop = len(win) - overlap
    starts = list(range(0, len(x) - len(win) + 1, hop))
    return starts, np.array([x[s:s + len(win)]
                             for s in starts])


def spectrum_ref(x, fs, win, overlap, fftlen, rng, stype):
    """x: samples x channels -> S bins x frames x channels, f."""
    starts, _ = frames(x[:, 0], win, overlap)
    nb = fftlen // 2 + 1
    f = np.arange(nb) * fs / fftlen
    keep = (f >= rng[0]) & (f <= rng[1])
    S = []
    for ch in range(x.shape[1]):
        cols = []
        for s0 in starts:
            seg = x[s0:s0 + len(win), ch] * win
            X = np.fft.fft(seg, fftlen)[:nb]
            mag = np.abs(X) / win.sum()
            cols.append(mag ** 2 if stype == "power" else mag)
        S.append(np.array(cols).T[keep])
    return np.stack(S, axis=2), f[keep]


def hamming_periodic(n):
    return 0.54 - 0.46 * np.cos(2 * np.pi * np.arange(n) / n)


def hann_periodic(n):
    return 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / n)


def mel_ref(x, fs, win, overlap, fftlen, nbands, frange,
            stype, wnorm, fbnorm):
    starts, _ = frames(x[:, 0], win, overlap)
    nb = fftlen // 2 + 1
    fbin = np.arange(nb) * fs / fftlen
    hz2mel = lambda f: 2595 * np.log10(1 + f / 700)
    mel2hz = lambda m: 700 * (10 ** (m / 2595) - 1)
    edges = mel2hz(np.linspace(hz2mel(frange[0]),
                               hz2mel(frange[1]), nbands + 2))
    centers = edges[1:-1]
    FB = np.zeros((nbands, nb))
    for b in range(nbands):
        lo, ce, hi = edges[b], edges[b + 1], edges[b + 2]
        FB[b] = np.clip(np.minimum((fbin - lo) / (ce - lo),
                                   (hi - fbin) / (hi - ce)),
                        0, None)
        if fbnorm == "bandwidth":
            FB[b] /= (hi - lo)
        elif fbnorm == "area":
            area = FB[b].sum() * (fs / fftlen)
            if area > 0:
                FB[b] /= area
    outs = []
    for ch in range(x.shape[1]):
        cols = []
        for s0 in starts:
            seg = x[s0:s0 + len(win), ch] * win
            X = np.fft.fft(seg, fftlen)[:nb]
            mag = np.abs(X)
            if wnorm:
                mag = mag / win.sum()
            spec = mag ** 2 if stype == "power" else mag
            cols.append(FB @ spec)
        outs.append(np.array(cols).T)
    S = np.stack(outs, axis=2)
    if S.shape[2] == 1:
        S = S[:, :, 0]
    T = np.array([(s0 + (len(win) - 1) / 2) / fs
                  for s0 in starts]).reshape(1, -1)
    return S, centers.reshape(1, -1), T


def hr_ref(x, fs, win, overlap):
    starts, _ = frames(x[:, 0], win, overlap)
    maxlag = min(len(win) - 1, int(round(0.04 * fs)))
    out = np.zeros((len(starts), x.shape[1]))
    for ch in range(x.shape[1]):
        for ti, s0 in enumerate(starts):
            s = x[s0:s0 + len(win), ch] * win
            if np.all(s == 0):
                continue
            r = np.array([
                np.dot(s[:len(s) - lag], s[lag:])
                / math.sqrt(np.dot(s[:len(s) - lag],
                                   s[:len(s) - lag])
                            * np.dot(s[lag:], s[lag:]))
                if lag < len(s) else 0.0
                for lag in range(maxlag + 1)])
            below = np.nonzero(r[1:] <= 0)[0]
            m0 = int(below[0]) + 1 if len(below) else 1
            if m0 >= len(r):
                continue
            lag = m0 + int(np.argmax(r[m0:]))
            val = r[lag]
            if 0 < lag < len(r) - 1:
                a, b, c = r[lag - 1], r[lag], r[lag + 1]
                den = a - 2 * b + c
                if den != 0:
                    d = 0.5 * (a - c) / den
                    val = b - 0.25 * (a - c) * d
            out[ti, ch] = min(max(val, 0.0), 1.0)
    return out


# NOTE on zerocrossrate rate: documented example x = [1 -1 ...]
# (10 samples, 10 crossings counting the initial state) gives
# r = 0.95 with difference and 0.90 with comparison, i.e.
# rate = count / (2 * (N-1)) * ... 10 crossings -> 0.95 means
# denominator 2*N-? : 9.5/10.  Comparison count 9 -> 0.90.
# So rate = (count - 0.5) / N for difference?  (10-0.5)/10 =
# 0.95 and (9-0)/10 = 0.90 for comparison.  The difference
# method weights a sign change of magnitude 1 (through zero)
# as 0.5 and magnitude 2 as 1: sum |sign diff| / (2N).
# zcr_ref above is replaced by zcr_ref2 below.
def zcr_ref(x, winlen, overlap, method, level, thresh,
             edge, init, zpos):
    hop = winlen - overlap
    starts = list(range(0, len(x) - winlen + 1, hop))
    rate = np.zeros((len(starts), x.shape[1]))
    count = np.zeros_like(rate)
    idx = np.zeros((len(starts), winlen, x.shape[1]))
    for ch in range(x.shape[1]):
        prev_state = init[ch]
        for ti, s0 in enumerate(starts):
            seg = x[s0:s0 + winlen, ch] - level
            seg = np.where(np.abs(seg) <= thresh, 0.0, seg)

            def sgn(v):
                if zpos:
                    return 1.0 if v >= 0 else -1.0
                return float(np.sign(v))

            marks = np.zeros(winlen)
            weight = 0.0
            prev = prev_state
            for i, v in enumerate(seg):
                ds = sgn(v) - sgn(prev)
                if method == "difference":
                    hit = ds != 0
                    w = abs(ds) / 2.0
                else:
                    if zpos:
                        hit = (prev < 0 <= v) or (prev >= 0 > v)
                    else:
                        hit = (prev < 0 < v) or (prev > 0 > v)
                    w = 1.0
                if hit:
                    rising = ds > 0
                    if edge == "both" or (edge == "rising"
                                          and rising) or \
                            (edge == "falling" and not rising):
                        marks[i] = 1
                        weight += w
                prev = v
            idx[ti, :, ch] = marks
            count[ti, ch] = marks.sum()
            rate[ti, ch] = weight / winlen
            prev_state = x[s0 + hop - 1, ch] - level
            if abs(prev_state) <= thresh:
                prev_state = 0.0
    return rate, count, idx


# ---------- case runner ----------

class Runner:
    def __init__(self):
        self.sections = {}

    def add(self, section, src, expected, tol=1e-8,
            atol=1e-10):
        """expected: list of arrays for o1..oN, or 'error'."""
        st = self.sections.setdefault(section, [0, 0, 0])
        st[0] += 1
        if expected == "error":
            st[1] += 1
            try:
                mr.run_source(src)
                st[2] += 1
            except mr.EvalError as e:
                if "تعریف‌نشده" in str(e):
                    st[2] += 1
            except Exception:
                st[2] += 1
            return
        elems = sum(int(np.asarray(e).size) for e in expected)
        st[1] += elems
        try:
            env = mr.run_source(src).env
        except Exception:
            st[2] += elems
            return
        for i, exp in enumerate(expected):
            exp = np.asarray(exp, dtype=float)
            got = env.get(f"o{i + 1}")
            if got is None:
                st[2] += exp.size
                continue
            got = np.asarray(got, dtype=float)
            if got.shape != exp.shape:
                st[2] += exp.size
                continue
            bad = ~np.isclose(got, exp, rtol=tol, atol=atol,
                              equal_nan=True)
            if bad.any() and section in ("zcr", "pitch"):
                idx = np.argwhere(bad)[:4]
                print("MISMATCH", section, "o", i + 1,
                      [(tuple(j), float(got[tuple(j)]),
                        float(exp[tuple(j)])) for j in idx],
                      src[:220])
            st[2] += int(bad.sum())

    def report(self):
        tot = [0, 0, 0]
        for name in sorted(self.sections):
            c, e, m = self.sections[name]
            print(f"{name:16s} cases={c:4d} elems={e:6d} "
                  f"mismatch={m:6d}")
            tot[0] += c
            tot[1] += e
            tot[2] += m
        print(f"{'TOTAL':16s} cases={tot[0]:4d} "
              f"elems={tot[1]:6d} mismatch={tot[2]:6d}")
        return tot


def outs(n):
    return "[" + ",".join(f"o{i + 1}" for i in range(n)) + "]"


def run():
    R = Runner()
    for seed in SEEDS:
        rng = np.random.default_rng(seed)

        # ---- spectral descriptors, frequency domain ----
        for trial in range(6):
            L = int(rng.integers(8, 40))
            M = int(rng.integers(1, 6))
            f = np.sort(rng.uniform(0, 4000, L))
            f[0] = 0.0
            S = rng.uniform(0, 2, (L, M)) ** 2
            if trial == 5:
                S[:, 0] = 0.0  # silent frame
            for name in SPEC:
                exp = desc_ref(name, S, f)
                src = (f"S={mat(S)};f={row(f)};"
                       f"{outs(len(exp))}={name}(S,f);")
                R.add("spectral_freq", src, exp)
            # rolloff threshold / flux norm + initial state
            th = float(rng.uniform(0.3, 0.99))
            exp = desc_ref("spectralRolloffPoint", S, f,
                           threshold=th)
            R.add("spectral_freq",
                  f"S={mat(S)};f={row(f)};"
                  f"o1=spectralRolloffPoint(S,f,"
                  f"'Threshold',{th!r});", exp)
            init = rng.uniform(0, 1, (L, 1))
            exp = desc_ref("spectralFlux", S, f, norm=1,
                           init=init)
            R.add("spectral_freq",
                  f"S={mat(S)};f={row(f)};ic={mat(init)};"
                  f"[o1,o2]=spectralFlux(S,f,ic,"
                  f"'NormType',1);", exp)

        # ---- spectral descriptors, time domain ----
        for trial in range(5):
            fs = float(rng.choice([8000, 16000, 44100]))
            n = int(rng.integers(1500, 2600))
            t = np.arange(n) / fs
            x = (np.sin(2 * np.pi * rng.uniform(100, 900) * t)
                 + 0.5 * np.sin(2 * np.pi
                                * rng.uniform(900, 3000) * t)
                 + 0.3 * rng.standard_normal(n))
            x = x.reshape(-1, 1)
            if trial == 4:
                x = np.hstack([x, 0.7 * x[::-1]])
            wl = int(rng.choice([128, 256, 240]))
            win = [hamming_periodic, hann_periodic,
                   lambda k: np.ones(k)][trial % 3](wl)
            overlap = wl // 2
            fftlen = wl * int(rng.choice([1, 2]))
            stype = ["power", "magnitude"][trial % 2]
            rng_hz = [0.0, fs / 2] if trial % 2 == 0 else \
                [100.0, fs / 4]
            S, f = spectrum_ref(x, fs, win, overlap, fftlen,
                                rng_hz, stype)
            opts = (f"'Window',{mat(win)},"
                    f"'OverlapLength',{overlap},"
                    f"'FFTLength',{fftlen},"
                    f"'Range',{row(rng_hz)},"
                    f"'SpectrumType','{stype}'")
            for name in SPEC:
                exp = desc_ref(name, S, f)
                if exp[0].shape[1] == 1:
                    pass
                src = (f"x={mat(x)};"
                       f"{outs(len(exp))}={name}(x,{fs!r},"
                       f"{opts});")
                R.add("spectral_time", src, exp)
            # defaults: rectwin 30 ms, overlap 20 ms, power
            wl_d = int(round(fs * 0.03))
            ov_d = int(round(fs * 0.02))
            S, f = spectrum_ref(x, fs, np.ones(wl_d), ov_d,
                                wl_d, [0, fs / 2], "power")
            for name in ("spectralCentroid", "spectralFlux",
                         "spectralEntropy"):
                exp = desc_ref(name, S, f)
                R.add("spectral_time",
                      f"x={mat(x)};"
                      f"{outs(len(exp))}={name}(x,{fs!r});",
                      exp)

        # ---- melSpectrogram ----
        for trial in range(6):
            fs = float(rng.choice([8000, 16000, 22050]))
            n = int(rng.integers(800, 2000))
            t = np.arange(n) / fs
            x = (np.sin(2 * np.pi * rng.uniform(200, 1200) * t)
                 + 0.4 * rng.standard_normal(n)).reshape(-1, 1)
            if trial == 5:
                x = np.hstack([x, 0.5 * x])
            wl = int(rng.choice([128, 256]))
            win = hamming_periodic(wl)
            overlap = wl // 2
            fftlen = wl * int(rng.choice([1, 2]))
            nbands = int(rng.choice([8, 16, 32]))
            frange = [0.0, fs / 2] if trial % 2 == 0 else \
                [50.0, fs / 4]
            stype = ["power", "magnitude"][trial % 2]
            wnorm = trial % 3 != 0
            fbnorm = ["bandwidth", "area", "none"][trial % 3]
            exp = mel_ref(x, fs, win, overlap, fftlen, nbands,
                          frange, stype, wnorm, fbnorm)
            src = (f"x={mat(x)};[o1,o2,o3]=melSpectrogram("
                   f"x,{fs!r},'Window',{mat(win)},"
                   f"'OverlapLength',{overlap},"
                   f"'FFTLength',{fftlen},'NumBands',{nbands},"
                   f"'FrequencyRange',{row(frange)},"
                   f"'SpectrumType','{stype}',"
                   f"'WindowNormalization',"
                   f"{'true' if wnorm else 'false'},"
                   f"'FilterBankNormalization','{fbnorm}');")
            R.add("mel", src, list(exp))
        # mel defaults
        fs = 16000.0
        n = 4800
        t = np.arange(n) / fs
        x = (np.sin(2 * np.pi * 440 * t)
             + 0.2 * rng.standard_normal(n)).reshape(-1, 1)
        wl = int(round(fs * 0.03))
        exp = mel_ref(x, fs, hamming_periodic(wl),
                      int(round(fs * 0.02)), wl, 32,
                      [0, fs / 2], "power", True, "bandwidth")
        R.add("mel", f"x={mat(x)};[o1,o2,o3]="
                     f"melSpectrogram(x,{fs!r});", list(exp))

        # ---- pitch + harmonicRatio ----
        for trial in range(6):
            fs = 16000.0
            f0true = float(rng.uniform(90, 320))
            n = 8000
            t = np.arange(n) / fs
            x = sum((1.0 / k) * np.sin(2 * np.pi * k * f0true
                                       * t + 0.3 * k)
                    for k in (1, 2, 3, 4))
            x = (x + 0.02 * rng.standard_normal(n)) \
                .reshape(-1, 1)
            method = ["NCF", "PEF", "CEP", "LHS", "SRH",
                      "NCF"][trial]
            wl = 832 if trial < 5 else int(round(0.052 * fs))
            overlap = wl - 160
            starts, _ = frames(x[:, 0], np.ones(wl), overlap)
            loc = np.array([s + wl for s in starts],
                           float).reshape(-1, 1)
            exp_f0 = np.full_like(loc, f0true)
            if trial < 5:
                src = (f"x={mat(x)};[o1,o2]=pitch(x,{fs!r},"
                       f"'Method','{method}',"
                       f"'WindowLength',{wl},"
                       f"'OverlapLength',{overlap},"
                       f"'Range',[50 400]);")
            else:
                src = (f"x={mat(x)};[o1,o2]=pitch(x,{fs!r});")
            R.add("pitch", src, [exp_f0, loc], tol=0.03,
                  atol=0.0)
            # loc exactness is inside the same tolerance;
            # count loc separately with tight tolerance
            R.add("pitch_loc", src.replace("[o1,o2]", "[q,o1]"),
                  [loc], tol=0, atol=0)
            # harmonic ratio, explicit + default window
            win = hamming_periodic(480)
            exp = hr_ref(x, fs, win, 320)
            R.add("harmonic", f"x={mat(x)};o1=harmonicRatio("
                              f"x,{fs!r},'Window',{mat(win)},"
                              f"'OverlapLength',320);", [exp])
            exp = hr_ref(x, fs, hamming_periodic(
                int(round(fs * 0.03))), int(round(fs * 0.02)))
            R.add("harmonic", f"x={mat(x)};o1=harmonicRatio("
                              f"x,{fs!r});", [exp])
        # pitch median filter + stereo
        fs = 16000.0
        t = np.arange(8000) / fs
        x1 = np.sin(2 * np.pi * 150 * t) \
            + 0.5 * np.sin(2 * np.pi * 300 * t)
        x2 = np.sin(2 * np.pi * 220 * t) \
            + 0.5 * np.sin(2 * np.pi * 440 * t)
        x = np.column_stack([x1, x2])
        starts, _ = frames(x[:, 0], np.ones(832), 672)
        exp = np.tile(np.array([[150.0, 220.0]]),
                      (len(starts), 1))
        R.add("pitch", f"x={mat(x)};o1=pitch(x,{fs!r},"
                       f"'Method','NCF','WindowLength',832,"
                       f"'OverlapLength',672,"
                       f"'MedianFilterLength',3);", [exp],
              tol=0.03, atol=0.0)

        # ---- zerocrossrate ----
        for trial in range(8):
            n = int(rng.integers(60, 300))
            x = rng.standard_normal((n, 1))
            x[rng.random(n) < 0.1] = 0.0
            if trial == 7:
                x = np.hstack([x, rng.standard_normal((n, 1))])
            winlen = int(rng.choice([n, 40, 64]))
            overlap = 0 if winlen == n else int(
                rng.choice([0, 16, 32]))
            if overlap >= winlen:
                overlap = winlen // 2
            method = ["difference", "comparison"][trial % 2]
            level = float(rng.choice([0.0, 0.3, -0.2]))
            thresh = float(rng.choice([0.0, 0.1]))
            edge = ["both", "rising", "falling"][trial % 3]
            zpos = trial % 4 == 3
            init = np.zeros(x.shape[1])
            rate, count, idx = zcr_ref(
                x, winlen, overlap, method, level, thresh,
                edge, init, zpos)
            if winlen == n:
                rate = rate.reshape(1, -1)
                count = count.reshape(1, -1)
            exp = [rate, count, idx]
            src = (f"x={mat(x)};[o1,o2,o3]=zerocrossrate(x,"
                   f"'WindowLength',{winlen},"
                   f"'OverlapLength',{overlap},"
                   f"'Method','{method}','Level',{level!r},"
                   f"'Threshold',{thresh!r},"
                   f"'TransitionEdge','{edge}',"
                   f"'ZeroPositive',"
                   f"{'true' if zpos else 'false'});")
            R.add("zcr", src, exp)
        # documented examples
        x = np.array([1, -1] * 5, float).reshape(-1, 1)
        R.add("zcr", f"x={mat(x)};o1=zerocrossrate(x);",
              [np.array([[0.95]])])
        R.add("zcr", f"x={mat(x)};o1=zerocrossrate(x,"
                     f"'Method','comparison');",
              [np.array([[0.90]])])
        R.add("zcr", f"x={mat(x)};o1=zerocrossrate(x,"
                     f"'ZeroPositive',true);",
              [np.array([[0.90]])])
        R.add("zcr", f"x={mat(x)};o1=zerocrossrate(x,"
                     f"'InitialState',1);",
              [np.array([[0.90]])])

        # ---- audioFeatureExtractor / info / params ----
        # default object
        src = ("a=audioFeatureExtractor();"
               "o1=[a.OverlapLength a.SampleRate "
               "a.FeatureVectorLength numel(a.Window) "
               "a.mfcc a.spectralCentroid a.shortTimeEnergy];"
               "o2=a.Window(1:3);")
        win = hamming_periodic(1024).reshape(-1, 1)
        R.add("afe", src,
              [np.array([[512, 44100, 0, 1024, 0, 0, 0]]),
               win[:3]])
        # enabled features: order + lengths (documented
        # example: mfcc 1:13, delta 14:26, dd 27:39,
        # centroid 40, pitch 41, zcr 42, ste 43)
        src = ("a=audioFeatureExtractor('SampleRate',16000,"
               "'Window',hamming(480,'periodic'),"
               "'OverlapLength',320,'mfcc',true,"
               "'mfccDelta',true,'mfccDeltaDelta',true,"
               "'pitch',true,'spectralCentroid',true,"
               "'zerocrossrate',true,'shortTimeEnergy',true);"
               "idx=info(a);"
               "o1=[idx.mfcc idx.mfccDelta idx.mfccDeltaDelta "
               "idx.spectralCentroid idx.pitch "
               "idx.zerocrossrate idx.shortTimeEnergy "
               "a.FeatureVectorLength];")
        R.add("afe", src,
              [np.array([[*range(1, 44), 43]], float)])
        # all features at defaults: length 713 (documented)
        feats = ("linearSpectrum melSpectrum barkSpectrum "
                 "erbSpectrum mfcc mfccDelta mfccDeltaDelta "
                 "gtcc gtccDelta gtccDeltaDelta "
                 "spectralCentroid spectralCrest "
                 "spectralDecrease spectralEntropy "
                 "spectralFlatness spectralFlux "
                 "spectralKurtosis spectralRolloffPoint "
                 "spectralSkewness spectralSlope "
                 "spectralSpread pitch harmonicRatio "
                 "zerocrossrate shortTimeEnergy").split()
        src = ("a=audioFeatureExtractor("
               + ",".join(f"'{f}',true" for f in feats)
               + ");idx=info(a);o1=[a.FeatureVectorLength "
                 "idx.linearSpectrum(1) "
                 "idx.linearSpectrum(end) idx.melSpectrum(1) "
                 "idx.erbSpectrum(end) idx.gtcc(1) "
                 "idx.spectralCentroid idx.pitch "
                 "idx.shortTimeEnergy];")
        # linear 1:513 mel 514:545 bark 546:577 erb 578:620
        # mfcc 621:659 gtcc 660:698 spectral 699:709
        # pitch 710 hr 711 zcr 712 ste 713
        R.add("afe", src, [np.array(
            [[713, 1, 513, 514, 620, 660, 699, 710, 713]],
            float)])
        # info 'all' empties + params defaults
        src = ("a=audioFeatureExtractor('erbSpectrum',true);"
               "[idx,p]=info(a,'all');"
               "o1=[numel(idx.mfcc) idx.erbSpectrum(1) "
               "idx.erbSpectrum(end) p.erbSpectrum.NumBands "
               "p.erbSpectrum.FrequencyRange "
               "p.pitch.Range p.spectralFlux.NormType "
               "p.spectralRolloffPoint.Threshold "
               "p.mfcc.NumCoeffs p.zerocrossrate.Level];"
               "o2=[strcmp(p.pitch.Method,'NCF') "
               "strcmp(p.erbSpectrum.SpectrumType,'power') "
               "strcmp(p.melSpectrum.MelStyle,"
               "'oshaughnessy')];")
        R.add("afe", src,
              [np.array([[0, 1, 43, 43, 0, 22050, 50, 400,
                          2, 0.95, 13, 0]], float),
               np.array([[1, 1, 1]], float)])
        # setExtractorParameters round trip (assigned form)
        nb = int(rng.choice([10, 20, 40]))
        src = ("a=audioFeatureExtractor('SampleRate',16000,"
               "'melSpectrum',true,'pitch',true);"
               f"a=setExtractorParameters(a,'melSpectrum',"
               f"'NumBands',{nb});"
               "a=setExtractorParameters(a,'pitch',"
               "'Method','SRH','Range',[80 300]);"
               "[idx,p]=info(a);"
               "o1=[idx.melSpectrum(1) idx.melSpectrum(end) "
               "idx.pitch p.melSpectrum.NumBands "
               "p.pitch.Range];"
               "o2=strcmp(p.pitch.Method,'SRH');"
               "a=setExtractorParameters(a,'melSpectrum');"
               "[idx2,p2]=info(a);"
               "o3=[p2.melSpectrum.NumBands idx2.pitch];")
        R.add("afe", src,
              [np.array([[1, nb, nb + 1, nb, 80, 300]],
                        float),
               np.array([[1]], float),
               np.array([[32, 33]], float)])
        # SampleRate change moves dynamic erb defaults
        src = ("a=audioFeatureExtractor('erbSpectrum',true);"
               "a.SampleRate=16000;[idx,p]=info(a);"
               "o1=[p.erbSpectrum.NumBands "
               "p.erbSpectrum.FrequencyRange "
               "idx.erbSpectrum(end)];")
        R.add("afe", src,
              [np.array([[34, 0, 8000, 34]], float)])

        # ---- invalid inputs ----
        bad = [
            "o1=spectralCentroid([1;2;3],-8000);",
            "o1=spectralCentroid([1;2;3],8000,"
            "'SpectrumType','bogus');",
            "o1=spectralCentroid([1;2;3],8000,"
            "'Range',[3000 100]);",
            "o1=spectralCentroid([1;2;3],8000,"
            "'Range',[0 9000]);",
            "o1=spectralCentroid([1;2;3],[100 200]);",
            "o1=spectralFlux(ones(4,2),[0 100 200 300],"
            "'NormType',3);",
            "o1=spectralRolloffPoint(ones(4,2),"
            "[0 100 200 300],'Threshold',1.5);",
            "o1=spectralCentroid(ones(100,1),8000,"
            "'Window',ones(200,1));",
            "o1=spectralCentroid(ones(1000,1),8000,"
            "'Window',ones(100,1),'OverlapLength',100);",
            "o1=melSpectrogram(ones(1000,1),-1);",
            "o1=melSpectrogram(ones(1000,1),8000,"
            "'NumBands',0);",
            "o1=melSpectrogram(ones(1000,1),8000,"
            "'Window',ones(256,1),'FFTLength',128);",
            "o1=melSpectrogram(ones(1000,1),8000,"
            "'FrequencyRange',[0 9000]);",
            "o1=melSpectrogram(ones(1000,1),8000,"
            "'FilterBankNormalization','bogus');",
            "o1=pitch(ones(8000,1),16000,'Method','XYZ');",
            "o1=pitch(ones(8000,1),16000,'Range',[400 50]);",
            "o1=pitch(ones(8000,1),16000,"
            "'WindowLength',9000);",
            "o1=pitch(ones(8000,1),16000,"
            "'MedianFilterLength',0);",
            "o1=harmonicRatio(ones(100,1),8000,"
            "'Window',ones(200,1));",
            "o1=harmonicRatio(ones(1000,1),0);",
            "o1=zerocrossrate([1;-1;1],'Method','bogus');",
            "o1=zerocrossrate([1;-1;1],'WindowLength',0);",
            "o1=zerocrossrate(ones(10,1),'WindowLength',4,"
            "'OverlapLength',4);",
            "o1=zerocrossrate([1;-1;1],"
            "'TransitionEdge','sideways');",
            "a=audioFeatureExtractor('SampleRate',-1);",
            "a=audioFeatureExtractor('NoSuchProp',1);",
            "a=audioFeatureExtractor('mfcc',2);",
            "a=audioFeatureExtractor('Window',ones(10,1),"
            "'OverlapLength',10);",
            "a=audioFeatureExtractor('SpectralDescriptorInput',"
            "'bogus');",
            "a=audioFeatureExtractor();"
            "a=setExtractorParameters(a,'pitch',"
            "'Method','XYZ');",
            "a=audioFeatureExtractor();"
            "a=setExtractorParameters(a,'nope','X',1);",
            "o1=info(42);",
        ]
        for src in bad:
            R.add("invalid", src, "error")

    return R.report()


if __name__ == "__main__":
    tot = run()
    sys.exit(0 if tot[2] == 0 else 1)
