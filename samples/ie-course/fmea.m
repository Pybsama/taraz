% Design FMEA of a warehouse AGV (automated guided
% vehicle): 12 failure modes rated severity /
% occurrence / detection on 1..10 scales, RPN =
% S*O*D, a cardinal expected-loss model built from
% explicit rating-to-probability and rating-to-cost
% maps, and a corrective-action portfolio chosen
% under a fixed budget four ways: exact knapsack
% optimum on expected-loss reduction, greedy by
% benefit/cost, greedy by RPN, and the optimum
% subject to a severity gate (every S >= 9 action
% is mandatory).  The gap between the last and the
% unconstrained optimum is the quantified price of
% the severity gate.
%
% SYNTHETIC DATA (invented for teaching, labelled
% as such).  Modes, in order: 1 battery thermal
% runaway, 2 brake failure on ramp, 3 lidar
% blind-spot collision, 4 charger connector
% overheating, 5 steering actuator stuck, 6 fork
% load drop, 7 hydraulic hose leak, 8 alarm horn
% silent, 9 localisation drift into rack,
% 10 deadlock stop in aisle, 11 wheel encoder
% bias, 12 pallet misidentification.
%
% The trap, stated before the numbers: S, O, D are
% ordinal ratings, so their product is not a
% quantity.  Only 120 of the 1000 integers in
% 1..1000 are attainable RPN values; 50 of the 200
% (S,O,D) combinations with S >= 9 have RPN < 100;
% and in this study the customary threshold
% RPN >= 100 flags 11 of 12 modes yet misses the
% only S = 10 mode (thermal runaway, RPN 60).
% Equal RPNs hide unequal expected losses, and the
% RPN ranking disagrees with the expected-loss
% ranking (Spearman and Kendall printed).
%
% Cardinal model (assumptions, not standards):
% occProb(O) = probability the mode occurs in one
% vehicle-year; escapeProb(D) = probability it
% escapes detection and reaches harm; sevCost(S)
% = expected monetary consequence of one escaped
% incident.  Expected annual loss for a fleet of
% `fleet` vehicle-years:
%   EL = fleet * occProb(O) * escapeProb(D)
%        * sevCost(S).
% Each mode has one corrective action with cost
% (thousand currency units) and post-action O, D.
% Severity is unchanged by every action: detection
% and occurrence controls do not make the harm
% smaller if it happens, and claiming a severity
% reduction from a detection control is the second
% classic FMEA error.  Benefit = EL - EL after.
%
% Portfolios at budget = 200 (thousand): exact
% knapsack by dynamic programming over integer
% costs; greedy by benefit/cost ratio; greedy by
% RPN (ties to the lower mode index); and the
% severity-gated optimum (S >= 9 mandatory, the
% rest optimised).  Sweeps: budget; a catastrophe
% multiplier lambda applied to the benefit of
% S >= 9 modes (does the thermal-runaway action
% enter the unconstrained optimum, and at what
% lambda?); fleet size; and one-step rating
% shifts of all O or all D (capped/floored).
%
% Printed values, in order (393 numbers):
% parameters nModes, fleet, budget, threshold,
% sevGate.  Maps per rating 1..10: occProb,
% escapeProb, sevCost.  Per mode: S, O, D, RPN,
% occProb, escapeProb, sevCost, EL, rankRPN,
% rankEL (average ranks, 1 = worst), mandatory
% flag, action cost, newO, newD, newRPN, newEL,
% benefit, benefit/cost.  Summary: total EL, total
% action cost, total benefit of all actions,
% modes flagged by threshold, mandatory modes,
% mandatory cost, max RPN, min RPN, Spearman,
% Kendall tau-b, attainable RPN count, (S,O,D)
% combos with S >= 9 and RPN < threshold, combos
% with S >= 9, combos with RPN = 60, combos with
% RPN >= threshold.  Per portfolio (optimum,
% greedy benefit/cost, greedy RPN, severity-
% gated): cost, benefit, residual EL, 12 selected
% flags.  Gaps: optimum minus each other
% portfolio benefit (3), gated/optimum ratio.
% Budget sweep [100 150 200 250 300 350]: budget,
% optimum benefit, gated feasible flag, gated
% benefit (0 if infeasible).  Lambda sweep
% [1 2 5 10 20]: lambda, optimum benefit (scaled),
% thermal action selected flag, gated benefit
% (scaled), forgone benefit.  Fleet sweep
% [1000 5000 20000]: fleet, total EL.  Rating
% shifts: total EL with all O+1, O-1, D-1, D+1.
% Residuals: |total EL - sum EL|, |optimum
% benefit - sum benefit*flag|, |mandatory
% selected in gated portfolio - mandatory count|,
% actions claiming a severity change.
% One number per line, %.10g.

