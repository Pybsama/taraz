% Maximum flow and minimum cut (Ford and Fulkerson
% 1956; Edmonds and Karp 1972): a directed network,
% source 1, sink 8, capacity C(u, v) on each arc;
% send as much flow from source to sink as the arcs
% allow, flow conserved at every intermediate node.
% The course set had transport, transshipment and
% vehicle routing, but no s-t flow network, no
% residual graph and no cut certificate.
%
% Instance, constructed for this workflow (synthetic,
% not measured from a real network): 8 nodes in four
% layers {1}, {2,3}, {4,5}, {6,7}, {8}, 15 arcs in
% the edge list E below, capacities in units per day.
% The three same-layer arcs 2->3, 4->5, 6->7 are the
% trap: they look like extra capacity, they carry no
% flow in the Edmonds-Karp optimum, deleting any of
% them costs nothing, and a greedy path packing that
% wanders through them gets stuck well below the
% optimum.  Source-out and sink-in capacities are
% both 29, so 29 is an upper bound; the true optimum
% is 26, set by the internal cut {1,2,3,4,5} against
% {6,7,8}: arcs 4->6 (10), 4->7 (3), 5->6 (4) and
% 5->7 (9).  That cut is the unique minimum; the
% second-cheapest s-t cut costs 28.
%
% Policies, ties always to the smallest node id.
%   1. Single widest path: one max-bottleneck s-t
%      path, nothing else.  Sends 10.
%   2. DFS path packing, no residual: repeatedly
%      take the lexicographic depth-first s-t path in
%      the remaining forward capacities and push its
%      bottleneck, never cancelling earlier flow.
%      Gets stuck at 19: the first path runs through
%      all three same-layer arcs and spends scarce
%      middle capacity that later paths needed.
%   3. BFS path packing, no residual: same packing
%      with shortest (fewest arcs) paths.  Gets stuck
%      at 21.  Its six paths are exactly the first
%      six Edmonds-Karp augmentations; what it lacks
%      is the seventh, which only exists in the
%      residual graph.
%   4. Widest path packing, no residual: repeatedly
%      pack a max-bottleneck path.  Reaches 24, still
%      short: no forward-only packing rule can undo a
%      bad early commitment.
%   5. Edmonds-Karp: BFS shortest augmenting paths
%      in the residual graph, reverse arcs included.
%      Seven augmentations reach 26.  The last one,
%      1-3-4-2-5-7-8 pushing 5, traverses the reverse
%      arc 4->2, cancelling 5 units of the 2->4 flow
%      placed by the first augmentation and rerouting
%      node 2's supply through 5->7 instead.  That
%      cancellation is the whole mechanism.
%   6. Ford-Fulkerson with DFS augmenting paths in
%      the residual graph: also 26, but 14
%      augmentations, 11 of them using a reverse arc,
%      because depth-first paths wander through the
%      same-layer arcs and must be partly undone.
%
% Certificate: after Edmonds-Karp, the nodes still
% reachable from the source in the residual graph are
% {1,2,3,4,5}; every arc from that set to its
% complement is saturated, so the cut capacity 26
% equals the flow value and no flow can beat it.
% The script also enumerates all 64 s-t cuts over the
% six intermediate nodes and reports the minimum,
% how many cuts attain it, and the second-cheapest
% distinct cut value.
%
% Sensitivity blocks.  Removal: each arc deleted in
% turn and the problem re-solved; four arcs (3->5 and
% the three same-layer arcs) can be deleted for free,
% while 1->2 and 6->8 each cost 12.  Expansion: each
% arc widened by 4 in turn; only the four cut arcs
% gain anything, and even they gain only 2 or 3 of
% the 4, because the source-out and sink-in bound 29
% and the second cut 28 close in behind.  Widening
% every non-cut arc is worth exactly zero.  Joint
% block: all four cut arcs +1 reaches the 29 bound;
% source and sink arcs +4 alone gains nothing; both
% together reach 30.  Targeted block: widening 4->6
% alone pays 1 per unit up to +3, then the 29 bound
% stops it; widening 4->7 pays up to +2, then the
% second cut stops it at 28.
%
% Demand blocks: against a daily target D the network
% serves min(26, D); the shortfall is printed.  With
% separate demand caps on 6->8 and 7->8 the split
% matters: caps (20, 6) deliver 20 but (6, 20)
% deliver 21, because node 7 is fed more cheaply
% through the cut than node 6.
%
% Scaling block: multiplying every capacity by theta
% multiplies the optimum by theta exactly, including
% fractional theta.  Node-capacity block: node 4 is
% split into 4 -> 4' with throughput cap K; the
% optimum falls one-for-one as K drops from 14 to 8.
% Unit block: every capacity set to 1; the optimum 2
% is the maximum number of arc-disjoint s-t paths
% (Menger), and exactly two unit cuts attain it.
%
% Printed values, in order, one per line, %.10g:
%   N; Ecount; source; sink; edge list rows
%   (u, v, cap) for the 15 arcs; source-out capacity;
%   sink-in capacity; upper bound min of the two;
%   total capacity of all arcs;
%   policy rows for policies 1..6: code, flow sent,
%   shortfall below the optimum, shortfall percent
%   of the optimum, number of paths packed or
%   augmentations used;
%   Edmonds-Karp augmentations: count, then per
%   augmentation bottleneck, cumulative flow, path
%   length in arcs, the 8 path node slots (0-padded);
%   augmentations using a reverse arc; total flow
%   pushed along reverse-arc augmentations;
%   Ford-Fulkerson DFS: augmentation count,
%   reverse-arc augmentations, flow pushed along
%   them, mean bottleneck;
%   edge flow rows for the 15 arcs: u, v, cap, flow,
%   slack, utilisation percent, 1 if saturated;
%   saturated arc count; largest fractional part of
%   any arc flow;
%   node rows 1..8: node, inflow, outflow,
%   outflow minus inflow;
%   min cut: reachable indicator for nodes 1..8,
%   reachable count, cut arc count, cut capacity,
%   optimum minus cut capacity, cut arc rows
%   (u, v, cap, flow), the four layer cut capacities
%   {1}, {1,2,3}, {1,2,3,4,5}, {1,2,3,4,5,6,7},
%   cuts enumerated, minimum cut capacity, number
%   of minimum cuts, second-cheapest distinct cut;
%   removal rows for the 15 arcs: u, v, cap, optimum
%   without the arc, drop from 26;
%   expansion rows for the 15 arcs: u, v, optimum
%   with cap + 4, gain over 26;
%   joint expansion rows: code, optimum, gain, for
%   code 1 = all cut arcs +1, code 2 = source-out
%   and sink-in arcs +4, code 3 = both (cut +1 and
%   source/sink +1);
%   targeted rows delta = 0..5: delta, optimum with
%   4->6 widened by delta, optimum with 4->7
%   widened by delta;
%   demand rows D in [20 24 26 27 30]: D, 1 if
%   feasible, shortfall, served percent of D;
%   demand-split rows (d6, d7) in (10,10), (13,13),
%   (14,14), (20,6), (6,20): d6, d7, delivered,
%   unmet demand;
%   scaling rows theta in [0.5 0.8 1 1.2 1.5 2]:
%   theta, optimum, optimum / theta;
%   node-capacity rows K in [8 10 12 14 16]: K,
%   optimum, drop from 26;
%   unit-capacity block: optimum, Edmonds-Karp
%   augmentations, cuts enumerated, minimum unit
%   cut, number of minimum unit cuts, second unit
%   cut, unit source-out, unit sink-in.

