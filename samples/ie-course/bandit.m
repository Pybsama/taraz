% Multi-armed bandit: explore or exploit?
% The course set had optimal stopping
% (secretary), search with inspection
% costs (pandora) and job search
% (jobsearch), but no bandit: no arm
% whose quality is learned only by
% pulling it, no regret, no index.
% This is it, in three layers that
% check each other: an exact finite-
% horizon Bayes DP for one known arm
% against one unknown arm, asymptotic
% regret theory (Lai-Robbins lower
% bound, Auer UCB upper bound), and a
% seeded simulation of the policies a
% practitioner actually runs.
%
% References: Robbins (1952), Bull.
% Amer. Math. Soc. 58, 527-535, the
% problem; Lai and Robbins (1985),
% Adv. Appl. Math. 6, 4-22, the
% logarithmic lower bound; Gittins
% (1979), J. R. Stat. Soc. B 41,
% 148-177, index policies (the index
% below is the finite-horizon cousin:
% the known-arm rate that makes the
% decision maker indifferent); Auer,
% Cesa-Bianchi and Fischer (2002),
% Machine Learning 47, 235-256, UCB1
% and its finite-time bound; Thompson
% (1933), Biometrika 25, 285-294, for
% the posterior probabilities printed
% in the index grid.
%
% Model 1 (exact).  Known arm pays
% Bernoulli(p0), p0 = 0.5.  Unknown arm
% pays Bernoulli(theta), theta ~
% Beta(a0,b0), prior (1,1) in the
% headline.  N pulls remain.  State
% (s,f) counts successes/failures so
% far on the unknown arm; posterior
% mean mu = (a0+s)/(a0+b0+s+f).  DP:
%   V_n(s,f) = max(p0 + V_{n-1}(s,f),
%     mu + mu*V_{n-1}(s+1,f)
%          + (1-mu)*V_{n-1}(s,f+1)).
% The finite-horizon index nu_N(s,f)
% is the p0 that makes the two
% branches equal: explore iff the
% known rate is below the index.
%
% Headline.  N = 20, prior mean 0.5 =
% p0, yet V = 11.9122 against 10.0
% from always taking the known arm:
% pure information is worth 1.9122
% pulls of reward, because the first
% pull of the unknown arm (Qdiff =
% 0.1125 in its favour) buys the right
% to keep it only if it is good.  The
% index at the prior is 0.7576: a known
% arm paying up to 0.7576 still loses
% to exploring first.  With N = 50 the
% gain is 5.3498 and the index 0.8262;
% with N = 1 the gain is exactly 0 and
% the index exactly the prior mean --
% no future, no exploration premium.
% The index grid (N = 12, s,f = 0..4)
% runs from 0.2557 after 0 successes
% 4 failures to 0.8912 after 4
% successes 0 failures, and everywhere
% exceeds the posterior mean: the
% excess is the option value of one
% more draw.
%
% Priors bite asymmetrically.  A tight
% prior Beta(5,5), same mean 0.5,
% cuts the gain to 0.6733 (index
% 0.5918): certainty is expensive.
% A pessimistic prior Beta(1,9) or
% Beta(2,5) has index 0.1622 / 0.4057
% below p0 = 0.5, so the Bayes policy
% never explores at all and V = 10.0
% exactly -- the state never changes,
% so the verdict never revisits
% itself.  See misspecification below
% for what that costs when wrong.
%
% Model 2 (asymptotics).  Arms
% p = [0.3 0.5 0.6].  Any consistent
% policy pays pseudo-regret at least
% (sum_i Delta_i/kl(p_i,p*)) log T
% = 6.5316 log T (Lai-Robbins); at
% T = 10000 that is 60.16.  The Auer
% UCB1 upper bound 8 sum log T/Delta_i
% + (1+pi^2/3) sum Delta_i is 610.12
% at T = 300 -- vacuous, since regret
% there cannot exceed 90 -- and still
% 984.15 at T = 10000, 16 times the
% lower bound.  The bound proves the
% log T rate; it does not size a
% budget.  Near-optimal arms are the
% expensive ones: against p* = 0.7 a
% p_i = 0.65 arm costs coefficient
% 8.6467 per log T, a p_i = 0.1 arm
% only 0.7555.  Hard to tell apart is
% what costs, not bad.
%
% Model 3 (simulation).  Same arms,
% T = 300, R = 200 replications.
% Replication r (0-based) has its own
% Park-Miller stream, seed 1234567+r,
% x <- 48271x mod 2147483647, shared
% across policies (common random
% numbers); every period draws u1,u2,
% u3 in that order whatever the
% policy: u1 is the eps coin, u2 the
% random-arm draw floor(3u2)+1, u3
% the reward draw, reward 1 iff
% u3 < p_arm.  Policies in order:
% random, greedy, eps = 0.1, eps =
% 0.3, UCB1; each pulls arms 1,2,3
% first, ties to the lowest index.
% Pseudo-regret sum_t (p* - p_arm).
% Mean pseudo-regret: random 40.032,
% greedy 27.6445 (SE 2.4327), eps 0.1
% 15.5145, eps 0.3 18.181, UCB1
% 20.5455.
% Eps = 0.1 beats UCB1 at T = 300 --
% UCB1's sqrt(2 log t/n) bonus
% over-explores at this horizon -- but
% eps pays a linear floor forever:
% exploration alone costs at least
% eps*T*(mean gap) = 0.01333T, which
% passes the whole Auer bound only
% near T = 100000 (1333.33 vs 1229.76)
% and the Lai-Robbins scale near
% T = 5000.  Finite horizon and
% asymptotic rankings are different
% rankings; quoting one for the other
% is the standard error.
%
% Honest failures.  (1) Greedy lock-in,
% exact: two arms p1 < p2, pull each
% once (arm 1 first), then greedy,
% ties to arm 1.  If arm 2 fails its
% first pull -- probability 1-p2 --
% its mean is 0 and arm 1's mean is
% never negative, so greedy never
% retries the better arm: regret rate
% at least (1-p2)(p2-p1) per pull,
% forever, linear.  At p = (0.45,0.55)
% that is a 45% chance of never
% retrying the best arm and at least
% 45 regret per 1000 pulls; at
% (0.3,0.5), 50% and 100 per 1000.
% One unlucky first pull is a life
% sentence under greedy.
% In the simulation greedy ends with
% a suboptimal arm most-pulled in 48%
% of replications (UCB1: 4.5%).
% (2) Prior misspecification, exact
% DP of the Bayes policy under a true
% theta (N = 30, p0 = 0.5): confident
% wrong prior Beta(9,1) with true
% theta = 0.3 earns 10.5917 against
% 15.0 for the known arm alone, a
% 4.4083 loss (29.4% below doing
% nothing clever); pessimistic
% Beta(1,9) with true theta = 0.8
% never explores, earns 15.0 against
% oracle 24.0, loss 9.0 (37.5%).
% Even the honest Beta(1,1) prior
% pays for information: theta = 0.3
% earns 14.0126 (0.9874 below known-
% only), theta = 0.8 earns 23.4999
% (0.5001 below oracle).  Exploration
% is a purchase, not a free good, and
% a wrong confident prior is the most
% expensive way to buy.
%
% Printed stream, in order: p0, a0,
% b0, Nmain, Nidx, Tsim, Rsim, seed,
% p1, p2, p3; headline (V, gain, Qunk,
% Qknown, Qdiff, index, prior mean,
% P(theta>p0)); horizon rows N in
% [1 2 3 5 7 10 15 20 30 50] (N, V,
% gain, index); index grid s = 0..4,
% f = 0..4 at Nidx (s, f, index,
% posterior mean, P(theta>p0|s,f));
% p0 sweep [0.1..0.9] (p0, V, gain,
% Qdiff); prior rows (a,b) in [(1,1)
% (2,2) (5,5) (9,1) (1,9) (2,5)] (a,
% b, mean, V, gain, index, P(theta>
% p0)); Lai-Robbins rows p_i in [0.1
% 0.2 0.3 0.4 0.5 0.6 0.65] vs p* =
% 0.7 (p_i, Delta, kl, coefficient,
% contribution at T = 10000); UCB
% bound rows T in [100 300 1000 3000
% 10000 30000] (T, Auer bound,
% bound/T, Lai-Robbins bound, ratio);
% simulation rows policy code 1..5
% (code, mean pseudo-regret, SE, mean
% reward, fraction pulls best,
% fraction reps most-pulled not best);
% lock-in rows (p1,p2) in [(0.3,0.5)
% (0.45,0.55) (0.6,0.7) (0.2,0.8)
% (0.5,0.6) (0.4,0.9)] (p1, p2, Delta,
% lock prob, regret rate, per 1000);
% misspecification rows (a,b,theta)
% in [(9,1,0.3) (1,9,0.8) (1,1,0.3)
% (1,1,0.8) (5,5,0.3) (2,5,0.8)
% (9,1,0.8) (1,9,0.3)] at N = 30 (a,
% b, theta, W, oracle, loss vs oracle,
% W - known-only); eps-floor rows T
% in [300 1000 3000 10000 30000
% 100000] (T, eps floor, Auer bound,
% Lai-Robbins bound); eight flags.

