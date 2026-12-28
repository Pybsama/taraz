% 2^k factorial design of experiments: a replicated 2^4
% full factorial on a manufacturing yield response,
% Yates contrasts, main effects and interactions, an
% ANOVA table with F-tests against pure error, effect
% significance by t-test, by Lenth's method on the
% unreplicated view and by normal-plot data, a reduced
% regression model in coded units with a lack-of-fit
% test, a steepest-ascent path from the first-order
% model, and a confirmation prediction with confidence
% and prediction intervals.
%
% Instance (stated assumptions of the exercise, not
% measurements of a real plant). Response: batch yield
% in percent. Four factors, two levels each, coded
% x = (natural - centre) / half-range:
%   A temperature  centre 170, half-range 10  (160/180 C)
%   B pressure     centre 3.0, half-range 1.0 (2/4 bar)
%   C catalyst     centre 1.5, half-range 0.5 (1/2 %)
%   D batch time   centre 40,  half-range 10  (30/50 min)
% The 16 treatment combinations are run in standard
% order (A varying fastest) with r = 2 replicates, so
% N = 32 runs. Y holds the two replicate yields per
% cell, rows in standard order. The data were built for
% this exercise with strong A, B, C main effects, real
% AB, AC, BC interactions, a negligible D, and replicate
% noise of about one yield point; the analysis below
% must recover that pattern from the numbers alone.
%
% Method. Cell totals go through Yates's algorithm
% (k passes of pairwise sums and differences), giving
% the grand total and the 15 contrasts in Yates order
% A, B, AB, C, AC, BC, ABC, D, AD, BD, ABD, CD, ACD,
% BCD, ABCD. Effects are also computed directly from
% the sign columns in the standard term order
% A, B, C, D, AB, AC, AD, BC, BD, CD, ABC, ABD, ACD,
% BCD, ABCD: effect = contrast / (r * 2^(k-1)) =
% contrast / 16, and each effect carries one degree of
% freedom with SS = contrast^2 / (r * 2^k) =
% contrast^2 / 32. The replicates give pure error with
% 16 df; every F is MS_effect / MS_pure-error and
% every p is 1 - fcdf(F, 1, 16). The effect standard
% error is sqrt(4 * MSE / N) and the t statistics are
% effect / SE on 16 df. Alpha is 0.05 throughout.
%
% Significance three ways. (1) The t/F tests above,
% which use the replicates. (2) Lenth's method on the
% 15 effects alone, as if the design were unreplicated:
% s0 = 1.5 * median|effect|, PSE = 1.5 * median of the
% |effects| not exceeding 2.5*s0, df = 15/3 = 5,
% margin of error ME = tinv(0.975, 5) * PSE and
% simultaneous margin SME = tinv(gamma, 5) * PSE with
% gamma = (1 + 0.95^(1/15)) / 2. (3) Normal-plot data:
% the 15 effects sorted ascending with plotting
% positions p = (i - 0.5) / 15 and z = norminv(p);
% inert effects fall on a straight line through the
% origin, active ones leave it.
%
% Reduced model. Terms significant at 0.05 by the F
% test (here A, B, C, AB, AC, BC) plus the intercept,
% fitted in coded units: by orthogonality each
% coefficient is half its effect and the intercept is
% the grand mean. Printed are the coefficients, the
% model SS (sum of the kept effect SS), R^2, adjusted
% R^2 on N = 32 with 7 parameters, and the lack-of-fit
% test: the nine excluded effect SS pooled against
% pure error, F on (9, 16) df. A non-significant
% lack of fit says the dropped terms carry nothing
% beyond noise.
%
% Steepest ascent. The first-order model uses the four
% main-effect halves as gradient components. The path
% steps 5 C in A per step (0.5 coded) and the other
% factors in proportion beta_i / beta_A, four steps
% from the centre, with the first-order prediction at
% each step. Steps 3 and 4 leave the experimental
% region in A; the path is a direction to explore with
% new runs, not a promise, and the strong AB
% interaction means the true surface curves away from
% the first-order plane.
%
% Confirmation. The proposed setting is A+, B+, C+,
% D- (D is inert, so its cheap low level is kept).
% The reduced model predicts there; printed are the
% leverage h = z' (X'X)^-1 z of the model row z, the
% 95% confidence interval for the mean response and
% the 95% prediction interval for one new run, both
% on MSE with 16 df, and the observed cell mean at
% that corner for comparison.
%
% Printed values, in order: k; r; number of cells; N;
% centres (4); half-ranges (4); coded design X row by
% row (16x4); Y row by row (16x2); cell totals (16);
% cell means (16); grand mean; Yates vector (16: grand
% total then 15 contrasts in Yates order); effects in
% standard term order (15); SE of an effect; t
% statistics (15); effect SS (15); F statistics (15);
% p-values (15); SS pure error; df pure error; MSE;
% SS total; df total; SS of all 15 effects; SS effects
% + SS pure error - SS total (a zero check); t critical
% tinv(0.975, 16); F critical finv(0.95, 1, 16);
% significance flags at 0.05 (15); 95% confidence
% intervals of the six significant effects, lo then hi
% per effect in the order A, B, C, AB, AC, BC (12);
% Lenth: median|effect|; s0; PSE; df; ME; SME; flags
% |effect| > ME (15); flags |effect| > SME (15);
% normal plot: sorted effects (15); plotting positions
% (15); z values (15); reduced model coefficients
% (intercept, A, B, C, AB, AC, BC: 7); SS reduced;
% R^2; adjusted R^2; residual sd sqrt(MSE); SS
% lack-of-fit; df lack-of-fit; MS lack-of-fit; F
% lack-of-fit; p lack-of-fit; first-order gradient
% beta (4); unit direction (4); coded step increments
% (4); then per steepest-ascent step s = 1..4: s, coded
% point (4), natural point (4), first-order prediction;
% confirmation: coded point (4); prediction; leverage
% h; SE of the mean; CI lo; CI hi; SE of prediction;
% PI lo; PI hi; observed cell mean at that corner;
% observed minus predicted.
% One number per line, %.10g.

