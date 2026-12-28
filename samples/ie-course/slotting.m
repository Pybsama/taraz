% Warehouse slotting: dedicated storage assignment of
% 12 SKUs to 12 forward pick slots, minimising daily
% travel, and where the textbook rules lose.
%
% SYNTHETIC DATA (invented for teaching, labelled as
% such).  Per SKU i: f(i) order picks per day, V(i)
% required cube in m^3 (max inventory x unit cube),
% T(i) cube throughput in m^3/day (daily demand x unit
% cube).  Per slot j: d(j) one-way distance in metres
% from the I/O point, C(j) cube capacity in m^3.
% A SKU fits a slot only if C(j) >= V(i).  Daily cost
% of SKU i in slot j, in weighted metres/day:
%   K(i,j) = 2*d(j) * ( f(i) + wr * T(i)/C(j) )
% Pick trips: f(i) round trips.  Restock trips from
% reserve: the slot holds C(j) m^3 and T(i) m^3/day
% flows through it, so T(i)/C(j) restocks/day; each
% restock metre is weighted wr = 5 pick metres
% (forklift, heavier, slower cycle).  One SKU per
% slot, one slot per SKU: a linear assignment problem.
%
% Method in this script: exact optimum by the
% Hungarian algorithm (potentials form, O(n^3)) with a
% big-M for infeasible pairs.  The witness solves the
% same instance independently with scipy
% linear_sum_assignment AND a HiGHS MILP, and brute-
% forces a 8-SKU sub-instance over all 8! permutations.
%
% Heuristics, each assigning in a priority order to
% the nearest feasible free slot: popularity (f desc),
% COI cube-per-order index (V/f asc, the textbook
% rule), cube (V desc), throughput (T desc); then
% best-improvement pairwise-swap local search from
% each.  Also: cheapest-pair greedy (repeatedly take
% the cheapest feasible remaining pair), the current
% layout (a given feasible permutation), and a lower
% bound from relaxing the fit constraint C(j) >= V(i).
%
% The structural traps, with numbers:
% (1) COI and popularity both land about 8.4-8.5%
%     above optimum: COI ranks by cube per order but
%     ignores that a big slot also cuts restock trips
%     (the T/C term) and that fit constraints waste
%     near slots on small SKUs.  Swap local search
%     from either reaches the optimum here, but from
%     cube/throughput starts it stalls 1.3-1.5% above:
%     a swap-local optimum need not be global.
% (2) Cheapest-pair greedy completes 11 of 12 pairs
%     and then strands SKU 2 (V = 1.79) with slot 11
%     (C = 1.74): locally cheapest pairs can paint the
%     assignment into infeasibility.  Greedy without a
%     feasibility check is not even a heuristic.  The
%     same failure hits COI itself when capacities
%     shrink x0.9 (scenario 3, gap printed as -1):
%     the exact optimum still exists there.
% (3) The current layout costs about 40% more travel
%     than optimum; re-slotting is worth roughly
%     20,000 weighted metres/day on this instance.
%
% Sensitivity: restock weight wr in [0 2.5 5 10]
% (wr = 0 is the pure pick-travel problem textbook
% COI was derived for); scenarios: top-4 pick rates
% x1.5, slot capacities x1.25 and x0.9, distances
% compressed d -> 0.6d+4, pick rates flattened to
% their mean.  Each scenario re-solves exactly and
% reports the optimum, how many SKUs change slot vs
% the base optimum, and the COI heuristic gap there.
%
% Printed values, in order (207 numbers): n; wr; per
% SKU f; V; T; COI=V/f.  Per slot d; C.  Optimum:
% total; pick part; restock part; restock trips/day;
% wasted cube sum(C-V); sum V; sum C.  Per SKU:
% assigned slot; K(i,slot).  Per heuristic in order
% popularity, COI, cube, throughput: cost; gap %.
% Per swap-improved heuristic, same order: cost;
% gap %; swaps made.  COI assignment (12 slots);
% swap-from-COI assignment (12).  Cheapest-pair
% greedy: feasible flag; pairs completed.  Current
% layout: cost; gap %; assignment (12).  Relaxation
% lower bound; optimum gap over LB %.  Per wr in
% [0 2.5 5 10]: wr; optimum; changed SKUs; COI gap %.
% Per scenario 1..5 as above: code; optimum; changed
% SKUs; COI gap % (-1 if COI greedy is infeasible).  Residuals: |total-(pick+restock)|;
% max(V(i)-C(slot_i)); sum of assigned slots; sum of
% squared assigned slots.  One number per line, %.10g.

n = 12;
wr = 5;
f = [125 120 110 105 80 75 50 48 44 38 30 28];
V = [0.57 1.79 2.28 0.97 2.06 1.68 1.61 0.81 ...
     2.63 0.92 1.10 1.21];
