% ATC dispatching under parameter sweep: how the
% look-ahead parameter K and due-date tightness move
% the optimality gap.  wtard.m already runs ATC at
% the single textbook setting K = 2 on one instance;
% this workflow is the parameter study around it.
%
% Problem 1||sum w_j T_j: n = 10 jobs on one machine,
% all available at time zero, no preemption, no idle
% time (idle time only delays completions).  Job j
% has processing time p(j), weight w(j) and base due
% date d0(j), times in hours.  For a sequence, C is
% each job's completion time, T = max(0, C - d) its
% tardiness, and the objective is sum_j w(j) T(j).
%
% Two sweeps are crossed:
%   tightness alpha in [0.6 0.8 1.0 1.3]: the due
%     dates are d(j) = round(alpha * d0(j)), so
%     alpha < 1 tightens every promise and alpha > 1
%     loosens it.  Tightness is also reported as
%     mean(d) / sum(p), the average promise as a
%     fraction of the whole workload.
%   look-ahead K in [0.5 1 1.5 2 3 4 5] for ATC
%     (apparent tardiness cost, Vepsalainen and
%     Morton 1987): at current time t, among the
%     unscheduled jobs pick the largest index
%       I(j) = (w(j)/p(j)) *
%              exp(-max(d(j) - p(j) - t, 0)
%                  / (K * pbar)),
%     pbar the mean processing time of the
%     unscheduled jobs.  Small K makes the slack
%     term bite: only jobs near their due dates keep
%     their WSPT priority, the rest are discounted
%     away.  Large K flattens the exponential toward
%     1 and ATC tends to plain WSPT.  K = 2 is the
%     commonly quoted default.
% Two static rules run beside ATC at every alpha,
% ties by smaller job id throughout:
%   WSPT: p(j)/w(j) increasing (optimal for
%     sum w_j C_j, not for weighted tardiness);
%   EDD: d(j) increasing (optimal for maximum
%     lateness, blind to weights here).
%
% Exact optimum per alpha by dynamic programming
% over job subsets: dp(S) is the cheapest weighted
% tardiness of scheduling exactly the set S first;
% appending job j to S completes it at
% sum_{i in S} p(i) + p(j), so
%   dp(S + j) = min(dp(S + j),
%                   dp(S) + w(j) * max(0, C_j - d(j))).
% 2^10 = 1024 subsets replace 10! = 3628800
% permutations; the witness re-derives the optimum
% by the reverse recursion (last job of S) and
% cross-checks one alpha by full enumeration.
% Every rule is scored by its optimality gap, both
% absolute and as a percent of the optimum.
%
% Printed values, in order, one per line, %.10g:
%   n; p(1..n); w(1..n); d0(1..n); sum(p); mean(p);
%   mean(w); min(d0); max(d0); number of alphas;
%   number of K values; alphas; K values.
%   Then per alpha: alpha; d(1..n); mean(d);
%   mean(d)/sum(p); optimal cost; optimal sequence;
%   completion times along it; tardiness along it;
%   number of tardy jobs in it; then WSPT block and
%   EDD block, each: sequence; cost; gap; gap
%   percent; then per K: K; ATC sequence; cost; gap;
%   gap percent; then best K (smallest K attaining
%   the lowest ATC cost); best ATC cost; its gap;
%   its gap percent; ATC cost at K = 2; its gap
%   percent.
%   Finally per K across alphas: K; mean gap
%   percent; maximum gap percent; number of alphas
%   where ATC is optimal; then overall best K by
%   mean gap percent (ties to smaller K); its mean
%   and maximum gap percent; WSPT mean gap percent;
%   EDD mean gap percent; number of alphas where
%   best-K ATC is optimal; number where K = 2 ATC
%   is optimal.

n = 10;
p = [2 9 4 6 5 2 13 10 2 6];
w = [4 1 3 4 6 10 4 1 10 4];
d0 = [34 27 17 42 42 38 31 29 43 17];
alphas = [0.6 0.8 1.0 1.3];
Ks = [0.5 1 1.5 2 3 4 5];
na = length(alphas);
nk = length(Ks);
sump = sum(p);

fprintf('%.10g\n', n);
for j = 1:n
    fprintf('%.10g\n', p(j));
