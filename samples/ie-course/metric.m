% METRIC spare-parts allocation (Sherbrooke): repairable
% line-replaceable units stocked at one depot and three
% bases, allocated under a budget to minimise expected
% backorders. twoechelon.m optimises base stocks for ONE
% item in a serial chain and relalloc.m allocates
% reliability; neither allocates a shared budget across
% several repairable items and several bases, which is
% the METRIC problem.
%
% System. I = 3 items, J = 3 bases, one depot. Failures
% of item i at base j are Poisson with rate m(i,j) per
% day. A failed unit is repaired at its base with
% probability r(i), taking Tb(i) days on average, and
% otherwise goes to the depot: a replacement is shipped
% from depot stock if available and reaches the base
% O(i) days after the request (order-and-ship time);
% the failed unit is repaired at the depot in T0(i) days
% on average and returns to depot stock. Repair
% capacity is unlimited (ample servers), stock is
% one-for-one replenished, unmet demand is backordered.
% Decision: integer stock s(i,1) at the depot and
% s(i,j+1) at base j, unit cost c(i) wherever held,
% total cost at most B = 300000. Constructed exercise
% data, stated assumptions, not a real fleet.
%
% METRIC evaluation of an allocation. By Palm's theorem
% the depot pipeline of item i (units in depot repair)
% is Poisson with mean mu0 = m0*T0(i), where the depot
% demand rate is m0 = sum_j m(i,j)*(1-r(i)). Expected
% depot backorders EBO0 = E[(X-s(i,1))+] for
% X ~ Poisson(mu0), and by Little's law the mean depot
% delay seen by a base request is D = EBO0/m0 days.
% The base pipeline is then approximated as Poisson
% with mean
%   mu(i,j) = m(i,j) * (r(i)*Tb(i)
%             + (1-r(i)) * (O(i) + D)),
% and expected base backorders are
% EBO(i,j) = E[(X-s(i,j+1))+] for X ~ Poisson(mu(i,j)).
% The objective is total expected backorders
% sum_ij EBO(i,j). This is Sherbrooke's approximation:
% the depot delay enters only through its mean, so the
% base pipeline variance is understated and the true
% backorders run somewhat higher; the witness measures
% that gap by discrete-event simulation. Fill rate at a
% base is P(X <= s-1) (a failure finds stock iff the
% pipeline holds fewer than s units), demand-weighted
% over all item-base pairs. EBO(mu,s) is computed as
% mu - s + sum_{x<s} (s-x) P(X=x), a finite sum.
%
% Policies compared at budget B:
%   1. Exact optimum of the METRIC objective. The
%      objective separates by item (items couple only
%      through the budget), so for each item every
%      stock vector with each location at most Smax = 8
%      is enumerated, the cheapest-EBO vector per unit
%      count is kept, dominated (cost, EBO) pairs are
%      dropped (the item Pareto frontier), and the
%      three frontiers are combined by exhaustive
%      knapsack search. The witness re-runs the
%      enumeration with Smax = 12 and confirms the
%      same optimum, so the cap does not bind.
%   2. Marginal analysis (the standard METRIC
%      practice): start from zero stock and repeatedly
%      add the affordable unit with the largest EBO
%      reduction per unit cost. A depot unit is valued
%      through the delay D it removes at every base.
%   3. Largest-gain greedy: as 2 but ignoring cost in
%      the ranking (largest absolute EBO reduction).
%   4. Uniform: units added in fixed cyclic order over
%      all item-location pairs while affordable.
%   5. Bases-only marginal analysis (no depot stock):
%      prices the depot echelon.
%   6. Depot-only marginal analysis (no base stock).
% Also printed: the marginal-analysis budget curve for
% budgets 0..400000 in steps of 50000, and sensitivity
% of the marginal allocation to depot repair time
% (T0 scaled by 0.5, 1, 2) and to demand (all m scaled
% by 0.8, 1, 1.2).
%
% Print order (one number per line): I J B; c; T0; r;
% Tb; O; m row by row; zero-stock total EBO; then for
% each policy 1..6: spent, total EBO, demand-weighted
% fill rate, allocation row by row (row i is
% [depot base1 base2 base3]); then detail rows for the
% exact and the marginal allocation, per item:
% m0, mu0, EBO0, D, base pipeline means (3), base EBO
% (3), base fill rates (3); budget-curve rows
% [budget spent EBO] for 9 budgets; sensitivity rows
% [scale spent EBO] then allocation row by row, first
% for the 3 T0 scales, then for the 3 demand scales;
% checks: max |EBO formula - direct tail sum| over two
% cases, greedy EBO minus exact EBO, Pareto frontier
% sizes (3), largest exact stock level, largest EBO
% increase along the budget curve (must be <= 0),
% exact fill rate minus greedy fill rate.

