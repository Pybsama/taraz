% Airline revenue management: EMSR-b seat protection
% (Belobaba) with virtual nesting, against EMSR-a and
% against no protection at all (first come first served).
% One flight leg, capacity cap seats, K fare classes
% ordered from the highest fare f(1) down to f(K).
% Demand for class k is normal with mean mu(k) and
% standard deviation sigma(k), independent across
% classes. Low-fare demand books first and high-fare
% demand last (the classic booking order assumption);
% the decision is how many seats to protect for the
% higher classes against each lower class.
%
% Littlewood's rule (two classes). Protect y seats for
% class 1 against class 2 while the expected marginal
% revenue of the y-th protected seat beats selling it
% now at f(2): protect while f(1) * P(D(1) > y) > f(2),
% so the optimal protection solves
%   P(D(1) > y) = f(2) / f(1),
%   y = norminv(1 - f(2) / f(1), mu(1), sigma(1)).
%
% EMSR-b (expected marginal seat revenue, version b).
% For each j = 1..K-1 the classes 1..j are aggregated
% into one virtual class: mean mu_bar = sum mu(1..j),
% standard deviation sigma_bar = sqrt(sum sigma(1..j)^2)
% (independence), and demand-weighted fare
% f_bar = sum(mu(i) * f(i)) / mu_bar. Littlewood's
% condition is then applied between the virtual class
% and class j+1:
%   P(D_bar > y(j)) = f(j+1) / f_bar,
%   y(j) = norminv(1 - f(j+1) / f_bar, mu_bar, sigma_bar).
% y(j) is the protection level for classes 1..j against
% all lower classes. Virtual nesting turns protections
% into booking limits: class k may sell at most
%   b(k) = cap - y(k-1)        (y(0) = 0, so b(1) = cap)
% seats in total with all classes below it, i.e. its
% sales may never eat into the y(k-1) seats protected
% for the classes above it. Protections are rounded up
% to whole seats, clamped to [0, cap] and forced
% nondecreasing in j, so booking limits nest:
% b(1) >= b(2) >= ... >= b(K).
%
% EMSR-a, for comparison, applies Littlewood pairwise:
%   y_a(j) = sum over i = 1..j of
%     norminv(1 - f(j+1) / f(i), mu(i), sigma(i)).
% It double counts in a known way: each pairwise term
% protects against class j+1 as if the other higher
% classes did not exist. For j = 1 the two versions
% coincide with Littlewood exactly. Neither version
% dominates the other protection by protection on
% every instance; the witness checks the ordering on
% this one instead of assuming it.
%
% Expected revenue. Under the booking limits and the
% low-to-high booking order, the distribution of the
% remaining seats R is propagated exactly on the seat
% grid R = 0..cap. Class demand is discretised to whole
% seats: P(D = d) = Phi((d + 0.5 - mu) / sigma) -
% Phi((d - 0.5 - mu) / sigma) for 1 <= d < cap, the
% mass below 0.5 sits at d = 0 and the tail above
% cap - 0.5 at d = cap. Classes book from K down to 1;
% class k accepts min(D(k), max(0, R - y(k-1))) seats,
% so it can never take the protected floor y(k-1).
% The same propagation gives expected accepted seats
% per class, expected revenue, expected load and
% expected empty seats, for EMSR-b, for EMSR-a and for
% no protection (all y = 0, first come first served).
%
% Sensitivity. (a) Capacity cap in [170 185 200 215 230]
% with demand fixed: EMSR protections do not depend on
% cap except through the clamp, so extra capacity flows
% straight into the booking limits. (b) Demand scale in
% [0.8 0.9 1 1.1 1.2] multiplying every mu and sigma
% (coefficient of variation preserved) at cap = 200:
% protections, the lowest booking limit and expected
% revenue are recomputed at each scale. At scale 1.2 the
% raw y(5) exceeds cap and the clamp binds, shutting
% class K out entirely.
%
% Instance. Six classes, fares 1200 down to 180, mean
% demands summing to 222 against cap = 200, so the leg
% is oversubscribed in expectation and protection has
% something to decide. The lowest class alone has mean
% demand 65 but a booking limit near 32: half its
% expected demand is refused to keep seats for fares
% two to seven times higher.
%
% Printed values, in order: K; cap; fares f(1..K);
% means mu(1..K); standard deviations sigma(1..K);
% total mean demand; total demand standard deviation
% sqrt(sum sigma^2). Then for j = 1..K-1: aggregated
% mean mu_bar; aggregated sigma_bar; weighted fare
% f_bar; fare ratio f(j+1) / f_bar; critical
% probability 1 - ratio; EMSR-b protection y(j) (real);
% y(j) in whole seats; EMSR-a protection y_a(j) (real);
% y_a(j) in whole seats. Then booking limits b(1..K)
% under EMSR-b. Then the EMSR-b outcome: expected
% accepted seats per class; expected revenue per class;
% total expected revenue; expected load; load factor
% percent 100 * load / cap; expected empty seats.
% Then EMSR-a total expected revenue and expected load;
% first-come-first-served total expected revenue and
% expected load; EMSR-b gain over no protection, in
% money and in percent; EMSR-b minus EMSR-a expected
% revenue. Then per capacity in the capacity list:
% capacity; booking limit of class K; expected revenue;
% expected load; load factor percent. Then per demand
% scale: scale; EMSR-b protections y(1..K-1) (real,
% before clamping); booking limit of class K; expected
% revenue; expected load.
% One number per line, %.10g.

f = [1200 900 650 450 300 180];
mu = [15 22 30 40 50 65];
sigma = [5 7 9 11 13 16];
cap = 200;
K = length(f);

[yb, ya, agg_mu, agg_sigma, f_bar] = protections(f, mu, sigma);
yb_int = integerize(yb, cap);
ya_int = integerize(ya, cap);
booking = zeros(1, K);
booking(1) = cap;
for k = 2:K
    booking(k) = cap - yb_int(k - 1);
end

[acc_b, rev_b, load_b] = expected_outcome(f, mu, sigma, cap, yb_int);
[acc_a, rev_a, load_a] = expected_outcome(f, mu, sigma, cap, ya_int);
[acc_0, rev_0, load_0] = expected_outcome(f, mu, sigma, cap, ...
                                         zeros(1, K - 1));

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

caps = [170 185 200 215 230];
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

scales = [0.8 0.9 1 1.1 1.2];
for s = 1:length(scales)
    scale = scales(s);
    mu_s = scale * mu;
    sigma_s = scale * sigma;
    [yb_s, ya_s, am_s, as_s, fb_s] = protections(f, mu_s, sigma_s);
    y_int_s = integerize(yb_s, cap);
    [acc_s, rev_s, load_s] = expected_outcome(f, mu_s, sigma_s, ...
                                              cap, y_int_s);
    fprintf('%.10g\n', scale);
    for j = 1:K - 1
        fprintf('%.10g\n', yb_s(j));
    end
    fprintf('%.10g\n', cap - y_int_s(K - 1));
    fprintf('%.10g\n', rev_s);
    fprintf('%.10g\n', load_s);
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
        pmf = normcdf(d + 0.5, mu(k), sigma(k)) ...
            - normcdf(d - 0.5, mu(k), sigma(k));
        pmf(1) = normcdf(0.5, mu(k), sigma(k));
        pmf(cap + 1) = 1 - normcdf(cap - 0.5, mu(k), sigma(k));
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
