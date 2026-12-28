% Two-stage stochastic programming for capacity
% planning with recourse: how much shared capacity
% to install before demand is known, and what the
% stochastic solution is worth against planning on
% mean demand.  After Birge and Louveaux,
% Introduction to Stochastic Programming (2011),
% ch. 1-2: the recourse problem, the wait-and-see
% value WS, the expected-value problem EV, its
% evaluation EEV, the value of the stochastic
% solution VSS = EEV - RP and the expected value
% of perfect information EVPI = RP - WS, where RP
% is the recourse (here-and-now) optimum.
%
% Model.  Two products share one plant.  First
% stage, before demand is known: install integer
% capacity K at cost cK per unit.  Second stage,
% per demand scenario s with probability pr(s):
% produce x(i,s) in house at unit cost cP(i),
% outsource y(i,s) at cO(i) up to a cap Y(i), or
% short z(i,s) at penalty cS(i), with
% x(1,s) + x(2,s) <= K and x + y + z = demand for
% each product.  Five scenarios, low to high, the
% two product demands moving together (perfectly
% correlated in the base case; a reversed pairing
% with the same marginals is priced below as the
% correlation sensitivity).  Parameters are
% synthetic teaching values.
%
% Solution.  For fixed K the recourse problem is
% a linear program with one coupling constraint,
% solved exactly by marginal tiers: with no
% capacity a product outsources up to its cap if
% cO < cS and shorts the rest, so the first
% max(D - Y, 0) units of in-house production
% displace shortage (saving cS - cP each) and the
% next min(D, Y) units displace the cheaper of
% outsourcing and shortage (saving
% min(cO, cS) - cP each).  Capacity goes to the
% highest-saving tier first, and only to tiers
% with positive saving.  Expected total cost is
% convex piecewise linear in K (the marginal
% saving of capacity is a probability-weighted
% average of tier savings taken in decreasing
% order), so its first difference is
% nondecreasing and the exact integer optimum is
% the smallest K with cost(K + 1) >= cost(K),
% found by binary search on that difference over
% K = 0..450.  The EV problem replaces both
% demands by their means and re-optimises K; EEV
% evaluates that K under the true scenarios.  WS
% optimises K separately inside each scenario.
%
% Printed values, in order (180 numbers):
% cK, cP1, cP2, cO1, cO2, cS1, cS2, Y1, Y2;
% probabilities (5); demands A (5), demands B (5);
% mean demand A, B, total; RP optimum K, RP cost,
% capacity cost, expected recourse cost, expected
% production / outsourcing / shortage cost; per
% scenario at K*: total cost, xA, xB, yA, yB, zA,
% zB (5 x 7); expected shortage A, B, fill rate A,
% B, probability of any shortage, worst scenario
% cost, CVaR at 90% (mean of the worst 10% tail);
% K from the EV problem, EV objective, EEV, VSS,
% VSS / RP, WS, EVPI, EVPI / RP, wait-and-see K
% per scenario (5); benchmarks K in
% [0 150 200 240 270 350]: K, expected cost, gap
% to RP, relative gap; certificate: cost at
% K* - 1, cost at K* + 1, saving of the last unit
% installed, extra cost of one more unit, minimum
% second difference of expected cost on
% K = 1..349, convexity flag; sweeps, each row
% parameter, optimal K, optimal cost: capacity
% cost cK in [10 20 30 45 70], shortage-penalty
% multiplier in [0.5 1 1.5 2], mean-preserving
% demand spread factor in [0 0.5 1 1.5] (scenario
% demands mean + f (demand - mean)), outsourcing
% cap multiplier in [0 0.5 1 2]; reversed-pairing
% (negative correlation) optimal K, cost, saving
% against the base case; probability-shift case
% (0.05 moved from the lowest to the highest
% scenario) optimal K, cost; residuals: sum of
% probabilities - 1, largest demand-balance
% residual at K*, RP - (capacity + recourse),
% flag WS <= RP, flag RP <= EEV.
% One number per line, %.10g.

