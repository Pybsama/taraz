% Perishable inventory with fixed lifetime m:
% periodic-review order-up-to S, FIFO issuing,
% outdating and lost sales -- what ignoring the
% lifetime costs, what LIFO costs, and how waste
% dies as m and demand dispersion move.
%
% Model and timing.  One item, reviewed every
% period, zero lead time.  A unit ordered at the
% start of a period is fresh with lifetime m
% periods including the current one; at the end
% of its m-th period any remainder outdates
% (waste).  Each period: observe on-hand by age,
% order up to S (fresh units arrive at once),
% demand D occurs, issuing is FIFO (oldest
% first) unless the LIFO block says otherwise,
% unmet demand is lost, the oldest cohort's
% remainder outdates, the rest ages one period.
% The state is the age vector of on-hand at
% review: units with 1, 2, ..., m-1 periods of
% life remaining (sum at most S, since the last
% order raised the total to S and demand and
% outdating only remove units).  S is optimised
% inside the order-up-to class only: for m = 2
% an order-up-to policy is optimal (Nahmias and
% Pierskalla 1973), but for general m the
% optimal policy is not of this simple form and
% is found by dynamic programming (Fries 1975;
% Nahmias 1975; review in Nahmias 1982 and in
% Bakker, Riezebos and Teunter 2012).  No claim
% of global optimality is made here.
%
% Exact evaluation of one (S, m).  The age
% vector is a finite Markov chain: from a state
% the order quantity is S minus on-hand, the
% cohorts oldest-to-fresh are known, and each
% demand value leaves a deterministic next age
% vector (leftover stock is the youngest cohorts
% under FIFO, the oldest under LIFO).  The
% transition matrix is built over all age
% vectors with sum at most S and the stationary
% distribution is found by lazy power iteration
% (half-step damping, so periodic chains such as
% constant demand still converge to the cycle
% average) to max change below 1e-14.  Rewards per period:
% waste (oldest cohort remainder), lost sales,
% ending on-hand after outdating, order
% quantity.  Two identities the reader can
% check: lost sales depend only on S, since
% stock after ordering is exactly S, so
% E[lost] = E[(D-S)^+] and stockout probability
% is P(D>S) under either issuing rule; and flow
% balance E[order] = E[D] - E[lost] + E[waste].
% Fill rate is 1 - E[lost]/E[D].  Cost per
% period is h E[ending on-hand] + theta
% E[waste] + pen E[lost], theta the sunk unit
% cost of an outdated unit, pen the lost-margin
% penalty per unit short.  m = 1 is the
% newsvendor repeated: all leftover outdates.
%
% Instance, constructed for this workflow
% (synthetic, not measured): demand Poisson
% with mean mu = 4 per period, truncated at
% Dmax = 20 and renormalised (discarded tail
% printed, below 1e-8); lifetime m = 3; h = 1,
% theta = 6, pen = 19, so the nonperishable
% critical fractile pen/(pen+h) is exactly 0.95.
%
% Comparisons.  (1) Ignoring the lifetime: the
% nonperishable counterpart has ending stock
% (S-D)^+ and no waste, cost h E[(S-D)^+] +
% pen E[(D-S)^+], minimised at the 0.95
% fractile; that S is then run in the true
% perishable system and the penalty read off.
% (2) Cumulative-demand waste approximation
% E[(S-D_m)^+], D_m the sum of m demands: it
% treats the expiring cohort as if shielded by
% the whole stock S for its entire life, but
% the older units ahead of it outdate meanwhile
% and stop shielding it, so on this instance it
% overstates waste on every printed row; the
% slack is printed, no bound is claimed.  (3) LIFO issuing at the same S and
% at its own optimum.  Sweeps: lifetime m in
% 1..6 (S searched on 0..11, and 6..10 for
% m = 6) with waste also read at fixed S = 8;
% five demand laws of mean 4 with variance 0
% (constant 4), 2 (Binomial(8, 0.5)), 4
% (Poisson), 12 (negative binomial r = 2,
% p = 1/3, truncated at 80) and 16 (0 or 8 with
% equal probability), S searched on 0..14 and
% metrics also read at S = 7; waste cost theta
% in [0 3 6 12 24 48] reusing the base table.
%
% Blocks printed, in order, one value per line,
% %.10g:
%   header: mu, m, h, theta, pen, Dmax, demand
%     mean, variance, sd, CV, P(D=0), discarded
%     tail;
%   base table, S = 2..12 at m = 3 FIFO: S,
%     cost, waste, lost, ending on-hand, order,
%     fill rate, stockout prob, waste/order,
%     h part, theta part, pen part;
%   optimum: S*, cost, waste, lost, fill,
%     ending, order, cost(S*-1), cost(S*+1),
%     cost(S*)-cost(S*-1), cost(S*+1)-cost(S*);
%   nonperishable: S_np, predicted cost there,
%     ending there, lost there, fractile,
%     P(D<=S_np), P(D<=S_np-1), S_np-S*, true
%     perishable cost at S_np, waste at S_np,
%     penalty, penalty percent, predicted cost
%     at S*, true minus predicted at S*;
%   cumulative approximation, S in [5 7 8 10]:
%     S, exact waste, approximation, ratio,
%     overestimate percent;
%   LIFO table, S = 5..10: S, cost, waste,
%     lost, ending, order, fill;
%   LIFO optimum: S*_lifo, cost, waste, fill,
%     LIFO cost at FIFO S*, LIFO waste at FIFO
%     S*, waste ratio there, penalty of LIFO
%     optimum vs FIFO optimum, penalty percent;
%   lifetime sweep, m = 1..6: m, S*, cost,
%     waste, lost, fill, ending, order,
%     waste/order, waste at S=8, cost at S=8,
%     waste at S=8 relative to m=1;
%   dispersion sweep, five laws: variance, CV,
%     S*, cost, waste, lost, fill, ending,
%     order, waste at S=7, cost at S=7, fill
%     at S=7, lost at S=7;
%   theta sweep: theta, S*, cost, waste, fill.

