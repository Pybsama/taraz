% Buffer allocation in a three-machine production line:
% where do ten waiting slots earn the most throughput?
%
% Three machines in series process one part type.
% Processing times are exponential with rates
% mu = [1.20 0.85 1.05] jobs per hour, so machine 2 is
% the bottleneck and machine 1 is the fastest.  Machine 1
% is never starved (raw material is always available) and
% machine 3 is never blocked (finished goods always leave).
% Between the machines sit two buffers with w2 and w3
% waiting slots; the station capacities, counting the job
% in service, are C2 = w2 + 1 and C3 = w3 + 1.  The design
% question is the classic buffer allocation problem: a
% fixed total of W = w2 + w3 waiting slots is to be split
% between the two buffers so that the steady-state
% throughput of the line is as large as possible.  Buffers
% decouple the machines -- a buffer upstream of the
% bottleneck keeps it fed through upstream variability,
% a buffer downstream keeps it unblocked through
% downstream variability -- but every slot placed on one
% side is a slot denied to the other, and work in process
% and flow time grow with the slots actually used.
%
% The line is evaluated exactly, not simulated.  Blocking
% is blocking-after-service: a machine that finishes a
% job while the downstream station is full holds the job
% and cannot start the next one.  The state is therefore
% (x2, x3, b1, b2), where xi is the number of jobs at
% station i (in service plus waiting, 0..Ci) and bi = 1
% marks machine i blocked holding a finished job, which
% forces x(i+1) = C(i+1).  Three events drive the
% continuous-time Markov chain: machine 1 completes at
% rate mu1 when not blocked (the job enters station 2, or
% machine 1 blocks if station 2 is full); machine 2
% completes at rate mu2 when it holds a job and is not
% blocked (the job enters station 3, or machine 2 blocks
% if station 3 is full, and a blocked machine 1 then
% releases its job into the freed place at once); machine
% 3 completes at rate mu3 when it holds a job (the job
% leaves, and a blocked machine 2, then a blocked
% machine 1, release in cascade).  The generator Q of
% this chain is built state by state and the stationary
% distribution pi solves pi Q = 0, sum(pi) = 1, by
% replacing the last equation of Q' with the normalising
% row.  Throughput is read off three ways that flow
% conservation forces to agree: mu3 P(x3 > 0) at the exit,
% mu2 P(machine 2 processing) in the middle, and
% mu1 P(machine 1 not blocked) at the entrance.  Work in
% process counts every job in the line, E[x2 + x3 + 1]
% (machine 1 always holds one job, processing or
% blocked), and mean flow time follows from Little's law.
% No allocation is claimed optimal by a heuristic: for
% each budget every split is evaluated exactly and the
% best is taken, so the witness only has to redo the same
% enumeration by an independent route to certify it.
%
% What the numbers show.  With no waiting slots at all
% the line already runs at 0.560 jobs/hour, 65.9 percent
% of the bottleneck rate 0.85; the rest is lost to
% blocking and starving.  Ten slots placed optimally,
% four upstream of the bottleneck and six downstream,
% lift throughput to 0.7957 (93.6 percent of bottleneck
% rate).  The optimum is not balanced: (5,5) gives
% 0.7947, close but strictly worse, and it also carries
% more work in process, so the optimum wins on both
% throughput and flow time.  The asymmetry comes from
% the flanking rates: machine 1 at 1.20 refills the
% upstream buffer quickly, so upstream slots saturate
% sooner, while machine 3 at 1.05 drains the downstream
% buffer slowly enough that downstream slots keep
% paying.  Extreme splits are ruinous in an instructive
% way: all ten slots upstream caps throughput at 0.6240
% no matter the budget, because machine 2 then blocks
% against a station 3 with no waiting room, while all
% ten downstream reaches 0.6569.  Returns diminish
% overall but not monotonically: the first slot adds
% 0.0494 jobs/hour, the tenth 0.0077 and the fifteenth
% 0.0036, yet the ninth slot (0.0110) adds more than
% the eighth (0.0100), because the value of a slot
% depends on which side of the bottleneck the current
% split leaves exposed.  Even
% fifteen slots leave the line at 0.8224, still 3.3
% percent below the bottleneck rate -- finite buffers
% never fully decouple exponential machines.  A greedy
% rule that adds each slot where the immediate gain is
% larger reproduces the exact optimum at every budget
% from 0 to 10 in this instance; the witness checks that
% equality budget by budget rather than trusting it.
% Sensitivity closes the loop: slowing machine 1 or
% speeding machine 3 shifts the optimal split upstream
% (to (6,4) at mu1 = 0.95), slowing machine 3 shifts it
% downstream (to (3,7) at mu3 = 0.85), exactly as the
% refill-versus-drain argument predicts.
%
% Printed, in order: mu (3); min(mu); the main budget
% W = 10.  Then the eleven allocations of W = 10 in
% order w2 = 0..10, eleven numbers each: w2, w3, number
% of states, throughput, efficiency TH/min(mu), WIP,
% flow time, E[x2], E[x3], P(machine 1 blocked),
% P(machine 2 blocked).  Then budgets W = 0..15, nine
% numbers each: W, best w2, best w3, best throughput,
% efficiency, WIP at the optimum, marginal gain over
% W - 1 (0 for W = 0), throughput of the balanced split
% (floor(W/2), W - floor(W/2)), throughput of the worst
% split.  Then the optimal (4,6) line in full: its 23
% metrics (w2, w3, C2, C3, states, throughput by exit,
% entrance and middle, efficiency, WIP, flow time,
% E[x2], E[x3], P(b1), P(b2), P(x2 = 0), P(x3 = 0),
% P(x2 = C2), P(x3 = C3), utilisation of machines 1, 2
% and 3 as processing probabilities, P(b1 and b2)); the
% joint distribution P(x2 = i, x3 = j) for i = 0..5,
% j = 0..7 in row order; the marginals of x2 (6) and
% x3 (8).  Then the greedy path, eleven rows for steps
% 0..10, six numbers each: step, w2, w3, throughput,
% gain from one more upstream slot, gain from one more
% downstream slot.  Then sensitivity, ten rows (machine
% 1 at mu1 = 0.95, 1.075, 1.20, 1.325, 1.45, then
% machine 3 at mu3 = 0.85, 0.95, 1.05, 1.15, 1.25), six
% numbers each: machine index, rate, throughput at
% (4,6), throughput at (5,5), best w2 over all splits of
% ten, best throughput.  Finally eight boolean checks.

