% Discrete berth allocation at a container
% terminal: assign eight vessels to three
% berths and sequence each berth, solved
% exactly by Pareto-frontier dynamic
% programming per berth plus a partition DP
% across berths -- what is a fourth berth
% worth, where does one more quay crane pay
% most, and how far are the classical
% dispatching heuristics from optimal?
%
% Model.  Vessel i has length vlen(i),
% container moves moves(i), arrival time
% arr(i) at the anchorage, a departure due
% time due(i), a time-in-port cost rate w(i)
% per hour and a late-departure penalty rate
% pi(i) per hour.  Berth b has length
% blen(b) and cranes(b) quay cranes, each
% crane working rate moves per hour, so
% berthing vessel i at berth b takes
%   p(i,b) = moves(i) / (rate * cranes(b))
% hours, and is allowed only when
% vlen(i) <= blen(b).  Each vessel is
% assigned whole to one berth and the
% vessels at a berth are sequenced
% nonpreemptively, no vessel starting before
% its arrival and no two overlapping at a
% berth.  If vessel i starts at s(i) it
% completes at C(i) = s(i) + p(i, berth(i))
% and costs
%   w(i) * (C(i) - arr(i))
%     + pi(i) * max(0, C(i) - due(i)),
% the weighted turnaround (waiting at the
% anchorage plus handling, priced at w(i))
% plus the late-departure penalty.  Choose
% the assignment and the three sequences of
% minimum total cost.  This is the discrete
% berth allocation problem with berth-
% dependent handling times; crane counts
% per berth are inputs here, not decisions,
% except in the one-more-crane pricing
% below.
%
% Exact method.  For one berth and one set
% of vessels the sequencing problem has no
% scalar DP state, because with release
% dates the completion time of a set depends
% on its order.  The state is therefore a
% Pareto frontier: for berth b and vessel
% set mask, the nondominated (completion
% time, cost) pairs over all sequences of
% exactly that set at that berth.  Appending
% vessel j to a frontier entry starts it at
% max(T, arr(j)); a new pair is kept only
% when no kept pair is both no later and no
% dearer, and it evicts pairs it dominates.
% Masks are processed in increasing numeric
% order, which is safe because every parent
% mask (mask without one vessel) is smaller,
% so a frontier is final before it expands.
% The cheapest entry of frontier(b, mask) is
% the exact price of serving mask at berth
% b; a partition DP over berths then splits
% the full vessel set among the berths at
% minimum summed price, and stored choices
% reconstruct the sequences.  The largest
% frontier met is printed, so the slot cap
% is seen not to bind.  A fourth berth, one
% extra crane on a berth, and banning a
% berth are the same solver with one input
% changed.
%
% Heuristics.  All three build a priority
% order and decode it vessel by vessel,
% appending each vessel to one feasible
% berth (never inserting into a sequence).
% H1 first-come-first-served: order by
% arrival (ties by smaller index), each
% vessel to the feasible berth where it
% would complete earliest (ties by smaller
% berth).  H2 ATC dispatching: order by
% decreasing apparent-tardiness-cost index
%   (w(i)/pbar(i))
%     * exp(-max(due(i)-pbar(i)-arr(i),0)
%           / (2 * pavg)),
% pbar(i) = moves(i)/(rate*4) the handling
% time at a four-crane reference berth and
% pavg its mean over vessels (ties by
% smaller index); each vessel to the
% feasible berth of least incremental cost
% w(i)*(C-arr(i)) + pi(i)*max(0,C-due(i))
% for its completion C there.  H3 local
% search on the H2 order: repeatedly take
% the best improving pairwise swap of two
% positions in the order, decoded as in H2,
% until no swap improves.  Every heuristic
% is priced at the true cost and its gap to
% the exact optimum is printed.
%
% Pricing and break-even.  A fourth berth
% (330 m, four cranes) is added and the
% saving against the base optimum is the
% break-even fixed cost of that berth over
% this horizon: below it the berth pays,
% above it it does not.  One extra crane is
% priced on each berth in turn; the largest
% saving is the break-even hire cost of one
% crane and its berth is where it pays most.
% Each berth is banned in turn to price its
% worth; a ban that strands a vessel too
% long for every remaining berth is
% infeasible and prints -1.  Out of scope:
% continuous berth positions along a quay,
% crane assignment as a decision with
% crane interference and travel, tidal
% windows and draft limits, yard and truck
% capacity behind the berth, stochastic
% arrivals and handling times, and vessels
% arriving after the planning horizon; every
% number is this deterministic instance
% only.
%
% Instance, constructed for this workflow
% (synthetic, seeded, not measured; the seed
% was fixed after checking that the three
% heuristics separate on it, that one vessel
% fits only the longest berth, and that the
% fourth berth and every extra crane save
% something, so gaps here are illustrative,
% not typical-case estimates): nv = 8
% vessels, nb = 3 berths of lengths
% blen = 280 330 380 m with cranes = 3 4 4
% quay cranes, rate = 25 moves per crane-
% hour.  Per vessel, six seeded draws in
% order: length 160..360 m in steps of 10,
% moves 350..1150 in steps of 50, arrival
% 0..36 h in steps of 3, w 400..2000 per
% hour in steps of 200, penalty multiplier
% 1.5..3 in steps of 0.5 (pi = multiplier *
% w), and due slack 6..26 h in steps of 4,
% with due(i) = arr(i) + moves(i)/100 +
% slack(i), the 100 being rate times the
% four-crane reference.  Draws are
% Park-Miller (48271 mod 2147483647) written
% out in the script, seed 20262078, so the
% instance does not depend on the host rand.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: nv, nb, rate, seed;
%   per berth: length, cranes;
%   per vessel: length, moves, arrival, due,
%     w, pi;
%   handling matrix p(i,b), vessel by vessel
%     (-1 where the vessel is too long);
%   optimum: total, waiting cost, handling
%     cost, tardiness cost, largest frontier;
%     per berth: vessel count, then the
%     sequence of vessel indices;
%     per vessel: berth, start, completion;
%   per heuristic H1, H2, H3: total, waiting
%     cost, handling cost, tardiness cost,
%     gap percent over optimum, the priority
%     order, per berth count then sequence;
%   fourth berth: its length, its cranes,
%     optimal total with it, saving against
%     the base optimum, saving percent;
%   per berth one extra crane: berth,
%     optimal total, saving, saving percent;
%   per berth banned: berth, optimal total
%     without it (-1 if infeasible), increase
%     over optimum, increase percent;
%   break-even: fourth-berth fixed-cost
%     threshold, fourth-berth total plus that
%     threshold, one-crane hire threshold,
%     berth where the crane pays most.

