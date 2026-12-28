% Network revenue management: bid-price control on a
% two-leg network, exact dynamic program against
% first-come-first-served, static deterministic-LP
% bid prices, and a protection-level heuristic.
% emsr/emsrb protect nested fare classes on one leg
% and overbooking sells past one capacity; neither
% prices a product that consumes capacity on two
% legs at once. That displacement pricing is here.
%
% Network: leg 1 (A-B) and leg 2 (B-C), capacity
% C = 20 seats each. Three products: local A-B
% (fare 200, leg 1), local B-C (fare 200, leg 2),
% and through A-C (fare 350, both legs). Note
% 350 < 200 + 200: a through passenger pays less
% than the two locals whose seats are displaced.
% Booking horizon T = 60 periods; in each period
% one request arrives: A-B with probability 0.35,
% B-C with 0.35, A-C with 0.20, none with 0.10.
% Expected requests are 21, 21 and 12 against 20
% seats per leg (expected leg demand 33), so the
% legs are tight and accepting everything early
% (FCFS) crowds out later locals. Constructed
% exercise data, stated assumptions, not a real
% flight. No cancellations, no no-shows, fares
% fixed, decision is accept/reject on arrival.
%
% Exact optimum by backward dynamic programming.
% V_k(x1,x2) is the maximum expected remaining
% revenue with k periods to go and x1, x2 seats
% left; V_0 = 0 and
%   V_k(x) = sum_j p_j max(V_{k-1}(x),
%              f_j + V_{k-1}(x - a_j))
%            + p_0 V_{k-1}(x),
% where a_j is the leg-incidence vector of product
% j and the accept branch is dropped when a needed
% leg is full. The bid price of leg i in state
% (k,x) is the marginal seat value
%   pi_i(k,x) = V_k(x) - V_k(x - e_i),
% and a request is worth accepting exactly when
% its fare covers the displacement cost
% V_{k-1}(x) - V_{k-1}(x - a_j). For a one-leg
% product displacement cost IS the bid price; for
% the through product the sum pi_1 + pi_2 differs
% from the true displacement cost by an interaction
% term (the two seats are worth more, or less,
% together than separately), which the script
% measures over every state instead of assuming
% the textbook bid-price rule is exact.
%
% Benchmarks, each evaluated exactly by the same
% backward recursion with its accept rule frozen
% (no simulation anywhere in this script):
%   FCFS: accept whenever the legs have seats.
%   Static DLP bid price: the deterministic LP
%     max f'y  s.t. A y <= C, 0 <= y <= T p
%     (expected demand caps)
%     gives y = (20,20,0), value 8000, an upper
%     bound on the achievable expected revenue,
%     and leg duals (200,200). Used as fixed bid
%     prices they accept locals (200 >= 200) and
%     reject every through request (350 < 400),
%     all horizon long, however many seats remain
%     and however near departure is. Seats then
%     spoil: this static rule earns LESS than
%     FCFS, the standard failure of bid prices
%     that never look at time or remaining seats.
%   Protection level: locals always accepted;
%     a through request is accepted only while
%     both legs hold more than PL seats. PL is
%     scanned 0..20 exactly (PL = 0 is FCFS,
%     PL = 20 rejects all through, the static
%     DLP rule); the best PL sits between FCFS
%     and the optimum.
% Expected accepted counts per product and expected
% leftover seats per leg come from the forward
% state distribution under each policy; forward
% revenue must reproduce the backward value.
%
% Sensitivity: optimal and FCFS values as the
% through fare varies over [250 300 350 400 450]
% and as all arrival probabilities scale by
% [0.7 0.85 1.0] (load factor).
%
% Implementation: the state (x1,x2) is a matrix
% (row x1, column x2) and each recursion step is
% a shifted-matrix operation; a scalar loop over
% states was measured too slow in the interpreter
% (over two minutes, killed) and is not used.
%
% Print order (one number per line): C T; fares
% f(1..3); probabilities p(1..3) and p0; expected
% requests T*p(1..3); optimal value V_T(C,C);
% initial bid prices pi_1 pi_2 and their sum;
% displacement cost of a through seat pair at the
% start and (pi_1+pi_2) minus displacement; bid
% price path rows k = [60 50 40 30 20 10 5 1], each
% [k V_k(C,C) pi_1(k,C) pi_2(k,C)]; accept-threshold
% rows k = [60 40 20 10], each [k smallest diagonal
% x1=x2=x accepting through (21 = never) smallest
% x1 accepting local A-B when x2 = C]; DLP rows:
% y(1..3), DLP value, duals pi_1 pi_2, thresholds
% for the three products; policy values [optimal
% FCFS static-bid best-protection], best PL,
% gains of optimal over FCFS (absolute and %),
% over static bid, over best protection, and
% DLP bound minus optimal; protection scan values
% PL = 0..20; forward rows for [optimal FCFS
% static-bid best-protection], each [accepted
% A-B, B-C, A-C, leftover leg1, leg2, revenue];
% sensitivity f3 rows [f3 optimal FCFS];
% sensitivity load rows [scale optimal FCFS];
% checks: max Bellman residual, max symmetry
% error |V(x1,x2)-V(x2,x1)|, max concavity
% violation (marginal seat value rising in x),
% max |pi_1+pi_2 - displacement| over states with
% k >= 1, number of (k,x) states where the
% pi_1+pi_2 rule and the exact displacement rule
% disagree on a through request, max forward-vs-
% backward revenue difference over the 4 policies.

