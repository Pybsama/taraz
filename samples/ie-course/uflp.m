% Uncapacitated facility location problem (UFLP):
% choose which of nd candidate depots to open, paying
% a fixed opening cost fixed(i) per open depot, and
% assign each of nc customers to exactly one open
% depot. Serving customer j from depot i costs
%     C(i, j) = dem(j) * rate * dist(i, j),
% demand times a unit transport rate times Euclidean
% distance, so transport is paid per unit of demand
% per kilometre. With y(i) = 1 if depot i opens and
% x(i, j) = 1 if customer j is assigned to depot i,
% the model is the classic strong formulation
%     min  sum_i fixed(i)*y(i)
%          + sum_i sum_j C(i, j)*x(i, j)
%     s.t. sum_i x(i, j) = 1        for all j,
%          x(i, j) <= y(i)          for all i, j,
%          y(i), x(i, j) binary.
% The linking constraints x(i, j) <= y(i) are the
% strong form: a customer may use a depot only in
% proportion to how open it is, which is what makes
% the LP relaxation below a tight bound. Depots are
% uncapacitated: an open depot may serve any load.
% This is the discrete counterpart of facility.m
% (continuous centre of gravity / Weiszfeld / median
% sites): here the sites are a given candidate set
% and opening one costs a fixed charge, so the
% decision is which subset to open, not where to put
% a facility.
%
% Instance: nd = 8 candidate depots, nc = 20
% customers on a 100 x 100 km plain, demands
% 55..180 units, fixed costs 5000..26000, rate 2 per
% unit-km. The exact optimum opens a proper subset
% (neither one depot nor all eight) in every case
% below. Variables: 8 y + 160 x = 168 binary;
% constraints: 20 assignment equalities and 160
% linking inequalities.
%
% Three answers are computed per case:
%   * Exact: intlinprog on the model above.
%   * LP relaxation: linprog with y and x in [0, 1];
%     its optimum is a lower bound on every integer
%     solution, and the integrality gap is the exact
%     optimum minus that bound, absolute and in
%     percent of the bound. Fractional y(i) is a
%     depot opened in part, serving customers in
%     proportion.
%   * Heuristic: greedy add, then local search.
%     Greedy add starts with no depot open and
%     repeatedly opens the closed depot whose opening
%     gives the lowest total cost (fixed plus optimal
%     assignment to the open set), ties to the lowest
%     depot index, stopping when no opening improves
%     the total. Local search then applies best-
%     improvement moves -- add one depot, drop one
%     open depot (never the last), or swap one open
%     depot for one closed depot -- scanning adds,
%     then drops, then swaps (indices ascending, first
%     candidate wins ties), until no move improves
%     the total. Both gaps are measured against the
%     exact optimum.
% Benchmarks printed per case: the cost of opening
% each depot alone, the best single depot, opening
% all depots, and the transport-only lower bound
% sum_j min_i C(i, j) (every customer served from its
% cheapest depot, fixed costs ignored), also plus
% the cheapest fixed cost.
%
% Cases: base; sensitivity A, every demand up 20
% percent (dem scaled by growth = 1.2, loads scale
% with it); sensitivity B, every fixed cost scaled
% by fixedMult = 1.5. Each case is re-solved from
% scratch by all three methods.
%
% Printed values, in order: nd; nc; rate; growth;
% fixedMult; variable count; linking-constraint
% count; assignment-constraint count; per depot:
% x, y, fixed cost; per customer: x, y, demand;
% total demand; mean demand. Then one block per case
% (base, demand +20%, fixed x1.5):
%   demands dem(1..nc); fixed costs fixed(1..nd);
%   total demand; fixed cost of opening all depots;
%   sole-open cost per depot (fixed plus serving
%   every customer from it alone); best single depot
%   index; best single cost; all-open cost;
%   transport-only lower bound; that bound plus the
%   cheapest fixed cost;
%   exact y(1..nd); open-depot count; assigned depot
%   per customer; assigned transport cost per
%   customer; per depot: customer count, load
%   (assigned demand), fixed cost paid, transport
%   cost; fixed total; transport total; exact
%   optimum; intlinprog exitflag; optimum per unit
%   of demand; fixed share of the optimum, percent;
%   LP y(1..nd); LP transport cost per customer;
%   LP fixed part; LP transport part; LP bound;
%   fractional-y count; integrality gap, absolute
%   and percent of the bound; linprog exitflag;
%   greedy steps; per step: depot added, open count
%   after, total cost after; greedy y(1..nd);
%   greedy assigned depot per customer; greedy fixed
%   total; greedy transport total; greedy total;
%   greedy gap over the optimum, absolute and
%   percent;
%   local-search moves; per move: type (1 add,
%   2 drop, 3 swap), depot closed (0 for add), depot
%   opened (0 for drop), total cost after, open
%   count after; neighbourhood evaluations; final
%   y(1..nd); assigned depot per customer; fixed
%   total; transport total; local-search total; gap
%   over the optimum, absolute and percent;
%   improvement over greedy, absolute and percent of
%   the greedy total.
% Finally six sensitivity deltas: demand +20% minus
% base (optimum, open count, LP bound), then fixed
% x1.5 minus base (same three).
depotX = [26 43 85 71 90 83 8 69];
depotY = [35 19 27 71 66 14 5 89];
fixed = [20000 16000 12000 16000 7000 26000 5000 5000];
custX = [97 60 32 81 70 37 24 50 86 39 ...
         64 96 30 95 5 83 17 32 36 75];
