% Simulated annealing for the travelling salesman
% problem: 16 cities on an integer grid, Euclidean
% distances, city 1 fixed as the depot (every tour
% starts at city 1, so a tour is a permutation of the
% other 15 cities and its length closes back to the
% depot).  The workflow is the standard IE metaheuristic
% comparison: a constructive heuristic (nearest
% neighbour), a deterministic local search (first-
% improvement 2-opt), simulated annealing under several
% cooling schedules, and two lower bounds (minimum
% spanning tree and the degree bound) that certify how
% far any tour can possibly be from optimal.  The exact
% optimum itself is certified independently by the
% witness with Held-Karp dynamic programming over all
% 2^15 subsets; the script deliberately does not claim
% it, it only produces tours and bounds.
%
% Simulated annealing.  A proposal picks two tour
% positions i <= j (never position 1, the depot) and
% reverses the segment between them -- a 2-opt move.
% The length change is evaluated in O(1) from the four
% affected edges: with a = tour(i-1), b = tour(i),
% c = tour(j), d = tour(j+1) (or the depot when j = n),
% delta = D(a,c) + D(b,d) - D(a,b) - D(c,d).  A proposal
% with delta <= 0 is always accepted; an uphill proposal
% is accepted with Metropolis probability exp(-delta/T),
% which is what lets the walk climb out of a 2-opt local
% optimum early, when T is large, and freezes it into a
% deep basin late, when T is small.  Cooling is geometric,
% T <- alpha * T after every proposal, accepted or not.
% The best tour ever visited is kept separately from the
% current tour, because at positive temperature the walk
% may wander away from the best it has seen.
%
% Randomness is a Park-Miller generator
% x <- 48271 x mod 2147483647 written out in the script,
% seeded per run, so every run is deterministic and the
% witness can replay each proposal, acceptance decision
% and temperature exactly.  One uniform draw chooses i,
% one chooses j, and a third is drawn only for an uphill
% proposal (the Metropolis test); i = j proposals are
% counted and skipped, cooling still applies.
%
% What the trace shows.  The identity tour costs
% 124.418.  Nearest neighbour costs 56.247, 12.24
% percent above the Held-Karp optimum 50.113 certified
% by the witness.  First-improvement 2-opt from the
% nearest-neighbour tour reaches the optimum in 4 moves,
% but from the identity tour it stalls at 56.050, 11.85
% percent above optimum: a genuine 2-opt local optimum,
% with zero improving 2-opt neighbours, that deterministic
% descent cannot leave.  The main annealing run (identity
% start, T0 = 1.5, alpha = 0.9993, 15000 proposals)
% escapes that basin and finds the optimum at proposal
% 2187, accepting 45 uphill moves on the way; by proposal
% 1500 its best is already 52.334.  The schedules matter
% more than the seed: a cold run (T0 = 0.15) accepts only
% 1 uphill move and freezes at 55.386, 10.52 percent
% above optimum -- itself a 2-opt local optimum, barely
% better than the one annealing was meant to escape; a
% hot run (T0 = 6, nearest-neighbour start) also reaches
% the optimum, but wastefully: 986 accepted proposals
% and 421 accepted uphill moves against the main run's
% 242 and 45, for the same final tour length; a short run
% (3000 proposals) stops at 52.035, 3.83 percent above
% optimum, and its best tour is not even a 2-opt local
% optimum -- one improving neighbour remains.  A second
% seed at the main schedule finds the optimum again, at
% proposal 1613.  The Metropolis table printed below is
% the mechanism in numbers: at T = 6 a worsening of 1 is
% accepted with probability 0.846, at T = 1.5 with
% 0.513, at T = 0.15 with 0.00127.  The lower bounds are
% honest but loose: the spanning-tree bound 43.614 sits
% 12.97 percent below the optimum and the degree bound
% 48.144 sits 3.93 percent below it, so they certify only
% that no tour beats them, not that the annealing tour
% is optimal -- that certificate is the witness's
% Held-Karp enumeration.
%
% Printed, in order: n; the city coordinates row by
% row; the upper triangle of the distance matrix row by
% row; minimum, maximum and mean off-diagonal distance;
% identity tour and its length; nearest-neighbour tour,
% its length, its edge lengths, and its improvement over
% the identity tour in percent; 2-opt from nearest
% neighbour: tour, length, moves; 2-opt from identity:
% tour, length, moves; improving 2-opt neighbour count
% and best neighbour delta of the identity 2-opt tour;
% spanning-tree bound, degree bound, and the larger of
% the two; the Metropolis table exp(-delta/T) for delta
% in [0.1 0.5 1 2 5] at T in [0.15 1.5 6], row by row;
% the main cooling schedule T0*alpha^k at k = 0, 1000,
% ..., 15000; then five annealing runs (main identity
% start; cold identity start; hot nearest-neighbour
% start; short nearest-neighbour start; main schedule,
% second seed), each: start code (1 identity, 2 nearest
% neighbour), seed, T0, alpha, proposals, start length,
% best tour, best length, final length, accepted count,
% accepted uphill, accepted improving, proposed uphill,
% proposed improving, skipped i = j proposals, rejected
% count, acceptance rate in percent, proposal index at
% which the best tour was found, final temperature,
% improving 2-opt neighbour count of the best tour, best
% neighbour delta of the best tour, best length
% improvement over nearest neighbour in percent, and best
% length improvement over the identity 2-opt local
% optimum in percent; main-run checkpoints at proposals
% [0 1500 3000 6000 9000 12000 15000]: temperature, best
% length so far, current length, each checkpoint in
% order; then 10 flags: nearest neighbour beats identity;
% 2-opt from nearest neighbour is no worse than nearest
% neighbour; 2-opt from identity is no worse than
% identity; identity 2-opt tour has no improving 2-opt
% neighbour; main annealing best is no worse than
% nearest neighbour; main annealing best equals the
% 2-opt-from-nearest-neighbour length; cold run ends
% worse than main run; hot run accepts more uphill moves
% than main run; both lower bounds are below the main
% annealing best; main-run checkpoint best lengths are
% nonincreasing.
coords = [2 3; 5 1; 8 4; 3 7; 7 8; 10 2; 1 9; 6 5;
          9 9; 4 4; 11 6; 0 5; 13 3; 12 10; 4 11;
          14 7];
