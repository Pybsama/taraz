% Cross-dock strip-door assignment: assign
% eight inbound trailers to five strip doors
% feeding four fixed stack (outbound) doors,
% solved exactly by subset dynamic programming
% over trailers -- how many doors should open,
% what do capacity and the reefer restriction
% cost, and how far are the classical door
% heuristics from optimal?
%
% Model.  Inbound trailer a carries flow
% flow(a,b) pallets for outbound destination
% b, whose stack door is fixed.  Trailer a is
% assigned whole to one strip door d (no
% splitting a trailer across doors).  Pallets
% travel across the dock from strip door d to
% stack door b, Manhattan distance
% W + |xin(d) - xout(b)| metres, W the dock
% width, at one cost unit per pallet-metre, so
% assigning a to d costs
%   c(a,d) = sum_b flow(a,b)
%            * (W + |xin(d) - xout(b)|).
% Opening strip door d at all costs a fixed F
% (crew, forklift, door equipment for the
% shift), however many trailers use it.  Door
% d can handle at most cap(d) pallets in the
% shift.  Trailers 3 and 7 are refrigerated
% and may use only doors with a reefer plug
% (doors 2 and 4).  Choose an assignment of
% minimum total cost
%   sum_a c(a, door(a)) + F * (doors opened)
% subject to the capacity and reefer limits.
% This is a generalised assignment problem
% with fixed charges; the outbound side is
% fixed, so all of the choice is which strip
% doors open and which trailers they take.
%
% Exact method.  Subset DP over trailers,
% door by door: dp(mask) is the cheapest cost
% of serving exactly the trailer set mask with
% the doors processed so far.  For the next
% door every submask of the unserved trailers
% is tried as that door's load (empty allowed:
% the door stays shut), feasible when its
% volume fits the capacity and no reefer
% trailer sits at a plugless door; its price
% is the summed c(a,d) over the submask plus
% F if nonempty.  Stored choices reconstruct
% an optimal assignment.  A second DP carries
% the number of opened doors as a state and
% gives travel(k), the cheapest travel cost
% using exactly k nonempty doors, for every
% k; the optimum at any opening charge is
% then min over k of travel(k) + F*k, a lower
% envelope of lines in F, so the F sweep and
% the break-even charge are exact without
% re-solving.  Banning a door, scaling every
% capacity, dropping the reefer restriction
% and dropping capacity are the same DP with
% one input changed.
%
% Heuristics.  H1 greedy incremental:
% trailers in decreasing volume (ties by
% smaller index), each to the feasible door
% of least incremental cost c(a,d) plus F if
% that opens the door.  H2 centroid: trailers
% in index order, each to the feasible door
% whose position xin(d) is nearest the
% trailer's flow-weighted outbound centroid
% sum_b flow(a,b)*xout(b)/vol(a) (ties by
% smaller door), opening charge ignored.
% H3 local search from H1: repeatedly take
% the best improving single-trailer move or
% pairwise door swap (feasibility kept) until
% none improves.  Every heuristic is priced
% at the true cost, opening included, and
% its gap to the exact optimum is printed.
%
% Sweeps and inverse design.  travel(k) gives
% the exact break-even opening charge between
% the base door count and one more door:
% Fstar = travel(k) - travel(k+1); below it
% the extra door pays, above it it does not.
% Each door is banned in turn at the base F
% to price its worth, capacities are scaled
% by 0.8 to 1.25, and the reefer restriction
% and the capacity limits are each dropped
% to price what they cost.  Out of scope:
% trailer arrival and departure times and
% door scheduling over the shift, splitting
% a trailer across doors, choosing the stack
% doors as well (the joint strip/stack door
% assignment), forklift congestion inside the
% dock, and pallet staging space; every
% number is this deterministic instance only.
%
% Instance, constructed for this workflow
% (synthetic, seeded, not measured; the seed
% was fixed after checking that the three
% heuristics separate on it and that one door
% fills exactly at the optimum, so gaps here
% are illustrative, not typical-case
% estimates): nt = 8 trailers, nd = 5 strip
% doors at xin = 0 20 40 60 80, no = 4 stack
% doors at xout = 10 35 60 85, dock width
% W = 40.  Flows are seeded: one draw per
% (a,b) in row order, flow 0 with probability
% 0.30 else uniform on 4..16 pallets; a
% trailer under 15 pallets in total gets 12
% extra pallets to destination mod(a-1,no)+1.
% Capacities are then seeded uniform on
% 72..102 pallets, one draw per door.  Draws
% are Park-Miller (48271 mod 2147483647)
% written out in the script, seed 20261994,
% so the instance does not depend on the host
% rand.  Base opening charge F = 200 (same
% units as 200 pallet-metres).  Reefer
% trailers are 3 and 7; reefer doors 2 and 4.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: nt, nd, no, F, seed, W;
%   xin per strip door; xout per stack door;
%   per trailer: volume, reefer flag, flow to
%     each destination, outbound centroid;
%   per strip door: capacity, reefer plug;
%   total volume, total capacity;
%   cost matrix c(a,d), trailer by trailer;
%   optimum: total, travel, opening, doors
%     opened, assignment per trailer, load
%     per door;
%   per heuristic H1, H2, H3: total, travel,
%     opening, doors opened, gap percent over
%     optimum, assignment per trailer, load
%     per door;
%   per k = 1..nd: k, travel(k) (-1 if k
%     nonempty doors are infeasible), total
%     at base F (-1 likewise);
%   F sweep rows F in [0 50 100 150 160 200
%     300 400]: F, optimal total, smallest
%     and largest optimal door count;
%   break-even: Fstar, travel(k), travel(k+1)
%     for k the base door count, then optimal
%     total and smallest/largest optimal door
%     count at Fstar-1, Fstar, Fstar+1;
%   per door banned at base F: door, optimal
%     total without it (-1 if infeasible),
%     increase over optimum, increase percent;
%   capacity scale rows s in [0.8 0.9 1 1.1
%     1.25]: s, optimal total, doors opened
%     in the DP optimum, travel;
%   restriction values: optimal total with
%     the reefer restriction dropped, saving
%     vs optimum; optimal total with capacity
%     dropped, saving vs optimum.

