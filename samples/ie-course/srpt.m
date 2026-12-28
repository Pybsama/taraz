% Shortest remaining processing time (SRPT) in the
% M/G/1 queue: what knowing the job size buys, what
% preemption adds on top of it, and which jobs pay.
%
% The course set had FCFS (queue.m, mg1.m), priority
% classes (cobham.m, priority.m) and processor sharing
% (pshare.m), but no size-based discipline: no SRPT,
% no shortest-job-first (SJF), no conditional response
% E[T(x)] for a job of size x under a discipline that
% uses x.  This is that workflow.
%
% References: Schrage and Miller (1966) for the SRPT
% conditional mean response; Schrage (1968) for the
% optimality of SRPT for mean response among all
% work-conserving disciplines; Cobham (1954) for the
% nonpreemptive-priority formula whose continuum limit
% over size classes is SJF; Pollaczek-Khinchine for
% FCFS; Kleinrock (1976) for processor sharing (PS);
% Harchol-Balter (2013), Performance Modeling and
% Design of Computer Systems, for the size-based
% scheduling formulas collected here.
%
% Model.  Poisson arrivals at rate lambda = 0.9.
% Job size S is lognormal with E[S] = 1 and squared
% coefficient of variation Cs^2 = 9, so E[S^2] = 10,
% sigma^2 = log(1 + Cs^2) = log 10, sigma = 1.5174 and
% the log-mean is -sigma^2/2 = -1.1513; the load is
% rho = lambda E[S] = 0.9.  The parameters are
% synthetic, chosen for this workflow: a stream of
% mostly small jobs whose load is carried by a few
% large ones.  The median size is 0.3162, the 99th
% percentile 10.7916; jobs larger than 10 are 1.14
% percent of arrivals but carry 22.40 percent of the
% load, and jobs larger than 1 are 22.40 percent of
% arrivals carrying 77.60 percent of the load.
% Four disciplines on the same stream:
%   SRPT  always serve the job with least remaining
%         size, preempting freely; needs the remaining
%         size of every job and costless preemption.
%   SJF   serve the smallest waiting job, never
%         preempt; needs the size at arrival only.
%   PS    share the server equally among all jobs
%         present; needs no size information.
%   FCFS  first come, first served; no size use.
% With m1(x) = int_0^x t f(t) dt and
% m2(x) = int_0^x t^2 f(t) dt the partial moments and
% rho(x) = lambda m1(x) the load of jobs of size at
% most x, the exact conditional mean responses are
%   SRPT: lambda m2(x) / (2 (1 - rho(x))^2)
%         + int_0^x dt / (1 - rho(t)),
%   SJF:  x + lambda E[S^2] / (2 (1 - rho(x))^2),
%   PS:   x / (1 - rho),
%   FCFS: x + lambda E[S^2] / (2 (1 - rho)).
% The script evaluates these by trapezoid quadrature
% on a grid in u = log size (72001 points, u in
% [-20, 16], with the residence integral's tail
% below the grid added as exp(u(1))), where the size density becomes a normal
% density in u; the witness recomputes every number
% from the analytic lognormal partial moments and
% adaptive quadrature, sharing no code with this grid.
%
% Headline.  Mean response: SRPT 2.5905, SJF 8.9086,
% PS 10, FCFS 46.  FCFS, the discipline that treats
% every job alike, is 17.76 times worse than SRPT on
% the mean; knowing sizes without preemption (SJF)
% still leaves a factor 3.44 on the table, because a
% small job that arrives during a large job's service
% waits for the whole residual: a job of size 0.1
% answers in 0.1007 under SRPT but 4.6939 under SJF
% and 45.1 under FCFS.  PS buys equal slowdown at a
% mean of 10, 3.86 times SRPT.  Mean number in system
% (Little) is 2.3315 under SRPT against 41.4 under
% FCFS, at the same load and the same work.
%
% Who pays.  SRPT is mean-optimal, not fair: it
% starves large jobs.  A job of size 30 answers in
% 203.37 under SRPT (slowdown 6.78) against 75 under
% FCFS (slowdown 2.50) and 201.11 under SJF; SRPT
% loses to FCFS for every size above the crossover
% 14.04, to SJF above 29.40, and even to PS above
% 155.94.  Those large jobs are rare (size 30 is
% beyond the 99.86th percentile), which is exactly
% why sacrificing them wins the mean -- and why a
% service-level promise per job, rather than on the
% mean, can rationally reject the optimal discipline.
%
% Variability and load.  Holding E[S] = 1 and
% rho = 0.9, raising Cs^2 from 1 to 19 (lognormal
% throughout) moves the SRPT mean DOWN, 2.8950 to
% 2.5499: more variability means more tiny jobs for
% SRPT to clear instantly.  The same change explodes
% FCFS, 10 to 91, and worsens SJF, 4.1588 to 14.6073,
% while PS is flat at 10, insensitive to everything
% but the mean.  Raising the load from 0.5 to 0.95 at
% Cs^2 = 9 moves SRPT only 1.3345 to 3.4659 while
% FCFS goes 6 to 96: size-based scheduling is also
% load insurance.
%
% The honest failure of the naive model.  A planner
% who assumes exponential sizes (Cs^2 = 1, same mean,
% same load) predicts mean responses SRPT 3.0525,
% SJF 4.1969, PS 10, FCFS 10.  Against the lognormal
% truth the FCFS prediction is 4.6 times too low and
% the SJF prediction 2.12 times too low, the PS
% prediction is exact (insensitivity), and the SRPT
% prediction is too HIGH (actual/predicted 0.849):
% the exponential assumption misprices every
% discipline except the one that ignores sizes, and
% it misprices SRPT in the opposite direction from
% the rest.  Shape matters beyond Cs^2 as well: at
% Cs^2 = 1 the lognormal SRPT mean is 2.8950 against
% the exponential 3.0525, while FCFS and PS, which
% see only the first two moments, cannot tell the two
% streams apart at all.
%
% Printed, in order: lambda, rho, Cs^2, sigma^2,
% sigma, log-mean, E[S] and E[S^2] from the grid (8).
% Then eleven size rows for x = 0.01, 0.05, 0.1, 0.25,
% 0.5, 1, 2, 5, 10, 30, 100, twelve numbers each: x,
% P(S > x), load fraction above x, rho(x), m1(x),
% m2(x), E[T(x)] under SRPT, SJF, PS, FCFS, slowdown
% under SRPT, slowdown under FCFS.  Then four quantile
% rows (p, x) for p = 0.5, 0.9, 0.99, 0.999.  Then the
% four mean responses (SRPT, SJF, PS, FCFS), the four
% mean numbers in system, and the ratios FCFS/SRPT,
% PS/SRPT, SJF/SRPT.  Then a load sweep, five rows
% for rho = 0.5, 0.7, 0.8, 0.9, 0.95, six numbers
% each: rho, the four mean responses, FCFS/SRPT.
% Then a variability sweep, four rows for Cs^2 = 1, 4,
% 9, 19 (lognormal, E[S] = 1, rho = 0.9), seven
% numbers each: Cs^2, sigma^2, the four mean
% responses, FCFS/SRPT.  Then the exponential
% mis-specification: the four predicted mean
% responses, the four ratios actual/predicted, and
% three conditional rows for x = 0.1, 1, 10 under
% exponential sizes, four numbers each: x, E[T(x)]
% under SRPT, SJF, FCFS.  Then three crossover sizes:
% SRPT against FCFS, against SJF, against PS.  Then
% four threshold rows for x = 1, 3, 10, 30, four
% numbers each: x, P(S > x), load fraction above x,
% E[S | S > x].  Finally eight boolean checks.

