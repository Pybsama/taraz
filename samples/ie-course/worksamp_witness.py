#!/usr/bin/env python3
"""Independent witness for worksamp.m (work sampling
of a 5-operator cell: pilot, sample-size design,
10-day main study with p-chart, standard time from
the sampled productive proportion, idle-claim test,
before/after kaizen comparison, observer cost).

Different route from the .m throughout.  The .m
uses closed-form n = ceil(z^2 p(1-p)/e^2); here
every required n is re-found by brute-force search
for the smallest integer n whose margin of error
meets the target.  Wilson bounds are re-derived as
roots of the score quadratic (ph-p)^2 = z^2 p(1-p)/n
rather than the centre/half-width formula, and are
bracketed against exact Clopper-Pearson intervals
(scipy beta quantiles).  The idle claim is also
tested with the exact binomial test, the
before/after difference with Fisher's exact test
and a chi-square test, and the detectable-
difference n by inverting the power function and
by Monte Carlo simulation of the two-proportion
z test.  Wald-interval coverage and the sampling
SE at n = 1100 are checked by seeded Monte Carlo
(200,000 binomial draws).  Daily/category/unit
totals are reconciled from the raw data.

Structural claims checked, not just numbers: only
day 7 is out of control on the initial p-chart and
all remaining days are in control on the revised
chart; the main study meets the absolute 0.03
target (MOE ~0.0294) but not the relative 5%
target (~5.37%); excluding day 7 raises p from
0.5473 to 0.5697 yet pushes the MOE to ~0.0308,
past target, leaving extra observations owed; the
idle claim (<=10%) is rejected by z and exact
tests (pIdle ~13.8%); the after-kaizen productive
proportion rises ~9.27 points with a CI excluding
zero; the divisor allowance convention gives a
larger standard time than the (1+allow) convention
at every positive allowance; continuous observation
would take ~12.1x the observer hours.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked.  Prints PASS n/n.
"""
import math
import os
import re
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "worksamp.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

PILOT = [68, 14, 12, 10, 16]
N_PILOT = 120
DAILY_PROD = [64, 61, 66, 59, 63, 65, 38, 62, 60, 64]
DAILY_UNITS = [1860, 1795, 1910, 1740, 1835, 1880,
               1210, 1815, 1770, 1855]
MAIN = [602, 118, 132, 96, 152]
N_AFTER, PROD_AFTER, IDLE_AFTER = 800, 512, 72
E_ABS, E_REL = 0.03, 0.05
DAYS, OPS, ROUNDS_DAY, SHIFT = 10, 5, 22, 480
RATING, ALLOW, CLAIM = 1.08, 0.15, 0.10
TOUR_MIN, WAGE = 9, 38

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- data parsed from the .m, cross-checked ----------
check("SYNTHETIC DATA" in SRC, "synthetic label missing")


def parse_vec(name):
    m = re.search(rf"^{name} = \[(.*?)\];", SRC, re.M | re.S)
    return [float(x) for x in
            m.group(1).replace("...", " ").split()]


for name, want in [("pilotCounts", PILOT),
                   ("dailyProd", DAILY_PROD),
                   ("dailyUnits", DAILY_UNITS),
                   ("mainCounts", MAIN)]:
    got = parse_vec(name)
    check(got == [float(x) for x in want],
          f"{name} in .m {got} != {want}")
for name, want in [("nPilot", N_PILOT), ("nAfter", N_AFTER),
                   ("prodAfter", PROD_AFTER),
                   ("idleAfter", IDLE_AFTER),
                   ("eAbs", E_ABS), ("eRel", E_REL),
                   ("days", DAYS), ("ops", OPS),
                   ("roundsPerDay", ROUNDS_DAY),
                   ("shiftMin", SHIFT), ("rating", RATING),
                   ("allow", ALLOW), ("claimIdle", CLAIM),
                   ("tourMin", TOUR_MIN), ("wage", WAGE)]:
    got = float(re.search(rf"^{name} = ([0-9.]+);",
                          SRC, re.M).group(1))
    check(got == want, f"{name} in .m {got} != {want}")

# --- independent machinery ---------------------------
z95 = stats.norm.ppf(0.975)
check(sum(PILOT) == N_PILOT, "pilot counts do not sum")
check(sum(MAIN) == 1100, "main counts do not sum to 1100")
check(sum(DAILY_PROD) == MAIN[0],
      "daily productive != main productive")
check(len(DAILY_PROD) == DAYS and len(DAILY_UNITS) == DAYS,
      "daily series length")


