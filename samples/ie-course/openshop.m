% Open-shop scheduling: every job must be
% processed on every machine, but unlike a
% flow shop the order in which a job visits
% the machines is free, and unlike a job
% shop no route is prescribed -- only the
% rule that a machine handles one job at a
% time and a job is on one machine at a
% time.  The course set had single-machine,
% parallel-machine, flow-shop and job-shop
% scheduling, but no open shop: the one
% classical environment where the route
% itself is a decision.  This is it.
%
% References: Gonzalez and Sahni (1976),
% SIAM J. Comput. 5, 29-66, for the
% two-machine polynomial algorithm, the
% NP-hardness at three machines, and dense
% schedules; Pinedo, Scheduling: Theory,
% Algorithms, and Systems, ch. on open
% shops, for the lower bound and the
% preemptive optimum.
%
% Model.  Job j needs a(j) on machine A
% and b(j) on machine B (later P(j,i) on
% machine i of three).  No preemption, all
% jobs available at 0 unless stated, the
% objective is the makespan Cmax.  Three
% lower bounds are obvious: the load of
% A, the load of B, and the largest job
% total a(j)+b(j); LB is their maximum.
% Gonzalez-Sahni: for two machines LB is
% always achievable, so it is the optimum.
% The construction used here searches the
% 2^n orientation subsets: a set S of jobs
% goes A-first and the rest B-first, with
% machine A running S then the complement
% and machine B the complement then S
% (a block schedule); the best subset
% meets LB on every instance below.  The
% search is exact for the instance sizes
% here and exponential in n -- the
% polynomial Gonzalez-Sahni construction
% exists, this script does not claim its
% subset search is it.  A dispatch rule
% that always starts, on a free machine,
% the available job with the most work
% left on the other machine also meets LB
% on every two-machine instance here; the
% witness checks it on 10000 random
% instances and it is reported as an
% empirical observation, not a proof.
%
% Headline.  Eight jobs, loads 44 and 44,
% largest job total 14, LB 44.  The block
% schedule with only job 6 going A-first
% finishes at 44 with no idle time on
% either machine and sum of completion
% times 241, the smallest sum C among the
% 233 of 256 orientation subsets that meet
% LB.  Running both machines in the same
% job order -- flow-shop thinking --
% finishes at 54, 22.7% late, because the
% two machines keep waiting for the same
% job.  All four dispatch rules meet 44
% here but pay in flow time: sum C 268
% (most remaining work), 320 (longest
% operation), 262 (most work on the other
% machine), 252 (shortest operation),
% against 241.  Trading makespan for flow
% inside the block class, the smallest
% sum C of any block schedule is 239 but
% at makespan 47: three time units of
% makespan buy two of total flow.
%
% Where it breaks.  (1) A dominant job:
% job 1 needs 16+15=31 while the loads
% are 30 and 29, so LB is 31 and idle
% time 1 on A and 2 on B is forced -- no
% schedule can use the machines fully
% while the long job occupies one of them.
% Adding t to both operations of job 1 of
% the main instance keeps idle at zero
% until t=30 and then idle grows: at
% t=40, LB 89 against loads 84, idle 10
% in total; at t=50 idle 30.  (2) Three
% machines: LB is no longer achievable
% in general and the problem is NP-hard.
% The tight 3x3 instance below has every
% load and every job total equal to 12,
% yet the optimum (MILP here, brute force
% and MILP in the witness) is 13, and the
% dispatch rules give 14 to 15; the dense
% -schedule bound max load + (1-1/m) max
% job total is 20, a certificate of
% nothing tight.  Preemption would meet
% 12 exactly -- the preemptive optimum is
% LB for any number of machines -- so the
% whole gap is the price of not splitting
% operations.  On a four-job three-machine
% instance LB 42 is achievable (MILP) but
% every dispatch rule misses it, 43 to
% 51.  (3) Release dates break the bound:
% with r = [0 0 6 6] the bound formula
% max(loads, max r(j)+a(j)+b(j)) gives 12
% and the true optimum by enumeration is
% 16.  (4) The subset search doubles with
% every job: 256 subsets at n=8, 4096 at
% n=12, about a million at n=20; it is a
% course-instance exact method, not the
% polynomial algorithm.
%
% Sensitivity.  Scaling machine B times
% by 0.6 to 1.4 moves LB from 44 to 61.6
% and idle time transfers from B to A,
% crossing at the balanced point.  A rush
% job (x,y) added to the main instance
% raises the makespan by exactly max(x,y)
% in the five cases tried, because the
% loads were balanced and stay dominant.
% On eight generated six-job instances the
% block schedule meets LB every time while
% the same-order schedule is 3 to 11 late.
%
% Printed stream, in order: n, m; a, b;
% loads, largest job total, LB; block
% optimum C, orientation (1 = A-first),
% starts on A, starts on B, sum C, number
% of LB-meeting subsets, smallest block
% sum C and its makespan; same-order C,
% gap %, sum C; four dispatch rules
% (C, sum C) in the order remaining,
% longest op, other-machine, shortest op;
% prefix rows k=2..8 (k, LB, block C,
% same-order C, dispatch-remaining C);
% dominant instance a, b, loads, largest
% total, LB, C, idle A, idle B,
% orientation; B-scale rows (factor, LB,
% C, idle A, idle B); dominant-job sweep
% (t, LB, C, total idle); rush rows
% (x, y, LB, C, increase); release case
% r, a, b, bound formula, enumerated
% optimum, gap, block C ignoring releases;
% generated family rows (seed, LB, block
% C, same-order C, dispatch-remaining C);
% tight 3x3: P by rows, loads, job totals,
% LB, MILP optimum, four dispatch C, dense
% bound, optimum gap % over LB, preemptive
% optimum (= LB), MILP starts by rows;
% four-job three-machine: P by rows,
% loads, job totals, LB, four dispatch C,
% MILP optimum, MILP starts by rows;
% eight flags.

