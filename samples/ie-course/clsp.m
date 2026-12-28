% Capacitated lot-sizing (CLSP): three items sharing one
% machine over six periods, solved exactly as a
% mixed-integer program with intlinprog, with the LP
% relaxation from linprog as a lower bound. Unlike the
% single-item uncapacitated lotsize.m (Wagner-Whitin and
% heuristics), here the items compete for the same
% capacity, so no item can be planned on its own: a lot
% for one item consumes machine hours another item needs,
% and production must be pulled forward into slack
% periods before the demand peak.
%
% Data: demand d(j,t) for item j in period t; a(j) machine
% hours per unit; st(j) setup hours when item j is
% produced in a period; K(j) setup cost; h(j) holding
% cost per unit of ending inventory; C(t) machine hours
% available in period t. Initial inventory is zero, no
% backorders are allowed, and ending inventory in period
% T is forced to zero so the horizon cannot dump stock
% past its end.
%
% Decisions: x(j,t) production, I(j,t) ending inventory,
% y(j,t) = 1 if item j is set up in period t.
%   I(j,t) = I(j,t-1) + x(j,t) - d(j,t),  I(j,0) = 0
%   sum_j (a(j) x(j,t) + st(j) y(j,t)) <= C(t)
%   x(j,t) <= M(j,t) y(j,t),
%     M(j,t) = min(remaining demand of j from t,
%                  C(t)/a(j))   (tight big-M)
%   min sum_jt (K(j) y(j,t) + h(j) I(j,t))
% Unit production cost is omitted: with zero initial and
% ending inventory every feasible plan produces exactly
% total demand of each item, so a per-unit cost common to
% all periods cannot change the ranking.
%
% The instance is built so capacity genuinely binds:
% pure production needs 1070 of the 1245 available hours,
% but lot-for-lot (produce each period's demand in that
% period, 18 setups) overloads periods 4 and 5, so the
% textbook uncapacitated answer is not even feasible
% here; the optimum prebuilds in periods 1-3 and drops
% to 14 setups. The LP relaxation is weak (the big-M
% linking lets y sit at a small fraction while x runs
% large), so the integrality gap is large -- the standard
% CLSP warning that the aggregate formulation's bound
% proves little, even though the MILP optimum itself is
% exact.
%
% What-ifs, each re-solved exactly from scratch:
%   (A) capacity up 10 percent in every period, rounded
%       up to whole hours (overtime / extra shift);
%   (B) setup costs halved (SMED-style setup reduction),
%       base capacity.
%
% Printed values, in order (all %.10g, one per line):
%   J; T; demand d row by row (J rows of T); a(1..J);
%   st(1..J); K(1..J); h(1..J); C(1..T); total demand
%   per item; total demand; pure production hours
%   sum_j a(j) * total demand of j; total capacity;
%   capacity minus pure production hours; lot-for-lot
%   load per period; lot-for-lot overload per period
%   max(load - C, 0); number of overloaded periods;
%   lot-for-lot setups; lot-for-lot setup cost.
%   Then three case blocks (base, what-if A, what-if B),
%   each: capacity used C(1..T); setup costs used
%   K(1..J); LP bound; MILP optimum; integrality gap
%   (absolute, percent of LP bound); linprog exitflag;
%   intlinprog exitflag; production x row by row;
%   ending inventory I row by row; setups y row by row;
%   machine load per period; utilisation percent per
%   period; setups per item; total setups; setup cost;
%   holding cost; total cost; peak total ending
%   inventory over periods; ending inventory in period
%   T summed over items; cost per unit of total demand;
%   then, after each block, the optimum delta versus
%   the base optimum (absolute, percent; zero for base).
D = [40 50 60 50 40 50;
     30 30 45 60 45 30;
     20 35 25 40 55 35];
a = [1 1.5 2];        % machine hours per unit
st = [8 10 12];       % setup hours
K = [300 450 600];    % setup cost
h = [2 3 5];          % holding cost per unit-period
C = [205 205 210 210 210 205];
J = 3;
T = 6;

fprintf('%.10g\n', J);
fprintf('%.10g\n', T);
print_mat(D, J, T);
print_row(a);
print_row(st);
print_row(K);
print_row(h);
print_row(C);
tot_d = zeros(1, J);
for j = 1:J
    tot_d(j) = sum(D(j, :));
end
print_row(tot_d);
fprintf('%.10g\n', sum(tot_d));
prod_hours = 0;
for j = 1:J
    prod_hours = prod_hours + a(j) * tot_d(j);
end
fprintf('%.10g\n', prod_hours);
fprintf('%.10g\n', sum(C));
fprintf('%.10g\n', sum(C) - prod_hours);

% Lot-for-lot load: every item set up every period.
lfl_load = zeros(1, T);
for t = 1:T
    s = 0;
    for j = 1:J
        s = s + a(j) * D(j, t) + st(j);
    end
    lfl_load(t) = s;
end
print_row(lfl_load);
over = zeros(1, T);
n_over = 0;
for t = 1:T
    over(t) = max(lfl_load(t) - C(t), 0);
    if over(t) > 0
        n_over = n_over + 1;
    end
end
print_row(over);
fprintf('%.10g\n', n_over);
fprintf('%.10g\n', J * T);
fprintf('%.10g\n', T * sum(K));

% Base optimum (exact MILP) and LP bound.
base_obj = print_case(D, a, st, K, h, C, J, T);
fprintf('%.10g\n', 0);
fprintf('%.10g\n', 0);

