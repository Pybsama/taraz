#!/usr/bin/env python3
"""Independent witness for secretary.m (optimal
stopping / secretary problem at n = 100: classic
no-information threshold, cardinal payoff under
full vs rank-only information, limited-recall lag
DP, recall-with-acceptance-probability DP, seeded
Monte Carlo).

Independence: the script evaluates closed forms
and backward DPs in floating point.  Here the
classic P_n(r), E[tau], the cardinal threshold
expectation and the rank-only DP are recomputed
in exact rational arithmetic (fractions.Fraction);
P_n(r) and E[tau] are additionally verified by
brute-force enumeration of all 7! permutations,
the cardinal threshold expectation and the
rank-only policy by permutation enumeration at
n = 8 scored with exact order-statistic means,
and the limited-recall / recall-q DP policies
(extracted from the DP tables) by permutation
enumeration at n = 8.  The full-information
recurrence is certified by adaptive quadrature of
E[max(X, v)] at every step.  Threshold optimality
at n = 100 is certified by the general (i, b)
optimal-stopping DP at lag L = 0 / q = 0 equalling
the best threshold value.  The Monte Carlo stream
is replicated exactly and also checked against the
analytic rate within five printed standard errors.

The .m script is run through the Taraz CLI
(mr.py); every printed number is compared
(relative tolerance 1e-6, absolute 1e-9 near zero;
the script prints %.10g).  Each comparison and each
certificate counts as one check.  Prints PASS n/n.
"""
import itertools
import math
import os
import subprocess
import sys
from fractions import Fraction as F
from functools import lru_cache

from scipy.integrate import quad

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b):
    return abs(a - b) <= 1e-9 + 1e-6 * abs(b)


N, SEED = 100, 20261227

# --- exact classic formulas ----------------------
def P_exact(n, r):
    if r == 0:
        return F(1, n)
    return F(r, n) * sum(F(1, k - 1)
                         for k in range(r + 1, n + 1))


def Etau_exact(n, r):
    if r == 0:
        return F(1)
    return F(r) + sum(F(r, i) for i in range(r, n))


def opt_exact(n):
    vals = [(P_exact(n, r), r) for r in range(n)]
    p, r = max(vals)
    return r, p


def cardE_exact(n, r):
    if r == 0:
        return F(1, 2)
    return (sum(F(r, (i - 1) * (i + 1))
                for i in range(r + 1, n + 1))
            + F(r, 2 * (n + 1)))


# Rank-only cardinal DP, exact rationals.
def rankcard_exact(n):
    w = [F(0)] * (n + 2)
    for i in range(n, 0, -1):
        w[i] = sum(max(F(i + 1 - j, i + 1), w[i + 1])
                   for j in range(1, i + 1)) / i
    return w


# Full-information continuation values (float; the
# exact fractions square their denominators each
# step, so quadrature certifies the recurrence).
def fullinfo(n):
    v = [0.0] * (n + 1)
    for m in range(1, n + 1):
        v[m] = (1 + v[m - 1] ** 2) / 2
    return v


# General (i, b) optimal-stopping DP, memoised
# recursion (the script uses backward table loops).
def dp_value(n, mode, param):
    @lru_cache(maxsize=None)
    def V(i, b):
        if i == n:
            if mode == "lag":
                return 1.0 if (b == n
                               or n - b <= param) else 0.0
            return 1.0 if b == n else param
        cont = (V(i + 1, i + 1) + i * V(i + 1, b)) / (i + 1)
        if mode == "lag":
            imm = i / n if (b == i or i - b <= param) else -1.0
        else:
            imm = i / n if b == i else param * i / n
        return max(imm, cont)
    return V(1, 1)


# --- run the script ------------------------------
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "mr.py"),
     os.path.join(HERE, "secretary.m")],
    capture_output=True, text=True, timeout=600)
check(out.returncode == 0, "script exit code")
vals = [float(x) for x in out.stdout.split()]
pos = 0


def expect(value, label):
    global pos
    got = vals[pos] if pos < len(vals) else float("nan")
    pos += 1
    check(close(got, float(value)),
          f"{label}: printed {got} vs {value}")
    return got


