% Critical-level inventory rationing for two
% demand classes under periodic review with a
% base-stock replenishment policy and a lead
% time of two periods.  A reserve (critical
% level) c of stock is held back for the
% high-priority class: a low-priority demand is
% served only while on-hand stock exceeds c,
% a high-priority demand whenever stock is
% positive.  After Veinott (1965) and Topkis
% (1968) on optimal rationing / critical levels,
% and the periodic-review base-stock treatment
% in Zipkin, Foundations of Inventory
% Management (2000), and Axsater, Inventory
% Control (2015), chapter on rationing.
%
% Model.  Time is divided into periods.  At the
% start of a period the order placed two periods
% earlier arrives; the state is (x, q), x units
% on hand and q units in the pipeline arriving
% at the start of the next period, x + q <= S.
% An order o = S - x - q is placed at once,
% bringing the inventory position to the base
% stock S; it arrives at the start of the period
% after next (lead time L = 2 periods).  During
% the period the two classes arrive as
% independent Poisson processes, rates lam1
% (high priority) and lam2 (low) per period, in
% random interleaved order, one unit at a time.
% A high demand is filled if stock > 0, a low
% demand only if stock > c; unfilled demand is
% lost and penalised per unit at pen1 / pen2.
% Holding cost hold is charged per unit on hand
% at the end of the period.  If e is the stock
% left at the end of the period and F = x - e
% the units filled, the next state is
% (e + q, o): the pipeline q arrives and the
% order o becomes the new pipeline.
%
% Exact steady state.  Inside a period the stock
% is a pure-death process: from stock s > c it
% falls at rate lam1 + lam2 (either class is
% served), from 0 < s <= c at rate lam1 only
% (low arrivals are turned away), and 0 is
% absorbing for the period.  Uniformisation at
% rate Lam = lam1 + lam2 gives the end-of-period
% stock distribution and the expected occupation
% time of every stock level, for every starting
% stock x, as Poisson-weighted powers of the
% embedded one-step matrix.  Expected lost sales
% per period follow by PASTA: class 1 loses
% lam1 times the expected time at stock 0, class
% 2 loses lam2 times the expected time at stock
% <= c.  The period-to-period chain on (x, q)
% is finite; its stationary distribution is
% found by power iteration to 1e-13, and every
% performance measure is an exact expectation
% under that distribution (no simulation, no
% demand truncation: the Poisson arrival counts
% are carried by the uniformisation series,
% truncated at 40 events where the tail weight
% is below 1e-20).
%
% Decisions and benchmarks.  Base stock S and
% critical level c are chosen jointly to
% minimise expected cost per period,
% hold * E[end stock] + pen1 * E[lost1]
% + pen2 * E[lost2], over S = 8..18, c = 0..8.
% c = 0 is no rationing, i.e. first come first
% served (FCFS): either class takes any positive
% stock, so both classes then share one fill
% rate.  Complete reservation (c >= S, low class
% never served) is evaluated over the same S
% range.  Sensitivity: the penalty ratio
% pen1/pen2 at pen2 = 4, the holding cost, and
% the demand mix lam1/(lam1+lam2) at fixed total
% rate 4 (re-optimised over S = 10..17,
% c = 0..6 for each mix).  Parameters are
% synthetic teaching values: lam1 = 1.6,
% lam2 = 2.4, hold = 2, pen1 = 40, pen2 = 4.
%
% Printed values, in order (449 numbers):
% parameters: lam1, lam2, lam1+lam2,
% lam1/(lam1+lam2), L, hold, pen1, pen2,
% pen1/pen2, Smin, Smax, cmax, uniformisation
% terms, power-iteration tolerance (14);
% cost table over S = 8..18, c = 0..8, row by
% row in S (11 x 9); critical-level curve at
% the optimal S, c = 0..8, each c, cost, lost1,
% lost2, fill1, fill2, E[end], E[x] (9 x 8);
% base-stock curve at the optimal c,
% S = 8..18, each S, cost, lost1, lost2, fill1,
% fill2, E[end] (11 x 7); optimum summary:
% S*, c*, cost, holding part, pen1 part, pen2
% part, lost1, lost2, fill1, fill2, E[end],
% E[x], E[q], E[filled], E[order], P(x=0),
% P(x<=c*), power iterations (18); FCFS optimum
% summary: S, c=0, cost, holding part, pen1
% part, pen2 part, lost1, lost2, fill1, fill2,
% E[end], E[x], E[q], saving of rationing
% (absolute, percent), fill1 gain, fill2 change
% (17); complete reservation: cost at
% S = 8..18 (11), then best S, cost, lost1,
% lost2, fill1, fill2, E[end], cost minus
% optimum cost (8); penalty-ratio sensitivity
% for pen1 in [8 12 20 40 80 160], each pen1,
% ratio, S*, c*, cost, FCFS S, FCFS cost,
% saving percent (6 x 8); holding-cost
% sensitivity for hold in [0.5 1 2 4 8], each
% hold, S*, c*, cost (5 x 4); demand-mix
% sensitivity for lam1 in [0.8 1.2 1.6 2 2.4]
% at total rate 4, each lam1, lam2, share, S*,
% c*, cost, FCFS S, FCFS cost, saving percent,
% fill1, fill2 (5 x 11); residuals and flags:
% power-iteration residual at the optimum,
% |E[x]+E[q]-(S-E[filled])|,
% |E[end]-(E[x]-E[filled])|,
% |E[q]-E[order]|, |fill1-fill2| under FCFS,
% fill1 nondecreasing in c flag, fill2
% nonincreasing in c flag, optimum-neighbour
% flag, cost-table-minimum flag, complete-
% reservation fill2 (10).
% One number per line, %.10g.

