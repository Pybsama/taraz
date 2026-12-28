% Capital budgeting as a 0/1 knapsack: twelve indivisible
% projects compete for a budget of 40 (million tomans);
% project i costs w(i) and returns net present value v(i).
% Choose the subset of maximum total NPV within budget.
% Exact dynamic programming over capacity is compared with
% three greedy rules, a 1-swap local search, and the
% fractional (LP-relaxation) upper bound; a capacity sweep
% prices extra budget.
%
% Exact solution: dp(i, c) is the best NPV using some of
% the first i projects with budget c (i = 0..n, c = 0..C),
% dp(i, c) = max(dp(i-1, c), v(i) + dp(i-1, c-w(i))).
% Ties prefer NOT taking project i (strict improvement is
% required to take it), which fixes the recovered subset.
% The table has (n+1)*(C+1) cells; one transition pair is
% evaluated per project and budget level, n*(C+1) in all,
% against 2^n subsets an exhaustive enumeration prices.
%
% Upper bound: the fractional knapsack (LP relaxation)
% takes projects in decreasing v(i)/w(i) order (ties to
% the smallest id), the last one fractionally -- the
% "break item". No 0/1 solution can beat it, so its gap
% above the optimum bounds how much integrality costs.
%
% Greedy methods, in the order printed (ids 1..4). Each
% scans projects in its priority order (ties to the
% smallest id) and takes a project iff it still fits:
%   1. Lightest first: increasing cost w(i).
%   2. Largest NPV first: decreasing v(i).
%   3. Best ratio first: decreasing v(i)/w(i).
%   4. Method 3 improved by best-improvement local search
%      over two move types: add one unselected project
%      that fits, or swap one selected project for one
%      unselected project keeping feasibility. Each round
%      applies the strictly best move found scanning
%      additions first (project id increasing), then swaps
%      (outgoing id, then incoming id, both increasing);
%      ties keep the first move found. Rounds repeat until
%      no strictly improving move exists. The number of
%      applied moves is printed.
%
% Sensitivity: capacities 20, 25, ..., 70 are re-solved
% exactly; for each, the optimal NPV, its used budget,
% the number of projects chosen, the ratio-greedy NPV and
% its gap below that capacity's optimum, and the marginal
% NPV gained over the previous capacity (zero for the
% first) are printed. Two unit shadow prices at the base
% budget close the sweep: opt(C+1)-opt(C) and
% opt(C)-opt(C-1).
%
% Printed values, in order: n; C; the costs w; the NPVs
% v; the ratios v(i)/w(i); total cost; total NPV; the DP
% table size (n+1)*(C+1); the transition count n*(C+1);
% 2^n; the optimal NPV; its used budget; its slack; the
% optimal selection as 0/1 flags; the number chosen; the
% LP bound; its gap above the optimum in percent; the
% break item id; the fraction taken of it; the LP budget
% used. Then, for each method 1..4: the method id; the
% selection flags; its NPV; its used budget; its slack;
% its absolute gap below the optimum; its gap in percent;
% the number of local-search moves (zero for methods
% 1..3). Then the best and worst of methods 1..3 (id, NPV,
% gap percent) and their mean NPV and mean gap percent.
% Finally the capacity sweep described above (eleven rows
% of seven values) and the two unit shadow prices.
w = [12 7 11 8 15 6 9 14 5 10 13 4];
v = [30 18 27 19 36 14 22 31 11 24 29 9];
n = length(w);
C = 40;

[opt, opt_sel, opt_weight] = dp_knapsack(w, v, C);
[lp_bound, break_id, break_frac, lp_weight] = fractional(w, v, C);

fprintf('%.10g\n', n);
fprintf('%.10g\n', C);
for i = 1:n
    fprintf('%.10g\n', w(i));
end
for i = 1:n
    fprintf('%.10g\n', v(i));
end
for i = 1:n
    fprintf('%.10g\n', v(i) / w(i));
end
fprintf('%.10g\n', sum(w));
fprintf('%.10g\n', sum(v));
fprintf('%.10g\n', (n + 1) * (C + 1));
fprintf('%.10g\n', n * (C + 1));
fprintf('%.10g\n', 2^n);
fprintf('%.10g\n', opt);
fprintf('%.10g\n', opt_weight);
fprintf('%.10g\n', C - opt_weight);
for i = 1:n
    fprintf('%.10g\n', opt_sel(i));
end
fprintf('%.10g\n', sum(opt_sel));
fprintf('%.10g\n', lp_bound);
fprintf('%.10g\n', 100 * (lp_bound / opt - 1));
fprintf('%.10g\n', break_id);
fprintf('%.10g\n', break_frac);
fprintf('%.10g\n', lp_weight);

% The four methods: priority keys, larger is earlier.
keys = zeros(3, n);
for i = 1:n
    keys(1, i) = -w(i);
    keys(2, i) = v(i);
    keys(3, i) = v(i) / w(i);
end
sels = zeros(4, n);
moves = zeros(1, 4);
for k = 1:3
    sels(k, :) = greedy(w, v, C, keys(k, :));
end
[sels(4, :), moves(4)] = local_search(w, v, C, sels(3, :));
method_val = zeros(1, 4);
for k = 1:4
    used = 0;
    val = 0;
    for i = 1:n
        if sels(k, i) == 1
            used = used + w(i);
            val = val + v(i);
        end
    end
    method_val(k) = val;
    fprintf('%.10g\n', k);
    for i = 1:n
        fprintf('%.10g\n', sels(k, i));
    end
    fprintf('%.10g\n', val);
    fprintf('%.10g\n', used);
    fprintf('%.10g\n', C - used);
    fprintf('%.10g\n', opt - val);
    fprintf('%.10g\n', 100 * (1 - val / opt));
    fprintf('%.10g\n', moves(k));
