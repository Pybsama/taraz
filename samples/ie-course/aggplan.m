% Aggregate production planning over a 12-month horizon
% (program-rezi-ye tolid-e edghami): monthly demand
% forecast D(t), a regular workforce that can be hired
% and fired at a cost, overtime, subcontracting,
% inventory holding and backlog (shortage) costs.
% Unlike the 6-month aggregate.m heuristic comparison,
% the plan here is solved exactly as a mixed-integer
% program with intlinprog, and its LP relaxation is
% solved with linprog as a lower bound.
%
% Decisions per month t = 1..12:
%   W(t)  workforce (integer), H(t) hires (integer),
%   F(t)  fires (integer), P(t) regular production,
%   O(t)  overtime production, S(t) subcontracted units,
%   I(t)  ending inventory, B(t) ending backlog.
% Model (all variables >= 0):
%   W(t) - W(t-1) = H(t) - F(t),   W(0) = W0
%   I(t) - B(t) = I(t-1) - B(t-1) + P(t) + O(t) + S(t)
%                 - D(t),          I(0) = I0, B(0) = 0
%   P(t) <= prod * W(t)            (regular capacity)
%   O(t) <= ot_frac * prod * W(t)  (overtime cap)
%   S(t) <= sub_cap                (subcontract cap)
%   I(12) >= target, B(12) = 0     (terminal conditions:
%        safety stock kept, no backlog dumped past the
%        horizon)
%   min  wage*sum W + hire_c*sum H + fire_c*sum F
%        + ot_c*sum O + sub_c*sum S
%        + hold_c*sum I + back_c*sum B
% The wage is paid per worker-month whether or not the
% capacity is used, so regular production itself has
% no marginal cost beyond the workforce that enables
% it; overtime and subcontracting are priced per unit
% (labour included). Material cost common to every
% unit however made is omitted, as it cannot change
% the ranking of plans that meet the same demand.
%
% Two textbook strategies are costed on the same
% accounting for contrast, both regular-time only (no
% overtime, subcontracting or backlog) and both ending
% at the same safety-stock target:
%   chase: each month the workforce is set to the
%          smallest integer whose regular capacity
%          covers that month's demand plus (in month
%          12) the target, net of inventory on hand;
%          production is exactly the net need, so
%          inventory returns to (near) zero monthly.
%   level: the smallest constant workforce whose
%          cumulative regular production never lets
%          inventory go negative and ends at or above
%          the target; production runs at full regular
%          capacity every month, so peaks are covered
%          from stock built in slack months.
%
% What-ifs, each re-solved exactly from scratch:
%   (A) every month's demand up 15 percent, rounded
%       up to whole units (growth = 1.15);
%   (B) holding cost doubled (hold_mult = 2), base
%       demand.
%
% Sensitivity sweeps, each point re-solved exactly
% (MILP optimum and LP bound) at base demand:
%   holding-cost multiplier [0.25 0.5 1 2 4], i.e.
%     holding rate [5 10 20 40 80] at ot_frac 0.15;
%   overtime cap fraction [0 0.05 0.10 0.15 0.25
%     0.50] at holding rate 20.  The multiplier-1 and
%     fraction-0.15 rows repeat the base case, so the
%     sweeps are anchored to the optimum above.
%
% Printed values, in order (all %.10g, one per line):
%   T; D(1..T); prod; W0; I0; target; wage; hire_c;
%   fire_c; hold_c; back_c; ot_c; sub_c; ot_frac;
%   sub_cap; growth; hold_mult; total demand; average
%   monthly demand; peak demand; first peak month.
%   Then the base optimum block (see print_case):
%   demand D(1..T); holding cost used; LP bound;
%   MILP optimum; integrality gap (absolute, percent
%   of LP bound); linprog exitflag; intlinprog
%   exitflag; per month t: W H F P O S I B; totals of
%   W H F P O S I B; cost components (wage, hire,
%   fire, overtime, subcontract, holding, backlog);
%   total cost; peak inventory; peak backlog; months
%   with overtime; months with subcontracting; months
%   with backlog; minimum workforce; maximum
%   workforce; cost per unit of demand.
%   Then chase, then level (level preceded by its
%   constant workforce): W(1..T); P(1..T); I(1..T);
%   total hires; total fires; peak inventory; ending
%   inventory; the seven cost components; total cost;
%   excess over the MILP optimum (absolute, percent).
%   Then what-if A block, its optimum delta versus
%   base (absolute, percent); what-if B block, its
%   optimum delta versus base (absolute, percent).
%   Then the holding sweep, 5 rows, and the overtime
%   sweep, 6 rows, each row [sweep parameter, LP
%   bound, MILP optimum, optimum delta versus base
%   (absolute, percent), totals of W H F P O S I B,
%   peak inventory] (14 per row, 154 in all; 708
%   printed values in total).
D = [1400 1300 1500 1700 1900 2100 2300 2200 1900 1700 1500 1600];
prod = 20;          % units per worker-month, regular
W0 = 85;            % workforce before month 1
I0 = 200;           % starting inventory, units
target = 100;       % required ending inventory
wage = 1600;        % per worker-month
hire_c = 1800;      % per hire
fire_c = 2600;      % per fire
hold_c = 20;        % per unit-month of ending stock
back_c = 100;       % per unit-month of ending backlog
ot_c = 145;         % per overtime unit
sub_c = 155;        % per subcontracted unit
ot_frac = 0.15;     % overtime cap, share of regular
sub_cap = 300;      % subcontract cap, units/month
growth = 1.15;      % what-if A demand factor
hold_mult = 2;      % what-if B holding multiplier
T = length(D);

