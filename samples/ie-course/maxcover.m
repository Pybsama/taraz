% Maximal covering location problem (MCLP): where to
% place p ambulance / fire stations so that as much
% demand as possible lies within a response radius R
% of a station (Church and ReVelle 1974).  This is
% the covering member of the facility-location family
% in this course set: facility.m minimises weighted
% distance (median), uflp.m trades fixed opening cost
% against transport cost, and shiftsched.m covers
% hourly staffing demand; none of them maximises the
% demand reached inside a hard service radius, which
% is the question an emergency-service planner with a
% fixed fleet of p stations actually asks.
%
% Instance, constructed for this workflow (synthetic,
% not measured from a real city): n = 14 demand nodes
% with coordinates in km and demand dem(i) (calls per
% year, in tens), m = 10 candidate station sites, a
% fleet of p = 3 stations and a response radius
% R = 4 km.  Node i is covered by site j when the
% Euclidean distance D(i,j) <= R.  A set S of p sites
% covers node i when at least one chosen site covers
% it; the objective is the covered demand
%   f(S) = sum over covered i of dem(i),
% counted once however many stations reach the node.
% Every node is coverable by at least one candidate,
% so full coverage is a question of fleet size, not
% of geography; the location set covering problem
% (LSCP) block below prices that fleet size exactly.
%
% Policies, in the order printed (ids 1..6).  All
% ties go to the smallest site index, and exact
% searches break ties by the lexicographically
% smallest site set.
%   1. Standalone top-p: rank sites by the demand
%      each covers alone and take the best p, ignoring
%      overlap between them.
%   2. Greedy add: start empty and repeatedly add
%      the site with the largest marginal covered
%      demand.  Coverage is monotone submodular, so
%      greedy is guaranteed at least the fraction
%      1 - (1 - 1/p)^p of the optimum (for p = 3,
%      19/27 = 70.37%); the printed bound block
%      measures how far above that floor it lands.
%   3. Greedy + steepest 1-swap: from the greedy set,
%      repeatedly make the single exchange (one site
%      out, one site in) with the largest covered
%      demand, until no exchange improves.  The end
%      point is a pairwise local optimum, which need
%      not be the global optimum.
%   4. Multi-start swap: for each site s as a forced
%      first station, complete greedily to p sites and
%      run the same 1-swap descent; keep the best end
%      point (ties: lexicographically smallest set).
%   5. Exact p-median set, scored on coverage: the
%      set minimising demand-weighted distance to the
%      nearest station (the facility.m objective),
%      priced here on the covering objective, so the
%      cost of optimising the wrong criterion shows.
%   6. Exact MCLP optimum by enumeration of all
%      C(10,3) = 120 site sets, with the number of
%      optimal sets counted.
%
% Four further questions are answered on the same
% instance.  The fleet-size block solves the exact
% MCLP and the greedy rule for p = 1..8: the coverage
% curve, its marginal gains, the greedy shortfall at
% each fleet size and the number of optimal sets;
% its end point is the LSCP answer, the smallest
% fleet covering every node.  The radius block
% re-solves at R = 2.5, 3, 3.5, 4, 4.5, 5, 6 km,
% because the radius is a policy choice (the response
% standard), not a fact of geography.  The backup
% block prices double coverage: demand reached by at
% least two stations is worth lambda per unit on top
% of first coverage, and the exact maximiser of
% f(S) + lambda * backup(S) is found for lambda in
% [0, 0.25, 0.5, 0.75, 1]; the main optimum turns out
% to carry no backup at all, so this block shows what
% resilience would cost in first coverage.  The
% robustness block deletes each demand node in turn
% and re-solves: a plan that flips when one node is
% miscounted is a fragile plan.
%
% Printed values, in order, one per line, %.10g:
%   n; m; p; R; total demand; mean demand; minimum
%   demand; maximum demand; demand coverable by all
%   m sites together; number of nodes coverable by at
%   least one site; the rows cust x, cust y, dem
%   (14 each); cand x, cand y (10 each); the coverage
%   matrix at R row by row (14 rows of 10, 1 when
%   D(i,j) <= R); standalone covered demand of each
%   site (10); distance from each node to its nearest
%   candidate site (14).  Then the greedy trace: for
%   each of the p steps, chosen site; marginal gain;
%   cumulative covered demand.  Then, for each policy
%   1..6: id; the p chosen sites in increasing order;
%   covered demand; uncovered demand; covered percent
%   of total; shortfall below the optimum, absolute;
%   shortfall in percent of the optimum; demand
%   covered exactly once; backup demand covered at
%   least twice; demand-weighted mean distance to the
%   nearest chosen site; maximum such distance over
%   all nodes; number of uncovered nodes; number of
%   improving swaps the policy made (0 except policies
%   3 and 4, where policy 4 reports the winning run).
%   Then the greedy guarantee: the fraction
%   1 - (1 - 1/p)^p; that fraction times the optimum;
%   greedy covered / optimum.  Then multi-start
%   detail: for each forced first site s = 1..10: s;
%   the p sites of its end point; its covered demand.
%   Then the fleet-size block, p = 1..8: p; exact
%   covered demand; covered percent; marginal gain
%   over p - 1 (for p = 1, the covered demand itself);
%   greedy covered demand; greedy shortfall percent;
%   number of optimal sets; the lexicographically
%   smallest optimal set padded with zeros to length
%   8.  Then the LSCP answer: smallest fleet covering
%   every node; number of optimal sets of that size;
%   its lexicographically smallest set (that many
%   sites); covered demand.  Then the radius block,
%   R in [2.5 3 3.5 4 4.5 5 6]: R; exact covered
%   demand; the p sites of the lexicographically
%   smallest optimum; number of optimal sets; greedy
%   covered demand; greedy shortfall percent.  Then
%   the backup block, lambda in [0 0.25 0.5 0.75 1]:
%   lambda; exact objective f + lambda * backup; the
%   p sites; covered demand; backup demand.  Finally
%   robustness: for each node i = 1..14: i; exact
%   covered demand with node i deleted; the p sites
%   of the lexicographically smallest optimum; 1 if
%   that set equals the main optimum else 0; then the
%   number of deletions that keep the main set.

