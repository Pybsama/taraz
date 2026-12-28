% Learning curve estimation, forecasting and pricing:
% how fast is this assembly cell actually learning,
% what will the next batch cost, and when does a unit
% first cover its price?
%
% Scenario (all numbers are stated assumptions of the
% exercise, not measurements of a real plant).  Unit
% assembly times (minutes) were recorded at cumulative
% quantities
%     n = [1 2 3 4 6 8 12 16 24 32 48 64],
%     t = [120.00 99.96 95.53 85.83 80.41 71.48 ...
%          67.68 62.01 58.10 52.18 48.42 44.81].
% Labour costs 60 per hour (1 per minute), material is
% 40 per unit, and the selling price is 85 per unit.
% Management asks for a quote on the next batch, units
% 65..256, and for the cumulative quantity at which the
% unit time reaches 25 minutes.
%
% Model.  The Crawford unit model T(n) = T1 * n^b, with
% b < 0, says the time for the n-th unit itself falls
% as a power of cumulative output.  Doubling cumulative
% output multiplies unit time by 2^b, the learning
% rate L = 2^b: L = 0.85 is the classic "85% curve",
% each doubling takes 15% off the unit time.  Taking
% logs, log t = log T1 + b log n, so (log T1, b) is a
% straight-line fit, done here by the textbook normal
% equations from raw sums (means, Sxx, Sxy) -- the
% witness refits by numpy least squares (lstsq, a QR
% route) and by brute-force scans wherever a closed
% form is used below.  R^2 and the residual standard
% deviation in log space, with standard errors of the
% slope and intercept, say how much the fit may be
% trusted; the largest log residual and the two
% orthogonality sums sum(resid) and sum(x.*resid),
% both zero for a least-squares line, are printed last.
%
% Forecasts.  For N in {100, 256, 500, 1000} the script
% prints the unit time T(N), the exact cumulative time
% sum_{k=1..N} T1*k^b by direct summation, its average
% per unit, and the Euler-Maclaurin integral estimate
%     T1*(N^(b+1)-1)/(b+1) + (T(1)+T(N))/2
% with its relative error against the exact sum, so the
% price of replacing the sum by an integral is a
% number, not a hope.  The doubling table checks
% T(2n)/T(n) = L at n = 1..128.
%
% Wright versus Crawford.  The Wright cumulative-
% average model Y(n) = T1*n^b says the AVERAGE time of
% the first n units is T1*n^b, so its total is
% T1*n^(b+1) and its implied unit time near n is the
% derivative (b+1)*T1*n^b.  Feeding the same (T1, b)
% into both models and printing both totals at the
% forecast quantities prices the classic confusion
% between the two curves: they are different models,
% and mixing them misstates the total by the printed
% ratio.
%
% Economics.  The batch 65..256 is summed exactly:
% batch time, average unit time, average labour and
% total unit cost, margin per unit at price 85, batch
% revenue and batch profit.  Marginal unit cost
% material + wage*T(n)/60 is printed at n = 64, 65 and
% 256.  Break-even is the first n with marginal cost
% at or below price, i.e. T(n) <= (85-40)*60/60 = 45
% minutes: the continuous root n* = (45/T1)^(1/b), its
% ceiling, and the unit times and costs either side of
% it certify the integer answer (the witness also
% finds it by scanning n = 1, 2, ...).  Likewise the
% 25-minute target: continuous root, ceiling, unit
% times either side, and the learning rate that would
% be required to hit 25 minutes already at n = 500.
%
% Sensitivity and plateau.  Totals to N = 1000 are
% recomputed exactly for learning rates
% 0.70..0.95 in steps of 0.05 at the same T1, each
% against the fitted total, because a five-point error
% in L is the usual way a learning-curve quote dies.
% Finally a plateau (floor) variant
% T(n) = Tinf + (T1-Tinf)*n^b with Tinf = 18 minutes
% -- learning cannot push a unit below its irreducible
% handling time -- is compared with the pure power law
% at the forecast quantities, unit time and exact
% total both.
%
% Printed values, in order (277 numbers): observation
% count; wage per hour; material per unit; price;
% target time; plateau Tinf.  Then per observation:
% n; t; log n; log t; fitted t; log residual; residual
% percent 100*(t/fitted - 1).  Then intercept a; slope
% b; T1; learning rate L; R^2; residual sd; SE(b);
% SE(a).  Then per doubling n in {1,...,128}: n; T(n);
% T(2n); ratio.  Then per forecast N: N; T(N); exact
% total; average; integral estimate; its relative
% error percent.  Then per forecast N (Wright): N;
% cumulative average; Wright total; Crawford total;
% ratio Wright/Crawford; implied Wright unit time.
% Then batch: first unit; last unit; count; batch
% time; average unit time; average labour cost;
% average total cost; margin per unit; batch revenue;
% batch profit.  Then per marginal n in {64,65,256}:
% n; T(n); unit cost; margin.  Then break-even:
% threshold time; continuous n*; ceiling; T(ceil-1);
% cost(ceil-1); T(ceil); cost(ceil).  Then target:
% continuous n*; ceiling; T(ceil-1); T(ceil); required
% b at 500; required L at 500.  Then per sensitivity
% rate: L; b; T(1000); exact total to 1000; average;
% total ratio against fitted.  Then plateau Tinf
% again, and per forecast N: N; plateau unit time;
% Crawford unit time; difference percent; plateau
% exact total; Crawford exact total.  Finally largest
% absolute log residual; sum of residuals; sum of
% x.*residuals.  One number per line, %.10g.

