% Supply-chain contract coordination and double
% marginalisation: one supplier, one retailer,
% uncertain demand, and which contract makes the
% decentralised chain order the integrated
% quantity.  After Pasternack, "Optimal Pricing
% and Return Policies for Perishable
% Commodities", Marketing Science 4(2), 166-176
% (1985), and Cachon, "Supply Chain Coordination
% with Contracts", Handbooks in Operations
% Research and Management Science 11, 229-339
% (2003): a wholesale-price-only contract cannot
% coordinate a newsvendor chain, while buyback,
% revenue-sharing and two-part-tariff contracts
% can, each with a one-parameter family that
% splits the coordinated profit arbitrarily.
% This workflow is absent from the other samples:
% newsvendor.m optimises one firm's order,
% twostage.m buys capacity with recourse, and
% ration.m splits stock between demand classes;
% here two firms with opposed margins choose the
% contract itself, and the loss from
% decentralisation, the feasible profit splits
% under participation constraints, and the risk
% each contract leaves on each firm are the
% objects of study.
%
% Model.  The retailer sells at price p, unsold
% units salvage at v, the supplier produces at
% unit cost c, and demand D is uniform on
% [L, H].  The integrated chain orders the
% newsvendor quantity at critical fractile
% (p - c) / (p - v).  Under a wholesale price w
% alone the retailer orders at fractile
% (p - w) / (p - v), so any w above c makes the
% retailer order too little: the supplier's
% margin is a second marginalisation on top of
% the retailer's.  The supplier moves first
% (Stackelberg) and sets w to maximise
% (w - c) * Q(w) against the retailer's best
% response Q(w) = L + (H - L)(p - w) / (p - v),
% a quadratic with maximiser where the
% intercept form Q(w) = A - B w gives
% w = (A / B + c) / 2.
%
% Coordinating contracts.  Buyback: the supplier
% repurchases unsold units at b (and salvages
% them at v); the retailer then faces fractile
% (p - w) / (p - b), which equals the integrated
% fractile exactly when w = p - (p - b)(p - c)
% / (p - v), for any b between v and p.  Revenue
% sharing: the retailer keeps a fraction phi of
% sales and salvage revenue and pays w per unit;
% coordination holds exactly when w = phi * c,
% below cost whenever phi < 1, and the retailer
% then earns exactly phi of the integrated
% profit in every demand state.  Two-part
% tariff: w = c plus a fixed fee F; the retailer
% is the residual claimant and orders the
% integrated quantity.  In each family the free
% parameter (b, phi, F) moves the profit split
% without moving the quantity; participation
% against the wholesale-only outside options
% bounds the retailer's share between its
% wholesale profit share and one minus the
% supplier's, and the Nash bargaining split
% divides the coordination gain equally over
% those outside options.
%
% Risk.  Each firm's profit is piecewise linear
% in demand: alpha * D + beta below the order
% quantity, a constant gamma at or above it.
% The script reports mean, standard deviation,
% coefficient of variation and loss probability
% from the exact uniform moments of that form.
% Coordinating contracts that give the same mean
% split need not give the same risk split, and
% the wholesale-only supplier bears no risk at
% all.
%
% Sensitivity: demand half-width (uniform on
% [100 - a, 100 + a], mean held at 100), unit
% cost c, and salvage v.  Base parameters are
% synthetic teaching values: p = 100, c = 30,
% v = 10, demand uniform on [0, 200].
%
% Printed values, in order (295 numbers):
% parameters and integrated chain: p, c, v, L,
% H, mean demand, critical fractile, integrated
% quantity, expected sales, expected leftover,
% expected shortage, fill rate, expected
% revenue including salvage, production cost,
% integrated profit, unit margin p - c (16);
% wholesale-only Stackelberg outcome: optimal w,
% retailer quantity, expected sales, expected
% leftover, expected shortage, supplier profit,
% retailer profit, chain profit, efficiency
% percent of integrated, coordination gain
% (integrated minus wholesale chain profit),
% gain as percent of integrated, quantity as
% percent of integrated, supplier share percent,
% retailer share percent (14);
% wholesale price grid w in [35 45 55 65 75 85
% 95], each w, retailer quantity, supplier
% profit, retailer profit, chain profit (7 x 5);
% buyback family b in [10 28 46 55 64 73 82 91],
% each b, coordinating w, retailer profit,
% supplier profit, retailer share percent,
% retailer participation flag, supplier
% participation flag (8 x 7);
% revenue-sharing family phi in [0.25 0.375 0.5
% 0.75 1], each phi, coordinating w, retailer
% profit, supplier profit, retailer share
% percent (5 x 5);
% two-part tariff fee F in [0, PI/4, PI/2,
% 3 PI/4] with PI the integrated profit, each F,
% w (= c), retailer profit, supplier profit,
% retailer share percent (4 x 5);
% bargaining and feasible splits: coordination
% gain, Nash retailer profit, Nash supplier
% profit, Nash retailer share percent, buyback b
% at the Nash split, its coordinating w, revenue
% share phi at the Nash split, fee F at the Nash
% split, minimum feasible retailer share percent
% (retailer participation), maximum feasible
% retailer share percent (supplier
% participation), buyback b at the minimum share,
% its w, supplier profit there (supplier-optimal
% coordinating contract), retailer profit at the
% maximum share (14);
% risk table for nine profit streams (integrated
% total; wholesale retailer; wholesale supplier;
% buyback b = 55 retailer; buyback b = 55
% supplier; revenue share phi = 0.5 retailer;
% revenue share phi = 0.5 supplier; buyback at
% the Nash split retailer; buyback at the Nash
% split supplier), each mean, standard
% deviation, coefficient of variation, loss
% probability (9 x 4);
% demand half-width sensitivity a in [50 70 85
% 100], each a, integrated quantity, integrated
% profit, optimal wholesale w, wholesale
% quantity, wholesale efficiency percent (4 x 6);
% cost sensitivity c in [10 20 30 40 50], each c,
% critical fractile, integrated quantity,
% integrated profit, optimal wholesale w,
% wholesale efficiency percent (5 x 6);
% salvage sensitivity v in [0 10 20], each v,
% critical fractile, integrated quantity,
% integrated profit, wholesale efficiency
% percent (3 x 5);
% residuals and flags: largest |retailer best
% response - integrated quantity| over the
% buyback family, largest |retailer + supplier -
% integrated profit| over the buyback family,
% the same over revenue sharing, |wholesale
% efficiency percent - 75|, wholesale grid
% argmax is w = 65 flag, |Nash retailer + Nash
% supplier - integrated profit|, feasible share
% interval nonempty flag, |buyback b = 55
% retailer std - integrated std / 2|,
% |revenue-share retailer std - buyback b = 55
% retailer std|, |integrated loss probability -
% buyback b = 55 retailer loss probability| (10).
% One number per line, %.10g.

