% Compound-Poisson lead-time demand and exact
% safety stock: where the normal approximation
% breaks.
%
% qr.m sets the reorder point from a normal
% lead-time demand.  That is the textbook (Q,r)
% shortcut, and it is wrong in a specific,
% measurable way when demand arrives as a few
% lumpy orders: the true lead-time demand is
% compound Poisson, skewed, with an atom at
% zero, and no normal curve with the same mean
% and variance reproduces its upper tail.  This
% workflow is the exact-distribution counterpart
% of qr.m.
%
% Model.  During one lead time the number of
% customer orders is Poisson(lam); each order
% size X is geometric on {1,2,...} with
% P(X=k) = (1-p)^(k-1) p, mean 1/p.  Lead-time
% demand D = X_1 + ... + X_N (D = 0 if N = 0).
% Moments (compound-Poisson identities):
%   E[D]   = lam E[X],
%   Var(D) = lam E[X^2],
%   third central moment = lam E[X^3],
% so skewness = lam E[X^3] / Var(D)^(3/2).
% The exact pmf g(n) = P(D=n) is computed by
% the Panjer recursion for compound Poisson
% (Panjer 1981; standard in actuarial loss
% models and in Silver, Pyke and Thomas,
% Inventory and Production Management in Supply
% Chains, ch. on lumpy demand):
%   g(0) = exp(-lam (1 - f(0))),
%   g(n) = (lam/n) sum_{k=1..n} k f(k) g(n-k),
% f the order-size pmf.  Truncation N below
% leaves tail mass under 1e-9 (printed).
%
% Instance, constructed for this workflow
% (synthetic, not measured): lam = 2 orders per
% lead time, p = 0.1 so mean order size 10,
% lead time 2 weeks, order quantity Q = 50.
% E[D] = 20, sd(D) = 19.49, CV = 0.97,
% skewness 1.46, P(D=0) = exp(-2) = 0.135.
% Annual demand = 20 * 52/2 = 520.
%
% Policies compared.  Cycle service level
% (CSL): exact reorder point r = smallest r
% with P(D<=r) >= alpha, against the normal
% r = ceil(mu + z_alpha sd); achieved CSL is
% read off the exact CDF at both.  Fill rate:
% exact r = smallest r with expected shortage
% per cycle ESC(r) = E[(D-r)^+] <= (1-beta) Q,
% against the normal r from inverting the
% standard normal loss function
%   ESC_normal(r) = sd * L(z),  z = (r-mu)/sd,
%   L(z) = phi(z) - z (1 - Phi(z)),
% by bisection; achieved fill rate
% 1 - ESC_exact(r)/Q at both.  Cost block:
% annual cost approximation
%   C(r) = h (r - mu + Q/2) + (D_ann/Q) b ESC(r)
% with h = 3 per unit-year, b = 15 per unit
% short; exact r minimised by search, marginal
% threshold P(D>r) = h Q / (D_ann b) printed.
% Sweeps: lam in [0.5 1 2 4 8 16 32] at fixed
% geometric size (mean 10), and order-size
% distributions of mean 10 with CV 0, 0.5,
% sqrt(0.9) (geometric) and 2.7 at lam = 2;
% each row exact vs normal 95% reorder point
% and the CSL the normal point actually
% delivers.  The lambda sweep also prints the
% first-order Edgeworth prediction of that
% delivered CSL,
%   alpha - phi(z) skewness (z^2-1)/6,
% z = z_0.95, which names the mechanism: the
% shortfall is skewness, decaying only like
% 1/sqrt(lam).
%
% Blocks printed, in order, one value per line,
% %.10g:
%   header: lam, p, mean size, var size, CV
%     size, mu, var D, sd D, CV D, skewness D,
%     Q, lead weeks, annual demand, h, b;
%   distribution: P(D=0), median, P(D<=mu),
%     P(D>60), P(D>100), pmf mass captured,
%     truncation N;
%   CSL block, alpha in [0.90 0.95 0.99]:
%     alpha, r exact, CSL exact, CDF(r exact-1),
%     safety stock exact, r normal continuous,
%     r normal (ceil), CSL at r normal, safety
%     stock normal, r exact - r normal,
%     ESC(r exact), ESC(r normal), normal-loss
%     ESC prediction at r normal;
%   fill block, beta in [0.95 0.98 0.99]: beta,
%     allowed ESC (1-beta)Q, r exact, ESC exact,
%     fill exact, z normal, r normal continuous,
%     r normal (ceil), true ESC at r normal,
%     true fill at r normal, normal-loss ESC
%     prediction at r normal, r exact - r normal;
%   shortage table, r in [20 40 53 58 66 84]:
%     r, ESC exact, normal-loss prediction,
%     ratio exact/predicted;
%   cost: cycles per year, C(r95 exact),
%     C(r95 normal), penalty, penalty percent,
%     r optimal exact, C(r optimal), CSL there,
%     fill there, ESC there, P(D>r optimal),
%     marginal threshold hQ/(D_ann b);
%   lambda sweep, lam in [0.5 1 2 4 8 16 32]:
%     lam, mu, CV D, skewness, r95 exact,
%     r95 normal, difference, CSL at r95 normal,
%     shortfall in percentage points, Edgeworth
%     predicted CSL;
%   size-CV sweep, four size laws of mean 10:
%     CV size, sd D, skewness D, r95 exact,
%     r95 normal, difference, CSL at r95 normal.

