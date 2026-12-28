% Machine repair with spare machines: how
% many repairmen and how many spare machines
% should a plant hold, when repair capacity
% and spares are substitutes -- a repairman
% shortens every outage, a spare covers an
% outage outright -- and each is priced?
% Exact joint optimum over both levers
% against one-lever-at-a-time rules,
% coordinate descent, and the decoupled
% infinite-source approximations taught for
% staffing, then the price of downtime, of
% the failure rate and of a spare, each
% re-solved exactly.
%
% Model (finite-source machine interference
% with spares).  The plant must fill
% N = 40 operating positions.  It owns
% N + S machines: S spares wait idle and
% swap in instantly when a running machine
% fails, so a position stands empty only
% when more than S machines are down.  Each
% operating machine fails at rate
% lam = 0.05 per hour (MTBF 20 h); idle
% spares do not fail.  c repairmen each
% repair at rate mu = 0.5 per hour
% (MTTR 2 h), first come first served;
% failures and repairs are exponential.
% Offered load a = N*lam/mu = 4 Erlangs.
% Costs per hour: wage = 35 per repairman,
% spare = 50 per spare machine held
% (capital and upkeep), down = 150 per
% empty position.  Decision: integers
% c in 1..12, S in 0..12.  Objective:
%   cost(c,S) = wage*c + spare*S
%               + down * E[(K - S)+]
% where K is the steady-state number of
% machines down (in repair or waiting).
%
% Exact steady state.  K is a birth-death
% process on 0..N+S: from state k the
% failure (birth) rate is
% lam*min(N, N+S-k) -- only operating
% machines fail, and operating machines
% number min(N, N+S-k) -- and the repair
% (death) rate is min(k,c)*mu.  The script
% builds the unnormalised weights by the
% detailed-balance recurrence
% w(k) = w(k-1) * birth(k-1)/death(k),
% normalises, and reads off E[K],
% E[(K-S)+], E[busy repairmen], P(K=0)
% and P(K<=S) (no empty position).  The
% joint optimum is the exact minimum over
% the full 12x13 grid; every sensitivity
% point re-solves the same grid (price
% sweeps re-price the exact E[(K-S)+] grid,
% which prices do not move; the failure-
% rate sweep recomputes every steady
% state).  Nothing is extrapolated and no
% simulation is used anywhere.
%
% Heuristics, all priced at true cost.
% H1 repairmen only: S = 0 forced, best c.
% H2 spares only: c fixed at the naive
% staffing cbase = a = 4 (repair capacity
% equal to offered load), best S.
% H3 coordinate descent from (cbase, 0):
% alternately replace c by the exact best
% c for the current S (ties to smaller c)
% and S by the exact best S for the
% current c (ties to smaller S), recording
% every changed point, until a full sweep
% changes neither.
% H4 decoupled approximations, the
% textbook shortcuts, each lever sized as
% if the other did not exist: c from the
% infinite-source M/M/c model (arrival
% rate N*lam regardless of how many
% machines are already down), minimising
% wage*c + down*L(c) over stable c > a,
% where L(c) = a + C(c)*rho/(1-rho) with
% rho = a/c and C(c) the Erlang-C delay
% probability; S from a Poisson(a) count
% of down machines (as if repair were
% infinitely fast in aggregate),
% minimising spare*S + down*E[(X-S)+],
% X ~ Poisson(a).  The pair is then priced
% in the true finite-source model.
%
% Instance.  Synthetic, chosen for this
% workflow, not measured: round rates and
% prices with the optimum interior to the
% grid and the four heuristics separated,
% so the gaps are a teaching instance, not
% a typical-case estimate.
%
% Sensitivity, each point re-solved on the
% full grid: downtime price down in
% 50, 75, 100, 125, 150, 200, 250, 300;
% failure rate lam in 0.02..0.06 step
% 0.01, then 0.08, 0.10; spare price in
% 10, 25, 40, 50, 70, 100, 150.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: N, lam, mu, wage, spare, down,
%     cmax, smax, cbase;
%   derived: a, MTBF, MTTR;
%   full cost grid, c = 1..cmax rows,
%     S = 0..smax across;
%   optimum: c, S, total, wage part, spare
%     part, downtime part, E[K],
%     E[(K-S)+], E[busy], repairman
%     utilisation, filled-position fraction
%     1 - E[(K-S)+]/N, P(K<=S), P(K=0),
%     repair throughput mu*E[busy],
%     failure throughput lam*(N-E[(K-S)+]),
%     second-best cost, its c, its S,
%     margin over second best;
%   approximation diagnostics: H4 c, its
%     M/M/c approx cost, Erlang C there,
%     L there, H4 S, its Poisson approx
%     cost, E[(X-S)+] there;
%   per heuristic H1..H4: c, S, total,
%     gap % over optimum, E[K], E[(K-S)+];
%   coordinate path: point count, then per
%     point c, S, cost (start included);
%   per sensitivity sweep (downtime,
%     failure rate, spare price), per
%     point: parameter, optimal c,
%     optimal S, optimal cost,
%     E[(K-S)+] at that optimum.

