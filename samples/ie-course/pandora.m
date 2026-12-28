% Pandora's box search (Weitzman index):
% five options that cost money to inspect
% before their value is known -- supplier
% audits, R&D prototypes, job candidates.
% Open boxes in some order, pay each
% opening cost, keep the best value seen
% (or a known outside option), stop when
% you like.  Which order, and when to
% stop?  The course set had secretary
% (optimal stopping with no inspection
% cost and no recall choice of order),
% bayesdec and assortmnl, but no costly-
% search workflow: no reservation index,
% no order-versus-mean comparison, no
% independence failure.  This is it.
%
% References: Weitzman (1979), "Optimal
% search for the best alternative",
% Econometrica 47(3); Kleinberg, Waggoner
% and Weyl (2016) for the Pandora framing
% and its limits under correlation.
%
% Model.  Outside option v0 = 50 in hand.
% Five independent boxes, value law and
% opening cost c (synthetic teaching
% values, units arbitrary):
%   A: 60/80 at 1/2,        c = 2, mean 70
%   B: 0/200 at 0.8/0.2,    c = 4, mean 40
%   C: 40/100 at 1/2,       c = 5, mean 70
%   D: 90/95 at 0.9/0.1,    c = 1, mean 90.5
%   E: 20/70/130 at .4/.4/.2, c = 6, mean 62
% The reservation index z of a box solves
%   E[(v - z)+] = c:
% the certain value that makes you
% indifferent to opening it.  Weitzman:
% open in decreasing z, stop as soon as
% the best value in hand reaches the next
% box's z.  That policy is optimal, and
% the witness proves it here by dynamic
% programming over (opened set, best in
% hand) and by brute force over all 120
% orders -- neither assumes the theorem.
%
% Headline.  Indices: A 76, B 180, C 90,
% D 89.5, E 100, so the order is B E C D A
% -- almost the reverse of mean order
% D A C E B.  The lottery box B, worst
% mean (40) and 80% worthless, goes first
% because it is cheap to check and its
% upside ends the search: 20% of the time
% it pays 200 and nothing else is opened.
% Expected payoff 109.44, expected boxes
% opened 2.76, expected search cost
% 12.32, expected gross value kept
% 121.76.  Box A is never opened at all:
% D, opened fourth at the latest, always
% leaves at least 90 in hand, above A's
% index 76.  A positive-value option can
% be worthless inside a portfolio.
%
% The naive policies lose, honestly.
% Mean order, cheapest-first order and
% mean-threshold stopping all open D
% first, see at least 90, and stop:
% payoff 89.5, a loss of 19.94 (18.2%)
% against optimal.  Opening everything
% pays 103.76 -- it buys inspections
% after the answer is already known.
% Best single box is D alone, 89.5; doing
% nothing pays the outside 50.  Search
% done right is worth 59.44 over the
% outside option; search done by mean
% captures only 39.5 of it.
%
% Sensitivity and break-evens.  Scaling
% all costs by s: payoff 118.68 at
% s = 0.25, 109.44 at 1, 98 at 3, 84.5 at
% 6, where D takes first place from B
% (their indices cross at s = 5.763,
% z = 84.74).  Open-everything falls
% below the outside option already at
% s about 4 (49.76), while the index
% policy stays above 50 until s = 40.5,
% where D's index reaches the outside
% value and search stops entirely.
% B's success probability p: its index
% is 200 - 4/p, so at p = 0.04 it ties E
% at 100, and at p <= 0.02 the index is
% non-positive and B is never opened
% (payoff 91.8 from E C D alone).  A
% better outside option does nothing
% until v0 passes 76, then truncates the
% search: at v0 = 110 only B is ever
% opened and payoff is 124.
%
% The honest failure: correlation.
% Weitzman's rule assumes independence.
% Couple the same five marginals through
% one common shock (comonotone: a single
% uniform drives every box, five segments
% below) and the index policy earns
% 101.7, not the 109.44 independence
% promised -- a 7.74 forecast error --
% while the true optimum under that
% coupling is 109 (witness DP over the
% posterior), so the rule also leaves
% 7.3 on the table.  Even the best fixed
% order under correlation, B D C E A at
% 107.2, beats the index order: when
% boxes move together, a mediocre result
% is bad news about the rest, and the
% index, which cannot hear that news,
% keeps paying to look.  Open-everything
% under correlation pays 97.
%
% Printed stream, in order: parameters
% (v0, boxes, total cost); box rows
% (id, c, mean, sd, max, z, E[(v-z)+],
% z - mean) for A..E; order rows
% (position, box, z, c, mean); headline
% summary (E payoff, E opened, E cost,
% E gross, P(open 1), P(net < 50),
% P(net >= 100), P(best = v0), gain over
% outside, gain over best single);
% opened-count rows (k, prob, cond.
% payoff, contribution) for k = 0..5;
% policy rows (id, E payoff, E opened,
% E cost, loss vs optimal, loss %) for
% optimal, mean order, cheapest first,
% mean stopping, open all, D only, none;
% cost-scale rows (s, first box, E payoff,
% E opened, open-all payoff, z B, z D)
% for s in [.25 .5 1 1.5 2 3 4 6];
% break-evens (s* vs outside, payoff at
% s*, z D at s*, s where B/D indices
% cross, z at crossing, p B tying E,
% v0 truncating A, z B at that p);
% p B rows (p, z B, first box, E payoff,
% E opened, P(open 1)) for p in
% [.01 .04 .05 .1 .2 .3]; outside rows
% (v0, E payoff, E opened, E cost, gain
% over v0) for v0 in [0 30 50 70 90 110];
% correlated segment rows (prob, index
% payoff, opened, gross kept, open-all
% payoff); correlated summary (E index,
% E opened, E open-all, E C-first,
% E D-first, E B D C E A, independence
% forecast, forecast drop, loss vs
% B D C E A); eight flags.