nt = 8;
nd = 5;
no = 4;
F = 200;
seed = 20261994;
W = 40;

fprintf('%.10g\n', nt);
fprintf('%.10g\n', nd);
fprintf('%.10g\n', no);
fprintf('%.10g\n', F);
fprintf('%.10g\n', seed);
fprintf('%.10g\n', W);

xin = [0 20 40 60 80];
xout = [10 35 60 85];
for d = 1:nd
    fprintf('%.10g\n', xin(d));
end
for b = 1:no
    fprintf('%.10g\n', xout(b));
end

reeferT = zeros(1, nt);
reeferT(3) = 1;
reeferT(7) = 1;
reeferD = zeros(1, nd);
reeferD(2) = 1;
reeferD(4) = 1;

% --- seeded synthetic instance -----------------
state = seed;
flow = zeros(nt, no);
for a = 1:nt
    for b = 1:no
        state = mod(48271 * state, 2147483647);
        u = state / 2147483647;
        if u >= 0.30
            flow(a, b) = 4 + floor(13 * (u - 0.30) / 0.70);
        end
    end
    rowsum = 0;
    for b = 1:no
        rowsum = rowsum + flow(a, b);
    end
    if rowsum < 15
        b0 = mod(a - 1, no) + 1;
        flow(a, b0) = flow(a, b0) + 12;
    end
end
capv = zeros(1, nd);
for d = 1:nd
    state = mod(48271 * state, 2147483647);
    u = state / 2147483647;
    capv(d) = 72 + floor(31 * u);
end