nObs = [1 2 3 4 6 8 12 16 24 32 48 64];
tObs = [120.00 99.96 95.53 85.83 80.41 71.48 67.68 62.01 58.10 52.18 48.42 44.81];
nCount = 12;
wage = 60;
material = 40;
price = 85;
targetTime = 25;
tInf = 18;

fprintf('%.10g\n', nCount);
fprintf('%.10g\n', wage);
fprintf('%.10g\n', material);
fprintf('%.10g\n', price);
fprintf('%.10g\n', targetTime);
fprintf('%.10g\n', tInf);

% Log-log least squares by normal equations from raw sums.
x = log(nObs);
y = log(tObs);
xMean = sum(x) / nCount;
yMean = sum(y) / nCount;
sxx = 0;
sxy = 0;
syy = 0;
for i = 1:nCount
    sxx = sxx + (x(i) - xMean) ^ 2;
    sxy = sxy + (x(i) - xMean) * (y(i) - yMean);
    syy = syy + (y(i) - yMean) ^ 2;
end
b = sxy / sxx;
a = yMean - b * xMean;
T1 = exp(a);
learnRate = 2 ^ b;

sse = 0;
maxResid = 0;
sumResid = 0;
sumXResid = 0;
for i = 1:nCount
    fitted = exp(a + b * x(i));
    resid = y(i) - (a + b * x(i));
    sse = sse + resid ^ 2;
    if abs(resid) > maxResid
        maxResid = abs(resid);
    end
    sumResid = sumResid + resid;
    sumXResid = sumXResid + x(i) * resid;
    fprintf('%.10g\n', nObs(i));
    fprintf('%.10g\n', tObs(i));
    fprintf('%.10g\n', x(i));
    fprintf('%.10g\n', y(i));
    fprintf('%.10g\n', fitted);
    fprintf('%.10g\n', resid);
    fprintf('%.10g\n', 100 * (tObs(i) / fitted - 1));
end
rSquared = 1 - sse / syy;
residSd = sqrt(sse / (nCount - 2));
seB = residSd / sqrt(sxx);
seA = residSd * sqrt(1 / nCount + xMean ^ 2 / sxx);
fprintf('%.10g\n', a);
fprintf('%.10g\n', b);
fprintf('%.10g\n', T1);
fprintf('%.10g\n', learnRate);
fprintf('%.10g\n', rSquared);
fprintf('%.10g\n', residSd);
fprintf('%.10g\n', seB);
fprintf('%.10g\n', seA);

% Doubling table: T(2n)/T(n) must equal L throughout.
nDouble = [1 2 4 8 16 32 64 128];
for i = 1:length(nDouble)
    nd = nDouble(i);
    tHere = T1 * nd ^ b;
    tNext = T1 * (2 * nd) ^ b;
    fprintf('%.10g\n', nd);
    fprintf('%.10g\n', tHere);
    fprintf('%.10g\n', tNext);
    fprintf('%.10g\n', tNext / tHere);
end

% Forecasts: exact sums against the integral estimate.
nForecast = [100 256 500 1000];
totals = zeros(1, 4);
for fi = 1:length(nForecast)
    N = nForecast(fi);
    total = 0;
    for k = 1:N
        total = total + T1 * k ^ b;
    end
    totals(fi) = total;
    unitHere = T1 * N ^ b;
    integralEst = T1 * (N ^ (b + 1) - 1) / (b + 1) ...
        + (T1 + unitHere) / 2;
    fprintf('%.10g\n', N);
    fprintf('%.10g\n', unitHere);
    fprintf('%.10g\n', total);
    fprintf('%.10g\n', total / N);
    fprintf('%.10g\n', integralEst);
    fprintf('%.10g\n', 100 * (integralEst - total) / total);
end