lam1 = 1.6;
lam2 = 2.4;
leadL = 2;
hold = 2;
pen1 = 40;
pen2 = 4;
sMin = 8;
sMax = 18;
cMax = 8;
uniK = 40;
powTol = 1e-13;

fprintf('%.10g\n', lam1);
fprintf('%.10g\n', lam2);
fprintf('%.10g\n', lam1 + lam2);
fprintf('%.10g\n', lam1 / (lam1 + lam2));
fprintf('%.10g\n', leadL);
fprintf('%.10g\n', hold);
fprintf('%.10g\n', pen1);
fprintf('%.10g\n', pen2);
fprintf('%.10g\n', pen1 / pen2);
fprintf('%.10g\n', sMin);
fprintf('%.10g\n', sMax);
fprintf('%.10g\n', cMax);
fprintf('%.10g\n', uniK);
fprintf('%.10g\n', powTol);

% Every policy is evaluated exactly, grouped by
% base stock S so the state geometry (transition
% index lists, aggregation matrix) is built once
% per S and reused across critical levels, the
% complete-reservation benchmark and the
% demand-mix sensitivity.
nS = sMax - sMin + 1;
nC = cMax + 1;
costM = zeros(nS, nC);
lost1M = zeros(nS, nC);
lost2M = zeros(nS, nC);
endM = zeros(nS, nC);
exM = zeros(nS, nC);
fill1M = zeros(nS, nC);
fill2M = zeros(nS, nC);
bestCost = 1e100;
bestS = sMin;
bestC = 0;
bestRow = zeros(1, 12);
fcfsCost = 1e100;
fcfsS = sMin;
fcfsRow = zeros(1, 12);
compCostVec = zeros(1, nS);
compBestCost = 1e100;
compBestS = sMin;
compRow = zeros(1, 12);
mixLam1 = [0.8 1.2 1.6 2 2.4];
mixBestCost = 1e100 * ones(1, 5);
mixBestS = zeros(1, 5);
mixBestC = zeros(1, 5);
mixFill1 = zeros(1, 5);
mixFill2 = zeros(1, 5);
mixFcfsCost = 1e100 * ones(1, 5);
mixFcfsS = zeros(1, 5);
for si = 1:nS
    S = sMin + si - 1;
    ns = (S + 1) * (S + 2) / 2;
    transIdx = makeTransIdx(S, ns);
    agg = makeAgg(S, ns);
    for ci = 1:nC
        c = ci - 1;
        row = evalPolicy(S, c, lam1, lam2, hold, ...
            pen1, pen2, transIdx, agg, ns, ...
            uniK, powTol);
        costM(si, ci) = row(1);
        lost1M(si, ci) = row(2);
        lost2M(si, ci) = row(3);
        endM(si, ci) = row(4);
        exM(si, ci) = row(5);
        fill1M(si, ci) = row(7);
        fill2M(si, ci) = row(8);
        if row(1) < bestCost
            bestCost = row(1);
            bestS = S;
            bestC = c;
            bestRow = row;
        end
        if c == 0 && row(1) < fcfsCost
            fcfsCost = row(1);
            fcfsS = S;
            fcfsRow = row;
        end
    end
    % Complete reservation at this S: c >= S.
    row = evalPolicy(S, 99, lam1, lam2, hold, ...
        pen1, pen2, transIdx, agg, ns, ...
        uniK, powTol);
    compCostVec(si) = row(1);
    if row(1) < compBestCost
        compBestCost = row(1);
        compBestS = S;
        compRow = row;
    end
    % Demand mixes at this S (grid S = 10..17,
    % c = 0..6, total rate fixed at 4).
    if S >= 10 && S <= 17
        for r = 1:5
            m1 = mixLam1(r);
            m2 = 4 - m1;
            for c = 0:6
                row = evalPolicy(S, c, m1, m2, ...
                    hold, pen1, pen2, transIdx, ...
                    agg, ns, uniK, powTol);
                if row(1) < mixBestCost(r)
                    mixBestCost(r) = row(1);
                    mixBestS(r) = S;
                    mixBestC(r) = c;
                    mixFill1(r) = row(7);
                    mixFill2(r) = row(8);
                end
                if c == 0 && row(1) < mixFcfsCost(r)
                    mixFcfsCost(r) = row(1);
                    mixFcfsS(r) = S;
                end
            end
        end
    end
