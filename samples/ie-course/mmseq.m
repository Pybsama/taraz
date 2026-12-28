% Mixed-model assembly-line sequencing: production
% levelling (heijunka) by Toyota goal chasing.
% linebalance.m already assigns tasks to stations and
% kanban.m sizes pull cards, but neither asks in what
% ORDER the models of a mixed-model line should run.
% Here one cycle must build dem(i) units of model i,
% i = 1..3, in some sequence of length T = sum(dem),
% and model i consumes usage(j,i) units of part j,
% j = 1..3.  Levelling wants part consumption to
% track its constant-rate ideal: if tot(j) is the
% total use of part j in the cycle and r(j) = tot(j)/T
% its ideal rate per position, and X(j,k) the actual
% cumulative use after the first k units, the
% deviation of a sequence is
%   D = sum over k=1..T, j=1..3 of (X(j,k) - k*r(j))^2.
% D = 0 would be perfect levelling; it is generally
% unattainable because units are indivisible.
%
% Instance, constructed for this workflow (synthetic,
% not measured from a real line): dem = [6 3 2], so
% T = 11 and there are 11!/(6! 3! 2!) = 4620 distinct
% sequences, and
%   usage = [2 1 0; 0 1 2; 1 0 1]
% (rows are parts, columns are models).  Model 1 is
% part-1 heavy, model 3 is part-2 heavy, model 2 sits
% between them on every part.
%
% Policies, in the order printed (ids 1..7).  All ties
% go to the smallest model index, and the exact
% search returns the lexicographically smallest
% optimal sequence.
%   1. Naive batching: all of model 1, then all of
%      model 2, then all of model 3 -- the
%      changeover-minimising habit levelling exists
%      to replace.
%   2. Model levelling: goal chasing applied to the
%      models themselves (usage replaced by the
%      identity), i.e. keep cumulative model counts
%      near k*dem(i)/T, ignoring parts.
%   3. Toyota goal chasing on parts: at each position
%      k, among models still owed, pick the one
%      minimising the one-step deviation
%      sum_j (k*r(j) - (X(j,k-1) + usage(j,i)))^2.
%      This is myopic: it never looks past position k.
%   4. Goal chasing + steepest pairwise-swap descent:
%      repeatedly make the single exchange of two
%      positions (counts preserved) with the smallest
%      resulting D, until no exchange improves.
%   5. Model levelling + the same swap descent.
%   6. Batching + the same swap descent.
%   7. Exact optimum by dynamic programming over the
%      count state (a,b,c) = units of each model
%      already sequenced: the stage cost of appending
%      a model depends only on the state, so the DP
%      over (dem(1)+1)(dem(2)+1)(dem(3)+1) states is
%      exact, and it also counts the optimal
%      sequences.  (The witness re-derives the optimum
%      by enumerating all 4620 sequences instead.)
%
% Three further questions are answered.  The demand-
% mix block keeps T = 11 and the same usage matrix
% but walks the mix from model-1 heavy to model-3
% heavy, [8 2 1] to [2 4 5], plus the off-path mix
% [4 3 4]: exact optimum, goal chasing, model
% levelling and batching at each mix.  The scale
% block repeats the main mix s = 1..4 times
% (dem = s*[6 3 2], T = 11..44) and asks how each
% policy's deviation grows with the horizon: a
% levelled sequence repeats its pattern, a batched
% one does not.  The sensitivity block varies one
% part-usage rate, usage(1,3) = theta (model 3's use
% of part 1, zero in the main instance), over
% theta in [0 0.125 0.25 0.5 1 1.5 2 2.5 3 4], with
% r, the goal-chasing sequence and the exact optimum
% recomputed at each theta; the model-levelling
% sequence itself does not move (it never sees
% usage), only its part deviation does.
%
% Printed values, in order, one per line, %.10g:
%   number of models; number of parts; T; dem (3);
%   usage row by row (9); total use of each part
%   (3); ideal rate r of each part (3); number of
%   distinct sequences; exact optimal D; number of
%   optimal sequences.  Then the goal-chasing trace:
%   for each position k = 1..11, k; chosen model;
%   its one-step goal-chasing score; cumulative D
%   after position k.  Then, for each policy 1..7:
%   id; the 11-model sequence; D; excess over the
%   optimum, absolute; excess in percent of the
%   optimum; largest absolute part deviation
%   max |X(j,k) - k*r(j)|; model-count deviation
%   sum_k sum_i (count(i,k) - k*dem(i)/T)^2; number
%   of improving swaps the policy made (0 except
%   policies 4, 5 and 6).  Then the demand-mix
%   block, 8 mixes: dem (3); exact optimal D; number
%   of optimal sequences; goal-chasing D; its excess
%   in percent; model-levelling D; batching D; the
%   goal-chasing sequence (11); the lexicographically
%   smallest optimal sequence (11).  Then the scale
%   block, s = 1..4: s; T; exact optimal D; number
%   of optimal sequences; goal-chasing D; its excess
%   in percent; model-levelling D; batching D;
%   goal-chasing largest absolute deviation;
%   batching largest absolute deviation; batching D
%   divided by optimal D.  Finally the sensitivity
%   block, 10 values of theta: theta; first model
%   goal chasing picks; goal-chasing D; its excess
%   in percent; model-levelling D; exact optimal D;
%   number of optimal sequences; the goal-chasing
%   sequence (11); the lexicographically smallest
%   optimal sequence (11).

