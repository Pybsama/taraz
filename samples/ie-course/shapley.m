% Cooperative cost allocation by the Shapley
% value for a joint-replenishment (shared
% warehouse ordering) cost game: five departments
% can order together through one warehouse and
% must split the joint annual cost so that no
% department or subgroup prefers to break away.
% After Shapley, "A value for n-person games"
% (1953), for the value; Shapley, "Cores of convex
% games" (1971), for the core of a concave cost
% game; and Meca, Timmer, Garcia-Jurado and Borm,
% "Inventory games" (2004), for inventory cost
% games of this form.
%
% Model.  Department i has annual demand D(i),
% minor (line-item) ordering cost k(i) per joint
% order it joins, and holding cost h(i) per unit
% per year.  A coalition S ordering jointly pays
% the major setup K0 plus the minor costs of its
% members on every order, and orders on a common
% cycle of length T years, so its annual cost is
%   (K0 + sum_{i in S} k(i)) / T
%     + (T / 2) * sum_{i in S} h(i) D(i),
% minimised at T*(S) = sqrt(2 (K0 + sum k) /
% sum h D), giving the characteristic function
%   c(S) = sqrt(2 (K0 + sum_{i in S} k(i))
%               * sum_{i in S} h(i) D(i)),
% with c(empty) = 0.  A department alone pays the
% same formula with S a singleton: its own EOQ
% cost including the full major setup.  All five
% departments are heterogeneous: department 1 has
% the largest demand but cheap holding,
% department 2 a modest demand with the dearest
% minor setup and holding, department 4 tiny
% demand with very dear holding.  Parameters are
% synthetic teaching values.
%
% Allocation.  The Shapley value is computed by
% exact subset enumeration,
%   phi(i) = sum_{S not containing i}
%     |S|! (n - |S| - 1)! / n!
%     * (c(S + i) - c(S)),   n = 5,
% and compared with an equal split of c(N) and a
% split proportional to demand.  For each split
% the core test lists how many of the 30 proper
% nonempty coalitions block it, i.e. pay more
% than their stand-alone coalition cost c(S)
% (excess sum_{i in S} x(i) - c(S) > 0), the
% largest excess and the worst coalition as a
% bit mask (bit i - 1 set means department i is
% in).  The full marginal-contribution table
% c(S + i) - c(S) over all 16 subsets S of the
% other departments is printed, then the fairness
% axioms are checked on variants of the game:
% efficiency, symmetry (department 5 replaced by
% a clone of department 3), and the dummy axiom
% (department 5 with zero demand and zero minor
% cost).  Sensitivity: the major setup K0 swept
% over [0 100 250 500 1000 2000] and department
% 1 demand scaled by [0.5 1 2 4].  Finally the
% submodularity (concavity) certificate: the
% largest increase of a marginal contribution
% when the coalition it joins grows by one
% member; nonpositive means the game is concave
% and the Shapley value lies in the core.
%
% Printed values, in order (369 numbers):
% K0; demands D (5); minor costs k (5); holding
% rates h (5); holding weights h(i) D(i) (5);
% coalition table for masks 1..31: mask, size,
% c(S), optimal cycle T*(S) in years (31 x 4);
% grand-coalition summary: c(N), sum of
% stand-alone costs, cooperation saving, saving
% as a fraction of stand-alone sum, T*(N),
% orders per year, annual setup cost at T*(N),
% annual holding cost at T*(N), order quantities
% D(i) T*(N) (5); Shapley allocation phi (5),
% shares phi / c(N) (5), saving against
% stand-alone (5), saving fraction (5); equal
% split: allocation (5), allocation minus phi
% (5), blocking-coalition count, largest excess,
% worst mask; proportional-to-demand split: the
% same 13; Shapley core test: blocking count,
% largest excess, minimum slack, tightest mask,
% minimum slack by coalition size 1..4 (4);
% marginal-contribution table: for each
% department i, c(S + i) - c(S) for the 16 subsets
% S of the others in bit order over the other
% departments in increasing index order (5 x 16),
% then the Shapley-weighted sum of each row (5);
% axioms: efficiency residual sum phi - c(N),
% symmetry-variant phi(3), phi(5), their
% difference, symmetry-variant c(N), dummy-
% variant phi(5), dummy-variant c(N), dummy
% residual (sum of the other four phi minus
% dummy c(N)); K0 sweep, each row K0, c(N), phi
% (5); demand-scale sweep, each row multiplier,
% c(N), phi(1), phi(1) / c(N); residuals:
% sum phi - c(N), sum equal - c(N), sum
% proportional - c(N), largest marginal-
% contribution increase (submodularity
% certificate), core flag, individual-rationality
% flag (every phi(i) <= c({i})).
% One number per line, %.10g.