N = 8;
E = [1 2 15; 1 3 14; 2 4 13; 2 5 11; 3 4 12;
     3 5 3; 4 6 10; 4 7 3; 5 6 4; 5 7 9;
     6 8 15; 7 8 14; 2 3 4; 4 5 3; 6 7 3];
Ecount = 15;
src = 1;
snk = 8;
C = zeros(N, N);
for e = 1:Ecount
    C(E(e, 1), E(e, 2)) = E(e, 3);
end
srcOut = sum(C(src, :));
snkIn = sum(C(:, snk));
ub = min(srcOut, snkIn);
totCap = sum(E(:, 3));

% Policies 2, 3, 4: forward-only path packing.
[dfsPack, dfsPaths, dfsBots, dfsCnt] = ...
    pack_paths(C, N, src, snk, 1);
[bfsPack, bfsPaths, bfsBots, bfsCnt] = ...
    pack_paths(C, N, src, snk, 2);
[widPack, widPaths, widBots, widCnt] = ...
    pack_paths(C, N, src, snk, 3);
singleWid = widBots(1);

% Policies 5 and 6: residual augmenting paths.
[opt, ekPaths, ekBots, ekCnt, ekResid, ekRev, ...
    ekCancel] = maxflow_resid(C, N, src, snk, 2);
