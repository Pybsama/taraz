% Lagrangian relaxation and subgradient optimisation
% for the generalised assignment problem (GAP): four
% machines, twelve jobs, every job must go to exactly
% one machine, machine i has capacity b(i), job j on
% machine i costs C(i, j) and consumes A(i, j) of the
% capacity.  Minimise total cost.  Machine 4 is the
% cheapest for every single job, so the unconstrained
% answer loads it with 127 units against a capacity
% of 49 -- the whole difficulty is the four capacity
% rows, and those are exactly the rows Lagrangian
% relaxation removes.
%
% The relaxation.  Price capacity on machine i at
% lambda(i) >= 0 per unit and move the capacity rows
% into the objective:
%   L(lambda) = min_x sum_ij C(i,j) x(i,j)
%               + sum_i lambda(i)
%                   (sum_j A(i,j) x(i,j) - b(i))
%   s.t. sum_i x(i,j) = 1 for every job j, x binary.
% What remains separates by job: job j goes to the
% machine minimising the reduced cost
% C(i,j) + lambda(i) A(i,j), ties to the smallest i.
% For every lambda >= 0, L(lambda) is a lower bound
% on the true optimum (any feasible assignment pays
% the penalty term <= 0, so the relaxed minimum can
% only be smaller).  The Lagrangian dual maximises
% L(lambda); L is concave and piecewise linear, a
% subgradient at lambda is g(i) = load(i) - b(i) of
% the relaxed assignment, and the Held-Wolfe-Crowder
% subgradient method steps
%   lambda <- max(0, lambda + step * g),
%   step = pi * (UB - L(lambda)) / ||g||^2,
% with pi starting at 2 and halving after 15
% iterations without a new best bound.  80 iterations
% are run.  Each iteration's relaxed assignment is
% also repaired into a feasible one -- repeatedly
% move the job off an overloaded machine whose move
% to a machine with room has the smallest cost
% increase per unit of capacity freed (ties: smaller
% cost increase, then smaller job, then smaller
% target machine) -- giving an upper bound UB.  The
% certified gap (UB - best LB) / UB then bounds how
% far the best feasible assignment found can be from
% optimal, with no enumeration and no solver.
%
% What the trace shows, honestly.  At lambda = 0 the
% bound is 324 and repair already gives UB 358.  The
% bound climbs fast (352.18 by iteration 11) and
% then crawls: the best bound 352.394 is reached at
% iteration 53, pi halves once (iteration 69), and
% the last 27 iterations buy nothing.  UB 355 is
% found at iteration 2 and never improves; the
% certified gap is 0.734 percent, so the assignment
% is provably within 2.61 of optimal.  An exact
% integer program (check only) confirms 355 IS the
% optimum -- the heuristic found it, the relaxation
% alone cannot prove it.  Only machines 2 and 4 ever
% carry a positive price (best lambda about
% [0, 0.143, 0, 0.587]): machines 1 and 3 have slack
% at the optimum, so their capacity is worthless at
% the margin, exactly as complementary slackness
% says.  The LP relaxation of the full model bounds
% the optimum at 352.405, only 0.010 above the best
% Lagrangian bound found: that is no accident --
% because the assignment polytope kept in the
% subproblem is integral, the Lagrangian dual optimum
% equals the LP bound (Geoffrion), so subgradient
% iterations can approach 352.405 but never pass it,
% and the remaining 2.595 to the integer optimum is
% integrality gap no pricing of capacity can close.
%
% Scenarios (same 80 iterations, then exact check):
% ten extra units on machine 4 drop the optimum
% 355 -> 348 (lambda(4) ~ 0.587 prices those units
% at about 5.9; the true saving is 7, the price is a
% local estimate, not a promise); capacities cut to
% 90 percent raise it to 361; losing machine 4
% entirely raises it to 424; capacities raised to
% 120 percent lower it only to 352 and there the
% repair heuristic misses the optimum by 1 (UB 353)
% while still certifying a gap under 1.5 percent.
% The instance is synthetic, constructed for
% teaching; enumeration (4^12) is not used anywhere.
%
% Printed values, in order: m, n; C row by row;
% A row by row; b; total capacity; cheapest-machine
% load per machine (lambda = 0 assignment); its cost;
% number of iterations; then per iteration: lambda,
% L(lambda), loads, subgradient g = loads - b,
% best LB so far, repaired cost this iteration
% (-1 if repair failed), UB so far, pi, step size.
% Final block: best LB; best lambda; iteration of
% best LB; UB; last iteration UB improved; best
% assignment (machine per job); its loads; its cost
% per machine; certified gap UB - best LB; certified
% gap percent of UB.  Exact block: optimum;
% assignment; its loads.  LP block: bound; X row by
% row; LP loads; fractional entries count; optimum
% minus LP bound; LP bound minus best LB.  Scenario
% blocks, each: b; best LB; UB; best assignment;
% exact optimum; exact assignment; certified gap
% percent -- for b(4) + 10, floor(0.9 b), b(4) = 0,
% floor(1.2 b).  Then 8 flags.
m = 4;
n = 12;
C = [31 16 50 57 31 39 22 55 51 30 46 25;
     23 17 45 49 28 37 25 50 48 34 41 25;
     32 19 50 55 30 42 24 52 51 36 50 23;
     23 10 35 40 23 32 19 34 30 25 34 19];