vol = zeros(1, nt);
cent = zeros(1, nt);
for a = 1:nt
    s = 0;
    sx = 0;
    for b = 1:no
        s = s + flow(a, b);
        sx = sx + flow(a, b) * xout(b);
    end
    vol(a) = s;
    cent(a) = sx / s;
    fprintf('%.10g\n', vol(a));
    fprintf('%.10g\n', reeferT(a));
    for b = 1:no
        fprintf('%.10g\n', flow(a, b));
    end
    fprintf('%.10g\n', cent(a));
end
totvol = 0;
totcap = 0;
for d = 1:nd
    fprintf('%.10g\n', capv(d));
    fprintf('%.10g\n', reeferD(d));
    totcap = totcap + capv(d);
end
for a = 1:nt
    totvol = totvol + vol(a);
end
fprintf('%.10g\n', totvol);
fprintf('%.10g\n', totcap);

% Assignment costs c(a,d).
c = zeros(nt, nd);
for a = 1:nt
    for d = 1:nd
        s = 0;
        for b = 1:no
            s = s + flow(a, b) * (W + abs(xin(d) - xout(b)));
        end
        c(a, d) = s;
        fprintf('%.10g\n', c(a, d));
    end
end

% Subset tables shared by every DP solve:
% subvol(mask+1), subcost(d, mask+1), and
% subbad(d, mask+1) = 1 when the subset puts
% a reefer trailer at a plugless door.
nmask = 2^nt;
subvol = zeros(1, nmask);
subcost = zeros(nd, nmask);
subbad = zeros(nd, nmask);
for mask = 0:nmask - 1
    for a = 1:nt
        if bitand(mask, 2^(a - 1)) > 0
            subvol(mask + 1) = subvol(mask + 1) + vol(a);
            for d = 1:nd
                subcost(d, mask + 1) = ...
                    subcost(d, mask + 1) + c(a, d);
                if reeferT(a) == 1 && reeferD(d) == 0
                    subbad(d, mask + 1) = 1;
                end
            end
        end
    end
end

% --- exact optimum at base F -------------------
[optcost, optassign] = crossdock_exact(nt, nd, ...
    subvol, subcost, subbad, capv, F, 0, 1, 1, 1);
[otot, otravel, oused, oload] = price_assign( ...
    nt, nd, c, vol, F, optassign);
fprintf('%.10g\n', otot);
fprintf('%.10g\n', otravel);
fprintf('%.10g\n', F * oused);
fprintf('%.10g\n', oused);
for a = 1:nt
    fprintf('%.10g\n', optassign(a));
end
for d = 1:nd
    fprintf('%.10g\n', oload(d));
end

% --- heuristics --------------------------------
% H1 order: decreasing volume, ties smaller a.
order1 = zeros(1, nt);
taken = zeros(1, nt);
for r = 1:nt
    ba = 0;
    bv = -1;
    for a = 1:nt
        if taken(a) == 0 && vol(a) > bv
            bv = vol(a);
            ba = a;
        end
    end
    taken(ba) = 1;
    order1(r) = ba;
end
h1 = greedy_assign(nt, nd, c, vol, capv, ...
    reeferT, reeferD, F, xin, cent, order1, 1);
order2 = 1:nt;
h2 = greedy_assign(nt, nd, c, vol, capv, ...
    reeferT, reeferD, F, xin, cent, order2, 2);
h3 = local_search(nt, nd, c, vol, capv, ...
    reeferT, reeferD, F, h1);
heur = zeros(3, nt);
for a = 1:nt
    heur(1, a) = h1(a);
    heur(2, a) = h2(a);
    heur(3, a) = h3(a);
