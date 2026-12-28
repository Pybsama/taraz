% Clark-Scarf echelon base-stock optimisation of a
% 3-stage serial inventory system (stage 1 retailer,
% stage 2 warehouse, stage 3 plant; unlimited supply
% upstream of stage 3), after Clark and Scarf
% (1960), "Optimal policies for a multi-echelon
% inventory problem", Management Science 6(4).
%
% Model.  Periodic review; iid Poisson demand with
% mean mu per period at the retailer; deterministic
% lead times L1, L2, L3; backordering; linear local
% holding costs h1 > h2 > h3 per unit on hand per
% period and penalty p per unit backordered per
% period.  Timing: arrivals, then ordering, then
% demand; holding and penalty are charged on
% end-of-period stock.  Clark and Scarf proved an
% echelon base-stock policy optimal for this class:
% each stage orders up to an echelon inventory
% position target Sj (echelon = that stage and
% everything downstream of it), S1 <= S2 <= S3.
%
% Solution by the Clark-Scarf decomposition with
% echelon holding costs e1 = h1 - h2, e2 = h2 - h3,
% e3 = h3.  With Lambda_j = L1 + ... + Lj + 1 the
% cumulative lead time plus review period, D_k
% demand over k periods, and Gj*(x) = min over
% z <= x of Gj(z) the induced-penalty envelope:
%   G1(y) = E[ e1 (y - D_{Lambda_1})+
%              + p (D_{Lambda_1} - y)+ ],
%   Gj(y) = E[ ej (y - D_{Lambda_j})+ ]
%           + E[ G_{j-1}*(y - D_{Lj}) ],  j = 2, 3.
% Sj minimises Gj and the optimal expected cost per
% period is G3(S3).  The second term is the price
% of upstream stockouts: stage j - 1 can raise its
% echelon position only to what stage j still holds
% after demand over Lj.  Levels are integers; the
% Gj tables are built on y = -40..85 by exact
% Poisson sums (pmf recurrence, truncated where the
% tail is below 1e-10).  E[(y - D)+] tables use
% A(y + 1) - A(y) = P(D <= y) and
% E[(D - y)+] = A(y) - y + E[D].
%
% Any fixed echelon levels (s1, s2, s3) are costed
% by the same nesting without the minimisation:
%   C = e3 E[(s3 - D_{Lambda_3})+]
%     + E over D_{L3} of [ e2 E[(y2 - D_{Lambda_2})+]
%       + E over D_{L2} of G1(min(s1, y2 - D_{L2})) ],
%   y2 = min(s2, s3 - D_{L3}).
% Expected echelon on-hand, backorders and the
% end-of-period in-stock probability come from the
% same nested expectation; physical on-hand at
% stage j is echelon on-hand j minus echelon
% on-hand j - 1.
%
% Benchmarks, all costed by C above:
% (a) local (installation) base-stock set stage by
%     stage in isolation: sj is the p / (p + hj)
%     quantile of demand over Lj + 1, and the
%     echelon levels are the cumulative sums
%     (s1, s1 + s2, s1 + s2 + s3);
% (b) decoupled echelon quantiles: sj is the
%     p / (p + hj) quantile of demand over
%     Lambda_j, i.e. each echelon sized alone at
%     its local holding cost, ignoring the induced
%     penalty and the echelon holding split;
% (c) no upstream buffer: (S1, S1, S1), the optimal
%     downstream target with nothing held upstream
%     beyond it.
%
% Parameters (synthetic teaching values): mu = 5,
% L = (1, 2, 2), h = (4, 2.5, 1), so e = (1.5, 1.5,
% 1), p = 30.
%
% Printed values, in order (155 numbers):
% mu, L1, L2, L3, h1, h2, h3, e1, e2, e3, p;
% Lambda1, Lambda2, Lambda3; optimal S1, S2, S3,
% buffers S2 - S1, S3 - S2, optimal cost, minima
% of G1, G2, G3; at the optimum: expected echelon
% on-hand 1..3, physical on-hand 1..3, expected
% backorders, in-stock probability, cost split
% e1*ech1, e2*ech2, e3*ech3, p*backorders; local
% installation levels s1, s2, s3; per benchmark
% (local, decoupled, no upstream buffer): levels
% 1..3, cost, gap to optimum, relative gap,
% expected backorders, in-stock probability, total
% physical on-hand; neighbourhood certificate:
% C at S with each coordinate moved -1 and +1
% (six values, order S1-1, S1+1, S2-1, S2+1,
% S3-1, S3+1) and the smallest excess over the
% optimum; penalty sweep p in [10 20 30 60 120]:
% p, S1, S2, S3, cost; lead-time sweep L3 in
% [1 2 3 4]: L3, S1, S2, S3, cost, S3 - S2; demand
% sweep mu in [3 5 7]: mu, S1, S2, S3, cost;
% holding sweep multiplier in [0.5 1 2] applied to
% all echelon holding costs: multiplier, S1, S2,
% S3, cost; residuals: |cost - sum of cost split|,
% |C(S) - cost|, order flag S1 <= S2 <= S3, Poisson
% tail mass cut from the largest distribution.
% One number per line, %.10g.

