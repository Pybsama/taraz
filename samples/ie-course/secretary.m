% Optimal stopping: the secretary problem -- how
% long should a hiring panel (or a buyer watching
% sequential offers) observe before it must commit,
% when rejected candidates cannot be recalled?
%
% Classic model (no information, best-or-nothing).
% n candidates arrive in uniformly random order.
% Only relative rank among those seen is observed;
% a rejected candidate is gone.  The payoff is 1
% if the single best candidate overall is chosen,
% else 0.  Only a record (best so far) can ever be
% worth taking.  A threshold strategy with parameter
% r rejects the first r candidates outright, then
% takes the first record after them, and is forced
% to take the last candidate if no record appears.
% It succeeds exactly when the overall best sits at
% some position k > r and the best of the first
% k - 1 already lies inside the first r, so
%   P_n(r) = (r/n) sum_{k=r+1}^n 1/(k-1),  r >= 1,
%   P_n(0) = 1/n.
% The optimal r*(n) maximises this; r*(n)/n and
% P_n(r*(n)) both tend to 1/e = 0.367879... from
% above.  The expected stopping position is
%   E[tau] = r + sum_{i=r}^{n-1} r/i   (r >= 1),
% since P(tau > i) = r/i for r <= i < n (no record
% in positions r+1..i).  Threshold optimality among
% ALL strategies is not assumed here: the limited-
% recall dynamic program below with lag L = 0 is
% the exact optimal-stopping DP over states
% (i, b), i seen and current best at position b,
% and its value equals P_n(r*) -- the witness
% checks that equality, and brute-force permutation
% enumeration for small n checks P_n(r) and E[tau].
%
% Variant 1: cardinal payoff, full information.
% Values are iid Uniform[0,1] and the actual value
% is observed; maximise the expected chosen value.
% With m candidates still to come after the current
% one, the continuation value v_m obeys
%   v_0 = 0,  v_m = E[max(X, v_{m-1})]
%               = (1 + v_{m-1}^2)/2,
% and at position i one accepts iff x >= v_{n-i}:
% early thresholds are near 1, the last is 0.
% P(stop > i) = prod_{j<=i} v_{n-j}, which gives
% the stopping distribution and E[tau] in closed
% product form.  v_n tends to 1 as n grows.
%
% Variant 2: cardinal payoff, rank information
% only.  Values are iid Uniform[0,1] but only the
% relative rank j (1 = best so far) among the i
% seen is observed.  The expected value of a
% candidate of rank j among i is the order-
% statistic mean (i+1-j)/(i+1).  The optimal
% rank-based policy is the exact backward DP
%   w_{n+1} = 0,
%   w_i = (1/i) sum_{j=1}^i
%         max((i+1-j)/(i+1), w_{i+1}),
% accepting iff (i+1-j)/(i+1) >= w_{i+1}.  Early
% on w_{i+1} exceeds even a record's mean
% i/(i+1), so nothing is accepted; late, ranks
% well below record are worth taking.  For
% comparison, a classic threshold-r policy scored
% on expected value (not best-or-nothing) gives
%   E_r = sum_{i=r+1}^n r/((i-1)(i+1))
%         + r/(2(n+1)),   r >= 1,
% because P(stop at record i) = r/(i(i-1)), a
% record at i has mean value i/(i+1), no record
% after r has probability r/n, and then the forced
% last candidate has conditional mean n/(2(n+1)).
% Its best r is far smaller than 37: chasing the
% single best and chasing expected value are
% different objectives with different patience.
%
% Variant 3: limited recall (best-or-nothing).
% The best-so-far may be recalled while its age
% i - b is at most L positions; taking a current
% record is always allowed; at the end, if the
% best has aged out of the window, the last
% candidate is forced (and then certainly is not
% the best).  Exact DP over (i, b): immediate
% value i/n if b = i or i - b <= L (the best of
% the first i is the overall best with probability
% i/n), else unavailable; continuation
%   [V(i+1,i+1) + i V(i+1,b)]/(i+1),
% since position i+1 is a record with probability
% 1/(i+1).  L = 0 is the classic problem; L >= n-1
% recalls the overall best at the end, value 1.
% The DP also prices recalling BEFORE the best
% ages out, which a pure threshold rule cannot do.
%
% Variant 4: recall at a price in acceptance
% probability.  The best-so-far may be recalled at
% any time, but a recalled candidate accepts with
% probability q, independently; if the recall is
% refused the payoff is 0 (no fallback).  Same
% (i, b) DP with immediate value i/n for a current
% record and q i/n for a recalled earlier best.
% q = 0 is the classic problem, q = 1 is value 1.
%
% Instance: main n = 100, seed 20261227 for the
% Monte Carlo only (Park-Miller state =
% mod(48271 state, 2147483647)); every other number
% is exact combinatorics or an exact DP, not a
% simulation.  The Monte Carlo shuffles 1..100 by
% Fisher-Yates (positions n down to 2, one draw
% each) and plays the r = 37 threshold, 3000
% trials.  Out of scope: unknown n, arrival-time
% (Poisson) formulations, interview costs in money,
% ties, and candidates who reject offers outside
% variant 4.  Every number is this model only.
%
% Printed numbers, in order (%.10g, one per line):
%   header: n, seed, 1/e;
%   n sweep [5 10 20 50 100 200 500 1000], per n:
%     n, r*(n), P*(n), r*/n, P* - 1/e;
%   main curve r = [0 5 10 20 30 36 37 38 40 50
%     75 90 99], per r: r, P_100(r), E[tau],
%     gap to P* in percentage points;
%   heuristics r = [36 50 10 0 90] (floor(n/e),
%     half, tenth, take-first, wait-to-90), per
%     rule: r, P, relative gap percent vs P*,
%     E[tau];
%   cardinal summary: full-information v_100,
%     rank-only w_1, threshold-37 expected value,
%     best cardinal threshold r_c, its expected
%     value, random choice 1/2, oracle E[max]
%     = 100/101, v_100 - w_1, w_1 - E_37,
%     E_{r_c} - E_37;
%   full-information thresholds at positions
%     [1 10 25 50 75 90 99 100], per position:
%     i, threshold v_{n-i}, P(stop <= i);
%     then E[tau] under the full-info policy;
%   rank-only thresholds at the same positions,
%     per position: i, w_i, largest accepted
%     rank j*(i) (0 = accept nothing), smallest
%     accepted expected value (0 if none);
%   cardinal n sweep [5 10 20 50 100], per n:
%     n, v_n, w_1(n), v_n - w_1(n);
%   limited recall L = [0 1 2 5 10 25 50 99],
%     per L: L, optimal value, gain over classic
%     P* in percentage points;
%   recall acceptance q = [0 0.25 0.5 0.75 0.9 1],
%     per q: q, optimal value, gain over classic
%     P* in percentage points;
%   Monte Carlo: trials, success rate, standard
%     error, mean stopping position, its standard
%     error.
n = 100;
seed = 20261227;
fprintf('%.10g\n', n);
fprintf('%.10g\n', seed);
fprintf('%.10g\n', exp(-1));

