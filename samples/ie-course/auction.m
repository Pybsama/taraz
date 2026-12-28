% Auction design: how a seller should sell
% one indivisible item to n bidders whose
% values are private, and what breaks when
% the textbook assumptions break.  The
% course set had revenue management from
% the seller's seat (emsr, bidprice,
% overbooking, pricenews) and supply-chain
% contracting (contract), but no auction:
% no bid shading, no reserve price, no
% revenue equivalence, no winner's curse.
% This is it.
%
% References: Vickrey (1961), J. Finance
% 16, 8-37, for second-price truthfulness
% and revenue equivalence in the uniform
% case; Myerson (1981), Math. Oper. Res.
% 6, 58-73, for virtual values and the
% optimal reserve; Milgrom and Weber
% (1982), Econometrica 50, 1089-1122, for
% affiliated values and the winner's
% curse; Krishna, Auction Theory, 2nd ed.,
% chs. 2-4 and 7, for the equilibrium bid
% functions, risk aversion, the common-
% value example and the all-pay auction;
% Riley and Samuelson (1981), Amer. Econ.
% Rev. 71, 381-392, for risk-averse
% bidders raising first-price revenue.
%
% Model.  One item, n risk-neutral bidders
% unless stated, values iid uniform on
% [0,100] (read: thousand toman, or any
% unit; everything scales).  First-price
% (FP) sealed bid, second-price (SP)
% sealed bid, English and Dutch are the
% four textbook formats.  Symmetric
% equilibrium: SP and English bid the
% value; FP and Dutch shade to
% b(v) = (n-1)/n * v.  Expected revenue
% is the expected second-highest value,
% (n-1)/(n+1)*100, in every format --
% revenue equivalence -- and the item
% always goes to the highest value.
%
% Headline (n = 5).  A bidder worth 80
% bids 64, shading 20%.  Revenue is
% 66.67 against an expected highest
% value of 83.33; the 16.67 gap is bidder
% surplus, 3.33 per bidder ex ante.
% Deviating from the equilibrium bid at
% v = 80: bidding the full value wins for
% sure and earns exactly 0; bidding half
% the value earns 2.50 against the
% equilibrium 6.55, a 62% loss; over-
% bidding by 10% earns -8.  The optimal
% reserve price is 50 (Myerson: sell iff
% the virtual value 2v-100 is positive),
% lifting revenue to 67.19 (+0.78%) at
% the cost of no sale 3.125% of the time.
% With only n = 2 bidders the same
% reserve lifts revenue from 33.33 to
% 41.67 (+25%): the reserve is a
% substitute for competition.  If the
% seller values keeping the item at v0,
% the optimal reserve is (100+v0)/2;
% naively reserving at v0 itself leaves
% money on the table (at v0 = 0 that is
% the no-reserve policy, 0.52 lost at
% n = 5 and 8.33 at n = 2).
%
% Where it breaks.  (1) Risk aversion:
% with utility u(w) = w^rho, rho < 1,
% FP bidders shade less,
% b(v) = (n-1)/(n-1+rho) * v, and FP
% revenue rises above SP -- at rho = 0.2
% and n = 5 it is 79.37 against 66.67, a
% 19% premium.  Revenue equivalence is a
% risk-neutrality theorem, not a law.
% SP bidding stays truthful under any
% utility, which is exactly why the
% formats part.  (2) Common value, the
% winner's curse: two bidders, signals
% x1, x2 iid uniform [0,100], the item
% worth V = (x1+x2)/2 to whoever wins
% (an oil lease, a takeover target).  The
% naive policy "bid your estimate" in a
% first-price auction wins precisely when
% the rival's signal is lower, so the
% winner systematically overpays: a
% winner with signal x loses x/4 in
% expectation conditional on winning, and
% ex ante the winner's expected profit is
% E[V] - E[max signal] = 50 - 66.67 =
% -16.67 per auction.  The equilibrium
% bid is b(x) = x/2 -- shade by half, far
% more than the private-value (n-1)/n =
% 1/2 coincidence suggests, because the
% shading here is for information, not
% competition -- and SP equilibrium
% b(x) = x restores revenue equivalence
% at 33.33 in both formats.  A unilateral
% naive bidder facing equilibrium rivals
% still loses (at x = 60, expected profit
% -5 against +9 in equilibrium).
% (3) The all-pay auction (lobbying, R&D
% races, patent contests): everyone pays
% their bid, b(v) = ((n-1)/n) v (v/100)^(n-1),
% total expected payments again 66.67 --
% revenue equivalence survives -- but
% 80% of the expected value is dissipated
% in bids, and bidding the FP-equilibrium
% 64 at v = 80 nets -31.23 in expectation
% because the bid is paid win or lose.
%
% Sensitivity.  Value distribution
% F(v) = (v/100)^k: higher k (values
% bunched near 100) raises the bid factor
% (n-1)k/((n-1)k+1) and revenue, from
% 47.62 at k = 0.5 to 86.54 at k = 3,
% FP and SP equal throughout (the SP
% column is a Simpson integral of the
% second-order-statistic survival
% function, not the closed form).
% Entry: if entering costs e, bidders
% enter while ex-ante surplus
% 100/(n(n+1)) covers e; at e = 5 exactly
% n = 4 enter, and the seller who wants a
% fifth bidder must subsidise the whole
% gap e - 100/(5*6) = 1.67, against a
% revenue gain from the fifth bidder of
% 66.67 - 60 = 6.67 -- subsidising entry
% pays, which is why real auctions court
% bidders instead of only setting reserves.
%
% Printed stream, in order: n, Vmax;
% bid table rows v in [20 40 60 80 100]
% (v, FP bid, shading, shading %);
% n sweep [2 3 4 5 8 10 20] (n, bid
% factor, bid at 80, revenue, E[max],
% surplus per bidder); deviation rows
% multiplier 0.50:0.05:1.10 at v = 80,
% n = 5 (multiplier, bid, win prob,
% expected payoff, loss % vs equilibrium
% payoff); reserve grid r = 0:10:90 at
% n = 5 (r, P(sale), revenue, gain vs
% r = 0); reserve n sweep [2 3 5 10]
% (n, revenue no reserve, revenue at
% r = 50, gain %, P(no sale at 50));
% seller-value rows v0 in [0 20 40 60 80]
% at n = 5 (v0, optimal reserve, seller
% payoff at optimum, payoff at naive
% reserve v0, loss); risk rows rho in
% [1 0.8 0.6 0.4 0.2] at n = 5 (rho, bid
% factor, bid at 80, FP revenue, SP
% revenue, FP premium %); common-value
% rows x in [20 40 60 80 100] (x,
% equilibrium FP bid, equilibrium
% expected profit, naive-all conditional
% profit given win, naive-unilateral
% expected profit, SP expected profit);
% common-value aggregates (E[V], naive
% revenue E[max signal], naive winner
% expected profit, equilibrium FP
% revenue, SP revenue, FP-SP difference);
% power-distribution rows k in
% [0.5 1 2 3] at n = 5 (k, bid factor,
% bid at 80, E[max], FP revenue, SP
% revenue by Simpson); entry rows e in
% [1 2 5 10] (e, continuous n, integer n,
% revenue at integer n, subsidy for one
% more bidder); all-pay rows v in
% [20 40 60 80 100] at n = 5 (v, all-pay
% bid, FP bid, net of naive FP-style bid
% in all-pay); all-pay totals (total
% expected payments by Simpson, E[max],
% dissipation ratio); eight flags.