cust = [13 0 60; 0 3 80; 7 7 60; 8 13 20; 2 3 100;
        11 7 100; 0 10 60; 2 5 100; 11 1 80; 13 3 20;
        6 5 100; 10 1 60; 4 5 100; 13 13 100];
cand = [0 11; 1 4; 12 6; 11 5; 13 9;
        5 3; 8 9; 5 1; 10 0; 8 8];
p = 3;
R = 4;
n = size(cust, 1);
m = size(cand, 1);
dem = zeros(1, n);
for i = 1:n
    dem(i) = cust(i, 3);
end
total = sum(dem);
D = dist_matrix(cust, cand);
cover = cover_matrix(D, R);

all_sel = ones(1, m);
coverable = covered_demand(cover, dem, all_sel);
n_coverable = 0;
for i = 1:n
    c = 0;
    for j = 1:m
        c = c + cover(i, j);
    end
    if c > 0
        n_coverable = n_coverable + 1;
    end
end
standalone = zeros(1, m);
for j = 1:m
    sel = zeros(1, m);
    sel(j) = 1;
    standalone(j) = covered_demand(cover, dem, sel);
end

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
fprintf('%.10g\n', p);
fprintf('%.10g\n', R);
fprintf('%.10g\n', total);
fprintf('%.10g\n', total / n);
fprintf('%.10g\n', min(dem));
fprintf('%.10g\n', max(dem));
fprintf('%.10g\n', coverable);
fprintf('%.10g\n', n_coverable);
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
for i = 1:n
    for j = 1:m
        fprintf('%.10g\n', cover(i, j));
    end
end
for j = 1:m
    fprintf('%.10g\n', standalone(j));
end
for i = 1:n
    nd = D(i, 1);
    for j = 2:m
        if D(i, j) < nd
            nd = D(i, j);
        end
    end
    fprintf('%.10g\n', nd);
