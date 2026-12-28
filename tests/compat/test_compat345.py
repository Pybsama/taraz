#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Step 345 guard: distribution-fit argument contract (D1 of
fuzz342-fa.md, REJECTED on the MathWorks docs).

The step-342 catalogue claimed name-value forms ('Alpha',
'Censoring', 'Frequency') on the eight core *fit functions.
MathWorks documents those functions positionally only --
normfit(x,alpha,censoring,freq,options), wblfit likewise
(R2026b page), gamfit likewise; no Name-Value Arguments
section exists on any of them.  Name-value Alpha/Censoring/
Frequency is the documented contract of mle and fitdist, not
of the distribution-specific fits.  So the 102 fuzz elements
are a catalogue error, not a defect: the name-value call must
raise EvalError, and the same quantities through the
documented positional form must match scipy / closed forms.

Real documented gaps fixed in ext_compat345 on the same
surface: wblfit's fifth positional options struct was
rejected, betafit's options struct was rejected, and the
other six fits silently ignored any fifth argument (5,
'bogus') instead of validating the options struct.
"""
import os
import sys
import unittest

import numpy as np
from scipy import stats as st
from scipy.optimize import minimize

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import mr  # noqa: E402


def env(src):
    return mr.run_source(src).env


def val(src, var="x"):
    return np.asarray(env(src)[var], dtype=float)


def lit(data):
    return "[" + " ".join(repr(float(v)) for v in data) + "]"


class TestNameValueRejected345(unittest.TestCase):
    def test_alpha_name_value_raises_all_eight(self):
        cases = [
            "normfit([1 2 3 4],'Alpha',0.1)",
            "expfit([1 2 3 4],'Alpha',0.1)",
            "wblfit([1 2 3 4],'Alpha',0.1)",
            "gamfit([1 2 3 4],'Alpha',0.1)",
            "lognfit([1 2 3 4],'Alpha',0.1)",
            "betafit([0.2 0.5 0.7],'Alpha',0.1)",
            "evfit([1 2 3 4],'Alpha',0.1)",
            "raylfit([1 2 3 4],'Alpha',0.1)",
        ]
        for expr in cases:
            with self.assertRaises(mr.EvalError, msg=expr):
                env(f"x={expr};")

    def test_censoring_frequency_name_value_raises(self):
        for expr in [
                "normfit([1 2 3 4],'Censoring',[0 0 0 1])",
                "normfit([1 2 3 4],'Frequency',[1 2 1 1])",
                "wblfit([1 2 3 4],'Frequency',[1 2 1 1])",
                "normfit([1 2 3 4],0.1,'Censoring',[0 0 0 1])"]:
            with self.assertRaises(mr.EvalError, msg=expr):
                env(f"x={expr};")

    def test_mle_name_value_is_the_documented_home(self):
        e = env("[x,y]=mle([1 2 3 4 5],'Alpha',0.1);")
        self.assertAlmostEqual(float(np.asarray(e["x"]).ravel()[0]),
                               3.0)
        e = env("x=mle([1 2 3 4],'Censoring',[0 0 0 1]);")
        self.assertEqual(np.asarray(e["x"]).size, 2)


class TestPositionalContract345(unittest.TestCase):
    def test_normfit_alpha_positional_exact(self):
        rng = np.random.default_rng(345)
        x = rng.normal(2.0, 3.0, 40)
        e = env(f"[a,b,c,d]={ 'normfit' }({lit(x)},0.1);")
        mu, s = float(np.mean(x)), float(np.std(x, ddof=1))
        n = len(x)
        t = st.t.ppf(0.95, n - 1)
        self.assertAlmostEqual(float(e["a"].ravel()[0]), mu, places=12)
        self.assertAlmostEqual(float(e["b"].ravel()[0]), s, places=12)
        np.testing.assert_allclose(
            e["c"].ravel(),
            [mu - t * s / np.sqrt(n), mu + t * s / np.sqrt(n)],
            rtol=1e-10)
        np.testing.assert_allclose(
            e["d"].ravel(),
            [s * np.sqrt((n - 1) / st.chi2.ppf(0.95, n - 1)),
             s * np.sqrt((n - 1) / st.chi2.ppf(0.05, n - 1))],
            rtol=1e-10)

    def test_normfit_censoring_frequency_positional_vs_scipy(self):
        x = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
        cens = np.array([0, 0, 0, 0, 1, 1], dtype=float)
        freq = np.array([1, 2, 1, 1, 1, 1], dtype=float)
        e = env(f"[a,b]=normfit({lit(x)},[],{lit(cens)},"
                f"{lit(freq)});")
        xe = np.repeat(x, freq.astype(int))
        ce = np.repeat(cens, freq.astype(int))

        def nll(p):
            mu, sg = p[0], np.exp(p[1])
            z = (xe - mu) / sg
            return float(np.sum(0.5 * z[ce == 0] ** 2
                                + np.log(sg)
                                + 0.5 * np.log(2 * np.pi))
                         - np.sum(st.norm.logsf(z[ce == 1])))

        ref = minimize(nll, [3.0, 0.0], method="Nelder-Mead",
                       options={"xatol": 1e-12, "fatol": 1e-12})
        self.assertAlmostEqual(float(e["a"].ravel()[0]),
                               float(ref.x[0]), places=6)
        self.assertAlmostEqual(float(e["b"].ravel()[0]),
                               float(np.exp(ref.x[1])), places=6)

    def test_other_fits_alpha_positional_vs_scipy(self):
        rng = np.random.default_rng(7)
        pos = rng.gamma(2.0, 1.5, 60) + 0.1
        beta = rng.beta(2.0, 5.0, 60)
        # expfit: exact chi-square pivot
        e = env(f"[a,b]=expfit({lit(pos)},0.1);")
        total, n = float(np.sum(pos)), len(pos)
        self.assertAlmostEqual(float(e["a"].ravel()[0]),
                               total / n, places=12)
        np.testing.assert_allclose(
            e["b"].ravel(),
            [2 * total / st.chi2.ppf(0.95, 2 * n),
             2 * total / st.chi2.ppf(0.05, 2 * n)], rtol=1e-10)
        # raylfit closed form
        e = env(f"[a,b]=raylfit({lit(pos)},0.1);")
        self.assertAlmostEqual(
            float(e["a"].ravel()[0]),
            float(np.sqrt(np.sum(pos ** 2) / (2 * n))), places=12)
        # gamfit / wblfit / betafit / evfit / lognfit parmhat = MLE
        refs = [
            ("gamfit", pos, (lambda p: (p[0], p[2]))(
                st.gamma.fit(pos, floc=0))),
            ("wblfit", pos, (lambda p: (p[2], p[0]))(
                st.weibull_min.fit(pos, floc=0))),
            ("betafit", beta, st.beta.fit(beta, floc=0,
                                          fscale=1)[:2]),
            ("evfit", pos,
             (lambda p: (p[0], p[1]))(st.gumbel_r.fit(-pos))
             and (-st.gumbel_r.fit(-pos)[0],
                  st.gumbel_r.fit(-pos)[1])),
            ("lognfit", pos,
             (float(np.mean(np.log(pos))),
              float(np.std(np.log(pos), ddof=1)))),
        ]
        for name, data, ref in refs:
            if name == "lognfit":
                e = env(f"[a,b]=lognfit({lit(data)},0.1);")
                got = np.array([e["a"].ravel()[0],
                                e["b"].ravel()[0]])
            else:
                got = val(f"x={name}({lit(data)},0.1);").ravel()
            np.testing.assert_allclose(
                got[:2], np.asarray(ref, float)[:2],
                rtol=1e-4, err_msg=name)

    def test_alpha_widens_ci(self):
        for expr in ["normfit([1 2 3 4 5],%s)",
                     "expfit([1 2 3 4 5],%s)",
                     "gamfit([1 2 3 4 5],%s)"]:
            narrow = env("[a,b]=" + expr % "0.2" + ";")
            wide = env("[a,b]=" + expr % "0.01" + ";")
            # second output is a CI (normfit: sigmaHat; use b of
            # exp/gam, and for normfit compare via 4 outputs below)
            if "normfit" in expr:
                narrow = env("[a,b,c,d]=normfit([1 2 3 4 5],0.2);")
                wide = env("[a,b,c,d]=normfit([1 2 3 4 5],0.01);")
                self.assertGreater(float(np.diff(
                    wide["c"].ravel())[0]),
                    float(np.diff(narrow["c"].ravel())[0]))
            else:
                self.assertGreater(
                    float(np.diff(wide["b"].ravel(), axis=0).max()),
                    float(np.diff(narrow["b"].ravel(), axis=0).max()))


class TestOptionsPositional345(unittest.TestCase):
    def test_wblfit_betafit_options_struct_accepted(self):
        plain = val("[x,y]=wblfit([1 2 3 4]);")
        with_opt = val(
            "o=statset('Display','off');"
            "[x,y]=wblfit([1 2 3 4],[],[],[],o);")
        np.testing.assert_allclose(with_opt, plain, rtol=1e-12)
        plain = val("[x,y]=betafit([0.2 0.5 0.7 0.4]);")
        with_opt = val(
            "o=statset('Display','off');"
            "[x,y]=betafit([0.2 0.5 0.7 0.4],0.05,o);")
        np.testing.assert_allclose(with_opt, plain, rtol=1e-12)

    def test_options_validated_all_eight(self):
        bad = [
            "normfit([1 2 3 4],[],[],[],5)",
            "normfit([1 2 3 4],[],[],[],'bogus')",
            "expfit([1 2 3 4],[],[],[],5)",
            "gamfit([1 2 3 4],[],[],[],5)",
            "lognfit([1 2 3 4],[],[],[],5)",
            "evfit([1 2 3 4],[],[],[],5)",
            "raylfit([1 2 3 4],[],[],[],5)",
            "wblfit([1 2 3 4],[],[],[],5)",
            "betafit([0.2 0.5 0.7],0.05,5)",
        ]
        for expr in bad:
            with self.assertRaises(mr.EvalError, msg=expr):
                env(f"x={expr};")
        # struct and [] accepted on the six core five-arg fits
        for name, data in [("normfit", "[1 2 3 4]"),
                           ("expfit", "[1 2 3 4]"),
                           ("gamfit", "[1 2 3 4]"),
                           ("lognfit", "[1 2 3 4]"),
                           ("evfit", "[1 2 3 4]"),
                           ("raylfit", "[1 2 3 4]")]:
            env(f"o=statset('Display','off');"
                f"x={name}({data},[],[],[],o);")
            env(f"x={name}({data},[],[],[],[]);")


if __name__ == "__main__":
    unittest.main()