def n_brute(p, z, e):
    """Smallest n with z*sqrt(p(1-p)/n) <= e, by search."""
    n = 1
    while z * math.sqrt(p * (1 - p) / n) > e:
        n += 1
    return n


def wilson_roots(k, n, z=z95):
    """Score interval as roots of the quadratic
    (1+z^2/n) p^2 - (2 ph + z^2/n) p + ph^2 = 0."""
    ph = k / n
    a = 1 + z * z / n
    b = -(2 * ph + z * z / n)
    c = ph * ph
    disc = math.sqrt(b * b - 4 * a * c)
    return (-b - disc) / (2 * a), (-b + disc) / (2 * a)


def clopper_pearson(k, n):
    lo = stats.beta.ppf(0.025, k, n - k + 1)
    hi = stats.beta.ppf(0.975, k + 1, n - k)
    return lo, hi


p_pilot = PILOT[0] / N_PILOT
n_abs = n_brute(p_pilot, z95, E_ABS)
n_worst = n_brute(0.5, z95, E_ABS)
n_rel = n_brute(p_pilot, z95, E_REL * p_pilot)
check((n_abs, n_worst, n_rel) == (1049, 1068, 1176),
      f"design n {(n_abs, n_worst, n_rel)}")
rounds_needed = math.ceil(n_abs / OPS)
n_per_day = OPS * ROUNDS_DAY
n_main = n_per_day * DAYS
check(n_main >= n_abs and n_main < n_rel,
      "planned n should meet absolute, miss relative")

p_main = MAIN[0] / n_main
se_day = math.sqrt(p_main * (1 - p_main) / n_per_day)
lcl, ucl = p_main - 3 * se_day, p_main + 3 * se_day
out = [d for d in range(DAYS)
       if not lcl <= DAILY_PROD[d] / n_per_day <= ucl]
check(out == [6], f"out-of-control days {out}, want [6]")

se_main = math.sqrt(p_main * (1 - p_main) / n_main)
moe_main = z95 * se_main
check(moe_main <= E_ABS, "main MOE misses absolute target")
check(moe_main / p_main > E_REL,
      "main MOE unexpectedly meets relative target")
for k, n, label in [(PILOT[0], N_PILOT, "pilot"),
                    (MAIN[0], n_main, "main"),
                    (MAIN[4], n_main, "idle")]:
    wlo, whi = wilson_roots(k, n)
    clo, chi = clopper_pearson(k, n)
    check(clo <= wlo and whi <= chi,
          f"{label}: Wilson not inside Clopper-Pearson")
    check(chi - clo > whi - wlo,
          f"{label}: exact interval not wider than Wilson")

n_rev = n_main - n_per_day
prod_rev = MAIN[0] - DAILY_PROD[6]
p_rev = prod_rev / n_rev
se_rev = math.sqrt(p_rev * (1 - p_rev) / n_rev)
moe_rev = z95 * se_rev
check(p_rev > p_main, "excluding day 7 should raise p")
check(moe_rev > E_ABS,
      "excluding day 7 should push MOE past target")
n_req_rev = n_brute(p_rev, z95, E_ABS)
extra = max(0, n_req_rev - n_rev)
check(extra > 0, "no extra observations owed after exclusion")
se_day_rev = math.sqrt(p_rev * (1 - p_rev) / n_per_day)
lcl_rev = p_rev - 3 * se_day_rev
ucl_rev = p_rev + 3 * se_day_rev
rest_ok = all(lcl_rev <= DAILY_PROD[d] / n_per_day <= ucl_rev
              for d in range(DAYS) if d != 6)
check(rest_ok, "a remaining day is out on revised chart")

tot_min_all = OPS * DAYS * SHIFT
tot_units_all = sum(DAILY_UNITS)
tot_min_rev = OPS * (DAYS - 1) * SHIFT
tot_units_rev = tot_units_all - DAILY_UNITS[6]
states = []
for mins, units, p in [(tot_min_all, tot_units_all, p_main),
                       (tot_min_rev, tot_units_rev, p_rev)]:
    normal = mins * p * RATING / units
    states.append(dict(mins=mins, units=units, p=p,
                       normal=normal,
                       std_plus=normal * (1 + ALLOW),
                       std_div=normal / (1 - ALLOW)))
    check(states[-1]["std_div"] > states[-1]["std_plus"],
          "divisor convention should exceed (1+allow)")

