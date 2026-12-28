% Generalised Wagner-Whitin dynamic lot sizing with
% TIME-VARYING setup and holding costs, initial
% inventory and zero-demand periods.
%
% lotsize.m already covers the classic constant-cost
% problem (one setup K, one holding rate h, zero
% initial stock, demand in every period) against six
% heuristics.  This workflow is the generalisation a
% production planner actually faces:
%   * the setup cost K(t) varies by period (regular
%     shift against overtime changeovers);
%   * the holding rate h(t) rises over the horizon
%     (capital and warehouse pressure);
%   * the horizon opens with I0 = 30 units on hand;
%   * demand is zero in shutdown periods 3 and 6.
% Demand d(t), t = 1..12, is known in advance.  An
% order placed in a period arrives at its start (zero
% lead time), shortages are not allowed, and a unit
% left at the end of period t costs h(t) to carry
% into t + 1.  Each positive order in period t costs
% K(t), whatever its size.  Unit production cost is
% constant and therefore excluded, as in the classic
% model.
%
% Initial stock is netted against the earliest demand
% first, giving net demand net(t); the ending
% inventory of every feasible plan is the same under
% d with I0 on hand as under net with none, so all
% policies are built on net and simulated on d.
%
% The exact optimum is the Wagner-Whitin dynamic
% program generalised to time-varying costs.  F(e) is
% the minimum cost of periods 1..e and
%   F(e) = min over j<=e of F(j-1) + lot(j, e),
%   lot(j, e) = K(j) + sum_{i=j+1}^{e} net(i)
%               * (h(j) + ... + h(i-1)),
% i.e. the last order is in period j and covers
% j..e; a segment with zero net demand needs no
% order and costs nothing.  Zero-inventory ordering
% still holds with time-varying K(t) and h(t), so
% this recursion is exact.  Ties go to the smallest
% j.  The optimal plan is recovered by backtracking.
%
% Policies, in the order printed (ids 1..5):
%   1. LFL (lot-for-lot): order exactly net(t) in
%      every period with positive net demand.
%   2. EOQ fixed interval: the interval
%      P = round(sqrt(2*Kbar/(hbar*dbar))) periods
%      from the horizon averages Kbar, hbar and mean
%      net demand dbar; order at periods 1, 1+P, ...
%      covering the whole interval (skipped when the
%      interval's net demand is zero).
%   3. Silver-Meal, adapted: from an order period t,
%      extend the coverage length L while the average
%      cost per period covered, lot(t, t+L-1)/L with
%      the true time-varying lot cost, strictly falls.
%   4. Least unit cost (LUC), adapted: as Silver-Meal
%      but extend while the cost per unit covered,
%      lot(t, t+L-1)/sum(net(t..t+L-1)), strictly
%      falls.
%   5. Wagner-Whitin exact optimum above.
%
% Three further questions are answered on the same
% instance.  Sensitivity scales the whole K vector
% and then the whole h vector by 0.25, 0.5, 1, 2, 4
% (the EOQ interval is recomputed each time) and
% re-measures the heuristic gaps; only the ratio of
% setup to holding cost can move the schedule, so
% the two sweeps mirror each other.  Flattening asks
% what the time variation is worth: the optimum is
% recomputed with K(t) replaced by Kbar, with h(t)
% replaced by hbar, and with both replaced (the
% classic constant-cost model), and each flattened
% schedule is then priced under the true costs; the
% excess over the true optimum is the regret of
% ignoring the variation.  The planning-horizon
% block solves the truncated problem for horizons
% 2..12 and records the first order quantity: a
% planner who re-solves as the horizon rolls wants
% to know from which horizon the first order stops
% changing, and whether early agreement is final.
%
% Printed values, in order, one per line, %.10g:
%   T; I0; sum d; sum net; mean net demand; Kbar;
%   hbar; EOQ interval sqrt(2*Kbar/(hbar*dbar));
%   its rounding P; number of zero-demand periods;
%   minimum d; maximum d; the rows d, K, h, net
%   (12 each); the value function F(1..12); the
%   argmin last-order period for each F(e).  Then,
%   for each policy 1..5: id; number of orders;
%   order row; ending-inventory row; setup cost;
%   holding cost; total cost; gap over the optimum,
%   absolute; gap in percent.  Then sensitivity:
%   for K scale then h scale, each in
%   [0.25 0.5 1 2 4]: the scale; Wagner-Whitin total
%   cost; its number of orders; its order row; the
%   four heuristic gaps in percent (ids 1..4).
%   Then flattening, scenarios 1..3 (K flat, h flat,
%   both flat): id; optimum cost under the flattened
%   model; its order row; that schedule's cost under
%   the true costs; regret absolute; regret percent.
%   Finally the planning horizon: for each truncated
%   horizon 2..12: horizon; truncated optimum cost;
%   first order quantity; 1 if it equals the full
%   horizon's first order quantity else 0; then the
%   smallest horizon from which the first order
%   quantity never changes again; and the number of
%   times it changes between consecutive horizons.

d = [190 90 0 60 130 0 60 90 80 60 60 150];
Kv = [220 380 380 380 420 380 380 300 340 300 300 420];
hv = [1.5 1.5 1.5 2 2 2 2 2 2.5 2.5 2.5 2.5];
I0 = 30;
T = length(d);
net = net_demand(d, I0);
dbar = sum(net) / T;
Kbar = sum(Kv) / T;
hbar = sum(hv) / T;
eoq_raw = sqrt(2 * Kbar / (hbar * dbar));
P = round(eoq_raw);
if P < 1
    P = 1;
end
zeros_d = 0;
for t = 1:T
    if d(t) == 0
        zeros_d = zeros_d + 1;
    end
end

[ww_cost, ww_ord, F, choice] = ww_solve(net, Kv, hv, T);

fprintf('%.10g\n', T);
fprintf('%.10g\n', I0);
fprintf('%.10g\n', sum(d));
fprintf('%.10g\n', sum(net));
fprintf('%.10g\n', dbar);
fprintf('%.10g\n', Kbar);
fprintf('%.10g\n', hbar);
fprintf('%.10g\n', eoq_raw);
fprintf('%.10g\n', P);
fprintf('%.10g\n', zeros_d);
fprintf('%.10g\n', min(d));
fprintf('%.10g\n', max(d));
for t = 1:T
    fprintf('%.10g\n', d(t));
end
for t = 1:T
    fprintf('%.10g\n', Kv(t));
end
for t = 1:T
    fprintf('%.10g\n', hv(t));
end
for t = 1:T
    fprintf('%.10g\n', net(t));
end
for e = 1:T
    fprintf('%.10g\n', F(e + 1));
end
for e = 1:T
    fprintf('%.10g\n', choice(e + 1));
end

% Policies 1..4 are heuristics on net; 5 is the
% Wagner-Whitin plan.  Every plan is simulated on
% the original demand d with I0 on hand.
for pid = 1:5
    if pid < 5
        ord = heur_orders(pid, net, Kv, hv);
    else
        ord = ww_ord;
    end
    [setup_c, hold_c, total_c, n_ord, end_inv] = ...
        simulate(d, Kv, hv, I0, ord);
    fprintf('%.10g\n', pid);
    fprintf('%.10g\n', n_ord);
    for t = 1:T
        fprintf('%.10g\n', ord(t));
    end
    for t = 1:T
        fprintf('%.10g\n', end_inv(t));
    end
    fprintf('%.10g\n', setup_c);
    fprintf('%.10g\n', hold_c);
    fprintf('%.10g\n', total_c);
    fprintf('%.10g\n', total_c - ww_cost);
    fprintf('%.10g\n', 100 * (total_c / ww_cost - 1));
end

% Sensitivity: scale K, then scale h.  Heuristic
% gaps are re-measured against each scaled optimum;
% the EOQ interval inside heur_orders is recomputed
% from the scaled averages.
scales = [0.25 0.5 1 2 4];
for sweep = 1:2
    for si = 1:5
        sc = scales(si);
        if sweep == 1
            Ks = Kv * sc;
            hs = hv;
        else
            Ks = Kv;
            hs = hv * sc;
        end
        [c_opt, o_opt, F_s, ch_s] = ww_solve(net, Ks, hs, T);
        fprintf('%.10g\n', sc);
        fprintf('%.10g\n', c_opt);
        n_opt = 0;
        for t = 1:T
            if o_opt(t) > 0
                n_opt = n_opt + 1;
            end
        end
        fprintf('%.10g\n', n_opt);
        for t = 1:T
            fprintf('%.10g\n', o_opt(t));
        end
        for pid = 1:4
            ord = heur_orders(pid, net, Ks, hs);
            [setup_c, hold_c, total_c, n_ord, end_inv] = ...
                simulate(d, Ks, hs, I0, ord);
            fprintf('%.10g\n', 100 * (total_c / c_opt - 1));
        end
    end
end

% Flattening: solve under averaged costs, price the
% resulting schedule under the true costs.
for scen = 1:3
    Kf = Kv;
    hf = hv;
    if scen == 1 || scen == 3
        for t = 1:T
            Kf(t) = Kbar;
        end
    end
    if scen == 2 || scen == 3
        for t = 1:T
            hf(t) = hbar;
        end
    end
    [c_flat, o_flat, F_f, ch_f] = ww_solve(net, Kf, hf, T);
    [setup_c, hold_c, total_c, n_ord, end_inv] = ...
        simulate(d, Kv, hv, I0, o_flat);
    fprintf('%.10g\n', scen);
    fprintf('%.10g\n', c_flat);
    for t = 1:T
        fprintf('%.10g\n', o_flat(t));
    end
    fprintf('%.10g\n', total_c);
    fprintf('%.10g\n', total_c - ww_cost);
    fprintf('%.10g\n', 100 * (total_c / ww_cost - 1));
end

% Planning horizon: truncated optima and the first
% order quantity as the horizon rolls out.
first_q = zeros(1, T);
for Tt = 2:T
    [c_tr, o_tr, F_t, ch_t] = ww_solve(net, Kv, hv, Tt);
    fq = 0;
    for t = 1:Tt
        if fq == 0 && o_tr(t) > 0
            fq = o_tr(t);
        end
    end
    first_q(Tt) = fq;
    fprintf('%.10g\n', Tt);
    fprintf('%.10g\n', c_tr);
    fprintf('%.10g\n', fq);
    if fq == ww_ord(1)
        fprintf('%.10g\n', 1);
    else
        fprintf('%.10g\n', 0);
    end
end
stable_from = T;
for Tt = T:-1:2
    if first_q(Tt) == ww_ord(1)
        stable_from = Tt;
    else
        break;
    end
end
flips = 0;
for Tt = 3:T
    if first_q(Tt) ~= first_q(Tt - 1)
        flips = flips + 1;
    end
end
fprintf('%.10g\n', stable_from);
fprintf('%.10g\n', flips);

function net = net_demand(d, I0)
    % Net initial stock against the earliest demand.
    net = d;
    rem = I0;
    for t = 1:length(d)
        take = min(rem, net(t));
        net(t) = net(t) - take;
        rem = rem - take;
    end
end

function c = lot_cost(net, Kv, hv, j, e)
    % Cost of one order in period j covering net
    % demand of periods j..e: setup K(j) plus, for
    % each later period i, net(i) carried through
    % periods j..i-1 at rates h(j)..h(i-1).  A
    % segment with zero net demand needs no order.
    seg = 0;
    for i = j:e
        seg = seg + net(i);
    end
    if seg == 0
        c = 0;
    else
        c = Kv(j);
        carry = 0;
        for i = j + 1:e
            carry = carry + hv(i - 1);
            c = c + net(i) * carry;
        end
    end
end

function [cost, ord, F, choice] = ww_solve(net, Kv, hv, Tt)
    % Generalised Wagner-Whitin program for periods
    % 1..Tt.  F(e+1) is the minimum cost of periods
    % 1..e; choice(e+1) is the argmin last-order
    % period (smallest j on ties).  ord is the
    % backtracked optimal order row, length of net.
    T = length(net);
    F = zeros(1, Tt + 1);
    choice = zeros(1, Tt + 1);
    for e = 1:Tt
        best = -1;
        best_j = 1;
        for j = 1:e
            v = F(j) + lot_cost(net, Kv, hv, j, e);
            if best < 0 || v < best
                best = v;
                best_j = j;
            end
        end
        F(e + 1) = best;
        choice(e + 1) = best_j;
    end
    cost = F(Tt + 1);
    ord = zeros(1, T);
    e = Tt;
    while e > 0
        j = choice(e + 1);
        q = 0;
        for i = j:e
            q = q + net(i);
        end
        if q > 0
            ord(j) = q;
        end
        e = j - 1;
    end
end

function ord = heur_orders(pid, net, Kv, hv)
    % Heuristic order rows on net demand.
    % pid 1 LFL, 2 EOQ fixed interval, 3 Silver-Meal,
    % 4 least unit cost.  Silver-Meal and LUC extend
    % coverage while their average strictly falls,
    % using the true time-varying lot cost.
    T = length(net);
    ord = zeros(1, T);
    if pid == 1
        ord = net;
    elseif pid == 2
        dbar = sum(net) / T;
        Kbar = sum(Kv) / T;
        hbar = sum(hv) / T;
        P = round(sqrt(2 * Kbar / (hbar * dbar)));
        if P < 1
            P = 1;
        end
        t = 1;
        while t <= T
            e = min(T, t + P - 1);
            q = 0;
            for i = t:e
                q = q + net(i);
            end
            if q > 0
                ord(t) = q;
            end
            t = e + 1;
        end
    else
        t = 1;
        while t <= T
            if net(t) == 0
                t = t + 1;
            else
                best_len = 1;
                prev = -1;
                for L = 1:(T - t + 1)
                    c = lot_cost(net, Kv, hv, t, t + L - 1);
                    if pid == 3
                        metric = c / L;
                    else
                        seg = 0;
                        for i = t:(t + L - 1)
                            seg = seg + net(i);
                        end
                        metric = c / seg;
                    end
                    if prev >= 0 && metric >= prev
                        break;
                    end
                    best_len = L;
                    prev = metric;
                end
                q = 0;
                for i = t:(t + best_len - 1)
                    q = q + net(i);
                end
                ord(t) = q;
                t = t + best_len;
            end
        end
    end
end

function [setup_c, hold_c, total_c, n_ord, end_inv] = ...
        simulate(d, Kv, hv, I0, ord)
    % Price an order row on the original demand with
    % I0 on hand: setup K(t) per positive order,
    % holding h(t) per unit of ending inventory.
    T = length(d);
    inv = I0;
    setup_c = 0;
    hold_c = 0;
    n_ord = 0;
    end_inv = zeros(1, T);
    for t = 1:T
        if ord(t) > 0
            setup_c = setup_c + Kv(t);
            n_ord = n_ord + 1;
        end
        inv = inv + ord(t) - d(t);
        end_inv(t) = inv;
        hold_c = hold_c + hv(t) * inv;
    end
    total_c = setup_c + hold_c;
end
