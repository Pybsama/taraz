% Location set covering (LSCP): how few
% ambulance stations cover every demand
% zone within a response standard?  Exact
% optimum by complete subset enumeration,
% certified against a packing lower bound,
% two greedy heuristics, secondary criteria
% among the optima (backup coverage versus
% nearest-station distance), the maximal-
% covering contrast at p = optimum - 1, a
% backup-coverage variant for high-demand
% zones, and sensitivity to the standard
% and to losing one candidate site, each
% re-solved exactly.
%
% Model.  n = 16 demand zones with yearly
% call demand dem(i); m = 12 candidate
% station sites.  D(i,j) is the Euclidean
% distance (km) from zone i to site j and
% A(i,j) = 1 when D(i,j) <= S, the response
% standard S = 5 km: a station at j covers
% zone i.  Decision: choose the fewest
% sites so every zone is covered at least
% once (Toregas et al.'s location set
% covering problem).  Demand does not
% enter the primary objective -- every
% zone must be covered, however small --
% it enters the secondary criteria and
% the maximal-covering contrast.
%
% Exact solver.  All 2^m = 4096 subsets
% are enumerated at once: B is the
% 4096-by-m 0/1 matrix of subset
% membership (row r+1 is mask r, bit j-1
% for site j), so C = B * A' gives, for
% every subset and zone, how many chosen
% stations cover that zone.  The optimum
% is the smallest subset size whose row
% of C is everywhere >= 1; optimal
% subsets are counted exactly, and "first"
% always means first in mask order.
% The same table yields, for each p, the
% most zones and the most demand any p
% stations can cover (the maximal
% covering contrast), and the backup
% variant below by changing the required
% coverage vector.
%
% Lower bounds.  (i) Counting: one station
% covers at most max_j sum_i A(i,j) zones,
% so stations >= ceil(n / that max); the
% demand analogue uses covered demand.
% (ii) Packing: zones no two of which
% share a covering site each need their
% own station, so stations >= size of a
% largest such packing, found exactly by
% enumerating all 2^n zone subsets against
% the incompatibility matrix A * A' > 0.
% Here the packing bound is tight and the
% counting bound is not: the packing is
% the optimality certificate.
%
% Heuristics.  Greedy set cover, twice:
% repeatedly add the site covering the
% most still-uncovered zones (G1), or the
% most still-uncovered demand (G2); ties
% to the smaller site index.  Gaps are
% stations over the exact optimum.
%
% Secondary criteria among optimal
% station sets: backup coverage (zones,
% and demand, covered at least twice) and
% nearest-station distance (mean,
% demand-weighted mean, worst zone).
% The set maximising backup demand and
% the set minimising demand-weighted
% distance are both reported; they need
% not coincide, and here they do not.
%
% Backup variant.  Zones with demand at
% least thr must be covered at least
% twice, the rest at least once; solved
% exactly for thr = 50, 60, 70.
%
% Sensitivity, each point re-solved
% exactly: standard S in 4..6 (at S = 4
% one zone has no covering site at all,
% so the problem is infeasible, reported
% as optimum 0); and each candidate site
% removed in turn (removing the sole site
% covering some zone is likewise
% infeasible).
%
% Instance.  Synthetic, chosen for this
% workflow, not measured: 16 zones on a
% 20-by-14 km map, demands 28..85 summing
% to 790 calls a year, 12 candidate sites.
% Selected so that the packing bound
% certifies the optimum, both greedy rules
% overshoot by one station, four optimal
% sets trade backup coverage against
% distance, and one site is essential.
% A teaching instance, not a typical-case
% estimate.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: n, m, S, total demand, mean,
%     max and min demand;
%   zone x (n), zone y (n), demand (n),
%     site x (m), site y (m);
%   distance matrix D row by row (n*m),
%     coverage matrix A row by row (n*m);
%   covering sites per zone (n), zones
%     covered per site (m), demand covered
%     per site (m);
%   derived: coverage density, mean sites
%     per zone, zones with a sole covering
%     site, those zone indices padded with
%     0 to 4, their sole sites padded to 4;
%   bounds: zone-counting bound, demand-
%     counting bound, packing bound, first
%     largest packing padded to 8, number
%     of largest packings, combined bound;
%   optimum: stations, number of optimal
%     sets, first optimal set padded to 8,
%     site frequencies among optimal sets
%     (m), essential sites (in every
%     optimum) padded to 6, their count;
%   first optimum detail: coverage counts
%     per zone (n), zones covered twice or
%     more, demand covered twice or more,
%     mean / demand-weighted / worst
%     nearest-station distance;
%   secondary optima: max backup demand
%     among optima and its set padded to 8,
%     its backup zones; min demand-weighted
%     nearest distance among optima and
%     its set padded to 8, its backup
%     demand;
%   per p = 1..6: p, most zones covered,
%     most demand covered, that demand as
%     % of total, first set attaining the
%     demand max padded to 6;
%   per greedy G1, G2: stations, gap,
%     gap %, chosen sites in order padded
%     to 8;
%   backup sweep, per thr: thr, zones
%     needing double coverage, optimum
%     stations, number of optimal sets,
%     first optimal set padded to 8;
%   standard sweep, per S: S, zones with
%     no covering site, feasible flag,
%     optimum (0 if infeasible), number
%     of optimal sets;
%   site-removal sweep, per site: site,
%     feasible flag, optimum (0 if
%     infeasible), increase over the full
%     optimum (-1 if infeasible).