p_idle = MAIN[4] / n_main
se_null = math.sqrt(CLAIM * (1 - CLAIM) / n_main)
z_idle = (p_idle - CLAIM) / se_null
p_idle_val = stats.norm.sf(z_idle)
exact_idle = stats.binomtest(MAIN[4], n_main, CLAIM,
                             alternative="greater").pvalue
check(p_idle_val < 0.05 and exact_idle < 0.05,
      "idle claim should be rejected by both tests")
check(exact_idle > p_idle_val,
      "exact idle p-value should exceed normal approx")

p_after = PROD_AFTER / N_AFTER
diff = p_after - p_main
p_pool = (MAIN[0] + PROD_AFTER) / (n_main + N_AFTER)
se_pool = math.sqrt(p_pool * (1 - p_pool)
                    * (1 / n_main + 1 / N_AFTER))
z_diff = diff / se_pool
p_diff = 2 * stats.norm.sf(abs(z_diff))
se_diff = math.sqrt(p_main * (1 - p_main) / n_main
                    + p_after * (1 - p_after) / N_AFTER)
check(diff - z95 * se_diff > 0,
      "difference CI should exclude zero")
fisher_p = stats.fisher_exact(
    [[MAIN[0], n_main - MAIN[0]],
     [PROD_AFTER, N_AFTER - PROD_AFTER]]).pvalue
chi2_p = stats.chi2_contingency(
    [[MAIN[0], n_main - MAIN[0]],
     [PROD_AFTER, N_AFTER - PROD_AFTER]],
    correction=False).pvalue
check(fisher_p < 0.001 and chi2_p < 0.001,
      "exact/chi2 tests should confirm the rise")
check(close(chi2_p, p_diff, 1e-6),
      "chi-square p != pooled-z p (z^2 identity)")

# Detectable-difference n: invert power, then simulate.
p_base, delta = 0.55, 0.05
z_beta = stats.norm.ppf(0.80)


def power_at(n):
    p_alt = p_base + delta
    p_bar = (p_base + p_alt) / 2
    crit = z95 * math.sqrt(2 * p_bar * (1 - p_bar) / n)
    se_alt = math.sqrt((p_base * (1 - p_base)
                        + p_alt * (1 - p_alt)) / n)
    return stats.norm.sf((crit - delta) / se_alt)


n_group = 1
while power_at(n_group) < 0.80:
    n_group += 1
check(0.80 <= power_at(n_group) < 0.81,
      f"power at n_group {power_at(n_group)}")
rng = np.random.default_rng(20261227)
reps = 60000
x1 = rng.binomial(n_group, p_base, reps)
x2 = rng.binomial(n_group, p_base + delta, reps)
ph1, ph2 = x1 / n_group, x2 / n_group
pp = (x1 + x2) / (2 * n_group)
se_mc = np.sqrt(pp * (1 - pp) * 2 / n_group)
power_mc = float(np.mean(np.abs(ph2 - ph1) / se_mc > z95))
check(0.77 < power_mc < 0.83,
      f"Monte Carlo power {power_mc} not near 0.80")

# Monte Carlo coverage / SE of the main-study design.
draws = rng.binomial(n_main, 0.55, 200000) / n_main
se_mc_main = float(np.std(draws, ddof=1))
se_theory = math.sqrt(0.55 * 0.45 / n_main)
check(close(se_mc_main, se_theory, 0.01),
      f"MC SE {se_mc_main} vs theory {se_theory}")
half = z95 * np.sqrt(draws * (1 - draws) / n_main)
coverage = float(np.mean(np.abs(draws - 0.55) <= half))
check(0.94 < coverage < 0.96,
      f"Wald coverage {coverage} not near 0.95")

pilot_rounds = math.ceil(N_PILOT / OPS)
main_rounds = ROUNDS_DAY * DAYS
pilot_hours = pilot_rounds * TOUR_MIN / 60
main_hours = main_rounds * TOUR_MIN / 60
cont_hours = OPS * DAYS * SHIFT / 60
check(12 < cont_hours / main_hours < 12.2,
      "continuous/main observer ratio")

# --- expected printed stream, in .m order ------------
exp = []
for c in range(5):
    pc = PILOT[c] / N_PILOT
    se = math.sqrt(pc * (1 - pc) / N_PILOT)
    exp += [PILOT[c], pc, se, pc - z95 * se, pc + z95 * se]
exp += [E_ABS, E_REL, DAYS, OPS, ROUNDS_DAY, SHIFT,
        RATING, ALLOW, CLAIM, TOUR_MIN, WAGE]
wlo, whi = wilson_roots(PILOT[0], N_PILOT)
exp += [z95, p_pilot, n_abs, n_worst, n_rel,
        rounds_needed, math.ceil(rounds_needed / DAYS),
        n_per_day, n_main, n_main - n_abs, wlo, whi]