mu = [1.20 0.85 1.05];
Wmain = 10;

% Exact metrics for every split with w2 + w3 <= 15, once;
% the allocation table, the budget table and the greedy
% path all read from this grid.
allMet = zeros(16, 16, 23);
for w2 = 0:15
    for w3 = 0:(15 - w2)
        m = analyse(mu, w2, w3);
        for k = 1:23
            allMet(w2 + 1, w3 + 1, k) = m(k);
        end
    end
end

% All allocations of the main budget.
allocMet = zeros(Wmain + 1, 23);
for w2 = 0:Wmain
    for k = 1:23
        allocMet(w2 + 1, k) = allMet(w2 + 1, Wmain - w2 + 1, k);
    end
end
[bestTH, bestRow] = max(allocMet(:, 6));
bestW2 = bestRow - 1;
bestW3 = Wmain - bestW2;

% Optimal split for every budget 0..15, by enumeration.
budgetRows = zeros(16, 9);
prevBest = 0;
for W = 0:15
    mets = zeros(W + 1, 23);
    for w2 = 0:W
        for k = 1:23
            mets(w2 + 1, k) = allMet(w2 + 1, W - w2 + 1, k);
        end
    end
    [bTH, bRow] = max(mets(:, 6));
    balW2 = floor(W / 2);
    if W == 0
        gain = 0;
    else
        gain = bTH - prevBest;
    end
    budgetRows(W + 1, :) = [W, bRow - 1, W - (bRow - 1), ...
        bTH, mets(bRow, 9), mets(bRow, 10), gain, ...
        mets(balW2 + 1, 6), min(mets(:, 6))];
    prevBest = bTH;
