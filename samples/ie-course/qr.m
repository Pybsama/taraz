% Continuous-review (Q, r) inventory with a shortage
% penalty: the Hadley-Whitin joint optimum against
% decoupled EOQ and service-level rules.
%
% The course set had deterministic EOQ with a reorder
% point (eoq.m), a single-period newsvendor, and a
% periodic-review (s, S) policy (ssinv.m), but no
% continuous-review (Q, r) workflow: no expected
% shortage per cycle, no distinction between cycle
% service (type 1) and fill rate (type 2), and no
% joint optimisation of order quantity and reorder
% point under a per-unit shortage penalty.
%
% Instance, constructed for this workflow (synthetic,
% not measured from a real warehouse): one item with
% mean demand D = 10000 units per year, fixed order
% cost K = 250 per order, holding cost h = 4 per unit
% per year, and shortage penalty p = 30 per unit
% short (backordered).  Demand during the lead time,
% X, is normal with mean mu = 600 and standard
% deviation sigma = 180, so the lead time itself is
% mu / D = 0.06 year (3.12 weeks at 52 weeks a year)
% and the lead-time demand coefficient of variation
% is sigma / mu = 0.3.  Inventory position is watched
% continuously; when it falls to r, Q units are
% ordered and arrive one lead time later.
%
% Model (Hadley and Whitin 1963; Silver, Pyke and
% Thomas, Inventory and Production Management in
% Supply Chains): with z = (r - mu) / sigma, the
% expected shortage per cycle is the normal loss
% function
%   n(r) = sigma * (phi(z) - z * (1 - Phi(z))),
% the cycle service level (type 1, probability of no
% stockout in a cycle) is Phi(z), and the fill rate
% (type 2, fraction of demand met from stock) is
% 1 - n(r) / Q.  Expected annual cost is
%   G(Q, r) = K*D/Q + h*(Q/2 + r - mu)
%             + p*(D/Q)*n(r),
% ordering plus holding on cycle stock Q/2 and safety
% stock r - mu plus penalty on the D/Q cycles a year.
% This is the standard approximation: average on-hand
% inventory is taken as Q/2 + r - mu, ignoring the
% small expected-backorder correction.
%
% First-order conditions for the joint optimum:
%   1 - Phi(z) = h*Q / (p*D),
%   Q = sqrt(2*D*(K + p*n(r)) / h).
% The shortage term acts like extra setup cost, so
% the optimal Q exceeds the EOQ.  The Hadley-Whitin
% iteration alternates the two conditions from
% Q = EOQ until |change in Q| < 1e-10.
%
% Policies, in the order printed (ids 1..7):
%   1. EOQ quantity, r = mu: no safety stock at all.
%   2. EOQ quantity, r for 95 percent cycle service.
%   3. EOQ quantity, r for 99 percent cycle service.
%   4. EOQ quantity, r for a 99.5 percent fill rate,
%      i.e. n(r) = 0.005*Q, found by bisection.
%   5. EOQ quantity, r optimised given that Q (the
%      first condition alone).
%   6. r for 95 percent cycle service, Q optimised
%      given that r (the second condition alone).
%   7. Joint Hadley-Whitin optimum.
% Policies 2 and 4 expose the type-1/type-2 trap:
% 95 percent cycle service is already a 99.66 percent
% fill rate here, while a 99.5 percent fill-rate
% target allows cycle service of only about 93
% percent and costs more than either.  A service rule
% also carries an implied penalty: at the EOQ, 95
% percent cycle service is optimal only if p were
% h*Q/(D*0.05), far below the true p = 30.
%
% Certificate block: iteration count and final step,
% both first-order residuals at the optimum, the
% optimal stockout probability per cycle, expected
% stockout cycles and units short per year, weeks of
% supply in average inventory, pipeline stock mu,
% maximum inventory position Q + r, and the best
% integer (Q, r) in a window around the optimum
% (qr_witness.py certifies it against a full integer
% grid).
%
% Sensitivity blocks, each re-solving the joint
% optimum: penalty p in [5 10 20 30 50 80 120];
% lead-time sigma in [60 120 180 270 360]; order cost
% K in [62.5 125 250 500 1000]; holding cost h in
% [1 2 4 8 16].  Then a cycle-service frontier:
% minimum cost subject to Phi(z) >= alpha for alpha
% in [0.80 0.90 0.95 0.98 0.99 0.995 0.999]; below
% the unconstrained service level the constraint does
% not bind and the joint optimum stands, above it r
% is pinned at the alpha quantile and Q is optimised
% given r.  Finally lead-time scaling: theta in
% [0.25 0.5 1 2] multiplies the lead time, so mu
% scales by theta and sigma by sqrt(theta) (demand
% independent over time); the block prices lead-time
% reduction.
%
% Printed values, in order, one per line, %.10g:
%   D; K; h; p; mu; sigma; sigma/mu; lead time in
%   years mu/D; lead time in weeks; EOQ; orders per
%   year at the EOQ; EOQ cycle length in weeks;
%   z for 95 percent; z for 99 percent; implied p of
%   the 95 percent rule at the EOQ; implied p of the
%   99 percent rule;
%   policy rows 1..7: id, Q, r, z, safety stock
%   r - mu, n(r), cycle service, fill rate, orders
%   per year, cycle length in weeks, average
%   inventory, ordering cost, holding cost, shortage
%   cost, total cost, gap over policy 7 absolute,
%   gap in percent;
%   certificate: Hadley-Whitin iterations, final
%   |change in Q|, residual of the r condition
%   h - p*D/Q*(1 - Phi(z)), residual of the Q
%   condition -K*D/Q^2 + h/2 - p*D*n(r)/Q^2, optimal
%   stockout probability per cycle, expected stockout
%   cycles per year, expected units short per year,
%   weeks of supply in average inventory, pipeline
%   stock, maximum inventory position, integer Q,
%   integer r, integer total cost, its gap absolute,
%   its gap in percent;
%   penalty rows: p, Q, r, z, safety stock, n(r),
%   cycle service, fill rate, total cost;
%   sigma rows: sigma, Q, r, z, safety stock, cycle
%   service, fill rate, total cost;
%   K rows: K, Q, r, orders per year, z, fill rate,
%   total cost;
%   h rows: h, Q, r, orders per year, z, fill rate,
%   total cost;
%   service-frontier rows: alpha, 1 if the constraint
%   binds else 0, Q, r, cycle service, fill rate,
%   total cost, gap over the unconstrained optimum in
%   percent;
%   lead-time rows: theta, mu, sigma, Q, r, safety
%   stock, cycle service, fill rate, total cost.