n = 5;
V = 100;
fprintf('%.10g\n', n);
fprintf('%.10g\n', V);

% --- bid table, n = 5 ---
vs = [20 40 60 80 100];
for i = 1:5
    v = vs(i);
    b = (n - 1) / n * v;
    fprintf('%.10g\n', v);
    fprintf('%.10g\n', b);
    fprintf('%.10g\n', v - b);
    fprintf('%.10g\n', 100 * (v - b) / v);
end

% --- n sweep ---
ns = [2 3 4 5 8 10 20];
for i = 1:7
    nn = ns(i);
    fprintf('%.10g\n', nn);
    fprintf('%.10g\n', (nn - 1) / nn);
    fprintf('%.10g\n', (nn - 1) / nn * 80);
    fprintf('%.10g\n', (nn - 1) / (nn + 1) * V);
    fprintf('%.10g\n', nn / (nn + 1) * V);
    fprintf('%.10g\n', V / (nn * (nn + 1)));
end

% --- deviation from equilibrium, v = 80 ---
v = 80;
bEq = (n - 1) / n * v;
payEq = (v - bEq) * (v / V)^(n - 1);
bestMult = 0;
bestPay = -1e18;
for i = 0:12
    mult = 0.5 + 0.05 * i;
    b = mult * v;
    % rivals bid (n-1)/n of value: win iff
    % every rival value below b*n/(n-1)
    cap = b * n / (n - 1);
    if cap > V
        cap = V;
    end
    pw = (cap / V)^(n - 1);
    pay = (v - b) * pw;
    if pay > bestPay
        bestPay = pay;
        bestMult = mult;
    end
    fprintf('%.10g\n', mult);
    fprintf('%.10g\n', b);
    fprintf('%.10g\n', pw);
    fprintf('%.10g\n', pay);
    fprintf('%.10g\n', 100 * (payEq - pay) / payEq);
