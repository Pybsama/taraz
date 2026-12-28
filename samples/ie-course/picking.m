% Order-picking routing in a single-block
% rectangular warehouse: the exact
% Ratliff-Rosenthal dynamic program against
% the S-shape, return, midpoint and
% largest-gap heuristics -- where each rule
% wins, and what the wrong rule costs.
%
% Layout.  na parallel pick aisles of length
% L, centre spacing a, joined by a front and a
% back cross aisle (one block, cross aisles
% only at the ends).  Aisle i sits at x = (i-1)a,
% depth y runs 0 (front) to L (back).  The
% depot is the front of aisle 1, (0,0).  A pick
% is a point (i, y), 0 < y < L; duplicate
% locations merge into one stop.  The picker
% walks only along aisles and cross aisles and
% must start and end at the depot, visiting
% every pick.  Travel distance only: pick time,
% congestion, capacity and batching are out of
% scope, so every number below is metres of
% walking for one order.
%
% Exact optimum.  Ratliff and Rosenthal (1983,
% Operations Research 31(3), 507-521) showed
% this TSP is solvable in time linear in the
% aisles.  The DP here is theirs in substance,
% written as a shortest connected even subgraph
% (a closed tour is an Eulerian circuit of the
% traversed edges; any edge used three or more
% times can drop two traversals and stay a
% tour, so multiplicities 0, 1, 2 suffice).
% Aisles are processed left to right.  Inside
% one aisle with sorted pick depths
% d(1) < ... < d(k), the segment multiplicities
% between consecutive vertices (front, picks,
% back) must give every pick even degree at
% least 2, so either every segment is used once
% (traverse the aisle, cost L, odd degree at
% both ends, front and back connected) or every
% segment is used 0 or 2 times.  In the even
% case a doubled run that touches neither end
% would be a detached cycle, and overlapping
% front/back coverage is dominated, so the
% undominated even patterns are: double from
% the front up to pick j and from the back down
% to pick j+1, for one split j = 0..k (j = 0
% front unused, j = k back unused), cost
% 2 d(j) + 2 (L - d(j+1)); plus doubling the
% whole aisle, cost 2L, even degree and front
% connected to back.  An empty aisle offers
% multiplicity 0, 1 or 2 on its single segment.
% The DP state at the frontier between aisles
% is the degree parity at the front and back
% vertices of the current aisle, which of them
% are already in the partial tour and whether
% they are in the same component, and which
% frontier component holds the depot (or that
% the depot is still pending, possible only
% before the first cross-aisle step).  A
% transition chooses the front and back
% cross-aisle multiplicities (0, 1 or 2 each,
% parity must close the old frontier vertices
% to even degree) and the next aisle's pattern;
% a partial component that loses contact with
% the frontier before the last pick aisle is
% rejected, as is a stranded depot.  The last
% aisle is the rightmost one holding a pick;
% acceptance needs even parity everywhere, one
% component, and the depot inside it.  The
% transition table over the 80 encoded states
% is built once, by union-find on the four
% frontier vertices, and reused for every
% instance.
%
% Heuristics (Hall 1993, IIE Transactions
% 25(4), 76-87, for the family; the exact
% sequencing implemented is stated here, since
% variants differ in the return leg).
% S-shape: traverse every aisle holding a pick
% end to end, alternating direction; if the
% count of such aisles is odd the picker ends
% at the back and returns along the back cross
% aisle and down aisle 1, else along the front.
% Return: enter every pick aisle from the
% front, walk to its deepest pick, walk back,
% move on; return along the front.  Midpoint
% and largest gap share a two-phase sequencing
% and differ only in the split depth s(i) of
% each aisle: phase one walks the front cross
% aisle left to right, entering each aisle up
% to its deepest pick at depth at most s(i) and
% returning to the front; then the picker goes
% along the front to the rightmost aisle with a
% pick deeper than s(i), up that aisle to the
% back, phase two walks the back cross aisle
% right to left, entering each aisle down to
% its shallowest pick deeper than s(i) and
% returning to the back, and finally returns
% along the back and down aisle 1.  Midpoint
% sets s(i) = L/2.  Largest gap sets s(i) to
% the midpoint of the longest pick-free stretch
% of the aisle, counting front-to-first-pick
% and last-pick-to-back as stretches, so that
% stretch is never walked; ties take the
% frontmost longest stretch.  Per aisle the
% largest-gap vertical travel 2 (L - gap) is
% the least of any split, midpoint included,
% but the two-phase horizontal travel can
% differ, so tour-level dominance is measured,
% not assumed.
%
% Instances, constructed for this workflow
% (synthetic, seeded, not measured): base
% geometry L = 20 m, a = 3 m.  A worked
% instance of 8 picks in 5 aisles is listed
% explicitly.  Seeded instances draw npick
% pick lines independently: aisle uniform on
% 1..na, depth uniform on the integer metres
% 1..L-1, duplicates merged, so the unique
% stop count is printed beside npick.  The
% generator is Park-Miller (48271 mod
% 2147483647) written out in the script, so
% the instances do not depend on the host
% rand.  Regimes: na in [4 8 12] crossed with
% npick in [5 10 20 40], R = 30 instances per
% cell, seed 100000 + 1000 na + 37 npick +
% 7919 r for r = 1..R.  Geometry sweep at
% na = 8: (L, a, npick) in (10,3,10),
% (10,3,20), (40,3,10), (40,3,20), (20,2,20),
% (20,6,20), seed 500000 + 10000 L + 1000 a +
% 37 npick + 7919 r.  Uniform random storage
% is the assumption; ABC-slotted storage would
% shift every gap and is not claimed here.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: L, a, R;
%   worked instance: na, npick, then aisle and
%     depth of each pick, optimal, S-shape,
%     return, midpoint, largest gap, and the
%     four optimality gaps in percent;
%   regime cells, na-major then npick: na,
%     npick, mean unique stops, mean optimal,
%     mean S/return/midpoint/largest-gap, mean
%     gap percent of the four, max gap percent
%     of the four, wins of the four (tied best
%     heuristic, of R), exact-optimal counts
%     of the four (of R);
%   geometry cells in the order above: L, a,
%     na, npick, then the same 22 statistics.