a = [6 4 9 3 7 5 8 2];
b = [3 8 4 7 2 9 5 6];
n = 8;
fprintf('%.10g\n', n);
fprintf('%.10g\n', 2);
for j = 1:n
    fprintf('%.10g\n', a(j));
end
for j = 1:n
    fprintf('%.10g\n', b(j));
end
LB = max([sum(a), sum(b), max(a + b)]);
fprintf('%.10g\n', sum(a));
fprintf('%.10g\n', sum(b));
fprintf('%.10g\n', max(a + b));
fprintf('%.10g\n', LB);

[C, o, sA, sB, sumC, nOpt, minSumC, ...
    minSumC_C] = subset_opt(a, b);
fprintf('%.10g\n', C);
for j = 1:n
    fprintf('%.10g\n', o(j));
end
for j = 1:n
    fprintf('%.10g\n', sA(j));
end
for j = 1:n
    fprintf('%.10g\n', sB(j));
end
fprintf('%.10g\n', sumC);
fprintf('%.10g\n', nOpt);
fprintf('%.10g\n', minSumC);
fprintf('%.10g\n', minSumC_C);

[Cn, snA, snB] = sim_orders(a, b, 1:n, 1:n, ...
    zeros(1, n));
fprintf('%.10g\n', Cn);
fprintf('%.10g\n', 100 * (Cn - C) / C);
fprintf('%.10g\n', sum(max(snA + a, snB + b)));
P = [a', b'];
for rule = 1:4
    [Cd, sd] = dispatch(P, rule);
    fprintf('%.10g\n', Cd);
    fprintf('%.10g\n', ...
        sum(max(sd(:, 1)' + a, sd(:, 2)' + b)));
end

% --- prefix sweep ---
for k = 2:8
    ak = a(1:k);
    bk = b(1:k);
    LBk = max([sum(ak), sum(bk), max(ak + bk)]);
    [Ck, ok, sAk, sBk, sumCk, nOptk, msCk, ...
        msCCk] = subset_opt(ak, bk);
    [Cnk, snAk, snBk] = sim_orders(ak, bk, ...
        1:k, 1:k, zeros(1, k));
    [Cdk, sdk] = dispatch([ak', bk'], 1);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', LBk);
    fprintf('%.10g\n', Ck);
    fprintf('%.10g\n', Cnk);
    fprintf('%.10g\n', Cdk);
