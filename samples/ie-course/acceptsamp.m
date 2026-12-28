% Acceptance sampling: single-sampling plan design by the
% operating characteristic (OC) curve, with rectifying
% inspection economics.
%
% A lot of N = 2000 units is accepted when a random sample
% of n units contains at most c defectives.  With process
% fraction defective p the acceptance probability is the
% binomial tail Pa(p) = P(X <= c), X ~ Bin(n, p).  The plan
% must protect both sides:
%   producer: Pa(p1) >= 1 - alpha at the acceptable quality
%             level p1 = 0.01, alpha = 0.05;
%   consumer: Pa(p2) <= beta at the lot tolerance percent
%             defective p2 = 0.06, beta = 0.10.
% The first design is the smallest-n plan meeting both
% risks.  Because c is an integer the achieved producer
% risk lands well below alpha: discreteness is not free.
%
% Under rectifying inspection a rejected lot is screened
% 100% and defectives are replaced, so at fraction
% defective p the average outgoing quality and the average
% total inspection are
%   AOQ(p) = p * Pa(p) * (N - n) / N,
%   ATI(p) = n + (1 - Pa(p)) * (N - n).
% AOQL is the maximum of AOQ over p, found here on a grid
% of step 0.0001.
%
% Two approximations are priced against the exact binomial:
% the Poisson approximation Pa(p) ~ P(Pois(n p) <= c), which
% here wrongly reports the consumer risk above beta, and
% the exact finite-lot hypergeometric probability with
% D = p N defectives in the lot, which is stricter than the
% binomial at p2 because sampling without replacement from
% a finite lot carries more information.
%
% Finally the minimum-n plan is compared with the cheapest
% feasible plan when the process actually runs at
% p0 = 0.02, inspection costs ci = 2 per unit inspected
% and each defective shipped costs cd = 50, so the expected
% cost per lot is ci * ATI(p0) + cd * N * AOQ(p0).  The
% search covers every feasible (n, c) with n <= 500 and
% c <= 40.  The cheapest plan samples almost twice as much
% with a much larger acceptance number: it accepts far more
% often at p0, so it almost never pays for 100% screening.
%
% Sensitivity: the minimum-n design is re-solved for
% p2 in {0.04, 0.05, 0.06, 0.08, 0.10} at fixed alpha, and
% for alpha in {0.01, 0.025, 0.05, 0.10} at fixed p2.
%
% Note: Taraz has no binomcdf, so the binomial tail is
% evaluated by the pmf recurrence
%   P(X = k+1) = P(X = k) * (n - k) / (k + 1) * p / (1 - p)
% starting from P(X = 0) = (1 - p)^n; the Poisson tail and
% the hypergeometric tail use their own recurrences.
%
% Printed values, in order: p1, alpha, p2, beta, N, p0,
% ci, cd; the minimum-n plan n, c, Pa(p1), achieved
% producer risk 1 - Pa(p1), Pa(p2), producer slack
% Pa(p1) - (1 - alpha), consumer slack beta - Pa(p2);
% the neighbours (n, c-1), (n, c+1), (n-1, c), each with
% Pa(p1) and Pa(p2); the OC table at
% p = 0, 0.005, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08,
% 0.10, each row p, Pa(p), AOQ(p), ATI(p); the AOQL grid
% maximiser p_star and AOQL; the Poisson Pa at p1 and p2
% and its signed errors against the binomial; the
% hypergeometric Pa at p1 and p2; the number of feasible
% (n, c) pairs in the cost search rectangle; the cheapest
% plan n, c, Pa(p0), ATI(p0), AOQ(p0), cost per lot; the
% minimum-n plan Pa(p0), ATI(p0), AOQ(p0), cost per lot;
% the saving of the cheapest plan and the saving in
% percent; the p2 sensitivity rows (p2, n, c, Pa(p1),
% Pa(p2)); the alpha sensitivity rows (alpha, n, c,
% Pa(p1), Pa(p2)).
p1 = 0.01;
alpha = 0.05;
p2 = 0.06;
beta = 0.10;
N = 2000;
p0 = 0.02;
ci = 2;
cd = 50;

fprintf('%.10g\n', p1);
fprintf('%.10g\n', alpha);
fprintf('%.10g\n', p2);
fprintf('%.10g\n', beta);
fprintf('%.10g\n', N);
fprintf('%.10g\n', p0);
fprintf('%.10g\n', ci);
fprintf('%.10g\n', cd);

[n, c] = design(p1, alpha, p2, beta);
pa1 = binocdf(c, n, p1);
pa2 = binocdf(c, n, p2);
fprintf('%.10g\n', n);
fprintf('%.10g\n', c);
fprintf('%.10g\n', pa1);
fprintf('%.10g\n', 1 - pa1);
fprintf('%.10g\n', pa2);
fprintf('%.10g\n', pa1 - (1 - alpha));
fprintf('%.10g\n', beta - pa2);

% Neighbours: one step in c either way, one step down in n.
fprintf('%.10g\n', binocdf(c - 1, n, p1));
fprintf('%.10g\n', binocdf(c - 1, n, p2));
fprintf('%.10g\n', binocdf(c + 1, n, p1));
fprintf('%.10g\n', binocdf(c + 1, n, p2));
fprintf('%.10g\n', binocdf(c, n - 1, p1));
fprintf('%.10g\n', binocdf(c, n - 1, p2));

% OC / AOQ / ATI table under rectifying inspection.
pgrid = [0 0.005 0.01 0.02 0.03 0.04 0.05 0.06 0.08 0.10];
for i = 1:length(pgrid)
    p = pgrid(i);
    pa = binocdf(c, n, p);
    fprintf('%.10g\n', p);
    fprintf('%.10g\n', pa);
    fprintf('%.10g\n', p * pa * (N - n) / N);
    fprintf('%.10g\n', n + (1 - pa) * (N - n));
