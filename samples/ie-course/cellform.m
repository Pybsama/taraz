% Cellular manufacturing: group-technology cell
% formation from a machine-part incidence matrix.
% (Line balancing already lives in linebalance.m;
% this is the neighbouring facilities-design workflow:
% partition machines into manufacturing cells and
% parts into part families so that most operations
% fall inside diagonal blocks.)
%
% Instance. M = 9 machines, P = 12 parts, binary
% incidence A(i,j) = 1 when part j needs machine i,
% presented in scrambled order, and annual demand
% d(j) units per part. N1 = sum of A is the number
% of operations. A solution with K cells assigns
% every machine a cell mcell(i) in 1..K and every
% part a family pcell(j) in 1..K, every cell
% nonempty on the machine side. For a solution:
%   ones_in  operations inside their part's block
%   exc      exceptional elements, N1 - ones_in:
%            operations forced outside the block,
%            i.e. intercell moves; the machines
%            carrying them are bottleneck machines
%   area     sum over cells of (machines in cell)
%            times (parts in family)
%   voids    area - ones_in: unused slots inside
%            the blocks
% Quality is grouping efficacy (Kumar and
% Chandrasekharan), tau = ones_in / (N1 + voids),
% which penalises exceptional elements and voids
% in one number, and grouping efficiency
% (Chandrasekharan and Rajagopalan) with weight
% q = 0.5: eta = q*eta1 + (1-q)*eta2, where
% eta1 = ones_in / area is block density and
% eta2 = 1 - exc / (M*P - area) is off-block
% sparsity. Demand weighting: an exceptional
% element (i,j) forces d(j) intercell visits a
% year; the weighted share divides by all
% demand-weighted visits sum_j d(j) * (machines
% part j needs).
%
% Method 1, rank order clustering (King 1980).
% Start from the presented order. Each iteration
% scores every machine row by the binary number
% its ones form in the current part order (first
% column most significant, weights 2^(P-1) down
% to 2^0), sorts rows by decreasing score, then
% scores every part column likewise in the new
% machine order (weights 2^(M-1) down to 2^0) and
% sorts columns by decreasing score. Both sorts
% are stable, so ties keep the previous order.
% Stop when an iteration changes neither order;
% that confirming iteration is counted and
% printed. ROC itself only orders; cells are then
% extracted as the best contiguous K-block split
% of the final order: every choice of K-1 machine
% cut positions and K-1 part cut positions is
% tried and the split of maximum tau kept, ties
% by first cuts in lexicographic order, tau
% compared by exact integer cross-multiplication.
%
% Method 2, similarity coefficients. Machine
% similarity is the Jaccard coefficient of their
% part sets, |intersection| / |union|. Single-
% linkage agglomerative clustering merges, at
% each step, the pair of clusters whose most
% similar machine pair is highest; ties go to the
% pair with the smaller smallest member, then the
% smaller second smallest member. A cluster is
% labelled by its smallest machine. Stopping at
% K clusters gives the machine cells (numbered
% in increasing label order); each part joins the
% family whose cell holds the most machines it
% needs, ties by smaller cell, then lower cell
% number. The merge similarities are the
% dendrogram heights: where they drop sharply,
% the natural cell count sits. A threshold sweep
% reports how many clusters survive when merging
% stops below each theta.
%
% Both methods are run for K = 2, 3, 4 as the
% sensitivity over cell count. The exact optimum
% tau for each K is not computed here; the witness
% proves it by enumerating every machine set
% partition into K cells and solving the part
% assignment for each exactly (Dinkelbach's
% algorithm in rational arithmetic), a different
% method from both heuristics, so the gaps are
% exact.
%
% Printed values, in order, one per line, %.10g:
%   M; P; A row by row; d(1..P); N1; density
%   percent 100*N1/(M*P); machine degrees (row
%   sums); part degrees (column sums); total
%   demand; demand-weighted visits.
%   ROC: per iteration the machine order (M ids)
%   then the part order (P ids); iteration count;
%   final row scores in final machine order;
%   final column scores in final part order.
%   Then for K = 2, 3, 4 the ROC solution: K;
%   machine cuts (K-1); part cuts (K-1); mcell;
%   pcell; solution block (below).
%   Similarity: for each machine pair i < k in
%   lexicographic order: i; k; intersection;
%   union; Jaccard similarity.
%   Merges: per step: step; clusters before;
%   label of first cluster merged; label of
%   second; merge similarity; cluster labels of
%   machines 1..M after the merge; clusters
%   after.
%   Then for K = 2, 3, 4 the similarity solution:
%   K; mcell; pcell; solution block.
%   Sensitivity: for K = 2, 3, 4: K; ROC tau;
%   similarity tau; similarity minus ROC tau;
%   ROC exceptional count; similarity
%   exceptional count. Then per theta in
%   [0.5 0.45 0.4 0.35 0.3 0.2 0.15 0.1]: theta;
%   clusters surviving. Finally: K of best
%   similarity tau (first maximum); that tau;
%   ROC tau at that K; the gap in percentage
%   points.
% Solution block, in order: ones_in; exc; voids;
%   block area; tau; tau percent; eta; eta1;
%   eta2; per cell c = 1..K: machines in cell;
%   parts in family; block area; ones inside;
%   voids; block density percent; exceptional
%   count; per exceptional element in row-major
%   order: machine; part; bottleneck machine
%   count; their ids increasing; travelling part
%   count (parts with an exceptional element);
%   their ids increasing; demand-weighted
%   exceptional visits; their percent of all
%   demand-weighted visits.

