% Workforce shift scheduling: minimum-cost set covering
% of hourly staffing demand over one 24-hour day.
% A service desk (support centre / ward / control room)
% must have at least demand(i) staff on duty in hour i
% (i = 1 is 00:00-01:00, ..., i = 24 is 23:00-24:00).
% Demand is thin at night, ramps up from 06:00, peaks
% late morning and again at 15:00, then falls away.
% Workers are hired in whole shifts chosen from a menu
% of candidate patterns; the same pattern may be taken
% by several workers. How many workers of each pattern
% cover every hour at minimum total cost, how far is a
% greedy rule of thumb from that optimum, how strong a
% lower bound does the LP relaxation give, and what
% does a demand surge cost?
%
% Candidate patterns. Shifts may start at even hours
% 0, 2, ..., 22. A continuous shift (kind 0) works
% 4, 6, 8 or 10 straight hours and must end by 24:00.
% A split shift (kind 1) works 4 hours, takes 2 hours
% off unpaid, then works 4 more (span 10, paid 8) and
% must also end by 24:00; split shifts are paid at
% splitDisc = 0.85 of the hourly rate, the discount
% that makes them attractive despite the broken day.
% That menu gives P = 46 patterns. The hourly wage
% depends on the start hour: night starts (22, 0, 2, 4)
% earn nightRate = 26, evening starts (16, 18, 20) earn
% eveRate = 18, all other starts dayRate = 17, and
% every shift also carries a fixed cost fixedCost = 10
% (hiring, handover, supervision), so
%   cost(j) = fixedCost + paidHours(j) * rate(j)
% with rate(j) scaled by splitDisc for split shifts.
% A(i,j) = 1 when pattern j covers hour i.
%
% Model. With x(j) = number of workers on pattern j,
%   minimise    sum_j cost(j) * x(j)
%   subject to  sum_j A(i,j) * x(j) >= demand(i)
%               for every hour i,  x(j) integer >= 0,
% a set-covering integer program, solved exactly with
% intlinprog. Coverage above demand in an hour is
% slack (overstaffing): paid hours that the shift menu
% cannot avoid, because shifts are lumpy and demand is
% not. Utilisation is demand-hours over paid hours.
%
% Two comparisons. (1) LP relaxation: x(j) >= 0 real,
% solved with linprog. Its optimum is a lower bound on
% every feasible roster; the gap between the integer
% optimum and this bound is the integrality gap, and
% the fractional entries of the LP solution are the
% patterns it would like to hire in fractions.
% (2) Greedy heuristic: while some hour is still short,
% add one worker on the pattern with the smallest
% cost per newly covered demand-hour,
%   cost(j) / sum_i min(A(i,j), remaining(i)),
% ties broken by the lowest pattern index. Greedy is
% what a planner with a spreadsheet does; its gap over
% the optimum prices that habit.
%
% What-if. A demand surge multiplies every hour by
% surgeFactor = 1.3, rounded up (ceil), and the whole
% analysis -- integer optimum, LP bound, greedy -- is
% re-solved on the surged demand. The cost increase
% against the 30% demand increase shows whether the
% roster scales linearly or better/worse than demand.
%
% Printed values, in order: H; P; fixedCost; dayRate;
% eveRate; nightRate; splitDisc; surgeFactor; demand
% (24); per pattern startHour, paidHours, kind, cost
% (46 x 4); peak demand; peak hour (1-based); total
% demand-hours. Base optimum: xOpt (46); coverage (24);
% slack (24); optCost; exitflag; workers; paid hours;
% overstaff hours; utilisation; cost per demand-hour.
% LP relaxation: xLP (46); lpBound; sum xLP; fractional
% entries in xLP; integrality gap; integrality gap %.
% Greedy: xGreedy (46); greedyCost; greedy workers;
% greedy slack hours; greedy gap; greedy gap %.
% Surge: demandSurge (24); xSurge (46); surgeCost;
% surge exitflag; surge workers; surge paid hours;
% surge utilisation; surge LP bound; surge greedy
% cost; surge greedy gap %; cost increase; cost
% increase %; workers increase.
H = 24;
fixedCost = 10;
dayRate = 17;
eveRate = 18;
nightRate = 26;
splitDisc = 0.85;
surgeFactor = 1.3;
demand = [1; 1; 1; 1; 1; 2; 3; 5; 6; 7; 7; 7; ...
          6; 6; 6; 7; 6; 5; 5; 4; 3; 2; 2; 1];

% Build the pattern menu: continuous shifts of 4, 6, 8,
% 10 hours and split shifts 4 + 2 off + 4, starting at
% even hours, all ending by 24:00.
A = zeros(H, 60);
startHour = zeros(60, 1);
paidHours = zeros(60, 1);
kind = zeros(60, 1);
cost = zeros(60, 1);
P = 0;
lengths = [4 6 8 10];
for s = 0:2:22
    if s == 22 || s == 0 || s == 2 || s == 4
        rate = nightRate;
    elseif s >= 16
        rate = eveRate;
    else
        rate = dayRate;
    end
    for li = 1:4
        L = lengths(li);
        if s + L <= 24
            P = P + 1;
            startHour(P) = s;
            paidHours(P) = L;
            kind(P) = 0;
            cost(P) = fixedCost + L * rate;
            for i = s + 1:s + L
                A(i, P) = 1;
            end
        end
    end
    if s + 10 <= 24
        P = P + 1;
        startHour(P) = s;
        paidHours(P) = 8;
        kind(P) = 1;
        cost(P) = fixedCost + 8 * rate * splitDisc;
        for i = s + 1:s + 4
            A(i, P) = 1;
        end
        for i = s + 7:s + 10
            A(i, P) = 1;
        end
    end
