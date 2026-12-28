% Facility layout as a quadratic assignment problem (QAP),
% solved by CRAFT-style steepest pairwise exchange with
% several deterministic starts.
%
% Eight departments must be assigned one-to-one to eight
% equal bays on a 2-by-4 grid (10 m column pitch, 12 m row
% pitch, rectilinear travel).  Departments, in order:
%   1 Receiving, 2 Storage, 3 Cutting, 4 Machining,
%   5 Assembly, 6 Painting, 7 Quality control, 8 Shipping.
% F(i,j) is the material flow between departments i and j
% in loaded trips per day (symmetric; each pair counted
% once).  A layout p gives the bay of each department,
% p(i) in 1..8, and its daily load-distance is
%   cost(p) = sum_{i<j} F(i,j) * D(p(i),p(j))
% in trip-metres per day, D the rectilinear bay distance.
%
% Method: CRAFT pairwise exchange.  From a start layout,
% evaluate every one of the 28 department swaps, take the
% steepest improving swap (ties: first pair in i<j order),
% and repeat until no swap improves -- a pairwise local
% optimum, which need not be global.  Nine deterministic
% starts are tried: the current (scrambled) layout, then
% the eight cyclic shifts of process order (department i
% to bay mod(i-1+k,8)+1 for k = 0..7).  A rearrangement
% lower bound is also computed: pairing the 28 flows in
% descending order with the 28 bay distances in ascending
% order bounds every layout from below, so the gap of the
% best layout to this bound is an upper bound on its true
% suboptimality (the witness certifies the true optimum
% by enumerating all 8! = 40320 layouts).
%
% Printed values, in order: n; total daily flow (trips);
% rearrangement lower bound; then per start (9 starts):
% initial cost, final CRAFT cost, number of swaps, final
% layout p(1..8); then: current-layout cost, CRAFT cost
% from the current layout, best cost over starts, index
% of the best start (1 = current, 2..9 = cyclic shifts),
% best layout p(1..8), saving of best vs current (%),
% excess of current-start CRAFT over best (%), excess of
% best over the lower bound (%), flow-weighted mean trip
% distance of the current layout (m), of the best layout
% (m), flow on minimum-distance (adjacent) bay pairs in
% the current layout, in the best layout, and that best
% adjacent flow as a percentage of total flow.
F = [ 0 40  5  0  0  0  4  0;
     40  0 35  8  0  0  0 12;
      5 35  0 30  6  0  3  0;
      0  8 30  0 28  0  5  0;
      0  0  6 28  0 22 10  6;
      0  0  0  0 22  0 20  0;
      4  0  3  5 10 20  0 38;
      0 12  0  0  6  0 38  0];
% Bay coordinates (x, y) in metres, bays 1..8.
coord = [ 0  0; 10  0; 20  0; 30  0;
          0 12; 10 12; 20 12; 30 12];
% Current layout: bay of departments 1..8.
current = [8 4 6 1 7 3 5 2];
n = 8;

% Rectilinear bay-to-bay distances.
D = zeros(n, n);
for a = 1:n
    for b = 1:n
        D(a, b) = abs(coord(a,1) - coord(b,1)) ...
                + abs(coord(a,2) - coord(b,2));
    end
end

totalFlow = 0;
for i = 1:n
    for j = i+1:n
        totalFlow = totalFlow + F(i, j);
    end
end

% Rearrangement lower bound over the 28 department pairs
% and the 28 bay pairs (bubble sorts, descending flows
% against ascending distances).
np = n * (n - 1) / 2;
flows = zeros(1, np);
dists = zeros(1, np);
t = 0;
for i = 1:n
    for j = i+1:n
        t = t + 1;
        flows(t) = F(i, j);
        dists(t) = D(i, j);
    end
end
for a = 1:np
    for b = a+1:np
        if flows(b) > flows(a)
            tmp = flows(a); flows(a) = flows(b); flows(b) = tmp;
        end
        if dists(b) < dists(a)
            tmp = dists(a); dists(a) = dists(b); dists(b) = tmp;
        end
    end
end
lowerBound = 0;
for t = 1:np
    lowerBound = lowerBound + flows(t) * dists(t);
end
minDist = dists(1);

fprintf('%.10g\n', n);
fprintf('%.10g\n', totalFlow);
fprintf('%.10g\n', lowerBound);

bestCost = inf;
bestStart = 0;
bestLayout = zeros(1, n);
currentCost = 0;
currentCraftCost = 0;
for s = 1:9
    % Start layout for this run.
    p = zeros(1, n);
    if s == 1
        for i = 1:n
            p(i) = current(i);
        end
    else
        k = s - 2;
        for i = 1:n
            p(i) = mod(i - 1 + k, n) + 1;
        end
    end
    % Cost of the start layout.
    curCost = 0;
    for i = 1:n
        for j = i+1:n
            curCost = curCost + F(i,j) * D(p(i), p(j));
        end
    end
    initCost = curCost;
    % CRAFT: steepest pairwise exchange to a local optimum.
    nSwaps = 0;
    improved = 1;
    while improved == 1
        swapCost = curCost;
        swapI = 0;
        swapJ = 0;
        for i = 1:n
            for j = i+1:n
                q = p;
                tmp = q(i); q(i) = q(j); q(j) = tmp;
                c = 0;
                for a = 1:n
                    for b = a+1:n
                        c = c + F(a,b) * D(q(a), q(b));
                    end
                end
                if c < swapCost - 1e-9
                    swapCost = c;
                    swapI = i;
                    swapJ = j;
                end
            end
        end
        if swapI == 0
            improved = 0;
        else
            tmp = p(swapI); p(swapI) = p(swapJ); p(swapJ) = tmp;
            curCost = swapCost;
            nSwaps = nSwaps + 1;
        end
    end
    fprintf('%.10g\n', initCost);
    fprintf('%.10g\n', curCost);
    fprintf('%.10g\n', nSwaps);
    for i = 1:n
        fprintf('%.10g\n', p(i));
    end
    if s == 1
        currentCost = initCost;
        currentCraftCost = curCost;
    end
    if curCost < bestCost
        bestCost = curCost;
        bestStart = s;
        bestLayout = p;
    end
end

% Adjacent (minimum-distance) flow, current vs best.
adjCurrent = 0;
adjBest = 0;
for i = 1:n
    for j = i+1:n
        if D(current(i), current(j)) == minDist
            adjCurrent = adjCurrent + F(i, j);
        end
        if D(bestLayout(i), bestLayout(j)) == minDist
            adjBest = adjBest + F(i, j);
        end
    end
end

fprintf('%.10g\n', currentCost);
fprintf('%.10g\n', currentCraftCost);
fprintf('%.10g\n', bestCost);
fprintf('%.10g\n', bestStart);
for i = 1:n
    fprintf('%.10g\n', bestLayout(i));
end
fprintf('%.10g\n', 100 * (currentCost - bestCost) / currentCost);
fprintf('%.10g\n', 100 * (currentCraftCost - bestCost) / bestCost);
fprintf('%.10g\n', 100 * (bestCost - lowerBound) / lowerBound);
fprintf('%.10g\n', currentCost / totalFlow);
fprintf('%.10g\n', bestCost / totalFlow);
fprintf('%.10g\n', adjCurrent);
fprintf('%.10g\n', adjBest);
fprintf('%.10g\n', 100 * adjBest / totalFlow);
