% Dynamic lot-sizing over twelve periods: the Wagner-Whitin
% exact optimum against six textbook heuristics.
%
% Demand d(t), t = 1..12, is known in advance. An order placed
% in a period arrives at its start (zero lead time), shortages
% are not allowed, initial inventory is zero, and a unit left
% at the end of a period costs h to hold into the next. Each
% order (a positive quantity in a period) costs a setup K,
% whatever its size. The cost of a plan is therefore
%   K * (number of orders) + h * (sum of ending inventories).
% The demand series is deliberately lumpy (60 to 190, mean
% 111.25) so that the heuristics genuinely separate: every one
% of the six costs strictly more than the optimum, and no two
% of the six agree with each other.
%
% Policies, in the order printed (ids 1..7):
%   1. LFL (lot-for-lot): order exactly d(t) every period.
%   2. EOQ-based fixed order quantity: with average demand
%      dbar, Q = round(sqrt(2*dbar*K/h)); whenever the stock on
%      hand cannot cover d(t), order the smallest whole number
%      of lots of size Q that covers the shortfall. Leftover
%      stock at the horizon end is possible and is printed.
%   3. POQ (period order quantity): the EOQ interval
%      P = round(sqrt(2*dbar*K/h)/dbar) periods; whenever the
%      stock on hand cannot cover d(t), order enough to cover
%      periods t .. t+P-1 (truncated at the horizon).
%   4. Silver-Meal: from an order period t, extend the coverage
%      length L while the average cost per period covered,
%      (K + h*sum_{i=0}^{L-1} i*d(t+i)) / L, strictly falls;
%      stop at the first increase and order for the best L.
%   5. Least unit cost (LUC): as Silver-Meal, but extend while
%      the cost per unit covered,
%      (K + h*sum_{i=0}^{L-1} i*d(t+i)) / sum_{i=0}^{L-1} d(t+i),
%      strictly falls.
%   6. Part-period balancing (PPB): the economic part-period
%      is EPP = K/h. From an order period t choose the coverage
%      length L whose cumulative holding cost
%      h*sum_{i=0}^{L-1} i*d(t+i) is closest to K (equivalently
%      whose part-periods are closest to EPP); ties go to the
%      shorter coverage. The search stops after the first L
%      whose holding cost exceeds K.
%   7. Wagner-Whitin: the exact dynamic program. F(t) is the
%      minimum cost of periods 1..t and
%        F(t) = min over j<=t of F(j-1) + K
%               + h*sum_{i=j}^{t} (i-j)*d(i),
%      i.e. the last order is in period j and covers j..t
%      (zero-inventory ordering: an order is placed only when
%      stock is zero). Ties go to the smallest j. The optimal
%      plan is recovered by backtracking the argmin choices.
%
% Sensitivity: the whole comparison is repeated with the setup
% cost doubled (K -> 2K) and with the holding cost doubled
% (h -> 2h); in both cases the Wagner-Whitin schedule itself
% moves (fewer, larger orders under 2K; more, smaller orders
% under 2h), and the heuristic gaps are re-measured against
% the shifted optimum.
%
% Printed values, in order: horizon T; total demand; average
% demand; minimum demand; maximum demand; setup cost K;
% holding cost h; economic part-period K/h; EOQ lot size
% sqrt(2*dbar*K/h); its rounding Q; POQ interval P; the demand
% row d(1..12); the cumulative demand row; the Wagner-Whitin
% value function F(1..12) (minimum cost through each period);
% the argmin last-order period for each F(t). Then, for each
% policy 1..7: the policy id; the number of orders; the order
% quantity row; the ending-inventory row; total quantity
% ordered; ending inventory at the horizon; average ending
% inventory; maximum ending inventory; holding unit-periods;
% setup cost; holding cost; total cost. Then the seven gaps
% over the Wagner-Whitin optimum, absolute, in id order, and
% the seven gaps in percent. Then the
% best heuristic id, its total cost and its gap percent; the
% worst heuristic id, its total cost and its gap percent; the
% mean heuristic total cost; the mean heuristic gap percent.
% Finally, for each sensitivity case (2K, then 2h): the setup
% cost used; the holding cost used; the seven policy total
% costs in id order; the seven gaps in percent against that
% case's Wagner-Whitin optimum; the Wagner-Whitin number of
% orders; its order quantity row; its holding unit-periods;
% and its total cost change against the base optimum in
% percent.
d = [140 190 85 75 100 175 60 125 60 75 190 60];
T = length(d);
K = 300;
h = 1.5;
dbar = sum(d) / T;
q_eoq = sqrt(2 * dbar * K / h);
q_round = round(q_eoq);
poq_p = round(q_eoq / dbar);

