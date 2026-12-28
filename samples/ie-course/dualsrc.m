% Dual sourcing for a single season: a cheap
% slow supplier ordered before demand is
% known, and an expensive fast supplier who
% can be called after demand is seen.  How
% much should ride on the slow boat, and
% what do the simple rules lose -- slow
% only (the classic newsvendor), fast only,
% order the mean, keep the classic fractile
% and expedite on top?  The course set had
% a single-period newsvendor, a (Q, r)
% policy and an (s, S) policy, but no
% second source: no expedite option, no
% capacity limit on the fast lane, and no
% failure of the fast lane exactly when it
% is needed.  This is it.
%
% References: Fisher and Raman (1996),
% "Reducing the cost of demand uncertainty
% through accurate response to early
% sales", Operations Research 44, 87-99;
% Cachon and Terwiesch, Matching Supply
% with Demand, ch. on dual sourcing and
% reactive capacity.
%
% Model (synthetic teaching values).
% Seasonal demand D ~ Normal(mu, sigma),
% mu = 1000, sigma = 300.  Price p = 50,
% salvage s = 5 on slow units left over.
% Slow cost cs = 18, ordered x units before
% demand.  Fast cost ce = 32, ordered after
% demand is observed, so fast units never
% sit unsold; base case fast capacity is
% unlimited, then capped at Ke.  Expected
% profit with cap Ke:
%   p*E[min(D, x+Ke)] - cs*x
%   - ce*E[min((D-x)+, Ke)] + s*E[(x-D)+]
% and its derivative in x is
%   p - cs - (p-ce)*Phi((x+Ke-mu)/sigma)
%          - (ce-s)*Phi((x-mu)/sigma),
% solved by bisection.  Unlimited fast
% capacity collapses this to a fractile:
% Phi((x-mu)/sigma) = (ce-cs)/(ce-s).
% The price p drops out of that fractile:
% with a reactive lane the slow order is
% insurance against the expedite premium,
% not against lost sales.  (Normal demand
% puts P(D<0) = 0.00043 below zero; the
% loss-function arithmetic keeps that tail,
% so fast-only profit is 17999.09, not the
% round 18000.  The witness integrates the
% same density by quadrature and simulates
% the season, so the tail is priced, not
% hidden.)
%
% Headline.  Fractile (32-18)/(32-5) =
% 14/27 = 0.5185, so x* = 1013.93 slow
% units, barely above the mean, against
% the classic newsvendor fractile
% (p-cs)/(p-s) = 32/45 = 0.7111 and
% x = 1166.99.  Expected profit 28772.05:
% 112.85 units expedited on average,
% 126.78 left over, fill rate 1 (the fast
% lane covers every shortage).  Slow only
% earns 27387.22, a loss of 1384.83 (4.81%
% of dual profit; dual sourcing gains
% 5.06% on the slow-only base).  Fast only
% earns 17999.09, a loss of 37.44%.
% Ordering the mean x = 1000 and expediting
% loses only 3.48 (0.012%): the profit
% curve is flat near the top.  Keeping the
% classic fractile and expediting on top
% (x = 1166.99 with the fast lane open)
% loses 408.07 (1.42%) -- the classic
% safety stock double-insures.  A mu+sigma
% service rule loses 4.68%; ordering half
% the mean slow loses 13.67%.
%
% Capacity and break-evens.  The fast lane
% need not be bottomless: Ke = 100 already
% lifts profit to 27846.71 (x* = 1129.29),
% Ke = 300 to 28433.19 (x* = 1069.27), and
% 99% of the unlimited profit is captured
% at Ke = 327.63, 99.9% at Ke = 633.20.
% As Ke shrinks the slow order climbs back
% toward the classic 1166.99.  The slow
% order equals the mean exactly when
% ce = 2*cs - s = 31.  Dual sourcing beats
% slow only by 500 until ce = 41.94 and by
% 100 until ce = 48.21; at ce >= p = 50 the
% fast lane is never called.  The gain over
% slow only reaches 1000 once sigma =
% 216.63 and grows with sigma (0.74% at
% sigma = 50, 12.16% at sigma = 600): the
% reactive lane is worth most exactly when
% demand is hardest to forecast.  If cs
% rose to 31.99 the slow order would hit
% zero -- the cheap lane must actually be
% cheap.
%
% The honest failure: the fast lane fails
% when it is needed.  If with probability
% q the fast supplier is down (capacity 0,
% same demand), the nominal forecast
% 28772.05 overstates: at q = 0.2 the base
% policy actually earns 28365.8 and the
% robust slow order is 1056.9, not 1013.9
% (regret 37.1 for not hedging).  Worse is
% correlation: with q = 0.15 demand surges
% to Normal(1600, 300) and the fast lane
% is overwhelmed (capacity 0) in the same
% state.  The base policy then leaves
% 588.95 units unfilled in the surge state
% -- fill rate 63.19% against the promised
% 100% -- and the robust order climbs to
% 1162.82, near the classic fractile;
% keeping x* regrets 340.10.  Regret
% reaches 500 at q = 0.1795.  Dual sourcing
% prices the expedite option as if it were
% always there; a correlated outage turns
% the lean slow order back into a service
% failure.
%
% Printed stream, in order: parameters
% (mu, sigma, p, s, cs, ce); base detail
% (fractile, z, x*, profit, E expedited,
% E leftover, E shortage before expedite,
% P(D<=x*), fill rate, revenue, slow cost,
% expedite cost, salvage value, derivative
% at x*, P(D<0), classic fractile); grid
% rows (x, profit, E expedited, E leftover,
% derivative, loss %) for x = 0:200:2000;
% naive rows (x, profit, loss, loss %,
% E expedited, E leftover) for slow only,
% fast only, mean, classic-plus-expedite,
% mu+sigma, half mean; capacity rows
% (Ke, x*, profit, E expedited,
% E unfilled, fill rate, gain vs Ke = 0)
% for Ke in [0 50 100 150 200 300 450 700
% 1200]; expedite-cost rows (ce, fractile,
% x*, profit, fast-only profit, gain vs
% slow only) for ce in [20 24 28 32 36 40
% 45 49]; sigma rows (sigma, x*, profit,
% slow-only profit, gain, gain %) for
% sigma in [50 100 200 300 450 600];
% break-evens (ce at x* = mu, Ke for 99%
% of unlimited profit, Ke for 99.9%, sigma
% for gain 1000, ce for gain 500, ce for
% gain 100, cs at x* = 0, surge q for
% regret 500); fast-down rows (q, robust
% x, robust profit, base-x profit, regret)
% for q in [0 0.1 0.2 0.3 0.5]; surge
% summary (q, robust x, robust profit,
% base-x actual profit, regret, forecast
% profit, actual minus forecast, unfilled
% in surge at base x, fill in surge at
% base x, unfilled in surge at robust x,
% fill in surge at robust x, robust x
% minus base x); eight flags.