mu_d = 4;
m_life = 3;
h = 1;
theta = 6;
pen = 19;
dmax = 20;

dvals = 0:dmax;
probs_raw = poisspdf(dvals, mu_d);
tail = 1 - sum(probs_raw);
probs = probs_raw / sum(probs_raw);
mean_d = sum(dvals .* probs);
var_d = sum(dvals.^2 .* probs) - mean_d^2;

fprintf('%.10g\n', mu_d);
fprintf('%.10g\n', m_life);
fprintf('%.10g\n', h);
fprintf('%.10g\n', theta);
fprintf('%.10g\n', pen);
fprintf('%.10g\n', dmax);
fprintf('%.10g\n', mean_d);
fprintf('%.10g\n', var_d);
fprintf('%.10g\n', sqrt(var_d));
fprintf('%.10g\n', sqrt(var_d) / mean_d);
fprintf('%.10g\n', probs(1));
fprintf('%.10g\n', tail);

% --- base table, m = 3 FIFO, S = 0..12 -----------
s_grid = 0:12;
ns_grid = length(s_grid);
waste_b = zeros(1, ns_grid);
lost_b = zeros(1, ns_grid);
end_b = zeros(1, ns_grid);
order_b = zeros(1, ns_grid);
cost_b = zeros(1, ns_grid);
for i = 1:ns_grid
    out = evaluate(s_grid(i), m_life, dvals, probs, 1);
    waste_b(i) = out(1);
    lost_b(i) = out(2);
    end_b(i) = out(3);
    order_b(i) = out(4);
    cost_b(i) = h * end_b(i) + theta * waste_b(i) ...
        + pen * lost_b(i);