p = 100;
c = 30;
v = 10;
L = 0;
H = 200;
meanD = (L + H) / 2;
cr = (p - c) / (p - v);
qI = L + (H - L) * cr;
eLeftI = expLeft(qI, L, H);
eShortI = expShort(qI, L, H);
eSalesI = qI - eLeftI;
revI = p * eSalesI + v * eLeftI;
profitI = revI - c * qI;

fprintf('%.10g\n', p);
fprintf('%.10g\n', c);
fprintf('%.10g\n', v);
fprintf('%.10g\n', L);
fprintf('%.10g\n', H);
fprintf('%.10g\n', meanD);
fprintf('%.10g\n', cr);
fprintf('%.10g\n', qI);
fprintf('%.10g\n', eSalesI);
fprintf('%.10g\n', eLeftI);
fprintf('%.10g\n', eShortI);
fprintf('%.10g\n', eSalesI / meanD);
fprintf('%.10g\n', revI);
fprintf('%.10g\n', c * qI);
fprintf('%.10g\n', profitI);
fprintf('%.10g\n', p - c);

% Wholesale-only Stackelberg outcome.  Retailer
% best response Q(w) = A - B w with
% B = (H - L) / (p - v) and A = L + B p; the
% supplier maximises (w - c)(A - B w).
B = (H - L) / (p - v);
A = L + B * p;
wStar = (A / B + c) / 2;
qW = A - B * wStar;
eLeftW = expLeft(qW, L, H);
eShortW = expShort(qW, L, H);
eSalesW = qW - eLeftW;
supW = (wStar - c) * qW;
retW = p * eSalesW + v * eLeftW - wStar * qW;
totalW = supW + retW;
gain = profitI - totalW;