end

best_id = 1;
worst_id = 1;
for k = 2:3
    if method_val(k) > method_val(best_id)
        best_id = k;
    end
    if method_val(k) < method_val(worst_id)
        worst_id = k;
    end
end
fprintf('%.10g\n', best_id);
fprintf('%.10g\n', method_val(best_id));
fprintf('%.10g\n', 100 * (1 - method_val(best_id) / opt));
fprintf('%.10g\n', worst_id);
fprintf('%.10g\n', method_val(worst_id));
fprintf('%.10g\n', 100 * (1 - method_val(worst_id) / opt));
mean_val = (method_val(1) + method_val(2) + method_val(3)) / 3;
fprintf('%.10g\n', mean_val);
fprintf('%.10g\n', 100 * (1 - mean_val / opt));

% Sensitivity: exact optimum and ratio greedy by capacity.
prev_opt = 0;
for cap = 20:5:70
    [cap_opt, cap_sel, cap_weight] = dp_knapsack(w, v, cap);
    gsel = greedy(w, v, cap, keys(3, :));
    gval = 0;
    for i = 1:n
        if gsel(i) == 1
            gval = gval + v(i);
        end
    end
    if cap == 20
        marginal = 0;
    else
        marginal = cap_opt - prev_opt;
    end
    fprintf('%.10g\n', cap);
    fprintf('%.10g\n', cap_opt);
    fprintf('%.10g\n', cap_weight);
    fprintf('%.10g\n', sum(cap_sel));
    fprintf('%.10g\n', gval);
    fprintf('%.10g\n', 100 * (1 - gval / cap_opt));
    fprintf('%.10g\n', marginal);
    prev_opt = cap_opt;
end
[opt_plus, sel_plus, weight_plus] = dp_knapsack(w, v, C + 1);
[opt_minus, sel_minus, weight_minus] = dp_knapsack(w, v, C - 1);
fprintf('%.10g\n', opt_plus - opt);
fprintf('%.10g\n', opt - opt_minus);

function [best, sel, used] = dp_knapsack(w, v, C)
    % dp(i+1, c+1): best NPV from the first i projects
    % with budget c. Take project i only on strict gain.
    n = length(w);
    dp = zeros(n + 1, C + 1);
    for i = 1:n
        for c = 0:C
            dp(i + 1, c + 1) = dp(i, c + 1);
            if w(i) <= c && v(i) + dp(i, c - w(i) + 1) > dp(i + 1, c + 1)
                dp(i + 1, c + 1) = v(i) + dp(i, c - w(i) + 1);
            end
        end
    end
    best = dp(n + 1, C + 1);
    sel = zeros(1, n);
    c = C;
    for i = n:-1:1
        if dp(i + 1, c + 1) > dp(i, c + 1)
            sel(i) = 1;
            c = c - w(i);
        end
    end
    used = 0;
    for i = 1:n
        if sel(i) == 1
            used = used + w(i);
        end
    end
end

function order = priority_order(key)
    % Ids sorted by decreasing key, ties to smallest id,
    % by repeated maximum selection.
    n = length(key);
    order = zeros(1, n);
    taken = zeros(1, n);
    for pos = 1:n
        best = 0;
        for i = 1:n
            if taken(i) == 0 && (best == 0 || key(i) > key(best))
                best = i;
            end
        end
        order(pos) = best;
        taken(best) = 1;
    end
end

function sel = greedy(w, v, C, key)
    n = length(w);
    order = priority_order(key);
    sel = zeros(1, n);
    used = 0;
    for pos = 1:n
        i = order(pos);
        if used + w(i) <= C
            sel(i) = 1;
            used = used + w(i);
        end
    end
end

function [bound, break_id, break_frac, used] = fractional(w, v, C)
    % LP relaxation: decreasing ratio, last item fractional.
    n = length(w);
    key = zeros(1, n);
    for i = 1:n
        key(i) = v(i) / w(i);
    end
    order = priority_order(key);
    bound = 0;
    used = 0;
    break_id = 0;
    break_frac = 0;
    for pos = 1:n
        i = order(pos);
        if used + w(i) <= C
            used = used + w(i);
            bound = bound + v(i);
        elseif used < C
            break_id = i;
            break_frac = (C - used) / w(i);
            bound = bound + break_frac * v(i);
            used = C;
        end
    end
end

function [sel, moves] = local_search(w, v, C, sel)
    % Best-improvement add / 1-swap search as specified.
    n = length(w);
    moves = 0;
    improved = 1;
    while improved == 1
        improved = 0;
        used = 0;
        val = 0;
        for i = 1:n
            if sel(i) == 1
                used = used + w(i);
                val = val + v(i);
            end
        end
        best_gain = 0;
        best_out = 0;
        best_in = 0;
        for j = 1:n
            if sel(j) == 0 && used + w(j) <= C && v(j) > best_gain
                best_gain = v(j);
                best_out = 0;
                best_in = j;
            end
        end
        for i = 1:n
            if sel(i) == 1
                for j = 1:n
                    if sel(j) == 0 && used - w(i) + w(j) <= C ...
                            && v(j) - v(i) > best_gain
                        best_gain = v(j) - v(i);
                        best_out = i;
                        best_in = j;
                    end
                end
            end
        end
        if best_gain > 0
            if best_out > 0
                sel(best_out) = 0;
            end
            sel(best_in) = 1;
            moves = moves + 1;
            improved = 1;
        end
    end
end
