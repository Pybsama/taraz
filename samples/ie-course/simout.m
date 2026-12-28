% Simulation output analysis: warm-up deletion,
% batch-means confidence intervals, and the
% autocorrelation trap, on an M/M/1 queue whose
% exact mean waiting time is known.
%
% The course set simulates a queue in sim.m (one
% raw mean, no interval) and analyses queues in
% closed form in queue.m, mg1.m, erlangc.m and
% mmck.m, but nowhere does it analyse simulation
% OUTPUT: no warm-up deletion, no confidence
% interval from correlated data, no coverage check
% against a known truth.  This workflow is the
% absent one.
%
% Instance, constructed for this workflow
% (synthetic, not measured from a real system):
% M/M/1, arrival rate lam = 0.9, service rate
% mu = 1, utilisation rho = 0.9, every run started
% empty and idle.  The estimand is the steady-state
% mean queueing wait Wq (excluding service).  Exact
% values: Wq = lam/(mu*(mu-lam)) = 9, mean sojourn
% W = 1/(mu-lam) = 10, mean number in system
% L = rho/(1-rho) = 9, mean number waiting
% Lq = rho^2/(1-rho) = 8.1.  A single wait is 0
% with probability 1-rho and exponential with rate
% mu-lam otherwise, so Var(Wq) = rho*(2-rho) /
% (mu-lam)^2 = 99.  The relaxation time of the
% queue length, 1/(sqrt(mu)-sqrt(lam))^2, is about
% 380 customers: waits that many customers apart
% are still visibly correlated, which is the whole
% difficulty.  Nominal confidence level 0.95
% throughout.
%
% Method.  Waits follow the Lindley recursion
% W(1) = 0, W(i+1) = max(0, W(i) + S(i) - A(i+1))
% with service S ~ Exp(mu) and interarrival
% A ~ Exp(lam).  The script evaluates the same
% recursion in reflected-random-walk form,
% W = X - cummin(min(X,0)) with X the partial sums
% of S(i)-A(i+1), so whole ensembles are vector
% operations; the witness re-derives the same
% numbers by the step-by-step recursion.  Uniform
% draws come from rng(seed) / rand, exponentials by
% inversion, -log(U)/rate.  Seeds and chunk sizes
% below are part of the design: ensembles are
% generated in row chunks (memory), and the witness
% replays the identical seeded stream chunk by
% chunk, so every printed sample quantity is
% reproduced exactly, not approximately.
%
% Blocks printed, in order, one value per line,
% %.10g:
%   header: lam, mu, rho, Wq exact, W exact,
%     L exact, Lq exact, Var(Wq), sd(Wq),
%     relaxation time, confidence level, z(0.975);
%   Welch ensemble: Rw replications of Nw
%     customers from empty (seed_welch, chunks of
%     chunk_w rows); then Rw, Nw; then for each
%     checkpoint n in [1 10 25 50 100 250 500 1000
%     2000 5000 10000]: n, ensemble mean of W(n),
%     ensemble mean smoothed over the trailing
%     min(250,n) customers (Welch moving average),
%     ensemble cumulative mean over customers
%     1..n, its bias against exact Wq in percent.
%     The ensemble mean of W(n) traces the
%     transient from the empty start to steady
%     state; the cumulative mean shows how slowly
%     the initial deficit washes out of an average
%     that deletes nothing.
%   MSER-5 truncation on the same ensemble, at
%     horizons H = 2000 and H = 10000: waits are
%     batched in fives and the truncation d (in
%     customers, searched over 0..H/2) minimises
%     MSER(d) = sum_{j>d/5}(Y(j)-Ybar)^2/(m-d/5)^2
%     over the batched series Y of length m = H/5.
%     Per horizon: H, mean d, median d, first and
%     third quartile d (nearest-rank: sorted value
%     at index ceil(p*Rw)), min d, max d, fraction
%     of replications with d = 0.
%   Deletion estimators on the same ensemble:
%     horizon 2000 with deletion 0, 100, 250, 500,
%     1000 and MSER-5; horizon 10000 with deletion
%     0, 500, 1000 and MSER-5.  Per row: H,
%     deletion (mean MSER d on MSER rows), mean
%     estimate over replications, bias against
%     exact Wq, bias percent, RMSE against exact
%     Wq, sd of the estimator, standard error of
%     the printed mean estimate (sd/sqrt(Rw)) --
%     the bias column itself carries that much
%     Monte Carlo error.
%   One long run (seed_long, Nlong customers,
%     first warmlong deleted): Nlong, warmlong,
%     customers used, sample mean, sample sd,
%     lag-1 autocorrelation of the waits, naive
%     i.i.d. half-width z*sd/sqrt(n), its interval
%     endpoints and coverage indicator (1 if exact
%     Wq lies inside).  Then batch means at batch
%     counts k in [5 10 20 40 100 200]: k, batch
%     size m, mean, sd of batch means, half-width
%     t(0.975,k-1)*sd_batch/sqrt(k), endpoints,
%     coverage indicator, lag-1 autocorrelation of
%     the batch means.  Then: ratio of the k = 20
%     batch half-width to the naive half-width,
%     effective sample size n/ratio^2, asymptotic
%     variance estimate m*Var(batch means) at
%     k = 20 and its square root, then for target
%     half-widths [0.9 0.45 0.18] (10, 5, 2 percent
%     of exact Wq): target, run length the
%     asymptotic variance implies,
%     ceil((z*sqrt(sigma2_inf)/target)^2); then
%     for n in [10000 50000]: n, predicted
%     half-width z*sqrt(sigma2_inf/n).
%   Coverage Monte Carlo: Rcov independent
%     replications (seed_cov, chunks of chunk_cov
%     rows, each 51000 customers from empty;
%     configurations read nested prefixes of the
%     same replications, so coverages across rows
%     are correlated but each row's coverage is a
%     valid marginal estimate).  First Rcov and
%     the binomial standard error of a coverage
%     near 0.95, sqrt(0.95*0.05/Rcov).  Then eight
%     configurations (warm-up deleted, customers
%     used, batches): run length at k = 20 --
%     (1000,2000,20), (1000,10000,20),
%     (1000,20000,20), (1000,50000,20); batch count
%     at n = 20000 -- (1000,20000,10),
%     (1000,20000,40), (1000,20000,100); and no
%     warm-up deletion -- (0,10000,20).  Per row:
%     warm-up, n, k, batch size m, mean estimate,
%     bias, RMSE, mean batch-means half-width,
%     empirical coverage of the batch-means
%     interval, mean naive i.i.d. half-width,
%     empirical coverage of the naive interval,
%     ratio of the two mean half-widths.
%   The trap against utilisation: the
%     (1000,10000,20) configuration repeated at
%     lam = 0.5 (seed_rho5) and lam = 0.8
%     (seed_rho8), mu = 1, Rcov replications each,
%     then the lam = 0.9 row repeated from the
%     coverage block.  Per row: lam, rho, exact
%     Wq, mean estimate, bias, mean batch
%     half-width, batch coverage, mean naive
%     half-width, naive coverage, half-width
%     ratio.
%
% Reading the design before the numbers: batch
% means only work when the batch size m is large
% against the relaxation time (~380 customers at
% rho = 0.9), so that batch means are nearly
% independent; at fixed n, more batches means
% smaller m, more correlated batch means, a
% variance estimate biased down, and coverage
% below nominal -- while the naive interval, which
% pretends 10000 correlated waits are 10000
% independent ones, is wrong by the half-width
% ratio printed in every row.

