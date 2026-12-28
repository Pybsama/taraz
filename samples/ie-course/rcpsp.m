% Resource-constrained project scheduling (RCPSP) on an 11-activity
% project: installing a small production line. Two renewable
% resources are available every day -- R1, the work crew (capacity
% 6), and R2, shared equipment (capacity 5) -- and each activity
% occupies a fixed amount of each for its whole (nonpreemptive)
% duration in days. Predecessors (activities are A..K):
%   A: -     B: -     C: A     D: A     E: B     F: C
%   G: D     H: G     I: E     J: F     K: B,H
% Ignoring resources, CPM gives the earliest/latest starts and
% finishes, the slacks and a critical path. With resources the CPM
% schedule is infeasible, so feasible schedules are built with the
% serial schedule-generation scheme: repeatedly take, among the
% unscheduled activities whose predecessors are all scheduled, the
% one ranked first by a priority rule, and place it at the earliest
% day that respects both its predecessors' finishes and the two
% resource capacities on every day it runs. Four classical rules
% are compared (ties broken by the smaller activity index):
%   1 LFT   -- smallest latest finish time first
%   2 MTSLK -- smallest total slack first
%   3 GRPW  -- greatest rank positional weight first (own duration
%              plus the durations of all its successors)
%   4 LPT   -- longest processing time first
% Lower bounds on any feasible makespan are also reported: the
% critical-path length and, per resource, ceil(total work /
% capacity). Printed values, in order: CPM makespan; ES, EF, LS,
% LF and slack of A..K; length of one critical path and its
% activity indices; the three lower bounds and their maximum; the
% makespan of rules 1..4; the start day of A..K under each rule;
% the best rule index, its makespan, and its peak usage of R1, R2.
dur = [5 4 4 3 5 5 4 2 6 3 3];            % durations, days
pred = [0 0;
        0 0;
        1 0;
        1 0;
        2 0;
        3 0;
        4 0;
        7 0;
        5 0;
        6 0;
        2 8];
dem = [2 1;    % resource demands per day: column 1 = R1, 2 = R2
       2 1;
       4 3;
       1 0;
       2 2;
       3 3;
       3 1;
       3 2;
       1 2;
       3 3;
       0 3];
cap = [6 5];                               % capacities of R1, R2
n = length(dur);

% --- CPM forward and backward pass (resources ignored) ---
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
cpm_T = max(EF);
LS = zeros(1, n); LF = zeros(1, n);
for i = n:-1:1
    lf = cpm_T;
    for k = 1:n
        for j = 1:2
            if pred(k, j) == i
                lf = min(lf, LS(k));
            end
        end
    end
    LF(i) = lf;
    LS(i) = lf - dur(i);
end
slack = LS - ES;                    % zero slack = critical activity

% One critical path: start from a zero-slack activity finishing at
% cpm_T and walk back through zero-slack predecessors whose finish
% equals the current start. (This network has two critical paths;
% the walk reports A-C-F-J, the slack row shows every critical
% activity.)
cur = 0;
for i = 1:n
    if cur == 0 && EF(i) == cpm_T && slack(i) == 0
        cur = i;
    end
end
rev_path = zeros(1, n); plen = 0;
while cur > 0
    plen = plen + 1;
    rev_path(plen) = cur;
    nxt = 0;
    for j = 1:2
        p = pred(cur, j);
        if p > 0 && EF(p) == ES(cur) && slack(p) == 0
            nxt = p;
        end
    end
    cur = nxt;
end
cpath = zeros(1, plen);
for i = 1:plen
    cpath(i) = rev_path(plen - i + 1);
end

% --- GRPW: duration plus all (transitive) successors' durations ---
reach = zeros(n, n);                % reach(i,k) = 1 if k follows i
for i = n:-1:1
    for k = 1:n
        for j = 1:2
            if pred(k, j) == i
                reach(i, k) = 1;
                for m = 1:n
                    if reach(k, m) == 1
                        reach(i, m) = 1;
                    end
                end
            end
        end
    end