end
A = A(:, 1:P);
startHour = startHour(1:P);
paidHours = paidHours(1:P);
kind = kind(1:P);
cost = cost(1:P);

fprintf('%.10g\n', H);
fprintf('%.10g\n', P);
fprintf('%.10g\n', fixedCost);
fprintf('%.10g\n', dayRate);
fprintf('%.10g\n', eveRate);
fprintf('%.10g\n', nightRate);
fprintf('%.10g\n', splitDisc);
fprintf('%.10g\n', surgeFactor);
for i = 1:H
    fprintf('%.10g\n', demand(i));
end
for j = 1:P
    fprintf('%.10g\n', startHour(j));
    fprintf('%.10g\n', paidHours(j));
    fprintf('%.10g\n', kind(j));
    fprintf('%.10g\n', cost(j));
end
[peakDemand, peakHour] = max(demand);
demandHours = sum(demand);
fprintf('%.10g\n', peakDemand);
fprintf('%.10g\n', peakHour);
fprintf('%.10g\n', demandHours);

% Exact minimum-cost roster: set-covering IP.
[xOpt, optCost, exitflag] = intlinprog(cost, 'all', ...
    -A, -demand, [], [], zeros(P, 1), []);
coverage = A * xOpt;
slack = coverage - demand;
workers = sum(xOpt);
paidTot = paidHours' * xOpt;
for j = 1:P
    fprintf('%.10g\n', xOpt(j));
end
for i = 1:H
    fprintf('%.10g\n', coverage(i));
end
for i = 1:H
    fprintf('%.10g\n', slack(i));
end
fprintf('%.10g\n', optCost);
fprintf('%.10g\n', exitflag);
fprintf('%.10g\n', workers);
fprintf('%.10g\n', paidTot);
fprintf('%.10g\n', sum(slack));
fprintf('%.10g\n', demandHours / paidTot);
fprintf('%.10g\n', optCost / demandHours);

% LP relaxation: lower bound and integrality gap.
xLP = linprog(cost, -A, -demand, [], [], ...
              zeros(P, 1), []);
lpBound = cost' * xLP;
fracCount = 0;
for j = 1:P
    if abs(xLP(j) - round(xLP(j))) > 1e-6
        fracCount = fracCount + 1;
    end
end
for j = 1:P
    fprintf('%.10g\n', xLP(j));
end
fprintf('%.10g\n', lpBound);
fprintf('%.10g\n', sum(xLP));
fprintf('%.10g\n', fracCount);
fprintf('%.10g\n', optCost - lpBound);
fprintf('%.10g\n', 100 * (optCost - lpBound) / optCost);

% Greedy: cheapest cost per newly covered demand-hour.
rem = demand;
xGreedy = zeros(P, 1);
while max(rem) > 0
    bestRatio = Inf;
    bestJ = 1;
    for j = 1:P
        gain = 0;
        for i = 1:H
            gain = gain + min(A(i, j), rem(i));
        end
        if gain > 0
            ratio = cost(j) / gain;
            if ratio < bestRatio
                bestRatio = ratio;
                bestJ = j;
            end
        end
    end
    xGreedy(bestJ) = xGreedy(bestJ) + 1;
    for i = 1:H
        rem(i) = max(rem(i) - A(i, bestJ), 0);
    end
end
greedyCost = cost' * xGreedy;
for j = 1:P
    fprintf('%.10g\n', xGreedy(j));
end
fprintf('%.10g\n', greedyCost);
fprintf('%.10g\n', sum(xGreedy));
fprintf('%.10g\n', sum(A * xGreedy - demand));
fprintf('%.10g\n', greedyCost - optCost);
fprintf('%.10g\n', 100 * (greedyCost - optCost) / optCost);

% What-if: demand surge, everything re-solved.
demandSurge = ceil(surgeFactor * demand);
[xSurge, surgeCost, surgeFlag] = intlinprog(cost, ...
    'all', -A, -demandSurge, [], [], zeros(P, 1), []);
xLPsurge = linprog(cost, -A, -demandSurge, [], [], ...
                   zeros(P, 1), []);
lpBoundSurge = cost' * xLPsurge;
rem = demandSurge;
xGreedySurge = zeros(P, 1);
while max(rem) > 0
    bestRatio = Inf;
    bestJ = 1;
    for j = 1:P
        gain = 0;
        for i = 1:H
            gain = gain + min(A(i, j), rem(i));
        end
        if gain > 0
            ratio = cost(j) / gain;
            if ratio < bestRatio
                bestRatio = ratio;
                bestJ = j;
            end
        end
    end
    xGreedySurge(bestJ) = xGreedySurge(bestJ) + 1;
    for i = 1:H
        rem(i) = max(rem(i) - A(i, bestJ), 0);
    end
end
greedyCostSurge = cost' * xGreedySurge;
surgeWorkers = sum(xSurge);
surgePaid = paidHours' * xSurge;
for i = 1:H
    fprintf('%.10g\n', demandSurge(i));
end
for j = 1:P
    fprintf('%.10g\n', xSurge(j));
end
fprintf('%.10g\n', surgeCost);
fprintf('%.10g\n', surgeFlag);
fprintf('%.10g\n', surgeWorkers);
fprintf('%.10g\n', surgePaid);
fprintf('%.10g\n', sum(demandSurge) / surgePaid);
fprintf('%.10g\n', lpBoundSurge);
fprintf('%.10g\n', greedyCostSurge);
fprintf('%.10g\n', ...
        100 * (greedyCostSurge - surgeCost) / surgeCost);
fprintf('%.10g\n', surgeCost - optCost);
fprintf('%.10g\n', 100 * (surgeCost - optCost) / optCost);
fprintf('%.10g\n', surgeWorkers - workers);