end
for si = 1:nS
    for ci = 1:nC
        fprintf('%.10g\n', costM(si, ci));
    end
end

% Critical-level curve at the optimal base stock.
bsi = bestS - sMin + 1;
for ci = 1:nC
    fprintf('%.10g\n', ci - 1);
    fprintf('%.10g\n', costM(bsi, ci));
    fprintf('%.10g\n', lost1M(bsi, ci));
    fprintf('%.10g\n', lost2M(bsi, ci));
    fprintf('%.10g\n', fill1M(bsi, ci));
    fprintf('%.10g\n', fill2M(bsi, ci));
    fprintf('%.10g\n', endM(bsi, ci));
    fprintf('%.10g\n', exM(bsi, ci));
end

% Base-stock curve at the optimal critical level.
bci = bestC + 1;
for si = 1:nS
    fprintf('%.10g\n', sMin + si - 1);
    fprintf('%.10g\n', costM(si, bci));
    fprintf('%.10g\n', lost1M(si, bci));
    fprintf('%.10g\n', lost2M(si, bci));
    fprintf('%.10g\n', fill1M(si, bci));
    fprintf('%.10g\n', fill2M(si, bci));
    fprintf('%.10g\n', endM(si, bci));
end

% Optimum summary.
filled = lam1 + lam2 - bestRow(2) - bestRow(3);
orderMean = bestS - bestRow(5) - bestRow(6);
fprintf('%.10g\n', bestS);
fprintf('%.10g\n', bestC);
fprintf('%.10g\n', bestRow(1));
fprintf('%.10g\n', hold * bestRow(4));
fprintf('%.10g\n', pen1 * bestRow(2));
fprintf('%.10g\n', pen2 * bestRow(3));
fprintf('%.10g\n', bestRow(2));
fprintf('%.10g\n', bestRow(3));
fprintf('%.10g\n', bestRow(7));
fprintf('%.10g\n', bestRow(8));
fprintf('%.10g\n', bestRow(4));
fprintf('%.10g\n', bestRow(5));
fprintf('%.10g\n', bestRow(6));
fprintf('%.10g\n', filled);
fprintf('%.10g\n', orderMean);
fprintf('%.10g\n', bestRow(9));
fprintf('%.10g\n', bestRow(10));
fprintf('%.10g\n', bestRow(12));

% FCFS (c = 0) optimum and the rationing saving.
fprintf('%.10g\n', fcfsS);
fprintf('%.10g\n', 0);
fprintf('%.10g\n', fcfsRow(1));
fprintf('%.10g\n', hold * fcfsRow(4));
fprintf('%.10g\n', pen1 * fcfsRow(2));
fprintf('%.10g\n', pen2 * fcfsRow(3));
fprintf('%.10g\n', fcfsRow(2));
fprintf('%.10g\n', fcfsRow(3));
fprintf('%.10g\n', fcfsRow(7));
fprintf('%.10g\n', fcfsRow(8));
fprintf('%.10g\n', fcfsRow(4));
fprintf('%.10g\n', fcfsRow(5));
fprintf('%.10g\n', fcfsRow(6));
fprintf('%.10g\n', fcfsRow(1) - bestRow(1));
fprintf('%.10g\n', 100 * (fcfsRow(1) - bestRow(1)) ...
    / fcfsRow(1));
fprintf('%.10g\n', bestRow(7) - fcfsRow(7));
fprintf('%.10g\n', bestRow(8) - fcfsRow(8));

% Complete reservation summary.
for si = 1:nS
    fprintf('%.10g\n', compCostVec(si));