fprintf('%.10g\n', T);
print_row(D);
fprintf('%.10g\n', prod);
fprintf('%.10g\n', W0);
fprintf('%.10g\n', I0);
fprintf('%.10g\n', target);
fprintf('%.10g\n', wage);
fprintf('%.10g\n', hire_c);
fprintf('%.10g\n', fire_c);
fprintf('%.10g\n', hold_c);
fprintf('%.10g\n', back_c);
fprintf('%.10g\n', ot_c);
fprintf('%.10g\n', sub_c);
fprintf('%.10g\n', ot_frac);
fprintf('%.10g\n', sub_cap);
fprintf('%.10g\n', growth);
fprintf('%.10g\n', hold_mult);
fprintf('%.10g\n', sum(D));
fprintf('%.10g\n', sum(D) / T);
peak = max(D);
fprintf('%.10g\n', peak);
peak_month = 1;
for t = T:-1:1
    if D(t) == peak
        peak_month = t;
    end
end
fprintf('%.10g\n', peak_month);

% Base optimum (exact MILP) and LP bound.
base_obj = print_case(D, hold_c, prod, W0, I0, target, ...
    wage, hire_c, fire_c, back_c, ot_c, sub_c, ...
    ot_frac, sub_cap);

% Chase strategy.
Wc = zeros(1, T); Pc = zeros(1, T); Ic = zeros(1, T);
inv = I0;
for t = 1:T
    need = D(t) - inv;
    if t == T
        need = need + target;
    end
    if need < 0
        need = 0;
    end
    Wc(t) = ceil(need / prod);
    Pc(t) = need;
    inv = inv + Pc(t) - D(t);
    Ic(t) = inv;
end
print_strategy(Wc, Pc, Ic, W0, wage, hire_c, fire_c, ...
    hold_c, base_obj);

% Level strategy: smallest constant workforce that
% never stocks out and ends at or above target.
level_W = 0;
for W = 1:300
    inv = I0; feasible = 1;
    for t = 1:T
        inv = inv + prod * W - D(t);
        if inv < 0
            feasible = 0;
        end
    end
    if inv < target
        feasible = 0;
    end
    if feasible == 1 && level_W == 0
        level_W = W;
    end
end
Wl = level_W * ones(1, T);
Pl = prod * Wl;
Il = zeros(1, T);
inv = I0;
for t = 1:T
    inv = inv + Pl(t) - D(t);
    Il(t) = inv;
end
fprintf('%.10g\n', level_W);
print_strategy(Wl, Pl, Il, W0, wage, hire_c, fire_c, ...
    hold_c, base_obj);

% What-if A: demand +15 percent, rounded up.
Da = ceil(growth * D);
obj_a = print_case(Da, hold_c, prod, W0, I0, target, ...
    wage, hire_c, fire_c, back_c, ot_c, sub_c, ...
    ot_frac, sub_cap);
fprintf('%.10g\n', obj_a - base_obj);
fprintf('%.10g\n', 100 * (obj_a / base_obj - 1));

% What-if B: holding cost doubled.
obj_b = print_case(D, hold_mult * hold_c, prod, W0, ...
    I0, target, wage, hire_c, fire_c, back_c, ot_c, ...
    sub_c, ot_frac, sub_cap);