fprintf('%.10g\n', wStar);
fprintf('%.10g\n', qW);
fprintf('%.10g\n', eSalesW);
fprintf('%.10g\n', eLeftW);
fprintf('%.10g\n', eShortW);
fprintf('%.10g\n', supW);
fprintf('%.10g\n', retW);
fprintf('%.10g\n', totalW);
fprintf('%.10g\n', 100 * totalW / profitI);
fprintf('%.10g\n', gain);
fprintf('%.10g\n', 100 * gain / profitI);
fprintf('%.10g\n', 100 * qW / qI);
fprintf('%.10g\n', 100 * supW / totalW);
fprintf('%.10g\n', 100 * retW / totalW);

% Wholesale price grid: supplier profit is
% concave in w with its peak at wStar, chain
% profit falls as w rises above c.
wGrid = [35 45 55 65 75 85 95];
gridSup = zeros(1, 7);
for i = 1:7
    w = wGrid(i);
    q = retailerQ(p, w, v, L, H);
    eLeft = expLeft(q, L, H);
    eSales = q - eLeft;
    sup = (w - c) * q;
    ret = p * eSales + v * eLeft - w * q;
    gridSup(i) = sup;
    fprintf('%.10g\n', w);
    fprintf('%.10g\n', q);
    fprintf('%.10g\n', sup);
    fprintf('%.10g\n', ret);
    fprintf('%.10g\n', sup + ret);
end

% Buyback family: coordinating w for each b,
% profits at the integrated quantity.  Returned
% units are salvaged by the supplier at v, so
% the supplier pays (b - v) per leftover unit on
% top of its wholesale margin.
bGrid = [10 28 46 55 64 73 82 91];
maxQDev = 0;
maxBuySumDev = 0;
for i = 1:8
    b = bGrid(i);
    w = p - (p - b) * cr;
    q = retailerQ(p, w, b, L, H);
    if abs(q - qI) > maxQDev
        maxQDev = abs(q - qI);
    end
    ret = p * eSalesI + b * eLeftI - w * qI;
    sup = (w - c) * qI - (b - v) * eLeftI;
    if abs(ret + sup - profitI) > maxBuySumDev
        maxBuySumDev = abs(ret + sup - profitI);
    end
    fprintf('%.10g\n', b);
    fprintf('%.10g\n', w);
    fprintf('%.10g\n', ret);
    fprintf('%.10g\n', sup);
    fprintf('%.10g\n', 100 * ret / profitI);
    fprintf('%.10g\n', ret >= retW);
    fprintf('%.10g\n', sup >= supW);
end

% Revenue-sharing family: w = phi * c, retailer
% keeps phi of sales and salvage revenue.
phiGrid = [0.25 0.375 0.5 0.75 1];
maxRevSumDev = 0;
for i = 1:5
    phi = phiGrid(i);
    w = phi * c;
    ret = phi * (p * eSalesI + v * eLeftI) - w * qI;
    sup = (1 - phi) * (p * eSalesI + v * eLeftI) ...
        + (w - c) * qI;
    if abs(ret + sup - profitI) > maxRevSumDev
        maxRevSumDev = abs(ret + sup - profitI);
    end
    fprintf('%.10g\n', phi);
    fprintf('%.10g\n', w);
    fprintf('%.10g\n', ret);
    fprintf('%.10g\n', sup);
    fprintf('%.10g\n', 100 * ret / profitI);
end

% Two-part tariff: w = c, fixed fee F.
feeGrid = [0, profitI / 4, profitI / 2, ...
    3 * profitI / 4];
for i = 1:4
    fee = feeGrid(i);
    ret = profitI - fee;
    sup = fee;
    fprintf('%.10g\n', fee);
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', ret);
    fprintf('%.10g\n', sup);
    fprintf('%.10g\n', 100 * ret / profitI);
end

% Bargaining and feasible splits.  Retailer
% share under buyback is (p - b) / (p - v), so
% b = p - (p - v) * share.  Participation bounds
% the share; Nash splits the gain equally.
nashRet = retW + gain / 2;
nashSup = supW + gain / 2;
nashShare = nashRet / profitI;
bNash = p - (p - v) * nashShare;
wNash = p - (p - bNash) * cr;
shareMin = retW / profitI;
shareMax = 1 - supW / profitI;
bAtMin = p - (p - v) * shareMin;
wAtMin = p - (p - bAtMin) * cr;
supAtMin = (wAtMin - c) * qI - (bAtMin - v) * eLeftI;
retAtMax = shareMax * profitI;

