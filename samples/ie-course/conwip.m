% CONWIP (constant work in process) pull control
% of a five-station production line: a fixed cap
% of w jobs is allowed inside the line and a new
% job is released only when a finished job leaves,
% so work in process is held constant and
% throughput is whatever the line sustains at that
% cap.  After Spearman, Woodruff and Hopp,
% "CONWIP: a pull alternative to kanban" (1990),
% for the control policy, and Hopp and Spearman,
% Factory Physics (2008), chapters 7-10, for the
% best-case, practical-worst-case and worst-case
% bounds, the critical WIP and Little's law.
%
% Model.  Station i has effective process time
% te(i) hours per job (mean, including outages and
% setups spread per job) and one server.  The raw
% process time is T0 = sum te(i), the bottleneck
% rate is rb = 1 / max te(i) (station 4), and the
% critical WIP is W0 = rb * T0: the smallest WIP
% at which a variability-free line reaches the
% bottleneck rate.  Service times are exponential,
% so the capped line is a closed queueing network
% with w circulating jobs and its exact mean
% throughput TH(w) and cycle time CT(w) come from
% mean value analysis (MVA): with Q(i, w - 1) the
% mean number at station i under cap w - 1, the
% residence time is R(i, w) = te(i) (1 + Q(i,
% w - 1)), TH(w) = w / sum R(i, w), CT(w) =
% sum R(i, w) (Little's law, w = TH * CT) and
% Q(i, w) = TH(w) R(i, w).  The Hopp-Spearman
% bounds at cap w are
%   best case:      TH = min(w / T0, rb),
%                   CT = max(T0, w / rb);
%   practical worst case (PWC):
%                   TH = w rb / (W0 + w - 1),
%                   CT = (W0 + w - 1) / rb;
%   worst case:     TH = 1 / T0, CT = w T0.
% The exponential line must sit between the PWC
% and best-case curves, touching both at w = 1.
% Parameters are synthetic teaching values.
%
% Decisions.  Demand is 0.70 jobs per hour, below
% rb.  Holding WIP costs holdCost per job per
% hour and every job per hour of throughput below
% demand is penalised at penalty per job, so the
% hourly cost of cap w is holdCost * w + penalty *
% max(0, demand - TH(w)), minimised over the
% integer caps 1..20.  The smallest cap meeting
% demand is reported beside the cost optimum.
% Station detail (mean number Q, residence R,
% utilisation TH * te) is printed at the rounded
% critical WIP, at the optimum and at the
% demand-meeting cap.  Push comparison: the same
% line run open, jobs released at rate lambda
% regardless of WIP, each station an M/M/1 queue
% with utilisation rho(i) = lambda te(i), cycle
% time te(i) / (1 - rho(i)) and WIP lambda times
% cycle time (Little), swept over lambda up to
% near the bottleneck rate, where WIP explodes
% while CONWIP's cap cannot.  Sensitivity: the
% cost optimum under six (holdCost, penalty)
% pairs; a balanced line (every te = 0.9, same
% T0), whose exponential throughput equals its
% own PWC curve exactly; and a bottleneck
% improvement (te(4) from 1.2 to 1.0).
%
% Printed values, in order (474 numbers):
% te (5); service rates 1 ./ te (5); demand;
% holdCost; penalty; T0; rb; bottleneck index;
% bottleneck te; W0; ceil(W0); demand / rb;
% rb - demand; utilisation at demand per station
% (5); curve rows w = 1..20, each w, TH(w),
% CT(w), TH best, CT best, TH PWC, CT PWC, TH
% worst, CT worst, TH / rb, marginal TH gain
% TH(w) - TH(w - 1), hourly cost, shortfall
% max(0, demand - TH(w)) (20 x 13); station
% detail at w = 4, 6, 8, each w, TH, CT, Q (5),
% R (5), utilisation (5) (3 x 18); optimum
% summary: wStar, TH, CT, cost, holding part,
% penalty part, shortfall, demand-meeting cap,
% its TH, CT, cost, cost minus optimum cost,
% wStar / W0, TH(wStar) / demand; push rows for
% lambda in [0.5 0.6 0.7 0.75 0.8], each lambda,
% CT, WIP, bottleneck utilisation, hourly cost
% (5 x 5); push station detail at lambda = 0.7:
% rho (5), station CT (5), station WIP (5);
% push against CONWIP at demand: WIP difference
% (push minus cap 8), CT difference, WIP ratio,
% CT ratio, cost difference, TH(8) - demand;
% sensitivity rows for (holdCost, penalty) in
% (1,50) (2,50) (4,50) (2,20) (2,100) (0.5,50),
% each holdCost, penalty, wStar, cost, TH (6 x 5);
% balanced line: T0, rb, W0, then TH and CT at
% w = 1..12 (3 + 12 x 2); improved bottleneck:
% T0, rb, W0, TH(6), CT(6), TH(8), CT(8), wStar
% under base costs, its cost; residuals: largest
% |w - TH CT| on the curve, |sum Q - w| at the
% optimum, bounds flag (PWC <= TH <= best at
% every cap), monotone TH flag, decreasing
% marginal-gain flag, optimum-neighbour flag,
% push Little residual at lambda = 0.7, largest
% |balanced TH - balanced PWC TH|.
% One number per line, %.10g.

te = [0.8 1.0 0.6 1.2 0.9];
demand = 0.7;
holdCost = 2;
penalty = 50;
wMax = 20;

for i = 1:5
    fprintf('%.10g\n', te(i));
end
for i = 1:5
    fprintf('%.10g\n', 1 / te(i));
end
fprintf('%.10g\n', demand);
fprintf('%.10g\n', holdCost);
fprintf('%.10g\n', penalty);

T0 = 0;
teB = 0;
idxB = 1;
for i = 1:5
    T0 = T0 + te(i);
    if te(i) > teB
        teB = te(i);
        idxB = i;
    end
end
rb = 1 / teB;
W0 = rb * T0;
fprintf('%.10g\n', T0);
fprintf('%.10g\n', rb);
fprintf('%.10g\n', idxB);
fprintf('%.10g\n', teB);
fprintf('%.10g\n', W0);
fprintf('%.10g\n', ceil(W0));
fprintf('%.10g\n', demand / rb);
fprintf('%.10g\n', rb - demand);
for i = 1:5
    fprintf('%.10g\n', demand * te(i));
end

% Throughput / cycle-time curve and the bounds.
curve = mvaCurve(te, wMax);
costs = zeros(1, wMax);
for w = 1:wMax
    th = curve(w, 1);
    ct = curve(w, 2);
    thBest = min(w / T0, rb);
    ctBest = max(T0, w / rb);
    thPwc = w * rb / (W0 + w - 1);
    ctPwc = (W0 + w - 1) / rb;
    if w == 1
        gain = th;
    else
        gain = th - curve(w - 1, 1);
    end
    short = max(0, demand - th);
    costs(w) = holdCost * w + penalty * short;
    fprintf('%.10g\n', w);
    fprintf('%.10g\n', th);
    fprintf('%.10g\n', ct);
    fprintf('%.10g\n', thBest);
    fprintf('%.10g\n', ctBest);
    fprintf('%.10g\n', thPwc);
    fprintf('%.10g\n', ctPwc);
    fprintf('%.10g\n', 1 / T0);
    fprintf('%.10g\n', w * T0);
    fprintf('%.10g\n', th / rb);
    fprintf('%.10g\n', gain);
    fprintf('%.10g\n', costs(w));
    fprintf('%.10g\n', short);
end

% Cost optimum and demand-meeting cap.
wStar = 1;
for w = 2:wMax
    if costs(w) < costs(wStar)
        wStar = w;
    end
end
wDemand = wMax;
for w = 1:wMax
    if curve(w, 1) >= demand && w < wDemand
        wDemand = w;
    end
end

% Station detail at three caps.
detailCaps = [4 6 8];
for r = 1:3
    w = detailCaps(r);
    det = stationDetail(te, w);
    fprintf('%.10g\n', w);
    fprintf('%.10g\n', curve(w, 1));
    fprintf('%.10g\n', curve(w, 2));
    for i = 1:5
        fprintf('%.10g\n', det(1, i));
    end
    for i = 1:5
        fprintf('%.10g\n', det(2, i));
    end
    for i = 1:5
        fprintf('%.10g\n', curve(w, 1) * te(i));
    end
end

% Optimum summary.
thStar = curve(wStar, 1);
shortStar = max(0, demand - thStar);
fprintf('%.10g\n', wStar);
fprintf('%.10g\n', thStar);
fprintf('%.10g\n', curve(wStar, 2));
fprintf('%.10g\n', costs(wStar));
fprintf('%.10g\n', holdCost * wStar);
fprintf('%.10g\n', penalty * shortStar);
fprintf('%.10g\n', shortStar);
fprintf('%.10g\n', wDemand);
fprintf('%.10g\n', curve(wDemand, 1));
fprintf('%.10g\n', curve(wDemand, 2));
fprintf('%.10g\n', costs(wDemand));
fprintf('%.10g\n', costs(wDemand) - costs(wStar));
fprintf('%.10g\n', wStar / W0);
fprintf('%.10g\n', thStar / demand);

% Push (open line) sweep.
lams = [0.5 0.6 0.7 0.75 0.8];
pushCt = zeros(1, 5);
pushWip = zeros(1, 5);
pushCost = zeros(1, 5);
for r = 1:5
    lam = lams(r);
    ct = 0;
    for i = 1:5
        ct = ct + te(i) / (1 - lam * te(i));
    end
    pushCt(r) = ct;
    pushWip(r) = lam * ct;
    pushCost(r) = holdCost * pushWip(r) ...
        + penalty * max(0, demand - lam);
    fprintf('%.10g\n', lam);
    fprintf('%.10g\n', ct);
    fprintf('%.10g\n', pushWip(r));
    fprintf('%.10g\n', lam * teB);
    fprintf('%.10g\n', pushCost(r));
end
lam = 0.7;
for i = 1:5
    fprintf('%.10g\n', lam * te(i));
end
for i = 1:5
    fprintf('%.10g\n', te(i) / (1 - lam * te(i)));
end
for i = 1:5
    fprintf('%.10g\n', lam * te(i) / (1 - lam * te(i)));
end

% Push against CONWIP at the demand rate: push
% releases at 0.7, CONWIP cap 8 sustains just
% above 0.7 with WIP fixed at 8.
fprintf('%.10g\n', pushWip(3) - wDemand);
fprintf('%.10g\n', pushCt(3) - curve(wDemand, 2));
fprintf('%.10g\n', pushWip(3) / wDemand);
fprintf('%.10g\n', pushCt(3) / curve(wDemand, 2));
fprintf('%.10g\n', pushCost(3) - costs(wDemand));
fprintf('%.10g\n', curve(wDemand, 1) - demand);

% Cost-parameter sensitivity.
sensH = [1 2 4 2 2 0.5];
sensP = [50 50 50 20 100 50];
for r = 1:6
    bestW = 1;
    bestC = sensH(r) + sensP(r) ...
        * max(0, demand - curve(1, 1));
    for w = 2:wMax
        c = sensH(r) * w + sensP(r) ...
            * max(0, demand - curve(w, 1));
        if c < bestC
            bestC = c;
            bestW = w;
        end
    end
    fprintf('%.10g\n', sensH(r));
    fprintf('%.10g\n', sensP(r));
    fprintf('%.10g\n', bestW);
    fprintf('%.10g\n', bestC);
    fprintf('%.10g\n', curve(bestW, 1));
end

% Balanced line, same raw process time.
teBal = [0.9 0.9 0.9 0.9 0.9];
curveBal = mvaCurve(teBal, 12);
fprintf('%.10g\n', 4.5);
fprintf('%.10g\n', 1 / 0.9);
fprintf('%.10g\n', 4.5 / 0.9);
for w = 1:12
    fprintf('%.10g\n', curveBal(w, 1));
    fprintf('%.10g\n', curveBal(w, 2));
end

% Bottleneck improvement: te(4) 1.2 -> 1.0.
teImp = te;
teImp(4) = 1.0;
curveImp = mvaCurve(teImp, wMax);
t0Imp = 0;
teBImp = 0;
for i = 1:5
    t0Imp = t0Imp + teImp(i);
    if teImp(i) > teBImp
        teBImp = teImp(i);
    end
end
rbImp = 1 / teBImp;
bestW = 1;
bestC = holdCost + penalty ...
    * max(0, demand - curveImp(1, 1));
for w = 2:wMax
    c = holdCost * w + penalty ...
        * max(0, demand - curveImp(w, 1));
    if c < bestC
        bestC = c;
        bestW = w;
    end
end
fprintf('%.10g\n', t0Imp);
fprintf('%.10g\n', rbImp);
fprintf('%.10g\n', rbImp * t0Imp);
fprintf('%.10g\n', curveImp(6, 1));
fprintf('%.10g\n', curveImp(6, 2));
fprintf('%.10g\n', curveImp(8, 1));
fprintf('%.10g\n', curveImp(8, 2));
fprintf('%.10g\n', bestW);
fprintf('%.10g\n', bestC);

% Residuals and structural flags.
maxLittle = 0;
boundsFlag = 1;
monoFlag = 1;
gainFlag = 1;
prevGain = curve(1, 1);
for w = 1:wMax
    th = curve(w, 1);
    res = abs(w - th * curve(w, 2));
    if res > maxLittle
        maxLittle = res;
    end
    if th < w * rb / (W0 + w - 1) - 0.000000001 ...
            || th > min(w / T0, rb) + 0.000000001
        boundsFlag = 0;
    end
    if w > 1
        if th <= curve(w - 1, 1)
            monoFlag = 0;
        end
        gain = th - curve(w - 1, 1);
        if gain >= prevGain
            gainFlag = 0;
        end
        prevGain = gain;
    end
end
detStar = stationDetail(te, wStar);
sumQ = 0;
for i = 1:5
    sumQ = sumQ + detStar(1, i);
end
fprintf('%.10g\n', maxLittle);
fprintf('%.10g\n', abs(sumQ - wStar));
fprintf('%.10g\n', boundsFlag);
fprintf('%.10g\n', monoFlag);
fprintf('%.10g\n', gainFlag);
fprintf('%.10g\n', costs(wStar - 1) > costs(wStar) ...
    && costs(wStar + 1) > costs(wStar));
fprintf('%.10g\n', abs(pushWip(3) - 0.7 * pushCt(3)));
maxBal = 0;
for w = 1:12
    pwcBal = w * (1 / 0.9) / (5 + w - 1);
    d = abs(curveBal(w, 1) - pwcBal);
    if d > maxBal
        maxBal = d;
    end
end
fprintf('%.10g\n', maxBal);

function curve = mvaCurve(te, wMax)
    % Exact mean value analysis of the closed
    % network: curve(w, 1) = TH(w), curve(w, 2)
    % = CT(w) for caps w = 1..wMax.
    curve = zeros(wMax, 2);
    q = zeros(1, 5);
    for w = 1:wMax
        ct = 0;
        r = zeros(1, 5);
        for i = 1:5
            r(i) = te(i) * (1 + q(i));
            ct = ct + r(i);
        end
        th = w / ct;
        curve(w, 1) = th;
        curve(w, 2) = ct;
        for i = 1:5
            q(i) = th * r(i);
        end
    end
end

function det = stationDetail(te, wCap)
    % det(1, i) = mean number at station i and
    % det(2, i) = residence time there, at cap
    % wCap, from the MVA recursion up to wCap.
    q = zeros(1, 5);
    r = zeros(1, 5);
    for w = 1:wCap
        ct = 0;
        for i = 1:5
            r(i) = te(i) * (1 + q(i));
            ct = ct + r(i);
        end
        th = w / ct;
        for i = 1:5
            q(i) = th * r(i);
        end
    end
    det = zeros(2, 5);
    for i = 1:5
        det(1, i) = q(i);
        det(2, i) = r(i);
    end
end
