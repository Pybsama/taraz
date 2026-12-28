% Periodic-review (s,S) inventory: exact optimum vs heuristics.
% One item, reviewed every period, zero lead time: at the start
% of a period the inventory position x is observed; an (s,S)
% policy orders up to S if x <= s and orders nothing otherwise.
% Demand D in a period is Poisson(lam), independent across
% periods; unmet demand is backordered. Costs per period: a
% fixed setup K if an order is placed, holding h per unit of
% ending inventory, penalty p per unit of ending backorders.
% By Scarf's theorem an optimal policy for this average-cost
% problem has (s,S) form, so the exact optimum is the cheapest
% (s,S) pair; it is found here by evaluating every pair in a
% grid that contains it strictly inside.
%
% Exact average cost of one (s,S) pair, by renewal cycles. A
% cycle starts with the order that raises the position to S and
% ends at the next review whose position is <= s. Let tau(y) be
% the expected number of periods remaining in the cycle when a
% period starts with y units on hand (s < y <= S), and let
% g(y) = h E[max(y-D,0)] + p E[max(D-y,0)] be the expected
% holding-plus-penalty cost of that period. Then
%   tau(y) = 1 + sum_d P(D=d) tau(y-d),
%   C(y)   = g(y) + sum_d P(D=d) C(y-d),
% where terms with y-d <= s drop out (the cycle has ended) and
% the d = 0 term is moved to the left side, dividing by
% 1 - P(D=0). Both recursions run from y = s+1 up to S, since
% y-d < y for d >= 1. The average cost per period is
% (K + C(S)) / tau(S): one setup per cycle. The same recursion
% with per-period rewards E[max(y-D,0)] (ending inventory),
% E[max(D-y,0)] (ending backorders, equal to units short in
% the period whenever y >= 0) and P(D <= y) (no stockout)
% gives their cycle totals; dividing by tau(S) gives per-period
% averages. Demand is truncated at Dmax and renormalised; the
% discarded tail P(D > Dmax) is printed and is below 1e-9.
%
% Compared against the optimum:
%   1. Best base-stock policy (order up to S every period,
%      i.e. s = S-1, S optimised): it orders in every period
%      with positive demand, so its S is the newsvendor
%      quantile at critical fractile
%      p/(p+h), also printed with its one-period cost g.
%   2. EOQ heuristic: order quantity Q = round(sqrt(2 K lam/h))
%      from the EOQ formula at mean demand, reorder point s set
%      to the same newsvendor quantile, S = s + Q.
%
% Printed values, in order: lam; K; h; p; Dmax; discarded
% demand tail; mean of the truncated demand; critical fractile
% p/(p+h); newsvendor level; its one-period cost g; EOQ
% quantity before and after rounding; grid s range (low, high)
% and S maximum; number of (s,S) pairs evaluated; runner-up
% average cost in the grid; then for the optimal (s,S), the
% best base-stock and the EOQ heuristic in that order: s; S;
% average cost per period; expected cycle length; orders per
% period; average order quantity; average ending inventory;
% expected units short per period; fill rate (percent);
% probability of no stockout in a period (percent); setup,
% holding and penalty cost per period; finally the base-stock
% and EOQ gaps over the optimum (absolute and in percent).
lam = 10;
K = 30;
h = 1;
p = 19;
Dmax = 35;
s_min = -5;
s_max = 30;
S_max = 50;

% Poisson demand pmf by recurrence, truncated and renormalised.
pmf = zeros(1, Dmax + 1);        % pmf(d+1) = P(D = d)
pmf(1) = exp(-lam);
for d = 1:Dmax
    pmf(d + 1) = pmf(d) * lam / d;
end
tail = 1 - sum(pmf);
pmf = pmf / sum(pmf);
mean_d = 0;
for d = 0:Dmax
    mean_d = mean_d + d * pmf(d + 1);
end

% Per-period expected rewards for starting level y, stored at
% index y - y_min + 1.
y_min = -10;
y_max = 60;
ny = y_max - y_min + 1;
g_cost = zeros(1, ny);           % h E[(y-D)+] + p E[(D-y)+]
r_inv = zeros(1, ny);            % E[(y-D)+]
r_short = zeros(1, ny);          % E[(D-y)+]
r_nostock = zeros(1, ny);        % P(D <= y)
for y = y_min:y_max
    ei = 0;
    es = 0;
    pn = 0;
    for d = 0:Dmax
        ei = ei + pmf(d + 1) * max(y - d, 0);
        es = es + pmf(d + 1) * max(d - y, 0);
        if d <= y
            pn = pn + pmf(d + 1);
        end
    end
    g_cost(y - y_min + 1) = h * ei + p * es;
    r_inv(y - y_min + 1) = ei;
    r_short(y - y_min + 1) = es;
    r_nostock(y - y_min + 1) = pn;
end

% Newsvendor level: smallest y with P(D <= y) >= p/(p+h).
cf = p / (p + h);
s_nv = y_max;
for y = y_min:y_max
    if r_nostock(y - y_min + 1) >= cf
        s_nv = y;
        break;
    end
end
q_eoq = sqrt(2 * K * lam / h);
q_round = round(q_eoq);

% Exact optimum over the (s,S) grid, with the runner-up cost.
best_cost = Inf;
second_cost = Inf;
best_s = 0;
best_S = 0;
n_policies = 0;
for s = s_min:s_max
    for S = s + 1:S_max
        c = policy_cost(s, S, pmf, g_cost, y_min, Dmax, K);
        n_policies = n_policies + 1;
        if c < best_cost
            second_cost = best_cost;
            best_cost = c;
            best_s = s;
            best_S = S;
        elseif c < second_cost
            second_cost = c;
        end
    end
