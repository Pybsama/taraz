% Optimal burn-in screening: how long to run every
% unit before shipment so that weak units fail in
% the chamber instead of under warranty, and when
% burn-in is not worth doing at all.  After the
% mixed-population burn-in literature (e.g.
% Kuo and Kuo, "Facing the headaches of early
% failures: a state-of-the-art review of burn-in
% decisions", Proceedings of the IEEE 71(11),
% 1257-1266, 1983; Block and Savits on burn-in
% for mixed populations): a fraction p of units
% is defective with a high constant hazard, the
% rest are good with a low one, so the population
% hazard falls with age and screening by survival
% works -- at a price in chamber time, scrapped
% good units and delayed shipment.  This workflow
% is absent from the other samples: reliability.m
% allocates redundant units, replace.m and
% prevmaint.m maintain units already in service,
% and acceptsamp.m samples lots; here every unit
% is aged before sale and the decision is the
% screening duration itself, its break-even
% thresholds, and whether a bench test beats it.
%
% Model.  A unit is defective with probability p
% and then has exponential lifetime with rate ld
% (mean 1/ld hours); with probability 1 - p it is
% good, rate lg << ld.  Burn-in runs each unit for
% t hours; failures during burn-in are scrapped,
% survivors ship with a warranty of W hours.
% Costs, per unit started: manufacturing cm,
% chamber operation cb per hour actually spent
% in burn-in (expected cb * E[min(T, t)]), scrap
% handling cs per burn-in failure, and field
% failure cost cf per shipped unit that fails
% within warranty.  With S(t) the survival
% probability to shipment and G(t) = S(t) -
% S(t + W) the probability a started unit fails
% in the warranty window, the cost per shipped
% unit is
%   C(t) = [cm + cb E[min(T,t)] + cs (1 - S(t))
%           + cf G(t)] / S(t).
% Dividing by S(t) is the point most often
% fumbled: scrapped units must be replaced by
% extra starts, so every cost is carried by the
% survivors.  The defective share among survivors
% (the escape rate) is p exp(-ld t) / S(t), the
% warranty failure probability of a shipped unit
% is F(t) = G(t) / S(t), and the population
% hazard h(t) = -S'(t) / S(t) falls from
% p ld + (1 - p) lg toward lg: burn-in buys a
% lower hazard, never below the good-unit rate.
%
% Optimisation.  C'(t) = [N'(t) + C(t) f(t)] /
% S(t) with N the numerator above and f = -S';
% the script checks the sign of C'(0) first (if
% non-negative, no burn-in is optimal and t* = 0
% exactly) and otherwise minimises C by golden
% section on [0, 2000].  Break-even thresholds --
% the field cost, chamber rate and defective
% fraction at which C'(0) = 0 and burn-in stops
% paying -- are found by bisection on C'(0).
% The bench-test alternative is costed the same
% way per shipped unit: a perfect test that
% removes every defective and no good unit, and
% an imperfect test with sensitivity 0.90 and
% specificity 0.98 (scrapped units pay cs, as in
% burn-in); each has a break-even test price
% against optimal burn-in.  Robustness re-prices
% the planned t* when the true defective fraction
% differs from the assumed one, against
% re-optimising.  Capacity uses Little's law:
% starts per day times mean chamber hours per
% start over 24 is mean chamber occupancy.
%
% Base parameters are synthetic teaching values:
% p = 0.06, ld = 0.008/h (mean 125 h), lg =
% 0.00001/h (mean 100000 h), W = 3000 h, cm = 50,
% cb = 0.02/h, cs = 8, cf = 400.
%
% Printed values, in order (304 numbers):
% parameters and no-burn-in baseline: p, ld, lg,
% W, cm, cb, cs, cf, mean defective life, mean
% good life, hazard at 0, S(0), defective share
% at 0, warranty failure probability at 0, field
% cost per shipped unit at 0, C(0) (16);
% optimum: t*, t* in days, C(t*), saving against
% C(0), saving percent, S(t*), defective share
% among survivors, warranty failure probability,
% E[min(T, t*)], hazard at t*, mean residual
% life of a survivor, median residual life,
% starts per 1000 shipped, chamber-hours per
% 1000 shipped, warranty claims per 1000 shipped,
% defective escapes per 1000 shipped, defectives
% caught per 1000 started, good units scrapped
% per 1000 started, good units scrapped per 1000
% shipped, burn-in failures per 1000 started,
% yield loss percent, good-unit-only warranty
% failure probability (the floor F cannot cross)
% (22);
% cost decomposition per shipped unit at t*:
% manufacturing, chamber, scrap, field, their
% sum, and the four shares in percent (9);
% fixed-duration policies t in [0 24 48 96 168
% 336 500 1000], each t, S(t), defective share,
% warranty failure probability, C(t), excess
% over C(t*) in percent (8 x 6);
% rounding t* to 8-hour shifts [240 248 256 264
% 272], each t, C(t), penalty, penalty percent
% (5 x 4), then the best shift and its penalty
% percent (2);
% sensitivity, each row the varied value, t*,
% C(t*), C(0), saving percent: defective
% fraction p in [0.01 0.02 0.03 0.06 0.09 0.12]
% (6 x 5); field cost cf in [100 150 250 400
% 800] (5 x 5); chamber rate cb in [0.005 0.01
% 0.02 0.04 0.08 0.16] (6 x 5); defective rate
% ld in [0.002 0.004 0.008 0.016 0.032] (5 x 5);
% warranty W in [500 1000 3000 8000] (4 x 5);
% break-even thresholds: field cost, chamber
% rate and defective fraction at which C'(0) = 0,
% then C'(0) itself at the base parameters (4);
% bench test: perfect-test break-even price,
% perfect-test cost per shipped at price 3, its
% saving percent against optimal burn-in;
% imperfect test sensitivity, specificity,
% shipped fraction, defective share among
% shipped, warranty failure probability, cost
% per shipped at price 3, break-even price (10);
% robustness to the defective fraction: true p
% in [0.02 0.04 0.06 0.09 0.12], each true p,
% cost of the planned t*, cost re-optimised,
% regret percent, re-optimised t (5 x 5);
% chamber capacity at 40 shipped per day:
% demand, starts per day, mean occupancy by
% Little's law, sockets for 85 percent mean
% utilisation, utilisation percent at that many
% sockets, chamber-hours per day (6);
% residuals and flags: |central-difference C'(t*)|
% with step 0.01, integer-grid argmin of C on
% 0..1000, its distance from t*, decomposition
% sum minus C(t*), perfect-test cost at its
% break-even price minus C(t*), imperfect-test
% cost at its break-even price minus C(t*),
% C'(0) at the three break-even thresholds,
% hazard strictly falling flag (h(0) > h(t*) >
% lg), defective share reduced flag, warranty
% failure above the good-unit floor flag (12).
% One number per line, %.10g.

