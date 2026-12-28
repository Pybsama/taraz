% Job-shop scheduling (JSSP): 4 jobs x 3 machines, fixed
% routes, minimise the makespan Cmax. Dispatching rules are
% compared against the exact optimum, which is found by
% enumerating every triple of machine orders.
%
% Each job visits all three machines in its own order
% (route row j) with processing times P(j, :) in hours;
% due(j) is the promised completion time. A schedule is
% fixed by the order in which each machine processes the
% four jobs: 24 orders per machine, 24^3 = 13824 triples.
% Given the three orders, earliest start times are the
% longest paths in the disjunctive graph (job-precedence
% arcs plus machine-order arcs). Most triples are cyclic
% and describe no schedule at all; only the acyclic ones
% are feasible. The enumeration is vectorised: all 13824
% triples are relaxed together, one row per triple, with
% Bellman-Ford sweeps over the 12 operations. A feasible
% triple settles within 11 sweeps (a longest path uses at
% most 11 arcs); a triple still changing on sweep 12 is
% cyclic and is discarded. Among the optimal triples the
% lexicographically smallest machine orders are reported.
%
% Lower bounds: no schedule beats the longest job (sum of
% its processing times) or the busiest machine load.
% Dispatching rules are simulated as non-delay schedules:
% whenever a machine is free and operations are waiting
% for it, one starts at once, chosen by the rule (ties by
% smallest job index): SPT shortest processing time, LPT
% longest processing time, MWKR most work remaining, MOR
% most operations remaining, EDD earliest due date, FIFO
% longest-waiting job. Each rule is scored on makespan,
% gap to the optimum, total tardiness against the due
% dates, and mean flow time: the makespan-optimal schedule
% need not be kind to due dates.
%
% For the optimal schedule, total slack of every operation
% comes from a backward pass (latest start minus earliest
% start, deadline = Cmax); zero-slack operations are
% critical. What-if: job 1 on machine 3, a critical
% operation, takes 11 h instead of 9 h; the exact optimum
% and the MWKR rule are recomputed.
%
% Printed values, in order: number of jobs; machines.
% Then for each job: its route (3 machine indices); its
% processing times (3); due date; total work. Then the
% three machine loads; job lower bound; machine lower
% bound; overall lower bound. Then for each rule SPT, LPT,
% MWKR, MOR, EDD, FIFO: rule index; makespan; gap to
% optimum percent; total tardiness; mean flow time; the
% four job completion times. Then the exhaustive search:
% order triples examined; feasible (acyclic) triples;
% feasible percent; optimal triples; optimal makespan;
% percent above the lower bound. Then the optimal
% schedule: machine orders (3 rows of 4 job indices);
% start times by job and operation (4 rows of 3);
% completion times; tardiness by job; total tardiness;
% mean flow time; machine idle times; machine
% utilisations; operation slacks by job (4 rows of 3);
% number of critical operations. Finally the what-if:
% old and new processing time; new optimal makespan;
% increase; increase percent; MWKR makespan; MWKR gap
% percent; optimal triples under the what-if.
route = [1 3 2;
         3 1 2;
         3 2 1;
         2 1 3];
P = [3 9 6;
     4 3 2;
     8 9 4;
     2 3 2];
due = [20 14 26 18];
n_jobs = 4;
n_mach = 3;

pr(n_jobs); pr(n_mach);
for j = 1:n_jobs
    for k = 1:n_mach
        pr(route(j, k));
    end
    for k = 1:n_mach
        pr(P(j, k));
    end
    pr(due(j));
    pr(sum(P(j, :)));
end
loads = zeros(1, n_mach);
for m = 1:n_mach
    for j = 1:n_jobs
        for k = 1:n_mach
            if route(j, k) == m
                loads(m) = loads(m) + P(j, k);
            end
        end
    end
    pr(loads(m));
end
lb_job = max(sum(P, 2));
lb_mach = max(loads);
lb = max(lb_job, lb_mach);
pr(lb_job); pr(lb_mach); pr(lb);

% Exact optimum by vectorised enumeration of machine orders.
[best, n_feas, n_opt, best_orders] = exhaustive(P, route);
S_best = decode(best_orders, P, route);
comp_best = S_best(:, n_mach) + P(:, n_mach);