custY = [16 72 71 24 29 4 82 57 21 31 ...
         71 62 67 47 41 50 43 2 3 86];
dem = [55 180 85 100 140 140 55 100 120 120 ...
       140 70 85 85 160 140 100 140 70 85];
rate = 2;
growth = 1.2;
fixedMult = 1.5;
nd = length(depotX);
nc = length(custX);

dist = zeros(nd, nc);
for i = 1:nd
    for j = 1:nc
        dist(i, j) = sqrt((depotX(i) - custX(j))^2 ...
            + (depotY(i) - custY(j))^2);
    end
end

fprintf('%.10g\n', nd);
fprintf('%.10g\n', nc);
fprintf('%.10g\n', rate);
fprintf('%.10g\n', growth);
fprintf('%.10g\n', fixedMult);
fprintf('%.10g\n', nd + nd * nc);
fprintf('%.10g\n', nd * nc);
fprintf('%.10g\n', nc);
for i = 1:nd
    fprintf('%.10g\n', depotX(i));
    fprintf('%.10g\n', depotY(i));
    fprintf('%.10g\n', fixed(i));
end
for j = 1:nc
    fprintf('%.10g\n', custX(j));
    fprintf('%.10g\n', custY(j));
    fprintf('%.10g\n', dem(j));
end
fprintf('%.10g\n', sum(dem));
fprintf('%.10g\n', sum(dem) / nc);

[opt1, open1, lp1] = run_case(dem, fixed, dist, ...
    rate, nd, nc);
[opt2, open2, lp2] = run_case(growth * dem, fixed, ...
    dist, rate, nd, nc);
[opt3, open3, lp3] = run_case(dem, fixedMult * fixed, ...
    dist, rate, nd, nc);

fprintf('%.10g\n', opt2 - opt1);
fprintf('%.10g\n', open2 - open1);
fprintf('%.10g\n', lp2 - lp1);
fprintf('%.10g\n', opt3 - opt1);
fprintf('%.10g\n', open3 - open1);
fprintf('%.10g\n', lp3 - lp1);

