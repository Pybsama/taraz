#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 594 Risk Management Toolbox core.

All 34 names were absent at lane start (4,714 builtins):
valueAtRisk, expectedShortfall, asrf, concentrationIndices,
transprob, transprobbytotals, transprobgrouptotals,
transprobprep, cdsbootstrap, cdsprice, cdsspread, cdsrpv01,
creditDefaultCopula, creditMigrationCopula, portfolioRisk,
riskContribution, confidenceBands, varbacktest, esbacktest,
esbacktestbysim, esbacktestbyde, developmentTriangle,
chainLadder, expectedClaims, bornhuetterFerguson, capeCod,
linkRatios, linkRatioAverages, cdfSummary, ultimateClaims,
unpaidClaims, ibnr, fullTriangle, portfolioECL.

Contracts from official MathWorks pages: VaR/ES (R2025a)
normal/t/empirical with positive-loss output; asrf EAD
default 1 and VaRLevel default 0.999, capital = VaR - EL;
concentrationIndices CRIndex default 1, HKAlpha default 0.5;
transprob percent output, duration/cohort, default labels
AAA..D; CDS RecoveryRate default 0.4, Period default 4,
Basis default 2, spread in basis points; copula VaRLevel
default 0.95; backtest VaRLevel default 0.95 and the
Acerbi-Szekely unconditional statistic; development triangle
simple-average SelectedLinkRatio and TailFactor 1 with the
four unpaid-claims methods; portfolioECL from marginal PD,
LGD, EAD with effective-rate discounting.  Seeded fuzz
(three seeds) against independent references written
separately here (scipy distributions and quadrature, direct
counting, closed-form reserving and concentration formulas,
analytic copula expectations).  Twelve undocumented names
rejected.  Deviations D1-D8 in fuzz594-fa.md; D1-D7 pinned
expectedFailure, D8 recorded without a pin.  Step 597
removed the D1, D2, D3, D4, D5 and D7 pins (now truly
fixed); the D6 pin stays because its expectation
(LatestDiagonal(1)==100) contradicts the documented
latest-diagonal value 150 for its own data.
"""
import math
import unittest

import numpy as np
from scipy import stats
from scipy.integrate import quad
from scipy.linalg import expm

import mr

NAMES = ("valueAtRisk expectedShortfall asrf "
         "concentrationIndices transprob transprobbytotals "
         "transprobgrouptotals transprobprep cdsbootstrap "
         "cdsprice cdsspread cdsrpv01 creditDefaultCopula "
         "creditMigrationCopula portfolioRisk "
         "riskContribution confidenceBands varbacktest "
         "esbacktest esbacktestbysim esbacktestbyde "
         "developmentTriangle chainLadder expectedClaims "
         "bornhuetterFerguson capeCod linkRatios "
         "linkRatioAverages cdfSummary ultimateClaims "
         "unpaidClaims ibnr fullTriangle "
         "portfolioECL").split()
REJECTED = ("transprobtothresholds thresholdstotransprob "
            "concentrationIndex herfindahlIndex "
            "giniCoefficient kupiecTest christoffersenTest "
            "trafficLightTest cdsHazard defaultThreshold "
            "portfolioVaR expectedCreditLoss").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def col(x):
    return lit(np.asarray(x, dtype=float).reshape(-1, 1))


def row(x):
    return lit(np.asarray(x, dtype=float).reshape(1, -1))


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


# ---------- independent references ----------
def ref_empirical(data, level, es):
    losses = sorted(-float(v) for v in data)
    n = len(losses)
    if not es:
        return float(np.quantile(losses, level))
    tail = (1.0 - level) * n
    total = 0.0
    remaining = tail
    for v in reversed(losses):
        take = min(1.0, remaining)
        total += take * v
        remaining -= take
        if remaining <= 0:
            break
    return total / tail


def ref_concentration(x, cr_index, alpha):
    w = np.sort(np.asarray(x, float) / np.sum(x))
    n = len(w)
    cr = [float(np.sum(w[n - k:])) for k in cr_index]
    px = [i / n for i in range(n + 1)]
    py = [0.0] + list(np.cumsum(w))
    deciles = [float(np.interp(p / 10, px, py))
               for p in range(11)]
    gini = float(np.sum(np.abs(w[:, None] - w[None, :]))
                 / (2 * n))
    hh = float(np.sum(w ** 2))
    hk = [float(1.0 / np.sum(w ** a) ** (1.0 / (1.0 - a)))
          for a in alpha]
    ht = float(1.0 / (2 * np.sum(
        np.arange(1, n + 1) * w[::-1]) - 1))
    te = float(np.sum([wi * math.log(n * wi)
                       for wi in w if wi > 0]))
    return cr, deciles, gini, hh, hk, ht, te


def ref_transprob(data, n_ratings, algorithm, interval=1.0):
    tv = np.zeros(n_ratings)
    tm = np.zeros((n_ratings, n_ratings))
    for ident in sorted(set(data[:, 0])):
        rows = data[data[:, 0] == ident]
        rows = rows[np.argsort(rows[:, 1])]
        for i in range(len(rows) - 1):
            r0, r1 = int(rows[i, 2]) - 1, int(rows[i + 1, 2]) - 1
            if algorithm == "duration":
                tv[r0] += (rows[i + 1, 1] - rows[i, 1]) / 365.25
                if r1 != r0:
                    tm[r0, r1] += 1
            else:
                tv[r0] += 1
                tm[r0, r1] += 1
    if algorithm == "cohort":
        p = np.eye(n_ratings)
        for i in range(n_ratings):
            if tv[i] > 0:
                p[i] = tm[i] / tv[i]
        return 100 * np.linalg.matrix_power(p, int(interval)), \
            tv, tm
    q = np.zeros((n_ratings, n_ratings))
    for i in range(n_ratings):
        if tv[i] > 0:
            q[i] = tm[i] / tv[i]
            q[i, i] = -np.sum(q[i])
    return 100 * expm(q * interval), tv, tm


def ref_cds(zero_t, zero_r, prob_t, prob, horizon, period=4,
            recovery=0.4):
    """Protection/RPV01 by quadrature over hazard segments."""
    surv_pts = 1.0 - np.asarray(prob, float)
    bounds_t = [0.0] + list(prob_t)
    bounds_s = [1.0] + list(surv_pts)

    def survival(t):
        for i in range(len(bounds_t) - 1):
            if t <= bounds_t[i + 1]:
                lam = -math.log(bounds_s[i + 1] / bounds_s[i]) \
                    / (bounds_t[i + 1] - bounds_t[i])
                return bounds_s[i] * math.exp(
                    -lam * (t - bounds_t[i]))
        lam = -math.log(bounds_s[-1] / bounds_s[-2]) \
            / (bounds_t[-1] - bounds_t[-2]) \
            if len(bounds_t) > 2 else \
            -math.log(bounds_s[-1]) / bounds_t[-1]
        return bounds_s[-1] * math.exp(-lam * (t - bounds_t[-1]))

    def discount(t):
        return math.exp(-float(np.interp(t, zero_t, zero_r))
                        * t)

    def hazard(t):
        for i in range(len(bounds_t) - 1):
            if t <= bounds_t[i + 1]:
                return -math.log(bounds_s[i + 1]
                                 / bounds_s[i]) \
                    / (bounds_t[i + 1] - bounds_t[i])
        return hazard(bounds_t[-1] - 1e-9)

    protection, _ = quad(
        lambda t: discount(t) * survival(t) * hazard(t),
        0, horizon, points=[t for t in prob_t
                            if 0 < t < horizon],
        epsabs=1e-12)
    n_pay = max(1, int(round(horizon * period)))
    times = [(i + 1) / period for i in range(n_pay)]
    times[-1] = horizon
    rpv01 = 0.0
    prev = 0.0
    for ti in times:
        accrual = (ti - prev) * 365.25 / 360.0
        rpv01 += accrual * discount(ti) * survival(ti)
        mid = 0.5 * (prev + ti)
        rpv01 += 0.5 * accrual * discount(mid) * (
            survival(prev) - survival(ti))
        prev = ti
    spread = (1 - recovery) * protection / rpv01 * 10000
    return rpv01, protection, spread


def ref_triangle(claims):
    n = claims.shape[0]
    ratios = np.full((n, n - 1), np.nan)
    for i in range(n):
        for j in range(n - 1):
            if np.isfinite(claims[i, j]) \
                    and np.isfinite(claims[i, j + 1]):
                ratios[i, j] = claims[i, j + 1] / claims[i, j]
    selected = np.array([
        np.nanmean(ratios[:, j]) for j in range(n - 1)])
    latest = np.array([claims[i, n - 1 - i]
                       for i in range(n)])
    cdf_age = np.array([
        float(np.prod(selected[n - 1 - i:]))
        if i > 0 else 1.0 for i in range(n)])
    # row 0 is fully developed; row i age index n-1-i
    cdf_age = np.array([
        float(np.prod(selected[n - 1 - i:]))
        for i in range(n)])
    return ratios, selected, latest, cdf_age


class TestFuzz594(unittest.TestCase):
    def test_names_and_rejected(self):
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)
            e = env(f"s=exist('{n}');")
            self.assertEqual(float(get(e).ravel()[0]), 0.0, n)

    def test_documented_examples(self):
        # MathWorks valueAtRisk / expectedShortfall examples
        e = env("s=valueAtRisk('normal',[0.95 0.975 0.99]);")
        np.testing.assert_allclose(
            get(e).ravel(), [1.6449, 1.9600, 2.3263],
            atol=5e-5)
        e = env("s=expectedShortfall('normal',"
                "[0.95 0.975 0.99]);")
        np.testing.assert_allclose(
            get(e).ravel(), [2.0627, 2.3378, 2.6652],
            atol=5e-5)
        e = env("s=valueAtRisk('t',[0.95 0.975 0.99],"
                "'DegreesOfFreedom',5,'Location',0,'Scale',1);")
        np.testing.assert_allclose(
            get(e).ravel(), [2.0150, 2.5706, 3.3649],
            atol=5e-5)
        # concentrationIndices diversified / concentrated
        e = env("ci=concentrationIndices([1 1 1 1 1]);"
                "s=[ci.CR ci.Gini ci.HH ci.HK ci.HT ci.TE];")
        np.testing.assert_allclose(
            get(e).ravel(), [0.2, 0, 0.2, 0.2, 0.2, 0],
            atol=1e-12)
        e = env("ci=concentrationIndices([0 0 0 0 5]);"
                "s=[ci.CR ci.Gini ci.HH ci.HK ci.HT ci.TE];")
        np.testing.assert_allclose(
            get(e).ravel(),
            [1, 0.8, 1, 1, 1, 1.6094], atol=5e-5)
        e = env("ci=concentrationIndices([0 0 0 0 5],"
                "'ScaleIndices',true);"
                "s=[ci.Gini ci.HH ci.HK ci.HT ci.TE];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1, 1, 1, 1], atol=1e-12)

    def test_fuzz(self):
        cases = 0
        elements = 0
        mismatches = []

        def check(cond, label):
            if not cond:
                mismatches.append(label)

        def close(got, want, label, tol=1e-8):
            nonlocal elements
            got = np.asarray(got, dtype=float)
            want = np.asarray(want, dtype=float)
            elements += want.size
            scale = np.maximum(1.0, np.abs(want))
            check(got.shape == want.shape
                  and np.all(np.abs(got - want)
                             <= tol * scale),
                  f"{label}: got {got} want {want}")

        for seed in (594594, 2718, 42):
            rng = np.random.default_rng(seed)

            # ---- VaR / ES normal, t, empirical ----
            for trial in range(6):
                cases += 1
                levels = np.sort(rng.uniform(0.8, 0.995, 4))
                mu = rng.normal(0, 0.02, 3)
                sd = rng.uniform(0.005, 0.05, 3)
                e = env(
                    "s=valueAtRisk('normal'," + row(levels)
                    + ",'Mean'," + row(mu)
                    + ",'StandardDeviation'," + row(sd) + ");")
                want = -mu[:, None] + sd[:, None] \
                    * stats.norm.ppf(levels)[None, :]
                close(get(e), want, f"var-normal {seed}")
                e = env(
                    "s=expectedShortfall('normal',"
                    + row(levels) + ",'Mean'," + row(mu)
                    + ",'StandardDeviation'," + row(sd) + ");")
                want = -mu[:, None] + sd[:, None] * (
                    stats.norm.pdf(stats.norm.ppf(levels))
                    / (1 - levels))[None, :]
                close(get(e), want, f"es-normal {seed}")
                nu = float(rng.integers(3, 30))
                loc, scale = rng.normal(0, 0.01), \
                    rng.uniform(0.005, 0.04)
                e = env(
                    "s=valueAtRisk('t'," + row(levels)
                    + ",'DegreesOfFreedom'," + repr(nu)
                    + ",'Location'," + repr(loc)
                    + ",'Scale'," + repr(scale) + ");")
                close(get(e).ravel(),
                      -loc + scale * stats.t.ppf(levels, nu),
                      f"var-t {seed}")
                e = env(
                    "s=expectedShortfall('t'," + row(levels)
                    + ",'DegreesOfFreedom'," + repr(nu)
                    + ",'Location'," + repr(loc)
                    + ",'Scale'," + repr(scale) + ");")
                want_es = []
                for lv in levels:
                    val, _ = quad(
                        lambda u: stats.t.ppf(u, nu),
                        lv, 1.0, epsabs=1e-10)
                    want_es.append(-loc + scale * val
                                   / (1 - lv))
                close(get(e).ravel(), want_es, f"es-t {seed}",
                      tol=1e-7)
                data = rng.normal(0.001, 0.02, (3, 120))
                e = env("s=valueAtRisk('empirical',"
                        + row(levels) + ",'InputData',"
                        + lit(data) + ");")
                want = [[ref_empirical(data[i], lv, False)
                         for lv in levels] for i in range(3)]
                close(get(e), want, f"var-emp {seed}")
                e = env("s=expectedShortfall('empirical',"
                        + row(levels) + ",'InputData',"
                        + lit(data) + ");")
                want = [[ref_empirical(data[i], lv, True)
                         for lv in levels] for i in range(3)]
                close(get(e), want, f"es-emp {seed}")

            # ---- asrf ----
            for trial in range(6):
                cases += 1
                n = int(rng.integers(1, 12))
                pd = rng.uniform(0.0005, 0.3, n)
                lgd = rng.uniform(0.1, 0.9, n)
                r = rng.uniform(0, 0.6, n)
                ead = rng.uniform(10, 1000, n)
                level = float(rng.uniform(0.95, 0.999))
                e = env("[c,v]=asrf(" + col(pd) + ","
                        + col(lgd) + "," + col(r)
                        + ",'EAD'," + col(ead)
                        + ",'VaRLevel'," + repr(level)
                        + "); s=[c v];")
                cond = stats.norm.cdf(
                    (stats.norm.ppf(pd)
                     + np.sqrt(r) * stats.norm.ppf(level))
                    / np.sqrt(1 - r))
                var = ead * lgd * cond
                close(get(e), np.column_stack(
                    [var - ead * pd * lgd, var]),
                    f"asrf {seed}")

            # ---- concentrationIndices ----
            for trial in range(6):
                cases += 1
                n = int(rng.integers(2, 40))
                x = rng.lognormal(0, 1.2, n)
                if trial == 0:
                    x[: n // 3] = 0.0
                cr_idx = [1, max(1, n // 2), n]
                alphas = [0.5, 2.0, 3.0]
                e = env(
                    "ci=concentrationIndices(" + row(x)
                    + ",'CRIndex'," + row(cr_idx)
                    + ",'HKAlpha'," + row(alphas) + ");"
                    "s=[ci.CR ci.Deciles ci.Gini ci.HH "
                    "ci.HK ci.HT ci.TE];")
                cr, dec, gini, hh, hk, ht, te = \
                    ref_concentration(x, cr_idx, alphas)
                close(get(e).ravel(),
                      cr + dec + [gini, hh] + hk + [ht, te],
                      f"conc {seed}")
                e = env("[ci,lo]=concentrationIndices("
                        + row(x) + ");"
                        "s=[lo.ProportionLoans "
                        "lo.ProportionValue];")
                w = np.sort(x / np.sum(x))
                close(get(e), np.column_stack([
                    np.arange(n + 1) / n,
                    np.concatenate([[0], np.cumsum(w)])]),
                    f"lorenz {seed}")

            # ---- transprob family ----
            for trial in range(4):
                cases += 1
                n_id = int(rng.integers(5, 15))
                rows = []
                for ident in range(1, n_id + 1):
                    rating = int(rng.integers(1, 8))
                    date = 0.0
                    for _ in range(int(rng.integers(2, 7))):
                        rows.append([ident, date, rating])
                        date += 365.25 * float(
                            rng.integers(1, 3))
                        rating = min(8, max(1, rating + int(
                            rng.integers(-1, 3))))
                data = np.array(rows, float)
                rng.shuffle(data)
                for algo in ("duration", "cohort"):
                    interval = 2.0 if trial % 2 else 1.0
                    e = env(
                        "[tm,st,it]=transprob(" + lit(data)
                        + ",'algorithm','" + algo
                        + "','transInterval',"
                        + repr(interval) + ");"
                        "s=[tm; st.totalsVec];")
                    want, tv, tm_counts = ref_transprob(
                        data, 8, algo, interval)
                    close(get(e)[:8, :], want,
                          f"transprob {algo} {seed}")
                    close(get(e)[8:, :], tv.reshape(1, -1),
                          f"totalsVec {algo} {seed}")
                    e = env(
                        "[tm,st]=transprob(" + lit(data)
                        + ",'algorithm','" + algo + "');"
                        "[tm2,st2]=transprobbytotals(st,"
                        "'transInterval'," + repr(interval)
                        + "); s=tm2;")
                    close(get(e), want,
                          f"bytotals {algo} {seed}")
                # grouping + prep
                e = env(
                    "[tm,st]=transprob(" + lit(data) + ");"
                    "g=transprobgrouptotals(st,[4 7 8]);"
                    "s=[g.totalsVec; sum(g.totalsMat,2)'];")
                _w, tv, tm_counts = ref_transprob(
                    data, 8, "duration")
                bounds = [0, 4, 7, 8]
                gtv = [np.sum(tv[bounds[i]:bounds[i + 1]])
                       for i in range(3)]
                gtm = np.zeros((3, 3))
                for i in range(3):
                    for j in range(3):
                        gtm[i, j] = np.sum(tm_counts[
                            bounds[i]:bounds[i + 1],
                            bounds[j]:bounds[j + 1]])
                np.fill_diagonal(gtm, 0.0)
                close(get(e), np.vstack(
                    [gtv, np.sum(gtm, axis=1)]),
                    f"grouptotals {seed}")
                e = env("p=transprobprep(" + lit(data) + ");"
                        "s=[p.numericDates p.numericRatings];")
                order = np.lexsort((data[:, 1], data[:, 0]))
                close(get(e), data[order][:, 1:],
                      f"prep {seed}")

            # ---- CDS family ----
            for trial in range(4):
                cases += 1
                settle = 730000.0
                zero_t = np.array([1.0, 3.0, 5.0, 10.0])
                zero_r = rng.uniform(0.005, 0.05, 4)
                prob_t = np.array([1.0, 3.0, 5.0])
                haz = rng.uniform(0.002, 0.05, 3)
                surv = np.exp(-np.cumsum(
                    haz * np.diff(np.concatenate(
                        [[0.0], prob_t]))))
                prob = 1 - surv
                horizon = float(rng.choice([2.0, 4.0, 5.0]))
                recovery = float(rng.uniform(0.2, 0.6))
                zero_data = np.column_stack(
                    [settle + zero_t * 365.25, zero_r])
                prob_data = np.column_stack(
                    [settle + prob_t * 365.25, prob])
                rpv, _prot, spread = ref_cds(
                    zero_t, zero_r, prob_t, prob, horizon,
                    recovery=recovery)
                mat = settle + horizon * 365.25
                e = env(
                    "s=[cdsrpv01(" + lit(zero_data) + ","
                    + lit(prob_data) + "," + repr(settle)
                    + "," + repr(mat) + ") "
                    "cdsspread(" + lit(zero_data) + ","
                    + lit(prob_data) + "," + repr(settle)
                    + "," + repr(mat)
                    + ",'RecoveryRate'," + repr(recovery)
                    + ")];")
                close(get(e).ravel(), [rpv, spread],
                      f"cds {seed}", tol=1e-7)
                contract = spread + float(
                    rng.uniform(-50, 50))
                e = env(
                    "s=cdsprice(" + lit(zero_data) + ","
                    + lit(prob_data) + "," + repr(settle)
                    + "," + repr(mat) + ","
                    + repr(contract) + ",'RecoveryRate',"
                    + repr(recovery) + ");")
                close(get(e).ravel(),
                      [(spread - contract) * rpv / 100.0],
                      f"cdsprice {seed}", tol=1e-6)
                # bootstrap from par spreads at prob dates
                spreads = []
                for h in prob_t:
                    spreads.append(ref_cds(
                        zero_t, zero_r, prob_t, prob, h,
                        recovery=recovery)[2])
                market = np.column_stack(
                    [settle + prob_t * 365.25, spreads])
                e = env(
                    "[pd_,hd]=cdsbootstrap("
                    + lit(zero_data) + "," + lit(market)
                    + "," + repr(settle)
                    + ",'RecoveryRate'," + repr(recovery)
                    + "); s=[pd_(:,2) hd(:,2)];")
                close(get(e)[:, 0], prob,
                      f"cdsbootstrap prob {seed}", tol=1e-6)
                close(get(e)[:, 1], haz,
                      f"cdsbootstrap haz {seed}", tol=1e-5)

            # ---- copula objects (analytic expectations) ----
            for trial in range(3):
                cases += 1
                n = int(rng.integers(3, 9))
                ead = rng.uniform(10, 200, n)
                pd = rng.uniform(0.01, 0.2, n)
                lgd = rng.uniform(0.2, 0.8, n)
                w = rng.uniform(0, 0.8, (n, 3))
                n_scen = 20000
                e = env(
                    "cc=creditDefaultCopula(" + col(ead)
                    + "," + col(pd) + "," + col(lgd) + ","
                    + lit(w) + ",'NumScenarios',"
                    + str(n_scen) + ",'Seed',"
                    + str(int(seed % 100000)) + ");"
                    "r=portfolioRisk(cc);"
                    "c=riskContribution(cc);"
                    "b=confidenceBands(cc);"
                    "s=[r.EL r.Std r.VaR r.CVaR "
                    "sum(c.EL) sum(c.Std) sum(c.VaR) "
                    "sum(c.CVaR) b.Lower(1) b.Upper(1)];")
                got = get(e).ravel()
                elements += 10
                el_true = float(np.sum(ead * pd * lgd))
                # MC tolerance: 6 standard errors of the mean
                check(abs(got[0] - el_true)
                      <= 6 * got[1] / math.sqrt(n_scen)
                      + 1e-9,
                      f"copula EL {seed}: {got[0]} vs "
                      f"{el_true}")
                check(got[3] >= got[2] >= 0,
                      f"copula CVaR>=VaR {seed}")
                for j, label in ((4, "EL"), (5, "Std"),
                                 (6, "VaR"), (7, "CVaR")):
                    check(abs(got[j] - got[j - 4])
                          <= 1e-8 * max(1.0, abs(got[j - 4])),
                          f"contribution sum {label} {seed}")
                check(got[8] <= got[0] <= got[9],
                      f"confidence band {seed}")
                # migration: analytic expected portfolio value
                n_r = 4
                values = np.sort(rng.uniform(50, 120,
                                             (n, n_r)),
                                 axis=1)[:, ::-1]
                ratings = rng.integers(1, n_r, n)
                trans = rng.uniform(0.01, 1, (n_r, n_r))
                trans[-1] = [0, 0, 0, 1]
                trans = trans / np.sum(trans, axis=1,
                                       keepdims=True)
                e = env(
                    "cmc=creditMigrationCopula("
                    + lit(values) + "," + col(ratings)
                    + "," + lit(trans) + "," + col(lgd)
                    + "," + lit(w) + ",'NumScenarios',"
                    + str(n_scen) + ",'Seed',"
                    + str(int(seed % 100000)) + ");"
                    "s=[mean(cmc.PortfolioValues) "
                    "std(cmc.PortfolioValues)];")
                got = get(e).ravel()
                elements += 2
                exp_val = 0.0
                for i in range(n):
                    rowp = trans[ratings[i] - 1]
                    vals = values[i].copy()
                    vals[-1] *= (1 - lgd[i])
                    exp_val += float(np.sum(rowp * vals))
                check(abs(got[0] - exp_val)
                      <= 6 * got[1] / math.sqrt(n_scen)
                      + 1e-9,
                      f"migration E[value] {seed}: "
                      f"{got[0]} vs {exp_val}")

            # ---- backtests ----
            for trial in range(4):
                cases += 1
                n = 250
                port = rng.normal(0, 0.02, n)
                var_data = np.abs(rng.normal(0.03, 0.005,
                                             (n, 2)))
                es_data = var_data * rng.uniform(1.1, 1.4,
                                                 (n, 2))
                levels = np.array([0.95, 0.99])
                e = env(
                    "v=varbacktest(" + col(port) + ","
                    + lit(var_data) + ",'VaRLevel',"
                    + row(levels) + ");"
                    "eb=esbacktest(" + col(port) + ","
                    + lit(var_data) + "," + lit(es_data)
                    + ",'VaRLevel'," + row(levels) + ");"
                    "s=[v.Failures' v.Expected' "
                    "eb.ZUnconditional'];")
                failures = np.sum(
                    port[:, None] < -var_data, axis=0)
                z = []
                for j in range(2):
                    mask = port < -var_data[:, j]
                    z.append(np.sum(
                        port[mask] / es_data[mask, j])
                        / (n * (1 - levels[j])) + 1)
                close(get(e).ravel(),
                      np.concatenate([failures,
                                      n * (1 - levels), z]),
                      f"backtest {seed}")
                e = env(
                    "a=esbacktestbysim(" + col(port) + ","
                    + lit(var_data) + "," + lit(es_data)
                    + ",'t','DegreesOfFreedom',5);"
                    "b=esbacktestbyde(" + col(port) + ","
                    + lit(var_data) + "," + lit(es_data)
                    + ",'normal');"
                    "s=[a.ZUnconditional(1) "
                    "b.Failures(1)];")
                close(get(e).ravel(), [z[0], failures[0]],
                      f"esbacktest sim/de {seed}")

            # ---- insurance triangles and methods ----
            for trial in range(4):
                cases += 1
                n = int(rng.integers(4, 9))
                base = rng.uniform(80, 200, n)
                growth = rng.uniform(1.0, 1.5, n - 1)
                full_rep = np.empty((n, n))
                full_paid = np.empty((n, n))
                for i in range(n):
                    full_rep[i, 0] = base[i]
                    full_paid[i, 0] = base[i] * rng.uniform(
                        0.3, 0.6)
                    for j in range(1, n):
                        full_rep[i, j] = full_rep[i, j - 1] \
                            * growth[j - 1] \
                            * rng.uniform(0.98, 1.02)
                        full_paid[i, j] = full_paid[i, j - 1] \
                            * growth[j - 1] \
                            * rng.uniform(1.0, 1.1)
                rep = full_rep.copy()
                paid = full_paid.copy()
                for i in range(n):
                    rep[i, n - i:] = np.nan
                    paid[i, n - i:] = np.nan
                premium = rng.uniform(250, 450, n)
                initial = rng.uniform(200, 400, n)

                def tri_src(m):
                    rows = []
                    for r_ in m:
                        rows.append(" ".join(
                            "nan" if not np.isfinite(v)
                            else repr(float(v)) for v in r_))
                    return "[" + ";".join(rows) + "]"

                e = env(
                    "r=developmentTriangle(" + tri_src(rep)
                    + "); p=developmentTriangle("
                    + tri_src(paid) + ");"
                    "cl=chainLadder(r,p);"
                    "ec=expectedClaims(r,p," + col(premium)
                    + ");"
                    "bf=bornhuetterFerguson(r,p,"
                    + col(initial) + ");"
                    "cc=capeCod(r,p," + col(premium) + ");"
                    "lr=linkRatios(r);"
                    "s=[lr(1,:) r.SelectedLinkRatio "
                    "ultimateClaims(r)' "
                    "ultimateClaims(cl)' unpaidClaims(cl)' "
                    "ibnr(cl)' ultimateClaims(ec)' "
                    "ultimateClaims(bf)' ibnr(bf)' "
                    "ultimateClaims(cc)' unpaidClaims(cc)' "
                    "cc.ExpectedClaimRatio];")
                ratios, selected, latest_rep, cdf_rep = \
                    ref_triangle(rep)
                _r2, _s2, latest_paid, cdf_paid = \
                    ref_triangle(paid)
                ult_rep = latest_rep * cdf_rep
                ult_paid = latest_paid * cdf_paid
                ult_ec = 0.5 * (ult_rep + ult_paid)
                pct_unrep = 1 - 1 / cdf_rep
                ult_bf = latest_rep + initial * pct_unrep
                used_up = premium / cdf_rep
                ratio_cc = np.sum(latest_rep) / np.sum(used_up)
                ult_cc = latest_rep + premium * ratio_cc \
                    * pct_unrep
                want = np.concatenate([
                    ratios[0], selected, ult_rep, ult_rep,
                    ult_rep - latest_paid,
                    ult_rep - latest_rep, ult_ec, ult_bf,
                    initial * pct_unrep, ult_cc,
                    ult_cc - latest_paid, [ratio_cc]])
                close(get(e).ravel(), want,
                      f"insurance {seed}", tol=1e-9)
                e = env(
                    "r=developmentTriangle(" + tri_src(rep)
                    + "); a=linkRatioAverages(r);"
                    "cs=cdfSummary(r); ft=fullTriangle(r);"
                    "s=[a.SimpleAverage "
                    "a.VolumeWeightedAverage cs(2,:) "
                    "cs(3,:) ft(end,end)];")
                volume = []
                for j in range(n - 1):
                    ok = np.isfinite(ratios[:, j])
                    volume.append(np.sum(rep[ok, j + 1])
                                  / np.sum(rep[ok, j]))
                cdf_all = np.array([
                    float(np.prod(selected[j:]))
                    if j < n - 1 else 1.0 for j in range(n)])
                full = rep.copy()
                for i in range(n):
                    for j in range(1, n):
                        if not np.isfinite(full[i, j]):
                            full[i, j] = full[i, j - 1] \
                                * selected[j - 1]
                close(get(e).ravel(),
                      np.concatenate([selected, volume,
                                      cdf_all, 1 / cdf_all,
                                      [full[-1, -1]]]),
                      f"triangle aux {seed}", tol=1e-9)

            # ---- portfolioECL ----
            for trial in range(4):
                cases += 1
                n, periods = int(rng.integers(1, 8)), \
                    int(rng.integers(1, 7))
                pd = rng.uniform(0, 0.1, (n, periods))
                lgd = rng.uniform(0.1, 0.9, (n, 1))
                ead = rng.uniform(100, 5000, (n, periods))
                rate = float(rng.uniform(0, 0.12))
                e = env(
                    "[t,id,per]=portfolioECL(" + lit(pd)
                    + "," + lit(lgd) + "," + lit(ead)
                    + ",'InterestRate'," + repr(rate) + ");"
                    "s=[t id' per];")
                ecl = pd * lgd * ead * (1 + rate) ** (
                    -np.arange(1, periods + 1))
                close(get(e).ravel(),
                      np.concatenate([[np.sum(ecl)],
                                      np.sum(ecl, axis=1),
                                      np.sum(ecl, axis=0)]),
                      f"ecl {seed}")

        print(f"fuzz594: {cases} cases, {elements} elements, "
              f"{len(mismatches)} mismatches")
        self.assertEqual(mismatches, [])

    def test_invalid_inputs(self):
        bad = [
            "s=valueAtRisk('normal',1.5);",
            "s=valueAtRisk('bogus',0.95);",
            "s=valueAtRisk('t',0.95);",
            "s=valueAtRisk('t',0.95,'DegreesOfFreedom',2);",
            "s=expectedShortfall('empirical',0.95);",
            "s=asrf(1.5,0.4,0.2);",
            "s=asrf(0.01,0.4,1.5);",
            "s=concentrationIndices([0 0 0]);",
            "s=concentrationIndices([1 -1 2]);",
            "s=concentrationIndices([1 2],'CRIndex',5);",
            "s=concentrationIndices([1 2],'HKAlpha',1);",
            "s=transprob([1 0 9;1 365 9]);",
            "s=transprob([1 0 1],'algorithm','bogus');",
            "s=transprobbytotals(struct('totalsVec',1));",
            "s=cdsbootstrap([3652.5 0.02],[3652.5 -5],0);",
            "s=cdsspread([3652.5 0.02],[3652.5 0.02],"
            "3652.5,0);",
            "s=cdsrpv01([3652.5 0.02],[3652.5 1.5],0,1000);",
            "s=creditDefaultCopula([100],[1.5],[0.4],"
            "[0.5 0.5]);",
            "s=creditMigrationCopula([100 90],[1],"
            "[0.5 0.4;0 1],[0.4],[0.5 0.5]);",
            "cc=creditDefaultCopula([100],[0.02],[0.4],"
            "[0.5 0.5]); s=portfolioRisk(cc);",
            "s=varbacktest([0.01;0.02],[0.03]);",
            "s=esbacktest([0.01],[0.03],[0]);",
            "s=developmentTriangle([100 150;120 170 200]);",
            "r=developmentTriangle([100 150;120 nan]);"
            "s=chainLadder(r,r); s=ultimateClaims(r);"
            "s=ibnr(r);",
            "s=portfolioECL([1.5],[0.4],[100]);",
            "s=portfolioECL([0.01],[0.4],[100],"
            "'InterestRate',-2);",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src) as cm:
                env(src)
            self.assertNotIn("undefined", str(cm.exception),
                             src)

    def test_help_examples(self):
        for n in NAMES:
            example = mr.BUILTIN_HELP[n].split("مثال:")[-1] \
                .strip()
            e = env(example)
            self.assertIn("s", e, n)

    # ---------- deviation pins ----------
    def test_d1_copula_class_identity(self):
        # MATLAB objects are classes; Taraz uses structs.
        e = env("cc=creditDefaultCopula([100],[0.02],[0.4],"
                "[0.5 0.5]); s=isa(cc,'creditDefaultCopula');")
        self.assertTrue(bool(get(e).ravel()[0]))

    def test_d2_makedist_pdobj(self):
        # MATLAB accepts a makedist probability object.
        e = env("pd=makedist('normal','mu',0,'sigma',1);"
                "s=valueAtRisk(pd,0.95);")
        self.assertAlmostEqual(float(get(e).ravel()[0]),
                               1.6449, delta=5e-5)

    def test_d3_transprob_table_input(self):
        # MATLAB transprob takes a table with ID/Date/Rating.
        e = env("data=table([1;1;2;2],[0;365;0;365],"
                "[1;1;2;3],'VariableNames',"
                "{'ID','Date','Rating'});"
                "s=transprob(data); s=s(1,1);")
        self.assertTrue(np.isfinite(float(get(e).ravel()[0])))

    def test_d4_simulate_dispatch(self):
        # MATLAB simulate(cc,N) populates PortfolioLosses.
        e = env("cc=creditDefaultCopula([100],[0.02],[0.4],"
                "[0.5 0.5]); cc=simulate(cc,1000);"
                "s=mean(cc.PortfolioLosses);")
        self.assertTrue(np.isfinite(float(get(e).ravel()[0])))

    def test_d5_cds_payment_dates_business_days(self):
        # MATLAB payment dates are adjusted business dates
        # (integer datenums); Taraz uses fractional years.
        e = env("[r,d,t]=cdsrpv01([3652.5 0.02],"
                "[3652.5 0.02],0,1826.25);"
                "s=all(d==round(d));")
        self.assertTrue(bool(get(e).ravel()[0]))

    @unittest.expectedFailure
    def test_d6_development_triangle_table_input(self):
        # Table input works since step 597 and
        # LatestDiagonal(1) is 150 (latest origin-1 value);
        # this pin's 100 expectation is itself wrong, so the
        # pin stays as a record, not as a defect.
        e = env("data=table([1;1;2],[1;2;1],[100;150;120],"
                "'VariableNames',{'OriginYear',"
                "'DevelopmentYear','ReportedClaims'});"
                "d=developmentTriangle(data);"
                "s=d.LatestDiagonal(1);")
        self.assertEqual(float(get(e).ravel()[0]), 100.0)

    def test_d7_portfolio_ecl_scenarios(self):
        # MATLAB portfolioECL weights macro scenarios.
        e = env("s=portfolioECL([0.01 0.02],[0.4 0.4],"
                "[1000 900],'ScenarioProbabilities',"
                "[0.6 0.4]);")
        self.assertTrue(np.isfinite(float(get(e).ravel()[0])))


if __name__ == "__main__":
    unittest.main()
