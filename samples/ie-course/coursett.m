% Course timetabling (curriculum-based,
% CB-CTT): assign every lecture of 14
% courses to a timeslot and a room over a
% 5-day, 4-period week, minimising the
% weighted soft-penalty sum of the
% ITC2007 CB-CTT model.  Exact optimum by
% mixed-integer programming with
% intlinprog, an LP-relaxation bound, three
% greedy heuristics (naive earliest-fit,
% largest-course-first minimum-delta, and
% DSATUR minimum-delta), best-improvement
% single-lecture-move local search from the
% two minimum-delta starts, and thirteen
% sensitivity scenarios each re-solved
% exactly: rooms removed/added, periods
% and days removed/added, the part-time
% course's available days, one extra
% lecture for every course, and the
% minimum-working-days weight.
%
% Model (ITC2007 CB-CTT hard/soft split,
% with room capacity hard instead of the
% ITC2007 soft capacity penalty).  Course
% c has L(c) lectures, stu(c) students,
% teacher teach(c), belongs to the
% curricula curr(c, :) and should be
% spread over at least mind(c) days.
% Two courses conflict when they share a
% curriculum or a teacher.  Hard: every
% lecture is scheduled; conflicting
% courses never share a slot; a room holds
% at most one lecture per slot; a lecture
% only sits in a room with caps(r) >=
% stu(c); course c never uses a slot with
% unav(c, t) = 1 (teacher unavailability).
% Soft penalties, ITC2007 weights: 1 per
% extra room a course uses beyond its
% first (room stability), 5 per day a
% course falls short of mind(c) working
% days, 2 per isolated lecture, where a
% curriculum lecture is isolated when the
% same curriculum has no lecture in the
% neighbouring periods of that day
% (compactness).  Unlike some CB-CTT
% variants there is no hard one-lecture-
% per-course-per-day rule; spreading is
% the minimum-working-days penalty, as in
% ITC2007.
%
% Exact solver.  Binary x over allowed
% (course, slot, room) triples only --
% triples barred by capacity or
% unavailability get no variable, which
% matters because Taraz intlinprog runs
% HiGHS with presolve off.  Continuous
% auxiliaries: y(c, r) >= x(c, t, r) for
% every t (rooms used), z(c, d) >= the
% lectures of c on day d slot by slot and
% z(c, d) <= their sum (days used),
% s(c) >= mind(c) - sum_d z(c, d)
% (shortfall), iso(q, t) >= occupancy of
% curriculum q at t minus its in-day
% neighbours, and sum_r y(c, r) >= 1.
% Objective w1*sum(y) + w2*sum(s) +
% w3*sum(iso) with w = [1, 5, 2]; the
% printed cost subtracts w1*C, the one
% free room per course, and is recomputed
% combinatorially from the timetable.
% The LP relaxation (same model through
% linprog) bounds the optimum from below.
%
% Heuristics.  All place whole courses
% lecture by lecture and only into hard-
% feasible triples.  H1 naive: courses in
% natural order, each lecture at the
% earliest slot then smallest room that
% fits.  H2: courses by decreasing L,
% ties to larger conflict degree then
% smaller index; each lecture at the
% feasible triple minimising the partial
% soft cost (the same penalty formula on
% the lectures placed so far), ties to
% earliest slot then smallest room.
% H3 DSATUR: the next course is the
% unplaced one whose conflicting placed
% courses already occupy the most distinct
% slots, ties to larger L, larger degree,
% smaller index; placement as in H2.
% H4/H5: local search from H2/H3 --
% repeatedly the single best lecture move
% to another slot/room that keeps hard
% feasibility and strictly lowers the soft
% cost (ties keep the first found in
% course, lecture, slot, room order), until
% no move improves.  Gaps are cost over
% the exact optimum.
%
% Instance.  Synthetic, chosen for this
% workflow, not measured: drawn with a
% seeded generator (seed 7; lectures 2-3,
% students 20-75, 9 teachers, 4 curricula
% with a second membership for about half
% the courses, mind(c) = L(c), 3-6
% unavailable slots per course), then one
% planted feature: course 1 is a part-time
% teacher's course with L = mind = 4 but
% available only on days 1 and 3, so it
% falls at least 2 working days short and
% every timetable pays at least 10.  The
% seed was selected so that this bound is
% the whole optimum (every other penalty
% can be driven to zero), the LP bound
% already equals it, and the greedy rules
% separate widely.  A teaching instance,
% not a typical-case estimate: in
% particular the optimum's cost is
% availability-bound, not room- or
% slot-bound, which the sensitivity sweep
% makes visible.
%
% Sensitivity, each point re-solved
% exactly with the same model.  Changing
% periods or days remaps unavailability by
% (day, period): a course unavailable for
% a whole base day stays unavailable in a
% new period of that day; a new day is
% fully available.  Scenarios: 1 rooms
% [30, 80] (small-medium room removed);
% 2 rooms [30, 50, 50, 80] (one added);
% 3 periods 3; 4 periods 2; 5 periods 5;
% 6 days 4; 7 days 6; 8 days 3; 9 course 1
% available 3 days (days 1-3); 10 course 1
% available 4 days; 11 every course one
% extra lecture, mind raised by 1 capped
% at the number of days; 12 minimum-days
% weight 0; 13 minimum-days weight 1.
% Infeasible scenarios print flag -2,
% cost -1 and components -1.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: C, D, P, T = D*P, R, Q, total
%     lectures, conflict pairs;
%   instance: L (C), stu (C), teach (C),
%     mind (C), caps (R), curr row by row
%     (C*Q), unav row by row (C*T);
%   derived: conflict degrees (C),
%     curriculum sizes (Q), curriculum
%     lectures (Q), courses per teacher
%     (9), lectures by smallest fitting
%     room (R), allowed triples;
%   bounds: LP relaxation bound, working-
%     day shortfall lower bound (days),
%     5 times it, ceiling of the LP bound;
%   optimum: exit flag, cost, components
%     (extra rooms, shortfall days,
%     isolated lectures), lecture slots
%     course by course padded with 0 to
%     max(L) each (C*max(L)), lecture rooms
%     likewise;
%   per heuristic H1..H5: feasible flag,
%     cost, components (3), gap over the
%     optimum, gap %, local-search moves
%     (0 for greedy), candidate evaluations,
%     slots padded as above, rooms padded;
%   per sensitivity scenario 1..13: index,
%     exit flag, cost, components (3).

