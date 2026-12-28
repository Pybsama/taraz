% p-centre location problem: where to place p
% stations so that the FARTHEST demand node is as
% close as possible to its nearest station -- the
% minimax member of the facility-location family in
% this course set.  facility.m already covers the
% median objective (best single candidate site and
% best pair, exhaustive), maxcover.m policy 5 already
% prices the exact p-median set, and uflp.m trades
% fixed opening cost against transport cost, so the
% p-median workflow is not repeated here.  What none
% of them asks is the equity / worst-case question a
% planner with a service guarantee asks: minimise
%   r(S) = max over nodes i of min over sites j in S
%          of D(i,j),
% the covering radius of the chosen set S, |S| = p.
% Demand does not enter r(S) at all: a node with
% demand 20 counts exactly as much as a node with
% demand 100.  That blindness is the point of the
% workflow, and the demand-weighted variant and the
% threshold block below price what it costs.
%
% Instance, constructed for this workflow (synthetic,
% not measured from a real city): n = 16 demand nodes
% with coordinates in km and demand dem(i) (calls per
% year, in tens), m = 12 candidate station sites and
% a fleet of p = 3 stations.  D(i,j) is the Euclidean
% distance from node i to site j.  A reference service
% radius Rstd = 5 km is used only to report how much
% demand a set reaches inside a fixed standard; it is
% not part of the p-centre objective.
%
% Policies, in the order printed (ids 1..7).  All
% ties go to the smallest site index, and exact
% searches break ties by the lexicographically
% smallest site set.
%   1. Standalone top-p: rank sites by the radius
%      each achieves alone (its 1-centre radius) and
%      take the best p, ignoring overlap.
%   2. Greedy add: start empty and repeatedly add
%      the site whose addition gives the smallest
%      resulting radius.  Unlike greedy covering,
%      this rule carries no constant-factor guarantee
%      here: the radius is set by the single worst
%      node, so early picks can look useless until
%      the last outlier is reached, and the trace
%      below shows exactly that.
%   3. Greedy + steepest 1-swap: from the greedy set,
%      repeatedly make the single exchange (one site
%      out, one site in) with the smallest radius,
%      until no exchange improves.  The end point is
%      a pairwise local optimum, which need not be
%      the global optimum.
%   4. Multi-start swap: for each site s as a forced
%      first station, complete greedily to p sites and
%      run the same 1-swap descent; keep the best end
%      point (ties: lexicographically smallest set).
%   5. Farthest-point (Gonzalez-style, adapted to
%      candidate sites): start from the best single
%      site, then repeatedly find the demand node
%      farthest from the chosen set and add the
%      candidate site nearest that node.  The classic
%      2-approximation proof needs the new centre to
%      sit ON the farthest demand point; with centres
%      restricted to candidate sites that proof does
%      not carry over, so the ratio below is measured,
%      not guaranteed.
%   6. Exact p-median set, scored on radius: the set
%      minimising demand-weighted distance to the
%      nearest station (the facility.m objective),
%      priced here on the minimax objective, so the
%      cost of optimising the average when the
%      guarantee is about the worst case shows.
%   7. Exact p-centre optimum by enumeration of all
%      C(12,3) = 220 site sets, with the number of
%      optimal sets counted.
%
% Five further questions are answered on the same
% instance.  The fleet-size block solves the exact
% p-centre and the greedy rule for p = 1..8: the
% radius curve, its marginal reductions, the greedy
% excess at each fleet size and the number of optimal
% sets; its floor is the radius with all m sites open,
% set by the node farthest from every candidate, and
% the block reports the smallest fleet reaching that
% floor.  The threshold block fixes a service radius
% R in [3 4 4.5 5 5.5 6] km and compares the demand
% the p-centre optimum reaches inside R against the
% maximal-covering optimum at the same R (the
% maxcover.m objective): minimising the worst
% distance and maximising reached demand are
% different promises.  The weighted block softens the
% demand blindness: minimise max_i w(i) * d(i,S) with
% w(i) = (dem(i)/mean(dem))^alpha for alpha in
% [0 0.25 0.5 0.75 1], so alpha = 0 is the pure
% p-centre and alpha = 1 weights each node's distance
% by its relative demand.  The assignment block lists
% which station serves each node under the optimum,
% with loads.  The robustness block deletes each
% demand node in turn and re-solves: in a minimax
% problem one outlying node can dictate the whole
% plan, so this shows which nodes the plan hangs on.
%
% Printed values, in order, one per line, %.10g:
%   n; m; p; Rstd; total demand; mean demand;
%   minimum demand; maximum demand; floor radius
%   with all m sites open; number of nodes whose
%   nearest candidate is at that floor radius; best
%   standalone (1-centre) radius; the rows cust x,
%   cust y, dem (16 each); cand x, cand y (12 each);
%   standalone radius of each site (12); distance
%   from each node to its nearest candidate site
%   (16).  Then the greedy trace: for each of the p
%   steps, chosen site; radius after the step.  Then
%   the farthest-point trace: for each step, chosen
%   site; the farthest node that triggered it (0 for
%   the first site); radius after the step.  Then,
%   for each policy 1..7: id; the p chosen sites in
%   increasing order; radius; excess over the optimum
%   radius, absolute; excess in percent of the
%   optimum; demand-weighted mean distance to the
%   nearest chosen site; unweighted mean such
%   distance; demand within Rstd of a chosen site;
%   that demand in percent of total; worst node
%   (smallest index attaining the radius); its
%   demand; number of improving swaps the policy
%   made (0 except policies 3 and 4, where policy 4
%   reports the winning run).  Then multi-start
%   detail: for each forced first site s = 1..12: s;
%   the p sites of its end point; its radius; its
%   swap count.  Then the fleet-size block, p = 1..8:
%   p; exact radius; reduction from p - 1 (0 for
%   p = 1, where there is no previous fleet); greedy
%   radius; greedy excess in percent of exact;
%   number of optimal sets; the lexicographically
%   smallest optimal set padded with zeros to length
%   8; demand-weighted mean distance of that set;
%   its demand within Rstd.  Then the floor answer:
%   floor radius; smallest fleet reaching it; number
%   of optimal sets of that size; its
%   lexicographically smallest set (that many sites).
%   Then the threshold block, R in
%   [3 4 4.5 5 5.5 6]: R; demand within R under the
%   p-centre optimum; that in percent of total;
%   exact maximal-covering demand at R; the p sites
%   of its lexicographically smallest optimum; its
%   number of optimal sets; shortfall of the p-centre
%   set below it.  Then the weighted block, alpha in
%   [0 0.25 0.5 0.75 1]: alpha; exact weighted
%   objective; the p sites of the lexicographically
%   smallest optimum; its number of optimal sets;
%   that set's unweighted radius; its demand-weighted
%   mean distance.  Then the assignment block: for
%   each node i = 1..16, its assigned site under the
%   optimum (nearest chosen site, ties to the
%   smallest site index) and that distance; then for
%   each optimal site in increasing order: site;
%   demand load; node count; largest assigned
%   distance in its cluster.  Finally robustness:
%   for each node i = 1..16: i; exact radius with
%   node i deleted; the p sites of the
%   lexicographically smallest optimum; 1 if that
%   set equals the main optimum else 0; then the
%   number of deletions that keep the main set.

