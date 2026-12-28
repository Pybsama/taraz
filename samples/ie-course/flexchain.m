% Process flexibility and the long chain:
% four plants, four products, uncertain demand,
% and which plant may build which product.
% After Jordan and Graves, "Principles on the
% Benefits of Manufacturing Process
% Flexibility", Management Science 41(4),
% 577-594 (1995): limited flexibility configured
% as one long chain captures most of the benefit
% of total flexibility.  This workflow is absent
% from the other samples: linebalance.m and
% cellform.m arrange one line or cells, assign.m
% and hungarian.m assign deterministically, and
% riskpool.m pools inventory; here the decision
% is the flexibility graph itself, chosen before
% demand is known, and sales are allocated after
% demand is seen.
%
% Model.  Plant i has capacity cap_i and may
% build product j only if the flexibility graph
% has edge (i, j); building that capability
% costs linkCost per period.  Demand for product
% j is mean_j - spread or mean_j + spread with
% equal probability, independent across products
% in the base case, so there are 2^4 = 16 demand
% scenarios.  After demand is seen, production
% is allocated to maximise sales (each unit sold
% earns margin), a transportation problem on the
% flexibility graph.  By max-flow/min-cut, sales
% in a scenario equal the minimum, over subsets
% A of plants, of cap of plants outside A plus
% demand of products reachable from A: any cut
% separating source from sink must pay the
% capacity of plants it excludes and the demand
% of every product the included plants can
% build, and the cheapest such cut binds.  The
% script evaluates that formula exactly for
% every scenario; there is no simulation and no
% demand truncation.
%
% Structures compared, in order: dedicated
% (plant i builds only product i, 4 edges); two
% short chains / pairs (plants 1-2 share
% products 1-2, plants 3-4 share products 3-4,
% 8 edges); the long chain (plant i builds
% products i and i+1 cyclically, 8 edges, the
% same edge count as pairs, rewired into one
% cycle through all plants and products); full
% flexibility (16 edges, the relaxation bound:
% no graph on these plants can sell more in any
% scenario).  Capture of a structure is
% 100 * (sales - dedicated sales) /
% (full sales - dedicated sales), defined as 0
% when full and dedicated sales coincide.
% Profit is margin * expected sales
% - linkCost * edges.  Base parameters are
% synthetic teaching values: capacity and mean
% demand 10 per plant/product (total capacity
% equals total mean demand, the balanced case
% of Jordan and Graves), spread 6 (demand 4 or
% 16), margin 100, linkCost 40.
%
% Sensitivity: the link cost (which structure
% wins as capability gets dearer); the demand
% spread (value of flexibility as uncertainty
% grows); demand correlation through a common
% shock (with probability rho all four products
% take the same sign, else independent signs;
% marginals unchanged and pairwise correlation
% exactly rho); plant capacity against fixed
% mean demand (tightness); and an asymmetric
% case (capacities 14 8 12 6, mean demands
% 13 7 11 9, spread 4, totals still balanced)
% where all 24 orderings of products around the
% long chain are enumerated: plant i builds
% products p(i) and p(i+1) cyclically for a
% permutation p, and the best, worst and mean
% ordering are reported.
%
% Printed values, in order (371 numbers):
% parameters: n, capacity each, mean each, low
% demand, high demand, spread, scenarios,
% margin, linkCost, total capacity, total mean
% demand, scenario probability (12);
% base structures (dedicated, pairs, chain,
% full), each edges, expected sales, expected
% lost sales, fill rate, expected idle capacity,
% capture percent, profit (4 x 7);
% scenario table, 16 scenarios in bit order
% (product 1 sign outermost), each number of
% high demands, total demand, probability,
% dedicated sales, chain sales, full sales
% (16 x 6);
% marginal values: sales gain dedicated to
% pairs, pairs to chain (rewiring, same edges),
% chain to full, gain per extra edge dedicated
% to chain, gain per extra edge chain to full,
% break-even link cost chain vs dedicated,
% chain vs full, pairs vs dedicated, full vs
% dedicated (9);
% link-cost sensitivity for linkCost in
% [0 5 10 20 40 80 160 200], each linkCost,
% profit of the four structures, best profit,
% best structure index (8 x 7);
% spread sensitivity for spread in
% [0 2 4 6 8 10], each spread, expected sales
% of the four structures, chain capture percent
% (6 x 6);
% correlation sensitivity for rho in
% [0 0.25 0.5 0.75 0.9 1], each rho, expected
% sales of the four structures, chain capture
% percent (6 x 6);
% capacity sensitivity for capacity each in
% [7 8 9 10 11 12 13], each capacity, expected
% sales of the four structures, chain capture
% percent (7 x 6);
% asymmetric parameters: capacities (4), mean
% demands (4), spread, total capacity, total
% mean demand (11);
% asymmetric structures, each edges, expected
% sales, fill rate, capture percent, profit
% (4 x 5);
% asymmetric chain orderings: permutations
% counted, best, worst and mean expected sales,
% permutations at the best, best permutation
% (4), worst permutation (4), best minus worst,
% that gap as percent of worst (15);
% residuals and flags: |sum of scenario
% probabilities - 1|, |chain sales + lost -
% total mean demand|, |chain sales + idle -
% total capacity|, chain at most full flag,
% dedicated <= pairs <= chain <= full flag,
% |chain profit recomputed - printed|,
% |chain capture recomputed - printed|,
% |scenario-weighted chain sales - base chain
% sales|, asymmetric totals balanced flag,
% permutation count is 24 flag (10).
% One number per line, %.10g.

