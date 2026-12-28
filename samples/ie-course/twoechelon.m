% Two-echelon serial inventory (Clark-Scarf echelon
% base-stock): one warehouse feeding one retailer.
%
% Customer demand at the retailer is Poisson with rate lam
% per day.  Both echelons run continuous-review base-stock
% (one-for-one replenishment), unmet demand is backordered,
% and lead times are deterministic: L1 days from warehouse
% to retailer, L2 days from the outside supplier (infinite
% stock) to the warehouse.  The retailer holds local base
% stock S1; the warehouse holds echelon base stock S2, so
% its local (installation) base stock is s = S2 - S1.
% Holding costs are h1 per unit per day at the retailer and
% h2 < h1 at the warehouse; a retailer backorder costs p
% per unit per day.  In echelon terms the warehouse echelon
% holding rate is e2 = h2 and the retailer echelon rate is
% e1 = h1 - h2.
%
% Exact steady-state evaluation (Axsater's decomposition
% for this system).  Let D1 ~ Poisson(lam*L1) and
% D2 ~ Poisson(lam*L2), independent.  The warehouse net
% inventory is s - D2, so its on-hand and backorders are
%   OH2 = max(s - D2, 0),   BO2 = max(D2 - s, 0).
% A retailer order that finds the warehouse stocked out
% waits for the warehouse replenishment, and the retailer
% net inventory is S1 - X with
%   X = D1 + BO2,
% so OH1 = max(S1 - X, 0) and BO1 = max(X - S1, 0).  The
% expected cost per day is
%   C(S1, s) = h1 E[OH1] + h2 E[OH2] + p E[BO1].
% Clark-Scarf echelon accounting gives the same total as
%   h2 (S2 - lam*(L1+L2)) + (h1-h2) E[OH1] + (p+h2) E[BO1],
% because OH1 + OH2 = S2 - (D1+D2) + BO1 pointwise; both
% forms are printed and must agree.
%
% Optimisation is an exact grid search: every integer
% (S1, s) in a stated rectangle (optimum strictly inside,
% except the degenerate L2 = 0 row where s = 0) is priced.
% For each s the distribution of X is the convolution of
% the D1 pmf with the BO2 pmf, and E[OH1], E[BO1] for all
% S1 follow from its cdf by the increments
%   E[(S+1-X)+] - E[(S-X)+] = P(X <= S),
%   E[(X-S-1)+] - E[(X-S)+] = -P(X > S).
% Poisson pmfs are truncated 12 standard deviations above
% the mean; the discarded tail is below 1e-20.
% Taraz gap worked around below: poisspdf/poisscdf reject
% a zero mean ("lambda must be positive"), so a zero lead
% time is handled by an explicit degenerate pmf [1 0 ...]
% and a zero local quantile, instead of the toolbox calls.
%
% Decentralised (local) benchmark: each echelon optimises
% alone as if it faced the customer penalty p directly and
% the other echelon never stocked out -- the retailer
% picks the smallest S1 with P(D1 <= S1) >= p/(p+h1), the
% warehouse the smallest s with P(D2 <= s) >= p/(p+h2).
% That pair is then priced in the true joint system; the
% coordination gain is its excess cost over the joint
% optimum.  Normal-approximation local levels
% mu + z*sqrt(mu) at the same fractiles are printed too.
%
% Printed values, in order: lam; L1; L2; h1; h2; p;
% mu1 = lam*L1; mu2 = lam*L2; e1 = h1-h2; e2 = h2;
% grid S1max; grid smax; grid pairs; optimal S1; optimal
% s; optimal S2 = S1+s; optimal cost; runner-up grid
% cost; E[OH1]; E[BO1]; E[OH2]; E[BO2] at the optimum;
% cost parts h1 E[OH1], h2 E[OH2], p E[BO1]; echelon-form
% cost; P(no retailer backorder) = P(X <= S1);
% P(warehouse in stock) = P(D2 <= s); fill rate
% P(X <= S1-1) (a demand is met from stock exactly when
% retailer net inventory before it is positive); local
% fractiles p/(p+h1), p/(p+h2); decentralised S1, s, S2;
% decentralised true cost; coordination gain (absolute,
% then percent of decentralised cost); local cdf at the
% decentralised S1 and s; normal-approx local levels for
% retailer and warehouse; neighbour costs C(S1-1,s),
% C(S1+1,s), C(S1,s-1), C(S1,s+1).  Then three sensitivity
% sweeps, each row: parameter value; optimal S1; optimal
% s; optimal S2; optimal cost; decentralised S1;
% decentralised s; decentralised cost; gain percent.
% Sweep 1: lam in [5 10 15 20] (L1, L2 fixed).
% Sweep 2: L2 in [0 2 5 8] (lam, L1 fixed); L2 = 0 is the
% single-echelon reduction (s = 0, S2 = S1).
% Sweep 3: L1 in [1 2 4] (lam, L2 fixed).
lam = 10;
L1 = 2;
L2 = 5;
h1 = 1;
h2 = 0.4;
p = 19;

