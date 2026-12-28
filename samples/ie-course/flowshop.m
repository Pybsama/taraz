% Permutation flow-shop scheduling: eight jobs, four machines in
% series. Every job visits machines 1, 2, 3, 4 in that order, all
% jobs follow the same sequence on every machine (permutation
% schedule), processing is non-preemptive, a machine handles one
% job at a time, and all jobs are available at time 0. P(j, k) is
% the processing time of job j on machine k, in minutes. The
% objective is the makespan Cmax, the completion time of the last
% job on machine 4. For a sequence, the completion times obey
%   C(i, k) = max(C(i-1, k), C(i, k-1)) + P(seq(i), k),
% with C(0, k) = C(i, 0) = 0, and the start of job seq(i) on
% machine k is C(i, k) - P(seq(i), k).
%
% A machine-based lower bound is computed first: for machine k,
%   LB(k) = min_j sum_{t<k} P(j, t) + sum_j P(j, k)
%           + min_j sum_{t>k} P(j, t),
% and LB = max_k LB(k); no sequence can beat LB. Three classical
% heuristics are then run and compared against LB:
%   1. Johnson's rule on the two-machine reduction (machine 1
%      against machine 4): jobs with P(j,1) <= P(j,4) come first
%      in increasing P(j,1), the rest follow in decreasing
%      P(j,4); ties go to the smaller job id. Johnson's rule is
%      exact for two machines only, so here it is a heuristic.
%   2. CDS (Campbell-Dudek-Smith): for k = 1, 2, 3, aggregate
%      a(j) = sum of the first k machines and b(j) = sum of the
%      last k machines, apply Johnson's rule to (a, b) with the
%      same tie rule, evaluate the true makespan, and keep the
%      best k (the smallest k on a tie). Note k = 1 reproduces
%      heuristic 1.
%   3. NEH (Nawaz-Enscore-Ham): order the jobs by decreasing
%      total processing time (ties by smaller job id), then
%      insert each job, in that order, at the position of the
%      current partial sequence that minimises the partial
%      makespan; ties keep the earliest position.
% The NEH schedule is then printed Gantt-style, machine by
% machine, with the idle time of each machine (makespan minus its
% total load, counting from time 0) and the flow time of every
% job (its completion on machine 4, since release times are 0).
%
% Printed values, in order: number of jobs; number of machines;
% total processing time; the load of each machine; LB(k) for each
% machine; LB; then Johnson: the sequence, its makespan, its gap
% over LB in percent; then for each CDS k = 1, 2, 3: k, the
% sequence, its makespan; then the best CDS k, its makespan, its
% sequence, its gap over LB in percent; then NEH: the initial
% order by decreasing total processing time, the final sequence,
% its makespan, its gap over LB in percent; then the best
% heuristic makespan of CDS and NEH and which one attained it
% (1 = CDS, 2 = NEH, NEH on a tie); then the NEH Gantt schedule:
% for each machine its id and, per position, the job id, its
% start time and its finish time on that machine; then the idle
% time of each machine, the total idle time, the flow time of
% each job in sequence order, the total flow time and the mean
% flow time.
P = [4 14 11 8;       % job 1
     13 12 12 11;     % job 2
     6 7 16 4;        % job 3
     11 7 7 10;       % job 4
     7 13 10 15;      % job 5
     18 7 11 16;      % job 6
     15 17 5 5;       % job 7
     15 11 14 17];    % job 8
n = 8;
m = 4;

total_proc = sum(sum(P));
loads = zeros(1, m);
for k = 1:m
    loads(k) = sum(P(:, k));
end

% Machine-based lower bound.
lb_k = zeros(1, m);
for k = 1:m
    head = Inf;
    tail = Inf;
    for j = 1:n
        head = min(head, sum(P(j, 1:k - 1)));
        tail = min(tail, sum(P(j, k + 1:m)));
    end
    lb_k(k) = head + loads(k) + tail;
end
lb = max(lb_k);

% --- Heuristic 1: Johnson on machines 1 and m ---
a = zeros(1, n);
b = zeros(1, n);
for j = 1:n
    a(j) = P(j, 1);
    b(j) = P(j, m);
end
john_seq = johnson(a, b);
john_ms = makespan(john_seq, P);
john_gap = 100 * (john_ms / lb - 1);

% --- Heuristic 2: CDS ---
cds_seq = zeros(m - 1, n);
cds_ms = zeros(1, m - 1);
for k = 1:m - 1
    for j = 1:n
        a(j) = sum(P(j, 1:k));
        b(j) = sum(P(j, m - k + 1:m));
    end
    cds_seq(k, :) = johnson(a, b);
    cds_ms(k) = makespan(cds_seq(k, :), P);
