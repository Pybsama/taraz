% Capacitated vehicle routing (CVRP): one depot, fourteen
% delivery points, identical vehicles of capacity cap = 65.
% Coordinates are kilometres, distances Euclidean, demand(i)
% is the load customer i needs, and every route starts and
% ends at the depot with total load at most cap. The objective
% is total distance over all routes. This is the plain CVRP
% (no time windows; vrptw.m is that separate problem): the
% question is how well the classical Clarke-Wright savings
% heuristic does against a naive nearest-neighbour rule, how
% strong simple lower bounds are, and -- on a sub-instance
% small enough to solve exactly -- how far both heuristics
% really are from optimal.
%
% Instance. Total demand is 212, so at least
% ceil(212 / 65) = 4 vehicles are necessary. Customers 1-4
% lie north-east of the depot, 5-7 south-east, 8-9 south-west,
% 10-12 north-west, 13 far east and 14 close in to the
% south-east, so geography suggests routes but capacity
% (demands 11 to 20 against cap 65, at most five customers
% per vehicle) forbids simply taking one route per quadrant.
%
% Method 1, Clarke-Wright savings, parallel version. Start
% with one route per customer (depot-i-depot). For every pair
% i < j the saving from linking i and j in one route instead
% of serving both alone is
%   s(i,j) = d(0,i) + d(0,j) - d(i,j),
% where 0 is the depot. Pairs are processed in decreasing s,
% ties by smaller i then smaller j. A pair is merged when i
% and j lie in different routes, each is at an end (first or
% last) of its route, and the combined load fits cap; the
% routes are oriented so i ends its route and j starts its
% route, then concatenated. Every pair is classified exactly
% once, in this order: rejected-same-route, rejected-interior
% (i or j not at a route end), rejected-capacity, or accepted,
% and the accepted merges are printed as a trace. Final routes
% are printed sorted by their smallest customer id.
%
% Method 2, nearest neighbour, sequential version. Start a
% route at the depot and repeatedly drive to the nearest
% unvisited customer whose demand still fits the remaining
% capacity (ties by smaller id); when none fits, return to
% the depot and start the next route. Routes are printed in
% construction order. This is the rule of thumb a dispatcher
% with a map uses; its gap over Clarke-Wright prices it.
%
% Lower bounds (no feasible solution can beat any of them).
% (a) Radial: a route of length L through customer i has
% L >= 2*d(0,i) by the triangle inequality, and its load is
% at most cap, so cap*L >= sum over its customers of
% 2*demand(i)*d(0,i); summing over routes gives
% total >= 2*sum_i demand(i)*d(0,i) / cap.
% (b) Minimum spanning tree over depot plus customers (Prim
% from the depot, ties by smaller node id): deleting one
% depot edge from each route cycle leaves a spanning tree, so
% the MST weight never exceeds the optimal total.
% (c) Degree bound: in any solution each customer has degree
% 2 and the depot degree 2*k for k routes, with
% k >= ceil(total demand / cap); summing incident edge
% lengths over all vertices counts the total twice, and each
% vertex contributes at least its smallest incident distances
% (two per customer, the 2*ceil(total/cap) smallest depot
% distances for the depot). Half that sum is a lower bound.
% The best (largest) of the three is the reported bound; the
% gap of a heuristic above it bounds its true suboptimality.
%
% Exact sub-instance. Customers 1..8 with the same cap are
% solved to proven optimality by dynamic programming over
% subsets: Held-Karp gives the optimal tour cost of every
% subset, then a set-partition DP combines capacity-feasible
% subsets (mask DP, 2^8 = 256 masks) into the cheapest exact
% cover. Clarke-Wright and nearest neighbour are re-run on
% the same eight customers, so their gaps there are exact
% numbers, not bound gaps. The optimal subsets are printed.
%
% Printed values, in order: n; cap; total demand; vehicle
% lower bound ceil(total/cap); sub-instance size subM;
% coordinates xy row by row (depot first, 15 x 2); demands
% (depot first, 15); upper triangle of the distance matrix
% over the 15 nodes in row-major order; depot distance of
% each customer (14); number of savings pairs; per pair in
% processing order i, j, s(i,j); Clarke-Wright: merges
% accepted, rejected same-route, rejected interior, rejected
% capacity; per accepted merge i, j, s, load after merging;
% route count; per route its length, customer ids, load and
% distance; total distance; load utilisation
% total/(routes*cap); longest route distance; largest load.
% Nearest neighbour: route count; per route length, ids,
% load, distance; total; gap over Clarke-Wright, absolute
% and percent; utilisation; largest load. Bounds: radial
% numerator sum demand(i)*d(0,i); radial bound; MST weight;
% Prim parent of each customer (node id, 0 = depot); MST
% edge weight into each customer; per customer its two
% smallest incident distances; the 2*vehicle-bound smallest
% depot distances in increasing order; degree bound; best
% bound; Clarke-Wright gap over best bound, absolute and
% percent; nearest-neighbour gap over best bound, percent.
% Sub-instance: its total demand; its vehicle lower bound;
% Clarke-Wright route count, per-route block, total;
% nearest-neighbour route count, per-route block, total;
% number of capacity-feasible subsets; number of DP masks;
% exact optimum; optimal route count; per optimal subset
% its length and customer ids; Clarke-Wright gap over the
% exact optimum, percent; nearest-neighbour gap, percent.
% Feasibility summary: customers served by Clarke-Wright;
% distinct customers served; capacity violations; the same
% three for nearest neighbour. Row 1 of xy and dem is the
% depot; customer i is row i + 1.
n = 14;
cap = 65;
subM = 8;
xy = [0 0;          % depot
      14 10;        % customer 1
      22 6;         % customer 2
      18 16;        % customer 3
      8 20;         % customer 4
      26 -8;        % customer 5
      16 -16;       % customer 6
      6 -22;        % customer 7
      -12 -14;      % customer 8
      -22 -6;       % customer 9
      -16 8;        % customer 10
      -8 18;        % customer 11
      -24 16;       % customer 12
      30 14;        % customer 13
      10 -8];       % customer 14
