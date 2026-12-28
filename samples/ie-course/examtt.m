% Exam timetabling with seat capacity: how
% many exam slots does a faculty need when
% exams sharing students cannot share a
% slot and each slot seats at most cap
% students in total?  Exact optimum by
% backtracking search against the clique
% and seat-count lower bounds, six greedy
% heuristics, a peak-load lexicographic
% refinement, and sensitivity to capacity,
% enrollment growth, dropping one exam and
% adding one conflict, each re-solved
% exactly.
%
% Model.  n = 18 exams; an edge joins two
% exams with common students (a conflict:
% they may not sit in the same slot).
% Exam i seats enr(i) students.  A slot is
% an independent set in the conflict graph
% whose enrollments sum to at most
% cap = 500.  Decision: assign every exam
% to a slot, minimising the number of
% slots used.  This is graph colouring
% with a knapsack constraint on every
% colour class; neither constraint alone
% decides it here.
%
% Lower bounds.  (i) Clique: pairwise
% conflicting exams need pairwise distinct
% slots, so slots >= omega, the size of a
% largest clique (exact branch and bound).
% (ii) Seats: slots >= ceil(total/cap).
% (iii) The heaviest independent set (exact
% branch and bound) bounds what one slot
% could ever hold without the seat cap;
% it exceeds cap here, so the cap binds
% inside independent sets, not only across
% them.  The chromatic number without the
% cap is also solved exactly, to price the
% cap itself.
%
% Exact solver.  For a given k, feasibility
% is decided by backtracking: exams are
% placed in decreasing-degree order (ties
% to the smaller index), each into the
% lowest-numbered slot that has no
% conflicting exam already placed and room
% for its enrollment, with the symmetry
% rule that only one empty slot is ever
% tried.  The search is exhaustive, so a
% "no" is a proof; node counts (recursive
% calls) are printed as search effort.
% The optimum is the first feasible k from
% the combined lower bound upward.  Among
% optimal timetables the peak slot load is
% then minimised exactly by re-solving
% feasibility with the cap tightened in
% steps of 10 (enrollments are multiples
% of 10) from ceil(total/k) upward.
% The number of optimal timetables is
% counted exactly under the same symmetry
% rule (slot labels by first use in the
% placement order), so each unlabelled
% partition into k feasible slots counts
% once.
%
% Heuristics, all first-fit (lowest slot
% with no conflict and room), differing
% only in placement order: H1 natural
% order 1..n; H2 decreasing degree
% (Welsh-Powell); H3 decreasing
% enrollment; H4 increasing degree;
% H5 decreasing degree per student;
% H6 DSATUR (next exam = most distinct
% slots already used by its neighbours,
% ties to larger degree then smaller
% index).  Gaps are slots over the exact
% optimum.
%
% Instance.  Synthetic, chosen for this
% workflow, not measured: 18 exams, 63
% conflicts, enrollments 40..180 summing
% to 1970, cap 500.  It was selected so
% that both lower bounds read 4 yet the
% optimum is 5 -- the interaction of the
% two constraints, not either alone, costs
% the fifth slot -- and so that the greedy
% rules separate.  A teaching instance,
% not a typical-case estimate.
%
% Sensitivity, each point re-solved
% exactly: cap in 350..800; enrollments
% scaled by 0.8..1.2 (rounded); each single
% exam dropped in turn; and every single
% added conflict (each non-edge in turn)
% tested for whether it raises the optimum.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: n, cap, edge count, total
%     enrollment;
%   enrollments (n), degrees (n),
%     adjacency matrix row by row (n*n);
%   derived: density, mean degree, max
%     degree, min degree;
%   bounds: clique size, clique members
%     padded with 0 to 6, seat bound,
%     combined bound, heaviest independent
%     set weight, its size, its members
%     padded with 0 to 8;
%   no-capacity colouring: chromatic
%     number, search nodes at that k,
%     colouring (n), slot loads padded
%     with 0 to 7;
%   capacitated optimum: per k tried from
%     the combined bound: k, feasible flag,
%     nodes; then optimum k, colouring (n),
%     loads padded to 7, peak load, sum of
%     squared loads, seat utilisation
%     total/(k*cap), slack per slot padded
%     to 7;
%   peak refinement: per tightened cap P
%     from ceil(total/k) rounded up to 10,
%     step 10, to cap: P, feasible flag,
%     nodes; then peak optimum, its
%     colouring (n), loads padded to 7,
%     sum of squared loads;
%   counts: canonical optimal timetables
%     at k, canonical timetables at k-1;
%   per heuristic H1..H6: slots, gap in
%     slots, gap %, peak load, colouring
%     (n), loads padded to 7;
%   capacity sweep, per cap: cap, seat
%     bound, optimum k, total search nodes
%     over k tried, peak load of the
%     timetable found;
%   enrollment sweep, per scale: scale,
%     total, seat bound, optimum k;
%   drop-one sweep, per exam: exam,
%     optimum k without it, flag whether
%     that is below the full optimum;
%   added-conflict robustness: non-edge
%     count, how many single added conflicts
%     raise the optimum, how many leave it.