fprintf('%.10g\n', gain);
fprintf('%.10g\n', nashRet);
fprintf('%.10g\n', nashSup);
fprintf('%.10g\n', 100 * nashShare);
fprintf('%.10g\n', bNash);
fprintf('%.10g\n', wNash);
fprintf('%.10g\n', nashShare);
fprintf('%.10g\n', nashSup);
fprintf('%.10g\n', 100 * shareMin);
fprintf('%.10g\n', 100 * shareMax);
fprintf('%.10g\n', bAtMin);
fprintf('%.10g\n', wAtMin);
fprintf('%.10g\n', supAtMin);
fprintf('%.10g\n', retAtMax);

% Risk table.  Profit streams as alpha * D +
% beta for D below the order quantity and gamma
% at or above it.
bEq = 55;
wEq = p - (p - bEq) * cr;
alphaVec = [p - v, p - v, 0, p - bEq, bEq - v, ...
    0.5 * (p - v), 0.5 * (p - v), p - bNash, ...
    bNash - v];
betaVec = [(v - c) * qI, (v - wStar) * qW, ...
    (wStar - c) * qW, (bEq - wEq) * qI, ...
    ((wEq - c) - (bEq - v)) * qI, ...
    0.5 * (v - c) * qI, 0.5 * (v - c) * qI, ...
    (bNash - wNash) * qI, ...
    ((wNash - c) - (bNash - v)) * qI];
gammaVec = [(p - c) * qI, (p - wStar) * qW, ...
    (wStar - c) * qW, (p - wEq) * qI, ...
    (wEq - c) * qI, 0.5 * (p - c) * qI, ...
    0.5 * (p - c) * qI, (p - wNash) * qI, ...
    (wNash - c) * qI];
qVec = [qI, qW, qW, qI, qI, qI, qI, qI, qI];
stdVec = zeros(1, 9);
plossVec = zeros(1, 9);
for i = 1:9
    [mn, sd, pl] = profitMoments(alphaVec(i), ...
        betaVec(i), gammaVec(i), qVec(i), L, H);
    stdVec(i) = sd;
    plossVec(i) = pl;
    fprintf('%.10g\n', mn);
    fprintf('%.10g\n', sd);
    fprintf('%.10g\n', sd / mn);
    fprintf('%.10g\n', pl);
end

% Demand half-width sensitivity: uniform on
% [100 - a, 100 + a].
aGrid = [50 70 85 100];
for i = 1:4
    a = aGrid(i);
    l2 = 100 - a;
    h2 = 100 + a;
    q2 = l2 + (h2 - l2) * cr;
    eLeft2 = expLeft(q2, l2, h2);
    profit2 = p * (q2 - eLeft2) + v * eLeft2 ...
        - c * q2;
    b2 = (h2 - l2) / (p - v);
    a2 = l2 + b2 * p;
    w2 = (a2 / b2 + c) / 2;
    qW2 = a2 - b2 * w2;
    eLeftW2 = expLeft(qW2, l2, h2);
    total2 = p * (qW2 - eLeftW2) + v * eLeftW2 ...
        - c * qW2;
    fprintf('%.10g\n', a);
    fprintf('%.10g\n', q2);
    fprintf('%.10g\n', profit2);
    fprintf('%.10g\n', w2);
    fprintf('%.10g\n', qW2);
    fprintf('%.10g\n', 100 * total2 / profit2);
end

% Cost sensitivity on the base demand range.
cGrid = [10 20 30 40 50];
for i = 1:5
    c2 = cGrid(i);
    cr2 = (p - c2) / (p - v);
    q2 = L + (H - L) * cr2;
    eLeft2 = expLeft(q2, L, H);
    profit2 = p * (q2 - eLeft2) + v * eLeft2 ...
        - c2 * q2;
    b2 = (H - L) / (p - v);
    a2 = L + b2 * p;
    w2 = (a2 / b2 + c2) / 2;
    qW2 = a2 - b2 * w2;
    eLeftW2 = expLeft(qW2, L, H);
    total2 = p * (qW2 - eLeftW2) + v * eLeftW2 ...
        - c2 * qW2;
    fprintf('%.10g\n', c2);
    fprintf('%.10g\n', cr2);
    fprintf('%.10g\n', q2);
    fprintf('%.10g\n', profit2);
    fprintf('%.10g\n', w2);
    fprintf('%.10g\n', 100 * total2 / profit2);