expect(N, "n")
expect(SEED, "seed")
expect(math.exp(-1), "1/e")

pstar = None
for nn in [5, 10, 20, 50, 100, 200, 500, 1000]:
    r_s, p_s = opt_exact(nn)
    expect(nn, f"sweep n={nn}")
    expect(r_s, f"r*({nn})")
    expect(p_s, f"P*({nn})")
    expect(F(r_s, nn), f"r*/n({nn})")
    expect(float(p_s) - math.exp(-1), f"P*-1/e({nn})")
    if nn == N:
        pstar, rstar = p_s, r_s

for r in [0, 5, 10, 20, 30, 36, 37, 38, 40, 50, 75, 90, 99]:
    expect(r, f"curve r={r}")
    expect(P_exact(N, r), f"P({r})")
    expect(Etau_exact(N, r), f"E tau({r})")
    expect(100 * (pstar - P_exact(N, r)), f"gap pp({r})")

for r in [36, 50, 10, 0, 90]:
    p = P_exact(N, r)
    expect(r, f"heuristic r={r}")
    expect(p, f"heuristic P({r})")
    expect(100 * (1 - p / pstar), f"heuristic rel gap({r})")
    expect(Etau_exact(N, r), f"heuristic E tau({r})")

# Cardinal summary.
v = fullinfo(N)
w = rankcard_exact(N)
e37 = cardE_exact(N, rstar)
rc = max(range(N), key=lambda r: cardE_exact(N, r))
e_rc = cardE_exact(N, rc)
expect(v[N], "v_100")
expect(w[1], "w_1")
expect(e37, "E_37 cardinal")
expect(rc, "r_c")
expect(e_rc, "E_{r_c}")
expect(F(1, 2), "random choice")
expect(F(N, N + 1), "oracle E[max]")
expect(v[N] - float(w[1]), "v - w")
expect(w[1] - e37, "w - E37")
expect(e_rc - e37, "E_rc - E37")

# Full-information thresholds / stopping law.
surv, cum = 1.0, {}
etau_full = 1.0
for i in range(1, N + 1):
    surv *= v[N - i]
    cum[i] = 1 - surv
    if i < N:
        etau_full += surv
for i in [1, 10, 25, 50, 75, 90, 99, 100]:
    expect(i, f"full pos {i}")
    expect(v[N - i], f"full threshold({i})")
    expect(cum[i], f"P(stop<={i})")
expect(etau_full, "E tau full-info")

# Rank-only thresholds.
for i in [1, 10, 25, 50, 75, 90, 99, 100]:
    jstar = max([j for j in range(1, i + 1)
                 if F(i + 1 - j, i + 1) >= w[i + 1]] + [0])
    expect(i, f"rank pos {i}")
    expect(w[i], f"w_{i}")
    expect(jstar, f"j*({i})")
    expect(F(i + 1 - jstar, i + 1) if jstar else F(0),
           f"min accepted mean({i})")

for nn in [5, 10, 20, 50, 100]:
    w1 = rankcard_exact(nn)[1]
    expect(nn, f"cardinal sweep n={nn}")
    expect(v[nn], f"v_{nn}")
    expect(w1, f"w_1({nn})")
    expect(v[nn] - float(w1), f"v-w({nn})")

for L in [0, 1, 2, 5, 10, 25, 50, 99]:
    val = dp_value(N, "lag", L)
    expect(L, f"lag L={L}")
    expect(val, f"lag value({L})")
    expect(100 * (val - float(pstar)), f"lag gain({L})")

for q in [0, 0.25, 0.5, 0.75, 0.9, 1]:
    val = dp_value(N, "q", q)
    expect(q, f"q={q}")
    expect(val, f"q value({q})")
    expect(100 * (val - float(pstar)), f"q gain({q})")