end
for i = 1:ns_grid
    if s_grid(i) >= 2
        fprintf('%.10g\n', s_grid(i));
        fprintf('%.10g\n', cost_b(i));
        fprintf('%.10g\n', waste_b(i));
        fprintf('%.10g\n', lost_b(i));
        fprintf('%.10g\n', end_b(i));
        fprintf('%.10g\n', order_b(i));
        fprintf('%.10g\n', 1 - lost_b(i) / mean_d);
        fprintf('%.10g\n', sum(probs(dvals > s_grid(i))));
        fprintf('%.10g\n', waste_b(i) / order_b(i));
        fprintf('%.10g\n', h * end_b(i));
        fprintf('%.10g\n', theta * waste_b(i));
        fprintf('%.10g\n', pen * lost_b(i));
    end
end
[cost_star, i_star] = min(cost_b);
s_star = s_grid(i_star);
fprintf('%.10g\n', s_star);
fprintf('%.10g\n', cost_star);
fprintf('%.10g\n', waste_b(i_star));
fprintf('%.10g\n', lost_b(i_star));
fprintf('%.10g\n', 1 - lost_b(i_star) / mean_d);
fprintf('%.10g\n', end_b(i_star));
fprintf('%.10g\n', order_b(i_star));
fprintf('%.10g\n', cost_b(i_star - 1));
fprintf('%.10g\n', cost_b(i_star + 1));
fprintf('%.10g\n', cost_star - cost_b(i_star - 1));
fprintf('%.10g\n', cost_b(i_star + 1) - cost_star);

% --- nonperishable counterpart -------------------
end_np = zeros(1, ns_grid);
cost_np = zeros(1, ns_grid);
for i = 1:ns_grid
    end_np(i) = sum(max(s_grid(i) - dvals, 0) .* probs);
    cost_np(i) = h * end_np(i) + pen * lost_b(i);
end
[cost_np_star, i_np] = min(cost_np);
s_np = s_grid(i_np);
fprintf('%.10g\n', s_np);
fprintf('%.10g\n', cost_np_star);
fprintf('%.10g\n', end_np(i_np));
fprintf('%.10g\n', lost_b(i_np));
fprintf('%.10g\n', pen / (pen + h));
fprintf('%.10g\n', sum(probs(dvals <= s_np)));
fprintf('%.10g\n', sum(probs(dvals <= s_np - 1)));
fprintf('%.10g\n', s_np - s_star);
fprintf('%.10g\n', cost_b(i_np));
fprintf('%.10g\n', waste_b(i_np));
fprintf('%.10g\n', cost_b(i_np) - cost_star);
fprintf('%.10g\n', 100 * (cost_b(i_np) / cost_star - 1));
fprintf('%.10g\n', cost_np(i_star));
fprintf('%.10g\n', cost_star - cost_np(i_star));

% --- cumulative-demand waste approximation -------
dm_vals = 0:60;
dm_probs = poisspdf(dm_vals, m_life * mu_d);
dm_probs = dm_probs / sum(dm_probs);
for s_c = [5 7 8 10]
    approx = sum(max(s_c - dm_vals, 0) .* dm_probs);
    exact_w = waste_b(s_c + 1);
    fprintf('%.10g\n', s_c);
    fprintf('%.10g\n', exact_w);
    fprintf('%.10g\n', approx);
    fprintf('%.10g\n', approx / exact_w);
    fprintf('%.10g\n', 100 * (approx / exact_w - 1));
end

% --- LIFO issuing --------------------------------
waste_l = zeros(1, ns_grid);
lost_l = zeros(1, ns_grid);
end_l = zeros(1, ns_grid);
order_l = zeros(1, ns_grid);
cost_l = zeros(1, ns_grid);
for i = 1:ns_grid
    out = evaluate(s_grid(i), m_life, dvals, probs, -1);
    waste_l(i) = out(1);
    lost_l(i) = out(2);
    end_l(i) = out(3);
    order_l(i) = out(4);
    cost_l(i) = h * end_l(i) + theta * waste_l(i) ...
        + pen * lost_l(i);