nv = 8;
nb = 3;
rate = 25;
seed = 20262078;

fprintf('%.10g\n', nv);
fprintf('%.10g\n', nb);
fprintf('%.10g\n', rate);
fprintf('%.10g\n', seed);

blen = [280 330 380];
cranes = [3 4 4];
for b = 1:nb
    fprintf('%.10g\n', blen(b));
    fprintf('%.10g\n', cranes(b));
end

% --- seeded synthetic instance -----------------
state = seed;
vlen = zeros(1, nv);
moves = zeros(1, nv);
arr = zeros(1, nv);
due = zeros(1, nv);
wv = zeros(1, nv);
piv = zeros(1, nv);
for i = 1:nv
    state = mod(48271 * state, 2147483647);
    u = state / 2147483647;
    vlen(i) = 160 + 10 * floor(21 * u);
    state = mod(48271 * state, 2147483647);
    u = state / 2147483647;
    moves(i) = 350 + 50 * floor(17 * u);
    state = mod(48271 * state, 2147483647);
    u = state / 2147483647;
    arr(i) = 3 * floor(13 * u);
    state = mod(48271 * state, 2147483647);
    u = state / 2147483647;
    wv(i) = 400 + 200 * floor(9 * u);
    state = mod(48271 * state, 2147483647);
    u = state / 2147483647;
    mult = 1.5 + 0.5 * floor(4 * u);
    piv(i) = mult * wv(i);
    state = mod(48271 * state, 2147483647);
    u = state / 2147483647;
    slack = 6 + 4 * floor(6 * u);
    due(i) = arr(i) + moves(i) / 100 + slack;
    fprintf('%.10g\n', vlen(i));
    fprintf('%.10g\n', moves(i));
    fprintf('%.10g\n', arr(i));
    fprintf('%.10g\n', due(i));
    fprintf('%.10g\n', wv(i));
    fprintf('%.10g\n', piv(i));