N = 40;
lam = 0.05;
mu = 0.5;
wage = 35;
spare = 50;
down = 150;
cmax = 12;
smax = 12;
cbase = 4;

fprintf('%.10g\n', N);
fprintf('%.10g\n', lam);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', wage);
fprintf('%.10g\n', spare);
fprintf('%.10g\n', down);
fprintf('%.10g\n', cmax);
fprintf('%.10g\n', smax);
fprintf('%.10g\n', cbase);

a = N * lam / mu;
fprintf('%.10g\n', a);
fprintf('%.10g\n', 1 / lam);
fprintf('%.10g\n', 1 / mu);

% --- full exact grid ---------------------------
costmat = zeros(cmax, smax + 1);
eumat = zeros(cmax, smax + 1);
for c = 1:cmax
    for S = 0:smax
        [tot, ed, eu, eb, p0, ple] = eval_cs( ...
            N, lam, mu, c, S, wage, spare, down);
        costmat(c, S + 1) = tot;
        eumat(c, S + 1) = eu;
        fprintf('%.10g\n', tot);
    end
end

% --- joint optimum and second best -------------
optc = 1;
optS = 0;
optv = costmat(1, 1);
for c = 1:cmax
    for S = 0:smax
        if costmat(c, S + 1) < optv
            optv = costmat(c, S + 1);
            optc = c;
            optS = S;
        end
    end
end
secv = 1e100;
secc = 0;
secS = 0;
for c = 1:cmax
    for S = 0:smax
        if (c ~= optc || S ~= optS) ...
                && costmat(c, S + 1) < secv
            secv = costmat(c, S + 1);
            secc = c;
            secS = S;
        end
    end
end
[tot, ed, eu, eb, p0, ple] = eval_cs( ...
    N, lam, mu, optc, optS, wage, spare, down);
fprintf('%.10g\n', optc);
fprintf('%.10g\n', optS);
fprintf('%.10g\n', tot);
fprintf('%.10g\n', wage * optc);
fprintf('%.10g\n', spare * optS);
fprintf('%.10g\n', down * eu);
fprintf('%.10g\n', ed);
fprintf('%.10g\n', eu);
fprintf('%.10g\n', eb);
fprintf('%.10g\n', eb / optc);
fprintf('%.10g\n', 1 - eu / N);
fprintf('%.10g\n', ple);
fprintf('%.10g\n', p0);
fprintf('%.10g\n', mu * eb);
fprintf('%.10g\n', lam * (N - eu));
fprintf('%.10g\n', secv);
fprintf('%.10g\n', secc);
fprintf('%.10g\n', secS);
fprintf('%.10g\n', secv - tot);

