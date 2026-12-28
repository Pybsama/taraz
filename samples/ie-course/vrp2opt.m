% Capacitated vehicle routing with local search: Clarke-Wright
% savings construction followed by intra-route 2-opt
% improvement. One depot, fourteen customers, identical
% vehicles of capacity cap = 60, Euclidean distances in
% kilometres, demand(i) the load of customer i, every route
% starting and ending at the depot with load at most cap, and
% total distance the objective. vrp.m studies the same problem
% class with savings versus nearest neighbour and lower
% bounds; on that instance every savings route is already
% 2-opt optimal, so the improvement phase changes nothing
% there. This workflow uses a second instance on which the
% construction order inside one route is genuinely wasteful,
% and asks three questions: how much does 2-opt recover, how
% far is the result above provable lower bounds, and -- on a
% nine-customer sub-instance small enough for exact solution
% -- how far is it from the true optimum.
%
% Instance. Total demand is 205, so at least
% ceil(205 / 60) = 4 vehicles are necessary. Demands run from
% 8 to 20 against cap 60, so a vehicle carries at most five
% of these customers and capacity, not geography alone,
% decides the route partition.
%
% Phase 1, Clarke-Wright savings, parallel version, exactly
% as in vrp.m. Start with one route per customer. For every
% pair i < j the saving is s(i,j) = d(0,i) + d(0,j) - d(i,j)
% with 0 the depot. Pairs are processed in decreasing s,
% ties by smaller i then smaller j. A pair merges when i and
% j are in different routes, each at an end of its route, and
% the combined load fits cap; routes are oriented so i ends
% its route and j starts its route, then concatenated. Each
% pair is classified once, in this order: rejected-same-route,
% rejected-interior, rejected-capacity, or accepted.
%
% Phase 2, intra-route 2-opt, first improvement. For each
% route separately, scan segment starts a = 1..len-1 and
% segment ends b = a+1..len in increasing order; reversing
% the segment route(a:b) is accepted when it strictly lowers
% the route distance (by more than 1e-9), and the scan then
% restarts from a = 1. The phase ends when a full scan finds
% no improving reversal, so every final route is 2-opt
% optimal: no single segment reversal shortens it. Loads do
% not change in this phase, so capacity feasibility is
% inherited from phase 1. What 2-opt cannot do is move a
% customer between routes; the witness checks separately
% whether any single relocate or swap between the final
% routes would still improve the total.
%
% Lower bounds, as in vrp.m. (a) Radial: total distance is at
% least 2*sum_i demand(i)*d(0,i) / cap. (b) Minimum spanning
% tree over depot plus customers (Prim from the depot, ties
% by smaller node id): deleting one depot edge from each
% route cycle leaves a spanning tree. (c) Degree bound: each
% customer has degree 2 and the depot degree 2*k with
% k >= ceil(total demand / cap); half the sum of the smallest
% incident distances (two per customer, the 2*k smallest
% depot distances) bounds the total. The best (largest) of
% the three is the reported bound.
%
% Sub-instance. Customers 4, 5, 6, 7, 8, 10, 11, 12, 14 with
% the same cap go through both phases here; the witness
% solves that sub-instance to
% proven optimality by brute-force enumeration of route
% partitions and customer orders, so the gaps printed there
% are exact, not bound gaps.
%
% Printed values, in order: n; cap; total demand; vehicle
% lower bound; sub-instance size; coordinates xy row by row
% (depot first, 15 x 2); demands (depot first, 15); upper
% triangle of the distance matrix over the 15 nodes in
% row-major order; number of savings pairs; per pair in
% processing order i, j, s(i,j); merges accepted, rejected
% same-route, rejected interior, rejected capacity; per
% accepted merge i, j, s, load after merging; Clarke-Wright
% route count; per route (routes sorted by smallest customer
% id) its length, customer ids, load and distance; total
% distance. Then 2-opt: per route in the same order its
% reversal count, length, customer ids, load and distance;
% total distance; improvement over construction, absolute
% and percent; total reversals. Bounds: radial, MST weight,
% degree bound, best bound; construction gap over best
% bound, percent; 2-opt gap over best bound, percent.
% Sub-instance: its customer ids; total demand; vehicle
% lower bound; construction route count, per-route block,
% total; 2-opt per-route block with reversal counts, total,
% improvement absolute and percent, total reversals.
% Feasibility: customers served, distinct customers served
% and capacity violations, for construction and for 2-opt.
% Row 1 of xy and dem is the depot; customer i is row i + 1.
n = 14;
cap = 60;
subM = 9;
xy = [0 0;          % depot
      -3 -19;       % customer 1
      -18 -2;       % customer 2
      17 -26;       % customer 3
      -29 -11;      % customer 4
      -11 0;        % customer 5
      -17 -12;      % customer 6
      0 20;         % customer 7
      20 16;        % customer 8
      5 -22;        % customer 9
      7 28;         % customer 10
      -16 -25;      % customer 11
      4 -28;        % customer 12
      17 -13;       % customer 13
      -9 28];       % customer 14
dem = [0 8 17 12 16 17 14 17 13 10 20 16 20 17 8];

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

% --- Phase 1: Clarke-Wright savings (parallel) ---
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

