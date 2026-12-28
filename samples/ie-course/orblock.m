% Operating-room block scheduling: assign
% 28 elective surgeries to the operating-
% room blocks of a 4-day horizon (4 blocks
% a day) minimising waiting cost plus
% overtime cost, subject to block capacity
% with capped overtime, surgeon
% availability and a surgeon daily-minute
% cap, and specialty block rules.  Exact
% optimum by mixed-integer programming
% with intlinprog, an LP-relaxation bound,
% an exact re-solve of a reduced instance
% (13 surgeries, first 2 days) for brute-
% force checking, three greedy heuristics,
% best-improvement single-move local search
% from two of them, and thirteen
% sensitivity scenarios each re-solved
% exactly.
%
% This is the block-assignment layer of
% operating-room scheduling (which surgery
% goes to which block on which day), not
% the within-block sequencing layer: the
% order of cases inside a block is left to
% the day itself, so waiting is measured
% in whole days from the ready day, and a
% block's load is the sum of effective
% durations (surgery plus a fixed turnover
% allowance per case, so sequencing does
% not change the load).
%
% Model.  Surgery i has specialty spec(i)
% (1..3), surgeon surg(i) (two surgeons
% per specialty), duration dur(i) minutes,
% ready day ready(i), due day due(i) and
% urgency weight w(i).  Block k is one
% (day, position) pair; position b has
% regular capacity bcap(b) minutes
% (480, 420, 360, 300) and the specialty
% designation bspec(day, b) rotates over
% positions 1..3 while position 4 is an
% open block (designation 0) any specialty
% may use.  Surgery i may go to block k
% only if the designation is 0 or spec(i),
% ready(i) <= day(k) <= due(i), and
% surgeon surg(i) is available that day
% (avail).  Hard: every surgery assigned
% to exactly one allowed block; block load
% (sum of dur + turn over its cases) at
% most bcap + otmax, the excess over bcap
% being overtime; each surgeon's assigned
% effective minutes per day at most scap.
% Cost: cw per urgency-weighted waiting
% day, sum_i cw * w(i) * (day - ready(i)),
% plus co per overtime minute summed over
% blocks.  Idle regular minutes are free:
% the model prices waiting and overtime
% only, as stated.
%
% Exact solver.  Binary x over allowed
% (surgery, block) pairs only -- barred
% pairs get no variable, which matters
% because Taraz intlinprog runs HiGHS
% with presolve off -- plus one continuous
% overtime variable per block, bounded by
% otmax, with load - overtime <= bcap.
% Assignment rows are equalities; surgeon-
% day rows cap effective minutes.  The
% printed cost and components are
% recomputed combinatorially from the
% assignment.  The LP relaxation (same
% model through linprog) bounds the
% optimum from below.  Infeasible solves
% print flag -2, cost and components -1.
%
% Heuristics.  All assign surgery by
% surgery into allowed blocks that keep
% the block hard cap (bcap + otmax) and
% the surgeon daily cap.  H1 earliest-fit:
% order by ready day, then due day, then
% index; each surgery to the earliest day,
% then lowest block number, that fits.
% H2: order by due day, then decreasing
% urgency, then index; each surgery to
% the fitting block of minimum incremental
% cost (its waiting cost plus co times the
% block overtime increase), ties to
% earliest day then lowest block.  H3:
% longest duration first, ties to smaller
% index; placement as in H2.  H4/H5:
% local search from H2/H3 -- repeatedly
% the single best reassignment of one
% surgery to another allowed block that
% keeps both caps and strictly lowers the
% total cost (ties keep the first found
% in surgery, then block order), until no
% move improves.  Gaps are cost over the
% exact optimum.  Evaluation counts: a
% greedy counts every allowed block
% examined for every surgery; local
% search counts every allowed block other
% than the current one examined for every
% surgery in every sweep, including the
% final sweep that finds no improving
% move.
%
% Instance.  Synthetic, chosen for this
% workflow, not measured: seeded
% generator (seed 2; specialties balanced
% 10/9/9 by construction, surgeon uniform
% within specialty, durations uniform over
% 75..270 in 15-minute steps from a fixed
% list, ready day 1 with probability 3/6,
% 2 with 2/6, 3 with 1/6, due day ready
% plus 1..3 capped at day 4, urgency
% 1..5, each surgeon unavailable one
% uniformly drawn day).  The seed was
% selected so that the optimum pays both
% waiting and overtime, the LP bound is
% strictly below it, and the heuristics
% separate.  A teaching instance, not a
% typical-case estimate.
%
% Sensitivity, each point re-solved
% exactly with the same model:
% 1 overtime price doubled (co = 4);
% 2 overtime price halved (co = 1);
% 3 waiting price doubled (cw = 60);
% 4 every block 60 regular minutes less;
% 5 every block 60 regular minutes more;
% 6 open blocks closed (specialty blocks
%   only);
% 7 surgeon availability relaxed (every
%   surgeon every day; the daily cap
%   stays);
% 8 turnover 25 instead of 15 minutes;
% 9 no overtime allowed (otmax = 0);
% 10 overtime capped at 60 per block;
% 11 a fifth day added (block pattern of
%    day 1, every surgeon available, due
%    days extended by one);
% 12 every surgery ready on day 1
%    (waiting counted from day 1);
% 13 surgeon 1 also unavailable on day 3.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: N, D, B, K = D*B, S, G, total
%     effective minutes, total regular
%     capacity, allowed pairs;
%   instance: surg (N), spec (N), dur (N),
%     ready (N), due (N), w (N), avail row
%     by row (G*D), bspec row by row
%     (D*B), bcap (B), parameters turn, cw,
%     co, otmax, scap;
%   derived: surgeries per specialty (S),
%     effective minutes per specialty (S),
%     surgeries per surgeon (G), effective
%     minutes per surgeon (G), allowed
%     blocks per surgery (N), block
%     capacities (K), regular capacity of
%     blocks designated to each specialty
%     (S), open-block regular capacity;
%   bounds: LP relaxation bound, optimum
%     minus LP bound, that gap as % of the
%     optimum (the optimum itself is in
%     the next block);
%   optimum: exit flag, cost, waiting
%     cost, overtime minutes, overtime
%     cost, assignment (N), block loads
%     (K), overtime per block (K), cases
%     per block (K), surgeon-day loads row
%     by row (G*D), weighted waiting days,
%     maximum block overtime, blocks used,
%     idle regular minutes;
%   reduced instance: subset size, day
%     limit, subset indices, exit flag,
%     cost, waiting cost, overtime minutes,
%     assignment of the subset;
%   per heuristic H1..H5: feasible flag,
%     cost, waiting cost, overtime minutes,
%     gap over the optimum, gap %, local-
%     search moves (0 for greedy),
%     candidate evaluations, assignment
%     (N);
%   per sensitivity scenario 1..13: index,
%     exit flag, cost, waiting cost,
%     overtime minutes.