r = solve2e(lam, L1, L2, h1, h2, p);
% r layout: 1 S1, 2 s, 3 S2, 4 Copt, 5 runnerUp, 6 EOH1,
% 7 EBO1, 8 EOH2, 9 EBO2, 10 h1*EOH1, 11 h2*EOH2,
% 12 p*EBO1, 13 echelonCost, 14 P(X<=S1), 15 P(D2<=s),
% 16 fill, 17 S1dec, 18 sdec, 19 S2dec, 20 Cdec,
% 21 gainAbs, 22 gainPct, 23 S1max, 24 smax,
% 25 cdf1(S1dec), 26 cdf2(sdec), 27 C(S1-1,s),
% 28 C(S1+1,s), 29 C(S1,s-1), 30 C(S1,s+1)

fprintf('%.10g\n', lam);
fprintf('%.10g\n', L1);
fprintf('%.10g\n', L2);
fprintf('%.10g\n', h1);
fprintf('%.10g\n', h2);
fprintf('%.10g\n', p);
fprintf('%.10g\n', lam * L1);
fprintf('%.10g\n', lam * L2);
fprintf('%.10g\n', h1 - h2);
fprintf('%.10g\n', h2);
fprintf('%.10g\n', r(23));
fprintf('%.10g\n', r(24));
fprintf('%.10g\n', (r(23) + 1) * (r(24) + 1));
fprintf('%.10g\n', r(1));
fprintf('%.10g\n', r(2));
fprintf('%.10g\n', r(3));
fprintf('%.10g\n', r(4));
fprintf('%.10g\n', r(5));
fprintf('%.10g\n', r(6));
fprintf('%.10g\n', r(7));
fprintf('%.10g\n', r(8));
fprintf('%.10g\n', r(9));
fprintf('%.10g\n', r(10));
fprintf('%.10g\n', r(11));
fprintf('%.10g\n', r(12));
fprintf('%.10g\n', r(13));
fprintf('%.10g\n', r(14));
fprintf('%.10g\n', r(15));
fprintf('%.10g\n', r(16));
fprintf('%.10g\n', p / (p + h1));
fprintf('%.10g\n', p / (p + h2));
fprintf('%.10g\n', r(17));
fprintf('%.10g\n', r(18));
fprintf('%.10g\n', r(19));
fprintf('%.10g\n', r(20));
fprintf('%.10g\n', r(21));
fprintf('%.10g\n', r(22));
fprintf('%.10g\n', r(25));
fprintf('%.10g\n', r(26));
fprintf('%.10g\n', lam * L1 + norminv(p / (p + h1)) ...
        * sqrt(lam * L1));
fprintf('%.10g\n', lam * L2 + norminv(p / (p + h2)) ...
        * sqrt(lam * L2));
fprintf('%.10g\n', r(27));
fprintf('%.10g\n', r(28));
fprintf('%.10g\n', r(29));
fprintf('%.10g\n', r(30));

lams = [5 10 15 20];
for i = 1:4
    q = solve2e(lams(i), L1, L2, h1, h2, p);
    fprintf('%.10g\n', lams(i));
    fprintf('%.10g\n', q(1));
    fprintf('%.10g\n', q(2));
    fprintf('%.10g\n', q(3));
    fprintf('%.10g\n', q(4));
    fprintf('%.10g\n', q(17));
    fprintf('%.10g\n', q(18));
    fprintf('%.10g\n', q(20));
    fprintf('%.10g\n', q(22));
end
L2s = [0 2 5 8];
for i = 1:4
    q = solve2e(lam, L1, L2s(i), h1, h2, p);
    fprintf('%.10g\n', L2s(i));
    fprintf('%.10g\n', q(1));
    fprintf('%.10g\n', q(2));
    fprintf('%.10g\n', q(3));
    fprintf('%.10g\n', q(4));
    fprintf('%.10g\n', q(17));
    fprintf('%.10g\n', q(18));
    fprintf('%.10g\n', q(20));
    fprintf('%.10g\n', q(22));
end
L1s = [1 2 4];
for i = 1:3
    q = solve2e(lam, L1s(i), L2, h1, h2, p);
    fprintf('%.10g\n', L1s(i));
    fprintf('%.10g\n', q(1));
    fprintf('%.10g\n', q(2));
    fprintf('%.10g\n', q(3));
    fprintf('%.10g\n', q(4));
    fprintf('%.10g\n', q(17));
    fprintf('%.10g\n', q(18));
    fprintf('%.10g\n', q(20));
    fprintf('%.10g\n', q(22));
end

