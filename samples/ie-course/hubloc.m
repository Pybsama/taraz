% Hub location, multiple allocation: where to
% place p hubs in a freight / airline-style
% network so that every origin-destination
% flow rides collection to a first hub, a
% discounted inter-hub leg, and distribution
% from a second hub, instead of shipping
% direct.
%
% Model (uncapacitated multiple-allocation
% p-hub median).  n nodes with coordinates,
% Euclidean distances d(i,j), and directed
% flows W(i,j) for i ~= j.  Choose a hub set
% H of exactly p nodes.  Each ordered pair
% (i,j), i ~= j, is routed independently
% (multiple allocation: a node may collect
% through different hubs for different
% destinations) through the cheapest ordered
% hub pair (a,b) in H x H, at unit cost
%   chi*d(i,a) + alpha*d(a,b) + delta*d(b,j),
% where chi and delta are the collection and
% distribution rates and alpha < 1 is the
% inter-hub consolidation discount.  a = b
% is allowed (single-hub routing).  Total
% cost is sum_ij W(i,j) * route(i,j).  The
% direct-shipping baseline is
% sum_ij W(i,j) * d(i,j) at unit rate 1.
% Solved exactly by enumerating every
% p-subset of nodes (ties to the smaller
% bitmask) and pricing each by the min over
% hub pairs, vectorised over all OD pairs.
%
% Also computed: the p sweep 1..6 with the
% marginal saving of each added hub; an
% alpha sweep and a chi = delta sweep at
% p = 3; an endogenous-p variant where each
% opened hub pays a fixed fee F and p is
% chosen in 1..6 to minimise transport + F*p
% (ties to fewer hubs); four heuristics at
% p = 3 -- greedy add (start empty, add the
% hub that most cuts cost, ties to the lower
% node), top-flow (the p nodes with the
% largest total in+out flow, ties to the
% lower node), and best-improvement swap
% local search (exchange one hub for one
% non-hub while it strictly improves; ties
% to the first improving exchange in
% hub-then-node order) started from top-flow
% and from greedy; and two break-evens: the
% largest alpha on the grid 0 : 0.01 : 1 at
% which the p = 3 hub network still costs no
% more than direct shipping, and the first
% fixed fee on 0 : 1000 : 40000 at which the
% endogenous optimum opens fewer than 3 hubs.
%
% Instance, constructed for this workflow
% (synthetic, seeded, not measured): n = 12
% nodes, Park-Miller draws (48271 mod
% 2147483647), seed 20261256.  Draw order:
% two draws per node for coordinates uniform
% on [0,100] x [0,100], then one draw per
% ordered pair i ~= j in row-major order for
% the flow W(i,j) = 1 + floor(20*u), an
% integer in 1..20; W(i,i) = 0.  Base
% economics: p = 3, alpha = 0.4, chi = 1,
% delta = 1.  Out of scope: hub capacity and
% congestion, single allocation (each node
% pinned to one hub), fixed-charge routing
% on the collection legs, service-time /
% coverage constraints, and flow growth;
% every number is this static flow matrix.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: n, p, alpha, chi, delta, seed;
%   per node: x, y, outflow, inflow, total;
%   direct baseline: total flow, direct cost,
%     direct cost per unit flow;
%   base optimum at p = 3: cost, saving
%     percent vs direct, collection cost,
%     inter-hub cost, distribution cost,
%     same-hub OD pairs (of 132), same-hub
%     flow, the p hubs ascending, then per
%     hub in that order: first-hub flow,
%     second-hub flow;
%   p sweep 1..6, each row: p, optimal cost,
%     saving percent vs direct, marginal
%     saving vs p - 1 (vs direct for p = 1),
%     the p hubs ascending;
%   alpha sweep [0 0.2 0.4 0.6 0.8 1] at
%     p = 3, each row: alpha, optimal cost,
%     the 3 hubs;
%   chi = delta sweep [0.6 0.8 1 1.2] at
%     p = 3, each row: rate, optimal cost,
%     the 3 hubs;
%   fixed-fee sweep F in [0 2000 4000 6000
%     8000 12000 20000], each row: F, best p
%     in 1..6, total incl. fixed, transport
%     cost, the p hubs;
%   four heuristics (greedy add, top-flow,
%     swap from top-flow, swap from greedy),
%     each: cost, gap percent over the p = 3
%     optimum, swaps taken (0 for the two
%     constructive rules), the 3 hubs;
%   break-evens: last alpha on the grid with
%     hub cost <= direct, its cost, next grid
%     alpha, its cost; then first F on the
%     grid with best p < 3, its total, its p,
%     previous grid F, its total, its p.