M = 9;
P = 12;
A = [0 0 0 0 0 0 1 0 1 0 1 1;
     0 1 0 0 0 1 0 0 1 0 0 0;
     0 0 0 0 1 0 0 1 0 1 0 0;
     0 0 0 1 0 1 0 0 1 0 0 0;
     0 1 1 0 0 0 0 1 0 1 0 0;
     0 1 0 1 0 1 1 0 0 0 0 0;
     0 0 1 0 1 0 1 0 0 1 0 0;
     1 0 0 0 0 0 1 0 0 0 1 0;
     1 0 0 0 0 0 1 0 0 0 0 1];
d = [420 260 180 510 340 290 610 230 380 450 200 320];

N1 = 0;
rowsum = zeros(1, M);
colsum = zeros(1, P);
for i = 1:M
    for j = 1:P
        N1 = N1 + A(i, j);
        rowsum(i) = rowsum(i) + A(i, j);
        colsum(j) = colsum(j) + A(i, j);
    end
end
total_demand = sum(d);
weighted_visits = 0;
for j = 1:P
    weighted_visits = weighted_visits + d(j) * colsum(j);
end

fprintf('%.10g\n', M);
fprintf('%.10g\n', P);
for i = 1:M
    for j = 1:P
        fprintf('%.10g\n', A(i, j));
    end
end
for j = 1:P
    fprintf('%.10g\n', d(j));
end
fprintf('%.10g\n', N1);
fprintf('%.10g\n', 100 * N1 / (M * P));
for i = 1:M
    fprintf('%.10g\n', rowsum(i));
end
for j = 1:P
    fprintf('%.10g\n', colsum(j));
end
fprintf('%.10g\n', total_demand);
fprintf('%.10g\n', weighted_visits);

% --- rank order clustering -------------------------
rows = 1:M;
cols = 1:P;
iterations = 0;
for it = 1:20
    iterations = it;
    rscore = zeros(1, M);
    for t = 1:M
        i = rows(t);
        s = 0;
        for u = 1:P
            s = s + A(i, cols(u)) * 2^(P - u);
        end
        rscore(i) = s;
    end
    newrows = stable_desc(rows, rscore);
    cscore = zeros(1, P);
    for u = 1:P
        j = cols(u);
        s = 0;
        for t = 1:M
            s = s + A(newrows(t), j) * 2^(M - t);
        end
        cscore(j) = s;
    end
    newcols = stable_desc(cols, cscore);
    for t = 1:M
        fprintf('%.10g\n', newrows(t));
    end
    for u = 1:P
        fprintf('%.10g\n', newcols(u));
    end
    changed = 0;
    for t = 1:M
        if newrows(t) ~= rows(t)
            changed = 1;
        end
    end
    for u = 1:P
        if newcols(u) ~= cols(u)
            changed = 1;
        end
    end
    rows = newrows;
    cols = newcols;
    if changed == 0
        break;
    end
