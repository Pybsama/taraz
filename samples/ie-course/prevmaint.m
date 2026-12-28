% Age-replacement preventive maintenance: optimal planned
% replacement age for a component with Weibull lifetime,
% against run-to-failure, block replacement, and a
% discrete-time dynamic-programming cross-check.
%
% A component's lifetime X is Weibull with shape beta and
% scale eta, so reliability R(t) = P(X > t) =
% exp(-(t/eta)^beta), F(t) = 1 - R(t), hazard
% h(t) = (beta/eta) (t/eta)^(beta-1). The mean life is
% held at mu = 1000 hours throughout, so eta =
% mu / gamma(1 + 1/beta); holding the mean fixed while
% beta varies isolates the shape effect (the
% run-to-failure rate then never moves). Base case
% beta = 2.5 (wear-out: hazard increasing), planned
% replacement cost Cp = 200, failure replacement cost
% Cf = 2000 (unplanned stoppage, collateral damage).
%
% Age policy: replace at failure or at age T, whichever
% comes first. By the renewal-reward theorem the long-run
% cost rate is
%   g(T) = (Cp R(T) + Cf F(T)) / M(T),
%   M(T) = integral_0^T R(t) dt  (expected cycle length),
% with M in closed form through the incomplete gamma
% function: M(T) = (eta/beta) gamma(1/beta)
% gammainc((T/eta)^beta, 1/beta). Run-to-failure is the
% limit T -> infinity: g = Cf / mu = 2 per hour.
% Differentiating, sign(g'(T)) = sign((Cf - Cp) q(T) - Cp)
% with q(T) = h(T) M(T) - F(T), so an interior optimum
% solves q(T*) = Cp / (Cf - Cp). Since q'(T) = h'(T) M(T)
% and q(0) = 0: for beta > 1 the hazard increases, q
% increases from 0 to infinity, and the optimum is unique
% (found here by bisection on q). For beta <= 1 the
% hazard is non-increasing, q(T) <= 0 < Cp/(Cf - Cp) for
% every finite T, g is strictly decreasing, and planned
% replacement NEVER pays: the infimum is the
% run-to-failure rate, approached but never beaten. The
% beta-sensitivity block shows this numerically for
% beta = 0.8 and beta = 1 alongside beta > 1 cases.
%
% Block policy: replace every Tb hours regardless of age
% (a young component is scrapped too); failures in
% between are replaced at once without moving the block
% clock. Cost rate (Cp + Cf H(Tb)) / Tb with H the
% renewal function, the expected number of failures in
% (0, Tb], computed from the renewal equation
% H = F + f * H on a 2-hour grid to 1200 hours. Block is
% the policy a maintenance crew can calendar without
% tracking individual ages; it must lose to the age
% policy, and the gap prices that convenience.
%
% DP cross-check: discrete periods of dt = 10 hours,
% state = age in periods (0..119), actions keep /
% replace-now, failure probability in a period at age a
% p(a) = 1 - R((a+1) dt)/R(a dt); a failure costs Cf and
% resets the age, planned replacement costs Cp and the
% new unit runs the period. Average-cost relative value
% iteration (span stopping 1e-10) makes no threshold
% assumption: the optimal policy it finds IS a threshold
% policy (keep below age 40 periods = 400 hours, replace
% at or above), matching the continuous T* = 399.63, and
% its average cost 0.84223/hour sits just under the
% continuous optimum 0.84300 (the 10-hour discretisation
% of cycle lengths). Enumerating every threshold policy's
% exact discrete cost rate confirms 40 is the best
% threshold, so DP, enumeration and the continuous
% first-order condition agree three ways.
%
% Sensitivity: Cp in {50, 100, 200, 400, 800, 1200} at
% fixed Cf (only the ratio Cp/Cf shapes T*); a scale
% check (Cp, Cf doubled: same T*, double g*); beta in
% {0.8, 1, 1.5, 2, 2.5, 3.5} at fixed mean life.
%
% Printed values, in order (all %.10g, one per line):
%   beta; mu; eta; Cp; Cf; Cp/Cf; median life; modal
%   life; sd of life; coefficient of variation;
%   run-to-failure rate Cf/mu; grid ages
%   [100 200 300 400 500 700 1000]; g at those ages.
%   Optimum block: T*; g(T*); saving vs run-to-failure
%   (absolute, percent); R(T*); F(T*); M(T*); expected
%   cost per cycle; h(T*); q(T*); Cp/(Cf-Cp); cycles per
%   8760-hour year; annual cost optimal; annual cost
%   run-to-failure; planned replacements per year;
%   failure replacements per year; g(0.8 T*) and its
%   percent penalty over g(T*); g(1.2 T*) and penalty.
%   Block block: grid step; optimal Tb on the grid;
%   H(Tb); block cost rate; percent gap over age policy;
%   H(400); block rate at Tb = 400; block annual cost.
%   DP block: dt; number of age states; RVI iterations;
%   DP average cost per hour; threshold age (periods);
%   threshold age (hours); threshold-monotone flag;
%   percent gap of DP rate vs continuous g(T*);
%   best threshold by exact enumeration (periods); its
%   exact discrete cost rate per hour.
%   Cp sensitivity, per Cp value: Cp; Cp/Cf; T*; g(T*);
%   saving percent; R(T*).
%   Scale check: doubled Cp; doubled Cf; T*; g(T*);
%   g(T*) / base g(T*).
%   Beta sensitivity, per beta: beta; eta; finite-optimum
%   flag (1/0); T* (0 if none); g(T*) (run-to-failure
%   rate, the unattained infimum, if none); saving
%   percent (0 if none); max q on ages
%   [250 500 1000 2000 4000 8000]; g(8000).
%   Finally, for beta = 0.8 then beta = 1: g at ages
%   [250 500 1000 2000 4000 8000] and a flag that g is
%   strictly decreasing on that grid.
beta = 2.5;
mu = 1000;
Cp = 200;
Cf = 2000;
eta = mu / gamma(1 + 1 / beta);

fprintf('%.10g\n', beta);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', eta);
fprintf('%.10g\n', Cp);
fprintf('%.10g\n', Cf);
fprintf('%.10g\n', Cp / Cf);
fprintf('%.10g\n', eta * log(2)^(1 / beta));       % median
fprintf('%.10g\n', eta * ((beta - 1) / beta)^(1 / beta));
sd = eta * sqrt(gamma(1 + 2 / beta) ...
    - gamma(1 + 1 / beta)^2);
fprintf('%.10g\n', sd);
fprintf('%.10g\n', sd / mu);
g_rtf = Cf / mu;
fprintf('%.10g\n', g_rtf);

grid_T = [100 200 300 400 500 700 1000];
print_row(grid_T);
for i = 1:length(grid_T)
    fprintf('%.10g\n', g_of(grid_T(i), beta, eta, Cp, Cf));
end

% --- Age-policy optimum by bisection on q(T) = Cp/(Cf-Cp)
Ts = solve_T(beta, eta, Cp, Cf);
gs = g_of(Ts, beta, eta, Cp, Cf);
Rs = R_of(Ts, beta, eta);
Fs = 1 - Rs;
Ms = M_of(Ts, beta, eta);
fprintf('%.10g\n', Ts);
fprintf('%.10g\n', gs);
fprintf('%.10g\n', g_rtf - gs);
fprintf('%.10g\n', 100 * (1 - gs / g_rtf));
fprintf('%.10g\n', Rs);
fprintf('%.10g\n', Fs);
fprintf('%.10g\n', Ms);
fprintf('%.10g\n', Cp * Rs + Cf * Fs);
fprintf('%.10g\n', h_of(Ts, beta, eta));
fprintf('%.10g\n', q_of(Ts, beta, eta));
fprintf('%.10g\n', Cp / (Cf - Cp));
fprintf('%.10g\n', 8760 / Ms);
fprintf('%.10g\n', 8760 * gs);
fprintf('%.10g\n', 8760 * g_rtf);
fprintf('%.10g\n', 8760 / Ms * Rs);
fprintf('%.10g\n', 8760 / Ms * Fs);
g08 = g_of(0.8 * Ts, beta, eta, Cp, Cf);
g12 = g_of(1.2 * Ts, beta, eta, Cp, Cf);
fprintf('%.10g\n', g08);
fprintf('%.10g\n', 100 * (g08 / gs - 1));
fprintf('%.10g\n', g12);
fprintf('%.10g\n', 100 * (g12 / gs - 1));

% --- Block replacement: renewal function on a 2 h grid
dtb = 2;
n = 600;                       % grid to 1200 hours
t = (0:n) * dtb;
Rv = exp(-(t / eta).^beta);
Fv = 1 - Rv;
fv = (beta / eta) * (t / eta).^(beta - 1) .* Rv;
fv(1) = 0;
H = zeros(1, n + 1);
H(2) = Fv(2);
for i = 3:n + 1
    % H(t_i) = F(t_i) + dtb * sum_j f(t_j) H(t_i - t_j),
    % j = 1..i-2 (the j = 0 and endpoint terms vanish:
    % f(0) = 0 for beta > 1 and H(0) = 0).
    H(i) = Fv(i) + dtb * sum(fv(2:i - 1) .* H(i - 1:-1:2));
end
gb = (Cp + Cf * H) ./ max(t, 1);
for i = 1:50                   % Tb below 100 h excluded
    gb(i) = inf;
end
[gbest, ibest] = min(gb);
fprintf('%.10g\n', dtb);
fprintf('%.10g\n', t(ibest));
fprintf('%.10g\n', H(ibest));
fprintf('%.10g\n', gbest);
fprintf('%.10g\n', 100 * (gbest / gs - 1));
fprintf('%.10g\n', H(201));    % H(400)
fprintf('%.10g\n', gb(201));
fprintf('%.10g\n', 8760 * gbest);

% --- Discrete-time DP: relative value iteration
dt = 10;
Amax = 120;                    % age states 0..119 periods
ages = 0:Amax - 1;
Ra = exp(-(ages * dt / eta).^beta);
Ra1 = exp(-((ages + 1) * dt / eta).^beta);
p = 1 - Ra1 ./ Ra;             % failure prob per period
V = zeros(1, Amax);
lam = 0;
iters = 0;
for it = 1:100000
    Vnext = [V(2:Amax) V(Amax)];
    keep = p * Cf + (1 - p) .* Vnext + p * V(1);
    repl = Cp + p(1) * Cf + (1 - p(1)) * V(2) + p(1) * V(1);
    Vn = min(keep, repl);
    lam = Vn(1);
    Vn = Vn - lam;
    span = max(abs(Vn - V));
    V = Vn;
    iters = it;
    if span < 1e-10
        break;
    end
end
Vnext = [V(2:Amax) V(Amax)];
keep = p * Cf + (1 - p) .* Vnext + p * V(1);
repl = Cp + p(1) * Cf + (1 - p(1)) * V(2) + p(1) * V(1);
thr = -1;
mono = 1;
for i = 1:Amax
    if keep(i) > repl && thr < 0
        thr = i - 1;
    end
    if thr >= 0 && keep(i) <= repl
        mono = 0;
    end
end
% Exact discrete cost rate of every threshold policy:
% replace at age A periods; expected cycle cost
% Cp R(A dt) + Cf F(A dt) over expected cycle length
% dt * sum_{a<A} R(a dt).
best_A = 0;
best_rate = inf;
cum_R = 0;
for A = 1:Amax
    cum_R = cum_R + Ra(A);     % adds R((A-1) dt)
    rate_A = (Cp * exp(-(A * dt / eta)^beta) ...
        + Cf * (1 - exp(-(A * dt / eta)^beta))) ...
        / (dt * cum_R);
    if rate_A < best_rate
        best_rate = rate_A;
        best_A = A;
    end
end
fprintf('%.10g\n', dt);
fprintf('%.10g\n', Amax);
fprintf('%.10g\n', iters);
fprintf('%.10g\n', lam / dt);
fprintf('%.10g\n', thr);
fprintf('%.10g\n', thr * dt);
fprintf('%.10g\n', mono);
fprintf('%.10g\n', 100 * (lam / dt / gs - 1));
fprintf('%.10g\n', best_A);
fprintf('%.10g\n', best_rate);

% --- Sensitivity to Cp (only the ratio Cp/Cf matters)
cp_list = [50 100 200 400 800 1200];
for i = 1:length(cp_list)
    cp = cp_list(i);
    T_i = solve_T(beta, eta, cp, Cf);
    g_i = g_of(T_i, beta, eta, cp, Cf);
    fprintf('%.10g\n', cp);
    fprintf('%.10g\n', cp / Cf);
    fprintf('%.10g\n', T_i);
    fprintf('%.10g\n', g_i);
    fprintf('%.10g\n', 100 * (1 - g_i / g_rtf));
    fprintf('%.10g\n', R_of(T_i, beta, eta));
end

% --- Scale check: doubling both costs
T_sc = solve_T(beta, eta, 2 * Cp, 2 * Cf);
g_sc = g_of(T_sc, beta, eta, 2 * Cp, 2 * Cf);
fprintf('%.10g\n', 2 * Cp);
fprintf('%.10g\n', 2 * Cf);
fprintf('%.10g\n', T_sc);
fprintf('%.10g\n', g_sc);
fprintf('%.10g\n', g_sc / gs);

% --- Sensitivity to beta at fixed mean life
beta_list = [0.8 1 1.5 2 2.5 3.5];
q_grid = [250 500 1000 2000 4000 8000];
for i = 1:length(beta_list)
    b = beta_list(i);
    e = mu / gamma(1 + 1 / b);
    max_q = -inf;
    for j = 1:length(q_grid)
        max_q = max(max_q, q_of(q_grid(j), b, e));
    end
    fprintf('%.10g\n', b);
    fprintf('%.10g\n', e);
    if b > 1
        T_i = solve_T(b, e, Cp, Cf);
        g_i = g_of(T_i, b, e, Cp, Cf);
        fprintf('%.10g\n', 1);
        fprintf('%.10g\n', T_i);
        fprintf('%.10g\n', g_i);
        fprintf('%.10g\n', 100 * (1 - g_i / g_rtf));
    else
        % No finite optimum: q <= 0 < Cp/(Cf-Cp) always,
        % g strictly decreasing to the run-to-failure rate.
        fprintf('%.10g\n', 0);
        fprintf('%.10g\n', 0);
        fprintf('%.10g\n', g_rtf);
        fprintf('%.10g\n', 0);
    end
    fprintf('%.10g\n', max_q);
    fprintf('%.10g\n', g_of(8000, b, e, Cp, Cf));
end

% --- beta <= 1 detail: g decreasing toward run-to-failure
for i = 1:2
    b = beta_list(i);
    e = mu / gamma(1 + 1 / b);
    prev = inf;
    dec = 1;
    for j = 1:length(q_grid)
        g_j = g_of(q_grid(j), b, e, Cp, Cf);
        fprintf('%.10g\n', g_j);
        if g_j >= prev
            dec = 0;
        end
        prev = g_j;
    end
    fprintf('%.10g\n', dec);
end

function r = R_of(t, beta, eta)
    r = exp(-(t / eta)^beta);
end

function m = M_of(T, beta, eta)
    % Integral_0^T R(t) dt in closed form.
    m = (eta / beta) * gamma(1 / beta) ...
        * gammainc((T / eta)^beta, 1 / beta);
end

function g = g_of(T, beta, eta, Cp, Cf)
    R = R_of(T, beta, eta);
    g = (Cp * R + Cf * (1 - R)) / M_of(T, beta, eta);
end

function h = h_of(t, beta, eta)
    h = (beta / eta) * (t / eta)^(beta - 1);
end

function q = q_of(T, beta, eta)
    q = h_of(T, beta, eta) * M_of(T, beta, eta) ...
        - (1 - R_of(T, beta, eta));
end

function T = solve_T(beta, eta, Cp, Cf)
    % Bisection on q(T) = Cp/(Cf - Cp), beta > 1: q is
    % strictly increasing from 0 to infinity.
    rhs = Cp / (Cf - Cp);
    lo = 1;
    hi = eta;
    while q_of(hi, beta, eta) < rhs
        hi = 2 * hi;
    end
    for it = 1:200
        mid = 0.5 * (lo + hi);
        if q_of(mid, beta, eta) < rhs
            lo = mid;
        else
            hi = mid;
        end
    end
    T = 0.5 * (lo + hi);
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
