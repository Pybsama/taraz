% p-median facility location: where should
% p distribution centres go so that total
% demand-weighted travel distance is as
% small as possible?  Exact optimum by
% complete subset enumeration, the
% assignment and load pattern it induces,
% three heuristics with optimality gaps
% (greedy-add, which lands on a 1-swap
% local optimum; greedy-drop, which here
% reaches the optimum; swap search from a
% naive start), the p-sweep with marginal
% gains, and sensitivity to eastern demand
% growth (with the exact factor at which
% the optimal set changes) and to losing
% or being forced to take each candidate
% site, each point re-solved exactly.
%
% Model.  n = 18 demand zones with demand
% dem(i); m = 12 candidate sites; exactly
% p = 4 centres are opened.  D(i,j) is the
% Euclidean distance (km) from zone i to
% site j.  Every zone is served by its
% nearest open centre (ties to the smaller
% site index); the objective is
% sum_i dem(i) * min_{j open} D(i,j),
% in demand-km.  Unlike the covering
% workflows (maxcover, setcoverloc) there
% is no service standard: distance itself
% is the cost, so a remote zone is served
% however far it is, and demand weights
% every kilometre.  Unlike pcenter, which
% minimises the worst zone's distance,
% p-median minimises the demand-weighted
% total and can leave one zone far away.
%
% Exact solver.  All 2^m = 4096 subsets
% are enumerated at once: B is the
% 4096-by-m 0/1 matrix of subset
% membership (row r+1 is mask r, bit j-1
% for site j).  For every subset the
% objective is accumulated zone by zone,
% split into a non-eastern part and an
% eastern part (zones with zx >= 14) so
% the demand-growth sensitivity below is
% a lower envelope of lines in the growth
% factor.  The p-optimum, the runner-up,
% near-optimal counts, the whole p-sweep
% and the site-removal / forced-site
% sweeps are then read off that one table
% by masking rows.  "First" always means
% first in mask order.
%
% Lower bound.  Opening every candidate
% (p = m) lower-bounds any p: each zone
% uses its nearest candidate overall.
% The bound is weak -- it prices in eight
% extra centres -- and the gap to it is
% reported as such, not as an optimality
% gap; optimality rests on the complete
% enumeration.
%
% Heuristics.  Greedy-add (myopic): open
% centres one at a time, each time the
% site giving the smallest objective.
% Then 1-swap local search (Teitz-Bart):
% repeatedly make the best single
% exchange of an open for a closed site
% while any exchange improves.  Here
% greedy-add ends at a set no single swap
% improves, yet it is not optimal -- the
% textbook local-optimum trap, with the
% best (still worsening) swap reported.
% Greedy-drop: start with all sites open
% and repeatedly close the site whose
% closure raises the objective least.
% Swap search is also run from the naive
% start {1,2,3,4}.  Gaps are objective
% over the exact optimum.
%
% Sensitivity, each point re-solved
% exactly.  Eastern demand growth: the
% six zones with zx >= 14 carry 442 of
% 1119 demand; their demand is scaled by
% f in {1, 1.25, 1.5, 1.75, 2, 3}.  Since
% each subset's objective is linear in f
% (non-eastern part plus f times eastern
% part), the exact factor f* at which the
% incumbent optimum first ties a rival is
% computed from the envelope, with the
% succeeding set.  Site removal: each
% candidate banned in turn.  Forced site:
% each candidate required open in turn.
%
% Instance.  Synthetic and seeded, not
% measured: coordinates and demands are
% the draws of a seeded generator (seed
% 500; zone x uniform integers 0..20, zone
% y 0..14, site x 0..20, site y 0..14,
% demand 20..95), hard-coded below so the
% script needs no random generator; the
% witness regenerates them from the seed.
% The seed was selected so that the
% optimum is unique, greedy-add is
% swap-trapped above it, greedy-drop
% reaches it, and eastern growth flips
% the optimal set at a moderate factor.
% A teaching instance, not a typical-case
% estimate.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: n, m, p, total demand, mean,
%     max and min demand;
%   zone x (n), zone y (n), demand (n),
%     site x (m), site y (m);
%   distance matrix D row by row (n*m);
%   nearest candidate distance per zone
%     (n), its site (n);
%   bound: all-open objective, its mean
%     per unit demand, optimum over bound
%     gap %, mean and worst nearest-
%     candidate distance;
%   optimum: objective, mean per unit
%     demand, mean nearest-centre distance,
%     worst zone distance, worst zone,
%     number of optimal sets, first optimal
%     set padded to 6, runner-up objective,
%     margin, margin %, sets within 1% and
%     within 5% of optimum, site
%     frequencies among the within-5% sets
%     (m);
%   assignment: serving centre per zone
%     (n), distance per zone (n), demand-
%     km per zone (n), demand load per
%     site (m), zones per site (m), largest
%     load, largest load share %;
%   radius profile, per r in {2,3,4,5}:
%     r, zones within r, demand within r,
%     that demand as % of total;
%   greedy-add: per step site and
%     objective, final set padded to 6,
%     objective, gap, gap %;
%   greedy-add plus swap: swaps evaluated,
%     improving swaps, best swap objective,
%     swap iterations taken, final set
%     padded to 6, objective, gap %;
%   greedy-drop: per closure site and
%     objective, final set padded to 6,
%     objective, gap, gap %;
%   swap from {1..p}: start objective,
%     iterations, final set padded to 6,
%     objective, gap %;
%   p-sweep, per k = 1..8: k, objective,
%     mean per unit demand, marginal gain
%     over k-1 (0 for k = 1), marginal
%     gain as % of the k-1 objective,
%     number of optimal sets, first set
%     padded to 8;
%   eastern growth: eastern zones, their
%     demand, share %; per f: f, objective,
%     mean per unit (grown) demand, first
%     optimal set padded to 6, set-changed
%     flag versus f = 1; then threshold f*,
%     objective at f*, succeeding set
%     padded to 6, succeeding set's
%     objective at f = 1;
%   site removal, per site: site,
%     objective, increase, increase %,
%     first optimal set padded to 6;
%   forced site, per site: site,
%     objective, increase %.

