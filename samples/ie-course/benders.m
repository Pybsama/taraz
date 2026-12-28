% Benders decomposition for plant opening and
% distribution: which plants to open is a small set of
% yes/no decisions, but the shipments that follow are
% a linear program -- how does one search the yes/no
% decisions without solving the shipment LP for every
% combination, and prove that the combination finally
% chosen is optimal?
%
% Five candidate plants can serve eight customers.
% Opening plant i costs fixed(i) and gives capacity
% cap(i); customer j demands d(j) units; shipping one
% unit from i to j costs C(i, j).  With y(i) = 1 if
% plant i opens and x(i, j) the units shipped,
%   min  sum_i fixed(i) y(i) + sum_ij C(i,j) x(i,j)
%   s.t. sum_i x(i,j) >= d(j)        for every j,
%        sum_j x(i,j) <= cap(i) y(i) for every i,
%        y binary, x >= 0.
% The instance is synthetic, constructed for teaching:
% total demand is 338, total capacity 634, and only
% 15 of the 32 open/closed combinations have enough
% capacity to be feasible at all.  Enumeration is
% therefore possible here and is used below only as a
% check; Benders decomposition is run exactly as it
% would be when the plant set is far too large to
% enumerate.
%
% The decomposition.  Fix y.  The shipment problem is
% an LP (the subproblem); its dual, with alpha(j) >= 0
% pricing customer j's demand row and beta(i) >= 0
% pricing plant i's capacity row, is
%   max  sum_j d(j) alpha(j)
%          - sum_i cap(i) y(i) beta(i)
%   s.t. alpha(j) - beta(i) <= C(i, j)  for all i, j,
%        alpha, beta >= 0.
% The dual feasible region does not depend on y; only
% its objective does.  So for the optimal dual pair
% (alpha, beta) found at one trial y, the shipment
% cost at ANY y' is at least
%   sum_j d(j) alpha(j) - sum_i cap(i) beta(i) y'(i),
% a linear underestimator of the true shipment cost
% as a function of y'.  The master problem collects
% these underestimators (Benders optimality cuts) in
% a variable eta standing for shipment cost:
%   min  sum_i fixed(i) y(i) + eta
%   s.t. eta >= sum_j d(j) alpha(j)
%                 - sum_i cap(i) beta(i) y(i)
%                 for every cut generated so far,
%        eta >= 0, y binary.
% Its optimum is a lower bound (LB) on the true
% optimum, because eta underestimates shipment cost
% everywhere.  Solving the subproblem at the master's
% y gives a feasible plan, hence an upper bound (UB).
% If the master's y has too little total capacity the
% subproblem is infeasible; because every plant can
% serve every customer that happens exactly when
% sum_i cap(i) y(i) < sum_j d(j), and the Benders
% feasibility cut from the dual extreme ray
% alpha = beta = (1,...,1) is precisely
%   sum_i cap(i) y(i) >= sum_j d(j).
% Each iteration adds one cut; the loop stops when
% UB - LB is zero, which certifies optimality: no
% unexamined combination can beat the incumbent.
%
% What the trace shows, honestly.  The master first
% opens nothing (LB 0), is taught capacity by the
% feasibility cut, then proposes five different plant
% sets in five iterations while eta underestimates
% the true shipment cost at every one of them (by
% 2020, 1089, 375, 355 and 112).  The optimum
% y = [1 1 1 0 0], total 4335 (fixed 2700, shipment
% 1635), is found as an incumbent at iteration 6
% with LB still 4223; one more cut is spent proving
% it, and iteration 7 returns the same y with
% LB = UB = 4335.  Six distinct y of 32 are ever
% proposed.  A greedy drop heuristic (start with all
% plants open, repeatedly close the plant whose
% closure saves most while staying feasible) also
% reaches 4335 here -- Benders' contribution is the
% certificate, not a better answer than the heuristic
% on this instance.  The LP relaxation of the full
% model (y continuous) bounds the optimum only at
% 3953.89, 8.79 percent below it, and opens plant 2
% at 0.417 and plant 4 at 0.103: fractional plants
% are exactly what the master problem's binary y and
% the cuts exist to price correctly.  The runner-up
% plant set costs 4396, only 61 (1.41 percent) more,
% so the decision is genuinely close; demand 15
% percent higher flips the optimum to [1 0 1 1 0],
% the very set the master proposed first, and losing
% plant 3 raises the optimum to 4454.
%
% Printed values, in order: n plants, m customers;
% fixed; cap; d; total demand; total capacity; C row
% by row; number of Benders iterations; then per
% iteration: y, eta, LB, total capacity opened,
% shipment cost (-1 on the infeasible iteration),
% total cost of that y (-1 likewise), best UB so far
% (-1 before the first incumbent), gap UB - LB
% (-1 likewise), eta underestimation shipment - eta
% (-1 likewise), alpha (zeros on the infeasible
% iteration), beta (zeros likewise), cut constant
% sum_j d(j) alpha(j), cut coefficients cap.*beta,
% and the cut added: 1 feasibility, 2 optimality,
% 0 none (final, certifying iteration).  Final
% block: counts of feasibility and optimality cuts;
% distinct y proposed; incumbent y; its fixed cost;
% its shipment cost; its total; shipment matrix X
% row by row; plant loads; load/capacity ratios;
% final alpha; final beta.  Enumeration block:
% combinations 2^n; feasible combinations; best
% total; best y; its shipment cost; second-best
% total; second-best y; worst feasible total; its y;
% all-open total; all-open shipment cost.  LP
% relaxation block: bound; y; fixed part; shipment
% part; gap to optimum; gap as percent of optimum.
% Greedy block: starting all-open total; number of
% closures; then per closure the plant closed and
% the total after closing; final y; final total;
% excess over optimum.  Scenario blocks, each:
% feasible combinations, best total, best y, its
% shipment cost, second-best total -- for demand
% scaled by 1.15 and rounded up, for plant 3
% unavailable, and for fixed costs scaled by 1.3.
% Then 8 flags.
n = 5;
m = 8;
fixed = [750 1000 950 850 1050];
cap = [107 115 169 136 107];
d = [57 55 27 56 48 37 33 25];
C = [10 7 9 5 10 6 3 6;
     6 9 10 11 4 7 7 8;
     8 10 5 8 9 3 4 2;
     11 13 5 7 13 6 6 5;
     7 9 12 13 3 9 9 10];