lam = 0.9;
mu = 1;
conf = 0.95;
seed_welch = 536001;
seed_long = 536002;
seed_cov = 536003;
seed_rho5 = 536004;
seed_rho8 = 536005;
Rw = 1000;
Nw = 10000;
chunk_w = 100;
Nlong = 220000;
warmlong = 20000;
Rcov = 1000;
chunk_cov = 50;

rho = lam / mu;
wq = lam / (mu * (mu - lam));
w_soj = 1 / (mu - lam);
l_sys = rho / (1 - rho);
lq = rho ^ 2 / (1 - rho);
var_wq = rho * (2 - rho) / (mu - lam) ^ 2;
relax = 1 / (sqrt(mu) - sqrt(lam)) ^ 2;
z975 = norminv(0.975);

fprintf('%.10g\n', lam);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', rho);
fprintf('%.10g\n', wq);
fprintf('%.10g\n', w_soj);
fprintf('%.10g\n', l_sys);
fprintf('%.10g\n', lq);
fprintf('%.10g\n', var_wq);
fprintf('%.10g\n', sqrt(var_wq));
fprintf('%.10g\n', relax);
fprintf('%.10g\n', conf);
fprintf('%.10g\n', z975);

% --- Welch ensemble + MSER + deletion estimators --
rng(seed_welch);
colsum = zeros(1, Nw);
est2 = zeros(Rw, 6);    % H=2000: del 0 100 250 500 1000 MSER
est10 = zeros(Rw, 4);   % H=10000: del 0 500 1000 MSER
d2 = zeros(Rw, 1);
d10 = zeros(Rw, 1);
del2 = [0 100 250 500 1000];
del10 = [0 500 1000];
for r1 = 1:chunk_w:Rw
    r2 = r1 + chunk_w - 1;
    W = sim_waits(chunk_w, Nw, lam, mu);
    colsum = colsum + sum(W, 1);
    CS = [zeros(chunk_w, 1) cumsum(W, 2)];
    for j = 1:5
        est2(r1:r2, j) = (CS(:, 2001) ...
            - CS(:, del2(j) + 1)) / (2000 - del2(j));
    end
    for j = 1:3
        est10(r1:r2, j) = (CS(:, 10001) ...
            - CS(:, del10(j) + 1)) / (10000 - del10(j));
    end
    dd2 = mser5(W(:, 1:2000));
    dd10 = mser5(W);
    d2(r1:r2) = dd2;
    d10(r1:r2) = dd10;
    for i = 1:chunk_w
        est2(r1 + i - 1, 6) = (CS(i, 2001) ...
            - CS(i, dd2(i) + 1)) / (2000 - dd2(i));
        est10(r1 + i - 1, 4) = (CS(i, 10001) ...
            - CS(i, dd10(i) + 1)) / (10000 - dd10(i));
    end