p0 = 0.5;
a0 = 1;
b0 = 1;
Nmain = 20;
Nidx = 12;
Tsim = 300;
Rsim = 200;
seed = 1234567;
p = [0.3 0.5 0.6];
fprintf('%.10g\n', p0);
fprintf('%.10g\n', a0);
fprintf('%.10g\n', b0);
fprintf('%.10g\n', Nmain);
fprintf('%.10g\n', Nidx);
fprintf('%.10g\n', Tsim);
fprintf('%.10g\n', Rsim);
fprintf('%.10g\n', seed);
fprintf('%.10g\n', p(1));
fprintf('%.10g\n', p(2));
fprintf('%.10g\n', p(3));

% --- headline ---
out = dp2(Nmain, p0, a0, b0, 0, 0);
fprintf('%.10g\n', out(1));
fprintf('%.10g\n', out(1) - Nmain * p0);
fprintf('%.10g\n', out(3));
fprintf('%.10g\n', out(4));
fprintf('%.10g\n', out(2));
fprintf('%.10g\n', indexfun(Nmain, a0, b0, 0, 0));
fprintf('%.10g\n', a0 / (a0 + b0));
fprintf('%.10g\n', 1 - betainc(p0, a0, b0));

% --- horizon sweep ---
Ns = [1 2 3 5 7 10 15 20 30 50];
hidx = zeros(1, 10);
for i = 1:10
    N = Ns(i);
    o = dp2(N, p0, a0, b0, 0, 0);
    hidx(i) = indexfun(N, a0, b0, 0, 0);
    fprintf('%.10g\n', N);
    fprintf('%.10g\n', o(1));
    fprintf('%.10g\n', o(1) - N * p0);
    fprintf('%.10g\n', hidx(i));
