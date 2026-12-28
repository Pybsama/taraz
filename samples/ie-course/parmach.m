% Parallel-machine scheduling, P||Cmax: n jobs on m
% identical machines in parallel, all released at
% zero, no preemption, minimise the makespan Cmax,
% the largest machine load.  Each job runs on exactly
% one machine; only the assignment matters, never the
% order inside a machine.  This is the one classical
% scheduling environment the course set had not
% covered: singlemach.m, atc.m and wtard.m are one
% machine (1||gamma), jssp.m is job-shop routes and
% flowshop.m is machines in series; none of them has
% identical machines in parallel.
%
% Instance, constructed for this workflow (synthetic,
% not measured from a real shop): n = 12 jobs, m = 3
% machines, processing times in hours
%   p = [11 12 15 3 13 12 15 14 13 14 13 6],
% sum(p) = 141, so a perfectly balanced shop would
% finish at 47; the optimum is 48.
%
% Lower bounds.  LBmean = ceil(sum(p)/m) (some machine
% carries at least the average) and LBmax = max(p)
% (the longest job runs somewhere), so
% LB0 = max(LBmean, LBmax).  The counting bound
% sharpens this by pigeonhole: among the (r-1)*m + 1
% largest jobs some machine receives at least r of
% them, so for every r >= 2 with (r-1)*m + 1 <= n,
%   OPT >= sum of the r smallest of those jobs,
% with p sorted decreasing.  LBcount is the largest
% of these values and LB = max(LB0, LBcount).
%
% Policies, in the order printed (ids 1..5).  Every
% tie goes to the smallest job id, then the smallest
% machine number.
%   1. List scheduling (Graham 1966): jobs in input
%      order, each onto a currently least-loaded
%      machine.  Worst-case guarantee
%      Cmax <= (2 - 1/m) * OPT.
%   2. SPT list: the same rule with jobs in increasing
%      p order.  No makespan guarantee; included to
%      show that shortest-first, optimal for sum C_j
%      on one machine, is the wrong instinct here.
%   3. LPT (Graham 1969): list scheduling in
%      decreasing p order.  Worst-case guarantee
%      Cmax <= (4/3 - 1/(3m)) * OPT.
%   4. Multifit (Coffman, Garey and Johnson 1978):
%      for a trial capacity C, pack the jobs in
%      decreasing p order by first-fit decreasing
%      (each job into the first machine whose load
%      stays <= C, opening a new machine only when
%      none fits); scan C upward from LB and keep
%      the first C that packs into m machines.  If
%      no C up to the LPT value packs, fall back to
%      the LPT assignment.  (First-fit success is
%      not monotone in C, which is why the scan, not
%      a binary search, is the honest form here.)
%   5. Exact optimum by branch and bound: jobs in
%      decreasing p order are assigned one by one,
%      machines tried in number order, a branch is
%      pruned when the job would reach the incumbent
%      makespan (only a strict improvement counts)
%      and machines with equal current load are tried
%      once (symmetry).  The LPT schedule is the
%      starting incumbent.  The node count is printed.
%
% Two tight worst cases at m = 3 follow.  For LPT,
% p = [5 5 4 4 3 3 3]: OPT = 9 (5+4, 5+4, 3+3+3)
% but LPT ends at 11, ratio 11/9 = 4/3 - 1/9, so
% Graham's LPT bound cannot be improved in general.
% For list scheduling, six unit jobs then one job of
% length 3: list ends at 5, OPT = 3, ratio
% 5/3 = 2 - 1/3, so Graham's list bound is tight
% too.  The list family is then swept over
% m = 2..6: m*(m-1) unit jobs then one job of
% length m gives list Cmax = 2m - 1 against
% OPT = m (LB = m and LPT attains m), ratio
% (2m - 1)/m at every m.
%
% Two sensitivity blocks close the workflow.  The
% machine-count block reruns the main instance at
% m = 2..6 (bounds, list, LPT, Multifit, exact
% optimum and node count at each m): what does one
% more machine buy?  The job-size block keeps m = 3
% and varies p(3) over [9 12 15 18 21 24 30]: as the
% one job grows, when does the average bound become
% the binding one and how does the LPT gap move?
%
% Printed values, in order, one per line, %.10g:
%   n; m; p (12); sum(p); mean load sum(p)/m;
%   max(p); LBmean; LBcount; LB; list guarantee
%   factor 2 - 1/m; LPT guarantee factor
%   4/3 - 1/(3m); LPT job order (12 ids); exact
%   optimum; branch-and-bound nodes.  Then for each
%   policy 1..5: id; assignment of jobs 1..12
%   (machine numbers); machine loads (3); Cmax;
%   ratio Cmax/OPT; excess over OPT in percent.
%   Then the Multifit trial capacity kept and the
%   number of capacities tried.  Then the LPT tight
%   case: n; m; p (7); LB; OPT; list Cmax; LPT
%   Cmax; LPT ratio; LPT guarantee factor.  Then
%   the list tight case: n; m; p (7); LB; OPT; list
%   Cmax; LPT Cmax; list ratio; list guarantee
%   factor.  Then the list family, m = 2..6: m; n;
%   LB; list Cmax; LPT Cmax; list ratio.  Then the
%   machine-count block, m = 2..6: m; LBmean;
%   LBcount; LB; list Cmax; LPT Cmax; Multifit
%   Cmax; OPT; nodes; LPT ratio; Multifit ratio.
%   Finally the job-size block, 7 values of theta:
%   theta; sum(p); LB; list Cmax; LPT Cmax; Multifit
%   Cmax; OPT; nodes; LPT excess in percent.

