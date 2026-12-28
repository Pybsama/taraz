#!/usr/bin/env python3
"""Independent witness for mg1.m (M/G/1 Pollaczek-Khinchine).

The instance constants are parsed out of mg1.m and
cross-checked against the constants below, so script and
witness cannot silently disagree about the data. Everything
else is recomputed here independently of the .m code:

  * mean values come from the E[S^2] form of the
    Pollaczek-Khinchine formula, Lq = lam^2 E[S^2]/(2(1-rho))
    with E[S^2] = (1+Cs2) E[S]^2 (the .m uses the algebraically
    equivalent rho^2 (1+Cs2)/(2(1-rho)) form);
  * three of the five variability cases are also validated by
    discrete-event simulation of the Lindley recursion
    W(n+1) = max(0, W(n) + S(n) - A(n)) with seeded numpy
    draws: deterministic service (Cs2 = 0), exponential
    (Cs2 = 1) and lognormal with Cs2 = 4, all at mean 0.1 h.
    Simulated mean waits must land within 8% of the formula
    (the seeded runs land within about 4%);
  * each required mu for the 15-minute mean-wait target is
    re-solved by scipy.optimize.brentq on Wq(mu) - target,
    not by the quadratic formula the .m uses;
  * the capacity grid optimum at Cs2 = 2 is bracketed by the
    continuous optimum from scipy.optimize.minimize_scalar:
    the grid best must lie within one grid step (0.25) of the
    continuous minimiser and cost no more than 0.1% above it;
  * the mu matching the standardised L at Cs2 = 4 is found by
    an independent scan.

The instance claims are asserted, not assumed: at fixed
rho = 0.8 mean wait is exactly proportional to (1+Cs2), so
Cs2 = 4 waits five times as long as M/D/1; raising rho from
0.8 to 0.95 multiplies the M/M/1 mean wait by 4.75; meeting
the wait target at Cs2 = 4 needs rho down at 0.58 while M/D/1
meets it at rho = 0.83; the capacity optimum moves right as
variability grows (Cs2 = 0, 2, 4); and cutting Cs2 from 4 to
1 at mu = 10 saves more holding cost than the programme
costs, matching what raising mu to about 12 would do.
The .m script is run through Taraz (mr.run_source); integers
are compared exactly, other values to 1e-6 relative (the
script prints %.10g).
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

LAM, MU, WQ_TARGET, A_COST, H_COST = 8.0, 10.0, 0.25, 12.0, 30.0
CS2_CASES = [0.0, 0.5, 1.0, 2.0, 4.0]
RHO_CASES = [0.5, 0.7, 0.8, 0.9, 0.95]
CS2_SENS = [0.0, 1.0, 4.0]
PROGRAMME = 90.0


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def scalar(name):
        return float(re.search(rf"^\s*{name}\s*=\s*([0-9.]+);",
                               code, re.M).group(1))

    def vec(name):
        return [float(v) for v in re.search(
            rf"\b{name}\s*=\s*\[([0-9. ]+)\];", code).group(1).split()]

    return (scalar("lam"), scalar("mu"), scalar("wq_target"),
            scalar("a"), scalar("h"), vec("cs2_cases"),
            vec("rho_cases"), vec("cs2_sens"), scalar("programme"))


def lq_pk(lam, mu, cs2):
    """P-K mean number waiting via E[S^2] = (1+Cs2)/mu^2."""
    rho = lam / mu
    es2 = (1 + cs2) / mu ** 2
    return lam ** 2 * es2 / (2 * (1 - rho))


def mean_l(lam, mu, cs2):
    return lq_pk(lam, mu, cs2) + lam / mu


def simulate_wq_minutes(cs2, seed=248, n=300_000, warmup=10_000):
    """Lindley-recursion simulation of mean wait, in minutes."""
    import numpy as np

    rng = np.random.default_rng(seed)
    gaps = rng.exponential(1.0 / LAM, n)
    if cs2 == 0.0:
        service = np.full(n, 1.0 / MU)
    elif cs2 == 1.0:
        service = rng.exponential(1.0 / MU, n)
    else:  # lognormal with the requested Cs2, mean 1/MU
        sigma2 = math.log(1 + cs2)
        service = rng.lognormal(
            mean=math.log(1.0 / MU) - sigma2 / 2,
            sigma=math.sqrt(sigma2), size=n)
    wait, total = 0.0, 0.0
    for i in range(n):
        if i >= warmup:
            total += wait
        wait = max(0.0, wait + service[i] - gaps[i])
    return 60.0 * total / (n - warmup)


def main():
    with open(os.path.join(HERE, "mg1.m")) as fh:
        source = fh.read()
    (lam, mu, target, a, h, cs2_cases, rho_cases, cs2_sens,
     programme) = parse_m_data(source)
    assert (lam, mu, target, a, h) == (LAM, MU, WQ_TARGET,
                                       A_COST, H_COST)
    assert cs2_cases == CS2_CASES and rho_cases == RHO_CASES
    assert cs2_sens == CS2_SENS and programme == PROGRAMME
    rho, es = lam / mu, 1.0 / mu

    # Simulation witness for three variability cases.
    sim = {}
    for cs2 in (0.0, 1.0, 4.0):
        formula = 60.0 * lq_pk(lam, mu, cs2) / lam
        sim[cs2] = simulate_wq_minutes(cs2)
        assert abs(sim[cs2] / formula - 1) < 0.08, (cs2, sim[cs2],
                                                    formula)

    # Required mu by root-finding, not the quadratic.
    from scipy.optimize import brentq, minimize_scalar
    mu_req = {}
    for cs2 in cs2_cases:
        mu_req[cs2] = brentq(
            lambda m: lq_pk(lam, m, cs2) / lam - target,
            lam + 1e-9, 100.0, xtol=1e-13)

    # Capacity grid optima and the continuous bracket at Cs2=2.
    def grid_best(cs2):
        grid = [9.0 + 0.25 * i for i in range(45)]
        return min(((a * m + h * mean_l(lam, m, cs2), m)
                    for m in grid))[::-1]  # (mu, total)

    best = {cs2: grid_best(cs2) for cs2 in (0.0, 2.0, 4.0)}
    cont = minimize_scalar(
        lambda m: a * m + h * mean_l(lam, m, 2.0),
        bounds=(lam + 0.01, 30.0), method="bounded",
        options={"xatol": 1e-12})
    assert abs(best[2.0][0] - cont.x) <= 0.25, (best[2.0], cont.x)
    assert best[2.0][1] <= 1.001 * cont.fun, (best[2.0], cont.fun)

    # Variability reduction and the matching mu scan.
    l_before, l_after = mean_l(lam, mu, 4.0), mean_l(lam, mu, 1.0)
    saving = h * (l_before - l_after)
    mu_match = mu
    while mean_l(lam, mu_match, 4.0) > l_after:
        mu_match += 0.01

    # The instance claims.
    wq = {cs2: 60.0 * lq_pk(lam, mu, cs2) / lam
          for cs2 in cs2_cases}
    assert math.isclose(wq[4.0] / wq[0.0], 5.0, rel_tol=1e-12)
    wq_rho = {r: 60.0 * lq_pk(mu * r, mu, 1.0) / (mu * r)
              for r in rho_cases}
    assert math.isclose(wq_rho[0.95] / wq_rho[0.8], 4.75,
                        rel_tol=1e-12)
    assert lam / mu_req[4.0] < 0.58 and lam / mu_req[0.0] > 0.82
    assert best[0.0][0] < best[2.0][0] < best[4.0][0]
    assert saving > programme and 12.0 <= mu_match <= 12.02

    expected = [("lam", lam, True), ("mu", mu, True),
                ("rho", rho, False), ("E[S] hours", es, False),
                ("Wq target hours", target, False),
                ("capacity cost a", a, True),
                ("holding cost h", h, True)]
    for cs2 in cs2_cases:
        lq = lq_pk(lam, mu, cs2)
        expected += [
            (f"Cs2={cs2:g} case", cs2, False),
            (f"Cs2={cs2:g} E[S^2]", (1 + cs2) * es ** 2, False),
            (f"Cs2={cs2:g} Lq", lq, False),
            (f"Cs2={cs2:g} L", lq + rho, False),
            (f"Cs2={cs2:g} Wq minutes", 60 * lq / lam, False),
            (f"Cs2={cs2:g} W minutes", 60 * (lq / lam + es), False),
            (f"Cs2={cs2:g} Wq vs M/M/1", wq[cs2] / wq[1.0], False),
        ]
    for r in rho_cases:
        expected.append((f"rho={r:g} case", r, False))
        for cs2 in cs2_sens:
            expected.append((
                f"rho={r:g} Cs2={cs2:g} Wq minutes",
                60 * lq_pk(mu * r, mu, cs2) / (mu * r), False))
    for cs2 in cs2_cases:
        m = mu_req[cs2]
        expected += [
            (f"required Cs2={cs2:g} case", cs2, False),
            (f"required Cs2={cs2:g} mu (brentq)", m, False),
            (f"required Cs2={cs2:g} rho", lam / m, False),
            (f"required Cs2={cs2:g} Wq minutes",
             60 * lq_pk(lam, m, cs2) / lam, False),
        ]
    best_mu, best_total = best[2.0]
    total_mu10 = a * mu + h * mean_l(lam, mu, 2.0)
    expected += [
        ("capacity Cs2=2 best grid mu", best_mu, False),
        ("capacity Cs2=2 rho", lam / best_mu, False),
        ("capacity Cs2=2 L", mean_l(lam, best_mu, 2.0), False),
        ("capacity Cs2=2 server cost", a * best_mu, False),
        ("capacity Cs2=2 holding cost",
         h * mean_l(lam, best_mu, 2.0), False),
        ("capacity Cs2=2 total cost", best_total, False),
        ("capacity Cs2=2 total at mu=10", total_mu10, False),
        ("capacity saving vs mu=10 (%)",
         100 * (total_mu10 - best_total) / total_mu10, False),
        ("capacity Cs2=0 best grid mu", best[0.0][0], False),
        ("capacity Cs2=0 total cost", best[0.0][1], False),
        ("capacity Cs2=4 best grid mu", best[4.0][0], False),
        ("capacity Cs2=4 total cost", best[4.0][1], False),
        ("variability L before (Cs2=4)", l_before, False),
        ("variability L after (Cs2=1)", l_after, False),
        ("variability L reduction", l_before - l_after, False),
        ("variability holding saving/hour", saving, False),
        ("variability programme cost/hour", programme, True),
        ("variability net benefit/hour", saving - programme, False),
        ("variability break-even cost/hour", saving, False),
        ("mu at Cs2=4 matching standardised L", mu_match, False),
        ("L at matching mu", mean_l(lam, mu_match, 4.0), False),
    ]

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), (len(printed),
                                           len(expected))
    print(f"{'#':>3}  {'quantity':<42} {'Taraz (.m)':>12} "
          f"{'independent':>12}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<42} {got:>12.10g} "
              f"{want:>12.10g}")
        if exact:
            assert got == want, f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-12), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed values "
          f"match the independent recomputation (P-K via E[S^2]; "
          f"required mu by scipy brentq; capacity grid bracketed "
          f"by the continuous optimum mu={cont.x:.6g}, "
          f"cost {cont.fun:.10g}; integers exact, other values "
          f"rel. tol. 1e-6).")
    print("Simulation (Lindley, 300k jobs, seed 248) mean Wq "
          "minutes vs formula: " + ", ".join(
              f"Cs2={cs2:g} sim {sim[cs2]:.6g} vs "
              f"{wq[cs2]:.6g}" for cs2 in (0.0, 1.0, 4.0)) + ".")
    print(f"Wq minutes at rho=0.8: " + ", ".join(
        f"Cs2={cs2:g} {wq[cs2]:.6g}" for cs2 in cs2_cases)
        + f"; capacity best mu Cs2=0/2/4 = {best[0.0][0]:g}/"
          f"{best[2.0][0]:g}/{best[4.0][0]:g}; variability cut "
          f"4->1 saves {saving:.6g}/hour vs programme "
          f"{programme:g}, matching mu={mu_match:.6g} at Cs2=4.")


if __name__ == "__main__":
    main()
