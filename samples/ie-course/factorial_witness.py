#!/usr/bin/env python3
"""Independent witness for factorial.m (replicated 2^4
full factorial design of experiments: Yates contrasts,
effects and interactions, ANOVA with F-tests against
pure error, Lenth and normal-plot significance, a
reduced coded regression model with lack-of-fit test,
steepest ascent, and a confirmation prediction).

Everything is recomputed independently from the
specification in the .m header; the design, responses
and factor levels are parsed out of factorial.m and
cross-checked against constants below.

Independent routes, deliberately different from the .m:
(1) Effects by brute-force sign-column contrasts built
    with itertools, and Yates's algorithm by a NumPy
    reshape formulation; the .m loops over an inclusion
    matrix and over Yates pairs by hand.
(2) The full 16-parameter model and the reduced
    7-parameter model fitted by ordinary least squares
    (numpy.linalg.lstsq) on all 32 runs: coefficients
    must be the effect halves, full-model residuals
    must reproduce pure error, and reduced-model
    residuals must split into pure error + lack of fit.
    Each effect SS is also recovered as the partial SS
    from dropping that term out of the full OLS fit.
(3) All F/t/normal probabilities and quantiles from
    scipy.stats (f.sf, t.ppf, norm.ppf); the .m uses
    fcdf/finv/tinv/norminv.
(4) Leverage of the confirmation point from the hat
    matrix diagonal construction via pinv, and a seeded
    Monte Carlo of the effect standard error under pure
    noise of sd sqrt(MSE).

The .m is run twice through mr.run_source; the two
printed streams must be identical and every printed
number is checked. Prints PASS n/n.
"""
import itertools
import os
import re
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = open(os.path.join(HERE, "factorial.m"),
           encoding="utf-8").read()
sys.path.insert(0, ROOT)

K, R = 4, 2
NCELLS, N = 16, 32
CENTRES = np.array([170., 3.0, 1.5, 40.])
HALVES = np.array([10., 1.0, 0.5, 10.])
# standard order, A varying fastest
X = np.array([[a, b, c, d]
              for d in (-1, 1) for c in (-1, 1)
              for b in (-1, 1) for a in (-1, 1)], float)
Y = np.array([
    [65.2, 66.6], [72.8, 71.1], [65.2, 65.0], [79.5, 78.8],
    [69.4, 66.9], [72.1, 70.4], [72.3, 71.5], [80.4, 81.3],
    [66.1, 65.1], [72.1, 73.0], [65.1, 64.5], [79.6, 78.5],
    [67.9, 69.0], [72.1, 71.4], [70.4, 71.9], [83.0, 81.9]])
TERMS = ["A", "B", "C", "D", "AB", "AC", "AD", "BC", "BD",
         "CD", "ABC", "ABD", "ACD", "BCD", "ABCD"]
YATES_ORDER = ["A", "B", "AB", "C", "AC", "BC", "ABC", "D",
               "AD", "BD", "ABD", "CD", "ACD", "BCD", "ABCD"]
SIG_TERMS = ["A", "B", "C", "AB", "AC", "BC"]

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
    vals = [float(v) for v in
            re.findall(r"-?[0-9]+(?:\.[0-9]+)?", body)]
    check(len(vals) == rows * cols, f"{name} size in .m")
    return np.array(vals).reshape(rows, cols)


def parse_row(name):
    body = re.search(rf"^{name} = \[([0-9. ]+)\];", SRC,
                     re.M).group(1)
    return np.array([float(v) for v in body.split()])


check(np.allclose(parse_matrix("X", 16, 4), X), "X in .m")
check(np.allclose(parse_matrix("Y", 16, 2), Y), "Y in .m")
check(np.allclose(parse_row("centres"), CENTRES),
      "centres in .m")
check(np.allclose(parse_row("halves"), HALVES),
      "halves in .m")