totalD = sum(d);

% Dual subproblem constraint matrix, built once:
% rows (i, j), i outer, alpha(j) - beta(i) <= C(i, j).
Adual = zeros(n * m, m + n);
for i = 1:n
    for j = 1:m
        Adual((i - 1) * m + j, j) = 1;
        Adual((i - 1) * m + j, m + i) = -1;
    end
end
bdual = reshape(C', n * m, 1);

% Benders loop.  Trace rows are accumulated and
% printed after the loop, when the count is known.
maxIter = 30;
traceY = zeros(maxIter, n);
traceEta = zeros(maxIter, 1);
traceLB = zeros(maxIter, 1);
traceCap = zeros(maxIter, 1);
traceShip = -ones(maxIter, 1);
traceTot = -ones(maxIter, 1);
traceUB = -ones(maxIter, 1);
traceAlpha = zeros(maxIter, m);
traceBeta = zeros(maxIter, n);
traceConst = zeros(maxIter, 1);
traceCoeff = zeros(maxIter, n);
traceCut = zeros(maxIter, 1);
Amaster = [];
bmaster = [];
UB = inf;
bestY = zeros(1, n);
nIter = 0;
for it = 1:maxIter
    [sol, LB] = intlinprog([fixed'; 1], 1:n, ...
        Amaster, bmaster, [], [], zeros(n + 1, 1), ...
        [ones(n, 1); inf]);
    y = round(sol(1:n))';
    eta = sol(n + 1);
    nIter = it;
    traceY(it, :) = y;
    traceEta(it) = eta;
    traceLB(it) = LB;
    traceCap(it) = cap * y';
    if cap * y' < totalD - 1e-9
        % Infeasible subproblem: feasibility cut
        % -cap*y <= -totalD.
        Amaster = [Amaster; [-cap, 0]];
        bmaster = [bmaster; -totalD];
        traceCut(it) = 1;
        if UB < inf
            traceUB(it) = UB;
        end
        continue;
    end
    % Dual subproblem at this y: variables
    % [alpha; beta], minimise -d*alpha
    % + sum_i cap(i) y(i) beta(i).
    [dual, negShip] = linprog([-d'; (cap .* y)'], ...
        Adual, bdual, [], [], zeros(m + n, 1), []);
    alpha = dual(1:m)';
    beta = dual(m + 1:m + n)';
    ship = -negShip;
    tot = fixed * y' + ship;
    if tot < UB
        UB = tot;
        bestY = y;
    end
    traceShip(it) = ship;
    traceTot(it) = tot;
    traceUB(it) = UB;
    traceAlpha(it, :) = alpha;
    traceBeta(it, :) = beta;
    traceConst(it) = d * alpha';
    traceCoeff(it, :) = cap .* beta;
    if UB - LB <= 1e-9
        traceCut(it) = 0;
        break;
    end
    % Optimality cut: -sum_i cap(i) beta(i) y(i)
    % - eta <= -sum_j d(j) alpha(j).
    Amaster = [Amaster; [-(cap .* beta), -1]];
    bmaster = [bmaster; -(d * alpha')];
    traceCut(it) = 2;
end
nFeas = sum(traceCut(1:nIter) == 1);
nOpt = sum(traceCut(1:nIter) == 2);
distinctY = 0;
for it = 1:nIter
    seen = 0;
    for jt = 1:it - 1
        if all(traceY(it, :) == traceY(jt, :))
            seen = 1;
        end
    end
    if seen == 0
        distinctY = distinctY + 1;
    end
end

% Final incumbent shipments (primal subproblem).
[shipOpt, X] = ship_cost(bestY, C, d, cap, n, m);
loads = sum(X, 2)';

% Enumeration of all 2^n combinations (check only),
% the three scenarios, by the same helper.
[enumBest, enumY, enumShip, enumFeas, enumSecond, ...
    enumSecondY, enumWorst, enumWorstY] = ...
    enum_best(fixed, d, cap, C, n, m, 0);
[allShip, Xall] = ship_cost(ones(1, n), C, d, cap, n, m);
allTotal = sum(fixed) + allShip;
dUp = ceil(1.15 * d);
[sc1Best, sc1Y, sc1Ship, sc1Feas, sc1Second] = ...
    enum_best(fixed, dUp, cap, C, n, m, 0);
[sc2Best, sc2Y, sc2Ship, sc2Feas, sc2Second] = ...
    enum_best(fixed, d, cap, C, n, m, 3);
[sc3Best, sc3Y, sc3Ship, sc3Feas, sc3Second] = ...
    enum_best(1.3 * fixed, d, cap, C, n, m, 0);

% LP relaxation of the full model: variables
% [x row-major; y], demand rows, then coupling rows
% sum_j x(i,j) - cap(i) y(i) <= 0.
Alp = zeros(m + n, n * m + n);
for j = 1:m
    for i = 1:n
        Alp(j, (i - 1) * m + j) = -1;
    end
end
for i = 1:n
    Alp(m + i, (i - 1) * m + 1:i * m) = 1;
    Alp(m + i, n * m + i) = -cap(i);
end
[lpSol, lpBound] = linprog( ...
    [reshape(C', n * m, 1); fixed'], Alp, ...
    [-d'; zeros(n, 1)], [], [], zeros(n * m + n, 1), ...
    [inf * ones(n * m, 1); ones(n, 1)]);
yLP = lpSol(n * m + 1:n * m + n)';
shipLP = reshape(C', n * m, 1)' * lpSol(1:n * m);
fixedLP = fixed * yLP';

% Greedy drop heuristic from all-open.
gY = ones(1, n);
gTot = allTotal;
gClosed = zeros(1, n);
gAfter = zeros(1, n);
gSteps = 0;
while 1
    bestClose = 0;
    bestCloseTot = gTot;
    for i = 1:n
        if gY(i) == 1
            yTry = gY;
            yTry(i) = 0;
            if cap * yTry' >= totalD
                [sTry, Xtry] = ship_cost(yTry, C, d, ...
                    cap, n, m);
                tTry = fixed * yTry' + sTry;
                if tTry < bestCloseTot - 1e-9
                    bestCloseTot = tTry;
                    bestClose = i;
                end
            end
        end
    end
    if bestClose == 0
        break;
    end
    gY(bestClose) = 0;
    gTot = bestCloseTot;
    gSteps = gSteps + 1;
    gClosed(gSteps) = bestClose;
    gAfter(gSteps) = gTot;
end

pr([n m]);
pr(fixed);
pr(cap);
pr(d);
pr(totalD);
pr(sum(cap));
for i = 1:n
    pr(C(i, :));
end
pr(nIter);
for it = 1:nIter
    pr(traceY(it, :));
    pr(traceEta(it));
    pr(traceLB(it));
    pr(traceCap(it));
    pr(traceShip(it));
    pr(traceTot(it));
    pr(traceUB(it));
    if traceUB(it) < 0
        pr(-1);
        pr(-1);
    else
        pr(traceUB(it) - traceLB(it));
        pr(traceShip(it) - traceEta(it));
    end
    pr(traceAlpha(it, :));
    pr(traceBeta(it, :));
    pr(traceConst(it));
    pr(traceCoeff(it, :));
    pr(traceCut(it));
end
pr(nFeas);
pr(nOpt);
pr(distinctY);
pr(bestY);
pr(fixed * bestY');
pr(shipOpt);
pr(UB);
for i = 1:n
    pr(X(i, :));
end
pr(loads);
pr(loads ./ cap);
pr(traceAlpha(nIter, :));
pr(traceBeta(nIter, :));

pr(2^n);
pr(enumFeas);
pr(enumBest);
pr(enumY);
pr(enumShip);
pr(enumSecond);
pr(enumSecondY);
pr(enumWorst);
pr(enumWorstY);
pr(allTotal);
pr(allShip);

pr(lpBound);
pr(yLP);
pr(fixedLP);
pr(shipLP);
pr(UB - lpBound);
pr(100 * (UB - lpBound) / UB);

pr(allTotal);
pr(gSteps);
for k = 1:gSteps
    pr(gClosed(k));
    pr(gAfter(k));
end
pr(gY);
pr(gTot);
pr(gTot - UB);

pr(sc1Feas);
pr(sc1Best);
pr(sc1Y);
pr(sc1Ship);
pr(sc1Second);
pr(sc2Feas);
pr(sc2Best);
pr(sc2Y);
pr(sc2Ship);
pr(sc2Second);
pr(sc3Feas);
pr(sc3Best);
pr(sc3Y);
pr(sc3Ship);
pr(sc3Second);

% Flags.
pr(double(nIter == 7 && nFeas == 1 && nOpt == 5 ...
    && traceCut(nIter) == 0));
pr(double(abs(traceLB(nIter) - UB) < 1e-9 ...
    && abs(UB - 4335) < 1e-9 ...
    && all(bestY == [1 1 1 0 0])));
pr(double(all(diff(traceLB(1:nIter)) >= -1e-9) ...
    && distinctY == 6));
pr(double(abs(enumBest - UB) < 1e-9 && enumFeas == 15 ...
    && abs(enumSecond - 4396) < 1e-9));
pr(double(abs(gTot - UB) < 1e-9 && gSteps == 2));
pr(double(lpBound < UB - 300 ...
    && sum(yLP > 1e-9 & yLP < 1 - 1e-9) == 2));
pr(double(all(sc1Y == [1 0 1 1 0]) ...
    && all(sc2Y == [1 1 0 1 0]) ...
    && all(sc3Y == bestY)));
pr(double(all(loads <= cap .* bestY + 1e-9) ...
    && all(sum(X, 1) >= d - 1e-9) ...
    && abs(loads(1) - cap(1)) < 1e-9));

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function [cost, X] = ship_cost(y, C, d, cap, n, m)
    % Primal shipment LP at fixed y: variables x
    % row-major, demand rows then capacity rows.
    A = zeros(m + n, n * m);
    for j = 1:m
        for i = 1:n
            A(j, (i - 1) * m + j) = -1;
        end
    end
    for i = 1:n
        A(m + i, (i - 1) * m + 1:i * m) = 1;
    end
    [x, cost] = linprog(reshape(C', n * m, 1), A, ...
        [-d'; (cap .* y)'], [], [], zeros(n * m, 1), []);
    X = zeros(n, m);
    for i = 1:n
        X(i, :) = x((i - 1) * m + 1:i * m)';
    end
end

function [best, bestY, bestShip, feas, second, ...
        secondY, worst, worstY] = ...
        enum_best(fixed, d, cap, C, n, m, ban)
    % Every open/closed combination (optionally with
    % plant ban forced closed); infeasible ones
    % (capacity below demand) are skipped, the rest
    % priced by the shipment LP.  Check/scenario use
    % only -- Benders itself never enumerates.
    best = inf;
    second = inf;
    worst = -inf;
    bestY = zeros(1, n);
    secondY = zeros(1, n);
    worstY = zeros(1, n);
    bestShip = 0;
    feas = 0;
    for mask = 0:2^n - 1
        y = zeros(1, n);
        for i = 1:n
            y(i) = mod(floor(mask / 2^(i - 1)), 2);
        end
        if ban > 0 && y(ban) == 1
            continue;
        end
        if cap * y' < sum(d) - 1e-9
            continue;
        end
        feas = feas + 1;
        [ship, X] = ship_cost(y, C, d, cap, n, m);
        tot = fixed * y' + ship;
        if tot < best
            second = best;
            secondY = bestY;
            best = tot;
            bestY = y;
            bestShip = ship;
        elseif tot < second
            second = tot;
            secondY = y;
        end
        if tot > worst
            worst = tot;
            worstY = y;
        end
    end
end
