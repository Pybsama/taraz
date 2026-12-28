% Periodic-review (R,s,S) inventory with normal demand and
% a positive lead time: order-up-to design, review-period
% and service-level sweeps, cost-optimal safety factor, a
% fill-rate-target design, and the (R,s,S) skip-order
% variant. lotsize.m already covers dynamic lot-sizing
% heuristics (Silver-Meal, least unit cost, part-period
% balancing) against Wagner-Whitin, and ssinv.m is the
% exact (s,S) optimum for Poisson demand with zero lead
% time reviewed every period; neither designs a periodic
% review with R > 1, normal demand and lead time L > 0,
% which is this workflow.
%
% System. Weekly demand is Normal(mu, sigma^2), independent
% across weeks (constructed exercise data). Stock is
% reviewed every R weeks; an order placed at a review
% arrives L weeks later. Unmet demand is backordered.
% Costs: K per order, h per unit of ending inventory per
% week, p per unit short. Because the next chance to order
% is R weeks away and delivery then takes L more, an order
% must protect the protection interval P = R + L weeks,
% whose demand is Normal(mu*P, sigma^2*P). The (R,S)
% order-up-to level for cycle service alpha (probability
% of no stockout in a cycle) is
%   S = mu*P + z*sigma*sqrt(P),  z = norminv(alpha),
% with safety stock ss = z*sigma*sqrt(P). Expected units
% short per cycle use the standard normal loss function
%   ESC = sigma*sqrt(P) * (phi(z) - z*(1 - Phi(z))),
% fill rate = 1 - ESC/(mu*R), orders per year = 52/R,
% average order quantity = mu*R, and average ending
% inventory (holding is charged on it) is approximated by
%   ss + mu*(R-1)/2
% (safety stock plus the cycle stock still on hand at a
% week end, averaged over the R weeks of a cycle; the
% witness validates this against Monte Carlo simulation).
% Annual cost = K*52/R + h*52*avg_inv + p*ESC*52/R.
%
% Sections:
%   1. Base design R = 2, L = 3, alpha = 0.95, full detail.
%   2. Review sweep R = 1,2,3,4,6 at alpha = 0.95: a
%      longer R orders less often but carries more cycle
%      and safety stock and protects a longer interval.
%   3. Service sweep alpha = 0.90,0.95,0.98,0.99 at R = 2.
%   4. Cost-optimal z per R (grid z = -0.5:0.001:4,
%      minimising the annual cost above; K does not depend
%      on z, so this trades holding against shortage), the
%      best R overall, and its saving over the base design.
%   5. Fill-rate-target design at R = 2: z solved by
%      bisection so fill rate = 0.995 exactly, against the
%      alpha = 0.95 design (cycle service and fill rate are
%      different promises; the same z does not give both).
%   6. (R,s,S) variant at R = 2: order up to the base S
%      only if the inventory position at a review is at or
%      below s = S - delta, delta = 0,25,50,75,100,125.
%      Approximation, labelled as such: the position at a
%      review is S minus the demand since the last order,
%      so an order is placed with probability about
%      q = P(demand over R weeks >= delta), the mean order
%      cycle stretches to C = R/q weeks, the effective
%      protection interval becomes L + C, and ESC, fill
%      rate, average ending inventory
%      S - mu*L - mu*(C+1)/2 and cost follow with C in
%      place of R. delta = 0 is the (R,S) base. Skipping
%      reviews saves setups but stretches protection, so
%      the approximation is only trusted for small delta;
%      the witness checks it by simulation.
%   7. Sensitivities of the base design, each redesigned
%      at alpha = 0.95: sigma x1.5, L = 5, K x2, p x2.
%
% Printed values, in order, one per line: mu; sigma; L;
% base R; K; h; p; alpha; P; mu*P; sigma*sqrt(P); z; S;
% safety stock; ESC; fill rate; average ending inventory;
% orders per year; average order quantity; ordering,
% holding and shortage cost per year; total annual cost.
% Then the review sweep, per R: R; P; S; safety stock;
% ESC; fill rate; average ending inventory; total cost.
% Then the service sweep, per alpha: alpha; z; S; ESC;
% fill rate; total cost. Then per R the cost-optimal row:
% R; z_opt; alpha_opt; S; total cost; then best R, its
% total cost, and saving over base in percent. Then the
% fill-target row: target; z; S; ESC; fill rate; total
% cost; premium over the alpha = 0.95 design in percent.
% Then per delta: delta; s; q; orders per year; effective
% protection L + C; z_eff; ESC; fill rate; average ending
% inventory; total cost. Then per sensitivity: id; S;
% safety stock; ESC; fill rate; total cost. Finally three
% closing identities: S - mu*P - ss; fill + ESC/(mu*R) - 1;
% total - ordering - holding - shortage (base design).