mu = 1000;
sigma = 300;
p = 50;
s = 5;
cs = 18;
ce = 32;
INF = 1e9;
fprintf('%.10g\n', mu);
fprintf('%.10g\n', sigma);
fprintf('%.10g\n', p);
fprintf('%.10g\n', s);
fprintf('%.10g\n', cs);
fprintf('%.10g\n', ce);

% Base optimum, unlimited fast capacity.
frac = (ce - cs) / (ce - s);
zstar = norminv(frac);
xstar = solveX(INF, mu, sigma, p, s, cs, ce);
profStar = profitC(xstar, INF, mu, sigma, ...
    p, s, cs, ce);
expStar = shortE(xstar, mu, sigma);
leftStar = leftE(xstar, mu, sigma);
fprintf('%.10g\n', frac);
fprintf('%.10g\n', zstar);
fprintf('%.10g\n', xstar);
fprintf('%.10g\n', profStar);
fprintf('%.10g\n', expStar);
fprintf('%.10g\n', leftStar);
fprintf('%.10g\n', shortE(xstar, mu, sigma));
fprintf('%.10g\n', normcdf(zstar));
fprintf('%.10g\n', (mu - shortE(xstar + INF, ...
    mu, sigma)) / mu);
fprintf('%.10g\n', p * (mu - shortE(xstar ...
    + INF, mu, sigma)));