n = 4;
capEach = 10;
meanEach = 10;
spread = 6;
margin = 100;
linkCost = 40;
capVec = capEach * ones(1, 4);
edgesVec = [4 8 8 16];

% Sign bits of the 16 scenarios, product 1
% outermost; the same rows enumerate the plant
% subsets A of the min-cut formula.
bitsMat = zeros(16, 4);
row = 0;
for b1 = 0:1
    for b2 = 0:1
        for b3 = 0:1
            for b4 = 0:1
                row = row + 1;
                bitsMat(row, :) = [b1 b2 b3 b4];
            end
        end
    end
end
demMat = meanEach + spread * (2 * bitsMat - 1);
probVec = (1 / 16) * ones(16, 1);

fprintf('%.10g\n', n);
fprintf('%.10g\n', capEach);
fprintf('%.10g\n', meanEach);
fprintf('%.10g\n', meanEach - spread);
fprintf('%.10g\n', meanEach + spread);
fprintf('%.10g\n', spread);
fprintf('%.10g\n', 16);
fprintf('%.10g\n', margin);
fprintf('%.10g\n', linkCost);
fprintf('%.10g\n', sum(capVec));
fprintf('%.10g\n', n * meanEach);
fprintf('%.10g\n', 1 / 16);

% Base structures: scenario sales by min-cut,
% expectations under the 16 equiprobable
% scenarios.
scenSales = zeros(16, 4);
expSales = zeros(1, 4);
for s = 1:4
    scenSales(:, s) = scenarioSales(adjFor(s), ...
        capVec, demMat, bitsMat);
    expSales(s) = probVec' * scenSales(:, s);
end
totalMean = n * meanEach;
totalCap = sum(capVec);
for s = 1:4
    fprintf('%.10g\n', edgesVec(s));
    fprintf('%.10g\n', expSales(s));
    fprintf('%.10g\n', totalMean - expSales(s));
    fprintf('%.10g\n', expSales(s) / totalMean);
    fprintf('%.10g\n', totalCap - expSales(s));
    fprintf('%.10g\n', capturePct(expSales(s), ...
        expSales(1), expSales(4)));
    fprintf('%.10g\n', margin * expSales(s) ...
        - linkCost * edgesVec(s));
end

% Scenario table: dedicated, chain, full.
for sc = 1:16
    fprintf('%.10g\n', sum(bitsMat(sc, :)));
    fprintf('%.10g\n', sum(demMat(sc, :)));
    fprintf('%.10g\n', probVec(sc));
    fprintf('%.10g\n', scenSales(sc, 1));
    fprintf('%.10g\n', scenSales(sc, 3));
    fprintf('%.10g\n', scenSales(sc, 4));
end

% Marginal values and break-even link costs: a
% structure with more edges wins while the link
% cost stays below margin * sales gain / extra
% edges.
fprintf('%.10g\n', expSales(2) - expSales(1));
fprintf('%.10g\n', expSales(3) - expSales(2));
fprintf('%.10g\n', expSales(4) - expSales(3));
fprintf('%.10g\n', (expSales(3) - expSales(1)) / 4);
fprintf('%.10g\n', (expSales(4) - expSales(3)) / 8);
fprintf('%.10g\n', margin * (expSales(3) ...
    - expSales(1)) / 4);
fprintf('%.10g\n', margin * (expSales(4) ...
    - expSales(3)) / 8);
fprintf('%.10g\n', margin * (expSales(2) ...
    - expSales(1)) / 4);
fprintf('%.10g\n', margin * (expSales(4) ...
    - expSales(1)) / 12);