par = [0.06, 0.008, 0.00001, 3000, 50, 0.02, 8, 400];
p = par(1);
ld = par(2);
lg = par(3);
W = par(4);
cm = par(5);
cb = par(6);
cs = par(7);
cf = par(8);

c0 = costT(0, par);
fprintf('%.10g\n', p);
fprintf('%.10g\n', ld);
fprintf('%.10g\n', lg);
fprintf('%.10g\n', W);
fprintf('%.10g\n', cm);
fprintf('%.10g\n', cb);
fprintf('%.10g\n', cs);
fprintf('%.10g\n', cf);
fprintf('%.10g\n', 1 / ld);
fprintf('%.10g\n', 1 / lg);
fprintf('%.10g\n', hazT(0, par));
fprintf('%.10g\n', survT(0, par));
fprintf('%.10g\n', postT(0, par));
fprintf('%.10g\n', fieldT(0, par));
fprintf('%.10g\n', cf * fieldT(0, par));
fprintf('%.10g\n', c0);

% Optimum and what it buys.
tStar = optT(par);
cStar = costT(tStar, par);
sStar = survT(tStar, par);
postStar = postT(tStar, par);
fStar = fieldT(tStar, par);
eminStar = eminT(tStar, par);
fprintf('%.10g\n', tStar);
fprintf('%.10g\n', tStar / 24);
fprintf('%.10g\n', cStar);
fprintf('%.10g\n', c0 - cStar);
fprintf('%.10g\n', 100 * (c0 - cStar) / c0);
fprintf('%.10g\n', sStar);
fprintf('%.10g\n', postStar);
fprintf('%.10g\n', fStar);
fprintf('%.10g\n', eminStar);
fprintf('%.10g\n', hazT(tStar, par));
fprintf('%.10g\n', meanResidT(tStar, par));
fprintf('%.10g\n', medianResidT(tStar, par));
fprintf('%.10g\n', 1000 / sStar);
fprintf('%.10g\n', 1000 * eminStar / sStar);
fprintf('%.10g\n', 1000 * fStar);
fprintf('%.10g\n', 1000 * postStar);
fprintf('%.10g\n', 1000 * p * (1 - exp(-ld * tStar)));
fprintf('%.10g\n', 1000 * (1 - p) * (1 - exp(-lg * tStar)));
fprintf('%.10g\n', 1000 * (1 - p) * (1 - exp(-lg * tStar)) / sStar);
fprintf('%.10g\n', 1000 * (1 - sStar));
fprintf('%.10g\n', 100 * (1 - sStar));
fprintf('%.10g\n', 1 - exp(-lg * W));

