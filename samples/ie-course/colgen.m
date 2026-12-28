% Column generation for cutting stock: how few stock
% rolls must be cut to meet every order width, when the
% cutting patterns themselves are too many to list in
% advance -- and how does one prove that no pattern one
% has not thought of would do better?
%
% A paper mill cuts stock rolls of length L = 80 into
% five order widths w = [38 34 26 23 18] with demands
% d = [3 4 9 8 10] pieces.  A pattern is a nonnegative
% integer vector a with w*a' <= L: one roll cut into
% a(i) pieces of width i, wasting L - w*a'.  With x(p)
% rolls cut to pattern p, the Gilmore-Gomory master
% problem is
%   min  sum_p x(p)
%   s.t. sum_p a(p,i) x(p) >= d(i)   for every width i,
%        x >= 0,
% over ALL patterns p.  There are only 39 feasible
% patterns here, so this course instance could be
% enumerated; column generation is run anyway, exactly
% as it would be when the pattern set is astronomically
% large, and the enumeration is kept only as a tie
% diagnostic (below) and for the independent witness.
%
% Column generation.  Start from the five single-width
% patterns a = floor(L/w(i)) e_i.  The restricted
% master problem (RMP) is the master LP over the
% patterns generated so far; it is solved with Taraz's
% linprog, whose lambda.ineqlin multipliers of the
% demand rows are the dual prices pi(i) >= 0 of one
% more piece of width i.  A pattern not yet in the RMP
% has reduced cost 1 - pi*a'; it can improve the RMP
% only if pi*a' > 1.  The pricing problem
%   max pi*a'  s.t. w*a' <= L, a integer >= 0
% is an unbounded knapsack, solved exactly here by
% dynamic programming over capacity 0..L (function
% pricing below) -- no pattern list is consulted.  If
% the best pricing value exceeds 1, that pattern is
% added and the RMP re-solved; when it does not, pi is
% feasible for the dual of the FULL master LP
% (pi*a' <= 1 for every pattern), so the RMP value is
% the full LP bound and no ungenerated pattern can
% improve it.  That final pricing value <= 1 is the
% optimality certificate; the iteration count and the
% pattern count are the price paid for it.
%
% What the trace shows, honestly.  The RMP objective
% falls 11.6667 -> 11 -> 11 -> 10.8810 -> 10.7222 ->
% 10.7222: twice a column is added and the objective
% does not move.  The first stall is ordinary
% degeneracy; the second is sharper -- at iteration 5
% the RMP value already equals the LP bound 10.7222,
% yet pricing still finds value 1.0556 > 1, because
% the dual solution linprog returned is optimal for
% the RMP but not for the full dual: the bound is
% reached before it is certified, and one more column
% (and one more iteration) is spent proving what is
% already true.  Pricing ties are counted at every
% iteration by enumerating all count vectors (possible
% only because this instance is tiny): several
% iterations have 2 or 3 distinct optimal pricing
% patterns, and the DP silently returns one of them;
% a different tie-break gives a different trace to the
% same bound.  At the final prices 6 patterns tie at
% pricing value exactly 1.
%
% From LP bound to rolls.  The LP bound is 10.7222, so
% at least ceil(10.7222) = 11 rolls are necessary (the
% cruder width bound sum(w.*d)/L = 848/80 = 10.6 also
% rounds to 11 here).  Rounding the fractional LP
% solution up pattern by pattern gives 12 rolls --
% feasible, one roll worse than necessary: naive
% rounding is not a rounding scheme.  Solving the
% integer master over the 10 generated patterns with
% intlinprog gives 11 rolls meeting every demand, and
% because 11 equals the ceiling of the LP bound, that
% solution is provably optimal over all 39 patterns,
% generated or not -- no branch-and-price tree is
% needed on this instance, and the script says so
% instead of pretending to branch.  The integrality
% gap is 11 - 10.7222 = 0.2778 rolls (2.59 percent of
% the bound).  First-fit decreasing, the obvious
% heuristic a planner might use instead, also uses 12
% rolls.  Column generation's contribution is the
% bound and the certificate, not the integer solution.
%
% Printed values, in order: L, m widths; w; d; total
% pieces; total ordered width; width bound
% sum(w.*d)/L; its ceiling; the m initial patterns
% row by row; number of CG iterations; then per
% iteration: patterns in the RMP, RMP objective, dual
% prices pi, best pricing value, reduced cost
% 1 - value, the pricing pattern, its used width, its
% waste, the number of patterns tied at the best
% pricing value, and 1 if the pattern was added (0 on
% the final, certifying iteration).  Final block:
% number of generated patterns; the patterns row by
% row; waste of each; the LP solution x; production
% A*x; surplus over demand; LP bound; its ceiling;
% number of fractional x entries; x rounded up; rolls
% after rounding up; its production; its surplus; the
% integer solution over generated patterns; its rolls;
% its production; its surplus; its total waste
% (rolls*L - width actually cut, surplus pieces
% included in the cut width); integrality gap
% IP - LP; gap as percent of LP; first-fit decreasing
% bin count; its bin loads; number of stall iterations
% (a column added, objective unchanged to 1e-9); total
% feasible patterns by enumeration; generated share of
% all patterns; 8 flags.
L = 80;
w = [38 34 26 23 18];
d = [3 4 9 8 10];
m = 5;

% Initial patterns: one width per roll, as many as fit.
A = zeros(m, m);
for i = 1:m
    A(i, i) = floor(L / w(i));
end

% Column-generation loop.  Trace rows are accumulated
% and printed after the loop, when the count is known.
maxIter = 50;
traceObj = zeros(maxIter, 1);
tracePi = zeros(maxIter, m);
traceVal = zeros(maxIter, 1);
tracePat = zeros(maxIter, m);
traceTie = zeros(maxIter, 1);
traceAdded = zeros(maxIter, 1);
traceCols = zeros(maxIter, 1);
nIter = 0;
x = [];
obj = 0;
for it = 1:maxIter
    nCols = size(A, 2);
    [x, obj, ef, info, lam] = linprog(ones(nCols, 1), ...
        -A, -d', [], [], zeros(nCols, 1), []);
    pi = lam.ineqlin';
    [val, pat] = pricing(pi, w, L, m);
    nIter = it;
    traceCols(it) = nCols;
    traceObj(it) = obj;
    tracePi(it, :) = pi;
    traceVal(it) = val;
    tracePat(it, :) = pat;
    traceTie(it) = tie_count(pi, w, L, m, val);
    if val > 1 + 1e-9
        traceAdded(it) = 1;
        A = [A, pat'];
    else
        traceAdded(it) = 0;
        break;
    end
end
nCols = size(A, 2);
lpBound = obj;
prodLP = A * x;
surplusLP = prodLP - d';
fracCount = sum(abs(x - round(x)) > 1e-9);
xRound = ceil(x - 1e-9);
rollsRound = sum(xRound);
prodRound = A * xRound;
surplusRound = prodRound - d';

% Integer master over the generated patterns only.
[xIP, objIP, efIP] = intlinprog(ones(nCols, 1), ...
    1:nCols, -A, -d', [], [], zeros(nCols, 1), ...
    ones(nCols, 1) * inf);
xIP = round(xIP);
rollsIP = sum(xIP);
prodIP = A * xIP;
surplusIP = prodIP - d';
wasteIP = rollsIP * L - w * prodIP;
gap = rollsIP - lpBound;
gapPct = 100 * gap / lpBound;

% First-fit decreasing on the individual pieces.
items = [];
for i = 1:m
    items = [items, ones(1, d(i)) * w(i)];
end
items = sort(items, 'descend');
loads = [];
for k = 1:numel(items)
    placed = 0;
    for b = 1:numel(loads)
        if loads(b) + items(k) <= L && placed == 0
            loads(b) = loads(b) + items(k);
            placed = 1;
        end
    end
    if placed == 0
        loads = [loads, items(k)];
    end
end

% Stall iterations and the enumerated pattern total.
stalls = 0;
for it = 2:nIter
    if traceAdded(it - 1) == 1 && ...
            abs(traceObj(it) - traceObj(it - 1)) < 1e-9
        stalls = stalls + 1;
    end
end
totalPatterns = tie_count(zeros(1, m), w, L, m, -inf);

pr([L m]);
pr(w);
pr(d);
pr(sum(d));
pr(w * d');
pr((w * d') / L);
pr(ceil((w * d') / L - 1e-9));
for i = 1:m
    pr(A(i, 1:m));
end
pr(nIter);
for it = 1:nIter
    pr(traceCols(it));
    pr(traceObj(it));
    pr(tracePi(it, :));
    pr(traceVal(it));
    pr(1 - traceVal(it));
    pr(tracePat(it, :));
    pr(w * tracePat(it, :)');
    pr(L - w * tracePat(it, :)');
    pr(traceTie(it));
    pr(traceAdded(it));
end
pr(nCols);
for i = 1:m
    pr(A(i, :));
end
wastePat = zeros(1, nCols);
for p = 1:nCols
    wastePat(p) = L - w * A(:, p);
end
pr(wastePat);
pr(x);
pr(prodLP);
pr(surplusLP);
pr(lpBound);
pr(ceil(lpBound - 1e-9));
pr(fracCount);
pr(xRound);
pr(rollsRound);
pr(prodRound);
pr(surplusRound);
pr(xIP);
pr(rollsIP);
pr(prodIP);
pr(surplusIP);
pr(wasteIP);
pr(gap);
pr(gapPct);
pr(numel(loads));
pr(loads);
pr(stalls);
pr(totalPatterns);
pr(nCols / totalPatterns);

% Flags.
pr(double(traceVal(nIter) <= 1 + 1e-9 ...
    && traceAdded(nIter) == 0));
pr(double(all(diff(traceObj(1:nIter)) <= 1e-9) ...
    && stalls == 2));
pr(double(abs(traceObj(nIter - 1) - lpBound) < 1e-9 ...
    && traceVal(nIter - 1) > 1.05));
pr(double(rollsIP == ceil(lpBound - 1e-9) ...
    && all(surplusIP >= 0)));
pr(double(rollsRound == rollsIP + 1 ...
    && all(surplusRound >= 0)));
pr(double(numel(loads) == rollsIP + 1));
pr(double(max(traceTie(1:nIter - 1)) >= 2 ...
    && traceTie(nIter) == 6));
pr(double(nCols == 10 && totalPatterns == 39 ...
    && fracCount == 4));

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function [val, pat] = pricing(pi, w, L, m)
    % Exact unbounded-knapsack pricing by DP over
    % capacity: f(c+1) = best pi-value using width at
    % most c.  Ties keep the earliest item tried, so
    % the returned pattern is one of possibly several
    % optimal pricing patterns, chosen silently.
    f = zeros(1, L + 1);
    choice = zeros(1, L + 1);
    for c = 1:L
        best = f(c);
        ch = 0;
        for i = 1:m
            if w(i) <= c && ...
                    f(c - w(i) + 1) + pi(i) > best + 1e-12
                best = f(c - w(i) + 1) + pi(i);
                ch = i;
            end
        end
        f(c + 1) = best;
        choice(c + 1) = ch;
    end
    val = f(L + 1);
    pat = zeros(1, m);
    c = L;
    while c > 0
        ch = choice(c + 1);
        if ch == 0
            c = c - 1;
        else
            pat(ch) = pat(ch) + 1;
            c = c - w(ch);
        end
    end
end

function cnt = tie_count(pi, w, L, m, val)
    % Diagnostic only: enumerate every count vector
    % (odometer over 0..floor(L/w(i))) and count the
    % feasible nonempty patterns with pi*a' within
    % 1e-9 of val.  With val = -inf this counts all
    % feasible nonempty patterns.  Column generation
    % itself never enumerates; on a real instance this
    % loop is exactly what pricing exists to avoid.
    bounds = floor(L ./ w);
    a = zeros(1, m);
    cnt = 0;
    total = prod(bounds + 1);
    for idx = 1:total
        if any(a > 0) && w * a' <= L && ...
                pi * a' >= val - 1e-9
            cnt = cnt + 1;
        end
        % Odometer increment, last width fastest.
        j = m;
        while j >= 1
            a(j) = a(j) + 1;
            if a(j) <= bounds(j)
                break;
            end
            a(j) = 0;
            j = j - 1;
        end
    end
end