n = 16;
D = zeros(n, n);
for i = 1:n
    for j = 1:n
        D(i, j) = sqrt((coords(i, 1) - coords(j, 1))^2 ...
            + (coords(i, 2) - coords(j, 2))^2);
    end
end
offd = [];
for i = 1:n
    for j = i + 1:n
        offd = [offd D(i, j)];
    end
end

idTour = 1:n;
idLen = tour_length(idTour, D);
nnTour = nn_tour(D);
nnLen = tour_length(nnTour, D);
nnEdges = zeros(1, n);
for i = 1:n
    nnEdges(i) = D(nnTour(i), nnTour(mod(i, n) + 1));
end

[optNN, movesNN] = two_opt(nnTour, D);
lenNN2 = tour_length(optNN, D);
[optID, movesID] = two_opt(idTour, D);
lenID2 = tour_length(optID, D);
[impID, bestDeltaID] = improving_neighbours(optID, D);

mstBound = mst_length(D);
degBound = degree_bound(D);
bestBound = max(mstBound, degBound);

deltas = [0.1 0.5 1 2 5];
temps = [0.15 1.5 6];
metro = zeros(3, 5);
for a = 1:3
    for b = 1:5
        metro(a, b) = exp(-deltas(b) / temps(a));
    end
end
schedK = 0:1000:15000;
schedT = 1.5 * 0.9993 .^ schedK;

% Five annealing runs: start code, seed, T0, alpha,
% proposals.
runCfg = [1 20261228 1.5 0.9993 15000;
          1 20261228 0.15 0.9993 15000;
          2 20261228 6 0.9993 15000;
          2 99 1.5 0.998 3000;
          1 7 1.5 0.9993 15000];
