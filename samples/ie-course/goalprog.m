% Goal programming for a four-product plant:
% management sets four targets it cannot all meet --
% profit at least 2200, emissions at most 380, quality
% score at least 520, total units at least 88 -- on top
% of hard resource limits and a contracted minimum of
% 80 units.  Which target should give, by how much,
% and does the answer change if priorities are weights
% (Archimedean / weighted GP) instead of a strict
% ranking (preemptive / lexicographic GP)?
%
% Scenario (all numbers are stated assumptions of the
% exercise, not measurements of a real plant).  Product
% j earns profit cP(j), emits cE(j), scores cQ(j)
% quality points; resource i (1 labour, 2 machine,
% 3 material) is consumed A(i,j) per unit with b(i)
% available.  Product 1 is the profit leader and the
% dirtiest, product 3 the quality leader, product 4
% clean and cheap, product 2 middling at everything.
%
% Formulation.  Each goal i gets two deviation
% variables: goal value + dMinus(i) - dPlus(i) =
% target(i), dMinus, dPlus >= 0.  Only the unwanted
% side is penalised: under-achievement dMinus for the
% three "at least" goals, over-achievement dPlus for
% emissions.  Deviations are normalised to percent of
% target, 100*d/target, so a percent of profit and a
% percent of emissions are comparable units; the
% weighted achievement function is sum_i w(i) *
% (penalised percent deviation).  Base weights
% w = [5 3 2 1]: a percent of profit shortfall costs
% five times a percent of units shortfall.
%
% Order of work.  (1) Individual optima: optimise each
% goal alone over the hard constraints (the contracted
% 80 units stay, else minimum emissions is the empty
% plant) and record all four goal values and percent
% deviations -- this proves no plan meets all targets
% and prices each target against the others.
% (2) Weighted GP at the base weights: plan, goal
% values, both deviation vectors, percent deviations,
% resource use and slack.  (3) Four weight scenarios
% (equal, profit-heavy, green-heavy, quality-heavy).
% (4) Lexicographic GP under three priority orders:
% minimise the first priority's percent deviation,
% fix it at its optimum, then the second, and so on;
% the stage optima and the final plan are printed.
% (5) Sensitivity: sweep the emissions target
% 260..460 at base weights, and sweep the profit
% weight 1..20 with the other weights at base, to find
% where the plan itself flips.  (6) Certificates:
% complementarity max(dMinus.*dPlus), goal-equation
% residual, worst hard-constraint violation, number
% of goals met, unweighted percent-deviation sum --
% all for the base weighted plan.
%
% The witness recomputes everything with scipy HiGHS
% in a different formulation (one penalised slack per
% goal, inequality form, no deviation pair) and checks
% every printed number, including that each printed
% plan is feasible and attains the independent optimum
% achievement -- a certificate, so alternate optima
% cannot hide.
%
% Printed stream, one number per line: demand,
% targets(4), base weights(4); individual optima
% 4 x (flag, x(4), goals(4), pctDev(4)); weighted base
% (flag, achievement, x(4), goals(4), dMinus(4),
% dPlus(4), pctDev(4), use(3), slack(3)); weight
% scenarios 4 x (w(4), achievement, x(4), goals(4),
% pctDev(4)); lexicographic 3 x (4 x (goal, stagePct),
% x(4), goals(4), pctDev(4)); emissions-target sweep
% 7 x (target, achievement, x(4), goals(4));
% profit-weight sweep 8 x (w1, achievement, x(4),
% goals(4)); certificates(5).

A = [2 3 4 1; 4 2 1 3; 3 2 3 2];
b = [240; 230; 210];
G = [30 24 18 11; 9 5 2 1; 2 5 9 7; 1 1 1 1];
targets = [2200 380 520 88];
weights = [5 3 2 1];
demand = 80;
sense = [1 -1 1 1];
wScen = [1 1 1 1; 20 3 2 1; 5 15 2 1; 5 3 15 1];
lexOrders = [1 2 3 4; 2 3 1 4; 3 1 2 4];
emisTargets = [260 300 340 380 400 420 460];
profitWeights = [1 3 5 8 10 11 14 20];

