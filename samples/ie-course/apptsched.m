% Outpatient appointment scheduling: the
% Bailey-Welch rule against fixed-interval and
% variable-interval (dome) alternatives, with
% exact expected waiting, doctor idle time and
% overtime from the Lindley recursion, and
% optimisation of the appointment interval and
% the first-slot overbooking count on a weighted
% cost.  After Bailey, "A study of queues and
% appointment systems in hospital out-patient
% departments" (1952), and Welch and Bailey,
% "Appointment systems in hospital out-patient
% departments" (1952), for the rule that books
% two patients at the start of the session and
% then one per mean service time; the dome
% family below is the variable-interval pattern
% of the later appointment-scheduling literature
% (intervals longer in the middle of the session
% than at its ends), swept here with both signs
% so the numbers, not the name, decide.
%
% Model.  One doctor, N = 20 patients in a
% session of nominal length T = 300 minutes.
% Service times are i.i.d. gamma with mean
% mu = 15 minutes and coefficient of variation
% CV (base case CV = 1, i.e. exponential;
% CV swept over [0.25 0.5 0.75 1 1.5]).  Every
% patient arrives exactly at the appointment
% time (no unpunctuality, no no-shows), is seen
% in appointment order, and the doctor starts
% at time 0.  Patient i waits W(i), with the
% Lindley recursion
%   W(1) = 0,
%   W(i+1) = max(0, W(i) + S(i) - gap(i)),
% gap(i) the interval between appointments i
% and i+1.  Doctor idle time before patient
% i+1 is max(0, gap(i) - W(i) - S(i)); overtime
% is max(0, a(N) + W(N) + S(N) - T), a(N) the
% last appointment time.  Cost per session is
%   cw * sum E[W(i)] + ci * E[idle]
%     + co * E[overtime],
% base weights cw = 1 per patient-minute of
% waiting, ci = 8 per idle doctor-minute,
% co = 12 per overtime minute (synthetic
% teaching values; the ratio ci/cw is swept
% with co = 1.5 ci).
%
% Schedule families.  (a) First-slot
% overbooking: k patients booked at time 0
% (k = 1, 2, 3), the rest every d minutes;
% k = 1 is individual-block fixed interval,
% k = 2 with d = mu is Bailey-Welch.  d is
% optimised over 10:0.25:24.  (b) Dome: k at
% time 0, then N - k intervals proportional to
% 1 + delta sin(pi (j-1)/(N-k-1)), normalised
% to mean d; delta swept over
% [-0.3 -0.15 0 0.15 0.3 0.45 0.6], d over
% 12:0.5:17, k = 1 and 2.
%
% Method: exact distribution recursion, not
% simulation.  The distribution of W(i) lives
% on a grid of step h = 0.5 minutes up to
% WMAX = 360; the service distribution is
% discretised into centred bins of the same
% step up to SMAX = 300 with exact gamma bin
% probabilities (gammainc differences, tail
% folded into the last bin, renormalised).
% Each step convolves the W(i) distribution
% with the service pmf (conv), reads the idle
% expectation off the convolution, and shifts
% by the gap (mass split linearly between the
% two neighbouring grid points when the gap is
% not a multiple of h, which preserves mass
% and mean).  Mass shifted past WMAX is folded
% into the last grid point; the largest folded
% mass in the base Bailey-Welch run is printed.
% Convergence is printed for Bailey-Welch at
% h = 1, 0.5 and 0.25.
%
% Printed values, in order (307 numbers):
% parameters N, mu, T, cw, ci, co, h, WMAX,
% SMAX; discretised service mean and sd at
% CV = 1; five schedule rows (individual-block
% d = 15; Bailey-Welch d = 15; k = 3, d = 15;
% optimal fixed-interval; optimal dome), each
% k, mean interval d, delta, total expected
% waiting, mean waiting per patient, expected
% idle, expected overtime, expected completion
% time, cost (5 x 9); expected waiting profile
% E[W(i)], i = 1..20, for individual-block,
% Bailey-Welch, optimal fixed and optimal dome
% (4 x 20); P(W(i) > 30) profile for
% Bailey-Welch (20); best fixed-interval row
% per k = 1, 2, 3: k, d*, total waiting, idle,
% overtime, cost (3 x 6); optimal-k cost at
% d* - 0.25 and d* + 0.25; dome table at k = 2,
% per delta: delta, best d, cost (7 x 3);
% cost-ratio sensitivity, ci/cw in
% [0.5 1 2 4 8 16 32] with co = 1.5 ci, cw = 1:
% ratio, k*, d*, total waiting, idle,
% overtime, cost (7 x 7); breakeven ratios:
% Bailey-Welch against individual-block (both
% d = 15), optimal k switching 1 to 2, and 2
% to 3; CV sensitivity, CV in
% [0.25 0.5 0.75 1 1.5] at base weights, d
% optimised over 12.5:0.5:17.5: CV, k*, d*,
% optimal cost, Bailey-Welch cost,
% individual-block cost, discretised service
% mean (5 x 7); convergence for Bailey-Welch:
% h, total waiting, idle, overtime, cost at
% h = 1, 0.5, 0.25 (3 x 5); largest folded
% tail mass in the base Bailey-Welch run;
% discretised mean minus mu; residuals:
% idle - (expected completion - N * discretised
% mean) for Bailey-Welch, final distribution
% mass minus 1, individual-block waiting
% profile monotone flag, Bailey-Welch E[W(2)]
% minus discretised mean, optimal-fixed cost
% not above Bailey-Welch flag, optimal-dome
% cost not above optimal-fixed flag.
% One number per line, %.10g.