V = [60 80 0; 0 200 0; 40 100 0; ...
     90 95 0; 20 70 130];
P = [0.5 0.5 0; 0.8 0.2 0; 0.5 0.5 0; ...
     0.9 0.1 0; 0.4 0.4 0.2];
C = [2 4 5 1 6];
v0 = 50;
fprintf('%.10g\n', v0);
fprintf('%.10g\n', 5);
fprintf('%.10g\n', sum(C));

means = zeros(1, 5);
sds = zeros(1, 5);
zs = zeros(1, 5);
for i = 1:5
    m = 0;
    m2 = 0;
    for k = 1:3
        m = m + P(i,k) * V(i,k);
        m2 = m2 + P(i,k) * V(i,k)^2;
    end
    means(i) = m;
    sds(i) = sqrt(m2 - m^2);
    zs(i) = resv(V(i,:), P(i,:), C(i));
    exc = 0;
    for k = 1:3
        exc = exc + P(i,k) * max(V(i,k) - zs(i), 0);
    end
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', C(i));
    fprintf('%.10g\n', m);
    fprintf('%.10g\n', sds(i));
    fprintf('%.10g\n', max(V(i,:)));
    fprintf('%.10g\n', zs(i));
    fprintf('%.10g\n', exc);
    fprintf('%.10g\n', zs(i) - m);
end

ord = orderDesc(zs);
for pos = 1:5
    i = ord(pos);
    fprintf('%.10g\n', pos);
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', zs(i));
    fprintf('%.10g\n', C(i));
    fprintf('%.10g\n', means(i));
end

opt = evalPol(V, P, C, ord, zs, 1, v0);
fprintf('%.10g\n', opt(1));
fprintf('%.10g\n', opt(2));
fprintf('%.10g\n', opt(3));
fprintf('%.10g\n', opt(4));
fprintf('%.10g\n', opt(5));
fprintf('%.10g\n', opt(6));
fprintf('%.10g\n', opt(7));
fprintf('%.10g\n', opt(8));
fprintf('%.10g\n', opt(1) - v0);
fprintf('%.10g\n', opt(1) - 89.5);

for k = 0:5
    pr = opt(9 + k);
    contrib = opt(15 + k);
    cond = 0;
    if pr > 0
        cond = contrib / pr;
    end
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', pr);
    fprintf('%.10g\n', cond);
    fprintf('%.10g\n', contrib);
end

% Naive policies.  Thresholds are per
% box; search stops before a box whose
% threshold the best in hand has reached.
meanOrd = orderDesc(means);
cheapKey = zeros(1, 5);
for i = 1:5
    cheapKey(i) = -C(i);
