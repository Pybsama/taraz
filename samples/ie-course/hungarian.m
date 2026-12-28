% Assignment problem and the Hungarian algorithm
% (Kuhn 1955, Munkres 1957): n workers, m tasks,
% n <= m, cost C(i, j) for worker i on task j; every
% worker takes exactly one task, every task at most
% one worker, minimise the total cost.  This is the
% one classical IE workflow the course set had not
% covered as an algorithm: assign.m solves a 4x4
% instance as an LP (total unimodularity) and never
% names or runs the Hungarian method, its dual
% potentials, or the rectangular case.
%
% Instance, constructed for this workflow (synthetic,
% not measured from a real shop): n = m = 8, costs
% in the matrix C below.  The optimum is 66 and is
% unique; both greedy rules below miss it by a wide
% margin, which is the point of the instance.
%
% Lower bounds before any algorithm: every worker
% pays at least his cheapest task, so OPT >= sum of
% row minima; every task is paid by someone, so
% OPT >= sum of column minima (square case).  LB is
% the larger of the two.  Here they are 49 and 46,
% so LB = 49, well under the optimum 66: the row
% and column minima collide on the same cells and
% cannot all be taken at once.
%
% Policies, ties always to the smallest worker id,
% then the smallest task id.
%   1. Edge greedy: repeatedly take the cheapest
%      remaining (worker, task) pair whose worker
%      and task are both still free.
%   2. Row greedy: workers in order 1..n, each takes
%      his cheapest still-free task.
%   3. Hungarian, potentials form (the O(n^2 m)
%      Jonker-style shortest-augmenting-path version):
%      dual potentials u(i), v(j) are maintained so
%      every reduced cost C(i,j) - u(i) - v(j) stays
%      >= 0; each worker is added by a Dijkstra-like
%      search over tasks on reduced costs, delta is
%      the smallest slack to an unreached task, the
%      potentials of reached rows/columns shift by
%      delta, and the assignment is augmented along
%      the recorded way pointers.  At the end the
%      matched pairs have reduced cost 0, so
%      sum(u) + sum(v) = total cost, while dual
%      feasibility (all reduced costs >= 0) makes
%      sum(u) + sum(v) a lower bound on every
%      assignment: the potentials are the optimality
%      certificate, printed in full.  The number of
%      Dijkstra rounds (delta steps) is printed.
%
% Rectangular blocks: the first 5 workers against
% all 8 tasks (3 tasks left undone), and the first
% 5 tasks against all 8 workers, solved as the
% transpose (each of the 5 tasks to a distinct
% worker, 3 workers idle).  The same hungarian()
% routine runs both, since it only needs n <= m.
%
% Size block: leading k-by-k submatrices, k = 3..8,
% each with its row/column bound and optimum.
%
% Sensitivity blocks.  Theta block: C(1,1) is varied
% over [1 5 11 12 13 20 40]; worker 1 holds task 1
% in the optimum at the base value 11, the best
% assignment without that pair costs 67, so the
% optimum follows theta + 55 up to theta = 11,
% ties the 67 alternative at theta = 12 (the
% algorithm then returns the alternative), and
% stays on the 67 plateau beyond.
% Forbidden-pair block: each matched pair of the
% optimum is forbidden in turn (cost set to 10000)
% and the problem re-solved; the cheapest of these
% eight values is the second-best assignment cost,
% and its gap over 66 measures how alone the
% optimum stands.
%
% Printed values, in order, one per line, %.10g:
%   n; m; C row by row (64); sum of row minima;
%   sum of column minima; LB; edge greedy: the
%   assignment of workers 1..8, its total, excess
%   over the Hungarian optimum in percent; row
%   greedy: assignment, total, excess percent;
%   Hungarian: assignment, the matched cost of each
%   worker, total, u (8), v (8), sum(u) + sum(v),
%   smallest reduced cost over all 64 cells, number
%   of zero reduced costs, Dijkstra rounds,
%   LB / OPT; rectangular 5x8: assignment of the
%   5 workers, total; rectangular 5 tasks x
%   8 workers: assignment of the 5 tasks, total;
%   size block k = 3..8: k, assignment (k), total,
%   LB; theta block, 7 values: theta, assignment
%   (8), total, 1 if worker 1 holds task 1 else 0;
%   forbidden block, 8 rows: worker, forbidden
%   task, re-solved total, gap over the optimum.

