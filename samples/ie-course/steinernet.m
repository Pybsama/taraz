% Steiner-tree cable network design: connect
% seven buildings through optional junction
% cabinets over a candidate duct graph, solved
% exactly by Dreyfus-Wagner dynamic programming
% over subsets of buildings -- when do junction
% cabinets pay, how far are the classical
% heuristics from optimal, and which cabinet is
% worth most?
%
% Model.  Nodes 1..nt are buildings (terminals)
% that must be connected; nodes nt+1..n are
% candidate junction cabinets (Steiner nodes)
% that may be used or not.  Candidate duct
% segments are the edges of a graph; building
% segment (i,j) costs ecost(i,j) = length(i,j)
% * factor(i,j), where length is Euclidean
% metres and factor is a per-segment terrain /
% trenching multiplier.  Using a junction
% cabinet at all costs a fixed activation F
% (cabinet, splicing, maintenance present
% value), however many segments meet there.
% Choose a set of segments and cabinets of
% minimum total cost
%   sum of segment costs + F * (cabinets used)
% subject to every building being connected to
% every other through chosen segments (chosen
% cabinets may relay and branch).  An optimum
% is a tree.  This is the node-weighted Steiner
% tree problem on the duct graph.
%
% Exact method.  Dreyfus-Wagner DP over subsets
% mask of buildings.  W(u,v) is the cheapest
% path cost from u to v counting segment costs
% plus F for every cabinet on the path except
% u itself (so the cabinet at v is counted, the
% one at u is not); Floyd-Warshall on the
% directed arrival costs gives W and next hops.
% C(mask,v) is the cheapest tree connecting the
% buildings of mask and rooted at v, counting
% F for v if v is a cabinet: for a singleton
% {t}, C = W(t,v); for larger mask,
%   C(mask,v) = min over proper splits
%     dp(sub,v) + dp(mask-sub,v) - (F if v is a
%     cabinet),
% the subtraction because both halves counted
% the root cabinet.  dp(mask,v) then allows the
% root to move: min over u of C(mask,u)+W(u,v).
% Masks are processed by increasing popcount;
% splits are restricted to submasks containing
% the lowest set bit.  The optimal tree is
% reconstructed from stored split / move choices
% with an explicit stack, expanding W paths
% into duct segments.  Banning one cabinet is
% the same DP with that node removed.
%
% Heuristics.  H1 metric MST: minimum spanning
% tree of the buildings under shortest-path
% distances W, paths expanded to segments,
% cabinet leaves pruned.  H2 all-node MST:
% minimum spanning tree of every node under
% segment costs alone (activation ignored),
% cabinet leaves pruned.  H3 shortest-path
% heuristic (Takahashi-Matsuyama): start at
% building 1, repeatedly attach the unconnected
% building whose shortest path to the current
% tree is cheapest, cabinet leaves pruned.
% Every heuristic tree is priced at the true
% cost, activation included, and its gap to the
% exact optimum is printed.
%
% Sweeps and inverse design.  The activation F
% is swept on the grid 0:2:80 exactly; from it
% come the first grid F at which no cabinet is
% used, the first at which at most one is used,
% and an exact break-even: with C0 the cheapest
% cabinet-free cost and cable1 the segment cost
% of the cheapest exactly-one-cabinet tree
% (read off the F = 40 optimum, which uses one
% cabinet), the last cabinet pays exactly while
% F < C0 - cable1.  Each cabinet is also banned
% in turn at the base F to price its worth.
% Out of scope: capacity / bandwidth on
% segments, reliability (a tree has no backup
% path), segment sharing discounts beyond the
% fixed activation, and digging new ducts off
% the candidate graph; every number is this
% deterministic instance only.
%
% Instance, constructed for this workflow
% (synthetic, seeded, not measured; the seed
% was fixed after checking that the three
% heuristics separate on it, so gaps here are
% illustrative, not typical-case estimates):
% nt = 7 buildings at seeded integer positions
% x in [0,100], y in [0,80]; ns = 6 cabinets at
% x in [20,80], y in [15,65].  Candidate ducts:
% each node to its knear = 3 nearest neighbours
% (ties by smaller index), plus the edges of a
% Euclidean minimum spanning tree of all nodes
% so the duct graph is connected.  Terrain
% factors are seeded uniform on [0.55, 2.05],
% drawn per duct segment in sorted (i,j) order.
% Draws are Park-Miller (48271 mod 2147483647)
% written out in the script, seed 20261266, two
% draws per node in node order (x then y), then
% one per segment, so the instance does not
% depend on the host rand.  Base activation
% F = 10 (same cost units as one metre of
% factor-1 duct).
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: nt, ns, n, knear, F, seed;
%   per node: x, y, isBuilding (1 or 0);
%   segment count m; per segment: i, j, length,
%     factor, cost;
%   optimum: cost, segment cost, activation
%     cost, edge count, cabinet count, then the
%     tree edges as i, j pairs (sorted), then
%     the cabinets used (ascending);
%   per heuristic H1, H2, H3: cost, gap percent
%     over optimum, edge count, cabinet count,
%     then tree edges as i, j pairs (sorted);
%   cabinet-free: cost C0, cabinets used at
%     F = 10000, saving of optimum vs C0,
%     saving percent;
%   F sweep rows F in [0 10 20 30 40 50 60 70]:
%     F, optimal cost, edge count, cabinet
%     count, segment cost;
%   thresholds on grid 0:2:80: first F with no
%     cabinet, optimal cost there, optimal cost
%     one grid step below, cabinets one step
%     below; then the same four for first F with
%     at most one cabinet;
%   break-even: Fstar = C0 - cable1, C0, cable1;
%   per cabinet banned at base F: node, optimal
%     cost without it (-1 if infeasible),
%     increase over optimum, increase percent.

