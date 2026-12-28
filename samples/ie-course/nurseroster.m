% Nurse rostering with night-shift fairness:
% roster 12 nurses (6 senior, 6 junior) over
% a 7-day week with a day shift and a night
% shift each day, minimising preference cost
% plus a fairness penalty on each nurse's
% deviation from the mean number of night
% shifts, subject to exact coverage, at
% least one senior on every shift, one shift
% per nurse per day, rest after a night
% shift (no day shift the next day), at most
% 4 consecutive working days, contract
% bounds on total and night shifts, and one
% unavailable day per nurse.  Exact optimum
% by mixed-integer programming with
% intlinprog, an LP-relaxation bound
% strengthened by a valid inequality for the
% fairness deviation, three scarcity-order
% greedy heuristics, best-improvement swap
% local search from two of them, and
% thirteen sensitivity scenarios each
% re-solved exactly.
%
% This is the weekly roster layer (who works
% which shift on which day), not intraday
% staffing levels: demand per shift is given
% (day demand 4,4,3,4,4,3,3 over the week,
% night demand 2 every night, 39 shifts in
% all), and the roster must cover it exactly
% -- overstaffing is not priced, it is
% barred, so every cost comparison is at the
% same coverage.
%
% Model.  Nurse n has senior(n) in {0,1},
% preference costs prefD(n,d) and
% prefN(n,d) for the day and night shift of
% day d, and unavail(n,d) = 1 on her one
% unavailable day.  Binary x over allowed
% (nurse, day, shift) triples only -- an
% unavailable day gets no variable, which
% matters because Taraz intlinprog runs
% HiGHS with presolve off -- plus one
% continuous deviation variable dev(n) per
% nurse.  Hard: coverage of each shift-day
% equals demand; at least senior_req
% seniors on each shift-day; at most one
% shift per nurse-day; x(n,d,night) +
% x(n,d+1,day) <= 1 (rest); in any window of
% maxcons+1 consecutive days a nurse works
% at most maxcons; total shifts per nurse
% between mins and maxs; night shifts
% between minn and maxn.  Fairness: with
% tgt = (total night slots)/N the mean
% night load (14/12 = 7/6 here; seniors and
% juniors share the same target because
% seniors are half the staff and senior
% night slots are half the night slots),
% dev(n) >= nights(n) - tgt and
% dev(n) >= tgt - nights(n).  Cost is the
% preference sum plus pf per unit of total
% deviation.  The printed cost and
% components are recomputed combinatorially
% from the roster.  Infeasible solves print
% flag -2, cost and components -1.
%
% Fairness cut.  The two deviation rows let
% the LP relaxation set every fractional
% night count to tgt and pay no deviation at
% all, although integer night counts cannot
% all equal a fractional target.  The model
% therefore adds, per nurse, the chord of
% |k - tgt| between k = floor(tgt) and
% k = ceil(tgt): dev(n) >= slope*nights(n)
% + inter with slope and inter from those
% two points.  The chord lies below
% |k - tgt| at every integer k (the function
% is convex and the chord touches it at the
% two integers bracketing tgt), so no
% integer roster is cut off, while the LP
% bound must now pay at least the true
% minimum total deviation.  The LP
% relaxation (same model through linprog)
% bounds the optimum from below.
%
% Heuristics.  All three fill slots in
% scarcity order: the senior night slot of
% every day, then the remaining night slots,
% then the senior day slot of every day,
% then the remaining day slots; a senior
% slot may take only a senior.  A nurse is
% eligible for a slot if she is available
% that day, not already rostered that day,
% not barred by the rest rule against an
% already-filled neighbouring slot, under
% the total and night caps, and filling the
% slot breaks no maxcons window.  Scores,
% ties to the smaller nurse index, with two
% urgency terms in every mode (minus 100 if
% the nurse cannot reach mins, or minn on a
% night slot, from the days still open to
% her): H1 cheapest preference with a
% contract-floor pull, pref - 4 if her total
% is below mins - 4 more on a night slot if
% her nights are below minn; H2 load
% balancing, pref + 2*total + 3*nights on a
% night slot; H3 fairness-aware, pref +
% total + pf times the marginal deviation
% of one more night on a night slot.  A
% greedy that cannot fill a slot, or whose
% finished roster breaks a hard rule,
% prints flag 0.  H4/H5: local search from
% H2/H3 -- repeatedly the single best swap
% of two nurses' states (off/day/night) on
% one day that keeps every hard rule and
% strictly lowers the total cost (ties keep
% the first found in day, then nurse-pair
% order), until no swap improves.  Gaps are
% cost over the exact optimum.  Evaluation
% counts: a greedy counts every candidate
% nurse examined for every slot (senior
% slots examine seniors only); local search
% counts every nurse pair with different
% states examined on every day in every
% sweep, including the final sweep that
% finds no improving swap.
%
% Instance.  Synthetic, chosen for this
% workflow, not measured: seeded generator
% (seed 29; day preference uniform on 0..4,
% a per-nurse night aversion uniform on
% 0..4, night preference floor(day/2) plus
% aversion plus uniform on 0..2 clipped at
% 9, one uniformly drawn unavailable day per
% nurse).  The seed was selected so that all
% three greedy heuristics finish feasible
% and separate, local search improves both
% starts, and the LP bound is strictly below
% the optimum.  A teaching instance, not a
% typical-case estimate.
%
% Sensitivity, each point re-solved exactly
% with the same model:
% 1 fairness price doubled (pf = 16);
% 2 no fairness price (pf = 0);
% 3 day demand one more on weekdays;
% 4 day demand one less at the weekend;
% 5 at most 2 consecutive working days;
% 6 night demand one more at the weekend
%   (fairness target moves with the night
%   slot total);
% 7 rest-after-night rule dropped;
% 8 senior-on-every-shift rule dropped;
% 9 unavailable days dropped;
% 10 two seniors required on every shift;
% 11 contract floor raised (mins = 3);
% 12 preference costs doubled;
% 13 an eighth day added (demand and
%    preferences of day 1, nobody
%    unavailable that day, target moves).
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: N, D, senior count, total day
%     demand, total night demand, total
%     shifts, allowed triples, pf, tgt,
%     mins, maxs, minn, maxn, maxcons;
%   instance: senior (N), demD (D), demN
%     (D), prefD row by row (N*D), prefN row
%     by row (N*D), unavail row by row
%     (N*D);
%   derived: sum prefD, sum prefN,
%     unavailable days per nurse (N),
%     unavailable nurses per day (D), day
%     demand at the weekend, night demand at
%     the weekend, mean preference cost of a
%     day slot, mean preference cost of a
%     night slot;
%   bounds: LP relaxation bound, optimum
%     minus LP bound, that gap as % of the
%     optimum (the optimum itself is in the
%     next block);
%   optimum: exit flag, cost, preference
%     cost, total deviation, pf times total
%     deviation, roster row by row (N*D;
%     0 off, 1 day, 2 night), total shifts
%     per nurse (N), night shifts per nurse
%     (N), day shifts per nurse (N), weekend
%     shifts per nurse (N), day coverage per
%     day (D), night coverage per day (D),
%     seniors on day shift per day (D),
%     seniors on night shift per day (D),
%     minimum and maximum total shifts,
%     minimum and maximum night shifts,
%     nurses at mins, nurses at maxs;
%   per heuristic H1..H5: feasible flag,
%     cost, preference cost, total deviation,
%     gap over the optimum, gap %, local-
%     search moves (0 for greedy), candidate
%     evaluations, roster row by row (N*D);
%   per sensitivity scenario 1..13: index,
%     exit flag, cost, preference cost,
%     total deviation.

