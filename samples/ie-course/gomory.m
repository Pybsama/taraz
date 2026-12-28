% Gomory fractional cutting planes for a pure integer
% production plan: three products earn c(j) per unit,
% consume A(i,j) of four resources with capacities
% b(i), and must be made in whole units:
%   max  c x   s.t.  A x <= b,  x >= 0 integer.
% The LP relaxation optimum is fractional, and simply
% rounding it is not a proof of anything.  Gomory's
% fractional algorithm turns the LP tableau itself
% into a proof: each cut removes the current fractional
% vertex, removes no integer point, and the LP bound
% falls until the vertex is integer -- at which point
% bound and feasible integer plan coincide, which
% certifies optimality with no enumeration.
%
% The dictionary.  Variables are numbered 1..3 for
% the products, 4..7 for the resource slacks, and
% 8, 9, ... for cut slacks as they are created.  The
% dictionary keeps every basic variable written as
%   x_B = rhs - sum_j Abar(i,j) x_Nj
% over the three nonbasic variables, and the objective
% as z = z0 + sum_j r(j) x_Nj.  Primal simplex
% (largest reduced cost enters, smallest ratio leaves,
% ties to the smallest variable number) solves the LP
% relaxation.  A basic row whose rhs has fractional
% part f0 > 0,
%   x_B + sum_j Abar(i,j) x_Nj = rhs,
% gives the Gomory fractional cut
%   sum_j frac(Abar(i,j)) x_Nj >= f0.
% It is valid for every integer point: the left side
% minus f0 equals an integer combination (x_B and the
% integer parts of the row) that must be >= 0 because
% the fractional parts are nonnegative and x_N >= 0;
% and it separates the current vertex, where every
% nonbasic variable is 0 so the left side is 0 < f0.
% The cut enters as a new basic slack with rhs -f0,
% which breaks primal feasibility but keeps dual
% feasibility (r <= 0), so the dual simplex method
% (most negative rhs leaves, smallest |r(j)/Abar(i,j)|
% over Abar(i,j) < 0 enters, ties to the smallest
% variable number) restores feasibility at a new,
% no-worse bound.  The source row is the most
% fractional one (largest f0*(1-f0), ties to the
% smallest variable number).  All data are integers,
% so slacks of integer x are integer and the pure
% integer argument applies to every variable.
%
% What the trace shows.  The LP bound starts at
% 156.136 (x = [1.636, 7.136, 3.591]) and eight cuts
% bring it down in strictly decreasing steps to the
% integer optimum 149 at x = [2, 7, 3], closing a
% 4.79 percent integrality gap; the last cut alone
% drops the bound by 0.75.  The best rounding corner
% of the LP vertex is worth only 144, five below the
% optimum, so rounding loses what the cuts recover.
% Row choice matters honestly: always cutting on the
% smallest-numbered fractional row instead needs 19
% cuts for the same optimum -- the most-fractional
% rule is worth 11 cuts here, and neither rule is
% guaranteed in general (Gomory's method is finite
% with a lexicographic rule, but can be very slow;
% modern solvers use stronger cuts inside
% branch-and-cut).  Four scenarios re-run the whole
% algorithm: more of resource 1, more of resource 3,
% a higher price for product 2, and less of resource
% 2.  Enumeration over the variable bounds is printed
% only as a check; the certificate is bound = plan.
%
% Printed, in order: n, m; c; the rows of A; b; the
% variable upper bounds floor(min_i b(i)/A(i,j)) and
% the grid size; the number of stages (LP relaxation
% plus one stage per cut); then per stage the bound,
% x, the resource slacks, the basis size and basis
% variable numbers, the count of fractional basic
% variables, the summed distance to the nearest
% integer over basic variables, the cut source
% variable (0 at the final stage), f0, the three
% nonbasic variable numbers and the three cut
% coefficients frac(Abar(i,j)); then the final
% objective, x, slacks, cut count, LP bound, absolute
% and percent integrality gap, the bound drop of each
% cut, and the percent of the gap closed at each
% stage; per cut the minimum cut surplus
% sum_j frac(Abar) x_Nj - f0 over all feasible integer
% points and its value at the optimum; the
% enumeration: feasible count, best value, best x,
% second-best distinct value, number of optima; the
% eight rounding corners of the LP vertex (value and
% feasibility flag each), the best feasible corner
% value and x, and the floor corner value and flag;
% the smallest-numbered-row rule: stage count, stage
% bounds, cut count, final objective and x, extra cuts
% versus the main rule and their ratio; four
% scenarios, each: stage count, stage bounds, LP
% bound, integer optimum, x, cut count, percent gap,
% enumeration best and feasible count; then 8 flags:
% bounds strictly decreasing; final x integer;
% enumeration best equals the Gomory optimum; every
% cut surplus over feasible integer points >= 0; the
% alternative row rule needs more cuts; LP bound
% above the integer optimum; best rounding corner no
% better than the optimum; every scenario enumeration
% best equals its Gomory optimum.
n = 3;
m = 4;
c = [8 13 14];
A = [3 1 5;
     1 3 5;
     2 4 2;
     3 2 4];
