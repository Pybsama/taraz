% U-shaped assembly line balancing (ULBP-1) versus
% the straight line.  Straight-line balancing already
% lives in linebalance.m; this is its U-shaped
% neighbour (Miltenburg and Wijngaard 1994): the line
% folds back on itself, so the operator at station k
% works on the front side of the U, where workpieces
% enter, and on the back side, where they leave.  A
% station holding tasks of both kinds is a crossover
% station.  The question: at the same cycle time, how
% many stations does the fold save, and what does the
% saving do to idle time and line efficiency?
%
% Instance.  n = 12 assembly tasks, task times t(i)
% in minutes, immediate-precedence matrix P with
% P(p, i) = 1 when task p must finish before task i
% starts (tasks are numbered in topological order, so
% P is strictly upper triangular).  The line is
% available avail = 480 minutes per day and demand is
% 48 units per day, so the cycle time (takt) is
%   C = avail / demand = 10 minutes.
% ULBP-1: with this C, minimise the station count.
%
% Model.  In a U-line with K stations a workpiece
% meets the front sides in station order 1, 2, ...,
% K and then the back sides in reverse order K, ...,
% 2, 1.  A task assigned to the front of station k
% therefore sits at flow position k, and a task
% assigned to the back of station k at flow position
% 2K - k + 1.  An assignment is feasible when every
% task has exactly one station and side (side 1 =
% front, side 2 = back), the load of each station,
% front plus back, is at most C, and flow positions
% respect precedence: pos(p) <= pos(i) whenever
% P(p, i) = 1.  The straight line is the special case
% with every side forced to front.  Note what the
% fold buys: station 1 can hold the first task of
% the product on its front side and the last task on
% its back side, two tasks a straight line must put
% in its first and last stations, where each leaves
% the rest of the cycle idle.
%
% Lower bounds on the station count, valid for both
% layouts: LB1 = ceil(sum(t) / C) from work content,
% and ceil(CP / C) where CP is the critical-path
% length, the longest precedence chain of task
% times, since the chain tasks inside any one station
% still sum to at most C.  LB is the larger of the
% two.  A feasible solution meeting LB is therefore
% provably optimal; the witness checks exactly that
% for the U-line and proves the straight-line optimum
% separately by subset dynamic programming over task
% masks, a method none of the heuristics below uses.
%
% Four station-oriented heuristics are run.  Each
% opens stations 1, 2, ... in turn; at the open
% station it repeatedly adds the highest-ranked
% eligible task that still fits the remaining cycle
% time, and closes the station when nothing eligible
% fits.  Eligibility is where the layouts differ:
%   front candidate: every predecessor is already
%     assigned to a front side (an unassigned or
%     back-assigned predecessor would sit later in
%     flow order than this front slot);
%   back candidate (U-line only): every successor
%     is already assigned to a back side (an
%     unassigned successor can still take a later
%     station's back side or any front side, both
%     earlier in flow order than this back slot, but
%     a front-assigned successor would sit earlier
%     still, before this task).
% Sources start front-eligible and sinks
% back-eligible; a task can be both at once, and
% then the side with the higher score wins.  Two
% priority rules, ties by smaller task id, then
% front before back for the same task:
%   RPW: front score is the ranked positional weight
%     w(i) = t(i) plus the times of all transitive
%     successors; back score is the reverse weight
%     rw(i) = t(i) plus the times of all transitive
%     predecessors.  Each side ranks by the work
%     that side still has to unlock.
%   LCR: score is t(i) itself (largest candidate
%     rule) on both sides.
% The straight line runs the same procedure with the
% back side disabled.
%
% Every solution is scored by total idle time
% K*C - sum(t), line efficiency in percent
% 100*sum(t)/(K*C), balance delay in percent
% (100 - efficiency), smoothness index
% sqrt(sum_s (C - load(s))^2), and the station-type
% counts: crossover (both sides used), pure front,
% pure back.
%
% Sensitivity: the four heuristics and the bounds are
% re-run at cycle times 8, 9, 10, 11, 12 minutes
% (demands 60 down to 40 units per day), so the
% range over which the fold saves a station is read
% off directly.  The witness proves the exact optimum
% of both layouts at every one of these cycle times.
%
% Printed values, in order, one per line, %.10g:
%   n; avail; demand; C; total task time; LB1;
%   critical-path length CP; ceil(CP/C); LB; max(t);
%   t(1..n); P row by row (n*n); w(1..n); rw(1..n);
%   head(1..n), longest chain ending at i; tail(1..n),
%   longest chain starting at i.
%   Then four solution blocks at C, in the order
%   straight RPW, straight LCR, U RPW, U LCR, each:
%   K; station(1..n); side(1..n); per station s:
%   front load; back load; total load; then idle
%   time; efficiency percent; balance delay percent;
%   smoothness index; crossover stations; pure-front
%   stations; pure-back stations.
%   Then per cycle time in [8 9 10 11 12]: cycle
%   time; LB1; LB; K of straight RPW, straight LCR,
%   U RPW, U LCR; efficiency percent of straight
%   RPW; efficiency percent of U RPW; idle time of
%   straight RPW; idle time of U RPW.
%   Finally, U RPW against straight RPW at C:
%   stations saved; idle minutes saved per cycle;
%   efficiency gain in percentage points; operator
%   saving percent; crossover stations of U RPW;
%   front tasks of U RPW; back tasks of U RPW.