mu = 5;
L1 = 1;
L2 = 2;
L3 = 2;
h1 = 4;
h2 = 2.5;
h3 = 1;
e1 = h1 - h2;
e2 = h2 - h3;
e3 = h3;
p = 30;

fprintf('%.10g\n', mu);
fprintf('%.10g\n', L1);
fprintf('%.10g\n', L2);
fprintf('%.10g\n', L3);
fprintf('%.10g\n', h1);
fprintf('%.10g\n', h2);
fprintf('%.10g\n', h3);
fprintf('%.10g\n', e1);
fprintf('%.10g\n', e2);
fprintf('%.10g\n', e3);
fprintf('%.10g\n', p);
fprintf('%.10g\n', L1 + 1);
fprintf('%.10g\n', L1 + L2 + 1);
fprintf('%.10g\n', L1 + L2 + L3 + 1);

sol = solveCS(mu, L1, L2, L3, e1, e2, e3, p);
S1 = sol(1);
S2 = sol(2);
S3 = sol(3);
optCost = sol(4);
fprintf('%.10g\n', S1);
fprintf('%.10g\n', S2);
fprintf('%.10g\n', S3);
fprintf('%.10g\n', S2 - S1);
fprintf('%.10g\n', S3 - S2);
fprintf('%.10g\n', optCost);
fprintf('%.10g\n', sol(5));
fprintf('%.10g\n', sol(6));
fprintf('%.10g\n', sol(4));

met = metricsCS(S1, S2, S3, mu, L1, L2, L3);
comp1 = e1 * met(1);
comp2 = e2 * met(2);
comp3 = e3 * met(3);
compP = p * met(4);
fprintf('%.10g\n', met(1));
fprintf('%.10g\n', met(2));
fprintf('%.10g\n', met(3));
fprintf('%.10g\n', met(1));
fprintf('%.10g\n', met(2) - met(1));
fprintf('%.10g\n', met(3) - met(2));
fprintf('%.10g\n', met(4));
fprintf('%.10g\n', met(5));
fprintf('%.10g\n', comp1);
fprintf('%.10g\n', comp2);
fprintf('%.10g\n', comp3);
fprintf('%.10g\n', compP);

% Benchmark levels.
loc1 = poisQuant(mu * (L1 + 1), p / (p + h1));
loc2 = poisQuant(mu * (L2 + 1), p / (p + h2));
loc3 = poisQuant(mu * (L3 + 1), p / (p + h3));
fprintf('%.10g\n', loc1);
fprintf('%.10g\n', loc2);
fprintf('%.10g\n', loc3);
bench = zeros(3, 3);
bench(1, 1) = loc1;
bench(1, 2) = loc1 + loc2;
bench(1, 3) = loc1 + loc2 + loc3;
bench(2, 1) = poisQuant(mu * (L1 + 1), p / (p + h1));
bench(2, 2) = poisQuant(mu * (L1 + L2 + 1), ...
    p / (p + h2));
bench(2, 3) = poisQuant(mu * (L1 + L2 + L3 + 1), ...
    p / (p + h3));
bench(3, 1) = S1;
bench(3, 2) = S1;
bench(3, 3) = S1;
for b = 1:3
    bc = evalC(bench(b, 1), bench(b, 2), bench(b, 3), ...
        mu, L1, L2, L3, e1, e2, e3, p);
    bm = metricsCS(bench(b, 1), bench(b, 2), ...
        bench(b, 3), mu, L1, L2, L3);
    fprintf('%.10g\n', bench(b, 1));
    fprintf('%.10g\n', bench(b, 2));
    fprintf('%.10g\n', bench(b, 3));
    fprintf('%.10g\n', bc);
    fprintf('%.10g\n', bc - optCost);
    fprintf('%.10g\n', bc / optCost - 1);
    fprintf('%.10g\n', bm(4));
    fprintf('%.10g\n', bm(5));
    fprintf('%.10g\n', bm(3));