end
for j = 1:n
    fprintf('%.10g\n', w(j));
end
for j = 1:n
    fprintf('%.10g\n', d0(j));
end
fprintf('%.10g\n', sump);
fprintf('%.10g\n', sump / n);
fprintf('%.10g\n', sum(w) / n);
fprintf('%.10g\n', min(d0));
fprintf('%.10g\n', max(d0));
fprintf('%.10g\n', na);
fprintf('%.10g\n', nk);
for a = 1:na
    fprintf('%.10g\n', alphas(a));
end
for k = 1:nk
    fprintf('%.10g\n', Ks(k));
end

% Accumulators across alphas, per K.
gap_pct_sum = zeros(1, nk);
gap_pct_max = zeros(1, nk);
opt_count = zeros(1, nk);
wspt_gap_pct_sum = 0;
edd_gap_pct_sum = 0;
best_opt_alphas = 0;
k2_opt_alphas = 0;

for a = 1:na
    alpha = alphas(a);
    d = zeros(1, n);
    for j = 1:n
        d(j) = round(alpha * d0(j));
    end
    [optcost, optseq] = exact_dp(p, w, d);
    fprintf('%.10g\n', alpha);
    for j = 1:n
        fprintf('%.10g\n', d(j));
    end
    fprintf('%.10g\n', sum(d) / n);
    fprintf('%.10g\n', (sum(d) / n) / sump);
    fprintf('%.10g\n', optcost);
    for s = 1:n
        fprintf('%.10g\n', optseq(s));
    end
    t = 0;
    comp = zeros(1, n);
    tard = zeros(1, n);
    ntardy = 0;
    for s = 1:n
        j = optseq(s);
        t = t + p(j);
        comp(s) = t;
        tard(s) = max(0, t - d(j));
        if tard(s) > 0
            ntardy = ntardy + 1;
        end
    end
    for s = 1:n
        fprintf('%.10g\n', comp(s));
    end
    for s = 1:n
        fprintf('%.10g\n', tard(s));
    end
    fprintf('%.10g\n', ntardy);

    % Static rules: WSPT key p/w, EDD key d.
    keys = zeros(2, n);
    for j = 1:n
        keys(1, j) = p(j) / w(j);
        keys(2, j) = d(j);
    end
    for r = 1:2
        seq = order_by(keys(r, :));
        c = seq_cost(p, w, d, seq);
        for s = 1:n
            fprintf('%.10g\n', seq(s));
        end
        fprintf('%.10g\n', c);
        fprintf('%.10g\n', c - optcost);
        fprintf('%.10g\n', 100 * (c - optcost) / optcost);
        if r == 1
            wspt_gap_pct_sum = wspt_gap_pct_sum + ...
                100 * (c - optcost) / optcost;
        else
            edd_gap_pct_sum = edd_gap_pct_sum + ...
                100 * (c - optcost) / optcost;
        end
    end

    % ATC at every K.
    atc_costs = zeros(1, nk);
    for k = 1:nk
        seq = atc_seq(p, w, d, Ks(k));
        c = seq_cost(p, w, d, seq);
        atc_costs(k) = c;
        gp = 100 * (c - optcost) / optcost;
        gap_pct_sum(k) = gap_pct_sum(k) + gp;
        if gp > gap_pct_max(k)
            gap_pct_max(k) = gp;
        end
        if c == optcost
            opt_count(k) = opt_count(k) + 1;
        end
        fprintf('%.10g\n', Ks(k));
        for s = 1:n
            fprintf('%.10g\n', seq(s));
        end
        fprintf('%.10g\n', c);
        fprintf('%.10g\n', c - optcost);
        fprintf('%.10g\n', gp);
    end
    bestk = 1;
    for k = 2:nk
        if atc_costs(k) < atc_costs(bestk)
            bestk = k;
        end
    end
    fprintf('%.10g\n', Ks(bestk));
    fprintf('%.10g\n', atc_costs(bestk));
    fprintf('%.10g\n', atc_costs(bestk) - optcost);
    fprintf('%.10g\n', ...
        100 * (atc_costs(bestk) - optcost) / optcost);
    if atc_costs(bestk) == optcost
        best_opt_alphas = best_opt_alphas + 1;
    end
    % K = 2 is Ks(4).
    fprintf('%.10g\n', atc_costs(4));
    fprintf('%.10g\n', ...
        100 * (atc_costs(4) - optcost) / optcost);
    if atc_costs(4) == optcost
        k2_opt_alphas = k2_opt_alphas + 1;
    end
