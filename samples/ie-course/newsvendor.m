% Newsvendor (single-period inventory): how much to stock
% before one selling season when unsold units are salvaged
% and unmet demand is lost with a penalty. Three parts:
% (A) normal demand with the critical-fractile solution,
% service-level targets and a Cu/Co sensitivity sweep;
% (B) an empirical discrete demand distribution solved
% exactly by enumeration, against the fitted-normal
% approximation; (C) three products sharing one purchase
% budget, solved by a Lagrange multiplier on the budget.
%
% Economics (all parts): a unit sells for r, costs c to
% buy, salvages for s if left over, and each unit of
% unmet demand adds a shortage penalty g on top of the
% lost margin. Hence the underage cost (one unit too
% few) is Cu = r - c + g and the overage cost (one unit
% too many) is Co = c - s. Expected profit at stock Q
% and demand D is
%   E[ r*min(Q,D) + s*max(Q-D,0) - c*Q - g*max(D-Q,0) ].
% The optimum is the critical fractile
%   P(D <= Q*) = Cu / (Cu + Co).
%
% (A) Normal demand, mean mu and standard deviation
% sigma. With z = (Q-mu)/sigma the standard normal loss
% function L(z) = phi(z) - z*(1-Phi(z)) gives expected
% shortage E[max(D-Q,0)] = sigma*L(z) and expected
% leftover E[max(Q-D,0)] = sigma*(phi(z) + z*Phi(z)).
% Expected sales are mu minus expected shortage; the
% fill rate is expected sales over mu; the in-stock
% probability is Phi(z). Perfect information (stock
% exactly D) earns (r-c)*mu, so the expected mismatch
% cost Cu*shortage + Co*leftover equals the value of
% perfect information. Service targets 0.90, 0.95, 0.99
% price in-stock probability above the optimum. The
% sensitivity sweep holds mu, sigma and the other cost
% fixed over (Cu, Co) pairs (10,25), (25,25), (50,25),
% (100,25), (50,5), (50,10), (50,50), (50,100) and
% reports the mismatch cost Cu*shortage + Co*leftover
% at each pair's own optimum.
%
% (B) Empirical demand on nine support points with the
% printed probabilities (same r, c, s, g as part A, so
% the same Cu, Co and critical fractile). Expected
% profit is enumerated exactly over every integer Q
% from 50 to 150; ties would go to the smallest Q
% (strict improvement is required to move), and the
% runner-up is the best remaining Q under the same
% rule. The critical-fractile rule (smallest support
% point whose CDF reaches Cu/(Cu+Co)) is compared with
% the enumerated optimum. A normal fitted to the
% empirical mean and (population) standard deviation
% gives Q = mean + z*sd at the same fractile, rounded
% to an integer; its true empirical profit, its gap
% below the empirical optimum, and the profit the
% fitted normal itself predicts are printed. The part
% A integer optimum and the rounded empirical mean are
% also priced on the empirical distribution.
%
% (C) Three products with normal demands and their own
% r, c, s, g share a purchase budget B: sum c(i)*Q(i)
% <= B. Maximising total expected profit, the first
% order condition with multiplier lambda >= 0 on the
% budget is Cu(i)*(1-F_i(Q(i))) - Co(i)*F_i(Q(i))
% = lambda*c(i), i.e. F_i(Q(i)) = (Cu(i) - lambda*c(i))
% / (Cu(i) + Co(i)), for each product. Spend decreases
% in lambda, so lambda is found by 200 bisection steps
% on [0, 0.99*min_i Cu(i)/c(i)] (spend at 0 exceeds B,
% spend at the top of the bracket is below it, and the
% fractile stays positive throughout); lambda is the
% shadow price of one more unit of budget. Unconstrained optima and totals are printed
% first, then the constrained ones and the profit loss
% the budget imposes.
%
% Printed values, in order. (A) mu; sigma; r; c; s; g;
% Cu; Co; critical fractile; z at the optimum; Q*;
% Q* rounded to an integer. At Q*: in-stock
% probability; stockout probability; expected shortage;
% expected leftover; expected sales; fill rate; sales
% revenue r*sales; salvage revenue s*leftover; purchase
% cost c*Q*; shortage penalty g*shortage; expected
% profit; mismatch cost; perfect-information profit;
% value of perfect information. Then expected profit
% at Q = mu, the optimum's gain over it (absolute and
% percent), expected profit at the rounded Q*, and the
% rounding loss. Then, per service target 0.90, 0.95,
% 0.99: target; z; Q; expected profit; profit penalty
% below the optimum; fill rate. Then, per sensitivity
% pair above: Cu; Co; critical fractile; z; Q;
% mismatch cost; in-stock probability; fill rate.
% (B) number of support points; the support points;
% their probabilities; their CDF; empirical mean;
% variance; standard deviation; enumeration grid low,
% high and count. At the empirical optimum: Q; expected
% profit; expected shortage; expected leftover;
% expected sales; fill rate; in-stock probability.
% Runner-up Q, its profit, and the optimum's margin
% over it. Critical-fractile-rule Q, its profit, and
% the optimum's margin over it. Expected profit at
% Q*-10 and Q*+10. Fitted-normal Q (continuous and
% rounded); its true empirical profit; its gap below
% the empirical optimum (absolute and percent); the
% profit the fitted normal predicts at the continuous
% Q; prediction error (predicted minus true, absolute
% and percent of true). Part A rounded Q* priced
% empirically: profit; gap below the empirical optimum
% (absolute and percent). Rounded empirical mean:
% that Q; its empirical profit; its gap (absolute and
% percent). (C) number of products; budget B; per
% product mu, sigma, r, c, s, g; per product Cu, Co;
% per product unconstrained critical fractile, z, Q,
% spend c*Q, expected profit; unconstrained total
% spend, total profit, and spend above budget; lambda;
% per product constrained fractile F_i(Q(i)), Q, spend,
% expected profit, fill rate, in-stock probability;
% constrained total spend, total profit, budget slack,
% profit loss (absolute and percent), and budget
% utilisation in percent.
mu = 100;
sigma = 20;
r = 80;
c = 40;
s = 15;
g = 10;

