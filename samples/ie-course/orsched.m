% Operating-room scheduling: which operating
% rooms to open, which surgeries go to which
% room, and in what order, when opening a room
% costs a fixed session fee, patients wait,
% urgent cases have target start times, and
% running past the session end pays overtime.
%
% Model.  n elective surgeries, each with
% duration p(i) minutes, urgency weight w(i),
% a target start time tgt(i) minutes after the
% session start, and possibly a need for an
% equipped room (imaging / robot).  The pool
% is 4 rooms: rooms 1-2 equipped, rooms 3-4
% standard; an equipped-needing case may only
% go to rooms 1-2.  Turnover between two
% consecutive cases in a room is a constant
% turn minutes; the first case starts at 0, so
% a room holding set S in some order has
% makespan sum p + turn*(|S|-1) whatever the
% order, and the start time of the last case
% of an ordered prefix depends only on the
% prefix set, not its internal order.  Cost of
% one room: fixed opening fee fx, plus
% cw * sum w(i) * start(i) (weighted waiting),
% plus ct per minute a case starts after its
% target (tardiness), plus ot per minute of
% makespan beyond the session length L
% (overtime).  The decision is the partition
% of cases into at most Kmax = 4 rooms (at
% most 2 equipped, at most 2 standard) and
% the sequence inside each room, minimising
% total cost.  Solved exactly in two DP
% layers: dp(mask, last), the cheapest
% sequencing cost (waiting + tardiness) of
% set mask ending with case last -- the start
% of last is determined by mask, so the
% recurrence needs no time state -- then a
% partition DP over masks with layers
% (rooms opened, equipped rooms opened),
% peeling off the room that holds the
% lowest-numbered uncovered case.
%
% Heuristics, all list scheduling into the
% eligible room that becomes free earliest
% (an empty room is free at 0, so they tend
% to open rooms the optimum keeps shut; ties
% to the lowest room number):
%   FCFS:    order by target start;
%   LPT:     order by duration descending,
%            then resequence each room by WSPT
%            (p/w ascending);
%   urgency: order by weight descending,
%            then target start;
%   SPT:     order by duration ascending.
% List order is the room sequence except
% where resequencing is stated.
%
% Instance, constructed for this workflow
% (synthetic, seeded, not measured): n = 10
% cases, Park-Miller draws (48271 mod
% 2147483647), seed 20261244, four draws per
% case in the order duration (45 to 210
% minutes in 15-minute steps), weight (1 to
% 5), target start (0 to 300 in 30-minute
% steps), equipped need (probability 0.35).
% Base economics: turn = 20, cw = 0.5 per
% weighted waiting minute, ct = 3 per
% tardy minute, fx = 1600 per opened room,
% ot = 10 per overtime minute, L = 480.
% Out of scope: duration uncertainty and
% emergency insertions, surgeon and anaes-
% thetist availability, sequence-dependent
% setup by specialty, recovery beds; every
% number is the deterministic elective list.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: n, Kmax, equipped pool, turn, cw,
%     ct, fx, ot, L, seed;
%   per case: p, w, tgt, equipped need;
%   base optimum: rooms opened, equipped
%     rooms opened, total cost, fixed total,
%     waiting+tardiness total, overtime cost,
%     overtime minutes, weighted waiting
%     minutes, tardiness minutes, then per
%     room: equipped flag, size, case indices
%     in sequence order, makespan, overtime
%     minutes, room cost;
%   four heuristics (FCFS, LPT+WSPT, urgency,
%     SPT), each: total cost, gap percent over
%     the optimum, rooms opened, then per
%     opened room in room-number order: size,
%     case indices in sequence order,
%     makespan, room cost;
%   sensitivity sweeps, each row: parameter
%     value, optimal total, rooms opened,
%     equipped rooms opened -- K cap in
%     [1 2 3 4], then overtime, waiting/
%     tardiness weight and fixed-fee
%     multipliers each in [0.25 0.5 1 2 4],
%     then session length L in
%     [360 420 480 540];
%   break-evens: first fixed fee on the grid
%     400 : 100 : 3200 at which the optimum
%     opens fewer than 4 rooms, with total
%     and rooms there and one grid step
%     below; then first overtime rate on
%     0 : 2 : 40 at which the optimum opens
%     4 rooms, likewise.

n = 10;
Kmax = 4;
Emax = 2;
turn = 20;
cw = 0.5;
ct = 3;
fx = 1600;
ot = 10;
L = 480;
seed = 20261244;

