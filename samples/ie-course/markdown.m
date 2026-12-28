% Dynamic pricing / markdown
% optimisation: one perishable stock,
% one customer a period, a price
% ladder, and a deadline.  The course
% set had seat protection (emsr),
% bid prices (bidprice) and
% overbooking, but no pricing DP: no
% state (time, inventory) whose action
% is the price itself, no markdown
% path, no cost of a wrong demand
% model.  This is it.
%
% References: Gallego and van Ryzin
% (1994), Management Science 40,
% 999-1020, dynamic pricing of
% inventories with stochastic demand;
% Talluri and van Ryzin (2004), The
% Theory and Practice of Revenue
% Management, Springer, ch. 5 (single
% resource, discrete time); Bitran
% and Mondschein (1997), Management
% Science 43, 64-79, periodic pricing
% of seasonal products (the markdown
% problem proper); Elmaghraby and
% Keskinocak (2003), Management
% Science 49, 1287-1309, survey.
%
% Model.  T = 80 periods, C = 30
% units, salvage 0.  Each period one
% customer arrives whose willingness
% to pay is Logistic(mu, s), mu = 70,
% s = 15, so at posted price p the
% sale probability is
%   q(p) = 1 / (1 + exp((p-mu)/s)).
% Prices come from the ladder
% 30:10:120.  State (t, x): t periods
% and x units remain.  Bellman:
%   V_t(x) = V_{t-1}(x)
%     + max_p q(p) (p - delta_{t-1}(x)),
%   delta_{t-1}(x) = V_{t-1}(x)
%                    - V_{t-1}(x-1),
% the opportunity cost (bid price) of
% the marginal unit: post the price
% whose expected margin over the
% opportunity cost is largest.  The
% myopic price maximises p q(p) alone
% (delta = 0); a fixed price never
% looks at (t, x) at all.
%
% Headline.  V = 2265.67, first price
% 80, opportunity cost delta = 51.76
% at the start.  Best fixed price is
% also 80 but earns only 2120.23:
% state-contingent pricing is worth
% 145.44, +6.86%.  The myopic price
% 60 sells out for exactly 1800.00,
% 25.87% below optimal; a precommitted
% linear markdown 90/80/70/60 earns
% 2140.74.  Forbidding price rises
% (markdown-only) costs 17.53
% (2248.14).  The fluid bound 2329.87
% overstates by 2.83%.  Expected
% leftover 0.229 units, stockout
% probability 0.821, expected sales
% 29.771, average realised price
% 76.10.  At full stock the optimal
% price markdowns 80 (t = 80) to 60
% (t = 1); at t = 80 it rises from 80
% at x = 30 to 120 at x = 1: scarcity
% raises price, deadline cuts it.
%
% Honest failures.  Demand-model
% misspecification: optimising at
% assumed mu = 85 when true mu = 70
% loses 237.47 (10.48%); assumed 55
% loses 159.00 (7.02%); the corner
% assumed 85 / true 55 loses 698.1
% (38.35%), far below the myopic
% rule.  Nonstationarity: if mu
% collapses to 50 in the last 20
% periods, the stationary policy
% loses 107.69 against an oracle that
% knew; a late surge to 85 loses
% 51.50.  Ladder coarseness: step 20
% loses 60.00 against step 1, step 10
% loses 10.79.  Every printed value
% is recomputed by
% markdown_witness.py from a memoised
% recursion, binomial enumeration, a
% Monte Carlo of the optimal policy
% and separate recursions for the
% restricted and misspecified
% problems.
%
% Printed stream, in order: T, C, mu,
% s; price rows (p, q, p q, elasticity
% p(1-q)/s); headline (V, first price,
% best fixed price, best fixed V,
% uplift, uplift %, myopic price,
% myopic V, uplift vs myopic %,
% linear-markdown V, markdown-only V,
% markdown-only cost, fluid price,
% fluid revenue, fluid gap %,
% expected leftover, stockout
% probability, expected sales, average
% realised price V/E[sales], delta at
% the start); policy grid t in
% [80 60 40 20 10 5 2 1], x in
% [1 2 3 5 8 12 20 30] (t, x, optimal
% price, V_t(x), delta_t(x));
% expected trajectory every 4 periods
% (period, E inventory at start,
% E posted price given x > 0,
% E sales that period, cumulative
% expected revenue, P(stockout));
% fixed-price rows (p, q, V, E sales,
% E leftover, P(stockout));
% horizon/inventory grid T in
% [20 40 60 80 100], C in
% [10 20 30 40] (T, C, V, V/C, first
% price); scale sweep s in
% [8 11 15 20 28 40] (s, V, first
% price, best fixed price, best fixed
% V, uplift %); location sweep mu in
% [55 62 70 78 85] (mu, V, first
% price, best fixed V, uplift %);
% ladder rows step in [20 10 5 2 1]
% (step, K, V, loss vs finest, first
% price); salvage rows in
% [0 10 20 30 40] (salvage, V incl.
% salvage, first price, delta at
% start); misspecification matrix
% assumed mu, true mu in
% [55 62 70 78 85] (assumed, true,
% value of assumed policy under true
% demand, oracle V, loss, loss %);
% nonstationarity rows muLate in
% [50 60 85 95] for the last 20
% periods (muLate, stationary-policy
% value, oracle V, loss, loss %);
% markdown-only cap rows (cap price,
% V under that starting cap); eight
% flags.