lam = 2;
p_size = 0.1;
Q = 50;
lead_wk = 2;
h = 3;
b = 15;
N = 400;

mean_x = 1 / p_size;
var_x = (1 - p_size) / p_size^2;
ex2 = var_x + mean_x^2;
ex3 = (6 - 6 * p_size + p_size^2) / p_size^3;
mu = lam * mean_x;
var_d = lam * ex2;
sd_d = sqrt(var_d);
skew_d = lam * ex3 / var_d^1.5;
d_ann = mu * 52 / lead_wk;

fprintf('%.10g\n', lam);
fprintf('%.10g\n', p_size);
fprintf('%.10g\n', mean_x);
fprintf('%.10g\n', var_x);
fprintf('%.10g\n', sqrt(var_x) / mean_x);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', var_d);
fprintf('%.10g\n', sd_d);
fprintf('%.10g\n', sd_d / mu);
fprintf('%.10g\n', skew_d);
fprintf('%.10g\n', Q);
fprintf('%.10g\n', lead_wk);
fprintf('%.10g\n', d_ann);
fprintf('%.10g\n', h);
fprintf('%.10g\n', b);

% --- exact pmf by Panjer recursion ---------------
f = geom_pmf(p_size, N);
g = panjer(lam, f, N);
cdf = cumsum(g);
fprintf('%.10g\n', g(1));
fprintf('%.10g\n', quantile_of(cdf, 0.5));
fprintf('%.10g\n', cdf(mu + 1));
fprintf('%.10g\n', 1 - cdf(61));
fprintf('%.10g\n', 1 - cdf(101));
fprintf('%.10g\n', sum(g));
fprintf('%.10g\n', N);

% --- cycle service level: exact vs normal --------
r95_exact = 0;
r95_normal = 0;
for alpha = [0.90 0.95 0.99]
    r_ex = quantile_of(cdf, alpha);
    z = norminv(alpha);
    r_nc = mu + z * sd_d;
    r_no = ceil(r_nc);
    if alpha == 0.95
        r95_exact = r_ex;
        r95_normal = r_no;
    end
    fprintf('%.10g\n', alpha);
    fprintf('%.10g\n', r_ex);
    fprintf('%.10g\n', cdf(r_ex + 1));
    fprintf('%.10g\n', cdf(r_ex));
    fprintf('%.10g\n', r_ex - mu);
    fprintf('%.10g\n', r_nc);
    fprintf('%.10g\n', r_no);
    fprintf('%.10g\n', cdf(r_no + 1));
    fprintf('%.10g\n', r_no - mu);
    fprintf('%.10g\n', r_ex - r_no);
    fprintf('%.10g\n', esc_of(g, r_ex));
    fprintf('%.10g\n', esc_of(g, r_no));
    fprintf('%.10g\n', sd_d * loss_z((r_no - mu) / sd_d));
end

% --- fill rate: exact vs normal loss inversion ---
for beta = [0.95 0.98 0.99]
    allow = (1 - beta) * Q;
    r_ex = 0;
    while esc_of(g, r_ex) > allow
        r_ex = r_ex + 1;
    end
    lo = -2;
    hi = 6;
    for it = 1:80
        mid = (lo + hi) / 2;
        if sd_d * loss_z(mid) > allow
            lo = mid;
        else
            hi = mid;
        end
    end
    z_no = (lo + hi) / 2;
    r_nc = mu + z_no * sd_d;
    r_no = ceil(r_nc);
    fprintf('%.10g\n', beta);
    fprintf('%.10g\n', allow);
    fprintf('%.10g\n', r_ex);
    fprintf('%.10g\n', esc_of(g, r_ex));
    fprintf('%.10g\n', 1 - esc_of(g, r_ex) / Q);
    fprintf('%.10g\n', z_no);
    fprintf('%.10g\n', r_nc);
    fprintf('%.10g\n', r_no);
    fprintf('%.10g\n', esc_of(g, r_no));
    fprintf('%.10g\n', 1 - esc_of(g, r_no) / Q);
    fprintf('%.10g\n', sd_d * loss_z((r_no - mu) / sd_d));
    fprintf('%.10g\n', r_ex - r_no);
end

% --- expected shortage: exact vs normal loss -----
for r = [20 40 53 58 66 84]
    e_ex = esc_of(g, r);
    e_no = sd_d * loss_z((r - mu) / sd_d);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', e_ex);
    fprintf('%.10g\n', e_no);
    fprintf('%.10g\n', e_ex / e_no);
end

% --- annual cost ---------------------------------
cycles = d_ann / Q;
c_exact = h * (r95_exact - mu + Q / 2) ...
    + cycles * b * esc_of(g, r95_exact);