n = 18;
cap = 500;
enr = [80, 140, 50, 80, 40, 180, 50, 160, ...
    110, 110, 110, 170, 120, 80, 70, 120, ...
    180, 120];
eu = [1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, ...
    2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, ...
    4, 4, 4, 5, 5, 5, 5, 6, 6, 6, 6, 6, 6, ...
    6, 7, 7, 7, 7, 7, 7, 8, 8, 8, 9, 9, 9, ...
    9, 10, 11, 11, 12, 12, 12, 13, 13, 14, ...
    14, 16];
ev = [2, 3, 4, 9, 12, 13, 14, 17, 4, 5, 6, ...
    8, 9, 13, 15, 17, 18, 4, 8, 9, 13, 17, ...
    5, 6, 7, 8, 12, 17, 6, 11, 16, 18, 7, 9, ...
    10, 11, 12, 13, 15, 11, 13, 14, 15, 17, ...
    18, 12, 13, 17, 13, 14, 16, 17, 12, 13, ...
    18, 13, 14, 17, 15, 16, 16, 18, 17];
nedges = length(eu);
adj = zeros(n, n);
for e = 1:nedges
    adj(eu(e), ev(e)) = 1;
    adj(ev(e), eu(e)) = 1;
end
deg = zeros(1, n);
for i = 1:n
    deg(i) = sum(adj(i, :));
end
total = sum(enr);

fprintf('%.10g\n', n);
fprintf('%.10g\n', cap);
fprintf('%.10g\n', nedges);
fprintf('%.10g\n', total);
for i = 1:n
    fprintf('%.10g\n', enr(i));
end
for i = 1:n
    fprintf('%.10g\n', deg(i));
end
for i = 1:n
    for j = 1:n
        fprintf('%.10g\n', adj(i, j));
    end
end
fprintf('%.10g\n', 2 * nedges / (n * (n - 1)));
fprintf('%.10g\n', mean(deg));
fprintf('%.10g\n', max(deg));
fprintf('%.10g\n', min(deg));

% --- exact bounds ------------------------------
[omega, clique] = max_clique(adj, 1:n, [], ...
    0, []);
clique = sort(clique);
fprintf('%.10g\n', omega);
for i = 1:6
    if i <= length(clique)
        fprintf('%.10g\n', clique(i));
    else
        fprintf('%.10g\n', 0);
    end
end
seatlb = ceil(total / cap);
lb = max(omega, seatlb);
fprintf('%.10g\n', seatlb);
fprintf('%.10g\n', lb);
[mwisw, mwisset] = max_indep(adj, enr, 1:n, ...
    [], 0, 0, []);
mwisset = sort(mwisset);
fprintf('%.10g\n', mwisw);
fprintf('%.10g\n', length(mwisset));
for i = 1:8
    if i <= length(mwisset)
        fprintf('%.10g\n', mwisset(i));
    else
        fprintf('%.10g\n', 0);
    end
end

order = order_by(deg, -1);

% --- chromatic number without the cap ----------
k = omega;
while 1
    [ok, col, nodes] = feasible(adj, enr, ...
        1e9, k, order);
    if ok
        break;
    end
    k = k + 1;
end
fprintf('%.10g\n', k);
fprintf('%.10g\n', nodes);
for i = 1:n
    fprintf('%.10g\n', col(i));
