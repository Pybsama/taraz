#!/usr/bin/env python3
"""Independent witness for mdp.m (maintenance MDP).

The instance (operating costs op, discount gamma,
replacement price R, overhaul cost) is parsed out of
mdp.m and cross-checked against the constants below, so
script and witness cannot silently disagree about the
data. The cost/transition model is then rebuilt here
from the definitions in the .m header and every printed
number is recomputed by routes independent of the .m
script's policy iteration:

  * value iteration to a 1e-13 Bellman tolerance;
  * exact linear-system policy evaluation
    (I - gamma P_pi) V = c_pi for the claimed policy;
  * exhaustive enumeration of all 3^5 = 243 deterministic
    policies, each evaluated exactly by linear solve:
    no policy may beat the claimed value function in any
    state, and the claimed policy must be the unique one
    attaining it in every state at once (from state 1
    alone many policies tie, the worn states being
    unreachable under the optimum; the per-state action
    margins are all strictly positive, asserted
    separately);
  * the stationary distribution from the eigenvector of
    P_pi' (numpy eig), not the script's replaced-row
    linear solve;
  * both what-ifs re-solved the same three ways, with
    the old policy re-priced by linear solve.

Policy-iteration round count is replicated from the
all-keep start with first-index tie-breaking (the .m
min convention), so that printed integer is checked too.
The .m script is run through Taraz (mr.run_source);
every printed number is compared, integers exactly, the
rest to 1e-6 relative (the script prints %.10g).
"""
import itertools
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from mr import run_source  # noqa: E402

# Expected raw data, cross-checked against mdp.m.
S = 5
GAMMA = 0.95
R = 80.0
OVH = 48.0
OP = np.array([10.0, 16.0, 26.0, 42.0, 75.0])
ACT = ["keep", "overhaul", "replace"]


def parse_m_data(source):
    code = "\n".join(line.split("%")[0]
                     for line in source.splitlines())

    def scalar(name):
        return float(re.search(rf"\b{name}\s*=\s*([0-9.]+);",
                               code).group(1))

    body = re.search(r"\bop\s*=\s*\[([0-9; ]+)\];",
                     code).group(1)
    op = np.array([float(v) for v in
                   body.replace(";", " ").split()])
    return scalar("gamma"), scalar("R"), scalar("ovh"), op


def build(r_price):
    """Cost C[s,a] and transitions P[a][s,t] from the
    definitions in the mdp.m header."""
    C = np.zeros((S, 3))
    P = np.zeros((3, S, S))
    for s in range(S):
        C[s, 0] = OP[s]
        if s < S - 1:
            P[0, s, s] = 0.25
            P[0, s, s + 1] = 0.75
        else:
            P[0, s, s] = 1.0
        C[s, 1] = OVH
        P[1, s, max(s - 1, 0)] += 0.7
        P[1, s, s] += 0.3
        C[s, 2] = r_price + OP[0]
        P[2, s, 0] = 0.8
        P[2, s, 1] = 0.2
    assert np.allclose(P.sum(axis=2), 1.0)
    return C, P


def evaluate(pol, C, P, gamma):
    """Exact value of a policy by linear solve."""
    Ppi = np.array([P[pol[s], s] for s in range(S)])
    cpi = np.array([C[s, pol[s]] for s in range(S)])
    return np.linalg.solve(np.eye(S) - gamma * Ppi, cpi)


def q_values(V, C, P, gamma):
    return C + gamma * np.einsum("ast,t->sa", P, V)