L = 20;
a = 3;
R = 30;

fprintf('%.10g\n', L);
fprintf('%.10g\n', a);
fprintf('%.10g\n', R);

% --- DP transition table over 80 states -------
% Vertical pattern categories:
%   1 traverse (odd ends, connected)
%   2 even split, both ends used, separate
%   3 even, front only
%   4 even, back only
%   5 even, neither end (empty aisle, mult 0)
%   6 doubled whole aisle (even, connected)
cat_vpf = [1 0 0 0 0 0];
cat_vpb = [1 0 0 0 0 0];
cat_conn = [1 0 0 0 0 1];
cat_actf = [1 1 1 0 0 1];
cat_actb = [1 1 0 1 0 1];
% State index packs (pF, pB, conn, depot):
% conn 0 none, 1 front, 2 back, 3 both same
% component, 4 both separate; depot 0 pending,
% 1 front component, 2 back, 3 both.
initst = zeros(1, 6);
for cat = 1:6
    if cat_actf(cat) == 1 && cat_actb(cat) == 1
        if cat_conn(cat) == 1
            cn = 3;
        else
            cn = 4;
        end
    elseif cat_actf(cat) == 1
        cn = 1;
    elseif cat_actb(cat) == 1
        cn = 2;
    else
        cn = 0;
    end
    if cat_actf(cat) == 1
        if cn == 3
            dp_code = 3;
        else
            dp_code = 1;
        end
    else
        dp_code = 0;
    end
    initst(cat) = ((cat_vpf(cat) * 2 ...
        + cat_vpb(cat)) * 5 + cn) * 4 + dp_code + 1;
