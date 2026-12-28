% Reliability redundancy allocation: exact enumeration against
% greedy marginal-gain rules and swap local search.
%
% A system has five subsystems in series; the system works
% only if every subsystem works. Subsystem i may carry
% k(i) = 1..4 identical units in parallel (active redundancy,
% independent failures), so its reliability is
%     R_i(k) = 1 - (1 - r(i))^k
% and the system reliability is the product of the five
% subsystem reliabilities. One unit of subsystem i costs
% c(i) (thousand monetary units) and weighs w(i) (kg); the
% allocation must respect a budget B and a weight limit W.
% The instance is chosen so the two constraints pull in
% different directions: at the optimum the weight limit is
% exactly binding while the budget has slack, the cheapest-
% first greedy rule is worse than simply doubling every
% subsystem, and swap local search reaches the optimum from
% one greedy start but is trapped at a local optimum from
% two others.
%
% Exact solution: enumerate all 4^5 = 1024 allocations,
% keep the feasible ones, and take the largest system
% reliability (ties keep the lexicographically first
% allocation; the optimum here is in fact unique). The
% second-best feasible reliability is also tracked.
%
% Methods, in the order printed (ids 1..7):
%   1. Equal allocation: k(i) = 2 for every subsystem.
%   2. Greedy by marginal log-reliability per unit cost:
%      start from k(i) = 1 and repeatedly add the unit with
%      the largest [log R_i(k+1) - log R_i(k)] / c(i) among
%      additions that stay feasible (ties to the smallest
%      subsystem id); stop when no addition is feasible.
%   3. The same greedy rule per unit weight, / w(i).
%   4. The same greedy rule per normalised resource use,
%      / (c(i)/B + w(i)/W).
%   5. Swap local search from method 2.
%   6. Swap local search from method 3.
%   7. Swap local search from method 1.
%      Local search is best-improvement over two moves:
%      add one unit to a subsystem below the cap of 4, or
%      move one unit from a subsystem with k(i) > 1 to a
%      different subsystem below the cap. At each step the
%      feasible move with the largest resulting system
%      reliability is taken (additions scanned before swaps,
%      subsystem ids increasing, strict improvement only);
%      the search stops when no feasible move improves.
%
% Gaps are reported on unreliability, 1 - R, not on R
% itself: a method whose failure probability is x percent
% above the optimal failure probability prints gap x. Near
% R = 0.91 a seemingly tiny reliability shortfall is a
% large relative increase in failure probability, which is
% the quantity a reliability engineer budgets.
%
% Sensitivity: the exact problem is re-solved for weight
% limits 43, 48, 53, 58, 63, 68 at the fixed budget, and
% for budgets 108, 118, 128, 138, 148 at the fixed weight
% limit, printing the optimal allocation each time so the
% binding constraint can be read off the frontier.
%
% Printed values, in order: the number of subsystems n; the
% unit cap kmax; the budget B; the weight limit W; the unit
% reliabilities r(1..5); the unit costs c(1..5); the unit
% weights w(1..5); the baseline (k = 1 everywhere)
% reliability, cost and weight; the all-cap (k = 4
% everywhere, infeasible) reliability, cost and weight; the
% total number of allocations 4^5; the number of feasible
% allocations; the optimal reliability; the optimal
% allocation k(1..5); its cost; its weight; the budget
% slack; the weight slack; the optimal unreliability; the
% five subsystem reliabilities at the optimum; the weakest
% subsystem id at the optimum and its reliability; the
% second-best feasible reliability and its unreliability
% gap over the optimum in percent. Then, for each method
% 1..7: the method id; its allocation k(1..5); its
% reliability; its cost; its weight; its unreliability gap
% over the optimum in percent; its step count (greedy
% additions for methods 2..4, local-search moves for
% methods 5..7, zero for method 1). Then the best method
% id and reliability, the worst method id and reliability.
% Finally the weight sensitivity (six rows) and the budget
% sensitivity (five rows); each row prints the varied
% limit, the optimal reliability, the optimal allocation
% k(1..5), its cost, its weight and the feasible count.
r = [0.92 0.79 0.80 0.93 0.94];
c = [19 14 7 9 5];
w = [4 4 2 13 6];
B = 138;
W = 58;
n = length(r);
kmax = 4;