n = 16;
m = 12;
S = 5;
zx = [2, 2, 2, 6, 6, 6, 10, 10, 10, 14, ...
    14, 14, 18, 18, 18, 12];
zy = [2, 7, 12, 3, 8, 13, 2, 7, 12, 3, ...
    8, 13, 2, 7, 12, 5];
dem = [42, 35, 28, 55, 70, 40, 48, 85, ...
    62, 38, 66, 45, 30, 52, 36, 58];
cx = [3, 3, 7, 7, 11, 11, 15, 15, 18, 5, ...
    13, 9];
cy = [4, 10, 5, 11, 4, 10, 5, 11, 7, 13, ...
    13, 8];
total = sum(dem);

D = zeros(n, m);
for i = 1:n
    for j = 1:m
        D(i, j) = sqrt((zx(i) - cx(j)) ^ 2 ...
            + (zy(i) - cy(j)) ^ 2);
    end
end
A = double(D <= S);
zoneopts = sum(A, 2)';
sitezones = sum(A, 1);
sitedem = dem * A;

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
fprintf('%.10g\n', S);
fprintf('%.10g\n', total);
fprintf('%.10g\n', mean(dem));
fprintf('%.10g\n', max(dem));
fprintf('%.10g\n', min(dem));
pr(zx);
pr(zy);
pr(dem);
pr(cx);
pr(cy);
for i = 1:n
    pr(D(i, :));
end
for i = 1:n
    pr(A(i, :));
end
pr(zoneopts);
pr(sitezones);
pr(sitedem);
fprintf('%.10g\n', sum(sum(A)) / (n * m));
fprintf('%.10g\n', mean(zoneopts));
solezones = find(zoneopts == 1);
fprintf('%.10g\n', length(solezones));
prpad(solezones, 4);
solesites = zeros(1, length(solezones));
for t = 1:length(solezones)
    solesites(t) = find(A(solezones(t), :) == 1);
end
prpad(solesites, 4);

% --- all subsets, vectorised -------------------
masks = (0:2 ^ m - 1)';
B = mod(floor(masks ./ (2 .^ (0:m - 1))), 2);
pop = sum(B, 2);
C = B * A';
zonescov = sum(C >= 1, 2);
demcov = (C >= 1) * dem';
doublezones = sum(C >= 2, 2);
doubledem = (C >= 2) * dem';
feas = zonescov == n;