function [opt, openCount, lpBound] = run_case( ...
        demV, fixedV, dist, rate, nd, nc)
    % One UFLP case: benchmarks, exact intlinprog,
    % LP relaxation, greedy add, local search; prints
    % the case block documented in the header.
    C = zeros(nd, nc);
    for i = 1:nd
        for j = 1:nc
            C(i, j) = demV(j) * rate * dist(i, j);
        end
    end
    totalDem = sum(demV);

    print_row(demV);
    print_row(fixedV);
    fprintf('%.10g\n', totalDem);
    fprintf('%.10g\n', sum(fixedV));

    % Benchmarks: sole-open, best single, all open,
    % transport-only bound.
    sole = zeros(1, nd);
    for i = 1:nd
        sole(i) = fixedV(i);
        for j = 1:nc
            sole(i) = sole(i) + C(i, j);
        end
        fprintf('%.10g\n', sole(i));
    end
    [bestSingle, bestSingleIdx] = min(sole);
    allOpen = eval_set(ones(1, nd), C, fixedV, nd, nc);
    transLB = 0;
    for j = 1:nc
        cheapest = C(1, j);
        for i = 2:nd
            if C(i, j) < cheapest
                cheapest = C(i, j);
            end
        end
        transLB = transLB + cheapest;
    end
    fprintf('%.10g\n', bestSingleIdx);
    fprintf('%.10g\n', bestSingle);
    fprintf('%.10g\n', allOpen);
    fprintf('%.10g\n', transLB);
    fprintf('%.10g\n', transLB + min(fixedV));

    % Model matrices. Variable order: y(1..nd), then
    % x(i, j) at position nd + (i-1)*nc + j.
    nvar = nd + nd * nc;
    f = zeros(nvar, 1);
    for i = 1:nd
        f(i) = fixedV(i);
        for j = 1:nc
            f(nd + (i - 1) * nc + j) = C(i, j);
        end
    end
    A = zeros(nd * nc, nvar);
    b = zeros(nd * nc, 1);
    row = 0;
    for i = 1:nd
        for j = 1:nc
            row = row + 1;
            A(row, nd + (i - 1) * nc + j) = 1;
            A(row, i) = -1;
        end
    end
    Aeq = zeros(nc, nvar);
    beq = ones(nc, 1);
    for j = 1:nc
        for i = 1:nd
            Aeq(j, nd + (i - 1) * nc + j) = 1;
        end
    end
    lb = zeros(nvar, 1);
    ub = ones(nvar, 1);

    % Exact solution.
    [z, ~, intFlag] = intlinprog(f, 'all', A, b, ...
        Aeq, beq, lb, ub);
    y = zeros(1, nd);
    for i = 1:nd
        y(i) = round(z(i));
    end
    assign = zeros(1, nc);
    for j = 1:nc
        for i = 1:nd
            if z(nd + (i - 1) * nc + j) > 0.5
                assign(j) = i;
            end
        end
    end
    [fixedTot, transTot, opt] = split_cost(y, assign, ...
        C, fixedV, nd, nc);
    openCount = sum(y);
    print_row(y);
    fprintf('%.10g\n', openCount);
    print_row(assign);
    for j = 1:nc
        fprintf('%.10g\n', C(assign(j), j));
    end
    for i = 1:nd
        nCust = 0;
        load = 0;
        trans = 0;
        for j = 1:nc
            if assign(j) == i
                nCust = nCust + 1;
                load = load + demV(j);
                trans = trans + C(i, j);
            end
        end
        fprintf('%.10g\n', nCust);
        fprintf('%.10g\n', load);
        fprintf('%.10g\n', y(i) * fixedV(i));
        fprintf('%.10g\n', trans);
    end
    fprintf('%.10g\n', fixedTot);
    fprintf('%.10g\n', transTot);
    fprintf('%.10g\n', opt);
    fprintf('%.10g\n', intFlag);
    fprintf('%.10g\n', opt / totalDem);
    fprintf('%.10g\n', 100 * fixedTot / opt);

    % LP relaxation.
    [zLP, ~, lpFlag] = linprog(f, A, b, Aeq, beq, ...
        lb, ub);
    yLP = zeros(1, nd);
    for i = 1:nd
        yLP(i) = zLP(i) + 0;   % +0 turns -0 into 0
    end
    lpFixed = 0;
    for i = 1:nd
        lpFixed = lpFixed + fixedV(i) * yLP(i);
    end
    lpTrans = 0;
    lpCust = zeros(1, nc);
    for j = 1:nc
        for i = 1:nd
            lpCust(j) = lpCust(j) ...
                + C(i, j) * zLP(nd + (i - 1) * nc + j);
        end
        lpTrans = lpTrans + lpCust(j);
    end
    lpBound = lpFixed + lpTrans;
    fracCount = 0;
    for i = 1:nd
        if abs(yLP(i) - round(yLP(i))) > 1e-6
            fracCount = fracCount + 1;
        end
    end
    print_row(yLP);
    print_row(lpCust);
    fprintf('%.10g\n', lpFixed);
    fprintf('%.10g\n', lpTrans);
    fprintf('%.10g\n', lpBound);
    fprintf('%.10g\n', fracCount);
    fprintf('%.10g\n', opt - lpBound);
    fprintf('%.10g\n', 100 * (opt / lpBound - 1));
    fprintf('%.10g\n', lpFlag);

    % Greedy add.
    yG = zeros(1, nd);
    cur = Inf;
    steps = 0;
    histAdded = zeros(1, nd);
    histCost = zeros(1, nd);
    while true
        bestI = 0;
        bestCost = Inf;
        for i = 1:nd
            if yG(i) == 0
                yG(i) = 1;
                cand = eval_set(yG, C, fixedV, nd, nc);
                yG(i) = 0;
                if cand < bestCost
                    bestCost = cand;
                    bestI = i;
                end
            end
        end
        if bestI == 0 || bestCost >= cur - 1e-9
            break;
        end
        yG(bestI) = 1;
        cur = bestCost;
        steps = steps + 1;
        histAdded(steps) = bestI;
        histCost(steps) = cur;
    end
    assignG = assign_cheapest(yG, C, nd, nc);
    [fixedG, transG, greedyTot] = split_cost(yG, ...
        assignG, C, fixedV, nd, nc);
    fprintf('%.10g\n', steps);
    for k = 1:steps
        fprintf('%.10g\n', histAdded(k));
        fprintf('%.10g\n', k);
        fprintf('%.10g\n', histCost(k));
    end
    print_row(yG);
    print_row(assignG);
    fprintf('%.10g\n', fixedG);
    fprintf('%.10g\n', transG);
    fprintf('%.10g\n', greedyTot);
    fprintf('%.10g\n', greedyTot - opt);
    fprintf('%.10g\n', 100 * (greedyTot / opt - 1));

    % Local search: best-improvement add/drop/swap.
    yL = yG;
    cur = greedyTot;
    moves = 0;
    evals = 0;
    moveType = zeros(1, 50);
    moveOut = zeros(1, 50);
    moveIn = zeros(1, 50);
    moveCost = zeros(1, 50);
    moveOpen = zeros(1, 50);
    while true
        bestCost = cur;
        bestType = 0;
        bestOut = 0;
        bestIn = 0;
        % Adds.
        for i = 1:nd
            if yL(i) == 0
                yL(i) = 1;
                cand = eval_set(yL, C, fixedV, nd, nc);
                yL(i) = 0;
                evals = evals + 1;
                if cand < bestCost - 1e-9
                    bestCost = cand;
                    bestType = 1;
                    bestOut = 0;
                    bestIn = i;
                end
            end
        end
        % Drops (never the last open depot).
        if sum(yL) > 1
            for i = 1:nd
                if yL(i) == 1
                    yL(i) = 0;
                    cand = eval_set(yL, C, fixedV, nd, nc);
                    yL(i) = 1;
                    evals = evals + 1;
                    if cand < bestCost - 1e-9
                        bestCost = cand;
                        bestType = 2;
                        bestOut = i;
                        bestIn = 0;
                    end
                end
            end
        end
        % Swaps.
        for i = 1:nd
            if yL(i) == 1
                for k = 1:nd
                    if yL(k) == 0
                        yL(i) = 0;
                        yL(k) = 1;
                        cand = eval_set(yL, C, fixedV, ...
                            nd, nc);
                        yL(i) = 1;
                        yL(k) = 0;
                        evals = evals + 1;
                        if cand < bestCost - 1e-9
                            bestCost = cand;
                            bestType = 3;
                            bestOut = i;
                            bestIn = k;
                        end
                    end
                end
            end
        end
        if bestType == 0
            break;
        end
        if bestOut > 0
            yL(bestOut) = 0;
        end
        if bestIn > 0
            yL(bestIn) = 1;
        end
        cur = bestCost;
        moves = moves + 1;
        moveType(moves) = bestType;
        moveOut(moves) = bestOut;
        moveIn(moves) = bestIn;
        moveCost(moves) = cur;
        moveOpen(moves) = sum(yL);
    end
    assignL = assign_cheapest(yL, C, nd, nc);
    [fixedL, transL, lsTot] = split_cost(yL, assignL, ...
        C, fixedV, nd, nc);
    fprintf('%.10g\n', moves);
    for k = 1:moves
        fprintf('%.10g\n', moveType(k));
        fprintf('%.10g\n', moveOut(k));
        fprintf('%.10g\n', moveIn(k));
        fprintf('%.10g\n', moveCost(k));
        fprintf('%.10g\n', moveOpen(k));
    end
    fprintf('%.10g\n', evals);
    print_row(yL);
    print_row(assignL);
    fprintf('%.10g\n', fixedL);
    fprintf('%.10g\n', transL);
    fprintf('%.10g\n', lsTot);
    fprintf('%.10g\n', lsTot - opt);
    fprintf('%.10g\n', 100 * (lsTot / opt - 1));
    fprintf('%.10g\n', greedyTot - lsTot);
    fprintf('%.10g\n', 100 * (greedyTot - lsTot) ...
        / greedyTot);