% Dispatching rules, scored against the optimum.
for rule = 1:6
    [cmax_r, comp_r] = dispatch(rule, route, P, due);
    tard_r = max(comp_r - due', 0);
    pr(rule);
    pr(cmax_r);
    pr(100 * (cmax_r - best) / best);
    pr(sum(tard_r));
    pr(sum(comp_r) / n_jobs);
    for j = 1:n_jobs
        pr(comp_r(j));
    end
end

pr(24 ^ 3);
pr(n_feas);
pr(100 * n_feas / 24 ^ 3);
pr(n_opt);
pr(best);
pr(100 * (best - lb) / lb);

% Optimal schedule detail.
for m = 1:n_mach
    for i = 1:n_jobs
        pr(best_orders(m, i));
    end
end
for j = 1:n_jobs
    for k = 1:n_mach
        pr(S_best(j, k));
    end
end
tard_best = max(comp_best - due', 0);
for j = 1:n_jobs
    pr(comp_best(j));
end
for j = 1:n_jobs
    pr(tard_best(j));
end
pr(sum(tard_best));
pr(sum(comp_best) / n_jobs);
for m = 1:n_mach
    pr(best - loads(m));
end
for m = 1:n_mach
    pr(loads(m) / best);
end
slack = slack_times(best_orders, P, route, S_best, best);
for j = 1:n_jobs
    for k = 1:n_mach
        pr(slack(j, k));
    end
end
pr(sum(sum(slack == 0)));

% What-if: job 1 operation 2 (machine 3) takes 11 h, not 9.
P2 = P;
P2(1, 2) = 11;
[best2, n_feas2, n_opt2, orders2] = exhaustive(P2, route);
[cmax_mwkr2, comp_mwkr2] = dispatch(3, route, P2, due);
pr(P(1, 2));
pr(P2(1, 2));
pr(best2);
pr(best2 - best);
pr(100 * (best2 - best) / best);
pr(cmax_mwkr2);
pr(100 * (cmax_mwkr2 - best2) / best2);
pr(n_opt2);

function [best, n_feas, n_opt, best_orders] = exhaustive(P, route)
    % All 24^3 machine-order triples relaxed at once.
    % Operations are numbered (j-1)*3+k; S(row, op) is the
    % earliest start of that operation under that triple.
    n_jobs = 4; n_mach = 3; n_ops = 12;
    pos = zeros(n_jobs, n_mach);      % pos(j,m): operation of j on m
    opidx = zeros(n_jobs, n_mach);    % its flat operation number
    p_op = zeros(n_ops, 1);
    for j = 1:n_jobs
        for k = 1:n_mach
            pos(j, route(j, k)) = k;
            opidx(j, route(j, k)) = (j - 1) * n_mach + k;
            p_op((j - 1) * n_mach + k) = P(j, k);
        end
    end
    perm24 = perms(1:n_jobs);
    i1 = kron((1:24)', ones(576, 1));
    i2 = kron(kron(ones(24, 1), (1:24)'), ones(24, 1));
    i3 = repmat((1:24)', 576, 1);
    O1 = perm24(i1, :);
    O2 = perm24(i2, :);
    O3 = perm24(i3, :);
    n_rows = 24 ^ 3;
    rows = (1:n_rows)';
    % Machine-order arcs, precomputed as linear indices into
    % S: 9 arcs (3 machines x 3 consecutive pairs), one
    % column per arc, one row per order triple.
    from_idx = zeros(n_rows, 9);
    to_idx = zeros(n_rows, 9);
    p_from = zeros(n_rows, 9);
    arc = 0;
    for m = 1:n_mach
        if m == 1
            orders_m = O1;
        elseif m == 2
            orders_m = O2;
        else
            orders_m = O3;
        end
        for i = 2:n_jobs
            arc = arc + 1;
            from = opidx(orders_m(:, i - 1), m);
            to = opidx(orders_m(:, i), m);
            from_idx(:, arc) = sub2ind([n_rows n_ops], rows, from);
            to_idx(:, arc) = sub2ind([n_rows n_ops], rows, to);
            p_from(:, arc) = p_op(from);
        end
    end
    S = zeros(n_rows, n_ops);
    for sweep = 1:12
        if sweep == 12
            S_old = S;
        end
        % Job-precedence arcs (same for every triple).
        for j = 1:n_jobs
            for k = 2:n_mach
                a = (j - 1) * n_mach + k - 1;
                b = a + 1;
                S(:, b) = max(S(:, b), S(:, a) + p_op(a));
            end
        end
        % Machine-order arcs (differ per triple).
        for arc = 1:9
            S(to_idx(:, arc)) = max(S(to_idx(:, arc)), ...
                S(from_idx(:, arc)) + p_from(:, arc));
        end
    end
    feasible = 1 - any(S ~= S_old, 2);
    cmax_all = max(S + repmat(p_op', n_rows, 1), [], 2);
    cmax_all = cmax_all + (1 - feasible) * 1e9;
    best = min(cmax_all);
    n_feas = sum(feasible);
    opt_rows = find(cmax_all == best);
    n_opt = numel(opt_rows);
    cand = [O1(opt_rows, :) O2(opt_rows, :) O3(opt_rows, :)];
    cand = sortrows(cand);
    first = cand(1, :);
    best_orders = [first(1:4); first(5:8); first(9:12)];
end

function S = decode(orders, P, route)
    % Earliest starts (by job and operation) for one triple
    % of machine orders, by scalar longest-path relaxation.
    n_jobs = 4; n_mach = 3;
    pos = zeros(n_jobs, n_mach);
    for j = 1:n_jobs
        for k = 1:n_mach
            pos(j, route(j, k)) = k;
        end
    end
    S = zeros(n_jobs, n_mach);
    for sweep = 1:12
        for j = 1:n_jobs
            for k = 2:n_mach
                S(j, k) = max(S(j, k), S(j, k - 1) + P(j, k - 1));
            end
        end
        for m = 1:n_mach
            for i = 2:n_jobs
                jc = orders(m, i);
                jp = orders(m, i - 1);
                S(jc, pos(jc, m)) = max(S(jc, pos(jc, m)), ...
                    S(jp, pos(jp, m)) + P(jp, pos(jp, m)));
            end
        end
    end
end

function slack = slack_times(orders, P, route, S, cmax)
    % Backward pass: latest starts against deadline cmax.
    n_jobs = 4; n_mach = 3;
    pos = zeros(n_jobs, n_mach);
    for j = 1:n_jobs
        for k = 1:n_mach
            pos(j, route(j, k)) = k;
        end
    end
    LS = zeros(n_jobs, n_mach);
    for j = 1:n_jobs
        for k = 1:n_mach
            LS(j, k) = cmax - P(j, k);
        end
    end
    for sweep = 1:12
        for j = 1:n_jobs
            for k = 1:n_mach - 1
                LS(j, k) = min(LS(j, k), LS(j, k + 1) - P(j, k));
            end
        end
        for m = 1:n_mach
            for i = 1:n_jobs - 1
                jc = orders(m, i);
                jp = orders(m, i + 1);
                LS(jc, pos(jc, m)) = min(LS(jc, pos(jc, m)), ...
                    LS(jp, pos(jp, m)) - P(jc, pos(jc, m)));
            end
        end
    end
    slack = LS - S;
end

function [cmax, comp] = dispatch(rule, route, P, due)
    % Non-delay dispatching simulation. Rule codes:
    % 1 SPT, 2 LPT, 3 MWKR, 4 MOR, 5 EDD, 6 FIFO.
    n_jobs = 4; n_mach = 3;
    nxt = ones(1, n_jobs);
    job_ready = zeros(1, n_jobs);
    mach_busy = zeros(1, n_mach);
    start = zeros(n_jobs, n_mach);
    t = 0;
    scheduled = 0;
    while scheduled < n_jobs * n_mach
        winners = zeros(1, n_mach);
        for m = 1:n_mach
            if mach_busy(m) <= t
                best_j = 0;
                best_key = 0;
                for j = 1:n_jobs
                    if nxt(j) <= n_mach && route(j, nxt(j)) == m ...
                            && job_ready(j) <= t
                        k = nxt(j);
                        if rule == 1
                            key = P(j, k);
                        elseif rule == 2
                            key = -P(j, k);
                        elseif rule == 3
                            key = -sum(P(j, k:n_mach));
                        elseif rule == 4
                            key = -(n_mach - k + 1);
                        elseif rule == 5
                            key = due(j);
                        else
                            key = job_ready(j);
                        end
                        if best_j == 0 || key < best_key
                            best_j = j;
                            best_key = key;
                        end
                    end
                end
                winners(m) = best_j;
            end
        end
        if sum(winners) == 0
            t_next = 1e9;
            for j = 1:n_jobs
                if nxt(j) <= n_mach
                    cand_t = max(job_ready(j), ...
                        mach_busy(route(j, nxt(j))));
                    if cand_t > t && cand_t < t_next
                        t_next = cand_t;
                    end
                end
            end
            t = t_next;
        else
            for m = 1:n_mach
                j = winners(m);
                if j > 0
                    k = nxt(j);
                    start(j, k) = t;
                    job_ready(j) = t + P(j, k);
                    mach_busy(m) = t + P(j, k);
                    nxt(j) = k + 1;
                    scheduled = scheduled + 1;
                end
            end
        end
    end
    comp = start(:, n_mach) + P(:, n_mach);
    cmax = max(comp);
end

function pr(x)
    fprintf('%.10g\n', x);
end
