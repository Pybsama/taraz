% Assortment optimisation under multinomial
% logit (MNL) choice with shelf-space and
% fixed display costs: exact enumeration of
% all 2^12 assortments against five greedy
% rules, the margin-nested prefix rule and
% add/drop/swap local search, three relaxation
% bounds, drop/add/swap marginal values at the
% optimum, a cannibalisation example, and
% twelve sensitivity scenarios each re-solved
% exactly.
%
% This is not the fare-class protection layer
% of emsr.m / bidprice.m: there the assortment
% (which classes are open) is driven by nested
% booking limits on one capacity; here the set
% itself is chosen, every product in the set
% cannibalises every other through the choice
% denominator, and shelf space plus a fixed
% display cost per listed product break the
% classical margin-nested structure.
%
% Model.  Twelve candidate products.  Product
% i has unit margin m(i) (price minus unit
% cost, currency units), MNL attraction v(i)
% = exp(utility), shelf space a(i) (slots) and
% fixed display cost f(i) per period if listed
% at all.  N = 400 customers arrive in the
% period; each chooses product i in the listed
% set S with probability v(i) / (v0 + sum_S v)
% and the outside option (no purchase) with
% probability v0 / (v0 + sum_S v), v0 = 1.
% Expected period profit of S is
%   Pi(S) = N * sum_S m(i) v(i) / (v0 + sum_S v)
%           - sum_S f(i),
% subject to sum_S a(i) <= CAP = 12 slots.
% The empty set earns 0.  All parameters are
% synthetic, chosen for this workflow; no
% store was measured and no choice data was
% estimated.  Prices are fixed: this layer
% chooses the set, not the prices, and margins
% and attractions are taken as given.
%
% Exact optimum.  Every one of the 4096 subsets
% is evaluated from precomputed subset sums
% (sum v, sum m v, sum a, sum f, count), so the
% optimum is exact for the stated problem, not
% optimal inside a policy class.  Ties, had any
% occurred, would break toward the smaller mask
% (the scan keeps the first strict maximum).
%
% Why the classical rule fails here.  Without
% space and fixed costs, MNL assortment profit
% is maximised by a margin-nested set (products
% sorted by margin, take a prefix; Talluri and
% van Ryzin).  With a slot constraint and a
% fixed cost per listing that structure dies:
% the best feasible margin prefix and the
% margin greedy both stop well short of the
% optimum below, because a high-margin product
% can be slot-hungry, weakly attractive, or
% expensive to display.  The no-space /
% no-fixed / neither relaxations are each
% re-solved exactly and bound the optimum from
% above; their excesses price the two frictions.
%
% Heuristics, each evaluated exactly (no
% simulation anywhere in this file).  Greedy
% rules scan products in descending score order
% (ties toward the smaller index) and add a
% product only if the enlarged set is feasible
% and strictly more profitable:
%   H1 score = margin m;
%   H2 score = attraction v;
%   H3 score = m v / a (expected margin pull
%      per slot);
%   H4 score = m v;
%   H5 score = m / a.
% H6 best feasible margin-nested prefix.
% H7 add/drop/swap local search started from
% H3, steepest improvement, until no single
% add, drop or swap improves; its step count
% is printed.  Gaps are profit shortfall below
% the exact optimum.
%
% Marginal values at the optimum: profit after
% dropping each listed product, profit after
% adding each unlisted product (-1 where the
% addition breaks the slot cap), and the best
% single swap (profit, product out, product
% in).  Cannibalisation example: product 1,
% the most attractive unlisted product that
% still fits, is added to the optimum; its own
% expected units, the incumbents' units before
% and after, total purchase units before and
% after, outside units before and after, and
% the profit change are printed.  Total sales
% rise while profit falls: the new product
% mostly steals demand from higher-margin
% incumbents and pays its fixed cost for the
% privilege.
%
% Sensitivity, each scenario re-solved exactly
% over all 4096 subsets: outside attraction
% v0 = 0.6 and 1.6; all margins scaled 0.8 and
% 1.25; fixed costs scaled 0.5 and 2; slot cap
% 9 and 15; all attractions scaled 0.75 and
% 1.3; product 9 attraction x1.8; product 3
% attraction x1.8.  For each: the varied value,
% optimal profit, set size, slots used, mask,
% and profit change against the base optimum.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: n, N, v0, CAP;
%   per product: m, v, a, f;
%   empty-set profit; best single product:
%     index, profit;
%   optimum: profit, size, slots, slack,
%     sum v, denominator, purchase probability,
%     outside probability, gross expected
%     margin, fixed cost total, expected units
%     sold, expected margin per customer,
%     mask (bit i-1 set iff product i listed);
%   membership 0/1 per product;
%   per product: choice probability, expected
%     units, expected margin contribution
%     (all zero if unlisted);
%   drop-one profit per product (-1 if
%     unlisted);
%   add-one profit per product (-1 if listed
%     or infeasible);
%   best swap: profit, product out, product in;
%   cannibalisation (adding product 1):
%     enlarged profit, profit change, product 1
%     units, incumbent units before, incumbent
%     units after, purchase units before,
%     purchase units after, outside units
%     before, outside units after;
%   heuristics H1..H7: profit, gap, gap
%     percent, size, slots, mask (H7 also
%     steps, printed after its mask);
%   bounds (no space, no fixed, neither):
%     profit, excess over optimum, excess
%     percent, size, slots, mask;
%   sensitivity scenarios in the order above:
%     varied value, profit, size, slots, mask,
%     profit change vs base.

