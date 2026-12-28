% Control-chart design for a standardised process mean:
% tabular (two-sided) CUSUM and EWMA, designed to the
% same in-control average run length ARL0 = 370 as the
% Shewhart 3-sigma chart (ARL0 = 370.398), with ARL
% profiles over a mean-shift grid, a grid search for
% the parameters that detect a 1-sigma shift fastest
% subject to ARL0 >= 370, and one simulated Phase-II
% run with a seeded 1-sigma shift.
%
% Model. Observations x(i) are independent N(delta, 1):
% the process is standardised (known target 0, known
% sigma 1) and delta is the mean shift in sigma units.
% ARL(delta) is the zero-state average run length: the
% expected number of samples from chart start (both
% statistics at 0) to the first signal, shift present
% from the first sample. Shift grid:
% delta in [0 0.25 0.5 1 1.5 2 3].
%
% Tabular CUSUM (Page). Two one-sided sums
%   Cp(i) = max(0, Cp(i-1) + x(i) - k),
%   Cm(i) = max(0, Cm(i-1) - x(i) - k),
% signal when either exceeds h. Reference value
% k = 0.5 (half the 1-sigma shift of primary interest);
% h is chosen by bisection so ARL0 = 370.
%
% EWMA (Roberts; Lucas and Saccucci). Statistic
%   z(i) = (1 - lambda) z(i-1) + lambda x(i),  z(0) = 0,
% signal when |z(i)| > H with the steady-state
% (asymptotic, fixed) limit
%   H = L sqrt(lambda / (2 - lambda)).
% lambda = 0.2; L is chosen by bisection so
% ARL0 = 370. Fixed limits are the Lucas-Saccucci
% design; time-varying start-up limits would give
% smaller zero-state ARLs and are not used here.
%
% Shewhart comparison. Signal when |x(i)| > 3, so with
% p(delta) = Phi(-3 - delta) + 1 - Phi(3 - delta) the
% run length is geometric and ARL(delta) = 1 / p(delta)
% in closed form.
%
% ARL computation, in this script, by Markov-chain
% discretisation of the integral equation (Brook and
% Evans). For a one-sided CUSUM with starting value u,
% the ARL A(u) satisfies
%   A(u) = 1 + E[ A(max(0, u + x - k)) ],
% the expectation over x ~ N(delta, 1) truncated at the
% signal boundary h. The state space is the exact atom
% u = 0 plus the midpoints of m_cusum = 40 equal bins
% covering (0, h]; transition probabilities are exact
% normal probabilities of landing in each bin (the
% atom collects P(x <= k - u)), and A solves the
% linear system (I - Q) A = 1. The two-sided ARL uses
% the standard harmonic combination of the two
% one-sided ARLs (Montgomery),
%   1 / ARL = 1 / ARL_up(delta) + 1 / ARL_down(delta),
% where ARL_down(delta) is the one-sided ARL at shift
% -delta. It is an approximation (both sums read the
% same data); the witness checks it against direct
% two-sided Monte Carlo. When (k + |delta|)(h + 1.166)
% exceeds 12 the far-side one-sided ARL exceeds about
% 1e10 (about 6.5e15 at delta = 3, k = 0.5, h = 4.78)
% and its harmonic contribution is below 1e-9
% relative; there the linear system is numerically
% singular, so the far side is evaluated by
% Siegmund's corrected-diffusion approximation
%   ARL ~ (exp(-2 theta b) + 2 theta b - 1)/(2 theta^2),
%   theta = delta_far - k,  b = h + 1.166,
% which only has to get the order of magnitude.
% For EWMA the state z in [-H, H] is cut into
% m_ewma = 41 equal bins, transitions
% z -> (1 - lambda) z + lambda x are exact normal bin
% probabilities, A solves (I - Q) A = 1 on bin
% midpoints, and the zero-state ARL is one exact step
% from z = 0 into that system:
%   ARL = 1 + sum_j P(z(1) in bin j) A(j).
%
% Design by bisection. ARL0 is increasing in h and in
% L. The h bracket is found by doubling from h = 1
% (evaluating ARL0 at a fixed large h would hit the
% same numerical singularity), L is bisected on
% [0.1, 5], and 30 bisection steps pin each down; the
% upper endpoint is returned, so the achieved ARL0 is
% >= 370 by construction (and within a hair of it).
%
% Grid search for delta = 1. CUSUM k over
% 0.1 : 0.1 : 1.0 and EWMA lambda over
% 0.05 : 0.05 : 0.5; at each grid point h (resp. L) is
% re-bisected to ARL0 = 370 and ARL(1) recorded. The
% optima are grid optima, not continuous ones.
%
% Reference designs, printed for the witness to check
% against published tables: CUSUM k = 0.5 with h = 4
% and h = 5 at delta = 0, 0.5, 1 (Montgomery, Table
% 9.3), and EWMA lambda = 0.2, L = 2.86 at
% delta = 0, 0.5, 1, 1.5, 2, 3 (Borror, Montgomery
% and Runger 1999, normal-theory row).
%
% Simulated Phase-II run. rng(20261225); 200 samples,
% in control for samples 1..49 and shifted by
% delta = 1 from sample 50 on. All three charts (the
% designed CUSUM and EWMA, Shewhart 3-sigma) run on
% the same stream; the first signal index of each and
% its detection delay (signal index - 50 + 1, the
% number of shifted samples seen) are printed, with
% the statistic value at signal.
%
% Printed values, in order: ARL0 target; k; lambda;
% designed h; CUSUM ARL0 achieved; designed L; EWMA
% limit H; EWMA ARL0 achieved. Then per shift in the
% delta grid: delta; CUSUM ARL; EWMA ARL; Shewhart
% ARL. Then per reference h in [4 5]: h; CUSUM ARL at
% delta 0, 0.5, 1. Then reference L = 2.86; EWMA ARL
% at delta 0, 0.5, 1, 1.5, 2, 3. Then per CUSUM grid
% point: k; h; ARL0; ARL(1). Then the CUSUM grid
% optimum: k; h; ARL0; ARL(1). Then per EWMA grid
% point: lambda; L; ARL0; ARL(1). Then the EWMA grid
% optimum: lambda; L; ARL0; ARL(1). Then the
% simulation: seed; shift sample; shift size; run
% length cap; mean of samples 1..49; mean of samples
% 50..70; CUSUM signal index; CUSUM delay; CUSUM
% statistic max(Cp, Cm) at signal; EWMA signal index;
% EWMA delay; EWMA z at signal; Shewhart signal
% index; Shewhart delay; Shewhart x at signal.
% One number per line, %.10g.