end
loads = slot_loads(col, enr, 7);
for i = 1:7
    fprintf('%.10g\n', loads(i));
end

% --- capacitated optimum -----------------------
k = lb;
while 1
    [ok, col, nodes] = feasible(adj, enr, cap, ...
        k, order);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', ok);
    fprintf('%.10g\n', nodes);
    if ok
        break;
    end
    k = k + 1;
end
optk = k;
fprintf('%.10g\n', optk);
for i = 1:n
    fprintf('%.10g\n', col(i));
end
loads = slot_loads(col, enr, 7);
for i = 1:7
    fprintf('%.10g\n', loads(i));
end
fprintf('%.10g\n', max(loads));
fprintf('%.10g\n', sum(loads .* loads));
fprintf('%.10g\n', total / (optk * cap));
for i = 1:7
    if i <= optk
        fprintf('%.10g\n', cap - loads(i));
    else
        fprintf('%.10g\n', 0);
    end
end

% --- peak-load lexicographic refinement --------
pstart = ceil(total / optk / 10) * 10;
peakopt = cap;
peakcol = col;
for P = pstart:10:cap
    [ok, pcol, nodes] = feasible(adj, enr, P, ...
        optk, order);
    fprintf('%.10g\n', P);
    fprintf('%.10g\n', ok);
    fprintf('%.10g\n', nodes);
    if ok && peakopt == cap
        peakopt = P;
        peakcol = pcol;
    end
end
fprintf('%.10g\n', peakopt);
for i = 1:n
    fprintf('%.10g\n', peakcol(i));
end
ploads = slot_loads(peakcol, enr, 7);
for i = 1:7
    fprintf('%.10g\n', ploads(i));
end
fprintf('%.10g\n', sum(ploads .* ploads));

% --- exact counts of timetables ----------------
cnt = count_sols(adj, enr, cap, optk, order, ...
    1, zeros(1, n), zeros(1, optk));
fprintf('%.10g\n', cnt);
cntm = count_sols(adj, enr, cap, optk - 1, ...
    order, 1, zeros(1, n), zeros(1, optk - 1));
fprintf('%.10g\n', cntm);

% --- heuristics --------------------------------
orders = zeros(5, n);
orders(1, :) = 1:n;
orders(2, :) = order;
orders(3, :) = order_by(enr, -1);
orders(4, :) = order_by(deg, 1);
orders(5, :) = order_by(deg ./ enr, -1);
for h = 1:6
    if h <= 5
        hcol = greedy(adj, enr, cap, ...
            orders(h, :));
    else
        hcol = dsatur(adj, enr, cap, deg);
    end
    hk = max(hcol);
    hloads = slot_loads(hcol, enr, 7);
    fprintf('%.10g\n', hk);
    fprintf('%.10g\n', hk - optk);
    fprintf('%.10g\n', 100 * (hk - optk) / optk);
    fprintf('%.10g\n', max(hloads));
    for i = 1:n
        fprintf('%.10g\n', hcol(i));
    end
    for i = 1:7
        fprintf('%.10g\n', hloads(i));
    end
end

% --- capacity sweep, exact each point ----------
capvals = [350, 400, 450, 500, 550, 600, ...
    700, 800];
for i = 1:8
    cval = capvals(i);
    slb = ceil(total / cval);
    kk = max(omega, slb);
    tnodes = 0;
    while 1
        [ok, ccol, nodes] = feasible(adj, enr, ...
            cval, kk, order);
        tnodes = tnodes + nodes;
        if ok
            break;
        end
        kk = kk + 1;
    end
    cloads = slot_loads(ccol, enr, kk);
    fprintf('%.10g\n', cval);
    fprintf('%.10g\n', slb);
    fprintf('%.10g\n', kk);
    fprintf('%.10g\n', tnodes);
    fprintf('%.10g\n', max(cloads));
end

