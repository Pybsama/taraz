% Survival analysis: how long machines
% live when some are still running --
% Kaplan-Meier curves, the log-rank test
% and a Cox proportional-hazards model
% for two suppliers under different load
% and temperature, what the better
% supplier is worth under warranty, and
% how the whole apparatus breaks when
% hazards cross.  The course set had
% reliability allocation, burn-in,
% preventive maintenance and delay-time
% inspection, but no censored-data
% workflow: no Kaplan-Meier estimator,
% no Greenwood interval, no Cox partial
% likelihood, no proportional-hazards
% check.  This is it.
%
% References: Kaplan and Meier (1958),
% JASA 53, 457-481; Cox (1972),
% "Regression models and life tables",
% JRSS B 34, 187-202; Breslow (1972)
% for the baseline hazard; Schoenfeld
% (1982) for the residuals; Klein and
% Moeschberger, Survival Analysis, for
% RMST and the log-rank variance.
%
% Model (synthetic teaching values).
% 60 machines, 30 from supplier A and 30
% from supplier B, followed up to 36
% months; 45 failed and 15 were still
% running (right-censored) at last
% contact.  Covariates: supplier B
% (0/1), high load (0/1) and a
% standardised temperature deviation.
% The data were generated from a Weibull
% proportional-hazards law (shape 1.6,
% scale 26 months, true log hazard
% ratios -0.65, 0.85, 0.45) so the
% witness can check recovery; the
% script itself assumes none of that.
% Failure under warranty costs 4500,
% warranty horizon 24 months, supplier
% B asks a price premium of 600.
%
% Headline.  The crude comparison hides
% B's advantage: B's machines ran under
% heavier load (53.3% high load against
% A's 43.3%) and hotter (mean deviation
% 0.033 against -0.067).  Kaplan-Meier
% survival at 24 months is 0.3545 for A
% and 0.4667 for B, medians 18.0 and
% 22.1 months, restricted mean life to
% 36 months 20.08 against 22.43 (gain
% 2.34 months), yet the log-rank test
% gives Z = 0.831, p = 0.406: on crude
% curves alone the suppliers look
% alike.  Adjusting for load and
% temperature, the Cox model gives
% hazard ratios 0.559 for B (p = 0.063),
% 2.670 for high load (p = 0.0021) and
% 1.747 per unit temperature deviation
% (p = 0.0036), likelihood-ratio
% chi2 = 22.82 on 3 df, concordance
% 0.698.  A low-load B machine at mean
% temperature has predicted survival
% 0.6689 at 24 months against 0.4868
% for A, median 33.2 against 23.5
% months; expected warranty cost per
% machine 1490 against 2310, a saving
% of 819 that covers the 600 premium.
% The premium breaks even if a warranty
% failure costs at least 3295, if B's
% hazard ratio is at most 0.664, and
% B's advantage is exactly erased if
% its machines run 1.044 temperature
% units hotter.  Naive summaries that
% ignore censoring mislead in both
% directions: mean observed time 19.14
% (A) against 21.75 (B) understates
% both lives, and the raw failed
% fractions 0.767 against 0.733 suggest
% near-parity where the adjusted hazard
% differs by 44%.
%
% Proportional hazards, checked.  On
% this data the assumption holds up:
% Schoenfeld-residual correlations with
% time are -0.086, 0.031 and -0.028, and
% B's log hazard ratio fitted on the
% first 12 months (-0.224, HR 0.800, 13
% events) and on the 47 machines still
% running at 12 months (-0.728, HR
% 0.483, 32 events) brackets the pooled
% -0.582 without sign change.
%
% The honest failure.  Two other
% suppliers break the apparatus: C dies
% young or lives long (Weibull shape
% 0.65, scale 55; infant mortality),
% D wears out on schedule (shape 2.8,
% scale 34).  Their hazards cross at
% 14.90 months and their survival
% curves at 29.40.  At 12 months D is
% far better (survival 0.9473 against
% 0.6895, expected warranty cost 237
% against 1397); at 36 months C is
% better (0.4680 against 0.3093, failed
% fractions 0.532 against 0.691); yet
% restricted mean life to 36 months
% still favours D, 27.80 against 23.18,
% and only by 60 months does C lead on
% RMST too, 32.85 against 30.25.  No
% single hazard ratio describes this
% pair -- HR(D/C) runs from 0.141 at 6
% months to 19.97 at 60 -- and a Cox
% fit would report one averaged number
% whose sign depends on follow-up
% length and censoring, not on the
% machines.  Extrapolating a
% Kaplan-Meier plateau past follow-up
% is the same error in miniature:
% holding S(36) flat to 60 months
% overstates survival by 0.121 for C
% and 0.302 for D.
%
% Printed stream, in order: parameters
% (N, nA, nB, events, censored,
% follow-up, warranty horizon, failure
% cost, premium); Kaplan-Meier rows
% (t, S_A, SE_A, CI lo/hi A, at risk A,
% S_B, SE_B, CI lo/hi B, at risk B,
% S_B - S_A) for t = 0:6:36; summary
% (median A/B, RMST36 A/B and gain,
% RMST24 A/B, events and censored by
% supplier, naive mean time A/B, raw
% failed fraction A/B, mean time of
% failures only A/B, high-load share
% A/B, mean temperature A/B); log-rank
% (O_A, E_A, O_B, E_B, variance, Z,
% chi2, p); Cox (beta, SE, HR, CI lo,
% CI hi, z, p for the three covariates,
% log-likelihood, null log-likelihood,
% LR chi2, LR p, AIC, concordance,
% comparable pairs, Newton iterations);
% Breslow baseline rows (t, H0(t),
% S0(t)) for t = 0:6:36; predicted
% profiles A/B x low/high load at mean
% temperature (S(12), S(24), S(36),
% median, warranty failures per 100,
% warranty cost per machine);
% proportional-hazards check
% (Schoenfeld correlations x3, early
% beta_B, HR, events, late beta_B, HR,
% events, machines at landmark);
% crossing-hazard failure (shape/scale
% of C and D; rows t, S_C, S_D, h_C,
% h_D, HR(D/C) for t = 6..60; hazard
% and survival crossing times, medians,
% RMST 24/36/60 for C and D, 12-month
% warranty costs, failed fraction at
% 36, plateau-extrapolation overstate-
% ment at 60, RMST gains D-C at 36 and
% 60); break-evens (justified premium,
% break-even failure cost, break-even
% HR_B, temperature offset erasing B);
% HR_B sweep rows (HR, S_B(24), warranty
% saving) for HR in [0.3 0.5 0.7 1.0];
% eight flags.