N = 12;
D = 7;
senior = [1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0];
demD = [4, 4, 3, 4, 4, 3, 3];
demN = [2, 2, 2, 2, 2, 2, 2];
prefD = [
    4 0 2 2 1 2 3;
    1 2 0 4 0 2 1;
    0 1 3 0 0 1 0;
    3 0 3 4 4 0 4;
    4 3 1 0 0 4 3;
    2 2 0 2 4 2 4;
    1 1 3 2 1 1 3;
    3 3 4 1 3 0 3;
    2 1 0 1 4 1 2;
    2 4 3 2 0 2 2;
    0 4 3 1 0 2 0;
    0 3 3 3 0 0 3];
prefN = [
    4 1 4 2 3 2 4;
    2 2 2 4 1 2 3;
    3 4 3 4 2 4 4;
    6 5 5 8 7 5 6;
    6 5 4 4 6 7 7;
    5 7 6 7 6 5 6;
    4 5 4 4 3 3 6;
    3 4 4 4 4 3 4;
    4 4 3 5 7 4 6;
    5 6 6 6 3 6 5;
    4 8 7 5 5 6 5;
    5 6 6 6 4 5 7];
unavail = [
    0 0 0 1 0 0 0;
    0 0 0 1 0 0 0;
    0 0 0 0 0 0 1;
    0 0 0 1 0 0 0;
    0 0 0 0 0 0 1;
    1 0 0 0 0 0 0;
    1 0 0 0 0 0 0;
    0 0 0 0 1 0 0;
    1 0 0 0 0 0 0;
    0 0 0 1 0 0 0;
    0 0 0 0 0 1 0;
    0 0 0 0 0 1 0];