k = 4;
r = 2;
ncells = 16;
N = 32;
centres = [170 3.0 1.5 40];
halves = [10 1.0 0.5 10];

% Coded design, standard order, A varying fastest.
X = [-1 -1 -1 -1;
      1 -1 -1 -1;
     -1  1 -1 -1;
      1  1 -1 -1;
     -1 -1  1 -1;
      1 -1  1 -1;
     -1  1  1 -1;
      1  1  1 -1;
     -1 -1 -1  1;
      1 -1 -1  1;
     -1  1 -1  1;
      1  1 -1  1;
     -1 -1  1  1;
      1 -1  1  1;
     -1  1  1  1;
      1  1  1  1];

% Replicate yields (percent), rows as in X.
Y = [65.2 66.6;
     72.8 71.1;
     65.2 65.0;
     79.5 78.8;
     69.4 66.9;
     72.1 70.4;
     72.3 71.5;
     80.4 81.3;
     66.1 65.1;
     72.1 73.0;
     65.1 64.5;
     79.6 78.5;
     67.9 69.0;
     72.1 71.4;
     70.4 71.9;
     83.0 81.9];

totals = sum(Y, 2);
cellmeans = totals / r;
grandmean = sum(totals) / N;

% Yates's algorithm on the cell totals.
yv = totals;
for pass = 1:k
    nxt = zeros(ncells, 1);
    for j = 1:ncells/2
        nxt(j) = yv(2*j - 1) + yv(2*j);
        nxt(ncells/2 + j) = yv(2*j) - yv(2*j - 1);
    end
    yv = nxt;
end