n = 18;
m = 12;
p = 4;
zx = [14, 16, 18, 14, 8, 20, 12, 6, 3, ...
    10, 18, 2, 0, 6, 10, 7, 12, 9];
zy = [0, 14, 12, 1, 5, 7, 9, 4, 5, 2, ...
    7, 1, 13, 14, 3, 5, 8, 14];
dem = [42, 93, 89, 77, 55, 87, 55, 27, ...
    80, 64, 54, 63, 65, 27, 33, 64, 91, 53];
cx = [5, 11, 11, 10, 14, 5, 16, 2, 19, ...
    0, 4, 14];
cy = [7, 11, 2, 14, 12, 9, 14, 7, 10, ...
    7, 8, 6];
total = sum(dem);
east = zx >= 14;

D = zeros(n, m);
for i = 1:n
    for j = 1:m
        D(i, j) = sqrt((zx(i) - cx(j)) ^ 2 ...
            + (zy(i) - cy(j)) ^ 2);
    end
end

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
fprintf('%.10g\n', p);
fprintf('%.10g\n', total);
fprintf('%.10g\n', mean(dem));
fprintf('%.10g\n', max(dem));
fprintf('%.10g\n', min(dem));
pr(zx);
pr(zy);
pr(dem);
pr(cx);
pr(cy);
for i = 1:n
    pr(D(i, :));
end
nearcand = zeros(1, n);
nearsite = zeros(1, n);
for i = 1:n
    [nearcand(i), nearsite(i)] = min(D(i, :));
end
pr(nearcand);
pr(nearsite);

% --- all subsets, objectives split east/rest --
masks = (0:2 ^ m - 1)';
B = mod(floor(masks ./ (2 .^ (0:m - 1))), 2);
pop = sum(B, 2);
objrest = zeros(2 ^ m, 1);
objeast = zeros(2 ^ m, 1);
for i = 1:n
    Di = repmat(D(i, :), 2 ^ m, 1);
    Di(B == 0) = Inf;
    contrib = dem(i) * min(Di, [], 2);
    if east(i)
        objeast = objeast + contrib;
    else
        objrest = objrest + contrib;
    end
end
objall = objrest + objeast;

% --- lower bound: every candidate open ---------
lb = min(objall(pop == m));
fprintf('%.10g\n', lb);