c_normal = h * (r95_normal - mu + Q / 2) ...
    + cycles * b * esc_of(g, r95_normal);
r_opt = 0;
c_opt = h * (0 - mu + Q / 2) + cycles * b * esc_of(g, 0);
for r = 1:200
    c_r = h * (r - mu + Q / 2) + cycles * b * esc_of(g, r);
    if c_r < c_opt
        c_opt = c_r;
        r_opt = r;
    end
end
fprintf('%.10g\n', cycles);
fprintf('%.10g\n', c_exact);
fprintf('%.10g\n', c_normal);
fprintf('%.10g\n', c_normal - c_exact);
fprintf('%.10g\n', 100 * (c_normal / c_exact - 1));
fprintf('%.10g\n', r_opt);
fprintf('%.10g\n', c_opt);
fprintf('%.10g\n', cdf(r_opt + 1));
fprintf('%.10g\n', 1 - esc_of(g, r_opt) / Q);
fprintf('%.10g\n', esc_of(g, r_opt));
fprintf('%.10g\n', 1 - cdf(r_opt + 1));
fprintf('%.10g\n', h * Q / (d_ann * b));

% --- lambda sweep: skewness decays as 1/sqrt(lam) -
z95 = norminv(0.95);
for lam_s = [0.5 1 2 4 8 16 32]
    mu_s = lam_s * mean_x;
    sd_s = sqrt(lam_s * ex2);
    skew_s = lam_s * ex3 / (lam_s * ex2)^1.5;
    n_s = ceil(mu_s + 7 * sd_s);
    g_s = panjer(lam_s, geom_pmf(p_size, n_s), n_s);
    cdf_s = cumsum(g_s);
    r_ex = quantile_of(cdf_s, 0.95);
    r_no = ceil(mu_s + z95 * sd_s);
    csl_no = cdf_s(r_no + 1);
    fprintf('%.10g\n', lam_s);
    fprintf('%.10g\n', mu_s);
    fprintf('%.10g\n', sd_s / mu_s);
    fprintf('%.10g\n', skew_s);
    fprintf('%.10g\n', r_ex);
    fprintf('%.10g\n', r_no);
    fprintf('%.10g\n', r_ex - r_no);
    fprintf('%.10g\n', csl_no);
    fprintf('%.10g\n', 100 * (0.95 - csl_no));
    fprintf('%.10g\n', 0.95 - normpdf(z95) ...
        * skew_s * (z95^2 - 1) / 6);
end

% --- size-CV sweep at lam = 2, mean size 10 ------
% Laws: constant 10; {5,15} equiprobable;
% geometric p = 0.1; {1 w.p. 0.9, 91 w.p. 0.1}.
for law = 1:4
    f_l = zeros(1, N + 1);
    if law == 1
        f_l(11) = 1;
    elseif law == 2
        f_l(6) = 0.5;
        f_l(16) = 0.5;
    elseif law == 3
        f_l = geom_pmf(p_size, N);
    else
        f_l(2) = 0.9;
        f_l(92) = 0.1;
    end
    ks = 0:N;
    m1 = sum(ks .* f_l);
    m2 = sum(ks.^2 .* f_l);
    m3 = sum(ks.^3 .* f_l);
    sd_l = sqrt(lam * m2);
    skew_l = lam * m3 / (lam * m2)^1.5;
    g_l = panjer(lam, f_l, N);
    cdf_l = cumsum(g_l);
    r_ex = quantile_of(cdf_l, 0.95);
    r_no = ceil(mu + z95 * sd_l);
    fprintf('%.10g\n', sqrt(m2 - m1^2) / m1);
    fprintf('%.10g\n', sd_l);
    fprintf('%.10g\n', skew_l);
    fprintf('%.10g\n', r_ex);
    fprintf('%.10g\n', r_no);
    fprintf('%.10g\n', r_ex - r_no);
    fprintf('%.10g\n', cdf_l(r_no + 1));
end

function f = geom_pmf(p, N)
    % f(k+1) = P(X=k), X geometric on {1,2,...}.
    f = zeros(1, N + 1);
    for k = 1:N
        f(k + 1) = (1 - p)^(k - 1) * p;
    end
end

function g = panjer(lam, f, N)
    % Compound-Poisson pmf g(n+1) = P(D=n),
    % n = 0..N, by the Panjer recursion.
    g = zeros(1, N + 1);
    g(1) = exp(-lam * (1 - f(1)));
    for n = 1:N
        k = 1:n;
        g(n + 1) = lam / n ...
            * sum(k .* f(k + 1) .* g(n - k + 1));
    end
end

function r = quantile_of(cdf, alpha)
    % Smallest r with cdf(r+1) >= alpha.
    r = 0;
    while cdf(r + 1) < alpha
        r = r + 1;
    end
end

function e = esc_of(g, r)
    % Expected shortage E[(D-r)^+] from pmf g.
    n = 0:(length(g) - 1);
    e = sum(max(n - r, 0) .* g);
end

function L = loss_z(z)
    % Standard normal loss phi(z) - z(1-Phi(z)).
    L = normpdf(z) - z * (1 - normcdf(z));
end
