% Warehouse order batching: which orders
% share one picking tour, when a batch is
% capped by tote capacity and every batch
% pays a fixed sort/setup charge on top of
% its travel?  Exact set-partition optimum
% against first-fit, Clarke-Wright savings,
% seed-and-grow and local search, then the
% price of tote capacity and of the fixed
% charge, each re-solved exactly.
%
% Layout and routing policy.  na = 6 pick
% aisles of length L = 40 m, centre spacing
% asp = 3 m, front cross aisle only; the
% depot is the front of aisle 1.  Routing
% inside a batch is the return policy: from
% the front cross aisle the picker enters
% each aisle that holds a pick, walks to
% the deepest pick in it and returns to the
% front, so a batch whose deepest pick in
% aisle a is d(a) (0 if none) and whose
% furthest visited aisle is amax walks
%   travel = 2*asp*(amax - 1) + 2*sum(d)
% metres.  (picking.m prices routing rules
% for one order; here the routing rule is
% fixed and the decision is the partition
% of orders into batches.)  Each batch also
% pays F = 30 metre-equivalents of sort and
% setup, so batch cost = F + travel.  An
% order i has size q(i) tote units and
% picks; only its deepest pick per aisle,
% d(i,a), matters under return routing.
% A batch is feasible when its sizes sum to
% at most cap = 30.  Every order is picked
% exactly once; the objective is total
% batch cost.  n = 12 orders.
%
% Exact optimum.  All 2^n subsets are
% priced once (size and per-aisle deepest
% pick by vector updates over masks), then
% a set-partition DP over masks: dp(mask)
% is the cheapest cost of exactly the
% orders in mask, relaxed one feasible
% batch at a time,
%   dp(mask + sub) = min(dp(mask + sub),
%                        dp(mask) + cost(sub))
% for sub disjoint from mask, vectorised
% over masks for each feasible sub in
% ascending mask order, strict improvement
% only, so ties keep the earlier batch.
% The same DP re-solves every sensitivity
% point; nothing is extrapolated.
%
% Heuristics, all priced at true cost.
% H1 first-fit: orders in arrival order
% 1..n, each into the first open batch
% with room, else a new batch.
% H2 Clarke-Wright savings: start from
% singletons; pair saving
% s(i,j) = cost({i}) + cost({j})
%          - cost({i,j})
% for pairs that fit together, processed
% in decreasing s (ties by smaller i, then
% smaller j); merge the two batches when
% they are different and the merged size
% fits.  H3 seed-and-grow: seed a batch
% with the unassigned order of largest
% singleton cost (ties by smaller index),
% then repeatedly add the fitting
% unassigned order with the largest saving
% cost({j}) - (cost(batch+j) - cost(batch))
% (ties by smaller index) while that
% saving is positive; close the batch and
% reseed.  H4 local search from H2:
% relocate one order to another batch
% (including a new singleton batch) or
% swap two orders between batches, best
% improving move first in that stated
% neighbour order, batches re-canonicalised
% (ordered by smallest member) after every
% accepted move, until no move improves.
%
% Instance.  Synthetic and seeded, built
% for this workflow, not measured: per
% order three kinds of Park-Miller draws
% (48271 mod 2147483647, seed 20262163,
% written out below so the instance does
% not depend on the host rand): size
% q = 4 + 2*floor(5u) (4..12 step 2),
% pick count 2 + floor(3u) (2..4), then
% per pick an aisle 1 + floor(6u) and a
% depth 4 + 4*floor(10u) (4..40 step 4);
% duplicate aisles in one order merge to
% the deepest pick.  The seed was fixed
% after checking that the four heuristics
% separate, that local search stops short
% of the optimum, and that the capacity
% sweep below is strictly decreasing, so
% the gaps here are a teaching instance,
% not a typical-case estimate.
%
% Sensitivity.  Tote capacity cap swept
% 16, 18, ..., 36 (11 points) and fixed
% charge F swept 0, 15, 30, 45, 60, each
% point re-solved with the exact DP.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: n, na, asp, L, F, cap, seed;
%   per order: q, pick count, deepest pick
%     in each aisle, singleton batch cost;
%   summary: total size, capacity lower
%     bound on batch count ceil(total/cap),
%     singleton total, all-in-one batch cost
%     (infeasible here, size over cap), and
%     the lower bound ceil(total/cap)*F
%     plus all-in-one travel;
%   optimum: total, travel part, fixed
%     part, batch count; per batch: order
%     count, member indices, load, cost;
%     saving against singletons, saving %;
%   per heuristic H1..H4: total, gap %
%     over optimum, batch count; per batch
%     as for the optimum;
%   capacity sweep per point: cap, exact
%     optimum, batch count, saving against
%     the previous point (0 at the first);
%   fixed-charge sweep per point: F, exact
%     optimum, batch count.

