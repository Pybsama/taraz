% Bass diffusion: how a new product spreads
% through a fixed market by innovation and
% imitation, when its sales peak, what a
% campaign that doubles the innovation rate
% is worth, and how badly the model fails
% when it is fitted too early or the market
% itself moves.  The course set had
% forecasting, a newsvendor with pricing
% and assortment choice, but no diffusion
% model: no S-curve adoption, no peak-time
% formula, no parameter estimation from
% early sales.  This is it.
%
% References: Bass (1969), "A new product
% growth model for consumer durables",
% Management Science 15, 215-227; Sultan,
% Farley and Lehmann (1990), meta-analysis
% of Bass parameters (typical p near 0.03,
% q near 0.38); Mahajan, Muller and Bass
% (1990), "New product diffusion models
% in marketing", Journal of Marketing 54.
%
% Model (synthetic teaching values).
% Market potential m = 100000 adopters,
% innovation coefficient p = 0.01/yr,
% imitation coefficient q = 0.38/yr.
% Cumulative adoption fraction F obeys
%   dF/dt = (p + q*F)*(1 - F),  F(0) = 0,
%   F(t) = (1 - exp(-(p+q)*t))
%          / (1 + (q/p)*exp(-(p+q)*t)).
% Sales rate n(t) = m*dF/dt.  The hazard
% p + q*F is the adoption rate of a
% non-adopter: p from outside influence,
% q*F from contact with adopters.  Peak
% sales at t* = ln(q/p)/(p+q) when q > p,
% where F(t*) = (1 - p/q)/2 and the peak
% rate is m*(p+q)^2/(4*q).  Margin per
% adopter 800, discount rate 0.10/yr, a
% campaign at t = 5 costing 2000000 that
% doubles p to 0.02 thereafter.
%
% Headline.  Peak sales at t* = 9.327 yr,
% when only F = 0.4868 of the market
% (48684 adopters) has adopted; peak rate
% 10006.6/yr, year-10 sales 9963.8.  Half
% the market at t = 9.459, 90% at 15.035,
% 99% at 21.177.  Innovators are a small
% minority: only 9641.0 adopters (9.641%)
% ever adopt through the p channel, 90359
% through imitation.  Imitation strength
% moves the peak far more than innovation:
% q from 0.10 to 0.70 pulls t* from 20.93
% to 5.98 and lifts peak rate 3025 to
% 18004, while p from 0.003 to 0.05 pulls
% t* from 12.64 to 4.72 and lifts peak
% rate only 9651 to 12164.  Doubling p at
% t = 5 adds 3998 adopters by t = 10 but
% only 1873 by t = 15 -- mostly pull-
% forward, not new market -- and its NPV
% gain 868453 does not cover the PV of
% the 2000000 campaign cost, 1213061:
% net -344609.  It pays only if the
% campaign costs at most 1431836 at t = 5
% or margin is at least 1117.4.
%
% Estimation.  Twelve years of observed
% cumulative adoption (true curve with
% deterministic noise of a few percent,
% hard-coded below) fitted by
% Levenberg-Marquardt in log parameters
% recovers m = 99022.6, p = 0.009984,
% q = 0.383575 (RMSE 454.6, R2 0.99965):
% within 1% on every parameter.  Fitted
% on the first six years only -- still
% pre-peak, 19.4% penetrated -- the same
% procedure returns m = 52012.3,
% p = 0.017513, q = 0.452309 with a
% BETTER in-sample RMSE, 166.5, and
% R2 0.99929, yet forecasts N(15) =
% 50825 against the true 89876, a -43.4%
% miss, and peak rate 6346 against
% 10007.  Early Bass fits are weakly
% identified: a small fast market and a
% large slow one trace almost the same
% early S-curve.
%
% The honest failures.  (1) Market
% expansion: at t = 8 a new segment lifts
% potential from 100000 to 160000.  The
% base forecast then understates adoption
% by 12.68% at t = 10, 32.05% at t = 15
% and 36.66% at t = 20, and actual peak
% rate is 16010.5 at t = 10.914, not
% 10006.6 at 9.327 -- capacity planned on
% the fitted m is 60% short at peak.
% (2) Competitor entry: q halves to 0.19
% at t = 8.  The forecast overstates by
% 20.33% at t = 10 and 27.27% at t = 15;
% actual peak rate is only 5263.2 at
% t = 10.256.  Bass has no state for
% either event: m, p and q are constants,
% so every structural change is read as
% forecast error.
%
% Printed stream, in order: parameters
% (m, p, q, margin, discount, campaign
% cost); base detail (p+q, q/p, t*, F(t*),
% N(t*), f(t*), peak rate, f(0), n(0),
% hazard at peak, remaining at peak,
% year-10 sales, innovators ever,
% imitators ever, innovator share %,
% innovators by peak); quantile rows
% (level, t(level), N) for levels 0.05 to
% 0.99; annual rows (t, F, N, annual
% sales, instantaneous rate, remaining,
% hazard) for t = 1..15; p-sweep rows
% (p, t*, F(t*), peak rate, t50, t90,
% N(5), N(10)) for p in [0.003 0.01 0.02
% 0.03 0.05]; q-sweep rows likewise for q
% in [0.10 0.20 0.38 0.50 0.70]; full-fit
% (m, p, q, RMSE, R2, t*, peak rate,
% N(15) forecast, parameter errors %);
% early-fit (m, p, q, RMSE, R2, t*, peak
% rate, N(10) and N(15) forecasts, true
% N(10), true N(15), N(15) error %);
% intervention (F(5), N(10) base and
% campaign, gain, N(15) base and
% campaign, gain, campaign peak t and
% rate, NPV base, NPV campaign, NPV
% gain, PV cost, net, break-even nominal
% cost, break-even margin); market-
% expansion failure (N(8), F0 on new m,
% actual peak t, actual peak rate, then
% rows t, forecast, actual, error % for
% t = 10, 15, 20); competitor failure
% (actual peak t, actual peak rate, rows
% t, forecast, actual, overstatement %
% for t = 10, 15, 20); break-evens (p for
% t* = 7, q for t90 = 12, p for N(10) =
% 70000, campaign p for +5000 by t = 15,
% q for peak rate 15000); eight flags.

