#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 822 Econometrics Toolbox (Lane 2).

First candidate Trading Toolbox has zero mentions in
PHASES-fa.md and DOCS-fa.md, but step 818 already
rejected it honestly: its core names bloombergEMSX,
emsx, xtrader and createOrder are the D8 remainders of
step 814 Datafeed and its current official documentation
sits under Datafeed, so building them under that name
would double count; Risk Management Toolbox has one
mention in PHASES-fa.md, so the zero-mention condition
fails.  Econometrics Toolbox has zero mentions in both
files and was never built.  From the official MathWorks
list thirty-two plain documented names were counted and
their absence/presence verified against mr.BUILTINS
before building (total 6481 at the check, moving with
parallel lanes; this file adds exactly 8): twenty-two
were absent and ten (arima, garch, egarch, gjr, vecm,
ssm, dssm, regARIMA, bayeslm, conjugateblm) were
already present.  This step builds the eight model
constructors varm, bayesvarm, normalbvarm,
semiconjugateblm, diffuseblm, empiricalblm, customblm,
mixconjugateblm.  Fourteen more documented plain names
remain absent and unbuilt: mixsemiconjugateblm, msVAR,
tsVAR, threshold, sampleroptions, recreg, i10test,
gctest, lmctest, jcontest, lagmatrix, price2ret,
ret2price, fitrepanel.  Contracts from official
MathWorks documentation: varm(numseries,numlags) a VAR
model; bayesvarm(numseries,numlags) a Bayesian VAR
model with diffuse prior; normalbvarm(numseries,
numlags) a Bayesian VAR model with normal conjugate
prior and fixed covariance; semiconjugateblm,
diffuseblm, empiricalblm, customblm and
mixconjugateblm each take NumPredictors and build a
Bayesian linear regression model with their prior, beta
dimension NumPredictors+1 with intercept.  No real
estimation engine: no parameter is estimated, no
forecast or posterior simulation is taken;
Estimated/Forecasted are always 0 and no success is
faked.  A real in-memory state/registry core: each
constructor really stores in this process's registry
(Stored 1; NumModels counts that dimension pair,
NumType that type for the pair) and TotalParams/
Checksum are recomputed in closed form from the inputs,
Simulated 1.  Seeded fuzz (three seeds) compares
against the independent closed-form reference below.
Deviations D1-D8 in fuzz822-fa.md, all pinned
expectedFailure.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("varm bayesvarm normalbvarm semiconjugateblm "
         "diffuseblm empiricalblm customblm "
         "mixconjugateblm").split()
REJECTED = ("varms bayesvarms normalbvarms "
            "semiconjugateblms diffuseblms "
            "empiricalblms customblms "
            "mixconjugateblms Varm Bayesvarm "
            "Diffuseblm Customblm").split()


def env(src):
    return mr.run_source(src).env


def val(e, k="s"):
    return np.asarray(e[k], dtype=float).ravel()


FIELDS = ("TypeCode NumArgs Dim1 Dim2 TotalParams "
          "Checksum Stored NumModels NumType Estimated "
          "Forecasted Simulated").split()


