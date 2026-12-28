#!/usr/bin/env python3
"""Independent witness for markov.m (discrete-time
Markov chain analysis of one machine: steady state,
mean first passage times, an absorbing variant with
its fundamental matrix, steady-state cost rates, and
a preventive-maintenance policy comparison).

Everything is recomputed independently from the
specification in the .m header; parameters are parsed
out of markov.m and cross-checked against constants
below.

Independent routes, deliberately different from the .m:
(1) Steady states as the normalised eigenvector of P^T
    for eigenvalue 1 (scipy.linalg.eig), confirmed by
    power iteration from a corner start; the .m solves
    a replaced-equation linear system instead.
(2) Mean first passage times from the first-step
    equations m(i) = 1 + sum_{k != j} P(i,k) m(k),
    m(j) = 0, solved per target j; the .m uses the
    ergodic fundamental matrix Z.
(3) Absorbing quantities from first-step equations:
    (I-Q) t = 1, (I-Q) B = R, and the second moment
    (I-Q) s = 1 + 2 Q t; the fundamental matrix also
    as the series I + Q + Q^2 + ... summed to
    convergence. The .m inverts I-Q once and derives
    everything from N.
(4) Seeded Monte Carlo: long ergodic runs of both
    policies (batch-means standard errors for the cost
    rate and the down-state frequency) and 200000
    absorbing paths from state 1 (mean time and
    failure share within four standard errors).

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import os
import re
import sys

import numpy as np
from scipy import linalg

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "markov.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

PA = np.array([
    [0.80, 0.15, 0.04, 0.01, 0.00],
    [0.00, 0.75, 0.18, 0.05, 0.02],
    [0.00, 0.00, 0.70, 0.22, 0.08],
    [0.00, 0.00, 0.00, 0.65, 0.35],
    [0.60, 0.00, 0.00, 0.00, 0.40]])
PB = np.array([
    [0.80, 0.15, 0.04, 0.01, 0.00],
    [0.05, 0.72, 0.16, 0.05, 0.02],
    [0.10, 0.00, 0.63, 0.20, 0.07],
    [0.55, 0.00, 0.00, 0.30, 0.15],
    [0.60, 0.00, 0.00, 0.00, 0.40]])
C = np.array([0., 25., 70., 180., 900.])
CB = np.array([0., 25., 110., 400., 900.])
Q = np.array([
    [0.80, 0.15, 0.04, 0.01],
    [0.00, 0.75, 0.18, 0.05],
    [0.00, 0.00, 0.68, 0.22],
    [0.00, 0.00, 0.00, 0.58]])
R = np.array([
    [0.00, 0.00],
    [0.02, 0.00],
    [0.08, 0.02],
    [0.34, 0.08]])
N_STATES = 5
STAYS = [0.2, 0.4, 0.6]
QS = [0.3, 0.55, 0.8]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m, cross-checked --------
def parse_matrix(name, rows, cols):
    body = re.search(rf"^{name} = \[(.*?)\];", SRC,
                     re.M | re.S).group(1)
    vals = [float(v) for v in re.findall(r"[0-9.]+", body)]
    check(len(vals) == rows * cols, f"{name} size in .m")
    return np.array(vals).reshape(rows, cols)


def parse_row(name):
    body = re.search(rf"^{name} = \[([0-9. ]+)\];", SRC,
                     re.M).group(1)
    return np.array([float(v) for v in body.split()])


check(np.allclose(parse_matrix("PA", 5, 5), PA), "PA in .m")
check(np.allclose(parse_matrix("PB", 5, 5), PB), "PB in .m")
check(np.allclose(parse_matrix("Q", 4, 4), Q), "Q in .m")
check(np.allclose(parse_matrix("R", 4, 2), R), "R in .m")
check(np.allclose(parse_row("c"), C), "c in .m")
check(np.allclose(parse_row("cB"), CB), "cB in .m")
check(np.allclose(parse_row("stays"), STAYS), "stays in .m")
check(np.allclose(parse_row("qs"), QS), "qs in .m")

# --- chain validity, from first principles ---------------
for name, P in [("PA", PA), ("PB", PB)]:
    check(np.allclose(P.sum(axis=1), 1.0), f"{name} row sums")
    check(P.min() >= 0.0, f"{name} negative entry")
    # ergodicity witness: some power is strictly positive
    check(bool(np.all(np.linalg.matrix_power(P, 12) > 0)),
          f"{name} not primitive (P^12 not positive)")
check(np.allclose(Q.sum(axis=1) + R.sum(axis=1), 1.0),
      "Q + R row sums")
check(max(abs(linalg.eigvals(Q))) < 1.0,
      "spectral radius of Q not below 1")

# --- steady states: eigenvector + power iteration --------
def steady_eig(P):
    vals, vecs = linalg.eig(P.T)
    k = int(np.argmin(abs(vals - 1.0)))
    check(abs(vals[k] - 1.0) < 1e-10, "no eigenvalue 1")
    pi = np.real(vecs[:, k])
    pi = pi / pi.sum()
    return pi


def steady_power(P, steps=4000):
    pi = np.zeros(len(P))
    pi[-1] = 1.0
    for _ in range(steps):
        pi = pi @ P
    return pi


piA, piB = steady_eig(PA), steady_eig(PB)
check(np.allclose(piA, steady_power(PA), atol=1e-10),
      "piA eigenvector vs power iteration")
check(np.allclose(piB, steady_power(PB), atol=1e-10),
      "piB eigenvector vs power iteration")
check(bool(np.all(piA > 0)) and bool(np.all(piB > 0)),
      "steady state not strictly positive")
costA, costB = float(piA @ C), float(piB @ CB)
check(costB < costA, "policy B not cheaper on this instance")
check(piB[4] < piA[4], "policy B down-share not lower")

eigA = sorted(abs(linalg.eigvals(PA)), reverse=True)
eigB = sorted(abs(linalg.eigvals(PB)), reverse=True)
check(close(eigA[0], 1.0, 1e-9) and close(eigB[0], 1.0, 1e-9),
      "largest eigenvalue magnitude not 1")
check(eigB[1] < eigA[1],
      "policy B does not mix faster on this instance")
row10 = np.linalg.matrix_power(PA, 10)[0]
row30 = np.linalg.matrix_power(PA, 30)[0]
tv10 = 0.5 * np.abs(row10 - piA).sum()
tv30 = 0.5 * np.abs(row30 - piA).sum()
check(tv30 < tv10 < 0.05, "TV distance not shrinking to pi")

# --- mean first passage times: first-step equations -----
M = np.zeros((5, 5))
for j in range(5):
    idx = [i for i in range(5) if i != j]
    A = np.eye(4) - PA[np.ix_(idx, idx)]
    m = linalg.solve(A, np.ones(4))
    for pos, i in enumerate(idx):
        M[i, j] = m[pos]
    M[j, j] = 1.0 / piA[j]
check(bool(np.all(M > 0)), "MFPT not positive")
# first-step identity on the assembled matrix, diagonal
# excluded by construction of the equations
for j in range(5):
    for i in range(5):
        if i != j:
            rhs = 1.0 + sum(PA[i, k] * (0.0 if k == j else M[k, j])
                            for k in range(5))
            check(close(M[i, j], rhs, 1e-9),
                  f"MFPT first-step identity i={i + 1} j={j + 1}")

# --- absorbing chain: first-step equations + series ------
I4 = np.eye(4)
t_abs = linalg.solve(I4 - Q, np.ones(4))
B = linalg.solve(I4 - Q, R)
s_mom = linalg.solve(I4 - Q, np.ones(4) + 2.0 * Q @ t_abs)
sd_abs = np.sqrt(s_mom - t_abs ** 2)
N_series = np.eye(4).copy()
term = np.eye(4).copy()
for _ in range(3000):
    term = term @ Q
    N_series = N_series + term
    if np.abs(term).max() < 1e-16:
        break
N = N_series
check(np.allclose(N @ np.ones(4), t_abs, atol=1e-9),
      "series N row sums != t")
check(np.allclose(N @ R, B, atol=1e-9), "series N R != B")
check(np.allclose(B.sum(axis=1), 1.0, atol=1e-12),
      "absorption probabilities do not sum to 1")
check(bool(np.all(np.diff(t_abs) < 0)),
      "expected life not falling with worse starting state")

# --- sensitivity recomputation ---------------------------
stay_rows = []
for s in STAYS:
    P = PA.copy()
    P[4] = [1 - s, 0, 0, 0, s]
    pi = steady_eig(P)
    stay_rows.append((s, pi[4], float(pi @ C)))
q_rows = []
for q in QS:
    P = PB.copy()
    P[3] = [q, 0, 0, 0.85 - q, 0.15]
    c_s = CB.copy()
    c_s[3] = 180 + 400 * q
    pi = steady_eig(P)
    q_rows.append((q, pi[4], float(pi @ c_s)))
check(stay_rows[0][2] < stay_rows[1][2] < stay_rows[2][2],
      "cost not rising as repair slows")
check(q_rows[0][2] > q_rows[1][2] > q_rows[2][2],
      "cost not falling as overhaul intensity rises")
check(close(stay_rows[1][2], costA, 1e-9),
      "stay 0.4 row is not policy A")
check(close(q_rows[1][2], costB, 1e-9),
      "q 0.55 row is not policy B")

# --- seeded Monte Carlo ----------------------------------
rng = np.random.default_rng(20261225)


def simulate_ergodic(P, costs, steps=600000, batches=60):
    cum = np.cumsum(P, axis=1)
    state = 0
    draws = rng.random(steps)
    visited = np.empty(steps, dtype=int)
    for t in range(steps):
        state = int(np.searchsorted(cum[state], draws[t]))
        visited[t] = state
    daily = costs[visited]
    down = (visited == 4).astype(float)
    per = steps // batches
    cb = daily[:per * batches].reshape(batches, per).mean(axis=1)
    db = down[:per * batches].reshape(batches, per).mean(axis=1)
    return (cb.mean(), cb.std(ddof=1) / np.sqrt(batches),
            db.mean(), db.std(ddof=1) / np.sqrt(batches))


mcA = simulate_ergodic(PA, C)
mcB = simulate_ergodic(PB, CB)
check(abs(mcA[0] - costA) < 4 * mcA[1], "MC cost A outside 4 SE")
check(abs(mcA[2] - piA[4]) < 4 * mcA[3], "MC pi5 A outside 4 SE")
check(abs(mcB[0] - costB) < 4 * mcB[1], "MC cost B outside 4 SE")
check(abs(mcB[2] - piB[4]) < 4 * mcB[3], "MC pi5 B outside 4 SE")

# absorbing paths from state 1, vectorised stepping
N_PATHS = 200000
full = np.zeros((6, 6))
full[:4, :4] = Q
full[:4, 4:] = R
full[4, 4] = full[5, 5] = 1.0
cum = np.cumsum(full, axis=1)
state = np.zeros(N_PATHS, dtype=int)
alive = np.ones(N_PATHS, dtype=bool)
life = np.zeros(N_PATHS)
while alive.any():
    u = rng.random(N_PATHS)
    nxt = (u[:, None] > cum[state]).sum(axis=1)
    state = np.where(alive, nxt, state)
    life += alive
    alive = state < 4
mc_t = life.mean()
se_t = life.std(ddof=1) / np.sqrt(N_PATHS)
mc_fail = (state == 4).mean()
se_fail = np.sqrt(mc_fail * (1 - mc_fail) / N_PATHS)
check(abs(mc_t - t_abs[0]) < 4 * se_t,
      "MC absorption time outside 4 SE")
check(abs(mc_fail - B[0, 0]) < 4 * se_fail,
      "MC failure share outside 4 SE")
check(abs(life.std(ddof=1) - sd_abs[0])
      < 4 * sd_abs[0] / np.sqrt(2 * N_PATHS) * 3,
      "MC absorption sd far from exact")

# --- run the .m twice through mr.run_source --------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
expected_len = (1 + 25 + 25 + 5 + 5 + 6 + 5 + 5 + 2 + 2 + 6
                + 5 + 5 + 5 + 5 + 2 + 25 + 5 + 5
                + 16 + 8 + 16 + 4 + 4 + 8 + 1 + 4
                + 3 * len(STAYS) + 3 * len(QS))
check(len(v) == expected_len,
      f"printed {len(v)} values, expected {expected_len}")

pos = 0


def take(label, expected, tol=1e-7):
    global pos
    got = v[pos]
    pos += 1
    check(close(got, expected, tol),
          f"{label}: printed {got}, expected {expected}")


def take_matrix(label, A, tol=1e-7):
    for i in range(A.shape[0]):
        for j in range(A.shape[1]):
            take(f"{label}({i + 1},{j + 1})", A[i, j], tol)


def take_row(label, vec, tol=1e-7):
    for k in range(len(vec)):
        take(f"{label}({k + 1})", vec[k], tol)


take("n", N_STATES)
take_matrix("PA", PA)
take_matrix("PB", PB)
take_row("c", C)
take_row("cB", CB)
take("min row sum PA", PA.sum(axis=1).min())
take("max row sum PA", PA.sum(axis=1).max())
take("min row sum PB", PB.sum(axis=1).min())
take("max row sum PB", PB.sum(axis=1).max())
take("min entry PA", PA.min())
take("min entry PB", PB.min())
take_row("piA", piA)
take_row("piB", piB)
take("residual A", np.linalg.norm(piA @ PA - piA), tol=1e-6)
take("residual B", np.linalg.norm(piB @ PB - piB), tol=1e-6)
take("sum piA", piA.sum())
take("sum piB", piB.sum())
take("costA", costA)
take("costB", costB)
take("saving", costA - costB)
take("saving percent", 100 * (costA - costB) / costA)
take("availability A", 1 - piA[4])
take("availability B", 1 - piB[4])
take_row("eigA", eigA)
take_row("eigB", eigB)
take_row("P10 row1", row10)
take_row("P30 row1", row30)
take("tv10", tv10)
take("tv30", tv30)
take_matrix("MFPT", M)
take_row("recurrence A", 1.0 / piA)
take_row("recurrence B", 1.0 / piB)
take_matrix("Q", Q)
take_matrix("R", R)
take_matrix("N", N)
take_row("t_abs", t_abs)
take_row("sd_abs", sd_abs)
take_matrix("B", B)
take("residual N", np.linalg.norm(N @ (I4 - Q) - I4), tol=1e-6)
take_row("B row sums", B.sum(axis=1))
for (s, pi5, cost) in stay_rows:
    take(f"stay {s}", s)
    take(f"pi5 stay {s}", pi5)
    take(f"cost stay {s}", cost)
for (q, pi5, cost) in q_rows:
    take(f"q {q}", q)
    take(f"pi5 q {q}", pi5)
    take(f"cost q {q}", cost)
check(pos == len(v), f"consumed {pos} of {len(v)} printed values")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for label in failures:
        print("  FAIL:", label)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(parameters parsed from markov.m; steady states by "
      f"eigenvector and power iteration; MFPT by first-step "
      f"equations; absorbing quantities by first-step "
      f"equations and the series for N; seeded Monte Carlo "
      f"ergodic runs and {N_PATHS} absorbing paths within "
      f"4 SE; two mr.run_source runs identical).")
print(f"piA [{', '.join(f'{u:.4f}' for u in piA)}], "
      f"piB [{', '.join(f'{u:.4f}' for u in piB)}].")
print(f"Cost rate A {costA:.2f}/day, B {costB:.2f}/day, "
      f"saving {costA - costB:.2f} "
      f"({100 * (costA - costB) / costA:.1f}%); availability "
      f"A {100 * (1 - piA[4]):.2f}%, B {100 * (1 - piB[4]):.2f}%.")
print(f"Second eigenvalue magnitude A {eigA[1]:.4f}, "
      f"B {eigB[1]:.4f}; TV to piA from state 1: "
      f"day 10 {tv10:.4f}, day 30 {tv30:.5f}.")
print(f"MFPT A to down (state 5) from states 1..4: "
      f"[{', '.join(f'{M[i, 4]:.2f}' for i in range(4))}] days; "
      f"recurrence of down {1 / piA[4]:.2f} days (A), "
      f"{1 / piB[4]:.2f} days (B).")
print(f"Absorbing: expected days to absorption "
      f"[{', '.join(f'{u:.3f}' for u in t_abs)}], sd "
      f"[{', '.join(f'{u:.3f}' for u in sd_abs)}]; "
      f"P(fail) from state 1 {B[0, 0]:.4f}, "
      f"P(scrap) {B[0, 1]:.4f}.")
print(f"MC: cost A {mcA[0]:.2f} (SE {mcA[1]:.2f}), "
      f"B {mcB[0]:.2f} (SE {mcB[1]:.2f}); absorption time "
      f"{mc_t:.3f} (SE {se_t:.3f}), failure share "
      f"{mc_fail:.4f} (SE {se_fail:.4f}).")
print("Repair-stay sweep (stay: pi5, cost): "
      + "; ".join(f"{s}: {p:.4f}, {cst:.2f}"
                  for (s, p, cst) in stay_rows) + ".")
print("Overhaul-q sweep (q: pi5, cost): "
      + "; ".join(f"{q}: {p:.4f}, {cst:.2f}"
                  for (q, p, cst) in q_rows) + ".")
