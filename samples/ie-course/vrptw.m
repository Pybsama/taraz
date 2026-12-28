% Vehicle routing with time windows (VRPTW): one depot, nine
% customers, three identical vehicles of capacity 50. Coordinates
% are kilometres on a grid, distances are Euclidean, vehicles
% travel at 1 km per minute, and every customer takes 10 minutes
% to serve. Customer i may be served only inside its time window
% [ready(i), due(i)] (minutes after the depot opens); arriving
% early means waiting, arriving after due(i) is infeasible, and
% every vehicle must be back at the depot by minute 480. A route
% is feasible when its total demand fits the capacity and every
% window is met in visit order. The objective is total distance.
%
% Two classical heuristics are run and compared:
%   1. Clarke-Wright savings: start with one route per customer,
%      then repeatedly merge the end of one route with the start
%      of another in decreasing order of the saving
%      s(i,j) = d(i,depot) + d(depot,j) - d(i,j), whenever the
%      merged route stays feasible (capacity and windows). The
%      saving is symmetric, s(i,j) = s(j,i), so ties are broken
%      by the smaller i, then the smaller j: the savings table is
%      stored as [-s, i, j] and sorted lexicographically.
%   2. Local search on the savings solution, best improvement:
%      each pass examines every intra-route 2-opt reversal, every
%      relocation of one customer to another route, and every
%      swap of two customers between routes (in that order),
%      applies the single feasible move with the largest distance
%      reduction, and repeats until no move improves. Ties keep
%      the first move found in that examination order.
%
% Printed values, in order: number of customers; vehicles
% available; vehicle capacity; total demand; capacity lower bound
% on the number of vehicles, ceil(total demand / capacity); then
% for the savings stage: number of routes, total distance, merges
% accepted, candidate merges rejected for capacity, candidate
% merges rejected for time windows, and per route its length, its
% customer ids in visit order, its load, its distance, its return
% time to the depot, and the service-start time at each customer;
% then for the local-search stage: moves applied, number of
% routes, total distance, improvement over savings in percent,
% and the same per-route block; finally a feasibility summary of
% the local-search solution: customers served, time-window
% violations, capacity violations, largest route load, latest
% return time, and total waiting time. Row 1 of every data array
% is the depot; customer i is row i+1.
xy = [0 0;          % depot
      12 6;         % customer 1
      18 -4;        % customer 2
      8 -14;        % customer 3
      -10 12;       % customer 4
      -16 2;        % customer 5
      -8 -12;       % customer 6
      4 18;         % customer 7
      22 12;        % customer 8
      -20 -10];     % customer 9
dem = [0 14 12 16 10 18 12 8 10 14];          % demand, depot first
ready = [0 30 60 0 90 0 120 150 180 60];      % window opens
due = [480 150 200 120 240 160 300 330 360 220]; % window closes
serv = [0 10 10 10 10 10 10 10 10 10];        % service minutes
cap = 50;
nveh = 3;
n = 9;

% Euclidean distance matrix; D(i+1, j+1) is customer i to j,
% with i = 0 or j = 0 meaning the depot.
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

% --- Stage 1: Clarke-Wright savings ---
routes = cell(1, n);
for i = 1:n
    routes{i} = i;
end
sav = zeros(n * (n - 1), 3);
row = 0;
for i = 1:n
    for j = 1:n
        if i ~= j
            row = row + 1;
            s = D(i + 1, 1) + D(1, j + 1) - D(i + 1, j + 1);
            sav(row, :) = [-s, i, j];
        end
    end