end

% Greedy trace, then the six policies.
[greedy_sel, trace_site, trace_gain, trace_cum] = ...
    greedy_cover(cover, dem, p, zeros(1, m));
for k = 1:p
    fprintf('%.10g\n', trace_site(k));
    fprintf('%.10g\n', trace_gain(k));
    fprintf('%.10g\n', trace_cum(k));
end

[opt_cov, opt_sel, opt_count] = exact_cover(cover, dem, p);

% Multi-start detail is computed once here and both
% policy 4 and the detail block read it.
multi_sel = zeros(m, m);
multi_cov = zeros(1, m);
multi_steps = zeros(1, m);
for s = 1:m
    start = zeros(1, m);
    start(s) = 1;
    [g_sel, ts, tg, tc] = greedy_cover(cover, dem, p, start);
    [end_sel, steps] = swap_improve(cover, dem, g_sel);
    for j = 1:m
        multi_sel(s, j) = end_sel(j);
    end
    multi_cov(s) = covered_demand(cover, dem, end_sel);
    multi_steps(s) = steps;
end
best_multi = 1;
for s = 2:m
    if multi_cov(s) > multi_cov(best_multi)
        best_multi = s;
    elseif multi_cov(s) == multi_cov(best_multi)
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

for pid = 1:6
    steps = 0;
    if pid == 1
        sel = standalone_top(standalone, p);
    elseif pid == 2
        sel = greedy_sel;
    elseif pid == 3
        [sel, steps] = swap_improve(cover, dem, greedy_sel);
    elseif pid == 4
        sel = zeros(1, m);
        for j = 1:m
            sel(j) = multi_sel(best_multi, j);
        end
        steps = multi_steps(best_multi);
    elseif pid == 5
        sel = exact_median(D, dem, p);
    else
        sel = opt_sel;
    end
    [covd, once, backup, wmean, maxnear, n_unc] = ...
        set_stats(cover, D, dem, sel);
    fprintf('%.10g\n', pid);
    sites = sel_sites(sel, p);
    for k = 1:p
        fprintf('%.10g\n', sites(k));
    end
    fprintf('%.10g\n', covd);
    fprintf('%.10g\n', total - covd);
    fprintf('%.10g\n', 100 * covd / total);
    fprintf('%.10g\n', opt_cov - covd);
    fprintf('%.10g\n', 100 * (opt_cov - covd) / opt_cov);
    fprintf('%.10g\n', once);
    fprintf('%.10g\n', backup);
    fprintf('%.10g\n', wmean);
    fprintf('%.10g\n', maxnear);
    fprintf('%.10g\n', n_unc);
    fprintf('%.10g\n', steps);
end

% Greedy guarantee block.
frac = 1 - (1 - 1 / p)^p;
greedy_cov = covered_demand(cover, dem, greedy_sel);
fprintf('%.10g\n', frac);
fprintf('%.10g\n', frac * opt_cov);
fprintf('%.10g\n', greedy_cov / opt_cov);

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
    fprintf('%.10g\n', multi_cov(s));
end

% Fleet-size block and the LSCP answer inside it.
prev_cov = 0;
lscp_p = 0;
lscp_count = 0;
lscp_sel = zeros(1, m);
lscp_cov = 0;
for pp = 1:8
    [c_exact, sel_exact, cnt] = exact_cover(cover, dem, pp);
    [g_sel, ts, tg, tc] = ...
        greedy_cover(cover, dem, pp, zeros(1, m));
    g_cov = covered_demand(cover, dem, g_sel);
    fprintf('%.10g\n', pp);
    fprintf('%.10g\n', c_exact);
    fprintf('%.10g\n', 100 * c_exact / total);
    fprintf('%.10g\n', c_exact - prev_cov);
    fprintf('%.10g\n', g_cov);
    fprintf('%.10g\n', 100 * (c_exact - g_cov) / c_exact);
    fprintf('%.10g\n', cnt);
    sites = sel_sites(sel_exact, pp);
    for k = 1:8
        if k <= pp
            fprintf('%.10g\n', sites(k));
        else
            fprintf('%.10g\n', 0);
        end
    end
    prev_cov = c_exact;
    if lscp_p == 0 && c_exact == total
        lscp_p = pp;
        lscp_count = cnt;
        lscp_sel = sel_exact;
        lscp_cov = c_exact;
    end