n = 12;
p = 3;
alpha = 0.4;
chi = 1;
delta = 1;
seed = 20261256;

fprintf('%.10g\n', n);
fprintf('%.10g\n', p);
fprintf('%.10g\n', alpha);
fprintf('%.10g\n', chi);
fprintf('%.10g\n', delta);
fprintf('%.10g\n', seed);

% --- seeded synthetic instance -----------------
state = seed;
xy = zeros(n, 2);
for i = 1:n
    state = mod(48271 * state, 2147483647);
    xy(i, 1) = 100 * state / 2147483647;
    state = mod(48271 * state, 2147483647);
    xy(i, 2) = 100 * state / 2147483647;
end
W = zeros(n, n);
for i = 1:n
    for j = 1:n
        if i ~= j
            state = mod(48271 * state, 2147483647);
            W(i, j) = 1 + floor(20 * state ...
                / 2147483647);
        end
    end
end
D = zeros(n, n);
for i = 1:n
    for j = 1:n
        D(i, j) = sqrt((xy(i, 1) - xy(j, 1))^2 ...
            + (xy(i, 2) - xy(j, 2))^2);
    end
end
outflow = sum(W, 2);
inflow = sum(W, 1)';
for i = 1:n
    fprintf('%.10g\n', xy(i, 1));
    fprintf('%.10g\n', xy(i, 2));
    fprintf('%.10g\n', outflow(i));
    fprintf('%.10g\n', inflow(i));
    fprintf('%.10g\n', outflow(i) + inflow(i));
end

% every hub subset of each size 1..6, once:
% sets{pp} has one ascending hub set per row,
% rows in increasing bitmask order
sets = cell(1, 6);
counts = zeros(1, 6);
for mask = 0:2^n - 1
    cnt = 0;
    for i = 1:n
        if bitand(mask, 2^(i - 1)) > 0
            cnt = cnt + 1;
        end
    end
    if cnt >= 1 && cnt <= 6
        counts(cnt) = counts(cnt) + 1;
    end
end
for pp = 1:6
    sets{pp} = zeros(counts(pp), pp);
end
fill = ones(1, 6);
for mask = 0:2^n - 1
    H = [];
    for i = 1:n
        if bitand(mask, 2^(i - 1)) > 0
            H = [H i];
        end
    end
    cnt = length(H);
    if cnt >= 1 && cnt <= 6
        tmp = sets{cnt};
        tmp(fill(cnt), :) = H;
        sets{cnt} = tmp;
        fill(cnt) = fill(cnt) + 1;
    end
end

totflow = sum(sum(W));
direct = sum(sum(W .* D));
fprintf('%.10g\n', totflow);
fprintf('%.10g\n', direct);
fprintf('%.10g\n', direct / totflow);

% --- base optimum and its routing detail -------
res = best_hubs(sets{p}, alpha, chi, delta, W, D, n);
opt_cost = res(1);
hubs = res(2:p + 1);
coll = 0;
inter = 0;
distr = 0;
same_pairs = 0;
same_flow = 0;
first_flow = zeros(1, p);
second_flow = zeros(1, p);
for i = 1:n
    for j = 1:n
        if i ~= j
            besta = 1;
            bestb = 1;
            bestv = 1e100;
            for ai = 1:p
                for bi = 1:p
                    a = hubs(ai);
                    b = hubs(bi);
                    v = chi * D(i, a) ...
                        + alpha * D(a, b) ...
                        + delta * D(b, j);
                    if v < bestv
                        bestv = v;
                        besta = ai;
                        bestb = bi;
                    end
                end
            end
            a = hubs(besta);
            b = hubs(bestb);
            coll = coll + W(i, j) * chi * D(i, a);
            inter = inter ...
                + W(i, j) * alpha * D(a, b);
            distr = distr ...
                + W(i, j) * delta * D(b, j);
            first_flow(besta) = first_flow(besta) ...
                + W(i, j);
            second_flow(bestb) ...
                = second_flow(bestb) + W(i, j);
            if besta == bestb
                same_pairs = same_pairs + 1;
                same_flow = same_flow + W(i, j);
            end
        end
    end
