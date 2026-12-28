% Bulk service M/M^B/1 with a threshold
% (N-policy) dispatch rule: a batch oven,
% steriliser, shuttle or burn-in chamber
% that takes up to B jobs at once, cycle
% time independent of the load.  Jobs
% arrive Poisson at rate lam.  When the
% oven is free and q jobs wait, start at
% once if q >= K, loading min(q,B);
% if q < K, sit idle until K have
% accumulated.  Which threshold K, and
% what do the two simple rules lose --
% dispatch immediately (K = 1) and fill
% the oven (K = B)?  The course set had
% polling, batch order picking and
% machine repair, but no bulk-service
% queue: no batch capacity, no dispatch
% threshold, no stability beyond the
% single-server rate.  This is it.
%
% References: Bailey (1954), "On queueing
% processes with bulk service", J. R.
% Statist. Soc. B 16, 80-87; Yadin and
% Naor (1963), "Queueing systems with a
% removable service station", for the
% threshold (N-policy) rule.
%
% Model (synthetic teaching values).
% lam = 2 jobs/hr, cycle Exp(mu),
% mu = 1/hr whatever the load, capacity
% B = 8.  Holding cost h = 1 per job-hour
% in queue (jobs in the oven add the
% constant lam/mu to the mean number in
% system under every K, by Little, so
% they cannot change the ranking), run
% cost c = 5 per cycle.  Cost rate of a
% threshold: h*E[q] + c*(cycles/hr).
% Exact steady state from the truncated
% CTMC on (queue, batch in service) plus
% idle states q < K; truncation Q chosen
% so the boundary mass is negligible in
% every stable case (the witness re-solves
% with a larger Q and simulates the oven
% event by event -- neither assumes this
% script's numbers).
%
% Headline.  A single server at mu = 1
% facing lam = 2 is unstable; the oven
% is not: stability needs only lam < B*mu
% = 8.  Optimal K* = 5, cost rate 4.2098,
% E[q] = 2.2885, mean queue wait 1.1442 hr,
% mean batch 5.205, 0.3843 cycles/hr, oven
% busy 38.4% of the time.  Dispatch
% immediately (K = 1) costs 6.1046, a loss
% of 1.8948 (45.0%): it runs 0.8608
% cycles/hr with mean batch 2.323.  Fill
% the oven (K = 8) costs 4.8418, a loss of
% 0.6320 (15.0%), and waits 1.7959 hr.
% Sharper: K = 1 is not even the waiting
% optimum.  With free cycles (c = 0) E[q]
% is minimised at K = 2 (1.6491 against
% 1.8006 at K = 1): dispatching a lone job
% wastes oven capacity that the next jobs
% then queue behind.  Waiting for company
% can shorten the wait.
%
% Sensitivity and break-evens.  Cost is
% linear in c for each K, so the optimal
% threshold climbs a staircase: K* = 2 at
% c = 0, then 3, 4, 5, 6, 7, 8 at
% c = 0.5027, 2.2807, 4.4540, 7.0563,
% 10.1107, 13.6327.  K = 1 is optimal at
% no run cost at this arrival rate.
% Arrival rate: at c = 5, K* climbs
% 2, 3, 5, 6, 8, 8 as lam goes
% 0.5, 1, 2, 3, 4, 5.  Fill-the-oven
% collapses when arrivals are sparse:
% at lam = 0.5 it costs 3.8126 against
% optimal 1.7703 (K = 2) and the mean
% wait is 7.0002 hr, the light-traffic
% (K-1)/(2*lam) = 7 accumulation wait.
% Dispatch-immediately only wins below
% lam = 0.1987 at c = 5, and below
% lam = 1.3125 even with free cycles.
% Oven size, with capital 0.15 per unit
% capacity per hr: total cost is minimised
% at B = 5 (K* = 5, total 5.1866) over
% B = 3, 4, 5, 6, 8, 12; B <= 2 cannot
% carry lam = 2 at all.
%
% Naive readings fail honestly.  Treating
% the oven as one fast server of rate
% B*mu = 8 predicts mean queue wait
% lam/(8*(8-lam)) = 0.0417 hr, 27 times
% below the true 1.1442: capacity arrives
% in lumps, not as a smooth fast server.
% Assuming every cycle is full predicts
% lam/B = 0.25 cycles/hr under any rule;
% K = 1 actually runs 0.8608, so its run
% cost is 3.44 times the fluid guess.
%
% The honest failure: load-dependent
% cycles.  If each extra job lengthens
% the mean cycle by 10% (rate
% mu/(1+0.1*(b-1))), the forecast breaks:
% at K = 5, E[q] is 2.9784 not 2.2885
% (+30%) and cost 4.8009 not 4.2098
% (+14%).  The policy itself is robust --
% the true optimum only shifts to K = 4
% (4.7949), so keeping K = 5 regrets
% 0.0060 -- but the stability boundary
% moves from lam < 8 to lam < 8/1.7 =
% 4.7059.  At lam = 6 the load-blind
% model promises a steady state; the
% load-dependent oven is unstable, its
% truncated mean queue growing with the
% truncation (45.68 at Q = 60, 103.80 at
% Q = 120) instead of converging, and the
% queue grows about 1.294 jobs/hr forever.
%
% Printed stream, in order: parameters
% (lam, mu, B, h, c, capital rate, delta);
% base rows (K, E[q], Wq, P busy, mean
% batch, P full cycle, cycles/hr, cost,
% loss vs optimal, loss %) for K = 1..8;
% headline (K*, cost*, cost K1, loss,
% loss %, cost K8, loss, loss %, E[q]*,
% Wq*, batch*, cycles*, P busy*, K of
% min E[q], min E[q], Wq K1, Wq K8,
% E[system]*, W system*); run-cost sweep
% (c, K*, cost*, cost K1, cost K8) for
% c in [0 1 2 5 10 20 40]; break-even
% rows (c, K from, K to), six of them;
% arrival break-evens (lam* at c = 0,
% E[q] there, lam* at c = 5, cost there);
% arrival sweep (lam, K*, cost*, cost K1,
% cost K8, E[q]*, Wq*) for lam in
% [.5 1 2 3 4 5]; capacity sweep (B, K*,
% E[q], cycles/hr, operating cost, total
% with capital) for B in [3 4 5 6 8 12];
% anchors and naive readings (M/M/1 E[q]
% at B = 1, lam = .5, its formula,
% fast-server Wq guess, true Wq*, ratio,
% fluid cycles guess, true cycles at K1,
% ratio, light-traffic Wq at lam = .5
% K = 8, its formula, lam max, lam max
% load-dependent); load-dependent rows
% (K, E[q], cycles/hr, cost) K = 1..8;
% load-dependent summary (K*, cost*,
% cost of base K*, regret, forecast E[q],
% actual E[q] at base K*, ratio, forecast
% cost*, actual cost at base K*, unstable
% E[q] Q = 60, E[q] Q = 120, boundary mass
% Q = 120, queue growth rate at lam = 6);
% eight flags.

lam = 2;
mu = 1;
B = 8;
h = 1;
crun = 5;
capRate = 0.15;
delta = 0.1;
fprintf('%.10g\n', lam);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', B);
fprintf('%.10g\n', h);
fprintf('%.10g\n', crun);
fprintf('%.10g\n', capRate);
fprintf('%.10g\n', delta);

% Base rows, K = 1..8.
Eq = zeros(1, 8);
Cyc = zeros(1, 8);
Cost = zeros(1, 8);
rows = zeros(8, 6);
for K = 1:8
    r = bulkSolve(lam, mu, B, K, 70, 0);
    rows(K,:) = r;
    Eq(K) = r(1);
    Cyc(K) = r(5);
    Cost(K) = h * r(1) + crun * r(5);
end
Kstar = 1;
for K = 2:8
    if Cost(K) < Cost(Kstar)
        Kstar = K;
    end
end
Keqmin = 1;
for K = 2:8
    if Eq(K) < Eq(Keqmin)
        Keqmin = K;
    end
end
for K = 1:8
    r = rows(K,:);
    fprintf('%.10g\n', K);
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(1) / lam);
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', r(3));
    fprintf('%.10g\n', r(4));
    fprintf('%.10g\n', r(5));
    fprintf('%.10g\n', Cost(K));
    fprintf('%.10g\n', Cost(K) - Cost(Kstar));
    fprintf('%.10g\n', ...
        100 * (Cost(K) - Cost(Kstar)) ...
        / Cost(Kstar));
