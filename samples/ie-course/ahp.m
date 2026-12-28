% Analytic Hierarchy Process (AHP, Saaty): which of four
% suppliers should a plant buy a critical component from,
% when the decision turns on four criteria that pull in
% different directions and no supplier wins on all of
% them?
%
% Criteria, in order: 1 cost (cheaper is better),
% 2 quality, 3 delivery reliability/speed, 4 service.
% Alternatives: suppliers 1..4. The decision maker gives
% pairwise comparisons on Saaty's 1..9 scale: a(i,j) = 3
% reads "i is moderately more important (or better) than
% j", a(i,j) = 1/3 the reverse, and every matrix is
% reciprocal, a(j,i) = 1/a(i,j), with ones on the
% diagonal. One matrix compares the criteria; one matrix
% per criterion compares the suppliers under that
% criterion. Five 4x4 matrices in all.
%
% Priorities, two ways. (a) Principal eigenvector: for a
% positive reciprocal matrix the Perron eigenvalue
% lambda_max >= n, with equality only for a perfectly
% consistent matrix (a(i,j) = w(i)/w(j) for some w), and
% the normalised Perron vector w is Saaty's priority
% vector. (b) Geometric mean (logarithmic least squares):
% g(i) proportional to (prod_j a(i,j))^(1/n), the vector
% minimising sum over i,j of (log a(i,j) - log g(i) +
% log g(j))^2. The two agree exactly on a consistent
% matrix and drift apart as inconsistency grows; both
% are computed for every matrix and the largest absolute
% difference is printed, so the reader sees what the
% choice of method is worth on this instance instead of
% being told the methods "usually agree".
%
% Consistency. CI = (lambda_max - n)/(n - 1) measures
% departure from consistency; CR = CI/RI divides by
% Saaty's random index RI(4) = 0.90, the average CI of
% random reciprocal 4x4 matrices. CR <= 0.10 is Saaty's
% rule-of-thumb acceptance line. Four of the five
% matrices here pass comfortably (CR 0.005 to 0.060).
% The quality matrix does not: CR = 0.1135. It is kept
% in the instance deliberately, and treated honestly
% below rather than quietly repaired before printing:
% the most inconsistent judgment is located (the pair
% whose stated a(i,j) deviates most, in log ratio, from
% the implied w(i)/w(j)), that single judgment is
% revised to the nearest Saaty value of the implied
% ratio, and the whole synthesis is recomputed. The
% revision drops CR to 0.0382, keeps supplier 4 first,
% but swaps suppliers 1 and 3 and cuts the winning
% margin from 0.0291 to 0.0103, by almost two thirds -- so the inconsistency was
% not cosmetic, and the honest conclusion is that the
% quality judgments should be re-elicited, not that the
% arithmetic should be trusted as printed.
%
% Synthesis (distributive mode): score(i) =
% sum_c wc(c) * P(i,c), where P(i,c) is supplier i's
% local priority under criterion c. Scores sum to 1.
% Done with eigenvector priorities throughout and again
% with geometric-mean priorities throughout; the ranking
% is the same either way on this instance, and the
% largest score difference between the methods is
% printed.
%
% Sensitivity. For each criterion c in turn, its weight
% is moved to t while the other three keep their
% relative proportions (they are scaled by
% (1 - t)/(1 - wc(c))). Every score is then linear in t,
% so the exact t at which each challenger ties the
% current winner is solved in closed form; the nearest
% tie above wc(c) and the nearest below it are printed
% (threshold -1 and challenger 0 when no tie lies in
% [0,1] on that side). Headline: cost is the fragile
% direction -- if the cost weight rises from 0.2772 to
% 0.3653, cheap supplier 2 ties and then passes
% supplier 4. Quality would have to rise to 0.6141
% (supplier 3, the quality leader, takes over), delivery
% fall to 0.0466 (supplier 2 again), and no service
% weight in [0,1] dethrones supplier 4, who also leads
% on service.
%
% Rank reversal. Distributive AHP is known to be able
% to reverse the order of two alternatives when a third
% is added or removed, because local priorities are
% renormalised over the surviving set. Each supplier is
% removed in turn, the four alternative matrices are cut
% to the surviving 3x3 submatrices, priorities and
% scores recomputed. Removing supplier 3 -- the worst
% supplier, who should be irrelevant to the choice
% between 4 and 1 -- flips the winner from 4 to 1.
% That is printed, not hidden: it is the standard
% criticism of the distributive mode, visible in a
% four-supplier instance, and the reason the ideal mode
% (normalising by the best local priority instead of the
% sum) exists.
%
% Printed values, in order: number of criteria; number
% of alternatives; the criteria matrix row by row; the
% four alternative matrices (cost, quality, delivery,
% service) row by row. Then for each of the five
% matrices in the same order: eigenvector priorities;
% geometric-mean priorities; largest absolute difference
% between them; lambda_max; CI; CR. Then the local
% priority matrix P (alternatives x criteria, eigenvector)
% row by row; the same with geometric-mean priorities.
% Then eigenvector scores; geometric-mean scores; largest
% absolute score difference; ranking (alternative indices,
% best first) by eigenvector scores; ranking by
% geometric-mean scores; winning margin (first minus
% second) for each method. Then per criterion: current
% weight; nearest tie threshold above it (or -1);
% challenger attaining it (or 0); nearest tie threshold
% below it (or -1); its challenger (or 0). Then the most
% inconsistent quality judgment: i; j; stated a(i,j);
% implied w(i)/w(j); absolute log deviation. Then the
% revised quality matrix synthesis: revised a(3,4);
% revised quality priorities; lambda_max; CI; CR;
% revised scores; revised ranking; revised margin. Then
% per removed supplier r = 1..4: scores of the three
% survivors in alternative order; winning survivor.
% One number per line, %.10g.

