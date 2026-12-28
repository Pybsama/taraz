% D-optimal design by Fedorov exchange:
% exact designs for a quadratic response
% surface in two factors under a run budget,
% what D-optimality buys against the
% classical central composite design, what
% the candidate-set restriction costs, and
% what D-optimality does not buy -- A- and
% I-criteria, prediction variance, pure
% error, and bias when the true surface has
% a cubic term the model does not.  The
% course set had factorial (factorial.m),
% fractional factorial (fracfact.m), response
% surfaces (rsm.m) and Taguchi (taguchi.m),
% but no optimal-design workflow: no
% determinant criterion, no exchange
% algorithm, no efficiency number for a
% design the plant can actually run.  That
% gap is this workflow.
%
% References: Fedorov, Theory of Optimal
% Experiments (1972), for the exchange
% algorithm; Kiefer and Wolfowitz, "The
% equivalence of two extremum problems",
% Canad. J. Math. 12 (1960), for the
% equivalence theorem; Atkinson, Donev and
% Tobias, Optimum Experimental Designs,
% with SAS (Oxford, 2007); Montgomery,
% Design and Analysis of Experiments, the
% response-surface and optimal-design
% material, for the CCD comparators.
%
% Problem.  Two process factors (temperature,
% pressure) coded to [-1, 1]; quadratic
% model f(x) = [1, x1, x2, x1^2, x1 x2, x2^2],
% p = 6 coefficients; run budget n = 10.
% The line can hold only four detent levels
% per factor, {-1, -1/3, 1/3, 1} -- notably
% no centre setting 0 -- so the candidate
% set is the 4 x 4 = 16 grid and replicates
% are allowed.  D-optimality maximises
% det(X'X), equivalently minimises the volume
% of the coefficient confidence ellipsoid,
% which scales as det(X'X)^(-1/2).  The
% D-efficiency of a design against a
% reference is (det/det_ref)^(1/p): the
% fraction of runs it needs for the same
% ellipsoid volume, read backwards.
%
% Fedorov exchange.  From a random start,
% repeatedly make the single swap (design
% point i out, candidate c in) that most
% increases det(X'X), until no swap improves
% it by a relative 1e-10.  Swap ratios use
% the determinant lemma, not a fresh
% determinant per swap: with M = X'X and
% d(a, b) = f(a)' M^(-1) f(b), the ratio for
% swapping i out and c in is exactly
% (1 - d(i,i)) (1 + d(c,c)) + d(i,c)^2, so
% one inverse per sweep prices all n x 16
% swaps.  Starts are Park-Miller LCG draws
% (state = mod(state*48271, 2147483647),
% index = mod(state, ncand) + 1), fixed seed,
% so the run is reproducible; singular starts
% (det = 0, no inverse exists) are counted
% and skipped, as in practice.  Multi-start
% is not decoration: at n = 11 most starts
% stop at local optima below the best found,
% printed in the n sweep.  The witness
% certifies the n = 10 winner globally by
% enumerating all C(25,10) = 3,268,760
% multisets of candidates with exact integer
% determinants at the top.
%
% Comparators, same n = 10.  Face-centred
% CCD (corners + axial + 2 centres; for two
% factors this is also the 3^2 factorial plus
% an extra centre), which needs centre and
% axial settings the detents do not offer --
% its det prices the candidate restriction.
% Rotatable CCD, axial at +/-sqrt(2), outside
% the safe cube: a larger determinant bought
% with infeasible settings.  D-optimal on a
% richer candidate grid {-1,-1/2,0,1/2,1}^2
% (25 candidates, centre available): what
% better detents would buy.  A 10-point Latin
% hypercube.  Corners twice plus 2 centres,
% which is singular for this model: x1^2 and
% x2^2 columns are identical there, rank 5,
% the two pure quadratics cannot be
% separated -- replication of a factorial
% does not make a response-surface design.
%
% Criteria per design: det(X'X),
% det^(1/p)/n, D-efficiency against the
% grid D-optimum, A-criterion trace((X'X)^-1)
% and its per-coefficient mean, prediction
% variance factor v(x) = f(x)' (X'X)^-1 f(x)
% (Var(yhat) = sigma^2 v) maximised and
% averaged over a 21 x 21 grid on the cube
% (G- and I-readings), G-efficiency
% p/(n v_max), v at centre, corner and edge
% midpoint, and the largest coefficient
% standard error at sigma = 1.  Equivalence
% check: mean v over the design points is
% exactly p/n (trace identity), printed
% against v_max over the candidate grid.
%
% Honest failure, model misspecification.
% Truth is the quadratic beta below plus a
% cubic term 2 x1^3 the fitted model omits.
% Each design fits the quadratic by least
% squares to noiseless truth at its points;
% prediction bias over the 21 x 21 grid and
% the coefficient bias vector are printed.
% The symmetric CCD confines the cubic alias
% to the x1 coefficient alone; the asymmetric
% D-optimum (one corner replicated, no
% centre, 9 distinct points, 1 pure-error
% degree of freedom) smears it into the
% intercept, interaction and both quadratics
% and its worst prediction bias is the
% larger.  D-optimality is optimality for
% the assumed model only.  Leave-one-out
% fragility (det ratio when each run is lost)
% is printed for the D-optimum and the CCD.
%
% Anchors: one factor, linear model p = 2,
% n = 4 over {-1,-1/2,0,1/2,1} -- optimum
% two runs at each endpoint, det = 16;
% quadratic p = 3, n = 6 -- two each at
% -1, 0, 1, det = 32.  Fedorov must find both.
%
% Printed stream, one number per line, %.10g:
% n, p, ncand, levels (4); Fedorov grid:
% starts, valid starts, starts at best det,
% best det, median valid final det, min valid
% final det, total swaps, best candidate
% indices sorted (10), best points x1 x2
% interleaved (20), distinct points,
% pure-error df, lack-of-fit df; rich grid:
% ncand, valid, at best, best det, best
% indices (10), distinct; criteria rows for
% [grid D-opt, face CCD, rotatable CCD, rich
% D-opt, LHS], each det, det^(1/p)/n, D-eff
% vs grid D-opt, trace inv, trace inv/p,
% v_max, argmax x1, argmax x2, v_avg, G-eff,
% v centre, v corner (1,1), v edge (1,0),
% max SE beta (5 x 14); singular design det,
% rank; SE beta D-opt (6), CCD (6), ratios
% (6); equivalence: mean v at design points,
% p/n, v_max over candidates, argmax
% candidate index, v_max/(p/n), sum v at
% design points; misspecification beta (6),
% gamma; bias rows for [D-opt, CCD, rich,
% LHS], each bias RMSE, bias max, beta bias
% (6) (4 x 8); leave-one-out rows for
% [D-opt, CCD], each min det ratio, mean
% ratio, argmin run (2 x 3); n sweep
% n = 8 9 10 11 12 14 at 25 starts, each n,
% best det, det^(1/p)/n, valid, at best, min
% valid final det (6 x 6); anchors: p=2 det,
% valid, at best, points (4); p=3 det, valid,
% at best, points (6); flags: CCD det above
% D-opt, trace inv D-opt above CCD, bias max
% D-opt above CCD, mean v equals p/n,
% singular rank 5, n=11 at-best below valid,
% rich det above CCD det, all valid n=10
% starts at best.
%
% Interpreter note: postfix transpose A'
% does not parse in Taraz (known from
% kalman.m); transpose(A) is used.

n = 10;
p = 6;
levels = [-1, -1/3, 1/3, 1];
ncand = 16;
fprintf('%.10g\n', n);
fprintf('%.10g\n', p);
fprintf('%.10g\n', ncand);
for i = 1:4
    fprintf('%.10g\n', levels(i));
end

% Candidate grid, x1 slow, x2 fast.
cand = zeros(ncand, 2);
r = 0;
for i = 1:4
    for j = 1:4
        r = r + 1;
        cand(r, 1) = levels(i);
        cand(r, 2) = levels(j);
    end
end
F = modelRows(cand);

% Fedorov multi-start on the detent grid.
starts = 40;
[bestIdx, bestDet, finals, valid, swaps] = ...
    fedorov(F, n, starts, 12345);
atBest = countAtBest(finals, bestDet);
vf = validFinals(finals);
fprintf('%.10g\n', starts);
fprintf('%.10g\n', valid);
fprintf('%.10g\n', atBest);
fprintf('%.10g\n', bestDet);
fprintf('%.10g\n', median(vf));
fprintf('%.10g\n', min(vf));
fprintf('%.10g\n', swaps);
sIdx = sort(bestIdx);
for i = 1:n
    fprintf('%.10g\n', sIdx(i));
end
doptPts = cand(sIdx, :);
for i = 1:n
    fprintf('%.10g\n', doptPts(i, 1));
    fprintf('%.10g\n', doptPts(i, 2));
end
distinct = countDistinct(sIdx);
fprintf('%.10g\n', distinct);
fprintf('%.10g\n', n - distinct);
fprintf('%.10g\n', distinct - p);

% Richer candidate grid, centre available.
rLevels = [-1, -0.5, 0, 0.5, 1];
rCand = zeros(25, 2);
r = 0;
for i = 1:5
    for j = 1:5
        r = r + 1;
        rCand(r, 1) = rLevels(i);
        rCand(r, 2) = rLevels(j);
    end
end
Fr = modelRows(rCand);
[rIdx, rDet, rFinals, rValid, rSwaps] = ...
    fedorov(Fr, n, starts, 67890);
rSIdx = sort(rIdx);
richPts = rCand(rSIdx, :);
fprintf('%.10g\n', 25);
fprintf('%.10g\n', rValid);
fprintf('%.10g\n', countAtBest(rFinals, rDet));
fprintf('%.10g\n', rDet);
for i = 1:n
    fprintf('%.10g\n', rSIdx(i));
end
fprintf('%.10g\n', countDistinct(rSIdx));

% Comparator designs.
ccdPts = [-1 -1; -1 1; 1 -1; 1 1; -1 0; ...
          1 0; 0 -1; 0 1; 0 0; 0 0];
a = sqrt(2);
rotPts = [-1 -1; -1 1; 1 -1; 1 1; -a 0; ...
          a 0; 0 -a; 0 a; 0 0; 0 0];
lhsPts = [-0.9 0.3; -0.7 -0.5; -0.5 0.9; ...
          -0.3 -0.1; -0.1 0.7; 0.1 -0.9; ...
          0.3 0.1; 0.5 -0.3; 0.7 0.5; 0.9 -0.7];

critDopt = criteria(doptPts, bestDet);
critCcd = criteria(ccdPts, bestDet);
critRot = criteria(rotPts, bestDet);
critRich = criteria(richPts, bestDet);
critLhs = criteria(lhsPts, bestDet);
allCrit = [critDopt; critCcd; critRot; ...
           critRich; critLhs];
for d = 1:5
    for k = 1:14
        fprintf('%.10g\n', allCrit(d, k));
    end
end

% Singular comparator: corners twice + centres.
singPts = [-1 -1; -1 1; 1 -1; 1 1; -1 -1; ...
           -1 1; 1 -1; 1 1; 0 0; 0 0];
Xs = modelRows(singPts);
singDet = det(transpose(Xs) * Xs);
singRank = rank(Xs);
fprintf('%.10g\n', singDet);
fprintf('%.10g\n', singRank);

% Coefficient standard errors, sigma = 1.
seDopt = seBeta(doptPts);
seCcd = seBeta(ccdPts);
for k = 1:p
    fprintf('%.10g\n', seDopt(k));
end
for k = 1:p
    fprintf('%.10g\n', seCcd(k));
end
for k = 1:p
    fprintf('%.10g\n', seDopt(k) / seCcd(k));
end

% Equivalence / trace identity on the D-opt.
Xd = modelRows(doptPts);
MinvD = inv(transpose(Xd) * Xd);
sumV = 0;
for i = 1:n
    fv = modelRows(doptPts(i, :));
    vv = fv * MinvD * transpose(fv);
    sumV = sumV + vv(1, 1);
end
vMaxCand = 0;
argMaxCand = 1;
for c = 1:ncand
    fv = F(c, :);
    vv = fv * MinvD * transpose(fv);
    if vv(1, 1) > vMaxCand + 1e-9
        vMaxCand = vv(1, 1);
        argMaxCand = c;
    end
end
fprintf('%.10g\n', sumV / n);
fprintf('%.10g\n', p / n);
fprintf('%.10g\n', vMaxCand);
fprintf('%.10g\n', argMaxCand);
fprintf('%.10g\n', vMaxCand / (p / n));
fprintf('%.10g\n', sumV);

% Misspecification: truth quadratic + 2 x1^3.
beta = [10, 3, -2, 1.5, 0.8, -1];
gamma = 2;
for k = 1:p
    fprintf('%.10g\n', beta(k));
end
fprintf('%.10g\n', gamma);
biasDopt = biasRow(doptPts, beta, gamma);
biasCcd = biasRow(ccdPts, beta, gamma);
biasRich = biasRow(richPts, beta, gamma);
biasLhs = biasRow(lhsPts, beta, gamma);
allBias = [biasDopt; biasCcd; biasRich; biasLhs];
for d = 1:4
    for k = 1:8
        fprintf('%.10g\n', allBias(d, k));
    end
end

% Leave-one-out fragility.
looDopt = looRow(doptPts);
looCcd = looRow(ccdPts);
for k = 1:3
    fprintf('%.10g\n', looDopt(k));
end
for k = 1:3
    fprintf('%.10g\n', looCcd(k));
end

% Run-budget sweep on the detent grid.
ns = [8, 9, 10, 11, 12, 14];
n11AtBest = 0;
n11Valid = 0;
for s = 1:6
    nn = ns(s);
    [sIdx2, sDet, sFinals, sValid, sSwaps] = ...
        fedorov(F, nn, 25, 999);
    sAtBest = countAtBest(sFinals, sDet);
    sVf = validFinals(sFinals);
    if nn == 11
        n11AtBest = sAtBest;
        n11Valid = sValid;
    end
    fprintf('%.10g\n', nn);
    fprintf('%.10g\n', sDet);
    fprintf('%.10g\n', sDet^(1/p) / nn);
    fprintf('%.10g\n', sValid);
    fprintf('%.10g\n', sAtBest);
    fprintf('%.10g\n', min(sVf));
end

% One-factor anchors.
xLevels = [-1, -0.5, 0, 0.5, 1];
F1 = zeros(5, 2);
F2 = zeros(5, 3);
for i = 1:5
    F1(i, :) = [1, xLevels(i)];
    F2(i, :) = [1, xLevels(i), xLevels(i)^2];
end
[aIdx, aDet, aFinals, aValid, aSwaps] = ...
    fedorov(F1, 4, 20, 4242);
fprintf('%.10g\n', aDet);
fprintf('%.10g\n', aValid);
fprintf('%.10g\n', countAtBest(aFinals, aDet));
aSIdx = sort(aIdx);
for i = 1:4
    fprintf('%.10g\n', xLevels(aSIdx(i)));
end
[bIdx, bDet, bFinals, bValid, bSwaps] = ...
    fedorov(F2, 6, 20, 777);
fprintf('%.10g\n', bDet);
fprintf('%.10g\n', bValid);
fprintf('%.10g\n', countAtBest(bFinals, bDet));
bSIdx = sort(bIdx);
for i = 1:6
    fprintf('%.10g\n', xLevels(bSIdx(i)));
end

% Flags.
fprintf('%.10g\n', flag(critCcd(1) > critDopt(1)));
fprintf('%.10g\n', flag(critDopt(4) > critCcd(4)));
fprintf('%.10g\n', flag(biasDopt(2) > biasCcd(2)));
fprintf('%.10g\n', ...
    flag(abs(sumV / n - p / n) < 1e-9));
fprintf('%.10g\n', flag(singRank == 5));
fprintf('%.10g\n', flag(n11AtBest < n11Valid));
fprintf('%.10g\n', flag(rDet > critCcd(1)));
fprintf('%.10g\n', flag(atBest == valid));

function F = modelRows(pts)
    % Quadratic model rows [1 x1 x2 x1^2 x1x2 x2^2]
    % for an m x 2 point matrix.
    m = size(pts, 1);
    F = zeros(m, 6);
    for i = 1:m
        x1 = pts(i, 1);
        x2 = pts(i, 2);
        F(i, :) = [1, x1, x2, x1*x1, x1*x2, x2*x2];
    end
end

function [bestIdx, bestDet, finals, valid, ...
          totalSwaps] = fedorov(F, n, starts, seed)
    % Fedorov exchange, best swap per sweep by
    % the determinant-lemma ratio; Park-Miller
    % LCG starts; singular starts counted in
    % finals as 0 and skipped.
    ncand = size(F, 1);
    state = seed;
    finals = zeros(1, starts);
    valid = 0;
    totalSwaps = 0;
    bestDet = -1;
    bestIdx = zeros(1, n);
    for s = 1:starts
        idx = zeros(1, n);
        for k = 1:n
            state = mod(state * 48271, 2147483647);
            idx(k) = mod(state, ncand) + 1;
        end
        X = F(idx, :);
        d0 = det(transpose(X) * X);
        if d0 <= 1e-9
            finals(s) = 0;
        else
            valid = valid + 1;
            swaps = 0;
            for sweep = 1:200
                X = F(idx, :);
                Minv = inv(transpose(X) * X);
                D = F * Minv * transpose(F);
                % Ratio matrix over all swaps at
                % once: R(i,c) for design point i
                % out, candidate c in.  Self-swaps
                % are zeroed; ties break to the
                % first linear (column-major) index.
                dii = diag(D(idx, idx));
                dcc = transpose(diag(D));
                R = (1 - dii) * (1 + dcc) + ...
                    D(idx, :).^2;
                for i = 1:n
                    R(i, idx(i)) = 0;
                end
                bestRatio = max(max(R));
                if bestRatio <= 1 + 1e-10
                    break;
                end
                lin = find(R == bestRatio);
                lin = lin(1);
                bestC = floor((lin - 1) / n) + 1;
                bestI = lin - (bestC - 1) * n;
                idx(bestI) = bestC;
                swaps = swaps + 1;
            end
            X = F(idx, :);
            dFin = det(transpose(X) * X);
            finals(s) = dFin;
            totalSwaps = totalSwaps + swaps;
            if dFin > bestDet
                bestDet = dFin;
                bestIdx = idx;
            end
        end
    end
end

function cnt = countAtBest(finals, bestDet)
    cnt = 0;
    for i = 1:length(finals)
        if finals(i) >= bestDet * (1 - 1e-6)
            cnt = cnt + 1;
        end
    end
end

function vf = validFinals(finals)
    m = 0;
    for i = 1:length(finals)
        if finals(i) > 0
            m = m + 1;
        end
    end
    vf = zeros(1, m);
    r = 0;
    for i = 1:length(finals)
        if finals(i) > 0
            r = r + 1;
            vf(r) = finals(i);
        end
    end
end

function d = countDistinct(sortedIdx)
    d = 1;
    for i = 2:length(sortedIdx)
        if sortedIdx(i) ~= sortedIdx(i - 1)
            d = d + 1;
        end
    end
end

function row = criteria(pts, refDet)
    % 14 criteria for one design; prediction
    % variance over a 21 x 21 grid on [-1,1]^2.
    n = size(pts, 1);
    p = 6;
    X = modelRows(pts);
    M = transpose(X) * X;
    d = det(M);
    Minv = inv(M);
    trInv = trace(Minv);
    vMax = 0;
    argX = 0;
    argY = 0;
    vSum = 0;
    for gi = 1:21
        gx = -1 + (gi - 1) / 10;
        for gj = 1:21
            gy = -1 + (gj - 1) / 10;
            fv = [1, gx, gy, gx*gx, gx*gy, gy*gy];
            vv = fv * Minv * transpose(fv);
            v = vv(1, 1);
            vSum = vSum + v;
            % Tie tolerance: symmetric designs tie
            % v at several corners exactly; the
            % first near-maximiser in loop order
            % wins, not float noise.
            if v > vMax + 1e-9
                vMax = v;
                argX = gx;
                argY = gy;
            end
        end
    end
    vAvg = vSum / 441;
    fC = [1, 0, 0, 0, 0, 0];
    vC = fC * Minv * transpose(fC);
    fK = [1, 1, 1, 1, 1, 1];
    vK = fK * Minv * transpose(fK);
    fE = [1, 1, 0, 1, 0, 0];
    vE = fE * Minv * transpose(fE);
    maxSe = 0;
    for k = 1:p
        se = sqrt(Minv(k, k));
        if se > maxSe
            maxSe = se;
        end
    end
    row = [d, d^(1/p) / n, (d / refDet)^(1/p), ...
           trInv, trInv / p, vMax, argX, argY, ...
           vAvg, p / (n * vMax), vC(1, 1), ...
           vK(1, 1), vE(1, 1), maxSe];
end

function se = seBeta(pts)
    X = modelRows(pts);
    Minv = inv(transpose(X) * X);
    se = zeros(1, 6);
    for k = 1:6
        se(k) = sqrt(Minv(k, k));
    end
end

function row = biasRow(pts, beta, gamma)
    % Fit quadratic to noiseless truth
    % beta.f(x) + gamma x1^3 at the design
    % points; bias over the 21 x 21 grid and
    % coefficient bias.  Row: RMSE, max, bias(6).
    X = modelRows(pts);
    m = size(pts, 1);
    y = zeros(m, 1);
    for i = 1:m
        fv = X(i, :);
        y(i) = fv * transpose(beta) + ...
            gamma * pts(i, 1)^3;
    end
    Minv = inv(transpose(X) * X);
    betaHat = Minv * transpose(X) * y;
    se = 0;
    mx = 0;
    for gi = 1:21
        gx = -1 + (gi - 1) / 10;
        for gj = 1:21
            gy = -1 + (gj - 1) / 10;
            fv = [1, gx, gy, gx*gx, gx*gy, gy*gy];
            pred = fv * betaHat;
            truth = fv * transpose(beta) + ...
                gamma * gx^3;
            bias = pred(1, 1) - truth(1, 1);
            se = se + bias * bias;
            if abs(bias) > mx
                mx = abs(bias);
            end
        end
    end
    row = zeros(1, 8);
    row(1) = sqrt(se / 441);
    row(2) = mx;
    for k = 1:6
        row(2 + k) = betaHat(k) - beta(k);
    end
end

function row = looRow(pts)
    % Leave-one-out det ratios: min, mean, argmin.
    n = size(pts, 1);
    X = modelRows(pts);
    base = det(transpose(X) * X);
    ratios = zeros(1, n);
    for i = 1:n
        keep = zeros(1, n - 1);
        r = 0;
        for j = 1:n
            if j ~= i
                r = r + 1;
                keep(r) = j;
            end
        end
        Xsub = X(keep, :);
        ratios(i) = det(transpose(Xsub) * Xsub) ...
            / base;
    end
    mn = ratios(1);
    argMn = 1;
    for i = 2:n
        if ratios(i) < mn
            mn = ratios(i);
            argMn = i;
        end
    end
    row = [mn, sum(ratios) / n, argMn];
end

function f = flag(cond)
    if cond
        f = 1;
    else
        f = 0;
    end
end