t = [10.9, 14, 5.5, 23.1, 18, 30.2, 36, 15.4, 12.8, 26.7, ...
    19.8, 36, 26.3, 10.3, 10.3, 24.6, 36, 8.7, 14.4, 16.1, ...
    20.8, 14.2, 4.2, 27.2, 17.8, 16.4, 30.7, 23.5, 22.3, 2, ...
    36, 36, 14, 5.9, 0.2, 32, 28.1, 6.3, 34.2, 22.1, ...
    31, 10.7, 3.9, 17.9, 36, 33, 20.5, 13, 25.5, 21, ...
    20.6, 33.2, 8.5, 36, 24.6, 19.6, 16.3, 26.9, 13.6, 26];
ev = [1, 1, 1, 1, 1, 0, 0, 1, 1, 1, ...
    1, 0, 1, 1, 1, 1, 0, 1, 1, 1, ...
    0, 1, 1, 1, 1, 1, 0, 1, 0, 1, ...
    0, 0, 1, 1, 1, 0, 0, 1, 1, 1, ...
    1, 1, 1, 1, 0, 0, 1, 1, 1, 1, ...
    1, 1, 1, 0, 1, 1, 1, 1, 1, 0];
load = [0, 0, 1, 1, 0, 0, 0, 0, 1, 0, ...
    0, 0, 0, 1, 1, 1, 0, 1, 1, 0, ...
    0, 1, 0, 0, 1, 1, 0, 1, 0, 1, ...
    0, 0, 1, 1, 0, 1, 0, 1, 1, 0, ...
    1, 1, 1, 1, 0, 1, 1, 0, 1, 0, ...
    0, 0, 1, 0, 1, 0, 1, 0, 1, 0];