end
for h = 1:3
    asn = zeros(1, nt);
    for a = 1:nt
        asn(a) = heur(h, a);
    end
    [htot, htravel, hused, hload] = price_assign( ...
        nt, nd, c, vol, F, asn);
    fprintf('%.10g\n', htot);
    fprintf('%.10g\n', htravel);
    fprintf('%.10g\n', F * hused);
    fprintf('%.10g\n', hused);
    fprintf('%.10g\n', 100 * (htot - otot) / otot);
    for a = 1:nt
        fprintf('%.10g\n', asn(a));
    end
    for d = 1:nd
        fprintf('%.10g\n', hload(d));
    end
end

% --- travel(k) and the F envelope --------------
travelk = travel_by_k(nt, nd, subvol, subcost, ...
    subbad, capv);
for k = 1:nd
    fprintf('%.10g\n', k);
    if travelk(k) > 1e90
        fprintf('%.10g\n', -1);
        fprintf('%.10g\n', -1);
    else
        fprintf('%.10g\n', travelk(k));
        fprintf('%.10g\n', travelk(k) + F * k);
    end
end

fsweep = [0 50 100 150 160 200 300 400];
for i = 1:8
    [ftot, fkmin, fkmax] = envelope(nd, travelk, ...
        fsweep(i));
    fprintf('%.10g\n', fsweep(i));
    fprintf('%.10g\n', ftot);
    fprintf('%.10g\n', fkmin);
    fprintf('%.10g\n', fkmax);
end

% Break-even between the base door count and
% one more door.
kbase = oused;
fstar = travelk(kbase) - travelk(kbase + 1);
fprintf('%.10g\n', fstar);
fprintf('%.10g\n', travelk(kbase));
fprintf('%.10g\n', travelk(kbase + 1));
for df = -1:1
    [ftot, fkmin, fkmax] = envelope(nd, travelk, ...
        fstar + df);
    fprintf('%.10g\n', ftot);
    fprintf('%.10g\n', fkmin);
    fprintf('%.10g\n', fkmax);
end

% --- door worth: ban each door -----------------
for d = 1:nd
    [bcost, basn] = crossdock_exact(nt, nd, ...
        subvol, subcost, subbad, capv, F, d, 1, 1, 1);
    fprintf('%.10g\n', d);
    if bcost > 1e90
        fprintf('%.10g\n', -1);
        fprintf('%.10g\n', -1);
        fprintf('%.10g\n', -1);
    else
        fprintf('%.10g\n', bcost);
        fprintf('%.10g\n', bcost - otot);
        fprintf('%.10g\n', 100 * (bcost - otot) / otot);
    end
end

% --- capacity scaling --------------------------
scales = [0.8 0.9 1 1.1 1.25];
for i = 1:5
    if scales(i) == 1
        scost = otot;
        sused = oused;
        stravel = otravel;
    else
        [scost, sasn] = crossdock_exact(nt, nd, ...
            subvol, subcost, subbad, capv, F, 0, ...
            scales(i), 1, 1);
        [stmp, stravel, sused, sload] = ...
            price_assign(nt, nd, c, vol, F, sasn);
    end
    fprintf('%.10g\n', scales(i));
    fprintf('%.10g\n', scost);
    fprintf('%.10g\n', sused);
    fprintf('%.10g\n', stravel);
end

% --- restriction values ------------------------
[nrcost, nrasn] = crossdock_exact(nt, nd, ...
    subvol, subcost, subbad, capv, F, 0, 1, 0, 1);
fprintf('%.10g\n', nrcost);
fprintf('%.10g\n', otot - nrcost);
[nccost, ncasn] = crossdock_exact(nt, nd, ...
    subvol, subcost, subbad, capv, F, 0, 1, 1, 0);
fprintf('%.10g\n', nccost);
fprintf('%.10g\n', otot - nccost);

