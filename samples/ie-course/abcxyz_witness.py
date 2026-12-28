#!/usr/bin/env python3
"""Independent witness for abcxyz.m (ABC/XYZ inventory
classification with differentiated cycle-service-level
safety stock, priced against uniform service).

Everything is recomputed independently from the
specification in the .m header; the demand matrix and
parameters are parsed out of abcxyz.m and cross-checked
against constants below.

Independent routes, deliberately different from the .m
(which classifies by a cumulative-share walk, uses
norminv/normcdf and the closed-form normal loss
function):
(1) Classification by explicit ranking arithmetic in
    numpy (argsort of usage value, cumulative shares,
    CV thresholds applied as boolean masks), with the
    3x3 grid built by counting masks.
(2) Safety stock from scipy.stats.norm.ppf and the
    expected shortage per cycle from numerical
    integration of the lead-time-demand density,
    ESC = integral_{ROP}^{inf} (x - ROP) f(x) dx
    (scipy.integrate.quad), not the loss-function
    formula the .m uses.
(3) Monte Carlo simulation of lead-time demand:
    400,000 seeded normal draws per SKU; the empirical
    cycle service P(demand <= ROP) and empirical mean
    shortage E[max(demand - ROP, 0)] must match the
    printed service target and ESC within sampling
    tolerance. This is the trajectory-level check that
    the ROP actually delivers the promised service.
(4) Structural identities: value shares and grid
    shares sum to 100; grid counts sum to n and match
    the ABC/XYZ marginals; differentiated SS value
    lies between uniform-95 and uniform-99 while its
    shortage lies between theirs in the opposite
    order; sensitivity SS value strictly increases and
    shortage strictly decreases along the ordered
    service triples; widening ABC cutoffs never moves
    an item to a lower class (A count non-decreasing,
    C count non-increasing) and likewise for XYZ.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import math
import os
import re
import sys

import numpy as np
from scipy.integrate import quad
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "abcxyz.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

N = 12
K = 50.0
HRATE = 0.25
CUTA, CUTB = 0.8, 0.95
CVX, CVY = 0.5, 1.0
SVC = np.array([0.99, 0.95, 0.9])
C = np.array([40, 80, 40, 10, 25, 15, 60, 3, 200, 8, 20, 5],
             dtype=float)
L = np.array([1, 2, 1, 0.5, 1.5, 1, 2, 0.5, 3, 1, 1, 2],
             dtype=float)
M = np.array([
    [980, 1020, 990, 1010, 1005, 995, 1015, 985, 1000, 1025, 975, 1000],
    [50, 900, 20, 1200, 80, 10, 800, 40, 1100, 100, 30, 700],
    [500, 520, 480, 510, 495, 505, 515, 490, 500, 525, 485, 500],
    [20, 90, 30, 100, 40, 25, 85, 35, 95, 28, 80, 45],
    [0, 200, 0, 300, 5, 150, 0, 250, 2, 180, 0, 220],
    [300, 280, 320, 290, 310, 295, 305, 285, 315, 300, 290, 310],
    [30, 180, 50, 200, 60, 40, 170, 55, 150, 45, 190, 70],
    [1000, 1050, 950, 1020, 980, 1010, 990, 1030, 970, 1000, 1015, 985],
    [20, 25, 18, 22, 24, 19, 21, 23, 20, 22, 18, 24],
    [400, 100, 600, 200, 500, 150, 550, 250, 450, 120, 580, 220],
    [150, 160, 140, 155, 145, 150, 158, 142, 152, 148, 155, 150],
    [0, 8, 0, 10, 0, 7, 0, 9, 0, 8, 0, 6],
], dtype=float)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=2e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m -----------------------
def parse_scalar(name):
    m = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    return float(m.group(1))


def parse_vector(name):
    m = re.search(rf"^{name} = \[([0-9. ]+)\];", SRC, re.M)
    return [float(x) for x in m.group(1).split()]


check(parse_scalar("n") == N, "n in .m")
check(parse_scalar("K") == K, "K in .m")
check(parse_scalar("hrate") == HRATE, "hrate in .m")
check(parse_scalar("cutA") == CUTA, "cutA in .m")
check(parse_scalar("cutB") == CUTB, "cutB in .m")
check(parse_scalar("cvX") == CVX, "cvX in .m")
check(parse_scalar("cvY") == CVY, "cvY in .m")
check(parse_vector("svc") == list(SVC), "svc in .m")
check(parse_vector("c") == list(C), "c in .m")
check(parse_vector("L") == list(L), "L in .m")
m_mat = re.search(r"^M = \[(.*?)\];", SRC, re.M | re.S)
rows = []
for row in m_mat.group(1).replace("...", " ").split(";"):
    vals = [float(x) for x in row.split()]
    if vals:
        rows.append(vals)
check(np.array_equal(np.array(rows), M), "M in .m")

# --- demand statistics and classification ----------------
mu = M.mean(axis=1)
sd = M.std(axis=1, ddof=1)
cv = sd / mu
D = 12 * mu
val = D * C
total_val = val.sum()
order = np.argsort(-val, kind="stable")
cum_share = np.cumsum(val[order]) / total_val
before = np.concatenate([[0.0], cum_share[:-1]])


def classify_abc(cut_a, cut_b):
    codes = np.empty(N, dtype=int)
    for rank, i in enumerate(order):
        codes[i] = 1 if before[rank] < cut_a else \
            (2 if before[rank] < cut_b else 3)
    return codes


def classify_xyz(cvx, cvy):
    return np.where(cv < cvx, 1, np.where(cv < cvy, 2, 3))


abc = classify_abc(CUTA, CUTB)
xyz = classify_xyz(CVX, CVY)
check(list(abc) == [1, 1, 1, 3, 3, 2, 1, 2, 2, 2, 2, 3],
      f"ABC codes {list(abc)}")
check(list(xyz) == [1, 3, 1, 2, 3, 1, 2, 1, 1, 2, 1, 3],
      f"XYZ codes {list(xyz)}")
check(close(100 * (val / total_val).sum(), 100.0, 1e-12),
      "value shares do not sum to 100")

grid_cnt = np.array([[int(((abc == a) & (xyz == x)).sum())
                      for x in (1, 2, 3)] for a in (1, 2, 3)])
grid_share = np.array(
    [[100 * val[(abc == a) & (xyz == x)].sum() / total_val
      for x in (1, 2, 3)] for a in (1, 2, 3)])
check(grid_cnt.sum() == N, "grid counts do not sum to n")
check(list(grid_cnt.sum(axis=1))
      == [int((abc == k).sum()) for k in (1, 2, 3)],
      "grid row marginals != ABC counts")
check(list(grid_cnt.sum(axis=0))
      == [int((xyz == k).sum()) for k in (1, 2, 3)],
      "grid column marginals != XYZ counts")
check(close(grid_share.sum(), 100.0, 1e-12),
      "grid shares do not sum to 100")


def class_summary(codes):
    out = []
    for k in (1, 2, 3):
        mask = codes == k
        out += [int(mask.sum()), 100 * mask.sum() / N,
                float(val[mask].sum()),
                100 * val[mask].sum() / total_val]
    return out


# --- policy machinery: ESC by numerical integration ------
def esc_integral(i, service):
    """E[max(X-ROP,0)], X ~ N(mu*L, (sd*sqrt(L))^2)."""
    mean_l = mu[i] * L[i]
    sigma_l = sd[i] * math.sqrt(L[i])
    rop = mean_l + norm.ppf(service) * sigma_l
    val_int, _ = quad(
        lambda x: (x - rop) * norm.pdf(x, mean_l, sigma_l),
        rop, np.inf, epsabs=1e-12)
    return val_int


def policy_rows(svc_item):
    rows = []
    for i in range(N):
        z = float(norm.ppf(svc_item[i]))
        sigma_l = sd[i] * math.sqrt(L[i])
        ss = z * sigma_l
        rop = mu[i] * L[i] + ss
        q = math.sqrt(2 * K * D[i] / (HRATE * C[i]))
        esc = esc_integral(i, svc_item[i])
        rows.append([svc_item[i], z, sigma_l, ss, C[i] * ss,
                     rop, q, D[i] / q, esc, esc * D[i] / q,
                     100 * (1 - esc / q)])
    return rows


def policy_totals(svc_item):
    rows = policy_rows(svc_item)
    ssv = sum(r[4] for r in rows)
    short = sum(r[9] for r in rows)
    return [ssv, HRATE * ssv, short,
            100 * (1 - short / D.sum())]


svc_item = SVC[abc - 1]
diff_rows = policy_rows(svc_item)
diff_tot = policy_totals(svc_item)
uni = {}
for u in (0.95, 0.99):
    uni[u] = policy_totals(np.full(N, u))
check(uni[0.95][0] < diff_tot[0] < uni[0.99][0],
      "differentiated SS value not between uniform 95/99")
check(uni[0.99][2] < diff_tot[2] < uni[0.95][2],
      "differentiated shortage not between uniform 99/95")
# The single AZ item dominates the safety-stock bill.
check(diff_rows[1][4] > 0.8 * diff_tot[0],
      "AZ item 2 does not dominate SS value as expected")

# --- Monte Carlo lead-time-demand simulation -------------
rng = np.random.default_rng(20261225)
draws = 400_000
for i in range(N):
    mean_l = mu[i] * L[i]
    sigma_l = sd[i] * math.sqrt(L[i])
    rop = diff_rows[i][5]
    x = rng.normal(mean_l, sigma_l, draws)
    emp_service = float((x <= rop).mean())
    # binomial sd at p=0.9..0.99, 400k draws: <= 0.0005
    check(abs(emp_service - svc_item[i]) < 0.0025,
          f"item {i+1}: simulated service {emp_service:.4f} "
          f"!= target {svc_item[i]}")
    emp_esc = float(np.maximum(x - rop, 0).mean())
    check(abs(emp_esc - diff_rows[i][8])
          <= 0.03 * max(1.0, diff_rows[i][8]),
          f"item {i+1}: simulated ESC {emp_esc:.4f} "
          f"!= analytic {diff_rows[i][8]:.4f}")

# --- sensitivities ---------------------------------------
triples = [(0.99, 0.95, 0.9), (0.98, 0.95, 0.9),
           (0.99, 0.97, 0.95), (0.95, 0.95, 0.95),
           (0.99, 0.99, 0.99)]
sens_rows = []
for trip in triples:
    tot = policy_totals(np.array(trip)[abc - 1])
    sens_rows.append(list(trip) + tot)
# Ordered by generosity: uniform95 < (98,95,90) < base
# < (99,97,95) < uniform99 in SS value, reverse shortage.
order_sens = [3, 1, 0, 2, 4]
ssvs = [sens_rows[r][3] for r in order_sens]
shorts = [sens_rows[r][5] for r in order_sens]
check(all(b > a for a, b in zip(ssvs, ssvs[1:])),
      "sensitivity SS value not strictly increasing")
check(all(b < a for a, b in zip(shorts, shorts[1:])),
      "sensitivity shortage not strictly decreasing")
check(close(sens_rows[0][3], diff_tot[0], 1e-12),
      "base triple != differentiated totals")
check(close(sens_rows[3][3], uni[0.95][0], 1e-12)
      and close(sens_rows[4][3], uni[0.99][0], 1e-12),
      "uniform triples != uniform totals")

abc_cuts = [(0.7, 0.9), (0.8, 0.95), (0.85, 0.97)]
abc_sens = []
for cut_a, cut_b in abc_cuts:
    codes = classify_abc(cut_a, cut_b)
    counts = [int((codes == k).sum()) for k in (1, 2, 3)]
    shares = [100 * val[codes == k].sum() / total_val
              for k in (1, 2, 3)]
    abc_sens.append([cut_a, cut_b] + counts + shares)
check(all(b[2] >= a[2] for a, b in zip(abc_sens, abc_sens[1:])),
      "widening ABC cutoffs shrank class A")
check(all(b[4] <= a[4] for a, b in zip(abc_sens, abc_sens[1:])),
      "widening ABC cutoffs grew class C")

xyz_cuts = [(0.4, 0.8), (0.5, 1.0), (0.6, 1.2)]
xyz_sens = []
for cvx, cvy in xyz_cuts:
    codes = classify_xyz(cvx, cvy)
    xyz_sens.append([cvx, cvy]
                    + [int((codes == k).sum())
                       for k in (1, 2, 3)])
check(all(b[2] >= a[2] for a, b in zip(xyz_sens, xyz_sens[1:])),
      "widening XYZ cutoffs shrank class X")
check(all(b[4] <= a[4] for a, b in zip(xyz_sens, xyz_sens[1:])),
      "widening XYZ cutoffs grew class Z")

# --- expected printed stream, in .m order ----------------
expected = [N, 12, K, HRATE, CUTA, CUTB, CVX, CVY] \
    + list(SVC) + list(C) + list(L)
for i in range(N):
    expected += [mu[i], sd[i], cv[i], D[i], val[i],
                 100 * val[i] / total_val, abc[i], xyz[i]]
expected += [int(i) + 1 for i in order]
expected += list(100 * cum_share)
expected += class_summary(abc)
expected += class_summary(xyz)
expected += [int(v) for v in grid_cnt.ravel()]
expected += list(grid_share.ravel())
for row in diff_rows:
    expected += row
expected += diff_tot
for u in (0.95, 0.99):
    expected += uni[u] + [uni[u][0] - diff_tot[0],
                          100 * (uni[u][0] - diff_tot[0])
                          / diff_tot[0]]
for row in sens_rows:
    expected += row
for row in abc_sens:
    expected += row
for row in xyz_sens:
    expected += row

# --- run the .m twice through mr.run_source --------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for i, (got, want) in enumerate(zip(v, expected)):
    check(close(got, want),
          f"value {i}: printed {got} != expected {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print("  " + f)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value "
      f"checked (classification by numpy ranking/masks; "
      f"z from scipy norm.ppf; expected shortage by "
      f"numerical integration of the lead-time-demand "
      f"density, not the loss-function formula; Monte "
      f"Carlo lead-time demand, 400,000 seeded draws per "
      f"SKU, empirical service and shortage vs printed "
      f"targets; structural identities; two "
      f"mr.run_source runs identical).")
print(f"ABC counts {[int((abc==k).sum()) for k in (1,2,3)]} "
      f"value shares "
      f"{[round(100*val[abc==k].sum()/total_val,2) for k in (1,2,3)]}%; "
      f"XYZ counts {[int((xyz==k).sum()) for k in (1,2,3)]}; "
      f"grid {grid_cnt.tolist()}.")
print(f"Differentiated (99/95/90): SS value "
      f"{diff_tot[0]:.2f}, holding {diff_tot[1]:.2f}/yr, "
      f"shortage {diff_tot[2]:.2f} units/yr, fill "
      f"{diff_tot[3]:.4f}%. Uniform 95: SS "
      f"{uni[0.95][0]:.2f} "
      f"({100*(uni[0.95][0]-diff_tot[0])/diff_tot[0]:.2f}%), "
      f"shortage {uni[0.95][2]:.2f}. Uniform 99: SS "
      f"{uni[0.99][0]:.2f} "
      f"({100*(uni[0.99][0]-diff_tot[0])/diff_tot[0]:.2f}%), "
      f"shortage {uni[0.99][2]:.2f}.")
print(f"AZ item 2 alone: SS value {diff_rows[1][4]:.2f} = "
      f"{100*diff_rows[1][4]/diff_tot[0]:.2f}% of the "
      f"whole safety-stock investment.")