% --- enrollment-growth sweep -------------------
scales = [0.8, 0.9, 1.0, 1.1, 1.2];
for i = 1:5
    enr2 = round(enr * scales(i));
    tot2 = sum(enr2);
    slb = ceil(tot2 / cap);
    kk = max(omega, slb);
    while 1
        [ok, ccol, nodes] = feasible(adj, enr2, ...
            cap, kk, order);
        if ok
            break;
        end
        kk = kk + 1;
    end
    fprintf('%.10g\n', scales(i));
    fprintf('%.10g\n', tot2);
    fprintf('%.10g\n', slb);
    fprintf('%.10g\n', kk);
end

% --- drop-one-exam sweep -----------------------
for r = 1:n
    keep = [1:r - 1, r + 1:n];
    adj2 = adj(keep, keep);
    enr2 = enr(keep);
    deg2 = zeros(1, n - 1);
    for i = 1:n - 1
        deg2(i) = sum(adj2(i, :));
    end
    order2 = order_by(deg2, -1);
    kk = 1;
    while 1
        [ok, ccol, nodes] = feasible(adj2, ...
            enr2, cap, kk, order2);
        if ok
            break;
        end
        kk = kk + 1;
    end
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', kk);
    fprintf('%.10g\n', kk < optk);
end

% --- added-conflict robustness -----------------
nonedges = 0;
raising = 0;
for i = 1:n
    for j = i + 1:n
        if adj(i, j) == 0
            nonedges = nonedges + 1;
            adj2 = adj;
            adj2(i, j) = 1;
            adj2(j, i) = 1;
            [ok, ccol, nodes] = feasible(adj2, ...
                enr, cap, optk, order);
            if ok == 0
                raising = raising + 1;
            end
        end
    end
end
fprintf('%.10g\n', nonedges);
fprintf('%.10g\n', raising);
fprintf('%.10g\n', nonedges - raising);

function ord = order_by(key, dir)
    % Selection order by key; dir = -1 for
    % decreasing, 1 for increasing; ties keep
    % the smaller index first.
    m = length(key);
    ord = zeros(1, m);
    used = zeros(1, m);
    for t = 1:m
        best = 0;
        for i = 1:m
            if used(i) == 0
                if best == 0 || dir * key(i) ...
                        < dir * key(best)
                    best = i;
                end
            end
        end
        ord(t) = best;
        used(best) = 1;
    end
end

function loads = slot_loads(col, enr, width)
    loads = zeros(1, width);
    for i = 1:length(col)
        loads(col(i)) = loads(col(i)) + enr(i);
    end
end

function col = greedy(adj, enr, cap, ord)
    % First-fit: lowest slot with no placed
    % conflicting exam and room to seat.
    m = length(enr);
    col = zeros(1, m);
    load = zeros(1, m);
    for t = 1:m
        v = ord(t);
        c = 1;
        while 1
            bad = 0;
            if load(c) + enr(v) > cap
                bad = 1;
            end
            for u = 1:m
                if col(u) == c && adj(v, u) == 1
                    bad = 1;
                end
            end
            if bad == 0
                break;
            end
            c = c + 1;
        end
        col(v) = c;
        load(c) = load(c) + enr(v);
    end
end

function col = dsatur(adj, enr, cap, deg)
    % DSATUR: next exam has the most distinct
    % slots among placed neighbours; ties to
    % larger degree, then smaller index.
    % Placement itself is first-fit.
    m = length(enr);
    col = zeros(1, m);
    load = zeros(1, m);
    for t = 1:m
        v = 0;
        vsat = -1;
        vdeg = -1;
        for i = 1:m
            if col(i) == 0
                seen = zeros(1, m);
                sat = 0;
                for u = 1:m
                    if adj(i, u) == 1 && col(u) > 0 ...
                            && seen(col(u)) == 0
                        seen(col(u)) = 1;
                        sat = sat + 1;
                    end
                end
                if sat > vsat || (sat == vsat ...
                        && deg(i) > vdeg)
                    v = i;
                    vsat = sat;
                    vdeg = deg(i);
                end
            end
        end
        c = 1;
        while 1
            bad = 0;
            if load(c) + enr(v) > cap
                bad = 1;
            end
            for u = 1:m
                if col(u) == c && adj(v, u) == 1
                    bad = 1;
                end
            end
            if bad == 0
                break;
            end
            c = c + 1;
        end
        col(v) = c;
        load(c) = load(c) + enr(v);
    end
