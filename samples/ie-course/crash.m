% Project crashing (CPM time-cost tradeoff) as a linear
% program on a 10-activity network, activities A..J.
%
% Predecessors: A none; B, C, D after A; E after B; F after
% C; G after D; H after E and F; I after F and G; J after
% H and I.  The four source-to-sink paths are A-B-E-H-J,
% A-C-F-H-J, A-C-F-I-J and A-D-G-I-J.
%
% Each activity has a normal duration/cost and a crash
% duration/cost (weeks, money units); crashing is linear
% between the two points, so the cost slope is
%   (crash cost - normal cost)
%     / (normal duration - crash duration)
% per week saved, and the crash amount x(i) may be any
% real number between 0 and the maximum crash.  With start
% times s(i), crash amounts x(i) and project duration T
% the exact optimum for a target duration is the LP
%   min  sum_i slope(i) * x(i)
%   s.t. s(j) >= s(i) + nd(i) - x(i)   for each arc i -> j
%        T    >= s(i) + nd(i) - x(i)   for every activity i
%        0 <= x(i) <= nd(i) - cd(i),  s(i) >= 0,  T <= target
% solved with linprog.  The same LP with objective
% sum slope*x + indirect*T (no target) gives the duration
% minimising direct + indirect cost, and with objective T
% alone the shortest possible duration.  Slacks at any
% plan come from a CPM forward/backward pass on the
% crashed durations nd - x; zero slack marks a critical
% activity, so the printed slacks show the critical set
% growing as the target tightens.
%
% Printed values, in order (168 numbers):
%   normal duration; normal slacks A..J; number of
%   critical activities at normal durations; normal
%   direct cost; shortest possible duration; cost slopes
%   A..J;
%   then for each target in [24 21 18 16]: target; minimum
%   added direct cost; direct cost; number of critical
%   activities at the optimum; crash amounts A..J; slacks
%   A..J at the optimum;
%   then the full cost curve for T = 26 down to 16, each
%   row: T; minimum added cost; marginal cost of the last
%   week saved (added(T) - added(T+1), 0 at T = 26);
%   then for each indirect cost in [200 450 800] per week:
%   indirect rate; optimal duration; added direct cost
%   there; total cost (direct + indirect); saving against
%   the normal-duration total at the same indirect rate.
nd = [6 5 7 4 4 5 5 5 3 3];            % normal durations
cd = [4 3 4 3 2 3 3 3 2 2];            % crash durations
nc = [1200 900 1400 700 800 1100 950 1300 850 600];
cc = [1800 1300 2150 850 1600 1800 1310 2300 1070 1200];
pred = [0 0;
        1 0;
        1 0;
        1 0;
        2 0;
        3 0;
        4 0;
        5 6;
        6 7;
        8 9];
n = length(nd);
slope = (cc - nc) ./ (nd - cd);
maxcrash = nd - cd;
normal_direct = sum(nc);
targets = [24 21 18 16];
indirects = [200 450 800];

r = cpm(nd, pred);
normal_T = r(1);
fprintf('%.10g\n', normal_T);
for i = 1:n
    fprintf('%.10g\n', r(1 + i));
end
fprintf('%.10g\n', r(n + 2));
fprintf('%.10g\n', normal_direct);

% Shortest possible duration: LP with objective T alone.
sol = crash_lp(nd, slope, maxcrash, pred, inf, 0, 2);
fprintf('%.10g\n', sol(1));
for i = 1:n
    fprintf('%.10g\n', slope(i));
end

for k = 1:length(targets)
    sol = crash_lp(nd, slope, maxcrash, pred, ...
                   targets(k), 0, 0);
    x = sol(3:n + 2);
    r = cpm(nd - x, pred);
    fprintf('%.10g\n', targets(k));
    fprintf('%.10g\n', sol(2));
    fprintf('%.10g\n', normal_direct + sol(2));
    fprintf('%.10g\n', r(n + 2));
    for i = 1:n
        fprintf('%.10g\n', x(i));
    end
    for i = 1:n
        fprintf('%.10g\n', r(1 + i));
    end