Cu = r - c + g;
Co = c - s;
cr = Cu / (Cu + Co);
z_star = norminv(cr);
Q_star = mu + z_star * sigma;
Q_int = round(Q_star);

fprintf('%.10g\n', mu);
fprintf('%.10g\n', sigma);
fprintf('%.10g\n', r);
fprintf('%.10g\n', c);
fprintf('%.10g\n', s);
fprintf('%.10g\n', g);
fprintf('%.10g\n', Cu);
fprintf('%.10g\n', Co);
fprintf('%.10g\n', cr);
fprintf('%.10g\n', z_star);
fprintf('%.10g\n', Q_star);
fprintf('%.10g\n', Q_int);

[short, left, sales, profit, fill, instock] = ...
    normal_stats(Q_star, mu, sigma, r, c, s, g);
mismatch = Cu * short + Co * left;
perfect = (r - c) * mu;
fprintf('%.10g\n', instock);
fprintf('%.10g\n', 1 - instock);
fprintf('%.10g\n', short);
fprintf('%.10g\n', left);
fprintf('%.10g\n', sales);
fprintf('%.10g\n', fill);
fprintf('%.10g\n', r * sales);
fprintf('%.10g\n', s * left);
fprintf('%.10g\n', c * Q_star);
fprintf('%.10g\n', g * short);
fprintf('%.10g\n', profit);
fprintf('%.10g\n', mismatch);
fprintf('%.10g\n', perfect);
fprintf('%.10g\n', perfect - profit);

[sh_m, lf_m, sa_m, profit_mu, fl_m, in_m] = ...
    normal_stats(mu, mu, sigma, r, c, s, g);
[sh_i, lf_i, sa_i, profit_int, fl_i, in_i] = ...
    normal_stats(Q_int, mu, sigma, r, c, s, g);
fprintf('%.10g\n', profit_mu);
fprintf('%.10g\n', profit - profit_mu);
fprintf('%.10g\n', 100 * (profit / profit_mu - 1));
fprintf('%.10g\n', profit_int);
fprintf('%.10g\n', profit - profit_int);

% Service-level targets above the optimum.
targets = [0.90 0.95 0.99];
for k = 1:3
    zt = norminv(targets(k));
    Qt = mu + zt * sigma;
    [sh_t, lf_t, sa_t, profit_t, fill_t, in_t] = ...
        normal_stats(Qt, mu, sigma, r, c, s, g);
    fprintf('%.10g\n', targets(k));
    fprintf('%.10g\n', zt);
    fprintf('%.10g\n', Qt);
    fprintf('%.10g\n', profit_t);
    fprintf('%.10g\n', profit - profit_t);
    fprintf('%.10g\n', fill_t);