p = [11 12 15 3 13 12 15 14 13 14 13 6];
n = 12;
m = 3;

[lbmean, lbcount, lb] = lower_bounds(p, m);
lptord = desc_order(p);
[listA, listL] = list_sched(1:n, p, m);
[sptA, sptL] = list_sched(asc_order(p), p, m);
[lptA, lptL] = list_sched(lptord, p, m);
[mfA, mfL, mfC, mfTrials] = multifit(p, m, lb, ...
    max(lptL), lptA, lptL);
[opt, optA, optL, nodes] = exact_bb(p, m, lptA, ...
    max(lptL));

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
for j = 1:n
    fprintf('%.10g\n', p(j));
end
fprintf('%.10g\n', sum(p));
fprintf('%.10g\n', sum(p) / m);
fprintf('%.10g\n', max(p));
fprintf('%.10g\n', lbmean);
fprintf('%.10g\n', lbcount);
fprintf('%.10g\n', lb);
fprintf('%.10g\n', 2 - 1 / m);
fprintf('%.10g\n', 4 / 3 - 1 / (3 * m));
for j = 1:n
    fprintf('%.10g\n', lptord(j));
end
fprintf('%.10g\n', opt);
fprintf('%.10g\n', nodes);

for pid = 1:5
    if pid == 1
        A = listA; L = listL;
    elseif pid == 2
        A = sptA; L = sptL;
    elseif pid == 3
        A = lptA; L = lptL;
    elseif pid == 4
        A = mfA; L = mfL;
    else
        A = optA; L = optL;
    end
    cmax = max(L);
    fprintf('%.10g\n', pid);
    for j = 1:n
        fprintf('%.10g\n', A(j));
    end
    for i = 1:m
        fprintf('%.10g\n', L(i));
    end
    fprintf('%.10g\n', cmax);
    fprintf('%.10g\n', cmax / opt);
    fprintf('%.10g\n', 100 * (cmax - opt) / opt);
end
fprintf('%.10g\n', mfC);
fprintf('%.10g\n', mfTrials);

% Tight worst cases at m = 3.
tight = [5 5 4 4 3 3 3; 1 1 1 1 1 1 3];
for tc = 1:2
    q = zeros(1, 7);
    for j = 1:7
        q(j) = tight(tc, j);
    end
    [tmean, tcount, tlb] = lower_bounds(q, 3);
    [tListA, tListL] = list_sched(1:7, q, 3);
    [tLptA, tLptL] = list_sched(desc_order(q), q, 3);
    [tOpt, tOptA, tOptL, tNodes] = exact_bb(q, 3, ...
        tLptA, max(tLptL));
    fprintf('%.10g\n', 7);
    fprintf('%.10g\n', 3);
    for j = 1:7
        fprintf('%.10g\n', q(j));
    end
    fprintf('%.10g\n', tlb);
    fprintf('%.10g\n', tOpt);
    fprintf('%.10g\n', max(tListL));
    fprintf('%.10g\n', max(tLptL));
    if tc == 1
        fprintf('%.10g\n', max(tLptL) / tOpt);
        fprintf('%.10g\n', 4 / 3 - 1 / 9);
    else
        fprintf('%.10g\n', max(tListL) / tOpt);
        fprintf('%.10g\n', 2 - 1 / 3);
    end
