% Reliability redundancy allocation with component choice:
% which type, and how many in parallel, in each subsystem?
%
% A system has five subsystems in series; it works only if
% every subsystem works. In subsystem i the engineer picks
% one of three component types (1 cheap, 2 mid, 3 premium)
% and installs k = 1..3 identical units of that type in
% parallel (active redundancy, independent failures), so
% the subsystem reliability is
%     R_i(t,k) = 1 - (1 - r(i,t))^k
% and the system reliability is the product over i. Type
% choice is the dimension the homogeneous allocation
% problem (reliability.m) does not have: a premium unit is
% more reliable but costs more, a cheap unit is light or
% heavy depending on the subsystem, and no type dominates
% -- at the optimum all three types are used. One unit of
% type t in subsystem i costs c(i,t) and weighs w(i,t);
% the design must respect budget B = 87 and weight limit
% W = 52. Both constraints are nearly binding at the
% optimum (cost 84, weight 51), so neither can be ignored.
%
% Exact solution: enumerate all 9^5 = 59049 designs (three
% types times three counts, per subsystem), prune partial
% designs already over budget or weight (all costs and
% weights are positive, so pruning loses nothing), keep
% the feasible design of largest system reliability.
% 25964 designs are feasible and the optimum is unique;
% the second-best feasible reliability is tracked too.
%
% Methods compared (ids 1..6), gaps on unreliability
% 1 - R, the quantity a reliability engineer budgets:
%   1. Uniform: mid type, k = 2 everywhere.
%   2. Greedy by marginal log-reliability per unit cost.
%   3. Greedy per normalised resource use,
%      gain / (dc/B + dw/W).
%      Both greedies start from cheap x1 everywhere and
%      repeatedly take the best feasible move among, per
%      subsystem, adding one unit of the current type
%      (k < 3) or upgrading the type at the same k
%      (t < 3); ties go to the move scanned first
%      (subsystems in order, add before upgrade).
%   4. Best-improvement local search from method 1.
%   5. Local search from method 2.
%   6. Local search from method 3.
%      A local move re-chooses one subsystem's (t,k) among
%      all nine options; the feasible move with the
%      largest resulting reliability is taken (scan order:
%      subsystem, type, count; strict improvement only).
% Uniform mid x2 is already decent. Greedy by cost
% finishes below it, because upgrading a subsystem to
% premium at k = 1 buys a large log-gain per unit cost
% early and then strands the budget; greedy normalised
% does better but still leaves unreliability 28.5 percent
% above the optimum. Local
% search from uniform reaches the exact optimum in three
% moves; from greedy-by-cost it stops at the second-best
% feasible design, and from greedy-normalised lower still.
%
% Bottleneck at the optimum: subsystem reliabilities,
% the weakest subsystem, and for each subsystem the
% system reliability if one more unit of its chosen type
% were added (cap ignored, constraints ignored -- a pure
% marginal reading, with the extra cost and weight) and
% if one unit were dropped. The weakest subsystem (4,
% cheap x3, R_i = 0.9702) is also where an extra unit
% buys the most system reliability, but it is already at
% the count cap and its next unit would break the weight
% limit; the optimum is a compromise, not a weak link
% left unfixed by oversight.
%
% Sensitivity, each re-solved exactly: budgets
% 67, 77, 87, 97, 107 at fixed W; weight limits
% 42, 47, 52, 57, 62 at fixed B; and three price shocks
% at the original limits -- premium prices x1.5 (rounded
% up), mid prices +3, cheap prices x2. Extra budget
% keeps buying reliability at every step shown; extra
% weight buys nothing until W = 62, because at W = 52..57
% the budget binds first. Every price shock moves the
% optimal design, not just its reliability: under a
% premium price rise the premium subsystem drops to a
% single premium unit elsewhere and cheap triples take
% over.
%
% Printed values, in order: n; number of types; kmax; B;
% W; r, c, w matrices row by row (subsystem x type);
% baseline cheap-x1 reliability, cost, weight; total
% designs 9^5; feasible count; optimal reliability;
% optimal types; optimal counts; optimal cost; optimal
% weight; budget slack; weight slack; optimal
% unreliability; the five subsystem reliabilities at the
% optimum; weakest subsystem id and its reliability;
% second-best feasible reliability and its unreliability
% gap in percent; number of optimal designs. Then per
% method 1..6: id; types; counts; reliability; cost;
% weight; unreliability gap percent; steps (greedy
% moves, local-search moves, 0 for uniform). Then per
% subsystem: add-one system reliability; its extra cost;
% its extra weight; drop-one system reliability; then
% the subsystem id with the largest add-one gain. Then
% budget sensitivity rows, weight sensitivity rows and
% price-shock rows; each row prints the varied quantity
% (limit or shock id), optimal reliability, types,
% counts, cost (under the shocked prices for shocks),
% weight and feasible count. One number per line, %.10g.

