% Processor sharing in the M/G/1 queue:
% every job present receives an equal share
% 1/n of the server, so mean response is
% proportional to job size, insensitive to
% the service distribution beyond its mean,
% and fair in slowdown -- and the price is
% paid by large jobs, by the mean when
% service is regular, and by any real
% round-robin implementation whose quantum
% switching is not free.
% The course set had FCFS (queue.m, mg1.m),
% priority (cobham.m, priority.m) and
% polling, but no sharing discipline: no
% conditional response E[T(x)], no slowdown
% fairness statement, no insensitivity
% workflow.  This is that workflow.
%
% References: Kleinrock (1976), Queueing
% Systems vol. 2, for the processor-sharing
% mean response; Coffman, Muntz and Trotter
% (1970) for the conditional response and
% its insensitivity; Harchol-Balter (2013),
% Performance Modeling and Design of
% Computer Systems, ch. 31, for slowdown
% and the PS/FCFS comparison;
% Pollaczek-Khinchine for the FCFS side.
%
% Model.  Poisson arrivals lambda = 1.
% Job size is two-point: small x = 0.25
% with probability 0.8, large x = 3 with
% probability 0.2 (a request stream of many
% short jobs and few long ones).  E[S] =
% 0.8, E[S^2] = 1.85, Cs^2 = 1.890625,
% load rho = 0.8.  Under PS a job of size
% x has mean response
%   E[T(x)] = x / (1 - rho),
% whatever the size distribution: only the
% mean enters, through rho.  Under FCFS
%   E[T(x)] = Wq + x,
%   Wq = lambda E[S^2] / (2 (1 - rho))
%      = 4.625,
% the same queue wait for every size.
%
% Headline.  PS: small 1.25, large 15,
% slowdown E[T(x)]/x = 5 for both -- equal
% slowdown is the fairness PS buys.  FCFS:
% small 4.875 (slowdown 19.5), large 7.625
% (slowdown 2.54): the small job waits
% behind whatever large job is in service.
% The curves cross at x* = 1.15625: below
% it PS wins, above it FCFS wins, and at
% x = 0.01 FCFS response is 92.7 times PS.
% Mean response: PS 4 (= E[S]/(1-rho)),
% FCFS 5.425; mean number in system 4
% against 5.425 (Little).  PS wins the mean
% here only because Cs^2 > 1.
%
% Insensitivity, and its flip side.  Hold
% E[S] and rho fixed and sweep Cs^2 over
% [0 0.5 1 2 4 9]: PS responses do not
% move at all (small 1.25, large 15 in
% every row), while FCFS mean response
% runs 2.4, 3.2, 4, 5.6, 8.8, 16.8.  At
% Cs^2 = 1 the means tie at 4; below it
% FCFS has the better mean -- deterministic
% service gives FCFS mean 2.4 against PS 4,
% so PS pays 67% on the mean for fairness
% it may not need.  Above it PS wins the
% mean as well, by 4.2x at Cs^2 = 9.
% Insensitivity is insurance, and like all
% insurance it has a premium when the bad
% case does not occur.
%
% Number in system.  P(N = n) =
% (1 - rho) rho^n, the M/M/1 geometric
% law, again insensitive: P(N = 0) = 0.2,
% E[N] = 4, Var(N) = 20, P(N >= 10) =
% 0.1074, P(N >= 20) = 0.01153.  Fairness
% does not thin the tail of congestion.
%
% Load, the first failure.  Slowdown
% 1/(1-rho) is 1.25 at rho = 0.2, 5 at
% 0.8, 20 at 0.95, 100 at 0.99, where the
% large job's mean response is 300 and the
% small job's is 25 -- still exactly fair,
% and useless to both.  PS has no priority
% escape hatch: at high load every class
% drowns at the same slowdown, where a
% priority system (cobham.m) at least keeps
% its top class alive.
%
% Round robin, the honest failure.  PS is
% an idealisation: infinitely divisible
% service, zero switching cost.  Implement
% it as round robin with quantum q and a
% switching overhead delta = 0.01 per
% quantum: a job of size x then costs
% x + ceil(x/q) delta of server.  Mean
% overhead is 0.014 at q = 1 (effective
% load 0.814, small-job response about
% 1.40 by the PS formula at the effective
% load, against the ideal 1.25), 0.084 at
% q = 0.1 (load 0.884, response about
% 2.41), and 0.16 at q = 0.05 (load 0.96,
% response about 7.5, six times ideal).
% At q = 0.01 overhead is 0.8 -- as large
% as the work itself -- effective load
% 1.6, and there is no steady state at
% all, although the nominal load is 0.8.
% The finer the quantum, the closer RR
% tracks PS fairness and the more capacity
% the tracking itself consumes; past
% q about 0.04 the approximation destroys
% the system it approximates.  The printed
% approximate response at q = 0.01 is
% negative, which is the algebra saying
% the queue diverges.
%
% Printed stream, in order: parameters
% (lambda, p small, p large, x small,
% x large); headline class rows (p, x,
% rho contribution, T PS, T FCFS,
% slowdown PS, slowdown FCFS, L PS) for
% small then large; summary (E[S], E[S^2],
% Cs^2, rho, Wq FCFS, mean T PS, mean T
% FCFS, L PS, L FCFS, crossover x*);
% conditional-response rows (x, T PS,
% T FCFS, ratio FCFS/PS, slowdown FCFS)
% for x in [0.01 0.05 0.1 0.25 0.5 1 2 3
% 5 10]; insensitivity rows (Cs^2, E[S^2],
% Wq FCFS, T FCFS small, T FCFS large,
% mean T FCFS, T PS small) for Cs^2 in
% [0 0.5 1 2 4 9]; load rows (rho, lambda,
% slowdown PS, T small PS, T large PS,
% Wq FCFS, T small FCFS) for rho in
% [0.2 0.5 0.8 0.9 0.95 0.99]; round-robin
% rows (q, overhead small, overhead large,
% mean overhead, effective load, approx
% T small) for q in [1 0.5 0.25 0.1 0.05
% 0.01]; number-in-system rows (n, P(N=n),
% P(N<=n)) for n = 0..15; tail summary
% (P(N>=10), P(N>=20), E[N], Var(N));
% eight flags.