end

% Sensitivity to underage and overage costs.
cu_list = [10 25 50 100 50 50 50 50];
co_list = [25 25 25 25 5 10 50 100];
for k = 1:8
    cr_k = cu_list(k) / (cu_list(k) + co_list(k));
    z_k = norminv(cr_k);
    Q_k = mu + z_k * sigma;
    short_k = sigma * (normpdf(z_k) ...
        - z_k * (1 - normcdf(z_k)));
    left_k = sigma * (normpdf(z_k) + z_k * normcdf(z_k));
    fprintf('%.10g\n', cu_list(k));
    fprintf('%.10g\n', co_list(k));
    fprintf('%.10g\n', cr_k);
    fprintf('%.10g\n', z_k);
    fprintf('%.10g\n', Q_k);
    fprintf('%.10g\n', cu_list(k) * short_k ...
        + co_list(k) * left_k);
    fprintf('%.10g\n', normcdf(z_k));
    fprintf('%.10g\n', 1 - short_k / mu);
end

% (B) Empirical discrete demand, exact enumeration.
d_emp = [60 70 80 90 100 110 120 130 140];
pr_emp = [0.05 0.08 0.14 0.20 0.22 0.15 0.09 0.05 0.02];
n_emp = length(d_emp);
cdf_emp = zeros(1, n_emp);
mean_emp = 0;
for i = 1:n_emp
    if i == 1
        cdf_emp(i) = pr_emp(i);
    else
        cdf_emp(i) = cdf_emp(i - 1) + pr_emp(i);
    end
    mean_emp = mean_emp + d_emp(i) * pr_emp(i);
end
var_emp = 0;
for i = 1:n_emp
    var_emp = var_emp ...
        + pr_emp(i) * (d_emp(i) - mean_emp)^2;
end
sd_emp = sqrt(var_emp);

fprintf('%.10g\n', n_emp);
for i = 1:n_emp
    fprintf('%.10g\n', d_emp(i));
end
for i = 1:n_emp
    fprintf('%.10g\n', pr_emp(i));
end
for i = 1:n_emp
    fprintf('%.10g\n', cdf_emp(i));
end
fprintf('%.10g\n', mean_emp);
fprintf('%.10g\n', var_emp);
fprintf('%.10g\n', sd_emp);

grid_lo = 50;
grid_hi = 150;
fprintf('%.10g\n', grid_lo);
fprintf('%.10g\n', grid_hi);
fprintf('%.10g\n', grid_hi - grid_lo + 1);

Q_emp = grid_lo;
profit_emp = -1000000000;
for Q = grid_lo:grid_hi
    [sh_q, lf_q, sa_q, profit_q, fl_q, in_q] = ...
        emp_stats(Q, d_emp, pr_emp, r, c, s, g, mean_emp);
    if profit_q > profit_emp
        profit_emp = profit_q;
        Q_emp = Q;
    end
end
Q_second = grid_lo;
profit_second = -1000000000;
for Q = grid_lo:grid_hi
    if Q ~= Q_emp
        [sh_q, lf_q, sa_q, profit_q, fl_q, in_q] = ...
            emp_stats(Q, d_emp, pr_emp, r, c, s, g, ...
            mean_emp);
        if profit_q > profit_second
            profit_second = profit_q;
            Q_second = Q;
        end
    end
end
[short_e, left_e, sales_e, profit_e, fill_e, instock_e] = ...
    emp_stats(Q_emp, d_emp, pr_emp, r, c, s, g, mean_emp);
fprintf('%.10g\n', Q_emp);
fprintf('%.10g\n', profit_e);
fprintf('%.10g\n', short_e);
fprintf('%.10g\n', left_e);
fprintf('%.10g\n', sales_e);
fprintf('%.10g\n', fill_e);
fprintf('%.10g\n', instock_e);
fprintf('%.10g\n', Q_second);
fprintf('%.10g\n', profit_second);
fprintf('%.10g\n', profit_e - profit_second);

