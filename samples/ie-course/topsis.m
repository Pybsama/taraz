% TOPSIS supplier selection: five suppliers scored on
% five criteria (two cost, three benefit), vector
% normalisation, weighted Euclidean distances to the
% ideal and anti-ideal points, closeness coefficients
% and ranking; then three robustness probes -- a
% weight-sensitivity sweep on the price weight with
% bisection rank-reversal thresholds, a second
% normalisation (linear max) with rank-correlation
% against the first, and a leave-one-out check that
% removes the worst supplier and looks for rank
% reversal among the rest.
%
% Instance (stated assumptions of the exercise, not
% quotations from real suppliers). Criteria, in order:
%   1 price        million Toman per lot   COST    w 0.30
%   2 quality      incoming-inspection
%                  score, 0..100           BENEFIT w 0.25
%   3 lead time    days                    COST    w 0.15
%   4 reliability  on-time-in-full, %      BENEFIT w 0.20
%   5 service      support score, 0..10    BENEFIT w 0.10
% Weights sum to 1. No supplier dominates another
% (checked below): the cheapest (2) is the slowest
% and mid-quality, the best on quality / lead time /
% reliability / service (3) is by far the dearest, and
% the eventual winner (1) is best on nothing except
% being second-cheapest with near-top quality -- the
% ranking is a genuine trade-off, not a formality.
%
% Method (Hwang and Yoon). Vector normalisation
% r_ij = x_ij / sqrt(sum_i x_ij^2) makes each column
% dimensionless with unit Euclidean norm; the weighted
% matrix is v_ij = w_j r_ij. The ideal point A+ takes
% the best weighted value in each column (max for
% benefit, min for cost), the anti-ideal A- the worst.
% For supplier i, D+_i and D-_i are the Euclidean
% distances to A+ and A-, and the closeness
% coefficient is C_i = D-_i / (D+_i + D-_i) in [0,1]:
% 1 at the ideal, 0 at the anti-ideal. Rank by
% descending C. A Pareto-dominance flag per supplier
% (another supplier at least as good on every
% criterion and strictly better on one, cost criteria
% sign-flipped) is printed as a sanity check: a
% dominated supplier can never be the right answer,
% whatever the weights.
%
% Sensitivity. The price weight t is swept over
% 0 : 0.05 : 0.80 with the other four weights rescaled
% in proportion, w_j(t) = w_j (1 - t) / (1 - w_1), so
% the weights always sum to 1 and only the price-versus
% -rest balance moves. At each grid point all five
% closeness coefficients and the winner are printed.
% The base-case winner is then bracketed: bisection on
% g(t) = C_winner(t) - max_{i ~= winner} C_i(t) finds
% the exact price weight below which, and above which,
% the winner loses first place (brackets [0.20, 0.30]
% and [0.30, 0.45], bisected to width < 1e-12), the
% challenger who takes over just outside each
% threshold, the closeness vector at each threshold
% (winner and challenger tied there), and the width
% of the stability interval around the base weight.
%
% Second normalisation. Linear max normalisation
% r_ij = x_ij / max_i x_ij for benefit criteria and
% r_ij = min_i x_ij / x_ij for cost criteria maps every
% column into (0,1] with 1 best, so the ideal is the
% column maximum and the anti-ideal the column minimum
% of the weighted matrix. Everything else (weights,
% distances, closeness) is identical, so any ranking
% change is purely the normalisation's doing: the two
% normalisations rescale each column's spread
% differently, which silently re-weights the criteria.
% Agreement is measured by Spearman's rho and
% Kendall's tau between the two closeness vectors
% (no ties, so the textbook formulas apply) and by the
% count of concordant supplier pairs out of 10.
%
% Leave-one-out. The worst supplier under the base
% ranking is removed and TOPSIS is rerun on the
% remaining four with the same weights. Because the
% column norms and both reference points are computed
% from the surviving set, the relative order of the
% survivors can flip -- the classic TOPSIS rank-
% reversal phenomenon. Printed are the removed index,
% the survivors, their closeness coefficients and
% order, and the number of survivor pairs whose
% relative order reversed against the base ranking.
%
% Printed values, in order: m; n; X row by row (5x5);
% w (5); is_benefit (5); column norms (5); R row by
% row (5x5); V row by row (5x5); ideal (5); anti-ideal
% (5); D+ (5); D- (5); C (5); order best-first (5);
% rank of each supplier (5); dominated flags (5);
% winner margin C(order1) - C(order2); then per sweep
% point (17): t, C (5), winner; threshold lo;
% challenger lo; C at threshold lo (5); threshold hi;
% challenger hi; C at threshold hi (5); stability
% width; R2 row by row (5x5); V2 row by row (5x5);
% ideal2 (5); anti-ideal2 (5); D+2 (5); D-2 (5);
% C2 (5); order2 (5); rank2 of each (5); Spearman rho;
% Kendall tau; concordant pairs; removed supplier;
% survivors (4); C leave-one-out (4, survivor order);
% order leave-one-out (supplier ids, 4); reversed
% pairs. One number per line, %.10g.