[ffOpt, ffPaths, ffBots, ffCnt, ffResid, ffRev, ...
    ffCancel] = maxflow_resid(C, N, src, snk, 1);

polFlow = [singleWid, dfsPack, bfsPack, widPack, ...
    opt, ffOpt];
polCnt = [1, dfsCnt, bfsCnt, widCnt, ekCnt, ffCnt];

fprintf('%.10g\n', N);
fprintf('%.10g\n', Ecount);
fprintf('%.10g\n', src);
fprintf('%.10g\n', snk);
for e = 1:Ecount
    fprintf('%.10g\n', E(e, 1));
    fprintf('%.10g\n', E(e, 2));
    fprintf('%.10g\n', E(e, 3));
end
fprintf('%.10g\n', srcOut);
fprintf('%.10g\n', snkIn);
fprintf('%.10g\n', ub);
fprintf('%.10g\n', totCap);

for p = 1:6
    fprintf('%.10g\n', p);
    fprintf('%.10g\n', polFlow(p));
    fprintf('%.10g\n', opt - polFlow(p));
    fprintf('%.10g\n', ...
        100 * (opt - polFlow(p)) / opt);
    fprintf('%.10g\n', polCnt(p));
end

fprintf('%.10g\n', ekCnt);
cum = 0;
for a = 1:ekCnt
    cum = cum + ekBots(a);
    len = 0;
    for i = 1:8
        if ekPaths(a, i) ~= 0
            len = len + 1;
        end
    end
    fprintf('%.10g\n', ekBots(a));
    fprintf('%.10g\n', cum);
    fprintf('%.10g\n', len - 1);
    for i = 1:8
        fprintf('%.10g\n', ekPaths(a, i));
    end
end
fprintf('%.10g\n', ekRev);
fprintf('%.10g\n', ekCancel);
fprintf('%.10g\n', ffCnt);
fprintf('%.10g\n', ffRev);
fprintf('%.10g\n', ffCancel);
fprintf('%.10g\n', ffOpt / ffCnt);

% Arc flows of the Edmonds-Karp optimum.
satCnt = 0;
maxFrac = 0;
edgeFlow = zeros(1, Ecount);
for e = 1:Ecount
    u = E(e, 1);
    v = E(e, 2);
    cap = E(e, 3);
    fl = cap - ekResid(u, v);
    edgeFlow(e) = fl;
    if fl == cap
        satCnt = satCnt + 1;
        sat = 1;
    else
        sat = 0;
    end
    frac = fl - floor(fl);
    if frac > maxFrac
        maxFrac = frac;
    end
    fprintf('%.10g\n', u);
    fprintf('%.10g\n', v);
    fprintf('%.10g\n', cap);
    fprintf('%.10g\n', fl);
    fprintf('%.10g\n', cap - fl);
    fprintf('%.10g\n', 100 * fl / cap);
    fprintf('%.10g\n', sat);
end
fprintf('%.10g\n', satCnt);
fprintf('%.10g\n', maxFrac);

for node = 1:N
    inflow = 0;
    outflow = 0;
    for e = 1:Ecount
        if E(e, 2) == node
            inflow = inflow + edgeFlow(e);
        end
        if E(e, 1) == node
            outflow = outflow + edgeFlow(e);
        end
    end
    fprintf('%.10g\n', node);
    fprintf('%.10g\n', inflow);
    fprintf('%.10g\n', outflow);
    fprintf('%.10g\n', outflow - inflow);
end

% Minimum cut from residual reachability.
reach = reach_vector(ekResid, N, src);
reachCnt = sum(reach);
cutCap = 0;
cutCnt = 0;
for e = 1:Ecount
    if reach(E(e, 1)) == 1 && reach(E(e, 2)) == 0
        cutCap = cutCap + E(e, 3);
        cutCnt = cutCnt + 1;
    end
end
for node = 1:N
    fprintf('%.10g\n', reach(node));
end
fprintf('%.10g\n', reachCnt);
fprintf('%.10g\n', cutCnt);
fprintf('%.10g\n', cutCap);
fprintf('%.10g\n', opt - cutCap);
for e = 1:Ecount
    if reach(E(e, 1)) == 1 && reach(E(e, 2)) == 0
        fprintf('%.10g\n', E(e, 1));
        fprintf('%.10g\n', E(e, 2));
        fprintf('%.10g\n', E(e, 3));
        fprintf('%.10g\n', edgeFlow(e));
    end