end
finalvalid = zeros(1, 80);
trans = zeros(80, 54);
for old = 1:80
    tmp = old - 1;
    depot = mod(tmp, 4);
    tmp = floor(tmp / 4);
    conn = mod(tmp, 5);
    tmp = floor(tmp / 5);
    p_b = mod(tmp, 2);
    p_f = floor(tmp / 2);
    if p_f == 0 && p_b == 0 && ((conn == 1 ...
            && depot == 1) || (conn == 2 ...
            && depot == 2) || (conn == 3 ...
            && depot == 3))
        finalvalid(old) = 1;
    end
    act_fo = (conn == 1) || (conn == 3) ...
        || (conn == 4);
    act_bo = (conn == 2) || (conn == 3) ...
        || (conn == 4);
    for cf = 0:2
        for cb = 0:2
            if mod(p_f + cf, 2) == 1 ...
                    || mod(p_b + cb, 2) == 1
                continue;
            end
            for cat = 1:6
                % Union-find labels on vertices
                % 1 old front, 2 old back,
                % 3 new front, 4 new back.
                lab = [1 2 3 4];
                pairs = zeros(0, 2);
                if conn == 3
                    pairs = [pairs; 1 2];
                end
                if cf > 0
                    pairs = [pairs; 1 3];
                end
                if cb > 0
                    pairs = [pairs; 2 4];
                end
                if cat_conn(cat) == 1
                    pairs = [pairs; 3 4];
                end
                for q = 1:size(pairs, 1)
                    lx = lab(pairs(q, 1));
                    ly = lab(pairs(q, 2));
                    if lx ~= ly
                        for w = 1:4
                            if lab(w) == ly
                                lab(w) = lx;
                            end
                        end
                    end
                end
                ok = 1;
                if act_fo && lab(1) ~= lab(3) ...
                        && lab(1) ~= lab(4)
                    ok = 0;
                end
                if act_bo && lab(2) ~= lab(3) ...
                        && lab(2) ~= lab(4)
                    ok = 0;
                end
                if depot == 0 && cf == 0
                    ok = 0;
                end
                act_fn = (cf > 0) ...
                    || (cat_actf(cat) == 1);
                act_bn = (cb > 0) ...
                    || (cat_actb(cat) == 1);
                if depot == 2
                    dlab = lab(2);
                else
                    dlab = lab(1);
                end
                in_f = act_fn && (lab(3) == dlab);
                in_b = act_bn && (lab(4) == dlab);
                if ~in_f && ~in_b
                    ok = 0;
                end
                if ok == 1
                    if act_fn && act_bn
                        if lab(3) == lab(4)
                            cn = 3;
                        else
                            cn = 4;
                        end
                    elseif act_fn
                        cn = 1;
                    elseif act_bn
                        cn = 2;
                    else
                        cn = 0;
                    end
                    if in_f && in_b
                        dp_code = 3;
                    elseif in_f
                        dp_code = 1;
                    else
                        dp_code = 2;
                    end
                    np_f = mod(cf + cat_vpf(cat), 2);
                    np_b = mod(cb + cat_vpb(cat), 2);
                    ns = ((np_f * 2 + np_b) * 5 + cn) ...
                        * 4 + dp_code + 1;
                    trans(old, (cf * 3 + cb) * 6 ...
                        + cat) = ns;
                end
            end
        end
    end
end

% --- worked instance ---------------------------
w_aisle = [1 2 2 3 3 4 4 5];
w_depth = [1 9 11 3 7 1 9 2];
w_na = 5;
fprintf('%.10g\n', w_na);
fprintf('%.10g\n', length(w_aisle));
for i = 1:length(w_aisle)
    fprintf('%.10g\n', w_aisle(i));
    fprintf('%.10g\n', w_depth(i));
end
w_opt = optimal_tour(w_aisle, w_depth, w_na, ...
    L, a, trans, initst, finalvalid);
