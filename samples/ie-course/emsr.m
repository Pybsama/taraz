% Airline revenue management on one leg, four fare
% classes: EMSR-b protection levels and nested booking
% limits, EMSR-a and first-come-first-served for
% comparison, and the exact dynamic-programming optimum
% that both heuristics are measured against.
%
% This is the small companion to emsrb.m (six classes,
% capacity 200, step 308), which left one honest limit
% open: the multi-class optimum was not solved there.
% Four classes and capacity 120 make the exact optimum
% computable, so here the heuristics carry a measured
% optimality gap instead of an assumed one.
%
% Model. Fares f(1) > f(2) > f(3) > f(4); demand of
% class k is normal with mean mu(k) and standard
% deviation sigma(k), independent across classes.
% Booking order is the classic one: the cheapest class
% books first, the dearest last. The decision is the
% protection level y(j): seats withheld from classes
% j+1..4 for classes 1..j. Virtual nesting turns
% protections into booking limits b(k) = cap - y(k-1)
% (y(0) = 0): sales of class k and everything below it
% may never eat into the y(k-1) protected seats.
%
% EMSR-b (Belobaba). Classes 1..j are aggregated into
% one virtual class: mean mu_bar = sum mu(1..j),
% sigma_bar = sqrt(sum sigma(1..j).^2) (independence),
% demand-weighted fare f_bar = sum(mu.*f)/mu_bar.
% Littlewood's condition between the virtual class and
% class j+1,
%   P(D_bar > y(j)) = f(j+1) / f_bar,
%   y(j) = norminv(1 - f(j+1)/f_bar, mu_bar, sigma_bar),
% says: protect the marginal seat while its expected
% revenue in the virtual class beats selling it now.
% EMSR-a applies Littlewood pairwise and sums,
%   y_a(j) = sum_{i<=j} norminv(1 - f(j+1)/f(i),
%                               mu(i), sigma(i)),
% which double counts: each term protects as if the
% other dear classes did not exist. At j = 1 the two
% versions coincide with Littlewood exactly.
% Protections are rounded up to whole seats, clamped
% to [0, cap] and forced nondecreasing.
%
% Exact expected revenue. The distribution of the
% remaining seats R on the grid 0..cap is propagated
% class by class from class 4 up to class 1. Demand is
% discretised to whole seats: P(D = d) =
% Phi((d+0.5-mu)/sigma) - Phi((d-0.5-mu)/sigma), mass
% below 0.5 at d = 0, tail above cap-0.5 at d = cap.
% Class k accepts min(D, max(0, R - y(k-1))) seats.
% No simulation anywhere in this file.
%
% Exact optimum by dynamic programming. Let G_j(r) be
% the best expected revenue obtainable from classes
% 1..j when r seats remain and class j is about to
% book (it books before classes 1..j-1). G_0(r) = 0 and
%   G_j(r) = E_D[ max_{x<=min(D,r)}
%                 f(j)*x + G_{j-1}(r-x) ].
% G_{j-1} is concave in r (the witness checks its
% marginals are nonincreasing), so the optimal policy
% is a protection level: withhold every seat whose
% marginal value in G_{j-1} exceeds f(j),
%   y*(j-1) = #{s : G_{j-1}(s) - G_{j-1}(s-1) > f(j)},
% and class j accepts min(D, max(0, r - y*(j-1))).
% The DP therefore returns both the optimal nested
% protections and the optimal expected revenue
% G_4(cap) on the same discretised demand. The witness
% confirms optimality a second way, by exhaustively
% evaluating every monotone protection triple, and a
% third way by seeded Monte Carlo of the booking
% process.
%
% Instance (stated assumptions of the exercise, not
% measurements of a real flight). Fares 1000, 700, 450,
% 250; mean demands 20, 30, 40, 55 (total 145 against
% cap 120, so the leg is oversubscribed in expectation
% and protection decides); sigmas 7, 10, 13, 17. The
% cheapest class alone expects 55 requests but its
% booking limit is near 24: more than half its expected
% demand is refused to keep seats for fares up to four
% times higher.
%
% Sensitivity. (a) Capacity in [100 110 120 130 140],
% demand fixed: EMSR protections do not depend on cap
% except through the clamp, so extra capacity flows
% straight into the booking limits. (b) Fare mix: the
% cheapest fare f(4) in [150 200 250 300 350] with the
% other fares fixed; only y(3) moves (y(1), y(2) do not
% involve f(4)), and the table shows the protection,
% the class-4 booking limit, EMSR-b revenue and load,
% no-protection revenue, and the protection gain in
% percent. A dearer discount fare is worth protecting
% against less, so the gain shrinks as f(4) rises.
%
% Printed values, in order: K; cap; fares f(1..K);
% means mu(1..K); sigmas sigma(1..K); total mean
% demand; total demand sigma sqrt(sum sigma.^2). Then
% for j = 1..K-1: aggregated mean; aggregated sigma;
% weighted fare f_bar; fare ratio f(j+1)/f_bar;
% critical probability 1 - ratio; EMSR-b protection
% (real); EMSR-b protection (whole seats); EMSR-a
% protection (real); EMSR-a protection (whole seats).
% Then EMSR-b booking limits b(1..K). Then the EMSR-b
% outcome: expected accepted per class; expected
% revenue per class; total expected revenue; expected
% load; load factor percent; expected empty seats.
% Then EMSR-a total revenue and load; FCFS total
% revenue and load; EMSR-b gain over FCFS in money and
% percent; EMSR-b minus EMSR-a revenue. Then the DP
% optimum: optimal protections y*(1..K-1); optimal
% booking limits; DP value G_K(cap); expected accepted
% per class under y*; its total revenue and load (the
% revenue must equal the DP value); EMSR-b shortfall
% to optimal in money and percent of optimal; EMSR-a
% shortfall in money and percent. Then per capacity:
% capacity; class-K booking limit; EMSR-b revenue;
% load; load factor percent. Then per cheapest fare:
% f(4); EMSR-b protections y(1..K-1) real; y(K-1) in
% whole seats; class-K booking limit; EMSR-b revenue;
% load; FCFS revenue; protection gain percent.
% One number per line, %.10g.