end
fprintf('%.10g\n', iterations);
% final scores in final order
for t = 1:M
    i = rows(t);
    s = 0;
    for u = 1:P
        s = s + A(i, cols(u)) * 2^(P - u);
    end
    fprintf('%.10g\n', s);
end
for u = 1:P
    j = cols(u);
    s = 0;
    for t = 1:M
        s = s + A(rows(t), j) * 2^(M - t);
    end
    fprintf('%.10g\n', s);
end

% rectangle ones of the reordered matrix, for the
% contiguous-split search: W((r1-1)*M+r2,
% (c1-1)*P+c2) counts ones in rows r1..r2 and
% columns c1..c2 of the ROC order.
W = zeros(M * M, P * P);
for r1 = 1:M
    for r2 = r1:M
        for c1 = 1:P
            run = 0;
            for c2 = c1:P
                for t = r1:r2
                    run = run + A(rows(t), cols(c2));
                end
                W((r1 - 1) * M + r2, (c1 - 1) * P + c2) = run;
            end
        end
    end
end

roc_tau = zeros(1, 3);
roc_exc = zeros(1, 3);
for K = 2:4
    % best contiguous split; cut vectors padded
    % with the end position M (resp. P)
    best_num = -1;
    best_den = 1;
    best_rcuts = zeros(1, K);
    best_pcuts = zeros(1, K);
    if K == 2
        for a1 = 1:M-1
            for b1 = 1:P-1
                rc = [a1 M];
                pc = [b1 P];
                [num, den] = split_tau(W, M, P, N1, rc, pc, K);
                if num * best_den > best_num * den
                    best_num = num;
                    best_den = den;
                    best_rcuts = rc;
                    best_pcuts = pc;
                end
            end
        end
    elseif K == 3
        for a1 = 1:M-2
            for a2 = a1+1:M-1
                for b1 = 1:P-2
                    for b2 = b1+1:P-1
                        rc = [a1 a2 M];
                        pc = [b1 b2 P];
                        [num, den] = split_tau(W, M, P, N1, rc, pc, K);
                        if num * best_den > best_num * den
                            best_num = num;
                            best_den = den;
                            best_rcuts = rc;
                            best_pcuts = pc;
                        end
                    end
                end
            end
        end
    else
        for a1 = 1:M-3
            for a2 = a1+1:M-2
                for a3 = a2+1:M-1
                    for b1 = 1:P-3
                        for b2 = b1+1:P-2
                            for b3 = b2+1:P-1
                                rc = [a1 a2 a3 M];
                                pc = [b1 b2 b3 P];
                                [num, den] = split_tau(W, M, P, N1, rc, pc, K);
                                if num * best_den > best_num * den
                                    best_num = num;
                                    best_den = den;
                                    best_rcuts = rc;
                                    best_pcuts = pc;
                                end
                            end
                        end
                    end
                end
            end
        end
    end
    mcell = zeros(1, M);
    pcell = zeros(1, P);
    rstart = 1;
    pstart = 1;
    for c = 1:K
        for t = rstart:best_rcuts(c)
            mcell(rows(t)) = c;
        end
        for u = pstart:best_pcuts(c)
            pcell(cols(u)) = c;
        end
        rstart = best_rcuts(c) + 1;
        pstart = best_pcuts(c) + 1;
    end
    fprintf('%.10g\n', K);
    for c = 1:K-1
        fprintf('%.10g\n', best_rcuts(c));
    end
    for c = 1:K-1
        fprintf('%.10g\n', best_pcuts(c));
    end
    for i = 1:M
        fprintf('%.10g\n', mcell(i));
    end
    for j = 1:P
        fprintf('%.10g\n', pcell(j));
    end
    [tau, exc] = print_solution(A, d, mcell, pcell, K, ...
                                N1, weighted_visits);
    roc_tau(K - 1) = tau;
    roc_exc(K - 1) = exc;
end

% --- Jaccard similarity ----------------------------
S = zeros(M, M);
for i = 1:M
    S(i, i) = 1;
    for k = i+1:M
        inter = 0;
        union = 0;
        for j = 1:P
            if A(i, j) == 1 && A(k, j) == 1
                inter = inter + 1;
            end
            if A(i, j) == 1 || A(k, j) == 1
                union = union + 1;
            end
        end
        S(i, k) = inter / union;
        S(k, i) = inter / union;
        fprintf('%.10g\n', i);
        fprintf('%.10g\n', k);
        fprintf('%.10g\n', inter);
        fprintf('%.10g\n', union);
        fprintf('%.10g\n', inter / union);
    end