fprintf('%.10g\n', n);
fprintf('%.10g\n', kmax);
fprintf('%.10g\n', B);
fprintf('%.10g\n', W);
for i = 1:n
    fprintf('%.10g\n', r(i));
end
for i = 1:n
    fprintf('%.10g\n', c(i));
end
for i = 1:n
    fprintf('%.10g\n', w(i));
end

base_k = ones(1, n);
fprintf('%.10g\n', sys_rel(r, base_k));
fprintf('%.10g\n', alloc_sum(c, base_k));
fprintf('%.10g\n', alloc_sum(w, base_k));
cap_k = ones(1, n) * kmax;
fprintf('%.10g\n', sys_rel(r, cap_k));
fprintf('%.10g\n', alloc_sum(c, cap_k));
fprintf('%.10g\n', alloc_sum(w, cap_k));

[opt_R, opt_k, feas] = exact_enum(r, c, w, B, W);
fprintf('%.10g\n', kmax^n);
fprintf('%.10g\n', feas);
fprintf('%.10g\n', opt_R);
for i = 1:n
    fprintf('%.10g\n', opt_k(i));
end
opt_cost = alloc_sum(c, opt_k);
opt_wt = alloc_sum(w, opt_k);
fprintf('%.10g\n', opt_cost);
fprintf('%.10g\n', opt_wt);
fprintf('%.10g\n', B - opt_cost);
fprintf('%.10g\n', W - opt_wt);
fprintf('%.10g\n', 1 - opt_R);
weak_id = 1;
weak_R = 1 - (1 - r(1))^opt_k(1);
for i = 1:n
    stage_R = 1 - (1 - r(i))^opt_k(i);
    fprintf('%.10g\n', stage_R);
    if stage_R < weak_R
        weak_R = stage_R;
        weak_id = i;
    end
end
fprintf('%.10g\n', weak_id);
fprintf('%.10g\n', weak_R);
second_R = second_best(r, c, w, B, W, opt_R);
fprintf('%.10g\n', second_R);
fprintf('%.10g\n', 100 * ((1 - second_R) / (1 - opt_R) - 1));

% The seven methods.
allocs = zeros(7, n);
steps = zeros(1, 7);
allocs(1, :) = ones(1, n) * 2;
for mode = 1:3
    [gk, gsteps] = greedy_alloc(r, c, w, B, W, mode);
    allocs(1 + mode, :) = gk;
    steps(1 + mode) = gsteps;
end
starts = [2 3 1];
for s = 1:3
    [lk, lmoves] = local_search(r, c, w, B, W, allocs(starts(s), :));
    allocs(4 + s, :) = lk;
    steps(4 + s) = lmoves;
end
method_R = zeros(1, 7);
for m = 1:7
    k = allocs(m, :);
    method_R(m) = sys_rel(r, k);
    fprintf('%.10g\n', m);
    for i = 1:n
        fprintf('%.10g\n', k(i));
    end
    fprintf('%.10g\n', method_R(m));
    fprintf('%.10g\n', alloc_sum(c, k));
    fprintf('%.10g\n', alloc_sum(w, k));
    fprintf('%.10g\n', 100 * ((1 - method_R(m)) / (1 - opt_R) - 1));
    fprintf('%.10g\n', steps(m));
end
best_id = 1;
worst_id = 1;
for m = 2:7
    if method_R(m) > method_R(best_id)
        best_id = m;
    end
    if method_R(m) < method_R(worst_id)
        worst_id = m;
    end
end
fprintf('%.10g\n', best_id);
fprintf('%.10g\n', method_R(best_id));
fprintf('%.10g\n', worst_id);
fprintf('%.10g\n', method_R(worst_id));

% Sensitivity: weight frontier at fixed budget.
w_limits = [43 48 53 58 63 68];
for t = 1:length(w_limits)
    [sR, sk, sfeas] = exact_enum(r, c, w, B, w_limits(t));
    fprintf('%.10g\n', w_limits(t));
    fprintf('%.10g\n', sR);
    for i = 1:n
        fprintf('%.10g\n', sk(i));
    end
    fprintf('%.10g\n', alloc_sum(c, sk));
    fprintf('%.10g\n', alloc_sum(w, sk));
    fprintf('%.10g\n', sfeas);
end