% --- exact optimum at p ------------------------
prows = pop == p;
best = min(objall(prows));
optrows = find(prows & objall == best);
firstset = find(B(optrows(1), :) == 1);
fprintf('%.10g\n', lb / total);
fprintf('%.10g\n', 100 * (best / lb - 1));
fprintf('%.10g\n', mean(nearcand));
fprintf('%.10g\n', max(nearcand));
fprintf('%.10g\n', best);
fprintf('%.10g\n', best / total);
[assign, neard] = assignzones(D, firstset);
fprintf('%.10g\n', mean(neard));
[worstd, worstz] = max(neard);
fprintf('%.10g\n', worstd);
fprintf('%.10g\n', worstz);
fprintf('%.10g\n', length(optrows));
prpad(firstset, 6);
runner = min(objall(prows ...
    & objall > best + 1e-9));
fprintf('%.10g\n', runner);
fprintf('%.10g\n', runner - best);
fprintf('%.10g\n', 100 * (runner / best - 1));
near1 = prows & objall <= best * 1.01;
near5 = prows & objall <= best * 1.05;
fprintf('%.10g\n', sum(near1));
fprintf('%.10g\n', sum(near5));
pr(sum(B(near5, :), 1));

% --- assignment and loads ----------------------
pr(assign);
pr(neard);
pr(dem .* neard);
loads = zeros(1, m);
zonecount = zeros(1, m);
for i = 1:n
    loads(assign(i)) = loads(assign(i)) + dem(i);
    zonecount(assign(i)) = zonecount(assign(i)) + 1;
end
pr(loads);
pr(zonecount);
fprintf('%.10g\n', max(loads));
fprintf('%.10g\n', 100 * max(loads) / total);

% --- radius profile ----------------------------
for r = [2, 3, 4, 5]
    within = neard <= r;
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', sum(within));
    fprintf('%.10g\n', sum(dem(within)));
    fprintf('%.10g\n', ...
        100 * sum(dem(within)) / total);
end

% --- greedy-add --------------------------------
greedy = [];
for step = 1:p
    bestj = 0;
    besto = Inf;
    for j = 1:m
        if sum(greedy == j) == 0
            o = setobj(D, dem, [greedy, j]);
            if o < besto
                besto = o;
                bestj = j;
            end
        end
    end
    greedy = [greedy, bestj];
    fprintf('%.10g\n', bestj);
    fprintf('%.10g\n', besto);
end
gobj = setobj(D, dem, greedy);
prpad(sort(greedy), 6);
fprintf('%.10g\n', gobj);
fprintf('%.10g\n', gobj - best);
fprintf('%.10g\n', 100 * (gobj / best - 1));

% --- greedy-add plus 1-swap search -------------
evaluated = 0;
improving = 0;
bestswap = Inf;
for a = 1:length(greedy)
    for b = 1:m
        if sum(greedy == b) == 0
            trial = greedy;
            trial(a) = b;
            o = setobj(D, dem, trial);
            evaluated = evaluated + 1;
            if o < gobj - 1e-9
                improving = improving + 1;
            end
            if o < bestswap
                bestswap = o;
            end
        end
    end
end
[swapset, swapobj, swapiter] = ...
    swapsearch(D, dem, greedy, m);
fprintf('%.10g\n', evaluated);
fprintf('%.10g\n', improving);
fprintf('%.10g\n', bestswap);
fprintf('%.10g\n', swapiter);
prpad(sort(swapset), 6);
fprintf('%.10g\n', swapobj);
fprintf('%.10g\n', 100 * (swapobj / best - 1));

% --- greedy-drop -------------------------------
drop = 1:m;
while length(drop) > p
    bestj = 0;
    besto = Inf;
    for t = 1:length(drop)
        trial = drop;
        trial(t) = [];
        o = setobj(D, dem, trial);
        if o < besto
            besto = o;
            bestj = drop(t);
        end
    end
    drop(drop == bestj) = [];
    fprintf('%.10g\n', bestj);
    fprintf('%.10g\n', besto);
end
dobj = setobj(D, dem, drop);
prpad(sort(drop), 6);
fprintf('%.10g\n', dobj);
fprintf('%.10g\n', dobj - best);
fprintf('%.10g\n', 100 * (dobj / best - 1));

% --- swap search from the naive start ----------
naive = 1:p;
fprintf('%.10g\n', setobj(D, dem, naive));
[nset, nobj, niter] = swapsearch(D, dem, naive, m);
fprintf('%.10g\n', niter);
prpad(sort(nset), 6);
fprintf('%.10g\n', nobj);
fprintf('%.10g\n', 100 * (nobj / best - 1));