fprintf('%.10g\n', n);
fprintf('%.10g\n', Kmax);
fprintf('%.10g\n', Emax);
fprintf('%.10g\n', turn);
fprintf('%.10g\n', cw);
fprintf('%.10g\n', ct);
fprintf('%.10g\n', fx);
fprintf('%.10g\n', ot);
fprintf('%.10g\n', L);
fprintf('%.10g\n', seed);

% --- seeded synthetic instance -----------------
state = seed;
p = zeros(1, n);
w = zeros(1, n);
tgt = zeros(1, n);
eq = zeros(1, n);
for i = 1:n
    state = mod(48271 * state, 2147483647);
    p(i) = 45 + 15 * floor(12 * state / 2147483647);
    state = mod(48271 * state, 2147483647);
    w(i) = 1 + floor(5 * state / 2147483647);
    state = mod(48271 * state, 2147483647);
    tgt(i) = 30 * floor(11 * state / 2147483647);
    state = mod(48271 * state, 2147483647);
    if state / 2147483647 < 0.35
        eq(i) = 1;
    end
    fprintf('%.10g\n', p(i));
    fprintf('%.10g\n', w(i));
    fprintf('%.10g\n', tgt(i));
    fprintf('%.10g\n', eq(i));
end

% --- subset aggregates -------------------------
nmask = 2^n;
masks = (0:nmask - 1)';
Psub = zeros(nmask, 1);
pop = zeros(nmask, 1);
need = zeros(nmask, 1);
for i = 1:n
    idx = find(bitand(masks, 2^(i - 1)) > 0);
    Psub(idx) = Psub(idx) + p(i);
    pop(idx) = pop(idx) + 1;
    if eq(i) == 1
        need(idx) = 1;
    end
end
makespan = Psub + turn * max(pop - 1, 0);
makespan(1) = 0;

% (mask, room set) pairs for the partition DP:
% room set a submask of mask holding mask's
% lowest-numbered case, so each partition is
% generated once per room ordering class
masks = (0:nmask - 1)';
lbmask = zeros(nmask, 1);
for i = 1:n
    idx = find(bitand(masks, 2^(i - 1)) > 0 ...
        & lbmask == 0);
    lbmask(idx) = 2^(i - 1);
end
pm = [];
ps = [];
for S = 1:nmask - 1
    idx = find(bitand(masks, S) == S ...
        & bitand(lbmask, S) > 0);
    pm = [pm; masks(idx)];
    ps = [ps; S * ones(length(idx), 1)];
end
prem = pm - ps;
needps = need(ps + 1);

% --- sequencing DP: dp(mask, last) -------------
dp = 1e100 * ones(nmask, n);
for i = 1:n
    dp(2^(i - 1) + 1, i) = 0;
end
for kk = 2:n
    for last = 1:n
        idx = find(bitand(masks, 2^(last - 1)) > 0 ...
            & pop == kk);
        prev = idx - 2^(last - 1);
        start = Psub(idx) - p(last) ...
            + turn * (kk - 1);
        cc = cw * w(last) * start ...
            + ct * max(start - tgt(last), 0);
        dp(idx, last) = cc + min(dp(prev, :), [], 2);
    end
end
seqcost = min(dp, [], 2);
seqcost(1) = 0;

% --- base optimum ------------------------------
subcost = room_costs(seqcost, makespan, 1, fx, ot, L);
best = partition_dp(subcost, nmask, pm, prem, ps, needps);
pick = pick_layer(best, nmask, Kmax);
opt_total = pick(1);
opt_k = pick(2);
opt_e = pick(3);

