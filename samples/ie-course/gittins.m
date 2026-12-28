% Gittins index for Bernoulli bandits with Beta
% priors: what exploration is worth, when the index
% ranking reverses the mean ranking, and where the
% index policy honestly fails.
%
% The course set had a multi-armed bandit workflow
% (bandit.m, finite-horizon explore/exploit) and
% Pandora search (pandora.m), but no Gittins index:
% bandit.m mentions the name once in a comment and
% computes no index, no retirement value and no
% discounted infinite-horizon optimal policy.  This
% is that workflow.
%
% References: Gittins and Jones (1974) and Gittins
% (1979) for the index theorem -- for independent
% arms, discounted infinite horizon, no switching
% cost, always pulling the arm of highest index is
% optimal among all policies; Whittle (1980) for
% the retirement formulation; Berry and Fristedt
% (1985), Bandit Problems, for Bernoulli arms with
% Beta priors and index tables; Dinkelbach (1967)
% for the fractional-programming iteration used
% here to compute each index.
%
% Model.  An arm with unknown success probability
% and Beta(a, b) prior pays 1 with posterior mean
% probability p = a / (a + b) on each pull, then the
% posterior updates to Beta(a + 1, b) on success and
% Beta(a, b + 1) on failure; rewards are discounted
% by gamma per pull.  The Gittins index is
%   nu(a, b) = sup over stopping times tau >= 1 of
%     E[sum_{t<tau} gamma^t r_t]
%     / E[sum_{t<tau} gamma^t],
% the fair per-pull price of the arm: against a
% known arm paying lambda per pull forever, pulling
% the unknown arm is optimal exactly while
% nu(a, b) > lambda.  Equivalently (retirement),
% with E_lambda the excess value of the arm over
% retiring at lambda,
%   E_lambda(s) = max(0, (1 - gamma) (p(s) - lambda)
%     + gamma E[E_lambda(s')]),
% nu(s) is the lambda at which E_lambda(s) = 0.
% This script computes nu by Dinkelbach iteration on
% the stopping ratio: at a trial lambda the optimal
% stopping region is {E_lambda > 0}, the ratio of
% discounted reward to discounted pulls under that
% region is the next lambda, and the iteration
% converges in a handful of steps.  All dynamic
% programs run on the (successes, failures) count
% grid by vectorised backward sweeps, depth
% H = ceil(log(1e-9) / log(gamma)) + 2, so the
% truncated tail is below 1e-9 in discount weight.
% The witness recomputes every number by the
% retirement formulation instead (bisection on
% lambda with value iteration), by exact recursion
% for the finite-horizon and occupation quantities,
% and by sparse linear solves / policy iteration
% for the policy evaluations, sharing no code.
%
% Parameters are synthetic, chosen for this
% workflow: gamma = 0.85 and a known arm paying
% pK = 0.6 per pull, against unknown arms whose
% means straddle it.
%
% Headline: the index reverses the mean ranking.
% Beta(1,1) has mean 0.5, below the known arm, but
% index 0.667233 -- an exploration bonus of 0.167233
% -- so exploring it first is optimal.  The same
% mean with a concentrated prior is worth less:
% Beta(3,3) index 0.580001, Beta(5,5) 0.552798 and
% Beta(25,25) 0.512081, all below 0.6, so none of
% them is ever pulled against the known arm.  The
% bonus is the price of uncertainty, and it dies as
% the prior concentrates.  After one pull of
% Beta(1,1) the index jumps to 0.776542 on success
% (Beta(2,1), keep exploring) and falls to 0.466204
% on failure (Beta(1,2), abandon): the stopping
% boundary at lambda = 0.6 tolerates 0 failures
% with 0 successes, 1 with 1-2 successes, 2 with 3,
% 3 with 4-5, 4 with 6 and 5 with 7.  The
% probability of still exploring is 0.5 after 1 and
% 2 pulls, 0.416667 after 3, 0.35 after 5,
% 0.302381 after 10 and 0.285082 after 15: half of
% all exploration ends at the first failure, and
% what survives is a long tail of apparently good
% arms.  Optimal discounted value against the
% known arm is 4.190028, against greedy (always the
% known arm) 4 and an oracle that knows p and
% always pulls the better arm 4.533333: exploration
% gains 4.7507 percent over greedy and captures
% 35.6303 percent of the oracle gap, at 3.142799
% discounted pulls of the unknown arm.
%
% Discount sensitivity and crossover.  The
% Beta(1,1) index is 0.5 at gamma = 0 (myopic: no
% bonus), 0.559019 at 0.5, 0.590715 at 0.65,
% 0.641315 at 0.8, 0.667233 at 0.85 and 0.702889 at
% 0.9.  It crosses the known arm's 0.6 at
% gamma* = 0.684316: a decision maker more impatient
% than that should not explore this arm at all, and
% the greedy policy is then exactly optimal.
%
% The honest failures.  The index theorem assumes
% a discounted infinite horizon, the true discount
% rate, and free switching; each assumption is
% broken in turn.  (1) Deadline: with T undiscounted
% pulls left, the gamma = 0.85 index policy loses
% 0.1 at T = 1 (16.6667 percent of the optimum
% 0.6), 0.066667 at T = 2, 0.033333 at T = 3 and
% 0.013333 at T = 5; the loss is not even monotone
% in T (0.000808 at T = 10 but 0.006423 at T = 20,
% where the finite-horizon optimum explores states
% the index abandons).  With a deadline the index
% explores for a future that does not exist.
% (2) Wrong discount rate: a planner who assumes
% gamma = 0.9 while the true rate is 0.5 explores
% an arm whose true index 0.559019 is below 0.6 and
% loses 5.1681 percent of the optimal value 1.2
% (policy value 1.137982); assuming 0.85 loses
% 5.1323 percent.  The reverse error is cheaper:
% assuming 0.9 at a true 0.85 loses only 0.0428
% percent, and pure myopia (gamma assumed 0) at a
% true 0.85 forfeits the whole exploration gain,
% 4.5352 percent.  Overpatience is expensive when
% it crosses the explore/abandon threshold and
% cheap when it does not.  (3) Switching costs:
% at cost c per switch the index policy, which
% ignores the cost, loses 0.0028 percent at
% c = 0.1 and 0.0786 percent at c = 0.3, because
% it switches at most once; but between c = 0.3
% and c = 0.4 the optimal policy stops exploring
% altogether (value exactly 4 at c = 0.4) while the
% index policy still explores and pays to come
% back, losing 0.5351 percent at c = 0.4 and
% 1.8565 percent at c = 0.5.  At c = 0 the index
% policy is exactly optimal, as the theorem says.
%
% Printed, in order: gamma, pK, mean and index of
% Beta(1, 1), its exploration bonus and its margin
% over the known arm (6).  Then eight arm rows
% (a, b, mean, index, bonus) for (1,1), (3,3), (5,5),
% (25,25), (2,8), (8,2), (2,1), (1,2) at gamma =
% 0.85.  Then eight main values: optimal (index)
% value against the known arm, greedy value, oracle
% value, absolute and relative exploration gain,
% share of the oracle gap captured, discounted
% pulls of the unknown arm under the optimal
% policy, and the retirement excess E(0,0).  Then
% eight stopping-boundary rows (successes i, most
% failures tolerated, E at the boundary, E one
% failure beyond) for i = 0..7 at lambda = 0.6.
% Then six rows (k, P(still exploring after k
% pulls), P(abandoned by then)) for k = 1, 2, 3, 5,
% 10, 15.  Then six discount rows (gamma, index of
% Beta(1,1), bonus, index - pK) for gamma = 0, 0.5,
% 0.65, 0.8, 0.85, 0.9.  Then the crossover discount
% gamma* at which the Beta(1,1) index equals 0.6,
% and the index there.  Then eight finite-horizon
% rows (T, finite-horizon optimal value, index
% policy value, loss, loss share) for T = 1, 2, 3,
% 4, 5, 8, 10, 20 undiscounted pulls.  Then four
% discount-misspecification rows (gamma assumed,
% gamma true, value of the assumed-index policy
% under the true discount, true optimal value,
% loss, loss share) for (0.9, 0.5), (0.85, 0.5),
% (0.9, 0.85), (0, 0.85).  Then six switching-cost
% rows (c, optimal value, index policy value, loss,
% loss share) for c = 0, 0.1, 0.2, 0.3, 0.4, 0.5 at
% gamma = 0.85.  Finally ten boolean checks.

gamma = 0.85;
pK = 0.6;

nu11 = gittins(1, 1, gamma);
arms = [1 1; 3 3; 5 5; 25 25; 2 8; 8 2; 2 1; 1 2];
armRows = zeros(size(arms, 1), 5);
for i = 1:size(arms, 1)
    a = arms(i, 1);
    b = arms(i, 2);
    nu = gittins(a, b, gamma);
    armRows(i, :) = [a, b, a / (a + b), nu, ...
        nu - a / (a + b)];
end

% Optimal exploration against the known arm:
% retirement excess at lambda = pK.
[E, B, cont, p] = excess(1, 1, gamma, pK);
Vopt = (pK + E(1, 1)) / (1 - gamma);
Vgreedy = pK / (1 - gamma);
Voracle = (pK * pK + (1 - pK * pK) / 2) / (1 - gamma);
mainVals = [Vopt, Vgreedy, Voracle, Vopt - Vgreedy, ...
    Vopt / Vgreedy - 1, ...
    (Vopt - Vgreedy) / (Voracle - Vgreedy), ...
    B(1, 1), E(1, 1)];

% Stopping boundary: failures tolerated per success.
boundRows = zeros(8, 4);
for i = 0:7
    maxfail = -1;
    for j = 0:40
        if E(i + 1, j + 1) > 0
            maxfail = j;
        end
    end
    boundRows(i + 1, :) = [i, maxfail, ...
        E(i + 1, maxfail + 1), E(i + 1, maxfail + 2)];
end

% Probability of still exploring after k pulls.
ks = [1 2 3 5 10 15];
actRows = zeros(numel(ks), 3);
dist = zeros(size(E));
dist(1, 1) = 1;
for k = 1:15
    act = dist .* cont;
    nd = zeros(size(E));
    nd(2:end, :) = nd(2:end, :) ...
        + act(1:end-1, :) .* p(1:end-1, :);
    nd(:, 2:end) = nd(:, 2:end) ...
        + act(:, 1:end-1) .* (1 - p(:, 1:end-1));
    dist = nd;
    for m = 1:numel(ks)
        if k == ks(m)
            still = sum(sum(dist .* cont));
            actRows(m, :) = [k, still, 1 - still];
        end
    end
end

% Discount sensitivity of the Beta(1,1) index.
gamList = [0 0.5 0.65 0.8 0.85 0.9];
gamRows = zeros(numel(gamList), 4);
for i = 1:numel(gamList)
    nu = gittins(1, 1, gamList(i));
    gamRows(i, :) = [gamList(i), nu, nu - 0.5, nu - pK];
end

% Crossover discount: index of Beta(1,1) equals pK.
lo = 0;
hi = 0.9;
for it = 1:24
    mid = (lo + hi) / 2;
    if gittins(1, 1, mid) < pK
        lo = mid;
    else
        hi = mid;
    end
end
gstar = (lo + hi) / 2;
nustar = gittins(1, 1, gstar);

% Honest failure 1: a deadline.  Undiscounted
% finite horizon of T pulls; the index policy is
% the gamma = 0.85 infinite-horizon policy.
Tlist = [1 2 3 4 5 8 10 20];
fhRows = zeros(numel(Tlist), 5);
for i = 1:numel(Tlist)
    T = Tlist(i);
    n = T + 3;
    pp = pmat(1, 1, n);
    contT = cont(1:n, 1:n);
    V = zeros(n, n);
    W = zeros(n, n);
    for t = 1:T
        V = max(pp + expnext(V, pp), pK + V);
        pullW = pp + expnext(W, pp);
        W = contT .* pullW + (1 - contT) .* (pK + W);
    end
    fhRows(i, :) = [T, V(1, 1), W(1, 1), ...
        V(1, 1) - W(1, 1), (V(1, 1) - W(1, 1)) / V(1, 1)];
end

% Honest failure 2: the discount rate is wrong.
misPairs = [0.9 0.5; 0.85 0.5; 0.9 0.85; 0 0.85];
misRows = zeros(size(misPairs, 1), 6);
for i = 1:size(misPairs, 1)
    ghat = misPairs(i, 1);
    gtrue = misPairs(i, 2);
    vpol = polvalue(ghat, gtrue, pK);
    Etrue = excess(1, 1, gtrue, pK);
    voptT = (pK + Etrue(1, 1)) / (1 - gtrue);
    misRows(i, :) = [ghat, gtrue, vpol, voptT, ...
        voptT - vpol, (voptT - vpol) / voptT];
end

% Honest failure 3: switching costs, which the
% index theorem assumes away.
clist = [0 0.1 0.2 0.3 0.4 0.5];
swRows = zeros(numel(clist), 5);
for i = 1:numel(clist)
    [vo, vi] = switchvals(clist(i), cont, pK, gamma);
    swRows(i, :) = [clist(i), vo, vi, vo - vi, ...
        (vo - vi) / vo];
end

pr([gamma, pK, 0.5, nu11, nu11 - 0.5, nu11 - pK]);
for i = 1:size(armRows, 1)
    pr(armRows(i, :));
end
pr(mainVals);
for i = 1:size(boundRows, 1)
    pr(boundRows(i, :));
end
for i = 1:size(actRows, 1)
    pr(actRows(i, :));
end
for i = 1:size(gamRows, 1)
    pr(gamRows(i, :));
end
pr([gstar, nustar]);
for i = 1:size(fhRows, 1)
    pr(fhRows(i, :));
end
for i = 1:size(misRows, 1)
    pr(misRows(i, :));
end
for i = 1:size(swRows, 1)
    pr(swRows(i, :));
end
pr(nu11 > pK);
pr(armRows(3, 4) < pK);
pr(armRows(4, 4) < armRows(3, 4));
pr(armRows(3, 4) < armRows(1, 4));
pr(Vopt > Vgreedy);
pr(Vopt < Voracle);
pr(boundRows(1, 2) == 0);
pr(fhRows(1, 4) > 0.09);
pr(misRows(1, 6) > 0.05);
pr(swRows(6, 4) > 0.07);

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function p = pmat(a, b, n)
    % Posterior mean on the (successes, failures)
    % count grid added to a Beta(a, b) prior.
    [J, I] = meshgrid(0:n-1, 0:n-1);
    p = (a + I) ./ (a + b + I + J);
end

function y = expnext(M, p)
    % E[M(next state)] after one pull of the arm.
    y = p .* M([2:end end], :) ...
        + (1 - p) .* M(:, [2:end end]);
end

function H = depth(g)
    H = ceil(log(1e-9) / log(g)) + 2;
end

function nu = gittins(a, b, g)
    % Dinkelbach iteration on the stopping ratio.
    if g == 0
        nu = a / (a + b);
        return;
    end
    H = depth(g);
    n = H + 2;
    p = pmat(a, b, n);
    lam = a / (a + b);
    for it = 1:50
        E = zeros(n, n);
        B = zeros(n, n);
        for s = 1:H
            Ec = (1 - g) * (p - lam) ...
                + g * expnext(E, p);
            cont = Ec > 0;
            E = max(Ec, 0);
            B = (1 + g * expnext(B, p)) .* cont;
        end
        if B(1, 1) <= 0
            break;
        end
        % E(1,1) = (1 - g) (A - lam B) for the
        % discounted reward A of the stopping region,
        % so A / B = lam + E(1,1) / ((1 - g) B(1,1)).
        new = lam + E(1, 1) / ((1 - g) * B(1, 1));
        if abs(new - lam) < 1e-11
            lam = new;
            break;
        end
        lam = new;
    end
    nu = lam;
end

function [E, B, cont, p] = excess(a, b, g, lam)
    % Retirement excess E_lambda and discounted
    % pulls B under the optimal stopping region
    % {E_lambda > 0}, by backward sweeps.
    if g == 0
        n = 202;
        p = pmat(a, b, n);
        E = max(p - lam, 0);
        cont = E > 0;
        B = cont;
        return;
    end
    H = depth(g);
    n = H + 2;
    p = pmat(a, b, n);
    E = zeros(n, n);
    B = zeros(n, n);
    for s = 1:H
        Ec = (1 - g) * (p - lam) + g * expnext(E, p);
        cont = Ec > 0;
        E = max(Ec, 0);
        B = (1 + g * expnext(B, p)) .* cont;
    end
end

function val = polvalue(ghat, gtrue, pK)
    % Value, under discount gtrue, of the policy
    % that explores while the ghat-index exceeds pK
    % (stopping region of the ghat retirement DP).
    [~, ~, conthat, ~] = excess(1, 1, ghat, pK);
    n = 150;
    pp = pmat(1, 1, n);
    contm = zeros(n, n);
    m = min(n, size(conthat, 1));
    contm(1:m, 1:m) = conthat(1:m, 1:m);
    retire = pK / (1 - gtrue);
    V = repmat(retire, n, n);
    H = depth(gtrue);
    for s = 1:H
        pullU = pp + gtrue * expnext(V, pp);
        V = contm .* pullU + (1 - contm) * retire;
    end
    val = V(1, 1);
end

function [vopt, vindex] = switchvals(c, cont85, pK, g)
    % Two arms (unknown Beta(1,1), known pK) with a
    % cost c paid on every switch; state is the
    % count grid plus the arm pulled last.  Optimal
    % by value iteration; index policy follows the
    % gamma = 0.85 stopping region and pays the cost.
    n = 104;
    pp = pmat(1, 1, n);
    contm = zeros(n, n);
    m = min(n, size(cont85, 1));
    contm(1:m, 1:m) = cont85(1:m, 1:m);
    retire = pK / (1 - g);
    Vu = repmat(retire, n, n);
    Vk = repmat(retire, n, n);
    for it = 1:600
        pullU = pp + g * expnext(Vu, pp);
        nVk = max(retire, pullU - c);
        nVu = max(pullU, pK - c + g * nVk);
        diff = max(max(abs(nVu - Vu)));
        diff = max(diff, max(max(abs(nVk - Vk))));
        Vu = nVu;
        Vk = nVk;
        if diff < 1e-10
            break;
        end
    end
    startU = pp(1, 1) + g * (pp(1, 1) * Vu(2, 1) ...
        + (1 - pp(1, 1)) * Vu(1, 2));
    vopt = max(startU, pK + g * Vk(1, 1));
    Wu = repmat(retire, n, n);
    Wk = repmat(retire, n, n);
    for it = 1:600
        pullU = pp + g * expnext(Wu, pp);
        nWk = contm .* (pullU - c) ...
            + (1 - contm) * retire;
        nWu = contm .* pullU ...
            + (1 - contm) .* (pK - c + g * nWk);
        diff = max(max(abs(nWu - Wu)));
        diff = max(diff, max(max(abs(nWk - Wk))));
        Wu = nWu;
        Wk = nWk;
        if diff < 1e-10
            break;
        end
    end
    if contm(1, 1) > 0
        vindex = pp(1, 1) + g * (pp(1, 1) * Wu(2, 1) ...
            + (1 - pp(1, 1)) * Wu(1, 2));
    else
        vindex = pK + g * Wk(1, 1);
    end
end