N = 20;
mu = 15;
T = 300;
cw = 1;
ci = 8;
co = 12;
h = 0.5;
WMAX = 360;
SMAX = 300;

fprintf('%.10g\n', N);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', T);
fprintf('%.10g\n', cw);
fprintf('%.10g\n', ci);
fprintf('%.10g\n', co);
fprintf('%.10g\n', h);
fprintf('%.10g\n', WMAX);
fprintf('%.10g\n', SMAX);

wg = gridVec(h, WMAX);
sg = gridVec(h, SMAX);
xg = gridVec(h, WMAX + SMAX);
pBase = servicePmf(1, mu, h, sg);
discMean = sum(pBase .* sg);
discSd = sqrt(sum(pBase .* (sg - discMean) .^ 2));
fprintf('%.10g\n', discMean);
fprintf('%.10g\n', discSd);

% Fixed-interval grid: k = 1..3, d = 10:0.25:24.
% Tables WAIT/IDLE/OVER(k, di) are reused for
% the optimum, the ratio sensitivity and the
% k-switch breakevens.
WAIT = zeros(3, 57);
IDLE = zeros(3, 57);
OVER = zeros(3, 57);
for k = 1:3
    for di = 1:57
        d = 10 + (di - 1) * 0.25;
        r = evaluate(schedK(k, d, N), pBase, h, wg, xg, T, N);
        WAIT(k, di) = r(1);
        IDLE(k, di) = r(2);
        OVER(k, di) = r(3);
    end
end
bestK = zeros(3, 5);
for k = 1:3
    bc = 1000000000;
    bd = 0;
    for di = 1:57
        c = cw * WAIT(k, di) + ci * IDLE(k, di) ...
            + co * OVER(k, di);
        if c < bc
            bc = c;
            bd = di;
        end
    end
    bestK(k, 1) = 10 + (bd - 1) * 0.25;
    bestK(k, 2) = WAIT(k, bd);
    bestK(k, 3) = IDLE(k, bd);
    bestK(k, 4) = OVER(k, bd);
    bestK(k, 5) = bc;
end
optK = 1;
for k = 2:3
    if bestK(k, 5) < bestK(optK, 5)
        optK = k;
    end