n = 5;
ntypes = 3;
kmax = 3;
B = 87;
W = 52;
r = [0.74 0.85 0.92; 0.77 0.84 0.97; 0.66 0.79 0.88; ...
     0.69 0.78 0.83; 0.81 0.93 0.97];
c = [4 6 14; 3 9 14; 3 8 15; 5 9 14; 3 9 11];
w = [5 3 4; 4 6 3; 5 6 2; 7 6 3; 6 4 5];

fprintf('%.10g\n', n);
fprintf('%.10g\n', ntypes);
fprintf('%.10g\n', kmax);
fprintf('%.10g\n', B);
fprintf('%.10g\n', W);
print_matrix(r);
print_matrix(c);
print_matrix(w);

[base_R, base_c, base_w] = eval_alloc(r, c, w, ones(1, n), ones(1, n));
fprintf('%.10g\n', base_R);
fprintf('%.10g\n', base_c);
fprintf('%.10g\n', base_w);

[Ro, Co, Wo] = build_tables(r, c, w);
[opt_R, opt_o, feas, second_R, opt_count] = ...
    exact_enum(Ro, Co, Wo, B, W);
[opt_t, opt_k] = decode(opt_o);
[~, opt_cost, opt_wt] = eval_alloc(r, c, w, opt_t, opt_k);
fprintf('%.10g\n', (ntypes * kmax)^n);
fprintf('%.10g\n', feas);
fprintf('%.10g\n', opt_R);
print_vec(opt_t);
print_vec(opt_k);
fprintf('%.10g\n', opt_cost);
fprintf('%.10g\n', opt_wt);
fprintf('%.10g\n', B - opt_cost);
fprintf('%.10g\n', W - opt_wt);
fprintf('%.10g\n', 1 - opt_R);
weak_id = 1;
weak_R = 1 - (1 - r(1, opt_t(1)))^opt_k(1);
for i = 1:n
    stage_R = 1 - (1 - r(i, opt_t(i)))^opt_k(i);
    fprintf('%.10g\n', stage_R);
    if stage_R < weak_R
        weak_R = stage_R;
        weak_id = i;
    end
end
fprintf('%.10g\n', weak_id);
fprintf('%.10g\n', weak_R);
fprintf('%.10g\n', second_R);
fprintf('%.10g\n', 100 * ((1 - second_R) / (1 - opt_R) - 1));
fprintf('%.10g\n', opt_count);

% The six methods.
types = zeros(6, n);
counts = zeros(6, n);
steps = zeros(1, 6);
types(1, :) = ones(1, n) * 2;
counts(1, :) = ones(1, n) * 2;
for mode = 1:2
    [gt, gk, gsteps] = greedy_alloc(r, c, w, B, W, mode);
    types(1 + mode, :) = gt;
    counts(1 + mode, :) = gk;
    steps(1 + mode) = gsteps;
end
starts = [1 2 3];
for s = 1:3
    [lt, lk, lmoves] = local_search(r, c, w, B, W, ...
        types(starts(s), :), counts(starts(s), :));
    types(3 + s, :) = lt;
    counts(3 + s, :) = lk;
    steps(3 + s) = lmoves;
end
for m = 1:6
    [mR, mc, mw] = eval_alloc(r, c, w, types(m, :), counts(m, :));
    fprintf('%.10g\n', m);
    print_vec(types(m, :));
    print_vec(counts(m, :));
    fprintf('%.10g\n', mR);
    fprintf('%.10g\n', mc);
    fprintf('%.10g\n', mw);
    fprintf('%.10g\n', 100 * ((1 - mR) / (1 - opt_R) - 1));
    fprintf('%.10g\n', steps(m));
end