end

% --- dominant job ---
a2 = [16 3 2 4 2 3];
b2 = [15 2 4 3 3 2];
for j = 1:6
    fprintf('%.10g\n', a2(j));
end
for j = 1:6
    fprintf('%.10g\n', b2(j));
end
LB2 = max([sum(a2), sum(b2), max(a2 + b2)]);
[C2, o2, sA2, sB2, sumC2, nOpt2, msC2, ...
    msCC2] = subset_opt(a2, b2);
fprintf('%.10g\n', sum(a2));
fprintf('%.10g\n', sum(b2));
fprintf('%.10g\n', max(a2 + b2));
fprintf('%.10g\n', LB2);
fprintf('%.10g\n', C2);
fprintf('%.10g\n', C2 - sum(a2));
fprintf('%.10g\n', C2 - sum(b2));
for j = 1:6
    fprintf('%.10g\n', o2(j));
end

% --- scale machine B ---
for f = [0.6, 0.8, 1, 1.2, 1.4]
    bf = f * b;
    LBf = max([sum(a), sum(bf), max(a + bf)]);
    [Cf, of, sAf, sBf, sumCf, nOptf, msCf, ...
        msCCf] = subset_opt(a, bf);
    fprintf('%.10g\n', f);
    fprintf('%.10g\n', LBf);
    fprintf('%.10g\n', Cf);
    fprintf('%.10g\n', Cf - sum(a));
    fprintf('%.10g\n', Cf - sum(bf));
end

% --- grow job 1 on both machines ---
for t = [0, 10, 20, 30, 40, 50]
    at = a;
    bt = b;
    at(1) = at(1) + t;
    bt(1) = bt(1) + t;
    LBt = max([sum(at), sum(bt), max(at + bt)]);
    [Ct, ot, sAt, sBt, sumCt, nOptt, msCt, ...
        msCCt] = subset_opt(at, bt);
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', LBt);
    fprintf('%.10g\n', Ct);
    fprintf('%.10g\n', 2 * Ct - sum(at) - sum(bt));
end

% --- rush job ---
rush = [2 2; 5 5; 10 3; 3 10; 12 12];
for q = 1:5
    ar = [a, rush(q, 1)];
    br = [b, rush(q, 2)];
    LBr = max([sum(ar), sum(br), max(ar + br)]);
    [Cr, orr, sAr, sBr, sumCr, nOptr, msCr, ...
        msCCr] = subset_opt(ar, br);
    fprintf('%.10g\n', rush(q, 1));
    fprintf('%.10g\n', rush(q, 2));
    fprintf('%.10g\n', LBr);
    fprintf('%.10g\n', Cr);
    fprintf('%.10g\n', Cr - C);
end

% --- release dates break the bound ---
rr = [0 0 6 6];
ar2 = [5 5 1 1];
br2 = [1 1 5 5];
for j = 1:4
    fprintf('%.10g\n', rr(j));
end
for j = 1:4
    fprintf('%.10g\n', ar2(j));
end
for j = 1:4
    fprintf('%.10g\n', br2(j));
end
boundR = max([sum(ar2), sum(br2), ...
    max(rr + ar2 + br2)]);
perms4 = perms(1:4);
bestR = Inf;
for u = 1:24
    for v = 1:24
        [Cuv, sAuv, sBuv] = sim_orders(ar2, br2, ...
            perms4(u, :), perms4(v, :), rr);
        bestR = min(bestR, Cuv);
    end
end
[CR0, oR0, sAR0, sBR0, sumCR0, nOptR0, msCR0, ...
    msCCR0] = subset_opt(ar2, br2);
fprintf('%.10g\n', boundR);
fprintf('%.10g\n', bestR);
fprintf('%.10g\n', bestR - boundR);
fprintf('%.10g\n', CR0);