N = 28;
D = 4;
B = 4;
K = D * B;
S = 3;
G = 6;
surg = [2, 5, 5, 2, 2, 1, 4, 3, 6, 3, 4, 5, ...
    1, 1, 3, 3, 3, 5, 2, 5, 2, 1, 5, 5, 4, 6, ...
    4, 1];
spec = [1, 3, 3, 1, 1, 1, 2, 2, 3, 2, 2, 3, ...
    1, 1, 2, 2, 2, 3, 1, 3, 1, 1, 3, 3, 2, 3, ...
    2, 1];
dur = [165, 120, 105, 165, 180, 180, 180, 150, ...
    135, 180, 270, 210, 240, 120, 150, 90, 270, ...
    105, 210, 75, 180, 135, 90, 180, 105, 240, ...
    75, 180];
ready = [2, 1, 2, 3, 1, 1, 1, 3, 1, 2, 1, 3, ...
    1, 1, 1, 1, 1, 3, 1, 1, 1, 2, 3, 1, 1, 1, ...
    1, 3];
due = [4, 3, 4, 4, 4, 4, 4, 4, 4, 4, 3, 4, ...
    3, 4, 3, 2, 3, 4, 3, 2, 3, 4, 4, 4, 3, 3, ...
    3, 4];
w = [2, 3, 2, 3, 5, 3, 5, 3, 3, 1, 1, 3, 3, ...
    1, 2, 1, 3, 1, 2, 3, 5, 5, 1, 5, 3, 1, 2, 1];