# Monte Carlo: exact stream replication.
trials = 3000
state = SEED
succ = tau_sum = tau2_sum = 0
for _ in range(trials):
    a = list(range(1, N + 1))
    for i in range(N, 1, -1):
        state = (48271 * state) % 2147483647
        j = int(state / 2147483647 * i)  # 0-based swap index
        a[i - 1], a[j] = a[j], a[i - 1]
    best, chosen, tau = 0, a[N - 1], N
    for i, x in enumerate(a, 1):
        if i > rstar and x > best:
            chosen, tau = x, i
            break
        best = max(best, x)
    succ += chosen == N
    tau_sum += tau
    tau2_sum += tau ** 2
rate = succ / trials
mean_tau = tau_sum / trials
var_tau = tau2_sum / trials - mean_tau ** 2
expect(trials, "MC trials")
expect(rate, "MC success rate")
expect(math.sqrt(rate * (1 - rate) / trials), "MC SE")
expect(mean_tau, "MC mean tau")
expect(math.sqrt(var_tau / trials), "MC tau SE")
check(pos == len(vals),
      f"printed count {len(vals)} vs consumed {pos}")

# --- certificates --------------------------------
# Brute-force permutations, n = 7: P_n(r), E[tau].
n7 = 7
perms7 = list(itertools.permutations(range(n7)))
for r in range(n7):
    s_cnt = t_sum = 0
    for p in perms7:
        best, chosen, tau = -1, p[-1], n7
        for i, x in enumerate(p, 1):
            if i > r and x > best:
                chosen, tau = x, i
                break
            best = max(best, x)
        s_cnt += chosen == n7 - 1
        t_sum += tau
    check(F(s_cnt, len(perms7)) == P_exact(n7, r),
          f"brute P_7({r})")
    check(F(t_sum, len(perms7)) == Etau_exact(n7, r),
          f"brute E tau_7({r})")

# Brute-force n = 8 cardinal scoring via exact
# order-statistic means (n+1-rank)/(n+1).
n8 = 8
perms8 = list(itertools.permutations(range(n8)))


def rank_of(p, i):
    """Relative rank (1 = best) of p[i-1] among first i."""
    return 1 + sum(1 for x in p[:i - 1] if x > p[i - 1])


for r in range(n8):
    # Direct value-mean scoring: chosen candidate x
    # has overall rank n8 - x (values are 0..n8-1),
    # so its conditional mean value is (x+1)/(n8+1).
    tot = F(0)
    for p in perms8:
        best, chosen = -1, p[-1]
        for i, x in enumerate(p, 1):
            if i > r and x > best:
                chosen = x
                break
            best = max(best, x)
        tot += F(chosen + 1, n8 + 1)
    check(tot / len(perms8) == cardE_exact(n8, r),
          f"brute cardinal E_8({r})")

# Rank-only DP policy at n = 8 by enumeration.
w8 = rankcard_exact(n8)
tot = F(0)
for p in perms8:
    chosen = p[-1]
    for i, x in enumerate(p, 1):
        j = rank_of(p, i)
        if i == n8 or F(i + 1 - j, i + 1) >= w8[i + 1]:
            chosen = x
            break
    tot += F(chosen + 1, n8 + 1)
check(tot / len(perms8) == w8[1],
      "brute rank-only policy value n=8")

# Limited-recall / recall-q DP policies at n = 8 by
# enumeration.  Policy tables from the DP recursion;
# a recall/stop decision at state (i, b) is taken
# when the immediate value is at least continuation.
def policy_tables(n, mode, param):
    @lru_cache(maxsize=None)
    def V(i, b):
        if i == n:
            if mode == "lag":
                return F(1) if (b == n
                                or n - b <= param) else F(0)
            return F(1) if b == n else F(param).limit_denominator()
        cont = (V(i + 1, i + 1) + i * V(i + 1, b)) / (i + 1)
        if mode == "lag":
            imm = F(i, n) if (b == i or i - b <= param) else F(-1)
        else:
            imm = F(i, n) if b == i else \
                F(param).limit_denominator() * i / n
        return max(imm, cont)
    stop = {}
    for i in range(1, n):
        for b in range(1, i + 1):
            cont = (V(i + 1, i + 1) + i * V(i + 1, b)) / (i + 1)
            if mode == "lag":
                imm = F(i, n) if (b == i
                                  or i - b <= param) else F(-1)
            else:
                imm = F(i, n) if b == i else \
                    F(param).limit_denominator() * i / n
            stop[(i, b)] = imm >= cont
    return V(1, 1), stop