m = 100000;
p = 0.01;
q = 0.38;
margin = 800;
disc = 0.10;
campCost = 2000000;
fprintf('%.10g\n', m);
fprintf('%.10g\n', p);
fprintf('%.10g\n', q);
fprintf('%.10g\n', margin);
fprintf('%.10g\n', disc);
fprintf('%.10g\n', campCost);

% Base detail.
tstar = log(q / p) / (p + q);
fstar = bassF(tstar, p, q);
fprintf('%.10g\n', p + q);
fprintf('%.10g\n', q / p);
fprintf('%.10g\n', tstar);
fprintf('%.10g\n', fstar);
fprintf('%.10g\n', m * fstar);
fprintf('%.10g\n', bassf(tstar, p, q));
fprintf('%.10g\n', m * bassf(tstar, p, q));
fprintf('%.10g\n', bassf(0, p, q));
fprintf('%.10g\n', m * bassf(0, p, q));
fprintf('%.10g\n', p + q * fstar);
fprintf('%.10g\n', m * (1 - fstar));
fprintf('%.10g\n', m * (bassF(10, p, q) ...
    - bassF(9, p, q)));
innovEver = m * p / q * log(1 + q / p);
fprintf('%.10g\n', innovEver);
fprintf('%.10g\n', m - innovEver);
fprintf('%.10g\n', 100 * innovEver / m);
eStar = exp(-(p + q) * tstar);
fprintf('%.10g\n', m * p / q ...
    * log((1 + q / p) / (1 + (q / p) * eStar)));

% Quantile times.
levels = [0.05, 0.10, 0.25, 0.50, 0.75, ...
    0.90, 0.95, 0.99];
for j = 1:8
    lev = levels(j);
    fprintf('%.10g\n', lev);
    fprintf('%.10g\n', tQuant(lev, p, q));
    fprintf('%.10g\n', m * lev);
end

% Annual table.
annualSum = 0;
for t = 1:15
    ft = bassF(t, p, q);
    annual = m * (ft - bassF(t - 1, p, q));
    annualSum = annualSum + annual;
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', ft);
    fprintf('%.10g\n', m * ft);
    fprintf('%.10g\n', annual);
    fprintf('%.10g\n', m * bassf(t, p, q));
    fprintf('%.10g\n', m * (1 - ft));
    fprintf('%.10g\n', p + q * ft);
end