% --- n sweep: exact optimal thresholds ---------
ns = [5 10 20 50 100 200 500 1000];
pstar = 0;
rstar = 0;
for t = 1:length(ns)
    nn = ns(t);
    % suffix(r+1) = sum_{k=r+1}^n 1/(k-1), r = 0..n-1
    suffix = zeros(1, nn + 1);
    for r = nn - 1:-1:1
        suffix(r + 1) = suffix(r + 2) + 1 / r;
    end
    best_p = 1 / nn;
    best_r = 0;
    for r = 1:nn - 1
        p = r / nn * suffix(r + 1);
        if p > best_p
            best_p = p;
            best_r = r;
        end
    end
    fprintf('%.10g\n', nn);
    fprintf('%.10g\n', best_r);
    fprintf('%.10g\n', best_p);
    fprintf('%.10g\n', best_r / nn);
    fprintf('%.10g\n', best_p - exp(-1));
    if nn == n
        pstar = best_p;
        rstar = best_r;
    end
end

% --- main P(r) curve and heuristics ------------
rs = [0 5 10 20 30 36 37 38 40 50 75 90 99];
for t = 1:length(rs)
    r = rs(t);
    p = P_of(n, r);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', p);
    fprintf('%.10g\n', Etau_of(n, r));
    fprintf('%.10g\n', 100 * (pstar - p));
