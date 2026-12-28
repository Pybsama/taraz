% Group-technology cell formation: King's Rank Order
% Clustering (ROC, 1980) against McAuley single-linkage
% clustering (SLC, 1972) on a machine-part incidence
% matrix. B(i, j) = 1 when part j needs machine i.
% m = 10 machines, n = 14 parts, K = 3 cells. The aim
% is a permutation of rows and columns that concentrates
% the ones into K diagonal blocks (cells): ones outside
% the blocks are exceptional elements (EE, intercell
% moves), zeros inside are voids (idle capacity).
%
% Data provenance, stated plainly: the matrix is
% SYNTHETIC, generated for this workflow, not a real
% plant extract. Planted structure (NumPy default_rng,
% seed 20261231): machine cells {1..4}, {5..7}, {8..10}
% and part families {1..5}, {6..9}, {10..14}; inside a
% planted block each entry is 1 with probability 0.88,
% outside with probability 0.04, drawn row by row; then
% rows and columns are shuffled by two permutations
% drawn from the same generator. The realised matrix is
% embedded below as a literal and printed back;
% roc_witness.py regenerates it from the seed and
% asserts equality, so the provenance claim is checked,
% not trusted. The planted assignment itself has
% EE = 3, voids = 3.
%
% ROC (King 1980): with the current column order, row i
% gets binary weight sum_j B(i, col_j) * 2^(n-j); rows
% are sorted by decreasing weight (ties: smaller machine
% id first). Then with the new row order, column j gets
% weight sum_i B(row_i, j) * 2^(m-i); columns likewise.
% One row sort plus one column sort is one pass; passes
% repeat until neither order changes. The initial column
% order is the identity for the main run; a sensitivity
% run starts from the reversed identity, because ROC is
% known to depend on the starting order.
%
% Cell identification from an ROC order is made exact
% and deterministic instead of visual: among all ways to
% cut the ordered rows into K contiguous groups and the
% ordered columns into K contiguous groups, the cuts
% minimising EE + voids (the misfit) are chosen; ties go
% to the lexicographically smallest (r1, r2, c1, c2).
% Block k pairs row group k with column group k.
%
% SLC (McAuley 1972): machine similarity is the Jaccard
% coefficient s(i, j) = a / (a + b + c), where a counts
% parts needing both machines and b, c parts needing
% only one. Single linkage merges clusters by their most
% similar machine pair; implemented here in the
% equivalent Kruskal form: machine pairs in decreasing
% similarity (ties: smaller i, then smaller j) are
% unioned until K components remain. Cell ids are
% ordered by smallest machine id in the cell. Each part
% joins the cell whose machines it needs most (ties:
% smaller cell id).
%
% Quality measures for an assignment (ma, pa):
%   EE     = ones with ma(i) ~= pa(j)
%   voids  = zeros with ma(i) == pa(j)
%   misfit = EE + voids
%   grouping efficacy (Kumar & Chandrasekharan 1990)
%     tau = (N1 - EE) / (N1 + voids),  N1 = total ones
%   grouping efficiency (Chandrasekharan & Rajagopalan
%   1986) eta = q*eta1 + (1-q)*eta2 with q = 0.5,
%     eta1 = ones inside / block area,
%     eta2 = 1 - EE / (m*n - block area).
% roc_witness.py also solves the exact minimum misfit
% over all assignments of machines and parts to K cells
% by mixed-integer programming, so both heuristics are
% measured against a proven optimum, not each other.
%
% Hand case (4 machines x 5 parts), worked by hand in
% the witness header: Bh below, ROC from identity.
%
% Printed values, in order, one per line (662 total):
%   m; n; K; q.                                    (4)
%   B row by row.                                (140)
%   Row sums; column sums; N1.                (10+14+1)
%   Hand case: Bh row by row; ROC passes; row order;
%     column order; final row weights in row order;
%     final column weights in column order; reordered
%     Bh row by row.                        (20+1+4+5+4+5+20)
%   ROC main: passes; row order; column order;
%     reordered B row by row; cuts r1 r2 c1 c2;
%     machine assignment ma(1..10); part assignment
%     pa(1..14); metrics [EE voids misfit inside area
%     tau eta1 eta2 eta]; machines per cell; parts per
%     cell.                            (1+10+14+140+4+10+14+9+3+3)
%   SLC: similarity matrix row by row; merges, each
%     [i j s(i,j)] for the 7 unions; ma; pa; metrics;
%     machines per cell; parts per cell.
%                                        (100+21+10+14+9+3+3)
%   ROC sensitivity (reversed initial column order):
%     passes; row order; column order; cuts; ma; pa;
%     metrics.                          (1+10+14+4+10+14+9)
%   Grouping efficiency at q = 0.25 and q = 0.75:
%     ROC main, then SLC.                            (4)
m = 10;
n = 14;
K = 3;
q = 0.5;
B = [1 0 0 1 0 0 0 1 1 0 0 0 1 1;
1 0 0 0 0 0 0 1 1 0 0 0 1 1;
0 1 1 1 0 0 0 0 0 0 1 1 0 0;
0 1 1 1 0 0 0 0 0 0 1 1 0 0;
0 1 1 1 0 0 0 0 0 0 1 1 0 0;
0 0 0 1 1 0 1 0 0 1 0 0 0 0;
0 0 0 0 1 1 0 0 0 1 0 0 0 0;
0 1 1 0 0 0 0 0 0 0 1 1 0 0;
0 0 0 0 1 1 1 0 0 1 0 0 0 0;
1 0 0 0 0 0 0 1 1 0 0 1 1 1];
Bh = [0 1 0 1 1;
1 0 1 0 0;
0 1 1 0 0;
1 0 0 1 1];