nt = 7;
ns = 6;
n = nt + ns;
knear = 3;
F = 10;
seed = 20261266;

fprintf('%.10g\n', nt);
fprintf('%.10g\n', ns);
fprintf('%.10g\n', n);
fprintf('%.10g\n', knear);
fprintf('%.10g\n', F);
fprintf('%.10g\n', seed);

% --- seeded synthetic instance -----------------
state = seed;
xy = zeros(n, 2);
for i = 1:n
    state = mod(48271 * state, 2147483647);
    u1 = state / 2147483647;
    state = mod(48271 * state, 2147483647);
    u2 = state / 2147483647;
    if i <= nt
        xy(i, 1) = floor(101 * u1);
        xy(i, 2) = floor(81 * u2);
    else
        xy(i, 1) = 20 + floor(61 * u1);
        xy(i, 2) = 15 + floor(51 * u2);
    end
    fprintf('%.10g\n', xy(i, 1));
    fprintf('%.10g\n', xy(i, 2));
    fprintf('%.10g\n', i <= nt);
end

% Euclidean lengths.
len = zeros(n, n);
for i = 1:n
    for j = 1:n
        dx = xy(i, 1) - xy(j, 1);
        dy = xy(i, 2) - xy(j, 2);
        len(i, j) = sqrt(dx * dx + dy * dy);
    end
end

% Candidate ducts: knear nearest per node, plus
% all-node Euclidean MST edges (Prim, ties by
% smaller i then smaller j).
adj = zeros(n, n);
for i = 1:n
    taken = zeros(1, n);
    taken(i) = 1;
    for r = 1:knear
        bj = 0;
        bd = 1e100;
        for j = 1:n
            if taken(j) == 0 && len(i, j) < bd
                bd = len(i, j);
                bj = j;
            end
        end
        taken(bj) = 1;
        adj(i, bj) = 1;
        adj(bj, i) = 1;
    end
end
inT = zeros(1, n);
inT(1) = 1;
for r = 2:n
    bi = 0;
    bj = 0;
    bd = 1e100;
    for i = 1:n
        if inT(i) == 1
            for j = 1:n
                if inT(j) == 0 && len(i, j) < bd
                    bd = len(i, j);
                    bi = i;
                    bj = j;
                end
            end
        end
    end
    adj(bi, bj) = 1;
    adj(bj, bi) = 1;
    inT(bj) = 1;