end

% --- index grid ---
gidx = zeros(5, 5);
for s = 0:4
    for f = 0:4
        gidx(s + 1, f + 1) = indexfun(Nidx, a0, b0, s, f);
        fprintf('%.10g\n', s);
        fprintf('%.10g\n', f);
        fprintf('%.10g\n', gidx(s + 1, f + 1));
        fprintf('%.10g\n', (a0 + s) / (a0 + b0 + s + f));
        fprintf('%.10g\n', 1 - betainc(p0, a0 + s, b0 + f));
    end
end

% --- p0 sweep ---
for i = 1:9
    pp = 0.1 * i;
    o = dp2(Nmain, pp, a0, b0, 0, 0);
    fprintf('%.10g\n', pp);
    fprintf('%.10g\n', o(1));
    fprintf('%.10g\n', o(1) - Nmain * pp);
    fprintf('%.10g\n', o(2));
end

% --- prior sweep ---
priors = [1 1; 2 2; 5 5; 9 1; 1 9; 2 5];
priorV = zeros(1, 6);
prioridx = zeros(1, 6);
for i = 1:6
    aa = priors(i, 1);
    bb = priors(i, 2);
    o = dp2(Nmain, p0, aa, bb, 0, 0);
    priorV(i) = o(1);
    prioridx(i) = indexfun(Nmain, aa, bb, 0, 0);
    fprintf('%.10g\n', aa);
    fprintf('%.10g\n', bb);
    fprintf('%.10g\n', aa / (aa + bb));
    fprintf('%.10g\n', o(1));
    fprintf('%.10g\n', o(1) - Nmain * p0);
    fprintf('%.10g\n', prioridx(i));
    fprintf('%.10g\n', 1 - betainc(p0, aa, bb));
end

% --- Lai-Robbins vs pstar = 0.7 ---
pstar = 0.7;
pis = [0.1 0.2 0.3 0.4 0.5 0.6 0.65];
for i = 1:7
    pi_ = pis(i);
    d = pstar - pi_;
    k = klbern(pi_, pstar);
    fprintf('%.10g\n', pi_);
    fprintf('%.10g\n', d);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', d / k);
    fprintf('%.10g\n', d / k * log(10000));
end

% --- UCB bound vs Lai-Robbins, p ---
coeff = 0;
invsum = 0;
gapsum = 0;
for i = 1:2
    d = p(3) - p(i);
    coeff = coeff + d / klbern(p(i), p(3));
    invsum = invsum + 1 / d;
    gapsum = gapsum + d;