def solve_mdp(C, P, gamma):
    """Optimum three ways; returns (pol, V, Q, rounds).

    Value iteration to 1e-13, exact evaluation of its
    greedy policy, exhaustive enumeration of all 243
    policies, and a policy-iteration replica for the
    round count. All must agree.
    """
    V = np.zeros(S)
    for _ in range(100000):
        Vn = q_values(V, C, P, gamma).min(axis=1)
        if np.max(np.abs(Vn - V)) < 1e-13:
            V = Vn
            break
        V = Vn
    pol = q_values(V, C, P, gamma).argmin(axis=1)
    V_exact = evaluate(pol, C, P, gamma)
    assert np.allclose(V, V_exact, atol=1e-9), (V, V_exact)
    V = V_exact
    Q = q_values(V, C, P, gamma)
    assert np.array_equal(Q.argmin(axis=1), pol)
    # Unique optimal action per state: strict margins.
    margins = np.sort(Q, axis=1)[:, 1] - np.sort(Q, axis=1)[:, 0]
    assert np.all(margins > 0.1), margins

    # Exhaustive: no policy beats V anywhere, and exactly
    # one policy attains V in all five states at once.
    attaining = []
    for cand in itertools.product(range(3), repeat=S):
        Vc = evaluate(np.array(cand), C, P, gamma)
        assert np.all(Vc >= V - 1e-9), (cand, Vc, V)
        if np.allclose(Vc, V, atol=1e-9):
            attaining.append(cand)
    assert attaining == [tuple(pol)], (attaining, pol)

    # Policy-iteration replica (all-keep start, first-index
    # tie-break) for the printed round count.
    cur = np.zeros(S, dtype=int)
    rounds = 0
    while True:
        rounds += 1
        new = q_values(evaluate(cur, C, P, gamma),
                       C, P, gamma).argmin(axis=1)
        if np.array_equal(new, cur):
            break
        cur = new
    assert np.array_equal(cur, pol)
    return pol, V, Q, rounds


