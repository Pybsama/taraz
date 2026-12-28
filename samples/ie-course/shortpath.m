% Shortest paths: which route should a
% delivery van take when the fastest
% road is a toll highway that sometimes
% is not fast at all -- Dijkstra,
% Floyd-Warshall, arc slacks and dual
% prices, the time-cost Pareto frontier
% and value of time, sensitivity and
% detours, scenario regret, deadline
% reliability, and where the apparatus
% breaks: greedy choice, a negative
% arc, a negative cycle, and departing
% later to arrive earlier.  The course
% set had transport, TSP, VRP, max flow
% and critical path, but no shortest-
% path workflow: no Dijkstra settling,
% no reduced-cost slack, no bicriteria
% frontier, no regret.  This is it.
%
% References: Dijkstra (1959),
% Numerische Mathematik 1, 269-271;
% Floyd (1962), CACM 5, 345; Bellman
% (1958) and Ford for negative arcs;
% Ahuja, Magnanti and Orlin, Network
% Flows, for slacks, duals and
% bicriteria paths; Bertsimas and
% Sim for the robust/regret view.
%
% Model (synthetic teaching values).
% A directed one-way network of 12
% nodes and 31 arcs from depot 1 to
% customer 12.  Each arc has a mean
% travel time (minutes), a toll cost,
% a standard deviation of travel time
% and a reliability (probability the
% arc is open).  The highway arcs
% 2->5 and 5->8 are fast on average
% and expensive, with sd 6 and 7
% minutes and reliability 0.94/0.93;
% the southern arcs through 4, 7, 10
% are slow, cheap and steady.  The
% van must arrive within a 52-minute
% deadline; the toll budget is 80.
% Four scenarios stress the network:
% normal; a highway incident (arcs
% 2->5 and 5->8 take 2.2x); a bridge
% restriction (every arc into 11
% takes 2.5x); southern congestion
% (every arc out of 4, 7, 10 takes
% 1.7x).  Because the teaching
% network is small, all 240 simple
% 1->12 paths are enumerated as an
% audit; Dijkstra is the scalable
% method, enumeration is what exposes
% what single-criterion Dijkstra
% hides.
%
% Headline.  Dijkstra's fastest route
% 1-2-5-8-11-12 takes 44 minutes,
% costs 111 in tolls, and -- its sd
% is 10.64 minutes -- meets the
% 52-minute deadline with probability
% only 0.774; its arc-reliability
% product is 0.806.  One minute
% slower, 1-3-6-8-11-12 (45 minutes)
% costs 76, meets the deadline with
% probability 0.880, and is the best
% route under the toll budget of 80.
% Two minutes slower, 1-3-6-9-12
% (46 minutes) costs 43 and meets
% the deadline with probability
% 0.971, the best of all 240 paths;
% it is also a minimax-regret route
% across the four scenarios, never
% worse than 2 minutes from the
% scenario optimum, while the fastest
% route regrets 21.8 minutes in the
% highway-incident scenario (66.8
% against an optimum of 45).  The
% cheapest and most reliable route
% 1-4-7-10-12 takes 51 minutes,
% costs 28, reliability 0.980, but
% meets the deadline with probability
% only 0.696: steady and slow is its
% own failure.  The time-cost Pareto
% frontier has 6 points -- (44,111),
% (45,76), (46,43), (48,37), (49,33),
% (51,28) -- but only 5 are supported:
% (48,37) is Pareto-optimal yet no
% value of time ever selects it, and
% (45,76) is selected only for a
% value of time between 33 and 35 per
% minute, a window 2 wide.  Every arc
% of the fastest route has exactly
% 1 minute of tolerance: raise any
% one arc by more than a minute and
% the 45-minute detour wins; losing
% node 8 outright costs 2 minutes
% (46).  Arc slacks (reduced costs)
% are 0 on the fastest route and at
% least 1 everywhere else: the
% Dijkstra distances are dual prices
% certifying optimality.
%
% The honest failures.  (1) Greedy
% nearest-neighbour driving -- always
% take the quickest next arc -- walks
% 1-2-3-5-6-8-9-10-11-12 in 54
% minutes at cost 113, 22.7% slower
% than optimal and dearer than the
% fastest route: local speed is not
% speed.  (2) A rebate arc breaks
% Dijkstra: on a 5-node network with
% arc 3->2 = -4, settled-set Dijkstra
% reports distances 0,2,5,4,7 while
% the truth (Bellman-Ford) is
% 0,1,5,3,6; add arc 5->3 = -8 and a
% cycle of total -7 makes the
% shortest walk unbounded -- money
% for looping -- which Bellman-Ford
% detects as a 7-minute improvement
% on the nth pass.  (3) Time-
% dependent travel breaks static
% advice: with a peak bump
% tt(d) = 44 + 18 exp(-((d-30)/12)^2)
% for departure d minutes after
% 07:00, departing at 35 arrives at
% 94.13 while departing at 45
% arrives at 92.77 -- waiting 10
% minutes arrives 1.36 minutes
% earlier, because the network is
% not FIFO; the best departure in
% [35,60] is about 43.0, arriving
% 92.57.  A static shortest-path
% answer is a statement about means,
% one criterion, and one moment;
% each qualifier has a price above.
%
% Printed stream, in order:
% parameters (n, m, source, sink,
% deadline, budget, simple paths);
% Dijkstra distances, predecessors
% (0 for source) and settle order;
% reverse distances to the sink and
% node slacks; fastest path length
% and its nodes; Floyd-Warshall
% reachable counts and mean out-
% distances per node, overall mean
% finite distance, unreachable pairs,
% largest finite distance; arc slacks
% in arc order; five quickest paths
% (time, cost, sd, reliability,
% P(deadline)); Pareto count and rows
% (time, cost, supported flag);
% value-of-time sweep rows (value,
% chosen time, chosen cost) for
% values 0,1,3,34,40; sensitivity of
% the five fastest-route arcs (arc
% time, tolerance, detour time,
% penalty); node-failure detours for
% its four intermediate nodes (node,
% detour, penalty); scenario rows
% (optimum, fastest-route time,
% cheapest-route time, minimax-route
% time) and minimax summary (max
% regret, time, cost); champions:
% most reliable, best deadline, least
% sd (metric, time, cost each);
% budget route (time, cost,
% P(deadline)) and cheapest route
% (time, cost); greedy route (time,
% cost, hops, gap, gap %); negative-
% arc network: Dijkstra distances,
% Bellman-Ford distances, cycle sum,
% negative-cycle flag, nth-pass
% improvement; time-dependent rows
% (departure, travel, arrival) for
% departures 0,15,30,35,45,60, then
% waiting saving, best departure in
% [35,60], its arrival; five flags.