% What-if A: capacity +10 percent, rounded up.
Ca = ceil(1.10 * C);
obj_a = print_case(D, a, st, K, h, Ca, J, T);
fprintf('%.10g\n', obj_a - base_obj);
fprintf('%.10g\n', 100 * (obj_a / base_obj - 1));

% What-if B: setup costs halved.
obj_b = print_case(D, a, st, 0.5 * K, h, C, J, T);
fprintf('%.10g\n', obj_b - base_obj);
fprintf('%.10g\n', 100 * (obj_b / base_obj - 1));

function obj = print_case(D, a, st, K, h, C, J, T)
    % Solve one case exactly (MILP) with its LP bound
    % and print the case block documented in the header.
    [x, obj, lp_obj, lp_flag, int_flag] = solve_case( ...
        D, a, st, K, h, C, J, T);
    X = zeros(J, T); I = zeros(J, T); Y = zeros(J, T);
    for j = 1:J
        for t = 1:T
            X(j, t) = x((j - 1) * T + t);
            I(j, t) = x(J * T + (j - 1) * T + t);
            Y(j, t) = x(2 * J * T + (j - 1) * T + t);
        end
    end
    load = zeros(1, T);
    for t = 1:T
        s = 0;
        for j = 1:J
            s = s + a(j) * X(j, t) + st(j) * Y(j, t);
        end
        load(t) = s;
    end
    setups_item = zeros(1, J);
    setup_cost = 0;
    hold_cost = 0;
    for j = 1:J
        setups_item(j) = sum(Y(j, :));
        setup_cost = setup_cost + K(j) * setups_item(j);
        hold_cost = hold_cost + h(j) * sum(I(j, :));
    end
    peak_inv = 0;
    for t = 1:T
        s = sum(I(:, t));
        if s > peak_inv
            peak_inv = s;
        end
    end

    print_row(C);
    print_row(K);
    fprintf('%.10g\n', lp_obj);
    fprintf('%.10g\n', obj);
    fprintf('%.10g\n', obj - lp_obj);
    fprintf('%.10g\n', 100 * (obj / lp_obj - 1));
    fprintf('%.10g\n', lp_flag);
    fprintf('%.10g\n', int_flag);
    print_mat(X, J, T);
    print_mat(I, J, T);
    print_mat(Y, J, T);
    print_row(load);
    print_row(100 * load ./ C);
    print_row(setups_item);
    fprintf('%.10g\n', sum(setups_item));
    fprintf('%.10g\n', setup_cost);
    fprintf('%.10g\n', hold_cost);
    fprintf('%.10g\n', setup_cost + hold_cost);
    fprintf('%.10g\n', peak_inv);
    fprintf('%.10g\n', sum(I(:, T)));
    fprintf('%.10g\n', obj / sum(sum(D)));
end

function [x, obj, lp_obj, lp_flag, int_flag] = ...
        solve_case(D, a, st, K, h, C, J, T)
    % Variable blocks, each of length J*T, item-major:
    %   x (production)  I (ending inventory)  y (setup, binary)
    n = 3 * J * T;
    f = zeros(n, 1);
    for j = 1:J
        for t = 1:T
            f(J * T + (j - 1) * T + t) = h(j);
            f(2 * J * T + (j - 1) * T + t) = K(j);
        end
    end

    % Equalities: inventory balance per item-period,
    % I(j,t) - I(j,t-1) - x(j,t) = -d(j,t).
    Aeq = zeros(J * T, n);
    beq = zeros(J * T, 1);
    for j = 1:J
        for t = 1:T
            r = (j - 1) * T + t;
            Aeq(r, J * T + r) = 1;
            Aeq(r, r) = -1;
            if t > 1
                Aeq(r, J * T + r - 1) = -1;
            end
            beq(r) = -D(j, t);
        end
    end

    % Inequalities: machine capacity per period, then
    % the big-M linking x(j,t) - M(j,t) y(j,t) <= 0.
    A = zeros(T + J * T, n);
    b = zeros(T + J * T, 1);
    for t = 1:T
        for j = 1:J
            r = (j - 1) * T + t;
            A(t, r) = a(j);
            A(t, 2 * J * T + r) = st(j);
        end
        b(t) = C(t);
    end
    for j = 1:J
        for t = 1:T
            r = (j - 1) * T + t;
            rem = sum(D(j, t:T));
            M = min(rem, C(t) / a(j));
            A(T + r, r) = 1;
            A(T + r, 2 * J * T + r) = -M;
            b(T + r) = 0;
        end
    end

    lb = zeros(n, 1);
    ub = ones(n, 1) * inf;
    ub(2 * J * T + 1:n) = 1;          % y binary
    for j = 1:J
        ub(J * T + j * T) = 0;        % I(j,T) = 0
    end

    [~, lp_obj, lp_flag] = linprog(f, A, b, Aeq, beq, ...
        lb, ub);
    [x, ~, int_flag] = intlinprog(f, 2 * J * T + 1:n, ...
        A, b, Aeq, beq, lb, ub);
    for i = 1:n
        if abs(x(i)) < 1e-7
            x(i) = 0;
        end
    end
    x(2 * J * T + 1:n) = round(x(2 * J * T + 1:n));
    obj = f' * x;
end

function print_mat(M, J, T)
    for j = 1:J
        for t = 1:T
            fprintf('%.10g\n', M(j, t));
        end
    end
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