function r = solve2e(lam, L1, L2, h1, h2, p)
    mu1 = lam * L1;
    mu2 = lam * L2;
    d1max = ceil(mu1 + 12 * sqrt(mu1 + 1) + 20);
    d2max = ceil(mu2 + 12 * sqrt(mu2 + 1) + 20);
    pmf1 = poisspmf(mu1, d1max);
    pmf2 = poisspmf(mu2, d2max);
    S1max = ceil(mu1 + 6 * sqrt(mu1 + 1) + 10);
    smax = ceil(mu2 + 6 * sqrt(mu2 + 1) + 10);

    % E[OH2] and E[BO2] for every local warehouse stock s,
    % by the cdf increments from s = 0.
    cdf2 = cumsum(pmf2);
    oh2 = zeros(1, smax + 1);
    bo2 = zeros(1, smax + 1);
    bo2(1) = mu2;
    for s = 1:smax
        oh2(s + 1) = oh2(s) + cdf2(s);
        bo2(s + 1) = bo2(s) - (1 - cdf2(s));
    end

    C = zeros(S1max + 1, smax + 1);
    OH1 = zeros(S1max + 1, smax + 1);
    BO1 = zeros(S1max + 1, smax + 1);
    FX = zeros(S1max + 1, smax + 1);
    for s = 0:smax
        % pmf of BO2 = max(D2 - s, 0): mass P(D2 <= s) at 0,
        % then P(D2 = s + k) at k >= 1.
        b = zeros(1, d2max - s + 1);
        b(1) = sum(pmf2(1:s + 1));
        if s < d2max
            b(2:d2max - s + 1) = pmf2(s + 2:d2max + 1);
        end
        pmfX = conv(pmf1, b);
        cdfX = cumsum(pmfX);
        ex = mu1 + bo2(s + 1);   % E[X] = E[D1] + E[BO2]
        oh = 0;
        bo = ex;
        for S1 = 0:S1max
            if S1 > 0
                oh = oh + cdfX(S1);
                bo = bo - (1 - cdfX(S1));
            end
            OH1(S1 + 1, s + 1) = oh;
            BO1(S1 + 1, s + 1) = bo;
            FX(S1 + 1, s + 1) = cdfX(S1 + 1);
            C(S1 + 1, s + 1) = h1 * oh + p * bo ...
                             + h2 * oh2(s + 1);
        end
    end

    sortedC = sort(C(:));
    [copt, idx] = min(C(:));
    [row, col] = ind2sub(size(C), idx);
    S1 = row - 1;
    s = col - 1;
    S2 = S1 + s;
    eoh1 = OH1(row, col);
    ebo1 = BO1(row, col);
    eoh2 = oh2(col);
    ebo2 = bo2(col);
    echelon = h2 * (S2 - mu1 - mu2) + (h1 - h2) * eoh1 ...
            + (p + h2) * ebo1;
    if S1 > 0
        fill = FX(row - 1, col);
    else
        fill = 0;
    end

    % Decentralised local levels, priced in the joint grid.
    S1dec = localquantile(mu1, p / (p + h1));
    sdec = localquantile(mu2, p / (p + h2));
    cdec = C(S1dec + 1, sdec + 1);
    cdf1dec = 1;
    if mu1 > 0
        cdf1dec = poisscdf(S1dec, mu1);
    end
    cdf2dec = 1;
    if mu2 > 0
        cdf2dec = poisscdf(sdec, mu2);
    end

    % Neighbour costs; at a grid edge (only the degenerate
    % s = 0 row) the missing neighbour repeats copt and is
    % never printed.
    n1 = copt; n2 = copt; n3 = copt; n4 = copt;
    if row > 1
        n1 = C(row - 1, col);
    end
    if row < S1max + 1
        n2 = C(row + 1, col);
    end
    if col > 1
        n3 = C(row, col - 1);
    end
    if col < smax + 1
        n4 = C(row, col + 1);
    end
    r = [S1, s, S2, copt, sortedC(2), eoh1, ebo1, eoh2, ...
         ebo2, h1 * eoh1, h2 * eoh2, p * ebo1, echelon, ...
         FX(row, col), cdf2(col), fill, S1dec, sdec, ...
         S1dec + sdec, cdec, cdec - copt, ...
         100 * (cdec - copt) / cdec, S1max, smax, ...
         cdf1dec, cdf2dec, n1, n2, n3, n4];
end

function pmf = poisspmf(mu, dmax)
    % Poisson(mu) pmf on 0..dmax.  The mu = 0 branch is the
    % workaround for poisspdf rejecting a zero mean.
    if mu == 0
        pmf = zeros(1, dmax + 1);
        pmf(1) = 1;
    else
        pmf = poisspdf(0:dmax, mu);
    end
end

function q = localquantile(mu, fractile)
    % Smallest integer q with P(Poisson(mu) <= q) >=
    % fractile; q = 0 when mu = 0 (poisscdf rejects mu = 0).
    if mu == 0
        q = 0;
        return;
    end
    q = poissinv(fractile, mu);
end