t = targets';
w = weights';

fprintf('%.10g\n', demand);
for i = 1:4
    fprintf('%.10g\n', targets(i));
end
for i = 1:4
    fprintf('%.10g\n', weights(i));
end

% Hard constraints in x only: A x <= b, sum(x) >= demand.
Ahard = [A; -ones(1, 4)];
bhard = [b; -demand];

% (1) Individual optima, one goal at a time.
for i = 1:4
    if sense(i) > 0
        cObj = -G(i, :)';
    else
        cObj = G(i, :)';
    end
    [x, ~, flag] = linprog(cObj, Ahard, bhard, [], [], ...
        zeros(4, 1), []);
    goals = G * x;
    fprintf('%.10g\n', flag);
    for j = 1:4
        fprintf('%.10g\n', x(j));
    end
    for k = 1:4
        fprintf('%.10g\n', goals(k));
    end
    for k = 1:4
        if sense(k) > 0
            dev = max(0, t(k) - goals(k));
        else
            dev = max(0, goals(k) - t(k));
        end
        fprintf('%.10g\n', 100 * dev / t(k));
    end
end

% Goal-programming constraint blocks, variables
% z = [x(4); dMinus(4); dPlus(4)].
Aeq = zeros(4, 12);
for i = 1:4
    Aeq(i, 1:4) = G(i, :);
    Aeq(i, 4 + i) = 1;
    Aeq(i, 8 + i) = -1;
end
Aub = [Ahard zeros(4, 8)];

% (2) Weighted GP at the base weights.
f = zeros(12, 1);
for i = 1:4
    if sense(i) > 0
        f(4 + i) = w(i) * 100 / t(i);
    else
        f(8 + i) = w(i) * 100 / t(i);
    end
end
[z, ach, flag] = linprog(f, Aub, bhard, Aeq, t, ...
    zeros(12, 1), []);
xBase = z(1:4);
dMinus = z(5:8);
dPlus = z(9:12);
goalsBase = G * xBase;
pctBase = zeros(4, 1);
for i = 1:4
    if sense(i) > 0
        pctBase(i) = 100 * dMinus(i) / t(i);
    else
        pctBase(i) = 100 * dPlus(i) / t(i);
    end
end
fprintf('%.10g\n', flag);
fprintf('%.10g\n', ach);
for j = 1:4
    fprintf('%.10g\n', xBase(j));
end
for k = 1:4
    fprintf('%.10g\n', goalsBase(k));
end
for k = 1:4
    fprintf('%.10g\n', dMinus(k));
end
for k = 1:4
    fprintf('%.10g\n', dPlus(k));
end
for k = 1:4
    fprintf('%.10g\n', pctBase(k));
end
useBase = A * xBase;
for i = 1:3
    fprintf('%.10g\n', useBase(i));
end
for i = 1:3
    fprintf('%.10g\n', b(i) - useBase(i));
end

% (3) Weight scenarios.
for s = 1:4
    ws = wScen(s, :)';
    fs = zeros(12, 1);
    for i = 1:4
        if sense(i) > 0
            fs(4 + i) = ws(i) * 100 / t(i);
        else
            fs(8 + i) = ws(i) * 100 / t(i);
        end
    end
    [zs, achS, ~] = linprog(fs, Aub, bhard, Aeq, t, ...
        zeros(12, 1), []);
    xs = zs(1:4);
    goalsS = G * xs;
    for i = 1:4
        fprintf('%.10g\n', ws(i));
    end
    fprintf('%.10g\n', achS);
    for j = 1:4
        fprintf('%.10g\n', xs(j));
    end
    for k = 1:4
        fprintf('%.10g\n', goalsS(k));
    end
    for k = 1:4
        if sense(k) > 0
            dev = max(0, t(k) - goalsS(k));
        else
            dev = max(0, goalsS(k) - t(k));
        end
        fprintf('%.10g\n', 100 * dev / t(k));
    end