pf = 8;
mins = 2;
maxs = 5;
minn = 1;
maxn = 3;
maxcons = 4;

% Parameter vector for solve_nr / hard_ok /
% cost_comp:
% [pf, prefscale, demd_wd, demd_we, maxcons,
%  rest, senior_req, unavail_on, maxs, mins,
%  extraday, demn_we]
par0 = [pf, 1, 0, 0, maxcons, 1, 1, 1, maxs, ...
    mins, 0, 0];

allowedn = 0;
for n = 1:N
    for d = 1:D
        if unavail(n, d) == 0
            allowedn = allowedn + 2;
        end
    end
end
tgt = sum(demN) / N;

fprintf('%.10g\n', N);
fprintf('%.10g\n', D);
fprintf('%.10g\n', sum(senior));
fprintf('%.10g\n', sum(demD));
fprintf('%.10g\n', sum(demN));
fprintf('%.10g\n', sum(demD) + sum(demN));
fprintf('%.10g\n', allowedn);
fprintf('%.10g\n', pf);
fprintf('%.10g\n', tgt);
fprintf('%.10g\n', mins);
fprintf('%.10g\n', maxs);
fprintf('%.10g\n', minn);
fprintf('%.10g\n', maxn);
fprintf('%.10g\n', maxcons);
for n = 1:N
    fprintf('%.10g\n', senior(n));
end
for d = 1:D
    fprintf('%.10g\n', demD(d));
end
for d = 1:D
    fprintf('%.10g\n', demN(d));
end
for n = 1:N
    for d = 1:D
        fprintf('%.10g\n', prefD(n, d));
    end
end
for n = 1:N
    for d = 1:D
        fprintf('%.10g\n', prefN(n, d));
    end
end
for n = 1:N
    for d = 1:D
        fprintf('%.10g\n', unavail(n, d));
    end
end
fprintf('%.10g\n', sum(sum(prefD)));
fprintf('%.10g\n', sum(sum(prefN)));
for n = 1:N
    fprintf('%.10g\n', sum(unavail(n, :)));
end
for d = 1:D
    fprintf('%.10g\n', sum(unavail(:, d)));
end
fprintf('%.10g\n', demD(6) + demD(7));
fprintf('%.10g\n', demN(6) + demN(7));
fprintf('%.10g\n', sum(sum(prefD)) / (N * D));
fprintf('%.10g\n', sum(sum(prefN)) / (N * D));

% --- LP bound and exact optimum ----------------
[lpflag, lpbound, lproster, lpcomp] = ...
    solve_nr(senior, demD, demN, prefD, prefN, ...
    unavail, minn, maxn, par0, 0);
[flag, optcost, optroster, optcomp] = ...
    solve_nr(senior, demD, demN, prefD, prefN, ...
    unavail, minn, maxn, par0, 1);
fprintf('%.10g\n', lpbound);
fprintf('%.10g\n', optcost - lpbound);
fprintf('%.10g\n', 100 * (optcost - lpbound) ...
    / optcost);
fprintf('%.10g\n', flag);
fprintf('%.10g\n', optcost);
fprintf('%.10g\n', optcomp(1));
fprintf('%.10g\n', optcomp(2));
fprintf('%.10g\n', pf * optcomp(2));
for n = 1:N
    for d = 1:D
        fprintf('%.10g\n', optroster(n, d));
    end
