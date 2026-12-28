% Dantzig-Wolfe decomposition for a block-angular
% production-planning LP: three plants can each make
% three products.  Plant k makes x(k,j) of product j
% at unit cost C(k,j), using Aall rows 2k-1 and 2k of
% its two resources, capacities Bcap(k,:).  The only
% coupling between plants is market demand:
%   min  sum_k C(k,:) x(k,:)'
%   s.t. sum_k x(k,j) >= d(j)      for every product j
%        A_k x(k,:)' <= Bcap(k,:)' for every plant k
%        x >= 0.
% Each plant block P_k = {x >= 0 : A_k x <= Bcap(k,:)'}
% is a small polytope; the coupling rows are few (3)
% and the blocks are many in spirit (3 here, hundreds
% in a real multi-plant firm).  Dantzig-Wolfe replaces
% each block by its extreme points: x(k,:) is a convex
% combination sum_p lambda(k,p) v(k,p) of extreme
% points v(k,p) of P_k, and the master problem
%   min  sum_{k,p} (C(k,:) v(k,p)') lambda(k,p)
%   s.t. sum_{k,p} v(k,p) lambda(k,p) >= d
%        sum_p lambda(k,p) = 1   for every plant k
%        lambda >= 0
% has only 3 + 3 rows but one column per extreme point
% of every block.  Column generation never lists them:
% it keeps a restricted master (RMP) over the columns
% generated so far, reads the demand prices pi >= 0 and
% convexity prices sigma(k) from the RMP duals, and
% prices each block separately.  A column (k, v) has
% reduced cost (C(k,:) - pi) v' - sigma(k), so plant k
% solves its own pricing problem
%   min (C(k,:) - pi) x' - sigma(k)  s.t. x in P_k,
% an LP over its own polytope only -- here by exact
% vertex enumeration (choose 3 active constraints of
% the 5), in practice by the plant's own solver.  The
% most negative reduced cost column enters the RMP;
% when every plant's pricing minimum is >= 0, pi and
% sigma are feasible for the dual of the FULL master,
% so the RMP value is the master optimum and no
% ungenerated column can improve it.  That final
% pricing check is the optimality certificate.
%
% Initialization and the penalty M.  The RMP starts
% from the zero column of each plant (produce nothing)
% plus artificial demand columns at penalty M = 30 per
% unmet unit, so it is always feasible and the trace
% shows the artificials being priced out as real
% columns arrive.  M is a modelling choice with teeth:
% it must exceed the true demand prices pi, or buying
% artificial demand stays attractive and the master
% optimum is distorted below the true LP bound.  The
% third scenario re-runs with M = 15 and shows exactly
% that failure (artificial demand survives, objective
% below the LP bound); the main run ends with zero
% artificials, which is checked, not assumed.
%
% Geoffrion's theorem, honestly.  Because each block
% is an LP polytope, the Dantzig-Wolfe master bound
% EQUALS the bound of the original LP relaxation --
% decomposition here buys structure (small master,
% plant-level subproblems, prices pi that coordinate
% the plants), not a stronger bound.  The script
% solves the undecomposed LP as well and prints the
% difference, which is zero to rounding.  The bound
% would only strengthen if the blocks carried
% integrality or other nonconvex structure, so that
% conv(P_k) cut off fractional points of P_k itself;
% with pure LP blocks it cannot, and claiming
% otherwise would be the classic decomposition sales
% pitch.  What the trace does show is the coordination
% price path: pi starts at the penalty cap and settles
% at the marginal cost of one more unit of each
% product, while sigma(k) is the value of plant k's
% convexity slot -- what the plant's whole production
% plan is worth at those prices.
%
% Naive comparisons.  Specialty greedy lets each plant
% make only its cheapest product, as much as demand
% and capacity allow: it is cheap and short, leaving
% demand unmet, and even after charging the penalty M
% per unmet unit it costs more than the optimum.
% Equal shares (every plant makes d/3 of every
% product) meet demand on paper and violate plant
% capacities.  Decentralization without prices either
% starves the market or breaks the plants; the master
% prices are what make the plants' separate optima add
% up to the firm's optimum.
%
% The RMP and the undecomposed LP are solved by a
% dictionary simplex implemented below (Bland's rule:
% smallest-index entering variable with negative
% reduced cost, smallest-index basic variable among
% minimum-ratio ties), so the whole trace is
% deterministic and the witness can replay it in exact
% rational arithmetic.
%
% What the trace shows.  Eight iterations generate 7
% columns beyond the three zero columns, out of 18
% extreme-point columns in all (6 per plant, 38.9
% percent generated); the RMP objective falls
% 2340 -> 1540 -> 779.2 -> 379.25 -> 356.333 ->
% 298.059 -> 263 -> 224.25 as artificial demand
% (78 -> 48 -> 18.4 -> 3 -> 1.958 -> 0) is priced
% out.  The demand prices settle at pi = [20, 16,
% 12.5] -- well above every unit production cost,
% because capacity, not unit cost, is what binds --
% with sigma = [-468, -325, -258.75], and the final
% pricing minimum is 0 at every plant, certifying the
% bound.  The optimum 224.25 (= 897/4) has plant plans
% [24.875, 2.25, 0], [0, 23.625, 2.75] and [3.125,
% 0.125, 21.25]: mostly specialty production, with
% exactly the off-specialty amounts the coupling
% prices call for.  Specialty greedy makes [26, 25,
% 23] for 173 and leaves [2, 1, 1] unmet; penalized at
% M it costs 293, 30.66 percent above the optimum.
% Equal shares violate capacities by 44/3 in total at
% a nominal cost of 452.  Scenarios: demand shifted to
% [26, 28, 26] gives 243.714 in 9 iterations with 8
% columns; plant 2 capacities cut to [42, 46] gives
% 276.25 in 8 iterations with 7 columns; penalty
% M = 15 gives a distorted 223.625 with 0.125
% artificial demand still standing, below the true
% bound 224.25, because 15 < pi(1) = 20.
%
% Printed, in order: K, J, R, M; C row by row; Aall
% row by row; Bcap row by row; d; extreme-point count
% of each plant block and their total; number of
% column-generation iterations; then per iteration:
% columns in the RMP, RMP objective, demand prices
% pi, convexity prices sigma, pricing reduced-cost
% minimum of each plant, the plant whose column was
% added (0 on the final, certifying iteration), the
% added flag, the added column vector, its cost, total
% artificial demand, and simplex pivots spent on that
% RMP solve; then the final column count, columns
% generated beyond the three zero columns, generated
% share of all extreme-point columns in percent, the
% lambda weights, each column's plant, each column
% vector row by row, each column's cost; the
% reconstructed production x(k,:) row by row, total
% production per product, demand surplus, resource
% usage and slack row by row, the Dantzig-Wolfe
% objective, production cost recomputed from x, final
% artificial demand per product, convexity sums per
% plant; the undecomposed LP objective, its x row by
% row, DW minus LP objective and its absolute value;
% final pi, final sigma, final minimum pricing
% reduced cost, and the master dual objective
% pi*d' + sum(sigma); specialty greedy: diagonal
% allocation, production, unmet demand, its cost, its
% penalized cost, and the penalized gap to the optimum
% absolute and in percent; equal shares: the share
% vector, resource usage and capacity violation row by
% row, total violation, nominal cost; three scenarios
% (demand shifted to [26 28 26]; plant 2 capacities
% cut to [42 46]; penalty M = 15), each: iterations,
% columns generated, DW objective, final artificial
% total, undecomposed LP objective at M = 30, and DW
% minus LP; then 9 flags: DW objective equals LP
% objective; final pricing minimum >= 0; final
% artificial total is zero; demand surplus nonnegative;
% resource slack nonnegative; convexity sums are 1;
% RMP objective nonincreasing over iterations;
% penalized greedy costs more than the optimum; the
% M = 15 scenario leaves artificial demand standing.
K = 3;
J = 3;
R = 2;
M = 30;
C = [2 7 9;
     8 3 6;
     9 6 2];
Aall = [2 1 3;
        1 3 2;
        3 2 1;
        2 1 3;
        1 3 2;
        3 1 2];
Bcap = [52 46;
        50 54;
        46 52];
d = [28 26 24];

vertCnt = zeros(1, K);
for k = 1:K
    [verts, nv] = block_vertices(k, Aall, Bcap);
    vertCnt(k) = nv;
end

[nIter, trCols, trObj, trPi, trSig, trRc, trBest, ...
    trAdded, trV, trCost, trArt, trPiv, nCols, ...
    colPlant, colV, colCost, lam, artFinal, piF, ...
    sigF, minRcF, dwObj] = dw_run(C, Aall, Bcap, d, M);
generated = nCols - K;
genShare = 100 * generated / sum(vertCnt);

xrec = zeros(K, J);
convSum = zeros(1, K);
for col = 1:nCols
    k = colPlant(col);
    xrec(k, :) = xrec(k, :) + lam(col) * colV(col, :);
    convSum(k) = convSum(k) + lam(col);
end
production = sum(xrec, 1);
surplus = production - d;
usage = zeros(K, R);
for k = 1:K
    Ak = Aall(2 * k - 1:2 * k, :);
    usage(k, :) = (Ak * xrec(k, :)')';
end
slack = Bcap - usage;
costFromX = sum(sum(C .* xrec));

[lpObj, lpX, lpArt] = full_lp(C, Aall, Bcap, d, M);
dualObj = piF * d' + sum(sigF);

% Specialty greedy: plant k makes only product k.
greedyAlloc = zeros(1, K);
for k = 1:K
    Ak = Aall(2 * k - 1:2 * k, :);
    greedyAlloc(k) = min(d(k), ...
        min(Bcap(k, :) ./ Ak(:, k)'));
end
greedyProd = greedyAlloc;
greedyUnmet = d - greedyProd;
greedyCost = sum(diag(C)' .* greedyAlloc);
greedyPen = greedyCost + M * sum(greedyUnmet);
greedyGap = greedyPen - dwObj;
greedyGapPct = 100 * greedyGap / dwObj;

% Equal shares: every plant makes d/3 of everything.
share = d / K;
shareUsage = zeros(K, R);
for k = 1:K
    Ak = Aall(2 * k - 1:2 * k, :);
    shareUsage(k, :) = (Ak * share')';
end
shareViol = max(shareUsage - Bcap, 0);
shareCost = sum(sum(C, 1) .* share);

% Scenarios.
scenD = [26 28 26;
         d;
         d];
scenB = [Bcap;
         52 46; 42 46; 46 52;
         Bcap];
scenM = [30; 30; 15];
scenIter = zeros(1, 3);
scenGen = zeros(1, 3);
scenObj = zeros(1, 3);
scenArt = zeros(1, 3);
scenLP = zeros(1, 3);
for s = 1:3
    Bs = scenB(3 * s - 2:3 * s, :);
    [si, sc1, so1, sp1, ss1, sr1, sb1, sa1, sv1, ...
        sco1, sar1, spv1, snc, scp, scv, scc, slam, ...
        sart, spi, ssig, sminrc, sobj] = ...
        dw_run(C, Aall, Bs, scenD(s, :), scenM(s));
    [slp, slpx, slpart] = full_lp(C, Aall, Bs, ...
        scenD(s, :), M);
    scenIter(s) = si;
    scenGen(s) = snc - K;
    scenObj(s) = sobj;
    scenArt(s) = sum(sart);
    scenLP(s) = slp;
end

pr([K J R M]);
for k = 1:K
    pr(C(k, :));
end
for i = 1:K * R
    pr(Aall(i, :));
end
for k = 1:K
    pr(Bcap(k, :));
end
pr(d);
pr(vertCnt);
pr(sum(vertCnt));
pr(nIter);
for it = 1:nIter
    pr(trCols(it));
    pr(trObj(it));
    pr(trPi(it, :));
    pr(trSig(it, :));
    pr(trRc(it, :));
    pr(trBest(it));
    pr(trAdded(it));
    pr(trV(it, :));
    pr(trCost(it));
    pr(trArt(it));
    pr(trPiv(it));
end
pr(nCols);
pr(generated);
pr(genShare);
pr(lam');
pr(colPlant);
for col = 1:nCols
    pr(colV(col, :));
end
pr(colCost);
for k = 1:K
    pr(xrec(k, :));
end
pr(production);
pr(surplus);
for k = 1:K
    pr(usage(k, :));
end
for k = 1:K
    pr(slack(k, :));
end
pr(dwObj);
pr(costFromX);
pr(artFinal');
pr(convSum);
pr(lpObj);
for k = 1:K
    pr(lpX(k, :));
end
pr(dwObj - lpObj);
pr(abs(dwObj - lpObj));
pr(piF);
pr(sigF);
pr(minRcF);
pr(dualObj);
pr(greedyAlloc);
pr(greedyProd);
pr(greedyUnmet);
pr(greedyCost);
pr(greedyPen);
pr(greedyGap);
pr(greedyGapPct);
pr(share);
for k = 1:K
    pr(shareUsage(k, :));
end
for k = 1:K
    pr(shareViol(k, :));
end
pr(sum(sum(shareViol)));
pr(shareCost);
for s = 1:3
    pr(scenIter(s));
    pr(scenGen(s));
    pr(scenObj(s));
    pr(scenArt(s));
    pr(scenLP(s));
    pr(scenObj(s) - scenLP(s));
end
pr(abs(dwObj - lpObj) < 1e-7);
pr(minRcF >= -1e-9);
pr(sum(artFinal) < 1e-9);
pr(all(surplus >= -1e-9));
pr(all(all(slack >= -1e-9)));
pr(max(abs(convSum - 1)) < 1e-9);
pr(all(diff(trObj(1:nIter)) <= 1e-9));
pr(greedyPen > dwObj);
pr(scenArt(3) > 1e-9);

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function [verts, nv] = block_vertices(k, Aall, Bcap)
    % Extreme points of P_k by choosing 3 active
    % constraints of the 5 (2 resources, 3 nonnegativity)
    % in lexicographic order, keeping feasible solutions,
    % deduplicated in first-seen order.
    Ak = Aall(2 * k - 1:2 * k, :);
    cons = [Ak; -eye(3)];
    rhs = [Bcap(k, :)'; zeros(3, 1)];
    verts = zeros(10, 3);
    nv = 0;
    for i1 = 1:5
        for i2 = i1 + 1:5
            for i3 = i2 + 1:5
                idx = [i1 i2 i3];
                Mx = cons(idx, :);
                if abs(det(Mx)) < 1e-12
                    continue;
                end
                x = Mx \ rhs(idx);
                if all(cons * x <= rhs + 1e-9)
                    x(abs(x) < 1e-12) = 0;
                    dup = 0;
                    for t = 1:nv
                        if max(abs(verts(t, :) - x')) ...
                                < 1e-9
                            dup = 1;
                        end
                    end
                    if dup == 0
                        nv = nv + 1;
                        verts(nv, :) = x';
                    end
                end
            end
        end
    end
    verts = verts(1:nv, :);
end

function [x, obj, y, nPiv] = simplex_min(c, Aeq, beq, ...
        basis)
    % min c'x s.t. Aeq x = beq, x >= 0, from a primal
    % feasible basis.  Bland's rule throughout.
    n = numel(c);
    m = numel(beq);
    nPiv = 0;
    while 1
        Binv = inv(Aeq(:, basis));
        xB = Binv * beq;
        y = Binv' * c(basis);
        rc = c - Aeq' * y;
        enter = 0;
        for j = 1:n
            if rc(j) < -1e-10 && ~any(basis == j)
                enter = j;
                break;
            end
        end
        if enter == 0
            break;
        end
        dcol = Binv * Aeq(:, enter);
        minRatio = inf;
        for i = 1:m
            if dcol(i) > 1e-12
                ratio = xB(i) / dcol(i);
                if ratio < minRatio
                    minRatio = ratio;
                end
            end
        end
        leave = 0;
        leaveVar = inf;
        for i = 1:m
            if dcol(i) > 1e-12 ...
                    && xB(i) / dcol(i) <= minRatio + 1e-10 ...
                    && basis(i) < leaveVar
                leaveVar = basis(i);
                leave = i;
            end
        end
        basis(leave) = enter;
        nPiv = nPiv + 1;
    end
    x = zeros(n, 1);
    x(basis) = xB;
    x(abs(x) < 1e-12) = 0;
    y(abs(y) < 1e-12) = 0;
    obj = c' * x;
end

function [nIter, trCols, trObj, trPi, trSig, trRc, ...
        trBest, trAdded, trV, trCost, trArt, trPiv, ...
        nCols, colPlant, colV, colCost, lam, artFinal, ...
        piF, sigF, minRcF, dwObj] = dw_run(C, Aall, ...
        Bcap, d, M)
    % Dantzig-Wolfe column generation.  Columns start as
    % the zero column of each plant; artificial demand
    % columns at penalty M keep the RMP feasible.
    K = 3;
    J = 3;
    maxIter = 30;
    maxCols = 40;
    colPlant = zeros(1, maxCols);
    colV = zeros(maxCols, J);
    colCost = zeros(1, maxCols);
    nCols = K;
    for k = 1:K
        colPlant(k) = k;
    end
    trCols = zeros(maxIter, 1);
    trObj = zeros(maxIter, 1);
    trPi = zeros(maxIter, J);
    trSig = zeros(maxIter, K);
    trRc = zeros(maxIter, K);
    trBest = zeros(maxIter, 1);
    trAdded = zeros(maxIter, 1);
    trV = zeros(maxIter, J);
    trCost = zeros(maxIter, 1);
    trArt = zeros(maxIter, 1);
    trPiv = zeros(maxIter, 1);
    lam = zeros(K, 1);
    artFinal = d';
    piF = zeros(1, J);
    sigF = zeros(1, K);
    minRcF = 0;
    dwObj = 0;
    nIter = 0;
    for it = 1:maxIter
        nVar = nCols + 2 * J;
        Aeq = zeros(J + K, nVar);
        cvec = zeros(nVar, 1);
        for col = 1:nCols
            Aeq(1:J, col) = colV(col, :)';
            Aeq(J + colPlant(col), col) = 1;
            cvec(col) = colCost(col);
        end
        for j = 1:J
            Aeq(j, nCols + j) = -1;
            Aeq(j, nCols + J + j) = 1;
            cvec(nCols + J + j) = M;
        end
        beq = [d'; ones(K, 1)];
        basis = [nCols + J + 1:nCols + 2 * J, 1:K];
        [x, obj, y, nPiv] = simplex_min(cvec, Aeq, beq, ...
            basis);
        pi = y(1:J)';
        sigma = y(J + 1:J + K)';
        lam = x(1:nCols);
        artFinal = x(nCols + J + 1:nCols + 2 * J);
        % Pricing: each plant minimizes its reduced cost
        % over its own extreme points.
        priceRc = zeros(1, K);
        priceV = zeros(K, J);
        for k = 1:K
            [verts, nv] = block_vertices(k, Aall, Bcap);
            best = inf;
            bestV = zeros(1, J);
            for t = 1:nv
                rcv = (C(k, :) - pi) * verts(t, :)' ...
                    - sigma(k);
                if rcv < best - 1e-10
                    best = rcv;
                    bestV = verts(t, :);
                end
            end
            priceRc(k) = best;
            priceV(k, :) = bestV;
        end
        [minRc, bestPlant] = min(priceRc);
        nIter = it;
        trCols(it) = nCols;
        trObj(it) = obj;
        trPi(it, :) = pi;
        trSig(it, :) = sigma;
        trRc(it, :) = priceRc;
        trArt(it) = sum(artFinal);
        trPiv(it) = nPiv;
        piF = pi;
        sigF = sigma;
        minRcF = minRc;
        dwObj = obj;
        if minRc < -1e-9
            trBest(it) = bestPlant;
            trAdded(it) = 1;
            trV(it, :) = priceV(bestPlant, :);
            trCost(it) = C(bestPlant, :) ...
                * priceV(bestPlant, :)';
            nCols = nCols + 1;
            colPlant(nCols) = bestPlant;
            colV(nCols, :) = priceV(bestPlant, :);
            colCost(nCols) = trCost(it);
        else
            trBest(it) = 0;
            trAdded(it) = 0;
            break;
        end
    end
    trCols = trCols(1:nIter);
    trObj = trObj(1:nIter);
    trPi = trPi(1:nIter, :);
    trSig = trSig(1:nIter, :);
    trRc = trRc(1:nIter, :);
    trBest = trBest(1:nIter);
    trAdded = trAdded(1:nIter);
    trV = trV(1:nIter, :);
    trCost = trCost(1:nIter);
    trArt = trArt(1:nIter);
    trPiv = trPiv(1:nIter);
    colPlant = colPlant(1:nCols);
    colV = colV(1:nCols, :);
    colCost = colCost(1:nCols);
end

function [obj, xmat, artTot] = full_lp(C, Aall, Bcap, ...
        d, M)
    % Undecomposed LP: x (9), demand surplus (3), block
    % slack (6), artificial demand (3) at penalty M.
    K = 3;
    J = 3;
    R = 2;
    nVar = K * J + J + K * R + J;
    Aeq = zeros(J + K * R, nVar);
    cvec = zeros(nVar, 1);
    for k = 1:K
        for j = 1:J
            idx = (k - 1) * J + j;
            Aeq(j, idx) = 1;
            cvec(idx) = C(k, j);
        end
        Ak = Aall(2 * k - 1:2 * k, :);
        for i = 1:R
            row = J + (k - 1) * R + i;
            Aeq(row, (k - 1) * J + 1:k * J) = Ak(i, :);
            Aeq(row, K * J + J + (k - 1) * R + i) = 1;
        end
    end
    for j = 1:J
        Aeq(j, K * J + j) = -1;
        Aeq(j, K * J + J + K * R + j) = 1;
        cvec(K * J + J + K * R + j) = M;
    end
    beq = [d'; reshape(Bcap', K * R, 1)];
    basis = [K * J + J + K * R + 1:nVar, ...
        K * J + J + 1:K * J + J + K * R];
    [x, obj, y, nPiv] = simplex_min(cvec, Aeq, beq, ...
        basis);
    xmat = zeros(K, J);
    for k = 1:K
        xmat(k, :) = x((k - 1) * J + 1:k * J)';
    end
    artTot = sum(x(K * J + J + K * R + 1:nVar));
end