f = [1000 700 450 250];
mu = [20 30 40 55];
sigma = [7 10 13 17];
cap = 120;
K = length(f);

[yb, ya, agg_mu, agg_sigma, f_bar] = protections(f, mu, sigma);
yb_int = integerize(yb, cap);
ya_int = integerize(ya, cap);
booking = booking_limits(yb_int, cap);

[acc_b, rev_b, load_b] = expected_outcome(f, mu, sigma, cap, yb_int);
[acc_a, rev_a, load_a] = expected_outcome(f, mu, sigma, cap, ya_int);
[acc_0, rev_0, load_0] = expected_outcome(f, mu, sigma, cap, ...
                                         zeros(1, K - 1));

[ystar, dp_value] = dp_optimum(f, mu, sigma, cap);
booking_opt = booking_limits(ystar, cap);
[acc_opt, rev_opt, load_opt] = expected_outcome(f, mu, sigma, ...
                                                cap, ystar);

fprintf('%.10g\n', K);
fprintf('%.10g\n', cap);
for k = 1:K
    fprintf('%.10g\n', f(k));
end
for k = 1:K
    fprintf('%.10g\n', mu(k));
end
for k = 1:K
    fprintf('%.10g\n', sigma(k));
end
fprintf('%.10g\n', sum(mu));
fprintf('%.10g\n', sqrt(sum(sigma .^ 2)));
for j = 1:K - 1
    fprintf('%.10g\n', agg_mu(j));
    fprintf('%.10g\n', agg_sigma(j));
    fprintf('%.10g\n', f_bar(j));
    fprintf('%.10g\n', f(j + 1) / f_bar(j));
    fprintf('%.10g\n', 1 - f(j + 1) / f_bar(j));
    fprintf('%.10g\n', yb(j));
    fprintf('%.10g\n', yb_int(j));
    fprintf('%.10g\n', ya(j));
    fprintf('%.10g\n', ya_int(j));
end
for k = 1:K
    fprintf('%.10g\n', booking(k));
end
for k = 1:K
    fprintf('%.10g\n', acc_b(k));
end
for k = 1:K
    fprintf('%.10g\n', f(k) * acc_b(k));
end
fprintf('%.10g\n', rev_b);
fprintf('%.10g\n', load_b);
fprintf('%.10g\n', 100 * load_b / cap);
fprintf('%.10g\n', cap - load_b);
fprintf('%.10g\n', rev_a);
fprintf('%.10g\n', load_a);
fprintf('%.10g\n', rev_0);
fprintf('%.10g\n', load_0);
fprintf('%.10g\n', rev_b - rev_0);
fprintf('%.10g\n', 100 * (rev_b / rev_0 - 1));
fprintf('%.10g\n', rev_b - rev_a);