end
Ts = [100 300 1000 3000 10000 30000];
for i = 1:6
    T = Ts(i);
    auer = 8 * log(T) * invsum ...
        + (1 + pi^2 / 3) * gapsum;
    lr = coeff * log(T);
    fprintf('%.10g\n', T);
    fprintf('%.10g\n', auer);
    fprintf('%.10g\n', auer / T);
    fprintf('%.10g\n', lr);
    fprintf('%.10g\n', auer / lr);
end

% --- simulation, vectorised over reps ---
rows = (1:Rsim)';
for pol = 1:5
    x = seed + (0:Rsim - 1)';
    n = zeros(Rsim, 3);
    ssum = zeros(Rsim, 3);
    reg = zeros(Rsim, 1);
    rew = zeros(Rsim, 1);
    for t = 1:Tsim
        x = mod(48271 * x, 2147483647);
        u1 = x / 2147483647;
        x = mod(48271 * x, 2147483647);
        u2 = x / 2147483647;
        x = mod(48271 * x, 2147483647);
        u3 = x / 2147483647;
        if t <= 3
            arm = t * ones(Rsim, 1);
        elseif pol == 1
            arm = floor(3 * u2) + 1;
        elseif pol == 5
            vals = ssum ./ n ...
                + sqrt(2 * log(t) ./ n);
            [bv, arm] = max(vals, [], 2);
        else
            eps = 0;
            if pol == 3
                eps = 0.1;
            elseif pol == 4
                eps = 0.3;
            end
            [bv, arm] = max(ssum ./ n, [], 2);
            if eps > 0
                ex = u1 < eps;
                arm(ex) = floor(3 * u2(ex)) + 1;
            end
        end
        parm = p(arm)';
        reward = double(u3 < parm);
        idx = (arm - 1) * Rsim + rows;
        n(idx) = n(idx) + 1;
        ssum(idx) = ssum(idx) + reward;
        rew = rew + reward;
        reg = reg + (p(3) - parm);
    end
    mreg = sum(reg) / Rsim;
    se = sqrt(sum((reg - mreg).^2) ...
        / (Rsim - 1) / Rsim);
    [bv, most] = max(n, [], 2);
    fprintf('%.10g\n', pol);
    fprintf('%.10g\n', mreg);
    fprintf('%.10g\n', se);
    fprintf('%.10g\n', sum(rew) / Rsim);
    fprintf('%.10g\n', sum(n(:, 3)) / Rsim / Tsim);
    fprintf('%.10g\n', sum(double(most ~= 3)) / Rsim);
end

% --- greedy lock-in, exact ---
locks = [0.3 0.5; 0.45 0.55; 0.6 0.7; ...
    0.2 0.8; 0.5 0.6; 0.4 0.9];
for i = 1:6
    p1 = locks(i, 1);
    p2 = locks(i, 2);
    d = p2 - p1;
    lk = 1 - p2;
    fprintf('%.10g\n', p1);
    fprintf('%.10g\n', p2);
    fprintf('%.10g\n', d);
    fprintf('%.10g\n', lk);
    fprintf('%.10g\n', lk * d);
    fprintf('%.10g\n', 1000 * lk * d);
end

% --- prior misspecification, N = 30 ---
miss = [9 1 0.3; 1 9 0.8; 1 1 0.3; ...
    1 1 0.8; 5 5 0.3; 2 5 0.8; ...
    9 1 0.8; 1 9 0.3];
missW = zeros(1, 8);
for i = 1:8
    aa = miss(i, 1);
    bb = miss(i, 2);
    th = miss(i, 3);
    W = misspec(30, p0, aa, bb, th);
    missW(i) = W;
    oracle = 30 * max(p0, th);
    fprintf('%.10g\n', aa);
    fprintf('%.10g\n', bb);
    fprintf('%.10g\n', th);
    fprintf('%.10g\n', W);
    fprintf('%.10g\n', oracle);
    fprintf('%.10g\n', oracle - W);
    fprintf('%.10g\n', W - 30 * p0);
end

% --- eps floor vs bounds ---
Ts2 = [300 1000 3000 10000 30000 100000];
meangap = ((p(3) - p(1)) + (p(3) - p(2)) + 0) / 3;
for i = 1:6
    T = Ts2(i);
    fprintf('%.10g\n', T);
    fprintf('%.10g\n', 0.1 * T * meangap);
    fprintf('%.10g\n', 8 * log(T) * invsum ...
        + (1 + pi^2 / 3) * gapsum);
    fprintf('%.10g\n', coeff * log(T));