end
fprintf('%.10g\n', lscp_p);
fprintf('%.10g\n', lscp_count);
sites = sel_sites(lscp_sel, lscp_p);
for k = 1:lscp_p
    fprintf('%.10g\n', sites(k));
end
fprintf('%.10g\n', lscp_cov);

% Radius block: the response standard is a choice.
radii = [2.5 3 3.5 4 4.5 5 6];
for ri = 1:7
    cov_r = cover_matrix(D, radii(ri));
    [c_exact, sel_exact, cnt] = exact_cover(cov_r, dem, p);
    [g_sel, ts, tg, tc] = ...
        greedy_cover(cov_r, dem, p, zeros(1, m));
    g_cov = covered_demand(cov_r, dem, g_sel);
    fprintf('%.10g\n', radii(ri));
    fprintf('%.10g\n', c_exact);
    sites = sel_sites(sel_exact, p);
    for k = 1:p
        fprintf('%.10g\n', sites(k));
    end
    fprintf('%.10g\n', cnt);
    fprintf('%.10g\n', g_cov);
    fprintf('%.10g\n', 100 * (c_exact - g_cov) / c_exact);
end

% Backup block: price of double coverage.
lambdas = [0 0.25 0.5 0.75 1];
for li = 1:5
    lam = lambdas(li);
    [obj, sel] = exact_lambda(cover, dem, p, lam);
    [covd, once, backup, wmean, maxnear, n_unc] = ...
        set_stats(cover, D, dem, sel);
    fprintf('%.10g\n', lam);
    fprintf('%.10g\n', obj);
    sites = sel_sites(sel, p);
    for k = 1:p
        fprintf('%.10g\n', sites(k));
    end
    fprintf('%.10g\n', covd);
    fprintf('%.10g\n', backup);
end

% Robustness: delete each demand node in turn.
keep = 0;
for i = 1:n
    dem2 = dem;
    dem2(i) = 0;
    [c_exact, sel_exact, cnt] = exact_cover(cover, dem2, p);
    same = 1;
    for j = 1:m
        if sel_exact(j) ~= opt_sel(j)
            same = 0;
        end
    end
    keep = keep + same;
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', c_exact);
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

function cover = cover_matrix(D, R)
    % cover(i,j) = 1 when site j reaches node i
    % inside radius R.
    n = size(D, 1);
    m = size(D, 2);
    cover = zeros(n, m);
    for i = 1:n
        for j = 1:m
            if D(i, j) <= R
                cover(i, j) = 1;
            end
        end
    end
end

function covd = covered_demand(cover, dem, sel)
    % Demand reached by at least one chosen site:
    % hits(i) counts the chosen sites covering node i.
    hits = cover * sel.';
    covd = dem * (hits > 0);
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

function [best, best_sel, count] = exact_cover(cover, dem, pp)
    % Exact MCLP optimum over all pp-site sets by
    % subset enumeration; count is the number of
    % optimal sets and best_sel the lexicographically
    % smallest of them.
    m = size(cover, 2);
    best = -1;
    best_sel = zeros(1, m);
    count = 0;
    for mask = 0:(2^m - 1)
        sel = mask_sel(mask, m);
        if sum(sel) == pp
            v = covered_demand(cover, dem, sel);
            if v > best
                best = v;
                best_sel = sel;
                count = 1;
            elseif v == best
                count = count + 1;
                if lex_smaller(sel, best_sel) == 1
                    best_sel = sel;
                end
            end
        end
    end
end

