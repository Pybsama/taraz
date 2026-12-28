% Inventory risk pooling and the square-root law:
% N warehouses each face normal lead-time demand;
% hold safety stock decentralised at every site, or
% pool it in one central stock serving all sites at
% the same cycle service level.  How much safety
% stock does pooling save, how does the saving die
% as site demands correlate, and where exactly does
% centralisation stop paying once it carries a
% fixed cost?
%
% The course set had single-site safety stock inside
% abcxyz.m, (s,S) inventory (ssinv.m), transshipment
% between sites (transship.m), two-echelon stock
% (twoechelon.m) and joint replenishment
% (jointrep.m), but no risk pooling: nowhere are
% decentralised and centralised safety stock compared
% at equal service, and nowhere does the square-root
% law or the correlation erosion of pooling appear.
% This workflow is the absent one.
%
% Instance, constructed for this workflow (synthetic,
% not measured from a real network): N = 9 identical
% sites, lead-time demand at each site normal with
% mu = 100 and sigma = 30, cycle service level
% service = 0.95 so z = norminv(0.95), holding cost
% h_hold = 2 per unit of safety stock per cycle, and
% centralisation carries a fixed extra cost
% f_cent = 300 per cycle (central handling, extra
% transport) that decentralised stock does not.
% Site demands are equicorrelated with correlation
% rho, swept below; equicorrelation is feasible iff
% rho >= -1/(N-1).  Mean demand is served either
% way, so only safety stock is compared; cycle stock
% and pipeline stock are identical in both designs
% and drop out.  Pooled demand is normal (sum of
% jointly normal demands), so the same z applies.
%
% Model.  Decentralised safety stock is
%   SS_dec = N * z * sigma.
% Pooled lead-time demand has variance
%   Var = N*sigma^2 + N*(N-1)*rho*sigma^2,
% so pooled safety stock is z*sqrt(Var) and the
% ratio pooled/decentralised is
%   R(N, rho) = sqrt((1 + (N-1)*rho) / N).
% At rho = 0 this is exactly 1/sqrt(N): the
% square-root law.  Pooled stock itself then grows
% like sqrt(N) while decentralised grows like N.
% At rho = 1, R = 1 and pooling saves nothing; at
% the feasibility floor rho = -1/(N-1), R = 0.
% For fixed rho > 0, R -> sqrt(rho) as N grows, so
% correlation caps the saving at 1 - sqrt(rho) no
% matter how many sites are pooled.  Expected
% shortage per cycle at safety factor z is
% sigma_eff * L(z) with the standard normal loss
%   L(z) = normpdf(z) - z*(1 - normcdf(z)),
% sigma_eff = N*sigma decentralised (sum of site
% shortages) and sqrt(Var) pooled; expected on-hand
% is safety stock plus expected shortage.  With
% unequal site sigmas,
%   Var = sum(sigma_i^2)
%         + rho*((sum sigma_i)^2 - sum(sigma_i^2)),
% and the effective site count at rho = 0 is
% (sum sigma_i)^2 / sum(sigma_i^2), below N whenever
% sites differ.  Lead time enters through
% sigma_LT = sigma_d*sqrt(L) for iid daily demand;
% a lead time common to all sites adds a fully
% correlated component mu_d^2*Var(L) to every site
% variance and to every pairwise covariance, so the
% effective correlation rises even when daily
% demands are independent across sites.
%
% Sharp thresholds printed in the last block:
% rho_half, where the saving is exactly 50 percent
% (R = 0.5); rho_10, where it is exactly 10 percent
% (R = 0.9); rho_star, where the holding saving
% h_hold*(SS_dec - SS_pool) exactly covers f_cent,
% so centralise iff rho < rho_star; and the smallest
% N at rho = 0 whose holding saving covers f_cent.
%
% Blocks printed, in order, one value per line, %.10g:
%   header: N, mu, sigma, service, z, h_hold,
%     f_cent, per-site safety stock z*sigma,
%     decentralised safety stock, total mean demand
%     N*mu, decentralised order-up-to total
%     N*(mu + z*sigma), pooled safety stock at
%     rho = 0, ratio R(N, 0), saving at rho = 0 in
%     percent, holding saving at rho = 0, feasibility
%     floor rho_min = -1/(N-1);
%   site-count sweep at rho = 0, n in [1 2 4 9 16 25
%     36 64 100]: n, decentralised SS, pooled SS,
%     ratio, saving percent, holding saving, pooled
%     SS per site, decentralised SS per site;
%   correlation sweep at N = 9, rho in [-0.125 -0.1
%     -0.05 0 0.1 0.15625 0.25 0.5 0.78625 0.9 1]:
%     rho, pooled sigma, pooled SS, ratio, saving
%     percent, holding saving, net benefit against
%     f_cent, centralise flag (1 if net > 0);
%   service sweep at rho = 0.25, alpha in [0.8 0.9
%     0.95 0.975 0.99 0.995]: alpha, z, decentralised
%     SS, pooled SS, ratio, loss L(z), decentralised
%     expected shortage, pooled expected shortage,
%     decentralised expected on-hand, pooled expected
%     on-hand;
%   unequal variances, case 1 sigmas [10 20 30 40 50
%     60], case 2 sigmas [100 10 10 10 10 10]: first
%     per case sum sigma, sum sigma^2, effective site
%     count; then per case and rho in [0 0.25 0.5 1]:
%     case, rho, pooled sigma, decentralised SS,
%     pooled SS, ratio, saving percent, holding
%     saving;
%   lead-time pooling, daily mu_d = 20, sigma_d = 10,
%     N = 9, rho = 0.25, deterministic L in [1 4 9 16
%     25]: L, per-site sigma_LT, decentralised SS,
%     pooled SS, ratio, saving percent, holding
%     saving;
%   common random lead time, mean L = 9, daily
%     demands independent across sites, sigma_L in
%     [0 1 2 3]: sigma_L, per-site lead-time-demand
%     variance, per-site sigma, effective correlation,
%     decentralised SS, pooled SS, ratio, saving
%     percent;
%   thresholds: rho_half, rho_10, rho_star, holding
%     saving at rho_star, net benefit at rho = 0, net
%     benefit at rho = 1, smallest n at rho = 0 whose
%     holding saving covers f_cent, holding saving at
%     that n, holding saving at n - 1; then n in [4 9
%     16 25 100]: n, rho_half(n), rho_10(n); then rho
%     in [0.01 0.09 0.25 0.5 0.81]: rho, large-N limit
%     ratio sqrt(rho), largest possible saving percent.

