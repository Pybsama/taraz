#!/usr/bin/env python3
"""Independent witness for kingman.m (Kingman /
VUT equation for G/G/1, Whitt correction for
regular arrivals, Allen-Cunneen and Sakasegawa
G/G/c staffing, Whitt departure-SCV propagation
down a three-station tandem line.  After Kingman
1961, Sakasegawa 1977, Whitt 1983 (QNA), and
Hopp and Spearman, Factory Physics, ch. 8).

Formulas under test.  With arrival SCV ca2,
service SCV cs2, mean service te and utilisation
rho = lam te < 1, Kingman's approximation is
  E[Wq] ~ ((ca2 + cs2)/2) * (rho/(1 - rho)) * te,
exact for ca2 = 1 (Pollaczek-Khinchine) and
asymptotically exact as rho -> 1.  Whitt's
factor g (1 for ca2 >= 1, else
exp(-2(1-rho)(1-ca2)^2/(3 rho (ca2+cs2))))
corrects the overestimate for regular arrivals.
Exact anchors: E_k/M/1 and D/M/1 mean wait
sigma/(1 - sigma) with sigma the interior root
of sigma = (k lam/(k lam + 1 - sigma))^k resp.
sigma = exp(-(1 - sigma)/lam), te = 1.  G/G/c
by Allen-Cunneen (V times exact M/M/c Erlang-C
wait) and Sakasegawa (rho^(sqrt(2(c+1))-1) in
place of the Erlang-C probability).  Tandem
departure SCV cd2 = rho^2 cs2 + (1-rho^2) ca2.

Three routes.  (1) The printed stream is rebuilt
from independent Python formulas: sigma by
scipy brentq where the .m bisects, the rho cap
by the closed form x/(1+x), x = target/(V te),
where the .m bisects, and Erlang C through the
Erlang-B recursion where the .m sums the series
directly.  (2) Seeded discrete-event simulation
with batch-means standard errors, distributions
chosen to match the SCVs (lognormal arrivals
for ca2 = 2, gamma services, Erlang-4 arrivals
for the exact anchor): the base G/G/1, E_4/M/1
against its exact value, G/G/c at c = 3 against
Allen-Cunneen, and the tandem line against QNA
propagation and the naive no-propagation total.
Simulation checks are error bands, stated before
the numbers: Kingman within 15% on the base
case, Allen-Cunneen within 12% at c = 3, QNA
total within 8% and strictly closer than naive;
the E_4/M/1 simulation must land within four
batch-means standard errors of the exact value.
(3) Analytic anchors: M/G/1 exactness at five
cs2, D/D/1 zero wait, heavy-traffic limit
E[Wq](1-rho) -> V te, Allen-Cunneen reducing to
M/M/c at ca2 = cs2 = 1, departure SCV between
its two inputs, monotone sweeps, interior
cost-optimal staffing.

Structural claims checked, not just numbers:
base E[Wq] 70.83 min and CT/te 8.08 at rho =
0.85; Kingman overestimates E_k/M/1 by 0% at
k = 1 rising to 12.5% at D/M/1, Whitt cuts
every one of those errors to under 2%; the
E_4/M/1 Kingman error falls 44.5% -> 2.1% as
rho rises 0.5 -> 0.95 (heavy-traffic
exactness); smoothing ca2 2 -> 0.5 cuts wait
60%, more than cutting rho 0.85 -> 0.75 (47%),
and equals dropping rho to 0.694; cost-optimal
staffing is c = 4, not the minimum stable
c = 3; naive tandem cycle time overstates the
QNA total by 25.5%.

Run from the repository root:
  python3 samples/ie-course/kingman_witness.py
"""

import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SRC = (ROOT / "samples" / "ie-course"
       / "kingman.m").read_text()

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


def king(ca2, cs2, rho, te):
    return ((ca2 + cs2) / 2) * (rho / (1 - rho)) * te


def whitt_g(ca2, cs2, rho):
    if ca2 >= 1:
        return 1.0
    return math.exp(-2 * (1 - rho) * (1 - ca2) ** 2
                    / (3 * rho * (ca2 + cs2)))


def sigma_ek(k, rho):
    if k == 1:
        return rho
    return brentq(
        lambda s: s - (k * rho
                       / (k * rho + 1 - s)) ** k,
        1e-12, 1 - 1e-12, xtol=1e-14)


def sigma_dm1(rho):
    return brentq(
        lambda s: s - math.exp(-(1 - s) / rho),
        1e-12, 1 - 1e-12, xtol=1e-14)


def erlang_c(c, a):
    # Via the Erlang-B recursion, a different
    # route from the .m direct series sum:
    # C = B / (1 - rho (1 - B)), rho = a/c.
    b = 1.0
    for k in range(1, c + 1):
        b = a * b / (k + a * b)
    rho = a / c
    return b / (1 - rho * (1 - b))