C = 14;
D = 5;
P = 4;
T = D * P;
R = 3;
Q = 4;
L = [4, 2, 3, 3, 2, 2, 3, 2, 3, 3, 2, 3, 2, 2];
stu = [25, 50, 50, 25, 35, 25, 65, 50, 20, 75, ...
    25, 35, 75, 20];
teach = [4, 6, 1, 8, 1, 7, 4, 2, 9, 1, 7, 5, 3, 9];
mind = [4, 2, 3, 3, 2, 2, 3, 2, 3, 3, 2, 3, 2, 2];
caps = [30, 50, 80];
curr = [
    0 0 0 1;
    0 0 1 0;
    0 1 1 0;
    0 0 1 0;
    1 0 1 0;
    0 1 0 0;
    0 0 0 1;
    0 0 0 1;
    1 0 0 0;
    0 1 0 1;
    1 0 1 0;
    1 0 0 1;
    1 1 0 0;
    0 1 0 0];
unav = [
    0 0 0 0 1 1 1 1 0 0 0 0 1 1 1 1 1 1 1 1;
    0 1 1 0 0 0 0 0 0 1 0 0 0 0 1 1 0 0 0 0;
    1 0 0 0 0 1 0 0 0 1 0 1 0 0 1 0 0 0 0 1;
    0 0 0 0 1 0 1 0 0 1 0 0 0 0 0 0 0 0 0 0;
    0 0 1 0 0 1 1 0 0 0 0 0 1 0 1 1 0 0 0 0;
    0 0 0 0 0 0 0 0 1 0 0 0 0 1 0 0 0 1 0 1;
    0 0 1 1 1 1 0 1 0 0 0 0 0 0 0 0 0 0 1 0;
    0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 1 0 0 1 0;
    0 0 0 0 1 0 0 0 0 0 0 0 0 1 0 0 0 1 0 0;
    0 1 0 0 1 0 0 0 0 0 0 0 1 0 1 0 1 0 0 0;
    0 1 0 1 0 0 1 0 0 0 0 0 1 0 0 1 1 0 0 0;
    1 1 0 1 0 1 0 0 0 0 1 0 0 0 0 0 0 0 1 0;
    1 0 1 0 0 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0;
    0 1 0 0 1 0 0 0 1 0 0 1 0 0 0 1 0 1 0 0];