end

% Best base-stock policy: s = S - 1, S optimised on its own.
bs_cost = Inf;
bs_S = 0;
for S = s_min + 1:S_max
    c = policy_cost(S - 1, S, pmf, g_cost, y_min, Dmax, K);
    if c < bs_cost
        bs_cost = c;
        bs_S = S;
    end
end

% EOQ heuristic pair.
eoq_s = s_nv;
eoq_S = s_nv + q_round;

fprintf('%.10g\n', lam);
fprintf('%.10g\n', K);
fprintf('%.10g\n', h);
fprintf('%.10g\n', p);
fprintf('%.10g\n', Dmax);
fprintf('%.10g\n', tail);
fprintf('%.10g\n', mean_d);
fprintf('%.10g\n', cf);
fprintf('%.10g\n', s_nv);
fprintf('%.10g\n', g_cost(s_nv - y_min + 1));
fprintf('%.10g\n', q_eoq);
fprintf('%.10g\n', q_round);
fprintf('%.10g\n', s_min);
fprintf('%.10g\n', s_max);
fprintf('%.10g\n', S_max);
fprintf('%.10g\n', n_policies);
fprintf('%.10g\n', second_cost);
[opt_cost] = print_policy(best_s, best_S, pmf, g_cost, r_inv, ...
    r_short, r_nostock, y_min, Dmax, K, h, p, lam);
[bs_cost2] = print_policy(bs_S - 1, bs_S, pmf, g_cost, r_inv, ...
    r_short, r_nostock, y_min, Dmax, K, h, p, lam);
[eoq_cost] = print_policy(eoq_s, eoq_S, pmf, g_cost, r_inv, ...
    r_short, r_nostock, y_min, Dmax, K, h, p, lam);
fprintf('%.10g\n', bs_cost2 - opt_cost);
fprintf('%.10g\n', 100 * (bs_cost2 / opt_cost - 1));
fprintf('%.10g\n', eoq_cost - opt_cost);
fprintf('%.10g\n', 100 * (eoq_cost / opt_cost - 1));

function [cost] = policy_cost(s, S, pmf, g_cost, y_min, Dmax, K)
    % Lean cycle recursion: expected length and cost only.
    m = S - s;
    tau_y = zeros(1, m);
    c_y = zeros(1, m);
    for y = s + 1:S
        t_acc = 1;
        c_acc = g_cost(y - y_min + 1);
        d_lim = min(Dmax, y - s - 1);
        for d = 1:d_lim
            w = pmf(d + 1);
            t_acc = t_acc + w * tau_y(y - d - s);
            c_acc = c_acc + w * c_y(y - d - s);
        end
        tau_y(y - s) = t_acc / (1 - pmf(1));
        c_y(y - s) = c_acc / (1 - pmf(1));
    end
    cost = (K + c_y(m)) / tau_y(m);
end

function [cost, tau, avg_inv, avg_short, p_nostock] = ...
        policy_eval(s, S, pmf, g_cost, r_inv, r_short, ...
        r_nostock, y_min, Dmax, K)
    % Cycle recursions for y = s+1 .. S, stored at index y - s.
    m = S - s;
    tau_y = zeros(1, m);
    c_y = zeros(1, m);
    inv_y = zeros(1, m);
    short_y = zeros(1, m);
    nostock_y = zeros(1, m);
    for y = s + 1:S
        t_acc = 1;
        c_acc = g_cost(y - y_min + 1);
        i_acc = r_inv(y - y_min + 1);
        sh_acc = r_short(y - y_min + 1);
        ns_acc = r_nostock(y - y_min + 1);
        d_lim = min(Dmax, y - s - 1);
        for d = 1:d_lim
            w = pmf(d + 1);
            t_acc = t_acc + w * tau_y(y - d - s);
            c_acc = c_acc + w * c_y(y - d - s);
            i_acc = i_acc + w * inv_y(y - d - s);
            sh_acc = sh_acc + w * short_y(y - d - s);
            ns_acc = ns_acc + w * nostock_y(y - d - s);
        end
        tau_y(y - s) = t_acc / (1 - pmf(1));
        c_y(y - s) = c_acc / (1 - pmf(1));
        inv_y(y - s) = i_acc / (1 - pmf(1));
        short_y(y - s) = sh_acc / (1 - pmf(1));
        nostock_y(y - s) = ns_acc / (1 - pmf(1));
    end
    tau = tau_y(m);
    cost = (K + c_y(m)) / tau;
    avg_inv = inv_y(m) / tau;
    avg_short = short_y(m) / tau;
    p_nostock = nostock_y(m) / tau;
end

function [cost] = print_policy(s, S, pmf, g_cost, r_inv, ...
        r_short, r_nostock, y_min, Dmax, K, h, p, lam)
    [cost, tau, avg_inv, avg_short, p_nostock] = ...
        policy_eval(s, S, pmf, g_cost, r_inv, r_short, ...
        r_nostock, y_min, Dmax, K);
    fprintf('%.10g\n', s);
    fprintf('%.10g\n', S);
    fprintf('%.10g\n', cost);
    fprintf('%.10g\n', tau);
    fprintf('%.10g\n', 1 / tau);
    fprintf('%.10g\n', lam * tau);
    fprintf('%.10g\n', avg_inv);
    fprintf('%.10g\n', avg_short);
    fprintf('%.10g\n', 100 * (1 - avg_short / lam));
    fprintf('%.10g\n', 100 * p_nostock);
    fprintf('%.10g\n', K / tau);
    fprintf('%.10g\n', h * avg_inv);
    fprintf('%.10g\n', p * avg_short);
end