end
fprintf('%.10g\n', compBestS);
fprintf('%.10g\n', compRow(1));
fprintf('%.10g\n', compRow(2));
fprintf('%.10g\n', compRow(3));
fprintf('%.10g\n', compRow(7));
fprintf('%.10g\n', compRow(8));
fprintf('%.10g\n', compRow(4));
fprintf('%.10g\n', compRow(1) - bestRow(1));

% Penalty-ratio sensitivity: the stationary
% performance table is reused, only the cost
% weights change.
pen1List = [8 12 20 40 80 160];
for r = 1:6
    p1 = pen1List(r);
    bCost = 1e100;
    bS = sMin;
    bC = 0;
    fCost = 1e100;
    fS = sMin;
    for si = 1:nS
        for ci = 1:nC
            cc = hold * endM(si, ci) ...
                + p1 * lost1M(si, ci) ...
                + pen2 * lost2M(si, ci);
            if cc < bCost
                bCost = cc;
                bS = sMin + si - 1;
                bC = ci - 1;
            end
            if ci == 1 && cc < fCost
                fCost = cc;
                fS = sMin + si - 1;
            end
        end
    end
    fprintf('%.10g\n', p1);
    fprintf('%.10g\n', p1 / pen2);
    fprintf('%.10g\n', bS);
    fprintf('%.10g\n', bC);
    fprintf('%.10g\n', bCost);
    fprintf('%.10g\n', fS);
    fprintf('%.10g\n', fCost);
    fprintf('%.10g\n', 100 * (fCost - bCost) / fCost);
end

% Holding-cost sensitivity, same reuse.
holdList = [0.5 1 2 4 8];
for r = 1:5
    hh = holdList(r);
    bCost = 1e100;
    bS = sMin;
    bC = 0;
    for si = 1:nS
        for ci = 1:nC
            cc = hh * endM(si, ci) ...
                + pen1 * lost1M(si, ci) ...
                + pen2 * lost2M(si, ci);
            if cc < bCost
                bCost = cc;
                bS = sMin + si - 1;
                bC = ci - 1;
            end
        end
    end
    fprintf('%.10g\n', hh);
    fprintf('%.10g\n', bS);
    fprintf('%.10g\n', bC);
    fprintf('%.10g\n', bCost);
end

% Demand-mix sensitivity rows.
for r = 1:5
    m1 = mixLam1(r);
    fprintf('%.10g\n', m1);
    fprintf('%.10g\n', 4 - m1);
    fprintf('%.10g\n', m1 / 4);
    fprintf('%.10g\n', mixBestS(r));
    fprintf('%.10g\n', mixBestC(r));
    fprintf('%.10g\n', mixBestCost(r));
    fprintf('%.10g\n', mixFcfsS(r));
    fprintf('%.10g\n', mixFcfsCost(r));
    fprintf('%.10g\n', 100 * (mixFcfsCost(r) ...
        - mixBestCost(r)) / mixFcfsCost(r));
    fprintf('%.10g\n', mixFill1(r));
    fprintf('%.10g\n', mixFill2(r));
end

% Residuals and structural flags.
fill1Mono = 1;
fill2Mono = 1;
for ci = 2:nC
    if fill1M(bsi, ci) < fill1M(bsi, ci - 1) ...
            - 0.000000001
        fill1Mono = 0;
    end
    if fill2M(bsi, ci) > fill2M(bsi, ci - 1) ...
            + 0.000000001
        fill2Mono = 0;
    end
end
neighFlag = costM(bsi - 1, bci) > bestCost ...
    && costM(bsi + 1, bci) > bestCost ...
    && costM(bsi, bci - 1) > bestCost ...
    && costM(bsi, bci + 1) > bestCost;
tableMin = 1e100;
for si = 1:nS
    for ci = 1:nC
        if costM(si, ci) < tableMin
            tableMin = costM(si, ci);
        end
    end
end
fprintf('%.10g\n', bestRow(11));
fprintf('%.10g\n', abs(bestRow(5) + bestRow(6) ...
    - (bestS - filled)));
fprintf('%.10g\n', abs(bestRow(4) ...
    - (bestRow(5) - filled)));
fprintf('%.10g\n', abs(bestRow(6) - orderMean));
fprintf('%.10g\n', abs(fcfsRow(7) - fcfsRow(8)));
fprintf('%.10g\n', fill1Mono);
fprintf('%.10g\n', fill2Mono);
fprintf('%.10g\n', neighFlag);
fprintf('%.10g\n', abs(tableMin - bestCost) ...
    < 0.000000001);
fprintf('%.10g\n', compRow(8));