end

% Headline.
fprintf('%.10g\n', Kstar);
fprintf('%.10g\n', Cost(Kstar));
fprintf('%.10g\n', Cost(1));
fprintf('%.10g\n', Cost(1) - Cost(Kstar));
fprintf('%.10g\n', 100 * (Cost(1) ...
    - Cost(Kstar)) / Cost(Kstar));
fprintf('%.10g\n', Cost(8));
fprintf('%.10g\n', Cost(8) - Cost(Kstar));
fprintf('%.10g\n', 100 * (Cost(8) ...
    - Cost(Kstar)) / Cost(Kstar));
fprintf('%.10g\n', Eq(Kstar));
fprintf('%.10g\n', Eq(Kstar) / lam);
fprintf('%.10g\n', rows(Kstar,3));
fprintf('%.10g\n', Cyc(Kstar));
fprintf('%.10g\n', rows(Kstar,2));
fprintf('%.10g\n', Keqmin);
fprintf('%.10g\n', Eq(Keqmin));
fprintf('%.10g\n', Eq(1) / lam);
fprintf('%.10g\n', Eq(8) / lam);
fprintf('%.10g\n', Eq(Kstar) + lam / mu);
fprintf('%.10g\n', Eq(Kstar) / lam + 1 / mu);

% Run-cost sweep: cost lines Eq + c*Cyc.
cs = [0 1 2 5 10 20 40];
for j = 1:7
    c = cs(j);
    bk = 1;
    bc = Eq(1) + c * Cyc(1);
    for K = 2:8
        v = Eq(K) + c * Cyc(K);
        if v < bc
            bc = v;
            bk = K;
        end
    end
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', bk);
    fprintf('%.10g\n', bc);
    fprintf('%.10g\n', Eq(1) + c * Cyc(1));
    fprintf('%.10g\n', Eq(8) + c * Cyc(8));
