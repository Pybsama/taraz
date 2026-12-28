% Taguchi robust design: L9(3^4) orthogonal array,
% smaller-the-better signal-to-noise analysis, ANOVA
% contributions with pooling, predicted optimum, and a
% confirmation-run confidence interval.
%
% Injection-moulding example (course data). Response y is
% surface roughness Ra in micrometres; smaller is better.
% Four control factors at three levels:
%   A melt temperature      200 / 220 / 240 degC
%   B mould temperature      40 /  60 /  80 degC
%   C injection pressure     80 / 100 / 120 bar
%   D cooling time           10 /  20 /  30 s
% The L9 array needs 9 runs instead of the full 3^4 = 81.
% Each run is repeated r = 3 times under noise conditions,
% giving the 9-by-3 data matrix Y below. Note the spread
% inside a run grows with the melt-temperature level: the
% setting that lowers the mean most also varies most, which
% is exactly the trade-off the S/N ratio is meant to judge.
%
% Smaller-the-better S/N ratio of a run:
%   eta = -10*log10( mean(y^2) )        [dB, maximise]
% Factor effects are the mean eta at each level (each level
% occurs in 3 runs); delta = max - min level mean ranks the
% factors. ANOVA on eta: SS_factor = 3*sum((level mean -
% grand mean)^2). With four 3-level factors the L9 is
% saturated (factor df 4*2 = 8 = total df), so there is no
% error term until the weakest factor is pooled: here D,
% whose contribution is about 1%, is pooled to give the
% error variance Ve on 2 df, and D is then set at its
% cheapest level (shortest cooling, D1) instead of its
% S/N-best level. The predicted eta at the chosen optimum
% uses the additive model over the retained factors A, B, C:
%   eta_pred = grand + sum(level mean at optimum - grand).
% Confirmation interval (Taguchi): a confirmation run of
% r_conf replicates should land within
%   eta_pred +/- sqrt(F(0.05;1,df_e) * Ve * (1/n_eff + 1/r_conf))
% with effective sample size n_eff = 9/(1 + df retained)
% = 9/7. Back-transforming, the predicted root-mean-square
% roughness is sqrt(10^(-eta_pred/10)).
%
% What-if: the noise variance inside every run doubles
% (mean unchanged). Each run's mean square becomes
% ybar^2 + 2*(mean(y^2) - ybar^2); eta, level means, the
% optimum and the prediction are recomputed to check that
% the chosen setting is robust to worse noise.
%
% Printed values, in order: number of runs; factors; levels;
% replicates per run; confirmation replicates; confidence
% level. Then for each of the 9 runs: the four factor levels;
% mean y; sample sd of y; eta. Then grand mean eta. Then for
% each factor A, B, C, D: the three level means of eta; delta;
% rank by delta; SS; contribution percent; the three level
% means of ybar. Then SS total; residual SS (total minus the
% four factor SS, zero for a saturated array); pooled factor
% index; Ve; error df; F critical value. Then the S/N-best
% level of each factor; the chosen operating level of each
% factor (D at cheapest); 1 if the chosen combination is one
% of the 9 runs, else 0; best observed run index; its eta;
% predicted eta at the chosen optimum; gain over grand mean;
% gain over best observed run; eta sacrificed by setting D
% cheap instead of S/N-best; predicted RMS roughness; n_eff;
% CI half width at r_conf = 3; eta CI lower; eta CI upper;
% RMS CI lower; RMS CI upper; CI half width if r_conf = 6.
% Finally the what-if: grand mean eta with doubled noise
% variance; for each factor its delta and S/N-best level
% under doubled noise; 1 if the optimum is unchanged;
% predicted eta under doubled noise; predicted RMS roughness
% under doubled noise; drop in predicted eta.
OA = [1 1 1 1;
      1 2 2 2;
      1 3 3 3;
      2 1 2 3;
      2 2 3 1;
      2 3 1 2;
      3 1 3 2;
      3 2 1 3;
      3 3 2 1];
Y = [8.955 9.205 9.380;
     8.735 8.985 9.160;
     9.885 10.135 10.310;
     5.925 6.375 6.690;
     8.385 8.835 9.150;
     9.075 9.525 9.840;
     4.775 5.625 6.220;
     6.355 7.205 7.800;
     5.775 6.625 7.220];
n_runs = 9;
n_factors = 4;
n_levels = 3;
r = 3;
r_conf = 3;
conf = 0.95;

pr(n_runs); pr(n_factors); pr(n_levels); pr(r); pr(r_conf);
pr(conf);

% Per-run mean, sd and smaller-the-better eta.
ybar = zeros(1, n_runs);
eta = zeros(1, n_runs);
for i = 1:n_runs
    ybar(i) = sum(Y(i, :)) / r;
    eta(i) = -10 * log10(sum(Y(i, :) .^ 2) / r);
    for f = 1:n_factors
        pr(OA(i, f));
    end
    pr(ybar(i));
    pr(std(Y(i, :)));
    pr(eta(i));
