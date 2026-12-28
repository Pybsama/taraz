#!/usr/bin/env python3
"""Independent witness for pricenews.m (price-setting
newsvendor after Petruzzi and Dada, Operations
Research 47(2), 183-194, 1999: additive demand
D = a - b p + e, e uniform on [-A, A]; price and
stock chosen together before the season, unit cost
c, salvage s; compared with the sequential
monopoly-price rule, a fixed list price, and
mean-stock rules).

Different route from the .m throughout.  The .m
uses closed forms: the critical-fractile stocking
factor z = A(2F - 1) with F = (p - c)/(p - s),
expected leftover (z + A)^2/(4A) and shortage
(A - z)^2/(4A), and golden-section search over
price with z re-optimised.  Here every expectation
is a Gauss-Legendre quadrature of the realised
quantity over e, split at the kink e = z so each
segment is linear and the quadrature is exact --
no leftover/shortage closed form and no fractile
inversion anywhere.  The joint optimum is a
multi-start Nelder-Mead search over (p, q) on the
quadrature profit, polished by a second simplex
run; fixed-price stocks and the mean-stock price
are bounded scalar minimisations of the same
quadrature profit.  Two further independent checks:
a global grid enumeration over (p, q) with demand
on a 300-point midpoint rule for e, whose argmax
must sit beside the simplex optimum and whose best
value must not beat it; and a seeded simulation
(400,000 seasons) of the joint, sequential, list
and mean-stock policies, whose mean profit,
leftover, shortage, sales and in-stock frequency
must match the quadrature values within five
standard errors.

Structural claims checked, not just numbers:
p* below the deterministic monopoly price while
z* > 0, so uncertainty pulls the price down and
the stock above mean demand at once; benchmark
profits order joint > sequential > mean-stock at
its own price > mean stock at the joint price >
list price, the sequential loss being a small
fraction of the list-price loss; in the price
table the optimal z and in-stock probability rise
with p while stock falls and profit peaks at one
interior row; in the stocking-factor table profit
peaks beside z* and the joint profit beats every
table row; sensitivity: as A rises p* and profit
fall and z* rises, with the A = 0 row recovering
the deterministic monopoly price and profit; as c
rises p* rises and q*, z* and profit fall, z*
turning negative at c = 40; as s rises p*, q* and
profit rise; as b rises p* and profit fall; fill
rate exceeds in-stock probability at the optimum.

The .m is run twice through mr.run_source; the
two printed streams must be identical and every
printed number is checked.  Prints PASS n/n.
"""
import os
import sys

import numpy as np
from scipy.optimize import minimize, minimize_scalar

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "pricenews.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol + 1e-8 * abs(b)


BASE = dict(a=200.0, b=2.0, c=20.0, s=5.0, A=30.0)


def variant(**kw):
    g = dict(BASE)
    g.update(kw)
    return g


# --- quadrature primitives -------------------------
GL_X, GL_W = np.polynomial.legendre.leggauss(16)


def expect(p, q, g, kind):
    """E[kind] by Gauss-Legendre quadrature of the
    realised quantity over e ~ U[-A, A], split at
    the kink e = q - y(p)."""
    y = g["a"] - g["b"] * p
    z = q - y
    A = g["A"]

    def realised(e):
        d = y + e
        if kind == "profit":
            return (p * np.minimum(q, d)
                    + g["s"] * np.maximum(q - d, 0)
                    - g["c"] * q)
        if kind == "left":
            return np.maximum(q - d, 0)
        if kind == "short":
            return np.maximum(d - q, 0)
        if kind == "sales":
            return np.minimum(q, d)
        if kind == "instock":
            return (e <= z).astype(float)
        raise ValueError(kind)

    if A == 0:
        return float(realised(np.array([0.0]))[0])
    kink = min(max(z, -A), A)
    total = 0.0
    for lo, hi in ((-A, kink), (kink, A)):
        if hi <= lo:
            continue
        e = 0.5 * (hi - lo) * GL_X + 0.5 * (hi + lo)
        total += 0.5 * (hi - lo) * float(
            GL_W @ realised(e))
    return total / (2 * A)


def profit(p, q, g):
    return expect(p, q, g, "profit")