for j = 1:K - 1
    fprintf('%.10g\n', ystar(j));
end
for k = 1:K
    fprintf('%.10g\n', booking_opt(k));
end
fprintf('%.10g\n', dp_value);
for k = 1:K
    fprintf('%.10g\n', acc_opt(k));
end
fprintf('%.10g\n', rev_opt);
fprintf('%.10g\n', load_opt);
fprintf('%.10g\n', dp_value - rev_b);
fprintf('%.10g\n', 100 * (dp_value - rev_b) / dp_value);
fprintf('%.10g\n', dp_value - rev_a);
fprintf('%.10g\n', 100 * (dp_value - rev_a) / dp_value);

caps = [100 110 120 130 140];
for c = 1:length(caps)
    cap_c = caps(c);
    y_int_c = integerize(yb, cap_c);
    [acc_c, rev_c, load_c] = expected_outcome(f, mu, sigma, ...
                                              cap_c, y_int_c);
    fprintf('%.10g\n', cap_c);
    fprintf('%.10g\n', cap_c - y_int_c(K - 1));
    fprintf('%.10g\n', rev_c);
    fprintf('%.10g\n', load_c);
    fprintf('%.10g\n', 100 * load_c / cap_c);
end

f4s = [150 200 250 300 350];
for s = 1:length(f4s)
    f_s = f;
    f_s(K) = f4s(s);
    [yb_s, ya_s, am_s, as_s, fb_s] = protections(f_s, mu, sigma);
    y_int_s = integerize(yb_s, cap);
    [acc_s, rev_s, load_s] = expected_outcome(f_s, mu, sigma, ...
                                              cap, y_int_s);
    [acc_0s, rev_0s, load_0s] = expected_outcome(f_s, mu, sigma, ...
                                                 cap, zeros(1, K - 1));
    fprintf('%.10g\n', f4s(s));
    for j = 1:K - 1
        fprintf('%.10g\n', yb_s(j));
    end
    fprintf('%.10g\n', y_int_s(K - 1));
    fprintf('%.10g\n', cap - y_int_s(K - 1));
    fprintf('%.10g\n', rev_s);
    fprintf('%.10g\n', load_s);
    fprintf('%.10g\n', rev_0s);
    fprintf('%.10g\n', 100 * (rev_s / rev_0s - 1));
end

function [yb, ya, agg_mu, agg_sigma, f_bar] = protections(f, mu, sigma)
    % EMSR-b and EMSR-a real-valued protection levels
    % y(j), j = 1..K-1, with the EMSR-b aggregation
    % quantities. No clamping here; integerize does that.
    K = length(f);
    yb = zeros(1, K - 1);
    ya = zeros(1, K - 1);
    agg_mu = zeros(1, K - 1);
    agg_sigma = zeros(1, K - 1);
    f_bar = zeros(1, K - 1);
    for j = 1:K - 1
        agg_mu(j) = sum(mu(1:j));
        agg_sigma(j) = sqrt(sum(sigma(1:j) .^ 2));
        f_bar(j) = sum(mu(1:j) .* f(1:j)) / agg_mu(j);
        yb(j) = norminv(1 - f(j + 1) / f_bar(j), ...
                        agg_mu(j), agg_sigma(j));
        total_a = 0;
        for i = 1:j
            total_a = total_a + norminv(1 - f(j + 1) / f(i), ...
                                        mu(i), sigma(i));
        end
        ya(j) = total_a;
    end
end

function y_int = integerize(y, cap)
    % Whole seats: round up, clamp to [0, cap], force
    % nondecreasing so the booking limits nest.
    y_int = zeros(1, length(y));
    running = 0;
    for j = 1:length(y)
        v = ceil(y(j));
        if v < 0
            v = 0;
        end
        if v > cap
            v = cap;
        end
        if v < running
            v = running;
        end
        running = v;
        y_int(j) = v;
    end
end

function b = booking_limits(y_int, cap)
    % Virtual nesting: b(k) = cap - y(k-1), y(0) = 0.
    K = length(y_int) + 1;
    b = zeros(1, K);
    b(1) = cap;
    for k = 2:K
        b(k) = cap - y_int(k - 1);
    end