end

% Break-even run costs: lower envelope of
% the eight cost lines.  Candidate
% crossings of every pair, sorted; the
% optimal K on each interval between
% consecutive candidates.
cand = zeros(1, 28);
nc = 0;
for i = 1:8
    for j = i+1:8
        if Cyc(i) ~= Cyc(j)
            cc = (Eq(j) - Eq(i)) ...
                / (Cyc(i) - Cyc(j));
            if cc > 0
                nc = nc + 1;
                cand(nc) = cc;
            end
        end
    end
end
for i = 1:nc
    for j = i+1:nc
        if cand(j) < cand(i)
            tmp = cand(i);
            cand(i) = cand(j);
            cand(j) = tmp;
        end
    end
end
prevK = bestK(Eq, Cyc, 0);
for i = 1:nc
    if i < nc
        sample = (cand(i) + cand(i+1)) / 2;
    else
        sample = cand(i) + 1;
    end
    kNow = bestK(Eq, Cyc, sample);
    if kNow ~= prevK
        fprintf('%.10g\n', cand(i));
        fprintf('%.10g\n', prevK);
        fprintf('%.10g\n', kNow);
        prevK = kNow;
    end
end

% Arrival-rate break-evens for K = 1.
% c = 0: E[q] at K = 1 against K = 2.
lo = 1;
hi = 2;
for it = 1:22
    mid = (lo + hi) / 2;
    r1 = bulkSolve(mid, mu, B, 1, 60, 0);
    r2 = bulkSolve(mid, mu, B, 2, 60, 0);
    if r1(1) < r2(1)
        lo = mid;
    else
        hi = mid;
    end
end
lamStar0 = (lo + hi) / 2;
r1 = bulkSolve(lamStar0, mu, B, 1, 60, 0);
fprintf('%.10g\n', lamStar0);
fprintf('%.10g\n', r1(1));
% c = 5: cost at K = 1 against best K >= 2.
lo = 0.05;
hi = 0.5;
for it = 1:20
    mid = (lo + hi) / 2;
    ra = bulkSolve(mid, mu, B, 1, 40, 0);
    cost1 = ra(1) + crun * ra(5);
    bestOther = 1e18;
    for K = 2:8
        rk = bulkSolve(mid, mu, B, K, 40, 0);
        v = rk(1) + crun * rk(5);
        if v < bestOther
            bestOther = v;
        end
    end
    if cost1 < bestOther
        lo = mid;
    else
        hi = mid;
    end
end
lamStar5 = (lo + hi) / 2;
ra = bulkSolve(lamStar5, mu, B, 1, 40, 0);
fprintf('%.10g\n', lamStar5);
fprintf('%.10g\n', ra(1) + crun * ra(5));

% Arrival sweep at c = 5.
lams = [0.5 1 2 3 4 5];
for j = 1:6
    la = lams(j);
    if la <= 2
        Q = 70;
    elseif la <= 3
        Q = 120;
    elseif la <= 4
        Q = 140;
    else
        Q = 190;
    end
    bk = 1;
    bc = 1e18;
    beq = 0;
    c1 = 0;
    c8 = 0;
    for K = 1:8
        if la == lam
            r = rows(K,:);
        else
            r = bulkSolve(la, mu, B, K, Q, 0);
        end
        v = r(1) + crun * r(5);
        if K == 1
            c1 = v;
        end
        if K == 8
            c8 = v;
        end
        if v < bc
            bc = v;
            bk = K;
            beq = r(1);
        end
    end
    fprintf('%.10g\n', la);
    fprintf('%.10g\n', bk);
    fprintf('%.10g\n', bc);
    fprintf('%.10g\n', c1);
    fprintf('%.10g\n', c8);
    fprintf('%.10g\n', beq);
    fprintf('%.10g\n', beq / la);