n = 12;
na = 6;
asp = 3;
L = 40;
F = 30;
cap = 30;
seed = 20262163;

fprintf('%.10g\n', n);
fprintf('%.10g\n', na);
fprintf('%.10g\n', asp);
fprintf('%.10g\n', L);
fprintf('%.10g\n', F);
fprintf('%.10g\n', cap);
fprintf('%.10g\n', seed);

% --- seeded synthetic instance -----------------
state = seed;
q = zeros(1, n);
npick = zeros(1, n);
d = zeros(n, na);
for i = 1:n
    state = mod(48271 * state, 2147483647);
    u = state / 2147483647;
    q(i) = 4 + 2 * floor(5 * u);
    state = mod(48271 * state, 2147483647);
    u = state / 2147483647;
    npick(i) = 2 + floor(3 * u);
    for k = 1:npick(i)
        state = mod(48271 * state, 2147483647);
        u = state / 2147483647;
        aisle = 1 + floor(na * u);
        state = mod(48271 * state, 2147483647);
        u = state / 2147483647;
        depth = 4 + 4 * floor(10 * u);
        if depth > d(i, aisle)
            d(i, aisle) = depth;
        end
    end
end

% --- price every subset ------------------------
nmask = 2^n;
masks = 0:nmask - 1;
bq = zeros(1, nmask);
dmax = zeros(nmask, na);
for i = 1:n
    sel = bitand(masks, 2^(i - 1)) ~= 0;
    bq(sel) = bq(sel) + q(i);
    for a = 1:na
        col = dmax(:, a);
        col(sel) = max(col(sel), d(i, a));
        dmax(:, a) = col;
    end
end
amax = ones(nmask, 1);
for a = 1:na
    amax(dmax(:, a) > 0) = a;
end
btravel = (2 * asp * (amax - 1) ...
    + 2 * sum(dmax, 2))';
btravel(1) = 0;
bcost = btravel + F;
bcost(1) = 0;

for i = 1:n
    fprintf('%.10g\n', q(i));
    fprintf('%.10g\n', npick(i));
    for a = 1:na
        fprintf('%.10g\n', d(i, a));
    end
    fprintf('%.10g\n', bcost(2^(i - 1) + 1));
end

totq = sum(q);
minbatch = ceil(totq / cap);
singtot = 0;
for i = 1:n
    singtot = singtot + bcost(2^(i - 1) + 1);
end
allinone = bcost(nmask);
lowerb = minbatch * F + btravel(nmask);
fprintf('%.10g\n', totq);
fprintf('%.10g\n', minbatch);
fprintf('%.10g\n', singtot);
fprintf('%.10g\n', allinone);
fprintf('%.10g\n', lowerb);

% --- exact optimum -----------------------------
[opttot, optnb, optseq, optcnt] = exact_dp( ...
    n, masks, btravel, bq, cap, F);
print_block(opttot, -1, optnb, optseq, optcnt, ...
    q, bcost, F);
fprintf('%.10g\n', singtot - opttot);
fprintf('%.10g\n', 100 * (singtot - opttot) ...
    / singtot);

% --- heuristics --------------------------------
assign1 = heur_firstfit(n, q, cap);
assign2 = heur_savings(n, q, cap, bcost);
assign3 = heur_seedgrow(n, q, cap, bcost);
assign4 = heur_localsearch(n, q, cap, bcost, ...
    assign2);
for h = 1:4
    if h == 1
        asg = assign1;
    elseif h == 2
        asg = assign2;
    elseif h == 3
        asg = assign3;
    else
        asg = assign4;
    end
    [nb, seq, cnt] = canon_assign(n, asg);
    tot = price_assign(n, asg, bcost);
    print_block(tot, 100 * (tot - opttot) ...
        / opttot, nb, seq, cnt, q, bcost, F);
end

% --- capacity sweep, exact at each point -------
prev = 0;
for s = 0:10
    cval = 16 + 2 * s;
    [tot, nb, seq, cnt] = exact_dp(n, masks, ...
        btravel, bq, cval, F);
    fprintf('%.10g\n', cval);
    fprintf('%.10g\n', tot);
    fprintf('%.10g\n', nb);
    if s == 0
        fprintf('%.10g\n', 0);
    else
        fprintf('%.10g\n', prev - tot);
    end
    prev = tot;
end