deltas = [0 0.25 0.5 1 1.5 2 3];
k_cusum = 0.5;
lambda_ewma = 0.2;
arl_target = 370;
m_cusum = 40;
m_ewma = 41;
k_grid = 0.1:0.1:1.0;
lambda_grid = 0.05:0.05:0.5;

h_star = design_h(k_cusum, arl_target, m_cusum);
cusum_arl0 = cusum_arl(k_cusum, h_star, 0, m_cusum);
L_star = design_L(lambda_ewma, arl_target, m_ewma);
H_star = L_star * sqrt(lambda_ewma / (2 - lambda_ewma));
ewma_arl0 = ewma_arl(lambda_ewma, L_star, 0, m_ewma);

fprintf('%.10g\n', arl_target);
fprintf('%.10g\n', k_cusum);
fprintf('%.10g\n', lambda_ewma);
fprintf('%.10g\n', h_star);
fprintf('%.10g\n', cusum_arl0);
fprintf('%.10g\n', L_star);
fprintf('%.10g\n', H_star);
fprintf('%.10g\n', ewma_arl0);

for d = 1:length(deltas)
    delta = deltas(d);
    fprintf('%.10g\n', delta);
    fprintf('%.10g\n', cusum_arl(k_cusum, h_star, delta, m_cusum));
    fprintf('%.10g\n', ewma_arl(lambda_ewma, L_star, delta, m_ewma));
    fprintf('%.10g\n', shewhart_arl(delta));
end