def opt_joint(g):
    """Joint (p, q) optimum: multi-start Nelder-Mead
    on the quadrature profit, then a polish run."""
    pm = (g["a"] / g["b"] + g["c"]) / 2
    ym = g["a"] - g["b"] * pm
    starts = [(pm, ym), (pm - 10, ym + 20),
              (pm + 10, max(ym - 20, 1.0))]

    def neg(x):
        p, q = x
        if p <= g["s"] + 0.01 or q < 0 \
                or g["a"] - g["b"] * p <= 0:
            return 1e12
        return -profit(p, q, g)

    best = None
    ends = []
    for st in starts:
        r = minimize(neg, np.array(st, dtype=float),
                     method="Nelder-Mead",
                     options=dict(xatol=1e-11,
                                  fatol=1e-11,
                                  maxiter=4000))
        ends.append(r.x)
        if best is None or r.fun < best.fun:
            best = r
    r = minimize(neg, best.x, method="Nelder-Mead",
                 options=dict(xatol=1e-12, fatol=1e-12,
                              maxiter=4000))
    if r.fun < best.fun:
        best = r
    return float(best.x[0]), float(best.x[1]), ends


def opt_q(p, g):
    y = g["a"] - g["b"] * p
    r = minimize_scalar(
        lambda q: -profit(p, q, g),
        bounds=(max(y - g["A"], 0.0), y + g["A"]),
        method="bounded", options=dict(xatol=1e-12))
    return float(r.x)


def opt_p_fixed_z(z, g):
    hi = (g["a"] - g["A"]) / g["b"] - 0.001
    r = minimize_scalar(
        lambda p: -profit(p, g["a"] - g["b"] * p + z, g),
        bounds=(g["c"] + 0.001, hi), method="bounded",
        options=dict(xatol=1e-12))
    return float(r.x)


g = BASE
pm = (g["a"] / g["b"] + g["c"]) / 2
ym = g["a"] - g["b"] * pm
plist = 70.0
p_star, q_star, nm_ends = opt_joint(g)
y_star = g["a"] - g["b"] * p_star
z_star = q_star - y_star
prof_star = profit(p_star, q_star, g)
left_star = expect(p_star, q_star, g, "left")
short_star = expect(p_star, q_star, g, "short")
sales_star = expect(p_star, q_star, g, "sales")
instock_star = expect(p_star, q_star, g, "instock")

# Multi-start agreement.
for x in nm_ends:
    check(abs(x[0] - p_star) < 1e-3
          and abs(x[1] - q_star) < 1e-3,
          f"Nelder-Mead start ended at {x}")

# --- global grid enumeration -----------------------
e_mid = -g["A"] + (np.arange(300) + 0.5) \
    * (2 * g["A"] / 300)
q_grid = np.arange(30.0, 140.01, 0.25)
grid_best = (-1e30, None, None)
for p in np.arange(21.0, 84.01, 0.25):
    d = g["a"] - g["b"] * p + e_mid
    sales = np.minimum(q_grid[:, None], d[None, :])
    left = np.maximum(q_grid[:, None] - d[None, :], 0)
    prof = (p * sales + g["s"] * left).mean(axis=1) \
        - g["c"] * q_grid
    i = int(np.argmax(prof))
    if prof[i] > grid_best[0]:
        grid_best = (float(prof[i]), float(p),
                     float(q_grid[i]))
check(abs(grid_best[1] - p_star) <= 0.5,
      f"grid price {grid_best[1]} vs p* {p_star}")
check(abs(grid_best[2] - q_star) <= 0.5,
      f"grid stock {grid_best[2]} vs q* {q_star}")
check(grid_best[0] <= prof_star + 0.05,
      f"grid profit {grid_best[0]} beats {prof_star}")

# --- expected printed stream -----------------------
exp = []


def add(v, tol=1e-6):
    exp.append((float(v), tol))


for v in (g["a"], g["b"], g["c"], g["s"], g["A"],
          g["a"] / g["b"], pm, ym, (pm - g["c"]) * ym,
          plist, g["a"] - g["b"] * plist,
          g["A"] / np.sqrt(3),
          g["A"] / np.sqrt(3) / ym):
    add(v)

add(p_star, 2e-5)
add(y_star, 5e-5)
add(z_star, 5e-5)
add(q_star, 5e-5)
add(instock_star, 2e-6)
add(p_star - g["c"], 2e-5)
add((p_star - g["c"]) / p_star, 2e-6)
add(sales_star, 5e-5)
add(left_star, 5e-5)
add(short_star, 5e-5)
add(prof_star, 1e-4)
add((g["c"] - g["s"]) * left_star
    + (p_star - g["c"]) * short_star, 1e-4)
add((p_star - g["c"]) * y_star, 1e-4)
add(sales_star / y_star, 2e-6)
add(g["b"] * p_star / y_star, 2e-6)
add(p_star * sales_star, 1e-3)
add(g["s"] * left_star, 1e-4)
add(g["c"] * q_star, 1e-3)
add(prof_star / y_star, 2e-6)