% Innovation sweep.
ps = [0.003, 0.01, 0.02, 0.03, 0.05];
pTstar = zeros(1, 5);
for j = 1:5
    pj = ps(j);
    tj = log(q / pj) / (pj + q);
    pTstar(j) = tj;
    fprintf('%.10g\n', pj);
    fprintf('%.10g\n', tj);
    fprintf('%.10g\n', bassF(tj, pj, q));
    fprintf('%.10g\n', m * bassf(tj, pj, q));
    fprintf('%.10g\n', tQuant(0.5, pj, q));
    fprintf('%.10g\n', tQuant(0.9, pj, q));
    fprintf('%.10g\n', m * bassF(5, pj, q));
    fprintf('%.10g\n', m * bassF(10, pj, q));
end

% Imitation sweep.
qs = [0.10, 0.20, 0.38, 0.50, 0.70];
qT90 = zeros(1, 5);
for j = 1:5
    qj = qs(j);
    tj = log(qj / p) / (p + qj);
    qT90(j) = tQuant(0.9, p, qj);
    fprintf('%.10g\n', qj);
    fprintf('%.10g\n', tj);
    fprintf('%.10g\n', bassF(tj, p, qj));
    fprintf('%.10g\n', m * bassf(tj, p, qj));
    fprintf('%.10g\n', tQuant(0.5, p, qj));
    fprintf('%.10g\n', qT90(j));
    fprintf('%.10g\n', m * bassF(5, p, qj));
    fprintf('%.10g\n', m * bassF(10, p, qj));
end

% Estimation from observed cumulative
% adoption (true curve, deterministic
% few-percent noise, rounded).
obs = [1257, 2852, 5498, 8615, 13790, ...
    19196, 27143, 34979, 46323, 54825, ...
    65503, 72879];
full = fitBass(12, obs);
fprintf('%.10g\n', full(1));
fprintf('%.10g\n', full(2));
fprintf('%.10g\n', full(3));
fprintf('%.10g\n', full(4));
fprintf('%.10g\n', full(5));
fprintf('%.10g\n', log(full(3) / full(2)) ...
    / (full(2) + full(3)));
fprintf('%.10g\n', full(1) * (full(2) ...
    + full(3))^2 / (4 * full(3)));
fprintf('%.10g\n', full(1) ...
    * bassF(15, full(2), full(3)));
fprintf('%.10g\n', 100 * (full(1) - m) / m);
fprintf('%.10g\n', 100 * (full(2) - p) / p);
fprintf('%.10g\n', 100 * (full(3) - q) / q);

% Early fit: first six years only.
early = fitBass(6, obs);
earlyN10 = early(1) * bassF(10, early(2), ...
    early(3));
earlyN15 = early(1) * bassF(15, early(2), ...
    early(3));
trueN10 = m * bassF(10, p, q);
trueN15 = m * bassF(15, p, q);
fprintf('%.10g\n', early(1));
fprintf('%.10g\n', early(2));
fprintf('%.10g\n', early(3));
fprintf('%.10g\n', early(4));
fprintf('%.10g\n', early(5));
fprintf('%.10g\n', log(early(3) / early(2)) ...
    / (early(2) + early(3)));
fprintf('%.10g\n', early(1) * (early(2) ...
    + early(3))^2 / (4 * early(3)));
fprintf('%.10g\n', earlyN10);
fprintf('%.10g\n', earlyN15);
fprintf('%.10g\n', trueN10);
fprintf('%.10g\n', trueN15);
fprintf('%.10g\n', 100 * (earlyN15 ...
    - trueN15) / trueN15);

% Intervention: campaign at t = 5 doubles
% p to 0.02 thereafter.
f5 = bassF(5, p, q);
p2 = 0.02;
intN10 = m * pwF(10, 5, f5, p2, q);
intN15 = m * pwF(15, 5, f5, p2, q);
fprintf('%.10g\n', f5);
fprintf('%.10g\n', trueN10);
fprintf('%.10g\n', intN10);
fprintf('%.10g\n', intN10 - trueN10);
fprintf('%.10g\n', trueN15);
fprintf('%.10g\n', intN15);
fprintf('%.10g\n', intN15 - trueN15);
fprintf('%.10g\n', pwPeakT(5, f5, p2, q));
fprintf('%.10g\n', m * (p2 + q)^2 / (4 * q));
npvB = npvSales(0, m, p, q, margin, disc);
npvI = npvSales(1, m, p, q, margin, disc);
fprintf('%.10g\n', npvB);
fprintf('%.10g\n', npvI);
fprintf('%.10g\n', npvI - npvB);
pvCost = campCost * exp(-disc * 5);
fprintf('%.10g\n', pvCost);
fprintf('%.10g\n', npvI - npvB - pvCost);
fprintf('%.10g\n', (npvI - npvB) ...
    * exp(disc * 5));