dem = [6 3 2];
usage = [2 1 0; 0 1 2; 1 0 1];
nmod = 3;
npart = 3;
T = sum(dem);
tot = usage * dem';
r = tot / T;
nseq = factorial(T) / (factorial(dem(1)) * ...
    factorial(dem(2)) * factorial(dem(3)));

[optD, optCount, optSeq] = exact_dp(dem, usage);
[gcSeq, gcScore, gcCum] = goal_chasing(dem, usage);
modelSeq = goal_chasing(dem, eye(3));
batchSeq = batch_seq(dem);

fprintf('%.10g\n', nmod);
fprintf('%.10g\n', npart);
fprintf('%.10g\n', T);
for i = 1:3
    fprintf('%.10g\n', dem(i));
end
for j = 1:3
    for i = 1:3
        fprintf('%.10g\n', usage(j, i));
    end
end
for j = 1:3
    fprintf('%.10g\n', tot(j));
end
for j = 1:3
    fprintf('%.10g\n', r(j));
end
fprintf('%.10g\n', nseq);
fprintf('%.10g\n', optD);
fprintf('%.10g\n', optCount);

% Goal-chasing trace.
for k = 1:T
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', gcSeq(k));
    fprintf('%.10g\n', gcScore(k));
    fprintf('%.10g\n', gcCum(k));
end

% The seven policies.
for pid = 1:7
    steps = 0;
    if pid == 1
        seq = batchSeq;
    elseif pid == 2
        seq = modelSeq;
    elseif pid == 3
        seq = gcSeq;
    elseif pid == 4
        [seq, steps] = swap_descent(gcSeq, dem, usage);
    elseif pid == 5
        [seq, steps] = swap_descent(modelSeq, dem, usage);
    elseif pid == 6
        [seq, steps] = swap_descent(batchSeq, dem, usage);
    else
        seq = optSeq;
    end
    [D, maxdev, modeldev] = seq_stats(seq, dem, usage);
    fprintf('%.10g\n', pid);
    for k = 1:T
        fprintf('%.10g\n', seq(k));
    end
    fprintf('%.10g\n', D);
    fprintf('%.10g\n', D - optD);
    fprintf('%.10g\n', 100 * (D - optD) / optD);
    fprintf('%.10g\n', maxdev);
    fprintf('%.10g\n', modeldev);
    fprintf('%.10g\n', steps);
end

% Demand-mix block: T fixed at 11, mix walks from
% model-1 heavy to model-3 heavy, plus [4 3 4].
mixes = [8 2 1; 7 2 2; 6 3 2; 5 3 3; 4 4 3;
         3 4 4; 2 4 5; 4 3 4];
for mi = 1:8
    d2 = zeros(1, 3);
    for i = 1:3
        d2(i) = mixes(mi, i);
    end
    [oD, oCnt, oSeq] = exact_dp(d2, usage);
    gSeq = goal_chasing(d2, usage);
    mSeq = goal_chasing(d2, eye(3));
    bSeq = batch_seq(d2);
    [gD, gMax, gMod] = seq_stats(gSeq, d2, usage);
    [mD, mMax, mMod] = seq_stats(mSeq, d2, usage);
    [bD, bMax, bMod] = seq_stats(bSeq, d2, usage);
    for i = 1:3
        fprintf('%.10g\n', d2(i));
    end
    fprintf('%.10g\n', oD);
    fprintf('%.10g\n', oCnt);
    fprintf('%.10g\n', gD);
    fprintf('%.10g\n', 100 * (gD - oD) / oD);
    fprintf('%.10g\n', mD);
    fprintf('%.10g\n', bD);
    for k = 1:11
        fprintf('%.10g\n', gSeq(k));
    end
    for k = 1:11
        fprintf('%.10g\n', oSeq(k));
    end