% --- generated family, six jobs ---
famAllLB = 1;
for seed = 1:8
    aa = zeros(1, 6);
    bb = zeros(1, 6);
    for j = 1:6
        aa(j) = mod(seed * 7 + (j - 1) * 5, 11) + 1;
        bb(j) = mod(seed * 5 + (j - 1) * 7 + 3, ...
            10) + 1;
    end
    LBs = max([sum(aa), sum(bb), max(aa + bb)]);
    [Cs, os, sAs, sBs, sumCs, nOpts, msCs, ...
        msCCs] = subset_opt(aa, bb);
    [Cns, snAs, snBs] = sim_orders(aa, bb, 1:6, ...
        1:6, zeros(1, 6));
    [Cds, sds] = dispatch([aa', bb'], 1);
    if Cs > LBs + 1e-9
        famAllLB = 0;
    end
    fprintf('%.10g\n', seed);
    fprintf('%.10g\n', LBs);
    fprintf('%.10g\n', Cs);
    fprintf('%.10g\n', Cns);
    fprintf('%.10g\n', Cds);
end

% --- three machines, tight 3x3 ---
P3 = [8 3 1; 3 6 3; 1 3 8];
for j = 1:3
    for i = 1:3
        fprintf('%.10g\n', P3(j, i));
    end
end
loads3 = sum(P3, 1);
tots3 = sum(P3, 2)';
for i = 1:3
    fprintf('%.10g\n', loads3(i));
end
for j = 1:3
    fprintf('%.10g\n', tots3(j));
end
LB3 = max([max(loads3), max(tots3)]);
[opt3, s3] = milp_opt(P3);
fprintf('%.10g\n', LB3);
fprintf('%.10g\n', opt3);
for rule = 1:4
    [Cd3, sd3] = dispatch(P3, rule);
    fprintf('%.10g\n', Cd3);
end
fprintf('%.10g\n', max(loads3) + (2 / 3) * ...
    max(tots3));
fprintf('%.10g\n', 100 * (opt3 - LB3) / LB3);
fprintf('%.10g\n', LB3);
for j = 1:3
    for i = 1:3
        fprintf('%.10g\n', s3(j, i));
    end
end

% --- three machines, four jobs ---
P4 = [9 16 5; 10 14 14; 12 7 15; 6 5 4];
for j = 1:4
    for i = 1:3
        fprintf('%.10g\n', P4(j, i));
    end
end
loads4 = sum(P4, 1);
tots4 = sum(P4, 2)';
for i = 1:3
    fprintf('%.10g\n', loads4(i));
end
for j = 1:4
    fprintf('%.10g\n', tots4(j));
end
LB4 = max([max(loads4), max(tots4)]);
fprintf('%.10g\n', LB4);
disp4 = zeros(1, 4);
for rule = 1:4
    [Cd4, sd4] = dispatch(P4, rule);
    disp4(rule) = Cd4;
    fprintf('%.10g\n', Cd4);
end
[opt4, s4] = milp_opt(P4);
fprintf('%.10g\n', opt4);
for j = 1:4
    for i = 1:3
        fprintf('%.10g\n', s4(j, i));
    end
end

% --- flags ---
[Co, so] = dispatch(P, 3);
fprintf('%.10g\n', abs(C - LB) <= 1e-9);
fprintf('%.10g\n', Cn > C);
fprintf('%.10g\n', abs(Co - LB) <= 1e-9);
fprintf('%.10g\n', famAllLB);
fprintf('%.10g\n', bestR > boundR);
fprintf('%.10g\n', opt3 > LB3);
fprintf('%.10g\n', abs(opt4 - LB4) <= 1e-6);
fprintf('%.10g\n', disp4(1) > opt4);

function [C, sA, sB, sumC] = block_sched(a, b, S, T)
    n = length(a);
    sA = zeros(1, n);
    sB = zeros(1, n);
    t = 0;
    for q = 1:length(S)
        j = S(q);
        sA(j) = t;
        t = t + a(j);
    end
    t = 0;
    for q = 1:length(T)
        j = T(q);
        sB(j) = t;
        t = t + b(j);
    end
    t = sum(a(S));
    for q = 1:length(T)
        j = T(q);
        sA(j) = max(t, sB(j) + b(j));
        t = sA(j) + a(j);
    end
    t = sum(b(T));
    for q = 1:length(S)
        j = S(q);
        sB(j) = max(t, sA(j) + a(j));
        t = sB(j) + b(j);
    end
    C = max([max(sA + a), max(sB + b)]);
    sumC = sum(max(sA + a, sB + b));