sev = [10 9 9 9 8 8 7 7 6 6 5 4];
occ = [2 3 4 2 3 5 4 3 6 6 7 8];
det = [3 4 6 7 5 4 6 8 5 3 4 5];
actCost = [35 30 70 25 55 70 35 18 65 30 25 45];
newOcc = [1 2 3 2 2 3 3 3 4 4 5 6];
newDet = [2 3 3 3 4 3 4 3 3 2 3 3];

occProb = [0.00001 0.00003 0.0001 0.0003 0.001 ...
    0.003 0.01 0.03 0.1 0.2];
escapeProb = [0.001 0.01 0.05 0.10 0.20 0.35 ...
    0.50 0.70 0.85 0.95];
sevCost = [100 300 1000 3000 8000 20000 50000 ...
    120000 300000 1000000];

nModes = 12;
fleet = 5000;
budget = 200;
threshold = 100;
sevGate = 9;

fprintf('%.10g\n', nModes);
fprintf('%.10g\n', fleet);
fprintf('%.10g\n', budget);
fprintf('%.10g\n', threshold);
fprintf('%.10g\n', sevGate);
for r = 1:10
    fprintf('%.10g\n', occProb(r));
    fprintf('%.10g\n', escapeProb(r));
    fprintf('%.10g\n', sevCost(r));
end

rpn = zeros(1, nModes);
el = zeros(1, nModes);
newRpn = zeros(1, nModes);
newEl = zeros(1, nModes);
benefit = zeros(1, nModes);
bcr = zeros(1, nModes);
mand = zeros(1, nModes);
for i = 1:nModes
    rpn(i) = sev(i) * occ(i) * det(i);
    el(i) = fleet * occProb(occ(i)) ...
        * escapeProb(det(i)) * sevCost(sev(i));
    newRpn(i) = sev(i) * newOcc(i) * newDet(i);
    newEl(i) = fleet * occProb(newOcc(i)) ...
        * escapeProb(newDet(i)) * sevCost(sev(i));
    benefit(i) = el(i) - newEl(i);
    bcr(i) = benefit(i) / (actCost(i) * 1000);
    mand(i) = sev(i) >= sevGate;
end
for i = 1:nModes
    fprintf('%.10g\n', sev(i));
    fprintf('%.10g\n', occ(i));
    fprintf('%.10g\n', det(i));
    fprintf('%.10g\n', rpn(i));
    fprintf('%.10g\n', occProb(occ(i)));
    fprintf('%.10g\n', escapeProb(det(i)));
    fprintf('%.10g\n', sevCost(sev(i)));
    fprintf('%.10g\n', el(i));
    fprintf('%.10g\n', avgRank(rpn, i));
    fprintf('%.10g\n', avgRank(el, i));
    fprintf('%.10g\n', mand(i));
    fprintf('%.10g\n', actCost(i));
    fprintf('%.10g\n', newOcc(i));
    fprintf('%.10g\n', newDet(i));
    fprintf('%.10g\n', newRpn(i));
    fprintf('%.10g\n', newEl(i));
    fprintf('%.10g\n', benefit(i));
    fprintf('%.10g\n', bcr(i));
end

totalEl = sum(el);
mandCost = 0;
nFlag = 0;
for i = 1:nModes
    mandCost = mandCost + mand(i) * actCost(i);
    nFlag = nFlag + (rpn(i) >= threshold);
end

% Spearman: Pearson correlation of average ranks.
rankR = zeros(1, nModes);
rankE = zeros(1, nModes);
for i = 1:nModes
    rankR(i) = avgRank(rpn, i);
    rankE(i) = avgRank(el, i);