end
for i = 1:ns_grid
    if s_grid(i) >= 5 && s_grid(i) <= 10
        fprintf('%.10g\n', s_grid(i));
        fprintf('%.10g\n', cost_l(i));
        fprintf('%.10g\n', waste_l(i));
        fprintf('%.10g\n', lost_l(i));
        fprintf('%.10g\n', end_l(i));
        fprintf('%.10g\n', order_l(i));
        fprintf('%.10g\n', 1 - lost_l(i) / mean_d);
    end
end
[cost_l_star, i_l] = min(cost_l);
fprintf('%.10g\n', s_grid(i_l));
fprintf('%.10g\n', cost_l_star);
fprintf('%.10g\n', waste_l(i_l));
fprintf('%.10g\n', 1 - lost_l(i_l) / mean_d);
fprintf('%.10g\n', cost_l(i_star));
fprintf('%.10g\n', waste_l(i_star));
fprintf('%.10g\n', waste_l(i_star) / waste_b(i_star));
fprintf('%.10g\n', cost_l_star - cost_star);
fprintf('%.10g\n', 100 * (cost_l_star / cost_star - 1));

% --- lifetime sweep m = 1..6 ---------------------
waste8_m1 = 0;
for m_s = 1:6
    if m_s <= 5
        s_lo = 0;
        s_hi = 11;
    else
        s_lo = 6;
        s_hi = 10;
    end
    best_cost = 1e100;
    best = zeros(1, 5);
    best_s = 0;
    waste8 = 0;
    cost8 = 0;
    for s_s = s_lo:s_hi
        out = evaluate(s_s, m_s, dvals, probs, 1);
        c_s = h * out(3) + theta * out(1) + pen * out(2);
        if c_s < best_cost
            best_cost = c_s;
            best = out;
            best_s = s_s;
        end
        if s_s == 8
            waste8 = out(1);
            cost8 = c_s;
        end
    end
    if m_s == 1
        waste8_m1 = waste8;
    end
    fprintf('%.10g\n', m_s);
    fprintf('%.10g\n', best_s);
    fprintf('%.10g\n', best_cost);
    fprintf('%.10g\n', best(1));
    fprintf('%.10g\n', best(2));
    fprintf('%.10g\n', 1 - best(2) / mean_d);
    fprintf('%.10g\n', best(3));
    fprintf('%.10g\n', best(4));
    fprintf('%.10g\n', best(1) / best(4));
    fprintf('%.10g\n', waste8);
    fprintf('%.10g\n', cost8);
    fprintf('%.10g\n', waste8 / waste8_m1);
end

% --- dispersion sweep, mean 4, m = 3 -------------
for law = 1:5
    if law == 1
        dv = 4;
        pr = 1;
    elseif law == 2
        dv = 0:8;
        pr = binopdf(dv, 8, 0.5);
    elseif law == 3
        dv = dvals;
        pr = probs;
    elseif law == 4
        dv = 0:80;
        pr = nbinpdf(dv, 2, 1 / 3);
        pr = pr / sum(pr);
    else
        dv = [0 8];
        pr = [0.5 0.5];
    end
    mean_l = sum(dv .* pr);
    var_l = sum(dv.^2 .* pr) - mean_l^2;
    best_cost = 1e100;
    best = zeros(1, 5);
    best_s = 0;
    out7 = zeros(1, 5);
    cost7 = 0;
    for s_s = 0:14
        out = evaluate(s_s, m_life, dv, pr, 1);
        c_s = h * out(3) + theta * out(1) + pen * out(2);
        if c_s < best_cost
            best_cost = c_s;
            best = out;
            best_s = s_s;
        end
        if s_s == 7
            out7 = out;
            cost7 = c_s;
        end
    end
    fprintf('%.10g\n', var_l);
    fprintf('%.10g\n', sqrt(var_l) / mean_l);
    fprintf('%.10g\n', best_s);
    fprintf('%.10g\n', best_cost);
    fprintf('%.10g\n', best(1));
    fprintf('%.10g\n', best(2));
    fprintf('%.10g\n', 1 - best(2) / mean_l);
    fprintf('%.10g\n', best(3));
    fprintf('%.10g\n', best(4));
    fprintf('%.10g\n', out7(1));
    fprintf('%.10g\n', cost7);
    fprintf('%.10g\n', 1 - out7(2) / mean_l);
    fprintf('%.10g\n', out7(2));