for mode, param in [("lag", 0), ("lag", 1), ("lag", 3),
                    ("q", F(0)), ("q", F(1, 2))]:
    dpv, stop = policy_tables(n8, mode, param)
    tot = F(0)
    for p in perms8:
        b = 1  # position of best so far
        payoff = None
        for i, x in enumerate(p, 1):
            if x == max(p[:i]):
                b = i
            if i == n8:
                if mode == "lag":
                    payoff = F(1) if (b == n8 or
                                      n8 - b <= param) else F(0)
                else:
                    payoff = F(1) if b == n8 else param
            elif stop[(i, b)]:
                # Take current record, or recall best:
                # success iff that candidate is overall
                # best (value n8-1), times q for a recall
                # of an earlier best.
                cand = p[b - 1]
                payoff = F(1) if cand == n8 - 1 else F(0)
                if mode == "q" and b < i:
                    payoff *= param
                break
        tot += payoff
    check(tot / len(perms8) == dpv,
          f"brute DP policy {mode}={param} n=8")

# Threshold optimality at n = 100: the general DP
# at L = 0 and q = 0 equals the best threshold.
check(close(dp_value(N, "lag", 0), float(pstar)),
      "DP L=0 equals P* (threshold optimal)")
check(close(dp_value(N, "q", 0), float(pstar)),
      "DP q=0 equals P*")
check(P_exact(N, rstar) >= P_exact(N, rstar - 1)
      and P_exact(N, rstar) >= P_exact(N, rstar + 1),
      "r* beats neighbours exactly")
# Asymptotic approach: P*(n) decreasing to 1/e and
# r*(n)/n approaching 1/e on the sweep.
sweep = [(nn, *opt_exact(nn)) for nn in
         [5, 10, 20, 50, 100, 200, 500, 1000]]
check(all(sweep[i][2] > sweep[i + 1][2]
          > F(367879, 1000000)
          for i in range(len(sweep) - 1)),
      "P*(n) decreasing, above 1/e")
check(abs(sweep[-1][1] / 1000 - math.exp(-1)) < 0.001,
      "r*(1000)/1000 near 1/e")
check(float(sweep[-1][2]) - math.exp(-1) < 0.0004,
      "P*(1000) near 1/e")
# Full-information recurrence by quadrature, and
# exact first values.
for m in range(1, N + 1):
    val, _ = quad(lambda x: max(x, v[m - 1]), 0, 1,
                  epsabs=1e-13)
    check(close(val, v[m]), f"quadrature v_{m}")
check(close(v[1], 0.5) and close(v[2], 0.625),
      "v_1, v_2 exact")
# Cardinal ordering: oracle > full > rank > best
# threshold > threshold-37 > random.
check(F(N, N + 1) > F(v[N]).limit_denominator(10 ** 12)
      > w[1] > e_rc > e37 > F(1, 2),
      "cardinal ordering")
# DP monotonicity and endpoints.
lag_vals = [dp_value(N, "lag", L)
            for L in [0, 1, 2, 5, 10, 25, 50, 99]]
check(all(lag_vals[i] < lag_vals[i + 1]
          for i in range(len(lag_vals) - 1)),
      "lag value strictly increasing")
check(close(lag_vals[-1], 1.0), "lag 99 value 1")
q_vals = [dp_value(N, "q", q)
          for q in [0, 0.25, 0.5, 0.75, 0.9, 1]]
check(all(q_vals[i] < q_vals[i + 1]
          for i in range(len(q_vals) - 1)),
      "q value strictly increasing")
check(close(q_vals[-1], 1.0), "q=1 value 1")
# Monte Carlo agrees with the analytic values.
check(abs(rate - float(pstar))
      < 5 * math.sqrt(rate * (1 - rate) / trials),
      "MC rate within 5 SE of P*")
check(abs(mean_tau - float(Etau_exact(N, rstar)))
      < 5 * math.sqrt(var_tau / trials),
      "MC mean tau within 5 SE")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for f in failures:
        print(" ", f)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