D = 10000;
K = 250;
h = 4;
p = 30;
mu = 600;
sigma = 180;

q_eoq = sqrt(2 * K * D / h);
z95 = norminv(0.95);
z99 = norminv(0.99);

fprintf('%.10g\n', D);
fprintf('%.10g\n', K);
fprintf('%.10g\n', h);
fprintf('%.10g\n', p);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', sigma);
fprintf('%.10g\n', sigma / mu);
fprintf('%.10g\n', mu / D);
fprintf('%.10g\n', 52 * mu / D);
fprintf('%.10g\n', q_eoq);
fprintf('%.10g\n', D / q_eoq);
fprintf('%.10g\n', 52 * q_eoq / D);
fprintf('%.10g\n', z95);
fprintf('%.10g\n', z99);
fprintf('%.10g\n', h * q_eoq / (D * 0.05));
fprintf('%.10g\n', h * q_eoq / (D * 0.01));

% Joint optimum first: policy gaps are measured
% against it.
[q_opt, r_opt, hw_iters, hw_dq] = ...
    solve_joint(D, K, h, p, mu, sigma);
[g_opt, oc, hc, sc, n_opt, z_opt, svc_opt, ...
    fill_opt, avg_opt] = eval_policy( ...
    q_opt, r_opt, D, K, h, p, mu, sigma);

q_pol = zeros(1, 7);
r_pol = zeros(1, 7);
q_pol(1) = q_eoq;
r_pol(1) = mu;
q_pol(2) = q_eoq;
r_pol(2) = mu + z95 * sigma;
q_pol(3) = q_eoq;
r_pol(3) = mu + z99 * sigma;
q_pol(4) = q_eoq;
r_pol(4) = r_for_fill(q_eoq, 0.995, mu, sigma);
q_pol(5) = q_eoq;
r_pol(5) = mu + sigma * norminv(1 - h * q_eoq / (p * D));
r_pol(6) = mu + z95 * sigma;
q_pol(6) = q_given_r(r_pol(6), D, K, h, p, mu, sigma);
q_pol(7) = q_opt;
r_pol(7) = r_opt;