T = [5.13 11.23 11.95 6.48 8.53 11.12 3.05 10.90 ...
     9.21 10.72 1.89 4.17];
d = [5 7 9 20 23 28 32 35 42 45 55 62];
C = [2.49 1.11 1.31 2.07 2.66 1.55 3.56 1.10 ...
     2.61 3.40 1.74 2.86];
cur = [6 1 12 11 9 7 4 8 5 3 2 10];

fprintf('%.10g\n', n);
fprintf('%.10g\n', wr);
for i = 1:n
    fprintf('%.10g\n', f(i));
    fprintf('%.10g\n', V(i));
    fprintf('%.10g\n', T(i));
    fprintf('%.10g\n', V(i) / f(i));
end
for j = 1:n
    fprintf('%.10g\n', d(j));
    fprintf('%.10g\n', C(j));
end

K = buildK(f, V, T, d, C, wr, 1);
[optA, opt] = hungAssign(K);
pickPart = 0;
restPart = 0;
trips = 0;
wasted = 0;
maxViol = -1e9;
for i = 1:n
    j = optA(i);
    pickPart = pickPart + 2 * d(j) * f(i);
    restPart = restPart + 2 * d(j) * wr * T(i) / C(j);
    trips = trips + T(i) / C(j);
    wasted = wasted + C(j) - V(i);
    maxViol = max(maxViol, V(i) - C(j));
end
fprintf('%.10g\n', opt);
fprintf('%.10g\n', pickPart);
fprintf('%.10g\n', restPart);
fprintf('%.10g\n', trips);
fprintf('%.10g\n', wasted);
fprintf('%.10g\n', sum(V));
fprintf('%.10g\n', sum(C));
for i = 1:n
    fprintf('%.10g\n', optA(i));
    fprintf('%.10g\n', K(i, optA(i)));
end

% Heuristics: priority order, nearest feasible slot.
[sf, ordPop] = sort(f, 'descend');
[sc, ordCoi] = sort(V ./ f);
[sv, ordCube] = sort(V, 'descend');
[st, ordTput] = sort(T, 'descend');
ords = [ordPop; ordCoi; ordCube; ordTput];
heurA = zeros(4, n);
swapA = zeros(4, n);
for h = 1:4
    [a, okH] = greedyAssign(ords(h, :), V, d, C);
    heurA(h, :) = a;
    cst = assignCost(a, K);
    fprintf('%.10g\n', cst);
    fprintf('%.10g\n', (cst / opt - 1) * 100);
end
for h = 1:4
    [a, nsw] = swapImprove(heurA(h, :), K, V, C);
    swapA(h, :) = a;
    cst = assignCost(a, K);
    fprintf('%.10g\n', cst);
    fprintf('%.10g\n', (cst / opt - 1) * 100);
    fprintf('%.10g\n', nsw);
end
for i = 1:n
    fprintf('%.10g\n', heurA(2, i));
end
for i = 1:n
    fprintf('%.10g\n', swapA(2, i));
end

% Cheapest-pair greedy: no feasibility lookahead.
rowUsed = zeros(1, n);
colUsed = zeros(1, n);
done = 0;
for step = 1:n
    best = 1e18;
    bi = 0;
    bj = 0;
    for i = 1:n
        if rowUsed(i) == 0
            for j = 1:n
                if colUsed(j) == 0 && C(j) >= V(i) ...
                        && K(i, j) < best
                    best = K(i, j);
                    bi = i;
                    bj = j;
                end
            end
        end
    end
    if bi == 0
        break;
    end
    rowUsed(bi) = 1;
    colUsed(bj) = 1;
    done = done + 1;
end
fprintf('%.10g\n', done == n);
fprintf('%.10g\n', done);

% Current layout.
cst = assignCost(cur, K);
fprintf('%.10g\n', cst);
fprintf('%.10g\n', (cst / opt - 1) * 100);
for i = 1:n
    fprintf('%.10g\n', cur(i));
end

% Lower bound: drop the fit constraint.
Klb = buildK(f, V, T, d, C, wr, 0);
[lbA, lb] = hungAssign(Klb);
fprintf('%.10g\n', lb);
fprintf('%.10g\n', (opt / lb - 1) * 100);

% Restock-weight sweep, exact re-solve each time.
wrs = [0 2.5 5 10];
for wi = 1:4
    Kw = buildK(f, V, T, d, C, wrs(wi), 1);
    [aw, ow] = hungAssign(Kw);
    [aCoi, okW] = greedyAssign(ordCoi, V, d, C);
    gapCoi = (assignCost(aCoi, Kw) / ow - 1) * 100;
    changed = sum(aw ~= optA);
    fprintf('%.10g\n', wrs(wi));
    fprintf('%.10g\n', ow);
    fprintf('%.10g\n', changed);
    fprintf('%.10g\n', gapCoi);