m = 5;
n = 5;

% Rows: suppliers 1..5. Columns: price, quality,
% lead time, reliability, service.
X = [420 88 14 96.5 7.5;
     365 82 21 94.0 8.5;
     510 95 10 98.2 9.0;
     390 90 17 92.8 6.5;
     455 85 12 97.4 8.0];

w = [0.30 0.25 0.15 0.20 0.10];
is_benefit = [0 1 0 1 1];

% Base case: vector normalisation (mode 1).
[C, Dplus, Dminus, R, V, ideal, anti] = ...
    topsis_all(X, w, is_benefit, 1);
col_norms = sqrt(sum(X.^2, 1));
[sorted_C, order] = sort(C, 'descend');
rank_of = zeros(1, m);
for k = 1:m
    rank_of(order(k)) = k;
end
winner = order(1);
margin = sorted_C(1) - sorted_C(2);

% Pareto dominance flags (cost columns sign-flipped).
Y = X;
for j = 1:n
    if is_benefit(j) == 0
        Y(:, j) = -X(:, j);
    end
end
dominated = zeros(1, m);
for i = 1:m
    for k = 1:m
        if k ~= i
            ge_all = 1;
            gt_any = 0;
            for j = 1:n
                if Y(k, j) < Y(i, j)
                    ge_all = 0;
                end
                if Y(k, j) > Y(i, j)
                    gt_any = 1;
                end
            end
            if ge_all == 1 && gt_any == 1
                dominated(i) = 1;
            end
        end
    end
end

% Sensitivity sweep on the price weight.
sweep_t = 0:0.05:0.80;
sweep_C = zeros(length(sweep_t), m);
sweep_best = zeros(1, length(sweep_t));
for s = 1:length(sweep_t)
    wt = weights_at(sweep_t(s), w);
    Cs = topsis_all(X, wt, is_benefit, 1);
    sweep_C(s, :) = Cs;
    [best_val, best_idx] = max(Cs);
    sweep_best(s) = best_idx;
end

% Bisection thresholds where the base winner loses
% first place, below and above the base price weight.
[thr_lo, C_thr_lo] = reversal_threshold( ...
    X, w, is_benefit, winner, 0.20, 0.30);
[thr_hi, C_thr_hi] = reversal_threshold( ...
    X, w, is_benefit, winner, 0.30, 0.45);
C_below = topsis_all(X, weights_at(thr_lo - 0.01, w), ...
                     is_benefit, 1);
[tmp_val, challenger_lo] = max(C_below);
C_above = topsis_all(X, weights_at(thr_hi + 0.01, w), ...
                     is_benefit, 1);
[tmp_val, challenger_hi] = max(C_above);
stability_width = thr_hi - thr_lo;

% Second normalisation: linear max (mode 2).
[C2, Dplus2, Dminus2, R2, V2, ideal2, anti2] = ...
    topsis_all(X, w, is_benefit, 2);
[sorted_C2, order2] = sort(C2, 'descend');
rank2_of = zeros(1, m);
for k = 1:m
    rank2_of(order2(k)) = k;
end
d_rank = rank_of - rank2_of;
spearman = 1 - 6 * sum(d_rank.^2) / (m * (m^2 - 1));
concordant = 0;
discordant = 0;
for i = 1:m
    for k = i+1:m
        sgn = (C(i) - C(k)) * (C2(i) - C2(k));
        if sgn > 0
            concordant = concordant + 1;
        elseif sgn < 0
            discordant = discordant + 1;
        end
    end
end
kendall = (concordant - discordant) / ...
          (concordant + discordant);

% Leave-one-out: remove the worst supplier, rerun.
removed = order(m);
keep = zeros(1, m - 1);
pos = 0;
for i = 1:m
    if i ~= removed
        pos = pos + 1;
        keep(pos) = i;
    end
end
X_loo = X(keep, :);
C_loo = topsis_all(X_loo, w, is_benefit, 1);
[sorted_loo, order_loo_local] = sort(C_loo, 'descend');
order_loo = keep(order_loo_local);
reversed_pairs = 0;
for a = 1:m-1
    for b = a+1:m-1
        i = keep(a);
        k = keep(b);
        if (C(i) - C(k)) * (C_loo(a) - C_loo(b)) < 0
            reversed_pairs = reversed_pairs + 1;
        end
    end
end