end

% List-scheduling tight family, m = 2..6.
for mm = 2:6
    nn = mm * (mm - 1) + 1;
    q = ones(1, nn);
    q(nn) = mm;
    [fmean, fcount, flb] = lower_bounds(q, mm);
    [fListA, fListL] = list_sched(1:nn, q, mm);
    [fLptA, fLptL] = list_sched(desc_order(q), q, mm);
    fprintf('%.10g\n', mm);
    fprintf('%.10g\n', nn);
    fprintf('%.10g\n', flb);
    fprintf('%.10g\n', max(fListL));
    fprintf('%.10g\n', max(fLptL));
    fprintf('%.10g\n', max(fListL) / flb);
end

% Machine-count block on the main instance.
for mm = 2:6
    [bmean, bcount, blb] = lower_bounds(p, mm);
    [bListA, bListL] = list_sched(1:n, p, mm);
    [bLptA, bLptL] = list_sched(lptord, p, mm);
    [bMfA, bMfL, bMfC, bTrials] = multifit(p, mm, ...
        blb, max(bLptL), bLptA, bLptL);
    [bOpt, bOptA, bOptL, bNodes] = exact_bb(p, mm, ...
        bLptA, max(bLptL));
    fprintf('%.10g\n', mm);
    fprintf('%.10g\n', bmean);
    fprintf('%.10g\n', bcount);
    fprintf('%.10g\n', blb);
    fprintf('%.10g\n', max(bListL));
    fprintf('%.10g\n', max(bLptL));
    fprintf('%.10g\n', max(bMfL));
    fprintf('%.10g\n', bOpt);
    fprintf('%.10g\n', bNodes);
    fprintf('%.10g\n', max(bLptL) / bOpt);
    fprintf('%.10g\n', max(bMfL) / bOpt);
end

% Job-size block: p(3) = theta, m = 3.
thetas = [9 12 15 18 21 24 30];
for ti = 1:7
    theta = thetas(ti);
    q = p;
    q(3) = theta;
    [smean, scount, slb] = lower_bounds(q, m);
    [sListA, sListL] = list_sched(1:n, q, m);
    [sLptA, sLptL] = list_sched(desc_order(q), q, m);
    [sMfA, sMfL, sMfC, sTrials] = multifit(q, m, ...
        slb, max(sLptL), sLptA, sLptL);
    [sOpt, sOptA, sOptL, sNodes] = exact_bb(q, m, ...
        sLptA, max(sLptL));
    fprintf('%.10g\n', theta);
    fprintf('%.10g\n', sum(q));
    fprintf('%.10g\n', slb);
    fprintf('%.10g\n', max(sListL));
    fprintf('%.10g\n', max(sLptL));
    fprintf('%.10g\n', max(sMfL));
    fprintf('%.10g\n', sOpt);
    fprintf('%.10g\n', sNodes);
    fprintf('%.10g\n', ...
        100 * (max(sLptL) - sOpt) / sOpt);
end

function ord = desc_order(p)
    % Job ids by decreasing p, ties to smaller id.
    n = length(p);
    ord = 1:n;
    for a = 1:n
        for b = (a + 1):n
            if p(ord(b)) > p(ord(a)) || ...
                    (p(ord(b)) == p(ord(a)) && ...
                     ord(b) < ord(a))
                tmp = ord(a);
                ord(a) = ord(b);
                ord(b) = tmp;
            end
        end
    end
end

function ord = asc_order(p)
    % Job ids by increasing p, ties to smaller id.
    n = length(p);
    ord = 1:n;
    for a = 1:n
        for b = (a + 1):n
            if p(ord(b)) < p(ord(a)) || ...
                    (p(ord(b)) == p(ord(a)) && ...
                     ord(b) < ord(a))
                tmp = ord(a);
                ord(a) = ord(b);
                ord(b) = tmp;
            end
        end
    end
end