% Cost decomposition per shipped unit at t*.
compMfg = cm / sStar;
compChamber = cb * eminStar / sStar;
compScrap = cs * (1 - sStar) / sStar;
compField = cf * fStar;
compSum = compMfg + compChamber + compScrap + compField;
fprintf('%.10g\n', compMfg);
fprintf('%.10g\n', compChamber);
fprintf('%.10g\n', compScrap);
fprintf('%.10g\n', compField);
fprintf('%.10g\n', compSum);
fprintf('%.10g\n', 100 * compMfg / cStar);
fprintf('%.10g\n', 100 * compChamber / cStar);
fprintf('%.10g\n', 100 * compScrap / cStar);
fprintf('%.10g\n', 100 * compField / cStar);

% Fixed-duration policies.
polT = [0, 24, 48, 96, 168, 336, 500, 1000];
for i = 1:length(polT)
    t = polT(i);
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', survT(t, par));
    fprintf('%.10g\n', postT(t, par));
    fprintf('%.10g\n', fieldT(t, par));
    fprintf('%.10g\n', costT(t, par));
    fprintf('%.10g\n', 100 * (costT(t, par) / cStar - 1));
end

% Rounding to whole 8-hour shifts.
shiftT = [240, 248, 256, 264, 272];
bestShift = shiftT(1);
bestShiftCost = costT(shiftT(1), par);
for i = 1:length(shiftT)
    t = shiftT(i);
    ct = costT(t, par);
    if ct < bestShiftCost
        bestShiftCost = ct;
        bestShift = t;
    end
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', ct);
    fprintf('%.10g\n', ct - cStar);
    fprintf('%.10g\n', 100 * (ct / cStar - 1));
end
fprintf('%.10g\n', bestShift);
fprintf('%.10g\n', 100 * (bestShiftCost / cStar - 1));

% Sensitivity: one parameter at a time.
sensIdx = [1, 8, 6, 2, 4];
sensVals1 = [0.01, 0.02, 0.03, 0.06, 0.09, 0.12];
sensVals2 = [100, 150, 250, 400, 800];
sensVals3 = [0.005, 0.01, 0.02, 0.04, 0.08, 0.16];
sensVals4 = [0.002, 0.004, 0.008, 0.016, 0.032];
sensVals5 = [500, 1000, 3000, 8000];
for blk = 1:5
    if blk == 1
        vals = sensVals1;
    elseif blk == 2
        vals = sensVals2;
    elseif blk == 3
        vals = sensVals3;
    elseif blk == 4
        vals = sensVals4;
    else
        vals = sensVals5;
    end
    for i = 1:length(vals)
        par2 = par;
        par2(sensIdx(blk)) = vals(i);
        tt = optT(par2);
        fprintf('%.10g\n', vals(i));
        fprintf('%.10g\n', tt);
        fprintf('%.10g\n', costT(tt, par2));
        fprintf('%.10g\n', costT(0, par2));
        fprintf('%.10g\n', 100 * (1 - costT(tt, par2) / costT(0, par2)));
    end
