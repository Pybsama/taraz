#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for the linspace/logspace contract (Plan-2 step 157).

MathWorks linspace/logspace pages document, for both functions:
default n is 100 (linspace) / 50 (logspace); n == 1 returns the
end point (x2, resp. 10^b -- pi itself for logspace(a, pi, 1));
n zero or negative returns an empty 1-by-0 matrix (no error);
non-integer n rounds down to floor(n) points.  logspace(a, pi)
spans 10^a..pi, and both functions accept complex endpoints
(logspace's own example builds points between 10^(1+2i) and
10^(5+5i)); linspace also accepts datetime and duration scalar
endpoints.  n itself is a real numeric scalar, so a complex,
infinite, NaN or non-scalar n is a deliberate error, never a raw
Python exception leaking through.

Before this step Taraz gave logspace 100 default points, raised
on negative n, and crashed with raw TypeError/ValueError on
complex linspace endpoints and on complex/infinite/NaN n, and
rejected datetime/duration endpoints outright.
"""
import unittest

import numpy as np

from mr import EvalError, run_source


def val(src, var="r"):
    return run_source(src).env[var]


class TestLinspaceLogspace157(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(val("r = length(linspace(0, 1));")[0, 0], 100)
        self.assertEqual(val("r = length(logspace(0, 2));")[0, 0], 50)
        self.assertEqual(val("r = length(logspace(0, pi));")[0, 0], 50)

    def test_negative_and_zero_n_empty(self):
        for src in ("r = linspace(0, 1, -3);", "r = linspace(0, 1, 0);",
                    "r = logspace(0, 2, -1);", "r = logspace(0, 2, 0);",
                    "r = linspace(0, 1, -0.5);"):
            self.assertEqual(val(src).shape, (1, 0), src)

    def test_floor_and_single_point(self):
        self.assertTrue(np.allclose(val("r = linspace(0, 1, 2.9);"),
                                    [[0, 1]]))
        self.assertTrue(np.allclose(val("r = logspace(0, 2, 3.9);"),
                                    [[1, 10, 100]]))
        self.assertTrue(np.allclose(val("r = linspace(5, 9, 1);"), [[9]]))
        self.assertTrue(np.allclose(val("r = logspace(0, 2, 1);"),
                                    [[100]]))
        self.assertAlmostEqual(val("r = logspace(0, pi, 1);")[0, 0],
                               np.pi)

    def test_complex_endpoints(self):
        r = val("r = linspace(1+1i, 3+5i, 3);")
        self.assertTrue(np.allclose(r, [[1 + 1j, 2 + 3j, 3 + 5j]]))
        r = val("r = linspace(1+1i, 3+5i, 1);")
        self.assertTrue(np.allclose(r, [[3 + 5j]]))
        r = val("r = logspace(1+2i, 5+5i, 8);")
        self.assertEqual(r.shape, (1, 8))
        self.assertTrue(np.allclose(r[0, 0], 10 ** (1 + 2j)))
        self.assertTrue(np.allclose(r[0, -1], 10 ** (5 + 5j)))

    def test_datetime_duration_endpoints(self):
        r = val("t = linspace(datetime(2026,1,1),"
                " datetime(2026,1,11), 3); r = day(t);")
        self.assertTrue(np.allclose(r, [[1, 6, 11]]))
        r = val("d = linspace(hours(0), hours(10), 3); r = hours(d);")
        self.assertTrue(np.allclose(r, [[0, 5, 10]]))
        r = val("t = linspace(datetime(2026,1,1),"
                " datetime(2026,1,11), 1); r = day(t);")
        self.assertTrue(np.allclose(r, [[11]]))
        r = val("t = linspace(datetime(2026,1,1),"
                " datetime(2026,1,11), -2); r = size(t);")
        self.assertTrue(np.allclose(r, [[1, 0]]))

    def test_bad_n_deliberate_error(self):
        for src in ("r = linspace(0, 1, 3+1i);",
                    "r = linspace(0, 1, Inf);",
                    "r = linspace(0, 1, NaN);",
                    "r = logspace(0, 2, Inf);",
                    "r = linspace(0, 1, [3 4]);",
                    "r = linspace(datetime(2026,1,1), hours(3), 3);",
                    "r = logspace(datetime(2026,1,1),"
                    " datetime(2026,1,11), 3);"):
            with self.assertRaises(EvalError, msg=src):
                run_source(src)


if __name__ == "__main__":
    unittest.main()