end

% Salvage sensitivity on the base demand range.
vGrid = [0 10 20];
for i = 1:3
    v2 = vGrid(i);
    cr2 = (p - c) / (p - v2);
    q2 = L + (H - L) * cr2;
    eLeft2 = expLeft(q2, L, H);
    profit2 = p * (q2 - eLeft2) + v2 * eLeft2 ...
        - c * q2;
    b2 = (H - L) / (p - v2);
    a2 = L + b2 * p;
    w2 = (a2 / b2 + c) / 2;
    qW2 = a2 - b2 * w2;
    eLeftW2 = expLeft(qW2, L, H);
    total2 = p * (qW2 - eLeftW2) + v2 * eLeftW2 ...
        - c * qW2;
    fprintf('%.10g\n', v2);
    fprintf('%.10g\n', cr2);
    fprintf('%.10g\n', q2);
    fprintf('%.10g\n', profit2);
    fprintf('%.10g\n', 100 * total2 / profit2);
end

% Residuals and structural flags.
gridBest = 1;
for i = 2:7
    if gridSup(i) > gridSup(gridBest)
        gridBest = i;
    end
end
fprintf('%.10g\n', maxQDev);
fprintf('%.10g\n', maxBuySumDev);
fprintf('%.10g\n', maxRevSumDev);
fprintf('%.10g\n', abs(100 * totalW / profitI - 75));
fprintf('%.10g\n', wGrid(gridBest) == 65);
fprintf('%.10g\n', abs(nashRet + nashSup - profitI));
fprintf('%.10g\n', shareMin < shareMax);
fprintf('%.10g\n', abs(stdVec(4) - stdVec(1) / 2));
fprintf('%.10g\n', abs(stdVec(6) - stdVec(4)));
fprintf('%.10g\n', abs(plossVec(1) - plossVec(4)));

function e = expLeft(q, l, h)
    % Expected leftover E[(q - D)+] for D uniform
    % on [l, h], q inside the range.
    e = (q - l) ^ 2 / (2 * (h - l));
end

function e = expShort(q, l, h)
    % Expected shortage E[(D - q)+] for D uniform
    % on [l, h], q inside the range.
    e = (h - q) ^ 2 / (2 * (h - l));
end

function q = retailerQ(p, w, salvage, l, h)
    % Retailer best response at wholesale price w
    % when an unsold unit is worth salvage to the
    % retailer (v under wholesale-only, b under
    % buyback): critical fractile (p - w) /
    % (p - salvage).
    q = l + (h - l) * (p - w) / (p - salvage);
end

function [mn, sd, pl] = profitMoments(alpha, ...
        beta, gamma, q, l, h)
    % Mean, standard deviation and loss
    % probability of a profit stream equal to
    % alpha * D + beta for D below q and gamma
    % for D at or above q, D uniform on [l, h].
    width = h - l;
    mn = (alpha * (q ^ 2 - l ^ 2) / 2 ...
        + beta * (q - l) + gamma * (h - q)) / width;
    e2 = (alpha ^ 2 * (q ^ 3 - l ^ 3) / 3 ...
        + alpha * beta * (q ^ 2 - l ^ 2) ...
        + beta ^ 2 * (q - l) ...
        + gamma ^ 2 * (h - q)) / width;
    var = e2 - mn ^ 2;
    if var < 0
        var = 0;
    end
    sd = sqrt(var);
    neg = 0;
    if alpha > 0
        root = -beta / alpha;
        if root > q
            neg = q - l;
        elseif root > l
            neg = root - l;
        end
    elseif alpha < 0
        root = -beta / alpha;
        if root < l
            neg = q - l;
        elseif root < q
            neg = q - root;
        end
    elseif beta < 0
        neg = q - l;
    end
    if gamma < 0
        neg = neg + (h - q);
    end
    pl = neg / width;
end