end
tot = zeros(1, N);
nights = zeros(1, N);
daysh = zeros(1, N);
wknd = zeros(1, N);
covD = zeros(1, D);
covN = zeros(1, D);
senD = zeros(1, D);
senN = zeros(1, D);
for n = 1:N
    for d = 1:D
        s = optroster(n, d);
        if s > 0
            tot(n) = tot(n) + 1;
            if d >= 6
                wknd(n) = wknd(n) + 1;
            end
        end
        if s == 1
            daysh(n) = daysh(n) + 1;
            covD(d) = covD(d) + 1;
            if senior(n) == 1
                senD(d) = senD(d) + 1;
            end
        elseif s == 2
            nights(n) = nights(n) + 1;
            covN(d) = covN(d) + 1;
            if senior(n) == 1
                senN(d) = senN(d) + 1;
            end
        end
    end
end
for n = 1:N
    fprintf('%.10g\n', tot(n));
end
for n = 1:N
    fprintf('%.10g\n', nights(n));
end
for n = 1:N
    fprintf('%.10g\n', daysh(n));
end
for n = 1:N
    fprintf('%.10g\n', wknd(n));
end
for d = 1:D
    fprintf('%.10g\n', covD(d));
end
for d = 1:D
    fprintf('%.10g\n', covN(d));
end
for d = 1:D
    fprintf('%.10g\n', senD(d));
end
for d = 1:D
    fprintf('%.10g\n', senN(d));
end
fprintf('%.10g\n', min(tot));
fprintf('%.10g\n', max(tot));
fprintf('%.10g\n', min(nights));
fprintf('%.10g\n', max(nights));
atmins = 0;
atmaxs = 0;
for n = 1:N
    if tot(n) == mins
        atmins = atmins + 1;
    end
    if tot(n) == maxs
        atmaxs = atmaxs + 1;
    end
end
fprintf('%.10g\n', atmins);
fprintf('%.10g\n', atmaxs);

% --- heuristics --------------------------------
starts = zeros(2 * N, D);
for h = 1:5
    if h <= 3
        [hflag, hroster, hevals] = greedy_nr(h, ...
            senior, demD, demN, prefD, prefN, ...
            unavail, minn, maxn, par0);
        hmoves = 0;
        if h == 2
            starts(1:N, :) = hroster;
        elseif h == 3
            starts(N + 1:2 * N, :) = hroster;
        end
    else
        if h == 4
            start = starts(1:N, :);
        else
            start = starts(N + 1:2 * N, :);
        end
        [hroster, hmoves, hevals] = ...
            local_search(start, senior, demD, ...
            demN, prefD, prefN, unavail, minn, ...
            maxn, par0);
        hflag = 1;
    end
    [hcomp, hcost] = cost_comp(hroster, prefD, ...
        prefN, par0);
    fprintf('%.10g\n', hflag);
    fprintf('%.10g\n', hcost);
    fprintf('%.10g\n', hcomp(1));
    fprintf('%.10g\n', hcomp(2));
    fprintf('%.10g\n', hcost - optcost);
    fprintf('%.10g\n', 100 * (hcost - optcost) ...
        / optcost);
    fprintf('%.10g\n', hmoves);
    fprintf('%.10g\n', hevals);
    for n = 1:N
        for d = 1:D
            fprintf('%.10g\n', hroster(n, d));
        end
    end
end

% --- sensitivity, exact each point -------------
for scen = 1:13
    par = par0;
    if scen == 1
        par(1) = 2 * pf;
    elseif scen == 2
        par(1) = 0;
    elseif scen == 3
        par(3) = 1;
    elseif scen == 4
        par(4) = -1;
    elseif scen == 5
        par(5) = 2;
    elseif scen == 6
        par(12) = 1;
    elseif scen == 7
        par(6) = 0;
    elseif scen == 8
        par(7) = 0;
    elseif scen == 9
        par(8) = 0;
    elseif scen == 10
        par(7) = 2;
    elseif scen == 11
        par(10) = 3;
    elseif scen == 12
        par(2) = 2;
    elseif scen == 13
        par(11) = 1;
    end
    [sflag, scost, sroster, scomp] = solve_nr( ...
        senior, demD, demN, prefD, prefN, ...
        unavail, minn, maxn, par, 1);
    fprintf('%.10g\n', scen);
    fprintf('%.10g\n', sflag);
    fprintf('%.10g\n', scost);
    fprintf('%.10g\n', scomp(1));
    fprintf('%.10g\n', scomp(2));