n = 12;
N = 400;
v0 = 1;
CAP = 12;
m = [13 24 28 26 8 30 30 6 26 20 22 10];
v = [1.56 1.38 0.36 1.37 0.54 0.59 ...
     0.54 1.63 0.84 1.47 0.85 0.85];
a = [1 1 3 4 3 4 2 2 3 2 4 1];
f = [210 100 90 290 270 170 ...
     100 70 150 160 260 320];

fprintf('%.10g\n', n);
fprintf('%.10g\n', N);
fprintf('%.10g\n', v0);
fprintf('%.10g\n', CAP);
for i = 1:n
    fprintf('%.10g\n', m(i));
    fprintf('%.10g\n', v(i));
    fprintf('%.10g\n', a(i));
    fprintf('%.10g\n', f(i));
end

% --- subset sums over all 4096 masks ----------
mask = 0:4095;
sv = zeros(1, 4096);
smv = zeros(1, 4096);
sa = zeros(1, 4096);
sf = zeros(1, 4096);
cnt = zeros(1, 4096);
for i = 1:n
    bit = mod(floor(mask / 2^(i - 1)), 2);
    sv = sv + bit * v(i);
    smv = smv + bit * m(i) * v(i);
    sa = sa + bit * a(i);
    sf = sf + bit * f(i);
    cnt = cnt + bit;
end
bit3 = mod(floor(mask / 4), 2);
bit9 = mod(floor(mask / 256), 2);

% --- exact solves: base, bounds, sensitivity --
% scenario rows: [margin scale, attraction
% scale, fixed scale, v0, cap, shocked product
% (0 = none), shock multiplier]
scen = [1 1 1 1 12 0 1;
        1 1 1 1 999 0 1;
        1 1 0 1 12 0 1;
        1 1 0 1 999 0 1;
        1 1 1 0.6 12 0 1;
        1 1 1 1.6 12 0 1;
        0.8 1 1 1 12 0 1;
        1.25 1 1 1 12 0 1;
        1 1 0.5 1 12 0 1;
        1 1 2 1 12 0 1;
        1 1 1 1 9 0 1;
        1 1 1 1 15 0 1;
        1 0.75 1 1 12 0 1;
        1 1.3 1 1 12 0 1;
        1 1 1 1 12 9 1.8;
        1 1 1 1 12 3 1.8];
nscen = 16;
scen_profit = zeros(1, nscen);
scen_mask = zeros(1, nscen);
for s = 1:nscen
    sm_scale = scen(s, 1);
    sv_scale = scen(s, 2);
    sf_scale = scen(s, 3);
    v0_s = scen(s, 4);
    cap_s = scen(s, 5);
    shock = scen(s, 6);
    mult = scen(s, 7);
    best = -1e18;
    bestmask = 0;
    for k = 1:4096
        if sa(k) <= cap_s
            vsum = sv(k) * sv_scale;
            mvsum = smv(k) * sm_scale * sv_scale;
            if shock == 3
                vsum = vsum + (mult - 1) * v(3) ...
                    * bit3(k) * sv_scale;
                mvsum = mvsum + (mult - 1) * m(3) ...
                    * v(3) * bit3(k) * sm_scale ...
                    * sv_scale;
            elseif shock == 9
                vsum = vsum + (mult - 1) * v(9) ...
                    * bit9(k) * sv_scale;
                mvsum = mvsum + (mult - 1) * m(9) ...
                    * v(9) * bit9(k) * sm_scale ...
                    * sv_scale;
            end
            p = N * mvsum / (v0_s + vsum) ...
                - sf_scale * sf(k);
            if p > best
                best = p;
                bestmask = k - 1;
            end
        end
    end
    scen_profit(s) = best;
    scen_mask(s) = bestmask;
end

opt_profit = scen_profit(1);
opt_mask = scen_mask(1);
opt_k = opt_mask + 1;

% --- empty set and best single product --------
fprintf('%.10g\n', 0);
single_best = -1e18;
single_idx = 0;
for i = 1:n
    p = profit_mask(2^(i - 1), m, v, a, f, N, ...
        v0, CAP);
    if p > single_best
        single_best = p;
        single_idx = i;
    end