end
rh = [36 50 10 0 90];
for t = 1:length(rh)
    r = rh(t);
    p = P_of(n, r);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', p);
    fprintf('%.10g\n', 100 * (1 - p / pstar));
    fprintf('%.10g\n', Etau_of(n, r));
end

% --- cardinal payoffs --------------------------
% Full-information continuation values v_m.
v = zeros(1, n + 1);   % v(m+1) holds v_m
for m = 1:n
    v(m + 1) = (1 + v(m)^2) / 2;
end
% Rank-only DP values w_i, w(n+1) = 0.
w = zeros(1, n + 1);
for i = n:-1:1
    s = 0;
    for j = 1:i
        s = s + max((i + 1 - j) / (i + 1), w(i + 1));
    end
    w(i) = s / i;
end
% Best threshold for expected value, by suffix sums.
csuf = zeros(1, n + 2);
for i = n:-1:2
    csuf(i) = csuf(i + 1) + 1 / ((i - 1) * (i + 1));
end
best_e = 0.5;
best_rc = 0;
for r = 1:n - 1
    e = r * csuf(r + 1) + r / (2 * (n + 1));
    if e > best_e
        best_e = e;
        best_rc = r;
    end
end
e37 = cardE_of(n, rstar);
fprintf('%.10g\n', v(n + 1));
fprintf('%.10g\n', w(1));
fprintf('%.10g\n', e37);
fprintf('%.10g\n', best_rc);
fprintf('%.10g\n', best_e);
fprintf('%.10g\n', 0.5);
fprintf('%.10g\n', n / (n + 1));
fprintf('%.10g\n', v(n + 1) - w(1));
fprintf('%.10g\n', w(1) - e37);
fprintf('%.10g\n', best_e - e37);

% Full-information thresholds and stopping law.
pos = [1 10 25 50 75 90 99 100];
surv = 1;
etau_full = 1;   % P(tau > 0)
cum = zeros(1, n);
for i = 1:n
    surv = surv * v(n - i + 1);
    cum(i) = 1 - surv;
    if i < n
        etau_full = etau_full + surv;
    end
end
for t = 1:length(pos)
    i = pos(t);
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', v(n - i + 1));
    fprintf('%.10g\n', cum(i));
end
fprintf('%.10g\n', etau_full);

% Rank-only acceptance ranks.
for t = 1:length(pos)
    i = pos(t);
    jstar = 0;
    for j = 1:i
        if (i + 1 - j) / (i + 1) >= w(i + 1)
            jstar = j;
        end
    end
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', w(i));
    fprintf('%.10g\n', jstar);
    if jstar > 0
        fprintf('%.10g\n', (i + 1 - jstar) / (i + 1));
    else
        fprintf('%.10g\n', 0);
    end
end

% Cardinal n sweep.
nc_list = [5 10 20 50 100];
for t = 1:length(nc_list)
    nn = nc_list(t);
    fprintf('%.10g\n', nn);
    fprintf('%.10g\n', v(nn + 1));
    w1 = rankcard_of(nn);
    fprintf('%.10g\n', w1);
    fprintf('%.10g\n', v(nn + 1) - w1);
end

