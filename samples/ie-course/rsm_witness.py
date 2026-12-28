#!/usr/bin/env python3
"""Independent witness for rsm.m (response surface
methodology: two-factor rotatable central composite
design, first-order model and steepest ascent from the
factorial portion, curvature test, full quadratic fit,
ANOVA with pure-error / lack-of-fit split, canonical
analysis, rotatability of the prediction variance, and
confirmation runs at the predicted optimum).

Everything is recomputed independently from the
specification in the .m header; the yields, centres,
half-ranges and confirmation runs are parsed out of
rsm.m and cross-checked against constants below.

Independent routes, deliberately different from the .m:
(1) The design is rebuilt from the CCD definition
    (factorial corners, axial points at the rotatable
    alpha = 4**(1/4), five centres) and its moments
    checked from first principles: column sums, the
    rotatability moment conditions sum x1^4 =
    3 sum x1^2 x2^2 and sum x1^2 = sum x2^2, and
    equal prediction variance on the unit circle.
(2) Both least-squares fits (first-order on 9 runs,
    quadratic on 13) by numpy.linalg.lstsq; the .m
    forms inv(X'X) X' y explicitly. Coefficient
    covariance from pinv, probabilities from
    scipy.stats (f.sf, t.ppf); the .m uses fcdf/tinv.
(3) Canonical analysis by numpy.linalg.eigh on the
    symmetric B and by solving the linear system
    2 B xs = -b with numpy.linalg.solve; the .m uses
    the closed-form 2x2 eigenvalues, hand-built
    eigenvectors and inv(B). The canonical form is
    verified by evaluating the fitted surface along
    both canonical axes.
(4) Ground truth, known to the witness only: the data
    were built from y_true(x) = 80 + 6 x1 + 4 x2
    - 5 x1^2 + 2 x1 x2 - 4 x2^2 plus noise of a few
    tenths. Its stationary point, optimum value and
    eigenvalues are closed-form; the witness checks
    that the fitted stationary point is near the true
    one, that the true response at the fitted optimum
    loses only a stated small fraction of the true
    optimum, and that every observed yield (design and
    confirmation) is the true surface plus noise under
    0.4 yield points. A brute-force grid maximisation
    of y_true over the design disc confirms the
    closed-form optimum independently.
(5) A seeded Monte Carlo: refitting the quadratic to
    20000 noise realisations of sd sqrt(MS_res) around
    the fitted values; the simulated stationary points
    must centre on the fitted one and stay maxima.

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
SRC = open(os.path.join(HERE, "rsm.m"), encoding="utf-8").read()
sys.path.insert(0, ROOT)

K, NF, NA, NC, N = 2, 4, 4, 5, 13
ALPHA = 4 ** 0.25
CENTRES = np.array([170., 3.0])
HALVES = np.array([10., 1.0])
Y = np.array([63.31, 70.76, 67.18, 82.63,
              61.73, 78.34, 66.61, 77.57,
              80.12, 79.72, 80.05, 80.19, 79.92])
YCONF = np.array([83.37, 83.72, 83.53])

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
def parse_vec(name, n):
    body = re.search(rf"^{name} = \[(.*?)\];", SRC,
                     re.M | re.S).group(1)
    vals = [float(v) for v in
            re.findall(r"-?[0-9]+(?:\.[0-9]+)?", body)]
    check(len(vals) == n, f"{name} size in .m")
    return np.array(vals)


check(np.allclose(parse_vec("y", N), Y), "y in .m")
check(np.allclose(parse_vec("centres", 2), CENTRES),
      "centres in .m")
check(np.allclose(parse_vec("halves", 2), HALVES),
      "halves in .m")
check(np.allclose(parse_vec("yconf", 3), YCONF),
      "yconf in .m")

# --- design rebuilt from the CCD definition --------------
Xd = np.array([(-1, -1), (1, -1), (-1, 1), (1, 1),
               (-ALPHA, 0), (ALPHA, 0),
               (0, -ALPHA), (0, ALPHA)] + [(0, 0)] * NC,
              float)
check(len(Xd) == N, "design size")
check(close(ALPHA, np.sqrt(2), 1e-12),
      "rotatable alpha != sqrt(2) for k=2")
check(np.allclose(Xd.sum(axis=0), 0.0), "design not centred")
# rotatability moment conditions for a second-order design
s2 = (Xd ** 2).sum(axis=0)
s4 = (Xd ** 4).sum(axis=0)
s22 = float((Xd[:, 0] ** 2 * Xd[:, 1] ** 2).sum())
check(close(s2[0], s2[1], 1e-12), "sum x1^2 != sum x2^2")
check(close(s4[0], s4[1], 1e-12), "sum x1^4 != sum x2^4")
check(close(s4[0], 3 * s22, 1e-12),
      "rotatability moment sum x^4 != 3 sum x1^2 x2^2")
check(close(np.max(np.linalg.norm(Xd, axis=1)), ALPHA, 1e-12),
      "axial radius != alpha")
natural = CENTRES + Xd * HALVES

# --- ground truth (witness only) --------------------------
def y_true(x):
    x = np.asarray(x, float)
    return (80 + 6 * x[..., 0] + 4 * x[..., 1]
            - 5 * x[..., 0] ** 2 + 2 * x[..., 0] * x[..., 1]
            - 4 * x[..., 1] ** 2)


B_TRUE = np.array([[-5., 1.], [1., -4.]])
b_true = np.array([6., 4.])
xs_true = -0.5 * np.linalg.solve(B_TRUE, b_true)
check(np.allclose(xs_true, [28 / 38, 26 / 38]),
      "true stationary point != (28/38, 26/38)")
y_opt_true = float(y_true(xs_true))
check(close(y_opt_true, 80 + 0.5 * b_true @ xs_true, 1e-12),
      "true optimum != b0 + b'xs/2")
eig_true = np.linalg.eigvalsh(B_TRUE)
check(np.allclose(eig_true,
                  [(-9 - np.sqrt(5)) / 2, (-9 + np.sqrt(5)) / 2]),
      "true eigenvalues != (-9 -+ sqrt(5))/2")
check(bool((eig_true < 0).all()), "true surface not concave")
# brute-force grid maximum over the design disc
g = np.linspace(-ALPHA, ALPHA, 801)
G1, G2 = np.meshgrid(g, g)
vals = np.where(G1 ** 2 + G2 ** 2 <= ALPHA ** 2,
                y_true(np.stack([G1, G2], -1)), -np.inf)
ij = np.unravel_index(np.argmax(vals), vals.shape)
grid_xs = np.array([g[ij[1]], g[ij[0]]])
check(np.linalg.norm(grid_xs - xs_true) < 0.01,
      "grid maximum far from closed-form stationary point")
check(abs(float(vals.max()) - y_opt_true) < 0.01,
      "grid maximum value far from closed-form optimum")
noise = Y - y_true(Xd)
check(bool((np.abs(noise) < 0.4).all()),
      "a design yield is not truth + small noise")

# --- phase 1: first-order fit and steepest ascent ---------
fo_idx = [0, 1, 2, 3, 8, 9, 10, 11, 12]
Xfo = np.column_stack([np.ones(9), Xd[fo_idx]])
coef_fo, *_ = np.linalg.lstsq(Xfo, Y[fo_idx], rcond=None)
grad_fo = coef_fo[1:3]
unit_dir = grad_fo / np.linalg.norm(grad_fo)
step_coded = np.array([0.5, 0.5 * grad_fo[1] / grad_fo[0]])
path = []
for s in range(1, 4):
    coded = s * step_coded
    path.append((s, coded, CENTRES + coded * HALVES,
                 coef_fo[0] + coded @ grad_fo))
check(all(path[i][3] < path[i + 1][3] for i in range(2)),
      "steepest-ascent predictions not increasing")
# the ascent direction must point roughly at the true optimum
cosang = float(unit_dir @ (xs_true / np.linalg.norm(xs_true)))
check(cosang > 0.98,
      "steepest-ascent direction far from true optimum")

yF, yC = Y[:4].mean(), Y[8:].mean()
ss_curv = (NF * NC / (NF + NC)) * (yF - yC) ** 2
ss_pe = float(((Y[8:] - yC) ** 2).sum())
df_pe = NC - 1
ms_pe = ss_pe / df_pe
F_curv = ss_curv / ms_pe
p_curv = float(stats.f.sf(F_curv, 1, df_pe))
check(p_curv < 0.05, "curvature not significant on this data")
check(yC > yF, "centre mean not above factorial mean")

# --- phase 2: full quadratic ------------------------------
def model_rows(P):
    P = np.atleast_2d(np.asarray(P, float))
    return np.column_stack([np.ones(len(P)), P[:, 0], P[:, 1],
                            P[:, 0] * P[:, 1], P[:, 0] ** 2,
                            P[:, 1] ** 2])


X = model_rows(Xd)
coef, *_ = np.linalg.lstsq(X, Y, rcond=None)
fitted = X @ coef
resid = Y - fitted
ss_res = float(resid @ resid)
df_res = N - 6
ms_res = ss_res / df_res
XtX_inv = np.linalg.pinv(X.T @ X)
se_coef = np.sqrt(ms_res * np.diag(XtX_inv))
t_stats = coef / se_coef
p_vals = 2 * stats.t.sf(np.abs(t_stats), df_res)
check(bool((p_vals < 0.05).all()),
      "a quadratic coefficient is not significant")
# fitted coefficients near the ground-truth ones
coef_true = np.array([80., 6., 4., 2., -5., -4.])
check(bool((np.abs(coef - coef_true) < 4 * se_coef).all()),
      "a fitted coefficient is >4 SE from the truth")

ss_tot = float(((Y - Y.mean()) ** 2).sum())
ss_reg = ss_tot - ss_res
df_reg = 5
ms_reg = ss_reg / df_reg
F_reg = ms_reg / ms_res
p_reg = float(stats.f.sf(F_reg, df_reg, df_res))
r2 = ss_reg / ss_tot
adj_r2 = 1 - (1 - r2) * (N - 1) / df_res
ss_lof = ss_res - ss_pe
df_lof = df_res - df_pe
ms_lof = ss_lof / df_lof
F_lof = ms_lof / ms_pe
p_lof = float(stats.f.sf(F_lof, df_lof, df_pe))
check(p_lof > 0.05, "lack of fit significant on this data")
check(close(ss_reg + ss_pe + ss_lof, ss_tot, 1e-9),
      "SS decomposition does not close")

# --- canonical analysis ------------------------------------
bvec = coef[1:3]
B = np.array([[coef[4], coef[3] / 2], [coef[3] / 2, coef[5]]])
xs = np.linalg.solve(2 * B, -bvec)
xs_natural = CENTRES + xs * HALVES
yhat_s = float(coef[0] + 0.5 * bvec @ xs)
radius_xs = float(np.linalg.norm(xs))
lam, V = np.linalg.eigh(B)          # ascending
lam1, lam2 = float(lam[1]), float(lam[0])
v1, v2 = V[:, 1], V[:, 0]
# sign convention of the .m: first component positive
if v1[0] < 0:
    v1 = -v1
if v2[0] < 0:
    v2 = -v2
check(lam1 < 0 and lam2 < 0,
      "fitted stationary point is not a maximum")
check(radius_xs < ALPHA,
      "stationary point outside the design region")
check(close(float(v1 @ v2), 0.0, 1e-12),
      "canonical axes not orthogonal")
check(np.allclose(B @ v1, lam1 * v1), "v1 not an eigenvector")
check(np.allclose(B @ v2, lam2 * v2), "v2 not an eigenvector")
grad_xs = bvec + 2 * B @ xs
check(np.linalg.norm(grad_xs) < 1e-9,
      "gradient at xs not zero")
# canonical form: surface along each axis falls at rate |lam|
for v, l in ((v1, lam1), (v2, lam2)):
    for w in (0.3, -0.7):
        got = float((model_rows(xs + w * v) @ coef)[0])
        check(close(got, yhat_s + l * w ** 2, 1e-9),
              "canonical form does not reproduce the surface")
# fitted optimum against the ground truth
dist_xs = float(np.linalg.norm(xs - xs_true))
y_true_at_xs = float(y_true(xs))
gap_pct = 100 * (y_opt_true - y_true_at_xs) / y_opt_true
check(dist_xs < 0.05,
      "fitted stationary point far from the true one")
check(gap_pct < 0.05,
      "true response at fitted optimum loses >0.05%")
check(abs(yhat_s - y_true_at_xs) < 0.5,
      "predicted optimum far from true response there")

# --- rotatability ------------------------------------------
c45 = np.sqrt(2) / 2
probe = np.array([(1, 0), (0, 1), (c45, c45), (c45, -c45),
                  (0, 0), tuple(xs)], float)
Zp = model_rows(probe)
h_probe = np.einsum("ij,jk,ik->i", Zp, XtX_inv, Zp)
check(bool((np.abs(h_probe[:4] - h_probe[0]) < 1e-9).all()),
      "prediction variance not constant on the unit circle")
# and at another radius, eight directions
ang = np.arange(8) * np.pi / 4
ring = 1.2 * np.column_stack([np.cos(ang), np.sin(ang)])
Zr = model_rows(ring)
h_ring = np.einsum("ij,jk,ik->i", Zr, XtX_inv, Zr)
check(bool((np.abs(h_ring - h_ring[0]) < 1e-9).all()),
      "prediction variance not constant at radius 1.2")
h_xs = float(h_probe[5])

# --- confirmation ------------------------------------------
conf_mean = float(YCONF.mean())
conf_sd = float(YCONF.std(ddof=1))
check(bool((np.abs(YCONF - y_true_at_xs) < 0.4).all()),
      "a confirmation yield is not truth + small noise")
t_crit = float(stats.t.ppf(0.975, df_res))
se_mean = np.sqrt(ms_res * h_xs)
se_pred = np.sqrt(ms_res * (1 + h_xs))
ci = (yhat_s - t_crit * se_mean, yhat_s + t_crit * se_mean)
pi = (yhat_s - t_crit * se_pred, yhat_s + t_crit * se_pred)
check(pi[0] < conf_mean < pi[1],
      "confirmation mean outside the prediction interval")
check(bool(((YCONF > pi[0]) & (YCONF < pi[1])).all()),
      "a confirmation run outside the prediction interval")
check(pi[0] < ci[0] < ci[1] < pi[1],
      "prediction interval does not contain the CI")

# --- seeded Monte Carlo of the stationary point -----------
rng = np.random.default_rng(20261225)
NSIM = 20000
pinvX = np.linalg.pinv(X)
sim_coef = (pinvX @ (fitted[None, :]
                     + rng.normal(0, np.sqrt(ms_res),
                                  (NSIM, N))).T).T
sb = sim_coef[:, 1:3]
sB11, sB12, sB22 = (sim_coef[:, 4], sim_coef[:, 3] / 2,
                    sim_coef[:, 5])
det = sB11 * sB22 - sB12 ** 2
# xs = -0.5 B^-1 b, 2x2 inverse in closed form
sim_xs = -0.5 * np.column_stack([
    (sB22 * sb[:, 0] - sB12 * sb[:, 1]) / det,
    (-sB12 * sb[:, 0] + sB11 * sb[:, 1]) / det])
mc_mean = sim_xs.mean(axis=0)
mc_sd = sim_xs.std(axis=0, ddof=1)
check(bool((np.abs(mc_mean - xs)
            < 4 * mc_sd / np.sqrt(NSIM) + 0.01).all()),
      "Monte Carlo stationary points not centred on xs")
frac_max = float(((sB11 < 0) & (det > 0)).mean())
check(frac_max > 0.999,
      "simulated surfaces are not (almost) always maxima")

# --- run the .m twice through mr.run_source ---------------
import mr  # noqa: E402

outs = []
for _ in range(2):
    interp = mr.run_source(SRC)
    outs.append([float(v) for v in interp.output])
check(outs[0] == outs[1], "two mr.run_source runs differ")
v = outs[0]
expected_len = (6 + 2 + 2 + 26 + 13 + 26 + 3 + 2 + 2 + 18
                + 9 + 24 + 13 + 13 + 13 + 5 + 19 + 6 + 13)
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
take("nf", NF)
take("na", NA)
take("nc", NC)
take("N", N)
take("alpha", ALPHA)
take_row("centres", CENTRES)
take_row("halves", HALVES)
take_matrix("Xd", Xd)
take_row("y", Y)
take_matrix("natural", natural)
take_row("coef_fo", coef_fo)
take_row("unit_dir", unit_dir)
take_row("step_coded", step_coded)
for (s, coded, nat, yhat) in path:
    take(f"step {s}", s)
    take_row(f"coded step {s}", coded)
    take_row(f"natural step {s}", nat)
    take(f"yhat step {s}", yhat)
take("yF", yF)
take("yC", yC)
take("yF-yC", yF - yC)
take("ss_curv", ss_curv)
take("ss_pe", ss_pe)
take("df_pe", df_pe)
take("ms_pe", ms_pe)
take("F_curv", F_curv)
take("p_curv", p_curv, tol=1e-6)
take_row("coef", coef)
take_row("se_coef", se_coef)
take_row("t_stats", t_stats)
take_row("p_vals", p_vals, tol=1e-6)
take_row("fitted", fitted)
take_row("resid", resid)
take("ss_tot", ss_tot)
take("df_tot", N - 1)
take("ss_reg", ss_reg)
take("df_reg", df_reg)
take("ms_reg", ms_reg)
take("ss_res", ss_res)
take("df_res", df_res)
take("ms_res", ms_res)
take("F_reg", F_reg)
take("p_reg", p_reg, tol=1e-6)
take("R2", r2)
take("adj R2", adj_r2)
take("residual sd", np.sqrt(ms_res))
take("ss_lof", ss_lof)
take("df_lof", df_lof)
take("ms_lof", ms_lof)
take("F_lof", F_lof)
take("p_lof", p_lof, tol=1e-6)
take_matrix("B", B)
take_row("xs", xs)
take_row("xs_natural", xs_natural)
take("yhat_s", yhat_s)
take("radius_xs", radius_xs)
take("lam1", lam1)
take("lam2", lam2)
take_row("v1", v1)
take_row("v2", v2)
take("v1.v2", float(v1 @ v2))
take_row("grad_xs", grad_xs)
take_row("h radius-1", h_probe[:4])
take("h centre", h_probe[4])
take("h xs", h_xs)
take_row("yconf", YCONF)
take("conf mean", conf_mean)
take("conf sd", conf_sd)
take("conf mean - yhat_s", conf_mean - yhat_s)
take("se_mean", se_mean)
take("CI lo", ci[0])
take("CI hi", ci[1])
take("se_pred", se_pred)
take("PI lo", pi[0])
take("PI hi", pi[1])
take("t_crit", t_crit)
check(pos == len(v),
      f"consumed {pos} of {len(v)} printed values")

if failures:
    print(f"FAIL {checks - len(failures)}/{checks}")
    for label in failures:
        print("  FAIL:", label)
    sys.exit(1)

print(f"PASS {checks}/{checks}: every printed value checked "
      f"(parameters parsed from rsm.m; design rebuilt from "
      f"the CCD definition with rotatability moments; "
      f"lstsq fits and scipy.stats probabilities; eigh "
      f"canonical analysis with canonical-form evaluation; "
      f"closed-form ground truth plus 801x801 grid maximum; "
      f"seeded Monte Carlo stationary points from {NSIM} "
      f"refits; two mr.run_source runs identical).")
print(f"Design: alpha {ALPHA:.5f}, N {N} "
      f"({NF} factorial + {NA} axial + {NC} centre); "
      f"h on unit circle {h_probe[0]:.5f} in all four "
      f"directions, h centre {h_probe[4]:.4f}.")
print(f"Phase 1: FO coef [{coef_fo[0]:.3f}, {coef_fo[1]:+.3f}, "
      f"{coef_fo[2]:+.3f}], unit direction "
      f"[{unit_dir[0]:+.4f}, {unit_dir[1]:+.4f}], step "
      f"[{step_coded[0]:+.4f}, {step_coded[1]:+.4f}]; "
      f"curvature yF {yF:.2f} vs yC {yC:.2f}, "
      f"F {F_curv:.1f}, p {p_curv:.3g}.")
print(f"Quadratic: y = {coef[0]:.3f} {coef[1]:+.3f}x1 "
      f"{coef[2]:+.3f}x2 {coef[3]:+.3f}x1x2 "
      f"{coef[4]:+.3f}x1^2 {coef[5]:+.3f}x2^2; "
      f"R2 {r2:.6f}, adj R2 {adj_r2:.6f}, residual sd "
      f"{np.sqrt(ms_res):.4f} on {df_res} df; lack of fit "
      f"F {F_lof:.3f}, p {p_lof:.3f}.")
print(f"Canonical: xs = ({xs[0]:+.4f}, {xs[1]:+.4f}) coded, "
      f"({xs_natural[0]:.2f} C, {xs_natural[1]:.3f} bar), "
      f"radius {radius_xs:.4f} < alpha {ALPHA:.4f}; "
      f"yhat_s {yhat_s:.3f}; eigenvalues {lam1:.4f}, "
      f"{lam2:.4f} (both negative: maximum); axes "
      f"v1 [{v1[0]:+.4f}, {v1[1]:+.4f}], "
      f"v2 [{v2[0]:+.4f}, {v2[1]:+.4f}].")
print(f"Ground truth: xs_true = ({xs_true[0]:+.4f}, "
      f"{xs_true[1]:+.4f}), true optimum {y_opt_true:.3f}; "
      f"fitted xs is {dist_xs:.4f} coded units away, true "
      f"response there {y_true_at_xs:.3f}, gap "
      f"{gap_pct:.4f}% of the true optimum.")
print(f"Confirmation: runs {list(YCONF)}, mean "
      f"{conf_mean:.3f} (sd {conf_sd:.3f}), prediction "
      f"{yhat_s:.3f}, 95% CI [{ci[0]:.3f}, {ci[1]:.3f}], "
      f"95% PI [{pi[0]:.3f}, {pi[1]:.3f}].")
print(f"MC stationary point mean "
      f"[{mc_mean[0]:+.4f}, {mc_mean[1]:+.4f}], sd "
      f"[{mc_sd[0]:.4f}, {mc_sd[1]:.4f}], fraction maxima "
      f"{frac_max:.4f}.")