nc = 4;
na = 4;
RI = 0.90;

% Criteria: cost, quality, delivery, service.
C = [1 1/2 2 3; 2 1 3 4; 1/2 1/3 1 2; 1/3 1/4 1/2 1];
% Suppliers under cost (cheaper is better: 2 cheapest).
A1 = [1 1/2 2 1/2; 2 1 5 3; 1/2 1/5 1 1/5; 2 1/3 5 1];
% Suppliers under quality (3 best; the inconsistent one).
A2 = [1 2 1/2 3; 1/2 1 1/3 1; 2 3 1 1; 1/3 1 1 1];
% Suppliers under delivery (4 fastest).
A3 = [1 1/2 2 1/3; 2 1 3 1/2; 1/2 1/3 1 1/7; 3 2 7 1];
% Suppliers under service (4 best).
A4 = [1 2 2 1/2; 1/2 1 2 1/3; 1/2 1/2 1 1/3; 2 3 3 1];

[wc, gc, lamc] = priorities(C);
[p1, g1, lam1] = priorities(A1);
[p2, g2, lam2] = priorities(A2);
[p3, g3, lam3] = priorities(A3);
[p4, g4, lam4] = priorities(A4);

P = [p1, p2, p3, p4];
Pg = [g1, g2, g3, g4];
scores = P * wc;
scoresg = Pg * gc;
[sorted_s, ranking] = sort(scores, 'descend');
[sorted_g, rankingg] = sort(scoresg, 'descend');

fprintf('%.10g\n', nc);
fprintf('%.10g\n', na);
print_matrix(C);
print_matrix(A1);
print_matrix(A2);
print_matrix(A3);
print_matrix(A4);
print_stats(wc, gc, lamc, RI);
print_stats(p1, g1, lam1, RI);
print_stats(p2, g2, lam2, RI);
print_stats(p3, g3, lam3, RI);
print_stats(p4, g4, lam4, RI);
print_matrix(P);
print_matrix(Pg);
for i = 1:na
    fprintf('%.10g\n', scores(i));
end
for i = 1:na
    fprintf('%.10g\n', scoresg(i));
end
fprintf('%.10g\n', max(abs(scores - scoresg)));
for i = 1:na
    fprintf('%.10g\n', ranking(i));
end
for i = 1:na
    fprintf('%.10g\n', rankingg(i));
end
fprintf('%.10g\n', sorted_s(1) - sorted_s(2));
fprintf('%.10g\n', sorted_g(1) - sorted_g(2));

% Sensitivity: move criterion c's weight to t, rescale
% the rest proportionally; scores linear in t, solve the
% tie with the winner in closed form per challenger.
top = ranking(1);
for c = 1:nc
    t_up = -1;
    ch_up = 0;
    t_down = -1;
    ch_down = 0;
    % score_i(t) = a_i * t + b_i with
    % b_i = (scores(i) - wc(c)*P(i,c)) / (1 - wc(c)),
    % a_i = P(i,c) - b_i.
    b_top = (scores(top) - wc(c) * P(top, c)) / (1 - wc(c));
    a_top = P(top, c) - b_top;
    for i = 1:na
        if i ~= top
            b_i = (scores(i) - wc(c) * P(i, c)) / (1 - wc(c));
            a_i = P(i, c) - b_i;
            t_tie = (b_i - b_top) / (a_top - a_i);
            if t_tie > wc(c) && t_tie <= 1
                if ch_up == 0 || t_tie < t_up
                    t_up = t_tie;
                    ch_up = i;
                end
            end
            if t_tie < wc(c) && t_tie >= 0
                if ch_down == 0 || t_tie > t_down
                    t_down = t_tie;
                    ch_down = i;
                end
            end
        end
    end
    fprintf('%.10g\n', wc(c));
    fprintf('%.10g\n', t_up);
    fprintf('%.10g\n', ch_up);
    fprintf('%.10g\n', t_down);
    fprintf('%.10g\n', ch_down);