fprintf('%.10g\n', obj_b - base_obj);
fprintf('%.10g\n', 100 * (obj_b / base_obj - 1));

% Sensitivity: holding-cost multiplier sweep.
hold_mults = [0.25 0.5 1 2 4];
for k = 1:length(hold_mults)
    print_sweep(hold_mults(k), D, hold_mults(k) * hold_c, ...
        prod, W0, I0, target, wage, hire_c, fire_c, ...
        back_c, ot_c, sub_c, ot_frac, sub_cap, base_obj);
end

% Sensitivity: overtime-cap fraction sweep.
ot_fracs = [0 0.05 0.10 0.15 0.25 0.50];
for k = 1:length(ot_fracs)
    print_sweep(ot_fracs(k), D, hold_c, prod, W0, I0, ...
        target, wage, hire_c, fire_c, back_c, ot_c, ...
        sub_c, ot_fracs(k), sub_cap, base_obj);
end

function print_sweep(param, D, hold, prod, W0, I0, ...
        target, wage, hire_c, fire_c, back_c, ot_c, ...
        sub_c, ot_frac, sub_cap, base_obj)
    % Re-solve one sensitivity point exactly and print
    % its sweep row (see header).
    T = length(D);
    [x, obj, lp_obj, ~, ~] = solve_case(D, hold, prod, ...
        W0, I0, target, wage, hire_c, fire_c, back_c, ...
        ot_c, sub_c, ot_frac, sub_cap);
    fprintf('%.10g\n', param);
    fprintf('%.10g\n', lp_obj);
    fprintf('%.10g\n', obj);
    fprintf('%.10g\n', obj - base_obj);
    fprintf('%.10g\n', 100 * (obj / base_obj - 1));
    for blk = 1:8
        fprintf('%.10g\n', sum(x((blk - 1) * T + 1:blk * T)));
    end
    fprintf('%.10g\n', max(x(6*T + 1:7*T)));
end

function obj = print_case(D, hold, prod, W0, I0, ...
        target, wage, hire_c, fire_c, back_c, ot_c, ...
        sub_c, ot_frac, sub_cap)
    % Solve one case exactly (MILP) with its LP bound
    % and print the case block documented in the header.
    T = length(D);
    [x, obj, lp_obj, lp_flag, int_flag] = solve_case( ...
        D, hold, prod, W0, I0, target, wage, hire_c, ...
        fire_c, back_c, ot_c, sub_c, ot_frac, sub_cap);
    W = x(1:T)'; H = x(T+1:2*T)'; F = x(2*T+1:3*T)';
    P = x(3*T+1:4*T)'; O = x(4*T+1:5*T)';
    S = x(5*T+1:6*T)'; I = x(6*T+1:7*T)';
    B = x(7*T+1:8*T)';
    comp = [wage * sum(W), hire_c * sum(H), ...
        fire_c * sum(F), ot_c * sum(O), sub_c * sum(S), ...
        hold * sum(I), back_c * sum(B)];

    print_row(D);
    fprintf('%.10g\n', hold);
    fprintf('%.10g\n', lp_obj);
    fprintf('%.10g\n', obj);
    fprintf('%.10g\n', obj - lp_obj);
    fprintf('%.10g\n', 100 * (obj / lp_obj - 1));
    fprintf('%.10g\n', lp_flag);
    fprintf('%.10g\n', int_flag);
    for t = 1:T
        fprintf('%.10g\n', W(t));
        fprintf('%.10g\n', H(t));
        fprintf('%.10g\n', F(t));
        fprintf('%.10g\n', P(t));
        fprintf('%.10g\n', O(t));
        fprintf('%.10g\n', S(t));
        fprintf('%.10g\n', I(t));
        fprintf('%.10g\n', B(t));
    end
    fprintf('%.10g\n', sum(W));
    fprintf('%.10g\n', sum(H));
    fprintf('%.10g\n', sum(F));
    fprintf('%.10g\n', sum(P));
    fprintf('%.10g\n', sum(O));
    fprintf('%.10g\n', sum(S));
    fprintf('%.10g\n', sum(I));
    fprintf('%.10g\n', sum(B));
    print_row(comp);
    fprintf('%.10g\n', sum(comp));
    fprintf('%.10g\n', max(I));
    fprintf('%.10g\n', max(B));
    fprintf('%.10g\n', count_pos(O));
    fprintf('%.10g\n', count_pos(S));
    fprintf('%.10g\n', count_pos(B));
    fprintf('%.10g\n', min(W));
    fprintf('%.10g\n', max(W));
    fprintf('%.10g\n', obj / sum(D));