K0 = 500;
D = [4000 1000 600 200 3000];
k = [20 80 10 5 50];
h = [1 5 2 8 1.2];

fprintf('%.10g\n', K0);
for i = 1:5
    fprintf('%.10g\n', D(i));
end
for i = 1:5
    fprintf('%.10g\n', k(i));
end
for i = 1:5
    fprintf('%.10g\n', h(i));
end
for i = 1:5
    fprintf('%.10g\n', h(i) * D(i));
end

% Coalition table, masks 1..31.
for mask = 1:31
    fprintf('%.10g\n', mask);
    fprintf('%.10g\n', popcount(mask));
    fprintf('%.10g\n', coalCost(mask, D, k, h, K0));
    fprintf('%.10g\n', coalT(mask, D, k, h, K0));
end

% Grand-coalition summary.
grand = coalCost(31, D, k, h, K0);
sumAlone = 0;
alone = zeros(1, 5);
for i = 1:5
    alone(i) = coalCost(2^(i - 1), D, k, h, K0);
    sumAlone = sumAlone + alone(i);
end
tGrand = coalT(31, D, k, h, K0);
sumK = 0;
sumHD = 0;
for i = 1:5
    sumK = sumK + k(i);
    sumHD = sumHD + h(i) * D(i);
end
fprintf('%.10g\n', grand);
fprintf('%.10g\n', sumAlone);
fprintf('%.10g\n', sumAlone - grand);
fprintf('%.10g\n', (sumAlone - grand) / sumAlone);
fprintf('%.10g\n', tGrand);
fprintf('%.10g\n', 1 / tGrand);
fprintf('%.10g\n', (K0 + sumK) / tGrand);
fprintf('%.10g\n', tGrand / 2 * sumHD);
for i = 1:5
    fprintf('%.10g\n', D(i) * tGrand);
end

% Shapley allocation by exact subset enumeration.
phi = shapleyAlloc(D, k, h, K0);
for i = 1:5
    fprintf('%.10g\n', phi(i));
end
for i = 1:5
    fprintf('%.10g\n', phi(i) / grand);
end
for i = 1:5
    fprintf('%.10g\n', alone(i) - phi(i));
end
for i = 1:5
    fprintf('%.10g\n', 1 - phi(i) / alone(i));
end

% Equal split and proportional-to-demand split,
% each with its core test.
eq = zeros(1, 5);
prop = zeros(1, 5);
sumD = 0;
for i = 1:5
    sumD = sumD + D(i);
end
for i = 1:5
    eq(i) = grand / 5;
    prop(i) = grand * D(i) / sumD;
end
for i = 1:5
    fprintf('%.10g\n', eq(i));
end
for i = 1:5
    fprintf('%.10g\n', eq(i) - phi(i));
end
csEq = coreStats(eq, D, k, h, K0);
fprintf('%.10g\n', csEq(1));
fprintf('%.10g\n', csEq(2));
fprintf('%.10g\n', csEq(3));
for i = 1:5
    fprintf('%.10g\n', prop(i));
end
for i = 1:5
    fprintf('%.10g\n', prop(i) - phi(i));
end
csProp = coreStats(prop, D, k, h, K0);
fprintf('%.10g\n', csProp(1));
fprintf('%.10g\n', csProp(2));
fprintf('%.10g\n', csProp(3));