end
cheapOrd = orderDesc(cheapKey);
allThr = [1e9 1e9 1e9 1e9 1e9];
singleThr = [0 0 0 1e9 0];
noneThr = [0 0 0 0 0];
polPay = zeros(1, 7);
for id = 1:7
    if id == 1
        r = opt;
    elseif id == 2
        r = evalPol(V, P, C, meanOrd, zs, 1, v0);
    elseif id == 3
        r = evalPol(V, P, C, cheapOrd, zs, 1, v0);
    elseif id == 4
        r = evalPol(V, P, C, meanOrd, means, 1, v0);
    elseif id == 5
        r = evalPol(V, P, C, ord, allThr, 1, v0);
    elseif id == 6
        r = evalPol(V, P, C, [4 1 2 3 5], ...
                    singleThr, 1, v0);
    else
        r = evalPol(V, P, C, ord, noneThr, 1, v0);
    end
    polPay(id) = r(1);
    fprintf('%.10g\n', id);
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', r(3));
    fprintf('%.10g\n', opt(1) - r(1));
    fprintf('%.10g\n', 100 * (opt(1) - r(1)) / opt(1));
end

% Cost-scale sweep: indices, order and
% payoff recomputed at each scale.
scales = [0.25 0.5 1 1.5 2 3 4 6];
for j = 1:8
    s = scales(j);
    z2 = zeros(1, 5);
    for i = 1:5
        z2(i) = resv(V(i,:), P(i,:), s * C(i));
    end
    o2 = orderDesc(z2);
    r = evalPol(V, P, C, o2, z2, s, v0);
    ra = evalPol(V, P, C, o2, allThr, s, v0);
    fprintf('%.10g\n', s);
    fprintf('%.10g\n', o2(1));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', ra(1));
    fprintf('%.10g\n', z2(2));
    fprintf('%.10g\n', z2(4));
end

% Break-evens.  s* by bisection on the
% exact payoff; the B/D crossing from
% zB(s) = 200 - 20 s and zD(s) = 90.5 - s.
lo = 1;
hi = 100;
for it = 1:35
    mid = (lo + hi) / 2;
    z2 = zeros(1, 5);
    for i = 1:5
        z2(i) = resv(V(i,:), P(i,:), mid * C(i));
    end
    o2 = orderDesc(z2);
    r = evalPol(V, P, C, o2, z2, mid, v0);
    if r(1) > v0
        lo = mid;
    else
        hi = mid;
    end
end
sStar = (lo + hi) / 2;
z2 = zeros(1, 5);
for i = 1:5
    z2(i) = resv(V(i,:), P(i,:), sStar * C(i));
end
o2 = orderDesc(z2);
rStar = evalPol(V, P, C, o2, z2, sStar, v0);
sFlip = (200 - 90.5) / 19;
fprintf('%.10g\n', sStar);
fprintf('%.10g\n', rStar(1));
fprintf('%.10g\n', z2(4));
fprintf('%.10g\n', sFlip);
fprintf('%.10g\n', 200 - 20 * sFlip);
fprintf('%.10g\n', 0.04);
fprintf('%.10g\n', zs(1));
fprintf('%.10g\n', 200 - 4 / 0.04);

% B success-probability sweep.
ps = [0.01 0.04 0.05 0.1 0.2 0.3];
for j = 1:6
    p = ps(j);
    P2 = P;
    P2(2,1) = 1 - p;
    P2(2,2) = p;
    z2 = zs;
    z2(2) = resv(V(2,:), P2(2,:), C(2));
    o2 = orderDesc(z2);
    r = evalPol(V, P2, C, o2, z2, 1, v0);
    fprintf('%.10g\n', p);
    fprintf('%.10g\n', z2(2));
    fprintf('%.10g\n', o2(1));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', r(5));
end

% Outside-option sweep.
v0s = [0 30 50 70 90 110];
for j = 1:6
    r = evalPol(V, P, C, ord, zs, 1, v0s(j));
    fprintf('%.10g\n', v0s(j));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', r(3));
    fprintf('%.10g\n', r(1) - v0s(j));
end

% Correlated failure: one common uniform
% drives all five boxes (same marginals).
% Segment values are the quantile of each
% box on that segment.
SV = [60 0 40 90 20; 60 0 40 90 70; ...
      80 0 100 90 70; 80 200 100 90 130; ...
      80 200 100 95 130];
SP = [0.4 0.1 0.3 0.1 0.1];
for j = 1:5
    best = v0;
    cost = 0;
    opened = 0;
    for pos = 1:5
        i = ord(pos);
        if best >= zs(i)
            break;
        end
        cost = cost + C(i);
        opened = opened + 1;
        best = max(best, SV(j,i));
    end
    grossAll = v0;
    for i = 1:5
        grossAll = max(grossAll, SV(j,i));
    end
    fprintf('%.10g\n', SP(j));
    fprintf('%.10g\n', best - cost);
    fprintf('%.10g\n', opened);
    fprintf('%.10g\n', best);
    fprintf('%.10g\n', grossAll - sum(C));