# --- rebuild the printed stream ----------------
exp = []
te, rho, ca2, cs2 = 10.0, 0.85, 2.0, 0.5
lam = rho / te
exp += [te, rho, ca2, cs2, lam]
V = (ca2 + cs2) / 2
U = rho / (1 - rho)
wq = king(ca2, cs2, rho, te)
ct = wq + te
g = whitt_g(ca2, cs2, rho)
exp += [V, U, wq, ct, lam * wq, lam * ct, g,
        g * wq, ct / te]

anchor_rows = []
for k in [1, 2, 4, 10, 0]:
    if k == 0:
        ca, sig = 0.0, sigma_dm1(rho)
    else:
        ca, sig = 1 / k, sigma_ek(k, rho)
    exact = sig / (1 - sig)
    kw = king(ca, 1, rho, 1)
    gg = whitt_g(ca, 1, rho)
    anchor_rows.append((k, ca, sig, exact, kw, gg))
    exp += [k, ca, sig, exact, kw,
            100 * (kw - exact) / exact, gg, gg * kw,
            100 * (gg * kw - exact) / exact]

e4_rows = []
for r in [0.5, 0.7, 0.85, 0.95]:
    sig = sigma_ek(4, r)
    exact = sig / (1 - sig)
    kw = king(0.25, 1, r, 1)
    gg = whitt_g(0.25, 1, r)
    e4_rows.append((r, exact, kw, gg * kw))
    exp += [r, sig, exact, kw,
            100 * (kw - exact) / exact, gg * kw,
            100 * (gg * kw - exact) / exact]

max_diff = 0.0
for cs in [0, 0.5, 1, 2, 4]:
    kw = king(1, cs, rho, te)
    pk = lam * (1 + cs) * te * te / (2 * (1 - rho))
    max_diff = max(max_diff, abs(kw - pk))
    exp += [cs, kw, pk, kw - pk]

rho_wq = []
for r in [0.5, 0.7, 0.8, 0.85, 0.9, 0.95, 0.99]:
    w = king(ca2, cs2, r, te)
    rho_wq.append(w)
    exp += [r, r / (1 - r), w, w + te]

ca_wq = []
for ca in [0, 0.25, 0.5, 1, 2, 4]:
    w = king(ca, cs2, rho, te)
    ca_wq.append(w)
    gg = whitt_g(ca, cs2, rho)
    exp += [ca, (ca + cs2) / 2, w, gg, gg * w]

for cs in [0, 0.25, 0.5, 1, 2, 4]:
    exp += [cs, (ca2 + cs) / 2,
            king(ca2, cs, rho, te)]

caps = []
for t in [20, 30, 60]:
    x = t / (V * te)
    cap = x / (1 + x)
    caps.append(cap)
    exp += [t, cap, cap / te,
            king(ca2, cs2, cap, te)]

wq_cut = king(0.5, cs2, rho, te)
x = wq_cut / (V * te)
equiv_rho = x / (1 + x)
wq_75 = king(ca2, cs2, 0.75, te)
exp += [wq_cut, 100 * (wq - wq_cut) / wq,
        equiv_rho, wq_75,
        100 * (wq - wq_75) / wq]

lam_c = 0.255
a = lam_c * te
costs = []
staff_rows = []
for c in range(3, 8):
    r = a / c
    pw = erlang_c(c, a)
    wmmc = pw * te / (c * (1 - r))
    wac = V * wmmc
    wsak = (V * r ** (math.sqrt(2 * (c + 1)) - 1)
            * te / (c * (1 - r)))
    L = lam_c * (wac + te)
    cost = 0.8 * c + 0.2 * L
    costs.append(cost)
    staff_rows.append((c, r, pw, wmmc, wac, wsak,
                       cost))
    exp += [c, r, pw, wmmc, wac, wsak, wac + te,
            L, cost]
best_idx = int(np.argmin(costs))
exp += [best_idx + 3, costs[best_idx], costs[0],
        100 * (costs[0] - costs[best_idx])
        / costs[0]]

lam_t = 0.07
te_t = [10, 8, 12]
cs2_t = [0.5, 1, 0.25]
ca_in = 2.0
tot_ct = 0.0
naive_ct = 0.0
dep_flag = 1
tandem_rows = []
for i in range(3):
    r = lam_t * te_t[i]
    w = king(ca_in, cs2_t[i], r, te_t[i])
    cd2 = r * r * cs2_t[i] + (1 - r * r) * ca_in
    if not (min(ca_in, cs2_t[i]) - 1e-12 <= cd2
            <= max(ca_in, cs2_t[i]) + 1e-12):
        dep_flag = 0
    tot_ct += w + te_t[i]
    naive_ct += king(2, cs2_t[i], r, te_t[i]) + te_t[i]
    tandem_rows.append((r, ca_in, w, cd2))
    exp += [i + 1, te_t[i], cs2_t[i], r, ca_in,
            (ca_in + cs2_t[i]) / 2, w, w + te_t[i],
            cd2]
    ca_in = cd2