dem = [0 16 14 18 12 20 15 13 17 14 19 11 16 12 15];

% Euclidean distance matrix; D(i+1, j+1) is node i to node j,
% with node 0 the depot and nodes 1..n the customers.
D = zeros(n + 1, n + 1);
for i = 1:n + 1
    for j = 1:n + 1
        dx = xy(i, 1) - xy(j, 1);
        dy = xy(i, 2) - xy(j, 2);
        D(i, j) = sqrt(dx * dx + dy * dy);
    end
end

total_dem = sum(dem);
veh_lb = ceil(total_dem / cap);

fprintf('%.10g\n', n);
fprintf('%.10g\n', cap);
fprintf('%.10g\n', total_dem);
fprintf('%.10g\n', veh_lb);
fprintf('%.10g\n', subM);
for i = 1:n + 1
    fprintf('%.10g\n', xy(i, 1));
    fprintf('%.10g\n', xy(i, 2));
end
for i = 1:n + 1
    fprintf('%.10g\n', dem(i));
end
for i = 1:n + 1
    for j = i + 1:n + 1
        fprintf('%.10g\n', D(i, j));
    end
end
for i = 1:n
    fprintf('%.10g\n', D(1, i + 1));
end

% --- Method 1: Clarke-Wright savings (parallel) ---
[cw_routes, sav, trace, n_acc, rej_same, rej_int, rej_cap] = ...
    cw_solve(1:n, D, dem, cap);
fprintf('%.10g\n', size(sav, 1));
for k = 1:size(sav, 1)
    fprintf('%.10g\n', sav(k, 1));
    fprintf('%.10g\n', sav(k, 2));
    fprintf('%.10g\n', sav(k, 3));
end
fprintf('%.10g\n', n_acc);
fprintf('%.10g\n', rej_same);
fprintf('%.10g\n', rej_int);
fprintf('%.10g\n', rej_cap);
for k = 1:n_acc
    fprintf('%.10g\n', trace(k, 1));
    fprintf('%.10g\n', trace(k, 2));
    fprintf('%.10g\n', trace(k, 3));
    fprintf('%.10g\n', trace(k, 4));
end
cw_routes = sort_routes(cw_routes);
cw_total = total_dist(cw_routes, D);
fprintf('%.10g\n', length(cw_routes));
print_routes(cw_routes, D, dem);
fprintf('%.10g\n', cw_total);
fprintf('%.10g\n', total_dem / (length(cw_routes) * cap));
fprintf('%.10g\n', max_route_dist(cw_routes, D));
fprintf('%.10g\n', max_route_load(cw_routes, dem));