cK = 30;
cP1 = 40;
cP2 = 55;
cO1 = 95;
cO2 = 130;
cS1 = 160;
cS2 = 240;
Y1 = 30;
Y2 = 20;
par = [cK cP1 cP2 cO1 cO2 cS1 cS2 Y1 Y2];
pr = [0.15 0.25 0.30 0.20 0.10];
DA = [80 110 140 175 220];
DB = [40 55 70 95 130];

for i = 1:9
    fprintf('%.10g\n', par(i));
end
for s = 1:5
    fprintf('%.10g\n', pr(s));
end
for s = 1:5
    fprintf('%.10g\n', DA(s));
end
for s = 1:5
    fprintf('%.10g\n', DB(s));
end
meanA = 0;
meanB = 0;
for s = 1:5
    meanA = meanA + pr(s) * DA(s);
    meanB = meanB + pr(s) * DB(s);
end
fprintf('%.10g\n', meanA);
fprintf('%.10g\n', meanB);
fprintf('%.10g\n', meanA + meanB);

% Expected cost on the integer grid, reused for
% the optimum, the benchmarks and the convexity
% certificate.
costs = zeros(1, 351);
for K = 0:350
    costs(K + 1) = totalCost(K, DA, DB, pr, par);
end
sol = solveK(DA, DB, pr, par);
Kstar = sol(1);
RP = sol(2);

% Scenario detail and expected components at K*.
expRec = 0;
expProd = 0;
expOut = 0;
expShort = 0;
expZA = 0;
expZB = 0;
pShort = 0;
worst = 0;
maxBal = 0;
scenTot = zeros(1, 5);
detail = zeros(5, 7);
for s = 1:5
    r = recourse(Kstar, DA(s), DB(s), par);
    scenTot(s) = cK * Kstar + r(1);
    detail(s, 1) = scenTot(s);
    detail(s, 2) = r(2);
    detail(s, 3) = r(3);
    detail(s, 4) = r(4);
    detail(s, 5) = r(5);
    detail(s, 6) = r(6);
    detail(s, 7) = r(7);
    expRec = expRec + pr(s) * r(1);
    expProd = expProd + pr(s) * r(8);
    expOut = expOut + pr(s) * r(9);
    expShort = expShort + pr(s) * r(10);
    expZA = expZA + pr(s) * r(6);
    expZB = expZB + pr(s) * r(7);
    if r(6) + r(7) > 0
        pShort = pShort + pr(s);
    end
    if scenTot(s) > worst
        worst = scenTot(s);
    end
    balA = abs(r(2) + r(4) + r(6) - DA(s));
    balB = abs(r(3) + r(5) + r(7) - DB(s));
    if balA > maxBal
        maxBal = balA;
    end
    if balB > maxBal
        maxBal = balB;
    end
end
fprintf('%.10g\n', Kstar);
fprintf('%.10g\n', RP);
fprintf('%.10g\n', cK * Kstar);
fprintf('%.10g\n', expRec);
fprintf('%.10g\n', expProd);
fprintf('%.10g\n', expOut);
fprintf('%.10g\n', expShort);
for s = 1:5
    for j = 1:7
        fprintf('%.10g\n', detail(s, j));
    end
end
fprintf('%.10g\n', expZA);
fprintf('%.10g\n', expZB);
fprintf('%.10g\n', 1 - expZA / meanA);
fprintf('%.10g\n', 1 - expZB / meanB);
fprintf('%.10g\n', pShort);
fprintf('%.10g\n', worst);
fprintf('%.10g\n', cvarTail(scenTot, pr, 0.10));

% EV problem, EEV, VSS; WS and EVPI.
evSol = solveK([meanA], [meanB], [1], par);
KEV = evSol(1);
EEV = totalCost(KEV, DA, DB, pr, par);
WS = 0;
wsK = zeros(1, 5);
for s = 1:5
    wsSol = solveK([DA(s)], [DB(s)], [1], par);
    wsK(s) = wsSol(1);
    WS = WS + pr(s) * wsSol(2);