C = [11 23 5 39 22 22 20 5;
     8 38 38 5 24 21 16 21;
     12 35 5 31 11 3 25 33;
     23 19 27 15 21 34 18 17;
     20 19 33 32 33 39 8 10;
     14 7 19 34 28 40 40 15;
     40 7 6 17 31 8 3 4;
     34 28 24 12 40 15 3 11];
n = 8;
m = 8;

rowMinSum = 0;
for i = 1:n
    rowMinSum = rowMinSum + min(C(i, :));
end
colMinSum = 0;
for j = 1:m
    colMinSum = colMinSum + min(C(:, j));
end
lb = max(rowMinSum, colMinSum);

[edgeA, edgeTotal] = edge_greedy(C);
[rowA, rowTotal] = row_greedy(C);
[optA, opt, u, v, rounds] = hungarian(C);

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
for i = 1:n
    for j = 1:m
        fprintf('%.10g\n', C(i, j));
    end
end
fprintf('%.10g\n', rowMinSum);
fprintf('%.10g\n', colMinSum);
fprintf('%.10g\n', lb);

for i = 1:n
    fprintf('%.10g\n', edgeA(i));
end
fprintf('%.10g\n', edgeTotal);
fprintf('%.10g\n', 100 * (edgeTotal - opt) / opt);
for i = 1:n
    fprintf('%.10g\n', rowA(i));
end
fprintf('%.10g\n', rowTotal);
fprintf('%.10g\n', 100 * (rowTotal - opt) / opt);

for i = 1:n
    fprintf('%.10g\n', optA(i));
end
for i = 1:n
    fprintf('%.10g\n', C(i, optA(i)));
end
fprintf('%.10g\n', opt);
for i = 1:n
    fprintf('%.10g\n', u(i));
end
for j = 1:m
    fprintf('%.10g\n', v(j));
end
fprintf('%.10g\n', sum(u) + sum(v));
minRed = 1e18;
zeroRed = 0;
for i = 1:n
    for j = 1:m
        red = C(i, j) - u(i) - v(j);
        if red < minRed
            minRed = red;
        end
        if red == 0
            zeroRed = zeroRed + 1;
        end
    end
end
fprintf('%.10g\n', minRed);
fprintf('%.10g\n', zeroRed);
fprintf('%.10g\n', rounds);
fprintf('%.10g\n', lb / opt);

% Rectangular: 5 workers, 8 tasks.
C58 = C(1:5, :);
[a58, t58, u58, v58, r58] = hungarian(C58);
for i = 1:5
    fprintf('%.10g\n', a58(i));
end
fprintf('%.10g\n', t58);

% Rectangular: 5 tasks, 8 workers (transpose).
Ct = zeros(5, 8);
for i = 1:5
    for j = 1:8
        Ct(i, j) = C(j, i);
    end
end
[at, tt, ut, vt, rt] = hungarian(Ct);
for i = 1:5
    fprintf('%.10g\n', at(i));
end
fprintf('%.10g\n', tt);

% Size block: leading k-by-k submatrices.
for k = 3:8
    Ck = C(1:k, 1:k);
    [ak, tk, uk, vk, rk] = hungarian(Ck);
    rsum = 0;
    csum = 0;
    for i = 1:k
        rsum = rsum + min(Ck(i, :));
        csum = csum + min(Ck(:, i));
    end
    fprintf('%.10g\n', k);
    for i = 1:k
        fprintf('%.10g\n', ak(i));
    end
    fprintf('%.10g\n', tk);
    fprintf('%.10g\n', max(rsum, csum));
end

% Theta block: vary C(1, 1).
thetas = [1 5 11 12 13 20 40];
for ti = 1:7
    theta = thetas(ti);
    D = C;
    D(1, 1) = theta;
    [aD, tD, uD, vD, rD] = hungarian(D);
    fprintf('%.10g\n', theta);
    for i = 1:n
        fprintf('%.10g\n', aD(i));
    end
    fprintf('%.10g\n', tD);
    if aD(1) == 1
        fprintf('%.10g\n', 1);
    else
        fprintf('%.10g\n', 0);
    end