end

function [DD, demDt, demNt, tgt] = ...
        setup_nr(demD, demN, par)
    % Horizon, demands and fairness target
    % under par.  Day DD may exceed the base
    % week (extra day); demand then follows
    % the weekly pattern.
    D = length(demD);
    DD = D + par(11);
    demDt = zeros(1, DD);
    demNt = zeros(1, DD);
    for d = 1:DD
        wd = d - 7 * floor((d - 1) / 7);
        base = d;
        if base > D
            base = base - D;
        end
        if wd >= 6
            demDt(d) = demD(base) + par(4);
            demNt(d) = demN(base) + par(12);
        else
            demDt(d) = demD(base) + par(3);
            demNt(d) = demN(base);
        end
    end
    tgt = sum(demNt) / 12;
end

function ok = allowed_nr(n, d, unavail, par)
    % Nurse n may work day d at all (either
    % shift) under par.  The extra day beyond
    % the base week has nobody unavailable.
    ok = 1;
    D = size(unavail, 2);
    if par(8) == 1 && d <= D && unavail(n, d) == 1
        ok = 0;
    end
end

function [comp, total] = cost_comp(roster, ...
        prefD, prefN, par)
    % Preference cost and total night
    % deviation of a roster (0 off, 1 day,
    % 2 night), and the total at par prices.
    N = size(roster, 1);
    DD = size(roster, 2);
    D = size(prefD, 2);
    nights = zeros(1, N);
    pref = 0;
    for n = 1:N
        for d = 1:DD
            base = d;
            if base > D
                base = base - D;
            end
            if roster(n, d) == 1
                pref = pref + par(2) * prefD(n, base);
            elseif roster(n, d) == 2
                pref = pref + par(2) * prefN(n, base);
                nights(n) = nights(n) + 1;
            end
        end
    end
    % Target from the night slot total: the
    % roster covers demN exactly in every
    % feasible case, but cost_comp is also
    % called on greedy rosters, so the target
    % is recomputed from par, not the roster.
    demNt = 0;
    for d = 1:DD
        wd = d - 7 * floor((d - 1) / 7);
        demNt = demNt + 2;
        if wd >= 6
            demNt = demNt + par(12);
        end
    end
    tgt = demNt / N;
    dev = 0;
    for n = 1:N
        dev = dev + abs(nights(n) - tgt);
    end
    comp = [pref, dev];
    total = pref + par(1) * dev;
end

function ok = hard_ok(roster, senior, demD, ...
        demN, unavail, minn, maxn, par)
    % Every hard rule of the model under par.
    N = size(roster, 1);
    DD = size(roster, 2);
    [DD2, demDt, demNt, tgt] = setup_nr(demD, ...
        demN, par);
    ok = 0;
    if DD ~= DD2
        return;
    end
    for d = 1:DD
        covD = 0;
        covN = 0;
        senD = 0;
        senN = 0;
        for n = 1:N
            if roster(n, d) == 1
                covD = covD + 1;
                if senior(n) == 1
                    senD = senD + 1;
                end
            elseif roster(n, d) == 2
                covN = covN + 1;
                if senior(n) == 1
                    senN = senN + 1;
                end
            elseif roster(n, d) ~= 0
                return;
            end
            if roster(n, d) > 0 && ...
                    allowed_nr(n, d, unavail, par) == 0
                return;
            end
        end
        if covD ~= demDt(d) || covN ~= demNt(d)
            return;
        end
        if senD < par(7) || senN < par(7)
            return;
        end
    end
    for n = 1:N
        tot = 0;
        nights = 0;
        for d = 1:DD
            if roster(n, d) > 0
                tot = tot + 1;
            end
            if roster(n, d) == 2
                nights = nights + 1;
            end
            if par(6) == 1 && d < DD && ...
                    roster(n, d) == 2 && ...
                    roster(n, d + 1) == 1
                return;
            end
        end
        if tot < par(10) || tot > par(9)
            return;
        end
        if nights < minn || nights > maxn
            return;
        end
        mc = par(5);
        for d0 = 1:DD - mc
            cnt = 0;
            for d = d0:d0 + mc
                if roster(n, d) > 0
                    cnt = cnt + 1;
                end
            end
            if cnt > mc
                return;
            end
        end
    end
    ok = 1;