cust = [1 1 60; 13 2 60; 11 12 20; 13 13 40;
        0 3 60; 15 5 80; 8 13 100; 14 10 80;
        3 0 40; 10 7 100; 9 15 100; 13 12 20;
        5 1 60; 14 3 20; 10 12 40; 16 15 20];
cand = [9 13; 12 7; 6 14; 12 12; 0 8; 16 10;
        3 2; 10 2; 7 1; 7 9; 15 13; 5 9];
p = 3;
Rstd = 5;
n = size(cust, 1);
m = size(cand, 1);
dem = zeros(1, n);
for i = 1:n
    dem(i) = cust(i, 3);
end
total = sum(dem);
D = dist_matrix(cust, cand);

all_sel = ones(1, m);
floor_radius = radius_of(D, all_sel);
nd_all = nearest_dist(D, all_sel);
n_floor = 0;
for i = 1:n
    if abs(nd_all(i) - floor_radius) <= 1e-9
        n_floor = n_floor + 1;
    end
end
standalone = zeros(1, m);
for j = 1:m
    sel = zeros(1, m);
    sel(j) = 1;
    standalone(j) = radius_of(D, sel);
end

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
fprintf('%.10g\n', p);
fprintf('%.10g\n', Rstd);
fprintf('%.10g\n', total);
fprintf('%.10g\n', total / n);
fprintf('%.10g\n', min(dem));
fprintf('%.10g\n', max(dem));
fprintf('%.10g\n', floor_radius);
fprintf('%.10g\n', n_floor);
fprintf('%.10g\n', min(standalone));
for i = 1:n
    fprintf('%.10g\n', cust(i, 1));