end
corrIdx = segPol(SV, SP, C, ord, zs, v0);
corrAll = segPol(SV, SP, C, ord, allThr, v0);
corrC = segPol(SV, SP, C, [3 2 5 4 1], zs, v0);
corrD = segPol(SV, SP, C, [4 2 5 3 1], zs, v0);
corrBD = segPol(SV, SP, C, [2 4 3 5 1], zs, v0);
fprintf('%.10g\n', corrIdx(1));
fprintf('%.10g\n', corrIdx(2));
fprintf('%.10g\n', corrAll(1));
fprintf('%.10g\n', corrC(1));
fprintf('%.10g\n', corrD(1));
fprintf('%.10g\n', corrBD(1));
fprintf('%.10g\n', opt(1));
fprintf('%.10g\n', opt(1) - corrIdx(1));
fprintf('%.10g\n', corrBD(1) - corrIdx(1));

% Flags.
fprintf('%.10g\n', opt(1) > polPay(2));
fprintf('%.10g\n', opt(1) > polPay(5));
fprintf('%.10g\n', opt(14) == 0);
fprintf('%.10g\n', zs(2) == max(zs) && means(2) == min(means));
fprintf('%.10g\n', corrIdx(1) < opt(1));
fprintf('%.10g\n', corrIdx(1) < corrBD(1));
fprintf('%.10g\n', sStar > 40 && sStar < 41);
fprintf('%.10g\n', polPay(7) == v0);

function z = resv(vrow, prow, c)
    % Bisection on E[(v - z)+] = c.
    lo = -1000;
    hi = max(vrow);
    for it = 1:60
        mid = (lo + hi) / 2;
        e = 0;
        for k = 1:3
            e = e + prow(k) * max(vrow(k) - mid, 0);
        end
        if e > c
            lo = mid;
        else
            hi = mid;
        end
    end
    z = (lo + hi) / 2;
end

function ord = orderDesc(key)
    ord = zeros(1, 5);
    used = zeros(1, 5);
    for pos = 1:5
        bi = 1;
        bv = -1e18;
        for i = 1:5
            if used(i) == 0 && key(i) > bv
                bv = key(i);
                bi = i;
            end
        end
        ord(pos) = bi;
        used(bi) = 1;
    end
end

function out = evalPol(V, P, C, ord, thr, scale, v0)
    % Exact expectation over all 3^5 value
    % combinations (zero-probability pads
    % contribute nothing).  Best in hand
    % starts at the outside option; a box
    % is opened only while best < thr(box).
    out = zeros(1, 20);
    for idx = 0:242
        tmp = idx;
        prob = 1;
        cur = zeros(1, 5);
        for i = 1:5
            k = mod(tmp, 3) + 1;
            tmp = floor(tmp / 3);
            prob = prob * P(i,k);
            cur(i) = V(i,k);
        end
        if prob > 0
            best = v0;
            cost = 0;
            opened = 0;
            for pos = 1:5
                i = ord(pos);
                if best >= thr(i)
                    break;
                end
                cost = cost + scale * C(i);
                opened = opened + 1;
                best = max(best, cur(i));
            end
            pay = best - cost;
            out(1) = out(1) + prob * pay;
            out(2) = out(2) + prob * opened;
            out(3) = out(3) + prob * cost;
            out(4) = out(4) + prob * best;
            if opened == 1
                out(5) = out(5) + prob;
            end
            if pay < 50
                out(6) = out(6) + prob;
            end
            if pay >= 100
                out(7) = out(7) + prob;
            end
            if best == v0
                out(8) = out(8) + prob;
            end
            out(9 + opened) = out(9 + opened) + prob;
            out(15 + opened) = ...
                out(15 + opened) + prob * pay;
        end
    end
end

function out = segPol(SV, SP, C, ord, thr, v0)
    % Expected payoff / opened count of a
    % fixed order on the correlated
    % segments.
    out = zeros(1, 2);
    for j = 1:5
        best = v0;
        cost = 0;
        opened = 0;
        for pos = 1:5
            i = ord(pos);
            if best >= thr(i)
                break;
            end
            cost = cost + C(i);
            opened = opened + 1;
            best = max(best, SV(j,i));
        end
        out(1) = out(1) + SP(j) * (best - cost);
        out(2) = out(2) + SP(j) * opened;
    end
end