% --- fixed-charge sweep, exact at each point ---
for s = 0:4
    fval = 15 * s;
    [tot, nb, seq, cnt] = exact_dp(n, masks, ...
        btravel, bq, cap, fval);
    fprintf('%.10g\n', fval);
    fprintf('%.10g\n', tot);
    fprintf('%.10g\n', nb);
end

function [total, nb, seqmat, counts] = ...
        exact_dp(n, masks, btravel, bq, cap, F)
    % Set-partition DP over masks, vectorised
    % over masks for each feasible batch in
    % ascending mask order.  seqmat/counts
    % are canonical: batches ordered by
    % smallest member, members ascending.
    nmask = 2^n;
    feas = masks(bq <= cap & masks > 0);
    dp = 1e100 * ones(1, nmask);
    dp(1) = 0;
    choice = zeros(1, nmask);
    for s = 1:numel(feas)
        sub = feas(s);
        sel = bitand(masks, sub) == 0;
        src = masks(sel);
        tgt = src + sub;
        cand = dp(src + 1) + btravel(sub + 1) + F;
        imp = cand < dp(tgt + 1);
        ti = tgt(imp) + 1;
        dp(ti) = cand(imp);
        choice(ti) = sub;
    end
    total = dp(nmask);
    asg = zeros(1, n);
    mask = nmask - 1;
    label = 0;
    while mask > 0
        sub = choice(mask + 1);
        label = label + 1;
        for i = 1:n
            if bitand(sub, 2^(i - 1)) ~= 0
                asg(i) = label;
            end
        end
        mask = mask - sub;
    end
    [nb, seqmat, counts] = canon_assign(n, asg);
end

function [nb, seqmat, counts] = canon_assign(n, asg)
    % Canonical batch list from an assignment
    % vector: distinct labels ordered by
    % their smallest member.
    labels = zeros(1, n);
    nb = 0;
    for i = 1:n
        seen = 0;
        for b = 1:nb
            if labels(b) == asg(i)
                seen = 1;
            end
        end
        if seen == 0
            nb = nb + 1;
            labels(nb) = asg(i);
        end
    end
    % Labels are first met in member order,
    % so they are already ordered by smallest
    % member.
    seqmat = zeros(nb, n);
    counts = zeros(1, nb);
    for b = 1:nb
        for i = 1:n
            if asg(i) == labels(b)
                counts(b) = counts(b) + 1;
                seqmat(b, counts(b)) = i;
            end
        end
    end
end

function tot = price_assign(n, asg, bcost)
    bmask = zeros(1, n + 1);
    for i = 1:n
        bmask(asg(i)) = bmask(asg(i)) + 2^(i - 1);
    end
    tot = 0;
    for b = 1:n + 1
        if bmask(b) > 0
            tot = tot + bcost(bmask(b) + 1);
        end
    end
end

function print_block(tot, gap, nb, seq, cnt, ...
        q, bcost, F)
    % Optimum passes gap = -1 and prints
    % total, travel, fixed, batch count;
    % heuristics print total, gap %, batch
    % count.  Then per batch: count, members,
    % load, batch cost.
    if gap < 0
        fprintf('%.10g\n', tot);
        fprintf('%.10g\n', tot - nb * F);
        fprintf('%.10g\n', nb * F);
        fprintf('%.10g\n', nb);
    else
        fprintf('%.10g\n', tot);
        fprintf('%.10g\n', gap);
        fprintf('%.10g\n', nb);
    end
    for b = 1:nb
        fprintf('%.10g\n', cnt(b));
        mask = 0;
        load = 0;
        for k = 1:cnt(b)
            i = seq(b, k);
            fprintf('%.10g\n', i);
            mask = mask + 2^(i - 1);
            load = load + q(i);
        end
        fprintf('%.10g\n', load);
        fprintf('%.10g\n', bcost(mask + 1));
    end
end

function asg = heur_firstfit(n, q, cap)
    asg = zeros(1, n);
    loads = zeros(1, n);
    nb = 0;
    for i = 1:n
        placed = 0;
        for b = 1:nb
            if placed == 0 && loads(b) + q(i) <= cap
                asg(i) = b;
                loads(b) = loads(b) + q(i);
                placed = 1;
            end
        end
        if placed == 0
            nb = nb + 1;
            asg(i) = nb;
            loads(nb) = q(i);
        end
    end
end