end

% (4) Lexicographic GP, three priority orders.  Each
% stage minimises one goal's percent deviation, then
% that deviation variable is capped at its optimum
% (plus a solver tolerance) for all later stages.
for o = 1:3
    order = lexOrders(o, :);
    AubL = Aub;
    bubL = bhard;
    zL = zeros(12, 1);
    for stage = 1:4
        i = order(stage);
        if sense(i) > 0
            idx = 4 + i;
        else
            idx = 8 + i;
        end
        fL = zeros(12, 1);
        fL(idx) = 100 / t(i);
        [zL, stagePct, ~] = linprog(fL, AubL, bubL, ...
            Aeq, t, zeros(12, 1), []);
        fprintf('%.10g\n', i);
        fprintf('%.10g\n', stagePct);
        cap = zeros(1, 12);
        cap(idx) = 1;
        AubL = [AubL; cap];
        bubL = [bubL; zL(idx) + 1e-6];
    end
    xL = zL(1:4);
    goalsL = G * xL;
    for j = 1:4
        fprintf('%.10g\n', xL(j));
    end
    for k = 1:4
        fprintf('%.10g\n', goalsL(k));
    end
    for k = 1:4
        if sense(k) > 0
            dev = max(0, t(k) - goalsL(k));
        else
            dev = max(0, goalsL(k) - t(k));
        end
        fprintf('%.10g\n', 100 * dev / t(k));
    end
end

% (5a) Emissions-target sweep at base weights.
for s = 1:length(emisTargets)
    tS = t;
    tS(2) = emisTargets(s);
    fS = zeros(12, 1);
    for i = 1:4
        if sense(i) > 0
            fS(4 + i) = w(i) * 100 / tS(i);
        else
            fS(8 + i) = w(i) * 100 / tS(i);
        end
    end
    [zS, achS, ~] = linprog(fS, Aub, bhard, Aeq, tS, ...
        zeros(12, 1), []);
    xS = zS(1:4);
    goalsS = G * xS;
    fprintf('%.10g\n', emisTargets(s));
    fprintf('%.10g\n', achS);
    for j = 1:4
        fprintf('%.10g\n', xS(j));
    end
    for k = 1:4
        fprintf('%.10g\n', goalsS(k));
    end
end

% (5b) Profit-weight sweep, other weights at base.
for s = 1:length(profitWeights)
    wS = w;
    wS(1) = profitWeights(s);
    fS = zeros(12, 1);
    for i = 1:4
        if sense(i) > 0
            fS(4 + i) = wS(i) * 100 / t(i);
        else
            fS(8 + i) = wS(i) * 100 / t(i);
        end
    end
    [zS, achS, ~] = linprog(fS, Aub, bhard, Aeq, t, ...
        zeros(12, 1), []);
    xS = zS(1:4);
    goalsS = G * xS;
    fprintf('%.10g\n', profitWeights(s));
    fprintf('%.10g\n', achS);
    for j = 1:4
        fprintf('%.10g\n', xS(j));
    end
    for k = 1:4
        fprintf('%.10g\n', goalsS(k));
    end
end

% (6) Certificates for the base weighted plan.
fprintf('%.10g\n', max(dMinus .* dPlus));
fprintf('%.10g\n', max(abs(goalsBase + dMinus ...
    - dPlus - t)));
fprintf('%.10g\n', max([useBase - b; demand ...
    - sum(xBase); -xBase]));
met = 0;
for i = 1:4
    if pctBase(i) < 1e-9
        met = met + 1;
    end
end
fprintf('%.10g\n', met);
fprintf('%.10g\n', sum(pctBase));