n = 12;
avail = 480;
demand = 48;
C = avail / demand;
t = [3 2 4 2 2 6 4 4 6 3 7 7];
P = [0 0 1 0 0 0 0 1 0 0 0 0;
     0 0 1 0 0 0 0 0 0 0 1 0;
     0 0 0 0 0 1 0 1 1 0 0 0;
     0 0 0 0 0 0 1 0 0 0 0 0;
     0 0 0 0 0 0 1 0 1 1 1 0;
     0 0 0 0 0 0 0 0 1 0 1 0;
     0 0 0 0 0 0 0 0 0 0 0 1;
     0 0 0 0 0 0 0 0 1 0 1 0;
     0 0 0 0 0 0 0 0 0 0 0 1;
     0 0 0 0 0 0 0 0 0 0 0 0;
     0 0 0 0 0 0 0 0 0 0 0 0;
     0 0 0 0 0 0 0 0 0 0 0 0];

total = sum(t);
LB1 = ceil(total / C);

% Transitive closure of P (reachability), Warshall.
R = P;
for k = 1:n
    for i = 1:n
        for j = 1:n
            if R(i, k) == 1 && R(k, j) == 1
                R(i, j) = 1;
            end
        end
    end
end
w = zeros(1, n);
rw = zeros(1, n);
for i = 1:n
    w(i) = t(i);
    rw(i) = t(i);
    for j = 1:n
        if R(i, j) == 1
            w(i) = w(i) + t(j);
        end
        if R(j, i) == 1
            rw(i) = rw(i) + t(j);
        end
    end
end

% Longest chains; ids are topological, so one pass
% forward gives head and one pass backward tail.
head = zeros(1, n);
for i = 1:n
    best = 0;
    for p = 1:n
        if P(p, i) == 1 && head(p) > best
            best = head(p);
        end
    end
    head(i) = t(i) + best;
end
tail = zeros(1, n);
for i = n:-1:1
    best = 0;
    for s = 1:n
        if P(i, s) == 1 && tail(s) > best
            best = tail(s);
        end
    end
    tail(i) = t(i) + best;
end
CP = max(head);
LB = max(LB1, ceil(CP / C));

fprintf('%.10g\n', n);
fprintf('%.10g\n', avail);
fprintf('%.10g\n', demand);
fprintf('%.10g\n', C);
fprintf('%.10g\n', total);
fprintf('%.10g\n', LB1);
fprintf('%.10g\n', CP);
fprintf('%.10g\n', ceil(CP / C));
fprintf('%.10g\n', LB);
fprintf('%.10g\n', max(t));
for i = 1:n
    fprintf('%.10g\n', t(i));
end
for i = 1:n
    for j = 1:n
        fprintf('%.10g\n', P(i, j));
    end
end
for i = 1:n
    fprintf('%.10g\n', w(i));
end
for i = 1:n
    fprintf('%.10g\n', rw(i));
end
for i = 1:n
    fprintf('%.10g\n', head(i));
end
for i = 1:n
    fprintf('%.10g\n', tail(i));
end

% Four heuristics at C: mode 1 straight, 2 U-line;
% rule 1 RPW, 2 LCR.
modes = [1 1 2 2];
rules = [1 2 1 2];
Ks = zeros(1, 4);
idles = zeros(1, 4);
effs = zeros(1, 4);
cross = zeros(1, 4);
nfront = zeros(1, 4);
nback = zeros(1, 4);
for h = 1:4
    [K, station, side] = balance(t, P, C, modes(h), ...
                                 rules(h), w, rw);
    Ks(h) = K;
    [idle, eff, cr, nf, nb] = print_solution( ...
        t, station, side, K, C);
    idles(h) = idle;
    effs(h) = eff;
    cross(h) = cr;
    nfront(h) = nf;
    nback(h) = nb;
end