w = [1, 5, 2];
maxL = max(L);

conf = zeros(C, C);
for i = 1:C
    for j = 1:C
        if i ~= j
            shared = 0;
            for q = 1:Q
                if curr(i, q) == 1 && curr(j, q) == 1
                    shared = 1;
                end
            end
            if shared == 1 || teach(i) == teach(j)
                conf(i, j) = 1;
            end
        end
    end
end
deg = zeros(1, C);
for i = 1:C
    deg(i) = sum(conf(i, :));
end
nconf = sum(deg) / 2;

fprintf('%.10g\n', C);
fprintf('%.10g\n', D);
fprintf('%.10g\n', P);
fprintf('%.10g\n', T);
fprintf('%.10g\n', R);
fprintf('%.10g\n', Q);
fprintf('%.10g\n', sum(L));
fprintf('%.10g\n', nconf);
for i = 1:C
    fprintf('%.10g\n', L(i));
end
for i = 1:C
    fprintf('%.10g\n', stu(i));
end
for i = 1:C
    fprintf('%.10g\n', teach(i));
end
for i = 1:C
    fprintf('%.10g\n', mind(i));
end
for i = 1:R
    fprintf('%.10g\n', caps(i));
end
for i = 1:C
    for q = 1:Q
        fprintf('%.10g\n', curr(i, q));
    end
end
for i = 1:C
    for t = 1:T
        fprintf('%.10g\n', unav(i, t));
    end
end
for i = 1:C
    fprintf('%.10g\n', deg(i));
end
for q = 1:Q
    fprintf('%.10g\n', sum(curr(:, q)));
end
for q = 1:Q
    tot = 0;
    for i = 1:C
        if curr(i, q) == 1
            tot = tot + L(i);
        end
    end
    fprintf('%.10g\n', tot);
end
for te = 1:9
    cnt = 0;
    for i = 1:C
        if teach(i) == te
            cnt = cnt + 1;
        end
    end
    fprintf('%.10g\n', cnt);
end
for r = 1:R
    tot = 0;
    for i = 1:C
        smallest = 0;
        for rr = 1:R
            if smallest == 0 && caps(rr) >= stu(i)
                smallest = rr;
            end
        end
        if smallest == r
            tot = tot + L(i);
        end
    end
    fprintf('%.10g\n', tot);
end
allowed = 0;
for i = 1:C
    for t = 1:T
        for r = 1:R
            if caps(r) >= stu(i) && unav(i, t) == 0
                allowed = allowed + 1;
            end
        end
    end
end
fprintf('%.10g\n', allowed);

% --- bounds and exact optimum ------------------
[lpflag, lpbound, lpslot, lproom, lpcomp] = ...
    solve_tt(L, stu, teach, curr, mind, unav, ...
    D, P, caps, w, 0);
shortlb = 0;
for i = 1:C
    availdays = 0;
    for d = 1:D
        anyfree = 0;
        for p = 1:P
            if unav(i, (d - 1) * P + p) == 0
                anyfree = 1;
            end
        end
        availdays = availdays + anyfree;
    end
    if mind(i) > availdays
        shortlb = shortlb + mind(i) - availdays;
    end
end
fprintf('%.10g\n', lpbound);
fprintf('%.10g\n', shortlb);
fprintf('%.10g\n', 5 * shortlb);
fprintf('%.10g\n', ceil(lpbound - 1e-9));

[flag, optcost, optslot, optroom, optcomp] = ...
    solve_tt(L, stu, teach, curr, mind, unav, ...
    D, P, caps, w, 1);
fprintf('%.10g\n', flag);
fprintf('%.10g\n', optcost);
for i = 1:3
    fprintf('%.10g\n', optcomp(i));
end
for i = 1:C
    for k = 1:maxL
        fprintf('%.10g\n', optslot(i, k));
    end
end
for i = 1:C
    for k = 1:maxL
        fprintf('%.10g\n', optroom(i, k));
    end
end

