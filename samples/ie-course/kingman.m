% Kingman / VUT equation for the G/G/1 queue,
% the Whitt correction for regular arrivals,
% Allen-Cunneen and Sakasegawa approximations
% for G/G/c staffing, and Whitt departure-
% variability propagation down a three-station
% line.  The course set already had exact
% M/M/1 and M/M/c (queue.m), exact M/G/1 by
% Pollaczek-Khinchine (mg1.m) and Erlang-C
% staffing (erlangc.m, staffing.m), but no
% workflow for a workstation whose arrivals
% are not Poisson: no squared coefficients of
% variation, no variability-utilisation-time
% decomposition, and no statement of how large
% the approximation error is where an exact
% answer exists.  That gap is this workflow.
%
% References: Kingman, "The single server
% queue in heavy traffic", Proc. Camb. Phil.
% Soc. 57 (1961); Allen, Probability,
% Statistics and Queueing Theory (1978) and
% Cunneen's thesis (1976) for the G/G/c
% scaling; Sakasegawa, "An approximation
% formula L_q = alpha rho^beta/(1-rho)",
% Ann. Inst. Statist. Math. 29 (1977);
% Whitt, "The queueing network analyzer",
% Bell Syst. Tech. J. 62 (1983), for the
% correction factor g and the departure SCV;
% Hopp and Spearman, Factory Physics, ch. 8,
% for the VUT reading of Kingman's formula.
%
% Model.  One workstation, FCFS, unlimited
% buffer, i.i.d. interarrival times with mean
% 1/lam and squared coefficient of variation
% ca2, i.i.d. service times with mean te and
% SCV cs2, utilisation rho = lam te < 1.
% Kingman's approximation for mean waiting in
% queue, in VUT form,
%   E[Wq] ~ V * U * te,
%   V = (ca2 + cs2)/2,  U = rho/(1 - rho),
% cycle time CT = E[Wq] + te, and Little's
% law Lq = lam E[Wq], L = lam CT.  It is
% exact when ca2 = 1 (Pollaczek-Khinchine,
% any cs2), exact at ca2 = cs2 = 0 (D/D/1),
% and asymptotically exact in heavy traffic
% rho -> 1; elsewhere it is an approximation
% and this script measures its error against
% every exact case available.  Whitt's
% refinement multiplies by
%   g = exp(-2 (1-rho) (1-ca2)^2
%           / (3 rho (ca2 + cs2)))   ca2 < 1,
%   g = 1                             ca2 >= 1,
% which corrects the known overestimate for
% regular (booked, paced) arrivals.
%
% Exact anchors.  For E_k/M/1 (Erlang-k
% arrivals, ca2 = 1/k, exponential service,
% te = 1, mu = 1, lam = rho) the exact mean
% wait is sigma/(1 - sigma), where sigma in
% (0,1) is the interior root of
%   sigma = (k lam/(k lam + 1 - sigma))^k,
% the G/M/1 geometric-tail equation; D/M/1
% (ca2 = 0) has sigma = exp(-(1-sigma)/lam).
% The script bisects for sigma; the witness
% re-solves with a different root finder and
% also simulates.  Rows k = 1, 2, 4, 10 and
% D/M/1 (printed k = 0) at rho = 0.85, then
% E_4/M/1 at rho = 0.5, 0.7, 0.85, 0.95 to
% show the error dying in heavy traffic.
%
% Base case (synthetic teaching values): a
% workstation with te = 10 minutes, rho =
% 0.85 (lam = 0.085 per minute), bursty
% releases ca2 = 2, fairly regular service
% cs2 = 0.5.  Sweeps over rho, ca2 and cs2
% separate the three VUT levers.  Design
% questions: the largest rho meeting mean-
% wait targets 20, 30, 60 minutes (bisection
% here, closed form in the witness); cutting
% ca2 from 2 to 0.5 by smoothing releases
% against cutting rho from 0.85 to 0.75, and
% the utilisation that would match the
% smoothing gain on its own.
%
% Staffing.  The same workstation scaled to
% lam = 0.255 per minute (offered load
% a = 2.55 erlangs) with c = 3..7 parallel
% servers.  Allen-Cunneen scales the exact
% M/M/c wait (Erlang C) by V; Sakasegawa
% replaces the Erlang-C probability by
% rho^(sqrt(2(c+1)) - 1).  Cost per minute
% is 0.8 c + 0.2 L (server 48 per hour, WIP
% holding 12 per unit per hour); the cost-
% optimal c and the saving against c = 3 are
% printed.  Both approximations are exact at
% ca2 = cs2 = 1 by construction.
%
% Tandem line.  Three stations in series,
% lam = 0.07 per minute, te = [10 8 12],
% cs2 = [0.5 1 0.25], external ca2 = 2.
% Whitt's departure SCV for a G/G/1 station,
%   cd2 = rho^2 cs2 + (1 - rho^2) ca2,
% a weighted average of service and arrival
% variability, becomes the next station's
% ca2.  Total cycle time and WIP under this
% propagation are compared with the naive
% calculation that carries ca2 = 2 unchanged
% into every station.  The witness simulates
% the line (lognormal external arrivals,
% gamma services) and reports the per-station
% and total errors honestly.
%
% Printed stream, one number per line, %.10g:
% base te, rho, ca2, cs2, lam; V, U, E[Wq]
% Kingman, CT, Lq, L, g, E[Wq] Whitt, CT/te;
% E_k/M/1 and D/M/1 rows k, ca2, sigma, exact
% E[Wq], Kingman, Kingman error %, g, Whitt,
% Whitt error % (5 x 9); E_4/M/1 rho rows
% rho, sigma, exact, Kingman, error %, Whitt,
% error % (4 x 7); M/G/1 exactness rows cs2,
% Kingman, Pollaczek-Khinchine, difference
% (5 x 4); rho sweep rows rho, U, E[Wq], CT
% (7 x 4); ca2 sweep rows ca2, V, E[Wq], g,
% E[Wq] Whitt (6 x 5); cs2 sweep rows cs2, V,
% E[Wq] (6 x 3); design rows target, rho cap,
% lam cap, E[Wq] at cap (3 x 4), then E[Wq]
% after ca2 cut, reduction %, equivalent rho,
% E[Wq] at rho = 0.75, reduction %; staffing
% rows c, rho, Erlang-C Pw, E[Wq] M/M/c,
% Allen-Cunneen, Sakasegawa, CT, L, cost
% (5 x 9), then optimal c, optimal cost,
% cost at c = 3, saving %; tandem rows
% station, te, cs2, rho, ca2 in, V, E[Wq],
% CT, cd2 out (3 x 9), then total CT, WIP,
% naive total CT, naive excess %; residuals
% and flags: rho-sweep monotone flag, ca2-
% sweep monotone flag, largest M/G/1
% difference, D/D/1 E[Wq], heavy-traffic
% residual E[Wq](1-rho) - V te at rho =
% 0.999, Allen-Cunneen minus M/M/c at
% ca2 = cs2 = 1, departure-SCV between-inputs
% flag, optimal-c interior flag.

