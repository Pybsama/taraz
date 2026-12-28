% Assembly line balancing, SALBP-1 and SALBP-2: twelve
% tasks with precedence constraints are assigned to work
% stations. Task times t(i) are in minutes; pred(i, :)
% lists the immediate predecessors of task i (0 = none;
% tasks are numbered in topological order, so every
% predecessor has a smaller id). A task may share a
% station with its predecessors, but never sit in an
% earlier station than any of them.
%
% Demand sets the cycle time. The line is available
% avail = 480 minutes per day and demand is 24 units
% per day, so the cycle time (takt) is
%   CT = avail / demand = 20 minutes.
% SALBP-1: with this CT, minimise the station count.
% Lower bounds on the station count:
%   LB1 = ceil(sum(t) / CT)                     (work content)
%   LBp = max_i ceil(head(i)/CT) + ceil(tail(i)/CT) - 1,
% where head(i) is the longest precedence path ending at
% i (inclusive) and tail(i) the longest path starting at
% i (inclusive): the path tasks up to i occupy stations
% up to station(i), so station(i) >= ceil(head(i)/CT),
% and likewise the stations from station(i) to the end
% number at least ceil(tail(i)/CT). LB = max(LB1, LBp).
%
% Two station-oriented heuristics are run. Each opens a
% station, repeatedly adds, among the unassigned tasks
% whose predecessors are all assigned and that still fit
% the remaining cycle time, the task ranked first by its
% priority rule (ties by smaller task id), and closes
% the station when nothing eligible fits:
%   1. RPW (ranked positional weight): priority is the
%      positional weight w(i) = t(i) plus the times of
%      all transitive successors of i.
%   2. LCR (largest candidate rule): priority is t(i).
%
% The exact SALBP-1 optimum is solved by integer
% programming (intlinprog). With Kub the better
% heuristic station count, x(i, s) = 1 if task i sits in
% station s (s = 1..Kub) and y(s) = 1 if station s is
% opened, minimise sum_s y(s) subject to: every task in
% exactly one station; station load at most CT*y(s);
% station(i) >= station(p) for every predecessor p of
% i, written with station numbers sum_s s*x(i, s);
% y(s) >= y(s+1), so opened stations form a prefix.
% Task i is also barred (upper bound 0) from stations
% before ceil(head(i)/CT) and after
% Kub - ceil(tail(i)/CT) + 1, which no feasible
% assignment can use. All variables are binary.
%
% Every solution is scored by total idle time
% K*CT - sum(t), line efficiency in percent
% 100*sum(t)/(K*CT), balance delay in percent
% (100 - efficiency), and the smoothness index
% sqrt(sum_s (CT - load(s))^2), smaller being smoother.
%
% SALBP-2 then fixes the station count at kFixed = 5,
% one below the SALBP-1 optimum, and minimises the
% cycle time C itself: the same assignment variables
% over 5 stations, station load at most C, C continuous
% (the one non-integer variable), minimise C. The
% resulting throughput avail/C units per day is printed
% against the demand of 24: five stations cannot keep
% takt, and the shortfall is the price of the saved
% station.
%
% What-if: demand grows 30 percent to 31.2 units per
% day, so CT falls to 480/31.2 minutes. Bounds, both
% heuristics and the exact integer program are all
% re-solved at the new cycle time.
%
% Printed values, in order: number of tasks; available
% minutes; demand; cycle time; total task time; LB1;
% critical-path length max(head); LBp; LB; the
% positional weights w(1..n); then RPW, LCR and the
% exact optimum, each as: station count, the station of
% each task, the load of each station, total idle time,
% efficiency, balance delay, smoothness index (the
% exact block adds the integer-program objective fval
% and its exitflag); the RPW and LCR station gaps over
% the optimum, in stations and in percent; then
% SALBP-2: fixed station count, minimum cycle time,
% the station of each task, the load of each station,
% total idle time at that cycle time, efficiency,
% balance delay, smoothness index, throughput in units
% per day, exitflag; then the what-if: new demand, new
% cycle time, LB1, LBp, LB at the new cycle time; RPW,
% LCR and the exact optimum at the new cycle time in
% the same form as before (exact again with fval and
% exitflag); the RPW and LCR gaps there; finally the
% exact station-count increase and the exact efficiency
% change, what-if minus base.
t = [10 12 5 6 5 9 7 11 10 3 7 12];   % task times, minutes
pred = [0 0;    % task 1
        1 0;    % task 2
        1 2;    % task 3
        1 0;    % task 4
        3 0;    % task 5
        1 3;    % task 6
        2 4;    % task 7
        1 0;    % task 8
        5 0;    % task 9
        2 6;    % task 10
        7 10;   % task 11
        11 0];  % task 12