% Sensitivity over cycle time.
for Cval = [8 9 10 11 12]
    lb1 = ceil(total / Cval);
    lb = max(lb1, ceil(CP / Cval));
    fprintf('%.10g\n', Cval);
    fprintf('%.10g\n', lb1);
    fprintf('%.10g\n', lb);
    kh = zeros(1, 4);
    for h = 1:4
        [K, station, side] = balance(t, P, Cval, ...
            modes(h), rules(h), w, rw);
        kh(h) = K;
        fprintf('%.10g\n', K);
    end
    fprintf('%.10g\n', 100 * total / (kh(1) * Cval));
    fprintf('%.10g\n', 100 * total / (kh(3) * Cval));
    fprintf('%.10g\n', kh(1) * Cval - total);
    fprintf('%.10g\n', kh(3) * Cval - total);
end

% U RPW (h = 3) against straight RPW (h = 1) at C.
fprintf('%.10g\n', Ks(1) - Ks(3));
fprintf('%.10g\n', idles(1) - idles(3));
fprintf('%.10g\n', effs(3) - effs(1));
fprintf('%.10g\n', 100 * (Ks(1) - Ks(3)) / Ks(1));
fprintf('%.10g\n', cross(3));
fprintf('%.10g\n', nfront(3));
fprintf('%.10g\n', nback(3));

function [K, station, side] = balance(t, P, C, mode, ...
                                      rule, w, rw)
    % Station-oriented heuristic.  mode 1 = straight
    % line (front side only), mode 2 = U-line;
    % rule 1 = RPW / reverse RPW, rule 2 = LCR.
    n = length(t);
    station = zeros(1, n);
    side = zeros(1, n);
    assigned = 0;
    K = 0;
    while assigned < n && K < 50
        K = K + 1;
        load = 0;
        while 1
            best_i = 0;
            best_side = 0;
            best_score = -1;
            for i = 1:n
                if station(i) == 0 && load + t(i) <= C
                    % front candidate?
                    ok = 1;
                    for p = 1:n
                        if P(p, i) == 1 && ...
                                side(p) ~= 1
                            ok = 0;
                        end
                    end
                    if ok == 1
                        if rule == 1
                            score = w(i);
                        else
                            score = t(i);
                        end
                        if score > best_score
                            best_score = score;
                            best_i = i;
                            best_side = 1;
                        end
                    end
                    % back candidate (U-line only)?
                    if mode == 2
                        ok = 1;
                        for s = 1:n
                            if P(i, s) == 1 && ...
                                    side(s) ~= 2
                                ok = 0;
                            end
                        end
                        if ok == 1
                            if rule == 1
                                score = rw(i);
                            else
                                score = t(i);
                            end
                            if score > best_score
                                best_score = score;
                                best_i = i;
                                best_side = 2;
                            end
                        end
                    end
                end
            end
            if best_i == 0
                break;
            end
            station(best_i) = K;
            side(best_i) = best_side;
            load = load + t(best_i);
            assigned = assigned + 1;
        end
    end
end

function [idle, eff, crossover, nfront, nback] = ...
        print_solution(t, station, side, K, C)
    n = length(t);
    total = sum(t);
    frontload = zeros(1, K);
    backload = zeros(1, K);
    nfront = 0;
    nback = 0;
    for i = 1:n
        if side(i) == 1
            frontload(station(i)) = ...
                frontload(station(i)) + t(i);
            nfront = nfront + 1;
        else
            backload(station(i)) = ...
                backload(station(i)) + t(i);
            nback = nback + 1;
        end
    end
    idle = K * C - total;
    eff = 100 * total / (K * C);
    smooth = 0;
    crossover = 0;
    purefront = 0;
    pureback = 0;
    for s = 1:K
        load = frontload(s) + backload(s);
        smooth = smooth + (C - load)^2;
        if frontload(s) > 0 && backload(s) > 0
            crossover = crossover + 1;
        elseif frontload(s) > 0
            purefront = purefront + 1;
        else
            pureback = pureback + 1;
        end
    end
    smooth = sqrt(smooth);
    fprintf('%.10g\n', K);
    for i = 1:n
        fprintf('%.10g\n', station(i));
    end
    for i = 1:n
        fprintf('%.10g\n', side(i));
    end
    for s = 1:K
        fprintf('%.10g\n', frontload(s));
        fprintf('%.10g\n', backload(s));
        fprintf('%.10g\n', frontload(s) + backload(s));
    end
    fprintf('%.10g\n', idle);
    fprintf('%.10g\n', eff);
    fprintf('%.10g\n', 100 - eff);
    fprintf('%.10g\n', smooth);
    fprintf('%.10g\n', crossover);
    fprintf('%.10g\n', purefront);
    fprintf('%.10g\n', pureback);
end