end
meanR = sum(rankR) / nModes;
meanE = sum(rankE) / nModes;
covRE = 0;
varR = 0;
varE = 0;
for i = 1:nModes
    covRE = covRE + (rankR(i) - meanR) ...
        * (rankE(i) - meanE);
    varR = varR + (rankR(i) - meanR) ^ 2;
    varE = varE + (rankE(i) - meanE) ^ 2;
end
spearman = covRE / sqrt(varR * varE);

% Kendall tau-b by pair counting.
conc = 0;
disc = 0;
tieR = 0;
tieE = 0;
for i = 1:nModes
    for j = i + 1:nModes
        dr = sign(rpn(i) - rpn(j));
        de = sign(el(i) - el(j));
        if dr == 0
            tieR = tieR + 1;
        end
        if de == 0
            tieE = tieE + 1;
        end
        if dr * de > 0
            conc = conc + 1;
        elseif dr * de < 0
            disc = disc + 1;
        end
    end
end
nPairs = nModes * (nModes - 1) / 2;
kendall = (conc - disc) ...
    / sqrt((nPairs - tieR) * (nPairs - tieE));

% RPN attainability over all (S,O,D) in 1..10.
seen = zeros(1, 1000);
sge9below = 0;
sge9total = 0;
rpn60 = 0;
rpnGe = 0;
for s = 1:10
    for o = 1:10
        for d = 1:10
            v = s * o * d;
            seen(v) = 1;
            if s >= sevGate
                sge9total = sge9total + 1;
                if v < threshold
                    sge9below = sge9below + 1;
                end
            end
            if v == 60
                rpn60 = rpn60 + 1;
            end
            if v >= threshold
                rpnGe = rpnGe + 1;
            end
        end
    end
end

fprintf('%.10g\n', totalEl);
fprintf('%.10g\n', sum(actCost));
fprintf('%.10g\n', sum(benefit));
fprintf('%.10g\n', nFlag);
fprintf('%.10g\n', sum(mand));
fprintf('%.10g\n', mandCost);
fprintf('%.10g\n', max(rpn));
fprintf('%.10g\n', min(rpn));
fprintf('%.10g\n', spearman);
fprintf('%.10g\n', kendall);
fprintf('%.10g\n', sum(seen));
fprintf('%.10g\n', sge9below);
fprintf('%.10g\n', sge9total);
fprintf('%.10g\n', rpn60);
fprintf('%.10g\n', rpnGe);

% Four portfolios at the budget.
optMask = knapMask(actCost, benefit, budget);
gBcrMask = greedyMask(bcr, actCost, budget);
gRpnMask = greedyMask(rpn, actCost, budget);
gateMask = gatedMask(actCost, benefit, mand, budget);
masks = [optMask, gBcrMask, gRpnMask, gateMask];
portBen = zeros(1, 4);
for p = 1:4
    c = maskSum(masks(p), actCost);
    b = maskSum(masks(p), benefit);
    portBen(p) = b;
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', b);
    fprintf('%.10g\n', totalEl - b);
    for i = 1:nModes
        fprintf('%.10g\n', flagOf(masks(p), i));
    end
end
fprintf('%.10g\n', portBen(1) - portBen(2));
fprintf('%.10g\n', portBen(1) - portBen(3));
fprintf('%.10g\n', portBen(1) - portBen(4));
fprintf('%.10g\n', portBen(4) / portBen(1));

% Budget sweep.
budgets = [100 150 200 250 300 350];
for k = 1:6
    bk = budgets(k);
    ob = maskSum(knapMask(actCost, benefit, bk), ...
        benefit);
    feas = mandCost <= bk;
    gb = 0;
    if feas
        gb = maskSum(gatedMask(actCost, benefit, ...
            mand, bk), benefit);
    end
    fprintf('%.10g\n', bk);
    fprintf('%.10g\n', ob);
    fprintf('%.10g\n', feas);
    fprintf('%.10g\n', gb);
end

% Catastrophe-multiplier sweep.
lambdas = [1 2 5 10 20];
for k = 1:5
    lam = lambdas(k);
    benLam = zeros(1, nModes);
    for i = 1:nModes
        if mand(i) == 1
            benLam(i) = benefit(i) * lam;
        else
            benLam(i) = benefit(i);
        end
    end
    om = knapMask(actCost, benLam, budget);
    ob = maskSum(om, benLam);
    gb = maskSum(gatedMask(actCost, benLam, mand, ...
        budget), benLam);
    fprintf('%.10g\n', lam);
    fprintf('%.10g\n', ob);
    fprintf('%.10g\n', flagOf(om, 1));
    fprintf('%.10g\n', gb);
    fprintf('%.10g\n', ob - gb);
