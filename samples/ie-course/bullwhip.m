% Bullwhip effect in a serial supply chain: how much does
% order variance grow as it travels upstream, and what
% stops it?
%
% Four echelons in series (1 retailer, 2 wholesaler,
% 3 distributor, 4 factory). End demand is iid normal,
%     D_t ~ N(mu, sigma^2),  mu = 100, sigma = 20,
% T = 200000 periods, rng seed 20261225, statistics over
% periods warmup+1..T with warmup = 1000 (the filter
% memory is K*p = 40 periods, so the warmup is 25 times
% the memory and initialisation cannot reach the sample).
% Every echelon runs the same order-up-to policy with a
% moving-average forecast over the last p = 10 periods of
% the demand IT sees (the retailer sees D_t, echelon k
% sees the orders of echelon k-1; no information sharing):
%     forecast_t = (1/p) sum_{i=0}^{p-1} d_{t-i},
%     S_t = L * forecast_t + ss,
%     q_t = d_t + S_t - S_{t-1},
% where L = 4 is the number of forecast periods of demand
% the order-up-to level covers (lead time plus review,
% in the notation of Chen, Drezner, Ryan and Simchi-Levi
% 2000) and ss = z*sigma*sqrt(L), z = 1.65, is a constant
% safety stock. The constant ss cancels in q_t: safety
% stock sets the level, the forecast revision sets the
% variance. Substituting the forecast,
%     q_t = d_t + (L/p) (d_t - d_{t-p})
%         = (1+a) d_t - a d_{t-p},        a = L/p = 0.4.
% The script computes echelon 1 both ways -- explicit
% forecast, order-up-to level and inventory-position
% order, and the reduced form above -- and prints the
% largest absolute difference, so the reduction is
% certified on the simulated path, not just asserted.
% Pre-sample demand and orders are taken at the mean mu.
%
% Analytic benchmark (Chen, Drezner, Ryan and Simchi-Levi,
% "Quantifying the bullwhip effect in a simple supply
% chain", Management Science 46(3), 2000): for iid demand,
% order-up-to replenishment and a p-period moving-average
% forecast, the order variance at one echelon obeys
%     Var(q)/Var(D) >= 1 + 2L/p + 2L^2/p^2,
% and under the timing above the bound is attained
% exactly, because q_t = (1+a) D_t - a D_{t-p} with
% D_t, D_{t-p} independent gives
%     Var(q)/Var(D) = (1+a)^2 + a^2 = 1 + 2a + 2a^2.
% Here that is 1 + 0.8 + 0.32 = 2.12: the retailer alone
% more than doubles the variance it passes upstream.
%
% Upstream echelons do NOT inherit the iid formula,
% because the orders they see are autocorrelated. The
% exact ratio is still available in closed form: q at
% echelon k is the linear filter ((1+a) - a B^p)^k
% applied to iid demand, so with filter coefficients
% c_0..c_k (computed in the script by repeated
% convolution, and printed only through their sum of
% squares),
%     Var(q_k)/Var(D) = sum_j c_j^2.
% The naive compounding guess, the product of the
% single-echelon Chen ratios, (1+2a+2a^2)^k, UNDERSTATES
% the exact ratio from echelon 2 on (at k = 4 by a factor
% of about 1.87): each echelon's forecast revision is
% correlated with the next echelon's, so the revisions
% reinforce instead of averaging out. The script prints
% exact, product and their ratio per echelon. Mean orders
% stay at mu at every echelon -- the bullwhip is pure
% variance, no bias -- and the fraction of negative
% orders (returns, in this linear model) grows upstream
% as the order standard deviation approaches and passes
% the mean.
%
% Sensitivity: single-echelon simulated and analytic
% ratios on the grid L in {1,2,4,8}, p in {5,10,20,40},
% all on the same demand path (common random numbers).
% The ratio rises with L and falls with p, through the
% single combination a = L/p: doubling the lead-time
% coverage and halving the forecast window do the same
% damage, and a long forecast window is a cheap damper.
%
% Correlated demand: one AR(1) run, rho = 0.5, same mu,
% sigma, L, p (innovations scaled by sqrt(1-rho^2) so
% Var(D) = sigma^2 still). The exact single-echelon
% ratio for AR(1) demand under the same policy is
%     1 + 2a + 2a^2 - 2a(1+a) rho^p,
% since Cov(D_t, D_{t-p}) = rho^p sigma^2; at p = 10 the
% correction is tiny (rho^10 ~ 0.001) and the iid formula
% is nearly exact. Analytic values for rho in
% {-0.9,-0.5,0,0.5,0.9} are printed too; p even makes
% the ratio symmetric in the sign of rho.
%
% Remedy, information sharing: if every echelon forecasts
% from true end demand instead of from incoming orders,
% every echelon places the retailer's order stream and
% the ratio stays at the single-echelon 2.12 all the way
% up, instead of the exact echelon-4 ratio. The script
% prints the shared simulated ratio, its exact value,
% the reduction factor exact_4/2.12 and the percentage
% variance reduction at the factory.
%
% Printed values, in order: mu; sigma; T; warmup; seed;
% K; L; p; a; z; ss. Demand mean, variance, sd over the
% sample. Largest |explicit - reduced| echelon-1 order
% difference; mean forecast; mean order-up-to level.
% Then per echelon k = 1..4: k; mean orders; variance;
% sd; simulated ratio Var(q_k)/Var(D); incremental ratio
% Var(q_k)/Var(q_{k-1}) (against demand for k = 1);
% exact filter ratio; Chen single-echelon ratio; product
% of Chen ratios to k; exact/product; fraction of
% negative orders; minimum order; maximum order. Then
% per grid point (L outer, p inner): L; p; a; analytic
% ratio; simulated ratio. Then the AR(1) run: rho; mean;
% variance; simulated ratio; analytic ratio. Then per
% rho in the analytic grid: rho; analytic ratio. Then
% information sharing: simulated shared ratio; exact
% shared ratio; reduction factor at echelon 4; percent
% variance reduction. One number per line, %.10g.

mu = 100;
sigma = 20;
T = 200000;
warmup = 1000;
seed = 20261225;
K = 4;
L = 4;
p = 10;
a = L / p;
z = 1.65;
ss = z * sigma * sqrt(L);

fprintf('%.10g\n', mu);
fprintf('%.10g\n', sigma);
fprintf('%.10g\n', T);
fprintf('%.10g\n', warmup);
fprintf('%.10g\n', seed);
fprintf('%.10g\n', K);
fprintf('%.10g\n', L);
fprintf('%.10g\n', p);
fprintf('%.10g\n', a);
fprintf('%.10g\n', z);
fprintf('%.10g\n', ss);

rng(seed);
D = mu + sigma * randn(1, T);
idx = warmup + 1:T;
Ds = D(idx);
varD = var(Ds);
fprintf('%.10g\n', mean(Ds));
fprintf('%.10g\n', varD);
fprintf('%.10g\n', std(Ds));

% Echelon 1 explicitly: moving-average forecast over the
% last p demands (pre-sample demand at mu), order-up-to
% level, order = demand + change in level.
Dpad = [mu * ones(1, p), D];
cs = [0, cumsum(Dpad)];
fc = (cs(p + 2:p + T + 1) - cs(2:T + 1)) / p;
S = L * fc + ss;
q_explicit = D + S - [L * mu + ss, S(1:T - 1)];
q1 = D + a * (D - [mu * ones(1, p), D(1:T - p)]);
fprintf('%.10g\n', max(abs(q_explicit - q1)));
fprintf('%.10g\n', mean(fc(idx)));
fprintf('%.10g\n', mean(S(idx)));

% The chain. Each echelon applies the reduced form to
% the orders it receives; exact ratios from the filter
% coefficients of ((1+a) - a B^p)^k.
chen = 1 + 2 * a + 2 * a^2;
prev = D;
prev_var = varD;
coeff = 1;
exact4 = 0;
for k = 1:K
    q = prev + a * (prev - [mu * ones(1, p), prev(1:T - p)]);
    qs = q(idx);
    varq = var(qs);
    newc = zeros(1, k + 1);
    newc(1:k) = newc(1:k) + (1 + a) * coeff;
    newc(2:k + 1) = newc(2:k + 1) - a * coeff;
    coeff = newc;
    exact = sum(coeff.^2);
    if k == K
        exact4 = exact;
    end
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', mean(qs));
    fprintf('%.10g\n', varq);
    fprintf('%.10g\n', std(qs));
    fprintf('%.10g\n', varq / varD);
    fprintf('%.10g\n', varq / prev_var);
    fprintf('%.10g\n', exact);
    fprintf('%.10g\n', chen);
    fprintf('%.10g\n', chen^k);
    fprintf('%.10g\n', exact / chen^k);
    fprintf('%.10g\n', sum(qs < 0) / length(qs));
    fprintf('%.10g\n', min(qs));
    fprintf('%.10g\n', max(qs));
    prev = q;
    prev_var = varq;
end

% Sensitivity grid, single echelon, common demand path.
L_grid = [1 2 4 8];
p_grid = [5 10 20 40];
for li = 1:length(L_grid)
    for pi = 1:length(p_grid)
        Lg = L_grid(li);
        pg = p_grid(pi);
        ag = Lg / pg;
        qg = D + ag * (D - [mu * ones(1, pg), D(1:T - pg)]);
        fprintf('%.10g\n', Lg);
        fprintf('%.10g\n', pg);
        fprintf('%.10g\n', ag);
        fprintf('%.10g\n', 1 + 2 * ag + 2 * ag^2);
        fprintf('%.10g\n', var(qg(idx)) / varD);
    end
end

% AR(1) demand, rho = 0.5, same policy; innovations
% scaled so the demand variance stays sigma^2.
rho = 0.5;
e = randn(1, T);
x = filter(1, [1, -rho], sqrt(1 - rho^2) * e);
Dar = mu + sigma * x;
qar = Dar + a * (Dar - [mu * ones(1, p), Dar(1:T - p)]);
fprintf('%.10g\n', rho);
fprintf('%.10g\n', mean(Dar(idx)));
fprintf('%.10g\n', var(Dar(idx)));
fprintf('%.10g\n', var(qar(idx)) / var(Dar(idx)));
fprintf('%.10g\n', 1 + 2 * a + 2 * a^2 - 2 * a * (1 + a) * rho^p);

rho_grid = [-0.9 -0.5 0 0.5 0.9];
for ri = 1:length(rho_grid)
    rg = rho_grid(ri);
    fprintf('%.10g\n', rg);
    fprintf('%.10g\n', 1 + 2 * a + 2 * a^2 ...
        - 2 * a * (1 + a) * rg^p);
end

% Information sharing: every echelon forecasts from end
% demand, so every echelon orders the retailer's stream.
fprintf('%.10g\n', var(q1(idx)) / varD);
fprintf('%.10g\n', chen);
fprintf('%.10g\n', exact4 / chen);
fprintf('%.10g\n', 100 * (1 - chen / exact4));