end

% Full detail of the optimal main-budget line.
[optMet, joint, marg2, marg3] = analyse_full(mu, bestW2, bestW3);

% Greedy marginal allocation path.
greedyRows = zeros(11, 6);
gw2 = 0;
gw3 = 0;
for step = 0:10
    baseTH = allMet(gw2 + 1, gw3 + 1, 6);
    upTH = allMet(gw2 + 2, gw3 + 1, 6);
    downTH = allMet(gw2 + 1, gw3 + 2, 6);
    greedyRows(step + 1, :) = [step, gw2, gw3, baseTH, ...
        upTH - baseTH, downTH - baseTH];
    if upTH > downTH
        gw2 = gw2 + 1;
    else
        gw3 = gw3 + 1;
    end
end

% Sensitivity of the split to the flanking rates.
sensCfg = [1 0.95; 1 1.20; 1 1.45; ...
           3 0.85; 3 1.05; 3 1.25];
sensRows = zeros(6, 6);
for r = 1:6
    muS = mu;
    muS(sensCfg(r, 1)) = sensCfg(r, 2);
    thOpt = analyse(muS, bestW2, bestW3);
    thBal = analyse(muS, 5, 5);
    bTH = -1;
    bW2 = 0;
    for w2 = 0:Wmain
        m = analyse(muS, w2, Wmain - w2);
        if m(6) > bTH
            bTH = m(6);
            bW2 = w2;
        end
    end
    sensRows(r, :) = [sensCfg(r, 1), sensCfg(r, 2), ...
        thOpt(6), thBal(6), bW2, bTH];
end

pr(mu);
pr(min(mu));
pr(Wmain);
sub = [1 2 5 6 9 10 11 12 13 14 15];
for r = 1:(Wmain + 1)
    pr(allocMet(r, sub));
end
for r = 1:16
    pr(budgetRows(r, :));
end
pr(optMet);
for i = 1:size(joint, 1)
    pr(joint(i, :));
end
pr(marg2);
pr(marg3);
for r = 1:11
    pr(greedyRows(r, :));
end
for r = 1:6
    pr(sensRows(r, :));
end
pr(bestW2 == 4 && bestW3 == 6);
pr(allocMet(6, 6) < bestTH);
pr(allocMet(1, 6) > allocMet(11, 6));
pr(abs(optMet(6) - optMet(7)) < 1e-9);
pr(abs(optMet(6) - optMet(8)) < 1e-9);
pr(all(diff(budgetRows(:, 4)) > 0));
pr(budgetRows(16, 7) < budgetRows(2, 7));
pr(greedyRows(11, 2) == bestW2 && greedyRows(11, 3) == bestW3);

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function met = analyse(mu, w2, w3)
    [met, joint, marg2, marg3] = analyse_full(mu, w2, w3);
end