function idx = makeIdx(S)
    % idx(x+1, q+1) = state number of (x, q),
    % defined for x + q <= S.
    idx = zeros(S + 1, S + 1);
    ns = 0;
    for x = 0:S
        for q = 0:S - x
            ns = ns + 1;
            idx(x + 1, q + 1) = ns;
        end
    end
end

function transIdx = makeTransIdx(S, ns)
    % Two index rows for building the transition
    % matrix P in one scatter: from state (x, q)
    % the chain moves to (e + q, S - x - q) with
    % probability endDist(x, e), for e = 0..x.
    % Row 1 holds the linear index into P
    % (column-major), row 2 the linear index into
    % endDist.  No (row, column) pair repeats, so
    % the scatter needs no accumulation.
    idx = makeIdx(S);
    n = S + 1;
    transIdx = zeros(2, n * n * n);
    m = 0;
    for x = 0:S
        for q = 0:S - x
            i = idx(x + 1, q + 1);
            o = S - x - q;
            for e = 0:x
                j = idx(e + q + 1, o + 1);
                m = m + 1;
                transIdx(1, m) = i + (j - 1) * ns;
                transIdx(2, m) = (x + 1) + e * n;
            end
        end
    end
    transIdx = transIdx(:, 1:m);
end

function agg = makeAgg(S, ns)
    % agg(i, x+1) = 1 when state i has on-hand
    % stock x, and agg(i, S+2) = its pipeline q,
    % so pi * agg gives the marginal stock
    % distribution and the mean pipeline.
    idx = makeIdx(S);
    agg = zeros(ns, S + 2);
    for x = 0:S
        for q = 0:S - x
            i = idx(x + 1, q + 1);
            agg(i, x + 1) = 1;
            agg(i, S + 2) = q;
        end
    end
end

function row = evalPolicy(S, c, lam1, lam2, hold, ...
        pen1, pen2, transIdx, agg, ns, uniK, powTol)
    % Exact steady-state performance of one
    % (S, c) policy.  row = [cost, lost1, lost2,
    % E[end], E[x], E[q], fill1, fill2, P(x=0),
    % P(x<=c), power residual, power iterations].
    Lam = lam1 + lam2;
    n = S + 1;
    % Embedded one-step matrix of the within-
    % period death process, rows = stock s: the
    % death rate is lam1 + lam2 above c, lam1 at
    % or below c, and 0 at stock 0.
    rv = Lam * ones(1, n);
    rv(1) = 0;
    if c >= 1
        rv(2:min(c, S) + 1) = lam1;
    end
    Q = diag(1 - rv / Lam) + diag(rv(2:n) / Lam, -1);
    % Uniformisation: endDist(x+1, e+1) is the
    % probability that a period starting at stock
    % x ends at stock e; occ(x+1, s+1) is the
    % expected time spent at stock s.
    V = eye(n);
    endDist = zeros(n, n);
    occ = zeros(n, n);
    w = exp(-Lam);
    tail = 1 - w;
    for k = 0:uniK
        endDist = endDist + w * V;
        occ = occ + (tail / Lam) * V;
        V = V * Q;
        w = w * Lam / (k + 1);
        tail = tail - w;
    end
    % Per-starting-stock conditional expectations
    % (PASTA for the lost sales).
    cCap = min(c, S);
    el1x = lam1 * occ(:, 1)';
    el2x = lam2 * sum(occ(:, 1:cCap + 1), 2)';
    eendx = (endDist * (0:S)')';
    % Period-to-period transition matrix on
    % states (x, q), scattered in one assignment.
    P = zeros(ns, ns);
    P(transIdx(1, :)) = endDist(transIdx(2, :));
    % Stationary distribution by power iteration,
    % starting from the full state (S, 0), which
    % is the last state in the ordering.
    pi = zeros(1, ns);
    pi(ns) = 1;
    resid = 1;
    iters = 0;
    for it = 1:500
        pin = pi * P;
        resid = max(abs(pin - pi));
        pi = pin;
        iters = it;
        if resid < powTol
            break;
        end
    end
    % Marginal stock distribution and means.
    marg = pi * agg;
    px = marg(1:n);
    eq = marg(n + 1);
    ex = px * (0:S)';
    lost1 = px * el1x';
    lost2 = px * el2x';
    eend = px * eendx';
    pxlec = sum(px(1:cCap + 1));
    cost = hold * eend + pen1 * lost1 ...
        + pen2 * lost2;
    row = [cost, lost1, lost2, eend, ex, eq, ...
        1 - lost1 / lam1, 1 - lost2 / lam2, ...
        px(1), pxlec, resid, iters];
end