lam = 0.9;
Cs2 = 9;
s2 = log(1 + Cs2);
sig = sqrt(s2);
mu = -s2 / 2;
rho = lam;              % E[S] = 1

N = 72001;
u = linspace(-20, 16, N);
h = u(2) - u(1);
x = exp(u);

[w, m1, m2, F] = lognorm_grid(mu, sig, u, x, h);
[means, Tsrpt, Tsjf, Tps, Tfcfs] = analyse(lam, u, w, x, m1, m2);

% Conditional responses at the tabulated sizes.
xq = [0.01 0.05 0.1 0.25 0.5 1 2 5 10 30 100];
sizeRows = zeros(numel(xq), 12);
for i = 1:numel(xq)
    lq = log(xq(i));
    Fq = interp1(u, F, lq);
    m1q = interp1(u, m1, lq);
    m2q = interp1(u, m2, lq);
    t1 = interp1(u, Tsrpt, lq);
    t2 = interp1(u, Tsjf, lq);
    t3 = interp1(u, Tps, lq);
    t4 = interp1(u, Tfcfs, lq);
    sizeRows(i, :) = [xq(i), 1 - Fq, 1 - m1q, lam * m1q, ...
        m1q, m2q, t1, t2, t3, t4, t1 / xq(i), t4 / xq(i)];
end

% Size quantiles from the grid CDF.
pq = [0.5 0.9 0.99 0.999];
quantRows = zeros(numel(pq), 2);
for i = 1:numel(pq)
    idx = find(F >= pq(i), 1);
    uq = u(idx - 1) + (pq(i) - F(idx - 1)) ...
        * (u(idx) - u(idx - 1)) / (F(idx) - F(idx - 1));
    quantRows(i, :) = [pq(i), exp(uq)];
end

% Load sweep at Cs^2 = 9.
rhoList = [0.5 0.7 0.8 0.9 0.95];
loadRows = zeros(numel(rhoList), 6);
for i = 1:numel(rhoList)
    mi = analyse(rhoList(i), u, w, x, m1, m2);
    loadRows(i, :) = [rhoList(i), mi, mi(4) / mi(1)];
end