% Link-cost sensitivity over the named
% structures; sales do not move, only profit.
linkList = [0 5 10 20 40 80 160 200];
for r = 1:8
    f = linkList(r);
    bestProfit = -1e100;
    bestIdx = 1;
    fprintf('%.10g\n', f);
    for s = 1:4
        pr = margin * expSales(s) - f * edgesVec(s);
        fprintf('%.10g\n', pr);
        if pr > bestProfit
            bestProfit = pr;
            bestIdx = s;
        end
    end
    fprintf('%.10g\n', bestProfit);
    fprintf('%.10g\n', bestIdx);
end

% Spread sensitivity: demand meanEach -/+ s.
spreadList = [0 2 4 6 8 10];
for r = 1:6
    sSpread = spreadList(r);
    demS = meanEach + sSpread * (2 * bitsMat - 1);
    salesS = zeros(1, 4);
    for s = 1:4
        salesS(s) = probVec' * scenarioSales( ...
            adjFor(s), capVec, demS, bitsMat);
    end
    fprintf('%.10g\n', sSpread);
    for s = 1:4
        fprintf('%.10g\n', salesS(s));
    end
    fprintf('%.10g\n', capturePct(salesS(3), ...
        salesS(1), salesS(4)));
end

% Correlation sensitivity: common shock with
% probability rho, independent signs otherwise.
% Scenario sales are the base ones; only the
% scenario probabilities move (rows 1 and 16
% are all-low and all-high).
rhoList = [0 0.25 0.5 0.75 0.9 1];
for r = 1:6
    rho = rhoList(r);
    probR = ((1 - rho) / 16) * ones(16, 1);
    probR(1) = probR(1) + rho / 2;
    probR(16) = probR(16) + rho / 2;
    salesR = zeros(1, 4);
    for s = 1:4
        salesR(s) = probR' * scenSales(:, s);
    end
    fprintf('%.10g\n', rho);
    for s = 1:4
        fprintf('%.10g\n', salesR(s));
    end
    fprintf('%.10g\n', capturePct(salesR(3), ...
        salesR(1), salesR(4)));
end

% Capacity sensitivity: every plant capacity
% moves together against fixed mean demand.
capList = [7 8 9 10 11 12 13];
for r = 1:7
    capC = capList(r) * ones(1, 4);
    salesC = zeros(1, 4);
    for s = 1:4
        salesC(s) = probVec' * scenarioSales( ...
            adjFor(s), capC, demMat, bitsMat);
    end
    fprintf('%.10g\n', capList(r));
    for s = 1:4
        fprintf('%.10g\n', salesC(s));
    end
    fprintf('%.10g\n', capturePct(salesC(3), ...
        salesC(1), salesC(4)));
end

% Asymmetric case: unequal plants and products,
% totals still balanced.
capA = [14 8 12 6];
meanA = [13 7 11 9];
spreadA = 4;
demA = zeros(16, 4);
for sc = 1:16
    for j = 1:4
        demA(sc, j) = meanA(j) ...
            + spreadA * (2 * bitsMat(sc, j) - 1);
    end
end
for j = 1:4
    fprintf('%.10g\n', capA(j));
end
for j = 1:4
    fprintf('%.10g\n', meanA(j));
end
fprintf('%.10g\n', spreadA);
fprintf('%.10g\n', sum(capA));
fprintf('%.10g\n', sum(meanA));
salesA = zeros(1, 4);
for s = 1:4
    salesA(s) = probVec' * scenarioSales( ...
        adjFor(s), capA, demA, bitsMat);
end
for s = 1:4
    fprintf('%.10g\n', edgesVec(s));
    fprintf('%.10g\n', salesA(s));
    fprintf('%.10g\n', salesA(s) / sum(meanA));
    fprintf('%.10g\n', capturePct(salesA(s), ...
        salesA(1), salesA(4)));
    fprintf('%.10g\n', margin * salesA(s) ...
        - linkCost * edgesVec(s));
end

% All 24 orderings of products around the long
% chain in the asymmetric case.
permCount = 0;
permSum = 0;
bestPermSales = -1e100;
worstPermSales = 1e100;
bestPerm = [1 2 3 4];
worstPerm = [1 2 3 4];
permVals = zeros(1, 24);
for p1 = 1:4
    for p2 = 1:4
        for p3 = 1:4
            for p4 = 1:4
                if p1 ~= p2 && p1 ~= p3 && p1 ~= p4 ...
                        && p2 ~= p3 && p2 ~= p4 ...
                        && p3 ~= p4
                    p = [p1 p2 p3 p4];
                    adjP = zeros(4, 4);
                    for i = 1:4
                        adjP(i, p(i)) = 1;
                        if i < 4
                            adjP(i, p(i + 1)) = 1;
                        else
                            adjP(i, p(1)) = 1;
                        end
                    end
                    val = probVec' * scenarioSales( ...
                        adjP, capA, demA, bitsMat);
                    permCount = permCount + 1;
                    permVals(permCount) = val;
                    permSum = permSum + val;
                    if val > bestPermSales
                        bestPermSales = val;
                        bestPerm = p;
                    end
                    if val < worstPermSales
                        worstPermSales = val;
                        worstPerm = p;
                    end
                end
            end
        end
    end