mu = 100;
sigma = 25;
L = 3;
R_base = 2;
K = 250;
h = 0.30;
p = 25;
alpha = 0.95;

base = design(R_base, alpha, mu, sigma, L, K, h, p);
% base = [P muP sigP z S ss ESC fill avg_inv orders
%         avg_qty ord_cost hold_cost short_cost total]
fprintf('%.10g\n', mu);
fprintf('%.10g\n', sigma);
fprintf('%.10g\n', L);
fprintf('%.10g\n', R_base);
fprintf('%.10g\n', K);
fprintf('%.10g\n', h);
fprintf('%.10g\n', p);
fprintf('%.10g\n', alpha);
print_vec(base);

Rs = [1 2 3 4 6];
for i = 1:length(Rs)
    d = design(Rs(i), alpha, mu, sigma, L, K, h, p);
    fprintf('%.10g\n', Rs(i));
    fprintf('%.10g\n', d(1));    % P
    fprintf('%.10g\n', d(5));    % S
    fprintf('%.10g\n', d(6));    % safety stock
    fprintf('%.10g\n', d(7));    % ESC
    fprintf('%.10g\n', d(8));    % fill rate
    fprintf('%.10g\n', d(9));    % average ending inventory
    fprintf('%.10g\n', d(15));   % total cost
end

alphas = [0.90 0.95 0.98 0.99];
for i = 1:length(alphas)
    d = design(R_base, alphas(i), mu, sigma, L, K, h, p);
    fprintf('%.10g\n', alphas(i));
    fprintf('%.10g\n', d(4));    % z
    fprintf('%.10g\n', d(5));    % S
    fprintf('%.10g\n', d(7));    % ESC
    fprintf('%.10g\n', d(8));    % fill rate
    fprintf('%.10g\n', d(15));   % total cost
end

best_R = Rs(1);
best_cost = Inf;
for i = 1:length(Rs)
    R = Rs(i);
    z_opt = -0.5;
    c_opt = Inf;
    for zi = -500:4000
        z = zi / 1000;
        c = cost_at_z(R, z, mu, sigma, L, K, h, p);
        if c < c_opt
            c_opt = c;
            z_opt = z;
        end
    end
    P = R + L;
    S_opt = mu * P + z_opt * sigma * sqrt(P);
    fprintf('%.10g\n', R);
    fprintf('%.10g\n', z_opt);
    fprintf('%.10g\n', normcdf(z_opt));
    fprintf('%.10g\n', S_opt);
    fprintf('%.10g\n', c_opt);
    if c_opt < best_cost
        best_cost = c_opt;
        best_R = R;
    end
end
fprintf('%.10g\n', best_R);
fprintf('%.10g\n', best_cost);
fprintf('%.10g\n', 100 * (1 - best_cost / base(15)));

% Fill-rate target: bisect z so ESC(z) = (1-target)*mu*R.
target = 0.995;
P = R_base + L;
sigP = sigma * sqrt(P);
esc_goal = (1 - target) * mu * R_base;
lo = -2;
hi = 6;
for it = 1:100
    mid = (lo + hi) / 2;
    if sigP * loss(mid) > esc_goal
        lo = mid;
    else
        hi = mid;
    end
end
z_fill = (lo + hi) / 2;
esc_fill = sigP * loss(z_fill);
S_fill = mu * P + z_fill * sigP;
avg_fill = z_fill * sigP + mu * (R_base - 1) / 2;
cost_fill = K * 52 / R_base + h * 52 * avg_fill ...
    + p * esc_fill * 52 / R_base;