chkAt = [0 1500 3000 6000 9000 12000 15000];
runBestTour = zeros(5, n);
runStats = zeros(5, 13);
chkT = zeros(1, numel(chkAt));
chkBest = zeros(1, numel(chkAt));
chkCur = zeros(1, numel(chkAt));
for r = 1:5
    if runCfg(r, 1) == 1
        start = idTour;
    else
        start = nnTour;
    end
    if r == 1
        chk = chkAt;
    else
        chk = [];
    end
    [bt, st, cT, cB, cC] = sa_run(start, D, runCfg(r, 2), ...
        runCfg(r, 3), runCfg(r, 4), runCfg(r, 5), chk);
    runBestTour(r, :) = bt;
    runStats(r, :) = st;
    if r == 1
        chkT = cT;
        chkBest = cB;
        chkCur = cC;
    end
end

pr(n);
for i = 1:n
    pr(coords(i, :));
end
for i = 1:n
    for j = i + 1:n
        pr(D(i, j));
    end
end
pr(min(offd));
pr(max(offd));
pr(mean(offd));
pr(idTour);
pr(idLen);
pr(nnTour);
pr(nnLen);
pr(nnEdges);
pr(100 * (idLen - nnLen) / idLen);
pr(optNN);
pr(lenNN2);
pr(movesNN);
pr(optID);
pr(lenID2);
pr(movesID);
pr(impID);
pr(bestDeltaID);
pr(mstBound);
pr(degBound);
pr(bestBound);
for a = 1:3
    pr(metro(a, :));
end
pr(schedT);
for r = 1:5
    pr(runCfg(r, :));
    pr(runStats(r, 1));
    pr(runBestTour(r, :));
    pr(runStats(r, 2:13));
    [impB, bdB] = improving_neighbours( ...
        runBestTour(r, :), D);
    pr(impB);
    pr(bdB);
    pr(100 * (nnLen - runStats(r, 2)) / nnLen);
    pr(100 * (lenID2 - runStats(r, 2)) / lenID2);
end
for c = 1:numel(chkAt)
    pr(chkT(c));
    pr(chkBest(c));
    pr(chkCur(c));
end
pr(nnLen < idLen);
pr(lenNN2 <= nnLen + 1e-9);
pr(lenID2 <= idLen + 1e-9);
pr(impID == 0);
pr(runStats(1, 2) <= nnLen + 1e-9);
pr(abs(runStats(1, 2) - lenNN2) < 1e-9);
pr(runStats(2, 2) > runStats(1, 2));
pr(runStats(3, 5) > runStats(1, 5));
pr(bestBound < runStats(1, 2));
pr(all(diff(chkBest) <= 1e-9));

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function len = tour_length(tour, D)
    n = numel(tour);
    len = 0;
    for i = 1:n
        len = len + D(tour(i), tour(mod(i, n) + 1));
    end
end

function tour = nn_tour(D)
    % Nearest neighbour from the depot, ties to the
    % smallest city index.
    n = size(D, 1);
    tour = zeros(1, n);
    tour(1) = 1;
    used = zeros(1, n);
    used(1) = 1;
    for pos = 2:n
        last = tour(pos - 1);
        bestJ = 0;
        bestD = inf;
        for j = 1:n
            if used(j) == 0 && D(last, j) < bestD
                bestD = D(last, j);
                bestJ = j;
            end
        end
        tour(pos) = bestJ;
        used(bestJ) = 1;
    end
end

function delta = reversal_delta(tour, D, i, j)
    % O(1) length change of reversing tour(i:j).
    n = numel(tour);
    a = tour(i - 1);
    b = tour(i);
    c = tour(j);
    if j < n
        d = tour(j + 1);
    else
        d = tour(1);
    end
    delta = D(a, c) + D(b, d) - D(a, b) - D(c, d);
end

function [tour, moves] = two_opt(tour, D)
    % First-improvement 2-opt, scan i then j ascending,
    % restart the scan after every accepted reversal.
    n = numel(tour);
    moves = 0;
    improved = 1;
    while improved == 1
        improved = 0;
        for i = 2:n - 1
            if improved == 1
                break;
            end
            for j = i + 1:n
                if reversal_delta(tour, D, i, j) < -1e-12
                    tour(i:j) = tour(j:-1:i);
                    moves = moves + 1;
                    improved = 1;
                    break;
                end
            end
        end
    end
end