temp = [0.39, -1.31, 0.05, -0.77, 0.61, -1.63, -0.73, 0.57, 0.93, -1.73, ...
    -0.4, 0.26, -0.49, 1.27, -0.95, 0.28, -0.84, 1.12, -0.02, -0.3, ...
    -1.37, 1.35, 0.6, 0.6, 0.91, 0.28, -0.51, -0.64, -0.64, 1.1, ...
    -1.17, -0.48, -0.26, 0.18, 0.46, -1, -1.38, 0, 0.97, 0.61, ...
    0.17, -0.25, 0.23, -0.19, 0.65, -0.64, 0.11, -0.09, 0.43, 0.18, ...
    2.04, 1.2, 1.2, -1.63, -0.27, -0.49, 0.43, -1.82, 0.94, 0.85];

grp = [zeros(1, 30), ones(1, 30)];
X = [grp', load', temp'];
n = length(t);
failCost = 4500;
premium = 600;
fprintf('%.10g\n', n);
fprintf('%.10g\n', sum(grp == 0));
fprintf('%.10g\n', sum(grp == 1));
fprintf('%.10g\n', sum(ev));
fprintf('%.10g\n', n - sum(ev));
fprintf('%.10g\n', 36);
fprintf('%.10g\n', 24);
fprintf('%.10g\n', failCost);
fprintf('%.10g\n', premium);

% Kaplan-Meier rows.
grid = [0, 6, 12, 18, 24, 30, 36];
kmA = zeros(7, 5);
kmB = zeros(7, 5);
for j = 1:7
    ra = kmRow(t, ev, grp, 0, grid(j));
    rb = kmRow(t, ev, grp, 1, grid(j));
    for k = 1:5
        kmA(j, k) = ra(k);
        kmB(j, k) = rb(k);
    end
    fprintf('%.10g\n', grid(j));
    for k = 1:5
        fprintf('%.10g\n', ra(k));
    end
    for k = 1:5
        fprintf('%.10g\n', rb(k));
    end
    fprintf('%.10g\n', rb(1) - ra(1));
end

% Summary and naive summaries.
medA = kmMedian(t, ev, grp, 0);
medB = kmMedian(t, ev, grp, 1);
rmA = rmst(t, ev, grp, 0, 36);
rmB = rmst(t, ev, grp, 1, 36);
fprintf('%.10g\n', medA);
fprintf('%.10g\n', medB);
fprintf('%.10g\n', rmA);
fprintf('%.10g\n', rmB);
fprintf('%.10g\n', rmB - rmA);
fprintf('%.10g\n', rmst(t, ev, grp, 0, 24));
fprintf('%.10g\n', rmst(t, ev, grp, 1, 24));
fprintf('%.10g\n', grpCount(ev, grp, 0, 1));
fprintf('%.10g\n', grpCount(ev, grp, 0, 0));
fprintf('%.10g\n', grpCount(ev, grp, 1, 1));
fprintf('%.10g\n', grpCount(ev, grp, 1, 0));
fprintf('%.10g\n', grpMean(t, grp, 0));
fprintf('%.10g\n', grpMean(t, grp, 1));
fprintf('%.10g\n', grpCount(ev, grp, 0, 1) ...
    / sum(grp == 0));
fprintf('%.10g\n', grpCount(ev, grp, 1, 1) ...
    / sum(grp == 1));
fprintf('%.10g\n', failMean(t, ev, grp, 0));
fprintf('%.10g\n', failMean(t, ev, grp, 1));
fprintf('%.10g\n', grpMean(load, grp, 0));
fprintf('%.10g\n', grpMean(load, grp, 1));
fprintf('%.10g\n', grpMean(temp, grp, 0));
fprintf('%.10g\n', grpMean(temp, grp, 1));

% Log-rank test.
lr = logRank(t, ev, grp);
for k = 1:8
    fprintf('%.10g\n', lr(k));
end

% Cox proportional hazards, Newton.
fit = coxFit(t, ev, X);
beta = [fit(1); fit(2); fit(3)];
se = [fit(4); fit(5); fit(6)];
for k = 1:3
    fprintf('%.10g\n', beta(k));
end
for k = 1:3
    fprintf('%.10g\n', se(k));
end
for k = 1:3
    fprintf('%.10g\n', exp(beta(k)));
end
for k = 1:3
    fprintf('%.10g\n', exp(beta(k) ...
        - 1.959964 * se(k)));
end
for k = 1:3
    fprintf('%.10g\n', exp(beta(k) ...
        + 1.959964 * se(k)));
end
for k = 1:3
    fprintf('%.10g\n', beta(k) / se(k));
end
for k = 1:3
    fprintf('%.10g\n', 2 * (1 ...
        - normcdf(abs(beta(k) / se(k)))));
end
ll = fit(7);
ll0 = nullLogLik(t, ev);
lrChi = 2 * (ll - ll0);
fprintf('%.10g\n', ll);
fprintf('%.10g\n', ll0);
fprintf('%.10g\n', lrChi);
fprintf('%.10g\n', 1 - gammainc(lrChi / 2, ...
    3 / 2));
fprintf('%.10g\n', -2 * ll + 2 * 3);
conc = concordance(t, ev, X, beta);
fprintf('%.10g\n', conc(1));
fprintf('%.10g\n', conc(2));
fprintf('%.10g\n', fit(8));

% Breslow baseline hazard.
for j = 1:7
    h0 = baseHaz(t, ev, X, beta, grid(j));
    fprintf('%.10g\n', grid(j));
    fprintf('%.10g\n', h0);
    fprintf('%.10g\n', exp(-h0));
end

% Predicted profiles at mean temperature.
profGrp = [0, 0, 1, 1];
profLoad = [0, 1, 0, 1];
profS24 = zeros(1, 4);
for j = 1:4
    xb = beta(1) * profGrp(j) ...
        + beta(2) * profLoad(j);
    s12 = exp(-baseHaz(t, ev, X, beta, 12) ...
        * exp(xb));
    s24 = exp(-baseHaz(t, ev, X, beta, 24) ...
        * exp(xb));
    s36 = exp(-baseHaz(t, ev, X, beta, 36) ...
        * exp(xb));
    profS24(j) = s24;
    fprintf('%.10g\n', s12);
    fprintf('%.10g\n', s24);
    fprintf('%.10g\n', s36);
    fprintf('%.10g\n', profMedian(t, ev, X, ...
        beta, xb));
    fprintf('%.10g\n', 100 * (1 - s24));
    fprintf('%.10g\n', failCost * (1 - s24));
end

% Proportional-hazards check.
for k = 1:3
    fprintf('%.10g\n', schoenCorr(t, ev, X, ...
        beta, k));
end
tE = zeros(1, n);
evE = zeros(1, n);
for i = 1:n
    if t(i) <= 12
        tE(i) = t(i);
        evE(i) = ev(i);
    else
        tE(i) = 12;
        evE(i) = 0;
    end
end
fitE = coxFit(tE, evE, X);
fprintf('%.10g\n', fitE(1));
fprintf('%.10g\n', exp(fitE(1)));
fprintf('%.10g\n', sum(evE));
nL = 0;
for i = 1:n
    if t(i) > 12
        nL = nL + 1;
    end
end
tL = zeros(1, nL);
evL = zeros(1, nL);
XL = zeros(nL, 3);
cnt = 0;
for i = 1:n
    if t(i) > 12
        cnt = cnt + 1;
        tL(cnt) = t(i) - 12;
        evL(cnt) = ev(i);
        for k = 1:3
            XL(cnt, k) = X(i, k);
        end
    end
end
fitL = coxFit(tL, evL, XL);
fprintf('%.10g\n', fitL(1));
fprintf('%.10g\n', exp(fitL(1)));
fprintf('%.10g\n', sum(evL));
fprintf('%.10g\n', nL);

% Honest failure: crossing hazards.
kC = 0.65;
etaC = 55;
kD = 2.8;
etaD = 34;
fprintf('%.10g\n', kC);
fprintf('%.10g\n', etaC);
fprintf('%.10g\n', kD);
fprintf('%.10g\n', etaD);
ct = [6, 12, 18, 24, 30, 36, 48, 60];
for j = 1:8
    tt = ct(j);
    fprintf('%.10g\n', tt);
    fprintf('%.10g\n', weibS(tt, kC, etaC));
    fprintf('%.10g\n', weibS(tt, kD, etaD));
    fprintf('%.10g\n', weibH(tt, kC, etaC));
    fprintf('%.10g\n', weibH(tt, kD, etaD));
    fprintf('%.10g\n', weibH(tt, kD, etaD) ...
        / weibH(tt, kC, etaC));
end
% Hazard crossing by bisection.
lo = 1;
hi = 60;
for it = 1:60
    mid = (lo + hi) / 2;
    if weibH(mid, kD, etaD) ...
            < weibH(mid, kC, etaC)
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);
% Survival crossing by bisection.
lo = 20;
hi = 40;
for it = 1:60
    mid = (lo + hi) / 2;
    if weibS(mid, kD, etaD) ...
            > weibS(mid, kC, etaC)
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);
fprintf('%.10g\n', etaC * log(2)^(1 / kC));
fprintf('%.10g\n', etaD * log(2)^(1 / kD));
rm24C = weibRMST(24, kC, etaC);
rm24D = weibRMST(24, kD, etaD);
rm36C = weibRMST(36, kC, etaC);
rm36D = weibRMST(36, kD, etaD);
rm60C = weibRMST(60, kC, etaC);
rm60D = weibRMST(60, kD, etaD);
fprintf('%.10g\n', rm24C);
fprintf('%.10g\n', rm24D);
fprintf('%.10g\n', rm36C);
fprintf('%.10g\n', rm36D);
fprintf('%.10g\n', rm60C);
fprintf('%.10g\n', rm60D);
fprintf('%.10g\n', failCost ...
    * (1 - weibS(12, kC, etaC)));
