#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 522 Econometrics remainder (Lane 2).

First candidate family, the Econometrics remainder, was
genuinely absent: word grep for gjr, regARIMA, pptest,
vratiotest and hfilter over PHASES-fa.md, fuzz*.md and
compat*.md was empty and none was a builtin (4,017 builtins
at lane start, +5 from this lane; registration is the
automatic ext_*.py glob, mr.py untouched).  Contracts read
from the official MathWorks pages before building.  Seeded
fuzz (seed 522522) against independent references written
from the documented formulas (Phillips-Perron Z_t/Z_rho with
Newey-West Bartlett weights, Lo-MacKinlay overlapping
variance ratio with iid and heteroskedasticity-robust z,
Hamilton OLS projection, documented constructor defaults):
all elements tied to the new names, so mismatches go from
the element count (absence) to 0.  Ten undocumented
candidate names were rejected.  Deviations D1-D8 are
catalogued in fuzz522-fa.md; D1-D7 pinned as expectedFailure,
D8 honest without a pin.  Step 525 lifted the D1-D5 pins
(D6/D7 remain expectedFailure); see compat525-fa.md.
"""
import math
import unittest
from statistics import NormalDist

import numpy as np

import mr

NAMES = "gjr regARIMA pptest vratiotest hfilter".split()
REJECTED = ("ppTest vratioTest regArima hFilter gjrModel "
            "phillipsPerron varianceRatioTest hamiltonFilter "
            "regARIMAModel ppunitroot").split()
ND = NormalDist()


def env(src):
    return mr.run_source(src).env


def lit(y):
    return "[" + ";".join(repr(float(v)) for v in y) + "]"


def pp_ref(y, model, lags, test):
    dep, n = y[1:], len(y) - 1
    cols = []
    if model in ("ARD", "TS"):
        cols.append(np.ones(n))
    if model == "TS":
        cols.append(np.arange(2, len(y) + 1, dtype=float))
    cols.append(y[:-1])
    X = np.column_stack(cols)
    beta = np.linalg.solve(X.T @ X, X.T @ dep)
    resid = dep - X @ beta
    k = X.shape[1]
    s2 = float(resid @ resid) / (n - k)
    cov = s2 * np.linalg.inv(X.T @ X)
    phi, se = float(beta[-1]), math.sqrt(cov[-1, -1])
    gamma = [sum(resid[t] * resid[t - j]
                 for t in range(j, n)) / n
             for j in range(lags + 1)]
    nw = gamma[0] + 2 * sum((1 - j / (lags + 1)) * gamma[j]
                            for j in range(1, lags + 1))
    if test == "t1":
        stat = math.sqrt(gamma[0] / nw) * (phi - 1) / se \
            - 0.5 * (nw - gamma[0]) / math.sqrt(nw) \
            * n * se / math.sqrt(s2)
    else:
        stat = n * (phi - 1) - 0.5 * n ** 2 * se ** 2 / s2 \
            * (nw - gamma[0])
    return stat, nw, phi


def vr_ref(y, q, iid):
    nq = (len(y) - 1) // q
    m = nq * q
    yy = y[:m + 1]
    mu = (yy[-1] - yy[0]) / m
    r = [yy[i + 1] - yy[i] for i in range(m)]
    ss = sum((x - mu) ** 2 for x in r)
    var_a = ss / (m - 1)
    hor = [yy[t] - yy[t - q] - q * mu
           for t in range(q, m + 1)]
    m_adj = q * (nq - q + 1) * (1 - q / m)
    ratio = (sum(h * h for h in hor) / (q * m_adj)) / var_a
    if iid:
        z = (ratio - 1) / math.sqrt(
            2 * (2 * q - 1) * (q - 1) / (3 * q * m))
    else:
        theta = 0.0
        for j in range(1, q):
            delta = sum((r[t] - mu) ** 2 * (r[t - j] - mu) ** 2
                        for t in range(j, m)) / ss ** 2
            theta += (2 * (q - j) / q) ** 2 * delta
        z = (ratio - 1) / math.sqrt(theta)
    return ratio, z


class TestEcon522(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_documented_defaults(self):
        e = env("m=gjr(1,1);r=regARIMA(3,1,2);"
                "r2=regARIMA(0,0,2);")
        m = e["m"].data[0][0]
        self.assertEqual((m["P"][0, 0], m["Q"][0, 0],
                          m["Offset"][0, 0]), (1, 1, 0))
        self.assertTrue(math.isnan(m["Constant"][0, 0]))
        self.assertTrue(math.isnan(
            m["GARCH"].data[0][0][0, 0]))
        self.assertEqual(m["Distribution"].data[0][0]["Name"],
                         "Gaussian")
        r = e["r"].data[0][0]
        self.assertEqual((r["P"][0, 0], r["D"][0, 0],
                          r["Q"][0, 0]), (4, 1, 2))
        self.assertTrue(math.isnan(r["Intercept"][0, 0]))
        self.assertTrue(math.isnan(r["Variance"][0, 0]))
        self.assertEqual(r["Beta"].shape, (1, 0))
        self.assertEqual(len(r["AR"].data[0]), 3)
        self.assertEqual(len(r["MA"].data[0]), 2)
        r2 = e["r2"].data[0][0]
        self.assertEqual((r2["P"][0, 0], r2["Q"][0, 0]),
                         (0, 2))
        self.assertEqual(r2["AR"].data, [[]])

    def test_documented_examples(self):
        e = env(
            "m=gjr(Constant=0.001,GARCH=0.5,ARCH=0.2,"
            "Leverage=0.2);"
            "r=regARIMA('Intercept',0,'Beta',[2.5;-0.6],"
            "'AR',{0.7,-0.3,0.1},'MA',{0.5,0.2},"
            "'Variance',1);"
            "y=cumsum([1;-1;1;-1;1;-1;1;-1;1;-1;1;-1;1;-1;"
            "1;-1;1;-1;1;-1;1;-1;1;-1;1;-1;1;-1;1;-1]);"
            "[h,p,s,c,ratio]=vratiotest(y);"
            "t=(1:60)';[tr,cy]=hfilter(t);")
        m = e["m"].data[0][0]
        self.assertEqual(
            (m["Constant"][0, 0],
             m["GARCH"].data[0][0][0, 0],
             m["Leverage"].data[0][0][0, 0]),
            (0.001, 0.5, 0.2))
        r = e["r"].data[0][0]
        self.assertEqual(r["Beta"].ravel().tolist(),
                         [2.5, -0.6])
        self.assertEqual(
            [c[0, 0] for c in r["AR"].data[0]],
            [0.7, -0.3, 0.1])
        # alternating returns: 2-period horizon is constant,
        # so the variance ratio is exactly 0
        self.assertAlmostEqual(e["ratio"][0, 0], 0.0,
                               places=12)
        self.assertAlmostEqual(e["c"][0, 0], 1.959964,
                               places=6)
        # Hamilton filter on a linear series fits exactly
        self.assertTrue(np.all(np.isnan(e["tr"][:7])))
        self.assertTrue(np.allclose(e["cy"][7:], 0,
                                    atol=1e-10))
        self.assertTrue(np.allclose(
            e["tr"][7:] + e["cy"][7:],
            np.arange(8, 61).reshape(-1, 1)))

    def test_invalid_inputs_error(self):
        for src in (
                "m=gjr(-1,1);",
                "m=gjr('Foo',1);",
                "m=gjr('GARCHLags',[1 1]);",
                "r=regARIMA(1,0);",
                "r=regARIMA('Variance',-1);",
                "r=regARIMA('AR',{0.5,0.2},'ARLags',1);",
                "[h,p]=pptest([1;2;3]);",
                "[h,p]=pptest(ones(50,1));",
                "[h,p]=pptest(cumsum(randn(100,1)),"
                "'Model','XX');",
                "[h,p]=vratiotest(cumsum(randn(100,1)),"
                "'Period',1);",
                "[h,p]=vratiotest(cumsum(randn(20,1)),"
                "'Period',15);",
                "[tr,cy]=hfilter((1:10)');",
                "[tr,cy]=hfilter((1:60)','LeadLength',0);",
        ):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_seeded_fuzz(self):
        rng = np.random.default_rng(522522)
        cases = elements = mismatches = 0

        def count(got, want, tol=1e-9):
            nonlocal elements, mismatches
            elements += 1
            if isinstance(want, bool):
                mismatches += bool(got) != want
            elif math.isnan(want):
                mismatches += not math.isnan(float(got))
            else:
                mismatches += not np.isclose(
                    float(got), want, rtol=tol, atol=1e-12)

        # --- pptest, 400 draws ---
        models = ["AR", "ARD", "TS"]
        for i in range(400):
            T = int(rng.integers(60, 301))
            phi = float(rng.uniform(0.3, 1.0))
            y = np.zeros(T)
            eps = rng.standard_normal(T)
            for t in range(1, T):
                y[t] = phi * y[t - 1] + eps[t]
            model = models[i % 3]
            lags = i % 4
            test = "t1" if i % 2 == 0 else "t2"
            alpha = [0.01, 0.05, 0.10][i % 3]
            e = env(f"y={lit(y)};"
                    f"[h,p,s,c,reg]=pptest(y,'Model',"
                    f"'{model}','Lags',{lags},'Test',"
                    f"'{test}','Alpha',{alpha});")
            stat, nw, _phi = pp_ref(y, model, lags, test)
            cases += 1
            count(e["s"][0, 0], stat)
            count(e["reg"].data[0][0]["NWEst"][0, 0], nw)
            count(e["h"][0, 0], bool(e["p"][0, 0] < alpha))
            elements += 2
            mismatches += not (0.001 <= e["p"][0, 0] <= 0.999)
            mismatches += not (e["c"][0, 0] < 0)

        # --- vratiotest, 400 draws ---
        for i in range(400):
            T = int(rng.integers(80, 401))
            rho = float(rng.uniform(-0.5, 0.5))
            eps = rng.standard_normal(T)
            r = np.zeros(T)
            for t in range(1, T):
                r[t] = rho * r[t - 1] + eps[t]
            y = np.cumsum(r)
            q = [2, 4, 8][i % 3]
            iid = i % 2 == 0
            e = env(f"y={lit(y)};"
                    f"[h,p,s,c,ratio]=vratiotest(y,"
                    f"'Period',{q},'IID',{int(iid)});")
            ratio, z = vr_ref(y, q, iid)
            cases += 1
            count(e["ratio"][0, 0], ratio)
            count(e["s"][0, 0], z)
            count(e["p"][0, 0],
                  math.erfc(abs(z) / math.sqrt(2)))
            count(e["c"][0, 0], ND.inv_cdf(0.975))
            count(e["h"][0, 0], abs(z) > ND.inv_cdf(0.975))

        # --- hfilter, 100 draws ---
        for i in range(100):
            T = 60
            y = np.cumsum(rng.standard_normal(T)) \
                + 0.05 * np.arange(T)
            lead, lag = [(4, 4), (2, 3), (8, 4)][i % 3]
            e = env(f"y={lit(y)};"
                    f"[tr,cy]=hfilter(y,'LeadLength',"
                    f"{lead},'LagLength',{lag});")
            start = lead + lag - 1
            rows = T - start
            X = np.column_stack(
                [np.ones(rows)] + [
                    y[start - lead - j:T - lead - j]
                    for j in range(lag)])
            beta, *_ = np.linalg.lstsq(X, y[start:],
                                       rcond=None)
            want_tr = X @ beta
            cases += 1
            for t in range(rows):
                count(e["tr"][start + t, 0], want_tr[t])
                count(e["cy"][start + t, 0],
                      y[start + t] - want_tr[t])
            elements += start
            mismatches += int(np.sum(
                ~np.isnan(e["tr"][:start])))

        # --- constructors, 120 + 120 draws ---
        for i in range(120):
            p = int(rng.integers(0, 4))
            q = int(rng.integers(0, 4))
            off = float(rng.uniform(-1, 1))
            e = env(f"m=gjr({p},{q});"
                    f"m2=gjr('Offset',{off!r},"
                    f"'GARCHLags',1,'ARCHLags',1,"
                    f"'LeverageLags',1);")
            m, m2 = e["m"].data[0][0], e["m2"].data[0][0]
            cases += 1
            count(m["P"][0, 0], float(p))
            count(m["Q"][0, 0], float(q))
            count(m["Offset"][0, 0], 0.0)
            count(m["Constant"][0, 0], float("nan"))
            count(float(len(m["GARCH"].data[0])), float(p))
            count(float(len(m["ARCH"].data[0])), float(q))
            count(float(len(m["Leverage"].data[0])),
                  float(q))
            count(m2["Offset"][0, 0], off)
        for i in range(120):
            p = int(rng.integers(0, 4))
            d = int(rng.integers(0, 3))
            q = int(rng.integers(0, 4))
            var = float(rng.uniform(0.1, 5))
            e = env(f"r=regARIMA({p},{d},{q});"
                    f"r2=regARIMA('Variance',{var!r},"
                    f"'Intercept',0);")
            r, r2 = e["r"].data[0][0], e["r2"].data[0][0]
            cases += 1
            count(r["P"][0, 0], float(p + d))
            count(r["D"][0, 0], float(d))
            count(r["Q"][0, 0], float(q))
            count(r["Intercept"][0, 0], float("nan"))
            count(r["Variance"][0, 0], float("nan"))
            count(float(len(r["AR"].data[0])), float(p))
            count(float(len(r["MA"].data[0])), float(q))
            count(r2["Variance"][0, 0], var)

        # --- invalid inputs, 40 cases ---
        invalid = []
        for i in range(10):
            invalid.append(f"m=gjr({-1 - i},1);")
            invalid.append(
                f"r=regARIMA('Variance',{-1 - i});")
            invalid.append(
                f"[h,p]=vratiotest(cumsum(randn(50,1)),"
                f"'Period',{30 + i});")
            invalid.append(
                f"[tr,cy]=hfilter((1:60)',"
                f"'LagLength',{-i});")
        for src in invalid:
            cases += 1
            elements += 1
            try:
                env(src)
                mismatches += 1
            except Exception:
                pass

        print(f"fuzz522 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(cases, 1180)
        self.assertEqual(elements, 17227)
        self.assertEqual(mismatches, 0)

    def test_d1_class_of_constructors(self):
        e = env("c=class(gjr(1,1));")
        self.assertEqual(e["c"], "gjr")

    def test_d2_estimate_simulate_of_models(self):
        e = env("m=gjr(Constant=0.001,GARCH=0.5,ARCH=0.2,"
                "Leverage=0.2);y=simulate(m,100);")
        self.assertEqual(e["y"].shape, (100, 1))

    def test_d3_catalog_remainder(self):
        names = ("egcitest jcitest ssm dssm bayeslm "
                 "conjugateblm cffilter lassoblm").split()
        src = "".join(f"a{i}=exist('{n}');" for i, n
                      in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_d4_no_extra_type_field(self):
        e = env("m=gjr(1,1);f=fieldnames(m);")
        fields = [row[0] for row in e["f"].data]
        self.assertNotIn("Type", fields)

    def test_d5_table_input(self):
        e = env("y=cumsum(randn(100,1));"
                "tbl=table(y);s=pptest(tbl);")
        self.assertEqual(e["s"].shape[1], 8)

    @unittest.expectedFailure
    def test_d6_bare_constructor(self):
        e = env("r=regARIMA;p=r.P;")
        self.assertEqual(e["p"][0, 0], 0)

    @unittest.expectedFailure
    def test_d7_assignment_revalidation(self):
        with self.assertRaises(Exception):
            env("r=regARIMA(1,0,1);r.Variance=-1;")


if __name__ == "__main__":
    unittest.main()