A = [11 7 15 15 4 6 6 6 10 8 9 6;
     15 12 11 5 5 14 7 14 13 4 9 10;
     9 5 12 7 8 9 7 9 14 9 12 15;
     6 7 10 6 12 12 12 15 9 15 15 14];
b = [43 39 48 49];
nIter = 80;

[bestLB, UB, bestAssign, bestLam, bestIter, ...
    lastImprove, tLam, tL, tLoads, tG, tBestLB, ...
    tRep, tUB, tPi, tStep] = ...
    lagrangian_run(C, A, b, m, n, nIter);
bestLoads = assign_loads(bestAssign, A, m, n);
bestCostPer = zeros(1, m);
for j = 1:n
    bestCostPer(bestAssign(j)) = ...
        bestCostPer(bestAssign(j)) + C(bestAssign(j), j);
end

[opt, optAssign] = exact_gap(C, A, b, m, n);
optLoads = assign_loads(optAssign, A, m, n);
[lpBound, Xlp] = lp_gap(C, A, b, m, n);
lpLoads = sum(A .* Xlp, 2)';
nFrac = sum(sum(Xlp > 1e-9 & Xlp < 1 - 1e-9));

scenB = [b + [0 0 0 10]; floor(0.9 * b); ...
    [b(1) b(2) b(3) 0]; floor(1.2 * b)];
scenLB = zeros(1, 4);
scenUB = zeros(1, 4);
scenAssign = zeros(4, n);
scenOpt = zeros(1, 4);
scenOptAssign = zeros(4, n);
for s = 1:4
    [sLB, sUB, sAssign] = lagrangian_run( ...
        C, A, scenB(s, :), m, n, nIter);
    scenLB(s) = sLB;
    scenUB(s) = sUB;
    scenAssign(s, :) = sAssign;
    [sOpt, sOptAssign] = exact_gap( ...
        C, A, scenB(s, :), m, n);
    scenOpt(s) = sOpt;
    scenOptAssign(s, :) = sOptAssign;
end

pr([m n]);
for i = 1:m
    pr(C(i, :));
end
for i = 1:m
    pr(A(i, :));
end
pr(b);
pr(sum(b));
pr(tLoads(1, :));
pr(tL(1));
pr(nIter);
for it = 1:nIter
    pr(tLam(it, :));
    pr(tL(it));
    pr(tLoads(it, :));
    pr(tG(it, :));
    pr(tBestLB(it));
    pr(tRep(it));
    pr(tUB(it));
    pr(tPi(it));
    pr(tStep(it));