end
grpw = zeros(1, n);
for i = 1:n
    w = dur(i);
    for k = 1:n
        if reach(i, k) == 1
            w = w + dur(k);
        end
    end
    grpw(i) = w;
end

% --- lower bounds: critical path and per-resource total work ---
work_bound = zeros(1, 2);
for r = 1:2
    work = 0;
    for i = 1:n
        work = work + dur(i) * dem(i, r);
    end
    work_bound(r) = ceil(work / cap(r));
end
lower_bound = max([cpm_T work_bound(1) work_bound(2)]);

% --- serial schedule-generation scheme under the four rules ---
% prio(rule, i) is minimised, so maximising rules are negated.
prio = [LF; slack; -grpw; -dur];
horizon = sum(dur);
starts_all = zeros(4, n);
makespans = zeros(1, 4);
for rule = 1:4
    start = zeros(1, n);
    finish = zeros(1, n);
    done = zeros(1, n);
    prof = zeros(2, horizon);       % prof(r, t+1) = usage on day t
    for step = 1:n
        pick = 0;
        for i = 1:n
            if done(i) == 0
                eligible = 1;
                for j = 1:2
                    p = pred(i, j);
                    if p > 0 && done(p) == 0
                        eligible = 0;
                    end
                end
                if eligible == 1 && (pick == 0 || ...
                        prio(rule, i) < prio(rule, pick))
                    pick = i;
                end
            end
        end
        t = 0;
        for j = 1:2
            p = pred(pick, j);
            if p > 0
                t = max(t, finish(p));
            end
        end
        feasible = 0;
        while feasible == 0
            feasible = 1;
            for r = 1:2
                for tt = t:t + dur(pick) - 1
                    if prof(r, tt + 1) + dem(pick, r) > cap(r)
                        feasible = 0;
                    end
                end
            end
            if feasible == 0
                t = t + 1;
            end
        end
        start(pick) = t;
        finish(pick) = t + dur(pick);
        done(pick) = 1;
        for r = 1:2
            for tt = t:t + dur(pick) - 1
                prof(r, tt + 1) = prof(r, tt + 1) + dem(pick, r);
            end
        end
    end
    starts_all(rule, :) = start;
    makespans(rule) = max(finish);
end

best_rule = 1;
for rule = 2:4
    if makespans(rule) < makespans(best_rule)
        best_rule = rule;
    end
end
best_T = makespans(best_rule);

% Peak resource usage of the best schedule.
peak = zeros(1, 2);
prof = zeros(2, horizon);
for i = 1:n
    for r = 1:2
        for tt = starts_all(best_rule, i):starts_all(best_rule, i) + dur(i) - 1
            prof(r, tt + 1) = prof(r, tt + 1) + dem(i, r);
        end
    end
end
for r = 1:2
    for tt = 1:horizon
        peak(r) = max(peak(r), prof(r, tt));
    end
end

fprintf('%.10g\n', cpm_T);
for i = 1:n
    fprintf('%.10g\n', ES(i));
end
for i = 1:n
    fprintf('%.10g\n', EF(i));
end
for i = 1:n
    fprintf('%.10g\n', LS(i));
end
for i = 1:n
    fprintf('%.10g\n', LF(i));
end
for i = 1:n
    fprintf('%.10g\n', slack(i));
end
fprintf('%.10g\n', plen);
for i = 1:plen
    fprintf('%.10g\n', cpath(i));
end
fprintf('%.10g\n', cpm_T);                  % critical-path bound
fprintf('%.10g\n', work_bound(1));          % R1 work bound
fprintf('%.10g\n', work_bound(2));          % R2 work bound
fprintf('%.10g\n', lower_bound);
for rule = 1:4
    fprintf('%.10g\n', makespans(rule));    % LFT, MTSLK, GRPW, LPT
end
for rule = 1:4
    for i = 1:n
        fprintf('%.10g\n', starts_all(rule, i));
    end
end
fprintf('%.10g\n', best_rule);
fprintf('%.10g\n', best_T);
fprintf('%.10g\n', peak(1));
fprintf('%.10g\n', peak(2));