end

% Handling times p(i,b), -1 where too long.
p = zeros(nv, nb);
for i = 1:nv
    for b = 1:nb
        if vlen(i) <= blen(b)
            p(i, b) = moves(i) / (rate * cranes(b));
        else
            p(i, b) = -1;
        end
        fprintf('%.10g\n', p(i, b));
    end
end

% --- exact optimum -----------------------------
[optcost, optseq, optcnt, maxfront] = ...
    berth_exact(nv, nb, blen, cranes, rate, ...
    vlen, moves, arr, due, wv, piv);
[otot, owait, ohand, otard, oberth, ostart, ...
    ocomp] = price_seqs(nv, nb, rate, cranes, ...
    moves, arr, due, wv, piv, optseq, optcnt);
fprintf('%.10g\n', otot);
fprintf('%.10g\n', owait);
fprintf('%.10g\n', ohand);
fprintf('%.10g\n', otard);
fprintf('%.10g\n', maxfront);
for b = 1:nb
    fprintf('%.10g\n', optcnt(b));
    for k = 1:optcnt(b)
        fprintf('%.10g\n', optseq(b, k));
    end
end
for i = 1:nv
    fprintf('%.10g\n', oberth(i));
    fprintf('%.10g\n', ostart(i));
    fprintf('%.10g\n', ocomp(i));
end

% --- heuristics --------------------------------
% H1 order: arrival ascending, ties smaller i.
key1 = arr;
order1 = order_by_key(nv, key1, 1);
% H2 order: ATC index descending, ties
% smaller i.
pbar = zeros(1, nv);
pavg = 0;
for i = 1:nv
    pbar(i) = moves(i) / (rate * 4);
    pavg = pavg + pbar(i);
end
pavg = pavg / nv;
key2 = zeros(1, nv);
for i = 1:nv
    sl = due(i) - pbar(i) - arr(i);
    if sl < 0
        sl = 0;
    end
    key2(i) = (wv(i) / pbar(i)) * ...
        exp(-sl / (2 * pavg));
end
order2 = order_by_key(nv, key2, -1);
[h1seq, h1cnt] = decode_order(nv, nb, p, arr, ...
    due, wv, piv, order1, 1);
[h2seq, h2cnt] = decode_order(nv, nb, p, arr, ...
    due, wv, piv, order2, 2);
% H3: best-improvement swaps on the H2 order.
order3 = order2;
[h3seq, h3cnt] = decode_order(nv, nb, p, arr, ...
    due, wv, piv, order3, 2);
[cur3, cw, ch, ct, cb, cs, cc] = price_seqs( ...
    nv, nb, rate, cranes, moves, arr, due, wv, ...
    piv, h3seq, h3cnt);
improved = 1;
while improved == 1
    improved = 0;
    best = cur3;
    bestord = order3;
    for a = 1:nv - 1
        for b = a + 1:nv
            cand = order3;
            tmp = cand(a);
            cand(a) = cand(b);
            cand(b) = tmp;
            [cseq, ccnt] = decode_order(nv, nb, p, ...
                arr, due, wv, piv, cand, 2);
            [val, vw, vh, vt, vb, vs, vc] = ...
                price_seqs(nv, nb, rate, cranes, ...
                moves, arr, due, wv, piv, cseq, ccnt);
            if val < best
                best = val;
                bestord = cand;
            end
        end
    end
    if best < cur3
        order3 = bestord;
        cur3 = best;
        improved = 1;
    end
end
[h3seq, h3cnt] = decode_order(nv, nb, p, arr, ...
    due, wv, piv, order3, 2);