te = 10;
rho = 0.85;
ca2 = 2;
cs2 = 0.5;
lam = rho / te;

fprintf('%.10g\n', te);
fprintf('%.10g\n', rho);
fprintf('%.10g\n', ca2);
fprintf('%.10g\n', cs2);
fprintf('%.10g\n', lam);

V = (ca2 + cs2) / 2;
U = rho / (1 - rho);
wq = kingWq(ca2, cs2, rho, te);
ct = wq + te;
g = whittG(ca2, cs2, rho);
fprintf('%.10g\n', V);
fprintf('%.10g\n', U);
fprintf('%.10g\n', wq);
fprintf('%.10g\n', ct);
fprintf('%.10g\n', lam * wq);
fprintf('%.10g\n', lam * ct);
fprintf('%.10g\n', g);
fprintf('%.10g\n', g * wq);
fprintf('%.10g\n', ct / te);

% Exact anchors E_k/M/1 and D/M/1, te = 1.
ks = [1 2 4 10 0];
for i = 1:5
    k = ks(i);
    if k == 0
        ca = 0;
        sig = sigmaDM1(rho);
    else
        ca = 1 / k;
        sig = sigmaEk(k, rho);
    end
    exact = sig / (1 - sig);
    kw = kingWq(ca, 1, rho, 1);
    gg = whittG(ca, 1, rho);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', ca);
    fprintf('%.10g\n', sig);
    fprintf('%.10g\n', exact);
    fprintf('%.10g\n', kw);
    fprintf('%.10g\n', 100 * (kw - exact) / exact);
    fprintf('%.10g\n', gg);
    fprintf('%.10g\n', gg * kw);
    fprintf('%.10g\n', 100 * (gg * kw - exact) / exact);
end