[ord, F, choice] = make_plans(d, K, h);

fprintf('%.10g\n', T);
fprintf('%.10g\n', sum(d));
fprintf('%.10g\n', dbar);
fprintf('%.10g\n', min(d));
fprintf('%.10g\n', max(d));
fprintf('%.10g\n', K);
fprintf('%.10g\n', h);
fprintf('%.10g\n', K / h);
fprintf('%.10g\n', q_eoq);
fprintf('%.10g\n', q_round);
fprintf('%.10g\n', poq_p);
cum = 0;
for t = 1:T
    fprintf('%.10g\n', d(t));
end
for t = 1:T
    cum = cum + d(t);
    fprintf('%.10g\n', cum);
end
for t = 1:T
    fprintf('%.10g\n', F(t + 1));
end
for t = 1:T
    fprintf('%.10g\n', choice(t + 1));
end

% Simulate every base plan and print its full record.
cost = zeros(1, 7);
for k = 1:7
    inv = 0;
    setups = 0;
    hold_units = 0;
    max_inv = 0;
    end_inv = zeros(1, T);
    for t = 1:T
        if ord(k, t) > 0
            setups = setups + 1;
        end
        inv = inv + ord(k, t) - d(t);
        end_inv(t) = inv;
        hold_units = hold_units + inv;
        if inv > max_inv
            max_inv = inv;
        end
    end
    cost(k) = setups * K + h * hold_units;
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', setups);
    for t = 1:T
        fprintf('%.10g\n', ord(k, t));
    end
    for t = 1:T
        fprintf('%.10g\n', end_inv(t));
    end
    fprintf('%.10g\n', sum(ord(k, :)));
    fprintf('%.10g\n', end_inv(T));
    fprintf('%.10g\n', hold_units / T);
    fprintf('%.10g\n', max_inv);
    fprintf('%.10g\n', hold_units);
    fprintf('%.10g\n', setups * K);
    fprintf('%.10g\n', h * hold_units);
    fprintf('%.10g\n', cost(k));
end
% Gaps need the optimum, so they follow the policy blocks:
% first the seven absolute gaps, then the seven percentages.
for k = 1:7
    fprintf('%.10g\n', cost(k) - cost(7));
end
for k = 1:7
    fprintf('%.10g\n', 100 * (cost(k) / cost(7) - 1));
end

best_id = 1;
worst_id = 1;
for k = 2:6
    if cost(k) < cost(best_id)
        best_id = k;
    end
    if cost(k) > cost(worst_id)
        worst_id = k;
    end
end
fprintf('%.10g\n', best_id);
fprintf('%.10g\n', cost(best_id));
fprintf('%.10g\n', 100 * (cost(best_id) / cost(7) - 1));
fprintf('%.10g\n', worst_id);
fprintf('%.10g\n', cost(worst_id));
fprintf('%.10g\n', 100 * (cost(worst_id) / cost(7) - 1));
mean_heur = sum(cost(1:6)) / 6;
fprintf('%.10g\n', mean_heur);
fprintf('%.10g\n', 100 * (mean_heur / cost(7) - 1));

