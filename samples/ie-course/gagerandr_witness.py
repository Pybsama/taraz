#!/usr/bin/env python3
"""Independent witness for gagerandr.m (crossed Gage R&R
by the ANOVA method: 10 parts x 3 operators x 3 trials,
two-way random-effects ANOVA with interaction, variance
components EV/AV/GRR/PV/TV, percent study variation,
percent tolerance, ndc, AIAG verdict, pooled
no-interaction variant, and 2-trial / 2-operator subset
sensitivity).

Everything is recomputed independently from the
specification in the .m header; the readings and the
specification limits are parsed out of gagerandr.m and
cross-checked against constants below.

Independent routes, deliberately different from the .m:
(1) Data provenance: the 90 readings are regenerated
    from the stated generating model
    y = 25 + P_i + O_j + (PO)_ij + e_ijk with
    sd(P, O, PO, e) = (0.030, 0.004, 0.003, 0.005),
    drawn in that order from
    numpy.random.default_rng(2613) and rounded to
    0.001; the result must equal the parsed Y exactly.
(2) Sums of squares by design-matrix ordinary least
    squares (numpy.linalg.lstsq) on the 90 readings:
    residual SS of the intercept-only, part-only,
    operator-only, part+operator and full cell-means
    models are differenced to recover SS_P, SS_O,
    SS_PO, SS_E and SS_T. The .m forms the same sums
    from cell/part/operator means by explicit loops.
    The same OLS route is used for both subsets.
(3) All F probabilities from scipy.stats.f.sf; the .m
    uses 1 - fcdf. Variance components follow the
    expected-mean-square equations stated in the .m
    header, with negative estimates truncated to zero
    before summing (the 2-trial subset exercises the
    truncation: its raw interaction component is
    negative).
(4) A seeded Monte Carlo of 20,000 fresh studies from
    the generating model checks that the raw
    (untruncated) variance-component estimators are
    unbiased for the generating variances, each mean
    within 4 Monte Carlo standard errors.

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import os
import re
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "gagerandr.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

P, O, R = 10, 3, 3
SPEC_LO, SPEC_HI = 24.900, 25.100
TOL_W = SPEC_HI - SPEC_LO
SEED = 2613
SD_GEN = {"part": 0.030, "op": 0.004, "po": 0.003,
          "err": 0.005}

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def close(a, b, tol=1e-7):
    return abs(a - b) <= tol * max(1.0, abs(b))


# --- parameters and data parsed from the .m --------------
def parse_scalar(name):
    m = re.search(rf"^{name} = ([0-9.]+);", SRC, re.M)
    return float(m.group(1))


check(parse_scalar("spec_lo") == SPEC_LO, "spec_lo in .m")
check(parse_scalar("spec_hi") == SPEC_HI, "spec_hi in .m")

body = re.search(r"^Y = \[(.*?)\];", SRC, re.M | re.S).group(1)
vals = [float(v) for v in
        re.findall(r"-?[0-9]+(?:\.[0-9]+)?", body)]
check(len(vals) == P * O * R, "Y size in .m")
Y = np.array(vals).reshape(P, O, R)

# --- (1) regenerate the designed data from the seed ------
rng = np.random.default_rng(SEED)
p_eff = rng.normal(0.0, SD_GEN["part"], P)
o_eff = rng.normal(0.0, SD_GEN["op"], O)
po_eff = rng.normal(0.0, SD_GEN["po"], (P, O))
err = rng.normal(0.0, SD_GEN["err"], (P, O, R))
Y_gen = np.round(25.0 + p_eff[:, None, None]
                 + o_eff[None, :, None]
                 + po_eff[:, :, None] + err, 3)
check(np.array_equal(Y, Y_gen),
      "Y in .m != regenerated data from seed/model")
check(np.allclose(Y * 1000, np.round(Y * 1000)),
      "Y not on the 0.001 resolution grid")

# theoretical values implied by the generating model
var_gen = {k: v ** 2 for k, v in SD_GEN.items()}
grr_gen = np.sqrt(var_gen["err"] + var_gen["op"]
                  + var_gen["po"])
tv_gen = np.sqrt(grr_gen ** 2 + var_gen["part"])
pct_gen = 100 * grr_gen / tv_gen
ndc_gen = 1.41 * SD_GEN["part"] / grr_gen


# --- (2) sums of squares by design-matrix OLS ------------
def ols_rss(X, y):
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    return float(resid @ resid)


def analyze(Y3):
    """Full crossed Gage R&R of a (p, o, r) array, SS by
    OLS model differencing, components by EMS."""
    p, o, r = Y3.shape
    y = Y3.ravel()                      # part, op, trial
    part_id = np.repeat(np.arange(p), o * r)
    op_id = np.tile(np.repeat(np.arange(o), r), p)
    cell_id = np.repeat(np.arange(p * o), r)

    def dummies(ids, n):
        X = np.zeros((len(ids), n))
        X[np.arange(len(ids)), ids] = 1.0
        return X

    X0 = np.ones((len(y), 1))
    Xp = dummies(part_id, p)
    Xo = dummies(op_id, o)
    Xpo_add = np.hstack([Xp, Xo])
    Xcell = dummies(cell_id, p * o)
    rss0 = ols_rss(X0, y)
    rss_p = ols_rss(Xp, y)
    rss_o = ols_rss(Xo, y)
    rss_add = ols_rss(Xpo_add, y)
    rss_cell = ols_rss(Xcell, y)

    ss = {"P": rss0 - rss_p, "O": rss0 - rss_o,
          "PO": rss_add - rss_cell, "E": rss_cell,
          "T": rss0}
    df = {"P": p - 1, "O": o - 1, "PO": (p - 1) * (o - 1),
          "E": p * o * (r - 1), "T": p * o * r - 1}
    ms = {k: ss[k] / df[k] for k in ("P", "O", "PO", "E")}
    F = {"P": ms["P"] / ms["PO"], "O": ms["O"] / ms["PO"],
         "PO": ms["PO"] / ms["E"]}
    pv = {"P": float(stats.f.sf(F["P"], df["P"], df["PO"])),
          "O": float(stats.f.sf(F["O"], df["O"], df["PO"])),
          "PO": float(stats.f.sf(F["PO"], df["PO"], df["E"]))}

    raw = {"EV": ms["E"],
           "OP": (ms["O"] - ms["PO"]) / (p * r),
           "PO": (ms["PO"] - ms["E"]) / r,
           "PV": (ms["P"] - ms["PO"]) / (o * r)}
    var = {"EV": raw["EV"], "OP": max(raw["OP"], 0.0),
           "PO": max(raw["PO"], 0.0),
           "PV": max(raw["PV"], 0.0)}
    var["AV"] = var["OP"] + var["PO"]
    var["GRR"] = var["EV"] + var["AV"]
    var["TV"] = var["GRR"] + var["PV"]
    sd = {k: float(np.sqrt(v)) for k, v in var.items()}
    pct_grr = 100 * sd["GRR"] / sd["TV"]
    pct_tol = 100 * 6 * sd["GRR"] / TOL_W
    ndc_raw = 1.41 * sd["PV"] / sd["GRR"]

    # pooled no-interaction variant
    ss_ep = ss["PO"] + ss["E"]
    df_ep = df["PO"] + df["E"]
    ms_ep = ss_ep / df_ep
    F_pool = {"P": ms["P"] / ms_ep, "O": ms["O"] / ms_ep}
    p_pool = {"P": float(stats.f.sf(F_pool["P"], df["P"],
                                    df_ep)),
              "O": float(stats.f.sf(F_pool["O"], df["O"],
                                    df_ep))}
    var_pool = {"EV": ms_ep,
                "AV": max((ms["O"] - ms_ep) / (p * r), 0.0),
                "PV": max((ms["P"] - ms_ep) / (o * r), 0.0)}
    var_pool["GRR"] = var_pool["EV"] + var_pool["AV"]
    var_pool["TV"] = var_pool["GRR"] + var_pool["PV"]
    sd_pool = {k: float(np.sqrt(v))
               for k, v in var_pool.items()}
    pct_grr_pool = 100 * sd_pool["GRR"] / sd_pool["TV"]
    pct_tol_pool = 100 * 6 * sd_pool["GRR"] / TOL_W
    ndc_raw_pool = 1.41 * sd_pool["PV"] / sd_pool["GRR"]

    def verdict(pct):
        return 1 if pct < 10 else (2 if pct <= 30 else 3)

    return {
        "p": p, "o": o, "r": r, "ss": ss, "df": df,
        "ms": ms, "F": F, "pv": pv, "raw": raw,
        "var": var, "sd": sd, "pct_grr": pct_grr,
        "pct_tol": pct_tol, "ndc_raw": ndc_raw,
        "ndc": int(np.floor(ndc_raw)),
        "ss_ep": ss_ep, "df_ep": df_ep, "ms_ep": ms_ep,
        "F_pool": F_pool, "p_pool": p_pool,
        "var_pool": var_pool, "sd_pool": sd_pool,
        "pct_grr_pool": pct_grr_pool,
        "pct_tol_pool": pct_tol_pool,
        "ndc_raw_pool": ndc_raw_pool,
        "ndc_pool": int(np.floor(ndc_raw_pool)),
        "verdict_study": verdict(pct_grr),
        "verdict_tol": verdict(pct_tol),
        "ndc_ok": float(np.floor(ndc_raw) >= 5),
        "pool_flag": float(pv["PO"] > 0.25),
    }


full = analyze(Y)
sub_r2 = analyze(Y[:, :, :2])
sub_o2 = analyze(Y[:, :2, :])

for name, a in (("full", full), ("r2", sub_r2),
                ("o2", sub_o2)):
    s = a["ss"]
    check(close(s["P"] + s["O"] + s["PO"] + s["E"], s["T"],
                1e-9),
          f"{name}: OLS SS decomposition does not close")

# headline pattern the designed data must show
check(full["pv"]["P"] < 0.05, "part effect not significant")
check(full["pv"]["O"] < 0.05,
      "operator effect not significant")
check(full["pv"]["PO"] > 0.25,
      "interaction not poolable at AIAG 0.25")
check(full["verdict_study"] == 2,
      "study verdict not conditional (10-30%)")
check(full["verdict_tol"] == 2,
      "tolerance verdict not conditional (10-30%)")
check(full["ndc"] >= 5, "ndc below 5")
check(abs(full["pct_grr"] - pct_gen) < 3.0,
      "observed %GRR far from generating-model value")
check(sub_r2["raw"]["PO"] < 0,
      "2-trial subset raw interaction not negative")
check(sub_r2["var"]["PO"] == 0.0,
      "2-trial subset interaction not truncated to zero")
check(abs(full["pct_grr_pool"] - full["pct_grr"]) < 1.0,
      "pooling moves %GRR by a full point or more")

# --- means -------------------------------------------------
grand_mean = float(Y.mean())
part_means = Y.mean(axis=(1, 2))
op_means = Y.mean(axis=(0, 2))
cell_means = Y.mean(axis=2).ravel()
op_range = float(op_means.max() - op_means.min())
part_range = float(part_means.max() - part_means.min())

COMP = ["EV", "OP", "PO", "AV", "GRR", "PV", "TV"]
comp_var = np.array([full["var"][k] for k in COMP])
comp_sd = np.array([full["sd"][k] for k in COMP])
pct_contrib = 100 * comp_var / full["var"]["TV"]
pct_study = 100 * comp_sd / full["sd"]["TV"]
six_sd = 6 * comp_sd
pct_tol_vec = 100 * six_sd / TOL_W
check(close(pct_contrib[4] + pct_contrib[5], 100.0, 1e-9),
      "%contribution GRR + PV != 100")
check(close(pct_study[6], 100.0, 1e-9),
      "%study TV != 100")

POOL = ["EV", "AV", "GRR", "PV", "TV"]
pool_var = np.array([full["var_pool"][k] for k in POOL])
pool_sd = np.array([full["sd_pool"][k] for k in POOL])
pool_pct_study = 100 * pool_sd / full["sd_pool"]["TV"]

# --- (4) Monte Carlo unbiasedness of the raw estimators ---
rng_mc = np.random.default_rng(20261225)
NSIM = 20000
sim = (rng_mc.normal(0.0, SD_GEN["part"], (NSIM, P, 1, 1))
       + rng_mc.normal(0.0, SD_GEN["op"], (NSIM, 1, O, 1))
       + rng_mc.normal(0.0, SD_GEN["po"], (NSIM, P, O, 1))
       + rng_mc.normal(0.0, SD_GEN["err"], (NSIM, P, O, R)))
gm = sim.mean(axis=(1, 2, 3), keepdims=True)
pm = sim.mean(axis=(2, 3), keepdims=True)
om = sim.mean(axis=(1, 3), keepdims=True)
cm = sim.mean(axis=3, keepdims=True)
ms_p = (O * R * ((pm - gm) ** 2).sum(axis=(1, 2, 3))
        / (P - 1))
ms_o = (P * R * ((om - gm) ** 2).sum(axis=(1, 2, 3))
        / (O - 1))
ms_po = (R * ((cm - pm - om + gm) ** 2).sum(axis=(1, 2, 3))
         / ((P - 1) * (O - 1)))
ms_e = ((sim - cm) ** 2).sum(axis=(1, 2, 3)) / (P * O * (R - 1))
raw_mc = {"EV": ms_e, "OP": (ms_o - ms_po) / (P * R),
          "PO": (ms_po - ms_e) / R,
          "PV": (ms_p - ms_po) / (O * R)}
true_var = {"EV": var_gen["err"], "OP": var_gen["op"],
            "PO": var_gen["po"], "PV": var_gen["part"]}
mc_stats = {}
for k in ("EV", "OP", "PO", "PV"):
    mean = float(raw_mc[k].mean())
    se = float(raw_mc[k].std(ddof=1) / np.sqrt(NSIM))
    mc_stats[k] = (mean, se)
    check(abs(mean - true_var[k]) < 4 * se,
          f"MC mean raw var {k} biased vs generating var")

# --- run the .m twice through mr.run_source ---------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
expected_len = (9 + 90 + 46 + 21 + 3 + 42 + 7 + 27 + 36)
check(len(v) == expected_len,
      f"printed {len(v)} values, expected {expected_len}")

pos = 0


def take(label, expected, tol=1e-7):
    global pos
    got = v[pos]
    pos += 1
    check(close(got, expected, tol),
          f"{label}: printed {got}, expected {expected}")


def take_row(label, vec, tol=1e-7):
    for k in range(len(vec)):
        take(f"{label}({k + 1})", vec[k], tol)


take("p", P)
take("o", O)
take("r", R)
take("N", P * O * R)
take("spec_lo", SPEC_LO)
take("spec_hi", SPEC_HI)
take("tol_width", TOL_W)
take("alpha", 0.05)
take("pool_alpha", 0.25)
take_row("Y", Y.ravel())
take("grand_mean", grand_mean)
take_row("part_means", part_means)
take_row("op_means", op_means)
take_row("cell_means", cell_means)
take("op_range", op_range)
take("part_range", part_range)
take_row("SS", [full["ss"][k] for k in ("P", "O", "PO", "E")])
take_row("df", [full["df"][k] for k in ("P", "O", "PO", "E")])
take_row("MS", [full["ms"][k] for k in ("P", "O", "PO", "E")])
take_row("F", [full["F"][k] for k in ("P", "O", "PO")])
take_row("p-values", [full["pv"][k] for k in ("P", "O", "PO")],
         tol=1e-6)
take("SS total", full["ss"]["T"])
take("df total", full["df"]["T"])
take("SS zero check", 0.0)
take("raw var OP", full["raw"]["OP"])
take("raw var PO", full["raw"]["PO"])
take("raw var PV", full["raw"]["PV"])
take_row("comp var", comp_var)
take_row("comp sd", comp_sd)
take_row("pct contribution", pct_contrib)
take_row("pct study", pct_study)
take_row("6 sd", six_sd)
take_row("pct tolerance", pct_tol_vec)
take("ndc raw", full["ndc_raw"])
take("ndc", full["ndc"])
take("verdict study", full["verdict_study"])
take("verdict tol", full["verdict_tol"])
take("ndc_ok", full["ndc_ok"])
take("pool_flag", full["pool_flag"])
take("sd AV / sd EV", full["sd"]["AV"] / full["sd"]["EV"])
take("pooled SS_E", full["ss_ep"])
take("pooled df_E", full["df_ep"])
take("pooled MS_E", full["ms_ep"])
take("pooled F_P", full["F_pool"]["P"])
take("pooled p_P", full["p_pool"]["P"], tol=1e-6)
take("pooled F_O", full["F_pool"]["O"])
take("pooled p_O", full["p_pool"]["O"], tol=1e-6)
take_row("pooled var", pool_var)
take_row("pooled sd", pool_sd)
take_row("pooled pct study", pool_pct_study)
take("pooled pct tol", full["pct_tol_pool"])
take("pooled ndc raw", full["ndc_raw_pool"])
take("pooled ndc", full["ndc_pool"])
take("pooled delta pct GRR",
     full["pct_grr_pool"] - full["pct_grr"])
take("pooled delta pct tol",
     full["pct_tol_pool"] - full["pct_tol"])


def take_subset(label, a):
    take(f"{label} p", a["p"])
    take(f"{label} o", a["o"])
    take(f"{label} r", a["r"])
    take(f"{label} MS_PO", a["ms"]["PO"])
    take(f"{label} MS_E", a["ms"]["E"])
    take(f"{label} F_PO", a["F"]["PO"])
    take(f"{label} p_PO", a["pv"]["PO"], tol=1e-6)
    take(f"{label} raw var PO", a["raw"]["PO"])
    take_row(f"{label} sd",
             [a["sd"][k] for k in POOL])
    take(f"{label} pct GRR", a["pct_grr"])
    take(f"{label} pct tol", a["pct_tol"])
    take(f"{label} ndc raw", a["ndc_raw"])
    take(f"{label} ndc", a["ndc"])
    take(f"{label} delta pct GRR",
         a["pct_grr"] - full["pct_grr"])


take_subset("trials-2", sub_r2)
take_subset("operators-2", sub_o2)
check(pos == len(v),
      f"consumed {pos} of {len(v)} printed values")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for label in failures:
        print("  FAIL:", label)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(data regenerated exactly from seed {SEED} and the "
      f"stated generating model; SS by design-matrix OLS "
      f"model differencing for the full study and both "
      f"subsets; scipy.stats F probabilities; EMS variance "
      f"components with zero truncation exercised on the "
      f"2-trial subset; seeded Monte Carlo unbiasedness "
      f"of the raw components from {NSIM} simulated "
      f"studies within 4 SE; two mr.run_source runs "
      f"identical).")
print(f"Generating model: sd part/op/po/err = "
      f"{SD_GEN['part']}/{SD_GEN['op']}/{SD_GEN['po']}/"
      f"{SD_GEN['err']} mm; theoretical %GRR {pct_gen:.2f}, "
      f"%tolerance {100 * 6 * grr_gen / TOL_W:.2f}, "
      f"ndc ratio {ndc_gen:.2f}.")
print(f"Grand mean {grand_mean:.6f} mm; operator means "
      f"{[round(float(x), 6) for x in op_means]} "
      f"(range {op_range:.6f}); part mean range "
      f"{part_range:.6f}.")
for k in ("P", "O", "PO", "E"):
    line = (f"  ANOVA {k}: SS {full['ss'][k]:.8f}, "
            f"df {full['df'][k]}, MS {full['ms'][k]:.8f}")
    if k in full["F"]:
        line += f", F {full['F'][k]:.4f}, p {full['pv'][k]:.4g}"
    print(line)
print(f"  SS total {full['ss']['T']:.8f} on "
      f"{full['df']['T']} df.")
for i, k in enumerate(COMP):
    print(f"  {k}: var {comp_var[i]:.6e}, sd "
          f"{comp_sd[i]:.6f} mm, %contribution "
          f"{pct_contrib[i]:.2f}, %study {pct_study[i]:.2f}, "
          f"6sd {six_sd[i]:.6f}, %tolerance "
          f"{pct_tol_vec[i]:.2f}.")
print(f"%GRR study {full['pct_grr']:.2f} (verdict "
      f"{full['verdict_study']}), %tolerance "
      f"{full['pct_tol']:.2f} (verdict "
      f"{full['verdict_tol']}), ndc raw "
      f"{full['ndc_raw']:.4f} -> {full['ndc']}, "
      f"AV/EV sd ratio "
      f"{full['sd']['AV'] / full['sd']['EV']:.4f}.")
print(f"Pooled (interaction p {full['pv']['PO']:.4f} > "
      f"0.25): MS_Epool {full['ms_ep']:.6e} on "
      f"{full['df_ep']} df, F_P {full['F_pool']['P']:.2f} "
      f"(p {full['p_pool']['P']:.4g}), F_O "
      f"{full['F_pool']['O']:.2f} "
      f"(p {full['p_pool']['O']:.4g}); sd EV/AV/GRR/PV/TV "
      f"{[round(float(x), 6) for x in pool_sd]}; %GRR "
      f"{full['pct_grr_pool']:.2f} "
      f"({full['pct_grr_pool'] - full['pct_grr']:+.4f}), "
      f"%tolerance {full['pct_tol_pool']:.2f} "
      f"({full['pct_tol_pool'] - full['pct_tol']:+.4f}), "
      f"ndc raw {full['ndc_raw_pool']:.4f} -> "
      f"{full['ndc_pool']}.")
for label, a in (("trials 1-2", sub_r2),
                 ("operators 1-2", sub_o2)):
    print(f"Sensitivity {label}: p {a['p']}, o {a['o']}, "
          f"r {a['r']}; MS_PO {a['ms']['PO']:.6e}, MS_E "
          f"{a['ms']['E']:.6e}, F_PO {a['F']['PO']:.4f}, "
          f"p_PO {a['pv']['PO']:.4f}, raw var PO "
          f"{a['raw']['PO']:.6e}; sd EV/AV/GRR/PV/TV "
          f"{[round(a['sd'][k], 6) for k in POOL]}; %GRR "
          f"{a['pct_grr']:.2f} "
          f"({a['pct_grr'] - full['pct_grr']:+.4f}), "
          f"%tolerance {a['pct_tol']:.2f}, ndc raw "
          f"{a['ndc_raw']:.4f} -> {a['ndc']}.")
print("MC raw-component means (true var, SE): " + "; ".join(
    f"{k} {mc_stats[k][0]:.4e} (true {true_var[k]:.4e}, "
    f"SE {mc_stats[k][1]:.2e})" for k in ("EV", "OP", "PO",
                                          "PV")) + ".")