% Shapley core test.
csPhi = coreStats(phi, D, k, h, K0);
fprintf('%.10g\n', csPhi(1));
fprintf('%.10g\n', csPhi(2));
fprintf('%.10g\n', -csPhi(2));
fprintf('%.10g\n', csPhi(3));
for s = 1:4
    fprintf('%.10g\n', csPhi(3 + s));
end

% Marginal-contribution table and its Shapley
% weights.  fact(s + 1) holds s! for s = 0..4.
fact = [1 1 2 6 24];
marg = zeros(5, 16);
wgt = zeros(5, 16);
for i = 1:5
    others = zeros(1, 4);
    t = 0;
    for j = 1:5
        if j ~= i
            t = t + 1;
            others(t) = j;
        end
    end
    for m = 0:15
        maskS = 0;
        sz = 0;
        for t = 1:4
            if mod(floor(m / 2^(t - 1)), 2) == 1
                maskS = maskS + 2^(others(t) - 1);
                sz = sz + 1;
            end
        end
        marg(i, m + 1) = coalCost(maskS + 2^(i - 1), ...
            D, k, h, K0) - coalCost(maskS, D, k, h, K0);
        wgt(i, m + 1) = fact(sz + 1) * fact(5 - sz) / 120;
    end
end
for i = 1:5
    for m = 1:16
        fprintf('%.10g\n', marg(i, m));
    end
end
for i = 1:5
    acc = 0;
    for m = 1:16
        acc = acc + wgt(i, m) * marg(i, m);
    end
    fprintf('%.10g\n', acc);
end

% Fairness axioms on variants of the game.
sumPhi = 0;
for i = 1:5
    sumPhi = sumPhi + phi(i);
end
fprintf('%.10g\n', sumPhi - grand);
Dsym = D;
ksym = k;
hsym = h;
Dsym(5) = D(3);
ksym(5) = k(3);
hsym(5) = h(3);
phiSym = shapleyAlloc(Dsym, ksym, hsym, K0);
fprintf('%.10g\n', phiSym(3));
fprintf('%.10g\n', phiSym(5));
fprintf('%.10g\n', phiSym(3) - phiSym(5));
fprintf('%.10g\n', coalCost(31, Dsym, ksym, hsym, K0));
Ddum = D;
kdum = k;
Ddum(5) = 0;
kdum(5) = 0;
phiDum = shapleyAlloc(Ddum, kdum, h, K0);
grandDum = coalCost(31, Ddum, kdum, h, K0);
fprintf('%.10g\n', phiDum(5));
fprintf('%.10g\n', grandDum);
fprintf('%.10g\n', phiDum(1) + phiDum(2) + phiDum(3) ...
    + phiDum(4) - grandDum);

% Major-setup sweep.
k0s = [0 100 250 500 1000 2000];
for r = 1:6
    g = coalCost(31, D, k, h, k0s(r));
    p = shapleyAlloc(D, k, h, k0s(r));
    fprintf('%.10g\n', k0s(r));
    fprintf('%.10g\n', g);
    for i = 1:5
        fprintf('%.10g\n', p(i));
    end
end

% Department 1 demand-scale sweep.
mults = [0.5 1 2 4];
for r = 1:4
    D2 = D;
    D2(1) = D(1) * mults(r);
    g = coalCost(31, D2, k, h, K0);
    p = shapleyAlloc(D2, k, h, K0);
    fprintf('%.10g\n', mults(r));
    fprintf('%.10g\n', g);
    fprintf('%.10g\n', p(1));
    fprintf('%.10g\n', p(1) / g);
end

% Residuals and the submodularity certificate:
% the largest increase of any marginal
% contribution when the joined coalition grows
% by one member.
sumEq = 0;
sumProp = 0;
for i = 1:5
    sumEq = sumEq + eq(i);
    sumProp = sumProp + prop(i);