end

function [ok, col, nodes] = feasible(adj, enr, ...
        cap, k, ord)
    [ok, col, nodes] = bt(adj, enr, cap, k, ...
        ord, 1, zeros(1, length(enr)), ...
        zeros(1, k));
end

function [ok, col, nodes] = bt(adj, enr, cap, ...
        k, ord, t, col, load)
    % Exhaustive backtracking.  Exams are
    % placed in ord order; slots are tried
    % low to high; only one empty slot is
    % tried (slot labels are interchangeable
    % until first used).  nodes counts
    % recursive calls including this one.
    m = length(enr);
    nodes = 1;
    if t > m
        ok = 1;
        return;
    end
    v = ord(t);
    ok = 0;
    triedempty = 0;
    for c = 1:k
        if load(c) + enr(v) > cap
            continue;
        end
        if load(c) == 0
            if triedempty == 1
                continue;
            end
            triedempty = 1;
        end
        bad = 0;
        for u = 1:m
            if col(u) == c && adj(v, u) == 1
                bad = 1;
            end
        end
        if bad == 1
            continue;
        end
        col(v) = c;
        load(c) = load(c) + enr(v);
        [ok2, col2, nodes2] = bt(adj, enr, cap, ...
            k, ord, t + 1, col, load);
        nodes = nodes + nodes2;
        if ok2 == 1
            ok = 1;
            col = col2;
            return;
        end
        col(v) = 0;
        load(c) = load(c) - enr(v);
    end
end

function cnt = count_sols(adj, enr, cap, k, ...
        ord, t, col, load)
    % Count of complete assignments under the
    % one-empty-slot symmetry rule: each
    % unlabelled partition into at most k
    % feasible slots counts once.
    m = length(enr);
    if t > m
        cnt = 1;
        return;
    end
    v = ord(t);
    cnt = 0;
    triedempty = 0;
    for c = 1:k
        if load(c) + enr(v) > cap
            continue;
        end
        if load(c) == 0
            if triedempty == 1
                continue;
            end
            triedempty = 1;
        end
        bad = 0;
        for u = 1:m
            if col(u) == c && adj(v, u) == 1
                bad = 1;
            end
        end
        if bad == 1
            continue;
        end
        col(v) = c;
        load(c) = load(c) + enr(v);
        cnt = cnt + count_sols(adj, enr, cap, ...
            k, ord, t + 1, col, load);
        col(v) = 0;
        load(c) = load(c) - enr(v);
    end
end

function [best, bestset] = max_clique(adj, ...
        cand, cur, best, bestset)
    % Exact largest clique by include/exclude
    % branching with the bound
    % |cur| + |cand| <= best.
    if isempty(cand)
        if length(cur) > best
            best = length(cur);
            bestset = cur;
        end
        return;
    end
    if length(cur) + length(cand) <= best
        return;
    end
    v = cand(1);
    rest = cand(2:length(cand));
    cand2 = [];
    for i = 1:length(rest)
        if adj(v, rest(i)) == 1
            cand2 = [cand2, rest(i)];
        end
    end
    [best, bestset] = max_clique(adj, cand2, ...
        [cur, v], best, bestset);
    [best, bestset] = max_clique(adj, rest, ...
        cur, best, bestset);
end

function [best, bestset] = max_indep(adj, enr, ...
        cand, cur, curw, best, bestset)
    % Exact heaviest independent set by
    % include/exclude branching with the bound
    % curw + sum of candidate weights <= best.
    if isempty(cand)
        if curw > best
            best = curw;
            bestset = cur;
        end
        return;
    end
    bound = curw;
    for i = 1:length(cand)
        bound = bound + enr(cand(i));
    end
    if bound <= best
        return;
    end
    v = cand(1);
    rest = cand(2:length(cand));
    cand2 = [];
    for i = 1:length(rest)
        if adj(v, rest(i)) == 0
            cand2 = [cand2, rest(i)];
        end
    end
    [best, bestset] = max_indep(adj, enr, ...
        cand2, [cur, v], curw + enr(v), best, ...
        bestset);
    [best, bestset] = max_indep(adj, enr, ...
        rest, cur, curw, best, bestset);
end
