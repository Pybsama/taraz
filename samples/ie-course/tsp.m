% Travelling salesman problem on ten cities: exact Held-Karp
% dynamic programming against construction heuristics and
% 2-opt local search, with a minimum-spanning-tree lower bound.
%
% City 1 is the depot at the origin; cities 2..10 are delivery
% points with the integer coordinates below (kilometres).
% Distances are Euclidean, the tour is a closed route that
% starts and ends at the depot and visits every city once,
% and the objective is total route length. The instance is
% chosen so that every heuristic below is strictly worse than
% the optimum and the construction rules genuinely separate:
% nearest neighbour from the depot is the worst of the six
% methods, cheapest insertion beats every nearest-neighbour
% start, and 2-opt closes most but not all of the gap -- the
% best 2-opt tour is still a local, not global, optimum.
%
% Methods, in the order printed (ids 1..6):
%   1. Nearest neighbour from the depot: always drive to the
%      closest unvisited city (ties to the smallest city id).
%   2. Best nearest neighbour: the same rule run from each of
%      the ten cities as start (the finished tour is rotated
%      to begin at the depot); the shortest of the ten wins,
%      ties to the smallest start.
%   3. Cheapest insertion: start with depot plus its nearest
%      city; repeatedly insert the unvisited city whose
%      cheapest insertion delta D(a,j)+D(j,b)-D(a,b) over all
%      current tour edges (a,b) is smallest (ties to the
%      smallest city, then the earliest edge).
%   4. 2-opt applied to method 1.
%   5. 2-opt applied to method 2.
%   6. 2-opt applied to method 3.
%      2-opt is first-improvement: scan segment starts
%      i = 2..n-1 and ends j = i+1..n in order, reverse the
%      segment t(i..j) whenever that strictly shortens the
%      tour, continue the same pass after a reversal, and
%      repeat passes until a full pass finds no improvement.
%      The depot stays in position 1 throughout.
%
% Exact solution: Held-Karp dynamic programming over subsets.
% dp(mask, j) is the shortest path that starts at the depot,
% visits exactly the cities in mask (bit j-1 of mask is city
% j) and ends at city j; transitions append one unvisited
% city. The optimum closes the best full-mask path back to
% the depot, and the optimal tour is recovered from parent
% pointers. Ties keep the first predecessor found (masks,
% last cities and next cities are scanned in increasing
% order, updates are strict). The table has n*2^n entries;
% the number of relaxation attempts actually evaluated is
% printed as the work measure, against the (n-1)!/2 distinct
% tours a brute-force enumeration would have to price.
%
% Lower bound: the weight of a minimum spanning tree (Prim's
% algorithm from the depot, ties to the smallest city id).
% Deleting any one edge of a tour leaves a spanning tree, so
% the MST weight never exceeds the optimal tour length; the
% printed bound gap measures how much room that argument
% leaves. The Prim parent of each city 2..10 and the tree
% edge weights are printed so the tree can be audited.
%
% Sensitivity: the same exact-versus-heuristic comparison is
% repeated on the subproblem of the first eight cities
% (depot plus cities 2..8), where the heuristics are nearest
% neighbour from the depot and its 2-opt improvement.
%
% Printed values, in order: the number of cities n; the x
% coordinates; the y coordinates; the upper triangle of the
% distance matrix in row-major order (D(1,2), D(1,3), ...,
% D(9,10)); the minimum, maximum and mean off-diagonal
% distance; the MST weight; the Prim parent of cities 2..10;
% the MST edge weight into cities 2..10; the bound gap of
% the MST weight below the optimum, in percent; 2^n; the
% Held-Karp table size n*2^n; the number of relaxation
% attempts; the optimal tour length; the optimal tour; its
% ten leg lengths in tour order (last leg returns to the
% depot); its longest leg; its mean leg; the nearest-
% neighbour tour length from each start 1..10; the best
% start; its length. Then, for each method 1..6: the method
% id; the tour; its length; its absolute gap over the
% optimum; its gap in percent; the number of 2-opt
% reversals (zero for the three construction methods).
% Then the best method id, its length and gap percent; the
% worst method id, its length and gap percent; the mean
% method length and its gap percent. Finally the eight-city
% subproblem: its size; its exact optimum; its optimal
% tour; the nearest-neighbour length and gap percent; the
% 2-opt length, gap percent and reversal count.
x = [0 50 33 8 26 55 10 12 17 36];
y = [0 39 41 54 14 48 3 43 23 54];
n = length(x);
D = zeros(n, n);
for i = 1:n
    for j = 1:n
        D(i, j) = sqrt((x(i) - x(j))^2 + (y(i) - y(j))^2);
    end
end

[opt, opt_tour, transitions] = held_karp(D, n);
[mst_weight, mst_parent] = prim_mst(D, n);

fprintf('%.10g\n', n);
for i = 1:n
    fprintf('%.10g\n', x(i));
end
for i = 1:n
    fprintf('%.10g\n', y(i));