exp += [tot_ct, lam_t * tot_ct, naive_ct,
        100 * (naive_ct - tot_ct) / tot_ct]

mono_rho = int(all(rho_wq[i] > rho_wq[i - 1]
                   for i in range(1, 7)))
mono_ca = int(all(ca_wq[i] > ca_wq[i - 1]
                  for i in range(1, 6)))
pw3 = erlang_c(3, a)
exp += [mono_rho, mono_ca, max_diff,
        king(0, 0, rho, te),
        king(ca2, cs2, 0.999, te) * 0.001 - V * te,
        0.0, dep_flag,
        int(0 < best_idx < 4)]

check(len(exp) == 288, f"expected stream {len(exp)}")

# --- structural claims -------------------------
check(close(wq, 70.8333333333, 1e-9), "base Wq")
check(close(ct / te, 8.0833333333, 1e-9), "CT/te")
check(g == 1.0, "Whitt g = 1 for ca2 >= 1")
k_err = [100 * (r[4] - r[3]) / r[3]
         for r in anchor_rows]
w_err = [100 * (r[5] * r[4] - r[3]) / r[3]
         for r in anchor_rows]
check(abs(k_err[0]) < 1e-9, "k=1 Kingman exact")
check(all(k_err[i] < k_err[i + 1]
          for i in range(4)),
      "Kingman error grows as arrivals regularise")
check(12 < k_err[4] < 13, f"D/M/1 error {k_err[4]}")
check(all(abs(e) < 2 for e in w_err),
      f"Whitt errors {w_err}")
check(all(abs(w_err[i]) < abs(k_err[i])
          for i in range(1, 5)),
      "Whitt beats Kingman on every anchor")
e4_k = [100 * (r[2] - r[1]) / r[1] for r in e4_rows]
check(all(e4_k[i] > e4_k[i + 1] for i in range(3)),
      "E4 error dies in heavy traffic")
check(e4_k[0] > 40 and e4_k[3] < 3,
      f"E4 errors {e4_k}")
check(max_diff < 1e-9, "M/G/1 exactness")
check(close(caps[1], 0.7058823529, 1e-9),
      "rho cap for 30 min")
check(100 * (wq - wq_cut) / wq
      > 100 * (wq - wq_75) / wq,
      "smoothing beats capacity cut")
check(0.69 < equiv_rho < 0.70,
      f"equivalent rho {equiv_rho}")
check(best_idx + 3 == 4, "optimal c = 4")
check(costs[1] < costs[0] and costs[1] < costs[2],
      "c=4 interior cost minimum")
check(staff_rows[0][5] > staff_rows[0][4],
      "Sakasegawa above Allen-Cunneen at c=3")
check(100 * (naive_ct - tot_ct) / tot_ct > 25,
      "naive tandem excess > 25%")
check(tandem_rows[0][3] < 2
      and tandem_rows[2][3] < tandem_rows[1][3],
      "departure SCV decays down the line")

# --- seeded simulation -------------------------
def batch_se(w, batches=40):
    bs = len(w) // batches
    bm = w[:batches * bs].reshape(batches, bs).mean(1)
    return bm.std(ddof=1) / math.sqrt(batches)


def gg1_waits(arr, sv):
    # Lindley recursion, vectorised:
    # dep_i = S_i + max_{j<=i} (arr_j - S_{j-1}).
    S = np.cumsum(sv)
    prev_S = np.concatenate([[0.0], S[:-1]])
    dep = S + np.maximum.accumulate(arr - prev_S)
    return dep - sv - arr, dep


def lognormal_ia(rng, n, lam_, ca2_):
    s2 = math.log(1 + ca2_)
    return rng.lognormal(math.log(1 / lam_) - s2 / 2,
                         math.sqrt(s2), n)


sim_notes = []

# Base G/G/1: lognormal arrivals, gamma service.
rng = np.random.default_rng(7)
n = 400000
arr = np.cumsum(lognormal_ia(rng, n, lam, ca2))
sv = rng.gamma(1 / cs2, te * cs2, n)
waits, _ = gg1_waits(arr, sv)
w = waits[50000:]
se = batch_se(w, 50)
err = 100 * (wq - w.mean()) / w.mean()
check(abs(err) < 15, f"base DES err {err:.1f}%")
check(w.mean() < wq,
      "Kingman overestimates base case in DES")