lam = 1;
p = [0.8 0.2];
x = [0.25 3];
fprintf('%.10g\n', lam);
for k = 1:2
    fprintf('%.10g\n', p(k));
end
for k = 1:2
    fprintf('%.10g\n', x(k));
end

ES = 0;
ES2 = 0;
for k = 1:2
    ES = ES + p(k) * x(k);
    ES2 = ES2 + p(k) * x(k)^2;
end
rho = lam * ES;
cs2 = ES2 / ES^2 - 1;
WqF = lam * ES2 / (2 * (1 - rho));
Tps = zeros(1, 2);
Tfc = zeros(1, 2);
for k = 1:2
    Tps(k) = x(k) / (1 - rho);
    Tfc(k) = WqF + x(k);
    fprintf('%.10g\n', p(k));
    fprintf('%.10g\n', x(k));
    fprintf('%.10g\n', lam * p(k) * x(k));
    fprintf('%.10g\n', Tps(k));
    fprintf('%.10g\n', Tfc(k));
    fprintf('%.10g\n', Tps(k) / x(k));
    fprintf('%.10g\n', Tfc(k) / x(k));
    fprintf('%.10g\n', lam * p(k) * Tps(k));
end
meanTps = ES / (1 - rho);
meanTfc = WqF + ES;
xStar = WqF * (1 - rho) / rho;
fprintf('%.10g\n', ES);
fprintf('%.10g\n', ES2);
fprintf('%.10g\n', cs2);
fprintf('%.10g\n', rho);
fprintf('%.10g\n', WqF);
fprintf('%.10g\n', meanTps);
fprintf('%.10g\n', meanTfc);
fprintf('%.10g\n', lam * meanTps);
fprintf('%.10g\n', lam * meanTfc);
fprintf('%.10g\n', xStar);

% Conditional response curve.
xs = [0.01 0.05 0.1 0.25 0.5 1 2 3 5 10];
ratioTiny = 0;
for i = 1:10
    xx = xs(i);
    tps = xx / (1 - rho);
    tfc = WqF + xx;
    fprintf('%.10g\n', xx);
    fprintf('%.10g\n', tps);
    fprintf('%.10g\n', tfc);
    fprintf('%.10g\n', tfc / tps);
    fprintf('%.10g\n', tfc / xx);
    if xx == 0.01
        ratioTiny = tfc / tps;
    end