end

% Capacity sweep at lam = 2, c = 5, with
% capital charge per unit capacity.
Bs = [3 4 5 6 8 12];
bestB = 0;
bestBtot = 1e18;
for j = 1:6
    Bv = Bs(j);
    bk = 1;
    bc = 1e18;
    beq = 0;
    bcyc = 0;
    for K = 1:Bv
        if Bv == B
            r = rows(K,:);
        else
            r = bulkSolve(lam, mu, Bv, K, ...
                          110, 0);
        end
        v = r(1) + crun * r(5);
        if v < bc
            bc = v;
            bk = K;
            beq = r(1);
            bcyc = r(5);
        end
    end
    tot = bc + capRate * Bv;
    if tot < bestBtot
        bestBtot = tot;
        bestB = Bv;
    end
    fprintf('%.10g\n', Bv);
    fprintf('%.10g\n', bk);
    fprintf('%.10g\n', beq);
    fprintf('%.10g\n', bcyc);
    fprintf('%.10g\n', bc);
    fprintf('%.10g\n', tot);
end

% Anchors and naive readings.
rmm1 = bulkSolve(0.5, mu, 1, 1, 60, 0);
fprintf('%.10g\n', rmm1(1));
fprintf('%.10g\n', 0.5^2 / (1 - 0.5));
naiveWq = lam / (B * mu * (B * mu - lam));
fprintf('%.10g\n', naiveWq);
fprintf('%.10g\n', Eq(Kstar) / lam);
fprintf('%.10g\n', (Eq(Kstar) / lam) ...
    / naiveWq);
fprintf('%.10g\n', lam / B);
fprintf('%.10g\n', Cyc(1));
fprintf('%.10g\n', Cyc(1) / (lam / B));
rlight = bulkSolve(0.5, mu, B, 8, 70, 0);
fprintf('%.10g\n', rlight(1) / 0.5);
fprintf('%.10g\n', (8 - 1) / (2 * 0.5));
fprintf('%.10g\n', B * mu);
fprintf('%.10g\n', B * mu ...
    / (1 + delta * (B - 1)));

% Load-dependent cycles: mean cycle grows
% delta per extra job in the batch.
EqLD = zeros(1, 8);
CostLD = zeros(1, 8);
for K = 1:8
    r = bulkSolve(lam, mu, B, K, 70, delta);
    EqLD(K) = r(1);
    CostLD(K) = r(1) + crun * r(5);
    fprintf('%.10g\n', K);
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(5));
    fprintf('%.10g\n', CostLD(K));
end
KstarLD = 1;
for K = 2:8
    if CostLD(K) < CostLD(KstarLD)
        KstarLD = K;
    end
end
fprintf('%.10g\n', KstarLD);
fprintf('%.10g\n', CostLD(KstarLD));
fprintf('%.10g\n', CostLD(Kstar));
fprintf('%.10g\n', CostLD(Kstar) ...
    - CostLD(KstarLD));
fprintf('%.10g\n', Eq(Kstar));
fprintf('%.10g\n', EqLD(Kstar));
fprintf('%.10g\n', EqLD(Kstar) / Eq(Kstar));
fprintf('%.10g\n', Cost(Kstar));
fprintf('%.10g\n', CostLD(Kstar));
ru60 = bulkSolve(6, mu, B, 8, 60, delta);
ru120 = bulkSolve(6, mu, B, 8, 120, delta);
fprintf('%.10g\n', ru60(1));
fprintf('%.10g\n', ru120(1));
fprintf('%.10g\n', ru120(6));
fprintf('%.10g\n', 6 - B * mu ...
    / (1 + delta * (B - 1)));

% Flags.
fprintf('%.10g\n', Kstar == 5);
fprintf('%.10g\n', Cost(1) > Cost(Kstar));
fprintf('%.10g\n', Keqmin == 2);
fprintf('%.10g\n', bestK(Eq, Cyc, 40) == 8);
fprintf('%.10g\n', lamStar0 > 1 ...
    && lamStar0 < 2);
fprintf('%.10g\n', bestB == 5);
fprintf('%.10g\n', KstarLD == 4);
fprintf('%.10g\n', ru120(1) > 2 * ru60(1));