end
for i = 1:n
    fprintf('%.10g\n', cust(i, 2));
end
for i = 1:n
    fprintf('%.10g\n', dem(i));
end
for j = 1:m
    fprintf('%.10g\n', cand(j, 1));
end
for j = 1:m
    fprintf('%.10g\n', cand(j, 2));
end
for j = 1:m
    fprintf('%.10g\n', standalone(j));
end
for i = 1:n
    fprintf('%.10g\n', nd_all(i));
end

% Greedy and farthest-point traces, then the policies.
[greedy_sel, trace_site, trace_radius] = ...
    greedy_center(D, p, zeros(1, m));
for k = 1:p
    fprintf('%.10g\n', trace_site(k));
    fprintf('%.10g\n', trace_radius(k));
end
[fp_sel, fp_site, fp_node, fp_radius] = ...
    farthest_point(D, p);
for k = 1:p
    fprintf('%.10g\n', fp_site(k));
    fprintf('%.10g\n', fp_node(k));
    fprintf('%.10g\n', fp_radius(k));
end

[opt_radius, opt_sel, opt_count] = exact_center(D, p);

% Multi-start detail is computed once here and both
% policy 4 and the detail block read it.
multi_sel = zeros(m, m);
multi_radius = zeros(1, m);
multi_steps = zeros(1, m);
for s = 1:m
    start = zeros(1, m);
    start(s) = 1;
    [g_sel, ts, tr] = greedy_center(D, p, start);
    [end_sel, steps] = swap_improve(D, g_sel);
    for j = 1:m
        multi_sel(s, j) = end_sel(j);
    end
    multi_radius(s) = radius_of(D, end_sel);
    multi_steps(s) = steps;
end
best_multi = 1;
for s = 2:m
    if multi_radius(s) < multi_radius(best_multi) - 1e-9
        best_multi = s;
    elseif abs(multi_radius(s) - multi_radius(best_multi)) <= 1e-9
        cand_sel = zeros(1, m);
        cur_sel = zeros(1, m);
        for j = 1:m
            cand_sel(j) = multi_sel(s, j);
            cur_sel(j) = multi_sel(best_multi, j);
        end
        if lex_smaller(cand_sel, cur_sel) == 1
            best_multi = s;
        end
    end
end

for pid = 1:7
    steps = 0;
    if pid == 1
        sel = standalone_top(standalone, p);
    elseif pid == 2
        sel = greedy_sel;
    elseif pid == 3
        [sel, steps] = swap_improve(D, greedy_sel);
    elseif pid == 4
        sel = zeros(1, m);
        for j = 1:m
            sel(j) = multi_sel(best_multi, j);
        end
        steps = multi_steps(best_multi);
    elseif pid == 5
        sel = fp_sel;
    elseif pid == 6
        sel = exact_median(D, dem, p);
    else
        sel = opt_sel;
    end
    [radius, wmean, umean, within, worst, worst_dem] = ...
        set_stats(D, dem, sel, Rstd);
    fprintf('%.10g\n', pid);
    sites = sel_sites(sel, p);
    for k = 1:p
        fprintf('%.10g\n', sites(k));
    end
    fprintf('%.10g\n', radius);
    fprintf('%.10g\n', radius - opt_radius);
    fprintf('%.10g\n', 100 * (radius - opt_radius) / opt_radius);
    fprintf('%.10g\n', wmean);
    fprintf('%.10g\n', umean);
    fprintf('%.10g\n', within);
    fprintf('%.10g\n', 100 * within / total);
    fprintf('%.10g\n', worst);
    fprintf('%.10g\n', worst_dem);
    fprintf('%.10g\n', steps);
