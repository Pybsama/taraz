% Joint replenishment problem (JRP): coordinate the
% replenishment of n items that share one supplier.
% Every order epoch that is used at all pays a major
% setup S (truck, paperwork, receiving); including
% item i in an epoch additionally pays its minor setup
% s(i). Item i sells at constant rate D(i) per year and
% holding one unit for a year costs h(i). No shortages,
% zero lead time, infinite horizon, average annual cost.
%
% Instance (constructed exercise data, not a measured
% warehouse): n = 5 items, S = 60 per epoch,
%   D = [30000 12000 3000 800 200]   units/year
%   h = [2 4 6 12 20]               per unit-year
%   s = [15 20 25 30 35]            per inclusion
% The h(i)*D(i) products span 4000..60000, so the items
% want very different cycle lengths on their own; that
% spread is what makes coordination a real decision.
%
% Four policies are solved and compared.
% (1) Independent EOQ: item i orders alone every
%     T(i) = sqrt(2*(S+s(i))/(h(i)*D(i))) years, paying
%     the whole major setup every time; annual cost
%     sqrt(2*D(i)*h(i)*(S+s(i))). No sharing at all.
% (2) Common cycle: every item in every epoch, one
%     period T for all; cost per year
%     (S + sum s)/T + T/2 * sum h(i)*D(i), minimised at
%     T = sqrt(2*(S + sum s)/sum h(i)*D(i)).
% (3) Integer-ratio (nested) policy: a base period T,
%     item i ordered every k(i) base periods, k(i) a
%     positive integer, all epochs aligned so an item
%     with k(i) = 3 rides on every third truck. Cost
%       C(T,k) = S/T + sum_i [ s(i)/(k(i)*T)
%                              + h(i)*D(i)*k(i)*T/2 ].
%     For fixed k the best T is closed form,
%     T = sqrt(2*A/B) with A = S + sum s(i)/k(i) and
%     B = sum h(i)*D(i)*k(i), giving C = sqrt(2*A*B)
%     with annual setup cost equal to annual holding
%     cost. The k vector is optimised exactly by
%     exhaustive search over k(i) in 1..kmax, kmax = 8
%     (8^5 = 32768 vectors); the witness re-searches
%     1..16 to prove the bound kmax is not binding.
% (4) Power-of-two restriction k(i) in {1,2,4,8}, the
%     classic implementable subclass (each item's cycle
%     a power-of-two multiple of the base), also exact
%     by exhaustive search over 4^5 = 1024 vectors.
% A lower bound for every integer-ratio policy comes
% from relaxing k(i) to a real number >= 1: for a given
% T item i then contributes
%   min over real k>=1 of s(i)/(k*T) + h(i)*D(i)*k*T/2,
% which is sqrt(2*s(i)*h(i)*D(i)) when the unconstrained
% k = sqrt(2*s(i)/(h(i)*D(i)))/T is at least 1 and
% s(i)/T + h(i)*D(i)*T/2 otherwise. Minimising
% S/T + sum of those terms over T (golden section)
% bounds the integer optimum from below; the gap is
% the price of integrality of the ratios.
% Sensitivity: the integer-ratio problem is re-solved
% from scratch with the major setup scaled by
% [0.25 0.5 1 2 4]; as S grows the optimal ratios
% shrink towards the common cycle and the saving over
% independent ordering grows. Finally the base period
% is rounded to whole weeks (nearest week, same k) to
% price a calendar-friendly schedule, and the
% super-cycle of lcm(k) base periods is summarised:
% orders per item, minor setups and distinct epochs.
%
% Printed values, in order (all unlabeled, %.10g):
%   n; S; D(1..n); h(1..n); s(1..n); kmax;
%   independent, per item: cycle days, order qty Q,
%     annual cost; then total cost, total orders/year;
%   common cycle: T days, annual cost, orders/year,
%     saving vs independent (absolute, percent);
%   integer-ratio: combinations searched, k(1..n),
%     T days, annual cost, saving vs independent
%     (absolute, percent), saving vs common cycle
%     (absolute, percent), major setup cost/year,
%     minor setup cost/year, holding cost/year;
%     per item: k, cycle days, Q, orders/year,
%     average inventory, minor+holding cost/year;
%   lower bound: T days, bound cost, gap of integer
%     optimum above bound (absolute, percent of bound),
%     relaxed real k(1..n);
%   power-of-two: combinations searched, k(1..n),
%     T days, annual cost, penalty vs integer-ratio
%     (absolute, percent);
%   sensitivity, one row per major-setup multiplier:
%     multiplier, S value, k(1..n), T days, annual
%     cost, independent cost, common-cycle cost,
%     saving vs independent percent;
%   rounded base period: weeks, T days, annual cost,
%     penalty vs integer-ratio (absolute, percent);
%   super-cycle: base periods per super-cycle,
%     super-cycle days, orders per item (n values),
%     minor setups per super-cycle, distinct epochs.

S = 60;
D = [30000 12000 3000 800 200];
h = [2 4 6 12 20];
s = [15 20 25 30 35];
n = 5;
kmax = 8;

