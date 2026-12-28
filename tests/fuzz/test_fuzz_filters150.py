#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for Lane-2 filter fuzz (step 150).

Witness: seeded differential fuzzing of butter2 / cheby1 /
freqz2 (ext_phase218_filters.py) against SciPy (scipy.signal),
900 design [b,a] + 300 [z,p,k] + 600 freqz2 + 25 validation
cases per seed. Before the fix: 1825 cases/seed, mismatches
214 (seed 150150) / 209 (777) / 205 (42) = 628 of 5475.
After the fix: 0 mismatches on all three seeds. Excluded as
fuzz artifact, not a defect: a 1-element w vector is a scalar
in MATLAB semantics and means n (7 cases in the first run).

Defects fixed in ext_phase218_filters.py:
1. cheby1 with tiny Rp (below ~1e-15 dB, e.g. 1e-20) silently
   returned NaN coefficients / poles / gain in [b,a], [z,p,k]
   and [A,B,C,D] forms alike (eps underflows to 0 inside
   SciPy), leaking RuntimeWarnings to stderr. Any non-finite
   design result is now the deliberate Persian EvalError.
2. freqz2 with an empty frequency vector errored; MATLAB and
   SciPy return empty outputs. Now empty in, empty out
   (also with fs).
3. freqz2 n was uncapped: freqz2([1],1,1e9) leaked a raw
   MemoryError (OOM under a 2 GiB rlimit). n is now capped
   at 10,000,000 with a deliberate error, and the response
   computation is row-chunked so long coefficient vectors at
   many frequencies no longer build a len(w) x len(b) outer
   product (bit-identical results).