end

% AOQL on a 0.0001 grid.
p_star = 0;
aoql = 0;
for j = 0:2000
    p = j * 0.0001;
    aoq = p * binocdf(c, n, p) * (N - n) / N;
    if aoq > aoql
        aoql = aoq;
        p_star = p;
    end
end
fprintf('%.10g\n', p_star);
fprintf('%.10g\n', aoql);

% Poisson approximation against the exact binomial.
pois1 = poiscdf(c, n * p1);
pois2 = poiscdf(c, n * p2);
fprintf('%.10g\n', pois1);
fprintf('%.10g\n', pois2);
fprintf('%.10g\n', pois1 - pa1);
fprintf('%.10g\n', pois2 - pa2);

% Exact finite-lot (hypergeometric) acceptance probability.
fprintf('%.10g\n', hypercdf(c, N, round(p1 * N), n));
fprintf('%.10g\n', hypercdf(c, N, round(p2 * N), n));

% Cheapest feasible plan at the running quality p0.
feas = 0;
best_cost = Inf;
best_n = 0;
best_c = 0;
for nn = 1:500
    for cc = 0:40
        if binocdf(cc, nn, p1) >= 1 - alpha ...
                && binocdf(cc, nn, p2) <= beta
            feas = feas + 1;
            pa = binocdf(cc, nn, p0);
            ati = nn + (1 - pa) * (N - nn);
            aoq = p0 * pa * (N - nn) / N;
            cost = ci * ati + cd * N * aoq;
            if cost < best_cost
                best_cost = cost;
                best_n = nn;
                best_c = cc;
            end
        end
    end
end
fprintf('%.10g\n', feas);
bpa = binocdf(best_c, best_n, p0);
bati = best_n + (1 - bpa) * (N - best_n);
baoq = p0 * bpa * (N - best_n) / N;
fprintf('%.10g\n', best_n);
fprintf('%.10g\n', best_c);
fprintf('%.10g\n', bpa);
fprintf('%.10g\n', bati);
fprintf('%.10g\n', baoq);
fprintf('%.10g\n', best_cost);

mpa = binocdf(c, n, p0);
mati = n + (1 - mpa) * (N - n);
maoq = p0 * mpa * (N - n) / N;
mcost = ci * mati + cd * N * maoq;
fprintf('%.10g\n', mpa);
fprintf('%.10g\n', mati);
fprintf('%.10g\n', maoq);
fprintf('%.10g\n', mcost);
fprintf('%.10g\n', mcost - best_cost);
fprintf('%.10g\n', 100 * (mcost - best_cost) / mcost);

% Sensitivity: consumer quality p2 at fixed alpha.
p2s = [0.04 0.05 0.06 0.08 0.10];
for i = 1:length(p2s)
    [sn, sc] = design(p1, alpha, p2s(i), beta);
    fprintf('%.10g\n', p2s(i));
    fprintf('%.10g\n', sn);
    fprintf('%.10g\n', sc);
    fprintf('%.10g\n', binocdf(sc, sn, p1));
    fprintf('%.10g\n', binocdf(sc, sn, p2s(i)));
end

% Sensitivity: producer risk alpha at fixed p2.
alphas = [0.01 0.025 0.05 0.10];
for i = 1:length(alphas)
    [sn, sc] = design(p1, alphas(i), p2, beta);
    fprintf('%.10g\n', alphas(i));
    fprintf('%.10g\n', sn);
    fprintf('%.10g\n', sc);
    fprintf('%.10g\n', binocdf(sc, sn, p1));
    fprintf('%.10g\n', binocdf(sc, sn, p2));
end

function pa = binocdf(c, n, p)
    % P(X <= c), X ~ Bin(n, p), by pmf recurrence.
    if p == 0
        pa = 1;
        return;
    end
    term = (1 - p)^n;
    pa = term;
    for k = 0:(c - 1)
        term = term * (n - k) / (k + 1) * p / (1 - p);
        pa = pa + term;
    end
end

function pa = poiscdf(c, lam)
    % P(X <= c), X ~ Pois(lam), by pmf recurrence.
    term = exp(-lam);
    pa = term;
    for k = 0:(c - 1)
        term = term * lam / (k + 1);
        pa = pa + term;
    end
end

function pa = hypercdf(c, N, D, n)
    % P(X <= c) for X defectives in n draws without
    % replacement from a lot of N with D defectives.
    % P(X = 0) is the product over draws of the clean-draw
    % probabilities; later terms use the ratio
    % P(X = k+1)/P(X = k) =
    %   ((D - k)(n - k)) / ((k + 1)(N - D - n + k + 1)).
    term = 1;
    for j = 0:(n - 1)
        term = term * (N - D - j) / (N - j);
    end
    pa = term;
    for k = 0:(c - 1)
        term = term * ((D - k) * (n - k)) ...
             / ((k + 1) * (N - D - n + k + 1));
        pa = pa + term;
    end
end

function [n, c] = design(p1, alpha, p2, beta)
    % Smallest n for which some c meets both risks.  For a
    % fixed n, Pa(p1) and Pa(p2) both increase in c, so the
    % only candidate is the smallest c with
    % Pa(p1) >= 1 - alpha; if that c already breaks the
    % consumer bound, no larger c can repair it.
    n = 1;
    while 1
        c = 0;
        while binocdf(c, n, p1) < 1 - alpha
            c = c + 1;
        end
        if binocdf(c, n, p2) <= beta
            return;
        end
        n = n + 1;
    end
end