avail = [
    1 0 1 1;
    1 0 1 1;
    1 1 1 0;
    0 1 1 1;
    1 1 0 1;
    0 1 1 1];
bspec = [
    1 2 3 0;
    2 3 1 0;
    3 1 2 0;
    1 2 3 0];
bcap = [480, 420, 360, 300];
turn = 15;
cw = 30;
co = 2;
otmax = 120;
scap = 480;
red = [2, 3, 5, 6, 7, 9, 10, 13, 15, 16, 17, ...
    20, 21];
reddays = 2;

% Parameter vector for solve_or:
% [co, cw, capadd, otmax, turn, openclosed,
%  relaxavail, extraday, ready0, absentg,
%  absentd, daylimit]
par0 = [co, cw, 0, otmax, turn, 0, 0, 0, 0, ...
    0, 0, 0];
suball = ones(1, N);

eff = dur + turn;
blockcap = zeros(1, K);
for d = 1:D
    for b = 1:B
        blockcap((d - 1) * B + b) = bcap(b);
    end
end
allowedn = zeros(1, N);
for i = 1:N
    for k = 1:K
        if is_allowed(i, k, surg, spec, ready, ...
                due, avail, bspec, D, B, par0) == 1
            allowedn(i) = allowedn(i) + 1;
        end
    end
end

fprintf('%.10g\n', N);
fprintf('%.10g\n', D);
fprintf('%.10g\n', B);
fprintf('%.10g\n', K);
fprintf('%.10g\n', S);
fprintf('%.10g\n', G);
fprintf('%.10g\n', sum(eff));
fprintf('%.10g\n', sum(blockcap));
fprintf('%.10g\n', sum(allowedn));
for i = 1:N
    fprintf('%.10g\n', surg(i));
end
for i = 1:N
    fprintf('%.10g\n', spec(i));
end
for i = 1:N
    fprintf('%.10g\n', dur(i));
end
for i = 1:N
    fprintf('%.10g\n', ready(i));
end
for i = 1:N
    fprintf('%.10g\n', due(i));
end
for i = 1:N
    fprintf('%.10g\n', w(i));
end
for g = 1:G
    for d = 1:D
        fprintf('%.10g\n', avail(g, d));
    end
end
for d = 1:D
    for b = 1:B
        fprintf('%.10g\n', bspec(d, b));
    end
end
for b = 1:B
    fprintf('%.10g\n', bcap(b));
end
fprintf('%.10g\n', turn);
fprintf('%.10g\n', cw);
fprintf('%.10g\n', co);
fprintf('%.10g\n', otmax);
fprintf('%.10g\n', scap);
for s = 1:S
    cnt = 0;
    tot = 0;
    for i = 1:N
        if spec(i) == s
            cnt = cnt + 1;
            tot = tot + eff(i);
        end
    end
    fprintf('%.10g\n', cnt);
end
for s = 1:S
    tot = 0;
    for i = 1:N
        if spec(i) == s
            tot = tot + eff(i);
        end
    end
    fprintf('%.10g\n', tot);
end
for g = 1:G
    cnt = 0;
    for i = 1:N
        if surg(i) == g
            cnt = cnt + 1;
        end
    end
    fprintf('%.10g\n', cnt);
end
for g = 1:G
    tot = 0;
    for i = 1:N
        if surg(i) == g
            tot = tot + eff(i);
        end
    end
    fprintf('%.10g\n', tot);
end
for i = 1:N
    fprintf('%.10g\n', allowedn(i));
end
for k = 1:K
    fprintf('%.10g\n', blockcap(k));