end
optD = bestK(optK, 1);

% Dome search: k = 2, delta and d grids.
deltas = [-0.3 -0.15 0 0.15 0.3 0.45 0.6];
domeTable = zeros(7, 2);
domeBestCost = 1000000000;
domeBestK = 2;
domeBestD = 0;
domeBestDelta = 0;
for ti = 1:7
    delta = deltas(ti);
    bc = 1000000000;
    bd = 0;
    for di = 1:11
        d = 12 + (di - 1) * 0.5;
        r = evaluate(schedDome(2, d, delta, N), ...
            pBase, h, wg, xg, T, N);
        c = cw * r(1) + ci * r(2) + co * r(3);
        if c < bc
            bc = c;
            bd = d;
        end
    end
    domeTable(ti, 1) = bd;
    domeTable(ti, 2) = bc;
    if bc < domeBestCost
        domeBestCost = bc;
        domeBestD = bd;
        domeBestDelta = delta;
    end
end

% Five headline schedule rows.
rowK = [1 2 3 optK domeBestK];
rowD = [15 15 15 optD domeBestD];
rowDelta = [0 0 0 0 domeBestDelta];
rowRes = zeros(5, 46);
for s = 1:5
    if s < 5
        appts = schedK(rowK(s), rowD(s), N);
    else
        appts = schedDome(rowK(s), rowD(s), rowDelta(s), N);
    end
    r = evaluate(appts, pBase, h, wg, xg, T, N);
    for j = 1:46
        rowRes(s, j) = r(j);
    end
    fprintf('%.10g\n', rowK(s));
    fprintf('%.10g\n', rowD(s));
    fprintf('%.10g\n', rowDelta(s));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(1) / N);
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', r(3));
    fprintf('%.10g\n', r(4));
    fprintf('%.10g\n', cw * r(1) + ci * r(2) + co * r(3));
end

% Waiting profiles: rows 1, 2, 4, 5.
profRows = [1 2 4 5];
for s = 1:4
    for i = 1:20
        fprintf('%.10g\n', rowRes(profRows(s), 6 + i));
    end
end
for i = 1:20
    fprintf('%.10g\n', rowRes(2, 26 + i));
end

% Best fixed-interval row per k, and the cost
% either side of the winning interval.
for k = 1:3
    fprintf('%.10g\n', k);
    for j = 1:5
        fprintf('%.10g\n', bestK(k, j));
    end
end
optDi = round((optD - 10) / 0.25) + 1;
for di = [optDi - 1 optDi + 1]
    fprintf('%.10g\n', cw * WAIT(optK, di) ...
        + ci * IDLE(optK, di) + co * OVER(optK, di));
end

% Dome table at k = 2.
for ti = 1:7
    fprintf('%.10g\n', deltas(ti));
    fprintf('%.10g\n', domeTable(ti, 1));
    fprintf('%.10g\n', domeTable(ti, 2));
end

% Cost-ratio sensitivity from the stored grid.
ratios = [0.5 1 2 4 8 16 32];
for ri = 1:7
    rr = ratios(ri);
    bc = 1000000000;
    bk = 0;
    bd = 0;
    for k = 1:3
        for di = 1:57
            c = WAIT(k, di) + rr * IDLE(k, di) ...
                + 1.5 * rr * OVER(k, di);
            if c < bc
                bc = c;
                bk = k;
                bd = di;
            end
        end
    end
    fprintf('%.10g\n', rr);
    fprintf('%.10g\n', bk);
    fprintf('%.10g\n', 10 + (bd - 1) * 0.25);
    fprintf('%.10g\n', WAIT(bk, bd));
    fprintf('%.10g\n', IDLE(bk, bd));
    fprintf('%.10g\n', OVER(bk, bd));
    fprintf('%.10g\n', bc);
end