end

% Scale block: repeat the main mix s times.
for s = 1:4
    d2 = s * dem;
    T2 = sum(d2);
    [oD, oCnt, oSeq] = exact_dp(d2, usage);
    gSeq = goal_chasing(d2, usage);
    mSeq = goal_chasing(d2, eye(3));
    bSeq = batch_seq(d2);
    [gD, gMax, gMod] = seq_stats(gSeq, d2, usage);
    [mD, mMax, mMod] = seq_stats(mSeq, d2, usage);
    [bD, bMax, bMod] = seq_stats(bSeq, d2, usage);
    fprintf('%.10g\n', s);
    fprintf('%.10g\n', T2);
    fprintf('%.10g\n', oD);
    fprintf('%.10g\n', oCnt);
    fprintf('%.10g\n', gD);
    fprintf('%.10g\n', 100 * (gD - oD) / oD);
    fprintf('%.10g\n', mD);
    fprintf('%.10g\n', bD);
    fprintf('%.10g\n', gMax);
    fprintf('%.10g\n', bMax);
    fprintf('%.10g\n', bD / oD);
end

% Sensitivity block: usage(1,3) = theta.
thetas = [0 0.125 0.25 0.5 1 1.5 2 2.5 3 4];
for ti = 1:10
    theta = thetas(ti);
    U2 = usage;
    U2(1, 3) = theta;
    [oD, oCnt, oSeq] = exact_dp(dem, U2);
    gSeq = goal_chasing(dem, U2);
    [gD, gMax, gMod] = seq_stats(gSeq, dem, U2);
    [mD, mMax, mMod] = seq_stats(modelSeq, dem, U2);
    fprintf('%.10g\n', theta);
    fprintf('%.10g\n', gSeq(1));
    fprintf('%.10g\n', gD);
    fprintf('%.10g\n', 100 * (gD - oD) / oD);
    fprintf('%.10g\n', mD);
    fprintf('%.10g\n', oD);
    fprintf('%.10g\n', oCnt);
    for k = 1:T
        fprintf('%.10g\n', gSeq(k));
    end
    for k = 1:T
        fprintf('%.10g\n', oSeq(k));
    end
end

function seq = batch_seq(dem)
    % All of model 1, then model 2, then model 3.
    T = sum(dem);
    seq = zeros(1, T);
    k = 0;
    for i = 1:3
        for t = 1:dem(i)
            k = k + 1;
            seq(k) = i;
        end
    end
end

function [seq, score, cum] = goal_chasing(dem, U)
    % Toyota goal chasing: at each position pick the
    % owed model whose addition leaves cumulative part
    % use closest (squared) to the constant-rate
    % ideal for that position; ties to the smallest
    % model index.  score(k) is the winning one-step
    % deviation and cum(k) the cumulative deviation
    % D through position k.  Called with U = eye(3)
    % this is model levelling.
    T = sum(dem);
    tot = U * dem';
    r = tot / T;
    seq = zeros(1, T);
    score = zeros(1, T);
    cum = zeros(1, T);
    owed = dem;
    X = zeros(3, 1);
    run = 0;
    for k = 1:T
        best_i = 0;
        best_v = -1;
        for i = 1:3
            if owed(i) > 0
                v = 0;
                for j = 1:3
                    e = k * r(j) - (X(j) + U(j, i));
                    v = v + e * e;
                end
                if best_v < 0 || v < best_v - 1e-9
                    best_v = v;
                    best_i = i;
                end
            end
        end
        seq(k) = best_i;
        score(k) = best_v;
        run = run + best_v;
        cum(k) = run;
        owed(best_i) = owed(best_i) - 1;
        for j = 1:3
            X(j) = X(j) + U(j, best_i);
        end
    end
end