end
for s = 1:S
    tot = 0;
    for d = 1:D
        for b = 1:B
            if bspec(d, b) == s
                tot = tot + bcap(b);
            end
        end
    end
    fprintf('%.10g\n', tot);
end
tot = 0;
for d = 1:D
    for b = 1:B
        if bspec(d, b) == 0
            tot = tot + bcap(b);
        end
    end
end
fprintf('%.10g\n', tot);

% --- LP bound and exact optimum ----------------
[lpflag, lpbound, lpassign, lpcomp] = ...
    solve_or(surg, spec, dur, ready, due, w, ...
    avail, bspec, bcap, D, B, scap, par0, ...
    suball, 0);
[flag, optcost, optassign, optcomp] = ...
    solve_or(surg, spec, dur, ready, due, w, ...
    avail, bspec, bcap, D, B, scap, par0, ...
    suball, 1);
fprintf('%.10g\n', lpbound);
fprintf('%.10g\n', optcost - lpbound);
fprintf('%.10g\n', 100 * (optcost - lpbound) ...
    / optcost);
fprintf('%.10g\n', flag);
fprintf('%.10g\n', optcost);
fprintf('%.10g\n', optcomp(1));
fprintf('%.10g\n', optcomp(2));
fprintf('%.10g\n', co * optcomp(2));
for i = 1:N
    fprintf('%.10g\n', optassign(i));
end
loads = zeros(1, K);
cases = zeros(1, K);
sdload = zeros(G, D);
wwait = 0;
for i = 1:N
    k = optassign(i);
    loads(k) = loads(k) + eff(i);
    cases(k) = cases(k) + 1;
    d = ceil(k / B);
    sdload(surg(i), d) = sdload(surg(i), d) ...
        + eff(i);
    wwait = wwait + w(i) * (d - ready(i));
end
for k = 1:K
    fprintf('%.10g\n', loads(k));
end
maxot = 0;
idle = 0;
used = 0;
for k = 1:K
    otk = max(0, loads(k) - blockcap(k));
    fprintf('%.10g\n', otk);
    if otk > maxot
        maxot = otk;
    end
    idle = idle + max(0, blockcap(k) - loads(k));
    if cases(k) > 0
        used = used + 1;
    end
end
for k = 1:K
    fprintf('%.10g\n', cases(k));
end
for g = 1:G
    for d = 1:D
        fprintf('%.10g\n', sdload(g, d));
    end
end
fprintf('%.10g\n', wwait);
fprintf('%.10g\n', maxot);
fprintf('%.10g\n', used);
fprintf('%.10g\n', idle);

% --- reduced instance, exact -------------------
subred = zeros(1, N);
for t = 1:length(red)
    subred(red(t)) = 1;
end
parred = par0;
parred(12) = reddays;
[rflag, rcost, rassign, rcomp] = solve_or( ...
    surg, spec, dur, ready, due, w, avail, ...
    bspec, bcap, D, B, scap, parred, subred, 1);
fprintf('%.10g\n', length(red));
fprintf('%.10g\n', reddays);
for t = 1:length(red)
    fprintf('%.10g\n', red(t));
end
fprintf('%.10g\n', rflag);
fprintf('%.10g\n', rcost);
fprintf('%.10g\n', rcomp(1));
fprintf('%.10g\n', rcomp(2));
for t = 1:length(red)
    fprintf('%.10g\n', rassign(red(t)));
end

% --- heuristics --------------------------------
starts = zeros(2, N);
for h = 1:5
    if h <= 3
        [hflag, hassign, hevals] = greedy_or(h, ...
            surg, spec, dur, ready, due, w, ...
            avail, bspec, bcap, D, B, scap, par0);
        hmoves = 0;
        if h == 2
            starts(1, :) = hassign;
        elseif h == 3
            starts(2, :) = hassign;
        end
    else
        [hassign, hmoves, hevals] = ...
            local_search(starts(h - 3, :), surg, ...
            spec, dur, ready, due, w, avail, ...
            bspec, bcap, D, B, scap, par0);
        hflag = 1;
    end
    [hcomp, hcost] = cost_comp(hassign, surg, ...
        dur, ready, w, bcap, D, B, par0, suball);
    fprintf('%.10g\n', hflag);
    fprintf('%.10g\n', hcost);
    fprintf('%.10g\n', hcomp(1));
    fprintf('%.10g\n', hcomp(2));
    fprintf('%.10g\n', hcost - optcost);
    fprintf('%.10g\n', 100 * (hcost - optcost) ...
        / optcost);
    fprintf('%.10g\n', hmoves);
    fprintf('%.10g\n', hevals);
    for i = 1:N
        fprintf('%.10g\n', hassign(i));
    end