end
fprintf('%.10g\n', opt_cost);
fprintf('%.10g\n', 100 * (1 - opt_cost / direct));
fprintf('%.10g\n', coll);
fprintf('%.10g\n', inter);
fprintf('%.10g\n', distr);
fprintf('%.10g\n', same_pairs);
fprintf('%.10g\n', same_flow);
for t = 1:p
    fprintf('%.10g\n', hubs(t));
end
for t = 1:p
    fprintf('%.10g\n', first_flow(t));
    fprintf('%.10g\n', second_flow(t));
end

% --- p sweep 1..6 ------------------------------
pcost = zeros(1, 6);
phubs = zeros(6, 6);
prev = direct;
for pp = 1:6
    r = best_hubs(sets{pp}, alpha, chi, delta, W, D, n);
    pcost(pp) = r(1);
    phubs(pp, 1:pp) = r(2:pp + 1);
    fprintf('%.10g\n', pp);
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', 100 * (1 - r(1) / direct));
    fprintf('%.10g\n', prev - r(1));
    for t = 1:pp
        fprintf('%.10g\n', r(1 + t));
    end
    prev = r(1);
end

% --- alpha sweep at p = 3 ----------------------
for av = [0 0.2 0.4 0.6 0.8 1]
    r = best_hubs(sets{p}, av, chi, delta, W, D, n);
    fprintf('%.10g\n', av);
    fprintf('%.10g\n', r(1));
    for t = 1:p
        fprintf('%.10g\n', r(1 + t));
    end
end

% --- chi = delta sweep at p = 3 ----------------
for sv = [0.6 0.8 1 1.2]
    r = best_hubs(sets{p}, alpha, sv, sv, W, D, n);
    fprintf('%.10g\n', sv);
    fprintf('%.10g\n', r(1));
    for t = 1:p
        fprintf('%.10g\n', r(1 + t));
    end
end

% --- fixed fee per hub, endogenous p -----------
for F = [0 2000 4000 6000 8000 12000 20000]
    bp = 1;
    btot = pcost(1) + F;
    for pp = 2:6
        if pcost(pp) + F * pp < btot
            btot = pcost(pp) + F * pp;
            bp = pp;
        end
    end
    fprintf('%.10g\n', F);
    fprintf('%.10g\n', bp);
    fprintf('%.10g\n', btot);
    fprintf('%.10g\n', pcost(bp));
    for t = 1:bp
        fprintf('%.10g\n', phubs(bp, t));
    end
end

% --- heuristics at p = 3 -----------------------
% greedy add
gset = [];
for step = 1:p
    bcand = 0;
    bcost = 1e100;
    for c = 1:n
        if sum(gset == c) == 0
            trial = sort([gset c]);
            cst = hub_cost(trial, alpha, chi, ...
                delta, W, D, n);
            if cst < bcost
                bcost = cst;
                bcand = c;
            end
        end
    end
    gset = sort([gset bcand]);
end
gcost = hub_cost(gset, alpha, chi, delta, W, D, n);
print_heur(gcost, 0, gset, opt_cost, p);

% top-flow: p largest total flows
tot = (outflow + inflow)';
ord = 1:n;
for i = 2:n
    key = ord(i);
    j = i - 1;
    while j >= 1 && (tot(key) > tot(ord(j)) ...
            || (tot(key) == tot(ord(j)) ...
            && key < ord(j)))
        ord(j + 1) = ord(j);
        j = j - 1;
    end
    ord(j + 1) = key;
end
tset = sort(ord(1:p));
tcost = hub_cost(tset, alpha, chi, delta, W, D, n);
print_heur(tcost, 0, tset, opt_cost, p);

% swap local search from each start
r = swap_search(tset, alpha, chi, delta, W, D, n);
print_heur(r(1), r(2), r(3:p + 2), opt_cost, p);
r = swap_search(gset, alpha, chi, delta, W, D, n);
print_heur(r(1), r(2), r(3:p + 2), opt_cost, p);

% --- break-evens -------------------------------
curve = alpha_curve(sets{p}, chi, delta, W, D, n);
last_a = -1;
last_c = 0;
next_a = -1;
next_c = 0;
for k = 0:100
    if curve(k + 1) <= direct
        last_a = k / 100;
        last_c = curve(k + 1);
    elseif next_a < 0
        next_a = k / 100;
        next_c = curve(k + 1);
    end