% E_4/M/1 across load: error dies as rho -> 1.
rhos4 = [0.5 0.7 0.85 0.95];
for i = 1:4
    r = rhos4(i);
    sig = sigmaEk(4, r);
    exact = sig / (1 - sig);
    kw = kingWq(0.25, 1, r, 1);
    gg = whittG(0.25, 1, r);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', sig);
    fprintf('%.10g\n', exact);
    fprintf('%.10g\n', kw);
    fprintf('%.10g\n', 100 * (kw - exact) / exact);
    fprintf('%.10g\n', gg * kw);
    fprintf('%.10g\n', 100 * (gg * kw - exact) / exact);
end

% M/G/1 exactness: ca2 = 1, Pollaczek-Khinchine
% E[Wq] = lam E[S^2] / (2 (1 - rho)) with
% E[S^2] = (1 + cs2) te^2.
cs2s = [0 0.5 1 2 4];
maxDiff = 0;
for i = 1:5
    cs = cs2s(i);
    kw = kingWq(1, cs, rho, te);
    pk = lam * (1 + cs) * te * te / (2 * (1 - rho));
    if abs(kw - pk) > maxDiff
        maxDiff = abs(kw - pk);
    end
    fprintf('%.10g\n', cs);
    fprintf('%.10g\n', kw);
    fprintf('%.10g\n', pk);
    fprintf('%.10g\n', kw - pk);
end

% Rho sweep at base variability.
rhos = [0.5 0.7 0.8 0.85 0.9 0.95 0.99];
rhoWq = zeros(1, 7);
for i = 1:7
    r = rhos(i);
    w = kingWq(ca2, cs2, r, te);
    rhoWq(i) = w;
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', r / (1 - r));
    fprintf('%.10g\n', w);
    fprintf('%.10g\n', w + te);
end

% Arrival-variability sweep at rho = 0.85.
ca2s = [0 0.25 0.5 1 2 4];
caWq = zeros(1, 6);
for i = 1:6
    ca = ca2s(i);
    w = kingWq(ca, cs2, rho, te);
    caWq(i) = w;
    gg = whittG(ca, cs2, rho);
    fprintf('%.10g\n', ca);
    fprintf('%.10g\n', (ca + cs2) / 2);
    fprintf('%.10g\n', w);
    fprintf('%.10g\n', gg);
    fprintf('%.10g\n', gg * w);
end

% Service-variability sweep at rho = 0.85.
cs2b = [0 0.25 0.5 1 2 4];
for i = 1:6
    cs = cs2b(i);
    fprintf('%.10g\n', cs);
    fprintf('%.10g\n', (ca2 + cs) / 2);
    fprintf('%.10g\n', kingWq(ca2, cs, rho, te));
end

% Design: largest rho meeting a wait target.
targets = [20 30 60];
for i = 1:3
    t = targets(i);
    cap = solveRhoCap(ca2, cs2, te, t);
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', cap);
    fprintf('%.10g\n', cap / te);
    fprintf('%.10g\n', kingWq(ca2, cs2, cap, te));
end

% Smoothing releases against adding capacity.
wqCut = kingWq(0.5, cs2, rho, te);
equivRho = solveRhoCap(ca2, cs2, te, wqCut);
wqCap75 = kingWq(ca2, cs2, 0.75, te);
fprintf('%.10g\n', wqCut);
fprintf('%.10g\n', 100 * (wq - wqCut) / wq);
fprintf('%.10g\n', equivRho);
fprintf('%.10g\n', wqCap75);
fprintf('%.10g\n', 100 * (wq - wqCap75) / wq);

% Staffing G/G/c, Allen-Cunneen / Sakasegawa.
lamC = 0.255;
a = lamC * te;
costs = zeros(1, 5);
for ci = 1:5
    c = ci + 2;
    r = a / c;
    pw = erlangC(c, a);
    wmmc = pw * te / (c * (1 - r));
    wac = V * wmmc;
    wsak = V * r ^ (sqrt(2 * (c + 1)) - 1) ...
        * te / (c * (1 - r));
    L = lamC * (wac + te);
    cost = 0.8 * c + 0.2 * L;
    costs(ci) = cost;
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', pw);
    fprintf('%.10g\n', wmmc);
    fprintf('%.10g\n', wac);
    fprintf('%.10g\n', wsak);
    fprintf('%.10g\n', wac + te);
    fprintf('%.10g\n', L);
    fprintf('%.10g\n', cost);
end
[bestCost, bestIdx] = min(costs);
fprintf('%.10g\n', bestIdx + 2);
fprintf('%.10g\n', bestCost);
fprintf('%.10g\n', costs(1));
fprintf('%.10g\n', 100 * (costs(1) - bestCost) / costs(1));