end

function ok = slot_feasible(roster, tot, ...
        nights, n, d, s, unavail, maxn, par)
    % Nurse n can take shift s (1 day, 2
    % night) on day d of a partial roster.
    DD = size(roster, 2);
    ok = 0;
    if allowed_nr(n, d, unavail, par) == 0
        return;
    end
    if roster(n, d) ~= 0
        return;
    end
    if s == 1 && d > 1 && roster(n, d - 1) == 2
        return;
    end
    if s == 2 && d < DD && roster(n, d + 1) == 1
        return;
    end
    if tot(n) >= par(9)
        return;
    end
    if s == 2 && nights(n) >= maxn
        return;
    end
    mc = par(5);
    lo = max(1, d - mc);
    hi = min(d, DD - mc);
    for d0 = lo:hi
        cnt = 1;
        for dd = d0:d0 + mc
            if dd ~= d && roster(n, dd) > 0
                cnt = cnt + 1;
            end
        end
        if cnt > mc
            return;
        end
    end
    ok = 1;
end

function [flag, roster, evals] = greedy_nr( ...
        mode, senior, demD, demN, prefD, prefN, ...
        unavail, minn, maxn, par)
    N = length(senior);
    [DD, demDt, demNt, tgt] = setup_nr(demD, ...
        demN, par);
    % Slot list in scarcity order: senior
    % night, other night, senior day, other
    % day.  slot_sen = 1 bars juniors.
    slotd = zeros(1, 200);
    slots = zeros(1, 200);
    slot_sen = zeros(1, 200);
    nslot = 0;
    for d = 1:DD
        nslot = nslot + 1;
        slotd(nslot) = d;
        slots(nslot) = 2;
        slot_sen(nslot) = 1;
    end
    for d = 1:DD
        for t = 1:demNt(d) - 1
            nslot = nslot + 1;
            slotd(nslot) = d;
            slots(nslot) = 2;
            slot_sen(nslot) = 0;
        end
    end
    for d = 1:DD
        nslot = nslot + 1;
        slotd(nslot) = d;
        slots(nslot) = 1;
        slot_sen(nslot) = 1;
    end
    for d = 1:DD
        for t = 1:demDt(d) - 1
            nslot = nslot + 1;
            slotd(nslot) = d;
            slots(nslot) = 1;
            slot_sen(nslot) = 0;
        end
    end
    roster = zeros(N, DD);
    tot = zeros(1, N);
    nights = zeros(1, N);
    evals = 0;
    flag = 1;
    for t = 1:nslot
        d = slotd(t);
        s = slots(t);
        bestn = 0;
        bestscore = Inf;
        for n = 1:N
            if slot_sen(t) == 1 && senior(n) == 0
                % not a candidate, not counted
            else
                evals = evals + 1;
                if slot_feasible(roster, tot, ...
                        nights, n, d, s, unavail, ...
                        maxn, par) == 1
                    if s == 1
                        pref = prefD(n, d);
                    else
                        pref = prefN(n, d);
                    end
                    if mode == 1
                        score = pref;
                        if tot(n) < par(10)
                            score = score - 4;
                        end
                        if s == 2 && nights(n) < minn
                            score = score - 4;
                        end
                    elseif mode == 2
                        score = pref + 2 * tot(n);
                        if s == 2
                            score = score ...
                                + 3 * nights(n);
                        end
                    else
                        score = pref + tot(n);
                        if s == 2
                            score = score + par(1) ...
                                * (abs(nights(n) + 1 ...
                                - tgt) ...
                                - abs(nights(n) - tgt));
                        end
                    end
                    rem = 0;
                    for dd = 1:DD
                        if dd ~= d && roster(n, dd) ...
                                == 0 && allowed_nr(n, ...
                                dd, unavail, par) == 1
                            rem = rem + 1;
                        end
                    end
                    if par(10) - tot(n) > rem
                        score = score - 100;
                    end
                    if s == 2 && minn - nights(n) > rem
                        score = score - 100;
                    end
                    if score < bestscore
                        bestscore = score;
                        bestn = n;
                    end
                end
            end
        end
        if bestn == 0
            flag = 0;
            return;
        end
        roster(bestn, d) = s;
        tot(bestn) = tot(bestn) + 1;
        if s == 2
            nights(bestn) = nights(bestn) + 1;
        end
    end
    if hard_ok(roster, senior, demD, demN, ...
            unavail, minn, maxn, par) == 0
        flag = 0;
    end