end

% Break-even thresholds: C'(0) = 0.
cfBe = thresh(par, 8, 1, 400);
cbBe = thresh(par, 6, 0.02, 1);
pBe = thresh(par, 1, 0.0001, 0.06);
fprintf('%.10g\n', cfBe);
fprintf('%.10g\n', cbBe);
fprintf('%.10g\n', pBe);
fprintf('%.10g\n', derivT(0, par));

% Bench test instead of burn-in.  Perfect test:
% shipped fraction 1 - p, warranty failure the
% good-unit floor.  Imperfect: sensitivity 0.90,
% specificity 0.98, scrapped units pay cs.
fGood = 1 - exp(-lg * W);
ciBePerf = (cStar - cf * fGood) * (1 - p) - cm;
cPerf3 = (cm + 3) / (1 - p) + cf * fGood;
fprintf('%.10g\n', ciBePerf);
fprintf('%.10g\n', cPerf3);
fprintf('%.10g\n', 100 * (1 - cPerf3 / cStar));
sens = 0.90;
spec = 0.98;
shipImp = p * (1 - sens) + (1 - p) * spec;
postImp = p * (1 - sens) / shipImp;
fImp = (p * (1 - sens) * (1 - exp(-ld * W)) ...
    + (1 - p) * spec * fGood) / shipImp;
cImp3 = (cm + 3 + cs * (1 - shipImp)) / shipImp + cf * fImp;
ciBeImp = (cStar - cf * fImp) * shipImp - cm - cs * (1 - shipImp);
fprintf('%.10g\n', sens);
fprintf('%.10g\n', spec);
fprintf('%.10g\n', shipImp);
fprintf('%.10g\n', postImp);
fprintf('%.10g\n', fImp);
fprintf('%.10g\n', cImp3);
fprintf('%.10g\n', ciBeImp);

% Robustness: planned t* under a wrong p.
robP = [0.02, 0.04, 0.06, 0.09, 0.12];
for i = 1:length(robP)
    par2 = par;
    par2(1) = robP(i);
    tt = optT(par2);
    cPlan = costT(tStar, par2);
    cRe = costT(tt, par2);
    fprintf('%.10g\n', robP(i));
    fprintf('%.10g\n', cPlan);
    fprintf('%.10g\n', cRe);
    fprintf('%.10g\n', 100 * (cPlan / cRe - 1));
    fprintf('%.10g\n', tt);
end

% Chamber capacity by Little's law.
demand = 40;
startsDay = demand / sStar;
occupancy = startsDay * eminStar / 24;
sockets = ceil(occupancy / 0.85);
fprintf('%.10g\n', demand);
fprintf('%.10g\n', startsDay);
fprintf('%.10g\n', occupancy);
fprintf('%.10g\n', sockets);
fprintf('%.10g\n', 100 * occupancy / sockets);
fprintf('%.10g\n', startsDay * eminStar);

% Residuals and flags.
derivCd = (costT(tStar + 0.01, par) ...
    - costT(tStar - 0.01, par)) / 0.02;
gridBest = 0;
gridCost = costT(0, par);
for t = 1:1000
    ct = costT(t, par);
    if ct < gridCost
        gridCost = ct;
        gridBest = t;
    end
end
parCf = par;
parCf(8) = cfBe;
parCb = par;
parCb(6) = cbBe;
parP = par;
parP(1) = pBe;
fprintf('%.10g\n', abs(derivCd));
fprintf('%.10g\n', gridBest);
fprintf('%.10g\n', abs(gridBest - tStar));
fprintf('%.10g\n', compSum - cStar);
fprintf('%.10g\n', (cm + ciBePerf) / (1 - p) + cf * fGood - cStar);
fprintf('%.10g\n', (cm + ciBeImp + cs * (1 - shipImp)) / shipImp ...
    + cf * fImp - cStar);