end
edge_min = Inf;
edge_max = 0;
edge_sum = 0;
edge_count = 0;
for i = 1:n
    for j = (i + 1):n
        fprintf('%.10g\n', D(i, j));
        if D(i, j) < edge_min
            edge_min = D(i, j);
        end
        if D(i, j) > edge_max
            edge_max = D(i, j);
        end
        edge_sum = edge_sum + D(i, j);
        edge_count = edge_count + 1;
    end
end
fprintf('%.10g\n', edge_min);
fprintf('%.10g\n', edge_max);
fprintf('%.10g\n', edge_sum / edge_count);
fprintf('%.10g\n', mst_weight);
for j = 2:n
    fprintf('%.10g\n', mst_parent(j));
end
for j = 2:n
    fprintf('%.10g\n', D(mst_parent(j), j));
end
fprintf('%.10g\n', 100 * (1 - mst_weight / opt));
fprintf('%.10g\n', 2^n);
fprintf('%.10g\n', n * 2^n);
fprintf('%.10g\n', transitions);
fprintf('%.10g\n', opt);
for i = 1:n
    fprintf('%.10g\n', opt_tour(i));
end
leg_max = 0;
for i = 1:n
    a = opt_tour(i);
    b = opt_tour(mod(i, n) + 1);
    fprintf('%.10g\n', D(a, b));
    if D(a, b) > leg_max
        leg_max = D(a, b);
    end
end
fprintf('%.10g\n', leg_max);
fprintf('%.10g\n', opt / n);

% Nearest neighbour from every start.
nn_len = zeros(1, n);
nn_tours = zeros(n, n);
for s = 1:n
    t = nn_tour(D, n, s);
    nn_tours(s, :) = t;
    nn_len(s) = tour_length(D, t);
    fprintf('%.10g\n', nn_len(s));
end
best_start = 1;
for s = 2:n
    if nn_len(s) < nn_len(best_start)
        best_start = s;
    end
end
fprintf('%.10g\n', best_start);
fprintf('%.10g\n', nn_len(best_start));

% The six methods.
tours = zeros(6, n);
reversals = zeros(1, 6);
tours(1, :) = nn_tours(1, :);
tours(2, :) = nn_tours(best_start, :);
tours(3, :) = cheapest_insertion(D, n);
for k = 1:3
    [t2, rev] = two_opt(D, tours(k, :));
    tours(3 + k, :) = t2;
    reversals(3 + k) = rev;
end
method_len = zeros(1, 6);
for k = 1:6
    method_len(k) = tour_length(D, tours(k, :));
    fprintf('%.10g\n', k);
    for i = 1:n
        fprintf('%.10g\n', tours(k, i));
    end
    fprintf('%.10g\n', method_len(k));
    fprintf('%.10g\n', method_len(k) - opt);
    fprintf('%.10g\n', 100 * (method_len(k) / opt - 1));
    fprintf('%.10g\n', reversals(k));
end

best_id = 1;
worst_id = 1;
for k = 2:6
    if method_len(k) < method_len(best_id)
        best_id = k;
    end
    if method_len(k) > method_len(worst_id)
        worst_id = k;
    end
end
fprintf('%.10g\n', best_id);
fprintf('%.10g\n', method_len(best_id));
fprintf('%.10g\n', 100 * (method_len(best_id) / opt - 1));
fprintf('%.10g\n', worst_id);
fprintf('%.10g\n', method_len(worst_id));
fprintf('%.10g\n', 100 * (method_len(worst_id) / opt - 1));
mean_len = sum(method_len) / 6;
fprintf('%.10g\n', mean_len);
fprintf('%.10g\n', 100 * (mean_len / opt - 1));

% Sensitivity: first eight cities only.
m = 8;
D8 = D(1:m, 1:m);
[opt8, tour8, trans8] = held_karp(D8, m);
nn8 = nn_tour(D8, m, 1);
nn8_len = tour_length(D8, nn8);
[t2_8, rev8] = two_opt(D8, nn8);
t2_8_len = tour_length(D8, t2_8);
fprintf('%.10g\n', m);
fprintf('%.10g\n', opt8);
for i = 1:m
    fprintf('%.10g\n', tour8(i));
end
fprintf('%.10g\n', nn8_len);
fprintf('%.10g\n', 100 * (nn8_len / opt8 - 1));
fprintf('%.10g\n', t2_8_len);
fprintf('%.10g\n', 100 * (t2_8_len / opt8 - 1));
fprintf('%.10g\n', rev8);

function len = tour_length(D, t)
    n = length(t);
    len = 0;
    for i = 1:n
        len = len + D(t(i), t(mod(i, n) + 1));
    end
end