end

function [roster, moves, evals] = ...
        local_search(roster, senior, demD, ...
        demN, prefD, prefN, unavail, minn, ...
        maxn, par)
    % Best-improvement swaps of two nurses'
    % states on one day.
    N = size(roster, 1);
    DD = size(roster, 2);
    [comp, cur] = cost_comp(roster, prefD, ...
        prefN, par);
    moves = 0;
    evals = 0;
    while 1
        bestval = cur;
        bestd = 0;
        bestn1 = 0;
        bestn2 = 0;
        for d = 1:DD
            for n1 = 1:N
                for n2 = n1 + 1:N
                    if roster(n1, d) ~= roster(n2, d)
                        evals = evals + 1;
                        tmp = roster(n1, d);
                        roster(n1, d) = roster(n2, d);
                        roster(n2, d) = tmp;
                        if hard_ok(roster, senior, ...
                                demD, demN, unavail, ...
                                minn, maxn, par) == 1
                            [comp, val] = cost_comp( ...
                                roster, prefD, prefN, ...
                                par);
                            if val < bestval
                                bestval = val;
                                bestd = d;
                                bestn1 = n1;
                                bestn2 = n2;
                            end
                        end
                        tmp = roster(n1, d);
                        roster(n1, d) = roster(n2, d);
                        roster(n2, d) = tmp;
                    end
                end
            end
        end
        if bestd == 0
            break;
        end
        tmp = roster(bestn1, bestd);
        roster(bestn1, bestd) = roster(bestn2, bestd);
        roster(bestn2, bestd) = tmp;
        cur = bestval;
        moves = moves + 1;
    end
end