end

% --- single-linkage agglomerative clustering -------
lab = 1:M;
snap = zeros(M, M);
snap(M, :) = lab;
merge_sim = zeros(1, M - 1);
clusters = M;
for step = 1:M-1
    roots = [];
    for i = 1:M
        if lab(i) == i
            roots = [roots i];
        end
    end
    best_sim = -1;
    best_a = 0;
    best_b = 0;
    for x = 1:length(roots)
        for y = x+1:length(roots)
            ra = roots(x);
            rb = roots(y);
            s = -1;
            for i = 1:M
                for k = 1:M
                    if lab(i) == ra && lab(k) == rb ...
                            && S(i, k) > s
                        s = S(i, k);
                    end
                end
            end
            if s > best_sim
                best_sim = s;
                best_a = ra;
                best_b = rb;
            end
        end
    end
    for i = 1:M
        if lab(i) == best_b
            lab(i) = best_a;
        end
    end
    merge_sim(step) = best_sim;
    fprintf('%.10g\n', step);
    fprintf('%.10g\n', clusters);
    fprintf('%.10g\n', best_a);
    fprintf('%.10g\n', best_b);
    fprintf('%.10g\n', best_sim);
    for i = 1:M
        fprintf('%.10g\n', lab(i));
    end
    clusters = clusters - 1;
    fprintf('%.10g\n', clusters);
    snap(clusters, :) = lab;
end

sc_tau = zeros(1, 3);
sc_exc = zeros(1, 3);
for K = 2:4
    labk = snap(K, :);
    roots = [];
    for i = 1:M
        if labk(i) == i
            roots = [roots i];
        end
    end
    mcell = zeros(1, M);
    cellsize = zeros(1, K);
    for c = 1:K
        for i = 1:M
            if labk(i) == roots(c)
                mcell(i) = c;
                cellsize(c) = cellsize(c) + 1;
            end
        end
    end
    pcell = zeros(1, P);
    for j = 1:P
        best_c = 1;
        best_hits = -1;
        for c = 1:K
            hits = 0;
            for i = 1:M
                if mcell(i) == c
                    hits = hits + A(i, j);
                end
            end
            if hits > best_hits || (hits == best_hits ...
                    && cellsize(c) < cellsize(best_c))
                best_hits = hits;
                best_c = c;
            end
        end
        pcell(j) = best_c;
    end
    fprintf('%.10g\n', K);
    for i = 1:M
        fprintf('%.10g\n', mcell(i));
    end
    for j = 1:P
        fprintf('%.10g\n', pcell(j));
    end
    [tau, exc] = print_solution(A, d, mcell, pcell, K, ...
                                N1, weighted_visits);
    sc_tau(K - 1) = tau;
    sc_exc(K - 1) = exc;
end

% --- sensitivity -----------------------------------
for K = 2:4
    fprintf('%.10g\n', K);
    fprintf('%.10g\n', roc_tau(K - 1));
    fprintf('%.10g\n', sc_tau(K - 1));
    fprintf('%.10g\n', sc_tau(K - 1) - roc_tau(K - 1));
    fprintf('%.10g\n', roc_exc(K - 1));
    fprintf('%.10g\n', sc_exc(K - 1));
end
thetas = [0.5 0.45 0.4 0.35 0.3 0.2 0.15 0.1];
for t = 1:length(thetas)
    surviving = M;
    for step = 1:M-1
        if merge_sim(step) >= thetas(t)
            surviving = surviving - 1;
        else
            break;
        end
    end
    fprintf('%.10g\n', thetas(t));
    fprintf('%.10g\n', surviving);
end
best_k = 2;
for K = 3:4
    if sc_tau(K - 1) > sc_tau(best_k - 1)
        best_k = K;
    end
end
fprintf('%.10g\n', best_k);
fprintf('%.10g\n', sc_tau(best_k - 1));
fprintf('%.10g\n', roc_tau(best_k - 1));
fprintf('%.10g\n', 100 * (sc_tau(best_k - 1) ...
                           - roc_tau(best_k - 1)));

