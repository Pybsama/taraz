% Continuous-review (Q,r) inventory with a RANDOM lead time:
% Hadley-Whitin optimisation on the lead-time-demand
% distribution, the variance decomposition that shows where
% lead-time-demand risk actually comes from, the cost of the
% common heuristic that ignores lead-time variability, and
% the value of reducing lead-time variability versus demand
% variability.
%
% Why this workflow: eoqdisc.m Part C already solves the
% Hadley-Whitin (Q,r) problem with a DETERMINISTIC lead time,
% and lotsize.m already runs Wagner-Whitin against
% Silver-Meal / least unit cost / part-period balancing, so
% neither is repeated here. rss.m is periodic review (R,s,S)
% and ssinv.m is Poisson (s,S) with zero lead time. None of
% them treats a stochastic lead time, which is the case in
% which the textbook safety-stock formula most often goes
% wrong in practice: the demand-variance term is kept and
% the lead-time-variance term is dropped.
%
% Model. Daily demand is Normal(mu_d, sigma_d^2), independent
% across days; the lead time L (days) is independent of
% demand with mean E[L] and sd sigma_L. Lead-time demand is
% approximated as normal (standard Hadley-Whitin practice)
% with
%   mu_LTD  = mu_d * E[L],
%   var_LTD = E[L]*sigma_d^2 + mu_d^2 * sigma_L^2.
% The second term is the one heuristics drop. Annual demand
% D = 365*mu_d is NOT used; D is stated directly (working
% year), and mu_d = D/250 is set consistently below.
% Costs: K per order, h per unit per year held (cycle stock
% Q/2 plus safety stock ss = r - mu_LTD), p per unit short.
% Expected shortage per cycle ESC = sigma_LTD * G(z),
% z = (r - mu_LTD)/sigma_LTD, G the standard normal loss
% function phi(z) - z*(1 - Phi(z)). Fill rate = 1 - ESC/Q,
% cycle service = Phi(z). Annual cost (purchase cost is
% constant and excluded):
%   (D/Q)*K + h*(Q/2 + ss) + p*(D/Q)*ESC.
% Hadley-Whitin first-order conditions
%   1 - Phi(z) = Q*h/(p*D),
%   Q = sqrt(2*D*(K + p*ESC(z))/h),
% solved by fixed-point iteration from the EOQ.
%
% Sections:
%   1. Parameters and the variance decomposition.
%   2. Optimal (Q*, r*) by Hadley-Whitin iteration.
%   3. Heuristic A: design as if sigma_L = 0 (the dropped
%      term), then price that (Q, r) under the true
%      sigma_LTD. The gap is the cost of the omission.
%   4. Heuristic B: EOQ quantity plus safety stock for a
%      95% cycle-service target, priced under the truth.
%   5. Sensitivity of the optimum to the penalty p.
%   6. Sensitivity of the optimum to sigma_L, including
%      sigma_L = 0 (deterministic lead time).
%   7. Value of variability reduction: halve sigma_L
%      versus halve sigma_d, each re-optimised; the annual
%      saving is the break-even annual investment.
%   8. Service-target designs at Q = Q* (alpha = 0.90,
%      0.95, 0.99): what a service promise costs when it
%      is not the cost optimum.
%   9. Closing identities: the two first-order residuals
%      and the cost-split residual at the optimum.
%
% Printed values, in order, one per line: D; mu_d; sigma_d;
% E[L]; sigma_L; K; h; p; mu_LTD; demand-variance term;
% lead-time-variance term; var_LTD; sigma_LTD; lead-time
% share of variance. Then the optimal row: Q; z; r; ss; ESC;
% fill rate; cycle service; ordering cost; cycle holding;
% safety holding; shortage cost; total; iterations. Then
% heuristic A: its Q; its r; its ss; its assumed total; then
% its true evaluation z; ESC; fill rate; ordering; cycle
% holding; safety holding; shortage; true total; gap over
% optimum in percent. Then heuristic B: Q; r; ss; z; ESC;
% fill rate; total; gap percent. Then per penalty in
% [10 30 100]: p; Q; z; r; ESC; fill rate; total. Then per
% sigma_L in [0 1 2 3 4]: sigma_L; sigma_LTD; lead share;
% Q; r; total. Then variability reduction: total with
% sigma_L halved; saving; total with sigma_d halved; saving;
% ratio of savings. Then per alpha in [0.90 0.95 0.99]:
% alpha; z; r; ESC; fill rate; total. Finally three
% identities: (1-Phi(z*)) - Q*h/(p*D); Q^2 - 2D(K+p ESC)/h
% scaled by Q^2; total - ordering - cycle - safety -
% shortage at the optimum.