end

function [C, o, sA, sB, sumC, nOpt, minSumC, ...
        minSumC_C] = subset_opt(a, b)
    % every orientation subset at once, one
    % row per subset: O(mask+1, j) = 1 when
    % job j goes A-first.  Block starts are
    % exclusive prefix sums; the second block
    % on each machine is a Lindley recursion,
    % written with a cumulative maximum.
    n = length(a);
    nSub = 2^n;
    O = mod(floor((0:nSub - 1)' ./ ...
        2.^(0:n - 1)), 2);
    preAS = cumsum(O .* a, 2) - O .* a;
    preBT = cumsum((1 - O) .* b, 2) - (1 - O) .* b;
    preAT = cumsum((1 - O) .* a, 2) - (1 - O) .* a;
    preBS = cumsum(O .* b, 2) - O .* b;
    totAS = O * a';
    totBT = (1 - O) * b';
    v = preBT + b - preAT;
    v = (1 - O) .* v - O * 1e18;
    sA = O .* preAS + (1 - O) .* (preAT + ...
        max(repmat(totAS, 1, n), cummax(v, 2)));
    w = preAS + a - preBS;
    w = O .* w - (1 - O) * 1e18;
    sB = (1 - O) .* preBT + O .* (preBS + ...
        max(repmat(totBT, 1, n), cummax(w, 2)));
    finA = sA + a;
    finB = sB + b;
    Cs = max(max(finA, [], 2), ...
        max(finB, [], 2))';
    sumCs = sum(max(finA, finB), 2)';
    C = min(Cs);
    nOpt = sum(Cs <= C + 1e-9);
    minSumC = min(sumCs);
    minSumC_C = min(Cs(sumCs <= minSumC + 1e-9));
    % best makespan, then smallest sum C,
    % then smallest mask
    bestMask = 0;
    bestSumC = Inf;
    for mask = 0:nSub - 1
        if Cs(mask + 1) <= C + 1e-9 && ...
                sumCs(mask + 1) < bestSumC - 1e-9
            bestSumC = sumCs(mask + 1);
            bestMask = mask;
        end
    end
    S = [];
    T = [];
    o = zeros(1, n);
    for j = 1:n
        if bitget(bestMask, j) == 1
            S = [S, j];
            o(j) = 1;
        else
            T = [T, j];
        end
    end
    [C, sA, sB, sumC] = block_sched(a, b, S, T);
end

function [C, sA, sB] = sim_orders(a, b, oa, ob, r)
    n = length(a);
    sA = zeros(1, n);
    sB = zeros(1, n);
    iA = 1;
    iB = 1;
    tA = 0;
    tB = 0;
    jf = r;
    while iA <= n || iB <= n
        if iA <= n && iB <= n && oa(iA) == ob(iB)
            j = oa(iA);
            if tA <= tB
                sA(j) = max(tA, jf(j));
                tA = sA(j) + a(j);
                jf(j) = tA;
                iA = iA + 1;
            else
                sB(j) = max(tB, jf(j));
                tB = sB(j) + b(j);
                jf(j) = tB;
                iB = iB + 1;
            end
        else
            if iA <= n
                j = oa(iA);
                sA(j) = max(tA, jf(j));
                tA = sA(j) + a(j);
                jf(j) = tA;
                iA = iA + 1;
            end
            if iB <= n
                j = ob(iB);
                sB(j) = max(tB, jf(j));
                tB = sB(j) + b(j);
                jf(j) = tB;
                iB = iB + 1;
            end
        end
    end
    C = max(tA, tB);
end

