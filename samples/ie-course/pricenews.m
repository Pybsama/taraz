% Price-setting newsvendor (Petruzzi and Dada):
% the firm chooses the selling price and the stock
% together before one season, when demand itself
% answers to the price.  After Petruzzi and Dada,
% "Pricing and the newsvendor problem: a review
% with extensions", Operations Research 47(2),
% 183-194, 1999.  This workflow is absent from the
% other samples: newsvendor.m fixes the price and
% chooses only the stock by the critical fractile,
% bidprice.m and emsr.m ration a fixed capacity
% among fare classes, and assortmnl.m chooses an
% assortment at given prices; here price is a
% decision beside stock, so the critical fractile
% itself moves with the price and the deterministic
% monopoly price is no longer optimal once the
% season can disappoint.
%
% Model (additive demand, the review's first form).
% At price p the mean demand is y(p) = a - b p and
% realised demand is D = y(p) + e with e uniform on
% [-A, A], independent of price.  The firm stocks q
% at unit cost c before seeing e; a unit sold earns
% p, a leftover unit salvages s < c, unmet demand
% is lost with no penalty beyond the lost margin.
% Write the stocking factor z = q - y(p).  Expected
% profit is
%   Pi(p, z) = (p - c) y(p)
%              - (c - s) E[(z - e)+]
%              - (p - c) E[(e - z)+],
% the deterministic margin on mean demand minus
% the mismatch cost of leftovers and shortages.
% For fixed p the optimal z is the critical
% fractile F(z) = (p - c)/(p - s), which rises
% with p: a higher price makes a stockout dearer
% relative to a leftover, so the firm stocks
% further above mean demand even as mean demand
% falls.  For uniform e the fractile inverts in
% closed form, z = A (2F - 1), and the expected
% leftover and shortage are (z + A)^2/(4A) and
% (A - z)^2/(4A).  The script substitutes the
% optimal z(p) and maximises the one-variable
% profit Pi(p, z(p)) by golden section over prices
% with y(p) > A, so demand stays positive.
% Benchmarks: the sequential rule (deterministic
% monopoly price p_m = (a/b + c)/2 first, optimal
% stock after), a fixed list price with optimal
% stock, the mean-stock rule z = 0 with its own
% optimal price, and stocking exactly mean demand
% at the joint price.  Sensitivity varies the
% uncertainty half-width A (A = 0 is the
% deterministic limit), the unit cost c, the
% salvage s, and the price slope b.
%
% Base parameters are synthetic teaching values:
% a = 200, b = 2, c = 20, s = 5, A = 30, list
% price 70.
%
% Printed values, in order (292 numbers):
% parameters: a, b, c, s, A, choke price a/b,
% deterministic monopoly price p_m, mean demand
% at p_m, deterministic profit at p_m, list price,
% mean demand at list price, demand standard
% deviation A/sqrt(3), its coefficient of variation
% at p_m (13);
% joint optimum: p*, mean demand y*, stocking
% factor z*, stock q*, in-stock probability F(z*),
% unit margin p* - c, margin ratio (p* - c)/p*,
% expected sales, expected leftover, expected
% shortage, expected profit, mismatch cost,
% deterministic profit at p*, fill rate, demand
% elasticity b p*/y*, expected sales revenue,
% expected salvage revenue, purchase cost c q*,
% expected profit per unit of mean demand (19);
% benchmarks, each price, stock, stocking factor,
% expected profit, loss against the joint optimum,
% loss percent: sequential monopoly price, fixed
% list price, mean-stock rule at its optimal price,
% stocking mean demand at the joint price (4 x 6);
% price table p = 35:5:80, each p, mean demand,
% optimal z, optimal stock, in-stock probability,
% expected profit, expected leftover, expected
% shortage (10 x 8);
% stocking-factor table at p*, z = -30:10:30, each
% z, stock, expected profit, expected leftover,
% expected shortage, in-stock probability (7 x 6);
% sensitivity, each row the varied value, p*, y*,
% z*, q*, expected profit: A in [0 10 20 30 45]
% (5 x 6); c in [10 20 30 40] (4 x 6);
% s in [0 5 10 15] (4 x 6); b in [1.5 2 2.5 3]
% (4 x 6);
% residuals and flags: fractile residual
% F(z*) - (p* - c)/(p* - s), central-difference
% derivative of Pi(p, z(p)) at p*, profit advantage
% of p* over p* - 2 and over p* + 2 with z
% re-optimised, profit advantage of q* over
% q* - 10 and over q* + 10 at p*, flags p* < p_m,
% joint profit above sequential, joint profit
% above list price, z* > 0, price-table profit
% peaks at an interior row, A-sensitivity profit
% strictly falls as A rises (12).
% One number per line, %.10g.

par = [200, 2, 20, 5, 30];
a = par(1);
b = par(2);
c = par(3);
s = par(4);
A = par(5);
choke = a / b;
pm = (choke + c) / 2;
ym = a - b * pm;
plist = 70;
fprintf('%.10g\n', a);
fprintf('%.10g\n', b);
fprintf('%.10g\n', c);
fprintf('%.10g\n', s);
fprintf('%.10g\n', A);
fprintf('%.10g\n', choke);
fprintf('%.10g\n', pm);
fprintf('%.10g\n', ym);
fprintf('%.10g\n', (pm - c) * ym);
fprintf('%.10g\n', plist);
fprintf('%.10g\n', a - b * plist);
fprintf('%.10g\n', A / sqrt(3));
fprintf('%.10g\n', A / sqrt(3) / ym);

% Joint optimum: price and stock together.
pstar = optP(par);
ystar = a - b * pstar;
zstar = zOpt(pstar, par);
qstar = ystar + zstar;
leftStar = leftExp(zstar, A);
shortStar = shortExp(zstar, A);
salesStar = ystar - shortStar;
profStar = profitP(pstar, par);
fprintf('%.10g\n', pstar);
fprintf('%.10g\n', ystar);
fprintf('%.10g\n', zstar);
fprintf('%.10g\n', qstar);
fprintf('%.10g\n', (zstar + A) / (2 * A));
fprintf('%.10g\n', pstar - c);
fprintf('%.10g\n', (pstar - c) / pstar);
fprintf('%.10g\n', salesStar);
fprintf('%.10g\n', leftStar);
fprintf('%.10g\n', shortStar);
fprintf('%.10g\n', profStar);
fprintf('%.10g\n', (c - s) * leftStar ...
    + (pstar - c) * shortStar);
fprintf('%.10g\n', (pstar - c) * ystar);
fprintf('%.10g\n', salesStar / ystar);
fprintf('%.10g\n', b * pstar / ystar);
fprintf('%.10g\n', pstar * salesStar);
fprintf('%.10g\n', s * leftStar);
fprintf('%.10g\n', c * qstar);
fprintf('%.10g\n', profStar / ystar);

% Benchmarks: sequential, list, mean-stock rules.
benchP = [pm, plist, optPz0(par), pstar];
benchZ = [zOpt(pm, par), zOpt(plist, par), 0, 0];
for i = 1:4
    bp = benchP(i);
    bz = benchZ(i);
    bprof = profitPZ(bp, bz, par);
    fprintf('%.10g\n', bp);
    fprintf('%.10g\n', a - b * bp + bz);
    fprintf('%.10g\n', bz);
    fprintf('%.10g\n', bprof);
    fprintf('%.10g\n', profStar - bprof);
    fprintf('%.10g\n', 100 * (1 - bprof / profStar));
end

% Price table: optimal stock at each fixed price.
tablePeak = 0;
tableBest = -1e30;
row = 0;
for p = 35:5:80
    row = row + 1;
    z = zOpt(p, par);
    pr = profitP(p, par);
    if pr > tableBest
        tableBest = pr;
        tablePeak = row;
    end
    fprintf('%.10g\n', p);
    fprintf('%.10g\n', a - b * p);
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', a - b * p + z);
    fprintf('%.10g\n', (z + A) / (2 * A));
    fprintf('%.10g\n', pr);
    fprintf('%.10g\n', leftExp(z, A));
    fprintf('%.10g\n', shortExp(z, A));
end

% Stocking-factor table at the joint price.
for z = -30:10:30
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', ystar + z);
    fprintf('%.10g\n', profitPZ(pstar, z, par));
    fprintf('%.10g\n', leftExp(z, A));
    fprintf('%.10g\n', shortExp(z, A));
    fprintf('%.10g\n', (z + A) / (2 * A));
end

% Sensitivity: one parameter at a time.
sensIdx = [5, 3, 4, 2];
sensVals1 = [0, 10, 20, 30, 45];
sensVals2 = [10, 20, 30, 40];
sensVals3 = [0, 5, 10, 15];
sensVals4 = [1.5, 2, 2.5, 3];
sensProfA = zeros(1, 5);
for blk = 1:4
    if blk == 1
        vals = sensVals1;
    elseif blk == 2
        vals = sensVals2;
    elseif blk == 3
        vals = sensVals3;
    else
        vals = sensVals4;
    end
    for i = 1:length(vals)
        par2 = par;
        par2(sensIdx(blk)) = vals(i);
        p2 = optP(par2);
        y2 = par2(1) - par2(2) * p2;
        z2 = zOpt(p2, par2);
        pr2 = profitP(p2, par2);
        if blk == 1
            sensProfA(i) = pr2;
        end
        fprintf('%.10g\n', vals(i));
        fprintf('%.10g\n', p2);
        fprintf('%.10g\n', y2);
        fprintf('%.10g\n', z2);
        fprintf('%.10g\n', y2 + z2);
        fprintf('%.10g\n', pr2);
    end
end

% Residuals and flags.
h = 0.0001;
deriv = (profitP(pstar + h, par) ...
    - profitP(pstar - h, par)) / (2 * h);
fprintf('%.10g\n', (zstar + A) / (2 * A) ...
    - (pstar - c) / (pstar - s));
fprintf('%.10g\n', deriv);
fprintf('%.10g\n', profStar - profitP(pstar - 2, par));
fprintf('%.10g\n', profStar - profitP(pstar + 2, par));
fprintf('%.10g\n', profStar ...
    - profitPZ(pstar, zstar - 10, par));
fprintf('%.10g\n', profStar ...
    - profitPZ(pstar, zstar + 10, par));
fprintf('%.10g\n', pstar < pm);
fprintf('%.10g\n', profStar > profitP(pm, par));
fprintf('%.10g\n', profStar > profitP(plist, par));
fprintf('%.10g\n', zstar > 0);
fprintf('%.10g\n', (tablePeak > 1) && (tablePeak < 10));
flagA = 1;
for i = 2:5
    if sensProfA(i) >= sensProfA(i - 1)
        flagA = 0;
    end
end
fprintf('%.10g\n', flagA);

function z = zOpt(p, par)
    % Optimal stocking factor: critical fractile
    % F(z) = (p - c)/(p - s) inverted for uniform e.
    if par(5) == 0
        z = 0;
    else
        f = (p - par(3)) / (p - par(4));
        z = par(5) * (2 * f - 1);
    end
end

function l = leftExp(z, A)
    % Expected leftover E[(z - e)+], e ~ U[-A, A].
    if A == 0
        l = 0;
    else
        l = (z + A)^2 / (4 * A);
    end
end

function sh = shortExp(z, A)
    % Expected shortage E[(e - z)+], e ~ U[-A, A].
    if A == 0
        sh = 0;
    else
        sh = (A - z)^2 / (4 * A);
    end
end

function pr = profitPZ(p, z, par)
    % Expected profit at price p, stocking factor z.
    y = par(1) - par(2) * p;
    pr = (p - par(3)) * y ...
        - (par(3) - par(4)) * leftExp(z, par(5)) ...
        - (p - par(3)) * shortExp(z, par(5));
end

function pr = profitP(p, par)
    % Expected profit with z re-optimised at p.
    pr = profitPZ(p, zOpt(p, par), par);
end

function p = optP(par)
    % Golden-section joint price, y(p) > A kept.
    lo = par(3) + 0.001;
    hi = (par(1) - par(5)) / par(2) - 0.001;
    p = golden(par, lo, hi, 1);
end

function p = optPz0(par)
    % Golden-section price under the z = 0 rule.
    lo = par(3) + 0.001;
    hi = (par(1) - par(5)) / par(2) - 0.001;
    p = golden(par, lo, hi, 0);
end

function val = objP(p, par, reopt)
    if reopt == 1
        val = profitP(p, par);
    else
        val = profitPZ(p, 0, par);
    end
end

function p = golden(par, lo, hi, reopt)
    gr = (sqrt(5) - 1) / 2;
    cc = hi - gr * (hi - lo);
    d = lo + gr * (hi - lo);
    fc = objP(cc, par, reopt);
    fd = objP(d, par, reopt);
    for i = 1:300
        if fc > fd
            hi = d;
            d = cc;
            fd = fc;
            cc = hi - gr * (hi - lo);
            fc = objP(cc, par, reopt);
        else
            lo = cc;
            cc = d;
            fc = fd;
            d = lo + gr * (hi - lo);
            fd = objP(d, par, reopt);
        end
    end
    p = (lo + hi) / 2;
end