end

% Most inconsistent judgment in the quality matrix:
% largest |log(a(i,j) * w(j) / w(i))| over i < j.
best_dev = -1;
best_i = 0;
best_j = 0;
for i = 1:na
    for j = i + 1:na
        dev = abs(log(A2(i, j) * p2(j) / p2(i)));
        if dev > best_dev
            best_dev = dev;
            best_i = i;
            best_j = j;
        end
    end
end
fprintf('%.10g\n', best_i);
fprintf('%.10g\n', best_j);
fprintf('%.10g\n', A2(best_i, best_j));
fprintf('%.10g\n', p2(best_i) / p2(best_j));
fprintf('%.10g\n', best_dev);

% Revise that one judgment to the nearest Saaty value of
% the implied ratio (here a(3,4): stated 1, implied
% 1.996, revised to 2) and redo the synthesis.
A2r = A2;
A2r(best_i, best_j) = 2;
A2r(best_j, best_i) = 1/2;
[p2r, g2r, lam2r] = priorities(A2r);
Pr = [p1, p2r, p3, p4];
scoresr = Pr * wc;
[sorted_r, rankingr] = sort(scoresr, 'descend');
fprintf('%.10g\n', A2r(best_i, best_j));
for i = 1:na
    fprintf('%.10g\n', p2r(i));
end
fprintf('%.10g\n', lam2r);
fprintf('%.10g\n', (lam2r - na) / (na - 1));
fprintf('%.10g\n', ((lam2r - na) / (na - 1)) / RI);
for i = 1:na
    fprintf('%.10g\n', scoresr(i));
end
for i = 1:na
    fprintf('%.10g\n', rankingr(i));
end
fprintf('%.10g\n', sorted_r(1) - sorted_r(2));

% Rank reversal: remove each supplier in turn, cut the
% alternative matrices to the survivors, recompute.
for r = 1:na
    idx = zeros(1, na - 1);
    k = 0;
    for i = 1:na
        if i ~= r
            k = k + 1;
            idx(k) = i;
        end
    end
    Prm = zeros(na - 1, nc);
    [q1, h1, l1] = priorities(submatrix(A1, idx));
    [q2, h2, l2] = priorities(submatrix(A2, idx));
    [q3, h3, l3] = priorities(submatrix(A3, idx));
    [q4, h4, l4] = priorities(submatrix(A4, idx));
    Prm = [q1, q2, q3, q4];
    s_rm = Prm * wc;
    [best_s, best_k] = max(s_rm);
    for i = 1:na - 1
        fprintf('%.10g\n', s_rm(i));
    end
    fprintf('%.10g\n', idx(best_k));
end

function [w, g, lam] = priorities(A)
    % Eigenvector (Perron) and geometric-mean priorities
    % of a positive reciprocal matrix, both normalised to
    % sum 1, with the Perron eigenvalue lambda_max.
    n = size(A, 1);
    [V, D] = eig(A);
    d = diag(D);
    [lam, ix] = max(real(d));
    v = abs(real(V(:, ix)));
    w = v / sum(v);
    g = prod(A, 2) .^ (1 / n);
    g = g / sum(g);
end

function B = submatrix(A, idx)
    % Principal submatrix on the index list idx, built
    % entry by entry.
    m = length(idx);
    B = zeros(m, m);
    for i = 1:m
        for j = 1:m
            B(i, j) = A(idx(i), idx(j));
        end
    end
end

function print_matrix(A)
    for i = 1:size(A, 1)
        for j = 1:size(A, 2)
            fprintf('%.10g\n', A(i, j));
        end
    end
end

function print_stats(w, g, lam, RI)
    n = length(w);
    ci = (lam - n) / (n - 1);
    for i = 1:n
        fprintf('%.10g\n', w(i));
    end
    for i = 1:n
        fprintf('%.10g\n', g(i));
    end
    fprintf('%.10g\n', max(abs(w - g)));
    fprintf('%.10g\n', lam);
    fprintf('%.10g\n', ci);
    fprintf('%.10g\n', ci / RI);
end