end
fprintf('%.10g\n', KEV);
fprintf('%.10g\n', evSol(2));
fprintf('%.10g\n', EEV);
fprintf('%.10g\n', EEV - RP);
fprintf('%.10g\n', (EEV - RP) / RP);
fprintf('%.10g\n', WS);
fprintf('%.10g\n', RP - WS);
fprintf('%.10g\n', (RP - WS) / RP);
for s = 1:5
    fprintf('%.10g\n', wsK(s));
end

% Benchmark capacities.
benchK = [0 150 200 240 270 350];
for b = 1:6
    bc = costs(benchK(b) + 1);
    fprintf('%.10g\n', benchK(b));
    fprintf('%.10g\n', bc);
    fprintf('%.10g\n', bc - RP);
    fprintf('%.10g\n', bc / RP - 1);
end

% Neighbourhood and convexity certificate.
fprintf('%.10g\n', costs(Kstar));
fprintf('%.10g\n', costs(Kstar + 2));
fprintf('%.10g\n', costs(Kstar) - RP);
fprintf('%.10g\n', costs(Kstar + 2) - RP);
minSecond = costs(1) - 2 * costs(2) + costs(3);
for K = 1:349
    sd = costs(K) - 2 * costs(K + 1) + costs(K + 2);
    if sd < minSecond
        minSecond = sd;
    end
end
fprintf('%.10g\n', minSecond);
fprintf('%.10g\n', minSecond >= -1e-9);

% Capacity-cost sweep.
cks = [10 20 30 45 70];
for i = 1:5
    p2 = par;
    p2(1) = cks(i);
    r = solveK(DA, DB, pr, p2);
    fprintf('%.10g\n', cks(i));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
end

% Shortage-penalty multiplier sweep.  At 0.5 the
% penalties (80, 120) fall below the outsourcing
% prices (95, 130), so outsourcing is never used
% and shortage is taken first; the tier rule
% handles the flipped order.
mults = [0.5 1 1.5 2];
for i = 1:4
    p2 = par;
    p2(6) = cS1 * mults(i);
    p2(7) = cS2 * mults(i);
    r = solveK(DA, DB, pr, p2);
    fprintf('%.10g\n', mults(i));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
end

% Mean-preserving demand-spread sweep.
spreads = [0 0.5 1 1.5];
for i = 1:4
    DAf = zeros(1, 5);
    DBf = zeros(1, 5);
    for s = 1:5
        DAf(s) = meanA + spreads(i) * (DA(s) - meanA);
        DBf(s) = meanB + spreads(i) * (DB(s) - meanB);
    end
    r = solveK(DAf, DBf, pr, par);
    fprintf('%.10g\n', spreads(i));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
end

% Outsourcing-cap multiplier sweep.
ymults = [0 0.5 1 2];
for i = 1:4
    p2 = par;
    p2(8) = Y1 * ymults(i);
    p2(9) = Y2 * ymults(i);
    r = solveK(DA, DB, pr, p2);
    fprintf('%.10g\n', ymults(i));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
end

% Reversed pairing: same marginals, demands move
% against each other instead of together.
DBneg = [130 95 70 55 40];
rNeg = solveK(DA, DBneg, pr, par);
fprintf('%.10g\n', rNeg(1));
fprintf('%.10g\n', rNeg(2));
fprintf('%.10g\n', RP - rNeg(2));

% Probability shift toward the highest scenario.
prShift = [0.10 0.25 0.30 0.20 0.15];
rShift = solveK(DA, DB, prShift, par);
fprintf('%.10g\n', rShift(1));
fprintf('%.10g\n', rShift(2));

% Residuals.
probSum = 0;
for s = 1:5
    probSum = probSum + pr(s);
end
fprintf('%.10g\n', probSum - 1);
fprintf('%.10g\n', maxBal);
fprintf('%.10g\n', RP - (cK * Kstar + expRec));
fprintf('%.10g\n', WS <= RP);
fprintf('%.10g\n', RP <= EEV);