end

% Segment list, sorted, with seeded factors.
edges = zeros(0, 2);
for i = 1:n
    for j = i + 1:n
        if adj(i, j) == 1
            edges = [edges; i j];
        end
    end
end
m = size(edges, 1);
ecost = zeros(1, m);
Emat = zeros(n, n);
fprintf('%.10g\n', m);
for e = 1:m
    i = edges(e, 1);
    j = edges(e, 2);
    state = mod(48271 * state, 2147483647);
    factor = 0.55 + 1.5 * state / 2147483647;
    ecost(e) = len(i, j) * factor;
    Emat(i, j) = ecost(e);
    Emat(j, i) = ecost(e);
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', j);
    fprintf('%.10g\n', len(i, j));
    fprintf('%.10g\n', factor);
    fprintf('%.10g\n', ecost(e));
end

% --- exact optimum at base F -------------------
[optcost, opttree] = steiner_exact(nt, n, ...
    edges, ecost, F, 0);
print_tree(optcost, opttree, nt, n, Emat, F, ...
    optcost, 1);

% --- heuristics --------------------------------
[W, nxt] = floydF(nt, n, edges, ecost, F, 0);
h1 = metric_mst(nt, n, W, nxt);
h2 = allnode_mst(nt, n, edges, ecost);
h3 = sph(nt, n, W, nxt);
print_tree(tree_cost(h1, nt, n, Emat, F), h1, ...
    nt, n, Emat, F, optcost, 0);
print_tree(tree_cost(h2, nt, n, Emat, F), h2, ...
    nt, n, Emat, F, optcost, 0);
print_tree(tree_cost(h3, nt, n, Emat, F), h3, ...
    nt, n, Emat, F, optcost, 0);

% --- cabinet-free comparator -------------------
[bigcost, bigtree] = steiner_exact(nt, n, ...
    edges, ecost, 10000, 0);
bigns = count_cabinets(bigtree, nt, n);
C0 = bigcost - 10000 * bigns;
fprintf('%.10g\n', C0);
fprintf('%.10g\n', bigns);
fprintf('%.10g\n', C0 - optcost);
fprintf('%.10g\n', 100 * (C0 - optcost) / C0);

% --- activation sweep on grid 0:2:80 -----------
fgrid = 0:2:80;
gcost = zeros(1, length(fgrid));
gedges = zeros(1, length(fgrid));
gcabs = zeros(1, length(fgrid));
for k = 1:length(fgrid)
    if fgrid(k) == F
        gcost(k) = optcost;
        gedges(k) = size(opttree, 1);
        gcabs(k) = count_cabinets(opttree, nt, n);
    else
        [c, tr] = steiner_exact(nt, n, edges, ...
            ecost, fgrid(k), 0);
        gcost(k) = c;
        gedges(k) = size(tr, 1);
        gcabs(k) = count_cabinets(tr, nt, n);
    end
end
for Fv = [0 10 20 30 40 50 60 70]
    k = Fv / 2 + 1;
    fprintf('%.10g\n', Fv);
    fprintf('%.10g\n', gcost(k));
    fprintf('%.10g\n', gedges(k));
    fprintf('%.10g\n', gcabs(k));
    fprintf('%.10g\n', gcost(k) - Fv * gcabs(k));
end

% --- thresholds on the grid --------------------
k0 = 0;
k1 = 0;
for k = 1:length(fgrid)
    if k0 == 0 && gcabs(k) == 0
        k0 = k;
    end
    if k1 == 0 && gcabs(k) <= 1
        k1 = k;
    end
end
fprintf('%.10g\n', fgrid(k0));
fprintf('%.10g\n', gcost(k0));
fprintf('%.10g\n', gcost(k0 - 1));
fprintf('%.10g\n', gcabs(k0 - 1));
fprintf('%.10g\n', fgrid(k1));
fprintf('%.10g\n', gcost(k1));
fprintf('%.10g\n', gcost(k1 - 1));
fprintf('%.10g\n', gcabs(k1 - 1));