fprintf('%.10g\n', m);
fprintf('%.10g\n', n);
fprintf('%.10g\n', K);
fprintf('%.10g\n', q);
for i = 1:m
    for j = 1:n
        fprintf('%.10g\n', B(i, j));
    end
end
N1 = 0;
for i = 1:m
    s = 0;
    for j = 1:n
        s = s + B(i, j);
    end
    N1 = N1 + s;
    fprintf('%.10g\n', s);
end
for j = 1:n
    s = 0;
    for i = 1:m
        s = s + B(i, j);
    end
    fprintf('%.10g\n', s);
end
fprintf('%.10g\n', N1);

% Hand case.
for i = 1:4
    for j = 1:5
        fprintf('%.10g\n', Bh(i, j));
    end
end
cols0 = [1 2 3 4 5];
out = roc_order(Bh, 4, 5, cols0);
fprintf('%.10g\n', out(1));
hrows = zeros(1, 4);
hcols = zeros(1, 5);
for i = 1:4
    hrows(i) = out(1 + i);
    fprintf('%.10g\n', hrows(i));
end
for j = 1:5
    hcols(j) = out(5 + j);
    fprintf('%.10g\n', hcols(j));
end
for a = 1:4
    w = 0;
    for b = 1:5
        w = w + Bh(hrows(a), hcols(b)) * 2^(5 - b);
    end
    fprintf('%.10g\n', w);
end
for b = 1:5
    w = 0;
    for a = 1:4
        w = w + Bh(hrows(a), hcols(b)) * 2^(4 - a);
    end
    fprintf('%.10g\n', w);
end
for a = 1:4
    for b = 1:5
        fprintf('%.10g\n', Bh(hrows(a), hcols(b)));
    end
end

% ROC main run, identity initial column order.
cols0 = zeros(1, n);
for j = 1:n
    cols0(j) = j;
end
res = roc_run(B, m, n, K, q, cols0);
for t = 1:length(res)
    fprintf('%.10g\n', res(t));
end
roc_metrics = zeros(1, 9);
for t = 1:9
    roc_metrics(t) = res(193 + t);
end

% SLC: Jaccard similarities, Kruskal-form single linkage.
S = zeros(m, m);
for i = 1:m
    for j = 1:m
        a = 0;
        b = 0;
        c = 0;
        for t = 1:n
            if B(i, t) == 1 && B(j, t) == 1
                a = a + 1;
            elseif B(i, t) == 1
                b = b + 1;
            elseif B(j, t) == 1
                c = c + 1;
            end
        end
        if a + b + c > 0
            S(i, j) = a / (a + b + c);
        end
    end
end
for i = 1:m
    for j = 1:m
        fprintf('%.10g\n', S(i, j));
    end
end
npair = m * (m - 1) / 2;
pi_ = zeros(1, npair);
pj_ = zeros(1, npair);
ps_ = zeros(1, npair);
t = 0;
for i = 1:m
    for j = i + 1:m
        t = t + 1;
        pi_(t) = i;
        pj_(t) = j;
        ps_(t) = S(i, j);
    end
end
for a = 1:npair
    best = a;
    for b = a + 1:npair
        if ps_(b) > ps_(best) || (ps_(b) == ps_(best) && (pi_(b) < pi_(best) || (pi_(b) == pi_(best) && pj_(b) < pj_(best))))
            best = b;
        end
    end
    tmp = pi_(a); pi_(a) = pi_(best); pi_(best) = tmp;
    tmp = pj_(a); pj_(a) = pj_(best); pj_(best) = tmp;
    tmp = ps_(a); ps_(a) = ps_(best); ps_(best) = tmp;
end
parent = zeros(1, m);
for i = 1:m
    parent(i) = i;