I = 3;
J = 3;
B = 300000;
Smax = 8;
c  = [40000 15000 8000];
T0 = [30 20 12];
r  = [0.3 0.5 0.7];
Tb = [6 4 2];
O  = [5 4 3];
m  = [0.020 0.015 0.010;
      0.050 0.040 0.030;
      0.120 0.090 0.070];
P = [c; T0; r; Tb; O];   % parameter rows, column = item

Szero = zeros(I, J + 1);
ebo_zero = eval_total(Szero, P, m);

% --- six policies at budget B -------------------------
[S_exact, spent_exact, ebo_exact, pareto_n] = ...
    exact_alloc(B, P, m, Smax);
[S_greedy, spent_greedy, ebo_greedy] = ...
    greedy_alloc(B, 1, [1 1 1 1], P, m);
[S_gain, spent_gain, ebo_gain] = ...
    greedy_alloc(B, 2, [1 1 1 1], P, m);
[S_unif, spent_unif, ebo_unif] = uniform_alloc(B, P, m);
[S_bases, spent_bases, ebo_bases] = ...
    greedy_alloc(B, 1, [0 1 1 1], P, m);
[S_depot, spent_depot, ebo_depot] = ...
    greedy_alloc(B, 1, [1 0 0 0], P, m);

allocs = [S_exact; S_greedy; S_gain; S_unif; ...
          S_bases; S_depot];   % 6 blocks of I rows
spents = [spent_exact spent_greedy spent_gain ...
          spent_unif spent_bases spent_depot];
ebos = [ebo_exact ebo_greedy ebo_gain ...
        ebo_unif ebo_bases ebo_depot];
fills = zeros(1, 6);
for k = 1:6
    Sk = allocs((k - 1) * I + 1:k * I, :);
    fills(k) = fill_rate(Sk, P, m);
end

% --- budget curve (marginal analysis) -----------------
budgets = 0:50000:400000;
curve = zeros(9, 3);
for k = 1:9
    [~, sp_k, ebo_k] = greedy_alloc(budgets(k), 1, ...
        [1 1 1 1], P, m);
    curve(k, :) = [budgets(k) sp_k ebo_k];
end

% --- sensitivity (marginal analysis) ------------------
t0_scales = [0.5 1 2];
sens_t0 = zeros(3, 3);
sens_t0_alloc = zeros(3 * I, J + 1);
for k = 1:3
    Pk = P;
    Pk(2, :) = T0 * t0_scales(k);
    [Sk, sp_k, ebo_k] = greedy_alloc(B, 1, [1 1 1 1], ...
        Pk, m);
    sens_t0(k, :) = [t0_scales(k) sp_k ebo_k];
    sens_t0_alloc((k - 1) * I + 1:k * I, :) = Sk;
end
d_scales = [0.8 1 1.2];
sens_d = zeros(3, 3);
sens_d_alloc = zeros(3 * I, J + 1);
for k = 1:3
    [Sk, sp_k, ebo_k] = greedy_alloc(B, 1, [1 1 1 1], ...
        P, m * d_scales(k));
    sens_d(k, :) = [d_scales(k) sp_k ebo_k];
    sens_d_alloc((k - 1) * I + 1:k * I, :) = Sk;
end

% --- checks --------------------------------------------
chk_ebo = max(abs(ebo_pois(2.3, 4) - ebo_tail(2.3, 4)), ...
              abs(ebo_pois(0.945, 1) - ebo_tail(0.945, 1)));
chk_curve = max(curve(2:9, 3) - curve(1:8, 3));

% --- print ---------------------------------------------
fprintf('%.10g\n', I);
fprintf('%.10g\n', J);
fprintf('%.10g\n', B);
print_vec(c);
print_vec(T0);
print_vec(r);
print_vec(Tb);
print_vec(O);
print_mat(m);
fprintf('%.10g\n', ebo_zero);
for k = 1:6
    fprintf('%.10g\n', spents(k));
    fprintf('%.10g\n', ebos(k));
    fprintf('%.10g\n', fills(k));
    print_mat(allocs((k - 1) * I + 1:k * I, :));
