% Response surface methodology: a two-factor central
% composite design (CCD), first-order model and
% steepest ascent from the factorial portion, a
% curvature test, the full quadratic fit, ANOVA with
% pure-error / lack-of-fit split, canonical analysis
% of the fitted surface (stationary point, eigenvalues
% and canonical axes), a rotatability check on the
% prediction variance, and confirmation runs at the
% predicted optimum.
%
% Instance (stated assumptions of the exercise, not
% measurements of a real plant). Response: batch yield
% in percent. Two factors, coded
% x = (natural - centre) / half-range:
%   x1 temperature  centre 170, half-range 10 (160/180 C
%      at the factorial levels)
%   x2 pressure     centre 3.0, half-range 1.0 (2/4 bar
%      at the factorial levels)
% The design is the rotatable CCD for k = 2: the 2^2
% factorial points (+-1, +-1), the 2k = 4 axial points
% (+-alpha, 0), (0, +-alpha) with the rotatable
% alpha = (2^k)^(1/4) = 4^(1/4) = sqrt(2) = 1.41421,
% and nc = 5 centre points, N = 13 runs. The centre
% replicates give pure error on 4 df. The yields y
% below were built for this exercise from a concave
% quadratic surface whose maximum lies inside the
% design region, plus noise of a few tenths of a yield
% point; the analysis must recover that pattern from
% the numbers alone. Run order in the vectors is
% factorial (standard order), axial, centre.
%
% Phase 1. The first-order model y = b0 + b1 x1 + b2 x2
% is fitted by least squares to the 4 factorial and 5
% centre runs. Its gradient (b1, b2) gives the
% steepest-ascent direction; the path steps 0.5 coded
% in x1 (5 C) per step and x2 in proportion b2/b1,
% three steps from the centre, with the first-order
% prediction at each step. Curvature is tested by
% comparing the factorial mean yF with the centre mean
% yC: SS_curv = (nf*nc/(nf+nc)) (yF - yC)^2 on 1 df,
% F against the centre pure error. Strong curvature
% says the plane is not enough and the quadratic phase
% is needed -- which is why the axial points exist.
%
% Phase 2. The full quadratic
%   y = b0 + b1 x1 + b2 x2 + b12 x1 x2
%       + b11 x1^2 + b22 x2^2
% is fitted to all 13 runs by least squares
% (coef = inv(X'X) X' y). Printed are the coefficients
% with standard errors from MS_residual * diag(inv(X'X)),
% t statistics on N - 6 = 7 df and two-sided p-values
% through the F route p = 1 - fcdf(t^2, 1, 7), fitted
% values and residuals, the ANOVA decomposition
% (regression 5 df, residual 7 df), R^2 and adjusted
% R^2, and the residual split into pure error (centre
% replicates, 4 df) and lack of fit (3 df) with its F
% test. Alpha is 0.05 throughout.
%
% Canonical analysis. With b = (b1, b2) and the
% symmetric matrix B = [b11, b12/2; b12/2, b22], the
% stationary point is xs = -0.5 inv(B) b and the
% predicted response there is yhat_s = b0 + 0.5 b' xs.
% The eigenvalues of the 2x2 B come from the closed
% form lam = (tr(B) +- sqrt((b11-b22)^2 + b12^2)) / 2,
% lam1 the larger; the eigenvector for lam is
% (b12/2, lam - b11) normalised. Both eigenvalues
% negative means xs is a maximum and the canonical
% form is yhat = yhat_s + lam1 w1^2 + lam2 w2^2 in the
% rotated coordinates w along the eigenvectors: the
% surface falls away from xs at rate |lam| along each
% canonical axis. The radius |xs| is compared with
% alpha: inside the design region the optimum is an
% interpolation, not an extrapolation. The gradient
% b + 2 B xs is printed as a zero check.
%
% Rotatability. For a rotatable design the prediction
% variance factor h(x) = z' inv(X'X) z (z the model
% row) depends only on the radius |x|. Printed are h
% at four radius-1 points -- (1,0), (0,1),
% (sqrt(2)/2, sqrt(2)/2), (sqrt(2)/2, -sqrt(2)/2) --
% which must agree, plus h at the centre and at xs.
%
% Confirmation. Three fresh runs at the predicted
% optimum xs gave the yields yconf below (stated
% exercise data). Printed are their mean and sd, mean
% minus prediction, the standard error of the predicted
% mean sqrt(MS_res h(xs)), the 95% confidence interval
% for the mean response at xs and the 95% prediction
% interval for one new run, both on 7 df.
%
% Printed values, in order: k; nf; na; nc; N; alpha;
% centres (2); halves (2); coded design row by row
% (13x2); y (13); natural design row by row (13x2);
% first-order coefficients (b0, b1, b2); unit gradient
% direction (2); coded step increments (2); then per
% steepest-ascent step s = 1..3: s, coded point (2),
% natural point (2), first-order prediction; factorial
% mean yF; centre mean yC; yF - yC; SS curvature; SS
% pure error; df pure error; MS pure error; F
% curvature; p curvature; quadratic coefficients
% (b0, b1, b2, b12, b11, b22: 6); standard errors (6);
% t statistics (6); p-values (6); fitted values (13);
% residuals (13); SS total; df total; SS regression;
% df regression; MS regression; SS residual; df
% residual; MS residual; F regression; p regression;
% R^2; adjusted R^2; residual sd; SS lack-of-fit; df
% lack-of-fit; MS lack-of-fit; F lack-of-fit; p
% lack-of-fit; B row by row (4); stationary point xs
% (2); xs in natural units (2); predicted y at xs;
% radius |xs|; eigenvalues lam1, lam2; eigenvector for
% lam1 (2); eigenvector for lam2 (2); their dot
% product; gradient at xs (2); h at the four radius-1
% points (4); h at centre; h at xs; confirmation
% yields (3); confirmation mean; confirmation sd;
% mean minus prediction; SE of predicted mean; CI lo;
% CI hi; SE of prediction; PI lo; PI hi; t critical
% tinv(0.975, 7). One number per line, %.10g.

k = 2;
nf = 4;
na = 4;
nc = 5;
N = 13;
alpha = (2^k)^(1/4);
centres = [170 3.0];
halves = [10 1.0];

% Coded CCD: factorial, axial, centre.
Xd = [-1 -1;
       1 -1;
      -1  1;
       1  1;
      -alpha 0;
       alpha 0;
       0 -alpha;
       0  alpha;
       0 0;
       0 0;
       0 0;
       0 0;
       0 0];

% Observed yields (percent), rows as in Xd.
y = [63.31; 70.76; 67.18; 82.63;
     61.73; 78.34; 66.61; 77.57;
     80.12; 79.72; 80.05; 80.19; 79.92];

natural = zeros(N, 2);
for i = 1:N
    natural(i, :) = centres + Xd(i, :) .* halves;
end

% Phase 1: first-order fit on factorial + centre runs.
fo_rows = [1 2 3 4 9 10 11 12 13];
Xfo = zeros(9, 3);
yfo = zeros(9, 1);
for i = 1:9
    r = fo_rows(i);
    Xfo(i, :) = [1 Xd(r, 1) Xd(r, 2)];
    yfo(i) = y(r);
end
coef_fo = inv(Xfo' * Xfo) * (Xfo' * yfo);
grad_fo = coef_fo(2:3);
unit_dir = grad_fo / norm(grad_fo);
step_coded = [0.5; 0.5 * grad_fo(2) / grad_fo(1)];

% Curvature test and pure error from the centres.
yF = mean(y(1:4));
yC = mean(y(9:13));
ss_curv = (nf * nc / (nf + nc)) * (yF - yC)^2;
ss_pe = 0;
for i = 9:13
    ss_pe = ss_pe + (y(i) - yC)^2;
end
df_pe = nc - 1;
ms_pe = ss_pe / df_pe;
F_curv = ss_curv / ms_pe;
p_curv = 1 - fcdf(F_curv, 1, df_pe);

% Phase 2: full quadratic on all 13 runs.
X = zeros(N, 6);
for i = 1:N
    x1 = Xd(i, 1);
    x2 = Xd(i, 2);
    X(i, :) = [1 x1 x2 x1*x2 x1^2 x2^2];
end
XtX_inv = inv(X' * X);
coef = XtX_inv * (X' * y);
fitted = X * coef;
resid = y - fitted;
ss_res = resid' * resid;
df_res = N - 6;
ms_res = ss_res / df_res;
se_coef = sqrt(ms_res * diag(XtX_inv));
t_stats = coef ./ se_coef;
p_vals = zeros(6, 1);
for i = 1:6
    p_vals(i) = 1 - fcdf(t_stats(i)^2, 1, df_res);
end

ss_tot = 0;
ybar = mean(y);
for i = 1:N
    ss_tot = ss_tot + (y(i) - ybar)^2;
end
df_tot = N - 1;
ss_reg = ss_tot - ss_res;
df_reg = 5;
ms_reg = ss_reg / df_reg;
F_reg = ms_reg / ms_res;
p_reg = 1 - fcdf(F_reg, df_reg, df_res);
r2 = ss_reg / ss_tot;
adj_r2 = 1 - (1 - r2) * (N - 1) / df_res;

ss_lof = ss_res - ss_pe;
df_lof = df_res - df_pe;
ms_lof = ss_lof / df_lof;
F_lof = ms_lof / ms_pe;
p_lof = 1 - fcdf(F_lof, df_lof, df_pe);

% Canonical analysis.
bvec = coef(2:3);
B = [coef(5) coef(4)/2; coef(4)/2 coef(6)];
xs = -0.5 * inv(B) * bvec;
xs_natural = centres' + xs .* halves';
yhat_s = coef(1) + 0.5 * bvec' * xs;
radius_xs = norm(xs);
trB = B(1, 1) + B(2, 2);
disc = sqrt((coef(5) - coef(6))^2 + coef(4)^2);
lam1 = (trB + disc) / 2;
lam2 = (trB - disc) / 2;
v1 = [coef(4)/2; lam1 - coef(5)];
v1 = v1 / norm(v1);
v2 = [coef(4)/2; lam2 - coef(5)];
v2 = v2 / norm(v2);
grad_xs = bvec + 2 * B * xs;

% Rotatability: h at radius 1 in four directions,
% at the centre and at xs.
c45 = sqrt(2) / 2;
probe = [1 0; 0 1; c45 c45; c45 -c45; 0 0; xs'];
h_probe = zeros(6, 1);
for i = 1:6
    x1 = probe(i, 1);
    x2 = probe(i, 2);
    z = [1; x1; x2; x1*x2; x1^2; x2^2];
    h_probe(i) = z' * XtX_inv * z;
end
h_xs = h_probe(6);

% Confirmation runs at xs (stated exercise data).
yconf = [83.37; 83.72; 83.53];
conf_mean = mean(yconf);
conf_sd = std(yconf);
t_crit = tinv(0.975, df_res);
se_mean = sqrt(ms_res * h_xs);
se_pred = sqrt(ms_res * (1 + h_xs));
ci_lo = yhat_s - t_crit * se_mean;
ci_hi = yhat_s + t_crit * se_mean;
pi_lo = yhat_s - t_crit * se_pred;
pi_hi = yhat_s + t_crit * se_pred;

fprintf('%.10g\n', k);
fprintf('%.10g\n', nf);
fprintf('%.10g\n', na);
fprintf('%.10g\n', nc);
fprintf('%.10g\n', N);
fprintf('%.10g\n', alpha);
print_row(centres);
print_row(halves);
print_matrix(Xd);
print_row(y');
print_matrix(natural);
print_row(coef_fo');
print_row(unit_dir');
print_row(step_coded');
for s = 1:3
    coded = s * step_coded';
    nat = centres + coded .* halves;
    yhat = coef_fo(1) + coded * grad_fo;
    fprintf('%.10g\n', s);
    print_row(coded);
    print_row(nat);
    fprintf('%.10g\n', yhat);
end
fprintf('%.10g\n', yF);
fprintf('%.10g\n', yC);
fprintf('%.10g\n', yF - yC);
fprintf('%.10g\n', ss_curv);
fprintf('%.10g\n', ss_pe);
fprintf('%.10g\n', df_pe);
fprintf('%.10g\n', ms_pe);
fprintf('%.10g\n', F_curv);
fprintf('%.10g\n', p_curv);
print_row(coef');
print_row(se_coef');
print_row(t_stats');
print_row(p_vals');
print_row(fitted');
print_row(resid');
fprintf('%.10g\n', ss_tot);
fprintf('%.10g\n', df_tot);
fprintf('%.10g\n', ss_reg);
fprintf('%.10g\n', df_reg);
fprintf('%.10g\n', ms_reg);
fprintf('%.10g\n', ss_res);
fprintf('%.10g\n', df_res);
fprintf('%.10g\n', ms_res);
fprintf('%.10g\n', F_reg);
fprintf('%.10g\n', p_reg);
fprintf('%.10g\n', r2);
fprintf('%.10g\n', adj_r2);
fprintf('%.10g\n', sqrt(ms_res));
fprintf('%.10g\n', ss_lof);
fprintf('%.10g\n', df_lof);
fprintf('%.10g\n', ms_lof);
fprintf('%.10g\n', F_lof);
fprintf('%.10g\n', p_lof);
print_matrix(B);
print_row(xs');
print_row(xs_natural');
fprintf('%.10g\n', yhat_s);
fprintf('%.10g\n', radius_xs);
fprintf('%.10g\n', lam1);
fprintf('%.10g\n', lam2);
print_row(v1');
print_row(v2');
fprintf('%.10g\n', v1' * v2);
print_row(grad_xs');
print_row(h_probe(1:4)');
fprintf('%.10g\n', h_probe(5));
fprintf('%.10g\n', h_xs);
print_row(yconf');
fprintf('%.10g\n', conf_mean);
fprintf('%.10g\n', conf_sd);
fprintf('%.10g\n', conf_mean - yhat_s);
fprintf('%.10g\n', se_mean);
fprintf('%.10g\n', ci_lo);
fprintf('%.10g\n', ci_hi);
fprintf('%.10g\n', se_pred);
fprintf('%.10g\n', pi_lo);
fprintf('%.10g\n', pi_hi);
fprintf('%.10g\n', t_crit);

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function print_matrix(A)
    for i = 1:size(A, 1)
        for j = 1:size(A, 2)
            fprintf('%.10g\n', A(i, j));
        end
    end
end