% Critical-fractile rule on the support points.
Q_cf = d_emp(n_emp);
for i = 1:n_emp
    if cdf_emp(i) >= cr
        Q_cf = d_emp(i);
        break;
    end
end
[sh_cf, lf_cf, sa_cf, profit_cf, fl_cf, in_cf] = ...
    emp_stats(Q_cf, d_emp, pr_emp, r, c, s, g, mean_emp);
fprintf('%.10g\n', Q_cf);
fprintf('%.10g\n', profit_cf);
fprintf('%.10g\n', profit_e - profit_cf);

[sh_lo, lf_lo, sa_lo, profit_lo, fl_lo, in_lo] = ...
    emp_stats(Q_emp - 10, d_emp, pr_emp, r, c, s, g, ...
    mean_emp);
[sh_hi, lf_hi, sa_hi, profit_hi, fl_hi, in_hi] = ...
    emp_stats(Q_emp + 10, d_emp, pr_emp, r, c, s, g, ...
    mean_emp);
fprintf('%.10g\n', profit_lo);
fprintf('%.10g\n', profit_hi);

% Fitted-normal approximation to the empirical demand.
Q_norm = mean_emp + z_star * sd_emp;
Q_norm_int = round(Q_norm);
[sh_n, lf_n, sa_n, profit_norm_emp, fl_n, in_n] = ...
    emp_stats(Q_norm_int, d_emp, pr_emp, r, c, s, g, ...
    mean_emp);
[sh_p, lf_p, sa_p, profit_pred, fl_p, in_p] = ...
    normal_stats(Q_norm, mean_emp, sd_emp, r, c, s, g);
fprintf('%.10g\n', Q_norm);
fprintf('%.10g\n', Q_norm_int);
fprintf('%.10g\n', profit_norm_emp);
fprintf('%.10g\n', profit_e - profit_norm_emp);
fprintf('%.10g\n', 100 * (1 - profit_norm_emp / profit_e));
fprintf('%.10g\n', profit_pred);
fprintf('%.10g\n', profit_pred - profit_norm_emp);
fprintf('%.10g\n', 100 * (profit_pred ...
    / profit_norm_emp - 1));

% Part A integer optimum and rounded mean, priced on
% the empirical distribution.
[sh_a, lf_a, sa_a, profit_a_emp, fl_a, in_a] = ...
    emp_stats(Q_int, d_emp, pr_emp, r, c, s, g, mean_emp);
fprintf('%.10g\n', profit_a_emp);
fprintf('%.10g\n', profit_e - profit_a_emp);
fprintf('%.10g\n', 100 * (1 - profit_a_emp / profit_e));

Q_mean_int = round(mean_emp);
[sh_rm, lf_rm, sa_rm, profit_rm, fl_rm, in_rm] = ...
    emp_stats(Q_mean_int, d_emp, pr_emp, r, c, s, g, ...
    mean_emp);
fprintf('%.10g\n', Q_mean_int);
fprintf('%.10g\n', profit_rm);
fprintf('%.10g\n', profit_e - profit_rm);
fprintf('%.10g\n', 100 * (1 - profit_rm / profit_e));

% (C) Three products, one purchase budget.
Pmu = [100 60 40];
Psig = [20 15 10];
Pr = [80 60 100];
Pc = [40 35 55];
Ps = [15 10 20];
Pg = [10 5 15];
m_prod = length(Pmu);
B = 8000;

fprintf('%.10g\n', m_prod);
fprintf('%.10g\n', B);
for i = 1:m_prod
    fprintf('%.10g\n', Pmu(i));
    fprintf('%.10g\n', Psig(i));
    fprintf('%.10g\n', Pr(i));
    fprintf('%.10g\n', Pc(i));
    fprintf('%.10g\n', Ps(i));
    fprintf('%.10g\n', Pg(i));
end
Pcu = zeros(1, m_prod);
Pco = zeros(1, m_prod);
for i = 1:m_prod
    Pcu(i) = Pr(i) - Pc(i) + Pg(i);
    Pco(i) = Pc(i) - Ps(i);
    fprintf('%.10g\n', Pcu(i));
    fprintf('%.10g\n', Pco(i));
end