end
sav = sortrows(sav);                % decreasing s, ties by i then j
merges = 0;
rej_cap = 0;
rej_win = 0;
for k = 1:size(sav, 1)
    i = sav(k, 2);
    j = sav(k, 3);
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
    if ri ~= rj && routes{ri}(end) == i && routes{rj}(1) == j
        merged = [routes{ri} routes{rj}];
        load = 0;
        for t = 1:length(merged)
            load = load + dem(merged(t) + 1);
        end
        if load > cap
            rej_cap = rej_cap + 1;
        else
            [feas, ~, ~, ~, ~, ~] = eval_route(merged, D, dem, ...
                ready, due, serv, cap);
            if feas == 1
                routes{ri} = merged;
                routes(rj) = [];
                merges = merges + 1;
            else
                rej_win = rej_win + 1;
            end
        end
    end
end
cw_routes = routes;
cw_total = total_dist(cw_routes, D, dem, ready, due, serv, cap);

% --- Stage 2: best-improvement local search ---
moves = 0;
improved = 1;
while improved == 1
    improved = 0;
    cur = total_dist(routes, D, dem, ready, due, serv, cap);
    best_total = Inf;
    best_routes = routes;
    % Intra-route 2-opt reversals.
    for a = 1:length(routes)
        r = routes{a};
        for i = 1:length(r)
            for j = i + 1:length(r)
                cand = [r(1:i - 1) r(j:-1:i) r(j + 1:end)];
                [feas, ~, ~, ~, ~, ~] = eval_route(cand, D, dem, ...
                    ready, due, serv, cap);
                if feas == 1
                    nr = routes;
                    nr{a} = cand;
                    t = total_dist(nr, D, dem, ready, due, serv, cap);
                    if t < cur - 1e-9 && t < best_total
                        best_total = t;
                        best_routes = nr;
                    end
                end
            end
        end
    end
    % Relocate one customer to another route.
    for a = 1:length(routes)
        for i = 1:length(routes{a})
            cust = routes{a}(i);
            rest = [routes{a}(1:i - 1) routes{a}(i + 1:end)];
            [feas_rest, ~, ~, ~, ~, ~] = eval_route(rest, D, dem, ...
                ready, due, serv, cap);
            if feas_rest == 1
                for b = 1:length(routes)
                    if b ~= a
                        for pos = 1:length(routes{b}) + 1
                            cand = [routes{b}(1:pos - 1) cust ...
                                routes{b}(pos:end)];
                            [feas, ~, ~, ~, ~, ~] = eval_route(cand, ...
                                D, dem, ready, due, serv, cap);
                            if feas == 1
                                nr = routes;
                                nr{a} = rest;
                                nr{b} = cand;
                                t = total_dist(nr, D, dem, ready, ...
                                    due, serv, cap);
                                if t < cur - 1e-9 && t < best_total
                                    best_total = t;
                                    best_routes = nr;
                                end
                            end
                        end
                    end
                end
            end
        end
    end
    % Swap two customers between routes.
    for a = 1:length(routes)
        for b = a + 1:length(routes)
            for i = 1:length(routes{a})
                for j = 1:length(routes{b})
                    ca = routes{a};
                    cb = routes{b};
                    tmp = ca(i);
                    ca(i) = cb(j);
                    cb(j) = tmp;
                    [feas_a, ~, ~, ~, ~, ~] = eval_route(ca, D, dem, ...
                        ready, due, serv, cap);
                    [feas_b, ~, ~, ~, ~, ~] = eval_route(cb, D, dem, ...
                        ready, due, serv, cap);
                    if feas_a == 1 && feas_b == 1
                        nr = routes;
                        nr{a} = ca;
                        nr{b} = cb;
                        t = total_dist(nr, D, dem, ready, due, serv, cap);
                        if t < cur - 1e-9 && t < best_total
                            best_total = t;
                            best_routes = nr;
                        end
                    end
                end
            end
        end
    end
    if best_total < Inf
        routes = cell(1, 0);
        for r = 1:length(best_routes)
            if length(best_routes{r}) > 0
                routes{length(routes) + 1} = best_routes{r};
            end
        end
        moves = moves + 1;
        improved = 1;
    end
end
ls_routes = routes;
ls_total = total_dist(ls_routes, D, dem, ready, due, serv, cap);
improvement = 100 * (cw_total - ls_total) / cw_total;