fprintf('%.10g\n', target);
fprintf('%.10g\n', z_fill);
fprintf('%.10g\n', S_fill);
fprintf('%.10g\n', esc_fill);
fprintf('%.10g\n', 1 - esc_fill / (mu * R_base));
fprintf('%.10g\n', cost_fill);
fprintf('%.10g\n', 100 * (cost_fill / base(15) - 1));

% (R,s,S) skip-order variant around the base S.
S_base = base(5);
deltas = [0 25 50 75 100 125];
for i = 1:length(deltas)
    delta = deltas(i);
    s = S_base - delta;
    q = 1 - normcdf((delta - mu * R_base) ...
        / (sigma * sqrt(R_base)));
    C = R_base / q;
    P_eff = L + C;
    sig_eff = sigma * sqrt(P_eff);
    z_eff = (S_base - mu * P_eff) / sig_eff;
    esc = sig_eff * loss(z_eff);
    fill = 1 - esc / (mu * C);
    avg_inv = S_base - mu * L - mu * (C + 1) / 2;
    total = K * 52 / C + h * 52 * avg_inv ...
        + p * esc * 52 / C;
    fprintf('%.10g\n', delta);
    fprintf('%.10g\n', s);
    fprintf('%.10g\n', q);
    fprintf('%.10g\n', 52 / C);
    fprintf('%.10g\n', P_eff);
    fprintf('%.10g\n', z_eff);
    fprintf('%.10g\n', esc);
    fprintf('%.10g\n', fill);
    fprintf('%.10g\n', avg_inv);
    fprintf('%.10g\n', total);
end

% Sensitivities: sigma x1.5, L = 5, K x2, p x2.
sens = zeros(4, 6);
d = design(R_base, alpha, mu, 1.5 * sigma, L, K, h, p);
sens(1, :) = [1 d(5) d(6) d(7) d(8) d(15)];
d = design(R_base, alpha, mu, sigma, 5, K, h, p);
sens(2, :) = [2 d(5) d(6) d(7) d(8) d(15)];
d = design(R_base, alpha, mu, sigma, L, 2 * K, h, p);
sens(3, :) = [3 d(5) d(6) d(7) d(8) d(15)];
d = design(R_base, alpha, mu, sigma, L, K, h, 2 * p);
sens(4, :) = [4 d(5) d(6) d(7) d(8) d(15)];
for i = 1:4
    print_vec(sens(i, :));
end

fprintf('%.10g\n', base(5) - base(2) - base(6));
fprintf('%.10g\n', base(8) + base(7) / (mu * R_base) - 1);
fprintf('%.10g\n', base(15) - base(12) - base(13) ...
    - base(14));

function g = loss(z)
    % Standard normal loss function E[max(Z - z, 0)].
    g = exp(-z^2 / 2) / sqrt(2 * pi) ...
        - z * (1 - normcdf(z));
end

function row = design(R, alpha, mu, sigma, L, K, h, p)
    P = R + L;
    muP = mu * P;
    sigP = sigma * sqrt(P);
    z = norminv(alpha);
    S = muP + z * sigP;
    ss = z * sigP;
    esc = sigP * loss(z);
    fill = 1 - esc / (mu * R);
    avg_inv = ss + mu * (R - 1) / 2;
    orders = 52 / R;
    ord_cost = K * orders;
    hold_cost = h * 52 * avg_inv;
    short_cost = p * esc * orders;
    total = ord_cost + hold_cost + short_cost;
    row = [P muP sigP z S ss esc fill avg_inv orders ...
        mu * R ord_cost hold_cost short_cost total];
end

function c = cost_at_z(R, z, mu, sigma, L, K, h, p)
    P = R + L;
    sigP = sigma * sqrt(P);
    esc = sigP * loss(z);
    avg_inv = z * sigP + mu * (R - 1) / 2;
    c = K * 52 / R + h * 52 * avg_inv + p * esc * 52 / R;
end

function print_vec(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