% Breakeven ratios.  Bailey-Welch against
% individual-block at d = 15, closed form from
% the component differences; k switches by
% bisection on the best-per-k cost difference.
dW = rowRes(2, 1) - rowRes(1, 1);
dI = rowRes(2, 2) - rowRes(1, 2);
dO = rowRes(2, 3) - rowRes(1, 3);
fprintf('%.10g\n', -dW / (dI + 1.5 * dO));
fprintf('%.10g\n', kSwitch(1, WAIT, IDLE, OVER));
fprintf('%.10g\n', kSwitch(2, WAIT, IDLE, OVER));

% CV sensitivity at base weights.
cvs = [0.25 0.5 0.75 1 1.5];
for vi = 1:5
    cv = cvs(vi);
    p = servicePmf(cv, mu, h, sg);
    dm = sum(p .* sg);
    bc = 1000000000;
    bk = 0;
    bd = 0;
    for k = 1:3
        for di = 1:11
            d = 12.5 + (di - 1) * 0.5;
            r = evaluate(schedK(k, d, N), p, h, wg, xg, T, N);
            c = cw * r(1) + ci * r(2) + co * r(3);
            if c < bc
                bc = c;
                bk = k;
                bd = d;
            end
        end
    end
    rBW = evaluate(schedK(2, 15, N), p, h, wg, xg, T, N);
    rIB = evaluate(schedK(1, 15, N), p, h, wg, xg, T, N);
    fprintf('%.10g\n', cv);
    fprintf('%.10g\n', bk);
    fprintf('%.10g\n', bd);
    fprintf('%.10g\n', bc);
    fprintf('%.10g\n', cw * rBW(1) + ci * rBW(2) + co * rBW(3));
    fprintf('%.10g\n', cw * rIB(1) + ci * rIB(2) + co * rIB(3));
    fprintf('%.10g\n', dm);
end

% Convergence: Bailey-Welch at three grid steps.
hs = [1 0.5 0.25];
for hi = 1:3
    hh = hs(hi);
    wgH = gridVec(hh, WMAX);
    sgH = gridVec(hh, SMAX);
    xgH = gridVec(hh, WMAX + SMAX);
    pH = servicePmf(1, mu, hh, sgH);
    r = evaluate(schedK(2, 15, N), pH, hh, wgH, xgH, T, N);
    fprintf('%.10g\n', hh);
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', r(3));
    fprintf('%.10g\n', cw * r(1) + ci * r(2) + co * r(3));
end
fprintf('%.10g\n', rowRes(2, 5));
fprintf('%.10g\n', discMean - mu);

% Residuals and flags.
fprintf('%.10g\n', rowRes(2, 2) - (rowRes(2, 4) - N * discMean));
fprintf('%.10g\n', rowRes(2, 6) - 1);
monoFlag = 1;
for i = 2:20
    if rowRes(1, 6 + i) < rowRes(1, 5 + i)
        monoFlag = 0;
    end
end
fprintf('%.10g\n', monoFlag);
fprintf('%.10g\n', rowRes(2, 8) - discMean);
optCost = cw * rowRes(4, 1) + ci * rowRes(4, 2) ...
    + co * rowRes(4, 3);
bwCost = cw * rowRes(2, 1) + ci * rowRes(2, 2) ...
    + co * rowRes(2, 3);
domeCost = cw * rowRes(5, 1) + ci * rowRes(5, 2) ...
    + co * rowRes(5, 3);
fprintf('%.10g\n', optCost <= bwCost);
fprintf('%.10g\n', domeCost <= optCost);

function g = gridVec(h, xmax)
    n = round(xmax / h) + 1;
    g = zeros(1, n);
    for j = 1:n
        g(j) = (j - 1) * h;
    end
end