T = 80;
C = 30;
mu = 70;
s = 15;
prices = 30:10:120;
K = numel(prices);
qq = qfun(prices, mu, s);
pr([T C mu s]);

% --- price rows ---
for k = 1:K
    p = prices(k);
    pr([p qq(k) p * qq(k) ...
        p * (1 - qq(k)) / s]);
end

% --- headline DP ---
M = dpall(T, C, prices, mu, s, 0, mu, 0);
Vmat = M(:, 1:C + 1);
pol = M(:, C + 2:2 * C + 2);
Vopt = Vmat(T + 1, C + 1);
firstp = prices(pol(T + 1, C + 1));
delta0 = Vmat(T + 1, C + 1) ...
    - Vmat(T + 1, C);

% fixed prices: sales ~ Bin(T, q)
% capped at C, E[min] by tail sum
fixedV = zeros(1, K);
fixedSales = zeros(1, K);
for k = 1:K
    fixedSales(k) = sum(1 - binocdf( ...
        0:C - 1, T, qq(k)));
    fixedV(k) = prices(k) * fixedSales(k);
end
[bestFixedV, bestFixedK] = max(fixedV);
[myopicRate, myopicK] = max(prices .* qq);
myopicV = fixedV(myopicK);

% linear precommitted markdown:
% 90, 80, 70, 60 by quarter, time only
linpol = zeros(T + 1, C + 1);
for t = 1:T
    per = T - t + 1;
    if per <= 20
        kk = 7;
    elseif per <= 40
        kk = 6;
    elseif per <= 60
        kk = 5;
    else
        kk = 4;
    end
    linpol(t + 1, :) = kk;
end
linV = evalpol(T, C, prices, mu, s, ...
    linpol, mu, 0);

% markdown-only: price may never rise
mdV = dpmd(T, C, prices, mu, s);
mdStart = mdV(C + 1, K);

% fluid (deterministic) bound: sell
% at rate C/T, inverse demand price
qf = C / T;
fluidp = mu + s * log((1 - qf) / qf);
fluidV = T * qf * fluidp;

% expected trajectory under optimal
% policy, distribution over inventory
prob = zeros(C + 1, 1);
prob(C + 1) = 1;
cumrev = 0;
traj = zeros(T, 6);
qqT = qq';
pricesT = prices';
xvec = (0:C)';
for per = 1:T
    t = T - per + 1;
    kvec = pol(t + 1, :)';
    pk = pricesT(kvec);
    qk = qqT(kvec);
    qk(1) = 0;
    pk(1) = 0;
    pin = 1 - prob(1);
    eprice = sum(prob .* pk) / pin;
    esales = sum(prob .* qk);
    cumrev = cumrev + sum(prob .* qk .* pk);
    traj(per, :) = [per sum(prob .* xvec) ...
        eprice esales cumrev prob(1)];
    newprob = prob .* (1 - qk);
    newprob(1:C) = newprob(1:C) ...
        + prob(2:C + 1) .* qk(2:C + 1);
    prob = newprob;
end
leftover = sum(prob .* xvec);
stockout = prob(1);
esalesTot = C - leftover;

pr([Vopt firstp prices(bestFixedK) ...
    bestFixedV Vopt - bestFixedV ...
    100 * (Vopt / bestFixedV - 1) ...
    prices(myopicK) myopicV ...
    100 * (Vopt / myopicV - 1) linV ...
    mdStart Vopt - mdStart fluidp ...
    fluidV 100 * (fluidV / Vopt - 1) ...
    leftover stockout esalesTot ...
    Vopt / esalesTot delta0]);

% --- policy grid ---
ts = [80 60 40 20 10 5 2 1];
xs = [1 2 3 5 8 12 20 30];
for i = 1:numel(ts)
    for j = 1:numel(xs)
        t = ts(i);
        x = xs(j);
        pr([t x prices(pol(t + 1, x + 1)) ...
            Vmat(t + 1, x + 1) ...
            Vmat(t + 1, x + 1) ...
            - Vmat(t + 1, x)]);
    end