end

function pmf = demand_pmf(mu_k, sigma_k, cap)
    % Normal demand discretised to whole seats 0..cap:
    % mass below 0.5 at 0, tail above cap - 0.5 at cap.
    d = 0:cap;
    pmf = normcdf(d + 0.5, mu_k, sigma_k) ...
        - normcdf(d - 0.5, mu_k, sigma_k);
    pmf(1) = normcdf(0.5, mu_k, sigma_k);
    pmf(cap + 1) = 1 - normcdf(cap - 0.5, mu_k, sigma_k);
end

function [acc, rev, load] = expected_outcome(f, mu, sigma, cap, y_int)
    % Exact propagation of the remaining-seats
    % distribution on the grid 0..cap under low-to-high
    % booking. p(r + 1) = P(remaining = r). Class k
    % accepts min(D, max(0, R - floor)) where floor is
    % y_int(k - 1), the seats protected for higher
    % classes (0 for class 1).
    K = length(f);
    p = zeros(1, cap + 1);
    p(cap + 1) = 1;
    acc = zeros(1, K);
    d = 0:cap;
    for k = K:-1:1
        if k == 1
            floor_y = 0;
        else
            floor_y = y_int(k - 1);
        end
        pmf = demand_pmf(mu(k), sigma(k), cap);
        % Expected accepted: E[min(D, A)] with
        % A = max(0, R - floor_y), summed over D through
        % E[min(d, A)] = sum_{t=1..d} P(A >= t) and
        % P(A >= t) = P(R >= floor_y + t).
        if floor_y < cap
            q = p(floor_y + 2:cap + 1);
            surv = cumsum(q(end:-1:1));
            surv = surv(end:-1:1);
            cum_surv = cumsum(surv);
            total_acc = 0;
            for dd = 1:cap
                m = dd;
                if m > cap - floor_y
                    m = cap - floor_y;
                end
                total_acc = total_acc + pmf(dd + 1) * cum_surv(m);
            end
            acc(k) = total_acc;
        end
        % Transition: R' = R when R <= floor_y, else
        % R' = max(floor_y, R - D).
        pn = zeros(1, cap + 1);
        if floor_y >= 1
            pn(1:floor_y) = p(1:floor_y);
        end
        pn(floor_y + 1) = p(floor_y + 1);
        for dd = 0:cap
            if dd >= 1 && floor_y < cap
                hi = floor_y + dd;
                if hi > cap
                    hi = cap;
                end
                pn(floor_y + 1) = pn(floor_y + 1) ...
                    + pmf(dd + 1) * sum(p(floor_y + 2:hi + 1));
            end
            if floor_y + 2 <= cap - dd + 1
                pn(floor_y + 2:cap - dd + 1) ...
                    = pn(floor_y + 2:cap - dd + 1) ...
                    + pmf(dd + 1) * p(floor_y + dd + 2:cap + 1);
            end
        end
        p = pn;
    end
    rev = sum(f .* acc);
    load = cap - sum(d .* p);
end

function [ystar, dp_value] = dp_optimum(f, mu, sigma, cap)
    % Exact optimum on the discretised demand by dynamic
    % programming over remaining seats. G(r + 1) is the
    % best expected revenue from the classes processed
    % so far (1..j-1) with r seats remaining; class j
    % books before them, so its protection ystar(j - 1)
    % withholds every seat whose marginal value in G
    % exceeds f(j). G starts at zero (no classes).
    K = length(f);
    G = zeros(1, cap + 1);
    ystar = zeros(1, K - 1);
    for j = 1:K
        if j == 1
            floor_y = 0;
        else
            marginal = G(2:cap + 1) - G(1:cap);
            floor_y = sum(marginal > f(j));
            ystar(j - 1) = floor_y;
        end
        pmf = demand_pmf(mu(j), sigma(j), cap);
        Gn = zeros(1, cap + 1);
        for r = 0:cap
            room = r - floor_y;
            if room < 0
                room = 0;
            end
            total = 0;
            for dd = 0:cap
                take = dd;
                if take > room
                    take = room;
                end
                total = total + pmf(dd + 1) ...
                    * (f(j) * take + G(r - take + 1));
            end
            Gn(r + 1) = total;
        end
        G = Gn;
    end
    dp_value = G(cap + 1);
end
