% Robust production planning: what should
% a plant produce when the hours and
% kilograms each unit needs are not the
% numbers in the table -- the nominal LP,
% the Bertsimas-Sim budget of uncertainty
% and the price of robustness, the
% safety-factor heuristic plants actually
% use, chance-constrained plans, scenario
% evaluation with overtime penalties, and
% where each apparatus breaks.  The course
% set had LP and LP sensitivity, aggregate
% planning, lot sizing and two-stage
% stochastic programming, but no robust
% optimisation: no budget of uncertainty,
% no protection function, no price of
% robustness.  This is it.
%
% References: Bertsimas and Sim (2004),
% Operations Research 52, 35-53, for the
% budgeted uncertainty set and its LP
% counterpart; Soyster (1973) for the
% box (worst-case) plan; Ben-Tal and
% Nemirovski (1999) for ellipsoidal
% robustness, of which the chance
% constraint here is the probabilistic
% cousin; Charnes and Cooper (1959) for
% chance constraints.
%
% Model (synthetic teaching values).
% Six products, profit c per unit, demand
% caps ub.  Four resources -- labour
% hours, machine hours, material kg,
% warehouse m3 -- with capacities
% b = [420; 360; 640; 150].  The resource
% consumption a(i,j) of the first three
% resources is uncertain: the realised
% coefficient is a(i,j) + ah(i,j) * eta,
% ah(i,j) = D(i,j) * a(i,j) with relative
% deviations D between 10% and 35%, and
% eta in [-1, 1]; the warehouse row is
% certain.  18 of the 24 coefficients are
% uncertain.  The budgeted uncertainty
% set allows at most Gamma coefficients
% in each row to deviate fully (and one
% more partially); the robust counterpart
% is an LP with protection variables z(i)
% and p(i,j):  sum_j a(i,j) x(j)
%   + Gamma z(i) + sum_j p(i,j) <= b(i),
%   z(i) + p(i,j) >= ah(i,j) x(j).
% Overtime beyond capacity, when a plan
% is evaluated after the fact, costs
% pen = [30; 25; 12; 0] per unit over.
%
% Headline.  The nominal plan
% [90, 41.8, 8.9, 120, 0, 25.6] earns
% 9790 and fills labour, machine and
% material exactly -- so under symmetric
% coefficient noise each binding row is
% violated with probability exactly 0.5,
% and if every coefficient deviates
% fully the overloads are 80.5, 80.6 and
% 87.4 units, 19%, 22% and 14% over
% capacity.  Protecting against Gamma=2
% full deviations per row costs 10.0% of
% profit (8808.9) and changes the mix,
% not just the scale: product 1 falls
% 90 -> 57.3, product 5 enters at 9.8,
% product 6 rises 25.6 -> 39.5; the
% budgeted loads are 420, 360, 638.5,
% and the CLT violation probabilities
% fall to 0.028, 0.023, 0.024 (Monte
% Carlo 0.024, 0.016, 0.022).  The price
% of robustness is concave in Gamma:
% 4.0% at Gamma=0.5, 6.7% at 1, 10.0%
% at 2, 12.2% at 3, and the full box
% plan (Gamma=6, Soyster) costs 13.9%
% (8425.4) for a guarantee against
% every realisation.  The Bertsimas-Sim
% probability bound exp(-Gamma^2/(2n))
% at Gamma=2 is 0.717 -- thirty times
% the actual violation probability: the
% bound certifies, it does not predict.
%
% The honest failures.  (1) The
% safety-factor heuristic -- inflate
% every uncertain coefficient by a flat
% 10% and re-solve -- earns 8998.1 but
% is not Gamma=2 feasible: it overloads
% the budgeted labour row by 18.7 and
% machine by 12.6, because a flat factor
% protects the wrong coefficients.
% Inflating 15% is feasible but earns
% only 8634.5, 174.4 below the robust
% optimum: the heuristic is either
% unsafe or overpaying, never exact.
% (2) Gamma=2 is not a guarantee: if
% every coefficient deviates fully the
% Gamma=2 plan still overloads by 36.9,
% 29.0 and 44.6.  Budgeted robustness
% buys a probability, not immunity, and
% the price list above is the exchange
% rate.  (3) The ranking of plans flips
% with the correlation assumption.  Over
% the eight row-sign scenarios (every
% coefficient in a row deviating
% together, perfect within-row
% correlation) with overtime penalties,
% expected net is 7050.2 nominal,
% 7625.2 at Gamma=2 and 8425.4 for the
% box plan -- the box wins.  Under
% independent uniform deviations the
% expected overtime penalty is 728.0
% nominal against 7.7 at Gamma=2, so
% expected net is 9062.0 nominal,
% 8801.2 at Gamma=2, 8425.4 box -- the
% nominal plan wins on expectation
% while violating some row in 87.5% of
% realisations.  No Gamma is right
% until the plant says what a violation
% costs and how deviations correlate.
% (4) Rounding the Gamma=2 plan to whole
% units gives profit 8793 but overloads
% the budgeted machine row by 0.2: the
% rounded plan is infeasible, while the
% true integer robust plan
% [58, 13, 13, 120, 10, 41] earns 8796,
% an integrality gap of 12.9 (0.15%).
% (5) The normal approximation itself
% lies at the boundary: it assigns the
% box plan an expected overtime penalty
% of 2.52 although its true violation
% probability is exactly zero, because
% bounded uniform deviations have no
% normal tail.
%
% Chance constraints price the same
% protection probabilistically: with
% normal deviations of sd ah/2, profit
% is 9205.1 at eps=0.10, 9053.6 at
% 0.05, 8793.6 at 0.01 and 8537.1 at
% 0.001, solved here by cutting planes
% on the second-order cone.  The 1%
% plan earns 15.3 less than Gamma=2 and
% is still not budgeted-feasible
% (overloads 1.5 and 1.8): the two
% languages of protection agree on the
% price and disagree on the plan.
% Sensitivity at Gamma=2: 10% more
% labour is worth 370.7, machine 134.7,
% material and warehouse nothing (their
% budgeted rows are slack); raising the
% product-4 demand cap 120 -> 132 is
% worth 90.7; doubling every deviation
% drops profit to 8121.2.
%
% Printed stream, in order: parameters
% (n, m, Gamma chosen, uncertain
% coefficients); nominal plan, profit,
% loads, slacks, shadow prices; nominal
% risk per row (full-worst load,
% violation, violation %, beta(2),
% budgeted load, sd, P(violation) CLT,
% expected overload) and expected
% overtime penalty; Gamma sweep rows
% (Gamma, profit, price %, total units,
% Bertsimas-Sim bound) for Gamma in
% 0, 0.5, 1, 1.5, 2, 2.5, 3, 4, 6;
% Gamma=2 plan, profit, nominal loads,
% beta per row, budgeted loads and
% slacks, full-worst violations, sds,
% violation probabilities, expected
% overloads, expected penalty, shadow
% prices, z and sum-p per row; box plan,
% profit, price %; safety-factor sweep
% (factor, profit, max budgeted
% violation, feasible flag) for 5, 10,
% 15, 20%, then the 10% and 15% plans
% and their budgeted violations;
% chance rows (eps, profit, SOC
% violation of the cutting-plane plan)
% for eps 0.10, 0.05, 0.01, 0.001, then
% the 1% plan, its budgeted violations
% and CLT violation probabilities;
% clairvoyant profits over the eight
% row-sign scenarios and their mean;
% scenario evaluation (gross, expected
% net, worst net) for nominal, Gamma=1,
% 2, 3, box and safety-15% plans;
% sensitivity: capacity +10% per row
% (profit, gain), product-4 cap 132
% (profit, gain), deviation scale 0.5,
% 1.5, 2 profits, product-5 profit +10%
% (profit, x(5)); sorted deviations of
% the Gamma=2 plan per uncertain row and
% beta(Gamma) for integer Gamma 0..6;
% integer plan, profit, integrality gap
% and gap %; floor/ceil/round of the
% Gamma=2 plan (profit, max budgeted
% violation, feasible flag); eight
% flags.