% --- Method 2: nearest neighbour (sequential) ---
nn_routes = nn_solve(1:n, D, dem, cap);
nn_total = total_dist(nn_routes, D);
fprintf('%.10g\n', length(nn_routes));
print_routes(nn_routes, D, dem);
fprintf('%.10g\n', nn_total);
fprintf('%.10g\n', nn_total - cw_total);
fprintf('%.10g\n', 100 * (nn_total - cw_total) / cw_total);
fprintf('%.10g\n', total_dem / (length(nn_routes) * cap));
fprintf('%.10g\n', max_route_load(nn_routes, dem));

% --- Lower bounds: radial, MST, degree ---
rad_num = 0;
for i = 1:n
    rad_num = rad_num + dem(i + 1) * D(1, i + 1);
end
radial = 2 * rad_num / cap;
% Prim from the depot over nodes 0..n; parent(node+1) is the
% node id the tree edge into node comes from.
in_tree = zeros(1, n + 1);
best = ones(1, n + 1) * Inf;
parent = zeros(1, n + 1);
best(1) = 0;
mst_weight = 0;
for step = 1:n + 1
    u = 0;
    bu = Inf;
    for v = 1:n + 1
        if in_tree(v) == 0 && best(v) < bu
            bu = best(v);
            u = v;
        end
    end
    in_tree(u) = 1;
    mst_weight = mst_weight + bu;
    for v = 1:n + 1
        if in_tree(v) == 0 && D(u, v) < best(v)
            best(v) = D(u, v);
            parent(v) = u - 1;
        end
    end
end
% Degree bound ingredients.
two_small = zeros(n, 2);
deg_sum = 0;
for i = 1:n
    row = D(i + 1, :);
    row(i + 1) = Inf;
    srow = sort(row);
    two_small(i, 1) = srow(1);
    two_small(i, 2) = srow(2);
    deg_sum = deg_sum + srow(1) + srow(2);
end
depot_sorted = sort(D(1, 2:n + 1));
depot_part = depot_sorted(1:2 * veh_lb);
deg_sum = deg_sum + sum(depot_part);
degree_bound = deg_sum / 2;
best_bound = max([radial, mst_weight, degree_bound]);
fprintf('%.10g\n', rad_num);
fprintf('%.10g\n', radial);
fprintf('%.10g\n', mst_weight);
for i = 1:n
    fprintf('%.10g\n', parent(i + 1));
end
for i = 1:n
    fprintf('%.10g\n', best(i + 1));
end
for i = 1:n
    fprintf('%.10g\n', two_small(i, 1));
    fprintf('%.10g\n', two_small(i, 2));
end
for k = 1:2 * veh_lb
    fprintf('%.10g\n', depot_part(k));
end
fprintf('%.10g\n', degree_bound);
fprintf('%.10g\n', best_bound);
fprintf('%.10g\n', cw_total - best_bound);
fprintf('%.10g\n', 100 * (cw_total - best_bound) / best_bound);
fprintf('%.10g\n', 100 * (nn_total - best_bound) / best_bound);

% --- Exact sub-instance: customers 1..subM ---
sub_cust = 1:subM;
sub_dem = sum(dem(2:subM + 1));
sub_veh_lb = ceil(sub_dem / cap);
fprintf('%.10g\n', sub_dem);
fprintf('%.10g\n', sub_veh_lb);
[sub_cw, ~, ~, ~, ~, ~, ~] = cw_solve(sub_cust, D, dem, cap);
sub_cw = sort_routes(sub_cw);
sub_cw_total = total_dist(sub_cw, D);
fprintf('%.10g\n', length(sub_cw));
print_routes(sub_cw, D, dem);
fprintf('%.10g\n', sub_cw_total);
sub_nn = nn_solve(sub_cust, D, dem, cap);
sub_nn_total = total_dist(sub_nn, D);
fprintf('%.10g\n', length(sub_nn));
print_routes(sub_nn, D, dem);
fprintf('%.10g\n', sub_nn_total);