% Bottleneck: add-one and drop-one marginal readings.
best_gain_id = 1;
best_gain_R = -1;
for i = 1:n
    k_add = opt_k;
    k_add(i) = k_add(i) + 1;
    [add_R, add_c, add_w] = eval_alloc(r, c, w, opt_t, k_add);
    k_drop = opt_k;
    k_drop(i) = k_drop(i) - 1;
    if k_drop(i) == 0
        drop_R = 0;
    else
        [drop_R, dc2, dw2] = eval_alloc(r, c, w, opt_t, k_drop);
    end
    fprintf('%.10g\n', add_R);
    fprintf('%.10g\n', add_c - opt_cost);
    fprintf('%.10g\n', add_w - opt_wt);
    fprintf('%.10g\n', drop_R);
    if add_R > best_gain_R
        best_gain_R = add_R;
        best_gain_id = i;
    end
end
fprintf('%.10g\n', best_gain_id);

% Sensitivity: budget frontier at fixed W.
b_limits = [67 77 87 97 107];
for t = 1:length(b_limits)
    [sR, so, sfeas, ssecond, scount] = ...
        exact_enum(Ro, Co, Wo, b_limits(t), W);
    [st, sk] = decode(so);
    [~, sc, sw] = eval_alloc(r, c, w, st, sk);
    fprintf('%.10g\n', b_limits(t));
    fprintf('%.10g\n', sR);
    print_vec(st);
    print_vec(sk);
    fprintf('%.10g\n', sc);
    fprintf('%.10g\n', sw);
    fprintf('%.10g\n', sfeas);
end

% Sensitivity: weight frontier at fixed B.
w_limits = [42 47 52 57 62];
for t = 1:length(w_limits)
    [sR, so, sfeas, ssecond, scount] = ...
        exact_enum(Ro, Co, Wo, B, w_limits(t));
    [st, sk] = decode(so);
    [~, sc, sw] = eval_alloc(r, c, w, st, sk);
    fprintf('%.10g\n', w_limits(t));
    fprintf('%.10g\n', sR);
    print_vec(st);
    print_vec(sk);
    fprintf('%.10g\n', sc);
    fprintf('%.10g\n', sw);
    fprintf('%.10g\n', sfeas);
end

% Sensitivity: price shocks at the original limits.
% 1 premium x1.5 rounded up; 2 mid +3; 3 cheap x2.
for shock = 1:3
    cs = c;
    for i = 1:n
        if shock == 1
            cs(i, 3) = ceil(c(i, 3) * 1.5);
        elseif shock == 2
            cs(i, 2) = c(i, 2) + 3;
        else
            cs(i, 1) = c(i, 1) * 2;
        end
    end
    [Ros, Cos, Wos] = build_tables(r, cs, w);
    [sR, so, sfeas, ssecond, scount] = ...
        exact_enum(Ros, Cos, Wos, B, W);
    [st, sk] = decode(so);
    [~, sc, sw] = eval_alloc(r, cs, w, st, sk);
    fprintf('%.10g\n', shock);
    fprintf('%.10g\n', sR);
    print_vec(st);
    print_vec(sk);
    fprintf('%.10g\n', sc);
    fprintf('%.10g\n', sw);
    fprintf('%.10g\n', sfeas);
end

function [Ro, Co, Wo] = build_tables(r, c, w)
    % Option o = (t-1)*3 + k per subsystem: subsystem
    % reliability, total cost, total weight of that option.
    Ro = zeros(5, 9);
    Co = zeros(5, 9);
    Wo = zeros(5, 9);
    for i = 1:5
        for t = 1:3
            for k = 1:3
                o = (t - 1) * 3 + k;
                Ro(i, o) = 1 - (1 - r(i, t))^k;
                Co(i, o) = c(i, t) * k;
                Wo(i, o) = w(i, t) * k;
            end
        end
    end
end