end
ens = colsum / Rw;
cumens = cumsum(colsum) / Rw;
fprintf('%.10g\n', Rw);
fprintf('%.10g\n', Nw);
checks_n = [1 10 25 50 100 250 500 1000 2000 5000 10000];
for j = 1:11
    n = checks_n(j);
    lo = max(1, n - 249);
    smooth = (cumens(n) - cumens(lo) + ens(lo)) ...
        / (n - lo + 1);
    cummean = cumens(n) / n;
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', ens(n));
    fprintf('%.10g\n', smooth);
    fprintf('%.10g\n', cummean);
    fprintf('%.10g\n', 100 * (cummean / wq - 1));
end

% MSER-5 truncation distribution per horizon.
for h = 1:2
    if h == 1
        H = 2000;
        dd = d2;
    else
        H = 10000;
        dd = d10;
    end
    srt = sort(dd);
    fprintf('%.10g\n', H);
    fprintf('%.10g\n', mean(dd));
    fprintf('%.10g\n', srt(ceil(0.5 * Rw)));
    fprintf('%.10g\n', srt(ceil(0.25 * Rw)));
    fprintf('%.10g\n', srt(ceil(0.75 * Rw)));
    fprintf('%.10g\n', srt(1));
    fprintf('%.10g\n', srt(Rw));
    fprintf('%.10g\n', mean(double(dd == 0)));
end

% Deletion estimators: bias against exact Wq.
for j = 1:6
    if j <= 5
        dl = del2(j);
    else
        dl = mean(d2);
    end
    print_est_row(2000, dl, est2(:, j), wq, Rw);
end
for j = 1:4
    if j <= 3
        dl = del10(j);
    else
        dl = mean(d10);
    end
    print_est_row(10000, dl, est10(:, j), wq, Rw);
end

