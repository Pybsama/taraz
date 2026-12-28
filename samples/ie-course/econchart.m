% Economic design of an X-bar control chart
% (Duncan): sample size, sampling interval and
% control-limit width chosen together to minimise
% the expected cost per hour of sampling, false
% alarms, search and repair, and running out of
% control, against the conventional 3-sigma design
% and against designs that fix one of the three
% choices.  After Duncan, "The economic design of
% X-bar charts used to maintain current control of
% a process", JASA 51, 228-242, 1956, in the form
% given by Montgomery, Introduction to Statistical
% Quality Control, economic-design chapter.  This
% workflow is absent from the other samples:
% spc.m draws X-bar and R charts and computes
% Cp/Cpk on given data, and cusumewma.m designs
% CUSUM and EWMA charts statistically, to a fixed
% in-control ARL; neither prices a false alarm, a
% sample, or an hour out of control, and neither
% chooses n, h and k by cost.  Here the chart is
% an economic decision, and the optimum famously
% trades a far higher false-alarm rate than
% 3-sigma practice for faster detection.
%
% Model.  The process mean is on target until an
% assignable cause shifts it by delta sigma; the
% time to the shift is exponential with rate lambda
% per hour.  Samples of n units are taken every h
% hours and plotted against limits mu0 +/- k
% sigma/sqrt(n).  Per sample in control the false
% alarm probability is alpha = 2 Phi(-k); after
% the shift the signal probability (power) is
% 1 - beta with
%   beta = Phi(k - delta sqrt(n))
%          - Phi(-k - delta sqrt(n)).
% A cycle runs from restoration to the next
% restoration.  The shift falls in some sampling
% interval; tau is its expected position measured
% from the start of that interval,
%   tau = [1 - (1 + lambda h) exp(-lambda h)]
%         / [lambda (1 - exp(-lambda h))],
% so the expected time from shift to signal is
% h/(1 - beta) - tau, and with repair time D
% (production continuing, penalty accruing) the
% expected out-of-control span per cycle is
% s = h/(1 - beta) - tau + D and the expected
% cycle length is E[T] = 1/lambda + s.  Expected
% false alarms per cycle are alpha times the
% expected number of in-control samples,
% exp(-lambda h)/(1 - exp(-lambda h)).  Costs:
% a1 + a2 n per sample, a4 per false alarm, a3 to
% find and repair the cause, M per hour out of
% control.  Expected cost per hour:
%   L = (a1 + a2 n)/h
%       + [M s + a3 + a4 E(false alarms)] / E[T].
% The script minimises L over the grid n = 1..20,
% h = 0.2:0.1:6, k = 1:0.05:3.5 (vectorised over
% k), then re-optimises under three constraints
% (k = 3 statistical practice, n = 5 textbook
% subgroup, h = 1 hourly sampling), tabulates L
% against each design variable at the optimum,
% and re-optimises as lambda, delta, M and a4
% vary.  With no chart at all the shift is never
% found and the cost rate tends to M.
%
% Base parameters are synthetic teaching values:
% lambda = 0.02/hr (mean 50 hr to the shift),
% delta = 1.5, M = 200/hr, a1 = 5, a2 = 1,
% a3 = 100, a4 = 50, D = 1 hr.
%
% Printed values, in order (308 numbers):
% parameters: lambda, delta, M, a1, a2, a3, a4, D,
% mean time to shift 1/lambda (9);
% optimum: n*, h*, k*, L*, alpha, beta, power,
% ARL0 = 1/alpha, ARL1 = 1/power, tau, s, E[T],
% expected false alarms per cycle, sampling cost
% per hour, out-of-control penalty per hour,
% search/repair/false-alarm cost per hour,
% expected cycle cost excluding sampling,
% expected samples per cycle, limit half-width
% k*/sqrt(n*) in sigma units, expected time from
% shift to signal (20);
% benchmarks, each n, h, k, L, excess over L*,
% excess percent, power: conventional (5, 1, 3),
% k = 3 with n and h re-optimised, n = 5 with h
% and k re-optimised, h = 1 with n and k
% re-optimised (4 x 7); then no chart: limiting
% cost rate M, excess over L*, excess percent (3);
% k table at (n*, h*), k = 1.5:0.25:3.5, each k,
% alpha, ARL0, power, L (9 x 5);
% h table at (n*, k*), h in
% [0.5 1 1.5 2 2.4 3 4 6], each h, tau, s, L
% (8 x 4);
% n table at (h*, k*), n = 1..12, each n, beta,
% power, L, sampling cost per hour (12 x 5);
% sensitivity, each row the varied value, n, h, k,
% L, alpha: lambda in [0.005 0.01 0.02 0.04],
% delta in [0.75 1 1.5 2.5], M in [50 100 200
% 400], a4 in [10 50 200 500] (4 blocks x 4 x 6);
% residuals and flags: neighbour advantages
% L(n*-1) - L*, L(n*+1) - L*, L(h*-0.1) - L*,
% L(h*+0.1) - L*, L(k*-0.05) - L*, L(k*+0.05) - L*
% at the other optimum coordinates, flags k* < 3,
% L* below conventional, L* below the k = 3
% design, alpha* above conventional alpha, power*
% above conventional power, sensitivity L rises
% with lambda, falls with delta, rises with M,
% rises with a4 (15).
% One number per line, %.10g.