for pid = 1:7
    Q = q_pol(pid);
    r = r_pol(pid);
    [g, ord_c, hold_c, short_c, nr, z, svc, fill, ...
        avg_inv] = eval_policy(Q, r, D, K, h, p, ...
        mu, sigma);
    fprintf('%.10g\n', pid);
    fprintf('%.10g\n', Q);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', r - mu);
    fprintf('%.10g\n', nr);
    fprintf('%.10g\n', svc);
    fprintf('%.10g\n', fill);
    fprintf('%.10g\n', D / Q);
    fprintf('%.10g\n', 52 * Q / D);
    fprintf('%.10g\n', avg_inv);
    fprintf('%.10g\n', ord_c);
    fprintf('%.10g\n', hold_c);
    fprintf('%.10g\n', short_c);
    fprintf('%.10g\n', g);
    fprintf('%.10g\n', g - g_opt);
    fprintf('%.10g\n', 100 * (g / g_opt - 1));
end

% Certificate block.
tail_opt = 1 - svc_opt;
res_r = h - p * D / q_opt * tail_opt;
res_q = -K * D / q_opt ^ 2 + h / 2 ...
    - p * D * n_opt / q_opt ^ 2;
fprintf('%.10g\n', hw_iters);
fprintf('%.10g\n', hw_dq);
fprintf('%.10g\n', res_r);
fprintf('%.10g\n', res_q);
fprintf('%.10g\n', tail_opt);
fprintf('%.10g\n', D / q_opt * tail_opt);
fprintf('%.10g\n', D / q_opt * n_opt);
fprintf('%.10g\n', avg_opt / (D / 52));
fprintf('%.10g\n', mu);
fprintf('%.10g\n', q_opt + r_opt);
best_g = -1;
best_q = 0;
best_r = 0;
for qi = (floor(q_opt) - 5):(ceil(q_opt) + 5)
    for ri = (floor(r_opt) - 5):(ceil(r_opt) + 5)
        [g, ord_c, hold_c, short_c, nr, z, svc, ...
            fill, avg_inv] = eval_policy(qi, ri, ...
            D, K, h, p, mu, sigma);
        if best_g < 0 || g < best_g
            best_g = g;
            best_q = qi;
            best_r = ri;
        end
    end
end
fprintf('%.10g\n', best_q);
fprintf('%.10g\n', best_r);
fprintf('%.10g\n', best_g);
fprintf('%.10g\n', best_g - g_opt);
fprintf('%.10g\n', 100 * (best_g / g_opt - 1));

% Penalty sensitivity.
p_vals = [5 10 20 30 50 80 120];
for i = 1:7
    pv = p_vals(i);
    [Q, r, it_i, dq_i] = solve_joint(D, K, h, pv, ...
        mu, sigma);
    [g, ord_c, hold_c, short_c, nr, z, svc, fill, ...
        avg_inv] = eval_policy(Q, r, D, K, h, pv, ...
        mu, sigma);
    fprintf('%.10g\n', pv);
    fprintf('%.10g\n', Q);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', r - mu);
    fprintf('%.10g\n', nr);
    fprintf('%.10g\n', svc);
    fprintf('%.10g\n', fill);
    fprintf('%.10g\n', g);
end

% Lead-time variability sensitivity.
sig_vals = [60 120 180 270 360];
for i = 1:5
    sv = sig_vals(i);
    [Q, r, it_i, dq_i] = solve_joint(D, K, h, p, ...
        mu, sv);
    [g, ord_c, hold_c, short_c, nr, z, svc, fill, ...
        avg_inv] = eval_policy(Q, r, D, K, h, p, ...
        mu, sv);
    fprintf('%.10g\n', sv);
    fprintf('%.10g\n', Q);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', r - mu);
    fprintf('%.10g\n', svc);
    fprintf('%.10g\n', fill);
    fprintf('%.10g\n', g);
end

% Order-cost sensitivity.
k_vals = [62.5 125 250 500 1000];
for i = 1:5
    kv = k_vals(i);
    [Q, r, it_i, dq_i] = solve_joint(D, kv, h, p, ...
        mu, sigma);
    [g, ord_c, hold_c, short_c, nr, z, svc, fill, ...
        avg_inv] = eval_policy(Q, r, D, kv, h, p, ...
        mu, sigma);
    fprintf('%.10g\n', kv);
    fprintf('%.10g\n', Q);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', D / Q);
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', fill);
    fprintf('%.10g\n', g);
end

% Holding-cost sensitivity.
h_vals = [1 2 4 8 16];
for i = 1:5
    hv = h_vals(i);
    [Q, r, it_i, dq_i] = solve_joint(D, K, hv, p, ...
        mu, sigma);
    [g, ord_c, hold_c, short_c, nr, z, svc, fill, ...
        avg_inv] = eval_policy(Q, r, D, K, hv, p, ...
        mu, sigma);
    fprintf('%.10g\n', hv);
    fprintf('%.10g\n', Q);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', D / Q);
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', fill);
    fprintf('%.10g\n', g);