function [flag, cost, roster, comp] = ...
        solve_nr(senior, demD, demN, prefD, ...
        prefN, unavail, minn, maxn, par, integer)
    % Exact rostering model.  integer = 1
    % solves the MILP with intlinprog;
    % integer = 0 its LP relaxation with
    % linprog and cost is the bound.
    % Infeasible: flag -2, cost -1,
    % components -1.
    N = length(senior);
    D = length(demD);
    [DD, demDt, demNt, tgt] = setup_nr(demD, ...
        demN, par);
    roster = zeros(N, DD);
    comp = [-1, -1];
    cost = -1;
    xidx = zeros(N, 2 * DD);
    nx = 0;
    for n = 1:N
        for d = 1:DD
            if allowed_nr(n, d, unavail, par) == 1
                for s = 1:2
                    nx = nx + 1;
                    xidx(n, (d - 1) * 2 + s) = nx;
                end
            end
        end
    end
    nvar = nx + N;
    f = zeros(nvar, 1);
    for n = 1:N
        for d = 1:DD
            base = d;
            if base > D
                base = base - D;
            end
            idx = xidx(n, (d - 1) * 2 + 1);
            if idx > 0
                f(idx) = par(2) * prefD(n, base);
            end
            idx = xidx(n, (d - 1) * 2 + 2);
            if idx > 0
                f(idx) = par(2) * prefN(n, base);
            end
        end
    end
    for n = 1:N
        f(nx + n) = par(1);
    end
    Aeq = zeros(2 * DD, nvar);
    beq = zeros(2 * DD, 1);
    for d = 1:DD
        for s = 1:2
            r = (d - 1) * 2 + s;
            if s == 1
                beq(r) = demDt(d);
            else
                beq(r) = demNt(d);
            end
            for n = 1:N
                idx = xidx(n, (d - 1) * 2 + s);
                if idx > 0
                    Aeq(r, idx) = 1;
                end
            end
        end
    end
    A = zeros(1200, nvar);
    b = zeros(1200, 1);
    nrow = 0;
    % senior requirement: -sum senior <= -req
    if par(7) > 0
        for d = 1:DD
            for s = 1:2
                nrow = nrow + 1;
                b(nrow) = -par(7);
                for n = 1:N
                    if senior(n) == 1
                        idx = xidx(n, (d - 1) * 2 + s);
                        if idx > 0
                            A(nrow, idx) = -1;
                        end
                    end
                end
            end
        end
    end
    for n = 1:N
        % one shift per day
        for d = 1:DD
            nrow = nrow + 1;
            b(nrow) = 1;
            for s = 1:2
                idx = xidx(n, (d - 1) * 2 + s);
                if idx > 0
                    A(nrow, idx) = 1;
                end
            end
        end
        % rest after night
        if par(6) == 1
            for d = 1:DD - 1
                nrow = nrow + 1;
                b(nrow) = 1;
                idx = xidx(n, (d - 1) * 2 + 2);
                if idx > 0
                    A(nrow, idx) = 1;
                end
                idx = xidx(n, d * 2 + 1);
                if idx > 0
                    A(nrow, idx) = 1;
                end
            end
        end
        % consecutive-day windows
        mc = par(5);
        for d0 = 1:DD - mc
            nrow = nrow + 1;
            b(nrow) = mc;
            for d = d0:d0 + mc
                for s = 1:2
                    idx = xidx(n, (d - 1) * 2 + s);
                    if idx > 0
                        A(nrow, idx) = 1;
                    end
                end
            end
        end
        % total shifts between mins and maxs
        nrow = nrow + 1;
        b(nrow) = par(9);
        for d = 1:DD
            for s = 1:2
                idx = xidx(n, (d - 1) * 2 + s);
                if idx > 0
                    A(nrow, idx) = 1;
                end
            end
        end
        nrow = nrow + 1;
        b(nrow) = -par(10);
        for d = 1:DD
            for s = 1:2
                idx = xidx(n, (d - 1) * 2 + s);
                if idx > 0
                    A(nrow, idx) = -1;
                end
            end
        end
        % night shifts between minn and maxn
        nrow = nrow + 1;
        b(nrow) = maxn;
        for d = 1:DD
            idx = xidx(n, (d - 1) * 2 + 2);
            if idx > 0
                A(nrow, idx) = 1;
            end
        end
        nrow = nrow + 1;
        b(nrow) = -minn;
        for d = 1:DD
            idx = xidx(n, (d - 1) * 2 + 2);
            if idx > 0
                A(nrow, idx) = -1;
            end
        end
        % deviation rows and fairness cut
        nrow = nrow + 1;
        b(nrow) = tgt;
        for d = 1:DD
            idx = xidx(n, (d - 1) * 2 + 2);
            if idx > 0
                A(nrow, idx) = 1;
            end
        end
        A(nrow, nx + n) = -1;
        nrow = nrow + 1;
        b(nrow) = -tgt;
        for d = 1:DD
            idx = xidx(n, (d - 1) * 2 + 2);
            if idx > 0
                A(nrow, idx) = -1;
            end
        end
        A(nrow, nx + n) = -1;
        fl = floor(tgt);
        ce = ceil(tgt);
        if ce > fl
            slope = ((ce - tgt) - (tgt - fl)) ...
                / (ce - fl);
            inter = (tgt - fl) - slope * fl;
            nrow = nrow + 1;
            b(nrow) = -inter;
            for d = 1:DD
                idx = xidx(n, (d - 1) * 2 + 2);
                if idx > 0
                    A(nrow, idx) = slope;
                end
            end
            A(nrow, nx + n) = -1;
        end
    end
    A = A(1:nrow, :);
    b = b(1:nrow);
    lb = zeros(nvar, 1);
    ub = ones(nvar, 1);
    for n = 1:N
        ub(nx + n) = 10;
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
    for n = 1:N
        for d = 1:DD
            for s = 1:2
                idx = xidx(n, (d - 1) * 2 + s);
                if idx > 0 && x(idx) > 0.5
                    roster(n, d) = s;
                end
            end
        end
    end
    [comp, cost] = cost_comp(roster, prefD, ...
        prefN, par);
end