end
for i = 1:I
    print_vec(item_detail(i, S_exact(i, :), P, m));
end
for i = 1:I
    print_vec(item_detail(i, S_greedy(i, :), P, m));
end
print_mat(curve);
for k = 1:3
    print_vec(sens_t0(k, :));
    print_mat(sens_t0_alloc((k - 1) * I + 1:k * I, :));
end
for k = 1:3
    print_vec(sens_d(k, :));
    print_mat(sens_d_alloc((k - 1) * I + 1:k * I, :));
end
fprintf('%.10g\n', chk_ebo);
fprintf('%.10g\n', ebo_greedy - ebo_exact);
print_vec(pareto_n);
fprintf('%.10g\n', max(max(S_exact)));
fprintf('%.10g\n', chk_curve);
fprintf('%.10g\n', fills(1) - fills(2));

function y = ebo_pois(mu, s)
    % E[(X-s)+], X ~ Poisson(mu), finite-sum form
    p = exp(-mu);
    acc = 0;
    for x = 0:(s - 1)
        if x > 0
            p = p * mu / x;
        end
        acc = acc + (s - x) * p;
    end
    y = mu - s + acc;
end

function y = ebo_tail(mu, s)
    % E[(X-s)+] by direct tail summation (check route)
    p = exp(-mu);
    y = 0;
    for x = 0:80
        if x > 0
            p = p * mu / x;
        end
        if x > s
            y = y + (x - s) * p;
        end
    end
end

function f = fill_pois(mu, s)
    % P(X <= s-1): a failure finds stock on hand
    if s <= 0
        f = 0;
        return;
    end
    p = exp(-mu);
    f = p;
    for x = 1:(s - 1)
        p = p * mu / x;
        f = f + p;
    end
end

function det = item_detail(i, sv, P, m)
    % [m0 mu0 EBO0 D mu_base(3) EBO_base(3) fill(3)]
    T0i = P(2, i); ri = P(3, i); Tbi = P(4, i);
    Oi = P(5, i);
    m0 = sum(m(i, :)) * (1 - ri);
    mu0 = m0 * T0i;
    ebo0 = ebo_pois(mu0, sv(1));
    D = ebo0 / m0;
    det = zeros(1, 13);
    det(1) = m0; det(2) = mu0; det(3) = ebo0; det(4) = D;
    for j = 1:3
        mu = m(i, j) * (ri * Tbi + (1 - ri) * (Oi + D));
        det(4 + j) = mu;
        det(7 + j) = ebo_pois(mu, sv(j + 1));
        det(10 + j) = fill_pois(mu, sv(j + 1));
    end
end

function e = item_ebo(i, sv, P, m)
    % lean route (no detail vector): the enumeration
    % and greedy loops call this tens of thousands of
    % times and the interpreter charges per call
    ri = P(3, i);
    m0 = sum(m(i, :)) * (1 - ri);
    D = ebo_pois(m0 * P(2, i), sv(1)) / m0;
    e = 0;
    for j = 1:3
        mu = m(i, j) * (ri * P(4, i) ...
            + (1 - ri) * (P(5, i) + D));
        e = e + ebo_pois(mu, sv(j + 1));
    end
end

function tot = eval_total(S, P, m)
    tot = 0;
    for i = 1:3
        tot = tot + item_ebo(i, S(i, :), P, m);
    end
end

function fr = fill_rate(S, P, m)
    num = 0;
    den = 0;
    for i = 1:3
        det = item_detail(i, S(i, :), P, m);
        for j = 1:3
            num = num + m(i, j) * det(10 + j);
            den = den + m(i, j);
        end
    end
    fr = num / den;
end

function [S, spent, ebo_tot] = greedy_alloc(B, mode, ...
        locmask, P, m)
    % mode 1: largest EBO reduction per unit cost;
    % mode 2: largest absolute EBO reduction.
    % locmask restricts the locations that may receive
    % stock ([depot base1 base2 base3]).
    S = zeros(3, 4);
    spent = 0;
    while 1
        best_key = -1;
        best_i = 0;
        best_loc = 0;
        for i = 1:3
            if spent + P(1, i) > B
                continue;
            end
            % a unit of item i changes only item i's EBO
            base_i = item_ebo(i, S(i, :), P, m);
            for loc = 1:4
                if locmask(loc) == 0
                    continue;
                end
                S(i, loc) = S(i, loc) + 1;
                gain = base_i - item_ebo(i, S(i, :), P, m);
                S(i, loc) = S(i, loc) - 1;
                if mode == 1
                    key = gain / P(1, i);
                else
                    key = gain;
                end
                if key > best_key
                    best_key = key;
                    best_i = i;
                    best_loc = loc;
                end
            end
        end
        if best_i == 0
            break;
        end
        S(best_i, best_loc) = S(best_i, best_loc) + 1;
        spent = spent + P(1, best_i);
    end
    ebo_tot = eval_total(S, P, m);