par = [0.02, 1.5, 200, 5, 1, 100, 50, 1];
for i = 1:8
    fprintf('%.10g\n', par(i));
end
fprintf('%.10g\n', 1 / par(1));

% Joint optimum over (n, h, k).
des = optDesign(par, 0, 0, 0);
nStar = des(1);
hStar = des(2);
kStar = des(3);
lStar = des(4);
met = metrics(nStar, hStar, kStar, par);
% met: alpha beta power tau s ET fa samp pen fix
fprintf('%.10g\n', nStar);
fprintf('%.10g\n', hStar);
fprintf('%.10g\n', kStar);
fprintf('%.10g\n', lStar);
fprintf('%.10g\n', met(1));
fprintf('%.10g\n', met(2));
fprintf('%.10g\n', met(3));
fprintf('%.10g\n', 1 / met(1));
fprintf('%.10g\n', 1 / met(3));
fprintf('%.10g\n', met(4));
fprintf('%.10g\n', met(5));
fprintf('%.10g\n', met(6));
fprintf('%.10g\n', met(7));
fprintf('%.10g\n', met(8));
fprintf('%.10g\n', met(9));
fprintf('%.10g\n', met(10));
fprintf('%.10g\n', par(3) * met(5) + par(6) ...
    + par(7) * met(7));
fprintf('%.10g\n', met(6) / hStar);
fprintf('%.10g\n', kStar / sqrt(nStar));
fprintf('%.10g\n', met(5) - par(8));

% Benchmarks: conventional and one choice fixed.
bench = zeros(4, 4);
bench(1, 1) = 5;
bench(1, 2) = 1;
bench(1, 3) = 3;
bench(1, 4) = loss(5, 1, 3, par);
d2 = optDesign(par, 0, 0, 3);
d3 = optDesign(par, 5, 0, 0);
d4 = optDesign(par, 0, 1, 0);
for j = 1:4
    bench(2, j) = d2(j);
    bench(3, j) = d3(j);
    bench(4, j) = d4(j);
end
for i = 1:4
    bm = metrics(bench(i, 1), bench(i, 2), ...
        bench(i, 3), par);
    fprintf('%.10g\n', bench(i, 1));
    fprintf('%.10g\n', bench(i, 2));
    fprintf('%.10g\n', bench(i, 3));
    fprintf('%.10g\n', bench(i, 4));
    fprintf('%.10g\n', bench(i, 4) - lStar);
    fprintf('%.10g\n', 100 * (bench(i, 4) / lStar - 1));
    fprintf('%.10g\n', bm(3));
end
fprintf('%.10g\n', par(3));
fprintf('%.10g\n', par(3) - lStar);
fprintf('%.10g\n', 100 * (par(3) / lStar - 1));

% k table at the optimum n and h.
for k = 1.5:0.25:3.5
    km = metrics(nStar, hStar, k, par);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', km(1));
    fprintf('%.10g\n', 1 / km(1));
    fprintf('%.10g\n', km(3));
    fprintf('%.10g\n', loss(nStar, hStar, k, par));
end

% h table at the optimum n and k.
hVals = [0.5, 1, 1.5, 2, 2.4, 3, 4, 6];
for i = 1:8
    hm = metrics(nStar, hVals(i), kStar, par);
    fprintf('%.10g\n', hVals(i));
    fprintf('%.10g\n', hm(4));
    fprintf('%.10g\n', hm(5));
    fprintf('%.10g\n', loss(nStar, hVals(i), ...
        kStar, par));
end

% n table at the optimum h and k.
for n = 1:12
    nm = metrics(n, hStar, kStar, par);
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', nm(2));
    fprintf('%.10g\n', nm(3));
    fprintf('%.10g\n', loss(n, hStar, kStar, par));
    fprintf('%.10g\n', nm(8));
end