end

% Scenarios, exact re-solve each time.
for code = 1:5
    f2 = f;
    d2 = d;
    C2 = C;
    if code == 1
        f2(1:4) = f2(1:4) * 1.5;
    end
    if code == 2
        C2 = C * 1.25;
    end
    if code == 3
        C2 = C * 0.9;
    end
    if code == 4
        d2 = d * 0.6 + 4;
    end
    if code == 5
        f2 = ones(1, n) * (sum(f) / n);
    end
    Ks = buildK(f2, V, T, d2, C2, wr, 1);
    [as, os] = hungAssign(Ks);
    [aCoi, okS] = greedyAssign(ordCoi, V, d2, C2);
    if okS == 1
        gapCoi = (assignCost(aCoi, Ks) / os - 1) * 100;
    else
        gapCoi = -1;
    end
    changed = sum(as ~= optA);
    fprintf('%.10g\n', code);
    fprintf('%.10g\n', os);
    fprintf('%.10g\n', changed);
    fprintf('%.10g\n', gapCoi);
end

fprintf('%.10g\n', abs(opt - (pickPart + restPart)));
fprintf('%.10g\n', maxViol);
fprintf('%.10g\n', sum(optA));
fprintf('%.10g\n', sum(optA .* optA));

function K = buildK(f, V, T, d, C, wr, useFit)
    n = length(f);
    K = zeros(n, n);
    for i = 1:n
        for j = 1:n
            if useFit == 1 && C(j) < V(i)
                K(i, j) = 1e12;
            else
                K(i, j) = 2 * d(j) * (f(i) ...
                    + wr * T(i) / C(j));
            end
        end
    end
end

function cst = assignCost(a, K)
    cst = 0;
    for i = 1:length(a)
        cst = cst + K(i, a(i));
    end
end

function [a, ok] = greedyAssign(order, V, d, C)
    n = length(V);
    a = zeros(1, n);
    ok = 1;
    used = zeros(1, n);
    for oi = 1:n
        i = order(oi);
        bj = 0;
        bd = 1e18;
        for j = 1:n
            if used(j) == 0 && C(j) >= V(i) && d(j) < bd
                bd = d(j);
                bj = j;
            end
        end
        if bj == 0
            ok = 0;
            a(i) = 0;
        else
            a(i) = bj;
            used(bj) = 1;
        end
    end
end

function [a, nsw] = swapImprove(a, K, V, C)
    n = length(a);
    nsw = 0;
    while 1
        bestDelta = 0;
        bi = 0;
        bk = 0;
        for i = 1:n
            for k = i + 1:n
                if C(a(k)) >= V(i) && C(a(i)) >= V(k)
                    delta = K(i, a(k)) + K(k, a(i)) ...
                        - K(i, a(i)) - K(k, a(k));
                    if delta < bestDelta - 1e-9
                        bestDelta = delta;
                        bi = i;
                        bk = k;
                    end
                end
            end
        end
        if bi == 0
            break;
        end
        tmp = a(bi);
        a(bi) = a(bk);
        a(bk) = tmp;
        nsw = nsw + 1;
    end
end

function [assign, total] = hungAssign(K)
    % Hungarian algorithm, potentials form.  Columns
    % 1..n are real, column n+1 is the dummy column 0
    % of the classic formulation; p(j) is the row
    % currently matched to column j (0 = free).
    n = size(K, 1);
    u = zeros(1, n + 1);
    v = zeros(1, n + 2);
    p = zeros(1, n + 2);
    way = zeros(1, n + 2);
    for i = 1:n
        p(n + 1) = i;
        j0 = n + 1;
        minv = ones(1, n + 2) * 1e18;
        used = zeros(1, n + 2);
        while 1
            used(j0) = 1;
            i0 = p(j0);
            delta = 1e18;
            j1 = 0;
            for j = 1:n
                if used(j) == 0
                    cur = K(i0, j) - u(i0) - v(j);
                    if cur < minv(j)
                        minv(j) = cur;
                        way(j) = j0;
                    end
                    if minv(j) < delta
                        delta = minv(j);
                        j1 = j;
                    end
                end
            end
            for j = 1:n + 1
                if used(j) == 1
                    u(p(j)) = u(p(j)) + delta;
                    v(j) = v(j) - delta;
                else
                    minv(j) = minv(j) - delta;
                end
            end
            j0 = j1;
            if p(j0) == 0
                break;
            end
        end
        while 1
            j1 = way(j0);
            p(j0) = p(j1);
            j0 = j1;
            if j0 == n + 1
                break;
            end
        end
    end
    assign = zeros(1, n);
    for j = 1:n
        if p(j) > 0
            assign(p(j)) = j;
        end
    end
    total = assignCost(assign, K);
end