end

function total = eval_set(y, C, fixedV, nd, nc)
    % Total cost of an open set: fixed costs plus
    % each customer served from its cheapest open
    % depot; Inf for the empty set.
    if sum(y) == 0
        total = Inf;
        return;
    end
    total = 0;
    for i = 1:nd
        if y(i) == 1
            total = total + fixedV(i);
        end
    end
    for j = 1:nc
        cheapest = Inf;
        for i = 1:nd
            if y(i) == 1 && C(i, j) < cheapest
                cheapest = C(i, j);
            end
        end
        total = total + cheapest;
    end
end

function assign = assign_cheapest(y, C, nd, nc)
    % Cheapest open depot per customer, ties to the
    % lowest depot index.
    assign = zeros(1, nc);
    for j = 1:nc
        bestI = 0;
        bestCost = Inf;
        for i = 1:nd
            if y(i) == 1 && C(i, j) < bestCost
                bestCost = C(i, j);
                bestI = i;
            end
        end
        assign(j) = bestI;
    end
end

function [fixedTot, transTot, total] = split_cost( ...
        y, assign, C, fixedV, nd, nc)
    fixedTot = 0;
    for i = 1:nd
        fixedTot = fixedTot + y(i) * fixedV(i);
    end
    transTot = 0;
    for j = 1:nc
        transTot = transTot + C(assign(j), j);
    end
    total = fixedTot + transTot;
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