end
layerSets = [1 0 0 0 0 0 0 0;
             1 1 1 0 0 0 0 0;
             1 1 1 1 1 0 0 0;
             1 1 1 1 1 1 1 0];
for L = 1:4
    lc = 0;
    for e = 1:Ecount
        if layerSets(L, E(e, 1)) == 1 ...
                && layerSets(L, E(e, 2)) == 0
            lc = lc + E(e, 3);
        end
    end
    fprintf('%.10g\n', lc);
end
[cutMin, cutMinCnt, cutSecond, cutMasks] = ...
    cut_stats(C, N, src, snk);
fprintf('%.10g\n', cutMasks);
fprintf('%.10g\n', cutMin);
fprintf('%.10g\n', cutMinCnt);
fprintf('%.10g\n', cutSecond);

% Removal sensitivity.
for e = 1:Ecount
    D = C;
    D(E(e, 1), E(e, 2)) = 0;
    [fD, pD, bD, cD, rD, rvD, caD] = ...
        maxflow_resid(D, N, src, snk, 2);
    fprintf('%.10g\n', E(e, 1));
    fprintf('%.10g\n', E(e, 2));
    fprintf('%.10g\n', E(e, 3));
    fprintf('%.10g\n', fD);
    fprintf('%.10g\n', opt - fD);
end

% Expansion sensitivity, +4 on one arc at a time.
for e = 1:Ecount
    D = C;
    D(E(e, 1), E(e, 2)) = D(E(e, 1), E(e, 2)) + 4;
    [fD, pD, bD, cD, rD, rvD, caD] = ...
        maxflow_resid(D, N, src, snk, 2);
    fprintf('%.10g\n', E(e, 1));
    fprintf('%.10g\n', E(e, 2));
    fprintf('%.10g\n', fD);
    fprintf('%.10g\n', fD - opt);
end

% Joint expansions.
for code = 1:3
    D = C;
    for e = 1:Ecount
        u = E(e, 1);
        v = E(e, 2);
        isCut = 0;
        if reach(u) == 1 && reach(v) == 0
            isCut = 1;
        end
        if code == 1 && isCut == 1
            D(u, v) = D(u, v) + 1;
        end
        if code == 2 && (u == src || v == snk)
            D(u, v) = D(u, v) + 4;
        end
        if code == 3 && isCut == 1
            D(u, v) = D(u, v) + 1;
        end
        if code == 3 && (u == src || v == snk)
            D(u, v) = D(u, v) + 1;
        end
    end
    [fD, pD, bD, cD, rD, rvD, caD] = ...
        maxflow_resid(D, N, src, snk, 2);
    fprintf('%.10g\n', code);
    fprintf('%.10g\n', fD);
    fprintf('%.10g\n', fD - opt);
end

% Targeted widening of two cut arcs.
for delta = 0:5
    D = C;
    D(4, 6) = D(4, 6) + delta;
    [f46, pD, bD, cD, rD, rvD, caD] = ...
        maxflow_resid(D, N, src, snk, 2);
    D = C;
    D(4, 7) = D(4, 7) + delta;
    [f47, pD, bD, cD, rD, rvD, caD] = ...
        maxflow_resid(D, N, src, snk, 2);
    fprintf('%.10g\n', delta);
    fprintf('%.10g\n', f46);
    fprintf('%.10g\n', f47);
end

% Demand targets.
demands = [20 24 26 27 30];
for i = 1:5
    Dd = demands(i);
    if Dd <= opt
        feas = 1;
        short = 0;
        served = 100;
    else
        feas = 0;
        short = Dd - opt;
        served = 100 * opt / Dd;
    end
    fprintf('%.10g\n', Dd);
    fprintf('%.10g\n', feas);
    fprintf('%.10g\n', short);
    fprintf('%.10g\n', served);
end

% Demand split between nodes 6 and 7.
splits = [10 10; 13 13; 14 14; 20 6; 6 20];
for i = 1:5
    D = C;
    D(6, 8) = splits(i, 1);
    D(7, 8) = splits(i, 2);
    [fD, pD, bD, cD, rD, rvD, caD] = ...
        maxflow_resid(D, N, src, snk, 2);
    fprintf('%.10g\n', splits(i, 1));
    fprintf('%.10g\n', splits(i, 2));
    fprintf('%.10g\n', fD);
    fprintf('%.10g\n', splits(i, 1) + splits(i, 2) - fD);