n = 12;
avail = 480;    % available minutes per day
demand = 24;    % units per day
CT = avail / demand;
kFixed = 5;     % SALBP-2 station count
growth = 1.3;   % what-if demand factor

total = sum(t);

% Longest precedence paths ending / starting at each task.
head = zeros(1, n);
for i = 1:n
    best = 0;
    for j = 1:2
        p = pred(i, j);
        if p > 0
            best = max(best, head(p));
        end
    end
    head(i) = t(i) + best;
end
tail = zeros(1, n);
for i = n:-1:1
    best = 0;
    for k = 1:n
        for j = 1:2
            if pred(k, j) == i
                best = max(best, tail(k));
            end
        end
    end
    tail(i) = t(i) + best;
end
crit = max(head);
[lb1, lbp, lb] = bounds(total, head, tail, CT, n);

% Positional weights via transitive reachability.
reach = zeros(n, n);   % reach(i, k) = 1 if k follows i
for i = n:-1:1
    for k = 1:n
        for j = 1:2
            if pred(k, j) == i
                reach(i, k) = 1;
                for q = 1:n
                    if reach(k, q) == 1
                        reach(i, q) = 1;
                    end
                end
            end
        end
    end
end
w = zeros(1, n);
for i = 1:n
    w(i) = t(i);
    for k = 1:n
        if reach(i, k) == 1
            w(i) = w(i) + t(k);
        end
    end
end

% Base case, CT = 20.
[rpw_assign, rpw_k, rpw_loads] = heur(w, t, pred, CT, n);
[lcr_assign, lcr_k, lcr_loads] = heur(t, t, pred, CT, n);
kub = min(rpw_k, lcr_k);
[exact_assign, exact_k, exact_loads, exact_fval, ...
    exact_flag] = salbp1(t, pred, head, tail, CT, n, kub);

% SALBP-2: fewest minutes of cycle time on kFixed stations.
[s2_assign, s2_ct, s2_loads, s2_flag] = ...
    salbp2(t, pred, total, n, kFixed);

% What-if: demand +30 percent.
demand2 = growth * demand;
CT2 = avail / demand2;
[lb1_2, lbp2, lb2] = bounds(total, head, tail, CT2, n);
[rpw2_assign, rpw2_k, rpw2_loads] = heur(w, t, pred, CT2, n);
[lcr2_assign, lcr2_k, lcr2_loads] = heur(t, t, pred, CT2, n);
kub2 = min(rpw2_k, lcr2_k);
[exact2_assign, exact2_k, exact2_loads, exact2_fval, ...
    exact2_flag] = salbp1(t, pred, head, tail, CT2, n, kub2);

