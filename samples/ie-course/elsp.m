% Economic lot scheduling (ELSP): four products sharing
% one machine, rotation (common cycle) against basic-
% period power-of-two cycles, with the independent-cycle
% relaxation as lower bound. lotsize.m sizes lots for ONE
% item over time and clsp.m is capacitated lot sizing in
% discrete periods; neither schedules several products
% in continuous time on a single machine, which is the
% ELSP.
%
% System. Product i has constant demand d(i) units per
% week and production rate p(i) units per week on the
% machine, so rho(i) = d(i)/p(i) is the fraction of
% machine time its production alone needs. A production
% run of i costs a setup A(i) and takes setup time s(i)
% weeks, during which the machine makes nothing. Holding
% one unit of i for a week costs h(i). Demand must be
% met from stock, no backorders. Constructed exercise
% data, stated assumptions, not a real plant.
%
% One product on a cycle of length T (run every T weeks,
% lot Q = d*T, run length rho*T): stock rises at p - d
% during the run and falls at d outside it, peaking at
% d*T*(1 - rho) and averaging half the peak. Cost per
% week is therefore
%   A/T + h*d*(1 - rho)*T/2.
% The (1 - rho) factor is the finite-production-rate
% correction: stock is consumed while it is being made.
%
% Policies compared:
%   1. Independent cycles (lower bound): each product at
%      its own EPQ cycle T(i) = sqrt(2*A(i)/(h(i)*d(i)*
%      (1 - rho(i)))). This ignores that runs of different
%      products cannot overlap, so no schedule need exist
%      at these cycles; its cost bounds every feasible
%      policy from below. Its machine load
%      sum rho + sum s(i)/T(i) is a necessary feasibility
%      check only.
%   2. Common cycle (rotation): every product once per
%      cycle T, in fixed sequence. Cost per week
%      sum A/T + T/2 * sum h*d*(1 - rho), minimised at
%      T* = sqrt(2*sum A / sum h*d*(1 - rho)), but a
%      rotation fits in T only if setups plus runs fit:
%      T >= Tmin = sum s / (1 - sum rho). The used cycle
%      is max(T*, Tmin); when Tmin binds the machine is
%      busy the whole cycle. A rotation schedule always
%      exists at any feasible T (the witness builds and
%      simulates one), so this policy is implementable.
%   3. Basic period, power of two: T(i) = 2^k(i) * B with
%      integer k(i) >= 0 and base period B. For fixed k
%      the cost is num/B + den*B/2 with num = sum
%      A(i)/2^k(i), den = sum h*d*(1-rho)*2^k(i), so
%      B* = sqrt(2*num/den); feasibility (necessary load
%      condition) needs B >= Bmin = (sum s(i)/2^k(i)) /
%      (1 - sum rho), and the used B is max(B*, Bmin).
%      All k vectors with entries 0..4 and minimum 0 are
%      enumerated (a common shift of all k is absorbed by
%      B, so minimum 0 loses nothing); the runner-up
%      cost and its k are printed too. The load condition
%      is necessary, not sufficient: a conflict-free
%      sequence at these cycles is not constructed here,
%      and the .md says so plainly.
%   4. Naive cycles: T(i) = sqrt(2*A(i)/(h(i)*d(i))),
%      the purchased-item EOQ cycle that ignores the
%      (1 - rho) correction, then charged at true cost.
%
% Sensitivity: the whole comparison under setup costs
% doubled, holding costs doubled, demand scaled by 1.15
% (machine load near saturation), and setup times
% doubled (the common cycle becomes feasibility-bound
% and the power-of-two exponents change).
%
% Print order (one number per line): n; d; p; A; h; s;
% rho; total rho; then per product under independent
% cycles: T, Q, run length, peak stock, average stock,
% setup cost/week, holding cost/week, total cost/week;
% lower bound; independent load; common cycle: sum A,
% sum h*d*(1-rho), T*, Tmin, T used, constrained flag
% (1 if Tmin > T*), setup/week, holding/week, cost/week,
% load, idle fraction, gap over lower bound absolute and
% percent; per product under the common cycle: T, Q,
% run, peak, average, setup/week, holding/week,
% cost/week;
% basic period: k (4), B*, Bmin, B used, T per product,
% setup/week, holding/week, cost/week, load, gap absolute
% and percent, runner-up cost, runner-up k (4), number
% of k vectors evaluated; per product under basic
% period: T, Q, run, peak, average, setup/week,
% holding/week, cost/week; naive: T per product, true
% cost/week per product, total, gap absolute and percent,
% load; then four sensitivity rows, each: total rho,
% lower bound, independent load, T*, Tmin, T used,
% common cost, common load, basic B*, Bmin, B used,
% basic cost, basic load, k (4), runner-up cost, naive
% cost, naive load; checks: per-product common costs
% summed minus common cost, per-product basic costs
% summed minus basic cost, basic cost minus lower bound,
% common cost minus basic cost, 1 minus basic load,
% 1 minus common load.