end

grand = sum(eta) / n_runs;
pr(grand);

% Level means, deltas, ranks, ANOVA sums of squares.
level_eta = zeros(n_factors, n_levels);
level_ybar = zeros(n_factors, n_levels);
delta = zeros(1, n_factors);
ss = zeros(1, n_factors);
for f = 1:n_factors
    for lev = 1:n_levels
        s_eta = 0; s_y = 0; cnt = 0;
        for i = 1:n_runs
            if OA(i, f) == lev
                s_eta = s_eta + eta(i);
                s_y = s_y + ybar(i);
                cnt = cnt + 1;
            end
        end
        level_eta(f, lev) = s_eta / cnt;
        level_ybar(f, lev) = s_y / cnt;
    end
    delta(f) = max(level_eta(f, :)) - min(level_eta(f, :));
    ss(f) = 3 * sum((level_eta(f, :) - grand) .^ 2);
end
ss_total = sum((eta - grand) .^ 2);
for f = 1:n_factors
    rank_f = 1 + sum(delta > delta(f));
    for lev = 1:n_levels
        pr(level_eta(f, lev));
    end
    pr(delta(f));
    pr(rank_f);
    pr(ss(f));
    pr(100 * ss(f) / ss_total);
    for lev = 1:n_levels
        pr(level_ybar(f, lev));
    end
end
pr(ss_total);
pr(ss_total - sum(ss));

% Pool the weakest factor (smallest SS) as the error term.
[ss_pool, pooled] = min(ss);
df_e = 2;
ve = ss_pool / df_e;
f_crit = finv(conf, 1, df_e);
pr(pooled); pr(ve); pr(df_e); pr(f_crit);

% S/N-best levels; chosen levels keep the retained factors
% at their best and set the pooled factor cheapest (level 1).
best_level = zeros(1, n_factors);
chosen = zeros(1, n_factors);
for f = 1:n_factors
    [top, lev] = max(level_eta(f, :));
    best_level(f) = lev;
    if f == pooled
        chosen(f) = 1;
    else
        chosen(f) = lev;
    end
    pr(best_level(f));
end
in_array = 0;
for i = 1:n_runs
    if sum(OA(i, :) == chosen) == n_factors
        in_array = 1;
    end
end
for f = 1:n_factors
    pr(chosen(f));
end
pr(in_array);
[eta_best_obs, run_best] = max(eta);
pr(run_best);
pr(eta_best_obs);

% Additive prediction over the retained factors.
eta_pred = grand;
df_retained = 0;
for f = 1:n_factors
    if f ~= pooled
        eta_pred = eta_pred + level_eta(f, chosen(f)) - grand;
        df_retained = df_retained + 2;
    end
end
pr(eta_pred);
pr(eta_pred - grand);
pr(eta_pred - eta_best_obs);
pr(level_eta(pooled, best_level(pooled)) ...
   - level_eta(pooled, chosen(pooled)));
pr(sqrt(10 ^ (-eta_pred / 10)));
n_eff = n_runs / (1 + df_retained);
pr(n_eff);
half3 = sqrt(f_crit * ve * (1 / n_eff + 1 / r_conf));
pr(half3);
pr(eta_pred - half3);
pr(eta_pred + half3);
pr(sqrt(10 ^ (-(eta_pred + half3) / 10)));
pr(sqrt(10 ^ (-(eta_pred - half3) / 10)));
pr(sqrt(f_crit * ve * (1 / n_eff + 1 / 6)));

% What-if: noise variance inside every run doubled.
eta2 = zeros(1, n_runs);
for i = 1:n_runs
    msd = sum(Y(i, :) .^ 2) / r;
    eta2(i) = -10 * log10(ybar(i) ^ 2 + 2 * (msd - ybar(i) ^ 2));
end
grand2 = sum(eta2) / n_runs;
pr(grand2);
level_eta2 = zeros(n_factors, n_levels);
best2 = zeros(1, n_factors);
for f = 1:n_factors
    for lev = 1:n_levels
        s_eta = 0; cnt = 0;
        for i = 1:n_runs
            if OA(i, f) == lev
                s_eta = s_eta + eta2(i);
                cnt = cnt + 1;
            end
        end
        level_eta2(f, lev) = s_eta / cnt;
    end
    [top, lev] = max(level_eta2(f, :));
    best2(f) = lev;
    pr(max(level_eta2(f, :)) - min(level_eta2(f, :)));
    pr(lev);
end
pr(sum(best2 == best_level) == n_factors);
eta_pred2 = grand2;
for f = 1:n_factors
    if f ~= pooled
        eta_pred2 = eta_pred2 + level_eta2(f, chosen(f)) - grand2;
    end
end
pr(eta_pred2);
pr(sqrt(10 ^ (-eta_pred2 / 10)));
pr(eta_pred - eta_pred2);

function pr(x)
    fprintf('%.10g\n', x);
end