end

% Capacity scaling.
thetas = [0.5 0.8 1 1.2 1.5 2];
for i = 1:6
    theta = thetas(i);
    D = theta * C;
    [fD, pD, bD, cD, rD, rvD, caD] = ...
        maxflow_resid(D, N, src, snk, 2);
    fprintf('%.10g\n', theta);
    fprintf('%.10g\n', fD);
    fprintf('%.10g\n', fD / theta);
end

% Node 4 throughput cap by node splitting.
ks = [8 10 12 14 16];
for i = 1:5
    K = ks(i);
    D = zeros(9, 9);
    for u = 1:N
        for v = 1:N
            if u == 4
                D(9, v) = C(u, v);
            else
                D(u, v) = C(u, v);
            end
        end
    end
    D(4, 9) = K;
    [fD, pD, bD, cD, rD, rvD, caD] = ...
        maxflow_resid(D, 9, src, snk, 2);
    fprintf('%.10g\n', K);
    fprintf('%.10g\n', fD);
    fprintf('%.10g\n', opt - fD);
end

% Unit capacities: arc-disjoint paths.
U = zeros(N, N);
for e = 1:Ecount
    U(E(e, 1), E(e, 2)) = 1;
end
[fU, pU, bU, cU, rU, rvU, caU] = ...
    maxflow_resid(U, N, src, snk, 2);
[uMin, uMinCnt, uSecond, uMasks] = ...
    cut_stats(U, N, src, snk);
fprintf('%.10g\n', fU);
fprintf('%.10g\n', cU);
fprintf('%.10g\n', uMasks);
fprintf('%.10g\n', uMin);
fprintf('%.10g\n', uMinCnt);
fprintf('%.10g\n', uSecond);
fprintf('%.10g\n', sum(U(src, :)));
fprintf('%.10g\n', sum(U(:, snk)));

function [found, parent] = find_path(rem, N, s, t, rule)
    % Rule 1: lexicographic DFS.  Rule 2: BFS.
    % parent(v) is the predecessor of v, 0 if none,
    % parent(s) = -1.
    parent = zeros(1, N);
    parent(s) = -1;
    if rule == 2
        queue = zeros(1, N);
        qh = 1;
        qt = 1;
        queue(qt) = s;
        qt = qt + 1;
        while qh < qt && parent(t) == 0
            u = queue(qh);
            qh = qh + 1;
            for v = 1:N
                if parent(v) == 0 && rem(u, v) > 0
                    parent(v) = u;
                    queue(qt) = v;
                    qt = qt + 1;
                end
            end
        end
    else
        visited = zeros(1, N);
        visited(s) = 1;
        [hit, parent, visited] = dfs_visit( ...
            s, t, rem, N, parent, visited);
    end
    if parent(t) ~= 0
        found = 1;
    else
        found = 0;
    end
end

function [hit, parent, visited] = dfs_visit( ...
        u, t, rem, N, parent, visited)
    hit = 0;
    if u == t
        hit = 1;
    else
        for v = 1:N
            if hit == 0 && visited(v) == 0 ...
                    && rem(u, v) > 0
                visited(v) = 1;
                parent(v) = u;
                [hit, parent, visited] = dfs_visit( ...
                    v, t, rem, N, parent, visited);
            end
        end
    end
end

function [found, parent] = find_widest(rem, N, s, t)
    % Max-bottleneck path, Dijkstra-like selection;
    % ties keep the earlier parent.
    best = zeros(1, N);
    parent = zeros(1, N);
    used = zeros(1, N);
    best(s) = 1e18;
    parent(s) = -1;
    for step = 1:N
        u = 0;
        bu = 0;
        for i = 1:N
            if used(i) == 0 && best(i) > bu
                bu = best(i);
                u = i;
            end
        end
        if u == 0
            break;
        end
        used(u) = 1;
        for v = 1:N
            if rem(u, v) > 0
                cand = min(best(u), rem(u, v));
                if cand > best(v)
                    best(v) = cand;
                    parent(v) = u;
                end
            end
        end
    end
    if parent(t) ~= 0
        found = 1;
    else
        found = 0;
    end
end