% --- One long run: batch means vs naive -----------
rng(seed_long);
W = sim_waits(1, Nlong, lam, mu);
x = W(warmlong + 1:Nlong);
n = Nlong - warmlong;
xmean = mean(x);
xsd = std(x);
hw_naive = z975 * xsd / sqrt(n);
fprintf('%.10g\n', Nlong);
fprintf('%.10g\n', warmlong);
fprintf('%.10g\n', n);
fprintf('%.10g\n', xmean);
fprintf('%.10g\n', xsd);
fprintf('%.10g\n', lag1(x));
fprintf('%.10g\n', hw_naive);
fprintf('%.10g\n', xmean - hw_naive);
fprintf('%.10g\n', xmean + hw_naive);
fprintf('%.10g\n', double(abs(xmean - wq) <= hw_naive));
ks = [5 10 20 40 100 200];
hw_k20 = 0;
sig2inf = 0;
for j = 1:6
    k = ks(j);
    m = n / k;
    bm = mean(reshape(x, m, k), 1);
    bmean = mean(bm);
    bsd = std(bm);
    hw = tinv(0.975, k - 1) * bsd / sqrt(k);
    if k == 20
        hw_k20 = hw;
        sig2inf = m * var(bm);
    end
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', m);
    fprintf('%.10g\n', bmean);
    fprintf('%.10g\n', bsd);
    fprintf('%.10g\n', hw);
    fprintf('%.10g\n', bmean - hw);
    fprintf('%.10g\n', bmean + hw);
    fprintf('%.10g\n', double(abs(bmean - wq) <= hw));
    fprintf('%.10g\n', lag1(bm));
end
ratio_long = hw_k20 / hw_naive;
fprintf('%.10g\n', ratio_long);
fprintf('%.10g\n', n / ratio_long ^ 2);
fprintf('%.10g\n', sig2inf);
fprintf('%.10g\n', sqrt(sig2inf));
targets = [0.9 0.45 0.18];
for j = 1:3
    fprintf('%.10g\n', targets(j));
    fprintf('%.10g\n', ceil((z975 * sqrt(sig2inf) ...
        / targets(j)) ^ 2));
end
for nn = [10000 50000]
    fprintf('%.10g\n', nn);
    fprintf('%.10g\n', z975 * sqrt(sig2inf / nn));
end

% --- Coverage Monte Carlo -------------------------
% Configurations: warm-up, n, k.
cfg_warm = [1000 1000 1000 1000 1000 1000 1000 0];
cfg_n = [2000 10000 20000 50000 20000 20000 20000 10000];
cfg_k = [20 20 20 20 10 40 100 20];
ncfg = 8;
est_c = zeros(Rcov, ncfg);
hw_c = zeros(Rcov, ncfg);
hwn_c = zeros(Rcov, ncfg);
rng(seed_cov);
for r1 = 1:chunk_cov:Rcov
    r2 = r1 + chunk_cov - 1;
    W = sim_waits(chunk_cov, 51000, lam, mu);
    CS = [zeros(chunk_cov, 1) cumsum(W, 2)];
    CS2 = [zeros(chunk_cov, 1) cumsum(W .^ 2, 2)];
    for c = 1:ncfg
        warm = cfg_warm(c);
        nn = cfg_n(c);
        k = cfg_k(c);
        m = nn / k;
        s = CS(:, warm + nn + 1) - CS(:, warm + 1);
        ss = CS2(:, warm + nn + 1) - CS2(:, warm + 1);
        est_c(r1:r2, c) = s / nn;
        varx = (ss - s .^ 2 / nn) / (nn - 1);
        hwn_c(r1:r2, c) = z975 * sqrt(varx) / sqrt(nn);
        bnd = warm + 1 + (0:k) * m;
        bm = (CS(:, bnd(2:k + 1)) - CS(:, bnd(1:k))) / m;
        hw_c(r1:r2, c) = tinv(0.975, k - 1) ...
            * sqrt(var(bm, 0, 2) / k);
    end
end
fprintf('%.10g\n', Rcov);
fprintf('%.10g\n', sqrt(0.95 * 0.05 / Rcov));
cov_rows = zeros(ncfg, 12);
for c = 1:ncfg
    cov_rows(c, :) = cov_row(cfg_warm(c), cfg_n(c), ...
        cfg_k(c), est_c(:, c), hw_c(:, c), ...
        hwn_c(:, c), wq);
    fprintf('%.10g\n', cov_rows(c, :));
end