% reconstruct the room sets by peeling one
% room at a time off the partition DP table
or_eq = zeros(1, opt_k);
or_seq = zeros(opt_k, n);
or_size = zeros(1, opt_k);
rem = nmask - 1;
kk = opt_k;
ee = opt_e;
room = 0;
while kk > 0
    lb = 1;
    while bitand(rem, lb) == 0
        lb = lb * 2;
    end
    cur = best(rem + 1, kk * 3 + ee + 1);
    found = 0;
    sub = rem;
    while sub > 0 && found == 0
        if bitand(sub, lb) > 0
            % try equipped room first if needed
            for trial = 1:2
                if trial == 1
                    eprev = ee - 1;
                    eqflag = 1;
                else
                    eprev = ee;
                    eqflag = 0;
                end
                ok = 1;
                if eprev < 0
                    ok = 0;
                end
                if eqflag == 0 && need(sub + 1) == 1
                    ok = 0;
                end
                if eqflag == 0 && kk - ee < 1
                    ok = 0;
                end
                if ok == 1 && found == 0
                    val = subcost(sub + 1) ...
                        + best(rem - sub + 1, ...
                        (kk - 1) * 3 + eprev + 1);
                    if abs(val - cur) < 1e-6
                        found = sub;
                        found_eq = eqflag;
                        found_eprev = eprev;
                    end
                end
            end
        end
        sub = bitand(sub - 1, rem);
    end
    room = room + 1;
    or_eq(room) = found_eq;
    seq = seq_order(found, dp, p, w, tgt, cw, ct, ...
        turn, pop, Psub, n);
    or_size(room) = length(seq);
    or_seq(room, 1:length(seq)) = seq;
    rem = rem - found;
    kk = kk - 1;
    ee = found_eprev;
end

% aggregate and print the base optimum
tot_fixed = opt_k * fx;
tot_seq = 0;
tot_otcost = 0;
tot_otmin = 0;
tot_wwait = 0;
tot_tard = 0;
or_ms = zeros(1, opt_k);
or_otmin = zeros(1, opt_k);
or_cost = zeros(1, opt_k);
for r = 1:opt_k
    seq = or_seq(r, 1:or_size(r));
    ev = eval_seq(seq, p, w, tgt, turn, cw, ct, ...
        fx, ot, L);
    or_cost(r) = ev(1);
    or_ms(r) = ev(2);
    or_otmin(r) = ev(3);
    tot_seq = tot_seq + cw * ev(4) + ct * ev(5);
    tot_otcost = tot_otcost + ot * ev(3);
    tot_otmin = tot_otmin + ev(3);
    tot_wwait = tot_wwait + ev(4);
    tot_tard = tot_tard + ev(5);
end
fprintf('%.10g\n', opt_k);
fprintf('%.10g\n', opt_e);
fprintf('%.10g\n', opt_total);
fprintf('%.10g\n', tot_fixed);
fprintf('%.10g\n', tot_seq);
fprintf('%.10g\n', tot_otcost);
fprintf('%.10g\n', tot_otmin);
fprintf('%.10g\n', tot_wwait);
fprintf('%.10g\n', tot_tard);
for r = 1:opt_k
    fprintf('%.10g\n', or_eq(r));
    fprintf('%.10g\n', or_size(r));
    for j = 1:or_size(r)
        fprintf('%.10g\n', or_seq(r, j));
    end
    fprintf('%.10g\n', or_ms(r));
    fprintf('%.10g\n', or_otmin(r));
    fprintf('%.10g\n', or_cost(r));
end

% --- heuristics --------------------------------
idxv = 1:n;
ord_fcfs = sort3(tgt, idxv, zeros(1, n));
ord_lpt = sort3(-p, idxv, zeros(1, n));
ord_urg = sort3(-w, tgt, idxv);
ord_spt = sort3(p, idxv, zeros(1, n));
run_heuristic(ord_fcfs, 0, p, w, tgt, eq, turn, ...
    cw, ct, fx, ot, L, opt_total, n);
run_heuristic(ord_lpt, 1, p, w, tgt, eq, turn, ...
    cw, ct, fx, ot, L, opt_total, n);
run_heuristic(ord_urg, 0, p, w, tgt, eq, turn, ...
    cw, ct, fx, ot, L, opt_total, n);
run_heuristic(ord_spt, 0, p, w, tgt, eq, turn, ...
    cw, ct, fx, ot, L, opt_total, n);

% --- sensitivity sweeps ------------------------
for Kcap = 1:4
    pk = pick_layer(best, nmask, Kcap);
    fprintf('%.10g\n', Kcap);
    fprintf('%.10g\n', pk(1));
    fprintf('%.10g\n', pk(2));
    fprintf('%.10g\n', pk(3));
end
for mult = [0.25 0.5 1 2 4]
    sweep_row(mult, room_costs(seqcost, makespan, ...
        1, fx, ot * mult, L), nmask, Kmax, pm, ...
        prem, ps, needps);
end
for mult = [0.25 0.5 1 2 4]
    sweep_row(mult, room_costs(seqcost, makespan, ...
        mult, fx, ot, L), nmask, Kmax, pm, ...
        prem, ps, needps);
