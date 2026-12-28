% One-dimensional cutting stock by column generation:
% stock bars of length L are cut into pieces of five
% lengths lens(i) with demands dem(i). A cutting
% pattern is a count vector a = (a(1), ..., a(5)) with
% sum_i lens(i)*a(i) <= L; using pattern j x(j) times
% must meet every demand, and the number of stock bars
% is minimised:
%     min  sum_j x(j)
%     s.t. sum_j a(i, j)*x(j) >= dem(i)  for all i,
%          x(j) >= 0.
% With x(j) integer this is the cutting-stock problem;
% with x(j) real it is its LP relaxation, the classic
% Gilmore-Gomory bound. The pattern set is far too
% large to list in general, so the LP is solved by
% column generation instead:
%
%   * The restricted master problem (RMP) is the LP
%     over the patterns generated so far, starting from
%     the five single-length patterns (pattern i cuts
%     floor(L/lens(i)) pieces of length i and nothing
%     else). linprog solves the RMP; its dual variables
%     pi(i) >= 0 price one more demanded piece of
%     length i, in stock bars.
%   * The pricing subproblem asks for the pattern of
%     maximum dual value, max sum_i pi(i)*a(i) subject
%     to sum_i lens(i)*a(i) <= L, a(i) integer >= 0:
%     an unbounded knapsack, solved exactly here by
%     dynamic programming over capacity. All lengths
%     and stock lengths are multiples of unit = 50 mm,
%     so the DP runs in 50 mm units (capacity L/50).
%     A pattern with dual value above 1 has negative
%     reduced cost 1 - sum_i pi(i)*a(i) and enters the
%     RMP; when the best pattern values at most 1, no
%     pattern anywhere can improve the LP, pi is dual
%     feasible for the full pattern set, and the RMP
%     objective is the LP optimum -- a lower bound on
%     every integer solution.
%
% The integer solution is then intlinprog over the
% generated patterns only (the usual Gilmore-Gomory
% heuristic: in general an upper bound, not a proof).
% Here it is a proof in all three cases below, because
% the integer count equals ceil(LP optimum), and no
% integer solution can use fewer bars than the ceiling
% of the LP bound. Two cheaper integer answers are
% printed for contrast: rounding the LP solution up
% pattern by pattern (ceil of each x(j)), and
% first-fit decreasing (FFD) on the expanded piece
% list, the textbook bin-packing heuristic.
%
% Waste accounting for the integer solution: of the
% intObj*L mm bought, totalLen = sum_i lens(i)*dem(i)
% is demanded product; the rest is waste, split into
% trim waste (offcuts: intObj*L minus the length of
% everything actually cut) and overproduction (pieces
% cut beyond demand, valued at their length). The
% integrality gap is intObj - LP optimum, absolute and
% in percent of the LP optimum.
%
% Base case: L = 6000 mm bars, lengths
% 2650/2200/1850/1300/850 mm, demands 41/58/73/99/130.
% Sensitivity, each re-solved from scratch by the same
% column generation: (A) every demand up 20 percent,
% rounded up to whole pieces; (B) longer stock,
% L = 7500 mm, base demands.
%
% Printed values, in order: number of lengths m; the
% lengths lens(1..m); the DP unit. Then one block per
% case (base, demand +20%, stock 7500):
%   stock length L; demands dem(1..m); total demanded
%   length; length lower bound totalLen/L and its
%   ceiling; RMP solves (column-generation iterations);
%   patterns in the final RMP (initial m plus
%   generated); per iteration: RMP objective, pricing
%   value max sum_i pi(i)*a(i), reduced cost
%   1 - pricing value; per final pattern: counts
%   a(1..m), used length, trim per bar, LP count x(j),
%   integer count, rounded-up count ceil(x(j));
%   dual prices pi(1..m); sum_i dem(i)*pi(i); that sum
%   minus the LP optimum (strong duality check);
%   LP optimum; ceil(LP optimum); integer bars;
%   produced(1..m); surplus(1..m); trim waste mm;
%   overproduction mm; total waste mm; waste percent
%   of stock bought; trim percent; integrality gap in
%   bars and in percent; rounding bars and its excess
%   over the integer optimum; FFD bars and its excess;
%   linprog exitflag; intlinprog exitflag.
% Finally six sensitivity deltas: demand +20% minus
% base (LP optimum, integer bars, waste percent), then
% stock 7500 minus base (same three).
lens = [2650 2200 1850 1300 850];   % piece lengths, mm
dem = [41 58 73 99 130];            % base demands
Lbase = 6000;                       % base stock length, mm
growth = 1.2;                       % sensitivity A factor
Lalt = 7500;                        % sensitivity B stock, mm
unit = 50;                          % knapsack DP unit, mm
m = length(lens);