end
fprintf('%.10g\n', last_a);
fprintf('%.10g\n', last_c);
fprintf('%.10g\n', next_a);
fprintf('%.10g\n', next_c);

prev = [0 0 0];
done = 0;
for F = 0:1000:40000
    if done == 0
        bp = 1;
        btot = pcost(1) + F;
        for pp = 2:6
            if pcost(pp) + F * pp < btot
                btot = pcost(pp) + F * pp;
                bp = pp;
            end
        end
        if bp < 3
            fprintf('%.10g\n', F);
            fprintf('%.10g\n', btot);
            fprintf('%.10g\n', bp);
            fprintf('%.10g\n', prev(1));
            fprintf('%.10g\n', prev(2));
            fprintf('%.10g\n', prev(3));
            done = 1;
        end
        prev = [F btot bp];
    end
end

function cst = hub_cost(H, alpha, chi, delta, ...
        W, D, n)
    % transport cost of hub set H: each OD
    % pair rides its cheapest ordered hub pair
    R = 1e100 * ones(n, n);
    for ai = 1:length(H)
        for bi = 1:length(H)
            a = H(ai);
            b = H(bi);
            cand = chi * D(:, a) * ones(1, n) ...
                + alpha * D(a, b) ...
                + delta * ones(n, 1) * D(b, :);
            R = min(R, cand);
        end
    end
    cst = sum(sum(W .* R));
end

function res = best_hubs(S, alpha, chi, delta, ...
        W, D, n)
    % [cost, hubs ascending] of the cheapest
    % row of S (one hub set per row, rows in
    % increasing bitmask order); ties to the
    % earlier row, i.e. the smaller bitmask
    bcost = 1e100;
    bset = S(1, :);
    for r = 1:size(S, 1)
        cst = hub_cost(S(r, :), alpha, chi, ...
            delta, W, D, n);
        if cst < bcost
            bcost = cst;
            bset = S(r, :);
        end
    end
    res = [bcost bset];
end

function curve = alpha_curve(S, chi, delta, ...
        W, D, n)
    % optimal p-hub cost at every alpha on the
    % grid 0 : 0.01 : 1, all grid points at
    % once: for a hub set, the route cost of
    % OD pair (i,j) through hub pair (a,b) is
    % the line base + alpha * d(a,b) with
    % base = chi*d(i,a) + delta*d(b,j), so the
    % min over hub pairs is a min over lines,
    % evaluated as a 101 x (n*n) matrix
    alphas = (0:100)' / 100;
    wvec = reshape(W', n * n, 1);
    curve = 1e100 * ones(101, 1);
    for r = 1:size(S, 1)
        H = S(r, :);
        R = 1e100 * ones(101, n * n);
        for ai = 1:length(H)
            for bi = 1:length(H)
                a = H(ai);
                b = H(bi);
                base = chi * D(:, a) * ones(1, n) ...
                    + delta * ones(n, 1) * D(b, :);
                bvec = reshape(base', 1, n * n);
                cand = ones(101, 1) * bvec ...
                    + alphas * D(a, b);
                R = min(R, cand);
            end
        end
        curve = min(curve, R * wvec);
    end
end

function res = swap_search(H, alpha, chi, ...
        delta, W, D, n)
    % [cost, swaps, hubs ascending] after
    % best-improvement single-exchange local
    % search from H
    pp = length(H);
    cur = hub_cost(H, alpha, chi, delta, W, D, n);
    swaps = 0;
    improved = 1;
    while improved == 1
        improved = 0;
        bcost = cur;
        bout = 0;
        bin = 0;
        for oi = 1:pp
            for c = 1:n
                if sum(H == c) == 0
                    trial = H;
                    trial(oi) = c;
                    trial = sort(trial);
                    cst = hub_cost(trial, alpha, ...
                        chi, delta, W, D, n);
                    if cst < bcost - 1e-9
                        bcost = cst;
                        bout = oi;
                        bin = c;
                    end
                end
            end
        end
        if bout > 0
            H(bout) = bin;
            H = sort(H);
            cur = bcost;
            swaps = swaps + 1;
            improved = 1;
        end
    end
    res = [cur swaps H];
end

function print_heur(cst, swaps, H, opt_cost, p)
    fprintf('%.10g\n', cst);
    fprintf('%.10g\n', 100 * (cst / opt_cost - 1));
    fprintf('%.10g\n', swaps);
    for t = 1:p
        fprintf('%.10g\n', H(t));
    end
end