% Terms in standard order, encoded by factor inclusion:
% A, B, C, D, AB, AC, AD, BC, BD, CD, ABC, ABD, ACD,
% BCD, ABCD.
T = [1 0 0 0;
     0 1 0 0;
     0 0 1 0;
     0 0 0 1;
     1 1 0 0;
     1 0 1 0;
     1 0 0 1;
     0 1 1 0;
     0 1 0 1;
     0 0 1 1;
     1 1 1 0;
     1 1 0 1;
     1 0 1 1;
     0 1 1 1;
     1 1 1 1];
nterms = 15;

contrasts = zeros(nterms, 1);
for t = 1:nterms
    sgn = ones(ncells, 1);
    for j = 1:k
        if T(t, j) == 1
            sgn = sgn .* X(:, j);
        end
    end
    contrasts(t) = sgn' * totals;
end
effects = contrasts / (r * 2^(k - 1));
ss_eff = contrasts .^ 2 / (r * 2^k);

% Pure error from the replicates.
ss_pe = 0;
for i = 1:ncells
    for j = 1:r
        ss_pe = ss_pe + (Y(i, j) - cellmeans(i))^2;
    end
end
df_pe = ncells * (r - 1);
mse = ss_pe / df_pe;

ss_tot = 0;
for i = 1:ncells
    for j = 1:r
        ss_tot = ss_tot + (Y(i, j) - grandmean)^2;
    end
end
df_tot = N - 1;
ss_all = sum(ss_eff);

se_eff = sqrt(4 * mse / N);
t_stats = effects / se_eff;
F_stats = ss_eff / mse;
p_vals = zeros(nterms, 1);
for t = 1:nterms
    p_vals(t) = 1 - fcdf(F_stats(t), 1, df_pe);
end
t_crit = tinv(0.975, df_pe);
F_crit = finv(0.95, 1, df_pe);
sig = double(p_vals < 0.05);

% Confidence intervals of the significant effects, in
% the order A, B, C, AB, AC, BC (term rows 1,2,3,5,6,8).
sig_rows = [1 2 3 5 6 8];
ci_lo = effects(sig_rows) - t_crit * se_eff;
ci_hi = effects(sig_rows) + t_crit * se_eff;

% Lenth's method on the 15 effects.
abs_eff = abs(effects);
med_abs = median(abs_eff);
s0 = 1.5 * med_abs;
kept = zeros(nterms, 1);
nkept = 0;
for t = 1:nterms
    if abs_eff(t) <= 2.5 * s0
        nkept = nkept + 1;
        kept(nkept) = abs_eff(t);
    end
end
pse = 1.5 * median(kept(1:nkept));
df_lenth = nterms / 3;
me_lenth = tinv(0.975, df_lenth) * pse;
gamma_lenth = (1 + 0.95^(1 / nterms)) / 2;
sme_lenth = tinv(gamma_lenth, df_lenth) * pse;
flag_me = double(abs_eff > me_lenth);
flag_sme = double(abs_eff > sme_lenth);

% Normal-plot data.
sorted_eff = sort(effects);
plot_p = zeros(nterms, 1);
plot_z = zeros(nterms, 1);
for i = 1:nterms
    plot_p(i) = (i - 0.5) / nterms;
    plot_z(i) = norminv(plot_p(i));
end

% Reduced model: intercept + A, B, C, AB, AC, BC.
coef = [grandmean; effects(sig_rows) / 2];
ss_red = sum(ss_eff(sig_rows));
r2 = ss_red / ss_tot;
adj_r2 = 1 - (1 - r2) * (N - 1) / (N - 7);
ss_lof = ss_all - ss_red;
df_lof = nterms - 6;
ms_lof = ss_lof / df_lof;
F_lof = ms_lof / mse;
p_lof = 1 - fcdf(F_lof, df_lof, df_pe);

% Steepest ascent from the first-order model.
beta_fo = effects(1:4) / 2;
unit_dir = beta_fo / norm(beta_fo);
step_coded = 0.5 * beta_fo / beta_fo(1);