end

% --- sensitivity, exact each point -------------
for scen = 1:13
    par = par0;
    if scen == 1
        par(1) = 2 * co;
    elseif scen == 2
        par(1) = co / 2;
    elseif scen == 3
        par(2) = 2 * cw;
    elseif scen == 4
        par(3) = -60;
    elseif scen == 5
        par(3) = 60;
    elseif scen == 6
        par(6) = 1;
    elseif scen == 7
        par(7) = 1;
    elseif scen == 8
        par(5) = turn + 10;
    elseif scen == 9
        par(4) = 0;
    elseif scen == 10
        par(4) = 60;
    elseif scen == 11
        par(8) = 1;
    elseif scen == 12
        par(9) = 1;
    elseif scen == 13
        par(10) = 1;
        par(11) = 3;
    end
    [sflag, scost, sassign, scomp] = solve_or( ...
        surg, spec, dur, ready, due, w, avail, ...
        bspec, bcap, D, B, scap, par, suball, 1);
    fprintf('%.10g\n', scen);
    fprintf('%.10g\n', sflag);
    fprintf('%.10g\n', scost);
    fprintf('%.10g\n', scomp(1));
    fprintf('%.10g\n', scomp(2));
end

function ok = is_allowed(i, k, surg, spec, ...
        ready, due, avail, bspec, D, B, par)
    % Allowed (surgery, block) pair under the
    % specialty, ready/due and surgeon-
    % availability rules, as modified by par.
    ok = 0;
    d = ceil(k / B);
    b = k - (d - 1) * B;
    if d <= D
        bs = bspec(d, b);
    else
        bs = bspec(1, b);
    end
    if bs ~= 0 && bs ~= spec(i)
        return;
    end
    if par(6) == 1 && bs == 0
        return;
    end
    rdy = ready(i);
    if par(9) == 1
        rdy = 1;
    end
    du = due(i);
    if par(8) == 1
        du = du + 1;
    end
    if d < rdy || d > du
        return;
    end
    if par(7) == 0 && d <= D
        if avail(surg(i), d) == 0
            return;
        end
        if par(10) == surg(i) && par(11) == d
            return;
        end
    end
    ok = 1;
end

function [comp, total] = cost_comp(assign, ...
        surg, dur, ready, w, bcap, D, B, par, sub)
    % Waiting cost and overtime minutes of an
    % assignment (0 = not assigned), and the
    % total at the prices in par.
    N = length(dur);
    Dtot = D + par(8);
    if par(12) > 0
        Dtot = par(12);
    end
    Ktot = Dtot * B;
    loads = zeros(1, Ktot);
    wait = 0;
    for i = 1:N
        if sub(i) == 1 && assign(i) > 0
            k = assign(i);
            loads(k) = loads(k) + dur(i) + par(5);
            rdy = ready(i);
            if par(9) == 1
                rdy = 1;
            end
            wait = wait + par(2) * w(i) ...
                * (ceil(k / B) - rdy);
        end
    end
    ot = 0;
    for k = 1:Ktot
        b = k - (ceil(k / B) - 1) * B;
        ot = ot + max(0, loads(k) - bcap(b) ...
            - par(3));
    end
    comp = [wait, ot];
    total = wait + par(1) * ot;
end

