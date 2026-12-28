% Cyclic hoist scheduling on an electroplating
% line: in what order should the single hoist
% make its moves, and how long is the shortest
% repeating cycle, when every part must soak in
% each tank for at least a(i) and at most b(i)
% minutes?  Exact optimum over all move
% sequences, three lower bounds, the naive
% sequence and a local search that gets trapped
% above the optimum, and sensitivity to tighter
% soak windows, longer minimum soaks, and a
% slower or faster hoist, each point re-solved
% exactly.
%
% Model (1-cyclic schedule, Phillips-Unger).
% Stations 0..6 in a row: 0 is loading, 1..5
% are the tanks, 6 is unloading.  Move i
% (i = 0..5) lifts a part out of station i and
% deposits it in station i+1; the loaded move
% takes d(i+1) minutes.  Between moves the
% empty hoist travels at er minutes per station
% spacing.  One part enters per cycle of length
% T and every tank holds at most one part, so
% the same sequence of the six moves repeats
% every T minutes and throughput is 1/T parts
% per minute.  A part deposited in tank i by
% move i-1 must be lifted out by move i after
% a soak between a(i) and b(i): too short is
% under-plated, too long is burnt.  The decision
% is the cyclic order of the six moves and the
% move start times within the cycle.
%
% Exact solver.  Rotating a sequence gives the
% same cycle, so move 0 is fixed first and the
% other five moves are permuted: 120 sequences.
% For one sequence pi, let g(k) be the gap from
% the start of the k-th move to the start of
% the next (g(6) wraps to the next cycle), so
% T = sum(g).  Each gap is at least the loaded
% move plus the empty travel to the next move's
% station.  The soak in tank i is an arc sum of
% gaps minus d(i): if move i follows move i-1
% in the sequence it is the sum of the gaps
% from move i-1 up to move i, less d(i); if
% move i comes first, the part was deposited
% in the previous cycle and the soak is T
% minus the complementary arc, less d(i).
% Either way the soak is linear in g with 0/1
% coefficients, so the best cycle for this
% sequence is the LP: minimise sum(g) subject
% to a(i) + d(i) <= arc_i(g) <= b(i) + d(i) and
% g >= gmin, solved with linprog.  Most
% sequences are infeasible -- the upper soak
% bounds forbid them at any cycle length --
% and linprog reports that with exit flag -2
% and an empty objective value, which the code
% checks before touching the value.  The exact
% optimum is the best of the 120 LPs.
%
% Lower bounds.  (1) Hoist work: the loaded
% moves plus the least possible empty travel
% in any cyclic order.  (2) Tank bound:
% T >= a(i) + d(i) + d(i+1) for every tank --
% between one pickup from tank i and the next
% deposit into it, the hoist must still make
% moves i and i-1, and the soak itself is at
% least a(i).  (3) Upper-window relaxation:
% drop every b(i) and re-solve all 120 LPs;
% the best relaxed sequence is itself
% infeasible for the true windows, which is
% the point -- the upper bounds are what
% forbid the fastest cycles.
%
% Heuristics.  The naive sequence 0,1,2,3,4,5
% (which is also the least-empty-travel order:
% the hoist never backtracks, it just waits).
% Insertion local search from the naive
% sequence: repeatedly take the best single
% move-and-reinsert neighbour (20 neighbours,
% each evaluated by its exact LP) while any
% neighbour improves.  It stops at a local
% optimum above the exact optimum, certified
% by evaluating every neighbour of the final
% sequence.
%
% Sensitivity, each point re-solved exactly
% over all 120 sequences: every upper bound
% tightened by delta; every minimum soak
% scaled by f; empty-travel rate er swept;
% loaded-move times scaled; and one tank at a
% time given a(i) + 10 or b(i) - 10.  A
% scenario with no feasible sequence prints
% cycle -1 and a zero sequence.
%
% Instance.  Synthetic and seeded, not
% measured: a, the window widths and d are
% the draws of a seeded generator (seed 271;
% a uniform integers 14..34, widths 8..34,
% d 5..9), hard-coded below so the script
% needs no random generator; the witness
% regenerates them from the seed.  The seed
% was selected so that most sequences are
% infeasible, the optimum is unique, the
% naive sequence is far above it, insertion
% local search is trapped above it, and the
% upper-window relaxation bound is nearly
% tight.  A teaching instance, not a
% typical-case estimate.
%
% Blocks printed, in order, one value per
% line, %.10g; moves are numbered 0..5:
%   header: tanks N, moves M, er, a (N),
%     b (N), widths (N), d (M), sum d,
%     sum a, mean width;
%   bounds: hoist-work bound, least empty
%     travel, least-empty sequence (M),
%     tank bound, tank attaining it,
%     upper-window relaxation bound, its
%     sequence (M), that sequence feasible
%     under true windows (0/1), its true
%     cycle (-1 if infeasible), best bound;
%   exact: sequences tried, feasible count,
%     infeasible count, optimal cycle T,
%     optimal sequence (M), optimal count,
%     runner-up cycle, margin, margin %,
%     sequences within 5% and within 10%,
%     median and largest feasible cycle,
%     largest-cycle sequence (M), bound gap
%     of T over best bound %;
%   top five sequences, per rank: cycle,
%     sequence (M);
%   optimal schedule: gaps (M), minimum
%     gaps (M), empty travel per leg (M),
%     idle per leg (M), total empty, total
%     idle, hoist busy, utilisation %,
%     move start times by move (M), by
%     sequence position (M), tank soaks
%     (N), slack above a (N), slack below
%     b (N), soaks tight at a, tight at b,
%     throughput parts/hour, part flow
%     time, mean parts in line (Little);
%   naive sequence: cycle, gap over optimum
%     %, its gaps (M), its soaks (N);
%   local search from naive: iterations,
%     neighbours evaluated, trace of cycle
%     per iteration padded to 8 with -1,
%     final sequence (M), final cycle, gap
%     %, neighbours of final sequence,
%     improving neighbours, best neighbour
%     cycle;
%   upper bounds tightened, per delta in
%     {0,5,10,15,16,17,18,20}: delta,
%     feasible count, cycle (-1 if none),
%     sequence (M, zeros if none);
%   minimum soaks scaled, per f in
%     {1,1.1,1.2,1.3,1.4}: f, feasible
%     count, cycle, sequence (M);
%   empty rate swept, per er in
%     {0.5,1,1.5,2,2.5,3}: er, feasible
%     count, cycle, sequence (M);
%   loaded times scaled, per f in
%     {0.8,0.9,1,1.1,1.2}: f, feasible
%     count, cycle, sequence (M);
%   one tank minimum raised, per tank:
%     tank, feasible count, cycle, sequence
%     (M), increase %;
%   one tank maximum cut, per tank: tank,
%     feasible count, cycle, sequence (M),
%     increase %.