% Confirmation at A+, B+, C+, D- under the reduced
% model. Model row z for (intercept, A, B, C, AB, AC,
% BC); leverage from the replicated 32x7 model matrix.
x0 = [1 1 1 -1];
z0 = [1; x0(1); x0(2); x0(3); x0(1)*x0(2); x0(1)*x0(3);
      x0(2)*x0(3)];
Xm = zeros(N, 7);
row = 0;
for i = 1:ncells
    zi = [1; X(i,1); X(i,2); X(i,3); X(i,1)*X(i,2);
          X(i,1)*X(i,3); X(i,2)*X(i,3)];
    for j = 1:r
        row = row + 1;
        Xm(row, :) = zi';
    end
end
h0 = z0' * inv(Xm' * Xm) * z0;
yhat0 = z0' * coef;
se_mean = sqrt(mse * h0);
se_pred = sqrt(mse * (1 + h0));
ci0_lo = yhat0 - t_crit * se_mean;
ci0_hi = yhat0 + t_crit * se_mean;
pi0_lo = yhat0 - t_crit * se_pred;
pi0_hi = yhat0 + t_crit * se_pred;
% Cell 8 is (1,1,1,-1) in standard order.
obs0 = cellmeans(8);

fprintf('%.10g\n', k);
fprintf('%.10g\n', r);
fprintf('%.10g\n', ncells);
fprintf('%.10g\n', N);
print_row(centres);
print_row(halves);
print_matrix(X);
print_matrix(Y);
print_row(totals');
print_row(cellmeans');
fprintf('%.10g\n', grandmean);
print_row(yv');
print_row(effects');
fprintf('%.10g\n', se_eff);
print_row(t_stats');
print_row(ss_eff');
print_row(F_stats');
print_row(p_vals');
fprintf('%.10g\n', ss_pe);
fprintf('%.10g\n', df_pe);
fprintf('%.10g\n', mse);
fprintf('%.10g\n', ss_tot);
fprintf('%.10g\n', df_tot);
fprintf('%.10g\n', ss_all);
fprintf('%.10g\n', ss_all + ss_pe - ss_tot);
fprintf('%.10g\n', t_crit);
fprintf('%.10g\n', F_crit);
print_row(sig');
for i = 1:6
    fprintf('%.10g\n', ci_lo(i));
    fprintf('%.10g\n', ci_hi(i));
end
fprintf('%.10g\n', med_abs);
fprintf('%.10g\n', s0);
fprintf('%.10g\n', pse);
fprintf('%.10g\n', df_lenth);
fprintf('%.10g\n', me_lenth);
fprintf('%.10g\n', sme_lenth);
print_row(flag_me');
print_row(flag_sme');
print_row(sorted_eff');
print_row(plot_p');
print_row(plot_z');
print_row(coef');
fprintf('%.10g\n', ss_red);
fprintf('%.10g\n', r2);
fprintf('%.10g\n', adj_r2);
fprintf('%.10g\n', sqrt(mse));
fprintf('%.10g\n', ss_lof);
fprintf('%.10g\n', df_lof);
fprintf('%.10g\n', ms_lof);
fprintf('%.10g\n', F_lof);
fprintf('%.10g\n', p_lof);
print_row(beta_fo');
print_row(unit_dir');
print_row(step_coded');
for s = 1:4
    coded = s * step_coded';
    natural = centres + coded .* halves;
    yhat = grandmean + coded * beta_fo;
    fprintf('%.10g\n', s);
    print_row(coded);
    print_row(natural);
    fprintf('%.10g\n', yhat);
end
print_row(x0);
fprintf('%.10g\n', yhat0);
fprintf('%.10g\n', h0);
fprintf('%.10g\n', se_mean);
fprintf('%.10g\n', ci0_lo);
fprintf('%.10g\n', ci0_hi);
fprintf('%.10g\n', se_pred);
fprintf('%.10g\n', pi0_lo);
fprintf('%.10g\n', pi0_hi);
fprintf('%.10g\n', obs0);
fprintf('%.10g\n', obs0 - yhat0);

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