fprintf('%.10g\n', margin * pvCost ...
    / (npvI - npvB));

% Honest failure 1: market potential
% expands 100000 -> 160000 at t = 8.
n8 = m * bassF(8, p, q);
mNew = 160000;
f0new = n8 / mNew;
fprintf('%.10g\n', n8);
fprintf('%.10g\n', f0new);
fprintf('%.10g\n', pwPeakT(8, f0new, p, q));
fprintf('%.10g\n', mNew * (p + q)^2 ...
    / (4 * q));
expActual20 = 0;
for t = [10, 15, 20]
    fc = m * bassF(t, p, q);
    act = mNew * pwF(t, 8, f0new, p, q);
    if t == 20
        expActual20 = act;
    end
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', fc);
    fprintf('%.10g\n', act);
    fprintf('%.10g\n', 100 * (fc - act) / act);
end

% Honest failure 2: competitor entry
% halves q at t = 8.
f8 = bassF(8, p, q);
qHalf = 0.19;
fprintf('%.10g\n', pwPeakT(8, f8, p, qHalf));
fprintf('%.10g\n', m * (p + qHalf)^2 ...
    / (4 * qHalf));
compActual15 = 0;
for t = [10, 15, 20]
    fc = m * bassF(t, p, q);
    act = m * pwF(t, 8, f8, p, qHalf);
    if t == 15
        compActual15 = act;
    end
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', fc);
    fprintf('%.10g\n', act);
    fprintf('%.10g\n', 100 * (fc - act) / act);
end

% Break-evens by bisection.
% p for t* = 7 (t* falls with p).
lo = 0.0001;
hi = 0.3;
for it = 1:60
    mid = (lo + hi) / 2;
    if log(q / mid) / (mid + q) > 7
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);
% q for t90 = 12 (t90 falls with q).
lo = 0.05;
hi = 2;
for it = 1:60
    mid = (lo + hi) / 2;
    if tQuant(0.9, p, mid) > 12
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);
% p for N(10) = 70000 (rises with p).
lo = 0.0001;
hi = 0.5;
for it = 1:60
    mid = (lo + hi) / 2;
    if m * bassF(10, mid, q) < 70000
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);
% Campaign p2 for +5000 adopters by t=15.
lo = p;
hi = 0.5;
for it = 1:60
    mid = (lo + hi) / 2;
    if m * pwF(15, 5, f5, mid, q) ...
            - trueN15 < 5000
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);
% q for peak rate 15000 (rises with q
% above q = p).
lo = 0.4;
hi = 3;
for it = 1:60
    mid = (lo + hi) / 2;
    if m * (p + mid)^2 / (4 * mid) < 15000
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);

% Flags.
fprintf('%.10g\n', bassf(tstar - 0.5, p, q) ...
    < bassf(tstar, p, q) ...
    && bassf(tstar + 0.5, p, q) ...
    < bassf(tstar, p, q));
fprintf('%.10g\n', abs(annualSum ...
    - trueN15) < 0.001);
mono = 1;
for j = 2:5
    if pTstar(j) > pTstar(j - 1)
        mono = 0;
    end
end
fprintf('%.10g\n', mono);
mono = 1;
for j = 2:5
    if qT90(j) > qT90(j - 1)
        mono = 0;
    end
end
fprintf('%.10g\n', mono);
fprintf('%.10g\n', abs(full(1) - m) ...
    < abs(early(1) - m));
fprintf('%.10g\n', intN10 - trueN10 ...
    > intN15 - trueN15 ...
    && intN15 > trueN15);
fprintf('%.10g\n', npvI - npvB < pvCost);
fprintf('%.10g\n', expActual20 ...
    > m * bassF(20, p, q) ...
    && compActual15 < trueN15);

function v = bassF(t, p, q)
    e = exp(-(p + q) * t);
    v = (1 - e) / (1 + (q / p) * e);
end

function v = bassf(t, p, q)
    ft = bassF(t, p, q);
    v = (p + q * ft) * (1 - ft);
end

function v = tQuant(lev, p, q)
    v = -log((1 - lev) ...
        / (1 + (q / p) * lev)) / (p + q);
end

function v = pwF(t, t0, f0, p2, q2)
    % Adoption fraction after a parameter
    % change at t0 with fraction f0 then:
    % (p2+q2*F)/(1-F) grows at rate p2+q2.
    g0 = (p2 + q2 * f0) / (1 - f0);
    g = g0 * exp((p2 + q2) * (t - t0));
    v = (g - p2) / (q2 + g);