function [D, maxdev, modeldev] = seq_stats(seq, dem, U)
    % Part deviation D, largest absolute part
    % deviation, and model-count deviation of one
    % sequence under demand dem and usage U.
    T = sum(dem);
    tot = U * dem';
    r = tot / T;
    X = zeros(3, 1);
    cnt = zeros(1, 3);
    D = 0;
    maxdev = 0;
    modeldev = 0;
    for k = 1:T
        i = seq(k);
        cnt(i) = cnt(i) + 1;
        for j = 1:3
            X(j) = X(j) + U(j, i);
            e = X(j) - k * r(j);
            D = D + e * e;
            if abs(e) > maxdev
                maxdev = abs(e);
            end
        end
        for m = 1:3
            e = cnt(m) - k * dem(m) / T;
            modeldev = modeldev + e * e;
        end
    end
end

function [seq, steps] = swap_descent(seq, dem, U)
    % Steepest pairwise-swap descent on D: repeatedly
    % make the exchange of two positions (smallest
    % resulting D; ties to the first pair in
    % position-ascending order) until no exchange
    % improves.  The end point is a pairwise local
    % optimum, which need not be the global optimum.
    % An exchange must improve D by more than 1e-9
    % to count, so exact ties never move the sequence.
    T = sum(dem);
    [cur, md, mod] = seq_stats(seq, dem, U);
    steps = 0;
    improved = 1;
    while improved == 1
        improved = 0;
        best_v = cur;
        best_seq = seq;
        for a = 1:T
            for b = (a + 1):T
                if seq(a) ~= seq(b)
                    trial = seq;
                    trial(a) = seq(b);
                    trial(b) = seq(a);
                    [v, md2, mod2] = seq_stats(trial, dem, U);
                    if v < best_v - 1e-9
                        best_v = v;
                        best_seq = trial;
                    end
                end
            end
        end
        if best_v < cur - 1e-9
            seq = best_seq;
            cur = best_v;
            steps = steps + 1;
            improved = 1;
        end
    end
end

function [optD, optCount, optSeq] = exact_dp(dem, U)
    % Exact optimum by dynamic programming over the
    % count state (a,b,c): V(state) is the smallest
    % deviation still to be incurred from that state
    % to the end of the cycle.  States are visited
    % with all counts descending so every successor is
    % already priced.  optCount counts the optimal
    % sequences; reconstruction always takes the
    % smallest model that can still attain V, giving
    % the lexicographically smallest optimum.  Stage
    % costs within 1e-9 count as tied.
    T = sum(dem);
    tot = U * dem';
    r = tot / T;
    n1 = dem(1) + 1;
    n2 = dem(2) + 1;
    n3 = dem(3) + 1;
    V = zeros(1, n1 * n2 * n3);
    C = zeros(1, n1 * n2 * n3);
    C(n1 * n2 * n3) = 1;
    for a = dem(1):-1:0
        for b = dem(2):-1:0
            for c = dem(3):-1:0
                if a + b + c < T
                    k = a + b + c;
                    cnt = [a b c];
                    X = U * cnt';
                    idx = a * n2 * n3 + b * n3 + c + 1;
                    best = -1;
                    ways = 0;
                    for i = 1:3
                        if cnt(i) < dem(i)
                            stage = 0;
                            for j = 1:3
                                e = X(j) + U(j, i) ...
                                    - (k + 1) * r(j);
                                stage = stage + e * e;
                            end
                            nc = cnt;
                            nc(i) = nc(i) + 1;
                            sidx = nc(1) * n2 * n3 ...
                                + nc(2) * n3 + nc(3) + 1;
                            v = stage + V(sidx);
                            if best < 0 || v < best - 1e-9
                                best = v;
                                ways = C(sidx);
                            elseif abs(v - best) <= 1e-9
                                ways = ways + C(sidx);
                            end
                        end
                    end
                    V(idx) = best;
                    C(idx) = ways;
                end
            end
        end
    end
    optD = V(1);
    optCount = C(1);
    optSeq = zeros(1, T);
    cnt = [0 0 0];
    for k = 1:T
        X = U * cnt';
        idx = cnt(1) * n2 * n3 + cnt(2) * n3 + cnt(3) + 1;
        chosen = 0;
        for i = 1:3
            if cnt(i) < dem(i) && chosen == 0
                stage = 0;
                for j = 1:3
                    e = X(j) + U(j, i) - k * r(j);
                    stage = stage + e * e;
                end
                nc = cnt;
                nc(i) = nc(i) + 1;
                sidx = nc(1) * n2 * n3 + nc(2) * n3 ...
                    + nc(3) + 1;
                if abs(stage + V(sidx) - V(idx)) <= 1e-9
                    chosen = i;
                end
            end
        end
        optSeq(k) = chosen;
        cnt(chosen) = cnt(chosen) + 1;
    end
end