end

% --- waste-cost sweep on the base table ----------
for theta_s = [0 3 6 12 24 48]
    cost_t = h * end_b + theta_s * waste_b + pen * lost_b;
    [c_t, i_t] = min(cost_t);
    fprintf('%.10g\n', theta_s);
    fprintf('%.10g\n', s_grid(i_t));
    fprintf('%.10g\n', c_t);
    fprintf('%.10g\n', waste_b(i_t));
    fprintf('%.10g\n', 1 - lost_b(i_t) / mean_d);
end

function out = evaluate(S, m, dvals, probs, policy)
    % Exact stationary metrics [waste, lost,
    % ending on-hand, order, nstates] for
    % order-up-to S, lifetime m, issuing policy
    % +1 FIFO / -1 LIFO.  Age-vector Markov chain,
    % stationary law by power iteration.
    if m == 1
        waste = sum(max(S - dvals, 0) .* probs);
        lost = sum(max(dvals - S, 0) .* probs);
        out = [waste, lost, 0, S, 1];
        return;
    end
    dim = m - 1;
    base = S + 1;
    ncodes = base^dim;
    codes = 0:(ncodes - 1);
    digits = zeros(ncodes, dim);
    tmp = codes';
    for k = 1:dim
        digits(:, k) = mod(tmp, base);
        tmp = floor(tmp / base);
    end
    keep = sum(digits, 2) <= S;
    states = digits(keep, :);
    n = size(states, 1);
    lookup = zeros(ncodes, 1);
    kept_codes = codes(keep);
    lookup(kept_codes + 1) = 1:n;
    cohorts = [states, S - sum(states, 2)];
    P = zeros(n, n);
    rew = zeros(n, 3);
    powers = base .^ (0:(dim - 1));
    rows = (1:n)';
    for j = 1:length(dvals)
        pr = probs(j);
        if pr >= 1e-15
            d = dvals(j);
            rem = max(S - d, 0) * ones(n, 1);
            left = zeros(n, m);
            if policy > 0
                % FIFO: leftover is youngest first.
                for k = m:-1:1
                    left(:, k) = min(cohorts(:, k), rem);
                    rem = rem - left(:, k);
                end
            else
                % LIFO: leftover is oldest first.
                for k = 1:m
                    left(:, k) = min(cohorts(:, k), rem);
                    rem = rem - left(:, k);
                end
            end
            ns = left(:, 2:m);
            code = ns * powers';
            ni = lookup(code + 1);
            lin = rows + (ni - 1) * n;
            P(lin) = P(lin) + pr;
            rew(:, 1) = rew(:, 1) + pr * left(:, 1);
            rew(:, 2) = rew(:, 2) + pr * max(d - S, 0);
            rew(:, 3) = rew(:, 3) + pr * sum(ns, 2);
        end
    end
    pi = zeros(1, n);
    pi(1) = 1;
    done = 0;
    it = 0;
    while done == 0 && it < 2000
        it = it + 1;
        newpi = 0.5 * pi + 0.5 * (pi * P);
        if max(abs(newpi - pi)) < 1e-14
            done = 1;
        end
        pi = newpi;
    end
    out = [pi * rew(:, 1), pi * rew(:, 2), ...
        pi * rew(:, 3), pi * cohorts(:, m), n];
end