end
ncomp = m;
t = 0;
while ncomp > K
    t = t + 1;
    ri = pi_(t);
    while parent(ri) ~= ri
        ri = parent(ri);
    end
    rj = pj_(t);
    while parent(rj) ~= rj
        rj = parent(rj);
    end
    if ri ~= rj
        parent(ri) = rj;
        ncomp = ncomp - 1;
        fprintf('%.10g\n', pi_(t));
        fprintf('%.10g\n', pj_(t));
        fprintf('%.10g\n', ps_(t));
    end
end
ma = zeros(1, m);
root_id = zeros(1, m);
next_id = 0;
for i = 1:m
    r = i;
    while parent(r) ~= r
        r = parent(r);
    end
    if root_id(r) == 0
        next_id = next_id + 1;
        root_id(r) = next_id;
    end
    ma(i) = root_id(r);
end
pa = zeros(1, n);
for j = 1:n
    best_cell = 1;
    best_cnt = -1;
    for k = 1:K
        cnt = 0;
        for i = 1:m
            if ma(i) == k
                cnt = cnt + B(i, j);
            end
        end
        if cnt > best_cnt
            best_cnt = cnt;
            best_cell = k;
        end
    end
    pa(j) = best_cell;
end
for i = 1:m
    fprintf('%.10g\n', ma(i));
end
for j = 1:n
    fprintf('%.10g\n', pa(j));
end
slc_metrics = cell_metrics(B, m, n, ma, pa, q);
for t = 1:9
    fprintf('%.10g\n', slc_metrics(t));
end
for k = 1:K
    cnt = 0;
    for i = 1:m
        if ma(i) == k
            cnt = cnt + 1;
        end
    end
    fprintf('%.10g\n', cnt);
end
for k = 1:K
    cnt = 0;
    for j = 1:n
        if pa(j) == k
            cnt = cnt + 1;
        end
    end
    fprintf('%.10g\n', cnt);
end

% ROC sensitivity: reversed initial column order.
cols0 = zeros(1, n);
for j = 1:n
    cols0(j) = n + 1 - j;
end
res2 = roc_run(B, m, n, K, q, cols0);
% res2 layout matches res; print without the reordered
% matrix and cell counts: passes, orders, cuts, ma, pa,
% metrics.
fprintf('%.10g\n', res2(1));
for t = 2:25
    fprintf('%.10g\n', res2(t));
end
for t = 166:202
    fprintf('%.10g\n', res2(t));
end

% Grouping efficiency at q = 0.25, 0.75 (eta1, eta2 are
% metrics entries 7 and 8).
fprintf('%.10g\n', 0.25 * roc_metrics(7) + 0.75 * roc_metrics(8));
fprintf('%.10g\n', 0.75 * roc_metrics(7) + 0.25 * roc_metrics(8));
fprintf('%.10g\n', 0.25 * slc_metrics(7) + 0.75 * slc_metrics(8));
fprintf('%.10g\n', 0.75 * slc_metrics(7) + 0.25 * slc_metrics(8));

function ids = sort_desc(w, ids, len)
    % ids sorted by decreasing w(id), ties smaller id first.
    for a = 1:len
        best = a;
        for b = a + 1:len
            if w(ids(b)) > w(ids(best)) || (w(ids(b)) == w(ids(best)) && ids(b) < ids(best))
                best = b;
            end
        end
        tmp = ids(a);
        ids(a) = ids(best);
        ids(best) = tmp;
    end
end

function out = roc_order(B, m, n, cols)
    % Packed [passes, row order (m), column order (n)].
    rows = zeros(1, m);
    for i = 1:m
        rows(i) = i;
    end
    passes = 0;
    while passes < 100
        passes = passes + 1;
        w = zeros(1, m);
        for i = 1:m
            s = 0;
            for b = 1:n
                s = s + B(i, cols(b)) * 2^(n - b);
            end
            w(i) = s;
        end
        new_rows = sort_desc(w, rows, m);
        w = zeros(1, n);
        for j = 1:n
            s = 0;
            for a = 1:m
                s = s + B(new_rows(a), j) * 2^(m - a);
            end
            w(j) = s;
        end
        new_cols = sort_desc(w, cols, n);
        same = 1;
        for i = 1:m
            if new_rows(i) ~= rows(i)
                same = 0;
            end
        end
        for j = 1:n
            if new_cols(j) ~= cols(j)
                same = 0;
            end
        end
        rows = new_rows;
        cols = new_cols;
        if same == 1
            break;
        end
    end
    out = zeros(1, 1 + m + n);
    out(1) = passes;
    for i = 1:m
        out(1 + i) = rows(i);
    end
    for j = 1:n
        out(1 + m + j) = cols(j);
    end
end