end
for mult = [0.25 0.5 1 2 4]
    sweep_row(mult, room_costs(seqcost, makespan, ...
        1, fx * mult, ot, L), nmask, Kmax, pm, ...
        prem, ps, needps);
end
for Lv = [360 420 480 540]
    sweep_row(Lv, room_costs(seqcost, makespan, ...
        1, fx, ot, Lv), nmask, Kmax, pm, ...
        prem, ps, needps);
end

% --- break-evens -------------------------------
prev = [0 0 0];
done = 0;
for fxv = 400:100:3200
    if done == 0
        b = partition_dp(room_costs(seqcost, ...
            makespan, 1, fxv, ot, L), nmask, pm, ...
            prem, ps, needps);
        pk = pick_layer(b, nmask, Kmax);
        if pk(2) < 4
            fprintf('%.10g\n', fxv);
            fprintf('%.10g\n', pk(1));
            fprintf('%.10g\n', pk(2));
            fprintf('%.10g\n', prev(1));
            fprintf('%.10g\n', prev(2));
            fprintf('%.10g\n', prev(3));
            done = 1;
        end
        prev = [fxv pk(1) pk(2)];
    end
end
prev = [0 0 0];
done = 0;
for otv = 0:2:40
    if done == 0
        b = partition_dp(room_costs(seqcost, ...
            makespan, 1, fx, otv, L), nmask, pm, ...
            prem, ps, needps);
        pk = pick_layer(b, nmask, Kmax);
        if pk(2) == 4
            fprintf('%.10g\n', otv);
            fprintf('%.10g\n', pk(1));
            fprintf('%.10g\n', pk(2));
            fprintf('%.10g\n', prev(1));
            fprintf('%.10g\n', prev(2));
            fprintf('%.10g\n', prev(3));
            done = 1;
        end
        prev = [otv pk(1) pk(2)];
    end
end

function subcost = room_costs(seqcost, makespan, ...
        cwm, fxv, otv, Lv)
    % cost of one room holding each subset:
    % sequencing (scaled) + opening fee +
    % overtime past the session length
    subcost = cwm * seqcost + fxv ...
        + otv * max(makespan - Lv, 0);
    subcost(1) = 0;
end

function best = partition_dp(subcost, nmask, ...
        pm, prem, ps, needps)
    % best(mask+1, k*3+e+1): cheapest cost to
    % cover mask with k rooms of which e are
    % equipped (pool: 2 equipped, 2 standard).
    % Recurrence over the precomputed (mask,
    % room set) pairs: the room holding mask's
    % lowest-numbered case is peeled off, the
    % rest is a smaller mask in the previous
    % layer; accumarray takes the min over all
    % room sets for each mask at once.
    subps = subcost(ps + 1);
    best = 1e100 * ones(nmask, 15);
    best(1, 1) = 0;
    for k = 0:3
        for e = 0:min(2, k)
            layer = k * 3 + e + 1;
            cand = subps + best(prem + 1, layer);
            if k - e < 2
                c2 = cand;
                c2(needps == 1) = 1e100;
                l2 = (k + 1) * 3 + e + 1;
                best(:, l2) = min(best(:, l2), ...
                    accumarray(pm + 1, c2, ...
                    [nmask 1], @min, 1e100));
            end
            if e < 2
                l2 = (k + 1) * 3 + e + 2;
                best(:, l2) = min(best(:, l2), ...
                    accumarray(pm + 1, cand, ...
                    [nmask 1], @min, 1e100));
            end
        end
    end
end

function pk = pick_layer(best, nmask, Kcap)
    % [total, rooms, equipped] of the cheapest
    % layer covering all cases with at most
    % Kcap rooms; ties to fewer rooms, then
    % fewer equipped rooms
    pk = [1e100 0 0];
    for k = 0:Kcap
        for e = 0:min(2, k)
            if k - e <= 2
                val = best(nmask, k * 3 + e + 1);
                if val < pk(1) - 1e-9
                    pk = [val k e];
                end
            end
        end
    end
end