# Benchmarks.
p_z0 = opt_p_fixed_z(0.0, g)
bench = [(pm, opt_q(pm, g)),
         (plist, opt_q(plist, g)),
         (p_z0, g["a"] - g["b"] * p_z0),
         (p_star, y_star)]
bench_prof = []
for bp, bq in bench:
    bprof = profit(bp, bq, g)
    bench_prof.append(bprof)
    add(bp, 2e-5)
    add(bq, 5e-5)
    add(bq - (g["a"] - g["b"] * bp), 5e-5)
    add(bprof, 1e-4)
    add(prof_star - bprof, 1e-4)
    add(100 * (1 - bprof / prof_star), 1e-5)

# Price table.
table = []
for p in range(35, 85, 5):
    q = opt_q(float(p), g)
    y = g["a"] - g["b"] * p
    row = (float(p), y, q - y, q,
           expect(p, q, g, "instock"),
           profit(p, q, g), expect(p, q, g, "left"),
           expect(p, q, g, "short"))
    table.append(row)
    for v in row:
        add(v, 5e-5)

# Stocking-factor table at p*.
ztable = []
for z in range(-30, 31, 10):
    q = y_star + z
    row = (float(z), q, profit(p_star, q, g),
           expect(p_star, q, g, "left"),
           expect(p_star, q, g, "short"),
           expect(p_star, q, g, "instock"))
    ztable.append(row)
    add(row[0])
    for v in row[1:]:
        add(v, 1e-4)

# Sensitivity.
sens_blocks = [("A", [0.0, 10.0, 20.0, 30.0, 45.0]),
               ("c", [10.0, 20.0, 30.0, 40.0]),
               ("s", [0.0, 5.0, 10.0, 15.0]),
               ("b", [1.5, 2.0, 2.5, 3.0])]
sens_rows = {}
for key, vals in sens_blocks:
    rows = []
    for val in vals:
        g2 = variant(**{key: val})
        p2, q2, _ = opt_joint(g2)
        y2 = g2["a"] - g2["b"] * p2
        pr2 = profit(p2, q2, g2)
        rows.append((val, p2, y2, q2 - y2, q2, pr2))
        add(val)
        add(p2, 2e-5)
        add(y2, 5e-5)
        add(q2 - y2, 5e-5)
        add(q2, 5e-5)
        add(pr2, 1e-4)
    sens_rows[key] = rows

# Residuals and flags.
h = 0.0001
deriv = (profit(p_star + h, opt_q(p_star + h, g), g)
         - profit(p_star - h, opt_q(p_star - h, g), g)) \
    / (2 * h)
add(instock_star - (p_star - g["c"]) / (p_star - g["s"]),
    2e-6)
add(deriv, 1e-4)
add(prof_star - profit(p_star - 2,
                       opt_q(p_star - 2, g), g), 1e-4)
add(prof_star - profit(p_star + 2,
                       opt_q(p_star + 2, g), g), 1e-4)
add(prof_star - profit(p_star, q_star - 10, g), 1e-4)
add(prof_star - profit(p_star, q_star + 10, g), 1e-4)
peak_row = int(np.argmax([r[5] for r in table])) + 1
a_profs = [r[5] for r in sens_rows["A"]]
for v in (p_star < pm, prof_star > bench_prof[0],
          prof_star > bench_prof[1], z_star > 0,
          1 < peak_row < 10,
          all(x > y for x, y in zip(a_profs,
                                    a_profs[1:]))):
    add(1.0 if v else 0.0)

check(len(exp) == 292, f"expected stream {len(exp)}")

# --- structural claims -----------------------------
check(p_star < pm, "p* not below monopoly price")
check(z_star > 0, "z* not positive")
check(prof_star > bench_prof[0] > bench_prof[2]
      > bench_prof[3] > bench_prof[1],
      "benchmark ordering joint>seq>z0>mean>list")
check(prof_star - bench_prof[0]
      < 0.01 * (prof_star - bench_prof[1]),
      "sequential loss not tiny vs list loss")
check(sales_star / y_star > instock_star,
      "fill rate not above in-stock probability")
check(g["b"] * p_star / y_star > 1,
      "elasticity at p* not above one")
zs = [r[2] for r in table]
fs = [r[4] for r in table]
qs = [r[3] for r in table]
prs = [r[5] for r in table]
check(all(x < y for x, y in zip(zs, zs[1:])),
      "table z not rising in p")
check(all(x < y for x, y in zip(fs, fs[1:])),
      "table in-stock not rising in p")
check(all(x > y for x, y in zip(qs, qs[1:])),
      "table stock not falling in p")
diffs = np.diff(prs)
check(int(np.sum(diffs[:-1] * diffs[1:] < 0)) == 1
      and diffs[0] > 0 and diffs[-1] < 0,
      "table profit not single-peaked")