% Sensitivity: setup doubled, then holding doubled.
scen_K = [2 * K, K];
scen_h = [h, 2 * h];
for s = 1:2
    Ks = scen_K(s);
    hs = scen_h(s);
    [ord_s, F_s, choice_s] = make_plans(d, Ks, hs);
    cost_s = zeros(1, 7);
    setups_s = zeros(1, 7);
    hold_s = zeros(1, 7);
    for k = 1:7
        inv = 0;
        for t = 1:T
            if ord_s(k, t) > 0
                setups_s(k) = setups_s(k) + 1;
            end
            inv = inv + ord_s(k, t) - d(t);
            hold_s(k) = hold_s(k) + inv;
        end
        cost_s(k) = setups_s(k) * Ks + hs * hold_s(k);
    end
    fprintf('%.10g\n', Ks);
    fprintf('%.10g\n', hs);
    for k = 1:7
        fprintf('%.10g\n', cost_s(k));
    end
    for k = 1:7
        fprintf('%.10g\n', 100 * (cost_s(k) / cost_s(7) - 1));
    end
    fprintf('%.10g\n', setups_s(7));
    for t = 1:T
        fprintf('%.10g\n', ord_s(7, t));
    end
    fprintf('%.10g\n', hold_s(7));
    fprintf('%.10g\n', 100 * (cost_s(7) / cost(7) - 1));
end

function [ord, F, choice] = make_plans(d, K, h)
    % Order-quantity matrix, one row per policy id 1..7, plus
    % the Wagner-Whitin value function F (F(t+1) = minimum cost
    % of periods 1..t) and its argmin last-order periods.
    T = length(d);
    dbar = sum(d) / T;
    q_eoq = sqrt(2 * dbar * K / h);
    q_round = round(q_eoq);
    poq_p = round(q_eoq / dbar);
    ord = zeros(7, T);

    ord(1, :) = d;                   % lot-for-lot

    inv = 0;                         % EOQ fixed order quantity
    for t = 1:T
        if inv < d(t)
            lots = ceil((d(t) - inv) / q_round);
            ord(2, t) = lots * q_round;
            inv = inv + ord(2, t);
        end
        inv = inv - d(t);
    end

    inv = 0;                         % period order quantity
    for t = 1:T
        if inv < d(t)
            last = min(T, t + poq_p - 1);
            ord(3, t) = sum(d(t:last)) - inv;
            inv = inv + ord(3, t);
        end
        inv = inv - d(t);
    end

    t = 1;                           % Silver-Meal
    while t <= T
        best_len = 1;
        prev = K;
        hold_units = 0;
        for len = 2:(T - t + 1)
            hold_units = hold_units + (len - 1) * d(t + len - 1);
            avg_cost = (K + h * hold_units) / len;
            if avg_cost < prev
                best_len = len;
                prev = avg_cost;
            else
                break;
            end
        end
        ord(4, t) = sum(d(t:(t + best_len - 1)));
        t = t + best_len;
    end

    t = 1;                           % least unit cost
    while t <= T
        best_len = 1;
        prev = K / d(t);
        hold_units = 0;
        units = d(t);
        for len = 2:(T - t + 1)
            hold_units = hold_units + (len - 1) * d(t + len - 1);
            units = units + d(t + len - 1);
            unit_cost = (K + h * hold_units) / units;
            if unit_cost < prev
                best_len = len;
                prev = unit_cost;
            else
                break;
            end
        end
        ord(5, t) = sum(d(t:(t + best_len - 1)));
        t = t + best_len;
    end

    t = 1;                           % part-period balancing
    while t <= T
        best_len = 1;
        best_diff = K;
        hold_units = 0;
        for len = 2:(T - t + 1)
            hold_units = hold_units + (len - 1) * d(t + len - 1);
            diff = abs(h * hold_units - K);
            if diff < best_diff
                best_len = len;
                best_diff = diff;
            end
            if h * hold_units > K
                break;
            end
        end
        ord(6, t) = sum(d(t:(t + best_len - 1)));
        t = t + best_len;
    end

    F = zeros(1, T + 1);             % Wagner-Whitin program
    choice = zeros(1, T + 1);
    for t = 1:T
        best = Inf;
        best_j = 1;
        for j = 1:t
            hold_units = 0;
            for i = j:t
                hold_units = hold_units + (i - j) * d(i);
            end
            c = F(j) + K + h * hold_units;
            if c < best
                best = c;
                best_j = j;
            end
        end
        F(t + 1) = best;
        choice(t + 1) = best_j;
    end
    t = T;                           % backtrack the optimum
    while t > 0
        j = choice(t + 1);
        ord(7, j) = sum(d(j:t));
        t = j - 1;
    end
end
