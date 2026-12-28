#!/usr/bin/env python3
"""Independent witness for srpt.m (size-based scheduling
in the M/G/1 queue: SRPT, SJF, processor sharing and
FCFS on a lognormal job-size stream, plus the
exponential mis-specification).

The .m script is run through Taraz (mr.run_source);
every printed number is consumed exactly once and
compared with a recomputation that shares no code with
the script:

  * The script integrates on a trapezoid grid in
    u = log size.  Here the partial moments
    m1(x) = int_0^x t f(t) dt and m2(x) are the
    analytic lognormal forms (normal CDF via erf),
    m1(x) = Phi((log x - mu - sigma^2)/sigma),
    m2(x) = E[S^2] Phi((log x - mu - 2 sigma^2)/sigma),
    and the analytic exponential forms
    1 - e^-x (1 + x) and 2 - e^-x (x^2 + 2x + 2).
  * Conditional mean responses use the Schrage-Miller
    SRPT formula, the Cobham continuum SJF formula,
    PS x/(1-rho) and Pollaczek-Khinchine FCFS, with
    the SRPT residence integral int_0^x dt/(1-rho(t))
    done by adaptive quadrature (scipy.integrate.quad)
    in u, not by cumulative trapezoid.
  * Mean responses are adaptive quadratures over u of
    the conditional formulas against the size density;
    the SRPT residence part is integrated in the
    swapped form int_0^inf P(S > t)/(1 - rho(t)) dt,
    a different integral from the one the script
    accumulates.  PS and FCFS means are the closed
    forms E[S]/(1-rho) and E[S] + lambda E[S^2] /
    (2 (1 - rho)).
  * Quantiles are analytic (NormalDist inverse CDF);
    crossovers are Brent roots of the analytic
    conditional-response differences in log size;
    load-concentration rows are analytic tail
    probabilities and partial moments.
  * Identities are asserted, not assumed: PS mean is
    10 at every Cs^2 (insensitivity), FCFS mean depends
    only on E[S^2], SRPT mean falls as Cs^2 rises
    while SJF and FCFS rise, and the exponential
    prediction understates FCFS by the printed factor.

Integers, tabulated inputs and booleans are compared
exactly, other values to 1e-6 relative (the script
prints %.10g and its grid is trapezoid in log size).
"""
import math
import os
import sys
from statistics import NormalDist

from scipy import integrate, optimize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

LAM = 0.9
CS2 = 9.0
XQ = [0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 100]
PQ = [0.5, 0.9, 0.99, 0.999]
RHOS = [0.5, 0.7, 0.8, 0.9, 0.95]
CS_LIST = [1, 4, 9, 19]
XE = [0.1, 1, 10]
XT = [1, 3, 10, 30]

_ND = NormalDist()


def phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


class Lognorm:
    """E[S] = 1, given Cs^2."""

    def __init__(self, cs2):
        self.cs2 = cs2
        self.s2 = math.log(1.0 + cs2)
        self.sig = math.sqrt(self.s2)
        self.mu = -self.s2 / 2.0
        self.es2 = 1.0 + cs2

    def cdf(self, x):
        return phi((math.log(x) - self.mu) / self.sig)

    def m1(self, x):
        return phi((math.log(x) - self.mu - self.s2)
                   / self.sig)

    def m2(self, x):
        return self.es2 * phi(
            (math.log(x) - self.mu - 2.0 * self.s2)
            / self.sig)

    def pdf_u(self, u):
        z = (u - self.mu) / self.sig
        return math.exp(-0.5 * z * z) \
            / (self.sig * math.sqrt(2.0 * math.pi))

    def quantile(self, p):
        return math.exp(self.mu
                        + self.sig * _ND.inv_cdf(p))


class Exponential:
    """E[S] = 1, Cs^2 = 1."""

    es2 = 2.0

    def cdf(self, x):
        return 1.0 - math.exp(-x)

    def m1(self, x):
        return 1.0 - math.exp(-x) * (1.0 + x)

    def m2(self, x):
        return 2.0 - math.exp(-x) * (x * x + 2.0 * x + 2.0)

    def pdf_u(self, u):
        return math.exp(u - math.exp(u))