% --- H4 decoupled approximations ---------------
% M/M/c leg: stable c only, c > a.
h4c = 0;
h4capprox = 1e100;
h4erlang = 0;
h4L = 0;
for c = floor(a) + 1:cmax
    ssum = 0;
    term = 1;
    for k = 0:c - 1
        if k > 0
            term = term * a / k;
        end
        ssum = ssum + term;
    end
    termc = term * a / c;
    tail = termc / (1 - a / c);
    erlangc = tail / (ssum + tail);
    rho = a / c;
    Lval = a + erlangc * rho / (1 - rho);
    approx = wage * c + down * Lval;
    if approx < h4capprox
        h4capprox = approx;
        h4c = c;
        h4erlang = erlangc;
        h4L = Lval;
    end
end
% Poisson leg: X ~ Poisson(a), pmf to k = 80.
pmf = zeros(1, 81);
pmf(1) = exp(-a);
for k = 1:80
    pmf(k + 1) = pmf(k) * a / k;
end
h4S = 0;
h4Sapprox = 1e100;
h4excess = 0;
for S = 0:smax
    excess = 0;
    for k = 0:80
        if k > S
            excess = excess + (k - S) * pmf(k + 1);
        end
    end
    approx = spare * S + down * excess;
    if approx < h4Sapprox
        h4Sapprox = approx;
        h4S = S;
        h4excess = excess;
    end
end
fprintf('%.10g\n', h4c);
fprintf('%.10g\n', h4capprox);
fprintf('%.10g\n', h4erlang);
fprintf('%.10g\n', h4L);
fprintf('%.10g\n', h4S);
fprintf('%.10g\n', h4Sapprox);
fprintf('%.10g\n', h4excess);

% --- heuristics --------------------------------
% H1: repairmen only.
h1c = 1;
for c = 1:cmax
    if costmat(c, 1) < costmat(h1c, 1)
        h1c = c;
    end
end
% H2: spares only at cbase.
h2S = 0;
for S = 0:smax
    if costmat(cbase, S + 1) ...
            < costmat(cbase, h2S + 1)
        h2S = S;
    end
end
% H3: coordinate descent from (cbase, 0).
pathc = zeros(1, 40);
pathS = zeros(1, 40);
pathv = zeros(1, 40);
cc = cbase;
cS = 0;
npath = 1;
pathc(1) = cc;
pathS(1) = cS;
pathv(1) = costmat(cc, cS + 1);
done = 0;
while done == 0
    changed = 0;
    bc = 1;
    for c = 1:cmax
        if costmat(c, cS + 1) < costmat(bc, cS + 1)
            bc = c;
        end
    end
    if bc ~= cc
        cc = bc;
        changed = 1;
        npath = npath + 1;
        pathc(npath) = cc;
        pathS(npath) = cS;
        pathv(npath) = costmat(cc, cS + 1);
    end
    bS = 0;
    for S = 0:smax
        if costmat(cc, S + 1) < costmat(cc, bS + 1)
            bS = S;
        end
    end
    if bS ~= cS
        cS = bS;
        changed = 1;
        npath = npath + 1;
        pathc(npath) = cc;
        pathS(npath) = cS;
        pathv(npath) = costmat(cc, cS + 1);
    end
    if changed == 0
        done = 1;
    end
end
heurc = [h1c, cbase, cc, h4c];
heurS = [0, h2S, cS, h4S];
for h = 1:4
    [tot, ed, eu, eb, p0, ple] = eval_cs( ...
        N, lam, mu, heurc(h), heurS(h), ...
        wage, spare, down);
    fprintf('%.10g\n', heurc(h));
    fprintf('%.10g\n', heurS(h));
    fprintf('%.10g\n', tot);
    fprintf('%.10g\n', 100 * (tot - optv) / optv);
    fprintf('%.10g\n', ed);
    fprintf('%.10g\n', eu);