% --- Feasibility summary of the local-search solution ---
served = 0;
win_viol = 0;
cap_viol = 0;
max_load = 0;
latest_return = 0;
total_wait = 0;
for r = 1:length(ls_routes)
    route = ls_routes{r};
    served = served + length(route);
    [~, ~, load, ret, wait, starts] = eval_route(route, D, dem, ...
        ready, due, serv, cap);
    if load > cap
        cap_viol = cap_viol + 1;
    end
    max_load = max(max_load, load);
    latest_return = max(latest_return, ret);
    total_wait = total_wait + wait;
    for t = 1:length(route)
        if starts(t) > due(route(t) + 1)
            win_viol = win_viol + 1;
        end
    end
end

fprintf('%.10g\n', n);
fprintf('%.10g\n', nveh);
fprintf('%.10g\n', cap);
fprintf('%.10g\n', total_dem);
fprintf('%.10g\n', veh_lb);
fprintf('%.10g\n', length(cw_routes));
fprintf('%.10g\n', cw_total);
fprintf('%.10g\n', merges);
fprintf('%.10g\n', rej_cap);
fprintf('%.10g\n', rej_win);
print_routes(cw_routes, D, dem, ready, due, serv, cap);
fprintf('%.10g\n', moves);
fprintf('%.10g\n', length(ls_routes));
fprintf('%.10g\n', ls_total);
fprintf('%.10g\n', improvement);
print_routes(ls_routes, D, dem, ready, due, serv, cap);
fprintf('%.10g\n', served);
fprintf('%.10g\n', win_viol);
fprintf('%.10g\n', cap_viol);
fprintf('%.10g\n', max_load);
fprintf('%.10g\n', latest_return);
fprintf('%.10g\n', total_wait);

function [feas, dist, load, ret, wait, starts] = eval_route( ...
        route, D, dem, ready, due, serv, cap)
    % Feasibility, distance, load, depot return time, waiting
    % time and service-start times of one route (customer ids).
    % The vehicle leaves the depot at time 0 and must return by
    % due(1); waiting before ready(i) is allowed.
    feas = 1;
    dist = 0;
    load = 0;
    wait = 0;
    starts = zeros(1, length(route));
    t = 0;
    prev = 0;
    for k = 1:length(route)
        i = route(k);
        load = load + dem(i + 1);
        dist = dist + D(prev + 1, i + 1);
        t = t + D(prev + 1, i + 1);
        if t > due(i + 1)
            feas = 0;
        end
        if t < ready(i + 1)
            wait = wait + ready(i + 1) - t;
            t = ready(i + 1);
        end
        starts(k) = t;
        t = t + serv(i + 1);
        prev = i;
    end
    dist = dist + D(prev + 1, 1);
    ret = t + D(prev + 1, 1);
    if load > cap || ret > due(1)
        feas = 0;
    end
end

function total = total_dist(routes, D, dem, ready, due, serv, cap)
    total = 0;
    for r = 1:length(routes)
        if length(routes{r}) > 0
            [~, dist, ~, ~, ~, ~] = eval_route(routes{r}, D, dem, ...
                ready, due, serv, cap);
            total = total + dist;
        end
    end
end

function print_routes(routes, D, dem, ready, due, serv, cap)
    % Per route: length, customer ids, load, distance, return
    % time, service-start time at each customer.
    for r = 1:length(routes)
        route = routes{r};
        [~, dist, load, ret, ~, starts] = eval_route(route, D, ...
            dem, ready, due, serv, cap);
        fprintf('%.10g\n', length(route));
        for k = 1:length(route)
            fprintf('%.10g\n', route(k));
        end
        fprintf('%.10g\n', load);
        fprintf('%.10g\n', dist);
        fprintf('%.10g\n', ret);
        for k = 1:length(route)
            fprintf('%.10g\n', starts(k));
        end
    end
end