function [cost, assign] = crossdock_exact(nt, nd, ...
        subvol, subcost, subbad, capv, F, banned, ...
        capscale, useReefer, useCap)
    % Subset DP door by door.  banned = 0 for
    % none, else a door kept shut.  capscale
    % multiplies every capacity; useReefer = 0
    % drops the reefer restriction; useCap = 0
    % drops capacity.  cost is 1e100 and assign
    % all zero when infeasible.
    nmask = 2^nt;
    full = nmask - 1;
    subok = zeros(nd, nmask);
    for d = 1:nd
        for mask = 0:full
            ok = 1;
            if d == banned && mask > 0
                ok = 0;
            end
            if useCap == 1 && ...
                    subvol(mask + 1) > capscale * capv(d)
                ok = 0;
            end
            if useReefer == 1 && subbad(d, mask + 1) == 1
                ok = 0;
            end
            subok(d, mask + 1) = ok;
        end
    end
    dp = 1e100 * ones(1, nmask);
    dp(1) = 0;
    choice = zeros(nmask, nd);
    for d = 1:nd
        ndp = dp;
        for mask = 0:full
            if dp(mask + 1) < 1e90
                rem = full - mask;
                sub = rem;
                while sub > 0
                    if subok(d, sub + 1) == 1
                        val = dp(mask + 1) + ...
                            subcost(d, sub + 1) + F;
                        nm = mask + sub;
                        if val < ndp(nm + 1)
                            ndp(nm + 1) = val;
                            choice(nm + 1, d) = sub;
                        end
                    end
                    sub = bitand(sub - 1, rem);
                end
            end
        end
        dp = ndp;
    end
    cost = dp(full + 1);
    assign = zeros(1, nt);
    if cost < 1e90
        mask = full;
        for d = nd:-1:1
            sub = choice(mask + 1, d);
            for a = 1:nt
                if bitand(sub, 2^(a - 1)) > 0
                    assign(a) = d;
                end
            end
            mask = mask - sub;
        end
    end
end

function travelk = travel_by_k(nt, nd, subvol, ...
        subcost, subbad, capv)
    % travelk(k): cheapest travel cost serving
    % every trailer with exactly k nonempty
    % doors, capacity and reefer limits on,
    % opening charge excluded; 1e100 when
    % infeasible.  DP state dp(mask+1, k+1)
    % after the doors processed so far.
    nmask = 2^nt;
    full = nmask - 1;
    subok = zeros(nd, nmask);
    for d = 1:nd
        for mask = 0:full
            ok = 1;
            if subvol(mask + 1) > capv(d)
                ok = 0;
            end
            if subbad(d, mask + 1) == 1
                ok = 0;
            end
            subok(d, mask + 1) = ok;
        end
    end
    dp = 1e100 * ones(nmask, nd + 1);
    dp(1, 1) = 0;
    for d = 1:nd
        ndp = dp;
        for mask = 0:full
            rem = full - mask;
            for k = 0:nd - 1
                if dp(mask + 1, k + 1) < 1e90
                    sub = rem;
                    while sub > 0
                        if subok(d, sub + 1) == 1
                            val = dp(mask + 1, k + 1) + ...
                                subcost(d, sub + 1);
                            nm = mask + sub;
                            if val < ndp(nm + 1, k + 2)
                                ndp(nm + 1, k + 2) = val;
                            end
                        end
                        sub = bitand(sub - 1, rem);
                    end
                end
            end
        end
        dp = ndp;
    end
    travelk = zeros(1, nd);
    for k = 1:nd
        travelk(k) = dp(full + 1, k + 1);
    end
end

function [tot, kmin, kmax] = envelope(nd, travelk, Fv)
    % Optimum at opening charge Fv from
    % travel(k): tot = min_k travel(k) + Fv*k,
    % with the smallest and largest k attaining
    % it (exact ties included).
    tot = 1e100;
    for k = 1:nd
        if travelk(k) < 1e90
            val = travelk(k) + Fv * k;
            if val < tot
                tot = val;
            end
        end
    end
    kmin = 0;
    kmax = 0;
    for k = 1:nd
        if travelk(k) < 1e90 && ...
                travelk(k) + Fv * k == tot
            if kmin == 0
                kmin = k;
            end
            kmax = k;
        end
    end