N = 9;
mu = 100;
sigma = 30;
service = 0.95;
h_hold = 2;
f_cent = 300;

z = norminv(service);
ss_site = z * sigma;
ss_dec = N * ss_site;
ss_pool0 = z * sigma * sqrt(N);
ratio0 = ss_pool0 / ss_dec;

fprintf('%.10g\n', N);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', sigma);
fprintf('%.10g\n', service);
fprintf('%.10g\n', z);
fprintf('%.10g\n', h_hold);
fprintf('%.10g\n', f_cent);
fprintf('%.10g\n', ss_site);
fprintf('%.10g\n', ss_dec);
fprintf('%.10g\n', N * mu);
fprintf('%.10g\n', N * (mu + ss_site));
fprintf('%.10g\n', ss_pool0);
fprintf('%.10g\n', ratio0);
fprintf('%.10g\n', 100 * (1 - ratio0));
fprintf('%.10g\n', h_hold * (ss_dec - ss_pool0));
fprintf('%.10g\n', -1 / (N - 1));

% Site-count sweep at rho = 0: the square-root law.
ns = [1 2 4 9 16 25 36 64 100];
for i = 1:9
    n = ns(i);
    dec = n * z * sigma;
    pool = z * sigma * sqrt(n);
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', dec);
    fprintf('%.10g\n', pool);
    fprintf('%.10g\n', pool / dec);
    fprintf('%.10g\n', 100 * (1 - pool / dec));
    fprintf('%.10g\n', h_hold * (dec - pool));
    fprintf('%.10g\n', pool / n);
    fprintf('%.10g\n', z * sigma);
end

% Correlation sweep at N = 9.
rhos = [-0.125 -0.1 -0.05 0 0.1 0.15625 0.25 0.5 ...
    0.78625 0.9 1];
for i = 1:11
    rho = rhos(i);
    sp = pool_sigma(N, sigma, rho);
    pool = z * sp;
    net = h_hold * (ss_dec - pool) - f_cent;
    flag = 0;
    if net > 0
        flag = 1;
    end
    fprintf('%.10g\n', rho);
    fprintf('%.10g\n', sp);
    fprintf('%.10g\n', pool);
    fprintf('%.10g\n', pool / ss_dec);
    fprintf('%.10g\n', 100 * (1 - pool / ss_dec));
    fprintf('%.10g\n', h_hold * (ss_dec - pool));
    fprintf('%.10g\n', net);
    fprintf('%.10g\n', flag);
end

% Service sweep at rho = 0.25: ratio is z-free, both
% stocks and both shortages scale with z and L(z).
alphas = [0.8 0.9 0.95 0.975 0.99 0.995];
sp25 = pool_sigma(N, sigma, 0.25);
for i = 1:6
    a = alphas(i);
    za = norminv(a);
    dec = N * za * sigma;
    pool = za * sp25;
    lz = loss(za);
    es_dec = N * sigma * lz;
    es_pool = sp25 * lz;
    fprintf('%.10g\n', a);
    fprintf('%.10g\n', za);
    fprintf('%.10g\n', dec);
    fprintf('%.10g\n', pool);
    fprintf('%.10g\n', pool / dec);
    fprintf('%.10g\n', lz);
    fprintf('%.10g\n', es_dec);
    fprintf('%.10g\n', es_pool);
    fprintf('%.10g\n', dec + es_dec);
    fprintf('%.10g\n', pool + es_pool);