"""
import unittest

import numpy as np
from scipy import signal

import mr


def env(src):
    return mr.run_source(src).env


class TestSeededAgreement(unittest.TestCase):
    """Fixed-seed regression subset: Taraz vs SciPy."""

    def test_design_subset(self):
        rng = np.random.default_rng(150150)
        for i in range(40):
            n = int(rng.integers(1, 13))
            analog = rng.random() < 0.3
            pair = rng.random() < 0.4
            if analog:
                lo = 10 ** rng.uniform(-4, 4)
                wn = [lo, lo * rng.uniform(1.1, 100)] if pair else [lo]
            else:
                wn = sorted(rng.uniform(0.01, 0.99, 2)) if pair \
                    else [float(rng.uniform(0.001, 0.999))]
            ftype = rng.choice(["bandpass", "stop"]) if pair \
                else rng.choice(["low", "high"])
            rp = float(10 ** rng.uniform(-25, 1.3))
            wn_src = "[" + " ".join(repr(x) for x in wn) + "]" \
                if pair else repr(wn[0])
            tail = f", '{ftype}'" + (", 's');" if analog else ");")
            btype = {"low": "lowpass", "high": "highpass",
                     "bandpass": "bandpass",
                     "stop": "bandstop"}[ftype]
            wn_arg = wn if pair else wn[0]
            for name, make in [
                    ("butter2", lambda: signal.butter(
                        n, wn_arg, btype=btype, analog=analog)),
                    ("cheby1", lambda: signal.cheby1(
                        n, rp, wn_arg, btype=btype, analog=analog))]:
                args = f"{n}, {rp!r}, {wn_src}" if name == "cheby1" \
                    else f"{n}, {wn_src}"
                src = f"[b, a] = {name}({args}{tail}"
                try:
                    b_e, a_e = make()
                    ref_finite = np.all(np.isfinite(b_e)) \
                        and np.all(np.isfinite(a_e))
                except Exception:
                    ref_finite = False
                if not ref_finite:
                    with self.assertRaises(mr.EvalError, msg=src):
                        env(src)
                    continue
                e = env(src)
                wdt = max(len(b_e), len(a_e))
                np.testing.assert_allclose(
                    np.asarray(e["b"]).ravel(),
                    np.pad(b_e, (wdt - len(b_e), 0)),
                    rtol=1e-9, atol=1e-300, err_msg=src)
                np.testing.assert_allclose(
                    np.asarray(e["a"]).ravel(),
                    np.pad(a_e, (wdt - len(a_e), 0)),
                    rtol=1e-9, atol=1e-300, err_msg=src)

    def test_freqz2_subset(self):
        rng = np.random.default_rng(150)
        for i in range(24):
            b = rng.normal(size=int(rng.integers(1, 7)))
            a = rng.normal(size=int(rng.integers(1, 7)))
            a[0] = 1.0
            b_src = "[" + " ".join(repr(x) for x in b) + "]"
            a_src = "[" + " ".join(repr(x) for x in a) + "]"
            form = i % 4
            if form == 0:
                npts = int(rng.integers(1, 300))
                src = f"[h,w,m,ph]=freqz2({b_src},{a_src},{npts});"
                kw = dict(worN=npts)
            elif form == 1:
                npts = int(rng.integers(1, 300))
                src = (f"[h,w,m,ph]=freqz2({b_src},{a_src},"
                       f"{npts},'whole',8000);")
                kw = dict(worN=npts, whole=True, fs=8000)
            elif form == 2:
                wv = rng.uniform(-4 * np.pi, 4 * np.pi, 17)
                src = (f"[h,w,m,ph]=freqz2({b_src},{a_src},["
                       + " ".join(repr(x) for x in wv) + "]);")
                kw = dict(worN=wv)
            else:
                fv = rng.uniform(0, 8000, 17)
                src = (f"[h,w,m,ph]=freqz2({b_src},{a_src},["
                       + " ".join(repr(x) for x in fv) + "],8000);")
                kw = dict(worN=fv, fs=8000)
            w_e, h_e = signal.freqz(b, a, **kw)
            e = env(src)
            scale = max(1.0, float(np.max(np.abs(h_e))))
            np.testing.assert_allclose(
                np.asarray(e["h"]).ravel(), h_e,
                rtol=1e-9, atol=1e-11 * scale, err_msg=src)
            np.testing.assert_allclose(
                np.asarray(e["w"]).ravel(), w_e,
                rtol=1e-12, atol=1e-12, err_msg=src)
            np.testing.assert_allclose(
                np.asarray(e["m"]).ravel(),
                20 * np.log10(np.maximum(np.abs(h_e), 1e-300)),
                rtol=1e-9, atol=1e-9, err_msg=src)


class TestDefects(unittest.TestCase):
    def test_cheby1_tiny_rp_not_silent_nan(self):
        for src in ["[b,a]=cheby1(2,1e-300,0.5);",
                    "[b,a]=cheby1(2,1e-20,0.5);",
                    "[b,a]=cheby1(5,1e-17,[0.2 0.8],'stop');",
                    "[z,p,k]=cheby1(2,1e-20,0.5);",
                    "[A,B,C,D]=cheby1(2,1e-20,0.5);",
                    "[b,a]=cheby1(2,1e-20,100,'s');"]:
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)
        # Just above the underflow threshold still designs.
        e = env("[b,a]=cheby1(2,0.001,0.5);")
        b_e, a_e = signal.cheby1(2, 0.001, 0.5)
        np.testing.assert_allclose(e["b"], [b_e], rtol=1e-10)
        np.testing.assert_allclose(e["a"], [a_e], rtol=1e-10)

    def test_freqz2_empty_w(self):
        for src in ["[h,w,m,ph]=freqz2([1 1],1,zeros(0,1));",
                    "[h,w,m,ph]=freqz2([1 1],1,zeros(1,0),8000);"]:
            e = env(src)
            for key in "hw":
                self.assertEqual(np.asarray(e[key]).shape, (0, 1),
                                 msg=src)

    def test_freqz2_huge_n_rejected(self):
        for src in ["[h,w]=freqz2([1],1,1000000000);",
                    "[h,w]=freqz2([1],1,10000001);"]:
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


if __name__ == "__main__":
    unittest.main()