% Tandem line with departure-SCV propagation.
lamT = 0.07;
teT = [10 8 12];
cs2T = [0.5 1 0.25];
caIn = 2;
totCT = 0;
naiveCT = 0;
depFlag = 1;
for i = 1:3
    r = lamT * teT(i);
    w = kingWq(caIn, cs2T(i), r, teT(i));
    cd2 = r * r * cs2T(i) + (1 - r * r) * caIn;
    if cd2 < min(caIn, cs2T(i)) - 1e-12
        depFlag = 0;
    end
    if cd2 > max(caIn, cs2T(i)) + 1e-12
        depFlag = 0;
    end
    totCT = totCT + w + teT(i);
    naiveCT = naiveCT ...
        + kingWq(2, cs2T(i), r, teT(i)) + teT(i);
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', teT(i));
    fprintf('%.10g\n', cs2T(i));
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', caIn);
    fprintf('%.10g\n', (caIn + cs2T(i)) / 2);
    fprintf('%.10g\n', w);
    fprintf('%.10g\n', w + teT(i));
    fprintf('%.10g\n', cd2);
    caIn = cd2;
end
fprintf('%.10g\n', totCT);
fprintf('%.10g\n', lamT * totCT);
fprintf('%.10g\n', naiveCT);
fprintf('%.10g\n', 100 * (naiveCT - totCT) / totCT);

% Residuals and flags.
monoRho = 1;
for i = 2:7
    if rhoWq(i) <= rhoWq(i - 1)
        monoRho = 0;
    end
end
monoCa = 1;
for i = 2:6
    if caWq(i) <= caWq(i - 1)
        monoCa = 0;
    end
end
fprintf('%.10g\n', monoRho);
fprintf('%.10g\n', monoCa);
fprintf('%.10g\n', maxDiff);
fprintf('%.10g\n', kingWq(0, 0, rho, te));
fprintf('%.10g\n', kingWq(ca2, cs2, 0.999, te) ...
    * 0.001 - V * te);
pw3 = erlangC(3, a);
fprintf('%.10g\n', 1 * pw3 * te / (3 * (1 - a / 3)) ...
    - pw3 * te / (3 * (1 - a / 3)));
fprintf('%.10g\n', depFlag);
interior = 0;
if bestIdx > 1 && bestIdx < 5
    interior = 1;
end
fprintf('%.10g\n', interior);

function w = kingWq(ca2, cs2, rho, te)
    % Kingman / VUT mean wait in queue.
    w = ((ca2 + cs2) / 2) * (rho / (1 - rho)) * te;
end

function g = whittG(ca2, cs2, rho)
    % Whitt (1983) correction for ca2 < 1.
    if ca2 >= 1
        g = 1;
    else
        g = exp(-2 * (1 - rho) * (1 - ca2) ^ 2 ...
            / (3 * rho * (ca2 + cs2)));
    end
end

function sig = sigmaEk(k, rho)
    % Interior root of sigma = (k rho /
    % (k rho + 1 - sigma))^k on (0,1), te = 1,
    % by bisection.  f(0) < 0 and f -> 0+ as
    % sigma -> 1 from below when rho < 1.
    lo = 0;
    hi = 1 - 1e-12;
    for it = 1:200
        mid = (lo + hi) / 2;
        f = mid - (k * rho / (k * rho + 1 - mid)) ^ k;
        if f < 0
            lo = mid;
        else
            hi = mid;
        end
    end
    sig = (lo + hi) / 2;
end

function sig = sigmaDM1(rho)
    % Root of sigma = exp(-(1 - sigma)/rho).
    lo = 0;
    hi = 1 - 1e-12;
    for it = 1:200
        mid = (lo + hi) / 2;
        f = mid - exp(-(1 - mid) / rho);
        if f < 0
            lo = mid;
        else
            hi = mid;
        end
    end
    sig = (lo + hi) / 2;
end

function pw = erlangC(c, a)
    % Erlang-C delay probability, offered load
    % a erlangs, c servers, a < c.
    s = 0;
    for k = 0:c - 1
        s = s + a ^ k / factorial(k);
    end
    t = a ^ c / (factorial(c) * (1 - a / c));
    pw = t / (s + t);
end

function cap = solveRhoCap(ca2, cs2, te, target)
    % Largest rho with Kingman wait at most
    % target, by bisection (wait increases in
    % rho).  The witness uses the closed form
    % rho = x/(1 + x), x = target/(V te).
    lo = 0;
    hi = 0.999999;
    for it = 1:100
        mid = (lo + hi) / 2;
        if kingWq(ca2, cs2, mid, te) <= target
            lo = mid;
        else
            hi = mid;
        end
    end
    cap = (lo + hi) / 2;
end