end

% Unequal site variances, two cases.
sig1 = [10 20 30 40 50 60];
sig2 = [100 10 10 10 10 10];
for c = 1:2
    if c == 1
        sigs = sig1;
    else
        sigs = sig2;
    end
    s1 = sum(sigs);
    s2 = sum(sigs .^ 2);
    fprintf('%.10g\n', s1);
    fprintf('%.10g\n', s2);
    fprintf('%.10g\n', s1 ^ 2 / s2);
end
rhos_u = [0 0.25 0.5 1];
for c = 1:2
    if c == 1
        sigs = sig1;
    else
        sigs = sig2;
    end
    s1 = sum(sigs);
    s2 = sum(sigs .^ 2);
    dec = z * s1;
    for i = 1:4
        rho = rhos_u(i);
        sp = sqrt(s2 + rho * (s1 ^ 2 - s2));
        pool = z * sp;
        fprintf('%.10g\n', c);
        fprintf('%.10g\n', rho);
        fprintf('%.10g\n', sp);
        fprintf('%.10g\n', dec);
        fprintf('%.10g\n', pool);
        fprintf('%.10g\n', pool / dec);
        fprintf('%.10g\n', 100 * (1 - pool / dec));
        fprintf('%.10g\n', h_hold * (dec - pool));
    end
end

% Lead-time pooling: deterministic L, iid days.
mu_d = 20;
sigma_d = 10;
ls = [1 4 9 16 25];
for i = 1:5
    L = ls(i);
    slt = sigma_d * sqrt(L);
    dec = N * z * slt;
    pool = z * pool_sigma(N, slt, 0.25);
    fprintf('%.10g\n', L);
    fprintf('%.10g\n', slt);
    fprintf('%.10g\n', dec);
    fprintf('%.10g\n', pool);
    fprintf('%.10g\n', pool / dec);
    fprintf('%.10g\n', 100 * (1 - pool / dec));
    fprintf('%.10g\n', h_hold * (dec - pool));
end

% Common random lead time: daily demands independent
% across sites, but one lead time hits every site.
mean_l = 9;
sig_ls = [0 1 2 3];
for i = 1:4
    sl = sig_ls(i);
    var_site = mean_l * sigma_d ^ 2 + mu_d ^ 2 * sl ^ 2;
    rho_eff = mu_d ^ 2 * sl ^ 2 / var_site;
    dec = N * z * sqrt(var_site);
    pool = z * pool_sigma(N, sqrt(var_site), rho_eff);
    fprintf('%.10g\n', sl);
    fprintf('%.10g\n', var_site);
    fprintf('%.10g\n', sqrt(var_site));
    fprintf('%.10g\n', rho_eff);
    fprintf('%.10g\n', dec);
    fprintf('%.10g\n', pool);
    fprintf('%.10g\n', pool / dec);
    fprintf('%.10g\n', 100 * (1 - pool / dec));
end

% Sharp thresholds.
rho_half = (0.25 * N - 1) / (N - 1);
rho_10 = (0.81 * N - 1) / (N - 1);
s_star = N - f_cent / (h_hold * z * sigma);
rho_star = (s_star ^ 2 - N) / (N * (N - 1));
pool_star = z * pool_sigma(N, sigma, rho_star);
n_min = 0;
for n = 1:200
    if n_min == 0 && h_hold * z * sigma * ...
            (n - sqrt(n)) >= f_cent
        n_min = n;
    end
end
fprintf('%.10g\n', rho_half);
fprintf('%.10g\n', rho_10);
fprintf('%.10g\n', rho_star);
fprintf('%.10g\n', h_hold * (ss_dec - pool_star));
fprintf('%.10g\n', h_hold * (ss_dec - ss_pool0) - f_cent);
fprintf('%.10g\n', -f_cent);
fprintf('%.10g\n', n_min);
fprintf('%.10g\n', h_hold * z * sigma * ...
    (n_min - sqrt(n_min)));
fprintf('%.10g\n', h_hold * z * sigma * ...
    (n_min - 1 - sqrt(n_min - 1)));
nth = [4 9 16 25 100];
for i = 1:5
    n = nth(i);
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', (0.25 * n - 1) / (n - 1));
    fprintf('%.10g\n', (0.81 * n - 1) / (n - 1));
end
rlim = [0.01 0.09 0.25 0.5 0.81];
for i = 1:5
    rho = rlim(i);
    fprintf('%.10g\n', rho);
    fprintf('%.10g\n', sqrt(rho));
    fprintf('%.10g\n', 100 * (1 - sqrt(rho)));
end

function sp = pool_sigma(n, sigma, rho)
    % Pooled sigma of n equicorrelated sites.
    sp = sigma * sqrt(n + n * (n - 1) * rho);
end

function lz = loss(za)
    % Standard normal loss E[(Z - za)+].
    lz = normpdf(za) - za * (1 - normcdf(za));
end