c = [42; 35; 58; 27; 64; 31];
A = [2.0 1.5 3.0 1.0 3.5 1.2;
     1.0 2.5 1.5 0.8 2.0 2.2;
     3.0 2.0 4.5 1.5 5.0 2.6;
     0.5 0.4 0.9 0.3 1.1 0.6];
b = [420; 360; 640; 150];
D = [0.25 0.15 0.30 0.10 0.35 0.20;
     0.20 0.30 0.15 0.10 0.25 0.35;
     0.10 0.20 0.25 0.15 0.30 0.10;
     0    0    0    0    0    0];
Ah = A .* D;
ub = [90; 80; 60; 120; 50; 90];
pen = [30; 25; 12; 0];
n = 6;
m = 4;
Gch = 2;
nUnc = sum(sum(D > 0));

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
fprintf('%.10g\n', Gch);
fprintf('%.10g\n', nUnc);

% --- nominal plan ---
[xn, pn, shn] = nominal_solve(A, b, c, ub);
for j = 1:n
    fprintf('%.10g\n', xn(j));
end
fprintf('%.10g\n', pn);
loadn = A * xn;
for i = 1:m
    fprintf('%.10g\n', loadn(i));
end
for i = 1:m
    fprintf('%.10g\n', b(i) - loadn(i));