% --- exact break-even for the last cabinet -----
% F = 40 optimum uses one cabinet (sweep row);
% its segment cost is cable1.
k40 = 40 / 2 + 1;
cable1 = gcost(k40) - 40 * gcabs(k40);
fprintf('%.10g\n', C0 - cable1);
fprintf('%.10g\n', C0);
fprintf('%.10g\n', cable1);

% --- worth of each cabinet (ban one) -----------
for s = nt + 1:n
    [c, tr] = steiner_exact(nt, n, edges, ...
        ecost, F, s);
    fprintf('%.10g\n', s);
    if c > 1e90
        fprintf('%.10g\n', -1);
        fprintf('%.10g\n', -1);
        fprintf('%.10g\n', -1);
    else
        fprintf('%.10g\n', c);
        fprintf('%.10g\n', c - optcost);
        fprintf('%.10g\n', ...
            100 * (c - optcost) / optcost);
    end
end

function pc = popcount(mask, nt)
    pc = 0;
    for i = 1:nt
        if bitand(mask, 2^(i - 1)) > 0
            pc = pc + 1;
        end
    end
end

function [W, nxt] = floydF(nt, n, edges, ...
        ecost, F, banned)
    % W(u,v): cheapest path u -> v counting
    % segment costs plus F for every cabinet on
    % the path except u.  nxt(u,v): next node
    % after u on such a path.  banned = 0 for
    % none, else a node removed from the graph.
    W = 1e100 * ones(n, n);
    nxt = zeros(n, n);
    for i = 1:n
        if i ~= banned
            W(i, i) = 0;
            nxt(i, i) = i;
        end
    end
    for e = 1:size(edges, 1)
        i = edges(e, 1);
        j = edges(e, 2);
        if i ~= banned && j ~= banned
            W(i, j) = ecost(e) + F * (j > nt);
            nxt(i, j) = j;
            W(j, i) = ecost(e) + F * (i > nt);
            nxt(j, i) = i;
        end
    end
    for k = 1:n
        for i = 1:n
            for j = 1:n
                val = W(i, k) + W(k, j);
                if val < W(i, j)
                    W(i, j) = val;
                    nxt(i, j) = nxt(i, k);
                end
            end
        end
    end
end

function [cost, tree] = steiner_exact(nt, n, ...
        edges, ecost, F, banned)
    % Dreyfus-Wagner DP; tree is the sorted
    % edge list (i < j rows) of an optimal tree,
    % empty with cost 1e100 if infeasible.
    [W, nxt] = floydF(nt, n, edges, ecost, F, ...
        banned);
    nmask = 2^nt;
    pcnt = zeros(1, nmask);
    for mask = 1:nmask - 1
        pcnt(mask + 1) = popcount(mask, nt);
    end
    pen = zeros(1, n);
    for v = nt + 1:n
        pen(v) = F;
    end
    C = 1e100 * ones(nmask, n);
    dp = 1e100 * ones(nmask, n);
    splitSub = zeros(nmask, n);
    moveFrom = zeros(nmask, n);
    for pc = 1:nt
        for mask = 1:nmask - 1
            if pcnt(mask + 1) == pc
                if pc == 1
                    t = 1;
                    while 2^(t - 1) ~= mask
                        t = t + 1;
                    end
                    C(mask + 1, :) = W(t, :);
                else
                    lb = 1;
                    while bitand(mask, lb) == 0
                        lb = lb * 2;
                    end
                    sub = bitand(mask - 1, mask);
                    while sub > 0
                        if bitand(sub, lb) > 0
                            other = mask - sub;
                            if other > 0
                                val = dp(sub + 1, :) ...
                                    + dp(other + 1, :) ...
                                    - pen;
                                % find + guard, not
                                % logical assignment:
                                % Taraz reads an
                                % all-false logical
                                % index as [] deletion.
                                idx = find(val ...
                                    < C(mask + 1, :));
                                if length(idx) > 0
                                    C(mask + 1, idx) ...
                                        = val(idx);
                                    splitSub(mask + 1, idx) ...
                                        = sub;
                                end
                            end
                        end
                        sub = bitand(sub - 1, mask);
                    end
                end
                for v = 1:n
                    val = C(mask + 1, :) + W(:, v)';
                    [bv, bu] = min(val);
                    dp(mask + 1, v) = bv;
                    moveFrom(mask + 1, v) = bu;
                end
            end
        end
    end
    full = nmask - 1;
    cost = 1e100;
    root = 1;
    for v = 1:n
        if dp(full + 1, v) < cost
            cost = dp(full + 1, v);
            root = v;
        end
    end
    tree = zeros(0, 2);
    if cost > 1e90
        return;
    end
    % Reconstruct with an explicit stack.
    % kind 1: expand dp(mask, v); kind 2: expand
    % C(mask, v).
    Tadj = zeros(n, n);
    sMask = zeros(1, 1000);
    sNode = zeros(1, 1000);
    sKind = zeros(1, 1000);
    top = 1;
    sMask(1) = full;
    sNode(1) = root;
    sKind(1) = 1;
    while top > 0
        mask = sMask(top);
        v = sNode(top);
        kind = sKind(top);
        top = top - 1;
        if kind == 1
            u = moveFrom(mask + 1, v);
            Tadj = add_path(Tadj, nxt, u, v);
            top = top + 1;
            sMask(top) = mask;
            sNode(top) = u;
            sKind(top) = 2;
        elseif pcnt(mask + 1) == 1
            t = 1;
            while 2^(t - 1) ~= mask
                t = t + 1;
            end
            Tadj = add_path(Tadj, nxt, t, v);
        else
            sub = splitSub(mask + 1, v);
            top = top + 1;
            sMask(top) = sub;
            sNode(top) = v;
            sKind(top) = 1;
            top = top + 1;
            sMask(top) = mask - sub;
            sNode(top) = v;
            sKind(top) = 1;
        end
    end
    tree = adj_to_edges(Tadj, n);
