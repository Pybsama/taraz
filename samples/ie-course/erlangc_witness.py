#!/usr/bin/env python3
"""Independent witness for erlangc.m (M/M/c queueing:
Erlang B loss probability for M/M/c/c, Erlang C delay
probability for M/M/c, service level / ASA / occupancy,
staffing optimisation by target and by cost, Halfin-
Whitt square-root approximation, arrival-rate
sensitivity).

Everything is recomputed independently from the
specification in the .m header; the instance parameters
are parsed out of erlangc.m and cross-checked against
constants below.

Independent routes, deliberately different from the .m:
(1) Birth-death stationary distribution from scratch.
    Unnormalised weights w_n = a^n/n! for n <= c are
    built by recurrence and normalised directly: for
    the loss system B = p_c on the finite state space
    0..c; for the delay system the tail n > c carries
    w_c*rho^(n-c) and Pw = P(N >= c), Lq =
    sum_{n>c} (n-c)*p_n and L = sum_n n*p_n are summed
    numerically over the distribution (tail truncated
    at n = c + 20000, where rho^n is below 1e-300 for
    every c in the table). The .m instead uses the
    Erlang B recursion B_k = a*B_{k-1}/(k + a*B_{k-1})
    and the defining Erlang C sum. ASA follows from
    Little's law ASA = Lq/lam and the conditional mean
    wait from ASA/Pw, where the .m uses 1/(c*mu-lam);
    SL(t) = 1 - Pw*exp(-(c*mu-lam)*t) then uses the
    distribution-derived Pw (the exponential conditional
    wait itself is checked by the simulation in (2)).
    Halfin-Whitt probabilities from scipy.stats.norm;
    the .m uses normcdf/normpdf.
(2) Seeded discrete-event simulation, second check.
    Delay system at the chosen c = 25: 620,000 Poisson
    arrivals (first 20,000 discarded as warm-up), each
    assigned to the earliest-free of 25 servers with an
    exponential service time; empirical Pw, ASA and
    SL(20 s) must sit within 4 batch-means standard
    errors (50 batches) of the exact values, and the
    simulated occupancy (total service time over
    c * last arrival epoch) within 0.002 of rho.
    Loss system at the cost-optimal c = 27: 400,000
    arrivals, blocked when every server is busy;
    empirical blocking within 4 batch-means SE of
    Erlang B.
(3) Every staffing decision is re-derived by exhaustive
    scan over a wider c range than the .m tables, from
    the distribution-based measures.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import heapq
import os
import re
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "erlangc.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

LAM, MU = 300.0, 15.0
A = LAM / MU
T0_SEC, SL_TARGET = 20.0, 0.80
ASA_TARGET_SEC, B_TARGET = 30.0, 0.01
CS, CW, CL = 25.0, 30.0, 10.0
LOSS_C = list(range(16, 33))
DELAY_C = list(range(21, 33))
CHOSEN_C = 25
T_GRID = [0, 10, 20, 30, 60, 120]

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters parsed from the .m -----------------------
def parse_scalar(name):
    m = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    return float(m.group(1))


for name, want in (("lam", LAM), ("mu", MU),
                   ("t0_sec", T0_SEC),
                   ("sl_target", SL_TARGET),
                   ("asa_target_sec", ASA_TARGET_SEC),
                   ("b_target", B_TARGET), ("cs", CS),
                   ("cw", CW), ("cl", CL)):
    check(parse_scalar(name) == want, f"{name} in .m")


# --- (1) birth-death stationary distribution -------------
def weights(a, c):
    """Unnormalised w_n = a^n/n! for n = 0..c."""
    w = np.empty(c + 1)
    w[0] = 1.0
    for n in range(1, c + 1):
        w[n] = w[n - 1] * a / n
    return w


def erlang_b_dist(a, c):
    w = weights(a, c)
    return float(w[c] / w.sum())


def delay_dist(a, c):
    """Pw, Lq, L from the stationary distribution of N."""
    rho = a / c
    w = weights(a, c)
    tail_n = np.arange(c + 1, c + 20001)
    tail_w = w[c] * rho ** (tail_n - c)
    z = w.sum() + tail_w.sum()
    pw = float((w[c] + tail_w.sum()) / z)
    lq = float(((tail_n - c) * tail_w).sum() / z)
    ell = float((np.arange(c + 1) @ w
                 + tail_n @ tail_w) / z)
    return pw, lq, ell


def delay_measures(lam, mu, c):
    a = lam / mu
    pw, lq, ell = delay_dist(a, c)
    asa_sec = lq / lam * 3600.0
    return {
        "c": c, "rho": a / c, "pw": pw, "lq": lq,
        "ell": ell, "asa_sec": asa_sec,
        "sl": 1.0 - pw * np.exp(-(c * mu - lam)
                                * T0_SEC / 3600.0),
        "cond_wait_sec": asa_sec / pw,
        "beta": (c - a) / np.sqrt(a),
        "hw": 1.0 / (1.0 + ((c - a) / np.sqrt(a))
                     * stats.norm.cdf((c - a) / np.sqrt(a))
                     / stats.norm.pdf((c - a) / np.sqrt(a))),
        "cost": CS * c + CW * lq,
    }


loss_rows = []
for c in LOSS_C:
    b = erlang_b_dist(A, c)
    carried = A * (1.0 - b)
    loss_rows.append({
        "c": c, "b": b, "carried": carried,
        "util": carried / c, "blocked_hr": LAM * b,
        "cost": CS * c + CL * LAM * b,
    })

delay_rows = [delay_measures(LAM, MU, c) for c in DELAY_C]

# distribution identities the .m never uses
for r in delay_rows:
    check(close(r["ell"] - r["lq"], A, 1e-9),
          f"c={r['c']}: L - Lq != a from distribution")
    check(close(r["cond_wait_sec"],
                3600.0 / (r["c"] * MU - LAM), 1e-9),
          f"c={r['c']}: ASA/Pw != 1/(c*mu-lam)")
for r in loss_rows:
    check(close(r["carried"] + A * r["b"], A, 1e-12),
          f"c={r['c']}: carried + lost != offered")

# B-C identity, both sides from the distribution route
max_id_diff = 0.0
for lr, dr in zip(loss_rows[5:], delay_rows):
    assert lr["c"] == dr["c"]
    c_from_b = dr["c"] * lr["b"] / (dr["c"]
                                    - A * (1.0 - lr["b"]))
    max_id_diff = max(max_id_diff, abs(dr["pw"] - c_from_b))
check(max_id_diff < 1e-12,
      f"B-C identity diff {max_id_diff} not ~0")

# --- (3) decisions by wider exhaustive scan --------------
wide_delay = {c: delay_measures(LAM, MU, c)
              for c in range(21, 61)}
wide_loss_b = {c: erlang_b_dist(A, c) for c in range(1, 81)}
wide_loss_cost = {c: CS * c + CL * LAM * wide_loss_b[c]
                  for c in range(1, 81)}

c_sl = min(c for c, r in wide_delay.items()
           if r["sl"] >= SL_TARGET)
c_asa = min(c for c, r in wide_delay.items()
            if r["asa_sec"] <= ASA_TARGET_SEC)
c_b = min(c for c, b in wide_loss_b.items() if b <= B_TARGET)
c_cost_q = min(wide_delay, key=lambda c: wide_delay[c]["cost"])
c_cost_l = min(wide_loss_cost, key=wide_loss_cost.get)

# headline pattern of the instance
check(c_sl == 25, f"80/20 staffing {c_sl} != 25")
check(c_asa == 24, f"ASA staffing {c_asa} != 24")
check(c_b == 30, f"B<=1% staffing {c_b} != 30")
check(c_cost_q == 24, f"delay cost optimum {c_cost_q} != 24")
check(c_cost_l == 27, f"loss cost optimum {c_cost_l} != 27")
check(wide_delay[24]["sl"] < SL_TARGET
      <= wide_delay[25]["sl"], "SL crossing not at 24/25")
check(wide_delay[23]["asa_sec"] > ASA_TARGET_SEC
      >= wide_delay[24]["asa_sec"], "ASA crossing not at 23/24")
check(wide_delay[c_cost_q]["cost"]
      < wide_delay[c_sl]["cost"],
      "cost optimum not cheaper than 80/20 staffing")

chosen = delay_measures(LAM, MU, CHOSEN_C)
sl_grid = [1.0 - chosen["pw"]
           * np.exp(-(CHOSEN_C * MU - LAM) * t / 3600.0)
           for t in T_GRID]
p90 = 3600.0 * np.log(chosen["pw"] / 0.10) / (CHOSEN_C * MU - LAM)
p95 = 3600.0 * np.log(chosen["pw"] / 0.05) / (CHOSEN_C * MU - LAM)
check(close(1.0 - chosen["pw"]
            * np.exp(-(CHOSEN_C * MU - LAM) * p90 / 3600.0),
            0.90, 1e-12), "p90 does not invert SL")
check(close(1.0 - chosen["pw"]
            * np.exp(-(CHOSEN_C * MU - LAM) * p95 / 3600.0),
            0.95, 1e-12), "p95 does not invert SL")

scenarios = []
for lam_s in (240.0, 360.0):
    a_s = lam_s / MU
    rows = {c: delay_measures(lam_s, MU, c)
            for c in range(int(np.floor(a_s)) + 1, 61)}
    need = min(c for c, r in rows.items()
               if r["sl"] >= SL_TARGET)
    scenarios.append({
        "lam": lam_s, "a": a_s, "need": need,
        "sl_need": rows[need]["sl"],
        "sl_below": rows[need - 1]["sl"],
        "asa_25": rows[25]["asa_sec"],
        "sl_25": rows[25]["sl"],
    })
check(scenarios[0]["need"] == 20, "lam=240 staffing != 20")
check(scenarios[1]["need"] == 29, "lam=360 staffing != 29")
check(scenarios[1]["sl_25"] < 0.30,
      "lam=360 at c=25 SL not collapsed")

# --- (2) discrete-event simulation -----------------------
def batch_se(x, n_batches=50):
    batches = np.array_split(np.asarray(x), n_batches)
    means = np.array([b.mean() for b in batches])
    return float(means.mean()), float(
        means.std(ddof=1) / np.sqrt(n_batches))


rng = np.random.default_rng(20261225)
N_SIM, WARM = 620_000, 20_000
inter = rng.exponential(1.0 / LAM, N_SIM)
arrivals = np.cumsum(inter)
services = rng.exponential(1.0 / MU, N_SIM)
free_at = [0.0] * CHOSEN_C
heapq.heapify(free_at)
waits = np.empty(N_SIM)
for i in range(N_SIM):
    earliest = heapq.heappop(free_at)
    start = max(arrivals[i], earliest)
    waits[i] = start - arrivals[i]
    heapq.heappush(free_at, start + services[i])
w = waits[WARM:] * 3600.0                     # seconds
sim_pw, se_pw = batch_se((w > 0).astype(float))
sim_asa, se_asa = batch_se(w)
sim_sl, se_sl = batch_se((w <= T0_SEC).astype(float))
sim_occ = float(services.sum()
                / (CHOSEN_C * arrivals[-1]))
check(abs(sim_pw - chosen["pw"]) < 4 * se_pw,
      f"DES Pw {sim_pw} vs exact {chosen['pw']} (SE {se_pw})")
check(abs(sim_asa - chosen["asa_sec"]) < 4 * se_asa,
      f"DES ASA {sim_asa} vs exact {chosen['asa_sec']} "
      f"(SE {se_asa})")
check(abs(sim_sl - chosen["sl"]) < 4 * se_sl,
      f"DES SL {sim_sl} vs exact {chosen['sl']} (SE {se_sl})")
check(abs(sim_occ - chosen["rho"]) < 0.002,
      f"DES occupancy {sim_occ} vs rho {chosen['rho']}")

N_LOSS, C_LOSS = 400_000, c_cost_l
arr_l = np.cumsum(rng.exponential(1.0 / LAM, N_LOSS))
serv_l = rng.exponential(1.0 / MU, N_LOSS)
free_l = [0.0] * C_LOSS
heapq.heapify(free_l)
blocked = np.zeros(N_LOSS)
for i in range(N_LOSS):
    earliest = heapq.heappop(free_l)
    if earliest > arr_l[i]:
        blocked[i] = 1.0
        heapq.heappush(free_l, earliest)
    else:
        heapq.heappush(free_l, arr_l[i] + serv_l[i])
sim_b, se_b = batch_se(blocked[WARM:])
exact_b = erlang_b_dist(A, C_LOSS)
check(abs(sim_b - exact_b) < 4 * se_b,
      f"DES blocking {sim_b} vs Erlang B {exact_b} "
      f"(SE {se_b})")

# --- run the .m twice through mr.run_source ---------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
expected_len = 10 + 17 * 6 + 12 * 10 + 1 + 9 + 8 + 16 + 14
check(len(v) == expected_len,
      f"printed {len(v)} values, expected {expected_len}")

pos = 0


def take(label, expected, tol=1e-7):
    global pos
    got = v[pos]
    pos += 1
    check(close(got, expected, tol),
          f"{label}: printed {got}, expected {expected}")


take("lam", LAM)
take("mu", MU)
take("a", A)
take("t0_sec", T0_SEC)
take("sl_target", SL_TARGET)
take("asa_target_sec", ASA_TARGET_SEC)
take("b_target", B_TARGET)
take("cs", CS)
take("cw", CW)
take("cl", CL)
for r in loss_rows:
    take(f"loss c={r['c']} c", r["c"])
    take(f"loss c={r['c']} B", r["b"])
    take(f"loss c={r['c']} carried", r["carried"])
    take(f"loss c={r['c']} util", r["util"])
    take(f"loss c={r['c']} blocked/hr", r["blocked_hr"])
    take(f"loss c={r['c']} cost", r["cost"])
for r in delay_rows:
    take(f"delay c={r['c']} c", r["c"])
    take(f"delay c={r['c']} rho", r["rho"])
    take(f"delay c={r['c']} Pw", r["pw"])
    take(f"delay c={r['c']} Lq", r["lq"])
    take(f"delay c={r['c']} ASA", r["asa_sec"])
    take(f"delay c={r['c']} SL", r["sl"])
    take(f"delay c={r['c']} cond wait", r["cond_wait_sec"])
    take(f"delay c={r['c']} beta", r["beta"])
    take(f"delay c={r['c']} HW Pw", r["hw"])
    take(f"delay c={r['c']} cost", r["cost"])
take("B-C identity max diff", max_id_diff)
take("c_sl", c_sl)
take("SL at c_sl", wide_delay[c_sl]["sl"])
take("SL at c_sl-1", wide_delay[c_sl - 1]["sl"])
take("c_asa", c_asa)
take("ASA at c_asa", wide_delay[c_asa]["asa_sec"])
take("ASA at c_asa-1", wide_delay[c_asa - 1]["asa_sec"])
take("c_b", c_b)
take("B at c_b", wide_loss_b[c_b])
take("B at c_b-1", wide_loss_b[c_b - 1])
take("c_cost_queue", c_cost_q)
take("queue cost at optimum", wide_delay[c_cost_q]["cost"])
take("queue cost at optimum-1",
     wide_delay[c_cost_q - 1]["cost"])
take("queue cost at optimum+1",
     wide_delay[c_cost_q + 1]["cost"])
take("c_cost_loss", c_cost_l)
take("loss cost at optimum", wide_loss_cost[c_cost_l])
take("loss cost at optimum-1", wide_loss_cost[c_cost_l - 1])
take("loss cost at optimum+1", wide_loss_cost[c_cost_l + 1])
take("chosen rho", chosen["rho"])
take("chosen Pw", chosen["pw"])
take("chosen Lq", chosen["lq"])
take("chosen L", chosen["ell"])
take("chosen ASA", chosen["asa_sec"])
take("chosen W", chosen["asa_sec"] + 3600.0 / MU)
take("chosen cond wait", chosen["cond_wait_sec"])
for t, sl_t in zip(T_GRID, sl_grid):
    take(f"chosen SL({t}s)", sl_t)
take("wait p90", p90)
take("wait p95", p95)
take("idle agents", CHOSEN_C - A)
for s in scenarios:
    take(f"scenario lam={s['lam']:.0f} lam", s["lam"])
    take(f"scenario lam={s['lam']:.0f} a", s["a"])
    take(f"scenario lam={s['lam']:.0f} c_need", s["need"])
    take(f"scenario lam={s['lam']:.0f} SL at need",
         s["sl_need"])
    take(f"scenario lam={s['lam']:.0f} SL below",
         s["sl_below"])
    take(f"scenario lam={s['lam']:.0f} ASA at 25",
         s["asa_25"])
    take(f"scenario lam={s['lam']:.0f} SL at 25", s["sl_25"])
check(pos == len(v),
      f"consumed {pos} of {len(v)} printed values")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for label in failures:
        print("  FAIL:", label)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(birth-death stationary distribution from scratch "
      f"for both systems, Lq/L summed over the "
      f"distribution, conditional wait as ASA/Pw, "
      f"scipy.stats Halfin-Whitt, decisions re-derived by "
      f"wider exhaustive scan, seeded discrete-event "
      f"simulation of {N_SIM} delay-system and {N_LOSS} "
      f"loss-system arrivals within 4 batch-means SE, two "
      f"mr.run_source runs identical).")
print(f"Offered load a = {A:.1f} Erlangs "
      f"(lam {LAM:.0f}/h, mu {MU:.0f}/h).")
for r in loss_rows:
    print(f"  loss c={r['c']}: B {r['b']:.6f}, carried "
          f"{r['carried']:.4f}, util {r['util']:.4f}, "
          f"blocked/h {r['blocked_hr']:.3f}, cost "
          f"{r['cost']:.2f}.")
for r in delay_rows:
    print(f"  delay c={r['c']}: rho {r['rho']:.4f}, Pw "
          f"{r['pw']:.6f}, Lq {r['lq']:.4f}, ASA "
          f"{r['asa_sec']:.3f}s, SL20 {r['sl']:.6f}, cond "
          f"wait {r['cond_wait_sec']:.2f}s, beta "
          f"{r['beta']:.4f}, HW {r['hw']:.6f}, cost "
          f"{r['cost']:.2f}.")
print(f"B-C identity max diff {max_id_diff:.3e}.")
print(f"Decisions: SL80/20 c={c_sl} "
      f"(SL {wide_delay[c_sl]['sl']:.6f} vs "
      f"{wide_delay[c_sl - 1]['sl']:.6f} at c-1); "
      f"ASA<=30s c={c_asa} "
      f"({wide_delay[c_asa]['asa_sec']:.3f}s vs "
      f"{wide_delay[c_asa - 1]['asa_sec']:.3f}s); "
      f"B<=1% c={c_b} ({wide_loss_b[c_b]:.6f} vs "
      f"{wide_loss_b[c_b - 1]:.6f}); delay cost optimum "
      f"c={c_cost_q} ({wide_delay[c_cost_q]['cost']:.2f} "
      f"vs {wide_delay[c_cost_q - 1]['cost']:.2f}/"
      f"{wide_delay[c_cost_q + 1]['cost']:.2f}); loss cost "
      f"optimum c={c_cost_l} "
      f"({wide_loss_cost[c_cost_l]:.2f} vs "
      f"{wide_loss_cost[c_cost_l - 1]:.2f}/"
      f"{wide_loss_cost[c_cost_l + 1]:.2f}).")
print(f"Chosen c={CHOSEN_C}: rho {chosen['rho']:.4f}, Pw "
      f"{chosen['pw']:.6f}, Lq {chosen['lq']:.6f}, L "
      f"{chosen['ell']:.6f}, ASA {chosen['asa_sec']:.4f}s, "
      f"W {chosen['asa_sec'] + 3600.0 / MU:.4f}s, cond wait "
      f"{chosen['cond_wait_sec']:.2f}s, SL grid "
      f"{[round(float(x), 6) for x in sl_grid]}, p90 "
      f"{p90:.4f}s, p95 {p95:.4f}s, idle {CHOSEN_C - A:.1f}.")
for s in scenarios:
    print(f"Scenario lam={s['lam']:.0f} (a={s['a']:.1f}): "
          f"80/20 c={s['need']} (SL {s['sl_need']:.6f} vs "
          f"{s['sl_below']:.6f}); at c=25 ASA "
          f"{s['asa_25']:.4f}s, SL20 {s['sl_25']:.6f}.")
print(f"DES delay c={CHOSEN_C}: Pw {sim_pw:.6f} "
      f"(exact {chosen['pw']:.6f}, SE {se_pw:.6f}), ASA "
      f"{sim_asa:.4f}s (exact {chosen['asa_sec']:.4f}s, SE "
      f"{se_asa:.4f}s), SL20 {sim_sl:.6f} (exact "
      f"{chosen['sl']:.6f}, SE {se_sl:.6f}), occupancy "
      f"{sim_occ:.6f} (rho {chosen['rho']:.4f}).")
print(f"DES loss c={C_LOSS}: blocking {sim_b:.6f} "
      f"(Erlang B {exact_b:.6f}, SE {se_b:.6f}).")
