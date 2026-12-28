% Multi-objective production planning by the
% epsilon-constraint method: a plant makes four
% products and cares about three objectives at once --
% profit (maximise), emissions (minimise) and a
% quality/service score (maximise) -- so no single
% optimum exists. Which plans are Pareto-optimal, what
% does each objective cost the others, and which single
% compromise plan should management pick?
%
% Product j earns profit cP(j), emits cE(j) and scores
% cQ(j) quality points per unit. Resource i (1 labour
% hours, 2 machine hours, 3 raw material, 4 warehouse
% space) is consumed A(i,j) per unit of product j with
% b(i) available, and a contracted minimum of demand
% units in total must be produced (without it, the
% emission objective alone would shut the plant down).
% The coefficients are chosen so the three objectives
% genuinely conflict: product 1 is the most profitable
% and the dirtiest and the lowest quality, product 3 is
% the quality leader, product 4 is clean but earns
% least, product 2 is middling at everything.
%
% Method, in the textbook order. (1) Payoff table:
% optimise each objective alone over the same feasible
% set and record all three objective values at each
% individual optimum. The best value of each column is
% the utopia point (infeasible as a whole: no plan
% attains all three at once); the worst value of each
% column over the payoff rows is the payoff-table nadir
% estimate used for the grid ranges and normalisation.
% (2) Epsilon-constraint sweep: keep profit as the
% objective and demote the other two to constraints,
%   max cP'x  s.t.  A x <= b, sum(x) >= demand,
%                   cE'x <= epsE, cQ'x >= epsQ, x >= 0,
% on a G-by-G grid of (epsE, epsQ) spanning the payoff
% ranges. Infeasible grid cells are counted and
% skipped (linprog exitflag -2); duplicate objective
% vectors are dropped; the survivors are filtered to
% the non-dominated set among the computed points --
% point p dominates q when p is at least as good in
% all three objectives and strictly better in one.
% Plain epsilon-constraint solutions can in principle
% be only weakly Pareto-optimal, which is exactly what
% the dominance filter removes. (3) Compromise
% selection: the frontier point minimising the
% normalised Euclidean distance to utopia,
%   sqrt( sum_k ((obj(k) - utopia(k)) / range(k))^2 ),
% with range(k) the payoff utopia-to-nadir span, so
% each objective counts in units of its own achievable
% swing rather than its raw units.
%
% Every LP is written out explicitly and solved with
% Taraz's linprog -- no multi-objective black box -- so
% the model the reader sees is the model that is
% solved.
%
% Printed values, in order: n products, m resources,
% G grid points per axis, demand; cP; cE; cQ; A row by
% row; b. Payoff table: for each of the three
% individual optima (profit, emission, quality) its x
% and its three objective values. Utopia; payoff nadir.
% The G epsE grid values; the G epsQ grid values.
% Counts: grid cells, feasible cells, unique objective
% vectors, non-dominated points. Per frontier point,
% in sweep order: epsE, epsQ, x, the three objective
% values, normalised distance to utopia. Compromise:
% its frontier index, x, objective values, distance,
% the three normalised deviations from utopia, resource
% use A*x, resource slack b - A*x, total units.
n = 4;
m = 4;
G = 6;
demand = 45;
cP = [55; 38; 30; 22];
cE = [9; 4; 6; 1];
cQ = [1; 4; 10; 2];
A = [2 1 3 1; 1 3 1 2; 3 2 1 1; 1 1 2 3];
b = [120; 100; 110; 90];

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
fprintf('%.10g\n', G);
fprintf('%.10g\n', demand);
for j = 1:n
    fprintf('%.10g\n', cP(j));
end
for j = 1:n
    fprintf('%.10g\n', cE(j));
end
for j = 1:n
    fprintf('%.10g\n', cQ(j));
end
for i = 1:m
    for j = 1:n
        fprintf('%.10g\n', A(i, j));
    end
end
for i = 1:m
    fprintf('%.10g\n', b(i));
end