fprintf('%.10g\n', failCost ...
    * (1 - weibS(12, kD, etaD)));
fprintf('%.10g\n', 1 - weibS(36, kC, etaC));
fprintf('%.10g\n', 1 - weibS(36, kD, etaD));
fprintf('%.10g\n', weibS(36, kC, etaC) ...
    - weibS(60, kC, etaC));
fprintf('%.10g\n', weibS(36, kD, etaD) ...
    - weibS(60, kD, etaD));
fprintf('%.10g\n', rm36D - rm36C);
fprintf('%.10g\n', rm60D - rm60C);

% Break-evens and HR sweep.
saving = (profS24(3) - profS24(1)) * failCost;
fprintf('%.10g\n', saving);
fprintf('%.10g\n', premium ...
    / (profS24(3) - profS24(1)));
h024 = baseHaz(t, ev, X, beta, 24);
lo = 0.01;
hi = 1;
for it = 1:60
    mid = (lo + hi) / 2;
    if (exp(-h024 * mid) - profS24(1)) ...
            * failCost > premium
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', (lo + hi) / 2);
fprintf('%.10g\n', -beta(1) / beta(3));
hrs = [0.3, 0.5, 0.7, 1.0];
for j = 1:4
    sb = exp(-h024 * hrs(j));
    fprintf('%.10g\n', hrs(j));
    fprintf('%.10g\n', sb);
    fprintf('%.10g\n', (sb - profS24(1)) ...
        * failCost);