end
fprintf('%.10g\n', single_idx);
fprintf('%.10g\n', single_best);

% --- optimum block ----------------------------
den = v0 + sv(opt_k);
gross = N * smv(opt_k) / den;
fprintf('%.10g\n', opt_profit);
fprintf('%.10g\n', cnt(opt_k));
fprintf('%.10g\n', sa(opt_k));
fprintf('%.10g\n', CAP - sa(opt_k));
fprintf('%.10g\n', sv(opt_k));
fprintf('%.10g\n', den);
fprintf('%.10g\n', sv(opt_k) / den);
fprintf('%.10g\n', v0 / den);
fprintf('%.10g\n', gross);
fprintf('%.10g\n', sf(opt_k));
fprintf('%.10g\n', N * sv(opt_k) / den);
fprintf('%.10g\n', gross / N);
fprintf('%.10g\n', opt_mask);

member = zeros(1, n);
for i = 1:n
    member(i) = mod(floor(opt_mask ...
        / 2^(i - 1)), 2);
    fprintf('%.10g\n', member(i));
end
for i = 1:n
    prob = member(i) * v(i) / den;
    fprintf('%.10g\n', prob);
    fprintf('%.10g\n', N * prob);
    fprintf('%.10g\n', N * prob * m(i));
end

% --- drop-one and add-one marginal values -----
for i = 1:n
    if member(i) == 1
        fprintf('%.10g\n', profit_mask( ...
            opt_mask - 2^(i - 1), m, v, a, f, ...
            N, v0, CAP));
    else
        fprintf('%.10g\n', -1);
    end
end
for i = 1:n
    if member(i) == 0 && sa(opt_k) + a(i) <= CAP
        fprintf('%.10g\n', profit_mask( ...
            opt_mask + 2^(i - 1), m, v, a, f, ...
            N, v0, CAP));
    else
        fprintf('%.10g\n', -1);
    end
end

% --- best single swap -------------------------
swap_best = -1e18;
swap_out = 0;
swap_in = 0;
for i = 1:n
    if member(i) == 1
        for j = 1:n
            if member(j) == 0
                cand = opt_mask - 2^(i - 1) ...
                    + 2^(j - 1);
                p = profit_mask(cand, m, v, a, f, ...
                    N, v0, CAP);
                if p > swap_best
                    swap_best = p;
                    swap_out = i;
                    swap_in = j;
                end
            end
        end
    end
end
fprintf('%.10g\n', swap_best);
fprintf('%.10g\n', swap_out);
fprintf('%.10g\n', swap_in);

% --- cannibalisation: add product 1 -----------
big_mask = opt_mask + 1;
big_k = big_mask + 1;
big_den = v0 + sv(big_k);
big_profit = profit_mask(big_mask, m, v, a, f, ...
    N, v0, CAP);
fprintf('%.10g\n', big_profit);
fprintf('%.10g\n', big_profit - opt_profit);
fprintf('%.10g\n', N * v(1) / big_den);
fprintf('%.10g\n', N * sv(opt_k) / den);
fprintf('%.10g\n', N * sv(opt_k) / big_den);
fprintf('%.10g\n', N * sv(opt_k) / den);
fprintf('%.10g\n', N * sv(big_k) / big_den);
fprintf('%.10g\n', N * v0 / den);
fprintf('%.10g\n', N * v0 / big_den);

% --- heuristics H1..H5 greedy, H6 nested, -----
% --- H7 local search from H3 ------------------
scores = [m; v; m .* v ./ a; m .* v; m ./ a];
heur_profit = zeros(1, 7);
heur_mask = zeros(1, 7);
for h = 1:5
    r = greedy_rule(scores(h, :), m, v, a, f, ...
        N, v0, CAP);
    heur_profit(h) = r(1);
    heur_mask(h) = r(2);
end
r = nested_rule(m, v, a, f, N, v0, CAP);
heur_profit(6) = r(1);
heur_mask(6) = r(2);
r = local_search(heur_mask(3), m, v, a, f, N, ...
    v0, CAP);
heur_profit(7) = r(1);
heur_mask(7) = r(2);
local_steps = r(3);
for h = 1:7
    hk = heur_mask(h) + 1;
    fprintf('%.10g\n', heur_profit(h));
    fprintf('%.10g\n', opt_profit ...
        - heur_profit(h));
    fprintf('%.10g\n', 100 * (opt_profit ...
        - heur_profit(h)) / opt_profit);
    fprintf('%.10g\n', cnt(hk));
    fprintf('%.10g\n', sa(hk));
    fprintf('%.10g\n', heur_mask(h));
    if h == 7
        fprintf('%.10g\n', local_steps);
    end
end

