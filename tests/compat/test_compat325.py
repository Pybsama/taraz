#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 325 guard (Lane 1): signal defects D1-D5 from
fuzz322-fa.md, closed in ext_compat325.py.

Witnesses are the documented MathWorks contracts catalogued
there (the minimal reproductions verbatim), checked against
independent scipy.signal references and closed forms in this
file: cheby1+filtfilt decimation, sosfreqz, firwin with
scale=False, windows.triang, and the filtfilt length rule.
Forms already exact before the step (decimate 'fir', freqz
b/a, fir1 scaled, triang odd, filtfilt long input) are pinned
as preserved.  Every D1-D5 test below was red before
ext_compat325 (the same assertions are the expectedFailure
pins in test_fuzz322.py).
"""
import os
import sys
import unittest

import numpy as np
from scipy import signal as sg

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var])


def col_literal(x):
    return "[" + " ".join(repr(float(t)) for t in x) + "]'"


def mat_literal(m):
    return "[" + "; ".join(
        " ".join(repr(float(t)) for t in row) for row in m) + "]"


class TestD1Decimate(unittest.TestCase):
    def test_minimal_reproduction(self):
        got = val("x=decimate(sin((0:47)'),3);").ravel()
        np.testing.assert_allclose(
            got[:4], [-0.0209, 0.0028, 0.0115, -0.0195],
            atol=5e-5)
        x = np.sin(np.arange(48.0))
        b, a = sg.cheby1(8, 0.05, 0.8 / 3)
        np.testing.assert_allclose(
            got, sg.filtfilt(b, a, x)[::3], atol=1e-12)

    def test_seeded_vs_scipy_and_explicit_iir(self):
        rng = np.random.default_rng(325)
        x = rng.standard_normal(96)
        for r in (2, 3, 4):
            ref = sg.decimate(x, r, zero_phase=True)
            for suffix in ("", ",'iir'"):
                got = val(f"x=decimate({col_literal(x)},{r}"
                          f"{suffix});").ravel()
                np.testing.assert_allclose(got, ref, atol=1e-9)

    def test_order_argument_and_row_orientation(self):
        rng = np.random.default_rng(7)
        x = rng.standard_normal(120)
        b, a = sg.cheby1(4, 0.05, 0.8 / 3)
        ref = sg.filtfilt(b, a, x)[::3]
        got = val(f"x=decimate({col_literal(x)},3,4);")
        self.assertEqual(got.shape, (40, 1))
        np.testing.assert_allclose(got.ravel(), ref, atol=1e-12)
        row = val("x=decimate(sin(0:47),3);")
        self.assertEqual(row.shape, (1, 16))
        np.testing.assert_allclose(
            row.ravel(),
            val("x=decimate(sin((0:47)'),3);").ravel(),
            atol=1e-12)

    def test_fir_form_preserved(self):
        rng = np.random.default_rng(11)
        x = rng.standard_normal(96)
        got = val(f"x=decimate({col_literal(x)},3,'fir');").ravel()
        np.testing.assert_allclose(
            got, sg.decimate(x, 3, ftype="fir", zero_phase=True),
            atol=1e-12)
        got_n = val(f"x=decimate({col_literal(x)},3,30,'fir');")
        np.testing.assert_allclose(
            got_n.ravel(),
            sg.decimate(x, 3, n=30, ftype="fir",
                        zero_phase=True), atol=1e-12)

    def test_short_and_invalid(self):
        # length 24 is not more than 3*8: the filtfilt rule
        with self.assertRaises(mr.EvalError):
            env("x=decimate(sin((0:23)'),3);")
        self.assertEqual(
            val("x=decimate(sin((0:24)'),2);").shape, (13, 1))
        for src in ("x=decimate(ones(1,96),0);",
                    "x=decimate(ones(1,96),3,'bogus');",
                    "x=decimate(ones(1,96),3,0);",
                    "x=decimate(ones(4,24),3);"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestD2FreqzSos(unittest.TestCase):
    SOS = sg.butter(4, 0.4, output="sos")

    def test_minimal_reproduction(self):
        got = val("[z,p,k]=butter(4,0.4); sos=zp2sos(z,p,k);"
                  " x=freqz(sos,8);").ravel()
        _, ref = sg.sosfreqz(self.SOS, worN=8)
        np.testing.assert_allclose(got, ref, atol=1e-9)

    def test_n_fs_w_and_whole_forms(self):
        lit = mat_literal(self.SOS)
        w_ref, h_ref = sg.sosfreqz(self.SOS, worN=16)
        got = val(f"[h,w]=freqz({lit},16); x=[h w];")
        np.testing.assert_allclose(got[:, 0], h_ref, atol=1e-12)
        np.testing.assert_allclose(got[:, 1], w_ref, atol=1e-12)
        # fs: second output is f in Hz, h unchanged
        got = val(f"[h,f]=freqz({lit},16,8000); x=[h f];")
        np.testing.assert_allclose(got[:, 0], h_ref, atol=1e-12)
        np.testing.assert_allclose(
            got[:, 1], w_ref / (2 * np.pi) * 8000, atol=1e-9)
        # w vector, and f vector with fs
        w = np.array([0.0, 0.3, 1.1, 2.9])
        _, h_w = sg.sosfreqz(self.SOS, worN=w)
        got = val(f"[h,ww]=freqz({lit},[0 0.3 1.1 2.9]);"
                  " x=[h ww];")
        np.testing.assert_allclose(got[:, 0], h_w, atol=1e-12)
        np.testing.assert_allclose(got[:, 1], w, atol=1e-12)
        got = val(f"[h,f]=freqz({lit},[0 1000 2000],8000);"
                  " x=[h f];")
        _, h_f = sg.sosfreqz(
            self.SOS, worN=2 * np.pi * np.array([0, 1000, 2000])
            / 8000)
        np.testing.assert_allclose(got[:, 0], h_f, atol=1e-12)
        np.testing.assert_allclose(
            got[:, 1], [0, 1000, 2000], atol=1e-12)
        # 'whole' in either position, with and without fs
        for call in (f"freqz({lit},16,'whole')",
                     f"freqz({lit},'whole',16)"):
            got = val(f"[h,w]= {call}; x=[h w];")
            w_whole = 2 * np.pi * np.arange(16) / 16
            _, h_whole = sg.sosfreqz(self.SOS, worN=w_whole)
            np.testing.assert_allclose(
                got[:, 0], h_whole, atol=1e-12)
            np.testing.assert_allclose(
                got[:, 1], w_whole, atol=1e-12)
        got = val(f"[h,f]=freqz({lit},16,'whole',8000); x=f;")
        np.testing.assert_allclose(
            got.ravel(), 8000 * np.arange(16) / 16, atol=1e-9)
        # default and empty n are 512 points
        self.assertEqual(val(f"x=freqz({lit});").shape, (512, 1))
        self.assertEqual(
            val(f"x=freqz({lit},[]);").shape, (512, 1))

    def test_seeded_sections_vs_formula(self):
        rng = np.random.default_rng(322)
        sos = rng.standard_normal((5, 6))
        sos[:, 3] = 1.0
        w = np.linspace(0, np.pi, 33)
        e = np.exp(-1j * w)
        ref = np.ones(len(w), dtype=complex)
        for row in sos:
            ref *= (row[0] + row[1] * e + row[2] * e ** 2) / \
                (row[3] + row[4] * e + row[5] * e ** 2)
        got = val(f"x=freqz({mat_literal(sos)},"
                  f"{col_literal(w)}');").ravel()
        np.testing.assert_allclose(got, ref, atol=1e-12)

    def test_ba_form_and_single_row_preserved(self):
        got = val("[h,w]=freqz([1 1]/2,1,4); x=h;").ravel()
        w = np.pi * np.arange(4) / 4
        np.testing.assert_allclose(
            got, (1 + np.exp(-1j * w)) / 2, atol=1e-12)
        # a 1-by-6 input is a numerator vector, as documented:
        # freqz(b, 8) reads 8 as the denominator a
        got = val("x=freqz([1 0 0 1 -0.5 0],8);").ravel()
        w = np.pi * np.arange(512) / 512
        b = np.array([1, 0, 0, 1, -0.5, 0], dtype=float)
        ref = np.exp(-1j * np.outer(w, np.arange(6))) @ b / 8
        np.testing.assert_allclose(got, ref, atol=1e-12)

    def test_invalid_sos(self):
        for src in ("x=freqz([1 0 0 0 0 0; 1 0 0 1 0 0],8);",
                    f"x=freqz({mat_literal(self.SOS)},1);",
                    f"x=freqz({mat_literal(self.SOS)},8,-1);",
                    f"x=freqz({mat_literal(self.SOS)},"
                    "[0 1],'whole');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestD3Fir1Scale(unittest.TestCase):
    def test_minimal_reproduction(self):
        np.testing.assert_allclose(
            val("x=fir1(10,0.4,'noscale');"),
            sg.firwin(11, 0.4, scale=False).reshape(1, -1),
            atol=1e-12)
        # noscale really removes the DC-gain normalisation
        got = val("x=fir1(10,0.4,'noscale');")
        self.assertGreater(abs(np.sum(got) - 1), 1e-3)
        np.testing.assert_allclose(
            np.sum(val("x=fir1(10,0.4,'scale');")), 1.0,
            atol=1e-12)

    def test_ftypes_and_positions(self):
        cases = [
            ("fir1(10,0.4,'high','noscale')",
             sg.firwin(11, 0.4, pass_zero=False, scale=False)),
            ("fir1(10,0.4,'noscale','high')",
             sg.firwin(11, 0.4, pass_zero=False, scale=False)),
            # firwin pass_zero is "DC in the passband":
            # bandpass False, bandstop True
            ("fir1(20,[0.2 0.6],'noscale')",
             sg.firwin(21, [0.2, 0.6], pass_zero=False,
                       scale=False)),
            ("fir1(20,[0.2 0.6],'stop','noscale')",
             sg.firwin(21, [0.2, 0.6], pass_zero=True,
                       scale=False)),
            ("fir1(20,[0.2 0.6],'noscale','bandpass')",
             sg.firwin(21, [0.2, 0.6], pass_zero=False,
                       scale=False)),
            # odd order with passband to Nyquist bumps to 10
            ("fir1(9,0.4,'high','noscale')",
             sg.firwin(11, 0.4, pass_zero=False, scale=False)),
        ]
        for call, ref in cases:
            np.testing.assert_allclose(
                val(f"x={call};"), ref.reshape(1, -1),
                atol=1e-12, err_msg=call)

    def test_window_positions_and_scale_preserved(self):
        ref = sg.firwin(11, 0.4, window="hann", scale=False)
        for call in ("fir1(10,0.4,hann(11),'noscale')",
                     "fir1(10,0.4,'noscale',hann(11))",
                     "fir1(10,0.4,'low',hann(11),'noscale')"):
            np.testing.assert_allclose(
                val(f"x={call};"), ref.reshape(1, -1),
                atol=1e-12, err_msg=call)
        plain = val("x=fir1(10,0.4);")
        for call in ("fir1(10,0.4,'scale')",
                     "fir1(10,0.4,'low','scale')"):
            np.testing.assert_array_equal(
                val(f"x={call};"), plain)

    def test_invalid(self):
        for src in ("x=fir1(10,0.4,'scale','noscale');",
                    "x=fir1(10,0.4,'bogus','noscale');",
                    "x=fir1(10,0.4,'noscale','noscale',"
                    "hann(11),hann(11));"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestD4Triang(unittest.TestCase):
    def test_minimal_reproduction(self):
        np.testing.assert_allclose(
            val("x=triang(4);").ravel(),
            [0.25, 0.75, 0.75, 0.25], atol=1e-15)

    def test_even_vs_scipy_and_odd_preserved(self):
        for length in (2, 4, 6, 16, 100):
            np.testing.assert_allclose(
                val(f"x=transpose(triang({length}));"),
                [sg.windows.triang(length)], atol=1e-12)
        for length in (1, 3, 5, 15):
            k = np.arange(1, length + 1)
            ref = np.minimum(2 * k, 2 * (length - k + 1)) \
                / (length + 1)
            np.testing.assert_allclose(
                val(f"x=triang({length});").ravel(), ref,
                atol=1e-12)
        self.assertEqual(val("x=triang(0);").shape, (0, 1))
        np.testing.assert_allclose(
            val("x=window(@triang,4);").ravel(),
            [0.25, 0.75, 0.75, 0.25], atol=1e-15)
        np.testing.assert_allclose(
            val("x=window(@hann,5);").ravel(),
            [0, 0.5, 1, 0.5, 0], atol=1e-12)

    def test_invalid(self):
        for src in ("x=triang(-4);", "x=triang(2.5);",
                    "x=triang('a');"):
            with self.assertRaises(mr.EvalError, msg=src):
                env(src)


class TestD5Filtfilt(unittest.TestCase):
    def test_minimal_reproduction(self):
        with self.assertRaises(mr.EvalError):
            env("x=filtfilt([1 1],[1 -0.5],[1;2]);")

    def test_boundary_by_order(self):
        # order 1: length 3 errors, length 4 works
        with self.assertRaises(mr.EvalError):
            env("x=filtfilt([1 1],[1 -0.5],[1;2;3]);")
        x = np.array([1.0, 2.0, 3.0, 4.0])
        got = val("x=filtfilt([1 1],[1 -0.5],[1;2;3;4]);")
        np.testing.assert_allclose(
            got.ravel(),
            sg.filtfilt([1, 1], [1, -0.5], x, padlen=3),
            atol=1e-12)
        # order 2 from b: length 6 errors, length 7 works;
        # order from a alone counts too
        with self.assertRaises(mr.EvalError):
            env("x=filtfilt([0.25 0.5 0.25],1,ones(6,1));")
        self.assertEqual(
            val("x=filtfilt([0.25 0.5 0.25],1,"
                "ones(7,1));").shape, (7, 1))
        with self.assertRaises(mr.EvalError):
            env("x=filtfilt(1,[1 -0.5 0.25],ones(1,6));")
        # matrix: the signal axis is the rows
        with self.assertRaises(mr.EvalError):
            env("x=filtfilt([1 1],[1 -0.5],ones(3,5));")
        self.assertEqual(
            val("x=filtfilt([1 1],[1 -0.5],"
                "ones(4,5));").shape, (4, 5))

    def test_long_input_preserved(self):
        rng = np.random.default_rng(5)
        x = rng.standard_normal(60)
        b, a = sg.butter(2, 0.2)
        got = val(f"[b,a]=butter(2,0.2);"
                  f" x=filtfilt(b,a,{col_literal(x)});")
        np.testing.assert_allclose(
            got.ravel(), sg.filtfilt(b, a, x), atol=1e-12)
        # order 0: even a single sample is long enough
        np.testing.assert_allclose(
            val("x=filtfilt(2,1,3);"), [[12.0]], atol=1e-12)


if __name__ == "__main__":
    unittest.main()