function ord = order_or(mode, dur, ready, due, w)
    % Greedy priority orders; ties to smaller
    % index.  Mode 1: ready, then due.
    % Mode 2: due, then decreasing urgency.
    % Mode 3: decreasing duration.
    N = length(dur);
    ord = zeros(1, N);
    used = zeros(1, N);
    for t = 1:N
        best = 0;
        for i = 1:N
            if used(i) == 0
                if best == 0
                    best = i;
                elseif mode == 1 && (ready(i) ...
                        < ready(best) || (ready(i) ...
                        == ready(best) && due(i) ...
                        < due(best)))
                    best = i;
                elseif mode == 2 && (due(i) ...
                        < due(best) || (due(i) ...
                        == due(best) && w(i) ...
                        > w(best)))
                    best = i;
                elseif mode == 3 && dur(i) ...
                        > dur(best)
                    best = i;
                end
            end
        end
        ord(t) = best;
        used(best) = 1;
    end
end

function [flag, assign, evals] = greedy_or( ...
        mode, surg, spec, dur, ready, due, w, ...
        avail, bspec, bcap, D, B, scap, par)
    N = length(dur);
    K = D * B;
    G = size(avail, 1);
    assign = zeros(1, N);
    loads = zeros(1, K);
    sdload = zeros(G, D);
    evals = 0;
    flag = 1;
    ord = order_or(mode, dur, ready, due, w);
    for t = 1:N
        i = ord(t);
        effi = dur(i) + par(5);
        bestk = 0;
        bestval = Inf;
        bestday = Inf;
        for k = 1:K
            if is_allowed(i, k, surg, spec, ready, ...
                    due, avail, bspec, D, B, ...
                    par) == 1
                evals = evals + 1;
                d = ceil(k / B);
                b = k - (d - 1) * B;
                if loads(k) + effi <= bcap(b) ...
                        + par(4) && sdload(surg(i), d) ...
                        + effi <= scap
                    if mode == 1
                        val = 0;
                    else
                        otb = max(0, loads(k) ...
                            - bcap(b));
                        ota = max(0, loads(k) + effi ...
                            - bcap(b));
                        val = par(2) * w(i) ...
                            * (d - ready(i)) ...
                            + par(1) * (ota - otb);
                    end
                    if val < bestval || (val ...
                            == bestval && d < bestday)
                        bestval = val;
                        bestday = d;
                        bestk = k;
                    end
                end
            end
        end
        if bestk == 0
            flag = 0;
            return;
        end
        assign(i) = bestk;
        loads(bestk) = loads(bestk) + effi;
        sdload(surg(i), ceil(bestk / B)) = ...
            sdload(surg(i), ceil(bestk / B)) + effi;
    end
end

function [assign, moves, evals] = ...
        local_search(assign, surg, spec, dur, ...
        ready, due, w, avail, bspec, bcap, D, B, ...
        scap, par)
    % Best-improvement single-surgery moves.
    N = length(dur);
    K = D * B;
    G = size(avail, 1);
    suball = ones(1, N);
    loads = zeros(1, K);
    sdload = zeros(G, D);
    for i = 1:N
        k = assign(i);
        loads(k) = loads(k) + dur(i) + par(5);
        sdload(surg(i), ceil(k / B)) = ...
            sdload(surg(i), ceil(k / B)) ...
            + dur(i) + par(5);
    end
    [comp, cur] = cost_comp(assign, surg, dur, ...
        ready, w, bcap, D, B, par, suball);
    moves = 0;
    evals = 0;
    while 1
        bestval = cur;
        besti = 0;
        bestk = 0;
        for i = 1:N
            old = assign(i);
            effi = dur(i) + par(5);
            for k = 1:K
                if k ~= old && is_allowed(i, k, ...
                        surg, spec, ready, due, ...
                        avail, bspec, D, B, par) == 1
                    evals = evals + 1;
                    d = ceil(k / B);
                    b = k - (d - 1) * B;
                    sdl = sdload(surg(i), d);
                    if d == ceil(old / B)
                        sdl = sdl - effi;
                    end
                    if loads(k) + effi <= bcap(b) ...
                            + par(4) && sdl + effi ...
                            <= scap
                        assign(i) = k;
                        [comp, val] = cost_comp( ...
                            assign, surg, dur, ready, ...
                            w, bcap, D, B, par, suball);
                        assign(i) = old;
                        if val < bestval
                            bestval = val;
                            besti = i;
                            bestk = k;
                        end
                    end
                end
            end
        end
        if besti == 0
            break;
        end
        old = assign(besti);
        effi = dur(besti) + par(5);
        loads(old) = loads(old) - effi;
        loads(bestk) = loads(bestk) + effi;
        sdload(surg(besti), ceil(old / B)) = ...
            sdload(surg(besti), ceil(old / B)) - effi;
        sdload(surg(besti), ceil(bestk / B)) = ...
            sdload(surg(besti), ceil(bestk / B)) ...
            + effi;
        assign(besti) = bestk;
        cur = bestval;
        moves = moves + 1;
    end