function [C, s] = dispatch(P, rule)
    % dense dispatch: a free machine with an
    % available job starts one at once.
    % rule 1 most remaining work, 2 longest
    % operation here, 3 most work left on
    % the other machines, 4 shortest op.
    % ties go to the smaller job index.
    [n, m] = size(P);
    done = zeros(n, m);
    running = zeros(1, m);
    finish = zeros(1, m);
    s = zeros(n, m);
    t = 0;
    rem = n * m;
    while rem > 0
        for i = 1:m
            if running(i) > 0 && ...
                    finish(i) <= t + 1e-9
                done(running(i), i) = 1;
                running(i) = 0;
                rem = rem - 1;
            end
        end
        if rem == 0
            break;
        end
        for i = 1:m
            if running(i) == 0
                best = -Inf;
                bestj = 0;
                for j = 1:n
                    if done(j, i) == 0 && ...
                            ~any(running == j)
                        if rule == 1
                            val = sum(P(j, :) .* ...
                                (1 - done(j, :)));
                        elseif rule == 2
                            val = P(j, i);
                        elseif rule == 3
                            val = sum(P(j, :) .* ...
                                (1 - done(j, :))) ...
                                - P(j, i);
                        else
                            val = -P(j, i);
                        end
                        if val > best + 1e-12
                            best = val;
                            bestj = j;
                        end
                    end
                end
                if bestj > 0
                    running(i) = bestj;
                    s(bestj, i) = t;
                    finish(i) = t + P(bestj, i);
                end
            end
        end
        t = Inf;
        for i = 1:m
            if running(i) > 0
                t = min(t, finish(i));
            end
        end
    end
    C = t;
end

function [C, s] = milp_opt(P)
    % disjunctive MILP: starts s(j,i), Cmax,
    % one binary per pair of operations that
    % may not overlap (same machine, or same
    % job on two machines).
    [n, m] = size(P);
    M = sum(sum(P));
    nb = m * n * (n - 1) / 2 + n * m * (m - 1) / 2;
    N = n * m + 1 + nb;
    cidx = n * m + 1;
    Aineq = zeros(n * m + 2 * nb, N);
    bineq = zeros(n * m + 2 * nb, 1);
    row = 0;
    for j = 1:n
        for i = 1:m
            row = row + 1;
            Aineq(row, (j - 1) * m + i) = 1;
            Aineq(row, cidx) = -1;
            bineq(row) = -P(j, i);
        end
    end
    bidx = n * m + 1;
    for i = 1:m
        for j = 1:n
            for k = j + 1:n
                bidx = bidx + 1;
                row = row + 1;
                Aineq(row, (k - 1) * m + i) = -1;
                Aineq(row, (j - 1) * m + i) = 1;
                Aineq(row, bidx) = -M;
                bineq(row) = -P(j, i);
                row = row + 1;
                Aineq(row, (j - 1) * m + i) = -1;
                Aineq(row, (k - 1) * m + i) = 1;
                Aineq(row, bidx) = M;
                bineq(row) = M - P(k, i);
            end
        end
    end
    for j = 1:n
        for i = 1:m
            for l = i + 1:m
                bidx = bidx + 1;
                row = row + 1;
                Aineq(row, (j - 1) * m + l) = -1;
                Aineq(row, (j - 1) * m + i) = 1;
                Aineq(row, bidx) = -M;
                bineq(row) = -P(j, i);
                row = row + 1;
                Aineq(row, (j - 1) * m + i) = -1;
                Aineq(row, (j - 1) * m + l) = 1;
                Aineq(row, bidx) = M;
                bineq(row) = M - P(j, l);
            end
        end
    end
    f = zeros(N, 1);
    f(cidx) = 1;
    lb = zeros(N, 1);
    ub = Inf * ones(N, 1);
    ub(cidx) = M;
    ub(n * m + 2:N) = 1;
    [x, fv, ef] = intlinprog(f, n * m + 2:N, ...
        Aineq, bineq, [], [], lb, ub);
    C = fv;
    s = zeros(n, m);
    for j = 1:n
        for i = 1:m
            s(j, i) = x((j - 1) * m + i);
        end
    end
end