% --- p-sweep -----------------------------------
prevobj = 0;
for k = 1:8
    krows = pop == k;
    kbest = min(objall(krows));
    kopt = find(krows & objall == kbest);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', kbest);
    fprintf('%.10g\n', kbest / total);
    if k == 1
        fprintf('%.10g\n', 0);
        fprintf('%.10g\n', 0);
    else
        fprintf('%.10g\n', prevobj - kbest);
        fprintf('%.10g\n', ...
            100 * (prevobj - kbest) / prevobj);
    end
    fprintf('%.10g\n', length(kopt));
    prpad(find(B(kopt(1), :) == 1), 8);
    prevobj = kbest;
end

% --- eastern demand growth ---------------------
eastdem = sum(dem(east));
fprintf('%.10g\n', sum(east));
fprintf('%.10g\n', eastdem);
fprintf('%.10g\n', 100 * eastdem / total);
for f = [1, 1.25, 1.5, 1.75, 2, 3]
    fobj = objrest + f * objeast;
    fbest = min(fobj(prows));
    fopt = find(prows & fobj == fbest);
    fset = find(B(fopt(1), :) == 1);
    fprintf('%.10g\n', f);
    fprintf('%.10g\n', fbest);
    fprintf('%.10g\n', ...
        fbest / (total + (f - 1) * eastdem));
    prpad(fset, 6);
    fprintf('%.10g\n', ...
        double(sum(fset ~= firstset) > 0));
end
% Exact threshold: incumbent line
% objrest0 + f * objeast0 first ties a
% rival with a smaller eastern slope.
r0 = optrows(1);
fstar = Inf;
succrow = r0;
for r = 1:2 ^ m
    if pop(r) == p && objeast(r) < objeast(r0) - 1e-9
        f = (objrest(r) - objrest(r0)) ...
            / (objeast(r0) - objeast(r));
        if f > 1 && f < fstar
            fstar = f;
            succrow = r;
        end
    end
end
fprintf('%.10g\n', fstar);
fprintf('%.10g\n', objrest(r0) + fstar * objeast(r0));
prpad(find(B(succrow, :) == 1), 6);
fprintf('%.10g\n', objall(succrow));

% --- site removal ------------------------------
for j = 1:m
    rows = prows & B(:, j) == 0;
    rbest = min(objall(rows));
    ropt = find(rows & objall == rbest);
    fprintf('%.10g\n', j);
    fprintf('%.10g\n', rbest);
    fprintf('%.10g\n', rbest - best);
    fprintf('%.10g\n', 100 * (rbest / best - 1));
    prpad(find(B(ropt(1), :) == 1), 6);
end

% --- forced site -------------------------------
for j = 1:m
    rows = prows & B(:, j) == 1;
    fbest = min(objall(rows));
    fprintf('%.10g\n', j);
    fprintf('%.10g\n', fbest);
    fprintf('%.10g\n', 100 * (fbest / best - 1));
end

function pr(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function prpad(v, width)
    for i = 1:width
        if i <= length(v)
            fprintf('%.10g\n', v(i));
        else
            fprintf('%.10g\n', 0);
        end
    end
end

function o = setobj(D, dem, members)
    % Demand-weighted nearest-centre total.
    o = 0;
    for i = 1:size(D, 1)
        o = o + dem(i) * min(D(i, members));
    end
end

function [assign, neard] = assignzones(D, members)
    % Serving centre (ties to the smaller
    % site index) and its distance, per zone.
    n = size(D, 1);
    assign = zeros(1, n);
    neard = zeros(1, n);
    for i = 1:n
        bestd = Inf;
        for t = 1:length(members)
            if D(i, members(t)) < bestd
                bestd = D(i, members(t));
                assign(i) = members(t);
            end
        end
        neard(i) = bestd;
    end
end

function [members, cur, iters] = ...
        swapsearch(D, dem, members, m)
    % Best-improvement 1-swap (Teitz-Bart):
    % scan open sites in their current order
    % and closed sites ascending; take the
    % first strictly best exchange; stop
    % when no exchange improves.
    cur = setobj(D, dem, members);
    iters = 0;
    while 1
        besto = cur;
        besta = 0;
        bestb = 0;
        for a = 1:length(members)
            for b = 1:m
                if sum(members == b) == 0
                    trial = members;
                    trial(a) = b;
                    o = setobj(D, dem, trial);
                    if o < besto - 1e-9
                        besto = o;
                        besta = a;
                        bestb = b;
                    end
                end
            end
        end
        if besta == 0
            break;
        end
        members(besta) = bestb;
        cur = besto;
        iters = iters + 1;
    end
end