function [best_R, best_o, feas, second_R, opt_count] = ...
        exact_enum(Ro, Co, Wo, B, W)
    % Enumerate all 9^5 option tuples with partial-sum
    % pruning; strict improvement keeps the first optimum,
    % ties at the optimum are counted.
    best_R = 0;
    best_o = ones(1, 5);
    feas = 0;
    second_R = 0;
    opt_count = 0;
    for o1 = 1:9
        c1 = Co(1, o1);
        w1 = Wo(1, o1);
        if c1 > B || w1 > W
            continue;
        end
        for o2 = 1:9
            c2 = c1 + Co(2, o2);
            w2 = w1 + Wo(2, o2);
            if c2 > B || w2 > W
                continue;
            end
            for o3 = 1:9
                c3 = c2 + Co(3, o3);
                w3 = w2 + Wo(3, o3);
                if c3 > B || w3 > W
                    continue;
                end
                for o4 = 1:9
                    c4 = c3 + Co(4, o4);
                    w4 = w3 + Wo(4, o4);
                    if c4 > B || w4 > W
                        continue;
                    end
                    for o5 = 1:9
                        if c4 + Co(5, o5) > B || ...
                                w4 + Wo(5, o5) > W
                            continue;
                        end
                        feas = feas + 1;
                        R = Ro(1, o1) * Ro(2, o2) * Ro(3, o3) ...
                            * Ro(4, o4) * Ro(5, o5);
                        if R > best_R + 1e-15
                            second_R = max(second_R, best_R);
                            best_R = R;
                            best_o = [o1 o2 o3 o4 o5];
                            opt_count = 1;
                        elseif R > best_R - 1e-15
                            opt_count = opt_count + 1;
                        elseif R > second_R
                            second_R = R;
                        end
                    end
                end
            end
        end
    end
end

function [types, counts] = decode(o)
    types = zeros(1, 5);
    counts = zeros(1, 5);
    for i = 1:5
        types(i) = floor((o(i) - 1) / 3) + 1;
        counts(i) = o(i) - (types(i) - 1) * 3;
    end
end

function [R, cost, wt] = eval_alloc(r, c, w, types, counts)
    R = 1;
    cost = 0;
    wt = 0;
    for i = 1:5
        R = R * (1 - (1 - r(i, types(i)))^counts(i));
        cost = cost + c(i, types(i)) * counts(i);
        wt = wt + w(i, types(i)) * counts(i);
    end
end

function [types, counts, steps] = greedy_alloc(r, c, w, B, W, mode)
    % mode 1: gain per unit cost; mode 2: gain per
    % normalised resource use dc/B + dw/W. Moves per
    % subsystem: add a unit (scanned first), upgrade type.
    types = ones(1, 5);
    counts = ones(1, 5);
    steps = 0;
    while 1
        [cur_R, cur_c, cur_w] = eval_alloc(r, c, w, types, counts);
        best_score = -Inf;
        best_i = 0;
        best_t = 0;
        best_k = 0;
        for i = 1:5
            for move = 1:2
                t2 = types(i);
                k2 = counts(i);
                if move == 1
                    if k2 >= 3
                        continue;
                    end
                    k2 = k2 + 1;
                else
                    if t2 >= 3
                        continue;
                    end
                    t2 = t2 + 1;
                end
                tt = types;
                kk = counts;
                tt(i) = t2;
                kk(i) = k2;
                [R2, c2, w2] = eval_alloc(r, c, w, tt, kk);
                if c2 <= B && w2 <= W && R2 > cur_R
                    gain = log(R2) - log(cur_R);
                    if mode == 1
                        score = gain / (c2 - cur_c);
                    else
                        score = gain / ((c2 - cur_c) / B ...
                            + (w2 - cur_w) / W);
                    end
                    if score > best_score
                        best_score = score;
                        best_i = i;
                        best_t = t2;
                        best_k = k2;
                    end
                end
            end
        end
        if best_i == 0
            break;
        end
        types(best_i) = best_t;
        counts(best_i) = best_k;
        steps = steps + 1;
    end
end

function [types, counts, moves] = local_search(r, c, w, B, W, types, counts)
    % Best-improvement re-choice of one subsystem's
    % (type, count) among all nine options.
    moves = 0;
    while 1
        [cur_R, cur_c, cur_w] = eval_alloc(r, c, w, types, counts);
        best_R = cur_R;
        best_i = 0;
        best_t = 0;
        best_k = 0;
        for i = 1:5
            for t = 1:3
                for k = 1:3
                    tt = types;
                    kk = counts;
                    tt(i) = t;
                    kk(i) = k;
                    [R2, c2, w2] = eval_alloc(r, c, w, tt, kk);
                    if c2 <= B && w2 <= W && R2 > best_R + 1e-15
                        best_R = R2;
                        best_i = i;
                        best_t = t;
                        best_k = k;
                    end
                end
            end
        end
        if best_i == 0
            break;
        end
        types(best_i) = best_t;
        counts(best_i) = best_k;
        moves = moves + 1;
    end
end

function print_matrix(A)
    for i = 1:size(A, 1)
        for j = 1:size(A, 2)
            fprintf('%.10g\n', A(i, j));
        end
    end
end

function print_vec(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