end
best_k = 1;
for k = 2:m - 1
    if cds_ms(k) < cds_ms(best_k)
        best_k = k;
    end
end
cds_best_ms = cds_ms(best_k);
cds_best_seq = cds_seq(best_k, :);
cds_gap = 100 * (cds_best_ms / lb - 1);

% --- Heuristic 3: NEH ---
totals = zeros(n, 2);
for j = 1:n
    totals(j, :) = [-sum(P(j, :)), j];
end
totals = sortrows(totals);   % decreasing total, ties by job id
neh_order = totals(:, 2)';
seq = [];
for t = 1:n
    job = neh_order(t);
    best_pos = 1;
    best_ms = Inf;
    for pos = 1:length(seq) + 1
        cand = [seq(1:pos - 1) job seq(pos:end)];
        cand_ms = makespan(cand, P);
        if cand_ms < best_ms
            best_ms = cand_ms;
            best_pos = pos;
        end
    end
    seq = [seq(1:best_pos - 1) job seq(best_pos:end)];
end
neh_seq = seq;
neh_ms = makespan(neh_seq, P);
neh_gap = 100 * (neh_ms / lb - 1);

if neh_ms <= cds_best_ms
    best_ms = neh_ms;
    best_which = 2;
else
    best_ms = cds_best_ms;
    best_which = 1;
end

% --- Gantt schedule of the NEH sequence ---
C = zeros(n, m);
S = zeros(n, m);
for i = 1:n
    for k = 1:m
        ready_machine = 0;
        ready_job = 0;
        if i > 1
            ready_machine = C(i - 1, k);
        end
        if k > 1
            ready_job = C(i, k - 1);
        end
        S(i, k) = max(ready_machine, ready_job);
        C(i, k) = S(i, k) + P(neh_seq(i), k);
    end
end
idle = zeros(1, m);
for k = 1:m
    idle(k) = neh_ms - loads(k);
end
flow = C(:, m)';
total_flow = sum(flow);
mean_flow = total_flow / n;

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
fprintf('%.10g\n', total_proc);
for k = 1:m
    fprintf('%.10g\n', loads(k));
end
for k = 1:m
    fprintf('%.10g\n', lb_k(k));
end
fprintf('%.10g\n', lb);
print_seq(john_seq);
fprintf('%.10g\n', john_ms);
fprintf('%.10g\n', john_gap);
for k = 1:m - 1
    fprintf('%.10g\n', k);
    print_seq(cds_seq(k, :));
    fprintf('%.10g\n', cds_ms(k));
end
fprintf('%.10g\n', best_k);
fprintf('%.10g\n', cds_best_ms);
print_seq(cds_best_seq);
fprintf('%.10g\n', cds_gap);
print_seq(neh_order);
print_seq(neh_seq);
fprintf('%.10g\n', neh_ms);
fprintf('%.10g\n', neh_gap);
fprintf('%.10g\n', best_ms);
fprintf('%.10g\n', best_which);
for k = 1:m
    fprintf('%.10g\n', k);
    for i = 1:n
        fprintf('%.10g\n', neh_seq(i));
        fprintf('%.10g\n', S(i, k));
        fprintf('%.10g\n', C(i, k));
    end
end
for k = 1:m
    fprintf('%.10g\n', idle(k));
end
fprintf('%.10g\n', sum(idle));
for i = 1:n
    fprintf('%.10g\n', flow(i));
end
fprintf('%.10g\n', total_flow);
fprintf('%.10g\n', mean_flow);

function ms = makespan(seq, P)
    % Makespan of a (possibly partial) permutation sequence.
    m = size(P, 2);
    comp = zeros(1, m);
    ms = 0;
    for i = 1:length(seq)
        prev = 0;
        for k = 1:m
            comp(k) = max(comp(k), prev) + P(seq(i), k);
            prev = comp(k);
        end
        ms = prev;
    end
end

function seq = johnson(a, b)
    % Johnson's rule for two aggregated machines a and b: jobs
    % with a(j) <= b(j) first, increasing a; the rest decreasing
    % b; ties by smaller job id in both groups.
    n = length(a);
    left = zeros(0, 2);
    right = zeros(0, 2);
    for j = 1:n
        if a(j) <= b(j)
            left = [left; a(j), j];
        else
            right = [right; -b(j), j];
        end
    end
    left = sortrows(left);
    right = sortrows(right);
    seq = [left(:, 2)' right(:, 2)'];
end

function print_seq(seq)
    for i = 1:length(seq)
        fprintf('%.10g\n', seq(i));
    end
end