% --- The trap against utilisation -----------------
lams_r = [0.5 0.8];
seeds_r = [seed_rho5 seed_rho8];
for j = 1:2
    lam2 = lams_r(j);
    wq2 = lam2 / (mu * (mu - lam2));
    est_r = zeros(Rcov, 1);
    hw_r = zeros(Rcov, 1);
    hwn_r = zeros(Rcov, 1);
    rng(seeds_r(j));
    for r1 = 1:100:Rcov
        r2 = r1 + 99;
        W = sim_waits(100, 11000, lam2, mu);
        CS = [zeros(100, 1) cumsum(W, 2)];
        CS2 = [zeros(100, 1) cumsum(W .^ 2, 2)];
        s = CS(:, 11001) - CS(:, 1001);
        ss = CS2(:, 11001) - CS2(:, 1001);
        est_r(r1:r2) = s / 10000;
        varx = (ss - s .^ 2 / 10000) / 9999;
        hwn_r(r1:r2) = z975 * sqrt(varx) / sqrt(10000);
        bnd = 1001 + (0:20) * 500;
        bm = (CS(:, bnd(2:21)) - CS(:, bnd(1:20))) / 500;
        hw_r(r1:r2) = tinv(0.975, 19) ...
            * sqrt(var(bm, 0, 2) / 20);
    end
    row = cov_row(1000, 10000, 20, est_r, hw_r, ...
        hwn_r, wq2);
    fprintf('%.10g\n', [lam2 lam2 / mu wq2 row(5) ...
        row(6) row(8) row(9) row(10) row(11) row(12)]);
end
row = cov_rows(2, :);
fprintf('%.10g\n', [lam rho wq row(5) row(6) row(8) ...
    row(9) row(10) row(11) row(12)]);

function W = sim_waits(R, N, lam, mu)
    % M/M/1 queueing waits for R replications of N
    % customers from empty, Lindley recursion in
    % reflected-random-walk form: with partial sums
    % X of S(i)-A(i+1), W = X - cummin(min(X,0)).
    serv = -log(rand(R, N)) / mu;
    inter = -log(rand(R, N)) / lam;
    U = serv(:, 1:N - 1) - inter(:, 2:N);
    X = [zeros(R, 1) cumsum(U, 2)];
    W = X - cummin(min(X, 0), 2);
end

function d = mser5(X)
    % MSER-5 truncation point (customers) per row of
    % X: batch in fives, search d over 0..H/2.
    [R, N] = size(X);
    m = N / 5;
    CS = [zeros(R, 1) cumsum(X, 2)];
    Y = (CS(:, 6:5:N + 1) - CS(:, 1:5:N - 4)) / 5;
    P = [zeros(R, 1) cumsum(Y, 2)];
    Q = [zeros(R, 1) cumsum(Y .^ 2, 2)];
    dmax = floor(m / 2);
    cnt = m - (0:dmax);
    ssuf = P(:, m + 1) - P(:, 1:dmax + 1);
    qsuf = Q(:, m + 1) - Q(:, 1:dmax + 1);
    mser = (qsuf - ssuf .^ 2 ./ repmat(cnt, R, 1)) ...
        ./ repmat(cnt .^ 2, R, 1);
    [~, idx] = min(mser, [], 2);
    d = (idx - 1) * 5;
end

function r = lag1(x)
    % Lag-1 autocorrelation, sample definition.
    x = x(:)';
    xc = x - mean(x);
    r = sum(xc(1:end - 1) .* xc(2:end)) / sum(xc .^ 2);
end

function print_est_row(H, dl, est, wq, Rw)
    % One deletion-estimator row.
    fprintf('%.10g\n', H);
    fprintf('%.10g\n', dl);
    fprintf('%.10g\n', mean(est));
    fprintf('%.10g\n', mean(est) - wq);
    fprintf('%.10g\n', 100 * (mean(est) / wq - 1));
    fprintf('%.10g\n', sqrt(mean((est - wq) .^ 2)));
    fprintf('%.10g\n', std(est));
    fprintf('%.10g\n', std(est) / sqrt(Rw));
end

function row = cov_row(warm, n, k, est, hw, hwn, wq)
    % One coverage-configuration row (12 values).
    row = [warm n k n / k mean(est) mean(est) - wq ...
        sqrt(mean((est - wq) .^ 2)) mean(hw) ...
        mean(double(abs(est - wq) <= hw)) mean(hwn) ...
        mean(double(abs(est - wq) <= hwn)) ...
        mean(hw) / mean(hwn)];
end