C = 20;
T = 60;
f = [200 200 350];
p = [0.35 0.35 0.20];
p0 = 1 - sum(p);

% --- exact DP, Vall(:,:,k+1) = V_k -------------------
Vall = dp_solve(f, p, C, T);
Vopt = Vall(C + 1, C + 1, T + 1);
pi1_0 = Vopt - Vall(C, C + 1, T + 1);
pi2_0 = Vopt - Vall(C + 1, C, T + 1);
disp0 = Vopt - Vall(C, C, T + 1);

% --- bid price path at full capacity ------------------
ks = [60 50 40 30 20 10 5 1];
path = zeros(8, 4);
for i = 1:8
    k = ks(i);
    path(i, :) = [k Vall(C + 1, C + 1, k + 1) ...
        Vall(C + 1, C + 1, k + 1) - Vall(C, C + 1, k + 1) ...
        Vall(C + 1, C + 1, k + 1) - Vall(C + 1, C, k + 1)];
end

% --- accept thresholds --------------------------------
kt = [60 40 20 10];
thr = zeros(4, 3);
for i = 1:4
    k = kt(i);
    x_through = C + 1;          % 21 = never on diagonal
    for x = 1:C
        dcost = Vall(x + 1, x + 1, k) - Vall(x, x, k);
        if f(3) >= dcost && x_through == C + 1
            x_through = x;
        end
    end
    x_local = C + 1;
    for x = 1:C
        dcost = Vall(x + 1, C + 1, k) - Vall(x, C + 1, k);
        if f(1) >= dcost && x_local == C + 1
            x_local = x;
        end
    end
    thr(i, :) = [k x_through x_local];
end