function [cnt, bestDelta] = improving_neighbours(tour, D)
    n = numel(tour);
    cnt = 0;
    bestDelta = inf;
    for i = 2:n - 1
        for j = i + 1:n
            if j < n
                dCity = tour(j + 1);
            else
                dCity = tour(1);
            end
            delta = D(tour(i - 1), tour(j)) ...
                + D(tour(i), dCity) ...
                - D(tour(i - 1), tour(i)) ...
                - D(tour(j), dCity);
            if delta < bestDelta
                bestDelta = delta;
            end
            if delta < -1e-12
                cnt = cnt + 1;
            end
        end
    end
end

function total = mst_length(D)
    % Prim's algorithm from city 1.
    n = size(D, 1);
    inTree = zeros(1, n);
    inTree(1) = 1;
    total = 0;
    for step = 2:n
        bestD = inf;
        bestJ = 0;
        for i = 1:n
            if inTree(i) == 1
                for j = 1:n
                    if inTree(j) == 0 && D(i, j) < bestD
                        bestD = D(i, j);
                        bestJ = j;
                    end
                end
            end
        end
        inTree(bestJ) = 1;
        total = total + bestD;
    end
end

function bound = degree_bound(D)
    % Half the sum over cities of the two cheapest
    % incident edges: every tour uses two edges at each
    % city, each counted twice.
    n = size(D, 1);
    total = 0;
    for i = 1:n
        row = sort(D(i, :));
        total = total + row(2) + row(3);
    end
    bound = total / 2;
end

function [bestTour, stats, chkT, chkBest, chkCur] = ...
        sa_run(start, D, seed, T0, alpha, iters, chkAt)
    % stats: start length, best length, final length,
    % accepted, accepted uphill, accepted improving,
    % proposed uphill, proposed improving, skipped,
    % rejected, acceptance rate percent, best-found
    % proposal index, final temperature.
    n = numel(start);
    tour = start;
    curLen = tour_length(tour, D);
    startLen = curLen;
    bestTour = tour;
    bestLen = curLen;
    bestIter = 0;
    T = T0;
    state = seed;
    accepted = 0;
    accUp = 0;
    accImp = 0;
    propUp = 0;
    propImp = 0;
    skipped = 0;
    rejected = 0;
    chkT = zeros(1, numel(chkAt));
    chkBest = zeros(1, numel(chkAt));
    chkCur = zeros(1, numel(chkAt));
    for c = 1:numel(chkAt)
        if chkAt(c) == 0
            chkT(c) = T;
            chkBest(c) = bestLen;
            chkCur(c) = curLen;
        end
    end
    for it = 1:iters
        state = mod(48271 * state, 2147483647);
        i = 2 + floor(state / 2147483647 * (n - 1));
        state = mod(48271 * state, 2147483647);
        j = 2 + floor(state / 2147483647 * (n - 1));
        if i > j
            tmp = i;
            i = j;
            j = tmp;
        end
        if i == j
            skipped = skipped + 1;
        else
            if j < n
                dCity = tour(j + 1);
            else
                dCity = tour(1);
            end
            delta = D(tour(i - 1), tour(j)) ...
                + D(tour(i), dCity) ...
                - D(tour(i - 1), tour(i)) ...
                - D(tour(j), dCity);
            if delta > 0
                propUp = propUp + 1;
            elseif delta < 0
                propImp = propImp + 1;
            end
            take = 0;
            if delta <= 0
                take = 1;
            else
                state = mod(48271 * state, 2147483647);
                u = state / 2147483647;
                if u < exp(-delta / T)
                    take = 1;
                end
            end
            if take == 1
                tour(i:j) = tour(j:-1:i);
                curLen = curLen + delta;
                accepted = accepted + 1;
                if delta > 0
                    accUp = accUp + 1;
                elseif delta < 0
                    accImp = accImp + 1;
                end
                if curLen < bestLen - 1e-12
                    bestTour = tour;
                    bestLen = tour_length(tour, D);
                    bestIter = it;
                end
            else
                rejected = rejected + 1;
            end
        end
        T = alpha * T;
        for c = 1:numel(chkAt)
            if chkAt(c) == it
                chkT(c) = T;
                chkBest(c) = bestLen;
                chkCur(c) = curLen;
            end
        end
    end
    stats = [startLen bestLen curLen accepted accUp ...
        accImp propUp propImp skipped rejected ...
        100 * accepted / iters bestIter T];
end