% Sensitivity: re-optimise as one parameter moves.
sensIdx = [1, 2, 3, 7];
sensVals1 = [0.005, 0.01, 0.02, 0.04];
sensVals2 = [0.75, 1, 1.5, 2.5];
sensVals3 = [50, 100, 200, 400];
sensVals4 = [10, 50, 200, 500];
sensL = zeros(4, 4);
for blk = 1:4
    if blk == 1
        vals = sensVals1;
    elseif blk == 2
        vals = sensVals2;
    elseif blk == 3
        vals = sensVals3;
    else
        vals = sensVals4;
    end
    for i = 1:4
        par2 = par;
        par2(sensIdx(blk)) = vals(i);
        dd = optDesign(par2, 0, 0, 0);
        sensL(blk, i) = dd(4);
        fprintf('%.10g\n', vals(i));
        fprintf('%.10g\n', dd(1));
        fprintf('%.10g\n', dd(2));
        fprintf('%.10g\n', dd(3));
        fprintf('%.10g\n', dd(4));
        fprintf('%.10g\n', 2 * normcdf(-dd(3)));
    end
end

% Residuals and flags.
fprintf('%.10g\n', loss(nStar - 1, hStar, kStar, ...
    par) - lStar);
fprintf('%.10g\n', loss(nStar + 1, hStar, kStar, ...
    par) - lStar);
fprintf('%.10g\n', loss(nStar, hStar - 0.1, ...
    kStar, par) - lStar);
fprintf('%.10g\n', loss(nStar, hStar + 0.1, ...
    kStar, par) - lStar);
fprintf('%.10g\n', loss(nStar, hStar, ...
    kStar - 0.05, par) - lStar);
fprintf('%.10g\n', loss(nStar, hStar, ...
    kStar + 0.05, par) - lStar);
convMet = metrics(5, 1, 3, par);
fprintf('%.10g\n', kStar < 3);
fprintf('%.10g\n', lStar < bench(1, 4));
fprintf('%.10g\n', lStar < bench(2, 4));
fprintf('%.10g\n', met(1) > convMet(1));
fprintf('%.10g\n', met(3) > convMet(3));
for blk = 1:4
    flag = 1;
    for i = 2:4
        if blk == 2
            if sensL(blk, i) >= sensL(blk, i - 1)
                flag = 0;
            end
        else
            if sensL(blk, i) <= sensL(blk, i - 1)
                flag = 0;
            end
        end
    end
    fprintf('%.10g\n', flag);
end

function m = metrics(n, h, k, par)
    % alpha beta power tau s ET fa samp pen fix
    lam = par(1);
    alpha = 2 * normcdf(-k);
    beta = normcdf(k - par(2) * sqrt(n)) ...
        - normcdf(-k - par(2) * sqrt(n));
    power = 1 - beta;
    lh = lam * h;
    tau = (1 - (1 + lh) * exp(-lh)) ...
        / (lam * (1 - exp(-lh)));
    s = h / power - tau + par(8);
    et = 1 / lam + s;
    fa = alpha * exp(-lh) / (1 - exp(-lh));
    samp = (par(4) + par(5) * n) / h;
    pen = par(3) * s / et;
    fix = (par(6) + par(7) * fa) / et;
    m = [alpha, beta, power, tau, s, et, fa, ...
        samp, pen, fix];
end

function l = loss(n, h, k, par)
    m = metrics(n, h, k, par);
    l = m(8) + m(9) + m(10);
end

function des = optDesign(par, nFix, hFix, kFix)
    % Grid optimum; a zero fix argument means free.
    % Returns [n, h, k, L].  Vectorised over k.
    if kFix > 0
        kVec = kFix;
    else
        kVec = 1:0.05:3.5;
    end
    alphaVec = 2 * normcdf(-kVec);
    if nFix > 0
        nVec = nFix;
    else
        nVec = 1:20;
    end
    if hFix > 0
        hVec = hFix;
    else
        hVec = 0.2:0.1:6;
    end
    lam = par(1);
    bestL = 1e30;
    bestN = 0;
    bestH = 0;
    bestK = 0;
    for ni = 1:length(nVec)
        n = nVec(ni);
        betaVec = normcdf(kVec - par(2) * sqrt(n)) ...
            - normcdf(-kVec - par(2) * sqrt(n));
        for hi = 1:length(hVec)
            h = hVec(hi);
            lh = lam * h;
            tau = (1 - (1 + lh) * exp(-lh)) ...
                / (lam * (1 - exp(-lh)));
            sVec = h ./ (1 - betaVec) - tau + par(8);
            faVec = alphaVec * exp(-lh) ...
                / (1 - exp(-lh));
            lVec = (par(4) + par(5) * n) / h ...
                + (par(3) * sVec + par(6) ...
                + par(7) * faVec) ./ (1 / lam + sVec);
            [lv, ki] = min(lVec);
            if lv < bestL
                bestL = lv;
                bestN = n;
                bestH = h;
                bestK = kVec(ki);
            end
        end
    end
    des = [bestN, bestH, bestK, bestL];
end