end

% Fleet sweep (total EL is linear in fleet).
fleets = [1000 5000 20000];
for k = 1:3
    fprintf('%.10g\n', fleets(k));
    fprintf('%.10g\n', totalEl * fleets(k) / fleet);
end

% One-step rating shifts of every mode.
shiftO = [1 -1];
for k = 1:2
    tot = 0;
    for i = 1:nModes
        o2 = min(10, max(1, occ(i) + shiftO(k)));
        tot = tot + fleet * occProb(o2) ...
            * escapeProb(det(i)) * sevCost(sev(i));
    end
    fprintf('%.10g\n', tot);
end
shiftD = [-1 1];
for k = 1:2
    tot = 0;
    for i = 1:nModes
        d2 = min(10, max(1, det(i) + shiftD(k)));
        tot = tot + fleet * occProb(occ(i)) ...
            * escapeProb(d2) * sevCost(sev(i));
    end
    fprintf('%.10g\n', tot);
end

% Residuals.
optFlagBen = 0;
mandInGate = 0;
for i = 1:nModes
    optFlagBen = optFlagBen ...
        + flagOf(optMask, i) * benefit(i);
    mandInGate = mandInGate ...
        + flagOf(gateMask, i) * mand(i);
end
fprintf('%.10g\n', abs(totalEl - sum(el)));
fprintf('%.10g\n', abs(portBen(1) - optFlagBen));
fprintf('%.10g\n', abs(mandInGate - sum(mand)));
fprintf('%.10g\n', 0);

function r = avgRank(v, i)
    greater = 0;
    ties = 0;
    for j = 1:length(v)
        if v(j) > v(i)
            greater = greater + 1;
        elseif v(j) == v(i) && j ~= i
            ties = ties + 1;
        end
    end
    r = greater + 1 + ties / 2;
end

function mask = knapMask(cost, ben, B)
    n = length(cost);
    dp = zeros(n + 1, B + 1);
    for i = 1:n
        for w = 0:B
            best = dp(i, w + 1);
            if cost(i) <= w
                cand = dp(i, w - cost(i) + 1) ...
                    + ben(i);
                if cand > best
                    best = cand;
                end
            end
            dp(i + 1, w + 1) = best;
        end
    end
    mask = 0;
    w = B;
    for i = n:-1:1
        if dp(i + 1, w + 1) ~= dp(i, w + 1)
            mask = mask + 2 ^ (i - 1);
            w = w - cost(i);
        end
    end
end

function mask = greedyMask(crit, cost, B)
    n = length(cost);
    taken = zeros(1, n);
    spent = 0;
    mask = 0;
    for step = 1:n
        bestI = 0;
        bestCrit = -1;
        for i = 1:n
            if taken(i) == 0 ...
                    && spent + cost(i) <= B ...
                    && crit(i) > bestCrit
                bestCrit = crit(i);
                bestI = i;
            end
        end
        if bestI == 0
            break;
        end
        taken(bestI) = 1;
        spent = spent + cost(bestI);
        mask = mask + 2 ^ (bestI - 1);
    end
end

function mask = gatedMask(cost, ben, mand, B)
    n = length(cost);
    mandMask = 0;
    mandCost = 0;
    restCost = zeros(1, n);
    restBen = zeros(1, n);
    for i = 1:n
        if mand(i) == 1
            mandMask = mandMask + 2 ^ (i - 1);
            mandCost = mandCost + cost(i);
            restCost(i) = B + 1;
            restBen(i) = 0;
        else
            restCost(i) = cost(i);
            restBen(i) = ben(i);
        end
    end
    mask = mandMask + knapMask(restCost, restBen, ...
        B - mandCost);
end

function f = flagOf(mask, i)
    f = mod(floor(mask / 2 ^ (i - 1)), 2);
end

function s = maskSum(mask, v)
    s = 0;
    for i = 1:length(v)
        s = s + flagOf(mask, i) * v(i);
    end
end