% Variability sweep, lognormal, rho = 0.9.
csList = [1 4 9 19];
csRows = zeros(numel(csList), 7);
for i = 1:numel(csList)
    s2i = log(1 + csList(i));
    [wi, m1i, m2i, Fi] = lognorm_grid(-s2i / 2, sqrt(s2i), u, x, h);
    mi = analyse(lam, u, wi, x, m1i, m2i);
    csRows(i, :) = [csList(i), s2i, mi, mi(4) / mi(1)];
end

% Exponential mis-specification: same mean and load.
wExp = exp(u - x);
[m1e, m2e, Fe] = moments(wExp, x, h);
[meansExp, TsrptE, TsjfE, TpsE, TfcfsE] = ...
    analyse(lam, u, wExp, x, m1e, m2e);
xe = [0.1 1 10];
expRows = zeros(numel(xe), 4);
for i = 1:numel(xe)
    lq = log(xe(i));
    expRows(i, :) = [xe(i), interp1(u, TsrptE, lq), ...
        interp1(u, TsjfE, lq), interp1(u, TfcfsE, lq)];
end

% Crossover sizes where SRPT stops winning.
crossFcfs = crossover(u, Tsrpt - Tfcfs);
crossSjf = crossover(u, Tsrpt - Tsjf);
crossPs = crossover(u, Tsrpt - Tps);

% Load concentration above thresholds.
xt = [1 3 10 30];
thrRows = zeros(numel(xt), 4);
for i = 1:numel(xt)
    lq = log(xt(i));
    surv = 1 - interp1(u, F, lq);
    loadAbove = 1 - interp1(u, m1, lq);
    thrRows(i, :) = [xt(i), surv, loadAbove, loadAbove / surv];
end

pr([lam, rho, Cs2, s2, sig, mu, m1(end), m2(end)]);
for i = 1:size(sizeRows, 1)
    pr(sizeRows(i, :));
end
for i = 1:size(quantRows, 1)
    pr(quantRows(i, :));
end
pr(means);
pr(lam * means);
pr([means(4) / means(1), means(3) / means(1), ...
    means(2) / means(1)]);
for i = 1:size(loadRows, 1)
    pr(loadRows(i, :));
end
for i = 1:size(csRows, 1)
    pr(csRows(i, :));
end
pr(meansExp);
pr(means ./ meansExp);
for i = 1:size(expRows, 1)
    pr(expRows(i, :));
end
pr([crossFcfs, crossSjf, crossPs]);
for i = 1:size(thrRows, 1)
    pr(thrRows(i, :));
end
pr(means(1) < means(2));
pr(means(2) < means(3));
pr(means(3) < means(4));
pr(sizeRows(3, 7) < sizeRows(3, 9) / 5);
pr(sizeRows(10, 7) > sizeRows(10, 10));
pr(csRows(4, 3) < csRows(1, 3));
pr(csRows(4, 6) > 9 * csRows(1, 6));
pr(meansExp(4) < means(4) / 4);

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function [w, m1, m2, F] = lognorm_grid(mu, sig, u, x, h)
    % Density of U = log S, then partial moments.
    w = exp(-0.5 * ((u - mu) / sig) .^ 2) / (sig * sqrt(2 * pi));
    [m1, m2, F] = moments(w, x, h);
end

function [m1, m2, F] = moments(w, x, h)
    % Cumulative trapezoid integrals over u:
    % F = int w, m1 = int e^u w, m2 = int e^(2u) w.
    N = numel(w);
    g1 = x .* w;
    g2 = x .* x .* w;
    F = [0, cumsum(0.5 * (w(1:N-1) + w(2:N)) * h)];
    m1 = [0, cumsum(0.5 * (g1(1:N-1) + g1(2:N)) * h)];
    m2 = [0, cumsum(0.5 * (g2(1:N-1) + g2(2:N)) * h)];
end

function [means, Tsrpt, Tsjf, Tps, Tfcfs] = analyse(lam, u, w, x, m1, m2)
    % Conditional mean response arrays on the grid and
    % their means under the size density w in u.
    ES = m1(end);
    ES2 = m2(end);
    rho = lam * ES;
    h = u(2) - u(1);
    N = numel(u);
    gr = x ./ (1 - lam * m1);
    res = exp(u(1)) + [0, cumsum(0.5 * (gr(1:N-1) + gr(2:N)) * h)];
    Tsrpt = lam * m2 ./ (2 * (1 - lam * m1) .^ 2) + res;
    Tsjf = lam * ES2 ./ (2 * (1 - lam * m1) .^ 2) + x;
    Tps = x / (1 - rho);
    Tfcfs = lam * ES2 / (2 * (1 - rho)) + x;
    means = [trapz(u, Tsrpt .* w), trapz(u, Tsjf .* w), ...
        ES / (1 - rho), ES + lam * ES2 / (2 * (1 - rho))];
end

function xc = crossover(u, d)
    % First sign change of d on the grid, linearly
    % interpolated in u, returned as a size.
    N = numel(u);
    idx = find(d(1:N-1) .* d(2:N) < 0, 1);
    uRoot = u(idx) - d(idx) * (u(idx + 1) - u(idx)) ...
        / (d(idx + 1) - d(idx));
    xc = exp(uRoot);
end