function t = nn_tour(D, n, start)
    % Nearest neighbour from `start`, rotated to begin at
    % the depot (city 1). Ties go to the smallest city id.
    visited = zeros(1, n);
    route = zeros(1, n);
    route(1) = start;
    visited(start) = 1;
    for step = 2:n
        cur = route(step - 1);
        best = 0;
        best_d = Inf;
        for j = 1:n
            if visited(j) == 0 && D(cur, j) < best_d
                best_d = D(cur, j);
                best = j;
            end
        end
        route(step) = best;
        visited(best) = 1;
    end
    pos = 1;
    for i = 1:n
        if route(i) == 1
            pos = i;
        end
    end
    t = zeros(1, n);
    for i = 1:n
        t(i) = route(mod(pos + i - 2, n) + 1);
    end
end

function t = cheapest_insertion(D, n)
    % Start depot + nearest city; insert the city with the
    % smallest cheapest-insertion delta (ties: smallest
    % city, then earliest edge). Position p means the new
    % city goes after t(p); p = current length appends it
    % just before the return to the depot.
    first = 2;
    for j = 3:n
        if D(1, j) < D(1, first)
            first = j;
        end
    end
    t = [1, first];
    in_tour = zeros(1, n);
    in_tour(1) = 1;
    in_tour(first) = 1;
    while length(t) < n
        cur = length(t);
        best_delta = Inf;
        best_city = 0;
        best_pos = 0;
        for j = 1:n
            if in_tour(j) == 0
                for p = 1:cur
                    a = t(p);
                    b = t(mod(p, cur) + 1);
                    delta = D(a, j) + D(j, b) - D(a, b);
                    if delta < best_delta
                        best_delta = delta;
                        best_city = j;
                        best_pos = p;
                    end
                end
            end
        end
        t = [t(1:best_pos), best_city, t((best_pos + 1):cur)];
        in_tour(best_city) = 1;
    end
end

function [t, reversals] = two_opt(D, t)
    % First-improvement 2-opt as specified in the header.
    n = length(t);
    reversals = 0;
    improved = 1;
    while improved == 1
        improved = 0;
        for i = 2:(n - 1)
            for j = (i + 1):n
                a = t(i - 1);
                b = t(i);
                c = t(j);
                d = t(mod(j, n) + 1);
                if D(a, c) + D(b, d) < D(a, b) + D(c, d) - 1e-12
                    lo = i;
                    hi = j;
                    while lo < hi
                        tmp = t(lo);
                        t(lo) = t(hi);
                        t(hi) = tmp;
                        lo = lo + 1;
                        hi = hi - 1;
                    end
                    reversals = reversals + 1;
                    improved = 1;
                end
            end
        end
    end
end

function [weight, parent] = prim_mst(D, n)
    % Prim from the depot; at each step add the outside city
    % with the smallest connecting edge (ties: smallest id).
    in_tree = zeros(1, n);
    dist = ones(1, n) * Inf;
    parent = zeros(1, n);
    dist(1) = 0;
    weight = 0;
    for step = 1:n
        u = 0;
        best_d = Inf;
        for j = 1:n
            if in_tree(j) == 0 && dist(j) < best_d
                best_d = dist(j);
                u = j;
            end
        end
        in_tree(u) = 1;
        weight = weight + dist(u);
        for v = 1:n
            if in_tree(v) == 0 && D(u, v) < dist(v)
                dist(v) = D(u, v);
                parent(v) = u;
            end
        end
    end
end

function [opt, tour, transitions] = held_karp(D, n)
    % dp(mask+1, j): shortest depot-start path visiting
    % exactly the cities of mask and ending at j. Bit j-1
    % of mask marks city j; masks without the depot bit are
    % never reached. Parent pointers recover one optimal
    % tour; strict updates keep the first predecessor found.
    pow2 = zeros(1, n);
    for j = 1:n
        pow2(j) = 2^(j - 1);
    end
    nmask = 2^n;
    dp = ones(nmask, n) * Inf;
    par = zeros(nmask, n);
    dp(2, 1) = 0;          % mask = 1 (depot only), end city 1
    transitions = 0;
    for mask = 1:(nmask - 1)
        if mod(mask, 2) == 0
            continue;      % depot bit not set: unreachable
        end
        for j = 1:n
            cur = dp(mask + 1, j);
            if cur == Inf
                continue;
            end
            for k = 2:n
                if mod(floor(mask / pow2(k)), 2) == 0
                    transitions = transitions + 1;
                    nm = mask + pow2(k);
                    val = cur + D(j, k);
                    if val < dp(nm + 1, k)
                        dp(nm + 1, k) = val;
                        par(nm + 1, k) = j;
                    end
                end
            end
        end
    end
    full = nmask - 1;
    opt = Inf;
    last = 0;
    for j = 2:n
        val = dp(full + 1, j) + D(j, 1);
        if val < opt
            opt = val;
            last = j;
        end
    end
    tour = zeros(1, n);
    mask = full;
    j = last;
    for pos = n:-1:2
        tour(pos) = j;
        prev = par(mask + 1, j);
        mask = mask - pow2(j);
        j = prev;
    end
    tour(1) = 1;
end