orders = zeros(3, nv);
for i = 1:nv
    orders(1, i) = order1(i);
    orders(2, i) = order2(i);
    orders(3, i) = order3(i);
end
for h = 1:3
    if h == 1
        hseq = h1seq;
        hcnt = h1cnt;
    elseif h == 2
        hseq = h2seq;
        hcnt = h2cnt;
    else
        hseq = h3seq;
        hcnt = h3cnt;
    end
    [htot, hwait, hhand, htard, hberth, hstart, ...
        hcomp] = price_seqs(nv, nb, rate, cranes, ...
        moves, arr, due, wv, piv, hseq, hcnt);
    fprintf('%.10g\n', htot);
    fprintf('%.10g\n', hwait);
    fprintf('%.10g\n', hhand);
    fprintf('%.10g\n', htard);
    fprintf('%.10g\n', 100 * (htot - otot) / otot);
    for i = 1:nv
        fprintf('%.10g\n', orders(h, i));
    end
    for b = 1:nb
        fprintf('%.10g\n', hcnt(b));
        for k = 1:hcnt(b)
            fprintf('%.10g\n', hseq(b, k));
        end
    end
end

% --- fourth berth ------------------------------
blen4 = [blen 330];
cranes4 = [cranes 4];
[cost4, seq4, cnt4, mf4] = berth_exact(nv, ...
    nb + 1, blen4, cranes4, rate, vlen, moves, ...
    arr, due, wv, piv);
fprintf('%.10g\n', 330);
fprintf('%.10g\n', 4);
fprintf('%.10g\n', cost4);
fprintf('%.10g\n', otot - cost4);
fprintf('%.10g\n', 100 * (otot - cost4) / otot);

% --- one extra crane per berth -----------------
cranesave = zeros(1, nb);
for b = 1:nb
    cq = cranes;
    cq(b) = cq(b) + 1;
    [ccost, cseq2, ccnt2, cmf] = berth_exact(nv, ...
        nb, blen, cq, rate, vlen, moves, arr, ...
        due, wv, piv);
    cranesave(b) = otot - ccost;
    fprintf('%.10g\n', b);
    fprintf('%.10g\n', ccost);
    fprintf('%.10g\n', cranesave(b));
    fprintf('%.10g\n', 100 * cranesave(b) / otot);
end

% --- ban each berth ----------------------------
for b = 1:nb
    bl2 = zeros(1, nb - 1);
    cq2 = zeros(1, nb - 1);
    r = 0;
    for d = 1:nb
        if d ~= b
            r = r + 1;
            bl2(r) = blen(d);
            cq2(r) = cranes(d);
        end
    end
    [bcost, bseq, bcnt, bmf] = berth_exact(nv, ...
        nb - 1, bl2, cq2, rate, vlen, moves, ...
        arr, due, wv, piv);
    fprintf('%.10g\n', b);
    if bcost > 1e90
        fprintf('%.10g\n', -1);
        fprintf('%.10g\n', -1);
        fprintf('%.10g\n', -1);
    else
        fprintf('%.10g\n', bcost);
        fprintf('%.10g\n', bcost - otot);
        fprintf('%.10g\n', 100 * (bcost - otot) / otot);
    end
end

% --- break-even thresholds ---------------------
fstar = otot - cost4;
fprintf('%.10g\n', fstar);
fprintf('%.10g\n', cost4 + fstar);
bestcrane = 1;
for b = 2:nb
    if cranesave(b) > cranesave(bestcrane)
        bestcrane = b;
    end
end
fprintf('%.10g\n', cranesave(bestcrane));
fprintf('%.10g\n', bestcrane);