function [sel, trace_site, trace_gain, trace_cum] = ...
        greedy_cover(cover, dem, pp, start)
    % Greedy add from a starting set (empty, or one
    % forced site): each step adds the site with the
    % largest marginal covered demand, ties to the
    % smallest index.  The trace records the steps
    % taken here, not the forced start.
    m = size(cover, 2);
    sel = start;
    have = 0;
    for j = 1:m
        have = have + sel(j);
    end
    steps = pp - have;
    trace_site = zeros(1, steps);
    trace_gain = zeros(1, steps);
    trace_cum = zeros(1, steps);
    cur = covered_demand(cover, dem, sel);
    for k = 1:steps
        best_j = 0;
        best_v = -1;
        for j = 1:m
            if sel(j) == 0
                trial = sel;
                trial(j) = 1;
                v = covered_demand(cover, dem, trial);
                if v > best_v
                    best_v = v;
                    best_j = j;
                end
            end
        end
        sel(best_j) = 1;
        trace_site(k) = best_j;
        trace_gain(k) = best_v - cur;
        trace_cum(k) = best_v;
        cur = best_v;
    end
end

function [sel, steps] = swap_improve(cover, dem, sel)
    % Steepest 1-swap descent: repeatedly make the
    % exchange (site out, site in) with the largest
    % covered demand; ties go to the first pair in
    % out-ascending, in-ascending order.  Stops at a
    % pairwise local optimum.
    m = size(cover, 2);
    steps = 0;
    cur = covered_demand(cover, dem, sel);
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
                        v = covered_demand(cover, dem, trial);
                        if v > best_v
                            best_v = v;
                            best_sel = trial;
                        end
                    end
                end
            end
        end
        if best_v > cur
            sel = best_sel;
            cur = best_v;
            steps = steps + 1;
            improved = 1;
        end
    end
end

function sel = standalone_top(standalone, pp)
    % The pp sites with the largest standalone covered
    % demand, ties to the smallest index, overlap
    % ignored.
    m = length(standalone);
    sel = zeros(1, m);
    for k = 1:pp
        best_j = 0;
        best_v = -1;
        for j = 1:m
            if sel(j) == 0 && standalone(j) > best_v
                best_v = standalone(j);
                best_j = j;
            end
        end
        sel(best_j) = 1;
    end
end

function sel = exact_median(D, dem, pp)
    % Exact p-median set: minimises demand-weighted
    % distance to the nearest chosen site; ties to
    % the lexicographically smallest set.  Unchosen
    % columns are pushed away by a large constant so
    % the row minimum is over chosen sites only.
    m = size(D, 2);
    best = -1;
    sel = zeros(1, m);
    for mask = 0:(2^m - 1)
        trial = mask_sel(mask, m);
        if sum(trial) == pp
            nd = min(D + 1000000000 * (1 - trial), [], 2);
            v = dem * nd;
            if best < 0 || v < best
                best = v;
                sel = trial;
            elseif v == best && lex_smaller(trial, sel) == 1
                sel = trial;
            end
        end
    end
end

function [obj, sel] = exact_lambda(cover, dem, pp, lam)
    % Exact maximiser of covered + lam * backup over
    % pp-site sets; ties to the lexicographically
    % smallest set.
    m = size(cover, 2);
    obj = -1;
    sel = zeros(1, m);
    for mask = 0:(2^m - 1)
        trial = mask_sel(mask, m);
        if sum(trial) == pp
            hits = cover * trial.';
            v = dem * (hits > 0) + lam * (dem * (hits >= 2));
            if v > obj
                obj = v;
                sel = trial;
            elseif v == obj && lex_smaller(trial, sel) == 1
                sel = trial;
            end
        end
    end
end

function [covd, once, backup, wmean, maxnear, n_unc] = ...
        set_stats(cover, D, dem, sel)
    % Coverage and distance profile of one set.
    hits = cover * sel.';
    nd = min(D + 1000000000 * (1 - sel), [], 2);
    covd = dem * (hits > 0);
    once = dem * (hits == 1);
    backup = dem * (hits >= 2);
    wmean = (dem * nd) / sum(dem);
    maxnear = max(nd);
    n_unc = sum(hits == 0);
end