# --- design validity from first principles ---------------
check(set(np.unique(X)) == {-1.0, 1.0}, "X not two-level")
check(np.allclose(X.sum(axis=0), 0.0), "X columns unbalanced")
check(np.allclose(X.T @ X, NCELLS * np.eye(K)),
      "X columns not orthogonal")
check(len({tuple(row) for row in X}) == NCELLS,
      "design cells not distinct")

totals = Y.sum(axis=1)
cellmeans = Y.mean(axis=1)
grandmean = Y.mean()

# --- brute-force contrasts -------------------------------
def sign_col(term):
    col = np.ones(NCELLS)
    for ch in term:
        col = col * X[:, "ABCD".index(ch)]
    return col


signs = {t: sign_col(t) for t in TERMS}
# orthogonality of all 15 sign columns plus the intercept
S = np.column_stack([np.ones(NCELLS)] +
                    [signs[t] for t in TERMS])
check(np.allclose(S.T @ S, NCELLS * np.eye(16)),
      "sign columns not orthogonal")
contrasts = np.array([signs[t] @ totals for t in TERMS])
effects = contrasts / (R * 2 ** (K - 1))
ss_eff = contrasts ** 2 / (R * 2 ** K)

# Yates by reshape: each pass pairs neighbours
yv = totals.copy()
for _ in range(K):
    pairs = yv.reshape(-1, 2)
    yv = np.concatenate([pairs.sum(axis=1),
                         pairs[:, 1] - pairs[:, 0]])
check(close(yv[0], Y.sum()), "Yates grand total")
yates_expected = np.array([Y.sum()] +
                          [signs[t] @ totals
                           for t in YATES_ORDER])
check(np.allclose(yv, yates_expected),
      "Yates vector != brute-force contrasts in Yates order")

# --- sums of squares by brute force ----------------------
ss_pe = float(((Y - cellmeans[:, None]) ** 2).sum())
df_pe = NCELLS * (R - 1)
mse = ss_pe / df_pe
ss_tot = float(((Y - grandmean) ** 2).sum())
check(close(ss_eff.sum() + ss_pe, ss_tot, 1e-9),
      "SS decomposition does not close")

se_eff = np.sqrt(4 * mse / N)
t_stats = effects / se_eff
F_stats = ss_eff / mse
p_vals = stats.f.sf(F_stats, 1, df_pe)
check(np.allclose(p_vals,
                  2 * stats.t.sf(np.abs(t_stats), df_pe)),
      "F p-values != two-sided t p-values")
t_crit = stats.t.ppf(0.975, df_pe)
F_crit = stats.f.ppf(0.95, 1, df_pe)
check(close(F_crit, t_crit ** 2, 1e-9),
      "F critical != t critical squared")
sig = (p_vals < 0.05).astype(float)
sig_found = [t for t, s in zip(TERMS, sig) if s]
check(sig_found == SIG_TERMS,
      f"significant set {sig_found} != {SIG_TERMS}")
eff = dict(zip(TERMS, effects))
check(abs(eff["D"]) < se_eff, "D effect not negligible")
ci = {t: (eff[t] - t_crit * se_eff,
          eff[t] + t_crit * se_eff) for t in SIG_TERMS}
check(all(lo * hi > 0 for lo, hi in ci.values()),
      "a significant effect CI covers zero")

# --- OLS route: full and reduced models on 32 runs -------
y32 = Y.ravel()                      # cell-major, rep minor
X32 = np.repeat(X, R, axis=0)


def model_matrix(terms, Xd):
    cols = [np.ones(len(Xd))]
    for t in terms:
        col = np.ones(len(Xd))
        for ch in t:
            col = col * Xd[:, "ABCD".index(ch)]
        cols.append(col)
    return np.column_stack(cols)


Mfull = model_matrix(TERMS, X32)
coef_full, *_ = np.linalg.lstsq(Mfull, y32, rcond=None)
check(close(coef_full[0], grandmean, 1e-9),
      "OLS intercept != grand mean")