end

function [flag, cost, assign, comp] = ...
        solve_or(surg, spec, dur, ready, due, w, ...
        avail, bspec, bcap, D, B, scap, par, ...
        sub, integer)
    % Exact block-assignment model.  integer
    % = 1 solves the MILP with intlinprog;
    % integer = 0 its LP relaxation with
    % linprog and cost is the bound.
    % Infeasible: flag -2, cost -1,
    % components -1.
    N = length(dur);
    G = size(avail, 1);
    Dtot = D + par(8);
    if par(12) > 0
        Dtot = par(12);
    end
    Ktot = Dtot * B;
    assign = zeros(1, N);
    comp = [-1, -1];
    cost = -1;
    xidx = zeros(N, Ktot);
    nx = 0;
    for i = 1:N
        if sub(i) == 1
            for k = 1:Ktot
                if is_allowed(i, k, surg, spec, ...
                        ready, due, avail, bspec, ...
                        D, B, par) == 1
                    nx = nx + 1;
                    xidx(i, k) = nx;
                end
            end
        end
    end
    nvar = nx + Ktot;
    f = zeros(nvar, 1);
    for i = 1:N
        for k = 1:Ktot
            idx = xidx(i, k);
            if idx > 0
                rdy = ready(i);
                if par(9) == 1
                    rdy = 1;
                end
                f(idx) = par(2) * w(i) ...
                    * (ceil(k / B) - rdy);
            end
        end
    end
    for k = 1:Ktot
        f(nx + k) = par(1);
    end
    nsub = sum(sub);
    Aeq = zeros(nsub, nvar);
    beq = ones(nsub, 1);
    row = 0;
    for i = 1:N
        if sub(i) == 1
            row = row + 1;
            for k = 1:Ktot
                if xidx(i, k) > 0
                    Aeq(row, xidx(i, k)) = 1;
                end
            end
        end
    end
    nrow = Ktot + G * Dtot;
    A = zeros(nrow, nvar);
    b = zeros(nrow, 1);
    for k = 1:Ktot
        bb = k - (ceil(k / B) - 1) * B;
        b(k) = bcap(bb) + par(3);
        A(k, nx + k) = -1;
        for i = 1:N
            idx = xidx(i, k);
            if idx > 0
                A(k, idx) = dur(i) + par(5);
            end
        end
    end
    for g = 1:G
        for d = 1:Dtot
            r = Ktot + (g - 1) * Dtot + d;
            b(r) = scap;
            for i = 1:N
                if surg(i) == g
                    for bb = 1:B
                        k = (d - 1) * B + bb;
                        idx = xidx(i, k);
                        if idx > 0
                            A(r, idx) = dur(i) + par(5);
                        end
                    end
                end
            end
        end
    end
    lb = zeros(nvar, 1);
    ub = ones(nvar, 1);
    for k = 1:Ktot
        ub(nx + k) = par(4);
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
        cost = fval;
        comp = [0, 0];
        return;
    end
    for i = 1:N
        for k = 1:Ktot
            idx = xidx(i, k);
            if idx > 0 && x(idx) > 0.5
                assign(i) = k;
            end
        end
    end
    [comp, cost] = cost_comp(assign, surg, dur, ...
        ready, w, bcap, D, B, par, sub);
end