% Objective rows and senses: minimise sgn(k) * C(k,:)'.
C = [cP'; cE'; cQ'];
sgn = [-1; 1; -1];
% Feasible set: resources plus the demand floor.
Aall = [A; -ones(1, n)];
ball = [b; -demand];

% (1) Payoff table from the individual optima.
payX = zeros(3, n);
payObj = zeros(3, 3);
for k = 1:3
    [x, fv, ef] = linprog(sgn(k) * C(k, :)', Aall, ball, ...
                          [], [], zeros(n, 1), []);
    payX(k, :) = x';
    for r = 1:3
        payObj(k, r) = C(r, :) * x;
    end
end
utopia = zeros(3, 1);
nadir = zeros(3, 1);
for r = 1:3
    if sgn(r) < 0
        utopia(r) = max(payObj(:, r));
        nadir(r) = min(payObj(:, r));
    else
        utopia(r) = min(payObj(:, r));
        nadir(r) = max(payObj(:, r));
    end
end
for k = 1:3
    for j = 1:n
        fprintf('%.10g\n', payX(k, j));
    end
    for r = 1:3
        fprintf('%.10g\n', payObj(k, r));
    end
end
for r = 1:3
    fprintf('%.10g\n', utopia(r));
end
for r = 1:3
    fprintf('%.10g\n', nadir(r));
end

% (2) Epsilon grid over the payoff ranges.
epsEgrid = zeros(G, 1);
epsQgrid = zeros(G, 1);
for i = 1:G
    epsEgrid(i) = utopia(2) + (i - 1) * ...
                  (nadir(2) - utopia(2)) / (G - 1);
    epsQgrid(i) = nadir(3) + (i - 1) * ...
                  (utopia(3) - nadir(3)) / (G - 1);
end
for i = 1:G
    fprintf('%.10g\n', epsEgrid(i));
end
for i = 1:G
    fprintf('%.10g\n', epsQgrid(i));
end

candEps = zeros(G * G, 2);
candX = zeros(G * G, n);
candObj = zeros(G * G, 3);
nFeasible = 0;
nUnique = 0;
for ie = 1:G
    for iq = 1:G
        Aeps = [Aall; cE'; -cQ'];
        beps = [ball; epsEgrid(ie); -epsQgrid(iq)];
        [x, fv, ef] = linprog(-cP, Aeps, beps, [], [], ...
                              zeros(n, 1), []);
        if ef == 1
            nFeasible = nFeasible + 1;
            obj = zeros(3, 1);
            for r = 1:3
                obj(r) = C(r, :) * x;
            end
            dup = 0;
            for t = 1:nUnique
                same = 1;
                for r = 1:3
                    if abs(candObj(t, r) - obj(r)) > 1e-6
                        same = 0;
                    end
                end
                if same == 1
                    dup = 1;
                end
            end
            if dup == 0
                nUnique = nUnique + 1;
                candEps(nUnique, 1) = epsEgrid(ie);
                candEps(nUnique, 2) = epsQgrid(iq);
                candX(nUnique, :) = x';
                candObj(nUnique, :) = obj';
            end
        end
    end
end

% Dominance filter among the computed points.
keep = zeros(nUnique, 1);
nFront = 0;
for t = 1:nUnique
    dominated = 0;
    for s = 1:nUnique
        if s ~= t
            atLeast = 1;
            strict = 0;
            for r = 1:3
                if sgn(r) < 0
                    if candObj(s, r) < candObj(t, r) - 1e-9
                        atLeast = 0;
                    end
                    if candObj(s, r) > candObj(t, r) + 1e-7
                        strict = 1;
                    end
                else
                    if candObj(s, r) > candObj(t, r) + 1e-9
                        atLeast = 0;
                    end
                    if candObj(s, r) < candObj(t, r) - 1e-7
                        strict = 1;
                    end
                end
            end
            if atLeast == 1 && strict == 1
                dominated = 1;
            end
        end
    end
    if dominated == 0
        nFront = nFront + 1;
        keep(nFront) = t;
    end
end

% Normalised distance to utopia per frontier point.
range = zeros(3, 1);
for r = 1:3
    range(r) = abs(nadir(r) - utopia(r));
end
dist = zeros(nFront, 1);
for t = 1:nFront
    acc = 0;
    for r = 1:3
        dev = (candObj(keep(t), r) - utopia(r)) / range(r);
        acc = acc + dev * dev;
    end
    dist(t) = sqrt(acc);
end

fprintf('%.10g\n', G * G);
fprintf('%.10g\n', nFeasible);
fprintf('%.10g\n', nUnique);
fprintf('%.10g\n', nFront);
for t = 1:nFront
    fprintf('%.10g\n', candEps(keep(t), 1));
    fprintf('%.10g\n', candEps(keep(t), 2));
    for j = 1:n
        fprintf('%.10g\n', candX(keep(t), j));
    end
    for r = 1:3
        fprintf('%.10g\n', candObj(keep(t), r));
    end
    fprintf('%.10g\n', dist(t));
end

% (3) Compromise: smallest normalised distance.
[bestDist, bestIdx] = min(dist);
fprintf('%.10g\n', bestIdx);
for j = 1:n
    fprintf('%.10g\n', candX(keep(bestIdx), j));
end
for r = 1:3
    fprintf('%.10g\n', candObj(keep(bestIdx), r));
end
fprintf('%.10g\n', bestDist);
for r = 1:3
    dev = (candObj(keep(bestIdx), r) - utopia(r)) ...
          / range(r);
    fprintf('%.10g\n', dev);
end
xBest = candX(keep(bestIdx), :)';
use = A * xBest;
for i = 1:m
    fprintf('%.10g\n', use(i));
end
for i = 1:m
    fprintf('%.10g\n', b(i) - use(i));
end
fprintf('%.10g\n', sum(xBest));