% --- limited recall ----------------------------
Ls = [0 1 2 5 10 25 50 99];
for t = 1:length(Ls)
    val = limrecall_of(n, Ls(t));
    fprintf('%.10g\n', Ls(t));
    fprintf('%.10g\n', val);
    fprintf('%.10g\n', 100 * (val - pstar));
end

% --- recall with acceptance probability q ------
qs = [0 0.25 0.5 0.75 0.9 1];
for t = 1:length(qs)
    val = recallq_of(n, qs(t));
    fprintf('%.10g\n', qs(t));
    fprintf('%.10g\n', val);
    fprintf('%.10g\n', 100 * (val - pstar));
end

% --- seeded Monte Carlo, threshold r* ----------
trials = 3000;
state = seed;
succ = 0;
tau_sum = 0;
tau2_sum = 0;
for t = 1:trials
    a = 1:n;
    for i = n:-1:2
        state = mod(48271 * state, 2147483647);
        j = 1 + floor(state / 2147483647 * i);
        tmp = a(i);
        a(i) = a(j);
        a(j) = tmp;
    end
    best = 0;
    chosen = a(n);
    tau = n;
    for i = 1:n
        if i > rstar && a(i) > best
            chosen = a(i);
            tau = i;
            break;
        end
        if a(i) > best
            best = a(i);
        end
    end
    if chosen == n
        succ = succ + 1;
    end
    tau_sum = tau_sum + tau;
    tau2_sum = tau2_sum + tau^2;
end
rate = succ / trials;
mean_tau = tau_sum / trials;
var_tau = tau2_sum / trials - mean_tau^2;
fprintf('%.10g\n', trials);
fprintf('%.10g\n', rate);
fprintf('%.10g\n', sqrt(rate * (1 - rate) / trials));
fprintf('%.10g\n', mean_tau);
fprintf('%.10g\n', sqrt(var_tau / trials));

function p = P_of(n, r)
    if r == 0
        p = 1 / n;
    else
        s = 0;
        for k = r + 1:n
            s = s + 1 / (k - 1);
        end
        p = r / n * s;
    end
end

function e = Etau_of(n, r)
    if r == 0
        e = 1;
    else
        e = r;
        for i = r:n - 1
            e = e + r / i;
        end
    end
end

function e = cardE_of(n, r)
    if r == 0
        e = 0.5;
    else
        s = 0;
        for i = r + 1:n
            s = s + r / ((i - 1) * (i + 1));
        end
        e = s + r / (2 * (n + 1));
    end
end

function w1 = rankcard_of(n)
    wnext = 0;
    w1 = 0;
    for i = n:-1:1
        s = 0;
        for j = 1:i
            s = s + max((i + 1 - j) / (i + 1), wnext);
        end
        wnext = s / i;
        w1 = wnext;
    end
end

function val = limrecall_of(n, L)
    % Exact optimal value with recall lag L, DP
    % over (i, b); V(i, b) for b <= i.
    V = zeros(n + 1, n + 1);
    for b = 1:n
        if b == n || n - b <= L
            V(n, b) = 1;
        else
            V(n, b) = 0;
        end
    end
    for i = n - 1:-1:1
        for b = 1:i
            cont = (V(i + 1, i + 1) + i * V(i + 1, b)) ...
                / (i + 1);
            if b == i || i - b <= L
                V(i, b) = max(i / n, cont);
            else
                V(i, b) = cont;
            end
        end
    end
    val = V(1, 1);
end

function val = recallq_of(n, q)
    % Exact optimal value when a recalled earlier
    % best accepts with probability q (refusal = 0).
    V = zeros(n + 1, n + 1);
    for b = 1:n
        if b == n
            V(n, b) = 1;
        else
            V(n, b) = q;
        end
    end
    for i = n - 1:-1:1
        for b = 1:i
            cont = (V(i + 1, i + 1) + i * V(i + 1, b)) ...
                / (i + 1);
            if b == i
                V(i, b) = max(i / n, cont);
            else
                V(i, b) = max(q * i / n, cont);
            end
        end
    end
    val = V(1, 1);
end