def main():
    with open(os.path.join(HERE, "mdp.m")) as fh:
        source = fh.read()
    g_m, r_m, ovh_m, op_m = parse_m_data(source)
    assert (g_m, r_m, ovh_m) == (GAMMA, R, OVH)
    assert np.array_equal(op_m, OP)

    C, P = build(R)
    pol, V, Q, rounds = solve_mdp(C, P, GAMMA)
    # Instance claims: all three actions used, threshold
    # shape keep / overhaul / overhaul / replace / replace.
    assert list(pol + 1) == [1, 2, 2, 3, 3], pol

    # Stationary distribution via eigenvector of P_pi'.
    Ppi = np.array([P[pol[s], s] for s in range(S)])
    cpi = np.array([C[s, pol[s]] for s in range(S)])
    vals, vecs = np.linalg.eig(Ppi.T)
    dist = np.real(vecs[:, np.argmin(np.abs(vals - 1))])
    dist = dist / dist.sum()
    assert np.all(dist > -1e-12)
    assert np.allclose(dist @ Ppi, dist, atol=1e-12)

    expected = []   # (label, value, exact?)

    def add(label, value, exact=False):
        expected.append((label, float(value), exact))

    add("S states", S, True)
    add("actions", 3, True)
    add("gamma", GAMMA, True)
    add("R replacement price", R, True)
    add("overhaul cost", OVH, True)
    for s in range(S):
        add(f"op({s + 1})", OP[s], True)
    for s in range(S):
        for a in range(3):
            add(f"C({s + 1},{ACT[a]})", C[s, a], True)
    for a in range(3):
        for s in range(S):
            for t in range(S):
                add(f"P {ACT[a]} {s + 1}->{t + 1}",
                    P[a, s, t], True)
    add("policy-iteration rounds", rounds, True)
    for s in range(S):
        add(f"optimal action state {s + 1}", pol[s] + 1, True)
    for s in range(S):
        add(f"V({s + 1})", V[s])
    for s in range(S):
        for a in range(3):
            add(f"Q({s + 1},{ACT[a]})", Q[s, a])
    for s in range(S):
        for a in range(3):
            add(f"advantage Q-V state {s + 1} {ACT[a]}",
                Q[s, a] - V[s])
    margins = np.sort(Q, axis=1)[:, 1] - np.sort(Q, axis=1)[:, 0]
    for s in range(S):
        add(f"margin state {s + 1}", margins[s])
    add("Bellman residual", np.max(np.abs(V - Q.min(axis=1))))
    for s in range(S):
        add(f"stationary dist state {s + 1}", dist[s])
    add("average cost per period", dist @ cpi)
    add("annuity (1-gamma)V(1)", (1 - GAMMA) * V[0])

    def what_if(label, C_new, P_new, gamma_new, head,
                head_exact, middle_label, middle_value):
        pol_n, V_n, _, _ = solve_mdp(C_new, P_new, gamma_new)
        V_old = evaluate(pol, C_new, P_new, gamma_new)
        add(label + " head", head, head_exact)
        for s in range(S):
            add(f"{label} action state {s + 1}",
                pol_n[s] + 1, True)
        for s in range(S):
            add(f"{label} V({s + 1})", V_n[s])
        add(f"{label} {middle_label}", middle_value(V_n))
        add(f"{label} flipped states",
            int(np.sum(pol_n != pol)), True)
        add(f"{label} old-policy V(5)", V_old[4])
        add(f"{label} cost of not adapting",
            V_old[4] - V_n[4])
        return pol_n, V_n, V_old

    # (1) Replacement price 80 -> 120.
    C2, P2 = build(120.0)
    pol2, V2, Vold2 = what_if(
        "R=120", C2, P2, GAMMA, 120, True,
        "V(5) rise vs base", lambda Vn: Vn[4] - V[4])
    assert list(pol2 + 1) == [1, 2, 2, 2, 2], pol2
    # From state 1 the dearer replacement is costless under
    # optimal response (worn states unreachable), but the
    # old policy priced from state 5 really does lose.
    assert abs(V2[0] - V[0]) < 1e-9
    assert Vold2[4] - V2[4] > 10

    # (2) Discount factor 0.95 -> 0.80 (myopic firm).
    pol3, V3, Vold3 = what_if(
        "gamma=0.8", C, P, 0.8, 0.8, True,
        "annuity (1-gamma)V(1)", lambda Vn: 0.2 * Vn[0])
    assert list(pol3 + 1) == [1, 1, 2, 2, 3], pol3
    assert Vold3[4] - V3[4] > 7

    printed = [float(v) for v in run_source(source).output]
    assert len(printed) == len(expected), \
        (len(printed), len(expected))

    print(f"{'#':>3}  {'quantity':<42} {'Taraz (.m)':>14} "
          f"{'independent':>14}")
    for i, ((label, want, exact), got) in enumerate(
            zip(expected, printed)):
        print(f"{i + 1:>3}  {label:<42} {got:>14.10g} "
              f"{want:>14.10g}")
        if exact:
            assert got == want, \
                f"row {i + 1} {label}: {got} != {want}"
        else:
            assert math.isclose(got, want, rel_tol=1e-6,
                                abs_tol=1e-9), \
                f"row {i + 1} {label}: {got} != {want}"

    print(f"PASS {len(expected)}/{len(expected)}: printed "
          f"values match the independent recomputation "
          f"(value iteration to 1e-13, exact linear-system "
          f"policy evaluation, and exhaustive enumeration "
          f"of all 243 policies in each of the three "
          f"scenarios, none beating the claimed value "
          f"function in any state; stationary distribution "
          f"by eigenvector; integers exact, other values "
          f"rel. tol. 1e-6).")
    print(f"Optimal policy (1 keep, 2 overhaul, 3 replace) "
          f"by state: {(pol + 1).tolist()}; "
          f"V={np.round(V, 6).tolist()}; "
          f"margins={np.round(margins, 6).tolist()}; "
          f"rounds={rounds}.")
    print(f"Stationary dist={np.round(dist, 6).tolist()}; "
          f"average cost/period={float(dist @ cpi):.10g}; "
          f"annuity={float((1 - GAMMA) * V[0]):.10g}.")
    print(f"R=120: policy {(pol2 + 1).tolist()}, "
          f"V={np.round(V2, 6).tolist()}, "
          f"not-adapting cost from state 5 "
          f"{float(Vold2[4] - V2[4]):.10g}.")
    print(f"gamma=0.8: policy {(pol3 + 1).tolist()}, "
          f"V={np.round(V3, 6).tolist()}, "
          f"annuity={float(0.2 * V3[0]):.10g}, "
          f"not-adapting cost from state 5 "
          f"{float(Vold3[4] - V3[4]):.10g}.")


if __name__ == "__main__":
    main()