end
fprintf('%.10g\n', npath);
for i = 1:npath
    fprintf('%.10g\n', pathc(i));
    fprintf('%.10g\n', pathS(i));
    fprintf('%.10g\n', pathv(i));
end

% --- sensitivity sweeps, exact each point ------
% Prices do not move the steady state, so the
% downtime and spare-price sweeps re-price the
% exact base E[(K-S)+] grid; the failure-rate
% sweep recomputes every steady state.
downvals = [50, 75, 100, 125, 150, 200, 250, 300];
for i = 1:8
    [bc, bS, bv, beu] = best_from_eu( ...
        eumat, wage, spare, downvals(i), ...
        cmax, smax);
    fprintf('%.10g\n', downvals(i));
    fprintf('%.10g\n', bc);
    fprintf('%.10g\n', bS);
    fprintf('%.10g\n', bv);
    fprintf('%.10g\n', beu);
end
lamvals = [0.02, 0.03, 0.04, 0.05, 0.06, ...
    0.08, 0.10];
for i = 1:7
    [bc, bS, bv, beu] = best_grid( ...
        N, lamvals(i), mu, wage, spare, down, ...
        cmax, smax);
    fprintf('%.10g\n', lamvals(i));
    fprintf('%.10g\n', bc);
    fprintf('%.10g\n', bS);
    fprintf('%.10g\n', bv);
    fprintf('%.10g\n', beu);
end
sparevals = [10, 25, 40, 50, 70, 100, 150];
for i = 1:7
    [bc, bS, bv, beu] = best_from_eu( ...
        eumat, wage, sparevals(i), down, ...
        cmax, smax);
    fprintf('%.10g\n', sparevals(i));
    fprintf('%.10g\n', bc);
    fprintf('%.10g\n', bS);
    fprintf('%.10g\n', bv);
    fprintf('%.10g\n', beu);
end

function [total, ed, eu, eb, p0, ple] = ...
        eval_cs(N, lam, mu, c, S, wage, spare, down)
    % Exact steady state of the finite-source
    % birth-death process by detailed balance.
    M = N + S;
    ks = 1:M;
    birth = lam * (M - (ks - 1));
    birth(birth > lam * N) = lam * N;
    death = mu * ks;
    death(death > mu * c) = mu * c;
    w = [1, cumprod(birth ./ death)];
    p = w / sum(w);
    allk = 0:M;
    ed = sum(allk .* p);
    excess = allk - S;
    excess(excess < 0) = 0;
    eu = sum(excess .* p);
    busy = allk;
    busy(busy > c) = c;
    eb = sum(busy .* p);
    ple = sum(p(1:S + 1));
    p0 = p(1);
    total = wage * c + spare * S + down * eu;
end

function [bc, bS, bv, beu] = best_grid( ...
        N, lam, mu, wage, spare, down, cmax, smax)
    % Exact joint optimum over the full grid;
    % ties keep the first point in (c, S)
    % ascending scan order.
    bc = 1;
    bS = 0;
    bv = 1e100;
    beu = 0;
    for c = 1:cmax
        for S = 0:smax
            [tot, ed, eu, eb, p0, ple] = eval_cs( ...
                N, lam, mu, c, S, wage, spare, ...
                down);
            if tot < bv
                bv = tot;
                bc = c;
                bS = S;
                beu = eu;
            end
        end
    end
end

function [bc, bS, bv, beu] = best_from_eu( ...
        eumat, wage, spare, down, cmax, smax)
    % Exact optimum when only prices move: the
    % steady states, hence eumat, are unchanged.
    bc = 1;
    bS = 0;
    bv = 1e100;
    beu = 0;
    for c = 1:cmax
        for S = 0:smax
            tot = wage * c + spare * S ...
                + down * eumat(c, S + 1);
            if tot < bv
                bv = tot;
                bc = c;
                bS = S;
                beu = eumat(c, S + 1);
            end
        end
    end
end