end

function [tot, travel, used, load] = price_assign( ...
        nt, nd, c, vol, F, assign)
    travel = 0;
    load = zeros(1, nd);
    seen = zeros(1, nd);
    for a = 1:nt
        d = assign(a);
        travel = travel + c(a, d);
        load(d) = load(d) + vol(a);
        seen(d) = 1;
    end
    used = 0;
    for d = 1:nd
        used = used + seen(d);
    end
    tot = travel + F * used;
end

function assign = greedy_assign(nt, nd, c, vol, ...
        capv, reeferT, reeferD, F, xin, cent, ...
        order, mode)
    % mode 1: least incremental cost including
    % F for opening.  mode 2: door position
    % nearest the trailer centroid.  Ties by
    % smaller door; capacity and reefer limits
    % respected; assign(a) = 0 if a trailer
    % fits nowhere.
    assign = zeros(1, nt);
    load = zeros(1, nd);
    used = zeros(1, nd);
    for r = 1:nt
        a = order(r);
        bd = 0;
        bkey = 1e100;
        for d = 1:nd
            ok = 1;
            if reeferT(a) == 1 && reeferD(d) == 0
                ok = 0;
            end
            if load(d) + vol(a) > capv(d)
                ok = 0;
            end
            if ok == 1
                if mode == 1
                    key = c(a, d) + F * (used(d) == 0);
                else
                    key = abs(xin(d) - cent(a));
                end
                if key < bkey
                    bkey = key;
                    bd = d;
                end
            end
        end
        assign(a) = bd;
        if bd > 0
            load(bd) = load(bd) + vol(a);
            used(bd) = 1;
        end
    end
end

function ok = feas_assign(nt, nd, vol, capv, ...
        reeferT, reeferD, assign)
    ok = 1;
    load = zeros(1, nd);
    for a = 1:nt
        d = assign(a);
        if d < 1 || d > nd
            ok = 0;
        else
            if reeferT(a) == 1 && reeferD(d) == 0
                ok = 0;
            end
            load(d) = load(d) + vol(a);
        end
    end
    for d = 1:nd
        if load(d) > capv(d)
            ok = 0;
        end
    end
end

function assign = local_search(nt, nd, c, vol, ...
        capv, reeferT, reeferD, F, start)
    % Best-improvement single moves and swaps
    % until no feasible neighbour is cheaper.
    % Neighbours are scanned moves first (a
    % ascending, then d ascending), then swaps
    % (a < b ascending); strict improvement
    % only, so the scan order breaks ties.
    assign = start;
    [cur, t1, u1, l1] = price_assign(nt, nd, c, ...
        vol, F, assign);
    improved = 1;
    while improved == 1
        improved = 0;
        best = cur;
        bestasn = assign;
        for a = 1:nt
            for d = 1:nd
                if d ~= assign(a)
                    cand = assign;
                    cand(a) = d;
                    if feas_assign(nt, nd, vol, capv, ...
                            reeferT, reeferD, cand) == 1
                        [val, t2, u2, l2] = ...
                            price_assign(nt, nd, c, ...
                            vol, F, cand);
                        if val < best
                            best = val;
                            bestasn = cand;
                        end
                    end
                end
            end
        end
        for a = 1:nt
            for b = a + 1:nt
                if assign(a) ~= assign(b)
                    cand = assign;
                    tmp = cand(a);
                    cand(a) = cand(b);
                    cand(b) = tmp;
                    if feas_assign(nt, nd, vol, capv, ...
                            reeferT, reeferD, cand) == 1
                        [val, t2, u2, l2] = ...
                            price_assign(nt, nd, c, ...
                            vol, F, cand);
                        if val < best
                            best = val;
                            bestasn = cand;
                        end
                    end
                end
            end
        end
        if best < cur
            assign = bestasn;
            cur = best;
            improved = 1;
        end
    end
end