end

% Neighbourhood certificate around the optimum.
neigh = zeros(1, 6);
neigh(1) = evalC(S1 - 1, S2, S3, mu, L1, L2, L3, ...
    e1, e2, e3, p);
neigh(2) = evalC(S1 + 1, S2, S3, mu, L1, L2, L3, ...
    e1, e2, e3, p);
neigh(3) = evalC(S1, S2 - 1, S3, mu, L1, L2, L3, ...
    e1, e2, e3, p);
neigh(4) = evalC(S1, S2 + 1, S3, mu, L1, L2, L3, ...
    e1, e2, e3, p);
neigh(5) = evalC(S1, S2, S3 - 1, mu, L1, L2, L3, ...
    e1, e2, e3, p);
neigh(6) = evalC(S1, S2, S3 + 1, mu, L1, L2, L3, ...
    e1, e2, e3, p);
minGap = neigh(1) - optCost;
for k = 1:6
    fprintf('%.10g\n', neigh(k));
    if neigh(k) - optCost < minGap
        minGap = neigh(k) - optCost;
    end
end
fprintf('%.10g\n', minGap);

% Penalty sweep.
ps = [10 20 30 60 120];
for k = 1:5
    r = solveCS(mu, L1, L2, L3, e1, e2, e3, ps(k));
    fprintf('%.10g\n', ps(k));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', r(3));
    fprintf('%.10g\n', r(4));
end

% Plant lead-time sweep.
l3s = [1 2 3 4];
for k = 1:4
    r = solveCS(mu, L1, L2, l3s(k), e1, e2, e3, p);
    fprintf('%.10g\n', l3s(k));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', r(3));
    fprintf('%.10g\n', r(4));
    fprintf('%.10g\n', r(3) - r(2));
end

% Demand-mean sweep.
mus = [3 5 7];
for k = 1:3
    r = solveCS(mus(k), L1, L2, L3, e1, e2, e3, p);
    fprintf('%.10g\n', mus(k));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', r(3));
    fprintf('%.10g\n', r(4));
end

% Holding-cost multiplier sweep.
mults = [0.5 1 2];
for k = 1:3
    r = solveCS(mu, L1, L2, L3, e1 * mults(k), ...
        e2 * mults(k), e3 * mults(k), p);
    fprintf('%.10g\n', mults(k));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', r(3));
    fprintf('%.10g\n', r(4));
end

% Residuals.
fprintf('%.10g\n', abs(optCost ...
    - (comp1 + comp2 + comp3 + compP)));
fprintf('%.10g\n', abs(evalC(S1, S2, S3, mu, L1, L2, ...
    L3, e1, e2, e3, p) - optCost));
fprintf('%.10g\n', (S1 <= S2) * (S2 <= S3));
bigMean = mu * (L1 + L2 + L3 + 1);
fprintf('%.10g\n', 1 - sum(poisPmf(bigMean, ...
    dmaxOf(bigMean))));

function dm = dmaxOf(mean)
    dm = ceil(mean + 7 * sqrt(mean) + 5);
end

function pm = poisPmf(mean, dmax)
    pm = zeros(1, dmax + 1);
    pm(1) = exp(-mean);
    for d = 1:dmax
        pm(d + 1) = pm(d) * mean / d;
    end
end

function tab = overTable(mean)
    % A(y) = E[(y - D)+] for y = -40..85, index y+41.
    tab = zeros(1, 126);
    pm = poisPmf(mean, 85);
    cdf = zeros(1, 126);
    run = 0;
    for d = 0:85
        run = run + pm(d + 1);
        cdf(d + 41) = run;
    end
    a = 0;
    for y = -39:85
        % A(y) = A(y - 1) + P(D <= y - 1); the cdf
        % entry for y - 1 < 0 is the zero left in cdf.
        a = a + cdf(y + 40);
        tab(y + 41) = a;
    end
end

function tab = cdfTable(mean)
    tab = zeros(1, 126);
    pm = poisPmf(mean, 85);
    run = 0;
    for d = 0:85
        run = run + pm(d + 1);
        tab(d + 41) = run;
    end
end

function v = lookUp(tab, y)
    idx = y + 41;
    if idx < 1
        idx = 1;
    end
    if idx > 126
        idx = 126;
    end
    v = tab(idx);
end

function g1 = g1Table(mu, L1, e1, p)
    meanA = mu * (L1 + 1);
    aTab = overTable(meanA);
    g1 = zeros(1, 126);
    for y = -40:85
        a = aTab(y + 41);
        g1(y + 41) = e1 * a + p * (a - y + meanA);
    end