end

% Multi-start detail.
for s = 1:m
    fprintf('%.10g\n', s);
    sel = zeros(1, m);
    for j = 1:m
        sel(j) = multi_sel(s, j);
    end
    sites = sel_sites(sel, p);
    for k = 1:p
        fprintf('%.10g\n', sites(k));
    end
    fprintf('%.10g\n', multi_radius(s));
    fprintf('%.10g\n', multi_steps(s));
end

% Fleet-size block and the floor answer inside it.
prev_radius = 0;
floor_p = 0;
floor_count = 0;
floor_sel = zeros(1, m);
for pp = 1:8
    [r_exact, sel_exact, cnt] = exact_center(D, pp);
    [g_sel, ts, tr] = greedy_center(D, pp, zeros(1, m));
    g_radius = radius_of(D, g_sel);
    [radius, wmean, umean, within, worst, worst_dem] = ...
        set_stats(D, dem, sel_exact, Rstd);
    fprintf('%.10g\n', pp);
    fprintf('%.10g\n', r_exact);
    if pp == 1
        fprintf('%.10g\n', 0);
    else
        fprintf('%.10g\n', prev_radius - r_exact);
    end
    fprintf('%.10g\n', g_radius);
    fprintf('%.10g\n', 100 * (g_radius - r_exact) / r_exact);
    fprintf('%.10g\n', cnt);
    sites = sel_sites(sel_exact, pp);
    for k = 1:8
        if k <= pp
            fprintf('%.10g\n', sites(k));
        else
            fprintf('%.10g\n', 0);
        end
    end
    fprintf('%.10g\n', wmean);
    fprintf('%.10g\n', within);
    prev_radius = r_exact;
    if floor_p == 0 && abs(r_exact - floor_radius) <= 1e-9
        floor_p = pp;
        floor_count = cnt;
        floor_sel = sel_exact;
    end
end
fprintf('%.10g\n', floor_radius);
fprintf('%.10g\n', floor_p);
fprintf('%.10g\n', floor_count);
sites = sel_sites(floor_sel, floor_p);
for k = 1:floor_p
    fprintf('%.10g\n', sites(k));
end

% Threshold block: worst-case promise against
% reached-demand promise at a fixed service radius.
radii = [3 4 4.5 5 5.5 6];
nd_opt = nearest_dist(D, opt_sel);
for ri = 1:6
    R = radii(ri);
    within_opt = 0;
    for i = 1:n
        if nd_opt(i) <= R
            within_opt = within_opt + dem(i);
        end
    end
    [cov_exact, sel_exact, cnt] = exact_cover(D, dem, p, R);
    fprintf('%.10g\n', R);
    fprintf('%.10g\n', within_opt);
    fprintf('%.10g\n', 100 * within_opt / total);
    fprintf('%.10g\n', cov_exact);
    sites = sel_sites(sel_exact, p);
    for k = 1:p
        fprintf('%.10g\n', sites(k));
    end
    fprintf('%.10g\n', cnt);
    fprintf('%.10g\n', cov_exact - within_opt);
end