function [path, len] = build_path(parent, s, t)
    % Path nodes s..t in a 1x12 zero-padded row.
    rev = zeros(1, 12);
    len = 0;
    v = t;
    while v ~= -1
        len = len + 1;
        rev(len) = v;
        v = parent(v);
    end
    path = zeros(1, 12);
    for i = 1:len
        path(i) = rev(len - i + 1);
    end
end

function [total, paths, bots, cnt] = pack_paths( ...
        C, N, s, t, rule)
    % Forward-only greedy packing: no reverse arcs,
    % no cancellation.  Rule 3 is widest-first.
    rem = C;
    paths = zeros(64, 12);
    bots = zeros(64, 1);
    total = 0;
    cnt = 0;
    done = 0;
    while done == 0
        if rule == 3
            [found, parent] = find_widest(rem, N, s, t);
        else
            [found, parent] = find_path( ...
                rem, N, s, t, rule);
        end
        if found == 0
            done = 1;
        else
            [path, len] = build_path(parent, s, t);
            bot = 1e18;
            for i = 1:(len - 1)
                if rem(path(i), path(i + 1)) < bot
                    bot = rem(path(i), path(i + 1));
                end
            end
            for i = 1:(len - 1)
                rem(path(i), path(i + 1)) = ...
                    rem(path(i), path(i + 1)) - bot;
            end
            cnt = cnt + 1;
            for i = 1:12
                paths(cnt, i) = path(i);
            end
            bots(cnt) = bot;
            total = total + bot;
        end
    end
end

function [total, paths, bots, cnt, resid, revCnt, ...
        cancelAmt] = maxflow_resid(C, N, s, t, rule)
    % Augmenting paths in the residual graph.
    % Rule 1: DFS (Ford-Fulkerson).  Rule 2: BFS
    % (Edmonds-Karp).  An augmentation counts as a
    % reverse-arc augmentation if some arc on its
    % path has zero original capacity.
    resid = C;
    paths = zeros(64, 12);
    bots = zeros(64, 1);
    total = 0;
    cnt = 0;
    revCnt = 0;
    cancelAmt = 0;
    done = 0;
    while done == 0
        [found, parent] = find_path(resid, N, s, t, rule);
        if found == 0
            done = 1;
        else
            [path, len] = build_path(parent, s, t);
            bot = 1e18;
            usesRev = 0;
            for i = 1:(len - 1)
                if resid(path(i), path(i + 1)) < bot
                    bot = resid(path(i), path(i + 1));
                end
                if C(path(i), path(i + 1)) == 0
                    usesRev = 1;
                end
            end
            for i = 1:(len - 1)
                u = path(i);
                v = path(i + 1);
                resid(u, v) = resid(u, v) - bot;
                resid(v, u) = resid(v, u) + bot;
            end
            cnt = cnt + 1;
            for i = 1:12
                paths(cnt, i) = path(i);
            end
            bots(cnt) = bot;
            total = total + bot;
            if usesRev == 1
                revCnt = revCnt + 1;
                cancelAmt = cancelAmt + bot;
            end
        end
    end
end

function reach = reach_vector(resid, N, s)
    reach = zeros(1, N);
    stack = zeros(1, N);
    top = 1;
    stack(top) = s;
    reach(s) = 1;
    while top >= 1
        u = stack(top);
        top = top - 1;
        for v = 1:N
            if reach(v) == 0 && resid(u, v) > 0
                reach(v) = 1;
                top = top + 1;
                stack(top) = v;
            end
        end
    end
end

function [minCap, minCnt, secondCap, masks] = ...
        cut_stats(C, N, s, t)
    % Enumerate every s-t cut over the intermediate
    % nodes 2..N-1 (node ids other than s and t are
    % assumed to be exactly those).
    masks = 2 ^ (N - 2);
    minCap = 1e18;
    secondCap = 1e18;
    minCnt = 0;
    for mask = 0:(masks - 1)
        inS = zeros(1, N);
        inS(s) = 1;
        for node = 2:(N - 1)
            bit = mod(floor(mask / 2 ^ (node - 2)), 2);
            inS(node) = bit;
        end
        cap = 0;
        for u = 1:N
            for v = 1:N
                if inS(u) == 1 && inS(v) == 0
                    cap = cap + C(u, v);
                end
            end
        end
        if cap < minCap
            secondCap = minCap;
            minCap = cap;
            minCnt = 1;
        elseif cap == minCap
            minCnt = minCnt + 1;
        elseif cap < secondCap
            secondCap = cap;
        end
    end
end