N = 5;
M = 6;
er = 2;
a = [29, 34, 25, 24, 19];
b = [48, 58, 50, 53, 42];
d = [5, 5, 8, 5, 8, 5];
widths = b - a;

fprintf('%.10g\n', N);
fprintf('%.10g\n', M);
fprintf('%.10g\n', er);
pr(a);
pr(b);
pr(widths);
pr(d);
fprintf('%.10g\n', sum(d));
fprintf('%.10g\n', sum(a));
fprintf('%.10g\n', mean(widths));

% --- exact solve of the base instance ----------
[allT, seqs, feas] = solveall(a, b, d, er);
[sortedT, order] = sort(allT);
Tstar = sortedT(1);
optseq = seqs(order(1), :);
runner = sortedT(2);
nOpt = sum(allT <= Tstar + 1e-9);
within5 = sum(allT <= Tstar * 1.05);
within10 = sum(allT <= Tstar * 1.10);
feasT = sort(allT(allT < Inf));
medT = feasT(ceil(length(feasT) / 2));
maxT = feasT(length(feasT));
maxseq = seqs(order(feas), :);

% --- lower bounds ------------------------------
minempty = Inf;
minemptyseq = zeros(1, M);
for r = 1:size(seqs, 1)
    e = emptytravel(seqs(r, :), er);
    if e < minempty
        minempty = e;
        minemptyseq = seqs(r, :);
    end
end
lbHoist = sum(d) + minempty;
tankb = a + d(1:N) + d(2:M);
[lbTank, tankArg] = max(tankb);
[relT, relseqs, relfeas] = ...
    solveall(a, 1e6 * ones(1, N), d, er);
[relSorted, relOrder] = sort(relT);
lbRelax = relSorted(1);
relaxseq = relseqs(relOrder(1), :);
[relaxTrueT, relaxGaps] = seqLP(relaxseq, a, b, d, er);
relaxFeasible = double(relaxTrueT < Inf);
if relaxTrueT == Inf
    relaxTrueT = -1;
end
bestBound = max([lbHoist, lbTank, lbRelax]);

fprintf('%.10g\n', lbHoist);
fprintf('%.10g\n', minempty);
pr(minemptyseq);
fprintf('%.10g\n', lbTank);
fprintf('%.10g\n', tankArg);
fprintf('%.10g\n', lbRelax);
pr(relaxseq);
fprintf('%.10g\n', relaxFeasible);
fprintf('%.10g\n', relaxTrueT);
fprintf('%.10g\n', bestBound);