% Wright cumulative-average against Crawford unit model,
% same (T1, b): the cost of confusing the two curves.
for fi = 1:length(nForecast)
    N = nForecast(fi);
    cumAvg = T1 * N ^ b;
    wrightTotal = T1 * N ^ (b + 1);
    fprintf('%.10g\n', N);
    fprintf('%.10g\n', cumAvg);
    fprintf('%.10g\n', wrightTotal);
    fprintf('%.10g\n', totals(fi));
    fprintf('%.10g\n', wrightTotal / totals(fi));
    fprintf('%.10g\n', (b + 1) * cumAvg);
end

% Next batch 65..256, summed exactly, and its economics.
batchFirst = 65;
batchLast = 256;
batchCount = batchLast - batchFirst + 1;
batchTime = 0;
for k = batchFirst:batchLast
    batchTime = batchTime + T1 * k ^ b;
end
batchAvgTime = batchTime / batchCount;
batchLabour = wage * batchAvgTime / 60;
batchUnitCost = material + batchLabour;
batchMargin = price - batchUnitCost;
fprintf('%.10g\n', batchFirst);
fprintf('%.10g\n', batchLast);
fprintf('%.10g\n', batchCount);
fprintf('%.10g\n', batchTime);
fprintf('%.10g\n', batchAvgTime);
fprintf('%.10g\n', batchLabour);
fprintf('%.10g\n', batchUnitCost);
fprintf('%.10g\n', batchMargin);
fprintf('%.10g\n', price * batchCount);
fprintf('%.10g\n', batchMargin * batchCount);

% Marginal unit economics at the batch edges.
nMarginal = [64 65 256];
for i = 1:length(nMarginal)
    nm = nMarginal(i);
    unitHere = T1 * nm ^ b;
    unitCost = material + wage * unitHere / 60;
    fprintf('%.10g\n', nm);
    fprintf('%.10g\n', unitHere);
    fprintf('%.10g\n', unitCost);
    fprintf('%.10g\n', price - unitCost);
end

% Break-even: first unit whose marginal cost covers price.
threshold = (price - material) * 60 / wage;
nStarBE = (threshold / T1) ^ (1 / b);
nBE = ceil(nStarBE);
tPrevBE = T1 * (nBE - 1) ^ b;
tHereBE = T1 * nBE ^ b;
fprintf('%.10g\n', threshold);
fprintf('%.10g\n', nStarBE);
fprintf('%.10g\n', nBE);
fprintf('%.10g\n', tPrevBE);
fprintf('%.10g\n', material + wage * tPrevBE / 60);
fprintf('%.10g\n', tHereBE);
fprintf('%.10g\n', material + wage * tHereBE / 60);

% Target unit time, and the rate needed to reach it by 500.
nStarTarget = (targetTime / T1) ^ (1 / b);
nTarget = ceil(nStarTarget);
bRequired = log(targetTime / T1) / log(500);
fprintf('%.10g\n', nStarTarget);
fprintf('%.10g\n', nTarget);
fprintf('%.10g\n', T1 * (nTarget - 1) ^ b);
fprintf('%.10g\n', T1 * nTarget ^ b);
fprintf('%.10g\n', bRequired);
fprintf('%.10g\n', 2 ^ bRequired);

% Sensitivity: exact totals to 1000 across learning rates.
rates = [0.70 0.75 0.80 0.85 0.90 0.95];
for ri = 1:length(rates)
    rateHere = rates(ri);
    bHere = log(rateHere) / log(2);
    totalHere = 0;
    for k = 1:1000
        totalHere = totalHere + T1 * k ^ bHere;
    end
    fprintf('%.10g\n', rateHere);
    fprintf('%.10g\n', bHere);
    fprintf('%.10g\n', T1 * 1000 ^ bHere);
    fprintf('%.10g\n', totalHere);
    fprintf('%.10g\n', totalHere / 1000);
    fprintf('%.10g\n', totalHere / totals(4));
end

% Plateau variant: irreducible floor tInf under the curve.
fprintf('%.10g\n', tInf);
for fi = 1:length(nForecast)
    N = nForecast(fi);
    plateauTotal = 0;
    for k = 1:N
        plateauTotal = plateauTotal + tInf ...
            + (T1 - tInf) * k ^ b;
    end
    plateauUnit = tInf + (T1 - tInf) * N ^ b;
    crawfordUnit = T1 * N ^ b;
    fprintf('%.10g\n', N);
    fprintf('%.10g\n', plateauUnit);
    fprintf('%.10g\n', crawfordUnit);
    fprintf('%.10g\n', 100 * (plateauUnit / crawfordUnit - 1));
    fprintf('%.10g\n', plateauTotal);
    fprintf('%.10g\n', totals(fi));
end

fprintf('%.10g\n', maxResid);
fprintf('%.10g\n', sumResid);
fprintf('%.10g\n', sumXResid);