n = 4;
d = [400 320 240 180];
p = [2000 1600 1200 1200];
A = [70 120 180 260];
h = [0.25 0.18 0.12 0.08];
s = [0.06 0.08 0.10 0.12];

rho = d ./ p;
g = h .* d .* (1 - rho);       % holding slope per product

% --- independent cycles (lower bound) -----------------
T_ind = sqrt(2 * A ./ g);
c_ind = A ./ T_ind + g .* T_ind / 2;
LB = sum(c_ind);
load_ind = sum(rho) + sum(s ./ T_ind);

% --- common cycle --------------------------------------
SA = sum(A);
SH = sum(g);
T_star = sqrt(2 * SA / SH);
T_min = sum(s) / (1 - sum(rho));
T_used = max(T_star, T_min);
constrained = 0;
if T_min > T_star
    constrained = 1;
end
common_setup = SA / T_used;
common_hold = SH * T_used / 2;
common_cost = common_setup + common_hold;
common_load = sum(rho) + sum(s) / T_used;
T_common = T_used * ones(1, n);

% --- basic period, power of two ------------------------
[bp_cost, bp_k, bp_Bstar, bp_Bmin, bp_B, bp_load, ...
    bp_runner, bp_runner_k, bp_n] = basic_period(A, g, s, rho);
T_bp = bp_B * (2 .^ bp_k);
bp_setup = sum(A ./ T_bp);
bp_hold = sum(g .* T_bp) / 2;

% --- naive cycles (no finite-rate correction) ----------
T_naive = sqrt(2 * A ./ (h .* d));
c_naive = A ./ T_naive + g .* T_naive / 2;
naive_cost = sum(c_naive);
naive_load = sum(rho) + sum(s ./ T_naive);

% --- sensitivity ---------------------------------------
scen = zeros(4, 20);
scen(1, :) = solve_all(d, p, 2 * A, h, s);
scen(2, :) = solve_all(d, p, A, 2 * h, s);
scen(3, :) = solve_all(1.15 * d, p, A, h, s);
scen(4, :) = solve_all(d, p, A, h, 2 * s);

% --- print ---------------------------------------------
fprintf('%.10g\n', n);
print_vec(d);
print_vec(p);
print_vec(A);
print_vec(h);
print_vec(s);
print_vec(rho);
fprintf('%.10g\n', sum(rho));
print_detail(T_ind, d, rho, A, g);
fprintf('%.10g\n', LB);
fprintf('%.10g\n', load_ind);
fprintf('%.10g\n', SA);
fprintf('%.10g\n', SH);
fprintf('%.10g\n', T_star);
fprintf('%.10g\n', T_min);
fprintf('%.10g\n', T_used);
fprintf('%.10g\n', constrained);
fprintf('%.10g\n', common_setup);
fprintf('%.10g\n', common_hold);
fprintf('%.10g\n', common_cost);
fprintf('%.10g\n', common_load);
fprintf('%.10g\n', 1 - common_load);
fprintf('%.10g\n', common_cost - LB);
fprintf('%.10g\n', 100 * (common_cost / LB - 1));
print_detail(T_common, d, rho, A, g);
print_vec(bp_k);
fprintf('%.10g\n', bp_Bstar);
fprintf('%.10g\n', bp_Bmin);
fprintf('%.10g\n', bp_B);
print_vec(T_bp);
fprintf('%.10g\n', bp_setup);
fprintf('%.10g\n', bp_hold);
fprintf('%.10g\n', bp_cost);
fprintf('%.10g\n', bp_load);
fprintf('%.10g\n', bp_cost - LB);
fprintf('%.10g\n', 100 * (bp_cost / LB - 1));
fprintf('%.10g\n', bp_runner);
print_vec(bp_runner_k);
fprintf('%.10g\n', bp_n);
print_detail(T_bp, d, rho, A, g);
print_vec(T_naive);
print_vec(c_naive);
fprintf('%.10g\n', naive_cost);
fprintf('%.10g\n', naive_cost - LB);
fprintf('%.10g\n', 100 * (naive_cost / LB - 1));
fprintf('%.10g\n', naive_load);
for r = 1:4
    print_vec(scen(r, :));