function [lbmean, lbcount, lb] = lower_bounds(p, m)
    % Average bound, counting (pigeonhole) bound and
    % their maximum with the longest-job bound.
    n = length(p);
    lbmean = ceil(sum(p) / m);
    ord = desc_order(p);
    ps = zeros(1, n);
    for j = 1:n
        ps(j) = p(ord(j));
    end
    lbcount = 0;
    r = 2;
    while (r - 1) * m + 1 <= n
        top = (r - 1) * m + 1;
        s = 0;
        for j = (top - r + 1):top
            s = s + ps(j);
        end
        if s > lbcount
            lbcount = s;
        end
        r = r + 1;
    end
    lb = max([lbmean max(p) lbcount]);
end

function [A, L] = list_sched(ord, p, m)
    % List scheduling in the given job order: each job
    % onto a least-loaded machine, ties to the
    % smallest machine number.  A(j) is the machine
    % of job j and L the final machine loads.
    n = length(p);
    A = zeros(1, n);
    L = zeros(1, m);
    for t = 1:n
        j = ord(t);
        bi = 1;
        for i = 2:m
            if L(i) < L(bi)
                bi = i;
            end
        end
        A(j) = bi;
        L(bi) = L(bi) + p(j);
    end
end

function [A, L, Cstar, trials] = multifit(p, m, lb, ...
        hi, fallbackA, fallbackL)
    % Multifit by upward capacity scan: for C = lb,
    % lb+1, ..., hi, first-fit decreasing into at
    % most m machines; keep the first C that packs.
    % trials counts the capacities tried.  If none
    % packs, the fallback (LPT) assignment is kept
    % and Cstar is its makespan.
    n = length(p);
    ord = desc_order(p);
    A = fallbackA;
    L = fallbackL;
    Cstar = hi;
    trials = 0;
    C = lb;
    done = 0;
    while C <= hi && done == 0
        trials = trials + 1;
        bins = zeros(1, m);
        open = 0;
        trialA = zeros(1, n);
        ok = 1;
        for t = 1:n
            j = ord(t);
            placed = 0;
            for i = 1:open
                if placed == 0 && bins(i) + p(j) <= C
                    bins(i) = bins(i) + p(j);
                    trialA(j) = i;
                    placed = 1;
                end
            end
            if placed == 0
                if open < m
                    open = open + 1;
                    bins(open) = p(j);
                    trialA(j) = open;
                else
                    ok = 0;
                end
            end
        end
        if ok == 1
            A = trialA;
            L = bins;
            Cstar = C;
            done = 1;
        end
        C = C + 1;
    end
end

function [opt, A, L, nodes] = exact_bb(p, m, incA, ...
        incVal)
    % Exact optimum by branch and bound over jobs in
    % decreasing p order, from the incumbent (incA,
    % incVal).  Returns the optimum, one optimal
    % assignment, its loads and the node count.
    n = length(p);
    ord = desc_order(p);
    ps = zeros(1, n);
    incSorted = zeros(1, n);
    for t = 1:n
        ps(t) = p(ord(t));
        incSorted(t) = incA(ord(t));
    end
    [opt, bestSorted, nodes] = bb(ps, m, 1, ...
        zeros(1, m), incVal, zeros(1, n), incSorted);
    A = zeros(1, n);
    for t = 1:n
        A(ord(t)) = bestSorted(t);
    end
    L = zeros(1, m);
    for j = 1:n
        L(A(j)) = L(A(j)) + p(j);
    end
end

function [best, bestA, nodes] = bb(p, m, k, loads, ...
        best, curA, bestA)
    % One branch-and-bound node: assign job k (jobs
    % already in decreasing order) to a machine.
    % Prune when the job would reach the incumbent
    % (only strict improvement can matter) and skip
    % machines whose current load was already tried
    % at this node (symmetry).
    nodes = 1;
    n = length(p);
    if k > n
        if max(loads) < best
            best = max(loads);
            bestA = curA;
        end
        return;
    end
    seen = -ones(1, m);
    for i = 1:m
        if loads(i) + p(k) < best
            dup = 0;
            for j = 1:m
                if seen(j) == loads(i)
                    dup = 1;
                end
            end
            if dup == 0
                seen(i) = loads(i);
                loads2 = loads;
                loads2(i) = loads(i) + p(k);
                curA2 = curA;
                curA2(k) = i;
                [b2, a2, n2] = bb(p, m, k + 1, loads2, ...
                    best, curA2, bestA);
                nodes = nodes + n2;
                if b2 < best
                    best = b2;
                    bestA = a2;
                end
            end
        end
    end
end