% Weighted block: soften the demand blindness.
alphas = [0 0.25 0.5 0.75 1];
for ai = 1:5
    alpha = alphas(ai);
    [obj, sel, cnt] = exact_weighted(D, dem, p, alpha);
    [radius, wmean, umean, within, worst, worst_dem] = ...
        set_stats(D, dem, sel, Rstd);
    fprintf('%.10g\n', alpha);
    fprintf('%.10g\n', obj);
    sites = sel_sites(sel, p);
    for k = 1:p
        fprintf('%.10g\n', sites(k));
    end
    fprintf('%.10g\n', cnt);
    fprintf('%.10g\n', radius);
    fprintf('%.10g\n', wmean);
end

% Assignment block under the optimum.
opt_sites = sel_sites(opt_sel, p);
assign = zeros(1, n);
for i = 1:n
    best_j = opt_sites(1);
    best_d = D(i, best_j);
    for k = 2:p
        j = opt_sites(k);
        if D(i, j) < best_d
            best_d = D(i, j);
            best_j = j;
        end
    end
    assign(i) = best_j;
    fprintf('%.10g\n', best_j);
    fprintf('%.10g\n', best_d);
end
for k = 1:p
    j = opt_sites(k);
    load = 0;
    count = 0;
    cluster_max = 0;
    for i = 1:n
        if assign(i) == j
            load = load + dem(i);
            count = count + 1;
            if D(i, j) > cluster_max
                cluster_max = D(i, j);
            end
        end
    end
    fprintf('%.10g\n', j);
    fprintf('%.10g\n', load);
    fprintf('%.10g\n', count);
    fprintf('%.10g\n', cluster_max);
end

% Robustness: delete each demand node in turn.
keep = 0;
for i = 1:n
    D2 = zeros(n - 1, m);
    row = 0;
    for ii = 1:n
        if ii ~= i
            row = row + 1;
            for j = 1:m
                D2(row, j) = D(ii, j);
            end
        end
    end
    [r_exact, sel_exact, cnt] = exact_center(D2, p);
    same = 1;
    for j = 1:m
        if sel_exact(j) ~= opt_sel(j)
            same = 0;
        end
    end
    keep = keep + same;
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', r_exact);
    sites = sel_sites(sel_exact, p);
    for k = 1:p
        fprintf('%.10g\n', sites(k));
    end
    fprintf('%.10g\n', same);
end
fprintf('%.10g\n', keep);

function D = dist_matrix(cust, cand)
    % Euclidean node-to-site distances, n by m.
    n = size(cust, 1);
    m = size(cand, 1);
    D = zeros(n, m);
    for i = 1:n
        for j = 1:m
            dx = cust(i, 1) - cand(j, 1);
            dy = cust(i, 2) - cand(j, 2);
            D(i, j) = sqrt(dx * dx + dy * dy);
        end
    end
end

function nd = nearest_dist(D, sel)
    % Distance from each node to its nearest chosen
    % site, as an n by 1 column.  Unchosen columns
    % are pushed away by a large constant so the row
    % minimum is over chosen sites only.
    nd = min(D + 1000000000 * (1 - sel), [], 2);
end

function r = radius_of(D, sel)
    % Covering radius of a set: the largest
    % nearest-chosen-site distance over all nodes.
    r = max(nearest_dist(D, sel));
end

function sites = sel_sites(sel, pp)
    % The pp chosen site indices, increasing.
    sites = zeros(1, pp);
    k = 0;
    for j = 1:length(sel)
        if sel(j) == 1
            k = k + 1;
            sites(k) = j;
        end
    end
end

function r = lex_smaller(a, b)
    % 1 when set a is lexicographically smaller than
    % set b as increasing site lists: at the first
    % site where membership differs, a holds it and
    % b does not.  Equal sets give 0.
    r = 0;
    done = 0;
    for j = 1:length(a)
        if done == 0 && a(j) ~= b(j)
            if a(j) == 1
                r = 1;
            end
            done = 1;
        end
    end
end

function sel = mask_sel(mask, m)
    % Indicator row of the subset coded by mask:
    % bit j-1 of mask is membership of site j.
    sel = mod(floor(mask ./ 2.^(0:(m - 1))), 2);
end