fprintf('%.10g\n', cs * xstar);
fprintf('%.10g\n', ce * expStar);
fprintf('%.10g\n', s * leftStar);
fprintf('%.10g\n', derivC(xstar, INF, mu, ...
    sigma, p, s, cs, ce));
fprintf('%.10g\n', normcdf(-mu / sigma));
fprintf('%.10g\n', (p - cs) / (p - s));

% Slow-order grid, fast lane open.
gridMaxX = 0;
gridMaxP = -1e18;
for gx = 0:200:2000
    gp = profitC(gx, INF, mu, sigma, ...
        p, s, cs, ce);
    if gp > gridMaxP
        gridMaxP = gp;
        gridMaxX = gx;
    end
    fprintf('%.10g\n', gx);
    fprintf('%.10g\n', gp);
    fprintf('%.10g\n', shortE(gx, mu, sigma));
    fprintf('%.10g\n', leftE(gx, mu, sigma));
    fprintf('%.10g\n', derivC(gx, INF, mu, ...
        sigma, p, s, cs, ce));
    fprintf('%.10g\n', 100 * (profStar - gp) ...
        / profStar);
end

% Naive policies.
xSlow = solveX(0, mu, sigma, p, s, cs, ce);
slowProf = profitC(xSlow, 0, mu, sigma, ...
    p, s, cs, ce);
naiveX = [xSlow, 0, mu, xSlow, ...
    mu + sigma, mu / 2];
naiveKe = [0, INF, INF, INF, INF, INF];
for j = 1:6
    nx = naiveX(j);
    nke = naiveKe(j);
    np = profitC(nx, nke, mu, sigma, ...
        p, s, cs, ce);
    fprintf('%.10g\n', nx);
    fprintf('%.10g\n', np);
    fprintf('%.10g\n', profStar - np);
    fprintf('%.10g\n', 100 * (profStar - np) ...
        / profStar);
    fprintf('%.10g\n', shortE(nx, mu, sigma) ...
        - shortE(nx + nke, mu, sigma));
    fprintf('%.10g\n', leftE(nx, mu, sigma));
end

% Fast-capacity sweep.
kes = [0, 50, 100, 150, 200, 300, 450, ...
    700, 1200];
capProf = zeros(1, 9);
for j = 1:9
    ke = kes(j);
    kx = solveX(ke, mu, sigma, p, s, cs, ce);
    kp = profitC(kx, ke, mu, sigma, ...
        p, s, cs, ce);
    capProf(j) = kp;
    fprintf('%.10g\n', ke);
    fprintf('%.10g\n', kx);
    fprintf('%.10g\n', kp);
    fprintf('%.10g\n', shortE(kx, mu, sigma) ...
        - shortE(kx + ke, mu, sigma));
    fprintf('%.10g\n', shortE(kx + ke, ...
        mu, sigma));
    fprintf('%.10g\n', (mu - shortE(kx + ke, ...
        mu, sigma)) / mu);
    fprintf('%.10g\n', kp - slowProf);
end

% Expedite-cost sweep, unlimited capacity.
ces = [20, 24, 28, 32, 36, 40, 45, 49];
ceX = zeros(1, 8);
for j = 1:8
    cj = ces(j);
    cx = solveX(INF, mu, sigma, p, s, cs, cj);
    ceX(j) = cx;
    cp = profitC(cx, INF, mu, sigma, ...
        p, s, cs, cj);
    fprintf('%.10g\n', cj);
    fprintf('%.10g\n', (cj - cs) / (cj - s));
    fprintf('%.10g\n', cx);
    fprintf('%.10g\n', cp);
    fprintf('%.10g\n', profitC(0, INF, mu, ...
        sigma, p, s, cs, cj));
    fprintf('%.10g\n', cp - slowProf);
end

% Demand-uncertainty sweep.
sigs = [50, 100, 200, 300, 450, 600];
sigGain = zeros(1, 6);
for j = 1:6
    sg = sigs(j);
    sx = solveX(INF, mu, sg, p, s, cs, ce);
    sp = profitC(sx, INF, mu, sg, p, s, cs, ce);
    ssx = solveX(0, mu, sg, p, s, cs, ce);
    ssp = profitC(ssx, 0, mu, sg, p, s, cs, ce);
    sigGain(j) = sp - ssp;
    fprintf('%.10g\n', sg);
    fprintf('%.10g\n', sx);
    fprintf('%.10g\n', sp);
    fprintf('%.10g\n', ssp);
    fprintf('%.10g\n', sp - ssp);
    fprintf('%.10g\n', 100 * (sp - ssp) / ssp);