end
fprintf('%.10g\n', sumPhi - grand);
fprintf('%.10g\n', sumEq - grand);
fprintf('%.10g\n', sumProp - grand);
maxInc = -1000000000;
for i = 1:5
    for maskS = 0:31
        if mod(floor(maskS / 2^(i - 1)), 2) == 0
            m1 = coalCost(maskS + 2^(i - 1), D, k, h, K0) ...
                - coalCost(maskS, D, k, h, K0);
            for j = 1:5
                if j ~= i && mod(floor(maskS / 2^(j - 1)), 2) == 0
                    maskT = maskS + 2^(j - 1);
                    m2 = coalCost(maskT + 2^(i - 1), ...
                        D, k, h, K0) ...
                        - coalCost(maskT, D, k, h, K0);
                    if m2 - m1 > maxInc
                        maxInc = m2 - m1;
                    end
                end
            end
        end
    end
end
fprintf('%.10g\n', maxInc);
fprintf('%.10g\n', csPhi(1) == 0);
indivFlag = 1;
for i = 1:5
    if phi(i) > alone(i)
        indivFlag = 0;
    end
end
fprintf('%.10g\n', indivFlag);

function b = inMask(mask, i)
    b = mod(floor(mask / 2^(i - 1)), 2);
end

function s = popcount(mask)
    s = 0;
    for i = 1:5
        s = s + inMask(mask, i);
    end
end

function c = coalCost(mask, D, k, h, K0)
    % Characteristic function: optimal joint-
    % replenishment cost of the coalition.
    if mask == 0
        c = 0;
    else
        sk = 0;
        shd = 0;
        for i = 1:5
            if inMask(mask, i) == 1
                sk = sk + k(i);
                shd = shd + h(i) * D(i);
            end
        end
        c = sqrt(2 * (K0 + sk) * shd);
    end
end

function t = coalT(mask, D, k, h, K0)
    % Optimal common order cycle, years.
    sk = 0;
    shd = 0;
    for i = 1:5
        if inMask(mask, i) == 1
            sk = sk + k(i);
            shd = shd + h(i) * D(i);
        end
    end
    t = sqrt(2 * (K0 + sk) / shd);
end

function phi = shapleyAlloc(D, k, h, K0)
    % Exact Shapley value by subset enumeration.
    fact = [1 1 2 6 24];
    phi = zeros(1, 5);
    for i = 1:5
        others = zeros(1, 4);
        t = 0;
        for j = 1:5
            if j ~= i
                t = t + 1;
                others(t) = j;
            end
        end
        acc = 0;
        for m = 0:15
            maskS = 0;
            sz = 0;
            for t = 1:4
                if mod(floor(m / 2^(t - 1)), 2) == 1
                    maskS = maskS + 2^(others(t) - 1);
                    sz = sz + 1;
                end
            end
            w = fact(sz + 1) * fact(5 - sz) / 120;
            acc = acc + w * (coalCost(maskS + 2^(i - 1), ...
                D, k, h, K0) - coalCost(maskS, D, k, h, K0));
        end
        phi(i) = acc;
    end
end

function r = coreStats(x, D, k, h, K0)
    % Returns [blocking count, largest excess,
    % worst mask, minimum slack by size 1..4] over
    % the 30 proper nonempty coalitions.
    nBlock = 0;
    maxExcess = -1000000000;
    worstMask = 0;
    minSlack = [1000000000 1000000000 1000000000 1000000000];
    for mask = 1:30
        sx = 0;
        for i = 1:5
            if inMask(mask, i) == 1
                sx = sx + x(i);
            end
        end
        excess = sx - coalCost(mask, D, k, h, K0);
        if excess > 0.000000001
            nBlock = nBlock + 1;
        end
        if excess > maxExcess
            maxExcess = excess;
            worstMask = mask;
        end
        sz = popcount(mask);
        if -excess < minSlack(sz)
            minSlack(sz) = -excess;
        end
    end
    r = [nBlock, maxExcess, worstMask, minSlack(1), ...
        minSlack(2), minSlack(3), minSlack(4)];
end