ref_h = [4 5];
ref_deltas = [0 0.5 1];
for r = 1:length(ref_h)
    fprintf('%.10g\n', ref_h(r));
    for d = 1:length(ref_deltas)
        fprintf('%.10g\n', cusum_arl(k_cusum, ref_h(r), ...
                                     ref_deltas(d), m_cusum));
    end
end
fprintf('%.10g\n', 2.86);
ref_ewma_deltas = [0 0.5 1 1.5 2 3];
for d = 1:length(ref_ewma_deltas)
    fprintf('%.10g\n', ewma_arl(lambda_ewma, 2.86, ...
                                 ref_ewma_deltas(d), m_ewma));
end

best_k = 0; best_h = 0; best_k_arl0 = 0; best_k_arl1 = 0;
for g = 1:length(k_grid)
    kg = k_grid(g);
    hg = design_h(kg, arl_target, m_cusum);
    arl0_g = cusum_arl(kg, hg, 0, m_cusum);
    arl1_g = cusum_arl(kg, hg, 1, m_cusum);
    fprintf('%.10g\n', kg);
    fprintf('%.10g\n', hg);
    fprintf('%.10g\n', arl0_g);
    fprintf('%.10g\n', arl1_g);
    if g == 1 || arl1_g < best_k_arl1
        best_k = kg; best_h = hg;
        best_k_arl0 = arl0_g; best_k_arl1 = arl1_g;
    end
end
fprintf('%.10g\n', best_k);
fprintf('%.10g\n', best_h);
fprintf('%.10g\n', best_k_arl0);
fprintf('%.10g\n', best_k_arl1);

best_lambda = 0; best_L = 0; best_l_arl0 = 0; best_l_arl1 = 0;
for g = 1:length(lambda_grid)
    lg = lambda_grid(g);
    Lg = design_L(lg, arl_target, m_ewma);
    arl0_g = ewma_arl(lg, Lg, 0, m_ewma);
    arl1_g = ewma_arl(lg, Lg, 1, m_ewma);
    fprintf('%.10g\n', lg);
    fprintf('%.10g\n', Lg);
    fprintf('%.10g\n', arl0_g);
    fprintf('%.10g\n', arl1_g);
    if g == 1 || arl1_g < best_l_arl1
        best_lambda = lg; best_L = Lg;
        best_l_arl0 = arl0_g; best_l_arl1 = arl1_g;
    end
end
fprintf('%.10g\n', best_lambda);
fprintf('%.10g\n', best_L);
fprintf('%.10g\n', best_l_arl0);
fprintf('%.10g\n', best_l_arl1);

% Simulated Phase-II run, shift from sample 50.
seed = 20261225;
shift_at = 50;
shift_size = 1;
n_max = 200;
rng(seed);
x = randn(1, n_max);
x(shift_at:n_max) = x(shift_at:n_max) + shift_size;

cp = 0; cm = 0; z = 0;
sig_cusum = 0; stat_cusum = 0;
sig_ewma = 0; stat_ewma = 0;
sig_shewhart = 0; stat_shewhart = 0;
for i = 1:n_max
    cp = max(0, cp + x(i) - k_cusum);
    cm = max(0, cm - x(i) - k_cusum);
    z = (1 - lambda_ewma) * z + lambda_ewma * x(i);
    if sig_cusum == 0 && max(cp, cm) > h_star
        sig_cusum = i; stat_cusum = max(cp, cm);
    end
    if sig_ewma == 0 && abs(z) > H_star
        sig_ewma = i; stat_ewma = z;
    end
    if sig_shewhart == 0 && abs(x(i)) > 3
        sig_shewhart = i; stat_shewhart = x(i);
    end
end

fprintf('%.10g\n', seed);
fprintf('%.10g\n', shift_at);
fprintf('%.10g\n', shift_size);
fprintf('%.10g\n', n_max);
fprintf('%.10g\n', mean(x(1:shift_at - 1)));
fprintf('%.10g\n', mean(x(shift_at:shift_at + 20)));
fprintf('%.10g\n', sig_cusum);
fprintf('%.10g\n', sig_cusum - shift_at + 1);
fprintf('%.10g\n', stat_cusum);
fprintf('%.10g\n', sig_ewma);
fprintf('%.10g\n', sig_ewma - shift_at + 1);
fprintf('%.10g\n', stat_ewma);
fprintf('%.10g\n', sig_shewhart);
fprintf('%.10g\n', sig_shewhart - shift_at + 1);
fprintf('%.10g\n', stat_shewhart);