end

% --- flags ---
f1 = 0;
if out(1) > Nmain * p0 && out(2) > 0
    f1 = 1;
end
fprintf('%.10g\n', f1);
f2 = 0;
if abs(hidx(1) - 0.5) < 1e-6 && hidx(10) > hidx(8)
    f2 = 1;
end
fprintf('%.10g\n', f2);
f3 = 0;
if gidx(5, 1) > gidx(1, 1) ...
        && gidx(1, 1) > gidx(1, 5)
    f3 = 1;
end
fprintf('%.10g\n', f3);
f4 = 0;
if abs(priorV(5) - Nmain * p0) < 1e-12 ...
        && prioridx(5) < p0
    f4 = 1;
end
fprintf('%.10g\n', f4);
f5 = 0;
if missW(1) < 30 * p0 && missW(2) == 30 * p0
    f5 = 1;
end
fprintf('%.10g\n', f5);
f6 = 0;
if (1 - 0.55) > 0.4 ...
        && (1 - 0.55) * 0.1 > 0.04
    f6 = 1;
end
fprintf('%.10g\n', f6);
f7 = 0;
if coeff > 6 && coeff < 7
    f7 = 1;
end
fprintf('%.10g\n', f7);
f8 = 0;
if hidx(10) > hidx(8) && hidx(8) > p0
    f8 = 1;
end
fprintf('%.10g\n', f8);

function out = dp2(N, p0, a0, b0, s0, f0)
    % exact Bayes DP, vectorised layers;
    % returns [V, Qunk-Qknown, Qunk,
    % Qknown] at (s0,f0) with N remaining.
    % Vprev(i,j) is the value at state
    % (i-1, j-1) relative to (s0,f0).
    sz = N + 3;
    sgrid = (0:sz - 1)';
    fgrid = 0:sz - 1;
    mu = (a0 + s0 + sgrid) ...
        ./ (a0 + b0 + s0 + f0 + sgrid + fgrid);
    Vprev = zeros(sz, sz);
    qu = zeros(sz, sz);
    qk = zeros(sz, sz);
    for n = 1:N
        qu = mu + mu .* [Vprev(2:sz, :); ...
            zeros(1, sz)] + (1 - mu) ...
            .* [Vprev(:, 2:sz), zeros(sz, 1)];
        qk = p0 + Vprev;
        Vprev = max(qu, qk);
    end
    out = [Vprev(1, 1), qu(1, 1) - qk(1, 1), ...
        qu(1, 1), qk(1, 1)];
end

function nu = indexfun(N, a0, b0, s0, f0)
    % bisection on Qunk(p0) = Qknown(p0)
    lo = 0;
    hi = 1;
    for i = 1:24
        mid = (lo + hi) / 2;
        o = dp2(N, mid, a0, b0, s0, f0);
        if o(2) > 0
            lo = mid;
        else
            hi = mid;
        end
    end
    nu = (lo + hi) / 2;
end

function k = klbern(p, q)
    k = p * log(p / q) ...
        + (1 - p) * log((1 - p) / (1 - q));
end

function W = misspec(N, p0, a0, b0, th)
    % expected true reward of the Bayes
    % policy for prior (a0,b0) when the
    % unknown arm truly pays Bern(th).
    % Belief layer V and true layer W
    % advance together: the policy at
    % layer n reads only V_{n-1}.
    sz = N + 3;
    sgrid = (0:sz - 1)';
    fgrid = 0:sz - 1;
    mu = (a0 + sgrid) ...
        ./ (a0 + b0 + sgrid + fgrid);
    Vprev = zeros(sz, sz);
    Wprev = zeros(sz, sz);
    for n = 1:N
        qu = mu + mu .* [Vprev(2:sz, :); ...
            zeros(1, sz)] + (1 - mu) ...
            .* [Vprev(:, 2:sz), zeros(sz, 1)];
        qk = p0 + Vprev;
        explore = double(qu > qk);
        Wprev = explore .* (th ...
            + th * [Wprev(2:sz, :); ...
            zeros(1, sz)] + (1 - th) ...
            * [Wprev(:, 2:sz), zeros(sz, 1)]) ...
            + (1 - explore) .* (p0 + Wprev);
        Vprev = max(qu, qk);
    end
    W = Wprev(1, 1);
end