end

% Break-evens by bisection.
% ce at which x* = mu (x* rises with ce).
lo = cs + 0.01;
hi = p - 0.01;
for it = 1:45
    mid = (lo + hi) / 2;
    if solveX(INF, mu, sigma, p, s, cs, mid) ...
            < mu
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);
% Ke capturing 99% and 99.9% of unlimited.
for target = [0.99, 0.999]
    lo = 0;
    hi = 3000;
    for it = 1:40
        mid = (lo + hi) / 2;
        mx = solveX(mid, mu, sigma, p, s, ...
            cs, ce);
        if profitC(mx, mid, mu, sigma, p, s, ...
                cs, ce) < target * profStar
            lo = mid;
        else
            hi = mid;
        end
    end
    fprintf('%.10g\n', (lo + hi) / 2);
end
% Sigma at which the dual gain is 1000.
lo = 10;
hi = 1500;
for it = 1:40
    mid = (lo + hi) / 2;
    mx = solveX(INF, mu, mid, p, s, cs, ce);
    msx = solveX(0, mu, mid, p, s, cs, ce);
    gain = profitC(mx, INF, mu, mid, p, s, ...
        cs, ce) - profitC(msx, 0, mu, mid, ...
        p, s, cs, ce);
    if gain < 1000
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);
% ce at which the gain over slow only is
% 500, then 100 (gain falls with ce).
for target = [500, 100]
    lo = cs + 0.01;
    hi = p - 0.001;
    for it = 1:40
        mid = (lo + hi) / 2;
        mx = solveX(INF, mu, sigma, p, s, ...
            cs, mid);
        gain = profitC(mx, INF, mu, sigma, ...
            p, s, cs, mid) - slowProf;
        if gain > target
            lo = mid;
        else
            hi = mid;
        end
    end
    fprintf('%.10g\n', (lo + hi) / 2);
end
% cs at which x* hits zero: derivative at
% x = 0 crosses zero (falls with cs).
lo = cs;
hi = 40;
for it = 1:45
    mid = (lo + hi) / 2;
    if derivC(0, INF, mu, sigma, p, s, mid, ...
            ce) > 0
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);
% Surge probability at which regret from
% keeping the base x* reaches 500.
lo = 0.01;
hi = 0.6;
for it = 1:35
    mid = (lo + hi) / 2;
    rx = solveMix(mid, mu, 1600, sigma, ...
        p, s, cs, ce);
    regret = profitMix(rx, mid, mu, 1600, ...
        sigma, p, s, cs, ce) ...
        - profitMix(xstar, mid, mu, 1600, ...
        sigma, p, s, cs, ce);
    if regret < 500
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);

% Honest failure 1: fast lane down with
% probability q, demand unchanged.
qs = [0, 0.1, 0.2, 0.3, 0.5];
downRegret = zeros(1, 5);
for j = 1:5
    q = qs(j);
    rx = solveMix(q, mu, mu, sigma, ...
        p, s, cs, ce);
    rp = profitMix(rx, q, mu, mu, sigma, ...
        p, s, cs, ce);
    bp = profitMix(xstar, q, mu, mu, sigma, ...
        p, s, cs, ce);
    downRegret(j) = rp - bp;
    fprintf('%.10g\n', q);
    fprintf('%.10g\n', rx);
    fprintf('%.10g\n', rp);
    fprintf('%.10g\n', bp);
    fprintf('%.10g\n', rp - bp);
end

% Honest failure 2: correlated surge.
% q = 0.15, demand Normal(1600, 300) and
% fast capacity 0 in the same state.
q = 0.15;
rx = solveMix(q, mu, 1600, sigma, ...
    p, s, cs, ce);
rp = profitMix(rx, q, mu, 1600, sigma, ...
    p, s, cs, ce);
bp = profitMix(xstar, q, mu, 1600, sigma, ...
    p, s, cs, ce);