fprintf('%.10g\n', n);
fprintf('%.10g\n', avail);
fprintf('%.10g\n', demand);
fprintf('%.10g\n', CT);
fprintf('%.10g\n', total);
fprintf('%.10g\n', lb1);
fprintf('%.10g\n', crit);
fprintf('%.10g\n', lbp);
fprintf('%.10g\n', lb);
print_row(w);
print_result(rpw_assign, rpw_k, rpw_loads, total, CT);
print_result(lcr_assign, lcr_k, lcr_loads, total, CT);
print_result(exact_assign, exact_k, exact_loads, total, CT);
fprintf('%.10g\n', exact_fval);
fprintf('%.10g\n', exact_flag);
fprintf('%.10g\n', rpw_k - exact_k);
fprintf('%.10g\n', 100 * (rpw_k / exact_k - 1));
fprintf('%.10g\n', lcr_k - exact_k);
fprintf('%.10g\n', 100 * (lcr_k / exact_k - 1));
fprintf('%.10g\n', kFixed);
fprintf('%.10g\n', s2_ct);
print_row(s2_assign);
print_row(s2_loads);
print_scores(s2_loads, kFixed, total, s2_ct);
fprintf('%.10g\n', avail / s2_ct);
fprintf('%.10g\n', s2_flag);
fprintf('%.10g\n', demand2);
fprintf('%.10g\n', CT2);
fprintf('%.10g\n', lb1_2);
fprintf('%.10g\n', lbp2);
fprintf('%.10g\n', lb2);
print_result(rpw2_assign, rpw2_k, rpw2_loads, total, CT2);
print_result(lcr2_assign, lcr2_k, lcr2_loads, total, CT2);
print_result(exact2_assign, exact2_k, exact2_loads, total, CT2);
fprintf('%.10g\n', exact2_fval);
fprintf('%.10g\n', exact2_flag);
fprintf('%.10g\n', rpw2_k - exact2_k);
fprintf('%.10g\n', 100 * (rpw2_k / exact2_k - 1));
fprintf('%.10g\n', lcr2_k - exact2_k);
fprintf('%.10g\n', 100 * (lcr2_k / exact2_k - 1));
fprintf('%.10g\n', exact2_k - exact_k);
fprintf('%.10g\n', 100 * total / (exact2_k * CT2) ...
    - 100 * total / (exact_k * CT));

function [lb1, lbp, lb] = bounds(total, head, tail, CT, n)
    lb1 = ceil(total / CT);
    lbp = 0;
    for i = 1:n
        lbp = max(lbp, ceil(head(i) / CT) ...
            + ceil(tail(i) / CT) - 1);
    end
    lb = max(lb1, lbp);
end

function [assign, K, loads] = heur(prio, t, pred, CT, n)
    % Station-oriented priority heuristic (see header).
    assign = zeros(1, n);
    loads = zeros(1, n);
    K = 0;
    left = n;
    while left > 0
        K = K + 1;
        load = 0;
        while true
            pick = 0;
            pick_prio = -Inf;
            for i = 1:n
                if assign(i) == 0 && load + t(i) <= CT
                    ready = 1;
                    for j = 1:2
                        p = pred(i, j);
                        if p > 0 && assign(p) == 0
                            ready = 0;
                        end
                    end
                    if ready == 1 && prio(i) > pick_prio
                        pick = i;
                        pick_prio = prio(i);
                    end
                end
            end
            if pick == 0
                break;
            end
            assign(pick) = K;
            load = load + t(pick);
            left = left - 1;
        end
        loads(K) = load;
    end
    loads = loads(1:K);
end