check(np.allclose(coef_full[1:], effects / 2, atol=1e-9),
      "OLS coefficients != effect halves")
resid_full = y32 - Mfull @ coef_full
check(close(float(resid_full @ resid_full), ss_pe, 1e-9),
      "full-model residual SS != pure error")
# partial SS of each term by dropping it from the full fit
for i, t in enumerate(TERMS):
    keep = [u for u in TERMS if u != t]
    Mk = model_matrix(keep, X32)
    ck, *_ = np.linalg.lstsq(Mk, y32, rcond=None)
    rk = y32 - Mk @ ck
    check(close(float(rk @ rk) - ss_pe, ss_eff[i], 1e-8),
          f"partial SS of {t} != contrast SS")

Mred = model_matrix(SIG_TERMS, X32)
coef_red, *_ = np.linalg.lstsq(Mred, y32, rcond=None)
check(np.allclose(coef_red,
                  [grandmean] + [eff[t] / 2
                                 for t in SIG_TERMS],
                  atol=1e-9),
      "reduced OLS coefficients != effect halves")
resid_red = y32 - Mred @ coef_red
ss_resid_red = float(resid_red @ resid_red)
ss_red = ss_tot - ss_resid_red
ss_lof = ss_resid_red - ss_pe
df_lof = len(TERMS) - len(SIG_TERMS)
ms_lof = ss_lof / df_lof
F_lof = ms_lof / mse
p_lof = float(stats.f.sf(F_lof, df_lof, df_pe))
check(close(ss_red,
            sum(ss_eff[TERMS.index(t)] for t in SIG_TERMS),
            1e-9),
      "reduced SS != sum of kept effect SS")
check(p_lof > 0.05, "lack of fit significant on this data")
r2 = ss_red / ss_tot
adj_r2 = 1 - (1 - r2) * (N - 1) / (N - 7)

# --- Lenth and normal plot --------------------------------
abs_eff = np.abs(effects)
med_abs = float(np.median(abs_eff))
s0 = 1.5 * med_abs
pse = 1.5 * float(np.median(abs_eff[abs_eff <= 2.5 * s0]))
df_lenth = len(TERMS) / 3
me_lenth = stats.t.ppf(0.975, df_lenth) * pse
gamma_lenth = (1 + 0.95 ** (1 / len(TERMS))) / 2
sme_lenth = stats.t.ppf(gamma_lenth, df_lenth) * pse
flag_me = (abs_eff > me_lenth).astype(float)
flag_sme = (abs_eff > sme_lenth).astype(float)
check([t for t, f in zip(TERMS, flag_me) if f] == SIG_TERMS,
      "Lenth ME flags != F-test significant set")
check(all(f == 1 for t, f in zip(TERMS, flag_sme)
          if t in ("A", "B", "AB")),
      "Lenth SME misses a dominant effect")
sorted_eff = np.sort(effects)
plot_p = (np.arange(1, 16) - 0.5) / 15
plot_z = stats.norm.ppf(plot_p)
check(np.allclose(plot_z, -plot_z[::-1]),
      "normal-plot z not antisymmetric")

# --- steepest ascent ---------------------------------------
beta_fo = effects[:4] / 2
unit_dir = beta_fo / np.linalg.norm(beta_fo)
step_coded = 0.5 * beta_fo / beta_fo[0]
check(close(step_coded[0], 0.5), "A step not 0.5 coded")
path = []
for s in range(1, 5):
    coded = s * step_coded
    natural = CENTRES + coded * HALVES
    yhat = grandmean + coded @ beta_fo
    path.append((s, coded, natural, yhat))
check(all(path[i][3] < path[i + 1][3] for i in range(3)),
      "steepest-ascent predictions not increasing")