end

prev_added = 0;
for T = normal_T:-1:16
    sol = crash_lp(nd, slope, maxcrash, pred, T, 0, 0);
    if T == normal_T
        marginal = 0;
    else
        marginal = sol(2) - prev_added;
    end
    prev_added = sol(2);
    fprintf('%.10g\n', T);
    fprintf('%.10g\n', sol(2));
    fprintf('%.10g\n', marginal);
end

for k = 1:length(indirects)
    ind = indirects(k);
    sol = crash_lp(nd, slope, maxcrash, pred, inf, ind, 1);
    total = normal_direct + sol(2) + ind * sol(1);
    normal_total = normal_direct + ind * normal_T;
    fprintf('%.10g\n', ind);
    fprintf('%.10g\n', sol(1));
    fprintf('%.10g\n', sol(2));
    fprintf('%.10g\n', total);
    fprintf('%.10g\n', normal_total - total);
end

function r = cpm(dur, pred)
    % Forward/backward pass; returns [T, slacks, ncritical].
    n = length(dur);
    ES = zeros(1, n); EF = zeros(1, n);
    for i = 1:n
        es = 0;
        for j = 1:2
            p = pred(i, j);
            if p > 0
                es = max(es, EF(p));
            end
        end
        ES(i) = es;
        EF(i) = es + dur(i);
    end
    T = max(EF);
    LS = zeros(1, n);
    for i = n:-1:1
        lf = T;
        for k = 1:n
            for j = 1:2
                if pred(k, j) == i
                    lf = min(lf, LS(k));
                end
            end
        end
        LS(i) = lf - dur(i);
    end
    slack = LS - ES;
    for i = 1:n
        if abs(slack(i)) < 1e-9
            slack(i) = 0;
        end
    end
    r = [T, slack, sum(slack < 1e-7)];
end

function sol = crash_lp(nd, slope, maxcrash, pred, ...
                        target, indirect, mode)
    % Variables z = [s(1..n), x(1..n), T].  mode 0: least
    % added cost with T <= target; mode 1: least added
    % cost + indirect*T; mode 2: least T.  Returns
    % [T, added cost, x(1..n)].
    n = length(nd);
    f = zeros(2 * n + 1, 1);
    if mode == 2
        f(2 * n + 1) = 1;
    else
        f(n + 1:2 * n) = slope';
        if mode == 1
            f(2 * n + 1) = indirect;
        end
    end
    % One row per arc, then one row per activity for T.
    A = zeros(2 * n + 2, 2 * n + 1);
    b = zeros(2 * n + 2, 1);
    row = 0;
    for j = 1:n
        for k = 1:2
            i = pred(j, k);
            if i > 0
                row = row + 1;
                A(row, i) = 1;
                A(row, j) = -1;
                A(row, n + i) = -1;
                b(row) = -nd(i);
            end
        end
    end
    for i = 1:n
        row = row + 1;
        A(row, i) = 1;
        A(row, n + i) = -1;
        A(row, 2 * n + 1) = -1;
        b(row) = -nd(i);
    end
    A = A(1:row, :);
    b = b(1:row);
    lb = zeros(2 * n + 1, 1);
    % Taraz gap worked around: inf(m, n) is not supported
    % (index error), so the bound vector is ones * inf.
    ub = ones(2 * n + 1, 1) * inf;
    ub(n + 1:2 * n) = maxcrash';
    ub(2 * n + 1) = target;
    [z, ~, flag] = linprog(f, A, b, [], [], lb, ub);
    if flag ~= 1
        error('crash LP failed, exitflag %g', flag);
    end
    x = z(n + 1:2 * n)';
    for i = 1:n
        if abs(x(i)) < 1e-9
            x(i) = 0;
        end
    end
    sol = [z(2 * n + 1), sum(slope .* x), x];
end