% --- deterministic LP and its duals -------------------
A = [1 0 1; 0 1 1];
[y_dlp, fval, ~, ~, lam] = linprog(-f', A, [C; C], ...
    [], [], [0; 0; 0], (T * p)');
dlp_val = -fval;
bid_static = lam.ineqlin';      % leg duals = bid prices
thr_static = bid_static * A;    % product thresholds

% --- policy values by exact recursion -----------------
% mode 1 optimal, 2 FCFS, 3 static bid, 4 protection PL
val_opt = policy_value(1, 0, f, p, C, T, Vall, thr_static);
val_fcfs = policy_value(2, 0, f, p, C, T, Vall, thr_static);
val_bid = policy_value(3, 0, f, p, C, T, Vall, thr_static);
prot = zeros(1, C + 1);
for PL = 0:C
    prot(PL + 1) = policy_value(4, PL, f, p, C, T, ...
        Vall, thr_static);
end
[val_prot, pl_idx] = max(prot);
best_pl = pl_idx - 1;

% --- forward distribution statistics ------------------
fwd = zeros(4, 6);
fwd(1, :) = forward_stats(1, 0, f, p, C, T, Vall, thr_static);
fwd(2, :) = forward_stats(2, 0, f, p, C, T, Vall, thr_static);
fwd(3, :) = forward_stats(3, 0, f, p, C, T, Vall, thr_static);
fwd(4, :) = forward_stats(4, best_pl, f, p, C, T, ...
    Vall, thr_static);

% --- sensitivity ---------------------------------------
f3s = [250 300 350 400 450];
sens_f = zeros(5, 3);
for i = 1:5
    fi = f;
    fi(3) = f3s(i);
    Vi = dp_solve(fi, p, C, T);
    sens_f(i, :) = [f3s(i) Vi(C + 1, C + 1, T + 1) ...
        policy_value(2, 0, fi, p, C, T, Vi, thr_static)];
end
scales = [0.7 0.85 1.0];
sens_s = zeros(3, 3);
for i = 1:3
    pi_ = p * scales(i);
    Vi = dp_solve(f, pi_, C, T);
    sens_s(i, :) = [scales(i) Vi(C + 1, C + 1, T + 1) ...
        policy_value(2, 0, f, pi_, C, T, Vi, thr_static)];
end

% --- checks (vectorised over states) -------------------
chk_bell = 0;
chk_sym = 0;
chk_conc = -1e18;
chk_gap = 0;
n_disagree = 0;
for k = 1:T
    Vp = Vall(:, :, k);
    V = Vall(:, :, k + 1);
    rhs = p0 * Vp;
    for j = 1:3
        rhs = rhs + p(j) * max(Vp, acc_mat(Vp, f(j), j));
    end
    chk_bell = max(chk_bell, max(max(abs(V - rhs))));
    chk_sym = max(chk_sym, max(max(abs(V - V'))));
    pi_sum = (Vp(2:end, 2:end) - Vp(1:end-1, 2:end)) ...
        + (Vp(2:end, 2:end) - Vp(2:end, 1:end-1));
    dcost = Vp(2:end, 2:end) - Vp(1:end-1, 1:end-1);
    chk_gap = max(chk_gap, max(max(abs(pi_sum - dcost))));
    n_disagree = n_disagree + sum(sum(abs( ...
        (f(3) >= pi_sum) - (f(3) >= dcost))));
    marg1 = V(2:end, :) - V(1:end-1, :);
    chk_conc = max(chk_conc, ...
        max(max(marg1(2:end, :) - marg1(1:end-1, :))));
    marg2 = V(:, 2:end) - V(:, 1:end-1);
    chk_conc = max(chk_conc, ...
        max(max(marg2(:, 2:end) - marg2(:, 1:end-1))));
end
vals = [val_opt val_fcfs val_bid val_prot];
chk_fwd = max(abs(fwd(:, 6)' - vals));

% --- print ----------------------------------------------
fprintf('%.10g\n', C);
fprintf('%.10g\n', T);
print_vec(f);
print_vec(p);
fprintf('%.10g\n', p0);
print_vec(T * p);
fprintf('%.10g\n', Vopt);
fprintf('%.10g\n', pi1_0);
fprintf('%.10g\n', pi2_0);
fprintf('%.10g\n', pi1_0 + pi2_0);
fprintf('%.10g\n', disp0);
fprintf('%.10g\n', (pi1_0 + pi2_0) - disp0);
print_mat(path);
print_mat(thr);
print_vec(y_dlp');
fprintf('%.10g\n', dlp_val);
print_vec(bid_static);
print_vec(thr_static);
print_vec(vals);
fprintf('%.10g\n', best_pl);
fprintf('%.10g\n', val_opt - val_fcfs);
fprintf('%.10g\n', 100 * (val_opt - val_fcfs) / val_fcfs);
fprintf('%.10g\n', val_opt - val_bid);
fprintf('%.10g\n', val_opt - val_prot);
fprintf('%.10g\n', dlp_val - val_opt);
print_vec(prot);
print_mat(fwd);
print_mat(sens_f);
print_mat(sens_s);
fprintf('%.10g\n', chk_bell);
fprintf('%.10g\n', chk_sym);
fprintf('%.10g\n', chk_conc);
fprintf('%.10g\n', chk_gap);
fprintf('%.10g\n', n_disagree);
fprintf('%.10g\n', chk_fwd);

function A = acc_mat(V, fare, j)
    % accept-value matrix: A(x) = fare + V(x - a_j) where
    % the needed legs have seats, A(x) = V(x) elsewhere
    % (so max(V, A) is the optimal branch value)
    A = V;
    if j == 1
        A(2:end, :) = fare + V(1:end-1, :);
    elseif j == 2
        A(:, 2:end) = fare + V(:, 1:end-1);
    else
        A(2:end, 2:end) = fare + V(1:end-1, 1:end-1);
    end
end

function Vall = dp_solve(f, p, C, T)
    % Vall(:,:,k+1) = V_k, k = 0..T periods remaining
    Vall = zeros(C + 1, C + 1, T + 1);
    p0 = 1 - sum(p);
    for k = 1:T
        Vp = Vall(:, :, k);
        V = p0 * Vp;
        for j = 1:3
            V = V + p(j) * max(Vp, acc_mat(Vp, f(j), j));
        end
        Vall(:, :, k + 1) = V;
    end
end

function M = accept_mask(mode, param, j, k, f, C, ...
        Vall, thr_static)
    % 0/1 matrix over states (x1,x2): accept product j
    % with k periods remaining. Mode 1 optimal (against
    % V_{k-1}), 2 FCFS, 3 static bid, 4 protection PL.
    X1 = repmat((0:C)', 1, C + 1);
    X2 = repmat(0:C, C + 1, 1);
    if j == 1
        feas = X1 >= 1;
    elseif j == 2
        feas = X2 >= 1;
    else
        feas = (X1 >= 1) .* (X2 >= 1);
    end
    if mode == 1
        Vp = Vall(:, :, k);
        M = feas .* (acc_mat(Vp, f(j), j) >= Vp);
    elseif mode == 2
        M = feas;
    elseif mode == 3
        M = feas * (f(j) >= thr_static(j));
    else
        if j == 3
            M = feas .* (X1 > param) .* (X2 > param);
        else
            M = feas;
        end
    end
end

function val = policy_value(mode, param, f, p, C, T, ...
        Vall, thr_static)
    % exact expected revenue of a frozen accept rule,
    % backward recursion from V_0 = 0
    V = zeros(C + 1, C + 1);
    p0 = 1 - sum(p);
    for k = 1:T
        Vn = p0 * V;
        for j = 1:3
            M = accept_mask(mode, param, j, k, f, C, ...
                Vall, thr_static);
            Vn = Vn + p(j) * (M .* acc_mat(V, f(j), j) ...
                + (1 - M) .* V);
        end
        V = Vn;
    end
    val = V(C + 1, C + 1);
end

function st = forward_stats(mode, param, f, p, C, T, ...
        Vall, thr_static)
    % [accepted(1..3) leftover(1..2) revenue] from the
    % forward state distribution under the policy
    dist = zeros(C + 1, C + 1);
    dist(C + 1, C + 1) = 1;
    acc = zeros(1, 3);
    revenue = 0;
    p0 = 1 - sum(p);
    for t = 1:T
        k = T - t + 1;      % periods remaining incl. now
        nd = p0 * dist;
        for j = 1:3
            M = accept_mask(mode, param, j, k, f, C, ...
                Vall, thr_static);
            mass = p(j) * dist .* M;
            acc(j) = acc(j) + sum(sum(mass));
            revenue = revenue + f(j) * sum(sum(mass));
            nd = nd + p(j) * dist .* (1 - M);
            if j == 1
                nd(1:end-1, :) = nd(1:end-1, :) ...
                    + mass(2:end, :);
            elseif j == 2
                nd(:, 1:end-1) = nd(:, 1:end-1) ...
                    + mass(:, 2:end);
            else
                nd(1:end-1, 1:end-1) = ...
                    nd(1:end-1, 1:end-1) ...
                    + mass(2:end, 2:end);
            end
        end
        dist = nd;
    end
    X1 = repmat((0:C)', 1, C + 1);
    X2 = repmat(0:C, C + 1, 1);
    st = [acc sum(sum(X1 .* dist)) ...
        sum(sum(X2 .* dist)) revenue];
end

function print_vec(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function print_mat(M)
    [r, c] = size(M);
    for i = 1:r
        for j = 1:c
            fprintf('%.10g\n', M(i, j));
        end
    end
end