fprintf('%.10g\n', derivT(0, parCf));
fprintf('%.10g\n', derivT(0, parCb));
fprintf('%.10g\n', derivT(0, parP));
fprintf('%.10g\n', (hazT(0, par) > hazT(tStar, par)) ...
    && (hazT(tStar, par) > lg));
fprintf('%.10g\n', postStar < p);
fprintf('%.10g\n', fStar > fGood);

function s = survT(t, par)
    s = par(1) * exp(-par(2) * t) ...
        + (1 - par(1)) * exp(-par(3) * t);
end

function q = postT(t, par)
    q = par(1) * exp(-par(2) * t) / survT(t, par);
end

function f = fieldT(t, par)
    % Warranty failure probability of a shipped
    % unit: G(t) / S(t), G = S(t) - S(t + W).
    f = (survT(t, par) - survT(t + par(4), par)) ...
        / survT(t, par);
end

function e = eminT(t, par)
    % E[min(T, t)] for the two-rate mixture.
    e = par(1) * (1 - exp(-par(2) * t)) / par(2) ...
        + (1 - par(1)) * (1 - exp(-par(3) * t)) / par(3);
end

function h = hazT(t, par)
    f = par(1) * par(2) * exp(-par(2) * t) ...
        + (1 - par(1)) * par(3) * exp(-par(3) * t);
    h = f / survT(t, par);
end

function c = costT(t, par)
    % Cost per shipped unit.
    s = survT(t, par);
    g = s - survT(t + par(4), par);
    c = (par(5) + par(6) * eminT(t, par) ...
        + par(7) * (1 - s) + par(8) * g) / s;
end

function d = derivT(t, par)
    % C'(t) = [N'(t) + C(t) f(t)] / S(t).
    f = par(1) * par(2) * exp(-par(2) * t) ...
        + (1 - par(1)) * par(3) * exp(-par(3) * t);
    fW = par(1) * par(2) * exp(-par(2) * (t + par(4))) ...
        + (1 - par(1)) * par(3) * exp(-par(3) * (t + par(4)));
    nPrime = par(6) * survT(t, par) + par(7) * f ...
        + par(8) * (fW - f);
    d = (nPrime + costT(t, par) * f) / survT(t, par);
end

function t = optT(par)
    % Golden-section minimiser of C on [0, 2000];
    % exactly 0 when C'(0) >= 0.
    if derivT(0, par) >= 0
        t = 0;
        return;
    end
    a = 0;
    b = 2000;
    gr = (sqrt(5) - 1) / 2;
    c = b - gr * (b - a);
    d = a + gr * (b - a);
    fc = costT(c, par);
    fd = costT(d, par);
    for i = 1:300
        if fc < fd
            b = d;
            d = c;
            fd = fc;
            c = b - gr * (b - a);
            fc = costT(c, par);
        else
            a = c;
            c = d;
            fc = fd;
            d = a + gr * (b - a);
            fd = costT(d, par);
        end
    end
    t = (a + b) / 2;
end

function x = thresh(par, idx, lo, hi)
    % Bisection on C'(0) = 0 over par(idx) in
    % [lo, hi]; monotone either way.
    parLo = par;
    parLo(idx) = lo;
    fLo = derivT(0, parLo);
    for i = 1:200
        mid = (lo + hi) / 2;
        parMid = par;
        parMid(idx) = mid;
        fMid = derivT(0, parMid);
        if (fMid > 0) == (fLo > 0)
            lo = mid;
            fLo = fMid;
        else
            hi = mid;
        end
    end
    x = (lo + hi) / 2;
end

function m = meanResidT(t, par)
    % E[T - t | T > t] for the mixture.
    m = (par(1) * exp(-par(2) * t) / par(2) ...
        + (1 - par(1)) * exp(-par(3) * t) / par(3)) ...
        / survT(t, par);
end

function m = medianResidT(t, par)
    % Bisection on S(t + m) = S(t) / 2.
    target = survT(t, par) / 2;
    lo = 0;
    hi = 1;
    while survT(t + hi, par) > target
        hi = hi * 2;
    end
    for i = 1:200
        mid = (lo + hi) / 2;
        if survT(t + mid, par) > target
            lo = mid;
        else
            hi = mid;
        end
    end
    m = (lo + hi) / 2;
end