function [total, seqmat, counts, maxfront] = ...
        berth_exact(nv, nb, blen, cranes, rate, ...
        vlen, moves, arr, due, wv, piv)
    % Exact optimum by per-berth Pareto
    % frontiers over vessel sets plus a
    % partition DP across berths.  total is
    % 1e100 when infeasible.  seqmat(b, k) is
    % the k-th vessel at berth b (0 padding),
    % counts(b) its length.
    nmask = 2^nv;
    full = nmask - 1;
    maxslot = 16;
    % Handling times, -1 where too long.
    pp = zeros(nv, nb);
    for i = 1:nv
        for b = 1:nb
            if vlen(i) <= blen(b)
                pp(i, b) = moves(i) / ...
                    (rate * cranes(b));
            else
                pp(i, b) = -1;
            end
        end
    end
    % Frontiers: FT/FC(b, mask+1, slot) the
    % completion time and cost, Flast the
    % last vessel appended, Fprev its slot in
    % the parent frontier, Fcnt the count.
    FT = zeros(nb, nmask, maxslot);
    FC = zeros(nb, nmask, maxslot);
    Flast = zeros(nb, nmask, maxslot);
    Fprev = zeros(nb, nmask, maxslot);
    Fcnt = zeros(nb, nmask);
    maxfront = 1;
    for b = 1:nb
        Fcnt(b, 1) = 1;
        FT(b, 1, 1) = 0;
        FC(b, 1, 1) = 0;
        for mask = 0:full
            cnt = Fcnt(b, mask + 1);
            for slot = 1:cnt
                T = FT(b, mask + 1, slot);
                c0 = FC(b, mask + 1, slot);
                for j = 1:nv
                    if bitand(mask, 2^(j - 1)) == 0 ...
                            && pp(j, b) >= 0
                        s = T;
                        if arr(j) > s
                            s = arr(j);
                        end
                        C = s + pp(j, b);
                        nc = c0 + wv(j) * (C - arr(j));
                        if C > due(j)
                            nc = nc + piv(j) * ...
                                (C - due(j));
                        end
                        nm = mask + 2^(j - 1);
                        % Insert (C, nc) into the
                        % frontier of nm unless
                        % dominated; evict entries
                        % it dominates.
                        ncnt = Fcnt(b, nm + 1);
                        dominated = 0;
                        for t = 1:ncnt
                            if FT(b, nm + 1, t) <= C ...
                                    && FC(b, nm + 1, t) <= nc
                                dominated = 1;
                            end
                        end
                        if dominated == 0
                            wpos = 0;
                            for t = 1:ncnt
                                if ~(C <= FT(b, nm + 1, t) ...
                                        && nc <= FC(b, nm + 1, t))
                                    wpos = wpos + 1;
                                    FT(b, nm + 1, wpos) = ...
                                        FT(b, nm + 1, t);
                                    FC(b, nm + 1, wpos) = ...
                                        FC(b, nm + 1, t);
                                    Flast(b, nm + 1, wpos) = ...
                                        Flast(b, nm + 1, t);
                                    Fprev(b, nm + 1, wpos) = ...
                                        Fprev(b, nm + 1, t);
                                end
                            end
                            wpos = wpos + 1;
                            FT(b, nm + 1, wpos) = C;
                            FC(b, nm + 1, wpos) = nc;
                            Flast(b, nm + 1, wpos) = j;
                            Fprev(b, nm + 1, wpos) = slot;
                            Fcnt(b, nm + 1) = wpos;
                            if wpos > maxfront
                                maxfront = wpos;
                            end
                        end
                    end
                end
            end
        end
    end
    % Cheapest price of each set at each berth.
    bc = 1e100 * ones(nb, nmask);
    bslot = zeros(nb, nmask);
    for b = 1:nb
        for mask = 0:full
            cnt = Fcnt(b, mask + 1);
            for slot = 1:cnt
                if FC(b, mask + 1, slot) < bc(b, mask + 1)
                    bc(b, mask + 1) = FC(b, mask + 1, slot);
                    bslot(b, mask + 1) = slot;
                end
            end
        end
    end
    % Partition DP across berths.
    dp = 1e100 * ones(1, nmask);
    dp(1) = 0;
    choice = zeros(nb, nmask);
    for b = 1:nb
        ndp = 1e100 * ones(1, nmask);
        for mask = 0:full
            if dp(mask + 1) < 1e90
                rem = full - mask;
                sub = rem;
                while sub >= 0
                    val = dp(mask + 1) + bc(b, sub + 1);
                    nm = mask + sub;
                    if val < ndp(nm + 1)
                        ndp(nm + 1) = val;
                        choice(b, nm + 1) = sub;
                    end
                    if sub == 0
                        sub = -1;
                    else
                        sub = bitand(sub - 1, rem);
                    end
                end
            end
        end
        dp = ndp;
    end
    total = dp(full + 1);
    seqmat = zeros(nb, nv);
    counts = zeros(1, nb);
    if total < 1e90
        mask = full;
        for b = nb:-1:1
            sub = choice(b, mask + 1);
            % Walk the frontier pointers back.
            rev = zeros(1, nv);
            rcnt = 0;
            m2 = sub;
            slot = bslot(b, sub + 1);
            while m2 > 0
                j = Flast(b, m2 + 1, slot);
                rcnt = rcnt + 1;
                rev(rcnt) = j;
                slot = Fprev(b, m2 + 1, slot);
                m2 = m2 - 2^(j - 1);
            end
            counts(b) = rcnt;
            for k = 1:rcnt
                seqmat(b, k) = rev(rcnt - k + 1);
            end
            mask = mask - sub;
        end
    end