function [best, best_sel, count] = exact_center(D, pp)
    % Exact p-centre optimum over all pp-site sets by
    % subset enumeration; count is the number of
    % optimal sets and best_sel the lexicographically
    % smallest of them.  Radii within 1e-9 count as
    % tied.
    m = size(D, 2);
    best = -1;
    best_sel = zeros(1, m);
    count = 0;
    for mask = 0:(2^m - 1)
        sel = mask_sel(mask, m);
        if sum(sel) == pp
            v = radius_of(D, sel);
            if best < 0 || v < best - 1e-9
                best = v;
                best_sel = sel;
                count = 1;
            elseif abs(v - best) <= 1e-9
                count = count + 1;
                if lex_smaller(sel, best_sel) == 1
                    best_sel = sel;
                end
            end
        end
    end
end

function [obj, best_sel, count] = exact_weighted(D, dem, pp, alpha)
    % Exact demand-weighted p-centre: minimise
    % max_i w(i) * d(i,S) with
    % w(i) = (dem(i)/mean(dem))^alpha over pp-site
    % sets; alpha = 0 is the pure p-centre.  Ties
    % within 1e-9 are counted, lexicographically
    % smallest set kept.
    n = size(D, 1);
    m = size(D, 2);
    mean_dem = sum(dem) / n;
    w = zeros(n, 1);
    for i = 1:n
        w(i) = (dem(i) / mean_dem)^alpha;
    end
    obj = -1;
    best_sel = zeros(1, m);
    count = 0;
    for mask = 0:(2^m - 1)
        sel = mask_sel(mask, m);
        if sum(sel) == pp
            v = max(w .* nearest_dist(D, sel));
            if obj < 0 || v < obj - 1e-9
                obj = v;
                best_sel = sel;
                count = 1;
            elseif abs(v - obj) <= 1e-9
                count = count + 1;
                if lex_smaller(sel, best_sel) == 1
                    best_sel = sel;
                end
            end
        end
    end
end

function [covd, best_sel, count] = exact_cover(D, dem, pp, R)
    % Exact maximal-covering demand within radius R
    % over pp-site sets (the maxcover.m objective, for
    % the threshold comparison); count is the number
    % of optimal sets, best_sel the lexicographically
    % smallest.
    m = size(D, 2);
    covd = -1;
    best_sel = zeros(1, m);
    count = 0;
    for mask = 0:(2^m - 1)
        sel = mask_sel(mask, m);
        if sum(sel) == pp
            nd = nearest_dist(D, sel);
            v = dem * (nd <= R);
            if v > covd
                covd = v;
                best_sel = sel;
                count = 1;
            elseif v == covd
                count = count + 1;
                if lex_smaller(sel, best_sel) == 1
                    best_sel = sel;
                end
            end
        end
    end
end

function sel = exact_median(D, dem, pp)
    % Exact p-median set: minimises demand-weighted
    % distance to the nearest chosen site; ties to
    % the lexicographically smallest set.
    m = size(D, 2);
    best = -1;
    sel = zeros(1, m);
    for mask = 0:(2^m - 1)
        trial = mask_sel(mask, m);
        if sum(trial) == pp
            v = dem * nearest_dist(D, trial);
            if best < 0 || v < best - 1e-9
                best = v;
                sel = trial;
            elseif abs(v - best) <= 1e-9
                if lex_smaller(trial, sel) == 1
                    sel = trial;
                end
            end
        end
    end
end

function [sel, trace_site, trace_radius] = ...
        greedy_center(D, pp, start)
    % Greedy add from a starting set (empty, or one
    % forced site): each step adds the site giving
    % the smallest resulting radius, ties to the
    % smallest index.  The trace records the steps
    % taken here, not the forced start.
    m = size(D, 2);
    sel = start;
    have = 0;
    for j = 1:m
        have = have + sel(j);
    end
    steps = pp - have;
    trace_site = zeros(1, steps);
    trace_radius = zeros(1, steps);
    for k = 1:steps
        best_j = 0;
        best_v = -1;
        for j = 1:m
            if sel(j) == 0
                trial = sel;
                trial(j) = 1;
                v = radius_of(D, trial);
                if best_v < 0 || v < best_v
                    best_v = v;
                    best_j = j;
                end
            end
        end
        sel(best_j) = 1;
        trace_site(k) = best_j;
        trace_radius(k) = best_v;
    end