spend_u = 0;
profit_u = 0;
for i = 1:m_prod
    cr_i = Pcu(i) / (Pcu(i) + Pco(i));
    z_i = norminv(cr_i);
    Q_i = Pmu(i) + z_i * Psig(i);
    [sh_u, lf_u, sa_u, profit_i, fl_u, in_u] = ...
        normal_stats(Q_i, Pmu(i), Psig(i), Pr(i), Pc(i), ...
        Ps(i), Pg(i));
    spend_u = spend_u + Pc(i) * Q_i;
    profit_u = profit_u + profit_i;
    fprintf('%.10g\n', cr_i);
    fprintf('%.10g\n', z_i);
    fprintf('%.10g\n', Q_i);
    fprintf('%.10g\n', Pc(i) * Q_i);
    fprintf('%.10g\n', profit_i);
end
fprintf('%.10g\n', spend_u);
fprintf('%.10g\n', profit_u);
fprintf('%.10g\n', spend_u - B);

% Bisection on the budget multiplier lambda.
lam_lo = 0;
lam_hi = Pcu(1) / Pc(1);
for i = 2:m_prod
    if Pcu(i) / Pc(i) < lam_hi
        lam_hi = Pcu(i) / Pc(i);
    end
end
lam_hi = 0.99 * lam_hi;
for iter = 1:200
    lam_mid = (lam_lo + lam_hi) / 2;
    spend_mid = spend_at(lam_mid, Pmu, Psig, Pc, Pcu, Pco);
    if spend_mid > B
        lam_lo = lam_mid;
    else
        lam_hi = lam_mid;
    end
end
lambda = (lam_lo + lam_hi) / 2;
fprintf('%.10g\n', lambda);

spend_c = 0;
profit_c = 0;
for i = 1:m_prod
    cr_i = (Pcu(i) - lambda * Pc(i)) / (Pcu(i) + Pco(i));
    Q_i = Pmu(i) + norminv(cr_i) * Psig(i);
    [sh_c, lf_c, sa_c, profit_i, fill_i, instock_i] = ...
        normal_stats(Q_i, Pmu(i), Psig(i), Pr(i), Pc(i), ...
        Ps(i), Pg(i));
    spend_c = spend_c + Pc(i) * Q_i;
    profit_c = profit_c + profit_i;
    fprintf('%.10g\n', cr_i);
    fprintf('%.10g\n', Q_i);
    fprintf('%.10g\n', Pc(i) * Q_i);
    fprintf('%.10g\n', profit_i);
    fprintf('%.10g\n', fill_i);
    fprintf('%.10g\n', instock_i);
end
fprintf('%.10g\n', spend_c);
fprintf('%.10g\n', profit_c);
fprintf('%.10g\n', B - spend_c);
fprintf('%.10g\n', profit_u - profit_c);
fprintf('%.10g\n', 100 * (1 - profit_c / profit_u));
fprintf('%.10g\n', 100 * spend_c / B);

function [short, left, sales, profit, fill, instock] = ...
        normal_stats(Q, mu, sigma, r, c, s, g)
    % Normal loss-function expectations at stock Q.
    z = (Q - mu) / sigma;
    short = sigma * (normpdf(z) - z * (1 - normcdf(z)));
    left = sigma * (normpdf(z) + z * normcdf(z));
    sales = mu - short;
    profit = r * sales + s * left - c * Q - g * short;
    fill = sales / mu;
    instock = normcdf(z);
end

function [short, left, sales, profit, fill, instock] = ...
        emp_stats(Q, d, pr, r, c, s, g, mean_d)
    % Exact expectations over the discrete support.
    short = 0;
    left = 0;
    sales = 0;
    instock = 0;
    for i = 1:length(d)
        if d(i) > Q
            short = short + pr(i) * (d(i) - Q);
            sales = sales + pr(i) * Q;
        else
            left = left + pr(i) * (Q - d(i));
            sales = sales + pr(i) * d(i);
            instock = instock + pr(i);
        end
    end
    profit = r * sales + s * left - c * Q - g * short;
    fill = sales / mean_d;
end

function spend = spend_at(lambda, Pmu, Psig, Pc, Pcu, Pco)
    % Total purchase spend at budget multiplier lambda.
    spend = 0;
    for i = 1:length(Pmu)
        cr_i = (Pcu(i) - lambda * Pc(i)) / (Pcu(i) + Pco(i));
        Q_i = Pmu(i) + norminv(cr_i) * Psig(i);
        spend = spend + Pc(i) * Q_i;
    end
end