end

% Flags.
fprintf('%.10g\n', kmA(3, 1) > kmA(5, 1) ...
    && kmA(5, 1) > kmA(7, 1) ...
    && kmB(3, 1) > kmB(5, 1) ...
    && kmB(5, 1) > kmB(7, 1));
fprintf('%.10g\n', rmB > rmA && medB > medA);
fprintf('%.10g\n', exp(beta(1)) < 1 ...
    && exp(beta(2)) > 1 ...
    && exp(beta(3)) > 1);
fprintf('%.10g\n', 1 - gammainc(lrChi / 2, ...
    3 / 2) < 0.001);
fprintf('%.10g\n', conc(1) > 0.65);
fprintf('%.10g\n', saving > premium);
fprintf('%.10g\n', weibS(12, kD, etaD) ...
    > weibS(12, kC, etaC) ...
    && weibS(36, kC, etaC) ...
    > weibS(36, kD, etaD));
fprintf('%.10g\n', abs(grpCount(ev, grp, 0, 1) ...
    / sum(grp == 0) ...
    - grpCount(ev, grp, 1, 1) ...
    / sum(grp == 1)) < 0.05 ...
    && exp(beta(1)) < 0.6);

function ets = eventTimes(t, ev)
    % Sorted distinct event times.
    ets = unique(t(ev == 1));
end