def cond(dist, lam, x):
    """E[T(x)] under SRPT, SJF, PS, FCFS."""
    rho_x = lam * dist.m1(x)
    residence = integrate.quad(
        lambda u: math.exp(u)
        / (1.0 - lam * dist.m1(math.exp(u))),
        -30.0, math.log(x), epsabs=1e-13, limit=300)[0]
    srpt = lam * dist.m2(x) / (2.0 * (1.0 - rho_x) ** 2) \
        + residence
    sjf = x + lam * dist.es2 / (2.0 * (1.0 - rho_x) ** 2)
    ps = x / (1.0 - lam)
    fcfs = x + lam * dist.es2 / (2.0 * (1.0 - lam))
    return [srpt, sjf, ps, fcfs]


def means(dist, lam):
    """Mean response under SRPT, SJF, PS, FCFS."""
    wait = integrate.quad(
        lambda u: dist.pdf_u(u) * lam * dist.m2(math.exp(u))
        / (2.0 * (1.0 - lam * dist.m1(math.exp(u))) ** 2),
        -30.0, 30.0, epsabs=1e-12, limit=300)[0]
    residence = integrate.quad(
        lambda u: math.exp(u)
        * (1.0 - dist.cdf(math.exp(u)))
        / (1.0 - lam * dist.m1(math.exp(u))),
        -30.0, 30.0, epsabs=1e-12, limit=300)[0]
    sjf = integrate.quad(
        lambda u: dist.pdf_u(u)
        * (math.exp(u) + lam * dist.es2
           / (2.0 * (1.0 - lam * dist.m1(math.exp(u))) ** 2)),
        -30.0, 30.0, epsabs=1e-12, limit=300)[0]
    return [wait + residence, sjf, 1.0 / (1.0 - lam),
            1.0 + lam * dist.es2 / (2.0 * (1.0 - lam))]