end

function Tadj = add_path(Tadj, nxt, a, b)
    % Add every segment of the W-path a -> b.
    cur = a;
    guard = 0;
    while cur ~= b && guard < 1000
        nx = nxt(cur, b);
        Tadj(cur, nx) = 1;
        Tadj(nx, cur) = 1;
        cur = nx;
        guard = guard + 1;
    end
end

function tree = adj_to_edges(Tadj, n)
    tree = zeros(0, 2);
    for i = 1:n
        for j = i + 1:n
            if Tadj(i, j) == 1
                tree = [tree; i j];
            end
        end
    end
end

function Tadj = edges_to_adj(tree, n)
    Tadj = zeros(n, n);
    for e = 1:size(tree, 1)
        Tadj(tree(e, 1), tree(e, 2)) = 1;
        Tadj(tree(e, 2), tree(e, 1)) = 1;
    end
end

function tree = prune(tree, nt, n)
    % Repeatedly drop cabinet leaves.
    Tadj = edges_to_adj(tree, n);
    changed = 1;
    while changed == 1
        changed = 0;
        deg = sum(Tadj, 2);
        for v = nt + 1:n
            if deg(v) == 1
                for u = 1:n
                    if Tadj(v, u) == 1
                        Tadj(v, u) = 0;
                        Tadj(u, v) = 0;
                    end
                end
                changed = 1;
            end
        end
    end
    tree = adj_to_edges(Tadj, n);
end

function c = count_cabinets(tree, nt, n)
    deg = zeros(1, n);
    for e = 1:size(tree, 1)
        deg(tree(e, 1)) = deg(tree(e, 1)) + 1;
        deg(tree(e, 2)) = deg(tree(e, 2)) + 1;
    end
    c = 0;
    for v = nt + 1:n
        if deg(v) > 0
            c = c + 1;
        end
    end
end

function cost = tree_cost(tree, nt, n, Emat, F)
    cost = F * count_cabinets(tree, nt, n);
    for e = 1:size(tree, 1)
        cost = cost + Emat(tree(e, 1), tree(e, 2));
    end
end