end

function [sel, steps] = swap_improve(D, sel)
    % Steepest 1-swap descent: repeatedly make the
    % exchange (site out, site in) with the smallest
    % radius; ties go to the first pair in
    % out-ascending, in-ascending order.  Stops at a
    % pairwise local optimum.
    m = size(D, 2);
    steps = 0;
    cur = radius_of(D, sel);
    improved = 1;
    while improved == 1
        improved = 0;
        best_v = cur;
        best_sel = sel;
        for a = 1:m
            if sel(a) == 1
                for b = 1:m
                    if sel(b) == 0
                        trial = sel;
                        trial(a) = 0;
                        trial(b) = 1;
                        v = radius_of(D, trial);
                        if v < best_v
                            best_v = v;
                            best_sel = trial;
                        end
                    end
                end
            end
        end
        if best_v < cur
            sel = best_sel;
            cur = best_v;
            steps = steps + 1;
            improved = 1;
        end
    end
end

function sel = standalone_top(standalone, pp)
    % The pp sites with the smallest standalone
    % radius, ties to the smallest index, overlap
    % ignored.
    m = length(standalone);
    sel = zeros(1, m);
    for k = 1:pp
        best_j = 0;
        best_v = -1;
        for j = 1:m
            if sel(j) == 0 && (best_v < 0 || standalone(j) < best_v)
                best_v = standalone(j);
                best_j = j;
            end
        end
        sel(best_j) = 1;
    end
end

function [sel, trace_site, trace_node, trace_radius] = ...
        farthest_point(D, pp)
    % Farthest-point rule adapted to candidate sites:
    % first the best single site (smallest standalone
    % radius, ties to the smallest index), then
    % repeatedly the candidate site nearest the
    % demand node farthest from the chosen set (ties:
    % smallest node index, then smallest site index).
    n = size(D, 1);
    m = size(D, 2);
    sel = zeros(1, m);
    trace_site = zeros(1, pp);
    trace_node = zeros(1, pp);
    trace_radius = zeros(1, pp);
    best_j = 1;
    best_v = -1;
    for j = 1:m
        trial = zeros(1, m);
        trial(j) = 1;
        v = radius_of(D, trial);
        if best_v < 0 || v < best_v
            best_v = v;
            best_j = j;
        end
    end
    sel(best_j) = 1;
    trace_site(1) = best_j;
    trace_node(1) = 0;
    trace_radius(1) = best_v;
    for k = 2:pp
        nd = nearest_dist(D, sel);
        far_i = 1;
        far_d = nd(1);
        for i = 2:n
            if nd(i) > far_d
                far_d = nd(i);
                far_i = i;
            end
        end
        best_j = 0;
        best_v = -1;
        for j = 1:m
            if sel(j) == 0 && (best_v < 0 || D(far_i, j) < best_v)
                best_v = D(far_i, j);
                best_j = j;
            end
        end
        sel(best_j) = 1;
        trace_site(k) = best_j;
        trace_node(k) = far_i;
        trace_radius(k) = radius_of(D, sel);
    end
end

function [radius, wmean, umean, within, worst, worst_dem] = ...
        set_stats(D, dem, sel, Rstd)
    % Radius and distance profile of one set.  The
    % worst node is the smallest index attaining the
    % radius.
    n = size(D, 1);
    nd = nearest_dist(D, sel);
    radius = max(nd);
    wmean = (dem * nd) / sum(dem);
    umean = sum(nd) / n;
    within = dem * (nd <= Rstd);
    worst = 1;
    for i = 2:n
        if nd(i) > nd(worst)
            worst = i;
        end
    end
    worst_dem = dem(worst);
end