sim_notes.append(
    f"base DES Wq {w.mean():.1f}±{se:.1f} vs "
    f"Kingman {wq:.1f} ({err:+.1f}%)")

# E_4/M/1 against the exact anchor.
rng = np.random.default_rng(13)
n = 400000
ia = rng.gamma(4, 1 / (4 * 0.85), n)
arr = np.cumsum(ia)
sv = rng.exponential(1.0, n)
waits, _ = gg1_waits(arr, sv)
w = waits[50000:]
se = batch_se(w, 50)
exact_e4 = anchor_rows[2][3]
check(abs(w.mean() - exact_e4) < 4 * se,
      f"E4 DES {w.mean():.3f} vs exact "
      f"{exact_e4:.3f} (se {se:.3f})")
sim_notes.append(
    f"E4/M/1 DES {w.mean():.2f}±{se:.2f} vs exact "
    f"{exact_e4:.2f}")

# G/G/c at c = 3 against Allen-Cunneen.
rng = np.random.default_rng(3)
n = 300000
arr = np.cumsum(lognormal_ia(rng, n, lam_c, ca2))
sv = rng.gamma(1 / cs2, te * cs2, n)
servers = [0.0, 0.0, 0.0]
wq_sim = np.empty(n)
for j in range(n):
    k = int(np.argmin(servers))
    start = max(arr[j], servers[k])
    wq_sim[j] = start - arr[j]
    servers[k] = start + sv[j]
w = wq_sim[30000:]
se = batch_se(w)
ac3 = staff_rows[0][4]
err = 100 * (ac3 - w.mean()) / w.mean()
check(abs(err) < 12, f"G/G/c DES err {err:.1f}%")
sim_notes.append(
    f"G/G/3 DES Wq {w.mean():.1f}±{se:.1f} vs "
    f"Allen-Cunneen {ac3:.1f} ({err:+.1f}%)")

# Tandem line against QNA propagation.
rng = np.random.default_rng(11)
n = 300000
arr = np.cumsum(lognormal_ia(rng, n, lam_t, 2.0))
des_ct = 0.0
des_wq = []
for i in range(3):
    sv = rng.gamma(1 / cs2_t[i], te_t[i] * cs2_t[i], n)
    waits, dep = gg1_waits(arr, sv)
    w = waits[30000:]
    des_wq.append(w.mean())
    des_ct += w.mean() + te_t[i]
    arr = dep
err_qna = 100 * (tot_ct - des_ct) / des_ct
err_naive = 100 * (naive_ct - des_ct) / des_ct
check(abs(err_qna) < 8,
      f"tandem QNA err {err_qna:.1f}%")
check(abs(err_qna) < abs(err_naive),
      "QNA closer than naive in tandem DES")
sim_notes.append(
    "tandem DES CT {:.1f} (station Wq {}) vs QNA "
    "{:.1f} ({:+.1f}%), naive {:.1f} ({:+.1f}%)"
    .format(des_ct,
            "/".join(f"{x:.1f}" for x in des_wq),
            tot_ct, err_qna, naive_ct, err_naive))

# --- run the .m twice through mr.run_source ----
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == 288, f"printed {len(v)}, expected 288")
for i, want in enumerate(exp):
    check(close(v[i], want, 1e-6),
          f"printed[{i}] {v[i]} != witness {want}")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for fl in failures[:20]:
        print(" -", fl)
    sys.exit(1)
print(f"PASS {checks}/{checks} (kingman: base "
      f"E[Wq] {wq:.2f} min, CT {ct:.2f} "
      f"(CT/te {ct/te:.2f}) at rho {rho}; "
      f"E_k/M/1 Kingman error "
      f"{k_err[0]:.1f}%->{k_err[4]:.1f}% (k=1..D/M/1), "
      f"Whitt under {max(abs(e) for e in w_err):.1f}%; "
      f"E4/M/1 error {e4_k[0]:.1f}% at rho 0.5 -> "
      f"{e4_k[3]:.1f}% at 0.95; rho cap for 30 min "
      f"{caps[1]:.3f}; smoothing ca2 2->0.5 cuts "
      f"wait {100*(wq-wq_cut)/wq:.0f}% vs rho "
      f"0.85->0.75 {100*(wq-wq_75)/wq:.0f}% "
      f"(equivalent rho {equiv_rho:.3f}); staffing "
      f"optimal c={best_idx+3} cost "
      f"{costs[best_idx]:.3f}/min vs c=3 "
      f"{costs[0]:.3f}; tandem QNA CT {tot_ct:.1f} "
      f"vs naive {naive_ct:.1f}; DES "
      + "; ".join(sim_notes)
      + "; two mr.run_source runs identical).")