% --- lower bounds ------------------------------
countlb = ceil(n / max(sitezones));
demlb = ceil(total / max(sitedem));
zmasks = (0:2 ^ n - 1)';
Bz = mod(floor(zmasks ./ (2 .^ (0:n - 1))), 2);
zpop = sum(Bz, 2);
G = double(A * A' > 0);
paircount = sum((Bz * G) .* Bz, 2);
packfeas = paircount == zpop;
packlb = max(zpop(packfeas));
packrows = find(packfeas & zpop == packlb);
fprintf('%.10g\n', countlb);
fprintf('%.10g\n', demlb);
fprintf('%.10g\n', packlb);
prpad(find(Bz(packrows(1), :) == 1), 8);
fprintf('%.10g\n', length(packrows));
fprintf('%.10g\n', max([countlb, demlb, packlb]));

% --- exact optimum -----------------------------
opt = min(pop(feas));
optrows = find(feas & pop == opt);
firstset = find(B(optrows(1), :) == 1);
freq = sum(B(optrows, :), 1);
essential = find(freq == length(optrows));
fprintf('%.10g\n', opt);
fprintf('%.10g\n', length(optrows));
prpad(firstset, 8);
pr(freq);
prpad(essential, 6);
fprintf('%.10g\n', length(essential));

% --- first optimum detail ----------------------
covcount = C(optrows(1), :);
pr(covcount);
fprintf('%.10g\n', doublezones(optrows(1)));
fprintf('%.10g\n', doubledem(optrows(1)));
[avgd, wavgd, worstd] = nearstats(D, dem, firstset);
fprintf('%.10g\n', avgd);
fprintf('%.10g\n', wavgd);
fprintf('%.10g\n', worstd);

% --- secondary criteria among optima -----------
bestback = max(doubledem(optrows));
backrow = optrows(find(doubledem(optrows) ...
    == bestback, 1));
fprintf('%.10g\n', bestback);
prpad(find(B(backrow, :) == 1), 8);
fprintf('%.10g\n', doublezones(backrow));
bestw = Inf;
bestwrow = optrows(1);
for t = 1:length(optrows)
    members = find(B(optrows(t), :) == 1);
    [a1, w1, w2] = nearstats(D, dem, members);
    if w1 < bestw
        bestw = w1;
        bestwrow = optrows(t);
    end
end
fprintf('%.10g\n', bestw);
prpad(find(B(bestwrow, :) == 1), 8);
fprintf('%.10g\n', doubledem(bestwrow));

% --- maximal-covering contrast, p = 1..6 -------
for p = 1:6
    rows = pop == p;
    mz = max(zonescov(rows));
    md = max(demcov(rows));
    rowidx = find(rows & demcov == md, 1);
    fprintf('%.10g\n', p);
    fprintf('%.10g\n', mz);
    fprintf('%.10g\n', md);
    fprintf('%.10g\n', 100 * md / total);
    prpad(find(B(rowidx, :) == 1), 6);
end

% --- greedy heuristics -------------------------
for g = 1:2
    uncovered = ones(1, n);
    chosen = [];
    while sum(uncovered) > 0
        gain = zeros(1, m);
        for j = 1:m
            if g == 1
                gain(j) = sum(uncovered ...
                    .* A(:, j)');
            else
                gain(j) = sum(uncovered ...
                    .* dem .* A(:, j)');
            end
        end
        [gv, gj] = max(gain);
        chosen = [chosen, gj];
        uncovered = uncovered .* (1 - A(:, gj)');
    end
    fprintf('%.10g\n', length(chosen));
    fprintf('%.10g\n', length(chosen) - opt);
    fprintf('%.10g\n', 100 * (length(chosen) ...
        - opt) / opt);
    prpad(chosen, 8);
end

% --- backup-coverage variant -------------------
for thr = [50, 60, 70]
    req = 1 + double(dem >= thr);
    bfeas = sum(C >= repmat(req, 2 ^ m, 1), 2) == n;
    bopt = min(pop(bfeas));
    brows = find(bfeas & pop == bopt);
    fprintf('%.10g\n', thr);
    fprintf('%.10g\n', sum(dem >= thr));
    fprintf('%.10g\n', bopt);
    fprintf('%.10g\n', length(brows));
    prpad(find(B(brows(1), :) == 1), 8);
end

% --- standard sweep ----------------------------
for svals = [4, 4.5, 5, 5.5, 6]
    As = double(D <= svals);
    Cs = B * As';
    sfeas = sum(Cs >= 1, 2) == n;
    fprintf('%.10g\n', svals);
    fprintf('%.10g\n', sum(sum(As, 2) == 0));
    if sum(sfeas) > 0
        sopt = min(pop(sfeas));
        fprintf('%.10g\n', 1);
        fprintf('%.10g\n', sopt);
        fprintf('%.10g\n', ...
            sum(sfeas & pop == sopt));
    else
        fprintf('%.10g\n', 0);
        fprintf('%.10g\n', 0);
        fprintf('%.10g\n', 0);
    end
end

% --- site-removal sweep ------------------------
for j = 1:m
    rows = B(:, j) == 0;
    rfeas = feas & rows;
    fprintf('%.10g\n', j);
    if sum(rfeas) > 0
        ropt = min(pop(rfeas));
        fprintf('%.10g\n', 1);
        fprintf('%.10g\n', ropt);
        fprintf('%.10g\n', ropt - opt);
    else
        fprintf('%.10g\n', 0);
        fprintf('%.10g\n', 0);
        fprintf('%.10g\n', -1);
    end
end

function pr(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function prpad(v, width)
    for i = 1:width
        if i <= length(v)
            fprintf('%.10g\n', v(i));
        else
            fprintf('%.10g\n', 0);
        end
    end
end

function [avgd, wavgd, worstd] = nearstats(D, dem, members)
    % Nearest chosen station per zone: plain
    % mean, demand-weighted mean, worst zone.
    n = size(D, 1);
    near = zeros(1, n);
    for i = 1:n
        near(i) = min(D(i, members));
    end
    avgd = mean(near);
    wavgd = sum(dem .* near) / sum(dem);
    worstd = max(near);
end