% --- Phase 2: intra-route 2-opt, first improvement ---
[opt_routes, rev_counts] = two_opt_all(cw_routes, D);
opt_total = total_dist(opt_routes, D);
print_routes_rev(opt_routes, rev_counts, D, dem);
fprintf('%.10g\n', opt_total);
fprintf('%.10g\n', cw_total - opt_total);
fprintf('%.10g\n', 100 * (cw_total - opt_total) / cw_total);
fprintf('%.10g\n', sum(rev_counts));

% --- Lower bounds: radial, MST, degree ---
rad_num = 0;
for i = 1:n
    rad_num = rad_num + dem(i + 1) * D(1, i + 1);
end
radial = 2 * rad_num / cap;
in_tree = zeros(1, n + 1);
best = ones(1, n + 1) * Inf;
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
        end
    end
end
deg_sum = 0;
for i = 1:n
    row = D(i + 1, :);
    row(i + 1) = Inf;
    srow = sort(row);
    deg_sum = deg_sum + srow(1) + srow(2);
end
depot_sorted = sort(D(1, 2:n + 1));
deg_sum = deg_sum + sum(depot_sorted(1:2 * veh_lb));
degree_bound = deg_sum / 2;
best_bound = max([radial, mst_weight, degree_bound]);
fprintf('%.10g\n', radial);
fprintf('%.10g\n', mst_weight);
fprintf('%.10g\n', degree_bound);
fprintf('%.10g\n', best_bound);
fprintf('%.10g\n', 100 * (cw_total - best_bound) / best_bound);
fprintf('%.10g\n', 100 * (opt_total - best_bound) / best_bound);

% --- Sub-instance: customers 1..subM, both phases ---
sub_cust = [4 5 6 7 8 10 11 12 14];
for k = 1:subM
    fprintf('%.10g\n', sub_cust(k));
end
sub_dem = 0;
for k = 1:subM
    sub_dem = sub_dem + dem(sub_cust(k) + 1);
end
fprintf('%.10g\n', sub_dem);
fprintf('%.10g\n', ceil(sub_dem / cap));
[sub_cw, ~, ~, ~, ~, ~, ~] = cw_solve(sub_cust, D, dem, cap);
sub_cw = sort_routes(sub_cw);
sub_cw_total = total_dist(sub_cw, D);
fprintf('%.10g\n', length(sub_cw));
print_routes(sub_cw, D, dem);
fprintf('%.10g\n', sub_cw_total);
[sub_opt, sub_rev] = two_opt_all(sub_cw, D);
sub_opt_total = total_dist(sub_opt, D);
print_routes_rev(sub_opt, sub_rev, D, dem);
fprintf('%.10g\n', sub_opt_total);
fprintf('%.10g\n', sub_cw_total - sub_opt_total);
fprintf('%.10g\n', 100 * (sub_cw_total - sub_opt_total) / ...
    sub_cw_total);
fprintf('%.10g\n', sum(sub_rev));

% --- Feasibility summary ---
[served, distinct, cap_viol] = feas_summary(cw_routes, dem, cap, n);
fprintf('%.10g\n', served);
fprintf('%.10g\n', distinct);
fprintf('%.10g\n', cap_viol);
[served, distinct, cap_viol] = feas_summary(opt_routes, dem, cap, n);
fprintf('%.10g\n', served);
fprintf('%.10g\n', distinct);
fprintf('%.10g\n', cap_viol);

function [routes, sav, trace, n_acc, rej_same, rej_int, rej_cap] = ...
        cw_solve(cust, D, dem, cap)
    % Parallel Clarke-Wright on customer ids cust, as in vrp.m.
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

function [routes, rev_counts] = two_opt_all(routes, D)
    % 2-opt each route in place; rev_counts(r) is the number
    % of accepted reversals on route r.
    rev_counts = zeros(1, length(routes));
    for r = 1:length(routes)
        [routes{r}, rev_counts(r)] = two_opt_route(routes{r}, D);
    end
end

function [route, reversals] = two_opt_route(route, D)
    % First-improvement 2-opt as specified in the header: scan
    % segment starts and ends in increasing order, accept the
    % first strictly improving reversal, restart the scan.
    reversals = 0;
    improved = 1;
    while improved == 1
        improved = 0;
        cur = route_dist(route, D);
        a = 1;
        while a <= length(route) - 1 && improved == 0
            b = a + 1;
            while b <= length(route) && improved == 0
                cand = [route(1:a - 1), route(b:-1:a), ...
                    route(b + 1:end)];
                if route_dist(cand, D) < cur - 1e-9
                    route = cand;
                    reversals = reversals + 1;
                    improved = 1;
                end
                b = b + 1;
            end
            a = a + 1;
        end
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

function print_routes_rev(routes, rev_counts, D, dem)
    % Per route: reversal count, length, ids, load, distance.
    for r = 1:length(routes)
        fprintf('%.10g\n', rev_counts(r));
        route = routes{r};
        fprintf('%.10g\n', length(route));
        for k = 1:length(route)
            fprintf('%.10g\n', route(k));
        end
        fprintf('%.10g\n', route_load(route, dem));
        fprintf('%.10g\n', route_dist(route, D));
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