end

% --- reserve grid, n = 5 ---
R0 = res_rev(0, n, V);
R40 = res_rev(40, n, V);
R50 = res_rev(50, n, V);
R60 = res_rev(60, n, V);
for i = 0:9
    r = 10 * i;
    R = res_rev(r, n, V);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', 1 - (r / V)^n);
    fprintf('%.10g\n', R);
    fprintf('%.10g\n', R - R0);
end

% --- reserve value vs competition ---
nsr = [2 3 5 10];
for i = 1:4
    nn = nsr(i);
    Ra = res_rev(0, nn, V);
    Rb = res_rev(50, nn, V);
    fprintf('%.10g\n', nn);
    fprintf('%.10g\n', Ra);
    fprintf('%.10g\n', Rb);
    fprintf('%.10g\n', 100 * (Rb - Ra) / Ra);
    fprintf('%.10g\n', (50 / V)^nn);
end

% --- seller's own value v0 ---
v0s = [0 20 40 60 80];
for i = 1:5
    v0 = v0s(i);
    rStar = (V + v0) / 2;
    payOpt = res_rev(rStar, n, V) ...
        + v0 * (rStar / V)^n;
    payNaive = res_rev(v0, n, V) ...
        + v0 * (v0 / V)^n;
    fprintf('%.10g\n', v0);
    fprintf('%.10g\n', rStar);
    fprintf('%.10g\n', payOpt);
    fprintf('%.10g\n', payNaive);
    fprintf('%.10g\n', payOpt - payNaive);
end

% --- risk aversion breaks equivalence ---
rhos = [1 0.8 0.6 0.4 0.2];
prem02 = 0;
for i = 1:5
    rho = rhos(i);
    fac = (n - 1) / (n - 1 + rho);
    revFP = fac * n / (n + 1) * V;
    revSP = (n - 1) / (n + 1) * V;
    if rho == 0.2
        prem02 = 100 * (revFP - revSP) / revSP;
    end
    fprintf('%.10g\n', rho);
    fprintf('%.10g\n', fac);
    fprintf('%.10g\n', fac * 80);
    fprintf('%.10g\n', revFP);
    fprintf('%.10g\n', revSP);
    fprintf('%.10g\n', 100 * (revFP - revSP) / revSP);
end

% --- common value: winner's curse ---
xs = [20 40 60 80 100];
for i = 1:5
    x = xs(i);
    % equilibrium FP bid x/2, win prob x/V,
    % conditional profit x/4
    profEq = (x / V) * (x / 4);
    % all naive (bid signal): conditional on
    % winning E[V] = 3x/4, profit -x/4
    profNaiveCond = -x / 4;
    % unilateral naive vs equilibrium rivals
    % bidding x2/2: win iff x2 < 2x
    cap = 2 * x;
    if cap > V
        cap = V;
    end
    profNaiveUni = (cap / V) ...
        * ((x + cap / 2) / 2 - x);
    % SP equilibrium bid x: same expected
    % profit as FP equilibrium
    profSP = (x / V) * (x / 4);
    fprintf('%.10g\n', x);
    fprintf('%.10g\n', x / 2);
    fprintf('%.10g\n', profEq);
    fprintf('%.10g\n', profNaiveCond);
    fprintf('%.10g\n', profNaiveUni);
    fprintf('%.10g\n', profSP);
end
EV = V / 2;
naiveRev = 2 / 3 * V;
naiveWinProfit = EV - naiveRev;
cvRevFP = V / 3;
cvRevSP = V / 3;
fprintf('%.10g\n', EV);
fprintf('%.10g\n', naiveRev);
fprintf('%.10g\n', naiveWinProfit);
fprintf('%.10g\n', cvRevFP);
fprintf('%.10g\n', cvRevSP);
fprintf('%.10g\n', cvRevFP - cvRevSP);