function tree = metric_mst(nt, n, W, nxt)
    % Prim on buildings under W (ties by smaller
    % i in tree, then smaller j outside), paths
    % expanded, cabinet leaves pruned.
    inT = zeros(1, nt);
    inT(1) = 1;
    Tadj = zeros(n, n);
    for r = 2:nt
        bi = 0;
        bj = 0;
        bd = 1e100;
        for i = 1:nt
            if inT(i) == 1
                for j = 1:nt
                    if inT(j) == 0 && W(i, j) < bd
                        bd = W(i, j);
                        bi = i;
                        bj = j;
                    end
                end
            end
        end
        Tadj = add_path(Tadj, nxt, bi, bj);
        inT(bj) = 1;
    end
    tree = prune(adj_to_edges(Tadj, n), nt, n);
end

function tree = allnode_mst(nt, n, edges, ecost)
    % Prim on all nodes under segment costs
    % alone (ties by smaller i, then smaller j),
    % cabinet leaves pruned.
    Emat = zeros(n, n);
    for e = 1:size(edges, 1)
        Emat(edges(e, 1), edges(e, 2)) = ecost(e);
        Emat(edges(e, 2), edges(e, 1)) = ecost(e);
    end
    inT = zeros(1, n);
    inT(1) = 1;
    Tadj = zeros(n, n);
    for r = 2:n
        bi = 0;
        bj = 0;
        bd = 1e100;
        for i = 1:n
            if inT(i) == 1
                for j = 1:n
                    if inT(j) == 0 && Emat(i, j) > 0 ...
                            && Emat(i, j) < bd
                        bd = Emat(i, j);
                        bi = i;
                        bj = j;
                    end
                end
            end
        end
        Tadj(bi, bj) = 1;
        Tadj(bj, bi) = 1;
        inT(bj) = 1;
    end
    tree = prune(adj_to_edges(Tadj, n), nt, n);
end

function tree = sph(nt, n, W, nxt)
    % Takahashi-Matsuyama from building 1: attach
    % the unconnected building with cheapest
    % W-path to any tree node (ties by smaller
    % building, then smaller tree node).
    inTree = zeros(1, n);
    inTree(1) = 1;
    done = zeros(1, nt);
    done(1) = 1;
    Tadj = zeros(n, n);
    for r = 2:nt
        bt = 0;
        bv = 0;
        bd = 1e100;
        for t = 1:nt
            if done(t) == 0
                for v = 1:n
                    if inTree(v) == 1 && W(t, v) < bd
                        bd = W(t, v);
                        bt = t;
                        bv = v;
                    end
                end
            end
        end
        Tadj = add_path(Tadj, nxt, bt, bv);
        cur = bt;
        inTree(cur) = 1;
        guard = 0;
        while cur ~= bv && guard < 1000
            cur = nxt(cur, bv);
            inTree(cur) = 1;
            guard = guard + 1;
        end
        done(bt) = 1;
    end
    tree = prune(adj_to_edges(Tadj, n), nt, n);
end

function print_tree(cost, tree, nt, n, Emat, F, ...
        optcost, isOpt)
    % Optimum block (isOpt = 1) prints the
    % segment / activation split and cabinets;
    % heuristic blocks print the gap instead.
    ncab = count_cabinets(tree, nt, n);
    fprintf('%.10g\n', cost);
    if isOpt == 1
        fprintf('%.10g\n', cost - F * ncab);
        fprintf('%.10g\n', F * ncab);
    else
        fprintf('%.10g\n', ...
            100 * (cost - optcost) / optcost);
    end
    fprintf('%.10g\n', size(tree, 1));
    fprintf('%.10g\n', ncab);
    for e = 1:size(tree, 1)
        fprintf('%.10g\n', tree(e, 1));
        fprintf('%.10g\n', tree(e, 2));
    end
    if isOpt == 1
        deg = zeros(1, n);
        for e = 1:size(tree, 1)
            deg(tree(e, 1)) = deg(tree(e, 1)) + 1;
            deg(tree(e, 2)) = deg(tree(e, 2)) + 1;
        end
        for v = nt + 1:n
            if deg(v) > 0
                fprintf('%.10g\n', v);
            end
        end
    end
end
