% Closed queueing network by Mean Value Analysis
% (MVA): a CONWIP-style flexible cell with a fixed
% population of N pallets circulating through four
% stations -- 1 machining, 2 drilling, 3 inspection,
% each a single load-independent server, and 4 a
% delay station (pallet return / operator think time,
% infinite-server, no queueing).  How does throughput
% grow with the population N = 1..40, where is the
% bottleneck, where is the knee of the throughput
% curve, and what population maximises profit when
% each completed cycle is worth pval and each pallet
% in the cell costs h per hour to hold?
%
% Routing.  After machining a job goes to drilling
% with probability 0.8 and skips straight to
% inspection with probability 0.2; drilling always
% feeds inspection, inspection feeds the delay
% station, and the delay station returns the pallet
% to machining.  The visit ratios V (mean visits per
% cycle, V(1) = 1) solve V = V*P, computed below by
% replacing the first (dependent) equation of
% (I - P')*V = 0 with V(1) = 1.  Station i takes
% S(i) hours of service per visit, so its service
% demand per cycle is D(i) = V(i)*S(i).  The
% bottleneck is the queueing station of largest
% demand Db; no population can push throughput past
% Xmax = 1/Db.
%
% MVA recursion (exact for this product-form closed
% network).  Let L(i) be the mean number at station
% i with population N-1.  An arriving job sees the
% network with one job removed (arrival theorem),
% so the mean total residence per cycle at a
% single-server station is R(i) = D(i)*(1 + L(i)),
% while at the delay station R(4) = D(4) always.
% Cycle time Rtot = sum(R), throughput by Little's
% law X = N/Rtot, and L(i) = X*R(i) updates the
% queue lengths for the next population.  Starting
% from L = 0 at N = 0 sweeps N = 1..40 exactly.
% Bottleneck utilisation is Ub = X*Db.
%
% Bounds.  Asymptotic bound analysis brackets every
% X(N):  X(N) <= min(N/sum(D), 1/Db)  (no queueing
% at all, or a saturated bottleneck), and the
% balanced-job lower bound
% X(N) >= N/(sum(D) + (N-1)*Db)  (every queueing
% station as loaded as the bottleneck).  The two
% upper bounds cross at the knee population
% Nstar = sum(D)/Db; knee = ceil(Nstar) is the
% smallest whole population past the crossing.
%
% Decision part.  Profit rate at population N is
% pval*X(N) - h*N, maximised by enumeration over
% N = 1..40; the marginal profit of the last pallet
% added and of one pallet more are printed so the
% optimum is certified by a sign change, not just
% by the argmax.  Finally, cutting the bottleneck
% demand by the factor upFactor (a faster drilling
% machine) at the optimal population is re-run
% through the same MVA recursion and priced against
% its amortised cost cu per hour.
%
% Printed values, in order (667 numbers):
%   P row by row (16); S(1..4); isDelay(1..4);
%   pval; h; cu; upFactor; Nmax;
%   V(1..4); D(1..4); sum(D); Db; bottleneck index;
%   Xmax; Nstar; knee;
%   for N = 1..40: N; X; Rtot; R(1..4); L(1..4);
%     Ub; lower bound; upper bound; profit
%     (15 per N, 600);
%   at knee: X; Rtot; L(bottleneck); Ub; profit;
%   optimal N; X; Rtot; profit; L(bottleneck); Ub
%     at the optimum;
%   marginal profit into the optimum; marginal
%     profit of one pallet beyond it;
%   at N = 40: X; X/Xmax; Rtot; L(bottleneck);
%     profit;
%   upgrade at optimal N: new bottleneck demand;
%     X; Rtot; gross profit; net of cu; net gain
%     against the un-upgraded optimum.
P = [0 0.8 0.2 0; 0 0 1 0; 0 0 0 1; 1 0 0 0];
S = [0.12; 0.20; 0.09; 0.45];  % hours per visit
isDelay = [0; 0; 0; 1];        % station 4 is delay
pval = 80;                     % value per completed cycle
h = 12;                        % WIP holding cost /pallet/hour
cu = 30;                       % upgrade cost /hour
upFactor = 0.8;                % bottleneck demand factor
Nmax = 40;
n = 4;

for i = 1:n
    for j = 1:n
        fprintf('%.10g\n', P(i, j));
    end
end
for i = 1:n
    fprintf('%.10g\n', S(i));
end
for i = 1:n
    fprintf('%.10g\n', isDelay(i));
end
fprintf('%.10g\n', pval);
fprintf('%.10g\n', h);
fprintf('%.10g\n', cu);
fprintf('%.10g\n', upFactor);
fprintf('%.10g\n', Nmax);

% Visit ratios from V = V*P with V(1) = 1.
A = eye(n) - P';
A(1, :) = [1 0 0 0];
b = [1; 0; 0; 0];
V = A \ b;
D = V .* S;
sumD = sum(D);
% Bottleneck: largest demand among queueing stations.
Db = 0;
bottleneck = 1;
for i = 1:n
    if isDelay(i) == 0 && D(i) > Db
        Db = D(i);
        bottleneck = i;
    end
end
Xmax = 1 / Db;
Nstar = sumD / Db;
knee = ceil(Nstar);
for i = 1:n
    fprintf('%.10g\n', V(i));
end
for i = 1:n
    fprintf('%.10g\n', D(i));
end
fprintf('%.10g\n', sumD);
fprintf('%.10g\n', Db);
fprintf('%.10g\n', bottleneck);
fprintf('%.10g\n', Xmax);
fprintf('%.10g\n', Nstar);
fprintf('%.10g\n', knee);

% MVA sweep N = 1..Nmax.
Xall = zeros(Nmax, 1);
RtotAll = zeros(Nmax, 1);
Rall = zeros(Nmax, n);
Lall = zeros(Nmax, n);
UbAll = zeros(Nmax, 1);
profitAll = zeros(Nmax, 1);
L = zeros(n, 1);               % queue lengths at N-1
for N = 1:Nmax
    R = zeros(n, 1);
    for i = 1:n
        if isDelay(i) == 1
            R(i) = D(i);
        else
            R(i) = D(i) * (1 + L(i));
        end
    end
    Rtot = sum(R);
    X = N / Rtot;
    L = X * R;
    Ub = X * Db;
    Xlo = N / (sumD + (N - 1) * Db);
    Xhi = min(N / sumD, Xmax);
    profit = pval * X - h * N;
    Xall(N) = X;
    RtotAll(N) = Rtot;
    UbAll(N) = Ub;
    profitAll(N) = profit;
    for i = 1:n
        Rall(N, i) = R(i);
        Lall(N, i) = L(i);
    end
    fprintf('%.10g\n', N);
    fprintf('%.10g\n', X);
    fprintf('%.10g\n', Rtot);
    for i = 1:n
        fprintf('%.10g\n', R(i));
    end
    for i = 1:n
        fprintf('%.10g\n', L(i));
    end
    fprintf('%.10g\n', Ub);
    fprintf('%.10g\n', Xlo);
    fprintf('%.10g\n', Xhi);
    fprintf('%.10g\n', profit);
end

% Knee summary.
fprintf('%.10g\n', Xall(knee));
fprintf('%.10g\n', RtotAll(knee));
fprintf('%.10g\n', Lall(knee, bottleneck));
fprintf('%.10g\n', UbAll(knee));
fprintf('%.10g\n', profitAll(knee));

% Profit-optimal population by enumeration.
[profitOpt, Nopt] = max(profitAll);
fprintf('%.10g\n', Nopt);
fprintf('%.10g\n', Xall(Nopt));
fprintf('%.10g\n', RtotAll(Nopt));
fprintf('%.10g\n', profitOpt);
fprintf('%.10g\n', Lall(Nopt, bottleneck));
fprintf('%.10g\n', UbAll(Nopt));
fprintf('%.10g\n', profitAll(Nopt) - profitAll(Nopt - 1));
fprintf('%.10g\n', profitAll(Nopt + 1) - profitAll(Nopt));

% Saturation end of the sweep.
fprintf('%.10g\n', Xall(Nmax));
fprintf('%.10g\n', Xall(Nmax) / Xmax);
fprintf('%.10g\n', RtotAll(Nmax));
fprintf('%.10g\n', Lall(Nmax, bottleneck));
fprintf('%.10g\n', profitAll(Nmax));

% Upgrade: bottleneck demand scaled by upFactor,
% same MVA recursion re-run to the optimal N.
Dup = D;
Dup(bottleneck) = upFactor * D(bottleneck);
Lup = zeros(n, 1);
Xup = 0;
RtotUp = 0;
for N = 1:Nopt
    Rup = zeros(n, 1);
    for i = 1:n
        if isDelay(i) == 1
            Rup(i) = Dup(i);
        else
            Rup(i) = Dup(i) * (1 + Lup(i));
        end
    end
    RtotUp = sum(Rup);
    Xup = N / RtotUp;
    Lup = Xup * Rup;
end
grossUp = pval * Xup - h * Nopt;
fprintf('%.10g\n', Dup(bottleneck));
fprintf('%.10g\n', Xup);
fprintf('%.10g\n', RtotUp);
fprintf('%.10g\n', grossUp);
fprintf('%.10g\n', grossUp - cu);
fprintf('%.10g\n', grossUp - cu - profitOpt);