function out = kmRow(t, ev, grp, g, tt)
    % Kaplan-Meier S(tt) in group g with
    % Greenwood SE and log-log 95% CI.
    ets = eventTimes(t, ev);
    s = 1;
    gsum = 0;
    for j = 1:length(ets)
        if ets(j) <= tt
            risk = sum((grp == g) ...
                .* (t >= ets(j)));
            d = sum((grp == g) ...
                .* (t == ets(j)) .* (ev == 1));
            if d > 0
                s = s * (1 - d / risk);
                gsum = gsum + d ...
                    / (risk * (risk - d));
            end
        end
    end
    se = s * sqrt(gsum);
    if s >= 1
        lo = 1;
        hi = 1;
    else
        theta = log(-log(s));
        st = sqrt(gsum) / abs(log(s));
        lo = exp(-exp(theta + 1.959964 * st));
        hi = exp(-exp(theta - 1.959964 * st));
    end
    riskNow = sum((grp == g) .* (t >= tt));
    if tt == 0
        riskNow = sum(grp == g);
    end
    out = [s; se; lo; hi; riskNow];
end

function out = kmCurve(t, ev, grp, g)
    % Packed [m; event times; S at each]
    % in one pass over distinct times.
    ets = eventTimes(t, ev);
    m = length(ets);
    surv = zeros(m, 1);
    s = 1;
    for j = 1:m
        risk = sum((grp == g) ...
            .* (t >= ets(j)));
        d = sum((grp == g) ...
            .* (t == ets(j)) .* (ev == 1));
        if d > 0
            s = s * (1 - d / risk);
        end
        surv(j) = s;
    end
    out = [m; ets(:); surv];
end

function v = kmMedian(t, ev, grp, g)
    curve = kmCurve(t, ev, grp, g);
    m = curve(1);
    v = -1;
    for j = 1:m
        if curve(1 + m + j) <= 0.5 && v < 0
            v = curve(1 + j);
        end
    end
end

function v = rmst(t, ev, grp, g, tau)
    % Area under the KM step curve to tau.
    curve = kmCurve(t, ev, grp, g);
    m = curve(1);
    v = 0;
    prev = 0;
    sPrev = 1;
    for j = 1:m
        tj = curve(1 + j);
        if tj <= tau
            v = v + sPrev * (tj - prev);
            sPrev = curve(1 + m + j);
            prev = tj;
        end
    end
    v = v + sPrev * (tau - prev);
end

function v = grpCount(ev, grp, g, val)
    v = sum((grp == g) .* (ev == val));
end

function v = grpMean(x, grp, g)
    v = sum(x .* (grp == g)) / sum(grp == g);
end

function v = failMean(t, ev, grp, g)
    v = sum(t .* (grp == g) .* (ev == 1)) ...
        / sum((grp == g) .* (ev == 1));
end

function out = logRank(t, ev, grp)
    ets = eventTimes(t, ev);
    oA = 0;
    eA = 0;
    oB = 0;
    eB = 0;
    var = 0;
    for j = 1:length(ets)
        nAll = sum(t >= ets(j));
        nA = sum((grp == 0) .* (t >= ets(j)));
        d = sum((t == ets(j)) .* (ev == 1));
        dA = sum((grp == 0) ...
            .* (t == ets(j)) .* (ev == 1));
        nB = nAll - nA;
        oA = oA + dA;
        oB = oB + (d - dA);
        eA = eA + d * nA / nAll;
        eB = eB + d * nB / nAll;
        if nAll > 1
            var = var + nA * nB * d ...
                * (nAll - d) ...
                / (nAll * nAll * (nAll - 1));
        end
    end
    z = (oA - eA) / sqrt(var);
    out = [oA; eA; oB; eB; var; z; z^2; ...
        2 * (1 - normcdf(abs(z)))];
end