end

bestk = 1;
for k = 1:nk
    fprintf('%.10g\n', Ks(k));
    fprintf('%.10g\n', gap_pct_sum(k) / na);
    fprintf('%.10g\n', gap_pct_max(k));
    fprintf('%.10g\n', opt_count(k));
    if gap_pct_sum(k) < gap_pct_sum(bestk)
        bestk = k;
    end
end
fprintf('%.10g\n', Ks(bestk));
fprintf('%.10g\n', gap_pct_sum(bestk) / na);
fprintf('%.10g\n', gap_pct_max(bestk));
fprintf('%.10g\n', wspt_gap_pct_sum / na);
fprintf('%.10g\n', edd_gap_pct_sum / na);
fprintf('%.10g\n', best_opt_alphas);
fprintf('%.10g\n', k2_opt_alphas);

function seq = order_by(key)
    % Job ids sorted by key increasing, ties by id,
    % by repeated selection.
    n = length(key);
    used = zeros(1, n);
    seq = zeros(1, n);
    for s = 1:n
        best = 0;
        for j = 1:n
            if used(j) == 0
                if best == 0 || key(j) < key(best)
                    best = j;
                end
            end
        end
        seq(s) = best;
        used(best) = 1;
    end
end

function c = seq_cost(p, w, d, seq)
    t = 0;
    c = 0;
    for s = 1:length(seq)
        j = seq(s);
        t = t + p(j);
        c = c + w(j) * max(0, t - d(j));
    end
end

function seq = atc_seq(p, w, d, K)
    n = length(p);
    used = zeros(1, n);
    seq = zeros(1, n);
    t = 0;
    for s = 1:n
        remp = 0;
        remn = 0;
        for j = 1:n
            if used(j) == 0
                remp = remp + p(j);
                remn = remn + 1;
            end
        end
        pbar = remp / remn;
        best = 0;
        bestidx = -1;
        for j = 1:n
            if used(j) == 0
                slack = max(d(j) - p(j) - t, 0);
                idx = (w(j) / p(j)) * ...
                    exp(-slack / (K * pbar));
                if idx > bestidx
                    bestidx = idx;
                    best = j;
                end
            end
        end
        seq(s) = best;
        used(best) = 1;
        t = t + p(best);
    end
end

function [optcost, optseq] = exact_dp(p, w, d)
    % Forward subset DP: dp(mask + 1) is the cheapest
    % weighted tardiness of scheduling exactly the
    % jobs of mask first; parent(mask + 1) is the job
    % appended last to reach mask.  Bit j - 1 of mask
    % marks job j, tested arithmetically.
    n = length(p);
    nmask = 2^n;
    pow2 = zeros(1, n);
    for j = 1:n
        pow2(j) = 2^(j - 1);
    end
    psum = zeros(1, nmask);
    for mask = 1:nmask - 1
        tot = 0;
        for j = 1:n
            if mod(floor(mask / pow2(j)), 2) == 1
                tot = tot + p(j);
            end
        end
        psum(mask + 1) = tot;
    end
    dp = zeros(1, nmask);
    parent = zeros(1, nmask);
    for mask = 1:nmask - 1
        dp(mask + 1) = 1e18;
    end
    for mask = 0:nmask - 1
        for j = 1:n
            if mod(floor(mask / pow2(j)), 2) == 0
                comp = psum(mask + 1) + p(j);
                val = dp(mask + 1) + ...
                    w(j) * max(0, comp - d(j));
                nm = mask + pow2(j);
                if val < dp(nm + 1)
                    dp(nm + 1) = val;
                    parent(nm + 1) = j;
                end
            end
        end
    end
    optcost = dp(nmask);
    optseq = zeros(1, n);
    mask = nmask - 1;
    for s = n:-1:1
        j = parent(mask + 1);
        optseq(s) = j;
        mask = mask - pow2(j);
    end
end
