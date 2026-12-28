#!/usr/bin/env python3
"""Independent witness for learncurve.m (learning-curve
estimation, forecasting and pricing: Crawford unit
model fitted to recorded unit times, exact cumulative
totals, Wright cumulative-average contrast, batch
quote, break-even and target quantities, learning-rate
sensitivity, plateau variant).

Everything is recomputed independently from the
specification in the .m header; parameters are parsed
out of learncurve.m and cross-checked against constants
below.

Independent routes, deliberately different from the
.m: the log-log line is refit by numpy least squares
(lstsq, QR) where the .m uses textbook normal equations
from raw sums, and standard errors come from the
(X'X)^-1 covariance matrix.  Cumulative times are
brute-force sums with math.fsum over per-unit terms
where the .m accumulates in a loop.  Break-even and
target quantities are found by scanning n = 1, 2, ...
for the first unit meeting the condition, where the
.m solves the closed-form root and ceilings it; both
must agree, and the printed neighbours either side of
each ceiling must bracket the threshold.  The
Euler-Maclaurin integral estimate is checked against
the exact sum and against the plain integral bounds
for a decreasing convex integrand.  Doubling ratios,
Wright/Crawford totals, sensitivity totals and plateau
totals are all recomputed from the fitted (T1, b).

Statistical certificates: the fitted learning rate's
approximate 95% interval (normal multiplier on SE(b),
mapped through 2^b) must contain the round 0.85 the
data were built around and must be narrow (width under
0.02), R^2 must exceed 0.99, and every observation must
sit within 5% of its fitted value -- the fit is a
measurement, not a story.  Sensitivity totals must be
strictly increasing in the learning rate, plateau unit
times must exceed Crawford's and approach the floor,
and the Wright total must understate the Crawford
total at every forecast quantity (the confusion the
.m prices).

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked.  Prints PASS n/n.
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "learncurve.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

N_OBS = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64]
T_OBS = [120.00, 99.96, 95.53, 85.83, 80.41, 71.48,
         67.68, 62.01, 58.10, 52.18, 48.42, 44.81]
WAGE, MATERIAL, PRICE = 60.0, 40.0, 85.0
TARGET, T_INF = 25.0, 18.0
N_DOUBLE = [1, 2, 4, 8, 16, 32, 64, 128]
N_FORECAST = [100, 256, 500, 1000]
N_MARGINAL = [64, 65, 256]
RATES = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
BATCH_FIRST, BATCH_LAST = 65, 256

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-9):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m, cross-checked --------
def parse_array(name):
    body = re.search(rf"^{name} = \[([0-9. ]+)\];", SRC,
                     re.M).group(1)
    return [float(v) for v in body.split()]


check(parse_array("nObs") == [float(v) for v in N_OBS],
      "nObs in .m disagrees")
check(parse_array("tObs") == T_OBS, "tObs in .m disagrees")
check(parse_array("nDouble") == [float(v) for v in N_DOUBLE],
      "nDouble in .m disagrees")
check(parse_array("nForecast")
      == [float(v) for v in N_FORECAST],
      "nForecast in .m disagrees")
check(parse_array("nMarginal")
      == [float(v) for v in N_MARGINAL],
      "nMarginal in .m disagrees")
check(parse_array("rates") == RATES, "rates in .m disagrees")


def parse_scalar(name):
    return float(re.search(rf"^{name} = ([0-9.]+);", SRC,
                           re.M).group(1))


for name, want in [("nCount", len(N_OBS)), ("wage", WAGE),
                   ("material", MATERIAL), ("price", PRICE),
                   ("targetTime", TARGET), ("tInf", T_INF),
                   ("batchFirst", BATCH_FIRST),
                   ("batchLast", BATCH_LAST)]:
    check(parse_scalar(name) == want,
          f"{name} in .m disagrees with {want}")
check(all(T_OBS[i] > T_OBS[i + 1]
          for i in range(len(T_OBS) - 1)),
      "observed unit times not decreasing")
check(T_INF < min(T_OBS), "plateau floor above observations")

# --- refit by QR least squares (independent of .m sums) --
x = np.log(np.array(N_OBS, dtype=float))
y = np.log(np.array(T_OBS, dtype=float))
design = np.vstack([np.ones_like(x), x]).T
coef, *_ = np.linalg.lstsq(design, y, rcond=None)
A_FIT, B_FIT = float(coef[0]), float(coef[1])
T1 = math.exp(A_FIT)
RATE = 2.0 ** B_FIT
resid = y - design @ coef
sse = float(resid @ resid)
syy = float(((y - y.mean()) ** 2).sum())
R2 = 1.0 - sse / syy
RESID_SD = math.sqrt(sse / (len(N_OBS) - 2))
cov = RESID_SD ** 2 * np.linalg.inv(design.T @ design)
SE_A, SE_B = math.sqrt(cov[0, 0]), math.sqrt(cov[1, 1])

check(B_FIT < 0, "slope not negative")
check(0.80 < RATE < 0.90, f"learning rate {RATE} implausible")
check(R2 > 0.99, f"R^2 {R2} not above 0.99")
check(max(abs(float(r)) for r in resid) < 0.05,
      "an observation sits over 5% from the fit")
lo = 2.0 ** (B_FIT - 1.96 * SE_B)
hi = 2.0 ** (B_FIT + 1.96 * SE_B)
check(lo < 0.85 < hi,
      f"95% interval [{lo:.4f}, {hi:.4f}] misses 0.85")
check(hi - lo < 0.02, "learning-rate interval too wide")
check(abs(float(resid.sum())) < 1e-12, "residuals do not sum to 0")
check(abs(float(x @ resid)) < 1e-12,
      "x-weighted residuals do not sum to 0")


def unit(n, t1=T1, b=B_FIT):
    return t1 * n ** b


def total_to(n, t1=T1, b=B_FIT):
    """Brute-force exact cumulative time, fsum route."""
    return math.fsum(t1 * k ** b for k in range(1, n + 1))


TOTALS = {n: total_to(n) for n in N_FORECAST}
for n in N_FORECAST:
    # Decreasing convex integrand: integral bounds on the sum.
    plain = T1 * (n ** (B_FIT + 1) - 1.0) / (B_FIT + 1)
    check(plain + unit(n) < TOTALS[n] < plain + T1,
          f"exact total at {n} outside integral bounds")
    check(unit(n) < TOTALS[n] / n < T1,
          f"average at {n} not between unit time and T1")
check(all(unit(2 * n) / unit(n) == RATE or
          close(unit(2 * n) / unit(n), RATE, 1e-12)
          for n in N_DOUBLE),
      "doubling ratio is not the learning rate")

# Break-even and target by brute scan (no closed form).
THRESHOLD = (PRICE - MATERIAL) * 60.0 / WAGE
N_BE = next(n for n in range(1, 100000)
            if MATERIAL + WAGE * unit(n) / 60.0 <= PRICE)
N_TARGET = next(n for n in range(1, 100000)
                if unit(n) <= TARGET)
check(unit(N_BE - 1) > THRESHOLD >= unit(N_BE),
      "break-even scan does not bracket the threshold")
check(unit(N_TARGET - 1) > TARGET >= unit(N_TARGET),
      "target scan does not bracket the target time")
B_REQ = math.log(TARGET / T1) / math.log(500)
check(2.0 ** B_REQ < RATE,
      "required rate at 500 is not faster than fitted")

# Batch economics by brute sum.
BATCH_TIME = math.fsum(unit(k)
                       for k in range(BATCH_FIRST,
                                      BATCH_LAST + 1))
BATCH_COUNT = BATCH_LAST - BATCH_FIRST + 1
BATCH_AVG = BATCH_TIME / BATCH_COUNT
BATCH_COST = MATERIAL + WAGE * BATCH_AVG / 60.0
check(close(BATCH_TIME, TOTALS[256] - total_to(64), 1e-12),
      "batch time is not total(256) - total(64)")
check(BATCH_COST < PRICE, "batch average cost above price")
check(unit(BATCH_FIRST) > BATCH_AVG > unit(BATCH_LAST),
      "batch average not between its edge unit times")

# Sensitivity and plateau certificates.
SENS = {}
for rate in RATES:
    b_here = math.log2(rate)
    SENS[rate] = (b_here, unit(1000, b=b_here),
                  total_to(1000, b=b_here))
sens_totals = [SENS[r][2] for r in RATES]
check(all(sens_totals[i] < sens_totals[i + 1]
          for i in range(len(RATES) - 1)),
      "sensitivity totals not increasing in learning rate")
check(SENS[0.95][2] > 2.0 * SENS[0.80][2],
      "95% curve total not over twice the 80% total")
PLATEAU = {}
for n in N_FORECAST:
    p_unit = T_INF + (T1 - T_INF) * n ** B_FIT
    p_total = math.fsum(T_INF + (T1 - T_INF) * k ** B_FIT
                        for k in range(1, n + 1))
    PLATEAU[n] = (p_unit, p_total)
    check(p_unit > unit(n), f"plateau unit not above Crawford {n}")
    check(p_total > TOTALS[n],
          f"plateau total not above Crawford {n}")
check(PLATEAU[1000][0] > T_INF, "plateau unit below its floor")
for n in N_FORECAST:
    wright_total = T1 * n ** (B_FIT + 1)
    check(wright_total < TOTALS[n],
          f"Wright total does not understate Crawford at {n}")
    check((B_FIT + 1) * unit(n) < unit(n),
          f"Wright implied unit not below Crawford unit at {n}")

# --- run the .m twice through mr.run_source --------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
expected_len = (6 + 7 * len(N_OBS) + 8 + 4 * len(N_DOUBLE)
                + 6 * len(N_FORECAST) + 6 * len(N_FORECAST)
                + 10 + 4 * len(N_MARGINAL) + 7 + 6
                + 6 * len(RATES) + 1 + 6 * len(N_FORECAST) + 3)
check(len(v) == expected_len,
      f"printed {len(v)} values, expected {expected_len}")
pos = 0


def take():
    global pos
    val = v[pos]
    pos += 1
    return val


for want, label in [(len(N_OBS), "count"), (WAGE, "wage"),
                    (MATERIAL, "material"), (PRICE, "price"),
                    (TARGET, "target"), (T_INF, "tInf")]:
    check(close(take(), want, 1e-12), f"printed {label}")
for i, (n, t) in enumerate(zip(N_OBS, T_OBS)):
    n_p, t_p, x_p, y_p = take(), take(), take(), take()
    fit_p, resid_p, pct_p = take(), take(), take()
    fitted = math.exp(A_FIT + B_FIT * math.log(n))
    check(n_p == n and close(t_p, t, 1e-12),
          f"observation row {i} id/value")
    check(close(x_p, math.log(n)), f"log n row {i}")
    check(close(y_p, math.log(t)), f"log t row {i}")
    check(close(fit_p, fitted), f"fitted t row {i}")
    check(close(resid_p, float(resid[i])), f"log residual row {i}")
    check(close(pct_p, 100.0 * (t / fitted - 1.0)),
          f"residual percent row {i}")
for want, label in [(A_FIT, "intercept"), (B_FIT, "slope"),
                    (T1, "T1"), (RATE, "learning rate"),
                    (R2, "R^2"), (RESID_SD, "residual sd"),
                    (SE_B, "SE(b)"), (SE_A, "SE(a)")]:
    check(close(take(), want), f"printed {label}")
for n in N_DOUBLE:
    n_p, here_p, next_p, ratio_p = take(), take(), take(), take()
    check(n_p == n, f"doubling row id {n_p}")
    check(close(here_p, unit(n)), f"T({n}) doubling")
    check(close(next_p, unit(2 * n)), f"T({2 * n}) doubling")
    check(close(ratio_p, RATE),
          f"doubling ratio at {n} is not L")
for n in N_FORECAST:
    n_p, unit_p, total_p = take(), take(), take()
    avg_p, integ_p, err_p = take(), take(), take()
    integ = (T1 * (n ** (B_FIT + 1) - 1.0) / (B_FIT + 1)
             + (T1 + unit(n)) / 2.0)
    check(n_p == n, f"forecast row id {n_p}")
    check(close(unit_p, unit(n)), f"T({n}) forecast")
    check(close(total_p, TOTALS[n]), f"exact total to {n}")
    check(close(avg_p, TOTALS[n] / n), f"average to {n}")
    check(close(integ_p, integ), f"integral estimate at {n}")
    check(close(err_p, 100.0 * (integ - TOTALS[n]) / TOTALS[n],
                1e-6), f"integral error percent at {n}")
    check(abs(err_p) < 0.1,
          f"integral estimate at {n} off by over 0.1%")
for n in N_FORECAST:
    n_p, cumavg_p, wtotal_p = take(), take(), take()
    ctotal_p, ratio_p, implied_p = take(), take(), take()
    check(n_p == n, f"Wright row id {n_p}")
    check(close(cumavg_p, unit(n)), f"Wright cumavg at {n}")
    check(close(wtotal_p, T1 * n ** (B_FIT + 1)),
          f"Wright total at {n}")
    check(close(ctotal_p, TOTALS[n]), f"Crawford total at {n}")
    check(close(ratio_p, T1 * n ** (B_FIT + 1) / TOTALS[n]),
          f"Wright/Crawford ratio at {n}")
    check(ratio_p < 1.0, f"Wright ratio not below 1 at {n}")
    check(close(implied_p, (B_FIT + 1) * unit(n)),
          f"Wright implied unit at {n}")
batch_printed = [take() for _ in range(10)]
batch_want = [BATCH_FIRST, BATCH_LAST, BATCH_COUNT, BATCH_TIME,
              BATCH_AVG, WAGE * BATCH_AVG / 60.0, BATCH_COST,
              PRICE - BATCH_COST, PRICE * BATCH_COUNT,
              (PRICE - BATCH_COST) * BATCH_COUNT]
for got, want, label in zip(
        batch_printed, batch_want,
        ["first", "last", "count", "time", "avg time",
         "labour", "unit cost", "margin", "revenue", "profit"]):
    check(close(got, want), f"batch {label}: {got} vs {want}")
for n in N_MARGINAL:
    n_p, unit_p, cost_p, margin_p = take(), take(), take(), take()
    cost = MATERIAL + WAGE * unit(n) / 60.0
    check(n_p == n, f"marginal row id {n_p}")
    check(close(unit_p, unit(n)), f"marginal T({n})")
    check(close(cost_p, cost), f"marginal cost at {n}")
    check(close(margin_p, PRICE - cost), f"marginal margin {n}")
thr_p, nstar_p, nbe_p = take(), take(), take()
tprev_p, cprev_p, there_p, chere_p = take(), take(), take(), take()
check(close(thr_p, THRESHOLD, 1e-12), "break-even threshold")
check(close(nstar_p, (THRESHOLD / T1) ** (1.0 / B_FIT)),
      "break-even continuous root")
check(nbe_p == N_BE,
      f"break-even ceiling {nbe_p} != brute scan {N_BE}")
check(close(tprev_p, unit(N_BE - 1)), "T before break-even")
check(close(cprev_p, MATERIAL + WAGE * unit(N_BE - 1) / 60.0),
      "cost before break-even")
check(cprev_p > PRICE, "unit before break-even already covers")
check(close(there_p, unit(N_BE)), "T at break-even")
check(close(chere_p, MATERIAL + WAGE * unit(N_BE) / 60.0),
      "cost at break-even")
check(chere_p <= PRICE, "break-even unit does not cover price")
nstar_p, ntarget_p = take(), take()
tprev_p, there_p, breq_p, lreq_p = take(), take(), take(), take()
check(close(nstar_p, (TARGET / T1) ** (1.0 / B_FIT)),
      "target continuous root")
check(ntarget_p == N_TARGET,
      f"target ceiling {ntarget_p} != brute scan {N_TARGET}")
check(close(tprev_p, unit(N_TARGET - 1)), "T before target")
check(tprev_p > TARGET, "unit before target already at target")
check(close(there_p, unit(N_TARGET)), "T at target")
check(there_p <= TARGET, "target unit above target time")
check(close(breq_p, B_REQ), "required b at 500")
check(close(lreq_p, 2.0 ** B_REQ), "required L at 500")
for rate in RATES:
    rate_p, b_p, unit_p = take(), take(), take()
    total_p, avg_p, ratio_p = take(), take(), take()
    b_here, unit_here, total_here = SENS[rate]
    check(close(rate_p, rate, 1e-12), f"sensitivity row {rate}")
    check(close(b_p, b_here), f"sensitivity b at {rate}")
    check(close(unit_p, unit_here), f"sensitivity T(1000) {rate}")
    check(close(total_p, total_here),
          f"sensitivity total at {rate}")
    check(close(avg_p, total_here / 1000.0),
          f"sensitivity average at {rate}")
    check(close(ratio_p, total_here / TOTALS[1000]),
          f"sensitivity ratio at {rate}")
check(close(take(), T_INF, 1e-12), "printed plateau floor")
for n in N_FORECAST:
    n_p, punit_p, cunit_p = take(), take(), take()
    diff_p, ptotal_p, ctotal_p = take(), take(), take()
    p_unit, p_total = PLATEAU[n]
    check(n_p == n, f"plateau row id {n_p}")
    check(close(punit_p, p_unit), f"plateau unit at {n}")
    check(close(cunit_p, unit(n)), f"Crawford unit at {n}")
    check(close(diff_p, 100.0 * (p_unit / unit(n) - 1.0), 1e-6),
          f"plateau difference percent at {n}")
    check(diff_p > 0, f"plateau not above Crawford at {n}")
    check(close(ptotal_p, p_total), f"plateau total at {n}")
    check(close(ctotal_p, TOTALS[n]), f"Crawford total {n} again")
maxresid_p, sumresid_p, sumxresid_p = take(), take(), take()
check(close(maxresid_p, max(abs(float(r)) for r in resid)),
      "largest log residual")
# %.10g printing of near-zero sums: absolute tolerance.
check(abs(sumresid_p) < 1e-9, f"sum residuals {sumresid_p}")
check(abs(sumxresid_p) < 1e-9, f"sum x*residuals {sumxresid_p}")
check(pos == len(v), f"consumed {pos} of {len(v)} values")

if failures:
    print(f"FAIL: {len(failures)} of {checks} checks failed")
    for f in failures[:20]:
        print(" ", f)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(parameters parsed from learncurve.m; log-log fit "
      f"by QR least squares against the .m normal "
      f"equations, standard errors from (X'X)^-1; exact "
      f"cumulative totals by brute-force fsum; "
      f"break-even and target by brute scan against "
      f"closed-form roots; integral estimate against "
      f"exact sum and integral bounds; doubling, "
      f"Wright/Crawford, sensitivity and plateau totals "
      f"recomputed; two mr.run_source runs identical).")
print(f"Fit: T1={T1:.4f} min, b={B_FIT:.6f}, learning rate "
      f"L={RATE:.4f} (approx. 95% interval "
      f"[{lo:.4f}, {hi:.4f}]), R^2={R2:.6f}, residual sd "
      f"{RESID_SD:.4f} in log space. Unit times: "
      + ", ".join(f"T({n})={unit(n):.2f}" for n in N_FORECAST)
      + " min; exact totals "
      + ", ".join(f"{TOTALS[n]:.1f}" for n in N_FORECAST)
      + " min.")
print(f"Batch {BATCH_FIRST}..{BATCH_LAST}: {BATCH_TIME:.1f} min, "
      f"average {BATCH_AVG:.2f} min/unit, unit cost "
      f"{BATCH_COST:.2f} at price {PRICE:.0f}, margin "
      f"{PRICE - BATCH_COST:.2f}/unit, batch profit "
      f"{(PRICE - BATCH_COST) * BATCH_COUNT:.1f}. Break-even "
      f"first at unit {N_BE} (T={unit(N_BE):.2f} min, cost "
      f"{MATERIAL + WAGE * unit(N_BE) / 60.0:.2f}); unit "
      f"{N_BE - 1} still costs "
      f"{MATERIAL + WAGE * unit(N_BE - 1) / 60.0:.2f}. "
      f"{TARGET:.0f}-minute target first at unit {N_TARGET}; "
      f"hitting it by 500 would need L={2.0 ** B_REQ:.4f}.")
print(f"Wright total understates Crawford by "
      + ", ".join(
          f"{100.0 * (1.0 - T1 * n ** (B_FIT + 1) / TOTALS[n]):.1f}%"
          f" at {n}" for n in N_FORECAST)
      + f". Sensitivity totals to 1000: "
      + ", ".join(f"L={r:.2f}: {SENS[r][2]:.0f} min"
                  for r in RATES)
      + f". Plateau floor {T_INF:.0f} min: unit at 1000 "
      f"{PLATEAU[1000][0]:.2f} vs Crawford {unit(1000):.2f} min.")