b = [30 41 39 51];
maxCuts = 40;

ub = zeros(1, n);
for j = 1:n
    ub(j) = floor(min(b ./ A(:, j)'));
end
gridSize = prod(ub + 1);

[nStage, bounds, stageX, basisMat, basisCnt, ...
    fracCnt, fracSum, cutVar, cutF0, cutNon, cutF, ...
    finalX, finalObj] = gomory_run(c, A, b, 1, maxCuts);
nCuts = nStage - 1;
lpBound = bounds(1);
lpX = stageX(1, :);
finalSlack = b - finalX * A';
gapAbs = lpBound - finalObj;
gapPct = 100 * gapAbs / finalObj;

[feasCnt, enumBest, enumX, enumSecond, optCnt, ...
    minSurplus] = enum_check(c, A, b, ub, nCuts, ...
    cutNon, cutF, cutF0);
% Cut surplus at the optimum, evaluating every
% variable (products, slacks, then cut slacks in
% creation order) at finalX.
vals = zeros(1, n + m + nCuts);
vals(1:n) = finalX;
vals(n + 1:n + m) = finalSlack;
optSurplus = zeros(1, nCuts);
for k = 1:nCuts
    s = -cutF0(k);
    for j = 1:n
        s = s + cutF(k, j) * vals(cutNon(k, j));
    end
    optSurplus(k) = s;
    vals(n + m + k) = s;
end

% Rounding corners of the LP vertex.
cornerVal = zeros(1, 8);
cornerFeas = zeros(1, 8);
bestCorner = -inf;
bestCornerX = zeros(1, n);
for mask = 0:7
    x = zeros(1, n);
    for j = 1:n
        if mod(floor(mask / 2^(j - 1)), 2) == 1
            x(j) = ceil(lpX(j));
        else
            x(j) = floor(lpX(j));
        end
    end
    cornerVal(mask + 1) = c * x';
    if all(x * A' <= b + 1e-9)
        cornerFeas(mask + 1) = 1;
        if cornerVal(mask + 1) > bestCorner
            bestCorner = cornerVal(mask + 1);
            bestCornerX = x;
        end
    end
end
floorX = floor(lpX);
floorVal = c * floorX';
floorFeas = all(floorX * A' <= b + 1e-9);

% Alternative row rule: smallest-numbered fractional
% basic variable.
[altStage, altBounds, altStageX, altBasis, altCnt, ...
    altFracCnt, altFracSum, altCutVar, altCutF0, ...
    altCutNon, altCutF, altX, altObj] = ...
    gomory_run(c, A, b, 2, maxCuts);
altCuts = altStage - 1;

% Four scenarios, each re-run in full and checked by
% enumeration.
scenC = [c; c; 8 17 14; c];
scenB = [36 41 39 51;
         30 41 47 51;
         30 41 39 51;
         30 35 39 51];
scenStage = zeros(1, 4);
scenBounds = zeros(4, maxCuts + 1);
scenLP = zeros(1, 4);
scenObj = zeros(1, 4);
scenX = zeros(4, n);
scenCuts = zeros(1, 4);
scenGapPct = zeros(1, 4);
scenEnum = zeros(1, 4);
scenFeas = zeros(1, 4);
for s = 1:4
    cs = scenC(s, :);
    bs = scenB(s, :);
    [st, bd, sx, bm, bc, fc, fs, cv, cf0, cn, cf, ...
        fx, fo] = gomory_run(cs, A, bs, 1, maxCuts);
    ubs = zeros(1, n);
    for j = 1:n
        ubs(j) = floor(min(bs ./ A(:, j)'));
    end
    [ef, eb, ex, es, eo, em] = enum_check(cs, A, bs, ...
        ubs, 0, zeros(1, n), zeros(1, n), zeros(1, 1));
    scenStage(s) = st;
    scenBounds(s, 1:st) = bd(1:st)';
    scenLP(s) = bd(1);
    scenObj(s) = fo;
    scenX(s, :) = fx;
    scenCuts(s) = st - 1;
    scenGapPct(s) = 100 * (bd(1) - fo) / fo;
    scenEnum(s) = eb;
    scenFeas(s) = ef;
end

pr([n m]);
pr(c);
for i = 1:m
    pr(A(i, :));
end
pr(b);
pr(ub);
pr(gridSize);
pr(nStage);
for t = 1:nStage
    pr(bounds(t));
    pr(stageX(t, :));
    pr(b - stageX(t, :) * A');
    pr(basisCnt(t));
    pr(basisMat(t, 1:basisCnt(t)));
    pr(fracCnt(t));
    pr(fracSum(t));
    pr(cutVar(t));
    pr(cutF0(t));
    pr(cutNon(t, :));
    pr(cutF(t, :));
end
pr(finalObj);
pr(finalX);
pr(finalSlack);
pr(nCuts);
pr(lpBound);
pr(gapAbs);
pr(gapPct);
for k = 1:nCuts
    pr(bounds(k) - bounds(k + 1));
end
for t = 1:nStage
    pr(100 * (lpBound - bounds(t)) / gapAbs);
end
for k = 1:nCuts
    pr(minSurplus(k));
    pr(optSurplus(k));
end
pr(feasCnt);
pr(enumBest);
pr(enumX);
pr(enumSecond);
pr(optCnt);
for mask = 1:8
    pr(cornerVal(mask));
    pr(cornerFeas(mask));
end
pr(bestCorner);
pr(bestCornerX);
pr(floorVal);
pr(floorFeas);
pr(altStage);
pr(altBounds(1:altStage)');
pr(altCuts);
pr(altObj);
pr(altX);
pr(altCuts - nCuts);
pr(altCuts / nCuts);
for s = 1:4
    pr(scenStage(s));
    pr(scenBounds(s, 1:scenStage(s)));
    pr(scenLP(s));
    pr(scenObj(s));
    pr(scenX(s, :));
    pr(scenCuts(s));
    pr(scenGapPct(s));
    pr(scenEnum(s));
    pr(scenFeas(s));
end
pr(all(diff(bounds(1:nStage)) < 0));
pr(all(abs(finalX - round(finalX)) < 1e-9));
pr(enumBest == finalObj);
pr(all(minSurplus(1:nCuts) >= -1e-9));
pr(altCuts > nCuts);
pr(lpBound > finalObj);
pr(bestCorner <= finalObj);
pr(all(scenEnum == scenObj));

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function [basis, non, rhs, Abar, r, z0] = pivot( ...
        basis, non, rhs, Abar, r, z0, i, j)
    % Dictionary pivot: non(j) enters, basis(i) leaves.
    piv = Abar(i, j);
    nNon = numel(non);
    newRhs = rhs(i) / piv;
    newRow = Abar(i, :) / piv;
    newRow(j) = 1 / piv;
    for ii = 1:numel(basis)
        if ii ~= i && Abar(ii, j) ~= 0
            f = Abar(ii, j);
            rhs(ii) = rhs(ii) - f * newRhs;
            for k = 1:nNon
                if k ~= j
                    Abar(ii, k) = Abar(ii, k) ...
                        - f * newRow(k);
                end
            end
            Abar(ii, j) = -f / piv;
        end
    end
    if r(j) ~= 0
        f = r(j);
        z0 = z0 + f * newRhs;
        for k = 1:nNon
            if k ~= j
                r(k) = r(k) - f * newRow(k);
            end
        end
        r(j) = -f / piv;
    end
    rhs(i) = newRhs;
    Abar(i, :) = newRow;
    tmp = basis(i);
    basis(i) = non(j);
    non(j) = tmp;
end

function [nStage, bounds, stageX, basisMat, basisCnt, ...
        fracCnt, fracSum, cutVar, cutF0, cutNon, cutF, ...
        finalX, finalObj] = gomory_run(c, A, b, rule, ...
        maxCuts)
    % Gomory fractional algorithm on max c x, A x <= b,
    % x >= 0 integer.  rule 1: most fractional source
    % row; rule 2: smallest-numbered fractional row.
    n = numel(c);
    m = numel(b);
    maxStage = maxCuts + 1;
    basis = n + 1:n + m;
    non = 1:n;
    rhs = b';
    Abar = A;
    r = c;
    z0 = 0;
    % Primal simplex for the LP relaxation.
    while 1
        j = 0;
        bestR = 1e-10;
        for k = 1:n
            if r(k) > bestR + 1e-12 || (r(k) > 1e-10 ...
                    && abs(r(k) - bestR) <= 1e-12 ...
                    && j > 0 && non(k) < non(j))
                bestR = r(k);
                j = k;
            end
        end
        if j == 0
            break;
        end
        i = 0;
        bestRatio = inf;
        for ii = 1:numel(basis)
            if Abar(ii, j) > 1e-12
                ratio = rhs(ii) / Abar(ii, j);
                if ratio < bestRatio - 1e-12 ...
                        || (abs(ratio - bestRatio) ...
                        <= 1e-12 && i > 0 ...
                        && basis(ii) < basis(i))
                    bestRatio = ratio;
                    i = ii;
                end
            end
        end
        [basis, non, rhs, Abar, r, z0] = pivot( ...
            basis, non, rhs, Abar, r, z0, i, j);
    end
    bounds = zeros(maxStage, 1);
    stageX = zeros(maxStage, n);
    basisMat = zeros(maxStage, m + maxCuts);
    basisCnt = zeros(maxStage, 1);
    fracCnt = zeros(maxStage, 1);
    fracSum = zeros(maxStage, 1);
    cutVar = zeros(maxStage, 1);
    cutF0 = zeros(maxStage, 1);
    cutNon = zeros(maxStage, n);
    cutF = zeros(maxStage, n);
    nStage = 0;
    while 1
        nStage = nStage + 1;
        bnd = z0;
        if abs(bnd - round(bnd)) < 1e-9
            bnd = round(bnd);
        end
        bounds(nStage) = bnd;
        x = zeros(1, n);
        for ii = 1:numel(basis)
            if basis(ii) <= n
                x(basis(ii)) = rhs(ii);
            end
        end
        stageX(nStage, :) = x;
        basisCnt(nStage) = numel(basis);
        basisMat(nStage, 1:numel(basis)) = basis;
        fc = 0;
        fs = 0;
        srcRow = 0;
        srcKey = -1;
        for ii = 1:numel(basis)
            f0 = rhs(ii) - floor(rhs(ii));
            if f0 > 1e-9 && f0 < 1 - 1e-9
                fc = fc + 1;
                fs = fs + min(f0, 1 - f0);
                if rule == 1
                    key = f0 * (1 - f0);
                    if key > srcKey + 1e-12 ...
                            || (abs(key - srcKey) ...
                            <= 1e-12 && srcRow > 0 ...
                            && basis(ii) ...
                            < basis(srcRow))
                        srcKey = key;
                        srcRow = ii;
                    end
                else
                    if srcRow == 0 ...
                            || basis(ii) < basis(srcRow)
                        srcRow = ii;
                    end
                end
            end
        end
        fracCnt(nStage) = fc;
        fracSum(nStage) = fs;
        if srcRow == 0
            break;
        end
        f0 = rhs(srcRow) - floor(rhs(srcRow));
        fj = Abar(srcRow, :) - floor(Abar(srcRow, :));
        % Snap floating-point dust: a coefficient that
        % is an integer up to 1e-9 has fractional part
        % 0, not 1 - 1e-16.
        fj(fj > 1 - 1e-9) = 0;
        fj(fj < 1e-9) = 0;
        cutVar(nStage) = basis(srcRow);
        cutF0(nStage) = f0;
        cutNon(nStage, :) = non;
        cutF(nStage, :) = fj;
        newVar = n + m + nStage;
        basis = [basis newVar];
        rhs = [rhs; -f0];
        Abar = [Abar; -fj];
        % Dual simplex: restore primal feasibility.
        while 1
            i = 0;
            worst = -1e-10;
            for ii = 1:numel(basis)
                if rhs(ii) < worst - 1e-12 ...
                        || (rhs(ii) < -1e-10 ...
                        && abs(rhs(ii) - worst) ...
                        <= 1e-12 && i > 0 ...
                        && basis(ii) < basis(i))
                    worst = rhs(ii);
                    i = ii;
                end
            end
            if i == 0
                break;
            end
            j = 0;
            bestRatio = inf;
            for k = 1:n
                if Abar(i, k) < -1e-12
                    ratio = abs(r(k) / Abar(i, k));
                    if ratio < bestRatio - 1e-12 ...
                            || (abs(ratio - bestRatio) ...
                            <= 1e-12 && j > 0 ...
                            && non(k) < non(j))
                        bestRatio = ratio;
                        j = k;
                    end
                end
            end
            [basis, non, rhs, Abar, r, z0] = pivot( ...
                basis, non, rhs, Abar, r, z0, i, j);
        end
    end
    finalX = stageX(nStage, :);
    snap = abs(finalX - round(finalX)) < 1e-9;
    finalX(snap) = round(finalX(snap));
    finalObj = bounds(nStage);
end

function [feasCnt, best, bestX, second, optCnt, ...
        minSurplus] = enum_check(c, A, b, ub, nCuts, ...
        cutNon, cutF, cutF0)
    % Brute force over the bound box (n = 3): feasible
    % count, best and second-best distinct values,
    % number of optima, and the minimum surplus of
    % each cut over feasible integer points.
    n = numel(c);
    m = numel(b);
    feasCnt = 0;
    best = -inf;
    bestX = zeros(1, n);
    second = -inf;
    optCnt = 0;
    minSurplus = inf * ones(1, max(nCuts, 1));
    for x1 = 0:ub(1)
        for x2 = 0:ub(2)
            for x3 = 0:ub(3)
                x = [x1 x2 x3];
                slack = b - x * A';
                if all(slack >= 0)
                    feasCnt = feasCnt + 1;
                    val = c * x';
                    if val > best
                        second = best;
                        best = val;
                        bestX = x;
                        optCnt = 1;
                    elseif val == best
                        optCnt = optCnt + 1;
                    elseif val > second
                        second = val;
                    end
                    if nCuts > 0
                        vals = zeros(1, n + m + nCuts);
                        vals(1:n) = x;
                        vals(n + 1:n + m) = slack;
                        for k = 1:nCuts
                            s = -cutF0(k);
                            for j = 1:n
                                s = s + cutF(k, j) ...
                                    * vals(cutNon(k, j));
                            end
                            if s < minSurplus(k)
                                minSurplus(k) = s;
                            end
                            vals(n + m + k) = s;
                        end
                    end
                end
            end
        end
    end
end