end

% --- trajectory, every 4 periods ---
for per = 4:4:T
    pr(traj(per, :));
end

% --- fixed-price rows ---
for k = 1:K
    pr([prices(k) qq(k) fixedV(k) ...
        fixedSales(k) C - fixedSales(k) ...
        1 - binocdf(C - 1, T, qq(k))]);
end

% --- horizon / inventory grid ---
Ts = [20 40 60 80 100];
Cs = [10 20 30 40];
gridV = zeros(numel(Ts), numel(Cs));
for i = 1:numel(Ts)
    for j = 1:numel(Cs)
        MM = dpall(Ts(i), Cs(j), prices, ...
            mu, s, 0, mu, 0);
        vv = MM(Ts(i) + 1, Cs(j) + 1);
        gridV(i, j) = vv;
        fp = prices(MM(Ts(i) + 1, ...
            2 * Cs(j) + 2));
        pr([Ts(i) Cs(j) vv vv / Cs(j) fp]);
    end
end

% --- scale (elasticity) sweep ---
ss = [8 11 15 20 28 40];
scaleV = zeros(1, numel(ss));
for i = 1:numel(ss)
    si = ss(i);
    MM = dpall(T, C, prices, mu, si, ...
        0, mu, 0);
    vv = MM(T + 1, C + 1);
    scaleV(i) = vv;
    fp = prices(MM(T + 1, 2 * C + 2));
    qi = qfun(prices, mu, si);
    fv = zeros(1, K);
    for k = 1:K
        fv(k) = prices(k) * sum( ...
            1 - binocdf(0:C - 1, T, qi(k)));
    end
    [bfv, bfk] = max(fv);
    pr([si vv fp prices(bfk) bfv ...
        100 * (vv / bfv - 1)]);
end

% --- location sweep ---
mus = [55 62 70 78 85];
muV = zeros(1, numel(mus));
for i = 1:numel(mus)
    mi = mus(i);
    MM = dpall(T, C, prices, mi, s, ...
        0, mi, 0);
    vv = MM(T + 1, C + 1);
    muV(i) = vv;
    fp = prices(MM(T + 1, 2 * C + 2));
    qi = qfun(prices, mi, s);
    fv = zeros(1, K);
    for k = 1:K
        fv(k) = prices(k) * sum( ...
            1 - binocdf(0:C - 1, T, qi(k)));
    end
    bfv = max(fv);
    pr([mi vv fp bfv 100 * (vv / bfv - 1)]);
end

% --- ladder coarseness ---
ladders = {[30 50 70 90 110], ...
    30:10:120, 30:5:120, 30:2:120, ...
    20:1:140};
steps = [20 10 5 2 1];
ladV = zeros(1, 5);
ladFirst = zeros(1, 5);
for i = 1:5
    prc = ladders{i};
    MM = dpall(T, C, prc, mu, s, 0, mu, 0);
    ladV(i) = MM(T + 1, C + 1);
    ladFirst(i) = prc(MM(T + 1, 2 * C + 2));
end
for i = 1:5
    pr([steps(i) numel(ladders{i}) ...
        ladV(i) ladV(5) - ladV(i) ...
        ladFirst(i)]);
end

% --- salvage sweep ---
salvs = [0 10 20 30 40];
salvV = zeros(1, numel(salvs));
for i = 1:numel(salvs)
    MM = dpall(T, C, prices, mu, s, ...
        salvs(i), mu, 0);
    vv = MM(T + 1, C + 1);
    salvV(i) = vv;
    fp = prices(MM(T + 1, 2 * C + 2));
    d0 = MM(T + 1, C + 1) - MM(T + 1, C);
    pr([salvs(i) vv fp d0]);
end

% --- misspecification matrix ---
% policy optimised at assumed mu,
% priced under true mu; oracle is the
% DP at true mu (muV above)
missLoss = zeros(numel(mus), numel(mus));
for a = 1:numel(mus)
    MM = dpall(T, C, prices, mus(a), s, ...
        0, mus(a), 0);
    pola = MM(:, C + 2:2 * C + 2);
    for b = 1:numel(mus)
        val = evalpol(T, C, prices, ...
            mus(b), s, pola, mus(b), 0);
        oracle = muV(b);
        missLoss(a, b) = oracle - val;
        pr([mus(a) mus(b) val oracle ...
            oracle - val ...
            100 * (oracle - val) / oracle]);
    end
end