U = [1, 1, 1, 2, 2, 2, 3, 3, 3, 3, 4, 4, ...
     5, 5, 5, 6, 6, 6, 6, 7, 7, 8, 8, 8, ...
     9, 9, 9, 10, 10, 10, 11];
V = [2, 3, 4, 3, 5, 6, 2, 5, 6, 7, 6, 7, ...
     6, 8, 9, 5, 8, 9, 10, 9, 10, 9, 11, 12, ...
     10, 11, 12, 9, 11, 12, 12];
AT = [8, 11, 15, 4, 9, 14, 5, 7, 10, 16, 8, 12, ...
      5, 10, 15, 6, 7, 11, 17, 8, 13, 4, 9, 18, ...
      5, 7, 14, 6, 6, 11, 8];
AC = [20, 12, 8, 9, 26, 15, 8, 18, 11, 9, 9, 7, ...
      10, 28, 14, 9, 16, 10, 8, 8, 6, 9, 22, 16, ...
      7, 12, 10, 6, 9, 7, 15];
ASD = [2.0, 1.5, 1.0, 1.0, 6.0, 2.5, 1.2, 3.0, ...
       1.8, 1.4, 1.2, 1.0, 1.5, 7.0, 2.2, 1.4, ...
       2.4, 1.6, 1.2, 1.1, 0.9, 1.0, 4.5, 2.0, ...
       0.8, 1.5, 1.4, 0.9, 1.0, 1.0, 2.0];
AREL = [0.99, 0.99, 0.995, 0.99, 0.94, 0.98, ...
        0.99, 0.97, 0.985, 0.99, 0.99, 0.995, ...
        0.985, 0.93, 0.98, 0.985, 0.975, 0.99, ...
        0.995, 0.99, 0.995, 0.99, 0.95, 0.98, ...
        0.995, 0.985, 0.99, 0.995, 0.99, 0.995, ...
        0.98];
n = 12;
m = 31;
src = 1;
sink = 12;
deadline = 52;
budget = 80;