fprintf('%.10g\n', n);
fprintf('%.10g\n', S);
for i = 1:n
    fprintf('%.10g\n', D(i));
end
for i = 1:n
    fprintf('%.10g\n', h(i));
end
for i = 1:n
    fprintf('%.10g\n', s(i));
end
fprintf('%.10g\n', kmax);

% --- (1) independent EOQ, major setup paid alone ---
ind_cost = 0;
ind_orders = 0;
for i = 1:n
    Ti = sqrt(2 * (S + s(i)) / (h(i) * D(i)));
    Qi = D(i) * Ti;
    ci = sqrt(2 * D(i) * h(i) * (S + s(i)));
    fprintf('%.10g\n', Ti * 365);
    fprintf('%.10g\n', Qi);
    fprintf('%.10g\n', ci);
    ind_cost = ind_cost + ci;
    ind_orders = ind_orders + 1 / Ti;
end
fprintf('%.10g\n', ind_cost);
fprintf('%.10g\n', ind_orders);

% --- (2) common cycle ---
cc = common_cycle(S, D, h, s, n);
Tcc = sqrt(2 * (S + sum(s)) / sum(h .* D));
fprintf('%.10g\n', Tcc * 365);
fprintf('%.10g\n', cc);
fprintf('%.10g\n', 1 / Tcc);
fprintf('%.10g\n', ind_cost - cc);
fprintf('%.10g\n', 100 * (ind_cost - cc) / ind_cost);

% --- (3) integer-ratio, exhaustive over k in 1..kmax ---
[kbest, Tbest, cbest, combos] = ...
    best_integer_ratio(S, D, h, s, n, kmax);
fprintf('%.10g\n', combos);
for i = 1:n
    fprintf('%.10g\n', kbest(i));
end
fprintf('%.10g\n', Tbest * 365);
fprintf('%.10g\n', cbest);
fprintf('%.10g\n', ind_cost - cbest);
fprintf('%.10g\n', 100 * (ind_cost - cbest) / ind_cost);
fprintf('%.10g\n', cc - cbest);
fprintf('%.10g\n', 100 * (cc - cbest) / cc);
major_yr = S / Tbest;
minor_yr = 0;
hold_yr = 0;
for i = 1:n
    minor_yr = minor_yr + s(i) / (kbest(i) * Tbest);
    hold_yr = hold_yr + h(i) * D(i) * kbest(i) * Tbest / 2;
end
fprintf('%.10g\n', major_yr);
fprintf('%.10g\n', minor_yr);
fprintf('%.10g\n', hold_yr);
for i = 1:n
    cyc = kbest(i) * Tbest;
    Qi = D(i) * cyc;
    fprintf('%.10g\n', kbest(i));
    fprintf('%.10g\n', cyc * 365);
    fprintf('%.10g\n', Qi);
    fprintf('%.10g\n', 1 / cyc);
    fprintf('%.10g\n', Qi / 2);
    fprintf('%.10g\n', s(i) / cyc + h(i) * Qi / 2);
end

% --- lower bound: k relaxed to real >= 1 ---
[Tlb, clb] = lower_bound(S, D, h, s, n);
fprintf('%.10g\n', Tlb * 365);
fprintf('%.10g\n', clb);
fprintf('%.10g\n', cbest - clb);
fprintf('%.10g\n', 100 * (cbest - clb) / clb);
for i = 1:n
    kreal = sqrt(2 * s(i) / (h(i) * D(i))) / Tlb;
    if kreal < 1
        kreal = 1;
    end
    fprintf('%.10g\n', kreal);
end

% --- (4) power-of-two ratios k in {1,2,4,8} ---
[kpot, Tpot, cpot, combos_pot] = ...
    best_power_of_two(S, D, h, s, n);
fprintf('%.10g\n', combos_pot);
for i = 1:n
    fprintf('%.10g\n', kpot(i));
end
fprintf('%.10g\n', Tpot * 365);
fprintf('%.10g\n', cpot);
fprintf('%.10g\n', cpot - cbest);
fprintf('%.10g\n', 100 * (cpot - cbest) / cbest);

% --- sensitivity to the major setup ---
mults = [0.25 0.5 1 2 4];
for r = 1:5
    Sm = S * mults(r);
    [km, Tm, cm, dummy] = ...
        best_integer_ratio(Sm, D, h, s, n, kmax);
    indm = 0;
    for i = 1:n
        indm = indm + sqrt(2 * D(i) * h(i) * (Sm + s(i)));
    end
    ccm = common_cycle(Sm, D, h, s, n);
    fprintf('%.10g\n', mults(r));
    fprintf('%.10g\n', Sm);
    for i = 1:n
        fprintf('%.10g\n', km(i));
    end
    fprintf('%.10g\n', Tm * 365);
    fprintf('%.10g\n', cm);
    fprintf('%.10g\n', indm);
    fprintf('%.10g\n', ccm);
    fprintf('%.10g\n', 100 * (indm - cm) / indm);
end