exp += [p_main, lcl, ucl]
for d in range(DAYS):
    pd = DAILY_PROD[d] / n_per_day
    exp += [DAILY_PROD[d], DAILY_UNITS[d], pd,
            1.0 if lcl <= pd <= ucl else 0.0]
for c in range(5):
    exp += [MAIN[c], MAIN[c] / n_main]
wlo, whi = wilson_roots(MAIN[0], n_main)
exp += [p_main, se_main, moe_main, p_main - moe_main,
        p_main + moe_main, wlo, whi, moe_main / p_main * 100,
        1.0 if moe_main <= E_ABS else 0.0,
        1.0 if moe_main / p_main <= E_REL else 0.0]
wlo, whi = wilson_roots(prod_rev, n_rev)
exp += [n_rev, prod_rev, p_rev, se_rev, moe_rev, wlo, whi,
        lcl_rev, ucl_rev, n_req_rev, extra,
        1.0 if rest_ok else 0.0]
for st in states:
    exp += [st["mins"], st["units"], st["p"], st["normal"],
            st["std_plus"], st["std_div"],
            60 / st["std_plus"], st["mins"] / st["units"]]
wlo, whi = wilson_roots(MAIN[4], n_main)
exp += [MAIN[4], p_idle, se_null, z_idle, p_idle_val,
        wlo, whi, 1.0 if p_idle_val < 0.05 else 0.0]
exp += [N_AFTER, PROD_AFTER, IDLE_AFTER, p_after,
        IDLE_AFTER / N_AFTER, diff, se_pool, z_diff, p_diff,
        diff - z95 * se_diff, diff + z95 * se_diff,
        1.0 if p_diff < 0.05 else 0.0]
exp += [p_base, delta, z_beta, n_group, 2 * n_group]
exp += [pilot_rounds, main_rounds, pilot_hours, main_hours,
        pilot_hours * WAGE, main_hours * WAGE,
        main_hours * WAGE / n_main, cont_hours,
        cont_hours / main_hours, cont_hours - main_hours]
for e in (0.01, 0.02, 0.03, 0.05):
    exp += [e, n_brute(p_pilot, z95, e)]
for conf in (0.90, 0.95, 0.99):
    zk = stats.norm.ppf((1 + conf) / 2)
    exp += [conf, zk, n_brute(p_pilot, zk, E_ABS)]
for pv in (0.1, 0.3, 0.5, 0.7, 0.9):
    exp += [pv, n_brute(pv, z95, E_ABS)]
normal_rev = states[1]["normal"]
for al in (0.0, 0.10, 0.15, 0.20):
    exp += [al, normal_rev * (1 + al), normal_rev / (1 - al)]
exp += [0.0, 0.0, 0.0, 0.0, 0.0]
check(len(exp) == 218, f"expected stream {len(exp)} != 218")

# --- run the .m twice through mr.run_source ----------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 218, f"printed {len(v)}, expected 218")
for i, want in enumerate(exp):
    tol = 1e-6 if i >= 213 else 1e-7
    check(close(v[i], want, tol),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (worksamp: pilot p "
      f"{p_pilot:.4f}, n_abs {n_abs} (worst {n_worst}, "
      f"relative {n_rel}), planned {n_main}, p_main "
      f"{p_main:.4f} MOE {moe_main:.4f} (rel "
      f"{moe_main / p_main * 100:.2f}%), day 7 out of "
      f"control, revised p {p_rev:.4f} MOE {moe_rev:.4f} "
      f"extra obs {extra}, standard "
      f"{states[0]['std_plus']:.4f} all-days / "
      f"{states[1]['std_plus']:.4f} revised min/unit, "
      f"idle {p_idle:.4f} z {z_idle:.2f} exact p "
      f"{exact_idle:.2g}, after diff +{diff * 100:.2f} pts "
      f"CI [{diff - z95 * se_diff:.4f}, "
      f"{diff + z95 * se_diff:.4f}] Fisher p "
      f"{fisher_p:.2g}, n/group to detect 5 pts "
      f"{n_group} (MC power {power_mc:.3f}), Wald "
      f"coverage MC {coverage:.4f}, observer "
      f"{main_hours:.0f}h vs continuous {cont_hours:.0f}h; "
      f"brute-force n search + Wilson roots + exact "
      f"binomial/Fisher + Monte Carlo vs .m closed "
      f"forms, two mr.run_source runs identical).")