zprs = [r[2] for r in ztable]
check(ztable[int(np.argmax(zprs))][0] in (10.0, 20.0),
      "z-table peak not beside z*")
check(all(prof_star > v for v in zprs),
      "joint profit not above every z-table row")
check(abs(deriv) < 1e-3, f"derivative at p* {deriv}")
check(abs(instock_star
          - (p_star - g["c"]) / (p_star - g["s"])) < 1e-5,
      "fractile condition at optimum")


def monotone(rows, idx, rising, label):
    vals = [r[idx] for r in rows]
    ok = all(x < y for x, y in zip(vals, vals[1:])) \
        if rising else \
        all(x > y for x, y in zip(vals, vals[1:]))
    check(ok, label)


monotone(sens_rows["A"], 1, False, "p* not falling in A")
monotone(sens_rows["A"], 3, True, "z* not rising in A")
monotone(sens_rows["A"], 5, False,
         "profit not falling in A")
check(abs(sens_rows["A"][0][1] - pm) < 1e-3
      and abs(sens_rows["A"][0][5] - 3200.0) < 1e-3,
      "A=0 row not the deterministic monopoly")
monotone(sens_rows["c"], 1, True, "p* not rising in c")
monotone(sens_rows["c"], 3, False, "z* not falling in c")
monotone(sens_rows["c"], 4, False, "q* not falling in c")
monotone(sens_rows["c"], 5, False,
         "profit not falling in c")
check(sens_rows["c"][-1][3] < 0,
      "z* not negative at c=40")
monotone(sens_rows["s"], 1, True, "p* not rising in s")
monotone(sens_rows["s"], 4, True, "q* not rising in s")
monotone(sens_rows["s"], 5, True,
         "profit not rising in s")
monotone(sens_rows["b"], 1, False, "p* not falling in b")
monotone(sens_rows["b"], 5, False,
         "profit not falling in b")

# --- seeded simulation -----------------------------
rng = np.random.default_rng(20261227)
n_sim = 400_000
e_sim = rng.uniform(-g["A"], g["A"], n_sim)


def sim_check(vals, expected, label):
    mean = float(np.mean(vals))
    se = float(np.std(vals, ddof=1) / np.sqrt(len(vals)))
    check(abs(mean - expected) <= 5 * se + 1e-12,
          f"sim {label} {mean} vs {expected} "
          f"(5se {5 * se})")


policies = [("joint", p_star, q_star, prof_star),
            ("sequential", bench[0][0], bench[0][1],
             bench_prof[0]),
            ("list", bench[1][0], bench[1][1],
             bench_prof[1]),
            ("mean-stock", bench[2][0], bench[2][1],
             bench_prof[2])]
for label, p, q, want in policies:
    d = g["a"] - g["b"] * p + e_sim
    realised = p * np.minimum(q, d) \
        + g["s"] * np.maximum(q - d, 0) - g["c"] * q
    sim_check(realised, want, f"{label} profit")
d_star = y_star + e_sim
sim_check(np.maximum(q_star - d_star, 0), left_star,
          "joint leftover")
sim_check(np.maximum(d_star - q_star, 0), short_star,
          "joint shortage")
sim_check(np.minimum(q_star, d_star), sales_star,
          "joint sales")
sim_check((e_sim <= z_star).astype(float),
          instock_star, "joint in-stock frequency")

# --- run the .m twice through mr.run_source --------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 292, f"printed {len(v)}, expected 292")
for i, (want, tol) in enumerate(exp):
    check(close(v[i], want, tol),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (pricenews: a {g['a']:g}, "
      f"b {g['b']:g}, c {g['c']:g}, s {g['s']:g}, "
      f"A {g['A']:g}; joint p* {p_star:.4f} y* "
      f"{y_star:.4f} z* {z_star:.4f} q* {q_star:.4f} "
      f"in-stock {instock_star:.4f} fill "
      f"{sales_star / y_star:.4f} E profit "
      f"{prof_star:.4f}; monopoly price {pm:g} "
      f"sequential profit {bench_prof[0]:.4f} (loss "
      f"{prof_star - bench_prof[0]:.4f}), list "
      f"{plist:g} profit {bench_prof[1]:.4f}, "
      f"mean-stock price {p_z0:.4f} profit "
      f"{bench_prof[2]:.4f}; kink-split quadrature + "
      f"multi-start Nelder-Mead + global (p,q) grid "
      f"+ seeded simulation (400k seasons, 4 "
      f"policies) vs .m closed forms, two "
      f"mr.run_source runs identical, 292 printed "
      f"numbers).")