end

function v = pwPeakT(t0, f0, p2, q2)
    fPeak = (1 - p2 / q2) / 2;
    gPeak = (p2 + q2 * fPeak) / (1 - fPeak);
    g0 = (p2 + q2 * f0) / (1 - f0);
    v = t0 + log(gPeak / g0) / (p2 + q2);
end

function v = npvSales(campaign, m, p, q, ...
        margin, disc)
    % Simpson integral of discounted sales
    % margin, t = 0..30, step 0.01.  The
    % campaign rate jumps at t = 5 (p
    % doubles, F does not), so the integral
    % is split there: one Simpson pass over
    % 0..5 at the base rate, one over 5..30
    % at the campaign rate.  A single pass
    % across the jump overstates NPV by
    % about 1400.
    h = 0.01;
    f5 = bassF(5, p, q);
    if campaign == 1
        v = simpsonSeg(0, 5, 0, m, p, q, ...
            margin, disc, f5, h) ...
            + simpsonSeg(5, 30, 1, m, p, q, ...
            margin, disc, f5, h);
    else
        v = simpsonSeg(0, 30, 0, m, p, q, ...
            margin, disc, f5, h);
    end
end

function v = simpsonSeg(t0, t1, campaign, ...
        m, p, q, margin, disc, f5, h)
    n = round((t1 - t0) / h);
    total = 0;
    for i = 0:n
        t = t0 + i * h;
        if campaign == 1
            ft = pwF(t, 5, f5, 0.02, q);
            rate = m * (0.02 + q * ft) ...
                * (1 - ft);
        else
            rate = m * bassf(t, p, q);
        end
        if i == 0 || i == n
            w = 1;
        elseif mod(i, 2) == 1
            w = 4;
        else
            w = 2;
        end
        total = total + w * margin * rate ...
            * exp(-disc * t);
    end
    v = total * h / 3;
end

function r = residVec(theta, k, obs)
    mm = exp(theta(1));
    pp = exp(theta(2));
    qq = exp(theta(3));
    r = zeros(k, 1);
    for t = 1:k
        r(t) = mm * bassF(t, pp, qq) - obs(t);
    end
end

function out = fitBass(k, obs)
    % Levenberg-Marquardt in log parameters
    % from m = 80000, p = 0.02, q = 0.30.
    theta = [log(80000); log(0.02); ...
        log(0.30)];
    lam = 0.001;
    r = residVec(theta, k, obs);
    sse = 0;
    for t = 1:k
        sse = sse + r(t)^2;
    end
    for it = 1:200
        jac = zeros(k, 3);
        for j = 1:3
            th2 = theta;
            th2(j) = th2(j) + 0.000001;
            r2 = residVec(th2, k, obs);
            th3 = theta;
            th3(j) = th3(j) - 0.000001;
            r3 = residVec(th3, k, obs);
            for t = 1:k
                jac(t, j) = (r2(t) - r3(t)) ...
                    / 0.000002;
            end
        end
        amat = zeros(3, 3);
        gvec = zeros(3, 1);
        for a = 1:3
            for b = 1:3
                s = 0;
                for t = 1:k
                    s = s + jac(t, a) ...
                        * jac(t, b);
                end
                amat(a, b) = s;
            end
            s = 0;
            for t = 1:k
                s = s + jac(t, a) * r(t);
            end
            gvec(a) = s;
        end
        for a = 1:3
            amat(a, a) = amat(a, a) ...
                * (1 + lam);
        end
        step = amat \ (-gvec);
        thNew = theta + step;
        rNew = residVec(thNew, k, obs);
        sseNew = 0;
        for t = 1:k
            sseNew = sseNew + rNew(t)^2;
        end
        if sseNew < sse
            theta = thNew;
            r = rNew;
            sse = sseNew;
            lam = lam / 3;
            if lam < 1e-12
                lam = 1e-12;
            end
        else
            lam = lam * 10;
            if lam > 1e12
                lam = 1e12;
            end
        end
    end
    meanObs = 0;
    for t = 1:k
        meanObs = meanObs + obs(t);
    end
    meanObs = meanObs / k;
    sst = 0;
    for t = 1:k
        sst = sst + (obs(t) - meanObs)^2;
    end
    out = [exp(theta(1)); exp(theta(2)); ...
        exp(theta(3)); sqrt(sse / k); ...
        1 - sse / sst];
end