end
fprintf('%.10g\n', sum(A ./ T_common + g .* T_common / 2) ...
    - common_cost);
fprintf('%.10g\n', bp_setup + bp_hold - bp_cost);
fprintf('%.10g\n', bp_cost - LB);
fprintf('%.10g\n', common_cost - bp_cost);
fprintf('%.10g\n', 1 - bp_load);
fprintf('%.10g\n', 1 - common_load);

function print_vec(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function print_detail(T, d, rho, A, g)
    % Per product: T, Q, run, peak, average, setup/week,
    % holding/week, cost/week. For the common and basic
    % policies T is printed elsewhere, so the caller
    % accepts the repeat: one uniform block shape.
    for i = 1:length(d)
        fprintf('%.10g\n', T(i));
        fprintf('%.10g\n', d(i) * T(i));
        fprintf('%.10g\n', rho(i) * T(i));
        fprintf('%.10g\n', d(i) * T(i) * (1 - rho(i)));
        fprintf('%.10g\n', d(i) * T(i) * (1 - rho(i)) / 2);
        fprintf('%.10g\n', A(i) / T(i));
        fprintf('%.10g\n', g(i) * T(i) / 2);
        fprintf('%.10g\n', A(i) / T(i) + g(i) * T(i) / 2);
    end
end

function [cost, kbest, Bstar, Bmin, Bused, load, ...
        runner, krunner, nvec] = basic_period(A, g, s, rho)
    % Enumerate k in 0..4 with minimum 0; for each, the
    % cheapest feasible B is max(B*, Bmin).
    cost = Inf;
    runner = Inf;
    kbest = zeros(1, 4);
    krunner = zeros(1, 4);
    Bstar = 0;
    Bmin = 0;
    Bused = 0;
    load = 0;
    nvec = 0;
    for k1 = 0:4
        for k2 = 0:4
            for k3 = 0:4
                for k4 = 0:4
                    k = [k1 k2 k3 k4];
                    if min(k) > 0
                        continue;
                    end
                    nvec = nvec + 1;
                    mult = 2 .^ k;
                    num = sum(A ./ mult);
                    den = sum(g .* mult);
                    Bs = sqrt(2 * num / den);
                    Bm = sum(s ./ mult) / (1 - sum(rho));
                    Bu = max(Bs, Bm);
                    c = num / Bu + den * Bu / 2;
                    if c < cost
                        runner = cost;
                        krunner = kbest;
                        cost = c;
                        kbest = k;
                        Bstar = Bs;
                        Bmin = Bm;
                        Bused = Bu;
                        load = sum(rho) ...
                            + sum(s ./ (mult * Bu));
                    elseif c < runner
                        runner = c;
                        krunner = k;
                    end
                end
            end
        end
    end
end

function row = solve_all(d, p, A, h, s)
    % One sensitivity row: [rho_tot LB load_ind T* Tmin
    % T_used common_cost common_load B* Bmin B_used
    % basic_cost basic_load k(4) runner naive_cost
    % naive_load]
    rho = d ./ p;
    g = h .* d .* (1 - rho);
    T_ind = sqrt(2 * A ./ g);
    LB = sum(A ./ T_ind + g .* T_ind / 2);
    load_ind = sum(rho) + sum(s ./ T_ind);
    T_star = sqrt(2 * sum(A) / sum(g));
    T_min = sum(s) / (1 - sum(rho));
    T_used = max(T_star, T_min);
    common_cost = sum(A) / T_used + sum(g) * T_used / 2;
    common_load = sum(rho) + sum(s) / T_used;
    [bp_cost, bp_k, bp_Bstar, bp_Bmin, bp_B, bp_load, ...
        bp_runner, ~, ~] = basic_period(A, g, s, rho);
    T_naive = sqrt(2 * A ./ (h .* d));
    naive_cost = sum(A ./ T_naive + g .* T_naive / 2);
    naive_load = sum(rho) + sum(s ./ T_naive);
    row = [sum(rho) LB load_ind T_star T_min T_used ...
        common_cost common_load bp_Bstar bp_Bmin bp_B ...
        bp_cost bp_load bp_k bp_runner naive_cost ...
        naive_load];
end