function [assign, K, loads, fval, flag] = salbp1( ...
        t, pred, head, tail, CT, n, Kub)
    % Exact SALBP-1 by integer programming (see header).
    % Variable (i-1)*Kub + s is x(i, s); n*Kub + s is y(s).
    nv = n * Kub + Kub;
    f = zeros(nv, 1);
    for s = 1:Kub
        f(n * Kub + s) = 1;
    end
    % Equality: every task in exactly one station.
    Aeq = zeros(n, nv);
    for i = 1:n
        for s = 1:Kub
            Aeq(i, (i - 1) * Kub + s) = 1;
        end
    end
    beq = ones(n, 1);
    % Inequalities: Kub load rows, one row per precedence
    % edge, Kub-1 monotonicity rows; all right sides 0.
    edges = 0;
    for i = 1:n
        for j = 1:2
            if pred(i, j) > 0
                edges = edges + 1;
            end
        end
    end
    A = zeros(Kub + edges + Kub - 1, nv);
    row = 0;
    for s = 1:Kub
        row = row + 1;
        for i = 1:n
            A(row, (i - 1) * Kub + s) = t(i);
        end
        A(row, n * Kub + s) = -CT;
    end
    for i = 1:n
        for j = 1:2
            p = pred(i, j);
            if p > 0
                row = row + 1;
                for s = 1:Kub
                    A(row, (p - 1) * Kub + s) = s;
                    A(row, (i - 1) * Kub + s) = -s;
                end
            end
        end
    end
    for s = 1:Kub - 1
        row = row + 1;
        A(row, n * Kub + s + 1) = 1;
        A(row, n * Kub + s) = -1;
    end
    b = zeros(row, 1);
    lbv = zeros(nv, 1);
    ubv = ones(nv, 1);
    for i = 1:n
        earliest = ceil(head(i) / CT);
        latest = Kub - ceil(tail(i) / CT) + 1;
        for s = 1:Kub
            if s < earliest || s > latest
                ubv((i - 1) * Kub + s) = 0;
            end
        end
    end
    [x, fval, flag] = intlinprog(f, 'all', A, b, Aeq, beq, ...
        lbv, ubv);
    K = round(fval);
    assign = zeros(1, n);
    for i = 1:n
        for s = 1:Kub
            if x((i - 1) * Kub + s) > 0.5
                assign(i) = s;
            end
        end
    end
    loads = zeros(1, K);
    for i = 1:n
        loads(assign(i)) = loads(assign(i)) + t(i);
    end
end

function [assign, C, loads, flag] = salbp2(t, pred, total, n, K)
    % Exact SALBP-2 by integer programming (see header).
    % Variable (i-1)*K + s is x(i, s); n*K + 1 is C.
    nv = n * K + 1;
    f = zeros(nv, 1);
    f(nv) = 1;
    Aeq = zeros(n, nv);
    for i = 1:n
        for s = 1:K
            Aeq(i, (i - 1) * K + s) = 1;
        end
    end
    beq = ones(n, 1);
    edges = 0;
    for i = 1:n
        for j = 1:2
            if pred(i, j) > 0
                edges = edges + 1;
            end
        end
    end
    A = zeros(K + edges, nv);
    row = 0;
    for s = 1:K
        row = row + 1;
        for i = 1:n
            A(row, (i - 1) * K + s) = t(i);
        end
        A(row, nv) = -1;
    end
    for i = 1:n
        for j = 1:2
            p = pred(i, j);
            if p > 0
                row = row + 1;
                for s = 1:K
                    A(row, (p - 1) * K + s) = s;
                    A(row, (i - 1) * K + s) = -s;
                end
            end
        end
    end
    b = zeros(row, 1);
    lbv = zeros(nv, 1);
    lbv(nv) = total / K;
    ubv = ones(nv, 1);
    ubv(nv) = Inf;
    [x, C, flag] = intlinprog(f, 1:(n * K), A, b, Aeq, beq, ...
        lbv, ubv);
    assign = zeros(1, n);
    for i = 1:n
        for s = 1:K
            if x((i - 1) * K + s) > 0.5
                assign(i) = s;
            end
        end
    end
    loads = zeros(1, K);
    for i = 1:n
        loads(assign(i)) = loads(assign(i)) + t(i);
    end
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function print_scores(loads, K, total, CT)
    % Idle time, efficiency, balance delay, smoothness.
    eff = 100 * total / (K * CT);
    si = 0;
    for s = 1:K
        si = si + (CT - loads(s))^2;
    end
    fprintf('%.10g\n', K * CT - total);
    fprintf('%.10g\n', eff);
    fprintf('%.10g\n', 100 - eff);
    fprintf('%.10g\n', sqrt(si));
end

function print_result(assign, K, loads, total, CT)
    fprintf('%.10g\n', K);
    print_row(assign);
    print_row(loads);
    print_scores(loads, K, total, CT);
end
