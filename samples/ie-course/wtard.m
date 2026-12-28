% Single-machine weighted tardiness, 1||sum w_j T_j: ten jobs
% are sequenced on one machine, all available at time zero, no
% preemption and no idle time (idle time can only delay every
% completion, so an optimal sequence has none). Job j has
% processing time p(j), weight w(j) and due date d(j), times in
% hours. For a sequence, C is the completion time of each job in
% sequence order, T = max(0, C - d) its tardiness, and the
% objective is sum_j w(j) T(j). Three dispatching rules and the
% exact optimum are computed and compared.
%
% Lower bound (positional bound): the k-th smallest completion
% time in any sequence is at least s(k), the sum of the k
% smallest processing times, because k jobs are complete by
% then and their total processing is at least s(k). Assigning
% the jobs to these slot lower bounds so as to minimise
% sum_j w(j) max(0, s(slot(j)) - d(j)) therefore bounds the
% optimum from below. The assignment is solved exactly by
% dynamic programming over job subsets: dp(S) is the cheapest
% cost of putting the jobs of S into the first |S| slots, and
% dp(S + j) = min over j not in S of
% dp(S) + w(j) max(0, s(|S| + 1) - d(j)).
%
% Dispatching rules (ties by smaller job id throughout):
%   1. EDD: earliest due date first, d(j) increasing.
%   2. WSPT: weighted shortest processing time first,
%      w(j)/p(j) decreasing (optimal for sum w_j C_j, not here).
%   3. ATC (apparent tardiness cost, Vepsalainen and Morton):
%      at current time t, among the unscheduled jobs pick the
%      largest index
%        I(j) = (w(j)/p(j)) exp(-max(d(j) - p(j) - t, 0)
%                               / (k * pbar)),
%      where pbar is the mean processing time of the unscheduled
%      jobs and the look-ahead parameter is k = 2.
%
% The exact optimum is proved by dynamic programming over job
% subsets: for a set S scheduled first (in some order), its last
% job completes at sum_{j in S} p(j), so with F(S) the cheapest
% weighted tardiness of S,
%   F(S) = min over j in S of
%          F(S - j) + w(j) max(0, sum_{i in S} p(i) - d(j)),
% F(empty) = 0. Ties for the last job are broken by smaller job
% id, and the optimal sequence is reconstructed backwards from
% the full set. There are 2^10 = 1024 subsets.
%
% Printed values, in order: number of jobs; total processing
% time; ATC parameter k; the slot lower bounds s(1..n); the
% positional lower bound; then for EDD, WSPT, ATC and the exact
% optimum in that order: the sequence (job ids), the completion
% time of each position, the tardiness of each position, the
% total weighted tardiness, the number of tardy jobs, the
% maximum tardiness, the sum of completion times; finally the
% EDD, WSPT and ATC gaps over the optimum (absolute and in
% percent) and the optimum's excess over the lower bound
% (absolute and in percent).
p = [5 4 3 2 5 9 3 10 7 8];      % processing times, hours
w = [5 3 3 9 7 3 7 6 6 10];      % weights
d = [32 25 16 41 21 28 18 41 27 19];   % due dates, hours
n = 10;
k_atc = 2;

total_p = sum(p);

% Slot lower bounds: cumulative sums of sorted processing times.
sp = p;
for i = 1:n
    for j = i + 1:n
        if sp(j) < sp(i)
            tmp = sp(i); sp(i) = sp(j); sp(j) = tmp;
        end
    end
end
slot = zeros(1, n);
acc = 0;
for i = 1:n
    acc = acc + sp(i);
    slot(i) = acc;
end

pow2 = zeros(1, n);
for j = 1:n
    pow2(j) = 2 ^ (j - 1);
end
nmask = 2 ^ n;

% Positional lower bound by subset DP (assignment to slots).
dp_lb = Inf * ones(1, nmask);
dp_lb(1) = 0;                     % mask 0 at index 1
for mask = 0:nmask - 1
    base = dp_lb(mask + 1);
    if base < Inf
        cnt = 0;
        for j = 1:n
            if mod(floor(mask / pow2(j)), 2) == 1
                cnt = cnt + 1;
            end
        end
        if cnt < n
            for j = 1:n
                if mod(floor(mask / pow2(j)), 2) == 0
                    nm = mask + pow2(j);
                    v = base + w(j) * max(0, slot(cnt + 1) - d(j));
                    if v < dp_lb(nm + 1)
                        dp_lb(nm + 1) = v;
                    end
                end
            end
        end
    end
end
lb = dp_lb(nmask);

