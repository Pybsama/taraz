#!/usr/bin/env python3
"""Independent witness for pert.m (PERT probabilistic project
scheduling: beta-approximation expected durations/variances,
CPM on te, normal project-duration approximation).

Instance data (a, m, b, pred, deadlines, confs) is parsed out
of pert.m so script and witness cannot silently disagree.
Every printed number is recomputed independently: CPM passes
re-derived here, normal CDF via math.erf and inverse via
statistics.NormalDist (different code paths from Taraz
normcdf/norminv). Two extra checks the .m does not print:

  * all source-to-sink paths enumerated by DFS; the longest
    te-path must equal the CPM project mean and its activity
    set must equal the zero-slack set (path method vs pass
    method);
  * Monte Carlo simulation (seeded, 200k replications) of the
    beta-PERT activity distributions -- alpha = 1+4(m-a)/(b-a),
    beta = 1+4(b-m)/(b-a) -- giving the true completion
    distribution including merge bias from near-critical
    parallel paths. The PERT normal approximation is expected
    to be optimistic; the gap is reported, and the checks are
    directional/bounded, not exact equalities.

Run: python3 samples/ie-course/pert_witness.py
"""
import math
import os
import re
import sys
from statistics import NormalDist

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

src = open(os.path.join(HERE, "pert.m")).read()


def parse_vec(name):
    body = re.search(rf"^{name} = \[([^\]]*)\];", src, re.M).group(1)
    return [float(v) for v in body.split()]


a, m, b = parse_vec("a"), parse_vec("m"), parse_vec("b")
deadlines, confs = parse_vec("deadlines"), parse_vec("confs")
pred_body = re.search(r"^pred = \[([^\]]*)\];", src, re.M).group(1)
pred = [[int(v) for v in row.split()] for row in pred_body.split(";")]
n = len(a)
assert len(m) == len(b) == len(pred) == n

te = [(a[i] + 4 * m[i] + b[i]) / 6 for i in range(n)]
var = [((b[i] - a[i]) / 6) ** 2 for i in range(n)]


def cpm(dur):
    ES, EF = [0.0] * n, [0.0] * n
    for i in range(n):
        ES[i] = max([EF[p - 1] for p in pred[i] if p > 0], default=0.0)
        EF[i] = ES[i] + dur[i]
    T = max(EF)
    LS, LF = [0.0] * n, [T] * n
    for i in range(n - 1, -1, -1):
        succ = [k for k in range(n) if i + 1 in pred[k]]
        LF[i] = min([LS[k] for k in succ], default=T)
        LS[i] = LF[i] - dur[i]
    return ES, EF, LS, LF, T


ES, EF, LS, LF, Tmean = cpm(te)
slack = [LS[i] - ES[i] for i in range(n)]
crit = [abs(s) < 1e-9 for s in slack]
Tvar = sum(var[i] for i in range(n) if crit[i])
Tsd = math.sqrt(Tvar)
_, _, _, _, Ta = cpm(a)
_, _, _, _, Tb = cpm(b)
Phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))  # noqa: E731
nd = NormalDist()

expected = [float(n)]
for i in range(n):
    expected += [a[i], m[i], b[i], te[i], var[i], ES[i], EF[i],
                 LS[i], LF[i], slack[i], float(crit[i]),
                 100 * var[i] * crit[i] / Tvar]
expected += [Tmean, Tvar, Tsd, Ta, Tb]
for d in deadlines:
    z = (d - Tmean) / Tsd
    expected += [d, z, Phi(z)]
for c in confs:
    z = nd.inv_cdf(c)
    expected += [c, z, Tmean + z * Tsd]

printed = [float(v) for v in run_source(src).output]
checks = []
checks.append(("printed count", len(printed) == len(expected)))
for k, (got, want) in enumerate(zip(printed, expected)):
    checks.append((f"value[{k}]", abs(got - want) <= 1e-6 * max(1, abs(want))))

# Path enumeration (independent of the CPM passes).
succ = {i: [k for k in range(n) if i + 1 in pred[k]] for i in range(n)}
paths = []


def dfs(i, path):
    if not succ[i]:
        paths.append(path)
    for k in succ[i]:
        dfs(k, path + [k])


for i in range(n):
    if all(p == 0 for p in pred[i]):
        dfs(i, [i])
path_te = [sum(te[i] for i in p) for p in paths]
best = max(range(len(paths)), key=lambda k: path_te[k])
checks.append(("longest path == CPM mean",
               abs(path_te[best] - Tmean) < 1e-9))
checks.append(("longest path == zero-slack set",
               set(paths[best]) == {i for i in range(n) if crit[i]}))

# Monte Carlo of beta-PERT durations (merge bias witness).
rng = np.random.default_rng(20261224)
R = 200_000
dur = np.empty((R, n))
for i in range(n):
    al = 1 + 4 * (m[i] - a[i]) / (b[i] - a[i])
    be = 1 + 4 * (b[i] - m[i]) / (b[i] - a[i])
    dur[:, i] = a[i] + (b[i] - a[i]) * rng.beta(al, be, R)
fin = np.zeros((R, n))
for i in range(n):
    start = np.max(np.column_stack(
        [fin[:, p - 1] for p in pred[i] if p > 0] + [np.zeros(R)]), axis=1)
    fin[:, i] = start + dur[:, i]
proj = fin.max(axis=1)
mc_mean, mc_sd = float(proj.mean()), float(proj.std())
mc_p27 = float((proj <= 27).mean())
pert_p27 = Phi((27 - Tmean) / Tsd)
# Merge bias: simulated mean exceeds single-path mean, and the
# simulated on-time probability at 27wk is below the PERT one,
# but by a bounded amount for this instance (< 0.15).
checks.append(("MC mean > PERT mean (merge bias)", mc_mean > Tmean))
checks.append(("MC P(<=27) < PERT P(<=27)", mc_p27 < pert_p27))
checks.append(("MC/PERT P(<=27) gap < 0.15", pert_p27 - mc_p27 < 0.15))

fails = [name for name, ok in checks if not ok]
print(f"paths={len(paths)} path_te={[round(v, 4) for v in path_te]}")
print(f"critical={[chr(65 + i) for i in range(n) if crit[i]]} "
      f"Tmean={Tmean:.10g} Tsd={Tsd:.10g} bracket=[{Ta:g},{Tb:g}]")
print(f"MC R={R} mean={mc_mean:.6f} sd={mc_sd:.6f} "
      f"P(<=27)={mc_p27:.6f} vs PERT {pert_p27:.6f} "
      f"(optimism gap {pert_p27 - mc_p27:.6f})")
print(f"PASS {len(checks) - len(fails)}/{len(checks)}"
      + (f" FAIL {fails}" if fails else ""))
sys.exit(1 if fails else 0)