function out = coxStats(t, ev, X, beta)
    % Partial log-likelihood (Breslow
    % ties), gradient and observed
    % information, packed as
    % [ll; grad(3); info rows].
    ets = eventTimes(t, ev);
    xb = X * beta;
    w = exp(xb);
    tc = t';
    evc = ev';
    ll = 0;
    grad = zeros(3, 1);
    info = zeros(3, 3);
    for j = 1:length(ets)
        wr = w .* (tc >= ets(j));
        s0 = sum(wr);
        s1 = X' * wr;
        s2 = X' * (X .* wr);
        em = (tc == ets(j)) .* (evc == 1);
        d = sum(em);
        ll = ll + sum(xb .* em) - d * log(s0);
        grad = grad + X' * em - d * s1 / s0;
        info = info + d * (s2 / s0 ...
            - (s1 * s1') / (s0 * s0));
    end
    out = [ll; grad; info(1, 1); info(1, 2); ...
        info(1, 3); info(2, 1); info(2, 2); ...
        info(2, 3); info(3, 1); info(3, 2); ...
        info(3, 3)];
end

function out = coxFit(t, ev, X)
    % Newton-Raphson, fixed 10 iterations
    % (converged long before; fixed count
    % keeps the printed stream exact).
    beta = zeros(3, 1);
    for it = 1:10
        st = coxStats(t, ev, X, beta);
        grad = [st(2); st(3); st(4)];
        info = [st(5), st(6), st(7); ...
            st(8), st(9), st(10); ...
            st(11), st(12), st(13)];
        beta = beta + info \ grad;
    end
    st = coxStats(t, ev, X, beta);
    info = [st(5), st(6), st(7); ...
        st(8), st(9), st(10); ...
        st(11), st(12), st(13)];
    cov = info \ eye(3);
    out = [beta; sqrt(cov(1, 1)); ...
        sqrt(cov(2, 2)); sqrt(cov(3, 3)); ...
        st(1); 10];
end

function v = nullLogLik(t, ev)
    ets = eventTimes(t, ev);
    v = 0;
    for j = 1:length(ets)
        risk = sum(t >= ets(j));
        d = sum((t == ets(j)) .* (ev == 1));
        v = v - d * log(risk);
    end
end

function v = baseHaz(t, ev, X, beta, tt)
    % Breslow cumulative baseline hazard.
    ets = eventTimes(t, ev);
    w = exp(X * beta);
    v = 0;
    for j = 1:length(ets)
        if ets(j) <= tt
            s0 = sum(w .* (t' >= ets(j)));
            d = sum((t == ets(j)) ...
                .* (ev == 1));
            v = v + d / s0;
        end
    end
end

function v = profMedian(t, ev, X, beta, xb)
    % First event time where predicted
    % survival falls to 0.5; cumulative
    % baseline hazard in one pass.
    ets = eventTimes(t, ev);
    w = exp(X * beta);
    h0 = 0;
    v = -1;
    for j = 1:length(ets)
        s0 = sum(w .* (t' >= ets(j)));
        d = sum((t == ets(j)) .* (ev == 1));
        h0 = h0 + d / s0;
        if exp(-h0 * exp(xb)) <= 0.5 && v < 0
            v = ets(j);
        end
    end
end

function v = concordance(t, ev, X, beta)
    n = length(t);
    score = (X * beta)';
    conc = 0;
    comp = 0;
    for i = 1:n
        if ev(i) == 1
            for j = 1:n
                if t(j) > t(i)
                    comp = comp + 1;
                    if score(i) > score(j)
                        conc = conc + 1;
                    elseif score(i) == score(j)
                        conc = conc + 0.5;
                    end
                end
            end
        end
    end
    v = [conc / comp; comp];
end

function v = schoenCorr(t, ev, X, beta, k)
    % Correlation of Schoenfeld residuals
    % for covariate k with event time.
    n = length(t);
    w = exp(X * beta);
    res = zeros(1, n);
    ets = zeros(1, n);
    cnt = 0;
    for i = 1:n
        if ev(i) == 1
            wr = w .* (t' >= t(i));
            cnt = cnt + 1;
            res(cnt) = X(i, k) ...
                - sum(wr .* X(:, k)) / sum(wr);
            ets(cnt) = t(i);
        end
    end
    res = res(1:cnt);
    ets = ets(1:cnt);
    mr = mean(res);
    mt = mean(ets);
    num = sum((res - mr) .* (ets - mt));
    dr = sum((res - mr).^2);
    dt2 = sum((ets - mt).^2);
    v = num / sqrt(dr * dt2);
end

function v = weibS(tt, k, eta)
    v = exp(-(tt / eta)^k);
end

function v = weibH(tt, k, eta)
    v = (k / eta) * (tt / eta)^(k - 1);
end

function v = weibRMST(tau, k, eta)
    % Trapezoidal integral of S to tau.
    tt = 0:0.005:tau;
    v = trapz(tt, exp(-(tt / eta).^k));
end