fprintf('%.10g\n', m);
print_row(lens);
fprintf('%.10g\n', unit);

[lp1, int1, waste1] = run_case(Lbase, lens, dem, unit);
dem2 = ceil(growth * dem);
[lp2, int2, waste2] = run_case(Lbase, lens, dem2, unit);
[lp3, int3, waste3] = run_case(Lalt, lens, dem, unit);

fprintf('%.10g\n', lp2 - lp1);
fprintf('%.10g\n', int2 - int1);
fprintf('%.10g\n', waste2 - waste1);
fprintf('%.10g\n', lp3 - lp1);
fprintf('%.10g\n', int3 - int1);
fprintf('%.10g\n', waste3 - waste1);

function [lpObj, intObj, wastePct] = run_case(L, lens, dem, unit)
    % One cutting-stock case: column generation for the
    % LP bound, intlinprog over the generated patterns,
    % rounding and FFD contrasts; prints the case block
    % documented in the header.
    m = length(lens);
    cap = L / unit;          % knapsack capacity, units
    w = lens / unit;         % piece lengths, units

    % Initial patterns: single-length, maximal count.
    P = zeros(m, m);
    for i = 1:m
        P(i, i) = floor(L / lens(i));
    end

    % Column generation.
    hist = zeros(100, 2);    % RMP objective, pricing value
    iter = 0;
    while true
        iter = iter + 1;
        nc = size(P, 2);
        [x, lpObj, lpFlag, ~, lam] = linprog(ones(nc, 1), ...
            -P, -dem', [], [], zeros(nc, 1), []);
        pi = lam.ineqlin;    % dual prices, pi(i) >= 0
        [pat, priceVal] = pricing(pi, w, cap, m);
        hist(iter, 1) = lpObj;
        hist(iter, 2) = priceVal;
        if priceVal <= 1 + 1e-9
            break;
        end
        dup = 0;
        for j = 1:nc
            same = 1;
            for i = 1:m
                if P(i, j) ~= pat(i)
                    same = 0;
                end
            end
            if same == 1
                dup = 1;
            end
        end
        if dup == 1
            break;
        end
        P = [P pat'];
    end
    nc = size(P, 2);

    % Integer solution over the generated patterns.
    [xi, intObj, intFlag] = intlinprog(ones(nc, 1), 'all', ...
        -P, -dem', [], [], zeros(nc, 1), []);
    xi = round(xi);
    intObj = round(intObj);

    % Rounding the LP solution up, pattern by pattern.
    xr = ceil(x - 1e-9) + 0;   % +0 turns a printed -0 into 0
    roundObj = sum(xr);

    % First-fit decreasing on the expanded piece list.
    ffdObj = ffd(L, lens, dem, m);

    produced = P * xi;
    surplus = produced - dem';
    totalLen = lens * dem';
    trim = intObj * L - lens * produced;
    over = lens * surplus;
    waste = intObj * L - totalLen;
    wastePct = 100 * waste / (intObj * L);

    fprintf('%.10g\n', L);
    print_row(dem);
    fprintf('%.10g\n', totalLen);
    fprintf('%.10g\n', totalLen / L);
    fprintf('%.10g\n', ceil(totalLen / L));
    fprintf('%.10g\n', iter);
    fprintf('%.10g\n', nc);
    for k = 1:iter
        fprintf('%.10g\n', hist(k, 1));
        fprintf('%.10g\n', hist(k, 2));
        fprintf('%.10g\n', 1 - hist(k, 2));
    end
    for j = 1:nc
        for i = 1:m
            fprintf('%.10g\n', P(i, j));
        end
        used = 0;
        for i = 1:m
            used = used + lens(i) * P(i, j);
        end
        fprintf('%.10g\n', used);
        fprintf('%.10g\n', L - used);
        fprintf('%.10g\n', x(j));
        fprintf('%.10g\n', xi(j));
        fprintf('%.10g\n', xr(j));
    end
    for i = 1:m
        fprintf('%.10g\n', pi(i));
    end
    fprintf('%.10g\n', dem * pi);
    fprintf('%.10g\n', dem * pi - lpObj);
    fprintf('%.10g\n', lpObj);
    fprintf('%.10g\n', ceil(lpObj - 1e-9));
    fprintf('%.10g\n', intObj);
    for i = 1:m
        fprintf('%.10g\n', produced(i));
    end
    for i = 1:m
        fprintf('%.10g\n', surplus(i));
    end
    fprintf('%.10g\n', trim);
    fprintf('%.10g\n', over);
    fprintf('%.10g\n', waste);
    fprintf('%.10g\n', wastePct);
    fprintf('%.10g\n', 100 * trim / (intObj * L));
    fprintf('%.10g\n', intObj - lpObj);
    fprintf('%.10g\n', 100 * (intObj / lpObj - 1));
    fprintf('%.10g\n', roundObj);
    fprintf('%.10g\n', roundObj - intObj);
    fprintf('%.10g\n', ffdObj);
    fprintf('%.10g\n', ffdObj - intObj);
    fprintf('%.10g\n', lpFlag);
    fprintf('%.10g\n', intFlag);
end

function [pat, bestVal] = pricing(pi, w, cap, m)
    % Unbounded knapsack: max sum_i pi(i)*a(i) subject to
    % sum_i w(i)*a(i) <= cap, a(i) integer >= 0, by DP
    % over capacity in DP units. dp(c+1) is the best
    % value using at most c units; pick(c+1) is the last
    % piece length in an optimal fill of capacity c
    % (0 = leave the last unit empty), which reconstructs
    % one optimal pattern. Ties keep the earlier fill.
    dp = zeros(1, cap + 1);
    pick = zeros(1, cap + 1);
    for c = 1:cap
        dp(c + 1) = dp(c);
        pick(c + 1) = 0;
        for i = 1:m
            if w(i) <= c && dp(c - w(i) + 1) + pi(i) ...
                    > dp(c + 1) + 1e-12
                dp(c + 1) = dp(c - w(i) + 1) + pi(i);
                pick(c + 1) = i;
            end
        end
    end
    bestVal = dp(cap + 1);
    pat = zeros(1, m);
    c = cap;
    while c > 0
        i = pick(c + 1);
        if i == 0
            c = c - 1;
        else
            pat(i) = pat(i) + 1;
            c = c - w(i);
        end
    end
end

function bars = ffd(L, lens, dem, m)
    % First-fit decreasing: pieces largest first, each
    % into the first open bar with room, else a new bar.
    items = zeros(1, sum(dem));
    pos = 0;
    for i = 1:m
        for k = 1:dem(i)
            pos = pos + 1;
            items(pos) = lens(i);
        end
    end
    items = sort(items, 'descend');
    room = zeros(1, sum(dem));   % free mm per open bar
    bars = 0;
    for k = 1:length(items)
        placed = 0;
        for bIdx = 1:bars
            if placed == 0 && room(bIdx) >= items(k)
                room(bIdx) = room(bIdx) - items(k);
                placed = 1;
            end
        end
        if placed == 0
            bars = bars + 1;
            room(bars) = L - items(k);
        end
    end
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