w_heur = heuristics(w_aisle, w_depth, w_na, L, a);
fprintf('%.10g\n', w_opt);
for h = 1:4
    fprintf('%.10g\n', w_heur(h));
end
for h = 1:4
    fprintf('%.10g\n', 100 * (w_heur(h) / w_opt - 1));
end

% --- regime grid -------------------------------
for na = [4 8 12]
    for npick = [5 10 20 40]
        stats = cell_stats(na, npick, L, a, R, ...
            100000 + 1000 * na + 37 * npick, ...
            trans, initst, finalvalid);
        fprintf('%.10g\n', na);
        fprintf('%.10g\n', npick);
        for i = 1:22
            fprintf('%.10g\n', stats(i));
        end
    end
end

% --- geometry sweep ----------------------------
geo = [10 3 10; 10 3 20; 40 3 10; 40 3 20; ...
    20 2 20; 20 6 20];
for g = 1:size(geo, 1)
    g_l = geo(g, 1);
    g_a = geo(g, 2);
    g_npick = geo(g, 3);
    g_na = 8;
    stats = cell_stats(g_na, g_npick, g_l, g_a, ...
        R, 500000 + 10000 * g_l + 1000 * g_a ...
        + 37 * g_npick, trans, initst, finalvalid);
    fprintf('%.10g\n', g_l);
    fprintf('%.10g\n', g_a);
    fprintf('%.10g\n', g_na);
    fprintf('%.10g\n', g_npick);
    for i = 1:22
        fprintf('%.10g\n', stats(i));
    end
end

function stats = cell_stats(na, npick, L, a, R, ...
        seed0, trans, initst, finalvalid)
    % 22 statistics over R seeded instances:
    % mean unique, mean optimal, mean heuristic
    % (4), mean gap % (4), max gap % (4), wins
    % (4), exact-optimal counts (4).
    uniq = zeros(1, R);
    opt = zeros(1, R);
    heur = zeros(R, 4);
    for r = 1:R
        inst = gen_instance(seed0 + 7919 * r, ...
            na, npick, L);
        pa = inst(1, :);
        pd = inst(2, :);
        uniq(r) = length(pa);
        opt(r) = optimal_tour(pa, pd, na, L, a, ...
            trans, initst, finalvalid);
        heur(r, :) = heuristics(pa, pd, na, L, a);
    end
    gaps = zeros(R, 4);
    wins = zeros(1, 4);
    exact = zeros(1, 4);
    for r = 1:R
        gaps(r, :) = 100 * (heur(r, :) / opt(r) - 1);
        best = min(heur(r, :));
        wins = wins + (heur(r, :) <= best + 1e-9);
        exact = exact + (heur(r, :) <= opt(r) + 1e-9);
    end
    stats = [mean(uniq), mean(opt), mean(heur), ...
        mean(gaps), max(gaps), wins, exact];
end

function inst = gen_instance(seed, na, npick, L)
    % Park-Miller draws; aisle uniform 1..na,
    % depth uniform integer 1..L-1; duplicates
    % merged.  Returns [aisles; depths] sorted
    % aisle-major, depth ascending within aisle.
    state = seed;
    codes = zeros(1, npick);
    for i = 1:npick
        state = mod(48271 * state, 2147483647);
        aisle = floor(state / 2147483647 * na) + 1;
        state = mod(48271 * state, 2147483647);
        depth = floor(state / 2147483647 ...
            * (L - 1)) + 1;
        codes(i) = (aisle - 1) * 100 + depth;
    end
    codes = unique(codes);
    inst = [floor(codes / 100) + 1; mod(codes, 100)];
end