function seq = seq_order(mask, dp, p, w, tgt, ...
        cw, ct, turn, pop, Psub, n)
    % one optimal sequence for a room set, by
    % peeling the last case off the sequencing
    % DP table
    seq = [];
    cur = mask;
    while cur > 0
        % the last case must attain the minimum
        % of dp(cur, :), not merely be consistent
        % with its own dp value
        bestval = min(dp(cur + 1, :));
        for last = 1:n
            if bitand(cur, 2^(last - 1)) > 0 ...
                    && abs(dp(cur + 1, last) ...
                    - bestval) < 1e-6
                seq = [last seq];
                cur = cur - 2^(last - 1);
                break;
            end
        end
    end
end

function ev = eval_seq(seq, p, w, tgt, turn, ...
        cw, ct, fx, ot, L)
    % [room cost, makespan, overtime minutes,
    % weighted waiting minutes, tardiness
    % minutes] of one room sequence
    start = 0;
    wwait = 0;
    tard = 0;
    for j = 1:length(seq)
        i = seq(j);
        wwait = wwait + w(i) * start;
        tard = tard + max(start - tgt(i), 0);
        start = start + p(i) + turn;
    end
    ms = start - turn;
    otmin = max(ms - L, 0);
    cost = fx + cw * wwait + ct * tard + ot * otmin;
    ev = [cost ms otmin wwait tard];
end

function ord = sort3(a, b, c)
    % indices sorting rows (a, b, c) ascending,
    % insertion sort (n is small, ties exact)
    n = length(a);
    ord = 1:n;
    for i = 2:n
        key = ord(i);
        j = i - 1;
        while j >= 1 && comes_before(key, ord(j), ...
                a, b, c)
            ord(j + 1) = ord(j);
            j = j - 1;
        end
        ord(j + 1) = key;
    end
end

function tf = comes_before(x, y, a, b, c)
    tf = 0;
    if a(x) < a(y)
        tf = 1;
    elseif a(x) == a(y) && b(x) < b(y)
        tf = 1;
    elseif a(x) == a(y) && b(x) == b(y) ...
            && c(x) < c(y)
        tf = 1;
    end
end

function run_heuristic(order, resequence, p, w, ...
        tgt, eq, turn, cw, ct, fx, ot, L, ...
        opt_total, n)
    % list scheduling into the eligible room
    % free earliest (rooms 1-2 equipped, 3-4
    % standard); prints total, gap percent,
    % rooms opened, then each opened room
    seqs = zeros(4, n);
    counts = zeros(1, 4);
    avail = zeros(1, 4);
    for t = 1:n
        i = order(t);
        if eq(i) == 1
            rooms = [1 2];
        else
            rooms = [1 2 3 4];
        end
        pick = rooms(1);
        for r = 2:length(rooms)
            if avail(rooms(r)) < avail(pick)
                pick = rooms(r);
            end
        end
        counts(pick) = counts(pick) + 1;
        seqs(pick, counts(pick)) = i;
        avail(pick) = avail(pick) + p(i) + turn;
    end
    if resequence == 1
        for r = 1:4
            if counts(r) > 1
                seq = seqs(r, 1:counts(r));
                ratio = p(seq) ./ w(seq);
                ord = sort3(ratio, seq, ...
                    zeros(1, counts(r)));
                seqs(r, 1:counts(r)) = seq(ord);
            end
        end
    end
    total = 0;
    opened = 0;
    for r = 1:4
        if counts(r) > 0
            opened = opened + 1;
            ev = eval_seq(seqs(r, 1:counts(r)), ...
                p, w, tgt, turn, cw, ct, fx, ot, L);
            total = total + ev(1);
        end
    end
    fprintf('%.10g\n', total);
    fprintf('%.10g\n', 100 * (total / opt_total - 1));
    fprintf('%.10g\n', opened);
    for r = 1:4
        if counts(r) > 0
            seq = seqs(r, 1:counts(r));
            ev = eval_seq(seq, p, w, tgt, turn, ...
                cw, ct, fx, ot, L);
            fprintf('%.10g\n', counts(r));
            for j = 1:counts(r)
                fprintf('%.10g\n', seq(j));
            end
            fprintf('%.10g\n', ev(2));
            fprintf('%.10g\n', ev(1));
        end
    end
end

function sweep_row(param, subcost, nmask, Kmax, ...
        pm, prem, ps, needps)
    b = partition_dp(subcost, nmask, pm, prem, ...
        ps, needps);
    pk = pick_layer(b, nmask, Kmax);
    fprintf('%.10g\n', param);
    fprintf('%.10g\n', pk(1));
    fprintf('%.10g\n', pk(2));
    fprintf('%.10g\n', pk(3));
end