% Adjacency matrices.
W = Inf * ones(n, n);
CM = zeros(n, n);
SM = zeros(n, n);
RM = ones(n, n);
for a = 1:m
    W(U(a), V(a)) = AT(a);
    CM(U(a), V(a)) = AC(a);
    SM(U(a), V(a)) = ASD(a);
    RM(U(a), V(a)) = AREL(a);
end

% Enumerate all simple paths (audit).
[P, nPaths] = dfs(src, [src, zeros(1, 11)], 1, ...
                  zeros(256, 12), 0, U, V, m, sink);

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
fprintf('%.10g\n', src);
fprintf('%.10g\n', sink);
fprintf('%.10g\n', deadline);
fprintf('%.10g\n', budget);
fprintf('%.10g\n', nPaths);

% Dijkstra from the source, and on the
% reversed network from the sink.
[dist, pred, order] = dijkstra(W, src, 0, 0, 0);
for k = 1:n
    fprintf('%.10g\n', dist(k));
end
for k = 1:n
    fprintf('%.10g\n', pred(k));
end
for k = 1:n
    fprintf('%.10g\n', order(k));
end
[rdist, rpred, rorder] = dijkstra(W', sink, 0, 0, 0);
for k = 1:n
    fprintf('%.10g\n', rdist(k));
end
for k = 1:n
    fprintf('%.10g\n', dist(k) + rdist(k) ...
            - dist(sink));
end

% Fastest path by predecessor chain.
best = dist(sink);
path = zeros(1, 12);
plen = 0;
cur = sink;
while cur ~= 0
    plen = plen + 1;
    path(plen) = cur;
    cur = pred(cur);
end
fprintf('%.10g\n', plen);
for k = plen:-1:1
    fprintf('%.10g\n', path(k));
end
bpath = zeros(1, plen);
for k = 1:plen
    bpath(k) = path(plen - k + 1);
end

% Floyd-Warshall all pairs.
F = W;
for i = 1:n
    F(i, i) = 0;
end
for k = 1:n
    for i = 1:n
        for j = 1:n
            if F(i, k) + F(k, j) < F(i, j)
                F(i, j) = F(i, k) + F(k, j);
            end
        end
    end
end
reach = zeros(1, n);
meanOut = zeros(1, n);
finSum = 0;
finCnt = 0;
unreach = 0;
maxFin = 0;
for i = 1:n
    s = 0;
    c = 0;
    for j = 1:n
        if F(i, j) < Inf
            reach(i) = reach(i) + 1;
            finSum = finSum + F(i, j);
            finCnt = finCnt + 1;
            if F(i, j) > maxFin
                maxFin = F(i, j);
            end
            if j ~= i
                s = s + F(i, j);
                c = c + 1;
            end
        else
            unreach = unreach + 1;
        end
    end
    if c > 0
        meanOut(i) = s / c;
    end
end
for k = 1:n
    fprintf('%.10g\n', reach(k));
end
for k = 1:n
    fprintf('%.10g\n', meanOut(k));
end
fprintf('%.10g\n', finSum / finCnt);
fprintf('%.10g\n', unreach);
fprintf('%.10g\n', maxFin);

% Arc slacks: dist(u) + w + rdist(v)
% minus the optimum; 0 on some
% fastest route, positive elsewhere.
minSlack = Inf;
for a = 1:m
    sl = dist(U(a)) + AT(a) + rdist(V(a)) - best;
    if sl < minSlack
        minSlack = sl;
    end
    fprintf('%.10g\n', sl);
end

% Scenario factor matrices.
F1 = ones(n, n);
F2 = ones(n, n);
F3 = ones(n, n);
F4 = ones(n, n);
for a = 1:m
    if (U(a) == 2 && V(a) == 5) ...
            || (U(a) == 5 && V(a) == 8)
        F2(U(a), V(a)) = 2.2;
    end
    if V(a) == 11
        F3(U(a), V(a)) = 2.5;
    end
    if U(a) == 4 || U(a) == 7 || U(a) == 10
        F4(U(a), V(a)) = 1.7;
    end
end

% Statistics of every enumerated path.
pTime = zeros(1, nPaths);
pCost = zeros(1, nPaths);
pSd = zeros(1, nPaths);
pRel = zeros(1, nPaths);
pP = zeros(1, nPaths);
pScen = zeros(nPaths, 4);
for p = 1:nPaths
    t = 0;
    c = 0;
    var = 0;
    rel = 1;
    s1 = 0;
    s2 = 0;
    s3 = 0;
    s4 = 0;
    for k = 1:11
        u = P(p, k);
        v = P(p, k + 1);
        if v ~= 0
            t = t + W(u, v);
            c = c + CM(u, v);
            var = var + SM(u, v) ^ 2;
            rel = rel * RM(u, v);
            s1 = s1 + W(u, v) * F1(u, v);
            s2 = s2 + W(u, v) * F2(u, v);
            s3 = s3 + W(u, v) * F3(u, v);
            s4 = s4 + W(u, v) * F4(u, v);
        end
    end
    pTime(p) = t;
    pCost(p) = c;
    pSd(p) = sqrt(var);
    pRel(p) = rel;
    pP(p) = normcdf((deadline - t) / sqrt(var));
    pScen(p, 1) = s1;
    pScen(p, 2) = s2;
    pScen(p, 3) = s3;
    pScen(p, 4) = s4;
end

% Five quickest paths (ties by cost).
key = pTime * 1000 + pCost;
[sortedKey, ord] = sort(key);
for r = 1:5
    p = ord(r);
    fprintf('%.10g\n', pTime(p));
    fprintf('%.10g\n', pCost(p));
    fprintf('%.10g\n', pSd(p));
    fprintf('%.10g\n', pRel(p));
    fprintf('%.10g\n', pP(p));
end
fastIdx = ord(1);

% Time-cost Pareto frontier and which
% points a value of time can select.
parT = zeros(1, 32);
parC = zeros(1, 32);
nPar = 0;
minCostSoFar = Inf;
for r = 1:nPaths
    p = ord(r);
    if pCost(p) < minCostSoFar
        nPar = nPar + 1;
        parT(nPar) = pTime(p);
        parC(nPar) = pCost(p);
        minCostSoFar = pCost(p);
    end
end
fprintf('%.10g\n', nPar);
for i = 1:nPar
    lo = 0;
    hi = Inf;
    for j = 1:nPar
        if parT(j) > parT(i)
            bound = (parC(i) - parC(j)) ...
                / (parT(j) - parT(i));
            if bound > lo
                lo = bound;
            end
        end
        if parT(j) < parT(i)
            bound = (parC(j) - parC(i)) ...
                / (parT(i) - parT(j));
            if bound < hi
                hi = bound;
            end
        end
    end
    supported = 0;
    if lo <= hi
        supported = 1;
    end
    fprintf('%.10g\n', parT(i));
    fprintf('%.10g\n', parC(i));
    fprintf('%.10g\n', supported);
end

% Value-of-time sweep: minimise
% value * time + cost over all paths
% (ties by quicker, then cheaper).
vots = [0, 1, 3, 34, 40];
for r = 1:5
    v = vots(r);
    bestKey = Inf;
    bestP = 1;
    for p = 1:nPaths
        gen = v * pTime(p) + pCost(p);
        kk = gen * 100000 + pTime(p) * 100 ...
            + pCost(p);
        if kk < bestKey
            bestKey = kk;
            bestP = p;
        end
    end
    fprintf('%.10g\n', v);
    fprintf('%.10g\n', pTime(bestP));
    fprintf('%.10g\n', pCost(bestP));
end

% Sensitivity: ban each arc of the
% fastest route; the detour time
% minus the optimum is the tolerance
% that arc can grow before the route
% changes.
for k = 1:plen - 1
    u = bpath(k);
    v = bpath(k + 1);
    [d2, pr2, or2] = dijkstra(W, src, u, v, 0);
    fprintf('%.10g\n', W(u, v));
    fprintf('%.10g\n', d2(sink) - best);
    fprintf('%.10g\n', d2(sink));
    fprintf('%.10g\n', d2(sink) - best);
end

% Node failures on the fastest route.
for k = 2:plen - 1
    node = bpath(k);
    [d2, pr2, or2] = dijkstra(W, src, 0, 0, node);
    fprintf('%.10g\n', node);
    fprintf('%.10g\n', d2(sink));
    fprintf('%.10g\n', d2(sink) - best);
end

% Scenarios: optimum, the fastest
% route, the cheapest route and the
% minimax-regret route in each.
cheapIdx = 1;
for p = 1:nPaths
    if pCost(p) < pCost(cheapIdx) ...
            || (pCost(p) == pCost(cheapIdx) ...
            && pTime(p) < pTime(cheapIdx))
        cheapIdx = p;
    end
end
scenOpt = zeros(1, 4);
for s = 1:4
    scenOpt(s) = min(pScen(:, s));
end
mmIdx = 1;
mmRegret = Inf;
mmKey = Inf;
for p = 1:nPaths
    reg = 0;
    for s = 1:4
        if pScen(p, s) - scenOpt(s) > reg
            reg = pScen(p, s) - scenOpt(s);
        end
    end
    kk = reg * 1000000 + pTime(p) * 1000 ...
        + pCost(p);
    if kk < mmKey
        mmKey = kk;
        mmIdx = p;
        mmRegret = reg;
    end
end
for s = 1:4
    fprintf('%.10g\n', scenOpt(s));
    fprintf('%.10g\n', pScen(fastIdx, s));
    fprintf('%.10g\n', pScen(cheapIdx, s));
    fprintf('%.10g\n', pScen(mmIdx, s));
end
fprintf('%.10g\n', mmRegret);
fprintf('%.10g\n', pTime(mmIdx));
fprintf('%.10g\n', pCost(mmIdx));

% Champions under other criteria
% (ties by quicker, then cheaper).
relIdx = 1;
deadIdx = 1;
sdIdx = 1;
for p = 1:nPaths
    if pRel(p) > pRel(relIdx)
        relIdx = p;
    end
    if pP(p) > pP(deadIdx)
        deadIdx = p;
    end
    if pSd(p) < pSd(sdIdx)
        sdIdx = p;
    end
end
fprintf('%.10g\n', pRel(relIdx));
fprintf('%.10g\n', pTime(relIdx));
fprintf('%.10g\n', pCost(relIdx));
fprintf('%.10g\n', pP(deadIdx));
fprintf('%.10g\n', pTime(deadIdx));
fprintf('%.10g\n', pCost(deadIdx));
fprintf('%.10g\n', pSd(sdIdx));
fprintf('%.10g\n', pTime(sdIdx));
fprintf('%.10g\n', pCost(sdIdx));

% Best route under the toll budget,
% and the cheapest route.
budIdx = 1;
budKey = Inf;
for p = 1:nPaths
    if pCost(p) <= budget
        kk = pTime(p) * 1000 + pCost(p);
        if kk < budKey
            budKey = kk;
            budIdx = p;
        end
    end
end
fprintf('%.10g\n', pTime(budIdx));
fprintf('%.10g\n', pCost(budIdx));
fprintf('%.10g\n', pP(budIdx));
fprintf('%.10g\n', pTime(cheapIdx));
fprintf('%.10g\n', pCost(cheapIdx));

% Greedy nearest-neighbour driving.
gTime = 0;
gCost = 0;
gHops = 0;
cur = src;
seen = zeros(1, n);
seen(src) = 1;
while cur ~= sink
    nxt = 0;
    nxtW = Inf;
    for a = 1:m
        if U(a) == cur && seen(V(a)) == 0 ...
                && AT(a) < nxtW
            nxtW = AT(a);
            nxt = V(a);
        end
    end
    gTime = gTime + W(cur, nxt);
    gCost = gCost + CM(cur, nxt);
    gHops = gHops + 1;
    seen(nxt) = 1;
    cur = nxt;
end
fprintf('%.10g\n', gTime);
fprintf('%.10g\n', gCost);
fprintf('%.10g\n', gHops);
fprintf('%.10g\n', gTime - best);
fprintf('%.10g\n', 100 * (gTime - best) / best);

% Negative rebate arc: Dijkstra
% settles node 2 too early and never
% revisits it; Bellman-Ford is right.
% Adding arc 5->3 = -8 closes a
% cycle of total -7.
NU = [1, 1, 3, 2, 3, 4, 2, 1];
NV = [2, 3, 2, 4, 4, 5, 5, 5];
NW = [2, 5, -4, 2, 6, 3, 9, 12];
WN = Inf * ones(5, 5);
for a = 1:8
    WN(NU(a), NV(a)) = NW(a);
end
[ndist, npred, norder] = dijkstra(WN, 1, 0, 0, 0);
for k = 1:5
    fprintf('%.10g\n', ndist(k));
end
[bdist, bimp] = bellmanFord(NU, NV, NW, 5, 1);
for k = 1:5
    fprintf('%.10g\n', bdist(k));
end
cycleSum = -4 + 2 + 3 - 8;
CU = [NU, 5];
CV = [NV, 3];
CW = [NW, -8];
[cdist, cimp] = bellmanFord(CU, CV, CW, 5, 1);
negFlag = 0;
if cimp > 0
    negFlag = 1;
end
fprintf('%.10g\n', cycleSum);
fprintf('%.10g\n', negFlag);
fprintf('%.10g\n', cimp);

% Time-dependent travel with a peak
% bump: departing later can arrive
% earlier (non-FIFO).
deps = [0, 15, 30, 35, 45, 60];
arr35 = 0;
arr45 = 0;
for r = 1:6
    d = deps(r);
    tt = 44 + 18 * exp(-((d - 30) / 12) ^ 2);
    fprintf('%.10g\n', d);
    fprintf('%.10g\n', tt);
    fprintf('%.10g\n', d + tt);
    if d == 35
        arr35 = d + tt;
    end
    if d == 45
        arr45 = d + tt;
    end
end
fprintf('%.10g\n', arr35 - arr45);
bestDep = 35;
bestArr = Inf;
d = 35;
while d <= 60
    tt = 44 + 18 * exp(-((d - 30) / 12) ^ 2);
    if d + tt < bestArr
        bestArr = d + tt;
        bestDep = d;
    end
    d = d + 0.25;
end
fprintf('%.10g\n', bestDep);
fprintf('%.10g\n', bestArr);

% Flags: Floyd row equals Dijkstra;
% dual feasibility (min arc slack
% >= 0); greedy worse than optimal;
% Dijkstra wrong on the negative
% network; waiting paradox present.
flag1 = 1;
for k = 1:n
    if F(src, k) ~= dist(k)
        flag1 = 0;
    end
end
fprintf('%.10g\n', flag1);
flag2 = 0;
if minSlack >= 0
    flag2 = 1;
end
fprintf('%.10g\n', flag2);
flag3 = 0;
if gTime > best
    flag3 = 1;
end
fprintf('%.10g\n', flag3);
flag4 = 0;
if ndist(5) ~= bdist(5)
    flag4 = 1;
end
fprintf('%.10g\n', flag4);
flag5 = 0;
if arr45 < arr35
    flag5 = 1;
end
fprintf('%.10g\n', flag5);

function [dist, pred, order] = ...
        dijkstra(W, src, banU, banV, banNode)
    nn = size(W, 1);
    dist = Inf * ones(1, nn);
    pred = zeros(1, nn);
    order = zeros(1, nn);
    settled = zeros(1, nn);
    dist(src) = 0;
    if banNode > 0
        settled(banNode) = 1;
    end
    nSettled = 0;
    for step = 1:nn
        u = 0;
        du = Inf;
        for i = 1:nn
            if settled(i) == 0 && dist(i) < du
                du = dist(i);
                u = i;
            end
        end
        if u == 0
            break;
        end
        settled(u) = 1;
        nSettled = nSettled + 1;
        order(nSettled) = u;
        for v = 1:nn
            if settled(v) == 0 && W(u, v) < Inf ...
                    && ~(u == banU && v == banV)
                if dist(u) + W(u, v) < dist(v)
                    dist(v) = dist(u) + W(u, v);
                    pred(v) = u;
                end
            end
        end
    end
end

function [dist, improvement] = ...
        bellmanFord(U, V, Wt, nn, src)
    dist = Inf * ones(1, nn);
    dist(src) = 0;
    mm = length(U);
    for pass = 1:nn - 1
        for a = 1:mm
            if dist(U(a)) + Wt(a) < dist(V(a))
                dist(V(a)) = dist(U(a)) + Wt(a);
            end
        end
    end
    improvement = 0;
    for a = 1:mm
        gain = dist(V(a)) - (dist(U(a)) + Wt(a));
        if gain > improvement
            improvement = gain;
        end
    end
end

function [P, cnt] = dfs(u, path, len, P, cnt, ...
                        U, V, m, sink)
    if u == sink
        cnt = cnt + 1;
        for k = 1:12
            P(cnt, k) = path(k);
        end
        return;
    end
    for a = 1:m
        if U(a) == u
            seen = 0;
            for k = 1:len
                if path(k) == V(a)
                    seen = 1;
                end
            end
            if seen == 0
                path(len + 1) = V(a);
                [P, cnt] = dfs(V(a), path, ...
                    len + 1, P, cnt, U, V, m, sink);
                path(len + 1) = 0;
            end
        end
    end
end