end

% Forbidden-pair block: drop each matched pair.
for i = 1:n
    D = C;
    D(i, optA(i)) = 10000;
    [aD, tD, uD, vD, rD] = hungarian(D);
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', optA(i));
    fprintf('%.10g\n', tD);
    fprintf('%.10g\n', tD - opt);
end

function [A, total] = edge_greedy(C)
    % Cheapest free pair first; ties to the smallest
    % worker id, then the smallest task id.
    n = size(C, 1);
    m = size(C, 2);
    A = zeros(1, n);
    usedW = zeros(1, n);
    usedT = zeros(1, m);
    total = 0;
    for step = 1:n
        bi = 0;
        bj = 0;
        best = 1e18;
        for i = 1:n
            for j = 1:m
                if usedW(i) == 0 && usedT(j) == 0 ...
                        && C(i, j) < best
                    best = C(i, j);
                    bi = i;
                    bj = j;
                end
            end
        end
        A(bi) = bj;
        usedW(bi) = 1;
        usedT(bj) = 1;
        total = total + best;
    end
end

function [A, total] = row_greedy(C)
    % Workers in order, each takes his cheapest
    % still-free task; ties to the smallest task id.
    n = size(C, 1);
    m = size(C, 2);
    A = zeros(1, n);
    usedT = zeros(1, m);
    total = 0;
    for i = 1:n
        bj = 0;
        best = 1e18;
        for j = 1:m
            if usedT(j) == 0 && C(i, j) < best
                best = C(i, j);
                bj = j;
            end
        end
        A(i) = bj;
        usedT(bj) = 1;
        total = total + best;
    end
end

function [A, total, u, v, rounds] = hungarian(C)
    % Potentials (shortest augmenting path) form.
    % Needs n <= m.  Column 0 is the dummy column of
    % the classical formulation; here p, way, minv,
    % used and v are indexed j + 1 so that index 1 is
    % the dummy and index j + 1 is task j.  p(j + 1)
    % is the worker matched to task j (0 = none),
    % p(1) is the worker currently being added.
    % Invariant: C(i, j) - u(i) - v(j) >= 0 for all
    % i, j, with equality on matched pairs.
    n = size(C, 1);
    m = size(C, 2);
    u = zeros(1, n);
    vv = zeros(1, m + 1);
    p = zeros(1, m + 1);
    way = zeros(1, m + 1);
    rounds = 0;
    for i = 1:n
        p(1) = i;
        j0 = 1;
        minv = 1e18 * ones(1, m + 1);
        used = zeros(1, m + 1);
        done = 0;
        while done == 0
            rounds = rounds + 1;
            used(j0) = 1;
            i0 = p(j0);
            delta = 1e18;
            j1 = 1;
            for j = 1:m
                if used(j + 1) == 0
                    cur = C(i0, j) - u(i0) - vv(j + 1);
                    if cur < minv(j + 1)
                        minv(j + 1) = cur;
                        way(j + 1) = j0;
                    end
                    if minv(j + 1) < delta
                        delta = minv(j + 1);
                        j1 = j + 1;
                    end
                end
            end
            for j = 1:(m + 1)
                if used(j) == 1
                    u(p(j)) = u(p(j)) + delta;
                    vv(j) = vv(j) - delta;
                else
                    minv(j) = minv(j) - delta;
                end
            end
            j0 = j1;
            if p(j0) == 0
                done = 1;
            end
        end
        done = 0;
        while done == 0
            j1 = way(j0);
            p(j0) = p(j1);
            j0 = j1;
            if j0 == 1
                done = 1;
            end
        end
    end
    A = zeros(1, n);
    for j = 1:m
        if p(j + 1) ~= 0
            A(p(j + 1)) = j;
        end
    end
    v = zeros(1, m);
    for j = 1:m
        v(j) = vv(j + 1);
    end
    total = -vv(1);
end