% Sensitivity: budget frontier at fixed weight limit.
b_limits = [108 118 128 138 148];
for t = 1:length(b_limits)
    [sR, sk, sfeas] = exact_enum(r, c, w, b_limits(t), W);
    fprintf('%.10g\n', b_limits(t));
    fprintf('%.10g\n', sR);
    for i = 1:n
        fprintf('%.10g\n', sk(i));
    end
    fprintf('%.10g\n', alloc_sum(c, sk));
    fprintf('%.10g\n', alloc_sum(w, sk));
    fprintf('%.10g\n', sfeas);
end

function R = sys_rel(r, k)
    R = 1;
    for i = 1:length(r)
        R = R * (1 - (1 - r(i))^k(i));
    end
end

function s = alloc_sum(v, k)
    s = 0;
    for i = 1:length(v)
        s = s + v(i) * k(i);
    end
end

function [best_R, best_k, feas] = exact_enum(r, c, w, B, W)
    % Enumerate k(1..5) in 1..4 lexicographic order; strict
    % improvement keeps the first optimal allocation found.
    best_R = 0;
    best_k = ones(1, 5);
    feas = 0;
    for k1 = 1:4
        for k2 = 1:4
            for k3 = 1:4
                for k4 = 1:4
                    for k5 = 1:4
                        k = [k1 k2 k3 k4 k5];
                        if alloc_sum(c, k) <= B && alloc_sum(w, k) <= W
                            feas = feas + 1;
                            R = sys_rel(r, k);
                            if R > best_R
                                best_R = R;
                                best_k = k;
                            end
                        end
                    end
                end
            end
        end
    end
end

function second_R = second_best(r, c, w, B, W, opt_R)
    % Largest feasible reliability strictly below the optimum.
    second_R = 0;
    for k1 = 1:4
        for k2 = 1:4
            for k3 = 1:4
                for k4 = 1:4
                    for k5 = 1:4
                        k = [k1 k2 k3 k4 k5];
                        if alloc_sum(c, k) <= B && alloc_sum(w, k) <= W
                            R = sys_rel(r, k);
                            if R < opt_R - 1e-12 && R > second_R
                                second_R = R;
                            end
                        end
                    end
                end
            end
        end
    end
end

function [k, steps] = greedy_alloc(r, c, w, B, W, mode)
    % mode 1: per unit cost; 2: per unit weight;
    % 3: per normalised resource use c(i)/B + w(i)/W.
    k = ones(1, 5);
    steps = 0;
    while 1
        cost = alloc_sum(c, k);
        wt = alloc_sum(w, k);
        best_i = 0;
        best_score = -Inf;
        for i = 1:5
            if k(i) < 4 && cost + c(i) <= B && wt + w(i) <= W
                gain = log(1 - (1 - r(i))^(k(i) + 1)) ...
                     - log(1 - (1 - r(i))^k(i));
                if mode == 1
                    score = gain / c(i);
                elseif mode == 2
                    score = gain / w(i);
                else
                    score = gain / (c(i) / B + w(i) / W);
                end
                if score > best_score
                    best_score = score;
                    best_i = i;
                end
            end
        end
        if best_i == 0
            break;
        end
        k(best_i) = k(best_i) + 1;
        steps = steps + 1;
    end
end

function [k, moves] = local_search(r, c, w, B, W, k)
    % Best-improvement add/swap local search as specified in
    % the header: additions scanned before swaps, strict
    % improvement only.
    moves = 0;
    while 1
        cur_R = sys_rel(r, k);
        cost = alloc_sum(c, k);
        wt = alloc_sum(w, k);
        best_R = cur_R;
        best_k = k;
        for j = 1:5
            if k(j) < 4 && cost + c(j) <= B && wt + w(j) <= W
                k2 = k;
                k2(j) = k2(j) + 1;
                R2 = sys_rel(r, k2);
                if R2 > best_R + 1e-15
                    best_R = R2;
                    best_k = k2;
                end
            end
        end
        for i = 1:5
            if k(i) > 1
                for j = 1:5
                    if j ~= i && k(j) < 4
                        k2 = k;
                        k2(i) = k2(i) - 1;
                        k2(j) = k2(j) + 1;
                        if alloc_sum(c, k2) <= B && alloc_sum(w, k2) <= W
                            R2 = sys_rel(r, k2);
                            if R2 > best_R + 1e-15
                                best_R = R2;
                                best_k = k2;
                            end
                        end
                    end
                end
            end
        end
        if best_R == cur_R
            break;
        end
        k = best_k;
        moves = moves + 1;
    end
end