def main():
    with open(os.path.join(HERE, "srpt.m")) as fh:
        source = fh.read()
    printed = [float(v) for v in run_source(source).output]
    cursor = 0
    checks = 0

    def take(expected, exact=False):
        nonlocal cursor, checks
        value = printed[cursor]
        cursor += 1
        checks += 1
        if exact:
            assert value == expected, (cursor, value, expected)
        else:
            tol = 1e-6 * max(1.0, abs(expected))
            assert abs(value - expected) <= tol, \
                (cursor, value, expected)

    def take_row(row, exact_cols=()):
        for k, v in enumerate(row):
            take(v, exact=(k in exact_cols))

    dist = Lognorm(CS2)

    # Header.
    take_row([LAM, LAM, CS2, dist.s2, dist.sig, dist.mu,
              1.0, dist.es2], exact_cols=(0, 1, 2))

    # Conditional-response size table.
    cond_rows = {}
    for x in XQ:
        t = cond(dist, LAM, x)
        cond_rows[x] = t
        take_row([x, 1.0 - dist.cdf(x), 1.0 - dist.m1(x),
                  LAM * dist.m1(x), dist.m1(x), dist.m2(x),
                  t[0], t[1], t[2], t[3],
                  t[0] / x, t[3] / x], exact_cols=(0,))

    # Quantiles.
    for p in PQ:
        take_row([p, dist.quantile(p)], exact_cols=(0,))

    # Mean responses, mean numbers, ratios.
    main_means = means(dist, LAM)
    take_row(main_means)
    take_row([LAM * v for v in main_means])
    take_row([main_means[3] / main_means[0],
              main_means[2] / main_means[0],
              main_means[1] / main_means[0]])
    assert main_means[0] < main_means[1] \
        < main_means[2] < main_means[3]

    # Load sweep.
    load_means = []
    for rho in RHOS:
        mi = means(dist, rho)
        load_means.append(mi)
        take_row([rho] + mi + [mi[3] / mi[0]],
                 exact_cols=(0,))

    # Variability sweep.
    cs_means = []
    for cs2 in CS_LIST:
        di = Lognorm(cs2)
        mi = means(di, LAM)
        cs_means.append(mi)
        take_row([cs2, di.s2] + mi + [mi[3] / mi[0]],
                 exact_cols=(0,))
        # Insensitivity and two-moment identities.
        assert abs(mi[2] - 10.0) < 1e-12
        assert abs(mi[3] - (1.0 + LAM * (1.0 + cs2)
                            / (2.0 * (1.0 - LAM)))) < 1e-12
    assert cs_means[3][0] < cs_means[0][0]      # SRPT falls
    assert cs_means[3][1] > cs_means[0][1]      # SJF rises
    assert cs_means[3][3] > 9.0 * cs_means[0][3]

    # Exponential mis-specification.
    exp_dist = Exponential()
    exp_means = means(exp_dist, LAM)
    take_row(exp_means)
    take_row([a / b for a, b in zip(main_means, exp_means)])
    assert abs(exp_means[2] - main_means[2]) < 1e-12
    assert exp_means[3] < main_means[3] / 4.0
    assert exp_means[0] > main_means[0]
    for x in XE:
        t = cond(exp_dist, LAM, x)
        take_row([x, t[0], t[1], t[3]], exact_cols=(0,))

    # Crossovers: SRPT against FCFS, SJF, PS.
    cross = []
    for idx in (3, 1, 2):
        root = optimize.brentq(
            lambda lx: cond(dist, LAM, math.exp(lx))[0]
            - cond(dist, LAM, math.exp(lx))[idx],
            -6.0, 10.0, xtol=1e-12)
        cross.append(math.exp(root))
        take(cross[-1])
    assert cross[0] < cross[1] < cross[2]
    assert cond_rows[30][0] > cond_rows[30][3]
    assert dist.cdf(30) > 0.998

    # Load concentration above thresholds.
    for x in XT:
        surv = 1.0 - dist.cdf(x)
        load_above = 1.0 - dist.m1(x)
        take_row([x, surv, load_above, load_above / surv],
                 exact_cols=(0,))

    # Boolean checks.
    expected_bools = [
        main_means[0] < main_means[1],
        main_means[1] < main_means[2],
        main_means[2] < main_means[3],
        cond_rows[0.1][0] < cond_rows[0.1][2] / 5.0,
        cond_rows[30][0] > cond_rows[30][3],
        cs_means[3][0] < cs_means[0][0],
        cs_means[3][3] > 9.0 * cs_means[0][3],
        exp_means[3] < main_means[3] / 4.0,
    ]
    for expected in expected_bools:
        take(1.0 if expected else 0.0, exact=True)

    assert cursor == len(printed), (cursor, len(printed))
    assert checks == len(printed), (checks, len(printed))
    print(f"PASS {checks}/{len(printed)}: every printed "
          f"value checked against analytic partial moments "
          f"and adaptive quadrature (SRPT residence "
          f"integrated in swapped form for the mean, "
          f"Brent crossovers, analytic quantiles); mean "
          f"response SRPT {main_means[0]:.6f}, SJF "
          f"{main_means[1]:.6f}, PS {main_means[2]:.6f}, "
          f"FCFS {main_means[3]:.6f} (FCFS/SRPT "
          f"{main_means[3] / main_means[0]:.4f}); "
          f"E[T(0.1)] SRPT {cond_rows[0.1][0]:.6f} vs SJF "
          f"{cond_rows[0.1][1]:.6f} vs FCFS "
          f"{cond_rows[0.1][3]:.6f}; E[T(30)] SRPT "
          f"{cond_rows[30][0]:.4f} vs FCFS "
          f"{cond_rows[30][3]:.4f}; crossovers FCFS "
          f"{cross[0]:.4f}, SJF {cross[1]:.4f}, PS "
          f"{cross[2]:.4f}; SRPT mean over Cs^2 "
          f"{[round(m[0], 6) for m in cs_means]} while FCFS "
          f"{[round(m[3], 4) for m in cs_means]}; "
          f"exponential prediction FCFS {exp_means[3]:.4f} "
          f"against actual {main_means[3]:.4f}, SRPT "
          f"predicted {exp_means[0]:.6f} against actual "
          f"{main_means[0]:.6f}; inputs and booleans exact, "
          f"other values rel. tol. 1e-6).")


if __name__ == "__main__":
    main()