end

function r = solveCS(mu, L1, L2, L3, e1, e2, e3, p)
    g1 = g1Table(mu, L1, e1, p);
    g1s = zeros(1, 126);
    run = g1(1);
    for i = 1:126
        if g1(i) < run
            run = g1(i);
        end
        g1s(i) = run;
    end
    aB = overTable(mu * (L1 + L2 + 1));
    pmL2 = poisPmf(mu * L2, dmaxOf(mu * L2));
    g2 = zeros(1, 126);
    for y = -40:85
        s = e2 * aB(y + 41);
        for d = 0:length(pmL2) - 1
            s = s + pmL2(d + 1) * g1s(max(1, y - d + 41));
        end
        g2(y + 41) = s;
    end
    g2s = zeros(1, 126);
    run = g2(1);
    for i = 1:126
        if g2(i) < run
            run = g2(i);
        end
        g2s(i) = run;
    end
    aC = overTable(mu * (L1 + L2 + L3 + 1));
    pmL3 = poisPmf(mu * L3, dmaxOf(mu * L3));
    g3 = zeros(1, 126);
    for y = -40:85
        s = e3 * aC(y + 41);
        for d = 0:length(pmL3) - 1
            s = s + pmL3(d + 1) * g2s(max(1, y - d + 41));
        end
        g3(y + 41) = s;
    end
    r = zeros(1, 6);
    best = g1(1);
    arg = -40;
    for y = -40:85
        if g1(y + 41) < best
            best = g1(y + 41);
            arg = y;
        end
    end
    r(1) = arg;
    r(5) = best;
    best = g2(1);
    arg = -40;
    for y = -40:85
        if g2(y + 41) < best
            best = g2(y + 41);
            arg = y;
        end
    end
    r(2) = arg;
    r(6) = best;
    best = g3(1);
    arg = -40;
    for y = -40:85
        if g3(y + 41) < best
            best = g3(y + 41);
            arg = y;
        end
    end
    r(3) = arg;
    r(4) = best;
end

function c = evalC(s1, s2, s3, mu, L1, L2, L3, ...
        e1, e2, e3, p)
    g1 = g1Table(mu, L1, e1, p);
    aB = overTable(mu * (L1 + L2 + 1));
    aC = overTable(mu * (L1 + L2 + L3 + 1));
    pmL2 = poisPmf(mu * L2, dmaxOf(mu * L2));
    pmL3 = poisPmf(mu * L3, dmaxOf(mu * L3));
    c = e3 * lookUp(aC, s3);
    for d3 = 0:length(pmL3) - 1
        y2 = min(s2, s3 - d3);
        inner = e2 * lookUp(aB, y2);
        for d2 = 0:length(pmL2) - 1
            inner = inner + pmL2(d2 + 1) ...
                * g1(max(1, min(s1, y2 - d2) + 41));
        end
        c = c + pmL3(d3 + 1) * inner;
    end
end

function m = metricsCS(s1, s2, s3, mu, L1, L2, L3)
    meanA = mu * (L1 + 1);
    aA = overTable(meanA);
    fA = cdfTable(meanA);
    aB = overTable(mu * (L1 + L2 + 1));
    aC = overTable(mu * (L1 + L2 + L3 + 1));
    pmL2 = poisPmf(mu * L2, dmaxOf(mu * L2));
    pmL3 = poisPmf(mu * L3, dmaxOf(mu * L3));
    ech1 = 0;
    ech2 = 0;
    bo = 0;
    inst = 0;
    for d3 = 0:length(pmL3) - 1
        y2 = min(s2, s3 - d3);
        ech2 = ech2 + pmL3(d3 + 1) * lookUp(aB, y2);
        for d2 = 0:length(pmL2) - 1
            y1 = min(s1, y2 - d2);
            w = pmL3(d3 + 1) * pmL2(d2 + 1);
            a = lookUp(aA, y1);
            ech1 = ech1 + w * a;
            bo = bo + w * (a - y1 + meanA);
            inst = inst + w * lookUp(fA, y1);
        end
    end
    m = [ech1, ech2, lookUp(aC, s3), bo, inst];
end

function q = poisQuant(mean, prob)
    pm = poisPmf(mean, dmaxOf(mean));
    run = 0;
    q = 0;
    for d = 0:length(pm) - 1
        run = run + pm(d + 1);
        if run >= prob
            q = d;
            break;
        end
    end
end