end
pr(bestLB);
pr(bestLam);
pr(bestIter);
pr(UB);
pr(lastImprove);
pr(bestAssign);
pr(bestLoads);
pr(bestCostPer);
pr(UB - bestLB);
pr(100 * (UB - bestLB) / UB);

pr(opt);
pr(optAssign);
pr(optLoads);

pr(lpBound);
for i = 1:m
    pr(Xlp(i, :));
end
pr(lpLoads);
pr(nFrac);
pr(opt - lpBound);
pr(lpBound - bestLB);

for s = 1:4
    pr(scenB(s, :));
    pr(scenLB(s));
    pr(scenUB(s));
    pr(scenAssign(s, :));
    pr(scenOpt(s));
    pr(scenOptAssign(s, :));
    pr(100 * (scenUB(s) - scenLB(s)) / scenUB(s));
end

% Flags.
pr(double(abs(tL(1) - 324) < 1e-9 ...
    && tLoads(1, 4) == 127 && tRep(1) == 358));
pr(double(abs(bestLB - 352.3944033877687) < 1e-6 ...
    && bestIter == 53 && UB == 355 ...
    && lastImprove == 2));
pr(double(all(diff(tBestLB) >= -1e-12) ...
    && all(diff(tUB) <= 1e-12) ...
    && all(tBestLB <= opt + 1e-9)));
pr(double(abs(opt - UB) < 1e-9 ...
    && all(bestLoads <= b) ...
    && abs(sum(bestCostPer) - UB) < 1e-9));
pr(double(bestLam(1) == 0 && bestLam(3) == 0 ...
    && bestLam(2) > 0 && bestLam(4) > 0.5));
pr(double(lpBound > bestLB ...
    && lpBound - bestLB < 0.02 ...
    && opt - lpBound > 2.5));
pr(double(scenOpt(1) == 348 && scenOpt(2) == 361 ...
    && scenOpt(3) == 424 && scenOpt(4) == 352));
pr(double(scenUB(4) == scenOpt(4) + 1 ...
    && all(scenLB <= scenOpt + 1e-9) ...
    && all(scenUB >= scenOpt - 1e-9)));

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function loads = assign_loads(assign, A, m, n)
    loads = zeros(1, m);
    for j = 1:n
        loads(assign(j)) = loads(assign(j)) ...
            + A(assign(j), j);
    end
end

function [rep, ok, cost] = repair_assign( ...
        assign, C, A, b, m, n)
    % Move jobs off overloaded machines, cheapest
    % cost increase per unit freed first, until
    % feasible or no move has room.
    rep = assign;
    ok = 1;
    for iter = 1:100
        loads = assign_loads(rep, A, m, n);
        if all(loads <= b + 1e-9)
            cost = 0;
            for j = 1:n
                cost = cost + C(rep(j), j);
            end
            return;
        end
        bestRatio = inf;
        bestDelta = inf;
        bestJob = 0;
        bestTarget = 0;
        for i = 1:m
            if loads(i) > b(i) + 1e-9
                for j = 1:n
                    if rep(j) == i
                        for k = 1:m
                            if k ~= i && loads(k) ...
                                    + A(k, j) ...
                                    <= b(k) + 1e-9
                                delta = C(k, j) ...
                                    - C(i, j);
                                ratio = delta / A(i, j);
                                if ratio < bestRatio ...
                                        - 1e-12 ...
                                        || (abs(ratio ...
                                        - bestRatio) ...
                                        <= 1e-12 ...
                                        && (delta ...
                                        < bestDelta ...
                                        - 1e-12 ...
                                        || (abs(delta ...
                                        - bestDelta) ...
                                        <= 1e-12 ...
                                        && (j < bestJob ...
                                        || (j == bestJob ...
                                        && k ...
                                        < bestTarget)))))
                                    bestRatio = ratio;
                                    bestDelta = delta;
                                    bestJob = j;
                                    bestTarget = k;
                                end
                            end
                        end
                    end
                end
            end
        end
        if bestJob == 0
            ok = 0;
            cost = -1;
            return;
        end
        rep(bestJob) = bestTarget;
    end
    ok = 0;
    cost = -1;