function met = cell_metrics(B, m, n, ma, pa, q)
    % [EE voids misfit inside area tau eta1 eta2 eta]
    ee = 0;
    vd = 0;
    inside = 0;
    area = 0;
    n1 = 0;
    for i = 1:m
        for j = 1:n
            n1 = n1 + B(i, j);
            if ma(i) == pa(j)
                area = area + 1;
                if B(i, j) == 1
                    inside = inside + 1;
                else
                    vd = vd + 1;
                end
            elseif B(i, j) == 1
                ee = ee + 1;
            end
        end
    end
    tau = (n1 - ee) / (n1 + vd);
    eta1 = inside / area;
    eta2 = 1 - ee / (m * n - area);
    met = zeros(1, 9);
    met(1) = ee;
    met(2) = vd;
    met(3) = ee + vd;
    met(4) = inside;
    met(5) = area;
    met(6) = tau;
    met(7) = eta1;
    met(8) = eta2;
    met(9) = q * eta1 + (1 - q) * eta2;
end

function res = roc_run(B, m, n, K, q, cols0)
    % Packed: passes; row order; column order; reordered
    % matrix row by row; cuts r1 r2 c1 c2; ma; pa;
    % metrics (9); machines per cell; parts per cell.
    % Length 1 + m + n + m*n + 4 + m + n + 9 + 2K = 208
    % for m = 10, n = 14, K = 3. K must be 3 (cut loops).
    out = roc_order(B, m, n, cols0);
    passes = out(1);
    rows = zeros(1, m);
    cols = zeros(1, n);
    for i = 1:m
        rows(i) = out(1 + i);
    end
    for j = 1:n
        cols(j) = out(1 + m + j);
    end
    R = zeros(m, n);
    for a = 1:m
        for b = 1:n
            R(a, b) = B(rows(a), cols(b));
        end
    end
    % 2-D prefix sums of R: P(a+1, b+1) = sum of
    % R(1..a, 1..b). For any cuts, with inside = ones in
    % the three blocks and area = block cells,
    % misfit = (N1 - inside) + (area - inside).
    P = zeros(m + 1, n + 1);
    for a = 1:m
        rowsum = 0;
        for b = 1:n
            rowsum = rowsum + R(a, b);
            P(a + 1, b + 1) = P(a, b + 1) + rowsum;
        end
    end
    n1 = P(m + 1, n + 1);
    best_misfit = m * n + 1;
    br1 = 1;
    br2 = 2;
    bc1 = 1;
    bc2 = 2;
    for r1 = 1:m - 2
        for r2 = r1 + 1:m - 1
            for c1 = 1:n - 2
                for c2 = c1 + 1:n - 1
                    rb = [0 r1 r2 m];
                    cb = [0 c1 c2 n];
                    inside = 0;
                    area = 0;
                    for k = 1:3
                        inside = inside + P(rb(k + 1) + 1, cb(k + 1) + 1) - P(rb(k) + 1, cb(k + 1) + 1) - P(rb(k + 1) + 1, cb(k) + 1) + P(rb(k) + 1, cb(k) + 1);
                        area = area + (rb(k + 1) - rb(k)) * (cb(k + 1) - cb(k));
                    end
                    misfit = n1 + area - 2 * inside;
                    if misfit < best_misfit
                        best_misfit = misfit;
                        br1 = r1;
                        br2 = r2;
                        bc1 = c1;
                        bc2 = c2;
                    end
                end
            end
        end
    end
    ma = zeros(1, m);
    pa = zeros(1, n);
    for a = 1:m
        k = 1;
        if a > br2
            k = 3;
        elseif a > br1
            k = 2;
        end
        ma(rows(a)) = k;
    end
    for b = 1:n
        k = 1;
        if b > bc2
            k = 3;
        elseif b > bc1
            k = 2;
        end
        pa(cols(b)) = k;
    end
    met = cell_metrics(B, m, n, ma, pa, q);
    res = zeros(1, 208);
    res(1) = passes;
    t = 1;
    for i = 1:m
        t = t + 1;
        res(t) = rows(i);
    end
    for j = 1:n
        t = t + 1;
        res(t) = cols(j);
    end
    for a = 1:m
        for b = 1:n
            t = t + 1;
            res(t) = R(a, b);
        end
    end
    t = t + 1; res(t) = br1;
    t = t + 1; res(t) = br2;
    t = t + 1; res(t) = bc1;
    t = t + 1; res(t) = bc2;
    for i = 1:m
        t = t + 1;
        res(t) = ma(i);
    end
    for j = 1:n
        t = t + 1;
        res(t) = pa(j);
    end
    for s = 1:9
        t = t + 1;
        res(t) = met(s);
    end
    for k = 1:K
        cnt = 0;
        for i = 1:m
            if ma(i) == k
                cnt = cnt + 1;
            end
        end
        t = t + 1;
        res(t) = cnt;
    end
    for k = 1:K
        cnt = 0;
        for j = 1:n
            if pa(j) == k
                cnt = cnt + 1;
            end
        end
        t = t + 1;
        res(t) = cnt;
    end
end