% --- exact optimum summary ---------------------
fprintf('%.10g\n', size(seqs, 1));
fprintf('%.10g\n', feas);
fprintf('%.10g\n', size(seqs, 1) - feas);
fprintf('%.10g\n', Tstar);
pr(optseq);
fprintf('%.10g\n', nOpt);
fprintf('%.10g\n', runner);
fprintf('%.10g\n', runner - Tstar);
fprintf('%.10g\n', 100 * (runner / Tstar - 1));
fprintf('%.10g\n', within5);
fprintf('%.10g\n', within10);
fprintf('%.10g\n', medT);
fprintf('%.10g\n', maxT);
pr(maxseq);
fprintf('%.10g\n', 100 * (Tstar / bestBound - 1));

% --- top five sequences ------------------------
for rank = 1:5
    fprintf('%.10g\n', sortedT(rank));
    pr(seqs(order(rank), :));
end

% --- optimal schedule --------------------------
[Tchk, gaps] = seqLP(optseq, a, b, d, er);
gmin = mingaps(optseq, d, er);
emptyLegs = gmin - d(optseq + 1);
idleLegs = gaps' - gmin;
busy = sum(d) + sum(emptyLegs);
starts = zeros(1, M);
for k = 2:M
    starts(k) = starts(k - 1) + gaps(k - 1);
end
tmove = zeros(1, M);
for k = 1:M
    tmove(optseq(k) + 1) = starts(k);
end
soaks = zeros(1, N);
for i = 1:N
    soaks(i) = mod(tmove(i + 1) ...
        - (tmove(i) + d(i)), Tstar);