D = 10000;
mu_d = D / 250;
sigma_d = 12;
EL = 10;
sigma_L = 3;
K = 250;
h = 4;
p = 30;

mu_LTD = mu_d * EL;
var_dem = EL * sigma_d^2;
var_lead = mu_d^2 * sigma_L^2;
var_LTD = var_dem + var_lead;
sig_LTD = sqrt(var_LTD);
share_lead = var_lead / var_LTD;

fprintf('%.10g\n', D);
fprintf('%.10g\n', mu_d);
fprintf('%.10g\n', sigma_d);
fprintf('%.10g\n', EL);
fprintf('%.10g\n', sigma_L);
fprintf('%.10g\n', K);
fprintf('%.10g\n', h);
fprintf('%.10g\n', p);
fprintf('%.10g\n', mu_LTD);
fprintf('%.10g\n', var_dem);
fprintf('%.10g\n', var_lead);
fprintf('%.10g\n', var_LTD);
fprintf('%.10g\n', sig_LTD);
fprintf('%.10g\n', share_lead);

opt = hw(D, K, h, p, mu_LTD, sig_LTD);
% opt = [Q z r ss ESC fill csl ord cyc saf short total iter]
print_vec(opt);

% Heuristic A: design ignoring lead-time variability.
sig_assumed = sqrt(var_dem);
heurA = hw(D, K, h, p, mu_LTD, sig_assumed);
fprintf('%.10g\n', heurA(1));    % Q
fprintf('%.10g\n', heurA(3));    % r
fprintf('%.10g\n', heurA(4));    % ss
fprintf('%.10g\n', heurA(12));   % assumed total
trueA = evalpol(heurA(1), heurA(3), D, K, h, p, mu_LTD, sig_LTD);
% trueA = [z ESC fill ord cyc saf short total]
print_vec(trueA);
fprintf('%.10g\n', 100 * (trueA(8) / opt(12) - 1));

% Heuristic B: EOQ + 95% cycle-service safety stock.
Q_eoq = sqrt(2 * D * K / h);
z95 = norminv(0.95);
r_B = mu_LTD + z95 * sig_LTD;
trueB = evalpol(Q_eoq, r_B, D, K, h, p, mu_LTD, sig_LTD);
fprintf('%.10g\n', Q_eoq);
fprintf('%.10g\n', r_B);
fprintf('%.10g\n', z95 * sig_LTD);
fprintf('%.10g\n', trueB(1));    % z
fprintf('%.10g\n', trueB(2));    % ESC
fprintf('%.10g\n', trueB(3));    % fill
fprintf('%.10g\n', trueB(8));    % total
fprintf('%.10g\n', 100 * (trueB(8) / opt(12) - 1));

% Penalty sensitivity.
ps = [10 30 100];
for i = 1:length(ps)
    row = hw(D, K, h, ps(i), mu_LTD, sig_LTD);
    fprintf('%.10g\n', ps(i));
    fprintf('%.10g\n', row(1));   % Q
    fprintf('%.10g\n', row(2));   % z
    fprintf('%.10g\n', row(3));   % r
    fprintf('%.10g\n', row(5));   % ESC
    fprintf('%.10g\n', row(6));   % fill
    fprintf('%.10g\n', row(12));  % total
end