end
nAtBest = 0;
for r = 1:permCount
    if abs(permVals(r) - bestPermSales) < 0.000000001
        nAtBest = nAtBest + 1;
    end
end
fprintf('%.10g\n', permCount);
fprintf('%.10g\n', bestPermSales);
fprintf('%.10g\n', worstPermSales);
fprintf('%.10g\n', permSum / permCount);
fprintf('%.10g\n', nAtBest);
for j = 1:4
    fprintf('%.10g\n', bestPerm(j));
end
for j = 1:4
    fprintf('%.10g\n', worstPerm(j));
end
fprintf('%.10g\n', bestPermSales - worstPermSales);
fprintf('%.10g\n', 100 * (bestPermSales ...
    - worstPermSales) / worstPermSales);

% Residuals and structural flags.
chainProfit = margin * expSales(3) ...
    - linkCost * edgesVec(3);
chainCapture = capturePct(expSales(3), ...
    expSales(1), expSales(4));
fprintf('%.10g\n', abs(sum(probVec) - 1));
fprintf('%.10g\n', abs(expSales(3) ...
    + (totalMean - expSales(3)) - totalMean));
fprintf('%.10g\n', abs(expSales(3) ...
    + (totalCap - expSales(3)) - totalCap));
fprintf('%.10g\n', expSales(3) <= expSales(4));
fprintf('%.10g\n', expSales(1) <= expSales(2) ...
    && expSales(2) <= expSales(3) ...
    && expSales(3) <= expSales(4));
fprintf('%.10g\n', abs(chainProfit ...
    - (margin * expSales(3) - linkCost * 8)));
fprintf('%.10g\n', abs(chainCapture ...
    - 100 * (expSales(3) - expSales(1)) ...
    / (expSales(4) - expSales(1))));
fprintf('%.10g\n', abs(probVec' * scenSales(:, 3) ...
    - expSales(3)));
fprintf('%.10g\n', sum(capA) == sum(meanA));
fprintf('%.10g\n', permCount == 24);

function adj = adjFor(idx)
    % Flexibility graph of structure idx:
    % 1 dedicated, 2 pairs, 3 long chain,
    % 4 full.  adj(i, j) = 1 when plant i may
    % build product j.
    adj = zeros(4, 4);
    if idx == 4
        adj = ones(4, 4);
    else
        for i = 1:4
            adj(i, i) = 1;
        end
        if idx == 2
            adj(1, 2) = 1;
            adj(2, 1) = 1;
            adj(3, 4) = 1;
            adj(4, 3) = 1;
        elseif idx == 3
            adj(1, 2) = 1;
            adj(2, 3) = 1;
            adj(3, 4) = 1;
            adj(4, 1) = 1;
        end
    end
end

function sales = scenarioSales(adj, capVec, ...
        demMat, bitsMat)
    % Sales in each of the 16 demand scenarios
    % by the min-cut formula: minimum over plant
    % subsets A (rows of bitsMat) of capacity of
    % plants outside A plus demand of products
    % reachable from A through the graph.
    neigh = zeros(16, 4);
    capComp = zeros(16, 1);
    for a = 1:16
        for j = 1:4
            for i = 1:4
                if bitsMat(a, i) == 1 && adj(i, j) == 1
                    neigh(a, j) = 1;
                end
            end
        end
        comp = 0;
        for i = 1:4
            if bitsMat(a, i) == 0
                comp = comp + capVec(i);
            end
        end
        capComp(a) = comp;
    end
    sales = zeros(16, 1);
    for sc = 1:16
        best = 1e100;
        for a = 1:16
            f = capComp(a);
            for j = 1:4
                if neigh(a, j) == 1
                    f = f + demMat(sc, j);
                end
            end
            if f < best
                best = f;
            end
        end
        sales(sc) = best;
    end
end

function pct = capturePct(sales, dedSales, fullSales)
    % Share of the full-flexibility sales gain
    % over dedicated that a structure captures;
    % 0 by convention when there is no gain.
    if fullSales > dedSales
        pct = 100 * (sales - dedSales) ...
            / (fullSales - dedSales);
    else
        pct = 0;
    end
end