# --- confirmation prediction -------------------------------
x0 = np.array([1., 1., 1., -1.])
z0 = model_matrix(SIG_TERMS, x0[None, :])[0]
yhat0 = float(z0 @ coef_red)
h0 = float(z0 @ np.linalg.pinv(Mred.T @ Mred) @ z0)
check(close(h0, 7 / N, 1e-9),
      "leverage != 7/N for an orthogonal corner")
se_mean = np.sqrt(mse * h0)
se_pred = np.sqrt(mse * (1 + h0))
ci0 = (yhat0 - t_crit * se_mean, yhat0 + t_crit * se_mean)
pi0 = (yhat0 - t_crit * se_pred, yhat0 + t_crit * se_pred)
corner = int(np.where((X == x0).all(axis=1))[0][0])
obs0 = float(cellmeans[corner])
# the observed cell mean carries its own replicate noise
# (SE sqrt(MSE/2)), so it is judged against the prediction
# interval, not the narrower mean CI
check(pi0[0] < obs0 < pi0[1],
      "observed corner mean outside the prediction interval")
check(pi0[0] < ci0[0] < ci0[1] < pi0[1],
      "prediction interval does not contain the CI")

# --- seeded Monte Carlo of the effect standard error ------
rng = np.random.default_rng(20261225)
NSIM = 40000
noise = rng.normal(0.0, np.sqrt(mse), (NSIM, N))
sign32 = np.repeat(signs["A"], R)
sim_eff = noise @ sign32 / (R * 2 ** (K - 1))
mc_sd = float(sim_eff.std(ddof=1))
mc_se = mc_sd / np.sqrt(2 * NSIM)
check(abs(mc_sd - se_eff) < 4 * mc_se,
      "Monte Carlo effect sd far from analytic SE")
check(abs(float(sim_eff.mean())) <
      4 * mc_sd / np.sqrt(NSIM),
      "Monte Carlo effect mean not centred at zero")

# --- run the .m twice through mr.run_source ---------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
expected_len = (4 + 4 + 4 + 64 + 32 + 16 + 16 + 1 + 16 + 15
                + 1 + 15 + 15 + 15 + 15 + 7 + 2 + 15 + 12
                + 6 + 15 + 15 + 45 + 7 + 9 + 12 + 40 + 14)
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


take("k", K)
take("r", R)
take("ncells", NCELLS)
take("N", N)
take_row("centres", CENTRES)
take_row("halves", HALVES)
take_matrix("X", X)
take_matrix("Y", Y)
take_row("totals", totals)
take_row("cellmeans", cellmeans)
take("grandmean", grandmean)
take_row("yates", yates_expected)
take_row("effects", effects)
take("se_eff", se_eff)
take_row("t_stats", t_stats)
take_row("ss_eff", ss_eff)
take_row("F_stats", F_stats)
take_row("p_vals", p_vals, tol=1e-6)
take("ss_pe", ss_pe)
take("df_pe", df_pe)
take("mse", mse)
take("ss_tot", ss_tot)
take("df_tot", N - 1)
take("ss_all", ss_eff.sum())
take("ss check", 0.0)
take("t_crit", t_crit)
take("F_crit", F_crit)
take_row("sig flags", sig)
for t in SIG_TERMS:
    take(f"CI lo {t}", ci[t][0])
    take(f"CI hi {t}", ci[t][1])
take("median |effect|", med_abs)
take("s0", s0)
take("PSE", pse)
take("df lenth", df_lenth)
take("ME", me_lenth)
take("SME", sme_lenth)
take_row("flag ME", flag_me)
take_row("flag SME", flag_sme)
take_row("sorted effects", sorted_eff)
take_row("plot p", plot_p)
take_row("plot z", plot_z)
take_row("coef reduced", coef_red)
take("ss_red", ss_red)
take("R2", r2)
take("adj R2", adj_r2)
take("residual sd", np.sqrt(mse))
take("ss_lof", ss_lof)
take("df_lof", df_lof)
take("ms_lof", ms_lof)
take("F_lof", F_lof)
take("p_lof", p_lof, tol=1e-6)
take_row("beta_fo", beta_fo)
take_row("unit_dir", unit_dir)
take_row("step_coded", step_coded)
for (s, coded, natural, yhat) in path:
    take(f"step {s}", s)
    take_row(f"coded step {s}", coded)
    take_row(f"natural step {s}", natural)
    take(f"yhat step {s}", yhat)