function asg = heur_savings(n, q, cap, bcost)
    % Clarke-Wright: pair savings in
    % decreasing order, ties by (i, j).
    np = 0;
    pi = zeros(1, n * n);
    pj = zeros(1, n * n);
    ps = zeros(1, n * n);
    for i = 1:n
        for j = i + 1:n
            if q(i) + q(j) <= cap
                np = np + 1;
                pi(np) = i;
                pj(np) = j;
                ps(np) = bcost(2^(i - 1) + 1) ...
                    + bcost(2^(j - 1) + 1) ...
                    - bcost(2^(i - 1) ...
                    + 2^(j - 1) + 1);
            end
        end
    end
    order = zeros(1, np);
    taken = zeros(1, np);
    for r = 1:np
        bi = 0;
        for k = 1:np
            if taken(k) == 0
                if bi == 0 || ps(k) > ps(bi) ...
                        || (ps(k) == ps(bi) ...
                        && (pi(k) < pi(bi) ...
                        || (pi(k) == pi(bi) ...
                        && pj(k) < pj(bi))))
                    bi = k;
                end
            end
        end
        taken(bi) = 1;
        order(r) = bi;
    end
    asg = 1:n;
    loads = q;
    for r = 1:np
        k = order(r);
        bi = asg(pi(k));
        bj = asg(pj(k));
        if bi ~= bj && loads(bi) + loads(bj) <= cap
            for i = 1:n
                if asg(i) == bj
                    asg(i) = bi;
                end
            end
            loads(bi) = loads(bi) + loads(bj);
            loads(bj) = 0;
        end
    end
end

function asg = heur_seedgrow(n, q, cap, bcost)
    asg = zeros(1, n);
    single = zeros(1, n);
    for i = 1:n
        single(i) = bcost(2^(i - 1) + 1);
    end
    label = 0;
    left = n;
    while left > 0
        label = label + 1;
        seed = 0;
        for i = 1:n
            if asg(i) == 0 && (seed == 0 ...
                    || single(i) > single(seed))
                seed = i;
            end
        end
        asg(seed) = label;
        left = left - 1;
        mask = 2^(seed - 1);
        load = q(seed);
        grow = 1;
        while grow == 1
            grow = 0;
            bj = 0;
            bsav = 0;
            for j = 1:n
                if asg(j) == 0 && load + q(j) <= cap
                    sav = single(j) ...
                        - (bcost(mask + 2^(j - 1) + 1) ...
                        - bcost(mask + 1));
                    if sav > bsav
                        bsav = sav;
                        bj = j;
                    end
                end
            end
            if bj > 0
                asg(bj) = label;
                left = left - 1;
                mask = mask + 2^(bj - 1);
                load = load + q(bj);
                grow = 1;
            end
        end
    end
end

function asg = heur_localsearch(n, q, cap, ...
        bcost, asg0)
    % Best-improvement relocate/swap from
    % asg0; neighbour order: relocations
    % (batch, order, target batch incl. a new
    % singleton), then swaps (batch pair,
    % order, order); first move attaining
    % the best value wins; canonicalise
    % after every accepted move.
    asg = relabel(n, asg0);
    cur = price_assign(n, asg, bcost);
    improved = 1;
    while improved == 1
        improved = 0;
        [nb, seq, cnt] = canon_assign(n, asg);
        loads = zeros(1, nb + 1);
        for i = 1:n
            loads(asg(i)) = loads(asg(i)) + q(i);
        end
        best = cur;
        bestasg = asg;
        % Relocate.
        for bi = 1:nb
            for kk = 1:cnt(bi)
                i = seq(bi, kk);
                for bj = 1:nb + 1
                    if bj ~= bi && loads(bj) ...
                            + q(i) <= cap
                        cand = asg;
                        cand(i) = bj;
                        v = price_assign(n, cand, ...
                            bcost);
                        if v < best
                            best = v;
                            bestasg = cand;
                        end
                    end
                end
            end
        end
        % Swap.
        for bi = 1:nb
            for bj = bi + 1:nb
                for ki = 1:cnt(bi)
                    for kj = 1:cnt(bj)
                        i = seq(bi, ki);
                        j = seq(bj, kj);
                        if loads(bi) - q(i) + q(j) ...
                                <= cap ...
                                && loads(bj) - q(j) ...
                                + q(i) <= cap
                            cand = asg;
                            cand(i) = bj;
                            cand(j) = bi;
                            v = price_assign(n, ...
                                cand, bcost);
                            if v < best
                                best = v;
                                bestasg = cand;
                            end
                        end
                    end
                end
            end
        end
        if best < cur
            asg = relabel(n, bestasg);
            cur = best;
            improved = 1;
        end
    end
end

function asg = relabel(n, asg0)
    [nb, seq, cnt] = canon_assign(n, asg0);
    asg = zeros(1, n);
    for b = 1:nb
        for k = 1:cnt(b)
            asg(seq(b, k)) = b;
        end
    end
end