end

function [tot, waitc, handc, tardc, berthof, ...
        startof, compof] = price_seqs(nv, nb, ...
        rate, cranes, moves, arr, due, wv, piv, ...
        seqmat, counts)
    % Price berth sequences at the true cost,
    % split into waiting, handling and
    % tardiness parts.
    waitc = 0;
    handc = 0;
    tardc = 0;
    berthof = zeros(1, nv);
    startof = zeros(1, nv);
    compof = zeros(1, nv);
    for b = 1:nb
        t = 0;
        for k = 1:counts(b)
            i = seqmat(b, k);
            s = t;
            if arr(i) > s
                s = arr(i);
            end
            pp = moves(i) / (rate * cranes(b));
            C = s + pp;
            waitc = waitc + wv(i) * (s - arr(i));
            handc = handc + wv(i) * pp;
            if C > due(i)
                tardc = tardc + piv(i) * (C - due(i));
            end
            berthof(i) = b;
            startof(i) = s;
            compof(i) = C;
            t = C;
        end
    end
    tot = waitc + handc + tardc;
end

function order = order_by_key(nv, key, dir)
    % Selection order by key: dir = 1
    % ascending, dir = -1 descending; ties by
    % smaller index either way.
    order = zeros(1, nv);
    taken = zeros(1, nv);
    for r = 1:nv
        bi = 0;
        bk = 0;
        for i = 1:nv
            if taken(i) == 0
                if bi == 0 || (dir == 1 && key(i) < bk) ...
                        || (dir == -1 && key(i) > bk)
                    bi = i;
                    bk = key(i);
                end
            end
        end
        taken(bi) = 1;
        order(r) = bi;
    end
end

function [seqmat, counts] = decode_order(nv, nb, ...
        p, arr, due, wv, piv, order, mode)
    % Append vessels in priority order, each
    % to one feasible berth: mode 1 earliest
    % completion, mode 2 least incremental
    % cost; ties by smaller berth.
    seqmat = zeros(nb, nv);
    counts = zeros(1, nb);
    avail = zeros(1, nb);
    for r = 1:nv
        i = order(r);
        bb = 0;
        bkey = 1e100;
        bC = 0;
        for b = 1:nb
            if p(i, b) >= 0
                s = avail(b);
                if arr(i) > s
                    s = arr(i);
                end
                C = s + p(i, b);
                if mode == 1
                    key = C;
                else
                    key = wv(i) * (C - arr(i));
                    if C > due(i)
                        key = key + piv(i) * (C - due(i));
                    end
                end
                if key < bkey
                    bkey = key;
                    bb = b;
                    bC = C;
                end
            end
        end
        counts(bb) = counts(bb) + 1;
        seqmat(bb, counts(bb)) = i;
        avail(bb) = bC;
    end
end