end

% Insensitivity: Cs^2 sweep at fixed mean.
cs = [0 0.5 1 2 4 9];
meanFcDet = 0;
meanFcCs9 = 0;
for i = 1:6
    c = cs(i);
    es2 = (1 + c) * ES^2;
    wq = lam * es2 / (2 * (1 - rho));
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', es2);
    fprintf('%.10g\n', wq);
    fprintf('%.10g\n', wq + x(1));
    fprintf('%.10g\n', wq + x(2));
    fprintf('%.10g\n', wq + ES);
    fprintf('%.10g\n', x(1) / (1 - rho));
    if c == 0
        meanFcDet = wq + ES;
    end
    if c == 9
        meanFcCs9 = wq + ES;
    end
end

% Load sweep: lambda scaled, sizes fixed.
rhos = [0.2 0.5 0.8 0.9 0.95 0.99];
slow99 = 0;
tLarge99 = 0;
for i = 1:6
    r = rhos(i);
    l = r / ES;
    wq = l * ES2 / (2 * (1 - r));
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', l);
    fprintf('%.10g\n', 1 / (1 - r));
    fprintf('%.10g\n', x(1) / (1 - r));
    fprintf('%.10g\n', x(2) / (1 - r));
    fprintf('%.10g\n', wq);
    fprintf('%.10g\n', wq + x(1));
    if r == 0.99
        slow99 = 1 / (1 - r);
        tLarge99 = x(2) / (1 - r);
    end
end

% Round robin with switching overhead.
delta = 0.01;
qs = [1 0.5 0.25 0.1 0.05 0.01];
rhoEffFine = 0;
tSmallQ05 = 0;
for i = 1:6
    q = qs(i);
    oh1 = ceil(x(1) / q) * delta;
    oh2 = ceil(x(2) / q) * delta;
    eoh = p(1) * oh1 + p(2) * oh2;
    rhoEff = lam * (ES + eoh);
    tApprox = (x(1) + oh1) / (1 - rhoEff);
    fprintf('%.10g\n', q);
    fprintf('%.10g\n', oh1);
    fprintf('%.10g\n', oh2);
    fprintf('%.10g\n', eoh);
    fprintf('%.10g\n', rhoEff);
    fprintf('%.10g\n', tApprox);
    if q == 0.01
        rhoEffFine = rhoEff;
    end
    if q == 0.05
        tSmallQ05 = tApprox;
    end
end

% Number in system: geometric, insensitive.
cdf = 0;
for n = 0:15
    pn = (1 - rho) * rho^n;
    cdf = cdf + pn;
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', pn);
    fprintf('%.10g\n', cdf);
end
fprintf('%.10g\n', rho^10);
fprintf('%.10g\n', rho^20);
fprintf('%.10g\n', rho / (1 - rho));
fprintf('%.10g\n', rho / (1 - rho)^2);

% Flags.
fprintf('%.10g\n', flag( ...
    abs(Tps(1) / x(1) - Tps(2) / x(2)) < 1e-9 ...
    && Tfc(1) / x(1) > 7 * Tfc(2) / x(2)));
fprintf('%.10g\n', flag(Tps(1) < Tfc(1) ...
    && Tps(2) > Tfc(2) && xStar > x(1) ...
    && xStar < x(2)));
fprintf('%.10g\n', flag(ratioTiny > 90));
fprintf('%.10g\n', flag(meanFcDet < meanTps ...
    && meanFcCs9 > 4 * meanTps));
fprintf('%.10g\n', flag(abs(meanTps ...
    - (p(1) * Tps(1) + p(2) * Tps(2))) < 1e-9));
fprintf('%.10g\n', flag(slow99 > 99 ...
    && tLarge99 > 299));
fprintf('%.10g\n', flag(rhoEffFine > 1.5 ...
    && rho < 1));
fprintf('%.10g\n', flag(tSmallQ05 ...
    > 5 * Tps(1)));

function f = flag(cond)
    if cond
        f = 1;
    else
        f = 0;
    end
end