% Held-Karp tour cost of every subset, then set-partition DP.
% Mask bit j-1 is customer j; B(mask+1, j) is that bit.
masks = 2^subM;
B = mod(floor((0:masks - 1)' ./ 2.^(0:subM - 1)), 2);
popcount = sum(B, 2);
mask_load = B * dem(2:subM + 1)';
f = ones(masks, subM) * Inf;
for j = 1:subM
    f(2^(j - 1) + 1, j) = D(1, j + 1);
end
for mask = 1:masks - 1
    if popcount(mask + 1) >= 2
        for j = 1:subM
            if B(mask + 1, j) == 1
                prev = mask - 2^(j - 1);
                cand = f(prev + 1, :) + D(2:subM + 1, j + 1)';
                cand(j) = Inf;
                f(mask + 1, j) = min(cand);
            end
        end
    end
end
tour_cost = ones(masks, 1) * Inf;
for mask = 1:masks - 1
    tour_cost(mask + 1) = min(f(mask + 1, :) + D(2:subM + 1, 1)');
end
feas_masks = zeros(1, 0);
for mask = 1:masks - 1
    if mask_load(mask + 1) <= cap
        feas_masks = [feas_masks, mask];
    end
end
g = ones(masks, 1) * Inf;
g(1) = 0;
choice = zeros(masks, 1);
for mask = 1:masks - 1
    % Lowest customer in mask must be covered by the chosen
    % subset; only feasible subsets of mask containing it can
    % be optimal first pieces.
    a = 1;
    while B(mask + 1, a) == 0
        a = a + 1;
    end
    ok = all(B(feas_masks + 1, :) <= B(mask + 1, :), 2) & ...
        B(feas_masks + 1, a) == 1;
    subs = feas_masks(ok');
    cand = g(mask - subs + 1) + tour_cost(subs + 1);
    [g(mask + 1), idx] = min(cand);
    choice(mask + 1) = subs(idx);
end
exact_opt = g(masks);
opt_subsets = cell(1, 0);
mask = masks - 1;
while mask > 0
    sub = choice(mask + 1);
    members = find(B(sub + 1, :) == 1);
    opt_subsets{length(opt_subsets) + 1} = members;
    mask = mask - sub;
end
fprintf('%.10g\n', length(feas_masks));
fprintf('%.10g\n', masks);
fprintf('%.10g\n', exact_opt);
fprintf('%.10g\n', length(opt_subsets));
for r = 1:length(opt_subsets)
    members = opt_subsets{r};
    fprintf('%.10g\n', length(members));
    for k = 1:length(members)
        fprintf('%.10g\n', members(k));
    end
end
fprintf('%.10g\n', 100 * (sub_cw_total - exact_opt) / exact_opt);
fprintf('%.10g\n', 100 * (sub_nn_total - exact_opt) / exact_opt);

% --- Feasibility summary ---
[served, distinct, cap_viol] = feas_summary(cw_routes, dem, cap, n);
fprintf('%.10g\n', served);
fprintf('%.10g\n', distinct);
fprintf('%.10g\n', cap_viol);
[served, distinct, cap_viol] = feas_summary(nn_routes, dem, cap, n);
fprintf('%.10g\n', served);
fprintf('%.10g\n', distinct);
fprintf('%.10g\n', cap_viol);

function [routes, sav, trace, n_acc, rej_same, rej_int, rej_cap] = ...
        cw_solve(cust, D, dem, cap)
    % Parallel Clarke-Wright on customer ids cust. sav rows are
    % [i, j, s(i,j)] in processing order (decreasing s, ties by
    % i then j); trace rows are [i, j, s, load after merging]
    % for accepted merges in the order they happen.
    routes = cell(1, length(cust));
    for t = 1:length(cust)
        routes{t} = cust(t);
    end
    raw = zeros(length(cust) * (length(cust) - 1) / 2, 3);
    row = 0;
    for a = 1:length(cust)
        for b = a + 1:length(cust)
            i = cust(a);
            j = cust(b);
            row = row + 1;
            s = D(1, i + 1) + D(1, j + 1) - D(i + 1, j + 1);
            raw(row, :) = [-s, i, j];
        end
    end
    raw = sortrows(raw);
    sav = zeros(size(raw, 1), 3);
    for k = 1:size(raw, 1)
        sav(k, :) = [raw(k, 2), raw(k, 3), -raw(k, 1)];
    end
    trace = zeros(size(raw, 1), 4);
    n_acc = 0;
    rej_same = 0;
    rej_int = 0;
    rej_cap = 0;
    for k = 1:size(sav, 1)
        i = sav(k, 1);
        j = sav(k, 2);
        ri = 0;
        rj = 0;
        for r = 1:length(routes)
            if any(routes{r} == i)
                ri = r;
            end
            if any(routes{r} == j)
                rj = r;
            end
        end
        if ri == rj
            rej_same = rej_same + 1;
        elseif ~(routes{ri}(1) == i || routes{ri}(end) == i) || ...
                ~(routes{rj}(1) == j || routes{rj}(end) == j)
            rej_int = rej_int + 1;
        else
            load = route_load(routes{ri}, dem) + ...
                route_load(routes{rj}, dem);
            if load > cap
                rej_cap = rej_cap + 1;
            else
                a_route = routes{ri};
                if a_route(end) ~= i
                    a_route = a_route(end:-1:1);
                end
                b_route = routes{rj};
                if b_route(1) ~= j
                    b_route = b_route(end:-1:1);
                end
                routes{ri} = [a_route, b_route];
                routes(rj) = [];
                n_acc = n_acc + 1;
                trace(n_acc, :) = [i, j, sav(k, 3), load];
            end
        end
    end
    trace = trace(1:n_acc, :);
end

function routes = nn_solve(cust, D, dem, cap)
    % Sequential nearest neighbour: from the current position
    % drive to the nearest unvisited customer in cust whose
    % demand fits the remaining capacity (ties by smaller id);
    % when none fits, close the route and start a new one.
    unvisited = cust;
    routes = cell(1, 0);
    while length(unvisited) > 0
        route = zeros(1, 0);
        load = 0;
        cur = 0;
        while 1
            best_c = 0;
            best_d = Inf;
            for t = 1:length(unvisited)
                c = unvisited(t);
                if load + dem(c + 1) <= cap && ...
                        D(cur + 1, c + 1) < best_d
                    best_d = D(cur + 1, c + 1);
                    best_c = c;
                end
            end
            if best_c == 0
                break;
            end
            route = [route, best_c];
            load = load + dem(best_c + 1);
            rest = zeros(1, 0);
            for t = 1:length(unvisited)
                if unvisited(t) ~= best_c
                    rest = [rest, unvisited(t)];
                end
            end
            unvisited = rest;
            cur = best_c;
        end
        routes{length(routes) + 1} = route;
    end
end

function d = route_dist(route, D)
    d = D(1, route(1) + 1);
    for k = 1:length(route) - 1
        d = d + D(route(k) + 1, route(k + 1) + 1);
    end
    d = d + D(route(end) + 1, 1);
end

function load = route_load(route, dem)
    load = 0;
    for k = 1:length(route)
        load = load + dem(route(k) + 1);
    end
end

function total = total_dist(routes, D)
    total = 0;
    for r = 1:length(routes)
        total = total + route_dist(routes{r}, D);
    end
end

function routes = sort_routes(routes)
    % Order routes by their smallest customer id.
    mins = zeros(1, length(routes));
    for r = 1:length(routes)
        mins(r) = min(routes{r});
    end
    [~, order] = sort(mins);
    sorted = cell(1, length(routes));
    for r = 1:length(routes)
        sorted{r} = routes{order(r)};
    end
    routes = sorted;
end

function print_routes(routes, D, dem)
    % Per route: length, customer ids, load, distance.
    for r = 1:length(routes)
        route = routes{r};
        fprintf('%.10g\n', length(route));
        for k = 1:length(route)
            fprintf('%.10g\n', route(k));
        end
        fprintf('%.10g\n', route_load(route, dem));
        fprintf('%.10g\n', route_dist(route, D));
    end
end

function m = max_route_dist(routes, D)
    m = 0;
    for r = 1:length(routes)
        m = max(m, route_dist(routes{r}, D));
    end
end

function m = max_route_load(routes, dem)
    m = 0;
    for r = 1:length(routes)
        m = max(m, route_load(routes{r}, dem));
    end
end

function [served, distinct, cap_viol] = ...
        feas_summary(routes, dem, cap, n)
    seen = zeros(1, n);
    served = 0;
    cap_viol = 0;
    for r = 1:length(routes)
        route = routes{r};
        served = served + length(route);
        for k = 1:length(route)
            seen(route(k)) = seen(route(k)) + 1;
        end
        if route_load(route, dem) > cap
            cap_viol = cap_viol + 1;
        end
    end
    distinct = sum(seen > 0);
end