% --- heuristics --------------------------------
order2 = order_by2(L, deg);
heurflag = zeros(1, 5);
heurcost = zeros(1, 5);
heurcomp = zeros(5, 3);
heurmoves = zeros(1, 5);
heurevals = zeros(1, 5);
heurslot = zeros(5, C * maxL);
heurroom = zeros(5, C * maxL);
starts = zeros(2, C * maxL);
startrooms = zeros(2, C * maxL);
for h = 1:5
    if h == 1
        [hflag, hslot, hroom, hevals] = greedy_tt( ...
            1, 1:C, L, stu, conf, curr, mind, ...
            unav, D, P, caps, w, deg);
        hmoves = 0;
    elseif h == 2
        [hflag, hslot, hroom, hevals] = greedy_tt( ...
            2, order2, L, stu, conf, curr, mind, ...
            unav, D, P, caps, w, deg);
        hmoves = 0;
        starts(1, :) = reshape(hslot', 1, C * maxL);
        startrooms(1, :) = reshape(hroom', 1, C * maxL);
    elseif h == 3
        [hflag, hslot, hroom, hevals] = greedy_tt( ...
            3, 1:C, L, stu, conf, curr, mind, ...
            unav, D, P, caps, w, deg);
        hmoves = 0;
        starts(2, :) = reshape(hslot', 1, C * maxL);
        startrooms(2, :) = reshape(hroom', 1, C * maxL);
    else
        hslot = reshape(starts(h - 3, :), maxL, C)';
        hroom = reshape(startrooms(h - 3, :), ...
            maxL, C)';
        [hslot, hroom, hmoves, hevals] = ...
            local_search(hslot, hroom, L, stu, ...
            conf, curr, mind, unav, D, P, caps, w);
        hflag = 1;
    end
    [hcomp, hcost] = cost_comp(hslot, hroom, L, ...
        curr, mind, D, P, w);
    heurflag(h) = hflag;
    heurcost(h) = hcost;
    heurcomp(h, :) = hcomp;
    heurmoves(h) = hmoves;
    heurevals(h) = hevals;
    [sslot, sroom] = sort_lectures(hslot, hroom, L);
    heurslot(h, :) = reshape(sslot', 1, C * maxL);
    heurroom(h, :) = reshape(sroom', 1, C * maxL);
end
for h = 1:5
    fprintf('%.10g\n', heurflag(h));
    fprintf('%.10g\n', heurcost(h));
    for i = 1:3
        fprintf('%.10g\n', heurcomp(h, i));
    end
    fprintf('%.10g\n', heurcost(h) - optcost);
    fprintf('%.10g\n', 100 * (heurcost(h) ...
        - optcost) / optcost);
    fprintf('%.10g\n', heurmoves(h));
    fprintf('%.10g\n', heurevals(h));
    for i = 1:C * maxL
        fprintf('%.10g\n', heurslot(h, i));
    end
    for i = 1:C * maxL
        fprintf('%.10g\n', heurroom(h, i));
    end
end

% --- sensitivity, exact each point -------------
for scen = 1:13
    sD = D;
    sP = P;
    scaps = caps;
    sL = L;
    smind = mind;
    sunav = unav;
    sw = w;
    if scen == 1
        scaps = [30, 80];
    elseif scen == 2
        scaps = [30, 50, 50, 80];
    elseif scen == 3
        sP = 3;
        sunav = remap_unav(unav, D, P, sD, sP);
    elseif scen == 4
        sP = 2;
        sunav = remap_unav(unav, D, P, sD, sP);
    elseif scen == 5
        sP = 5;
        sunav = remap_unav(unav, D, P, sD, sP);
    elseif scen == 6
        sD = 4;
        sunav = remap_unav(unav, D, P, sD, sP);
    elseif scen == 7
        sD = 6;
        sunav = remap_unav(unav, D, P, sD, sP);
    elseif scen == 8
        sD = 3;
        sunav = remap_unav(unav, D, P, sD, sP);
    elseif scen == 9
        for d = 4:5
            for p = 1:P
                sunav(1, (d - 1) * P + p) = 1;
            end
        end
        for d = 1:3
            for p = 1:P
                sunav(1, (d - 1) * P + p) = 0;
            end
        end
    elseif scen == 10
        for p = 1:P
            sunav(1, 4 * P + p) = 1;
        end
        for d = 1:4
            for p = 1:P
                sunav(1, (d - 1) * P + p) = 0;
            end
        end
    elseif scen == 11
        sL = L + 1;
        for i = 1:C
            smind(i) = min(D, mind(i) + 1);
        end
    elseif scen == 12
        sw = [1, 0, 2];
    elseif scen == 13
        sw = [1, 1, 2];
    end
    [sflag, scost, sslot, sroom, scomp] = ...
        solve_tt(sL, stu, teach, curr, smind, ...
        sunav, sD, sP, scaps, sw, 1);
    fprintf('%.10g\n', scen);
    fprintf('%.10g\n', sflag);
    fprintf('%.10g\n', scost);
    for i = 1:3
        fprintf('%.10g\n', scomp(i));
    end
end

function ord = order_by2(L, deg)
    % Decreasing L, ties to larger degree,
    % then smaller index.
    C = length(L);
    ord = zeros(1, C);
    used = zeros(1, C);
    for t = 1:C
        best = 0;
        for i = 1:C
            if used(i) == 0
                if best == 0 || L(i) > L(best) ...
                        || (L(i) == L(best) ...
                        && deg(i) > deg(best))
                    best = i;
                end
            end
        end
        ord(t) = best;
        used(best) = 1;
    end
end

function [comp, total] = cost_comp(slotM, ...
        roomM, L, curr, mind, D, P, w)
    % Soft-penalty components of a (possibly
    % partial) timetable: extra rooms beyond
    % the first per course with a placed
    % lecture, working-day shortfall, and
    % isolated curriculum lectures.
    C = length(L);
    Q = size(curr, 2);
    maxL = size(slotM, 2);
    T = D * P;
    extra = 0;
    short = 0;
    for c = 1:C
        rooms = zeros(1, 8);
        days = zeros(1, D);
        placed = 0;
        for k = 1:maxL
            if slotM(c, k) > 0
                placed = placed + 1;
                rooms(roomM(c, k)) = 1;
                days(ceil(slotM(c, k) / P)) = 1;
            end
        end
        if placed > 0
            extra = extra + sum(rooms) - 1;
        end
        if mind(c) > sum(days)
            short = short + mind(c) - sum(days);
        end
    end
    iso = 0;
    for q = 1:Q
        occ = zeros(1, T);
        for c = 1:C
            if curr(c, q) == 1
                for k = 1:maxL
                    if slotM(c, k) > 0
                        occ(slotM(c, k)) = 1;
                    end
                end
            end
        end
        for d = 1:D
            for p = 1:P
                t = (d - 1) * P + p;
                if occ(t) == 1
                    left = 0;
                    right = 0;
                    if p > 1
                        left = occ(t - 1);
                    end
                    if p < P
                        right = occ(t + 1);
                    end
                    if left == 0 && right == 0
                        iso = iso + 1;
                    end
                end
            end
        end
    end
    comp = [extra, short, iso];
    total = w(1) * extra + w(2) * short ...
        + w(3) * iso;
end

function ok = place_ok(slotM, roomM, c, t, r, ...
        L, stu, conf, unav, caps)
    % Hard feasibility of putting one more
    % lecture of course c at slot t, room r,
    % given the lectures already placed.
    ok = 0;
    if caps(r) < stu(c) || unav(c, t) == 1
        return;
    end
    C = length(L);
    maxL = size(slotM, 2);
    for cc = 1:C
        for k = 1:maxL
            if slotM(cc, k) == t
                if roomM(cc, k) == r || cc == c ...
                        || conf(c, cc) == 1
                    return;
                end
            end
        end
    end
    ok = 1;
end

function [flag, slotM, roomM, evals] = ...
        greedy_tt(mode, order, L, stu, conf, ...
        curr, mind, unav, D, P, caps, w, deg)
    % mode 1: naive earliest-fit in the given
    % order.  mode 2: minimum partial cost in
    % the given order.  mode 3: DSATUR course
    % choice, minimum partial cost placement.
    C = length(L);
    T = D * P;
    R = length(caps);
    maxL = max(L);
    slotM = zeros(C, maxL);
    roomM = zeros(C, maxL);
    placed = zeros(1, C);
    evals = 0;
    flag = 1;
    for step = 1:C
        if mode == 3
            c = 0;
            bsat = -1;
            bL = -1;
            bdeg = -1;
            for i = 1:C
                if placed(i) == 0
                    seen = zeros(1, T);
                    for cc = 1:C
                        if placed(cc) == 1 ...
                                && conf(i, cc) == 1
                            for k = 1:maxL
                                if slotM(cc, k) > 0
                                    seen(slotM(cc, k)) = 1;
                                end
                            end
                        end
                    end
                    sat = sum(seen);
                    if sat > bsat || (sat == bsat ...
                            && (L(i) > bL || (L(i) == bL ...
                            && deg(i) > bdeg)))
                        c = i;
                        bsat = sat;
                        bL = L(i);
                        bdeg = deg(i);
                    end
                end
            end
        else
            c = order(step);
        end
        for k = 1:L(c)
            if mode == 1
                done = 0;
                for t = 1:T
                    for r = 1:R
                        if done == 0
                            evals = evals + 1;
                            if place_ok(slotM, roomM, ...
                                    c, t, r, L, stu, ...
                                    conf, unav, caps) == 1
                                slotM(c, k) = t;
                                roomM(c, k) = r;
                                done = 1;
                            end
                        end
                    end
                end
                if done == 0
                    flag = 0;
                    return;
                end
            else
                bestval = Inf;
                bestt = 0;
                bestr = 0;
                for t = 1:T
                    for r = 1:R
                        if place_ok(slotM, roomM, c, ...
                                t, r, L, stu, conf, ...
                                unav, caps) == 1
                            evals = evals + 1;
                            slotM(c, k) = t;
                            roomM(c, k) = r;
                            [comp, val] = cost_comp( ...
                                slotM, roomM, L, curr, ...
                                mind, D, P, w);
                            slotM(c, k) = 0;
                            roomM(c, k) = 0;
                            if val < bestval
                                bestval = val;
                                bestt = t;
                                bestr = r;
                            end
                        end
                    end
                end
                if bestt == 0
                    flag = 0;
                    return;
                end
                slotM(c, k) = bestt;
                roomM(c, k) = bestr;
            end
        end
        placed(c) = 1;
    end
end

function [slotM, roomM, moves, evals] = ...
        local_search(slotM, roomM, L, stu, conf, ...
        curr, mind, unav, D, P, caps, w)
    % Best-improvement single-lecture moves.
    % evals counts every (slot, room) pair
    % examined for every lecture in every
    % sweep, including the final sweep that
    % finds no improving move.
    C = length(L);
    T = D * P;
    R = length(caps);
    [comp, cur] = cost_comp(slotM, roomM, L, ...
        curr, mind, D, P, w);
    moves = 0;
    evals = 0;
    while 1
        bestval = cur;
        bestc = 0;
        bestk = 0;
        bestt = 0;
        bestr = 0;
        for c = 1:C
            for k = 1:L(c)
                oldt = slotM(c, k);
                oldr = roomM(c, k);
                slotM(c, k) = 0;
                roomM(c, k) = 0;
                for t = 1:T
                    for r = 1:R
                        if t ~= oldt || r ~= oldr
                            evals = evals + 1;
                            if place_ok(slotM, roomM, ...
                                    c, t, r, L, stu, ...
                                    conf, unav, caps) == 1
                                slotM(c, k) = t;
                                roomM(c, k) = r;
                                [comp, val] = cost_comp( ...
                                    slotM, roomM, L, ...
                                    curr, mind, D, P, w);
                                slotM(c, k) = 0;
                                roomM(c, k) = 0;
                                if val < bestval
                                    bestval = val;
                                    bestc = c;
                                    bestk = k;
                                    bestt = t;
                                    bestr = r;
                                end
                            end
                        end
                    end
                end
                slotM(c, k) = oldt;
                roomM(c, k) = oldr;
            end
        end
        if bestc == 0
            break;
        end
        slotM(bestc, bestk) = bestt;
        roomM(bestc, bestk) = bestr;
        cur = bestval;
        moves = moves + 1;
    end
end

function [sslot, sroom] = sort_lectures( ...
        slotM, roomM, L)
    % Lectures of each course in slot order,
    % for printing.
    C = length(L);
    maxL = size(slotM, 2);
    sslot = zeros(C, maxL);
    sroom = zeros(C, maxL);
    for c = 1:C
        used = zeros(1, maxL);
        for k = 1:L(c)
            best = 0;
            for kk = 1:maxL
                if used(kk) == 0 && slotM(c, kk) > 0
                    if best == 0 || slotM(c, kk) ...
                            < slotM(c, best)
                        best = kk;
                    end
                end
            end
            sslot(c, k) = slotM(c, best);
            sroom(c, k) = roomM(c, best);
            used(best) = 1;
        end
    end
end

function sunav = remap_unav(unav, D0, P0, D, P)
    % Unavailability on a D-by-P grid from the
    % base D0-by-P0 grid, by (day, period): a
    % course unavailable for a whole base day
    % stays unavailable in a new period of
    % that day; a new day is fully available.
    C = size(unav, 1);
    sunav = zeros(C, D * P);
    for c = 1:C
        for d = 1:D
            whole = 0;
            if d <= D0
                whole = 1;
                for p = 1:P0
                    if unav(c, (d - 1) * P0 + p) == 0
                        whole = 0;
                    end
                end
            end
            for p = 1:P
                if d <= D0 && p <= P0
                    sunav(c, (d - 1) * P + p) = ...
                        unav(c, (d - 1) * P0 + p);
                elseif d <= D0 && whole == 1
                    sunav(c, (d - 1) * P + p) = 1;
                end
            end
        end
    end
end

function [flag, cost, slotM, roomM, comp] = ...
        solve_tt(L, stu, teach, curr, mind, unav, ...
        D, P, caps, w, integer)
    % Exact CB-CTT model.  integer = 1 solves
    % the MILP with intlinprog; integer = 0
    % its LP relaxation with linprog and cost
    % is the bound.  Infeasible: flag -2,
    % cost -1, components -1.
    C = length(L);
    Q = size(curr, 2);
    T = D * P;
    R = length(caps);
    maxL = max(L);
    slotM = zeros(C, maxL);
    roomM = zeros(C, maxL);
    comp = [-1, -1, -1];
    cost = -1;
    % Allowed triples and their x indices.
    xidx = zeros(C, T * R);
    nx = 0;
    for c = 1:C
        for t = 1:T
            for r = 1:R
                if caps(r) >= stu(c) ...
                        && unav(c, t) == 0
                    nx = nx + 1;
                    xidx(c, (t - 1) * R + r) = nx;
                end
            end
        end
    end
    ny = C * R;
    nz = C * D;
    ns = C;
    niso = Q * T;
    N = nx + ny + nz + ns + niso;
    y0 = nx;
    z0 = nx + ny;
    s0 = nx + ny + nz;
    i0 = nx + ny + nz + ns;
    f = zeros(N, 1);
    for c = 1:C
        for r = 1:R
            f(y0 + (c - 1) * R + r) = w(1);
        end
        f(s0 + c) = w(2);
    end
    for q = 1:Q
        for t = 1:T
            f(i0 + (q - 1) * T + t) = w(3);
        end
    end
    maxrows = C * T + nx + C * T + C * D + 2 * C ...
        + C * C * T + T * R + Q * T + 10;
    A = zeros(maxrows, N);
    b = zeros(maxrows, 1);
    nrow = 0;
    Aeq = zeros(C, N);
    beq = zeros(C, 1);
    for c = 1:C
        beq(c) = L(c);
        for t = 1:T
            for r = 1:R
                idx = xidx(c, (t - 1) * R + r);
                if idx > 0
                    Aeq(c, idx) = 1;
                end
            end
        end
    end
    % At most one lecture of a course per slot.
    for c = 1:C
        for t = 1:T
            nrow = nrow + 1;
            for r = 1:R
                idx = xidx(c, (t - 1) * R + r);
                if idx > 0
                    A(nrow, idx) = 1;
                end
            end
            b(nrow) = 1;
        end
    end
    % y(c, r) >= x(c, t, r).
    for c = 1:C
        for t = 1:T
            for r = 1:R
                idx = xidx(c, (t - 1) * R + r);
                if idx > 0
                    nrow = nrow + 1;
                    A(nrow, idx) = 1;
                    A(nrow, y0 + (c - 1) * R + r) = -1;
                    b(nrow) = 0;
                end
            end
        end
    end
    % z(c, d) >= lectures of c in each slot of
    % day d, and z(c, d) <= their sum.
    for c = 1:C
        for d = 1:D
            for p = 1:P
                t = (d - 1) * P + p;
                nrow = nrow + 1;
                A(nrow, z0 + (c - 1) * D + d) = -1;
                for r = 1:R
                    idx = xidx(c, (t - 1) * R + r);
                    if idx > 0
                        A(nrow, idx) = 1;
                    end
                end
                b(nrow) = 0;
            end
            nrow = nrow + 1;
            A(nrow, z0 + (c - 1) * D + d) = 1;
            for p = 1:P
                t = (d - 1) * P + p;
                for r = 1:R
                    idx = xidx(c, (t - 1) * R + r);
                    if idx > 0
                        A(nrow, idx) = -1;
                    end
                end
            end
            b(nrow) = 0;
        end
    end
    % s(c) + sum_d z(c, d) >= mind(c), and
    % sum_r y(c, r) >= 1.
    for c = 1:C
        nrow = nrow + 1;
        A(nrow, s0 + c) = -1;
        for d = 1:D
            A(nrow, z0 + (c - 1) * D + d) = -1;
        end
        b(nrow) = -mind(c);
        nrow = nrow + 1;
        for r = 1:R
            A(nrow, y0 + (c - 1) * R + r) = -1;
        end
        b(nrow) = -1;
    end
    % Conflicting courses never share a slot,
    % aggregated: at most one lecture per
    % curriculum and slot, and per teacher and
    % slot.  With at most one lecture of a
    % course per slot this is exactly the
    % pairwise conflict rule, in far fewer
    % rows (the pairwise form made each exact
    % solve take about half a minute through
    % the interpreter; measured, step 608).
    for q = 1:Q
        for t = 1:T
            nrow = nrow + 1;
            for c = 1:C
                if curr(c, q) == 1
                    for r = 1:R
                        idx = xidx(c, ...
                            (t - 1) * R + r);
                        if idx > 0
                            A(nrow, idx) = 1;
                        end
                    end
                end
            end
            b(nrow) = 1;
        end
    end
    for g = 1:max(teach)
        for t = 1:T
            nrow = nrow + 1;
            for c = 1:C
                if teach(c) == g
                    for r = 1:R
                        idx = xidx(c, ...
                            (t - 1) * R + r);
                        if idx > 0
                            A(nrow, idx) = 1;
                        end
                    end
                end
            end
            b(nrow) = 1;
        end
    end
    % One lecture per room and slot.
    for t = 1:T
        for r = 1:R
            nrow = nrow + 1;
            for c = 1:C
                idx = xidx(c, (t - 1) * R + r);
                if idx > 0
                    A(nrow, idx) = 1;
                end
            end
            b(nrow) = 1;
        end
    end
    % iso(q, t) >= occupancy(q, t) minus the
    % in-day neighbouring occupancies.
    for q = 1:Q
        for d = 1:D
            for p = 1:P
                t = (d - 1) * P + p;
                nrow = nrow + 1;
                A(nrow, i0 + (q - 1) * T + t) = -1;
                for c = 1:C
                    if curr(c, q) == 1
                        for r = 1:R
                            idx = xidx(c, ...
                                (t - 1) * R + r);
                            if idx > 0
                                A(nrow, idx) = ...
                                    A(nrow, idx) + 1;
                            end
                            if p > 1
                                idx = xidx(c, ...
                                    (t - 2) * R + r);
                                if idx > 0
                                    A(nrow, idx) = ...
                                        A(nrow, idx) - 1;
                                end
                            end
                            if p < P
                                idx = xidx(c, ...
                                    t * R + r);
                                if idx > 0
                                    A(nrow, idx) = ...
                                        A(nrow, idx) - 1;
                                end
                            end
                        end
                    end
                end
                b(nrow) = 0;
            end
        end
    end
    A = A(1:nrow, :);
    b = b(1:nrow);
    lb = zeros(N, 1);
    ub = ones(N, 1);
    for c = 1:C
        ub(s0 + c) = D;
    end
    if integer == 1
        [x, fval, flag] = intlinprog(f, 1:nx, A, ...
            b, Aeq, beq, lb, ub);
    else
        [x, fval, flag] = linprog(f, A, b, Aeq, ...
            beq, lb, ub);
    end
    if flag ~= 1
        return;
    end
    if integer == 0
        cost = fval - w(1) * C;
        comp = [0, 0, 0];
        return;
    end
    for c = 1:C
        k = 0;
        for t = 1:T
            for r = 1:R
                idx = xidx(c, (t - 1) * R + r);
                if idx > 0 && x(idx) > 0.5
                    k = k + 1;
                    slotM(c, k) = t;
                    roomM(c, k) = r;
                end
            end
        end
    end
    [comp, cost] = cost_comp(slotM, roomM, L, ...
        curr, mind, D, P, w);
end