end
pr(gaps');
pr(gmin);
pr(emptyLegs);
pr(idleLegs);
fprintf('%.10g\n', sum(emptyLegs));
fprintf('%.10g\n', sum(idleLegs));
fprintf('%.10g\n', busy);
fprintf('%.10g\n', 100 * busy / Tstar);
pr(tmove);
pr(starts);
pr(soaks);
pr(soaks - a);
pr(b - soaks);
fprintf('%.10g\n', sum(abs(soaks - a) < 1e-6));
fprintf('%.10g\n', sum(abs(b - soaks) < 1e-6));
fprintf('%.10g\n', 60 / Tstar);
flow = sum(d) + sum(soaks);
fprintf('%.10g\n', flow);
fprintf('%.10g\n', flow / Tstar);

% --- naive sequence ----------------------------
naive = 0:5;
[Tnaive, gapsNaive] = seqLP(naive, a, b, d, er);
tnaive = zeros(1, M);
for k = 2:M
    tnaive(k) = tnaive(k - 1) + gapsNaive(k - 1);
end
soaksNaive = zeros(1, N);
for i = 1:N
    soaksNaive(i) = mod(tnaive(i + 1) ...
        - (tnaive(i) + d(i)), Tnaive);
end
fprintf('%.10g\n', Tnaive);
fprintf('%.10g\n', 100 * (Tnaive / Tstar - 1));
pr(gapsNaive');
pr(soaksNaive);

% --- insertion local search from naive ---------
cur = naive;
curT = Tnaive;
trace = curT;
iters = 0;
evals = 0;
while 1
    bestT = curT;
    bestSeq = cur;
    for i = 2:M
        for j = 2:M
            if i ~= j
                cand = insertmove(cur, i, j);
                if sum(cand ~= cur) > 0
                    [candT, cg] = ...
                        seqLP(cand, a, b, d, er);
                    evals = evals + 1;
                    if candT < bestT - 1e-9
                        bestT = candT;
                        bestSeq = cand;
                    end
                end
            end
        end
    end
    if sum(bestSeq ~= cur) == 0
        break;
    end
    cur = bestSeq;
    curT = bestT;
    iters = iters + 1;
    trace = [trace, curT];
end
% Certify the local optimum: every neighbour.
nbrs = 0;
improving = 0;
bestNbr = Inf;
for i = 2:M
    for j = 2:M
        if i ~= j
            cand = insertmove(cur, i, j);
            if sum(cand ~= cur) > 0
                [candT, cg] = seqLP(cand, a, b, d, er);
                nbrs = nbrs + 1;
                if candT < curT - 1e-9
                    improving = improving + 1;
                end
                if candT < bestNbr
                    bestNbr = candT;
                end
            end
        end
    end
end
fprintf('%.10g\n', iters);
fprintf('%.10g\n', evals);
for k = 1:8
    if k <= length(trace)
        fprintf('%.10g\n', trace(k));
    else
        fprintf('%.10g\n', -1);
    end
end
pr(cur);
fprintf('%.10g\n', curT);
fprintf('%.10g\n', 100 * (curT / Tstar - 1));
fprintf('%.10g\n', nbrs);
fprintf('%.10g\n', improving);
fprintf('%.10g\n', bestNbr);

% --- sensitivity sweeps ------------------------
for delta = [0, 5, 10, 15, 16, 17, 18, 20]
    [sT, sSeq, sFeas] = solveall(a, b - delta, d, er);
    fprintf('%.10g\n', delta);
    printscenario(sT, sSeq, sFeas);
end
for f = [1, 1.1, 1.2, 1.3, 1.4]
    [sT, sSeq, sFeas] = solveall(f * a, b, d, er);
    fprintf('%.10g\n', f);
    printscenario(sT, sSeq, sFeas);
end
for e = [0.5, 1, 1.5, 2, 2.5, 3]
    [sT, sSeq, sFeas] = solveall(a, b, d, e);
    fprintf('%.10g\n', e);
    printscenario(sT, sSeq, sFeas);
end
for f = [0.8, 0.9, 1, 1.1, 1.2]
    [sT, sSeq, sFeas] = solveall(a, b, f * d, er);
    fprintf('%.10g\n', f);
    printscenario(sT, sSeq, sFeas);
end
for i = 1:N
    aa = a;
    aa(i) = aa(i) + 10;
    [sT, sSeq, sFeas] = solveall(aa, b, d, er);
    fprintf('%.10g\n', i);
    printscenario(sT, sSeq, sFeas);
    fprintf('%.10g\n', ...
        100 * (min(sT) / Tstar - 1));
end
for i = 1:N
    bb = b;
    bb(i) = bb(i) - 10;
    [sT, sSeq, sFeas] = solveall(a, bb, d, er);
    fprintf('%.10g\n', i);
    printscenario(sT, sSeq, sFeas);
    fprintf('%.10g\n', ...
        100 * (min(sT) / Tstar - 1));
end

function pr(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function printscenario(sT, sSeq, sFeas)
    % Feasible count, best cycle (-1 if none)
    % and its sequence (zeros if none).  The
    % caller prints the scenario parameter
    % before and any increase after.
    fprintf('%.10g\n', sFeas);
    if sFeas == 0
        fprintf('%.10g\n', -1);
        pr(zeros(1, 6));
    else
        [best, idx] = min(sT);
        fprintf('%.10g\n', best);
        pr(sSeq(idx, :));
    end
end

function e = emptytravel(seq, er)
    % Empty travel in one cycle of this order.
    M = length(seq);
    e = 0;
    for k = 1:M
        nxt = seq(mod(k, M) + 1);
        e = e + er * abs((seq(k) + 1) - nxt);
    end
end

function gmin = mingaps(seq, d, er)
    % Least gap after each move in the order:
    % loaded move plus empty travel onwards.
    M = length(seq);
    gmin = zeros(1, M);
    for k = 1:M
        nxt = seq(mod(k, M) + 1);
        gmin(k) = d(seq(k) + 1) ...
            + er * abs((seq(k) + 1) - nxt);
    end
end

function [T, gaps] = seqLP(seq, a, b, d, er)
    % Best cycle for one move sequence: LP in
    % the gaps g between successive move
    % starts.  T = Inf when the soak windows
    % forbid this sequence at any cycle.
    N = length(a);
    M = N + 1;
    pos = zeros(1, M);
    for k = 1:M
        pos(seq(k) + 1) = k;
    end
    A = zeros(2 * N, M);
    bb = zeros(2 * N, 1);
    for i = 1:N
        pin = pos(i);
        pout = pos(i + 1);
        coeff = zeros(1, M);
        if pout > pin
            coeff(pin:pout - 1) = 1;
        else
            coeff = ones(1, M);
            coeff(pout:pin - 1) = 0;
        end
        A(2 * i - 1, :) = coeff;
        bb(2 * i - 1) = b(i) + d(i);
        A(2 * i, :) = -coeff;
        bb(2 * i) = -(a(i) + d(i));
    end
    gmin = mingaps(seq, d, er);
    [g, f, flag] = linprog(ones(M, 1), A, bb, ...
        [], [], gmin', []);
    if flag ~= 1
        T = Inf;
        gaps = zeros(M, 1);
    else
        T = f;
        gaps = g;
    end
end

function [allT, seqs, feas] = solveall(a, b, d, er)
    % Every sequence with move 0 fixed first,
    % each by its gap LP.  allT holds Inf for
    % infeasible sequences, in perms order.
    P = perms(1:5);
    nSeq = size(P, 1);
    seqs = zeros(nSeq, 6);
    allT = zeros(nSeq, 1);
    feas = 0;
    for r = 1:nSeq
        seqs(r, :) = [0, P(r, :)];
        [T, gaps] = seqLP(seqs(r, :), a, b, d, er);
        allT(r) = T;
        if T < Inf
            feas = feas + 1;
        end
    end
end

function cand = insertmove(seq, i, j)
    % Remove the move at position i and
    % reinsert it at position j.
    mv = seq(i);
    rest = seq;
    rest(i) = [];
    cand = [rest(1:j - 1), mv, rest(j:end)];
end