% --- relaxation bounds (scenarios 2..4) -------
for s = 2:4
    bk = scen_mask(s) + 1;
    fprintf('%.10g\n', scen_profit(s));
    fprintf('%.10g\n', scen_profit(s) ...
        - opt_profit);
    fprintf('%.10g\n', 100 * (scen_profit(s) ...
        - opt_profit) / opt_profit);
    fprintf('%.10g\n', cnt(bk));
    fprintf('%.10g\n', sa(bk));
    fprintf('%.10g\n', scen_mask(s));
end

% --- sensitivity (scenarios 5..16) ------------
varied = [0.6 1.6 0.8 1.25 0.5 2 9 15 ...
          0.75 1.3 1.8 1.8];
for s = 5:16
    bk = scen_mask(s) + 1;
    fprintf('%.10g\n', varied(s - 4));
    fprintf('%.10g\n', scen_profit(s));
    fprintf('%.10g\n', cnt(bk));
    fprintf('%.10g\n', sa(bk));
    fprintf('%.10g\n', scen_mask(s));
    fprintf('%.10g\n', scen_profit(s) ...
        - opt_profit);
end

% --- helpers ----------------------------------
function p = profit_mask(maskv, m, v, a, f, ...
        N, v0, CAP)
    % Expected profit of a set given by mask;
    % -1e18 if it breaks the slot cap.
    svv = 0;
    smvv = 0;
    saa = 0;
    sff = 0;
    mm = maskv;
    for i = 1:length(m)
        if mod(mm, 2) == 1
            svv = svv + v(i);
            smvv = smvv + m(i) * v(i);
            saa = saa + a(i);
            sff = sff + f(i);
        end
        mm = floor(mm / 2);
    end
    if saa > CAP
        p = -1e18;
    else
        p = N * smvv / (v0 + svv) - sff;
    end
end

function r = greedy_rule(score, m, v, a, f, ...
        N, v0, CAP)
    % Scan in descending score (ties toward the
    % smaller index); add only if feasible and
    % strictly improving.  Returns [profit mask].
    n = length(m);
    used = zeros(1, n);
    cur_mask = 0;
    cur = 0;
    for step = 1:n
        pick = 0;
        pick_score = -1e18;
        for i = 1:n
            if used(i) == 0 && score(i) ...
                    > pick_score
                pick_score = score(i);
                pick = i;
            end
        end
        used(pick) = 1;
        cand = cur_mask + 2^(pick - 1);
        p = profit_mask(cand, m, v, a, f, N, ...
            v0, CAP);
        if p > cur
            cur = p;
            cur_mask = cand;
        end
    end
    r = [cur cur_mask];
end

function r = nested_rule(m, v, a, f, N, v0, CAP)
    % Best feasible margin-nested prefix.
    % Returns [profit mask].
    n = length(m);
    used = zeros(1, n);
    cur_mask = 0;
    best = 0;
    best_mask = 0;
    for step = 1:n
        pick = 0;
        pick_score = -1e18;
        for i = 1:n
            if used(i) == 0 && m(i) > pick_score
                pick_score = m(i);
                pick = i;
            end
        end
        used(pick) = 1;
        cur_mask = cur_mask + 2^(pick - 1);
        p = profit_mask(cur_mask, m, v, a, f, ...
            N, v0, CAP);
        if p > best
            best = p;
            best_mask = cur_mask;
        end
    end
    r = [best best_mask];
end

function r = local_search(start_mask, m, v, a, ...
        f, N, v0, CAP)
    % Steepest add/drop/swap improvement until
    % no single move improves.  Returns
    % [profit mask steps].
    n = length(m);
    cur_mask = start_mask;
    cur = profit_mask(cur_mask, m, v, a, f, N, ...
        v0, CAP);
    steps = 0;
    improved = 1;
    while improved == 1
        improved = 0;
        best = cur;
        best_mask = cur_mask;
        for i = 1:n
            biti = mod(floor(cur_mask ...
                / 2^(i - 1)), 2);
            if biti == 1
                cand = cur_mask - 2^(i - 1);
            else
                cand = cur_mask + 2^(i - 1);
            end
            p = profit_mask(cand, m, v, a, f, N, ...
                v0, CAP);
            if p > best
                best = p;
                best_mask = cand;
            end
            if biti == 1
                for j = 1:n
                    bitj = mod(floor(cur_mask ...
                        / 2^(j - 1)), 2);
                    if bitj == 0
                        cand = cur_mask ...
                            - 2^(i - 1) ...
                            + 2^(j - 1);
                        p = profit_mask(cand, m, ...
                            v, a, f, N, v0, CAP);
                        if p > best
                            best = p;
                            best_mask = cand;
                        end
                    end
                end
            end
        end
        if best > cur
            cur = best;
            cur_mask = best_mask;
            steps = steps + 1;
            improved = 1;
        end
    end
    r = [cur cur_mask steps];
end