function arl = cusum_arl(k, h, delta, m)
    % Two-sided tabular CUSUM ARL by Brook-Evans
    % discretisation of each one-sided integral
    % equation, combined harmonically. States: the
    % exact atom 0 plus midpoints of m bins on (0, h].
    if delta > 0 && (k + delta) * (h + 1.166) > 12
        up = cusum_one_sided(k, h, delta, m);
        down = siegmund_arl(k, h, -delta);
    elseif delta < 0 && (k - delta) * (h + 1.166) > 12
        up = siegmund_arl(k, h, delta);
        down = cusum_one_sided(k, h, -delta, m);
    else
        up = cusum_one_sided(k, h, delta, m);
        down = cusum_one_sided(k, h, -delta, m);
    end
    arl = 1 / (1 / up + 1 / down);
end

function arl0 = cusum_one_sided(k, h, delta, m)
    w = h / m;
    u = [0; ((1:m)' - 0.5) * w];
    edges = (0:m) * w;
    Q = zeros(m + 1, m + 1);
    Q(:, 1) = normcdf(k - u - delta);
    Q(:, 2:m + 1) = normcdf(edges(2:m + 1) - u + k - delta) ...
        - normcdf(edges(1:m) - u + k - delta);
    A = (eye(m + 1) - Q) \ ones(m + 1, 1);
    arl0 = A(1);
end

function arl = siegmund_arl(k, h, delta)
    % Siegmund corrected-diffusion one-sided CUSUM
    % ARL; used only for a far side whose exact value
    % exceeds about 1e10 and is immaterial to the
    % harmonic combination.
    theta = delta - k;
    b = h + 1.166;
    arl = (exp(-2 * theta * b) + 2 * theta * b - 1) ...
        / (2 * theta ^ 2);
end

function arl = ewma_arl(lambda, L, delta, m)
    % EWMA ARL with fixed steady-state limits by
    % Markov-chain discretisation of [-H, H] into m
    % bins; zero-state value by one exact step from 0.
    H = L * sqrt(lambda / (2 - lambda));
    edges = linspace(-H, H, m + 1);
    z = ((edges(1:m) + edges(2:m + 1)) / 2)';
    Q = normcdf((edges(2:m + 1) - (1 - lambda) * z) / lambda ...
                - delta) ...
        - normcdf((edges(1:m) - (1 - lambda) * z) / lambda ...
                  - delta);
    A = (eye(m) - Q) \ ones(m, 1);
    p0 = normcdf(edges(2:m + 1) / lambda - delta) ...
        - normcdf(edges(1:m) / lambda - delta);
    arl = 1 + p0 * A;
end

function arl = shewhart_arl(delta)
    % 3-sigma Shewhart: geometric run length, closed
    % form.
    p = normcdf(-3 - delta) + 1 - normcdf(3 - delta);
    arl = 1 / p;
end

function h = design_h(k, target, m)
    % Bisection on h for ARL0 = target; upper endpoint
    % returned, so achieved ARL0 >= target.
    lo = 0.1; hi = 1;
    while cusum_arl(k, hi, 0, m) < target
        lo = hi;
        hi = hi * 2;
    end
    for it = 1:30
        mid = (lo + hi) / 2;
        if cusum_arl(k, mid, 0, m) < target
            lo = mid;
        else
            hi = mid;
        end
    end
    h = hi;
end

function L = design_L(lambda, target, m)
    % Bisection on L for ARL0 = target; upper endpoint
    % returned, so achieved ARL0 >= target.
    lo = 0.1; hi = 5;
    for it = 1:30
        mid = (lo + hi) / 2;
        if ewma_arl(lambda, mid, 0, m) < target
            lo = mid;
        else
            hi = mid;
        end
    end
    L = hi;
end