function order = stable_desc(order, score)
    % insertion sort by decreasing score; an element
    % moves left only past strictly smaller scores,
    % so equal scores keep their previous order
    n = length(order);
    for t = 2:n
        v = order(t);
        u = t - 1;
        while u >= 1 && score(order(u)) < score(v)
            order(u + 1) = order(u);
            u = u - 1;
        end
        order(u + 1) = v;
    end
end

function [num, den] = split_tau(W, M, P, N1, rc, pc, K)
    % tau of a contiguous split as exact integers:
    % num = ones inside blocks, den = N1 + voids
    ones_in = 0;
    area = 0;
    rstart = 1;
    pstart = 1;
    for c = 1:K
        ones_in = ones_in + W((rstart - 1) * M + rc(c), ...
                              (pstart - 1) * P + pc(c));
        area = area + (rc(c) - rstart + 1) ...
                    * (pc(c) - pstart + 1);
        rstart = rc(c) + 1;
        pstart = pc(c) + 1;
    end
    num = ones_in;
    den = N1 + area - ones_in;
end

function [tau, exc] = print_solution(A, d, mcell, pcell, ...
                                     K, N1, weighted_visits)
    M = length(mcell);
    P = length(pcell);
    ones_in = 0;
    for i = 1:M
        for j = 1:P
            if A(i, j) == 1 && mcell(i) == pcell(j)
                ones_in = ones_in + 1;
            end
        end
    end
    exc = N1 - ones_in;
    area = 0;
    cell_m = zeros(1, K);
    cell_p = zeros(1, K);
    cell_ones = zeros(1, K);
    for c = 1:K
        for i = 1:M
            if mcell(i) == c
                cell_m(c) = cell_m(c) + 1;
            end
        end
        for j = 1:P
            if pcell(j) == c
                cell_p(c) = cell_p(c) + 1;
            end
        end
        for i = 1:M
            for j = 1:P
                if mcell(i) == c && pcell(j) == c ...
                        && A(i, j) == 1
                    cell_ones(c) = cell_ones(c) + 1;
                end
            end
        end
        area = area + cell_m(c) * cell_p(c);
    end
    voids = area - ones_in;
    tau = ones_in / (N1 + voids);
    eta1 = ones_in / area;
    eta2 = 1 - exc / (M * P - area);
    eta = 0.5 * eta1 + 0.5 * eta2;
    fprintf('%.10g\n', ones_in);
    fprintf('%.10g\n', exc);
    fprintf('%.10g\n', voids);
    fprintf('%.10g\n', area);
    fprintf('%.10g\n', tau);
    fprintf('%.10g\n', 100 * tau);
    fprintf('%.10g\n', eta);
    fprintf('%.10g\n', eta1);
    fprintf('%.10g\n', eta2);
    for c = 1:K
        block_area = cell_m(c) * cell_p(c);
        fprintf('%.10g\n', cell_m(c));
        fprintf('%.10g\n', cell_p(c));
        fprintf('%.10g\n', block_area);
        fprintf('%.10g\n', cell_ones(c));
        fprintf('%.10g\n', block_area - cell_ones(c));
        fprintf('%.10g\n', 100 * cell_ones(c) / block_area);
    end
    fprintf('%.10g\n', exc);
    bottleneck = zeros(1, M);
    travelling = zeros(1, P);
    weighted_exc = 0;
    for i = 1:M
        for j = 1:P
            if A(i, j) == 1 && mcell(i) ~= pcell(j)
                fprintf('%.10g\n', i);
                fprintf('%.10g\n', j);
                bottleneck(i) = 1;
                travelling(j) = 1;
                weighted_exc = weighted_exc + d(j);
            end
        end
    end
    fprintf('%.10g\n', sum(bottleneck));
    for i = 1:M
        if bottleneck(i) == 1
            fprintf('%.10g\n', i);
        end
    end
    fprintf('%.10g\n', sum(travelling));
    for j = 1:P
        if travelling(j) == 1
            fprintf('%.10g\n', j);
        end
    end
    fprintf('%.10g\n', weighted_exc);
    fprintf('%.10g\n', 100 * weighted_exc / weighted_visits);
end