% --- nonstationarity: mu shifts for
% the last 20 periods (t <= 20);
% stationary policy vs knowing oracle
lates = [50 60 85 95];
lateLoss = zeros(1, numel(lates));
for i = 1:numel(lates)
    ml = lates(i);
    val = evalpol(T, C, prices, mu, s, ...
        pol, ml, 20);
    MM = dpall(T, C, prices, mu, s, ...
        0, ml, 20);
    oracle = MM(T + 1, C + 1);
    lateLoss(i) = oracle - val;
    pr([ml val oracle oracle - val ...
        100 * (oracle - val) / oracle]);
end

% --- markdown-only cap rows ---
for k = 1:K
    pr([prices(k) mdV(C + 1, k)]);
end

% --- flags ---
f1 = 0;
if Vopt > bestFixedV && bestFixedV > myopicV
    f1 = 1;
end
pr(f1);
f2 = 0;
if prices(pol(81, 31)) > prices(pol(2, 31))
    f2 = 1;
end
pr(f2);
f3 = 0;
if prices(pol(81, 2)) > prices(pol(81, 31))
    f3 = 1;
end
pr(f3);
f4 = 0;
if mdStart < Vopt && mdStart > bestFixedV
    f4 = 1;
end
pr(f4);
f5 = 0;
if fluidV > Vopt && leftover < 1 ...
        && stockout > 0.5
    f5 = 1;
end
pr(f5);
f6 = 0;
if missLoss(5, 3) > missLoss(1, 3) ...
        && missLoss(3, 3) < 1e-9
    f6 = 1;
end
pr(f6);
f7 = 0;
if lateLoss(1) > lateLoss(3) ...
        && lateLoss(1) > 50
    f7 = 1;
end
pr(f7);
f8 = 0;
if ladV(5) > ladV(2) && ladV(2) > ladV(1)
    f8 = 1;
end
pr(f8);

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function q = qfun(prices, mu, s)
    q = 1 ./ (1 + exp((prices - mu) / s));
end

function M = dpall(T, C, prices, mu, ...
        s, salv, muLate, tLate)
    % M(t+1, 1:C+1) = V_t(x), x = 0..C;
    % M(t+1, C+2:2C+2) = optimal price
    % index.  muLate applies when the
    % remaining periods t <= tLate
    % (tLate = 0: stationary).
    M = zeros(T + 1, 2 * C + 2);
    V = salv * (0:C);
    M(1, 1:C + 1) = V;
    M(1, C + 2:2 * C + 2) = 1;
    for t = 1:T
        if t <= tLate
            qq = qfun(prices, muLate, s);
        else
            qq = qfun(prices, mu, s);
        end
        delta = (V(2:C + 1) - V(1:C))';
        gain = (prices - delta) .* qq;
        [best, kbest] = max(gain, [], 2);
        Vnew = V;
        Vnew(2:C + 1) = V(2:C + 1) + best';
        V = Vnew;
        M(t + 1, 1:C + 1) = V;
        M(t + 1, C + 2) = 1;
        M(t + 1, C + 3:2 * C + 2) = kbest';
    end
end

function val = evalpol(T, C, prices, ...
        mu, s, pol, muLate, tLate)
    % expected revenue of a given policy
    % matrix pol(t+1, x+1) = price index
    % under demand (mu, s), with muLate
    % in the last tLate periods.
    V = zeros(1, C + 1);
    pricesT = prices';
    for t = 1:T
        if t <= tLate
            qq = qfun(prices, muLate, s);
        else
            qq = qfun(prices, mu, s);
        end
        qqT = qq';
        kvec = pol(t + 1, 2:C + 1)';
        qk = qqT(kvec);
        pk = pricesT(kvec);
        Vnew = V;
        Vnew(2:C + 1) = (qk .* (pk ...
            + V(1:C)') + (1 - qk) ...
            .* V(2:C + 1)')';
        V = Vnew;
    end
    val = V(C + 1);
end

function V = dpmd(T, C, prices, mu, s)
    % markdown-only DP: state (t, x, cap)
    % where cap is the highest price
    % index still allowed; choosing j
    % sets the next cap to j.  Returns
    % V_T(x, cap) as a (C+1) x K matrix.
    K = numel(prices);
    qq = qfun(prices, mu, s);
    V = zeros(C + 1, K);
    for t = 1:T
        A = qq .* (prices + V(1:C, :));
        Vn = zeros(C + 1, K);
        for cap = 1:K
            Q = A(:, 1:cap) ...
                + (1 - qq(1:cap)) ...
                .* V(2:C + 1, cap);
            Vn(2:C + 1, cap) = max(Q, [], 2);
        end
        V = Vn;
    end
end