% Lead-time-variability sensitivity.
sLs = [0 1 2 3 4];
for i = 1:length(sLs)
    v_lead = mu_d^2 * sLs(i)^2;
    v_tot = var_dem + v_lead;
    s_tot = sqrt(v_tot);
    row = hw(D, K, h, p, mu_LTD, s_tot);
    fprintf('%.10g\n', sLs(i));
    fprintf('%.10g\n', s_tot);
    fprintf('%.10g\n', v_lead / v_tot);
    fprintf('%.10g\n', row(1));   % Q
    fprintf('%.10g\n', row(3));   % r
    fprintf('%.10g\n', row(12));  % total
end

% Halve sigma_L versus halve sigma_d, each re-optimised.
sig_halfL = sqrt(var_dem + mu_d^2 * (sigma_L / 2)^2);
row_halfL = hw(D, K, h, p, mu_LTD, sig_halfL);
sig_halfd = sqrt(EL * (sigma_d / 2)^2 + var_lead);
row_halfd = hw(D, K, h, p, mu_LTD, sig_halfd);
save_L = opt(12) - row_halfL(12);
save_d = opt(12) - row_halfd(12);
fprintf('%.10g\n', row_halfL(12));
fprintf('%.10g\n', save_L);
fprintf('%.10g\n', row_halfd(12));
fprintf('%.10g\n', save_d);
fprintf('%.10g\n', save_L / save_d);

% Service-target designs at Q = Q*.
alphas = [0.90 0.95 0.99];
for i = 1:length(alphas)
    z = norminv(alphas(i));
    r = mu_LTD + z * sig_LTD;
    ev = evalpol(opt(1), r, D, K, h, p, mu_LTD, sig_LTD);
    fprintf('%.10g\n', alphas(i));
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', ev(2));    % ESC
    fprintf('%.10g\n', ev(3));    % fill
    fprintf('%.10g\n', ev(8));    % total
end

fprintf('%.10g\n', (1 - normcdf(opt(2))) - opt(1) * h / (p * D));
fprintf('%.10g\n', (opt(1)^2 - 2 * D * (K + p * opt(5)) / h) ...
    / opt(1)^2);
fprintf('%.10g\n', opt(12) - opt(8) - opt(9) - opt(10) - opt(11));

function g = loss(z)
    % Standard normal loss function E[max(Z - z, 0)].
    g = exp(-z^2 / 2) / sqrt(2 * pi) ...
        - z * (1 - normcdf(z));
end

function ev = evalpol(Q, r, D, K, h, p, mu_LTD, sig_LTD)
    z = (r - mu_LTD) / sig_LTD;
    ss = r - mu_LTD;
    esc = sig_LTD * loss(z);
    fill = 1 - esc / Q;
    ord_cost = (D / Q) * K;
    cyc_cost = h * Q / 2;
    saf_cost = h * ss;
    short_cost = p * (D / Q) * esc;
    total = ord_cost + cyc_cost + saf_cost + short_cost;
    ev = [z esc fill ord_cost cyc_cost saf_cost ...
        short_cost total];
end

function row = hw(D, K, h, p, mu_LTD, sig_LTD)
    % Hadley-Whitin fixed-point iteration from the EOQ.
    Q = sqrt(2 * D * K / h);
    z = 0;
    esc = 0;
    iter = 0;
    for it = 1:500
        iter = it;
        tail = Q * h / (p * D);
        if tail >= 0.999999
            tail = 0.999999;
        end
        z_new = norminv(1 - tail);
        esc_new = sig_LTD * loss(z_new);
        Q_new = sqrt(2 * D * (K + p * esc_new) / h);
        done = abs(Q_new - Q) < 1e-12 * Q_new;
        Q = Q_new;
        z = z_new;
        esc = esc_new;
        if done
            break;
        end
    end
    ss = z * sig_LTD;
    r = mu_LTD + ss;
    ev = evalpol(Q, r, D, K, h, p, mu_LTD, sig_LTD);
    row = [Q z r ss esc ev(3) normcdf(z) ev(4) ev(5) ...
        ev(6) ev(7) ev(8) iter];
end

function print_vec(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
