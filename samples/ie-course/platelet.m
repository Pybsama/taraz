% Perishable platelet inventory over a finite
% horizon: exact age-state dynamic programming
% with FIFO issuing, outdating, a fixed order
% cost and storage / supply caps, against
% order-up-to, (s,S), myopic-fractile, fixed-
% quantity and expiry-blind-effective-stock
% heuristics, a nonperishable relaxation bound,
% optimal LIFO issuing, and fourteen sensitivity
% scenarios each re-solved exactly.
%
% This is not the steady-state order-up-to layer
% of perish.m: the horizon is finite, the initial
% stock is aged, ordering carries a fixed cost,
% and the exact policy is a function of the whole
% age vector, not of total stock alone.  The
% question is what that age information, and the
% batching the fixed cost induces, are worth
% against rules that see only total stock.
%
% Model and timing.  T = 10 days.  A unit that
% arrives has m = 4 days of remaining shelf life
% including the arrival day (a synthetic
% remaining-life figure for a tested platelet
% unit, chosen for this workflow, not measured).
% Each morning the age vector x = (x1, x2, x3) is
% observed: units with 1, 2, 3 days of life
% remaining, x1 expiring at the end of today.
% An order q, 0 <= q <= QMAX = 10, arrives at
% once as fresh stock with 4 days remaining,
% subject to total stock after ordering at most
% CAP = 14 (storage).  Demand D then occurs and
% is issued FIFO (oldest first); unmet demand is
% lost at penalty p per unit (emergency supply /
% cancelled procedure, priced, not backlogged).
% Leftover x1 outdates at disposal cost theta
% per unit; the rest ages one day, so tomorrow's
% vector is (leftover x2, leftover x3, leftover
% fresh).  Costs per day: fixed K if q > 0, unit
% c per unit ordered, p per unit short, theta
% per unit outdated, holding h per unit ending
% the day after outdating.  Stock left after day
% T is credited tau per unit (it still serves
% the next horizon), which keeps the finite
% horizon from simply running the shelf empty.
% Initial stock x0 = (3, 2, 1), six units, half
% of them expiring today or tomorrow.
%
% Demand scenarios.  Daily demand is the finite
% scenario law D in {0, ..., 8} with
% probabilities [.02 .07 .15 .22 .24 .16 .09
% .04 .01], mean 3.69.  Days are independent.
% The law is synthetic, chosen for this
% workflow; no hospital demand was measured.
% Parameters, also synthetic: K = 18, c = 6,
% p = 55, theta = 5, h = 0.5, tau = 3.
%
% Exact optimum.  Backward dynamic programming
% over every age vector with total at most CAP
% (680 states at m = 4): V_T(x) = -tau*|x| and
% V_t(x) = min over feasible q of
%   K*[q>0] + c*q + E[ p*short + theta*waste
%     + h*ending + V_{t+1}(x') ],
% the expectation over the nine demand
% scenarios, x' the FIFO age transition.  This
% is the exact optimum of the stated finite-
% horizon problem, not an optimum inside a
% policy class.  Expected metrics (orders,
% waste, shortage, ending stock, stockout days,
% terminal stock, fill rate) come from forward
% propagation of the state distribution under
% the optimal policy, and the printed cost
% components sum to the printed optimum.
%
% Relaxation bound.  Units never expire, waste
% and holding are dropped, everything else
% (fixed and unit cost, shortage penalty,
% terminal credit, caps, demand law, initial
% total) is kept, and the one-dimensional DP
% over total stock is solved exactly.  It is a
% lower bound: mimic any perishable policy's
% orders in the relaxed system and its stock is
% never lower, so shortage is never higher,
% waste and holding are zero there, and the
% terminal credit is never smaller.  Holding
% must be dropped for this argument, since the
% relaxed system ends each day with at least as
% much stock and would otherwise pay more of it.
%
% LIFO comparison.  The same DP with issuing
% youngest-first: the exact optimum under LIFO,
% so the FIFO/LIFO gap prices the issuing rule
% itself, with ordering re-optimised under each.
%
% Heuristics, each evaluated exactly by backward
% recursion over the same age-state transitions
% (no simulation anywhere in this file):
% H1 best order-up-to S, S searched on 0..14,
%    q = clip(S - total, 0, caps);
% H2 best (s,S), s on 0..12, S on s+1..14,
%    order up to S only when total <= s;
% H3 myopic critical-fractile order-up-to:
%    fractile (p-c)/(p-c+c+theta), S_cf the
%    smallest S with P(D<=S) at least the
%    fractile -- a one-period newsvendor rule
%    that sees neither age nor fixed cost;
% H4 fixed quantity q = 4 every day (caps
%    permitting), the rounded-up mean demand;
% H5 expiry-discounted order-up-to: effective
%    stock total - x1 (units expiring today do
%    not count), best S on 0..14 for
%    q = clip(S - effective, 0, caps).
% Gaps are cost over the exact optimum.
%
% Policy structure printed for day 1: for each
% total stock 0..12, how many age vectors have
% that total, the smallest and largest optimal
% q among them, how many order at all, and the
% mean q.  Same total, different q is the age
% information a total-only rule cannot use.
% Age-value examples print V_1 and optimal q at
% eight named age vectors, including (6,0,0)
% against (0,0,6): six units expiring today
% against six with three days left.
%
% Sensitivity, each point re-solved exactly by
% the same DP (scenario 12 changes only the
% initial vector, scenarios 6-7 the shelf life
% and with it the state dimension):
% 1 no fixed cost (K = 0);
% 2 fixed cost doubled (K = 36);
% 3 shortage penalty doubled (p = 110);
% 4 shortage penalty halved (p = 27.5);
% 5 outdating cost quadrupled (theta = 20);
% 6 shelf life m = 3, initial (3,3);
% 7 shelf life m = 5, initial (3,2,1,0) -- the
%   same physical stock, fresh units live a
%   day longer;
% 8 demand shifted up one unit every day;
% 9 heavier-tailed demand law, probabilities
%   [.01 .04 .10 .18 .24 .20 .13 .07 .03];
% 10 storage cap tightened (CAP = 10);
% 11 supply cap tightened (QMAX = 6);
% 12 initial stock all expiring today (6,0,0);
% 13 no terminal credit (tau = 0);
% 14 unit cost doubled (c = 12).
%
% Blocks printed, in order, one value per line,
% %.10g:
%   header: T, m, CAP, QMAX, K, c, p, theta, h,
%     tau, x0 (3), initial total, state count,
%     scenario count, demand mean, variance, sd,
%     CV, demand values (9), probabilities (9),
%     CDF (9);
%   optimum: cost, q on day 1, expected order
%     quantity, expected number of orders,
%     expected waste, expected shortage,
%     expected ending-stock sum, expected
%     stockout days, expected terminal stock,
%     fill rate, cost components (fixed, unit,
%     shortage, waste, holding, terminal credit),
%     component sum, waste per unit ordered,
%     shortage per day, waste per day, stockout
%     probability per day, mean ending stock;
%   bound: nonperishable bound, optimum minus
%     bound, that gap as % of the optimum,
%     bound-optimal q on day 1;
%   LIFO: cost, q day 1, waste, shortage, fill,
%     number of orders, order quantity, gap over
%     FIFO optimum, gap %, waste ratio to FIFO,
%     shortage ratio to FIFO;
%   policy structure, total = 0..12: total,
%     state count, q min, q max, states ordering,
%     mean q;
%   age examples, eight vectors: x1, x2, x3,
%     V_1, optimal q;
%   order-up-to curve, S = 0..14: S, cost, gap,
%     gap %;
%   heuristics H1..H5: index, parameter 1,
%     parameter 2, cost, gap, gap %, waste,
%     shortage, fill, number of orders, order
%     quantity, terminal stock;
%   best (s,S) per s = 0..12: s, best S, cost;
%   sensitivity 1..14: index, cost, q day 1,
%     waste, shortage, fill, number of orders,
%     order quantity, terminal stock.

% Parameter vector:
% [T, m, CAP, QMAX, K, c, p, theta, h, tau]
par0 = [10, 4, 14, 10, 18, 6, 55, 5, 0.5, 3];
dvals = 0:8;
probs = [0.02, 0.07, 0.15, 0.22, 0.24, 0.16, ...
    0.09, 0.04, 0.01];
x0 = [3, 2, 1];
T = par0(1);
CAP = par0(3);
QMAX = par0(4);
mean_d = sum(dvals .* probs);
var_d = sum(dvals.^2 .* probs) - mean_d^2;
cdf_d = zeros(1, 9);
run = 0;
for j = 1:9
    run = run + probs(j);
    cdf_d(j) = run;
end

[out, V0, pol, states, tot, imm, nxt, waste, ...
    shortm, endm] = solve_dp(par0, dvals, probs, ...
    x0, 1);
optcost = out(1);
n = size(states, 1);
i0 = state_index(states, x0);

for i = 1:10
    fprintf('%.10g\n', par0(i));
end
for i = 1:3
    fprintf('%.10g\n', x0(i));
end
fprintf('%.10g\n', sum(x0));
fprintf('%.10g\n', n);
fprintf('%.10g\n', length(dvals));
fprintf('%.10g\n', mean_d);
fprintf('%.10g\n', var_d);
fprintf('%.10g\n', sqrt(var_d));
fprintf('%.10g\n', sqrt(var_d) / mean_d);
for j = 1:9
    fprintf('%.10g\n', dvals(j));
end
for j = 1:9
    fprintf('%.10g\n', probs(j));
end
for j = 1:9
    fprintf('%.10g\n', cdf_d(j));
end

% --- exact optimum -----------------------------
for i = 1:16
    fprintf('%.10g\n', out(i));
end
fprintf('%.10g\n', sum(out(11:16)));
fprintf('%.10g\n', out(5) / out(3));
fprintf('%.10g\n', out(6) / T);
fprintf('%.10g\n', out(5) / T);
fprintf('%.10g\n', out(8) / T);
fprintf('%.10g\n', out(7) / T);

% --- nonperishable relaxation bound ------------
[bnd, bndq] = np_bound(par0, dvals, probs, ...
    sum(x0));
fprintf('%.10g\n', bnd);
fprintf('%.10g\n', optcost - bnd);
fprintf('%.10g\n', 100 * (optcost - bnd) ...
    / optcost);
fprintf('%.10g\n', bndq);

% --- optimal LIFO issuing ----------------------
lout = solve_dp(par0, dvals, probs, x0, -1);
fprintf('%.10g\n', lout(1));
fprintf('%.10g\n', lout(2));
fprintf('%.10g\n', lout(5));
fprintf('%.10g\n', lout(6));
fprintf('%.10g\n', lout(10));
fprintf('%.10g\n', lout(4));
fprintf('%.10g\n', lout(3));
fprintf('%.10g\n', lout(1) - optcost);
fprintf('%.10g\n', 100 * (lout(1) - optcost) ...
    / optcost);
fprintf('%.10g\n', lout(5) / out(5));
fprintf('%.10g\n', lout(6) / out(6));

% --- day-1 policy structure by total stock -----
qday1 = pol(1, :)';
for tt = 0:12
    mask = tot == tt;
    qs = qday1(mask);
    fprintf('%.10g\n', tt);
    fprintf('%.10g\n', sum(mask));
    fprintf('%.10g\n', min(qs));
    fprintf('%.10g\n', max(qs));
    fprintf('%.10g\n', sum(qs > 0));
    fprintf('%.10g\n', sum(qs) / sum(mask));
end

% --- age-value examples ------------------------
examples = [6 0 0; 0 6 0; 0 0 6; 3 2 1; ...
    1 2 3; 5 0 0; 0 0 5; 0 0 0];
for e = 1:8
    idx = state_index(states, examples(e, :));
    fprintf('%.10g\n', examples(e, 1));
    fprintf('%.10g\n', examples(e, 2));
    fprintf('%.10g\n', examples(e, 3));
    fprintf('%.10g\n', V0(idx));
    fprintf('%.10g\n', pol(1, idx));
end

% --- order-up-to curve and heuristic grids -----
scurve = zeros(1, 15);
for S = 0:14
    scurve(S + 1) = eval_rule(1, S, 0, par0, ...
        probs, states, tot, imm, nxt, i0);
    fprintf('%.10g\n', S);
    fprintf('%.10g\n', scurve(S + 1));
    fprintf('%.10g\n', scurve(S + 1) - optcost);
    fprintf('%.10g\n', 100 * (scurve(S + 1) ...
        - optcost) / optcost);
end
[bestS_cost, bi] = min(scurve);
bestS = bi - 1;

bestss_cost = 1e100;
best_s = 0;
best_Ss = 0;
pers = zeros(13, 2);
for s = 0:12
    rowbest = 1e100;
    rowS = 0;
    for S = s + 1:14
        cc = eval_rule(2, s, S, par0, probs, ...
            states, tot, imm, nxt, i0);
        if cc < rowbest
            rowbest = cc;
            rowS = S;
        end
        if cc < bestss_cost
            bestss_cost = cc;
            best_s = s;
            best_Ss = S;
        end
    end
    pers(s + 1, 1) = rowS;
    pers(s + 1, 2) = rowbest;
end

fractile = (par0(7) - par0(6)) / (par0(7) ...
    - par0(6) + par0(6) + par0(8));
S_cf = 8;
for S = 0:8
    if cdf_d(S + 1) >= fractile && S_cf == 8
        S_cf = S;
    end
end

besteff_cost = 1e100;
bestSeff = 0;
for S = 0:14
    cc = eval_rule(5, S, 0, par0, probs, states, ...
        tot, imm, nxt, i0);
    if cc < besteff_cost
        besteff_cost = cc;
        bestSeff = S;
    end
end

% H1..H5: mode, parameter 1, parameter 2
hpar = [1, bestS, 0; 2, best_s, best_Ss; ...
    1, S_cf, fractile; 4, 4, 0; 5, bestSeff, 0];
for hh = 1:5
    mode = hpar(hh, 1);
    a = hpar(hh, 2);
    b = hpar(hh, 3);
    if hh == 3
        bpar = 0;
    else
        bpar = b;
    end
    hcost = eval_rule(mode, a, bpar, par0, probs, ...
        states, tot, imm, nxt, i0);
    qv = rule_qv(mode, a, bpar, par0, states, tot);
    met = forward_metrics(ones(T, 1) * qv', par0, ...
        dvals, probs, tot, nxt, waste, shortm, ...
        endm, i0);
    fprintf('%.10g\n', hh);
    fprintf('%.10g\n', a);
    fprintf('%.10g\n', b);
    fprintf('%.10g\n', hcost);
    fprintf('%.10g\n', hcost - optcost);
    fprintf('%.10g\n', 100 * (hcost - optcost) ...
        / optcost);
    fprintf('%.10g\n', met(3));
    fprintf('%.10g\n', met(4));
    fprintf('%.10g\n', met(8));
    fprintf('%.10g\n', met(2));
    fprintf('%.10g\n', met(1));
    fprintf('%.10g\n', met(7));
end

for s = 0:12
    fprintf('%.10g\n', s);
    fprintf('%.10g\n', pers(s + 1, 1));
    fprintf('%.10g\n', pers(s + 1, 2));
end

% --- sensitivity, exact each point -------------
for scen = 1:14
    par = par0;
    dv = dvals;
    pr = probs;
    xs = x0;
    if scen == 1
        par(5) = 0;
    elseif scen == 2
        par(5) = 36;
    elseif scen == 3
        par(7) = 110;
    elseif scen == 4
        par(7) = 27.5;
    elseif scen == 5
        par(8) = 20;
    elseif scen == 6
        par(2) = 3;
        xs = [3, 3];
    elseif scen == 7
        par(2) = 5;
        xs = [3, 2, 1, 0];
    elseif scen == 8
        dv = dvals + 1;
    elseif scen == 9
        pr = [0.01, 0.04, 0.10, 0.18, 0.24, ...
            0.20, 0.13, 0.07, 0.03];
    elseif scen == 10
        par(3) = 10;
    elseif scen == 11
        par(4) = 6;
    elseif scen == 12
        xs = [6, 0, 0];
    elseif scen == 13
        par(10) = 0;
    elseif scen == 14
        par(6) = 12;
    end
    sout = solve_dp(par, dv, pr, xs, 1);
    fprintf('%.10g\n', scen);
    fprintf('%.10g\n', sout(1));
    fprintf('%.10g\n', sout(2));
    fprintf('%.10g\n', sout(5));
    fprintf('%.10g\n', sout(6));
    fprintf('%.10g\n', sout(10));
    fprintf('%.10g\n', sout(4));
    fprintf('%.10g\n', sout(3));
    fprintf('%.10g\n', sout(9));
end

function idx = state_index(states, x)
    n = size(states, 1);
    match = sum(abs(states - ones(n, 1) * x), 2);
    found = find(match == 0);
    idx = found(1);
end

function [states, tot, nxt, waste, shortm, ...
        endm, imm] = build_all(par, dvals, probs, ...
        policy)
    % Age states and one-day transitions.
    % nxt / waste / shortm / endm are n by
    % (QMAX+1)*nd; column q*nd+j is order q
    % under demand scenario j.  Infeasible q
    % (total + q > CAP) get a dummy transition
    % and immediate cost 1e18, so they are never
    % chosen; q = 0 is always feasible.
    m = par(2);
    CAP = par(3);
    QMAX = par(4);
    K = par(5);
    c = par(6);
    p = par(7);
    theta = par(8);
    h = par(9);
    dim = m - 1;
    base = CAP + 1;
    ncodes = base^dim;
    codes = 0:(ncodes - 1);
    digits = zeros(ncodes, dim);
    tmp = codes';
    for k = 1:dim
        digits(:, k) = mod(tmp, base);
        tmp = floor(tmp / base);
    end
    keep = sum(digits, 2) <= CAP;
    states = digits(keep, :);
    n = size(states, 1);
    tot = sum(states, 2);
    lookup = zeros(ncodes, 1);
    kept = codes(keep);
    lookup(kept + 1) = (1:n)';
    powers = base .^ (0:(dim - 1));
    nd = length(dvals);
    ncol = (QMAX + 1) * nd;
    nxt = zeros(n, ncol);
    waste = zeros(n, ncol);
    shortm = zeros(n, ncol);
    endm = zeros(n, ncol);
    for q = 0:QMAX
        cohorts = [states, q * ones(n, 1)];
        coh_tot = tot + q;
        for j = 1:nd
            d = dvals(j);
            rem = max(coh_tot - d, 0);
            left = zeros(n, m);
            r = rem;
            if policy > 0
                % FIFO: leftover is youngest first.
                for k = m:-1:1
                    left(:, k) = min(cohorts(:, k), r);
                    r = r - left(:, k);
                end
            else
                % LIFO: leftover is oldest first.
                for k = 1:m
                    left(:, k) = min(cohorts(:, k), r);
                    r = r - left(:, k);
                end
            end
            ns = left(:, 2:m);
            code = ns * powers';
            ni = lookup(code + 1);
            ni(ni == 0) = 1;
            col = q * nd + j;
            nxt(:, col) = ni;
            waste(:, col) = left(:, 1);
            shortm(:, col) = max(d - coh_tot, 0);
            endm(:, col) = sum(ns, 2);
        end
    end
    imm = zeros(n, QMAX + 1);
    for q = 0:QMAX
        cols = q * nd + (1:nd);
        imm(:, q + 1) = K * (q > 0) + c * q ...
            + (p * shortm(:, cols) ...
            + theta * waste(:, cols) ...
            + h * endm(:, cols)) * probs';
        imm(tot + q > CAP, q + 1) = 1e18;
    end
end

function met = forward_metrics(qvmat, par, ...
        dvals, probs, tot, nxt, waste, shortm, ...
        endm, i0)
    % Expected metrics under a day-by-state order
    % matrix qvmat (T by n), by exact forward
    % propagation of the state distribution.
    % met = [order qty, number of orders, waste,
    % shortage, ending-stock sum, stockout days,
    % terminal stock, fill rate]
    T = par(1);
    n = length(tot);
    nd = length(dvals);
    rows = (1:n)';
    dist = zeros(n, 1);
    dist(i0) = 1;
    met = zeros(1, 8);
    for t = 1:T
        qv = qvmat(t, :)';
        met(1) = met(1) + sum(dist .* qv);
        met(2) = met(2) + sum(dist .* (qv > 0));
        ndist = zeros(n, 1);
        for j = 1:nd
            lin = rows + (qv * nd + j - 1) * n;
            met(3) = met(3) + probs(j) ...
                * sum(dist .* waste(lin));
            met(4) = met(4) + probs(j) ...
                * sum(dist .* shortm(lin));
            met(5) = met(5) + probs(j) ...
                * sum(dist .* endm(lin));
            met(6) = met(6) + probs(j) ...
                * sum(dist .* (shortm(lin) > 0));
            ndist = ndist + accumarray(nxt(lin), ...
                dist * probs(j), [n, 1]);
        end
        dist = ndist;
    end
    met(7) = sum(dist .* tot);
    met(8) = 1 - met(4) / (T * sum(dvals .* probs));
end

function [out, V0, pol, states, tot, imm, nxt, ...
        waste, shortm, endm] = solve_dp(par, ...
        dvals, probs, x0, policy)
    % Exact finite-horizon DP.  out = [cost,
    % q day 1, order qty, number of orders, waste,
    % shortage, ending-stock sum, stockout days,
    % terminal stock, fill rate, fixed, unit,
    % shortage, waste, holding, terminal credit]
    % with the last six summing to the cost.
    T = par(1);
    QMAX = par(4);
    tau = par(10);
    [states, tot, nxt, waste, shortm, endm, imm] ...
        = build_all(par, dvals, probs, policy);
    n = size(states, 1);
    nd = length(dvals);
    i0 = state_index(states, x0);
    V = -tau * tot;
    pol = zeros(T, n);
    for t = T:-1:1
        Q = zeros(n, QMAX + 1);
        for q = 0:QMAX
            cols = q * nd + (1:nd);
            Q(:, q + 1) = imm(:, q + 1) ...
                + V(nxt(:, cols)) * probs';
        end
        [V, qi] = min(Q, [], 2);
        pol(t, :) = (qi - 1)';
    end
    V0 = V;
    met = forward_metrics(pol, par, dvals, probs, ...
        tot, nxt, waste, shortm, endm, i0);
    comp = [par(5) * met(2), par(6) * met(1), ...
        par(7) * met(4), par(8) * met(3), ...
        par(9) * met(5), -tau * met(7)];
    out = [V0(i0), pol(1, i0), met(1), met(2), ...
        met(3), met(4), met(5), met(6), met(7), ...
        met(8), comp];
end

function qv = rule_qv(mode, a, b, par, states, tot)
    % Stationary heuristic order per state.
    % mode 1: order up to a.  mode 2: (a, b) =
    % (s, S).  mode 4: fixed quantity a.
    % mode 5: order up to a on effective stock
    % total - x1.
    CAP = par(3);
    QMAX = par(4);
    capq = min(QMAX, CAP - tot);
    if mode == 1
        qv = min(max(a - tot, 0), capq);
    elseif mode == 2
        qv = (tot <= a) .* min(max(b - tot, 0), capq);
    elseif mode == 4
        qv = min(a, capq);
    else
        eff = tot - states(:, 1);
        qv = min(max(a - eff, 0), capq);
    end
end

function cost = eval_rule(mode, a, b, par, probs, ...
        states, tot, imm, nxt, i0)
    % Exact expected cost of a stationary rule by
    % backward recursion over the age states.
    T = par(1);
    tau = par(10);
    n = length(tot);
    nd = length(probs);
    rows = (1:n)';
    qv = rule_qv(mode, a, b, par, states, tot);
    V = -tau * tot;
    for t = 1:T
        Vn = imm(rows + qv * n);
        for j = 1:nd
            Vn = Vn + probs(j) ...
                * V(nxt(rows + (qv * nd + j - 1) * n));
        end
        V = Vn;
    end
    cost = V(i0);
end

function [bnd, bndq] = np_bound(par, dvals, ...
        probs, tot0)
    % Nonperishable relaxation: no expiry, no
    % waste, no holding; one-dimensional DP over
    % total stock.  Lower bound, see header.
    T = par(1);
    CAP = par(3);
    QMAX = par(4);
    K = par(5);
    c = par(6);
    p = par(7);
    tau = par(10);
    V = -tau * (0:CAP)';
    qi = ones(CAP + 1, 1);
    for t = T:-1:1
        Q = 1e18 * ones(CAP + 1, QMAX + 1);
        for s = 0:CAP
            for q = 0:QMAX
                if s + q <= CAP
                    endv = max(s + q - dvals, 0);
                    Q(s + 1, q + 1) = K * (q > 0) ...
                        + c * q + p * sum( ...
                        max(dvals - s - q, 0) ...
                        .* probs) + sum( ...
                        V(endv + 1)' .* probs);
                end
            end
        end
        [V, qi] = min(Q, [], 2);
    end
    bnd = V(tot0 + 1);
    bndq = qi(tot0 + 1) - 1;
end