% --- power value distribution ---
ks = [0.5 1 2 3];
spSimpsonK1 = 0;
fpK1 = 0;
for i = 1:4
    k = ks(i);
    fac = (n - 1) * k / ((n - 1) * k + 1);
    Emax = V * n * k / (n * k + 1);
    revFP = fac * Emax;
    revSP = sp_rev_power(k, n, V);
    if k == 1
        spSimpsonK1 = revSP;
        fpK1 = revFP;
    end
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', fac);
    fprintf('%.10g\n', fac * 80);
    fprintf('%.10g\n', Emax);
    fprintf('%.10g\n', revFP);
    fprintf('%.10g\n', revSP);
end

% --- entry cost and endogenous n ---
es = [1 2 5 10];
nIntE5 = 0;
for i = 1:4
    e = es(i);
    % surplus per bidder V/(n(n+1)) = e
    nCont = (-1 + sqrt(1 + 4 * V / e)) / 2;
    nInt = floor(nCont);
    if V / (nInt * (nInt + 1)) < e
        nInt = nInt - 1;
    end
    if e == 5
        nIntE5 = nInt;
    end
    rev = (nInt - 1) / (nInt + 1) * V;
    subsidy = e - V / ((nInt + 1) * (nInt + 2));
    fprintf('%.10g\n', e);
    fprintf('%.10g\n', nCont);
    fprintf('%.10g\n', nInt);
    fprintf('%.10g\n', rev);
    fprintf('%.10g\n', subsidy);
end

% --- all-pay auction ---
for i = 1:5
    v = vs(i);
    bAP = (n - 1) / n * v * (v / V)^(n - 1);
    bFP = (n - 1) / n * v;
    % naive: bid bFP in all-pay, pay it
    % win or lose, win prob (v/V)^(n-1)
    netNaive = (v / V)^(n - 1) * v - bFP;
    fprintf('%.10g\n', v);
    fprintf('%.10g\n', bAP);
    fprintf('%.10g\n', bFP);
    fprintf('%.10g\n', netNaive);
end
totAP = allpay_total(n, V);
Emax5 = n / (n + 1) * V;
fprintf('%.10g\n', totAP);
fprintf('%.10g\n', Emax5);
fprintf('%.10g\n', totAP / Emax5);

% --- flags ---
fprintf('%.10g\n', ...
    abs(spSimpsonK1 - fpK1) < 1e-6);
fprintf('%.10g\n', abs(bestMult - 0.8) < 1e-9);
fprintf('%.10g\n', (R50 > R40) && (R50 > R60));
fprintf('%.10g\n', prem02 > 0);
fprintf('%.10g\n', naiveWinProfit < 0);
fprintf('%.10g\n', abs(cvRevFP - cvRevSP) < 1e-9);
fprintf('%.10g\n', nIntE5 == 4);
fprintf('%.10g\n', ...
    abs(totAP - (n - 1) / (n + 1) * V) < 1e-6);

function R = res_rev(r, n, V)
    % Expected SP revenue with reserve r,
    % values uniform [0,V]: r times the
    % probability exactly one value clears
    % r, plus E[second max; second max >= r]
    % by Simpson on the order-statistic pdf.
    x = r / V;
    t1 = r * n * (1 - x) * x^(n - 1);
    m = 400;
    h = (V - r) / m;
    s = 0;
    for i = 0:m
        y = r + i * h;
        u = y / V;
        f = y * n * (n - 1) * u^(n - 2) ...
            * (1 - u) / V;
        if i == 0 || i == m
            w = 1;
        elseif mod(i, 2) == 1
            w = 4;
        else
            w = 2;
        end
        s = s + w * f;
    end
    R = t1 + s * h / 3;
end

function R = sp_rev_power(k, n, V)
    % E[second max] for F(v) = (v/V)^k by
    % Simpson on the survival function
    % 1 - F^n - n F^(n-1) (1 - F).
    m = 400;
    h = V / m;
    s = 0;
    for i = 0:m
        t = i * h;
        F = (t / V)^k;
        g = 1 - F^n - n * F^(n - 1) * (1 - F);
        if i == 0 || i == m
            w = 1;
        elseif mod(i, 2) == 1
            w = 4;
        else
            w = 2;
        end
        s = s + w * g;
    end
    R = s * h / 3;
end

function T = allpay_total(n, V)
    % Total expected all-pay payments:
    % n times E[b(v)], Simpson on [0,V].
    m = 400;
    h = V / m;
    s = 0;
    for i = 0:m
        v = i * h;
        b = (n - 1) / n * v * (v / V)^(n - 1);
        if i == 0 || i == m
            w = 1;
        elseif mod(i, 2) == 1
            w = 4;
        else
            w = 2;
        end
        s = s + w * b / V;
    end
    T = n * s * h / 3;
end
