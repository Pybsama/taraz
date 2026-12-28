% Multivariate quality control: Hotelling T^2 chart for
% individual observations, Phase I + Phase II (Montgomery,
% Introduction to Statistical Quality Control, ch. 11).
%
% Two correlated quality characteristics of a machined
% shaft: x1 = diameter (mm, nominal 25) and x2 = hardness
% (HRC, nominal 60); in control they move together
% (sample correlation about 0.82 after cleaning). The
% data are explicit matrices below, not random draws, so
% the script and its independent witness see exactly the
% same numbers with no seeding convention to agree on.
% Phase I has n = 25 retrospective observations; two of
% them are planted faults: observation 8 is a gross shift
% of both characteristics upward, observation 19 breaks
% the correlation (diameter high, hardness low) while
% staying inside both univariate limits. Phase II has
% m = 10 new observations monitored against the cleaned
% Phase I estimates; observation 4 is another correlation
% break and observation 8 another gross shift.
%
% Phase I (parameters estimated from the same n points,
% retrospective): T_i^2 = (x_i - xbar)' S^-1 (x_i - xbar)
% with S the sample covariance (denominator n-1), and
%   UCL = ((n-1)^2/n) * Beta_{1-alpha}(p/2, (n-p-1)/2)
% because T_i^2 / ((n-1)^2/n) follows that Beta law.
% Signalled points are removed, xbar and S re-estimated
% from the survivors, and the chart redrawn with the
% smaller n until no point signals.
%
% Phase II (new point, parameters estimated from the
% cleaned Phase I sample of size n): 
%   UCL = p (n+1) (n-1) / (n^2 - n p) * F_{1-alpha}(p, n-p)
% The chi-square limit chi2_{1-alpha}(p) is the large-n,
% known-parameter approximation and is printed for
% comparison: with n = 23 it is materially tighter than
% the exact F limit, so using it would over-signal.
% alpha = 0.005 throughout. The univariate comparison is
% a pair of Shewhart charts xbar_j +- 3 s_j on the cleaned
% estimates; two charts at 3 sigma have familywise false
% alarm about 2*0.0027 = 0.0054, close to alpha, so the
% comparison is roughly fair.
%
% Diagnosis of the signalled Phase II point uses the MYT
% decomposition: with standardised marginals z1, z2 and
% correlation r,
%   T^2 = z1^2 + ((z2 - r z1)/sqrt(1-r^2))^2
%       = z2^2 + ((z1 - r z2)/sqrt(1-r^2))^2,
% i.e. each ordering splits T^2 into one marginal term
% and one conditional term (the second characteristic
% given the first). If the conditional terms dominate,
% neither characteristic is extreme on its own; the
% relationship between them is what broke.
%
% Printed values, in order: n; p; alpha; the Phase I data
% row by row (25 rows of 2); the Phase II data row by row
% (10 rows of 2). Phase I first pass: xbar (2); S row by
% row (4); correlation r; Beta UCL; then for each of the
% 25 points its T^2 and signal flag (1 = above UCL);
% number of signals; the signalled indices. Cleaned
% re-estimation: surviving n; xbar (2); S row by row (4);
% r; Beta UCL at the smaller n; largest T^2 among the
% survivors; number of signals on the redrawn chart; T^2
% of each removed point under the cleaned estimates.
% Phase II: F UCL; chi-square approximate UCL; univariate
% limits LCL1, UCL1, LCL2, UCL2; then for each of the 10
% points its T^2, T^2 signal flag, standardised marginals
% z1 and z2, and univariate signal flag (either chart
% outside its limits); counts of T^2 signals, univariate
% signals, T^2-only, univariate-only, both, neither.
% Finally the MYT diagnosis of the signalled Phase II
% point: its index; T^2; z1^2; conditional term 2 given
% 1; z2^2; conditional term 1 given 2; the two conditional
% shares of T^2 in percent.
X = [24.95 59.93;
     24.97 57.55;
     25.03 60.60;
     24.98 58.86;
     25.03 58.51;
     24.94 56.87;
     24.98 58.64;
     25.19 67.00;
     24.98 58.35;
     24.98 60.31;
     25.08 61.74;
     25.01 59.21;
     25.10 63.84;
     25.06 60.93;
     25.05 62.98;
     24.97 58.21;
     25.02 61.49;
     24.98 58.57;
     25.10 57.40;
     25.03 60.41;
     24.98 59.30;
     25.00 57.80;
     25.05 61.32;
     25.06 63.47;
     25.00 58.94];
Y = [25.10 61.58;
     24.95 58.79;
     25.00 60.62;
     25.09 57.80;
     24.95 58.59;
     25.00 61.73;
     25.07 63.30;
     25.16 66.00;
     24.95 60.22;
     25.05 60.68];