function bk = bestK(Eq, Cyc, c)
    bk = 1;
    bc = Eq(1) + c * Cyc(1);
    for K = 2:8
        v = Eq(K) + c * Cyc(K);
        if v < bc
            bc = v;
            bk = K;
        end
    end
end

function out = bulkSolve(lam, mu, B, K, ...
                         Q, delta)
    % Steady state of the truncated CTMC.
    % Arrivals at q = Q are blocked by the
    % truncation.  Returns [E[q], P busy,
    % mean batch per cycle, P full cycle,
    % cycles/hr, P(q = Q)].  With delta = 0
    % the batch in the oven cannot affect
    % the queue, so states are idle q < K
    % (index q+1) and busy with q waiting
    % (index K+q+1); mean batch is lam/cycles
    % by throughput conservation and a full
    % cycle starts exactly when a completion
    % finds q >= B (or, at K = B, when the
    % B-th job arrives to an idle oven).
    % With delta > 0 the batch size sets
    % the cycle rate, so states carry it:
    % busy (q, b) at index K + q*B + b.
    if delta == 0
        N = K + Q + 1;
        G = zeros(N, N);
        outRate = zeros(1, N);
        for q = 0:K-1
            i = q + 1;
            if q + 1 >= K
                j = K + 1;
            else
                j = q + 2;
            end
            G(i,j) = G(i,j) + lam;
            outRate(i) = outRate(i) + lam;
        end
        for q = 0:Q
            i = K + q + 1;
            if q < Q
                G(i,i+1) = G(i,i+1) + lam;
                outRate(i) = outRate(i) + lam;
            end
            if q >= K
                j = K + q - min(q, B) + 1;
            else
                j = q + 1;
            end
            G(i,j) = G(i,j) + mu;
            outRate(i) = outRate(i) + mu;
        end
        for i = 1:N
            G(i,i) = G(i,i) - outRate(i);
        end
        A = G';
        A(N,:) = ones(1, N);
        rhs = zeros(N, 1);
        rhs(N) = 1;
        pi = A \ rhs;
        Eq = 0;
        Pbusy = 0;
        fullRate = 0;
        for q = 0:K-1
            Eq = Eq + pi(q + 1) * q;
        end
        for q = 0:Q
            p = pi(K + q + 1);
            Eq = Eq + p * q;
            Pbusy = Pbusy + p;
            if q >= B
                fullRate = fullRate + mu * p;
            end
        end
        if K == B
            fullRate = fullRate ...
                + lam * pi(B);
        end
        cyc = mu * Pbusy;
        out = [Eq, Pbusy, lam / cyc, ...
               fullRate / cyc, cyc, ...
               pi(K + Q + 1)];
        return;
    end
    N = K + (Q + 1) * B;
    G = zeros(N, N);
    outRate = zeros(1, N);
    for q = 0:K-1
        i = q + 1;
        if q + 1 >= K
            nb = min(q + 1, B);
            j = K + (q + 1 - nb) * B + nb;
        else
            j = q + 2;
        end
        G(i,j) = G(i,j) + lam;
        outRate(i) = outRate(i) + lam;
    end
    for q = 0:Q
        for b = 1:B
            i = K + q * B + b;
            if q < Q
                j = K + (q + 1) * B + b;
                G(i,j) = G(i,j) + lam;
                outRate(i) = outRate(i) + lam;
            end
            rate = mu / (1 + delta * (b - 1));
            if q >= K
                nb = min(q, B);
                j = K + (q - nb) * B + nb;
            else
                j = q + 1;
            end
            G(i,j) = G(i,j) + rate;
            outRate(i) = outRate(i) + rate;
        end
    end
    for i = 1:N
        G(i,i) = G(i,i) - outRate(i);
    end
    A = G';
    A(N,:) = ones(1, N);
    rhs = zeros(N, 1);
    rhs(N) = 1;
    pi = A \ rhs;
    Eq = 0;
    Pbusy = 0;
    cyc = 0;
    thr = 0;
    fullRate = 0;
    tail = 0;
    for q = 0:K-1
        Eq = Eq + pi(q + 1) * q;
    end
    for q = 0:Q
        for b = 1:B
            p = pi(K + q * B + b);
            rate = mu / (1 + delta * (b - 1));
            Eq = Eq + p * q;
            Pbusy = Pbusy + p;
            cyc = cyc + p * rate;
            thr = thr + p * rate * b;
            if b == B
                fullRate = fullRate ...
                    + p * rate;
            end
            if q == Q
                tail = tail + p;
            end
        end
    end
    out = [Eq, Pbusy, thr / cyc, ...
           fullRate / cyc, cyc, tail];
end