end

function [x, obj, lp_obj, lp_flag, int_flag] = ...
        solve_case(D, hold, prod, W0, I0, target, wage, ...
        hire_c, fire_c, back_c, ot_c, sub_c, ot_frac, ...
        sub_cap)
    % Variable blocks, each of length T:
    %   W H F P O S I B   (W, H, F integer)
    T = length(D);
    n = 8 * T;
    f = zeros(n, 1);
    f(1:T) = wage;
    f(T+1:2*T) = hire_c;
    f(2*T+1:3*T) = fire_c;
    f(4*T+1:5*T) = ot_c;
    f(5*T+1:6*T) = sub_c;
    f(6*T+1:7*T) = hold;
    f(7*T+1:8*T) = back_c;

    % Equalities: workforce balance, inventory balance.
    Aeq = zeros(2 * T, n);
    beq = zeros(2 * T, 1);
    for t = 1:T
        % W(t) - H(t) + F(t) - W(t-1) = 0 (W0 if t = 1)
        Aeq(t, t) = 1;
        Aeq(t, T + t) = -1;
        Aeq(t, 2*T + t) = 1;
        if t > 1
            Aeq(t, t - 1) = -1;
        else
            beq(t) = W0;
        end
        % I(t) - B(t) - P(t) - O(t) - S(t)
        %   - I(t-1) + B(t-1) = -D(t)
        r = T + t;
        Aeq(r, 6*T + t) = 1;
        Aeq(r, 7*T + t) = -1;
        Aeq(r, 3*T + t) = -1;
        Aeq(r, 4*T + t) = -1;
        Aeq(r, 5*T + t) = -1;
        if t > 1
            Aeq(r, 6*T + t - 1) = -1;
            Aeq(r, 7*T + t - 1) = 1;
            beq(r) = -D(t);
        else
            beq(r) = I0 - D(t);
        end
    end

    % Inequalities: regular and overtime capacity.
    A = zeros(2 * T, n);
    b = zeros(2 * T, 1);
    for t = 1:T
        A(t, 3*T + t) = 1;
        A(t, t) = -prod;
        A(T + t, 4*T + t) = 1;
        A(T + t, t) = -ot_frac * prod;
    end

    lb = zeros(n, 1);
    lb(7*T) = target;          % I(T) >= target
    ub = ones(n, 1) * inf;
    ub(5*T+1:6*T) = sub_cap;   % subcontract cap
    ub(8*T) = 0;               % B(T) = 0

    [~, lp_obj, lp_flag] = linprog(f, A, b, Aeq, beq, ...
        lb, ub);
    [x, ~, int_flag] = intlinprog(f, 1:3*T, A, b, ...
        Aeq, beq, lb, ub);
    for i = 1:n
        if abs(x(i)) < 1e-7
            x(i) = 0;
        end
    end
    x(1:3*T) = round(x(1:3*T));
    obj = f' * x;
end

function print_strategy(W, P, I, W0, wage, hire_c, ...
        fire_c, hold_c, base_obj)
    % Cost one regular-time-only strategy on the same
    % accounting as the MILP and print its block.
    T = length(W);
    hires = 0; fires = 0; prev = W0;
    for t = 1:T
        if W(t) > prev
            hires = hires + W(t) - prev;
        else
            fires = fires + prev - W(t);
        end
        prev = W(t);
    end
    comp = [wage * sum(W), hire_c * hires, ...
        fire_c * fires, 0, 0, hold_c * sum(I), 0];
    total = sum(comp);
    print_row(W);
    print_row(P);
    print_row(I);
    fprintf('%.10g\n', hires);
    fprintf('%.10g\n', fires);
    fprintf('%.10g\n', max(I));
    fprintf('%.10g\n', I(T));
    print_row(comp);
    fprintf('%.10g\n', total);
    fprintf('%.10g\n', total - base_obj);
    fprintf('%.10g\n', 100 * (total / base_obj - 1));
end

function k = count_pos(v)
    k = 0;
    for i = 1:length(v)
        if v(i) > 1e-6
            k = k + 1;
        end
    end
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