fprintf('%.10g\n', m);
fprintf('%.10g\n', n);
print_matrix(X);
print_row(w);
print_row(is_benefit);
print_row(col_norms);
print_matrix(R);
print_matrix(V);
print_row(ideal);
print_row(anti);
print_row(Dplus);
print_row(Dminus);
print_row(C);
print_row(order);
print_row(rank_of);
print_row(dominated);
fprintf('%.10g\n', margin);
for s = 1:length(sweep_t)
    fprintf('%.10g\n', sweep_t(s));
    print_row(sweep_C(s, :));
    fprintf('%.10g\n', sweep_best(s));
end
fprintf('%.10g\n', thr_lo);
fprintf('%.10g\n', challenger_lo);
print_row(C_thr_lo);
fprintf('%.10g\n', thr_hi);
fprintf('%.10g\n', challenger_hi);
print_row(C_thr_hi);
fprintf('%.10g\n', stability_width);
print_matrix(R2);
print_matrix(V2);
print_row(ideal2);
print_row(anti2);
print_row(Dplus2);
print_row(Dminus2);
print_row(C2);
print_row(order2);
print_row(rank2_of);
fprintf('%.10g\n', spearman);
fprintf('%.10g\n', kendall);
fprintf('%.10g\n', concordant);
fprintf('%.10g\n', removed);
print_row(keep);
print_row(C_loo);
print_row(order_loo);
fprintf('%.10g\n', reversed_pairs);

function [C, Dplus, Dminus, R, V, ideal, anti] = ...
        topsis_all(X, w, is_benefit, mode)
    % mode 1: vector normalisation, ideal/anti-ideal
    %   respect benefit/cost.
    % mode 2: linear max normalisation (benefit x/max,
    %   cost min/x), so 1 is best in every column and
    %   ideal/anti-ideal are column max/min.
    mm = size(X, 1);
    nn = size(X, 2);
    R = zeros(mm, nn);
    if mode == 1
        for j = 1:nn
            R(:, j) = X(:, j) / sqrt(sum(X(:, j).^2));
        end
    else
        for j = 1:nn
            if is_benefit(j) == 1
                R(:, j) = X(:, j) / max(X(:, j));
            else
                % Elementwise ./ is required here: scalar
                % divided by a column with plain / is
                % matrix right division, not broadcasting.
                R(:, j) = min(X(:, j)) ./ X(:, j);
            end
        end
    end
    V = zeros(mm, nn);
    for j = 1:nn
        V(:, j) = w(j) * R(:, j);
    end
    ideal = zeros(1, nn);
    anti = zeros(1, nn);
    for j = 1:nn
        if mode == 2 || is_benefit(j) == 1
            ideal(j) = max(V(:, j));
            anti(j) = min(V(:, j));
        else
            ideal(j) = min(V(:, j));
            anti(j) = max(V(:, j));
        end
    end
    Dplus = zeros(1, mm);
    Dminus = zeros(1, mm);
    for i = 1:mm
        sp = 0;
        sm = 0;
        for j = 1:nn
            sp = sp + (V(i, j) - ideal(j))^2;
            sm = sm + (V(i, j) - anti(j))^2;
        end
        Dplus(i) = sqrt(sp);
        Dminus(i) = sqrt(sm);
    end
    C = Dminus ./ (Dplus + Dminus);
end

function wt = weights_at(t, w)
    % Price weight set to t, the rest rescaled in
    % proportion so the weights still sum to 1.
    wt = zeros(1, length(w));
    wt(1) = t;
    scale = (1 - t) / (1 - w(1));
    for j = 2:length(w)
        wt(j) = w(j) * scale;
    end
end

function [thr, C_thr] = reversal_threshold( ...
        X, w, is_benefit, winner, a, b)
    % Bisect g(t) = C_winner(t) - max rival C(t) on
    % [a, b], whose ends have opposite signs, to width
    % below 1e-12. Returns the threshold and the full
    % closeness vector there.
    ga = winner_gap(X, w, is_benefit, winner, a);
    while b - a > 1e-12
        mid = (a + b) / 2;
        gm = winner_gap(X, w, is_benefit, winner, mid);
        if (gm > 0) == (ga > 0)
            a = mid;
            ga = gm;
        else
            b = mid;
        end
    end
    thr = (a + b) / 2;
    C_thr = topsis_all(X, weights_at(thr, w), ...
                       is_benefit, 1);
end

function g = winner_gap(X, w, is_benefit, winner, t)
    Ct = topsis_all(X, weights_at(t, w), is_benefit, 1);
    best_rival = -1;
    for i = 1:length(Ct)
        if i ~= winner && Ct(i) > best_rival
            best_rival = Ct(i);
        end
    end
    g = Ct(winner) - best_rival;
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function print_matrix(A)
    for i = 1:size(A, 1)
        for j = 1:size(A, 2)
            fprintf('%.10g\n', A(i, j));
        end
    end
end