% --- base period rounded to whole weeks, same k ---
weeks = round(Tbest * 365 / 7);
Tround = weeks * 7 / 365;
cround = ratio_cost(Tround, kbest, S, D, h, s, n);
fprintf('%.10g\n', weeks);
fprintf('%.10g\n', Tround * 365);
fprintf('%.10g\n', cround);
fprintf('%.10g\n', cround - cbest);
fprintf('%.10g\n', 100 * (cround - cbest) / cbest);

% --- super-cycle: lcm of the ratios ---
L = 1;
for i = 1:n
    L = lcm(L, kbest(i));
end
fprintf('%.10g\n', L);
fprintf('%.10g\n', L * Tbest * 365);
minor_super = 0;
for i = 1:n
    fprintf('%.10g\n', L / kbest(i));
    minor_super = minor_super + L / kbest(i);
end
fprintf('%.10g\n', minor_super);
epochs = 0;
for e = 0:L-1
    used = 0;
    for i = 1:n
        if mod(e, kbest(i)) == 0
            used = 1;
        end
    end
    epochs = epochs + used;
end
fprintf('%.10g\n', epochs);

% Annual cost of integer-ratio policy (T, k).
function c = ratio_cost(T, k, S, D, h, s, n)
    c = S / T;
    for i = 1:n
        c = c + s(i) / (k(i) * T) ...
            + h(i) * D(i) * k(i) * T / 2;
    end
end

% Best T and cost for a fixed ratio vector k.
function [T, c] = best_T_for_k(k, S, D, h, s, n)
    A = S;
    B = 0;
    for i = 1:n
        A = A + s(i) / k(i);
        B = B + h(i) * D(i) * k(i);
    end
    T = sqrt(2 * A / B);
    c = sqrt(2 * A * B);
end

% Common-cycle annual cost (all k = 1).
function c = common_cycle(S, D, h, s, n)
    k = ones(1, n);
    [T, c] = best_T_for_k(k, S, D, h, s, n);
end

% Exact integer-ratio optimum by exhaustive search
% over k(i) in 1..kmax. The search is vectorised: one
% row per ratio vector, columns decoded from a
% base-kmax counter, A and B accumulated column by
% column; ties keep the first vector found.
function [kbest, Tbest, cbest, combos] = ...
        best_integer_ratio(S, D, h, s, n, kmax)
    combos = kmax ^ n;
    codes = (0:combos-1)';
    A = S * ones(combos, 1);
    B = zeros(combos, 1);
    for i = 1:n
        ki = mod(floor(codes / kmax^(i-1)), kmax) + 1;
        A = A + s(i) ./ ki;
        B = B + h(i) * D(i) * ki;
    end
    C = sqrt(2 * A .* B);
    [cbest, idx] = min(C);
    code = idx - 1;
    kbest = ones(1, n);
    for i = 1:n
        kbest(i) = mod(floor(code / kmax^(i-1)), kmax) + 1;
    end
    Tbest = sqrt(2 * A(idx) / B(idx));
end

% Exact power-of-two optimum, k(i) in {1,2,4,8},
% vectorised the same way over a base-4 counter.
function [kbest, Tbest, cbest, combos] = ...
        best_power_of_two(S, D, h, s, n)
    vals = [1 2 4 8];
    combos = 4 ^ n;
    codes = (0:combos-1)';
    A = S * ones(combos, 1);
    B = zeros(combos, 1);
    for i = 1:n
        ki = vals(mod(floor(codes / 4^(i-1)), 4) + 1)';
        A = A + s(i) ./ ki;
        B = B + h(i) * D(i) * ki;
    end
    C = sqrt(2 * A .* B);
    [cbest, idx] = min(C);
    code = idx - 1;
    kbest = ones(1, n);
    for i = 1:n
        kbest(i) = vals(mod(floor(code / 4^(i-1)), 4) + 1);
    end
    Tbest = sqrt(2 * A(idx) / B(idx));
end

% Relaxed cost at base period T: k real, k >= 1.
function c = relaxed_cost(T, S, D, h, s, n)
    c = S / T;
    for i = 1:n
        kreal = sqrt(2 * s(i) / (h(i) * D(i))) / T;
        if kreal >= 1
            c = c + sqrt(2 * s(i) * h(i) * D(i));
        else
            c = c + s(i) / T + h(i) * D(i) * T / 2;
        end
    end
end

% Lower bound by golden-section minimisation of the
% relaxed cost over T in [1/365, 2] years.
function [Tlb, clb] = lower_bound(S, D, h, s, n)
    a = 1 / 365;
    b = 2;
    gr = (sqrt(5) - 1) / 2;
    x1 = b - gr * (b - a);
    x2 = a + gr * (b - a);
    f1 = relaxed_cost(x1, S, D, h, s, n);
    f2 = relaxed_cost(x2, S, D, h, s, n);
    for iter = 1:300
        if f1 > f2
            a = x1;
            x1 = x2;
            f1 = f2;
            x2 = a + gr * (b - a);
            f2 = relaxed_cost(x2, S, D, h, s, n);
        else
            b = x2;
            x2 = x1;
            f2 = f1;
            x1 = b - gr * (b - a);
            f1 = relaxed_cost(x1, S, D, h, s, n);
        end
    end
    Tlb = (a + b) / 2;
    clb = relaxed_cost(Tlb, S, D, h, s, n);
end