take_row("x0", x0)
take("yhat0", yhat0)
take("h0", h0)
take("se_mean", se_mean)
take("CI0 lo", ci0[0])
take("CI0 hi", ci0[1])
take("se_pred", se_pred)
take("PI0 lo", pi0[0])
take("PI0 hi", pi0[1])
take("obs0", obs0)
take("obs0 - yhat0", obs0 - yhat0)
check(pos == len(v),
      f"consumed {pos} of {len(v)} printed values")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for label in failures:
        print("  FAIL:", label)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(parameters parsed from factorial.m; brute-force "
      f"contrasts and reshape Yates; full and reduced OLS "
      f"on 32 runs with partial-SS recovery of every "
      f"effect SS; scipy.stats F/t/normal probabilities; "
      f"Lenth and normal-plot data; seeded Monte Carlo "
      f"effect SE from {NSIM} noise draws within 4 SE; "
      f"two mr.run_source runs identical).")
print("Effects: " + ", ".join(
    f"{t} {eff[t]:+.3f}" for t in TERMS) + ".")
print(f"SE(effect) {se_eff:.4f} on {df_pe} df; significant "
      f"at 0.05: {', '.join(sig_found)}; D {eff['D']:+.3f} "
      f"(p {p_vals[3]:.3f}).")
for t in SIG_TERMS:
    i = TERMS.index(t)
    print(f"  {t}: effect {eff[t]:+.3f}, SS {ss_eff[i]:.2f}, "
          f"F {F_stats[i]:.2f}, p {p_vals[i]:.3g}, "
          f"95% CI [{ci[t][0]:.3f}, {ci[t][1]:.3f}].")
print(f"ANOVA: SS total {ss_tot:.2f} (31 df), SS effects "
      f"{ss_eff.sum():.2f} (15 df), SS pure error {ss_pe:.2f} "
      f"(16 df), MSE {mse:.4f}, residual sd {np.sqrt(mse):.4f}.")
print(f"Lenth: median|effect| {med_abs:.4f}, s0 {s0:.4f}, "
      f"PSE {pse:.4f}, ME {me_lenth:.4f}, SME {sme_lenth:.4f}; "
      f"ME flags match the F-test set.")
print(f"Reduced model y = {coef_red[0]:.3f} " + " ".join(
    f"{coef_red[i + 1]:+.3f}{t}"
    for i, t in enumerate(SIG_TERMS)) +
    f"; R2 {r2:.4f}, adj R2 {adj_r2:.4f}; lack of fit "
    f"SS {ss_lof:.3f} on {df_lof} df, F {F_lof:.3f}, "
    f"p {p_lof:.3f}.")
print(f"Steepest ascent step (coded): "
      f"[{', '.join(f'{u:+.4f}' for u in step_coded)}]; "
      f"step-4 natural point "
      f"[{', '.join(f'{u:.2f}' for u in path[3][2])}], "
      f"first-order prediction {path[3][3]:.2f}.")
print(f"Confirmation at A+B+C+D-: prediction {yhat0:.3f}, "
      f"h {h0:.4f}, 95% CI [{ci0[0]:.3f}, {ci0[1]:.3f}], "
      f"95% PI [{pi0[0]:.3f}, {pi0[1]:.3f}], observed cell "
      f"mean {obs0:.2f}.")
print(f"MC effect sd {mc_sd:.4f} (SE {mc_se:.4f}) vs "
      f"analytic {se_eff:.4f}.")