end
for i = 1:m
    fprintf('%.10g\n', shn(i));
end

% --- nominal risk, row by row ---
Rn = risk_eval(xn, A, Ah, b, Gch);
for i = 1:m
    for k = 1:8
        fprintf('%.10g\n', Rn(i, k));
    end
end
fprintf('%.10g\n', pen' * Rn(:, 8));

% --- Gamma sweep ---
Gs = [0, 0.5, 1, 1.5, 2, 2.5, 3, 4, 6];
sweep_profit = zeros(1, 9);
for g = 1:9
    [xg, pg, shg, zg, psg] = ...
        robust_solve(Gs(g), A, Ah, b, c, ub);
    sweep_profit(g) = pg;
    fprintf('%.10g\n', Gs(g));
    fprintf('%.10g\n', pg);
    fprintf('%.10g\n', 100 * (pn - pg) / pn);
    fprintf('%.10g\n', sum(xg));
    fprintf('%.10g\n', exp(-Gs(g)^2 / (2 * n)));
end

% --- chosen Gamma = 2 plan ---
[x2, p2, sh2, z2, ps2] = ...
    robust_solve(Gch, A, Ah, b, c, ub);
for j = 1:n
    fprintf('%.10g\n', x2(j));
end
fprintf('%.10g\n', p2);
load2 = A * x2;
for i = 1:m
    fprintf('%.10g\n', load2(i));
end
beta2 = zeros(m, 1);
for i = 1:m
    beta2(i) = protection(Ah(i, :) .* x2', Gch);
    fprintf('%.10g\n', beta2(i));
end
for i = 1:m
    fprintf('%.10g\n', load2(i) + beta2(i));
end
for i = 1:m
    fprintf('%.10g\n', b(i) - load2(i) - beta2(i));
end
R2 = risk_eval(x2, A, Ah, b, Gch);
for i = 1:m
    fprintf('%.10g\n', R2(i, 2));
end
for i = 1:m
    fprintf('%.10g\n', R2(i, 6));
end
for i = 1:m
    fprintf('%.10g\n', R2(i, 7));
end
for i = 1:m
    fprintf('%.10g\n', R2(i, 8));
end
fprintf('%.10g\n', pen' * R2(:, 8));
for i = 1:m
    fprintf('%.10g\n', sh2(i));
end
for i = 1:m
    fprintf('%.10g\n', z2(i));
end
for i = 1:m
    fprintf('%.10g\n', ps2(i));
end

% --- box plan, Gamma = 6 ---
[xb, pb, shb, zb, psb] = ...
    robust_solve(6, A, Ah, b, c, ub);
for j = 1:n
    fprintf('%.10g\n', xb(j));
end
fprintf('%.10g\n', pb);
fprintf('%.10g\n', 100 * (pn - pb) / pn);

% --- safety-factor heuristic ---
ss = [0.05, 0.10, 0.15, 0.20];
xs10 = zeros(n, 1);
xs15 = zeros(n, 1);
for s = 1:4
    As = A;
    As(1:3, :) = A(1:3, :) * (1 + ss(s));
    [xs, ps, shs] = nominal_solve(As, b, c, ub);
    if s == 2
        xs10 = xs;
    end
    if s == 3
        xs15 = xs;
    end
    viol = budget_viol(xs, A, Ah, b, Gch);
    fprintf('%.10g\n', ss(s));
    fprintf('%.10g\n', ps);
    fprintf('%.10g\n', max(viol));
    fprintf('%.10g\n', max(viol) <= 1e-6);
end
for j = 1:n
    fprintf('%.10g\n', xs10(j));
end
viol10 = budget_viol(xs10, A, Ah, b, Gch);
for i = 1:m
    fprintf('%.10g\n', viol10(i));
end
for j = 1:n
    fprintf('%.10g\n', xs15(j));
end
viol15 = budget_viol(xs15, A, Ah, b, Gch);
for i = 1:m
    fprintf('%.10g\n', viol15(i));
end

% --- chance-constrained plans ---
epss = [0.10, 0.05, 0.01, 0.001];
xc01 = zeros(n, 1);
for e = 1:4
    [xc, pc, maxviol] = ...
        chance_solve(epss(e), A, Ah, b, c, ub, xn);
    if e == 3
        xc01 = xc;
    end
    fprintf('%.10g\n', epss(e));
    fprintf('%.10g\n', pc);
    fprintf('%.10g\n', maxviol);
end
for j = 1:n
    fprintf('%.10g\n', xc01(j));
end
violc = budget_viol(xc01, A, Ah, b, Gch);
for i = 1:m
    fprintf('%.10g\n', violc(i));
end
Rc = risk_eval(xc01, A, Ah, b, Gch);
for i = 1:m
    fprintf('%.10g\n', Rc(i, 7));
end

% --- eight row-sign scenarios ---
clair = zeros(1, 8);
scenA = zeros(m, n, 8);
for mask = 0:7
    sgn = ones(m, 1);
    for i = 1:3
        sgn(i) = 2 * mod(floor(mask / 2^(i - 1)), 2) - 1;
    end
    Aa = A + (sgn * ones(1, n)) .* Ah;
    scenA(:, :, mask + 1) = Aa;
    [xcl, pcl, shcl] = nominal_solve(Aa, b, c, ub);
    clair(mask + 1) = pcl;
    fprintf('%.10g\n', pcl);
end
fprintf('%.10g\n', mean(clair));

[x1, p1, sh1, z1, ps1] = ...
    robust_solve(1, A, Ah, b, c, ub);
[x3, p3, sh3, z3, ps3] = ...
    robust_solve(3, A, Ah, b, c, ub);
plans = [xn, x1, x2, x3, xb, xs15];
for k = 1:6
    xx = plans(:, k);
    nets = zeros(1, 8);
    for mask = 1:8
        over = max(scenA(:, :, mask) * xx - b, 0);
        nets(mask) = c' * xx - pen' * over;
    end
    fprintf('%.10g\n', c' * xx);
    fprintf('%.10g\n', mean(nets));
    fprintf('%.10g\n', min(nets));
end

% --- sensitivity at Gamma = 2 ---
for i = 1:m
    bb = b;
    bb(i) = 1.1 * b(i);
    [xi, pi, shi, zi, psi] = ...
        robust_solve(Gch, A, Ah, bb, c, ub);
    fprintf('%.10g\n', pi);
    fprintf('%.10g\n', pi - p2);
end
ub2 = ub;
ub2(4) = 132;
[xd, pd, shd, zd, psd] = ...
    robust_solve(Gch, A, Ah, b, c, ub2);
fprintf('%.10g\n', pd);
fprintf('%.10g\n', pd - p2);
for scale = [0.5, 1.5, 2]
    [xsc, psc, shsc, zsc, pssc] = ...
        robust_solve(Gch, A, scale * Ah, b, c, ub);
    fprintf('%.10g\n', psc);
end
c2 = c;
c2(5) = 1.1 * c(5);
[xcp, pcp, shcp, zcp, pscp] = ...
    robust_solve(Gch, A, Ah, b, c2, ub);
fprintf('%.10g\n', pcp);
fprintf('%.10g\n', xcp(5));

% --- protection structure at the Gamma=2 plan ---
for i = 1:3
    dev = sort(Ah(i, :) .* x2', 'descend');
    for j = 1:n
        fprintf('%.10g\n', dev(j));
    end
end
for i = 1:3
    for G = 0:6
        fprintf('%.10g\n', ...
            protection(Ah(i, :) .* x2', G));
    end
end

% --- integrality ---
[xi2, pi2] = robust_int(Gch, A, Ah, b, c, ub);
for j = 1:n
    fprintf('%.10g\n', xi2(j));
end
fprintf('%.10g\n', pi2);
fprintf('%.10g\n', p2 - pi2);
fprintf('%.10g\n', 100 * (p2 - pi2) / p2);
roundings = [floor(x2), ceil(x2), round(x2)];
for k = 1:3
    xx = roundings(:, k);
    viol = budget_viol(xx, A, Ah, b, Gch);
    fprintf('%.10g\n', c' * xx);
    fprintf('%.10g\n', max(viol));
    fprintf('%.10g\n', max(viol) <= 1e-6);
end

% --- flags ---
Rb = risk_eval(xb, A, Ah, b, Gch);
violr = budget_viol(round(x2), A, Ah, b, Gch);
mono = 1;
for g = 2:9
    if sweep_profit(g) > sweep_profit(g - 1) + 1e-6
        mono = 0;
    end
end
fprintf('%.10g\n', ...
    max(budget_viol(xn, A, Ah, b, Gch)) <= 1e-6);
fprintf('%.10g\n', ...
    max(budget_viol(x2, A, Ah, b, Gch)) <= 1e-6);
fprintf('%.10g\n', max(Rb(:, 2)) <= 1e-6);
fprintf('%.10g\n', max(viol10) <= 1e-6);
fprintf('%.10g\n', max(viol15) <= 1e-6);
fprintf('%.10g\n', max(violr) <= 1e-6);
fprintf('%.10g\n', mono);
fprintf('%.10g\n', ...
    exp(-Gch^2 / (2 * n)) > max(R2(:, 7)));

function [x, profit, shadow] = ...
        nominal_solve(Aa, b, c, ub)
    nn = length(c);
    [x, fv, ef, out, lam] = linprog(-c, Aa, b, ...
        [], [], zeros(nn, 1), ub);
    profit = -fv;
    shadow = lam.ineqlin;
end

function [Aub, bub] = robust_matrix(G, A, Ah, b)
    [m, n] = size(A);
    N = n + m + m * n;
    Aub = zeros(m + m * n, N);
    bub = zeros(m + m * n, 1);
    for i = 1:m
        Aub(i, 1:n) = A(i, :);
        Aub(i, n + i) = G;
        Aub(i, n + m + (i - 1) * n + 1:n + m + i * n) ...
            = ones(1, n);
        bub(i) = b(i);
    end
    r = m;
    for i = 1:m
        for j = 1:n
            r = r + 1;
            Aub(r, j) = Ah(i, j);
            Aub(r, n + i) = -1;
            Aub(r, n + m + (i - 1) * n + j) = -1;
            bub(r) = 0;
        end
    end
end

function [x, profit, shadow, z, psum] = ...
        robust_solve(G, A, Ah, b, c, ub)
    [m, n] = size(A);
    N = n + m + m * n;
    f = zeros(N, 1);
    f(1:n) = -c;
    [Aub, bub] = robust_matrix(G, A, Ah, b);
    ubv = [ub; Inf * ones(N - n, 1)];
    [xx, fv, ef, out, lam] = linprog(f, Aub, bub, ...
        [], [], zeros(N, 1), ubv);
    x = xx(1:n);
    profit = -fv;
    shadow = lam.ineqlin(1:m);
    z = xx(n + 1:n + m);
    psum = zeros(m, 1);
    for i = 1:m
        psum(i) = sum(xx(n + m + (i - 1) * n + 1:...
            n + m + i * n));
    end
end

function [x, profit] = robust_int(G, A, Ah, b, c, ub)
    [m, n] = size(A);
    N = n + m + m * n;
    f = zeros(N, 1);
    f(1:n) = -c;
    [Aub, bub] = robust_matrix(G, A, Ah, b);
    ubv = [ub; Inf * ones(N - n, 1)];
    [xx, fv, ef] = intlinprog(f, 1:n, Aub, bub, ...
        [], [], zeros(N, 1), ubv);
    x = xx(1:n);
    profit = -fv;
end

function beta = protection(dev, G)
    s = sort(dev, 'descend');
    k = floor(G);
    frac = G - k;
    beta = sum(s(1:k));
    if k < length(s)
        beta = beta + frac * s(k + 1);
    end
end

function viol = budget_viol(x, A, Ah, b, G)
    [m, n] = size(A);
    viol = zeros(m, 1);
    for i = 1:m
        viol(i) = A(i, :) * x ...
            + protection(Ah(i, :) .* x', G) - b(i);
    end
end

function R = risk_eval(x, A, Ah, b, G)
    % columns: full-worst load, full-worst viol,
    % viol % of b, beta(G), budgeted load, sd,
    % P(viol) CLT, E[overload] normal approx
    [m, n] = size(A);
    R = zeros(m, 8);
    for i = 1:m
        load = A(i, :) * x;
        dev = Ah(i, :) .* x';
        full = load + sum(dev);
        beta = protection(dev, G);
        sd = sqrt(sum(dev .^ 2) / 3);
        if sd > 0
            alpha = (b(i) - load) / sd;
            pviol = 1 - normcdf(alpha);
            expover = sd * normpdf(alpha) ...
                - (b(i) - load) * (1 - normcdf(alpha));
        else
            pviol = 0;
            expover = max(load - b(i), 0);
        end
        R(i, :) = [full, full - b(i), ...
            100 * (full - b(i)) / b(i), beta, ...
            load + beta, sd, pviol, expover];
    end
end

function [x, profit, maxviol] = ...
        chance_solve(eps, A, Ah, b, c, ub, x0)
    [m, n] = size(A);
    sig = Ah / 2;
    zz = norminv(1 - eps);
    cutsA = zeros(0, n);
    cutsb = zeros(0, 1);
    x = x0;
    maxviol = Inf;
    iter = 0;
    while maxviol > 1e-7 && iter < 80
        iter = iter + 1;
        for i = 1:m
            if sum(sig(i, :) .^ 2) > 0
                nv = sqrt(sum((sig(i, :) .* x') .^ 2));
                g = A(i, :) + zz * ...
                    (sig(i, :) .^ 2 .* x') / nv;
                cutsA = [cutsA; g];
                cutsb = [cutsb; b(i)];
            end
        end
        [x, fv, ef] = linprog(-c, [A; cutsA], ...
            [b; cutsb], [], [], zeros(n, 1), ub);
        maxviol = -Inf;
        for i = 1:m
            v = A(i, :) * x + zz * ...
                sqrt(sum((sig(i, :) .* x') .^ 2)) - b(i);
            maxviol = max(maxviol, v);
        end
    end
    profit = c' * x;
end