function r = recourse(K, dA, dB, par)
    % Exact recourse by marginal tiers, highest
    % saving first, positive-saving tiers only.
    % Returns [cost xA xB yA yB zA zB prodCost
    % outCost shortCost].
    sav = zeros(1, 4);
    wid = zeros(1, 4);
    prod = zeros(1, 4);
    sav(1) = par(6) - par(2);
    wid(1) = max(dA - par(8), 0);
    prod(1) = 1;
    sav(2) = min(par(4), par(6)) - par(2);
    wid(2) = min(dA, par(8));
    prod(2) = 1;
    sav(3) = par(7) - par(3);
    wid(3) = max(dB - par(9), 0);
    prod(3) = 2;
    sav(4) = min(par(5), par(7)) - par(3);
    wid(4) = min(dB, par(9));
    prod(4) = 2;
    for i = 1:3
        for j = 1:4 - i
            if sav(j) < sav(j + 1)
                tmp = sav(j);
                sav(j) = sav(j + 1);
                sav(j + 1) = tmp;
                tmp = wid(j);
                wid(j) = wid(j + 1);
                wid(j + 1) = tmp;
                tmp = prod(j);
                prod(j) = prod(j + 1);
                prod(j + 1) = tmp;
            end
        end
    end
    xA = 0;
    xB = 0;
    rem = K;
    for t = 1:4
        if sav(t) > 0
            a = min(wid(t), rem);
            if prod(t) == 1
                xA = xA + a;
            else
                xB = xB + a;
            end
            rem = rem - a;
        end
    end
    if par(4) < par(6)
        yA = min(par(8), dA - xA);
    else
        yA = 0;
    end
    if par(5) < par(7)
        yB = min(par(9), dB - xB);
    else
        yB = 0;
    end
    zA = dA - xA - yA;
    zB = dB - xB - yB;
    prodCost = par(2) * xA + par(3) * xB;
    outCost = par(4) * yA + par(5) * yB;
    shortCost = par(6) * zA + par(7) * zB;
    r = [prodCost + outCost + shortCost, xA, xB, ...
        yA, yB, zA, zB, prodCost, outCost, ...
        shortCost];
end

function c = totalCost(K, DA, DB, pr, par)
    c = par(1) * K;
    for s = 1:length(pr)
        r = recourse(K, DA(s), DB(s), par);
        c = c + pr(s) * r(1);
    end
end

function r = solveK(DA, DB, pr, par)
    % Exact integer optimum by binary search on
    % the first difference of the convex expected
    % cost; ties keep the smaller capacity.  The
    % bracket 0..450 contains every optimum in
    % this script (largest total scenario demand
    % under the widest spread is below 420, and
    % capacity beyond total demand only adds
    % cost).
    lo = 0;
    hi = 450;
    while lo < hi
        mid = floor((lo + hi) / 2);
        if totalCost(mid + 1, DA, DB, pr, par) ...
                < totalCost(mid, DA, DB, pr, par)
            lo = mid + 1;
        else
            hi = mid;
        end
    end
    r = [lo, totalCost(lo, DA, DB, pr, par)];
end

function v = cvarTail(tot, pr, tail)
    % Mean of the worst `tail` probability mass of
    % scenario total costs, splitting the boundary
    % scenario if needed.
    t = tot;
    p = pr;
    for i = 1:4
        for j = 1:5 - i
            if t(j) < t(j + 1)
                tmp = t(j);
                t(j) = t(j + 1);
                t(j + 1) = tmp;
                tmp = p(j);
                p(j) = p(j + 1);
                p(j + 1) = tmp;
            end
        end
    end
    acc = 0;
    mass = 0;
    for s = 1:5
        take = min(p(s), tail - mass);
        if take > 0
            acc = acc + take * t(s);
            mass = mass + take;
        end
    end
    v = acc / tail;
end
