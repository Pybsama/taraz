#!/usr/bin/env python3
"""Independent witness for croston.m (intermittent-demand
forecasting: Croston 1972, SBA Syntetos & Boylan 2005,
TSB Teunter, Syntetos & Babai 2011, vs SES and MA13;
ADI/CV^2 classification Syntetos, Boylan & Croston 2005).

Independent routes, deliberately not the .m's recursions:
(1) Provenance: the synthetic panel is regenerated from
    the documented generator (NumPy default_rng seed
    20261225) and must equal the series printed by the
    .m, cell by cell. The data are synthetic by design;
    this checks the claim instead of trusting it.
(2) Closed-form weighted sums instead of recursions.
    Croston states at demand epoch j are
      z_j = (1-a)^(j-1) d_1 + a sum_{i=2..j} (1-a)^(j-i) d_i
    and likewise for the interval state; TSB pi and the
    SES level are geometric convolutions of the indicator
    / demand series; MA is a cumsum difference. Metrics
    are vectorised NumPy. No Taraz internals are called
    for any expected value.
(3) Hand case y = [0 4 0 0 6 0 2], alpha = 0.5, k = 3,
    computed by hand here:
      first demand week 2: z=4, p=2, pi=1/2.
      week 5 demand 6, interval 3: z=4+.5*2=5,
        p=2+.5*1=2.5; pi path .5 -> .25 -> .125 ->
        .125+.5*.875=.5625 (week 5) -> .28125 (week 6)
        -> .28125+.5*.71875=.640625 (week 7).
      week 7 demand 2, interval 2: z=5+.5*(-3)=3.5,
        p=2.5+.5*(-.5)=2.25.
      SES level: 0,2,1,.5,3.25,1.625, final 1.8125.
      Forecasts asserted below are read off these states.
(4) Known-truth Monte Carlo for the bias claim itself:
    4000 series x 520 weeks from two DGPs with known mean
    (intermittent: Bernoulli(.2) x (2+Poisson(2)), mean
    0.8; lumpy: Bernoulli(.15) x Gamma(.5, scale 10),
    mean 0.75), vectorised across series. The time-mean
    issued forecast after week 260, over the true mean,
    must show Croston > 1 and increasing in alpha, SBA
    closer to 1 (slightly under), TSB and SES at 1.
    This is the estimator-bias witness; the 12-SKU panel
    alone is one sample path and is reported as such.
(5) Structural identities on the printed main-SKU rows:
    SBA = (1-alpha/2) * Croston pointwise; Croston
    forecast changes only in the week after a demand;
    TSB forecast multiplies by exactly (1-alpha) across
    a zero week; pi in [0,1]; classification cut-off
    boundary behaviour of the witness classifier.

The .m is run twice through mr.run_source; streams must
be identical and every printed number checked.
Prints PASS n/n.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "croston.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


T, NSKU, ALPHA, KMA, TRAIN, H = 260, 12, 0.2, 13, 130, 4
METHODS = ["SES", "MA", "Croston", "SBA", "TSB"]

# (1) Regenerate the synthetic panel from the documented
# generator spec.
def gen_panel():
    rng = np.random.default_rng(20261225)
    design = ([(0.90, "ps", (6, 6))] * 3 + [(0.90, "ln", (2.0, 1.0))] * 3
              + [(0.20, "ps", (2, 2))] * 3 + [(0.15, "ln", (1.6, 1.0))] * 3)
    rows = []
    for p, kind, par in design:
        occ = rng.random(T) < p
        if kind == "ps":
            size = par[0] + rng.poisson(par[1], T)
        else:
            size = np.maximum(1, np.round(
                rng.lognormal(par[0], par[1], T))).astype(int)
        rows.append(np.where(occ, size, 0).astype(float))
    return np.array(rows)


Y = gen_panel()


# (2) Closed-form forecasts. Returns dict method -> f[t]
# (0-based t, forecast for week t, 0 where undefined in
# the .m's sentinel convention) and final states.
def forecasts(y, alpha, k):
    n = len(y)
    F = {m: np.zeros(n) for m in METHODS}
    # SES level after week t (0-based): geometric-weight
    # convolution, lev_t = (1-a)^t y_0 + a sum_{s=1..t}
    # (1-a)^(t-s) y_s.
    w = (1 - alpha) ** np.arange(n)
    conv_y = np.convolve(y, w)[:n]
    lev_after = w * y[0] + alpha * (conv_y - w * y[0])
    F["SES"][1:] = lev_after[:-1]
    # MA by cumsum.
    cs = np.concatenate([[0.0], np.cumsum(y)])
    for t in range(k, n):
        F["MA"][t] = (cs[t] - cs[t - k]) / k
    # Demand epochs and closed-form Croston states.
    epochs = np.flatnonzero(y > 0)
    d = y[epochs]
    q = np.diff(np.concatenate([[-1], epochs])).astype(float)
    m = len(epochs)

    def epoch_state(vals):
        # state_j = (1-a)^(j-1) v_1 + a sum_{i>=2} (1-a)^(j-i) v_i
        out = np.zeros(m)
        for j in range(m):
            out[j] = ((1 - alpha) ** j) * vals[0] + alpha * sum(
                (1 - alpha) ** (j - i) * vals[i]
                for i in range(1, j + 1))
        return out

    z_ep = epoch_state(d)
    p_ep = epoch_state(q)
    # TSB pi after week t: init pi=1/(t1+1) at first epoch
    # t1 (0-based; .m p = t1 in 1-based = t1_0 + 1), then
    # geometric convolution of the demand indicator.
    t1 = epochs[0]
    ind = (y > 0).astype(float)
    pi_after = np.zeros(n)
    conv_ind = np.convolve(ind, w)[:n]
    tt = np.arange(t1, n)
    pi_after[t1:] = ((1 - alpha) ** (tt - t1)) / (t1 + 1) \
        + alpha * (conv_ind[t1:] - (1 - alpha) ** (tt - t1))
    for t in range(t1 + 1, n):
        j = np.searchsorted(epochs, t, side="left") - 1
        F["Croston"][t] = z_ep[j] / p_ep[j]
        F["SBA"][t] = (1 - alpha / 2) * z_ep[j] / p_ep[j]
        F["TSB"][t] = pi_after[t - 1] * z_ep[j]
    states = (z_ep[-1], p_ep[-1], pi_after[-1], lev_after[-1])
    nxt = [lev_after[-1], y[n - k:].mean(), z_ep[-1] / p_ep[-1],
           (1 - alpha / 2) * z_ep[-1] / p_ep[-1],
           pi_after[-1] * z_ep[-1]]
    return F, states, nxt


def metrics(y, f):
    ev = slice(TRAIN, T)
    e = y[ev] - f[ev]
    dtr = np.diff(y[:TRAIN])
    mae = np.abs(e).mean()
    mse = (e ** 2).mean()
    # Origins: forecast week t (0-based) = TRAIN..T-H,
    # i.e. 1-based weeks 131..257, 127 origins; compare
    # H*f[t] with demand y[t..t+H-1].
    cov4 = np.mean([H * f[t] >= y[t:t + H].sum()
                    for t in range(TRAIN, T - H + 1)])
    return [e.mean(), f[ev].sum() / y[ev].sum() - 1, mae,
            np.sqrt(mse), mae / np.abs(dtr).mean(),
            np.sqrt(mse / (dtr ** 2).mean()),
            (f[ev] >= y[ev]).mean(), cov4]


def classify(y):
    nz = y[y > 0]
    adi = len(y) / len(nz)
    cv2 = np.var(nz) / np.mean(nz) ** 2  # population var
    if adi < 1.32 and cv2 < 0.49:
        cat = 1
    elif adi < 1.32:
        cat = 2
    elif cv2 < 0.49:
        cat = 3
    else:
        cat = 4
    return len(nz), adi, cv2, cat, y.mean()


# (5) Cut-off boundary behaviour: ADI exactly 1.32 counts
# as intermittent-side (>=), CV^2 exactly 0.49 as
# erratic/lumpy-side. Constructed: 132 weeks, 100 nonzero
# of size 10 -> ADI 1.32, CV^2 0 -> intermittent (3).
y_b = np.zeros(132); y_b[:100] = 10
check(classify(y_b)[3] == 3, "ADI=1.32 boundary not intermittent-side")
y_b2 = np.zeros(131); y_b2[:100] = 10
check(classify(y_b2)[3] == 1, "ADI<1.32, CV2=0 not smooth")
# Sizes half 3 half 17: mean 10, pop var 49, CV^2 = 0.49.
y_b3 = np.tile([3.0, 17.0], 50)
check(abs(classify(y_b3)[2] - 0.49) < 1e-12, "CV2 construction != 0.49")
check(classify(y_b3)[3] == 2, "CV2=0.49 boundary not erratic-side")
y_b4 = np.zeros(200); y_b4[:50] = 3; y_b4[50:100] = 17
check(classify(y_b4)[3] == 4, "ADI=2, CV2=0.49 not lumpy")

# (3) Hand case, expected values from the docstring.
yh = np.array([0, 4, 0, 0, 6, 0, 2], dtype=float)
Fh, states_h, nxt_h = forecasts(yh, 0.5, 3)
hand_F = {
    "SES":     [0, 0, 2, 1, 0.5, 3.25, 1.625],
    "MA":      [0, 0, 0, 4 / 3, 4 / 3, 2, 2],
    "Croston": [0, 0, 2, 2, 2, 2, 2],
    "SBA":     [0, 0, 1.5, 1.5, 1.5, 1.5, 1.5],
    "TSB":     [0, 0, 2, 1, 0.5, 2.8125, 1.40625],
}
for mname in METHODS:
    for t in range(7):
        check(abs(Fh[mname][t] - hand_F[mname][t]) < 1e-12,
              f"hand {mname} week {t+1}: {Fh[mname][t]} != "
              f"{hand_F[mname][t]}")
for got, want, lab in zip(states_h, [3.5, 2.25, 0.640625, 1.8125],
                          ["z", "p", "pi", "lev"]):
    check(abs(got - want) < 1e-12, f"hand state {lab}: {got} != {want}")
for got, want, lab in zip(nxt_h, [1.8125, 8 / 3, 3.5 / 2.25,
                                  0.75 * 3.5 / 2.25, 0.640625 * 3.5],
                          METHODS):
    check(abs(got - want) < 1e-12, f"hand next {lab}: {got} != {want}")

# Expected printed stream, built only from the routes
# above.
expected = [T, NSKU, ALPHA, KMA, TRAIN, H]
expected += list(Y.ravel())
cls = [classify(Y[i]) for i in range(NSKU)]
for nz, adi, cv2, cat, mu in cls:
    expected += [nz, adi, cv2, cat, mu]
counts = [sum(1 for c in cls if c[3] == k) for k in (1, 2, 3, 4)]
expected += counts
check(counts == [3, 3, 3, 3],
      f"realised category counts {counts} != [3,3,3,3]")
for mname in METHODS:
    expected += list(Fh[mname])
expected += list(states_h) + list(nxt_h)

F7, states7, nxt7 = forecasts(Y[6], ALPHA, KMA)
expected += list(states7) + list(nxt7)
for mname in METHODS:
    expected += list(F7[mname][TRAIN:])
met7 = {mname: metrics(Y[6], F7[mname]) for mname in METHODS}
for mname in METHODS:
    expected += met7[mname]

pool = {mname: np.zeros(8) for mname in METHODS}
relbias_sku = []
pi_final = []
for i in range(6, 12):
    Fi, states_i, _ = forecasts(Y[i], ALPHA, KMA)
    pi_final.append(states_i[2])
    row = []
    for mname in METHODS:
        mm = metrics(Y[i], Fi[mname])
        pool[mname] += np.array(mm) / 6
        row.append(mm[1])
    relbias_sku.append(row)
for mname in METHODS:
    expected += list(pool[mname])
for row in relbias_sku:
    expected += row

sens = {}
for a in (0.1, 0.2, 0.3):
    acc = {mname: np.zeros(3) for mname in
           ["SES", "Croston", "SBA", "TSB"]}
    for i in range(6, 12):
        Fi, _, _ = forecasts(Y[i], a, KMA)
        for mname in acc:
            mm = metrics(Y[i], Fi[mname])
            acc[mname] += np.array([mm[1], mm[4], mm[5]]) / 6
    sens[a] = acc
    for mname in ["SES", "Croston", "SBA", "TSB"]:
        expected += list(acc[mname])

max_resid = max(abs(c[1] * c[0] - T) for c in cls)
expected += [nxt7[3] / nxt7[2], 1 - ALPHA / 2, max_resid,
             sum(counts)] + pi_final
check(len(expected) == 4049, f"expected stream {len(expected)} != 4049")

# Panel bias ordering (this sample path; magnitude is
# pinned by the Monte Carlo below, not by 6 SKUs).
rb = {mname: pool[mname][1] for mname in METHODS}
check(rb["Croston"] > rb["SBA"] > rb["TSB"],
      f"pooled relbias order Croston>SBA>TSB broken: {rb}")
check(all(row[2] > 0 for row in relbias_sku),
      "Croston relbias not positive on every slow SKU")
check(all(row[3] < row[2] for row in relbias_sku),
      "SBA relbias not below Croston on every slow SKU")
check(all(0.0 <= p <= 1.0 for p in pi_final),
      "final TSB pi outside [0,1]")

# (4) Known-truth Monte Carlo bias witness.
def mc_ratios(p_occ, sampler, mu, alpha, S=4000, TT=520,
              burn=260, seed=777):
    rng = np.random.default_rng(seed)
    occ = rng.random((S, TT)) < p_occ
    Ys = np.where(occ, sampler(rng, (S, TT)), 0.0)
    z = np.zeros(S); ph = np.ones(S); pi = np.zeros(S)
    tl = np.full(S, -1); started = np.zeros(S, bool)
    lev = Ys[:, 0].copy()
    sums = {mname: np.zeros(S) for mname in
            ["SES", "Croston", "SBA", "TSB"]}
    cnt = 0
    for t in range(1, TT):
        if t > burn:
            sums["SES"] += lev
            base = np.where(started, z / np.maximum(ph, 1e-9), 0.0)
            sums["Croston"] += base
            sums["SBA"] += (1 - alpha / 2) * base
            sums["TSB"] += np.where(started, pi * z, 0.0)
            cnt += 1
        y = Ys[:, t]
        lev = lev + alpha * (y - lev)
        first = (~started) & (y > 0)
        z = np.where(first, y, z)
        ph = np.where(first, t + 1, ph)
        pi = np.where(first, 1.0 / (t + 1), pi)
        tl = np.where(first, t, tl)
        started = started | first
        upd = started & (~first) & (y > 0)
        z = np.where(upd, z + alpha * (y - z), z)
        ph = np.where(upd, ph + alpha * ((t - tl) - ph), ph)
        tl = np.where(upd, t, tl)
        pi = np.where(started & (~first),
                      pi + alpha * ((y > 0) - pi), pi)
    return {mname: float((sums[mname] / cnt).mean() / mu)
            for mname in sums}


mc = {}
for name, p_occ, sampler, mu in [
        ("intermittent", 0.20, lambda r, s: 2 + r.poisson(2, s), 0.8),
        ("lumpy", 0.15, lambda r, s: r.gamma(0.5, 10.0, s), 0.75)]:
    prev_croston = 0.0
    for a in (0.1, 0.2, 0.3):
        r = mc_ratios(p_occ, sampler, mu, a)
        mc[(name, a)] = r
        check(r["Croston"] > 1 + a / 5,
              f"MC {name} a={a}: Croston ratio {r['Croston']:.4f} "
              f"not > {1 + a / 5:.3f}")
        check(r["Croston"] > prev_croston,
              f"MC {name}: Croston bias not increasing in alpha")
        prev_croston = r["Croston"]
        check(abs(r["SBA"] - 1) < abs(r["Croston"] - 1),
              f"MC {name} a={a}: SBA not closer to 1 than Croston")
        check(0.95 < r["SBA"] < 1.0,
              f"MC {name} a={a}: SBA ratio {r['SBA']:.4f} "
              "outside (0.95, 1)")
        check(abs(r["TSB"] - 1) < 0.01,
              f"MC {name} a={a}: TSB ratio {r['TSB']:.4f} not ~1")
        check(abs(r["SES"] - 1) < 0.01,
              f"MC {name} a={a}: SES ratio {r['SES']:.4f} not ~1")

# Run the .m twice; compare every printed number.
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
check(len(v) == len(expected),
      f"printed {len(v)} values, expected {len(expected)}")
for idx, (got, want) in enumerate(zip(v, expected)):
    check(abs(got - want) <= 1e-9 * max(1.0, abs(want)),
          f"printed[{idx}] {got} != {want}")

# (5) Structural identities on the printed main-SKU rows.
base = 6 + 12 * T + 60 + 4 + 44 + 4 + 5
rows = {mname: v[base + 130 * i: base + 130 * (i + 1)]
        for i, mname in enumerate(METHODS)}
y7 = Y[6]
for j in range(130):
    check(abs(rows["SBA"][j] - 0.9 * rows["Croston"][j])
          <= 1e-9 * max(1.0, abs(rows["Croston"][j])),
          f"printed SBA != 0.9*Croston at eval week {j}")
    t = TRAIN + j  # 0-based week of this forecast
    if j > 0 and y7[t - 1] == 0:
        check(abs(rows["Croston"][j] - rows["Croston"][j - 1])
              <= 1e-9 * max(1.0, abs(rows["Croston"][j])),
              f"Croston forecast moved after zero week {t}")
        check(abs(rows["TSB"][j] - 0.8 * rows["TSB"][j - 1])
              <= 1e-9 * max(1.0, abs(rows["TSB"][j])),
              f"TSB forecast did not decay by 1-alpha at week {t}")

print("CROSTON: panel 12 SKUs x 260wk synthetic seed 20261225, "
      f"categories smooth/erratic/intermittent/lumpy = {counts}; "
      "pooled SKUs7-12 alpha=0.2 relbias/MASE/RMSSE: " +
      "; ".join(f"{mname} {pool[mname][1]:+.4f}/"
                f"{pool[mname][4]:.4f}/{pool[mname][5]:.4f}"
                for mname in METHODS) +
      f"; SKU7 relbias Croston {met7['Croston'][1]:+.4f} "
      f"SBA {met7['SBA'][1]:+.4f} TSB {met7['TSB'][1]:+.4f}; "
      "MC mean-forecast/true-mean alpha=0.2 intermittent: " +
      ", ".join(f"{mname} {mc[('intermittent', 0.2)][mname]:.4f}"
                for mname in ["SES", "Croston", "SBA", "TSB"]) +
      "; lumpy: " +
      ", ".join(f"{mname} {mc[('lumpy', 0.2)][mname]:.4f}"
                for mname in ["SES", "Croston", "SBA", "TSB"]))
if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for lab in failures[:20]:
        print("  -", lab)
    sys.exit(1)
print(f"PASS {checks}/{checks}")