fprintf('%.10g\n', q);
fprintf('%.10g\n', rx);
fprintf('%.10g\n', rp);
fprintf('%.10g\n', bp);
fprintf('%.10g\n', rp - bp);
fprintf('%.10g\n', profStar);
fprintf('%.10g\n', bp - profStar);
fprintf('%.10g\n', shortE(xstar, 1600, sigma));
fprintf('%.10g\n', (1600 - shortE(xstar, ...
    1600, sigma)) / 1600);
fprintf('%.10g\n', shortE(rx, 1600, sigma));
fprintf('%.10g\n', (1600 - shortE(rx, ...
    1600, sigma)) / 1600);
fprintf('%.10g\n', rx - xstar);

% Flags.
fprintf('%.10g\n', derivC(xstar - 1, INF, ...
    mu, sigma, p, s, cs, ce) > 0 ...
    && derivC(xstar + 1, INF, mu, sigma, ...
    p, s, cs, ce) < 0);
fprintf('%.10g\n', abs(gridMaxX - xstar) ...
    <= 200);
mono = 1;
for j = 2:9
    if capProf(j) < capProf(j - 1)
        mono = 0;
    end
end
fprintf('%.10g\n', mono);
mono = 1;
for j = 2:8
    if ceX(j) < ceX(j - 1)
        mono = 0;
    end
end
fprintf('%.10g\n', mono);
mono = 1;
for j = 2:6
    if sigGain(j) < sigGain(j - 1)
        mono = 0;
    end
end
fprintf('%.10g\n', mono);
fprintf('%.10g\n', downRegret(5) ...
    > downRegret(2) && rp - bp > 0);
fprintf('%.10g\n', frac > 0 && frac < 1 ...
    && frac < (p - cs) / (p - s));
fprintf('%.10g\n', profStar > slowProf ...
    && profStar > profitC(0, INF, mu, ...
    sigma, p, s, cs, ce));

function v = shortE(x, m, sg)
    z = (x - m) / sg;
    v = sg * (normpdf(z) - z * (1 - normcdf(z)));
end

function v = leftE(x, m, sg)
    v = shortE(x, m, sg) + x - m;
end

function v = profitC(x, ke, m, sg, p, s, cs, ce)
    served = m - shortE(x + ke, m, sg);
    exped = shortE(x, m, sg) ...
        - shortE(x + ke, m, sg);
    v = p * served - cs * x - ce * exped ...
        + s * leftE(x, m, sg);
end

function v = derivC(x, ke, m, sg, p, s, cs, ce)
    v = p - cs ...
        - (p - ce) * normcdf((x + ke - m) / sg) ...
        - (ce - s) * normcdf((x - m) / sg);
end

function x = solveX(ke, m, sg, p, s, cs, ce)
    lo = 0;
    hi = m + 5 * sg;
    if derivC(lo, ke, m, sg, p, s, cs, ce) <= 0
        x = 0;
        return;
    end
    for it = 1:60
        mid = (lo + hi) / 2;
        if derivC(mid, ke, m, sg, p, s, cs, ...
                ce) > 0
            lo = mid;
        else
            hi = mid;
        end
    end
    x = (lo + hi) / 2;
end

function v = profitMix(x, q, m1, m2, sg, ...
        p, s, cs, ce)
    v = (1 - q) * profitC(x, 1e9, m1, sg, ...
        p, s, cs, ce) ...
        + q * profitC(x, 0, m2, sg, ...
        p, s, cs, ce);
end

function v = derivMix(x, q, m1, m2, sg, ...
        p, s, cs, ce)
    v = (1 - q) * derivC(x, 1e9, m1, sg, ...
        p, s, cs, ce) ...
        + q * derivC(x, 0, m2, sg, ...
        p, s, cs, ce);
end

function x = solveMix(q, m1, m2, sg, ...
        p, s, cs, ce)
    lo = 0;
    hi = m2 + 5 * sg;
    if derivMix(lo, q, m1, m2, sg, p, s, ...
            cs, ce) <= 0
        x = 0;
        return;
    end
    for it = 1:60
        mid = (lo + hi) / 2;
        if derivMix(mid, q, m1, m2, sg, p, s, ...
                cs, ce) > 0
            lo = mid;
        else
            hi = mid;
        end
    end
    x = (lo + hi) / 2;
end