function p = servicePmf(cv, mu, h, sg)
    % Centred-bin gamma pmf: bin j (point
    % (j-1) h) takes the gamma mass of
    % [(j-1) h - h/2, (j-1) h + h/2), clipped at
    % 0; the tail past the last bin folds into
    % it; then renormalise.
    alpha = 1 / (cv * cv);
    scale = mu / alpha;
    n = length(sg);
    p = zeros(1, n);
    for j = 1:n
        lo = sg(j) - h / 2;
        if lo < 0
            lo = 0;
        end
        hi = sg(j) + h / 2;
        p(j) = gammainc(hi / scale, alpha) ...
            - gammainc(lo / scale, alpha);
    end
    p(n) = p(n) + 1 - gammainc((sg(n) + h / 2) / scale, alpha);
    p = p / sum(p);
end

function appts = schedK(k, d, N)
    appts = zeros(1, N);
    for i = 1:N
        if i > k
            appts(i) = (i - k) * d;
        end
    end
end

function appts = schedDome(k, d, delta, N)
    m = N - k;
    f = zeros(1, m);
    fsum = 0;
    for j = 1:m
        f(j) = 1 + delta * sin(pi * (j - 1) / (m - 1));
        fsum = fsum + f(j);
    end
    appts = zeros(1, N);
    acc = 0;
    for j = 1:m
        acc = acc + d * f(j) * m / fsum;
        appts(k + j) = acc;
    end
end

function r = evaluate(appts, p, h, wg, xg, T, N)
    % Exact Lindley distribution recursion.
    % Returns [total waiting, idle, overtime,
    % expected completion, largest folded tail
    % mass, final mass, E[W(i)] (20),
    % P(W(i) > 30) (20)].
    nw = length(wg);
    w = zeros(1, nw);
    w(1) = 1;
    waits = zeros(1, N);
    p30 = zeros(1, N);
    idle = 0;
    over = 0;
    comp = 0;
    tail = 0;
    for i = 1:N
        waits(i) = sum(w .* wg);
        p30(i) = sum(w .* (wg > 30));
        x = conv(w, p);
        if i < N
            gap = appts(i + 1) - appts(i);
            idle = idle + sum(x .* max(0, gap - xg));
            s = floor(gap / h);
            frac = gap / h - s;
            w2 = zeros(1, nw);
            w2(1) = sum(x(1:(s + 1)));
            src = x((s + 2):(s + nw));
            w2(1:(nw - 1)) = w2(1:(nw - 1)) + frac * src;
            w2(2:nw) = w2(2:nw) + (1 - frac) * src;
            folded = sum(x((s + nw + 1):length(x)));
            if folded > tail
                tail = folded;
            end
            w2(nw) = w2(nw) + folded;
            w = w2;
        else
            over = sum(x .* max(0, appts(N) + xg - T));
            comp = appts(N) + sum(x .* xg);
        end
    end
    r = zeros(1, 46);
    r(1) = sum(waits);
    r(2) = idle;
    r(3) = over;
    r(4) = comp;
    r(5) = tail;
    r(6) = sum(w);
    for i = 1:N
        r(6 + i) = waits(i);
        r(26 + i) = p30(i);
    end
end

function rr = kSwitch(k, WAIT, IDLE, OVER)
    % Ratio ci/cw (co = 1.5 ci, cw = 1) at
    % which the best k + 1 schedule catches the
    % best k schedule, by bisection on the
    % stored grid.  f(r) = best k cost minus
    % best k + 1 cost: negative at small r,
    % positive at large r.
    lo = 0.05;
    hi = 40;
    for it = 1:60
        mid = (lo + hi) / 2;
        if bestCostAt(k, mid, WAIT, IDLE, OVER) ...
                < bestCostAt(k + 1, mid, WAIT, IDLE, OVER)
            lo = mid;
        else
            hi = mid;
        end
    end
    rr = (lo + hi) / 2;
end

function c = bestCostAt(k, rr, WAIT, IDLE, OVER)
    c = 1000000000;
    for di = 1:57
        v = WAIT(k, di) + rr * IDLE(k, di) ...
            + 1.5 * rr * OVER(k, di);
        if v < c
            c = v;
        end
    end
end