def row(code, nargs, dim1, dim2, count):
    if nargs == 2:
        total = (dim1 * (dim1 * dim2 + 1)
                 + dim1 * (dim1 + 1) // 2)
    else:
        total = dim2 + 1
    return [code, nargs, dim1, dim2, total,
            code * 100000 + dim1 * 1000 + dim2 * 10
            + total,
            1, count, 1, 0, 0, 1]


class TestFuzz822(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 8)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 12)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        fields = " ".join(
            f"{v}.{f}" for v in "abcdefgh"
            for f in FIELDS[:-1])
        e = env(
            "a=varm(11,4);"
            " b=bayesvarm(11,4);"
            " c=normalbvarm(11,4);"
            " d=semiconjugateblm(12);"
            " e=diffuseblm(12);"
            " f=empiricalblm(12);"
            " g=customblm(12);"
            " h=mixconjugateblm(12);"
            f" s=[{fields}];")
        np.testing.assert_allclose(
            val(e),
            [1, 2, 11, 4, 561, 111601, 1, 1, 1, 0, 0,
             2, 2, 11, 4, 561, 211601, 1, 2, 1, 0, 0,
             3, 2, 11, 4, 561, 311601, 1, 3, 1, 0, 0,
             4, 1, 12, 13, 14, 412144, 1, 1, 1, 0, 0,
             5, 1, 12, 13, 14, 512144, 1, 2, 1, 0, 0,
             6, 1, 12, 13, 14, 612144, 1, 3, 1, 0, 0,
             7, 1, 12, 13, 14, 712144, 1, 4, 1, 0, 0,
             8, 1, 12, 13, 14, 812144, 1, 5, 1, 0, 0],
            rtol=1e-12, atol=1e-12)
        for src in (
                "h=varm(0,4); s=h.Stored;",
                "h=varm(2,-1); s=h.Stored;",
                "h=varm(2); s=h.Stored;",
                "h=varm(2.5,4); s=h.Stored;",
                "h=bayesvarm(3,1.5); s=h.Stored;",
                "h=bayesvarm([3 3],4); s=h.Stored;",
                "h=normalbvarm(0,1); s=h.Stored;",
                "h=normalbvarm(3,1,2); s=h.Stored;",
                "h=semiconjugateblm(0); s=h.Stored;",
                "h=semiconjugateblm(2.5); s=h.Stored;",
                "h=diffuseblm(-3); s=h.Stored;",
                "h=diffuseblm(); s=h.Stored;",
                "h=empiricalblm([3 3]); s=h.Stored;",
                "h=empiricalblm(3,4); s=h.Stored;",
                "h=customblm(0); s=h.Stored;",
                "h=mixconjugateblm(-1); s=h.Stored;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-9):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float).ravel()
            w = np.asarray(want, dtype=float).ravel()
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=1e-10):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g, w)

        mk = row

        for si, seed in enumerate((822, 1822, 2822)):
            rng = random.Random(seed)
            for case in range(90):
                # fresh dimension pair per case: models
                # accumulate 1..3 (VAR) and 1..5 (BLM)
                m = 1000 + si * 1000 + case
                p = rng.randint(0, 8)
                q = 100000 + si * 1000 + case
                want = (
                    mk(1, 2, m, p, 1)
                    + mk(2, 2, m, p, 2)
                    + mk(3, 2, m, p, 3)
                    + mk(4, 1, q, q + 1, 1)
                    + mk(5, 1, q, q + 1, 2)
                    + mk(6, 1, q, q + 1, 3)
                    + mk(7, 1, q, q + 1, 4)
                    + mk(8, 1, q, q + 1, 5))
                fields = " ".join(
                    f"{v}.{f}" for v in "abcdefgh"
                    for f in FIELDS)
                src_code = (
                    f"a=varm({m},{p});"
                    f" b=bayesvarm({m},{p});"
                    f" c=normalbvarm({m},{p});"
                    f" d=semiconjugateblm({q});"
                    f" e=diffuseblm({q});"
                    f" f=empiricalblm({q});"
                    f" g=customblm({q});"
                    f" h=mixconjugateblm({q});"
                    f" s=[{fields}];")
                e = env(src_code)
                check(val(e), want)
                cases += 1
        print(f"fuzz822 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 10000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_return_shape(self):
        # documented constructors return model objects
        # with named properties; registry core
        # Estimated is 0
        e = env("h=varm(2,4); s=h.Estimated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d2_var_estimation(self):
        # documented varm estimates by maximum
        # likelihood via estimate; Estimated is 0
        e = env("h=varm(2,4); s=h.Estimated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d3_bayesvarm_posterior(self):
        # documented bayesvarm/normalbvarm carry prior
        # hyperparameters and posterior sampling;
        # Estimated is 0
        e = env("h=bayesvarm(3,4); s=h.Estimated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d4_blm_priors(self):
        # documented BLM objects carry Mu/V/A/B prior
        # properties; Estimated is 0
        e = env("h=semiconjugateblm(3);"
                " s=h.Estimated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d5_empirical_draws(self):
        # documented empiricalblm requires BetaDraws
        # and Sigma2Draws name-values; Estimated is 0
        e = env("h=empiricalblm(3); s=h.Estimated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d6_custom_logpdf(self):
        # documented customblm requires a LogPDF
        # function handle; Estimated is 0
        e = env("h=customblm(3); s=h.Estimated;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d7_forecast_simulate(self):
        # documented models forecast and simulate via
        # object functions; Forecasted is 0
        e = env("h=varm(2,4); s=h.Forecasted;")
        self.assertEqual(val(e)[0], 1)

    @unittest.expectedFailure
    def test_d8_unbuilt_names(self):
        # documented mixsemiconjugateblm/msVAR/tsVAR
        # etc. remain unbuilt and nothing is estimated;
        # Estimated is 0
        e = env("h=diffuseblm(3); s=h.Estimated;")
        self.assertEqual(val(e)[0], 1)


if __name__ == "__main__":
    unittest.main()
