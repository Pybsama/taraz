% Delay-time inspection: how often should a plant
% inspect for latent defects before they fail?
% Christer's delay-time model with several defect
% classes sharing one inspection interval, solved
% exactly, against calendar rules, the exponential
% approximation, a dominant-class rule and a
% square-root rule -- and at what inspection price
% does inspecting stop paying at all?
%
% Model.  Defects of class i arise as a Poisson
% process of rate lam(i) per day.  A defect does
% not fail at once: it sits latent for a random
% delay time H(i), Weibull with shape k(i) and
% mean m(i) days, then fails.  Every T days the
% plant inspects (cost Ci per inspection, perfect
% detection): a defect still latent at inspection
% is repaired preventively at Cp(i); a defect
% whose delay expires first breaks down at
% Cf(i) > Cp(i).  Inspection itself takes no
% production time and repair is instant in this
% model.  prevmaint.m replaces a component by age
% before it fails; here nothing is replaced by
% age -- inspection only finds defects that have
% already arisen, and a defect arising just after
% an inspection has almost a full interval in
% which to fail.  That arrival-plus-delay
% mechanism is the absent workflow.
%
% Exact cost rate.  A perfect inspection clears
% every latent defect, so intervals are
% independent.  In one interval, defects of class
% i arise uniformly in time; a defect arising
% s days before the next inspection fails first
% with probability F(i,s), F the delay CDF.  With
%   A(i,T) = integral_0^T F(i,s) ds
% the expected failures per interval are
% lam(i) A(i,T) and the expected detections are
% lam(i) T - lam(i) A(i,T), so the long-run cost
% per day is
%   C(T) = Ci/T + sum_i [ lam(i) Cp(i)
%          + lam(i) (Cf(i)-Cp(i)) A(i,T)/T ].
% No inspection is the limit T -> infinity:
% C = sum_i lam(i) Cf(i), every defect fails.
% For Weibull delay, A has the closed form
%   A(i,T) = T - (eta/k) gamma(1/k)
%            gammainc((T/eta)^k, 1/k),
% eta = m / gamma(1 + 1/k), the subtracted term
% being integral_0^T R(s) ds, R = 1 - F.
%
% Optimum and break-even.  Differentiating,
% sign(C'(T)) = sign(D(T) - Ci) with
%   D(T) = sum_i lam(i) (Cf(i)-Cp(i))
%          (T F(i,T) - A(i,T)),
% and D'(T) = sum_i lam(i)(Cf(i)-Cp(i)) T f(i,T)
% >= 0, so D rises from 0 to its limit
%   Ci_max = sum_i lam(i) (Cf(i)-Cp(i)) m(i)
% (since T F(T) - A(T) -> E[H] = m).  Hence a
% finite optimum exists if and only if
% Ci < Ci_max, it is the unique root of
% D(T*) = Ci, found by bisection, and Ci_max is
% the exact break-even inspection price: above
% it, never inspecting is optimal however the
% interval is chosen.  The same identity prices
% two more break-evens in closed form: scaling
% every arrival rate by s pays iff
% s > Ci / Ci_max, and scaling every breakdown
% cost by s pays iff
% s > (Ci + sum lam Cp m) / sum lam Cf m.
%
% Heuristics, each priced at the true C(T):
%   H1 weekly calendar, T = 7;
%   H2 monthly calendar, T = 30;
%   H3 exponential approximation: replace every
%      Weibull delay by an exponential of the same
%      mean (k = 1) and optimise that model
%      exactly -- the textbook simplification;
%   H4 dominant class: optimise for the single
%      class with the largest break-even
%      contribution lam (Cf-Cp) m, ignoring the
%      other classes in the choice of T;
%   H5 square-root rule: the small-T expansion
%      D(T) ~ (T^2/2) sum lam (Cf-Cp)/m (exact for
%      exponential delay) gives
%      T = sqrt(2 Ci / sum lam (Cf-Cp)/m),
%      the EOQ-shaped rule of thumb.
%
% Sweeps, each re-solved exactly: Ci on a grid
% up to near Ci_max; arrival-rate scale; delay
% shape scale at fixed means (Ci_max is then
% invariant, since it sees only means -- shape
% moves T* and C(T*) but not whether inspection
% pays); breakdown-cost scale.  Flatness: C at
% 0.8 T* and 1.25 T*, and the whole interval of
% T within 1 percent of C(T*), by bisection on
% each side.  A seeded Monte Carlo of intervals
% at T* cross-checks the analytic rate: per
% class and interval a Poisson count (Knuth),
% uniform arrival positions, Weibull delays by
% inversion, all from the Park-Miller stream
% continued after the instance draws.
%
% Instance, constructed for this workflow
% (synthetic, seeded, not measured): nc = 5
% defect classes, Ci = 3000 per inspection,
% seed 20261227, Park-Miller state =
% mod(48271 state, 2147483647), five draws per
% class in order: lam = 0.002 + 0.018 u per day,
% m = 20 + 100 u days, k = 1.2 + 1.8 u,
% Cp = 200 + 600 u, Cf = 4000 + 16000 u.
% Out of scope: imperfect detection (a missed
% defect survives to later intervals and couples
% them), inspection downtime, repair capacity,
% defects that never fail, and estimating lam
% and the delay law from inspection records --
% the hard empirical half of delay-time analysis.
% Every number is this instance only.
%
% Printed numbers, in order (%.10g, one per line):
%   header: nc, Ci, seed;
%   per class: lam, m, k, eta, Cp, Cf,
%     lam*Cf, lam*(Cf-Cp)*m;
%   totals: sum lam, no-inspection rate,
%     sum lam*Cp, Ci_max, Ci/Ci_max,
%     arrival-weighted mean delay;
%   grid T = [7 14 21 30 45 60 90 180], per T:
%     T, C(T), D(T);
%   optimum: T*, C(T*), saving per day vs no
%     inspection, saving percent, D(T*),
%     D(T*) - Ci, inspections per year,
%     defects per year, failures per year,
%     detections per year, failure share percent,
%     inspection cost per day, preventive cost
%     per day, breakdown cost per day, annual
%     cost at T*, annual cost never inspecting;
%   per class at T*: failures per year,
%     detections per year, class cost per day
%     excluding inspection, share percent of
%     C(T*) excluding inspection;
%   heuristics H1..H5, per heuristic: T, C(T),
%     gap per day, gap percent;
%   break-evens: arrival-scale break-even,
%     breakdown-scale break-even;
%   Ci sweep [500 1000 2000 3000 6000 12000
%     24000 40000], per value: Ci, T*, C(T*),
%     saving percent;
%   arrival-scale sweep [0.25 0.5 1 2 4], per
%     value: scale, T*, C(T*), no-inspection
%     rate, saving percent;
%   shape-scale sweep [0.5 0.75 1 1.5 2], per
%     value: scale, T*, C(T*), saving percent,
%     Ci_max at that shape;
%   breakdown-scale sweep [0.5 1 2], per value:
%     scale, T*, C(T*), no-inspection rate,
%     saving percent;
%   flatness: C(0.8 T*), penalty percent,
%     C(1.25 T*), penalty percent, T_lo and
%     T_hi of the within-1-percent interval,
%     T_hi/T_lo;
%   Monte Carlo: intervals simulated, simulated
%     cost per day, standard error per day,
%     simulated failures per year, simulated
%     detections per year.
nc = 5;
Ci = 3000;
seed = 20261227;

fprintf('%.10g\n', nc);
fprintf('%.10g\n', Ci);
fprintf('%.10g\n', seed);

% --- seeded synthetic instance -----------------
state = seed;
lam = zeros(1, nc);
mdel = zeros(1, nc);
ksh = zeros(1, nc);
Cp = zeros(1, nc);
Cf = zeros(1, nc);
for i = 1:nc
    state = mod(48271 * state, 2147483647);
    lam(i) = 0.002 + 0.018 * state / 2147483647;
    state = mod(48271 * state, 2147483647);
    mdel(i) = 20 + 100 * state / 2147483647;
    state = mod(48271 * state, 2147483647);
    ksh(i) = 1.2 + 1.8 * state / 2147483647;
    state = mod(48271 * state, 2147483647);
    Cp(i) = 200 + 600 * state / 2147483647;
    state = mod(48271 * state, 2147483647);
    Cf(i) = 4000 + 16000 * state / 2147483647;
end
eta = zeros(1, nc);
for i = 1:nc
    eta(i) = mdel(i) / gamma(1 + 1 / ksh(i));
    fprintf('%.10g\n', lam(i));
    fprintf('%.10g\n', mdel(i));
    fprintf('%.10g\n', ksh(i));
    fprintf('%.10g\n', eta(i));
    fprintf('%.10g\n', Cp(i));
    fprintf('%.10g\n', Cf(i));
    fprintf('%.10g\n', lam(i) * Cf(i));
    fprintf('%.10g\n', lam(i) * (Cf(i) - Cp(i)) * mdel(i));
end

lam_tot = sum(lam);
c_noinsp = sum(lam .* Cf);
c_prev_floor = sum(lam .* Cp);
ci_max = sum(lam .* (Cf - Cp) .* mdel);
fprintf('%.10g\n', lam_tot);
fprintf('%.10g\n', c_noinsp);
fprintf('%.10g\n', c_prev_floor);
fprintf('%.10g\n', ci_max);
fprintf('%.10g\n', Ci / ci_max);
fprintf('%.10g\n', sum(lam .* mdel) / lam_tot);

% --- cost-rate grid ----------------------------
grid_T = [7 14 21 30 45 60 90 180];
for j = 1:length(grid_T)
    T = grid_T(j);
    fprintf('%.10g\n', T);
    fprintf('%.10g\n', C_of(T, Ci, lam, mdel, ksh, Cp, Cf));
    fprintf('%.10g\n', D_of(T, lam, mdel, ksh, Cp, Cf));
end

% --- exact optimum -----------------------------
Ts = solve_T(Ci, lam, mdel, ksh, Cp, Cf);
Cs = C_of(Ts, Ci, lam, mdel, ksh, Cp, Cf);
fail_yr = 0;
det_yr = 0;
prev_day = 0;
break_day = 0;
for i = 1:nc
    a = A_of(Ts, mdel(i), ksh(i));
    fail_yr = fail_yr + 365.25 * lam(i) * a / Ts;
    det_yr = det_yr + 365.25 * lam(i) * (Ts - a) / Ts;
    prev_day = prev_day + lam(i) * (Ts - a) / Ts * Cp(i);
    break_day = break_day + lam(i) * a / Ts * Cf(i);
end
fprintf('%.10g\n', Ts);
fprintf('%.10g\n', Cs);
fprintf('%.10g\n', c_noinsp - Cs);
fprintf('%.10g\n', 100 * (1 - Cs / c_noinsp));
fprintf('%.10g\n', D_of(Ts, lam, mdel, ksh, Cp, Cf));
fprintf('%.10g\n', D_of(Ts, lam, mdel, ksh, Cp, Cf) - Ci);
fprintf('%.10g\n', 365.25 / Ts);
fprintf('%.10g\n', 365.25 * lam_tot);
fprintf('%.10g\n', fail_yr);
fprintf('%.10g\n', det_yr);
fprintf('%.10g\n', 100 * fail_yr / (365.25 * lam_tot));
fprintf('%.10g\n', Ci / Ts);
fprintf('%.10g\n', prev_day);
fprintf('%.10g\n', break_day);
fprintf('%.10g\n', 365.25 * Cs);
fprintf('%.10g\n', 365.25 * c_noinsp);

excl = Cs - Ci / Ts;
for i = 1:nc
    a = A_of(Ts, mdel(i), ksh(i));
    class_day = lam(i) * Cp(i) ...
        + lam(i) * (Cf(i) - Cp(i)) * a / Ts;
    fprintf('%.10g\n', 365.25 * lam(i) * a / Ts);
    fprintf('%.10g\n', 365.25 * lam(i) * (Ts - a) / Ts);
    fprintf('%.10g\n', class_day);
    fprintf('%.10g\n', 100 * class_day / excl);
end

% --- heuristics --------------------------------
% H1 weekly, H2 monthly calendar rules.
Th = [7, 30];
% H3 exponential approximation (k = 1, same means).
Th(3) = solve_T(Ci, lam, mdel, ones(1, nc), Cp, Cf);
% H4 dominant class only.
contrib = lam .* (Cf - Cp) .* mdel;
[best_c, dom] = max(contrib);
Th(4) = solve_T(Ci, lam(dom), mdel(dom), ksh(dom), ...
    Cp(dom), Cf(dom));
% H5 square-root rule.
Th(5) = sqrt(2 * Ci / sum(lam .* (Cf - Cp) ./ mdel));
for j = 1:5
    ch = C_of(Th(j), Ci, lam, mdel, ksh, Cp, Cf);
    fprintf('%.10g\n', Th(j));
    fprintf('%.10g\n', ch);
    fprintf('%.10g\n', ch - Cs);
    fprintf('%.10g\n', 100 * (ch / Cs - 1));
end

% --- break-evens -------------------------------
fprintf('%.10g\n', Ci / ci_max);
fprintf('%.10g\n', (Ci + sum(lam .* Cp .* mdel)) ...
    / sum(lam .* Cf .* mdel));

% --- Ci sweep ----------------------------------
ci_list = [500 1000 2000 3000 6000 12000 24000 40000];
for j = 1:length(ci_list)
    ci = ci_list(j);
    t_i = solve_T(ci, lam, mdel, ksh, Cp, Cf);
    c_i = C_of(t_i, ci, lam, mdel, ksh, Cp, Cf);
    fprintf('%.10g\n', ci);
    fprintf('%.10g\n', t_i);
    fprintf('%.10g\n', c_i);
    fprintf('%.10g\n', 100 * (1 - c_i / c_noinsp));
end

% --- arrival-rate scale sweep ------------------
s_list = [0.25 0.5 1 2 4];
for j = 1:length(s_list)
    s = s_list(j);
    t_i = solve_T(Ci, s * lam, mdel, ksh, Cp, Cf);
    c_i = C_of(t_i, Ci, s * lam, mdel, ksh, Cp, Cf);
    fprintf('%.10g\n', s);
    fprintf('%.10g\n', t_i);
    fprintf('%.10g\n', c_i);
    fprintf('%.10g\n', s * c_noinsp);
    fprintf('%.10g\n', 100 * (1 - c_i / (s * c_noinsp)));
end

% --- delay-shape scale sweep, means fixed ------
k_list = [0.5 0.75 1 1.5 2];
for j = 1:length(k_list)
    s = k_list(j);
    t_i = solve_T(Ci, lam, mdel, s * ksh, Cp, Cf);
    c_i = C_of(t_i, Ci, lam, mdel, s * ksh, Cp, Cf);
    fprintf('%.10g\n', s);
    fprintf('%.10g\n', t_i);
    fprintf('%.10g\n', c_i);
    fprintf('%.10g\n', 100 * (1 - c_i / c_noinsp));
    fprintf('%.10g\n', ci_max);
end

% --- breakdown-cost scale sweep ----------------
f_list = [0.5 1 2];
for j = 1:length(f_list)
    s = f_list(j);
    t_i = solve_T(Ci, lam, mdel, ksh, Cp, s * Cf);
    c_i = C_of(t_i, Ci, lam, mdel, ksh, Cp, s * Cf);
    fprintf('%.10g\n', s);
    fprintf('%.10g\n', t_i);
    fprintf('%.10g\n', c_i);
    fprintf('%.10g\n', s * c_noinsp);
    fprintf('%.10g\n', 100 * (1 - c_i / (s * c_noinsp)));
end

% --- flatness around the optimum ---------------
c08 = C_of(0.8 * Ts, Ci, lam, mdel, ksh, Cp, Cf);
c125 = C_of(1.25 * Ts, Ci, lam, mdel, ksh, Cp, Cf);
fprintf('%.10g\n', c08);
fprintf('%.10g\n', 100 * (c08 / Cs - 1));
fprintf('%.10g\n', c125);
fprintf('%.10g\n', 100 * (c125 / Cs - 1));
target = 1.01 * Cs;
lo = 0.01 * Ts;
hi = Ts;
for it = 1:200
    mid = 0.5 * (lo + hi);
    if C_of(mid, Ci, lam, mdel, ksh, Cp, Cf) > target
        lo = mid;
    else
        hi = mid;
    end
end
t_lo = 0.5 * (lo + hi);
lo = Ts;
hi = 100 * Ts;
for it = 1:200
    mid = 0.5 * (lo + hi);
    if C_of(mid, Ci, lam, mdel, ksh, Cp, Cf) > target
        hi = mid;
    else
        lo = mid;
    end
end
t_hi = 0.5 * (lo + hi);
fprintf('%.10g\n', t_lo);
fprintf('%.10g\n', t_hi);
fprintf('%.10g\n', t_hi / t_lo);

% --- seeded Monte Carlo at T* ------------------
% Intervals are independent (perfect inspection
% clears latent defects), so simulate intervals:
% per class a Poisson(lam T*) count by Knuth's
% product method, each defect uniform in the
% interval, delay Weibull by inversion; it fails
% if delay < time left to the inspection.
nint = 10000;
tot_cost = 0;
tot_cost2 = 0;
tot_fail = 0;
tot_det = 0;
for n = 1:nint
    cost = Ci;
    for i = 1:nc
        mu_i = lam(i) * Ts;
        lim = exp(-mu_i);
        cnt = 0;
        pr = 1;
        while pr > lim
            state = mod(48271 * state, 2147483647);
            pr = pr * state / 2147483647;
            cnt = cnt + 1;
        end
        cnt = cnt - 1;
        for d = 1:cnt
            state = mod(48271 * state, 2147483647);
            left = Ts * (1 - state / 2147483647);
            state = mod(48271 * state, 2147483647);
            u = state / 2147483647;
            delay = eta(i) * (-log(1 - u))^(1 / ksh(i));
            if delay < left
                cost = cost + Cf(i);
                tot_fail = tot_fail + 1;
            else
                cost = cost + Cp(i);
                tot_det = tot_det + 1;
            end
        end
    end
    tot_cost = tot_cost + cost;
    tot_cost2 = tot_cost2 + cost^2;
end
mean_cost = tot_cost / nint;
var_cost = tot_cost2 / nint - mean_cost^2;
fprintf('%.10g\n', nint);
fprintf('%.10g\n', mean_cost / Ts);
fprintf('%.10g\n', sqrt(var_cost / nint) / Ts);
fprintf('%.10g\n', 365.25 * tot_fail / (nint * Ts));
fprintf('%.10g\n', 365.25 * tot_det / (nint * Ts));

function a = A_of(T, m, k)
    % Integral_0^T F(s) ds for Weibull delay with
    % mean m and shape k, in closed form.
    e = m / gamma(1 + 1 / k);
    a = T - (e / k) * gamma(1 / k) ...
        * gammainc((T / e)^k, 1 / k);
end

function f = F_of(T, m, k)
    e = m / gamma(1 + 1 / k);
    f = 1 - exp(-(T / e)^k);
end

function c = C_of(T, Ci, lam, mdel, ksh, Cp, Cf)
    c = Ci / T;
    for i = 1:length(lam)
        c = c + lam(i) * Cp(i) + lam(i) ...
            * (Cf(i) - Cp(i)) * A_of(T, mdel(i), ksh(i)) / T;
    end
end

function d = D_of(T, lam, mdel, ksh, Cp, Cf)
    % Marginal value of lengthening the interval;
    % sign(C') = sign(D - Ci), D increasing.
    d = 0;
    for i = 1:length(lam)
        d = d + lam(i) * (Cf(i) - Cp(i)) ...
            * (T * F_of(T, mdel(i), ksh(i)) ...
            - A_of(T, mdel(i), ksh(i)));
    end
end

function T = solve_T(Ci, lam, mdel, ksh, Cp, Cf)
    % Unique root of D(T) = Ci by bisection;
    % caller guarantees Ci < sum lam (Cf-Cp) m.
    lo = 1e-9;
    hi = 1;
    while D_of(hi, lam, mdel, ksh, Cp, Cf) < Ci
        hi = 2 * hi;
    end
    for it = 1:200
        mid = 0.5 * (lo + hi);
        if D_of(mid, lam, mdel, ksh, Cp, Cf) < Ci
            lo = mid;
        else
            hi = mid;
        end
    end
    T = 0.5 * (lo + hi);
end