% EDD: selection by increasing due date, ties by smaller id.
edd = zeros(1, n);
used = zeros(1, n);
for pos = 1:n
    pick = 0;
    for j = 1:n
        if used(j) == 0 && (pick == 0 || d(j) < d(pick))
            pick = j;
        end
    end
    edd(pos) = pick;
    used(pick) = 1;
end

% WSPT: selection by decreasing w/p, ties by smaller id.
wspt = zeros(1, n);
used = zeros(1, n);
for pos = 1:n
    pick = 0;
    for j = 1:n
        if used(j) == 0 && (pick == 0 || ...
                w(j) / p(j) > w(pick) / p(pick))
            pick = j;
        end
    end
    wspt(pos) = pick;
    used(pick) = 1;
end

% ATC: at each step pick the largest index among unscheduled.
atc = zeros(1, n);
used = zeros(1, n);
t_now = 0;
for pos = 1:n
    rem_p = 0;
    rem_c = 0;
    for j = 1:n
        if used(j) == 0
            rem_p = rem_p + p(j);
            rem_c = rem_c + 1;
        end
    end
    pbar = rem_p / rem_c;
    pick = 0;
    pick_idx = -Inf;
    for j = 1:n
        if used(j) == 0
            slack = max(d(j) - p(j) - t_now, 0);
            idx = (w(j) / p(j)) * exp(-slack / (k_atc * pbar));
            if idx > pick_idx
                pick = j;
                pick_idx = idx;
            end
        end
    end
    atc(pos) = pick;
    used(pick) = 1;
    t_now = t_now + p(pick);
end

% Exact optimum by subset DP over the last job of each set.
sump = zeros(1, nmask);
for mask = 1:nmask - 1
    s = 0;
    for j = 1:n
        if mod(floor(mask / pow2(j)), 2) == 1
            s = s + p(j);
        end
    end
    sump(mask + 1) = s;
end
dp = Inf * ones(1, nmask);
choice = zeros(1, nmask);
dp(1) = 0;
for mask = 1:nmask - 1
    best = Inf;
    best_j = 0;
    for j = 1:n
        if mod(floor(mask / pow2(j)), 2) == 1
            prev = mask - pow2(j);
            v = dp(prev + 1) + ...
                w(j) * max(0, sump(mask + 1) - d(j));
            if v < best
                best = v;
                best_j = j;
            end
        end
    end
    dp(mask + 1) = best;
    choice(mask + 1) = best_j;
end
opt = dp(nmask);
exact = zeros(1, n);
mask = nmask - 1;
for pos = n:-1:1
    j = choice(mask + 1);
    exact(pos) = j;
    mask = mask - pow2(j);
end

fprintf('%.10g\n', n);
fprintf('%.10g\n', total_p);
fprintf('%.10g\n', k_atc);
print_row(slot);
fprintf('%.10g\n', lb);
[edd_cost] = print_result(edd, p, w, d, n);
[wspt_cost] = print_result(wspt, p, w, d, n);
[atc_cost] = print_result(atc, p, w, d, n);
[exact_cost] = print_result(exact, p, w, d, n);
fprintf('%.10g\n', edd_cost - exact_cost);
fprintf('%.10g\n', 100 * (edd_cost / exact_cost - 1));
fprintf('%.10g\n', wspt_cost - exact_cost);
fprintf('%.10g\n', 100 * (wspt_cost / exact_cost - 1));
fprintf('%.10g\n', atc_cost - exact_cost);
fprintf('%.10g\n', 100 * (atc_cost / exact_cost - 1));
fprintf('%.10g\n', exact_cost - lb);
fprintf('%.10g\n', 100 * (exact_cost / lb - 1));

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function [cost] = print_result(seq, p, w, d, n)
    comp = zeros(1, n);
    tard = zeros(1, n);
    t = 0;
    cost = 0;
    n_tardy = 0;
    max_tard = 0;
    sum_c = 0;
    for pos = 1:n
        j = seq(pos);
        t = t + p(j);
        comp(pos) = t;
        tard(pos) = max(0, t - d(j));
        cost = cost + w(j) * tard(pos);
        if tard(pos) > 0
            n_tardy = n_tardy + 1;
        end
        max_tard = max(max_tard, tard(pos));
        sum_c = sum_c + t;
    end
    print_row(seq);
    print_row(comp);
    print_row(tard);
    fprintf('%.10g\n', cost);
    fprintf('%.10g\n', n_tardy);
    fprintf('%.10g\n', max_tard);
    fprintf('%.10g\n', sum_c);
end