function opt = optimal_tour(pa, pd, na, L, a, ...
        trans, initst, finalvalid)
    % Ratliff-Rosenthal DP as described above.
    while na > 1 && isempty(pd(pa == na))
        na = na - 1;
    end
    if isempty(pa)
        opt = 0;
        return;
    end
    dp = 1e100 * ones(1, 80);
    [cats, costs] = aisle_options(pd(pa == 1), L);
    for o = 1:length(cats)
        st = initst(cats(o));
        dp(st) = min(dp(st), costs(o));
    end
    for i = 2:na
        [cats, costs] = aisle_options(pd(pa == i), L);
        ndp = 1e100 * ones(1, 80);
        active = find(dp < 1e99);
        for s = 1:length(active)
            old = active(s);
            base = dp(old);
            for cf = 0:2
                for cb = 0:2
                    cross = (cf + cb) * a;
                    for o = 1:length(cats)
                        ns = trans(old, ...
                            (cf * 3 + cb) * 6 + cats(o));
                        if ns > 0
                            val = base + cross + costs(o);
                            if val < ndp(ns)
                                ndp(ns) = val;
                            end
                        end
                    end
                end
            end
        end
        dp = ndp;
    end
    opt = min(dp(finalvalid == 1));
end

function [cats, costs] = aisle_options(d, L)
    % Undominated vertical patterns of one aisle
    % with sorted pick depths d (possibly empty).
    k = length(d);
    if k == 0
        cats = [5 1 6];
        costs = [0 L 2 * L];
        return;
    end
    cats = zeros(1, k + 3);
    costs = zeros(1, k + 3);
    cats(1) = 1;
    costs(1) = L;
    for j = 0:k
        cost = 0;
        if j >= 1
            cost = cost + 2 * d(j);
        end
        if j < k
            cost = cost + 2 * (L - d(j + 1));
        end
        if j == 0
            cat = 4;
        elseif j == k
            cat = 3;
        else
            cat = 2;
        end
        cats(j + 2) = cat;
        costs(j + 2) = cost;
    end
    cats(k + 3) = 6;
    costs(k + 3) = 2 * L;
end

function heur = heuristics(pa, pd, na, L, a)
    % [S-shape, return, midpoint, largest gap]
    % under the sequencing stated in the header.
    idx = [];
    for i = 1:na
        if ~isempty(pd(pa == i))
            idx = [idx i];
        end
    end
    k = length(idx);
    x_first = (idx(1) - 1) * a;
    x_last = (idx(k) - 1) * a;
    s_shape = x_first + k * L + (x_last - x_first) ...
        + x_last;
    if mod(k, 2) == 1
        s_shape = s_shape + L;
    end
    ret = 2 * x_last;
    for i = idx
        ret = ret + 2 * max(pd(pa == i));
    end
    mid = two_phase(pa, pd, na, L, a, ...
        (L / 2) * ones(1, na));
    splits = zeros(1, na);
    for i = idx
        bounds = [0 pd(pa == i) L];
        gaps = diff(bounds);
        [~, j] = max(gaps);
        splits(i) = (bounds(j) + bounds(j + 1)) / 2;
    end
    lg = two_phase(pa, pd, na, L, a, splits);
    heur = [s_shape ret mid lg];
end

function total = two_phase(pa, pd, na, L, a, splits)
    % Front phase left to right up to the split,
    % back phase right to left below it, as
    % stated in the header.
    front_vert = 0;
    x_front = 0;
    back_vert = 0;
    x_back = -1;
    for i = 1:na
        d = pd(pa == i);
        if isempty(d)
            continue;
        end
        front_d = d(d <= splits(i));
        back_d = d(d > splits(i));
        if ~isempty(front_d)
            front_vert = front_vert + 2 * max(front_d);
            x_front = (i - 1) * a;
        end
        if ~isempty(back_d)
            back_vert = back_vert ...
                + 2 * (L - min(back_d));
            x_back = (i - 1) * a;
        end
    end
    if x_back < 0
        total = 2 * x_front + front_vert;
    else
        total = x_front + abs(x_back - x_front) ...
            + front_vert + L + x_back + back_vert + L;
    end
end