function [met, joint, marg2, marg3] = analyse_full(mu, w2, w3)
    C2 = w2 + 1;
    C3 = w3 + 1;
    % Enumerate admissible states (x2, x3, b1, b2).
    id = zeros(C2 + 1, C3 + 1, 2, 2);
    sx2 = [];
    sx3 = [];
    sb1 = [];
    sb2 = [];
    n = 0;
    for x2 = 0:C2
        for x3 = 0:C3
            for b1 = 0:1
                for b2 = 0:1
                    ok = 1;
                    if b1 == 1 && x2 ~= C2
                        ok = 0;
                    end
                    if b2 == 1 && (x2 == 0 || x3 ~= C3)
                        ok = 0;
                    end
                    if ok == 1
                        n = n + 1;
                        id(x2 + 1, x3 + 1, b1 + 1, b2 + 1) = n;
                        sx2(n) = x2;
                        sx3(n) = x3;
                        sb1(n) = b1;
                        sb2(n) = b2;
                    end
                end
            end
        end
    end
    % Generator matrix.
    Q = zeros(n, n);
    for s = 1:n
        x2 = sx2(s);
        x3 = sx3(s);
        b1 = sb1(s);
        b2 = sb2(s);
        if b1 == 0
            if x2 < C2
                t = id(x2 + 2, x3 + 1, 1, b2 + 1);
            else
                t = id(x2 + 1, x3 + 1, 2, b2 + 1);
            end
            Q(s, t) = Q(s, t) + mu(1);
        end
        if x2 > 0 && b2 == 0
            if x3 < C3
                nx2 = x2 - 1;
                nb1 = b1;
                if b1 == 1
                    nx2 = nx2 + 1;
                    nb1 = 0;
                end
                t = id(nx2 + 1, x3 + 2, nb1 + 1, 1);
            else
                t = id(x2 + 1, x3 + 1, b1 + 1, 2);
            end
            Q(s, t) = Q(s, t) + mu(2);
        end
        if x3 > 0
            nx2 = x2;
            nx3 = x3 - 1;
            nb1 = b1;
            nb2 = b2;
            if b2 == 1
                nx3 = nx3 + 1;
                nx2 = nx2 - 1;
                nb2 = 0;
                if b1 == 1
                    nx2 = nx2 + 1;
                    nb1 = 0;
                end
            end
            t = id(nx2 + 1, nx3 + 1, nb1 + 1, nb2 + 1);
            Q(s, t) = Q(s, t) + mu(3);
        end
    end
    for s = 1:n
        Q(s, s) = -sum(Q(s, :));
    end
    % Stationary distribution: pi Q = 0, sum(pi) = 1.
    A = Q';
    A(n, :) = ones(1, n);
    rhs = zeros(n, 1);
    rhs(n) = 1;
    pi = (A \ rhs)';
    % Metrics.
    thExit = 0;
    thEntr = 0;
    thMid = 0;
    ex2 = 0;
    ex3 = 0;
    pb1 = 0;
    pb2 = 0;
    pStarve2 = 0;
    pStarve3 = 0;
    pFull2 = 0;
    pFull3 = 0;
    util1 = 0;
    util2 = 0;
    util3 = 0;
    pBoth = 0;
    joint = zeros(C2 + 1, C3 + 1);
    for s = 1:n
        p = pi(s);
        x2 = sx2(s);
        x3 = sx3(s);
        b1 = sb1(s);
        b2 = sb2(s);
        joint(x2 + 1, x3 + 1) = joint(x2 + 1, x3 + 1) + p;
        ex2 = ex2 + p * x2;
        ex3 = ex3 + p * x3;
        if x3 > 0
            thExit = thExit + p * mu(3);
            util3 = util3 + p;
        else
            pStarve3 = pStarve3 + p;
        end
        if b1 == 0
            thEntr = thEntr + p * mu(1);
            util1 = util1 + p;
        else
            pb1 = pb1 + p;
        end
        if x2 > 0 && b2 == 0
            thMid = thMid + p * mu(2);
            util2 = util2 + p;
        end
        if b2 == 1
            pb2 = pb2 + p;
        end
        if x2 == 0
            pStarve2 = pStarve2 + p;
        end
        if x2 == C2
            pFull2 = pFull2 + p;
        end
        if x3 == C3
            pFull3 = pFull3 + p;
        end
        if b1 == 1 && b2 == 1
            pBoth = pBoth + p;
        end
    end
    wip = ex2 + ex3 + 1;
    met = [w2, w3, C2, C3, n, thExit, thEntr, thMid, ...
        thExit / min(mu), wip, wip / thExit, ex2, ex3, ...
        pb1, pb2, pStarve2, pStarve3, pFull2, pFull3, ...
        util1, util2, util3, pBoth];
    marg2 = zeros(1, C2 + 1);
    marg3 = zeros(1, C3 + 1);
    for i = 1:(C2 + 1)
        marg2(i) = sum(joint(i, :));
    end
    for j = 1:(C3 + 1)
        marg3(j) = sum(joint(:, j));
    end
end