end

function [bestLB, UB, bestAssign, bestLam, ...
        bestIter, lastImprove, tLam, tL, tLoads, ...
        tG, tBestLB, tRep, tUB, tPi, tStep] = ...
        lagrangian_run(C, A, b, m, n, nIter)
    lam = zeros(1, m);
    piVal = 2;
    bestLB = -inf;
    bestLam = zeros(1, m);
    bestIter = 0;
    UB = inf;
    bestAssign = zeros(1, n);
    lastImprove = 0;
    since = 0;
    tLam = zeros(nIter, m);
    tL = zeros(nIter, 1);
    tLoads = zeros(nIter, m);
    tG = zeros(nIter, m);
    tBestLB = zeros(nIter, 1);
    tRep = -ones(nIter, 1);
    tUB = zeros(nIter, 1);
    tPi = zeros(nIter, 1);
    tStep = zeros(nIter, 1);
    for it = 1:nIter
        assign = zeros(1, n);
        L = -lam * b';
        for j = 1:n
            bestVal = inf;
            bestI = 1;
            for i = 1:m
                val = C(i, j) + lam(i) * A(i, j);
                if val < bestVal - 1e-12
                    bestVal = val;
                    bestI = i;
                end
            end
            assign(j) = bestI;
            L = L + bestVal;
        end
        loads = assign_loads(assign, A, m, n);
        g = loads - b;
        if L > bestLB + 1e-9
            bestLB = L;
            bestLam = lam;
            bestIter = it;
            since = 0;
        else
            since = since + 1;
        end
        [rep, ok, repCost] = repair_assign( ...
            assign, C, A, b, m, n);
        if ok == 1
            tRep(it) = repCost;
            if repCost < UB - 1e-12
                UB = repCost;
                bestAssign = rep;
                lastImprove = it;
            end
        end
        if since >= 15
            piVal = piVal / 2;
            since = 0;
        end
        step = piVal * (UB - L) / (g * g');
        tLam(it, :) = lam;
        tL(it) = L;
        tLoads(it, :) = loads;
        tG(it, :) = g;
        tBestLB(it) = bestLB;
        tUB(it) = UB;
        tPi(it) = piVal;
        tStep(it) = step;
        lam = max(0, lam + step * g);
    end
end

function [Aeq, Aub] = gap_matrices(A, m, n)
    % Variables x row-major: x((i-1)*n + j).
    Aeq = zeros(n, m * n);
    for j = 1:n
        for i = 1:m
            Aeq(j, (i - 1) * n + j) = 1;
        end
    end
    Aub = zeros(m, m * n);
    for i = 1:m
        Aub(i, (i - 1) * n + 1:i * n) = A(i, :);
    end
end

function [opt, assign] = exact_gap(C, A, b, m, n)
    [Aeq, Aub] = gap_matrices(A, m, n);
    [x, opt] = intlinprog(reshape(C', m * n, 1), ...
        1:m * n, Aub, b', Aeq, ones(n, 1), ...
        zeros(m * n, 1), ones(m * n, 1));
    assign = zeros(1, n);
    for j = 1:n
        for i = 1:m
            if x((i - 1) * n + j) > 0.5
                assign(j) = i;
            end
        end
    end
end

function [bound, X] = lp_gap(C, A, b, m, n)
    [Aeq, Aub] = gap_matrices(A, m, n);
    [x, bound] = linprog(reshape(C', m * n, 1), ...
        Aub, b', Aeq, ones(n, 1), ...
        zeros(m * n, 1), ones(m * n, 1));
    X = zeros(m, n);
    for i = 1:m
        X(i, :) = x((i - 1) * n + 1:i * n)';
    end
end