end

function [S, spent, ebo_tot] = uniform_alloc(B, P, m)
    S = zeros(3, 4);
    spent = 0;
    changed = 1;
    while changed == 1
        changed = 0;
        for i = 1:3
            for loc = 1:4
                if spent + P(1, i) <= B
                    S(i, loc) = S(i, loc) + 1;
                    spent = spent + P(1, i);
                    changed = 1;
                end
            end
        end
    end
    ebo_tot = eval_total(S, P, m);
end

function [S, spent, ebo_tot, pareto_n] = exact_alloc( ...
        B, P, m, Smax)
    % Per-item Pareto frontier over (cost, EBO), then
    % exhaustive knapsack combination of the frontiers.
    % Frontier rows: [cost ebo s_depot s1 s2 s3].
    F1 = zeros(64, 6); n1 = 0;
    F2 = zeros(64, 6); n2 = 0;
    F3 = zeros(64, 6); n3 = 0;
    for i = 1:3
        ci = P(1, i);
        umax = floor(B / ci);
        cap = min(Smax, umax);
        best_e = Inf * ones(1, umax + 1);
        best_s = zeros(umax + 1, 4);
        % base EBO table Eb(s0*(cap+1)+s+1, j): base
        % pipeline means depend on the depot stock only
        % through the delay D, so tabulate once and let
        % the enumeration be table lookups
        ri = P(3, i);
        m0 = sum(m(i, :)) * (1 - ri);
        Eb = zeros((cap + 1) * (cap + 1), 3);
        for s0 = 0:cap
            D = ebo_pois(m0 * P(2, i), s0) / m0;
            for j = 1:3
                mu = m(i, j) * (ri * P(4, i) ...
                    + (1 - ri) * (P(5, i) + D));
                for s = 0:cap
                    Eb(s0 * (cap + 1) + s + 1, j) = ...
                        ebo_pois(mu, s);
                end
            end
        end
        for s0 = 0:cap
            row0 = s0 * (cap + 1) + 1;
            for s1 = 0:cap
                e1 = Eb(row0 + s1, 1);
                for s2 = 0:cap
                    e12 = e1 + Eb(row0 + s2, 2);
                    for s3 = 0:cap
                        u = s0 + s1 + s2 + s3;
                        if u > umax
                            continue;
                        end
                        e = e12 + Eb(row0 + s3, 3);
                        if e < best_e(u + 1)
                            best_e(u + 1) = e;
                            best_s(u + 1, :) = ...
                                [s0 s1 s2 s3];
                        end
                    end
                end
            end
        end
        F = zeros(64, 6);
        n = 0;
        best_so_far = Inf;
        for u = 0:umax
            if best_e(u + 1) < best_so_far - 1e-12
                n = n + 1;
                F(n, :) = [ci * u best_e(u + 1) ...
                    best_s(u + 1, :)];
                best_so_far = best_e(u + 1);
            end
        end
        if i == 1
            F1 = F; n1 = n;
        elseif i == 2
            F2 = F; n2 = n;
        else
            F3 = F; n3 = n;
        end
    end
    pareto_n = [n1 n2 n3];
    best = Inf;
    S = zeros(3, 4);
    spent = 0;
    for a = 1:n1
        for b = 1:n2
            for d = 1:n3
                co = F1(a, 1) + F2(b, 1) + F3(d, 1);
                if co > B
                    continue;
                end
                e = F1(a, 2) + F2(b, 2) + F3(d, 2);
                if e < best
                    best = e;
                    spent = co;
                    S(1, :) = F1(a, 3:6);
                    S(2, :) = F2(b, 3:6);
                    S(3, :) = F3(d, 3:6);
                end
            end
        end
    end
    ebo_tot = best;
end

function print_vec(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function print_mat(M)
    [r, c] = size(M);
    for i = 1:r
        for j = 1:c
            fprintf('%.10g\n', M(i, j));
        end
    end
end