n = 25;
p = 2;
m = 10;
alpha = 0.005;

pr(n); pr(p); pr(alpha);
for i = 1:n
    pr(X(i, 1)); pr(X(i, 2));
end
for i = 1:m
    pr(Y(i, 1)); pr(Y(i, 2));
end

% Phase I, first pass: estimates from all n points.
xbar = mean(X);
S = cov(X);
r = S(1, 2) / sqrt(S(1, 1) * S(2, 2));
ucl1 = ((n - 1) ^ 2 / n) * betainv(1 - alpha, p / 2, ...
                                   (n - p - 1) / 2);
T2 = t2_values(X, xbar, S);
flag = T2 > ucl1;
pr(xbar(1)); pr(xbar(2));
for a = 1:p
    for b = 1:p
        pr(S(a, b));
    end
end
pr(r);
pr(ucl1);
for i = 1:n
    pr(T2(i));
    pr(flag(i));
end
sig = find(flag);
pr(numel(sig));
for i = 1:numel(sig)
    pr(sig(i));
end

% Remove signalled points, re-estimate, redraw the chart.
keep = ~flag;
Xc = X(keep, :);
nc = sum(keep);
xbarc = mean(Xc);
Sc = cov(Xc);
rc = Sc(1, 2) / sqrt(Sc(1, 1) * Sc(2, 2));
uclc = ((nc - 1) ^ 2 / nc) * betainv(1 - alpha, p / 2, ...
                                     (nc - p - 1) / 2);
T2c = t2_values(Xc, xbarc, Sc);
T2_removed = t2_values(X(sig, :), xbarc, Sc);
pr(nc);
pr(xbarc(1)); pr(xbarc(2));
for a = 1:p
    for b = 1:p
        pr(Sc(a, b));
    end
end
pr(rc);
pr(uclc);
pr(max(T2c));
pr(sum(T2c > uclc));
for i = 1:numel(sig)
    pr(T2_removed(i));
end

% Phase II: new points against the cleaned estimates.
ucl_f = p * (nc + 1) * (nc - 1) / (nc ^ 2 - nc * p) ...
        * finv(1 - alpha, p, nc - p);
ucl_chi2 = chi2inv(1 - alpha, p);
s1 = sqrt(Sc(1, 1));
s2 = sqrt(Sc(2, 2));
pr(ucl_f);
pr(ucl_chi2);
pr(xbarc(1) - 3 * s1); pr(xbarc(1) + 3 * s1);
pr(xbarc(2) - 3 * s2); pr(xbarc(2) + 3 * s2);
T2y = t2_values(Y, xbarc, Sc);
n_t2 = 0; n_univ = 0; n_t2_only = 0; n_univ_only = 0;
n_both = 0; n_neither = 0;
sig_y = 0;
for i = 1:m
    z1 = (Y(i, 1) - xbarc(1)) / s1;
    z2 = (Y(i, 2) - xbarc(2)) / s2;
    f_t2 = T2y(i) > ucl_f;
    f_univ = (abs(z1) > 3) || (abs(z2) > 3);
    if f_t2
        sig_y = i;
    end
    n_t2 = n_t2 + f_t2;
    n_univ = n_univ + f_univ;
    n_t2_only = n_t2_only + (f_t2 && ~f_univ);
    n_univ_only = n_univ_only + (~f_t2 && f_univ);
    n_both = n_both + (f_t2 && f_univ);
    n_neither = n_neither + (~f_t2 && ~f_univ);
    pr(T2y(i));
    pr(f_t2);
    pr(z1);
    pr(z2);
    pr(f_univ);
end
pr(n_t2); pr(n_univ); pr(n_t2_only); pr(n_univ_only);
pr(n_both); pr(n_neither);

% MYT decomposition of the signalled Phase II point.
z1 = (Y(sig_y, 1) - xbarc(1)) / s1;
z2 = (Y(sig_y, 2) - xbarc(2)) / s2;
marg1 = z1 ^ 2;
cond21 = ((z2 - rc * z1) / sqrt(1 - rc ^ 2)) ^ 2;
marg2 = z2 ^ 2;
cond12 = ((z1 - rc * z2) / sqrt(1 - rc ^ 2)) ^ 2;
pr(sig_y);
pr(T2y(sig_y));
pr(marg1);
pr(cond21);
pr(marg2);
pr(cond12);
pr(100 * cond21 / T2y(sig_y));
pr(100 * cond12 / T2y(sig_y));

function T2 = t2_values(A, xbar, S)
    % Hotelling T^2 of every row of A against (xbar, S).
    D = A - repmat(xbar, size(A, 1), 1);
    T2 = sum((D * inv(S)) .* D, 2);
end

function pr(x)
    fprintf('%.10g\n', x);
end