end

% Cycle-service frontier: minimum cost subject to
% Phi(z) >= alpha.
alphas = [0.80 0.90 0.95 0.98 0.99 0.995 0.999];
for i = 1:7
    alpha = alphas(i);
    if alpha <= svc_opt
        binding = 0;
        Q = q_opt;
        r = r_opt;
    else
        binding = 1;
        r = mu + norminv(alpha) * sigma;
        Q = q_given_r(r, D, K, h, p, mu, sigma);
    end
    [g, ord_c, hold_c, short_c, nr, z, svc, fill, ...
        avg_inv] = eval_policy(Q, r, D, K, h, p, ...
        mu, sigma);
    fprintf('%.10g\n', alpha);
    fprintf('%.10g\n', binding);
    fprintf('%.10g\n', Q);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', svc);
    fprintf('%.10g\n', fill);
    fprintf('%.10g\n', g);
    fprintf('%.10g\n', 100 * (g / g_opt - 1));
end

% Lead-time scaling: mu by theta, sigma by
% sqrt(theta).
thetas = [0.25 0.5 1 2];
for i = 1:4
    theta = thetas(i);
    mu_t = theta * mu;
    sig_t = sqrt(theta) * sigma;
    [Q, r, it_i, dq_i] = solve_joint(D, K, h, p, ...
        mu_t, sig_t);
    [g, ord_c, hold_c, short_c, nr, z, svc, fill, ...
        avg_inv] = eval_policy(Q, r, D, K, h, p, ...
        mu_t, sig_t);
    fprintf('%.10g\n', theta);
    fprintf('%.10g\n', mu_t);
    fprintf('%.10g\n', sig_t);
    fprintf('%.10g\n', Q);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', r - mu_t);
    fprintf('%.10g\n', svc);
    fprintf('%.10g\n', fill);
    fprintf('%.10g\n', g);
end

function [nr, z, svc] = shortage(r, mu, sigma)
    % Expected shortage per cycle n(r) by the normal
    % loss function, with z and cycle service Phi(z).
    z = (r - mu) / sigma;
    svc = normcdf(z);
    nr = sigma * (normpdf(z) - z * (1 - svc));
end

function [g, ord_c, hold_c, short_c, nr, z, svc, ...
        fill, avg_inv] = eval_policy(Q, r, D, K, h, ...
        p, mu, sigma)
    % Annual cost and service record of one (Q, r).
    [nr, z, svc] = shortage(r, mu, sigma);
    avg_inv = Q / 2 + r - mu;
    ord_c = K * D / Q;
    hold_c = h * avg_inv;
    short_c = p * D / Q * nr;
    g = ord_c + hold_c + short_c;
    fill = 1 - nr / Q;
end

function Q = q_given_r(r, D, K, h, p, mu, sigma)
    % Optimal Q for a fixed r: second condition.
    [nr, z, svc] = shortage(r, mu, sigma);
    Q = sqrt(2 * D * (K + p * nr) / h);
end

function [Q, r, iters, dq] = solve_joint(D, K, h, p, ...
        mu, sigma)
    % Hadley-Whitin iteration from Q = EOQ: alternate
    % 1 - Phi(z) = h*Q/(p*D) with
    % Q = sqrt(2*D*(K + p*n(r))/h) until the Q step
    % is below 1e-10; r is then recomputed from the
    % final Q so the r condition holds exactly.
    Q = sqrt(2 * K * D / h);
    iters = 0;
    dq = 1;
    while dq >= 1e-10 && iters < 100
        z = norminv(1 - h * Q / (p * D));
        r = mu + z * sigma;
        q_new = q_given_r(r, D, K, h, p, mu, sigma);
        dq = abs(q_new - Q);
        Q = q_new;
        iters = iters + 1;
    end
    z = norminv(1 - h * Q / (p * D));
    r = mu + z * sigma;
end

function r = r_for_fill(Q, beta, mu, sigma)
    % Reorder point whose fill rate is beta at this
    % Q: n(r) = (1 - beta)*Q by bisection, n being
    % strictly decreasing in r.
    target = (1 - beta) * Q;
    lo = mu - 6 * sigma;
    hi = mu + 10 * sigma;
    for i = 1:80
        mid = (lo + hi) / 2;
        [nr, z, svc] = shortage(mid, mu, sigma);
        if nr > target
            lo = mid;
        else
            hi = mid;
        end
    end
    r = (lo + hi) / 2;
end
