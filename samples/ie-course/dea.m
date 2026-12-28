% Data envelopment analysis (DEA): which service branches
% are on the efficiency frontier, how far inside it are
% the rest, whom should each inefficient branch imitate,
% and what exactly must it cut to get there?
%
% Ten branches (DMUs) each use two inputs to produce two
% outputs in a month:
%   input 1  staff, full-time equivalents;
%   input 2  operating budget, in budget units;
%   output 1 cases closed, in hundreds;
%   output 2 cases closed on time, in hundreds
%            (never above output 1, as it must not be).
% Row i of X holds branch i's inputs, row i of Y its
% outputs. The branches are chosen so the frontier is
% neither trivial nor crowded: three branches define it
% (one lean on staff, one lean on budget, one balanced),
% the rest sit at varied distances inside it, and several
% of the inefficient ones carry a non-radial slack -- an
% excess of one input (branches 8, 9, 10), or a shortfall
% of one output -- that a proportional contraction alone
% does not remove.
%
% Model: the CCR model of Charnes, Cooper and Rhodes,
% input-oriented, constant returns to scale. For branch
% i the envelopment LP is
%   min theta
%   s.t. sum_j lambda_j X(j,:) <= theta * X(i,:)
%        sum_j lambda_j Y(j,:) >= Y(i,:)
%        lambda >= 0,
% so theta(i) is the largest proportional contraction of
% both inputs that still lets a nonnegative combination
% (a scaled composite) of the observed branches produce
% at least branch i's outputs. theta(i) = 1 puts branch
% i on the frontier radially; theta(i) = 0.75 says a
% composite peer produces its outputs with three quarters
% of each input. The LP is written out explicitly below
% and solved with Taraz's linprog, one LP per branch --
% no DEA black box -- so the model the reader sees is the
% model that is solved.
%
% A second phase then fixes theta at its optimum and
% maximises the normalised slacks,
%   sum_j lambda_j X(j,:) + sIn  = theta * X(i,:)
%   sum_j lambda_j Y(j,:) - sOut = Y(i,:)
%   lambda, sIn, sOut >= 0,
% maximising sum(sIn ./ X(i,:)) + sum(sOut ./ Y(i,:)).
% This separates strong efficiency (theta = 1 and every
% slack zero) from mere radial efficiency, and it picks
% the peer weights lambda(i,:) -- the branches with
% lambda(i,j) > 0 are branch i's reference set, the
% composite it is measured against. The frontier target
% of branch i is targetIn = theta*X(i,:) - sIn and
% targetOut = Y(i,:) + sOut: the input levels it must
% reach, at no less output, to stand on the frontier.
%
% The base data are then re-solved under the BCC model
% of Banker, Charnes and Cooper: the same input-oriented
% envelopment LP plus the convexity constraint
% sum_j lambda_j = 1 (variable returns to scale), so a
% branch is compared only with convex combinations --
% never scaled copies -- of the observed branches. Its
% thetaBCC is pure technical efficiency; the ratio
% scaleEff = thetaCCR ./ thetaBCC is scale efficiency,
% the share of the CCR shortfall that is really wrong
% size rather than waste. thetaBCC >= thetaCCR always,
% and scaleEff = 1 marks a branch already at its most
% productive scale size, efficient or not. Phase 2 and
% the peer/slack reading are identical, convexity row
% included. In this instance eight branches are radially
% BCC-efficient but only six strongly so: branches 8 and
% 9 reach thetaBCC = 1 yet carry slacks (weak efficiency),
% while branches 4, 7 and 10 are BCC-efficient and owe
% their whole CCR gap to scale.
%
% What-if: branch 5, whose outputs exactly match branch
% 1's while using half again as much of each input, cuts
% its operating budget from 9 to 6 (input 2) with staff
% and outputs unchanged. All ten branches are re-solved
% against the modified data -- an improved branch can in
% principle join the frontier and move everyone else's
% score -- and branch 5's new peers, slacks and target
% are printed beside its new theta.
%
% Printed values, in order: n branches, m inputs, s
% outputs; X row by row; Y row by row. Base case:
% theta by branch; efficient flag by branch (1 only if
% theta = 1 and all slacks are zero); number of
% efficient branches; lambda(i,j) row by row; input
% slacks row by row; output slacks row by row; target
% inputs row by row; target outputs row by row; mean
% theta, smallest theta, and the branch attaining it.
% What-if: branch index, input index, old value, new
% value; theta of every branch re-solved; branch 5's
% lambda row; its input slacks; its output slacks; its
% target inputs; its target outputs; its theta gain over
% the base case; the number of efficient branches in the
% what-if. BCC on the base data: thetaBCC by branch;
% strongly-efficient flag by branch; number strongly
% efficient; lambdaBCC row by row; BCC input slacks row
% by row; BCC output slacks row by row; scale efficiency
% thetaCCR ./ thetaBCC by branch; mean thetaBCC; mean
% scale efficiency; smallest scale efficiency and the
% branch attaining it.
X = [4 6; 6 4; 5 5; 8 8; 6 9; 9 6; 10 10; 4 9; 9 4; 5 8];
Y = [12 9; 11 10; 13 11; 16 13; 12 9; 12 11; 17 14; ...
     10 7; 9 8; 14 11];
n = 10;
m = 2;
s = 2;

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
fprintf('%.10g\n', s);
for i = 1:n
    for j = 1:m
        fprintf('%.10g\n', X(i, j));
    end
end
for i = 1:n
    for r = 1:s
        fprintf('%.10g\n', Y(i, r));
    end
end

% Two scenarios share one solve loop: k = 1 base data,
% k = 2 branch 5 with its budget cut from 9 to 6.
for k = 1:2
    Xk = X;
    if k == 2
        Xk(5, 2) = 6;
    end
    theta = zeros(n, 1);
    lam = zeros(n, n);
    slackIn = zeros(n, m);
    slackOut = zeros(n, s);
    for i = 1:n
        % Phase 1: radial contraction. Variables are
        % [theta; lambda(1..n)], all nonnegative.
        f = [1; zeros(n, 1)];
        A = [-Xk(i, :)', Xk'; zeros(s, 1), -Y'];
        b = [zeros(m, 1); -Y(i, :)'];
        [z, fv, ef] = linprog(f, A, b, [], [], ...
                              zeros(n + 1, 1), []);
        theta(i) = z(1);
        % Phase 2: at the radial optimum, maximise the
        % normalised slacks. Variables are
        % [lambda(1..n); sIn(1..m); sOut(1..s)].
        f2 = [zeros(n, 1); -1 ./ Xk(i, :)'; ...
              -1 ./ Y(i, :)'];
        Aeq = [Xk', eye(m), zeros(m, s); ...
               Y', zeros(s, m), -eye(s)];
        beq = [theta(i) * Xk(i, :)'; Y(i, :)'];
        [z2, fv2, ef2] = linprog(f2, [], [], Aeq, beq, ...
                                 zeros(n + m + s, 1), []);
        for j = 1:n
            lam(i, j) = z2(j);
            if lam(i, j) < 1e-10
                lam(i, j) = 0;
            end
        end
        for j = 1:m
            slackIn(i, j) = z2(n + j);
            if slackIn(i, j) < 1e-10
                slackIn(i, j) = 0;
            end
        end
        for r = 1:s
            slackOut(i, r) = z2(n + m + r);
            if slackOut(i, r) < 1e-10
                slackOut(i, r) = 0;
            end
        end
    end
    targetIn = zeros(n, m);
    targetOut = zeros(n, s);
    eff = zeros(n, 1);
    for i = 1:n
        targetIn(i, :) = theta(i) * Xk(i, :) ...
                         - slackIn(i, :);
        targetOut(i, :) = Y(i, :) + slackOut(i, :);
        if theta(i) > 1 - 1e-9 && ...
                sum(slackIn(i, :)) + ...
                sum(slackOut(i, :)) < 1e-7
            eff(i) = 1;
        end
    end

    if k == 1
        basetheta5 = theta(5);
        basetheta = theta;
        for i = 1:n
            fprintf('%.10g\n', theta(i));
        end
        for i = 1:n
            fprintf('%.10g\n', eff(i));
        end
        fprintf('%.10g\n', sum(eff));
        for i = 1:n
            for j = 1:n
                fprintf('%.10g\n', lam(i, j));
            end
        end
        for i = 1:n
            for j = 1:m
                fprintf('%.10g\n', slackIn(i, j));
            end
        end
        for i = 1:n
            for r = 1:s
                fprintf('%.10g\n', slackOut(i, r));
            end
        end
        for i = 1:n
            for j = 1:m
                fprintf('%.10g\n', targetIn(i, j));
            end
        end
        for i = 1:n
            for r = 1:s
                fprintf('%.10g\n', targetOut(i, r));
            end
        end
        fprintf('%.10g\n', mean(theta));
        [worst, worstidx] = min(theta);
        fprintf('%.10g\n', worst);
        fprintf('%.10g\n', worstidx);
    else
        fprintf('%.10g\n', 5);
        fprintf('%.10g\n', 2);
        fprintf('%.10g\n', X(5, 2));
        fprintf('%.10g\n', Xk(5, 2));
        for i = 1:n
            fprintf('%.10g\n', theta(i));
        end
        for j = 1:n
            fprintf('%.10g\n', lam(5, j));
        end
        for j = 1:m
            fprintf('%.10g\n', slackIn(5, j));
        end
        for r = 1:s
            fprintf('%.10g\n', slackOut(5, r));
        end
        for j = 1:m
            fprintf('%.10g\n', targetIn(5, j));
        end
        for r = 1:s
            fprintf('%.10g\n', targetOut(5, r));
        end
        fprintf('%.10g\n', theta(5) - basetheta5);
        fprintf('%.10g\n', sum(eff));
    end
end

% BCC (VRS) on the base data: CCR envelopment plus the
% convexity constraint sum(lambda) = 1 in both phases.
thetaB = zeros(n, 1);
lamB = zeros(n, n);
slackInB = zeros(n, m);
slackOutB = zeros(n, s);
for i = 1:n
    f = [1; zeros(n, 1)];
    A = [-X(i, :)', X'; zeros(s, 1), -Y'];
    b = [zeros(m, 1); -Y(i, :)'];
    Aeq = [0, ones(1, n)];
    [z, fv, ef] = linprog(f, A, b, Aeq, 1, ...
                          zeros(n + 1, 1), []);
    thetaB(i) = z(1);
    f2 = [zeros(n, 1); -1 ./ X(i, :)'; -1 ./ Y(i, :)'];
    Aeq2 = [X', eye(m), zeros(m, s); ...
            Y', zeros(s, m), -eye(s); ...
            ones(1, n), zeros(1, m + s)];
    beq2 = [thetaB(i) * X(i, :)'; Y(i, :)'; 1];
    [z2, fv2, ef2] = linprog(f2, [], [], Aeq2, beq2, ...
                             zeros(n + m + s, 1), []);
    for j = 1:n
        lamB(i, j) = z2(j);
        if lamB(i, j) < 1e-10
            lamB(i, j) = 0;
        end
    end
    for j = 1:m
        slackInB(i, j) = z2(n + j);
        if slackInB(i, j) < 1e-10
            slackInB(i, j) = 0;
        end
    end
    for r = 1:s
        slackOutB(i, r) = z2(n + m + r);
        if slackOutB(i, r) < 1e-10
            slackOutB(i, r) = 0;
        end
    end
end
effB = zeros(n, 1);
for i = 1:n
    if thetaB(i) > 1 - 1e-9 && ...
            sum(slackInB(i, :)) + ...
            sum(slackOutB(i, :)) < 1e-7
        effB(i) = 1;
    end
end
scaleEff = basetheta ./ thetaB;
for i = 1:n
    fprintf('%.10g\n', thetaB(i));
end
for i = 1:n
    fprintf('%.10g\n', effB(i));
end
fprintf('%.10g\n', sum(effB));
for i = 1:n
    for j = 1:n
        fprintf('%.10g\n', lamB(i, j));
    end
end
for i = 1:n
    for j = 1:m
        fprintf('%.10g\n', slackInB(i, j));
    end
end
for i = 1:n
    for r = 1:s
        fprintf('%.10g\n', slackOutB(i, r));
    end
end
for i = 1:n
    fprintf('%.10g\n', scaleEff(i));
end
fprintf('%.10g\n', mean(thetaB));
fprintf('%.10g\n', mean(scaleEff));
[worstSE, worstSEidx] = min(scaleEff);
fprintf('%.10g\n', worstSE);
fprintf('%.10g\n', worstSEidx);

% =====================================================
% Extension (step 784): orientation, returns to
% scale, super-efficiency, and the honest failure
% modes of DEA -- weight flexibility, one outlier,
% one zero input, and the curse of dimensionality.
% Everything below reuses the base X, Y and the CCR /
% BCC thetas above (basetheta, thetaB); the radial LP
% for each variant is written once in dea_radial at
% the end of the file.  Printed stream continues:
% thetaNIRS; RTS code by branch (1 increasing, 0
% constant, -1 decreasing); RTS counts [IRS CRS DRS];
% phiCCR (output-oriented expansion); 1./phiCCR;
% phiBCC; 1./phiBCC; max |1./phiCCR - thetaCCR|;
% max |1./phiBCC - thetaBCC| and its branch;
% super-efficiency CCR; branch order by superCCR
% descending; super-efficiency BCC (0 where the LP
% is infeasible); its linprog exitflags; number of
% infeasible BCC super-efficiency LPs; multiplier
% weight-share ranges [outShareMin, outShareMax,
% inShareMin, inShareMax] each by branch; widest
% output-share range; branches whose output-1 share
% ranges over all of [0,1]; branches forced to
% output-1 share 0; branches forced to share 1;
% outlier inputs; outlier outputs; theta of all 11
% branches with the outlier in the set; mean theta
% of the original ten in that set; mean drop from
% base; largest drop and its branch; original
% branches still radially efficient there;
% zero-input branch inputs; its outputs; theta of
% all 11 with it in the set; largest drop and its
% branch; original branches whose theta moved; mean
% theta of the original ten there; junk input 1 by
% branch; junk output 1; theta with one junk input
% and one junk output added; radially efficient
% count; mean theta; junk input 2; junk output 2;
% theta with both junk pairs added; radially
% efficient count; mean theta; [n, 3*(m+s) for the
% base, one-junk and two-junk dimensions]; 8 flags.
%
% Returns to scale.  The NIRS model replaces the BCC
% convexity equality by sum(lambda) <= 1 (non-
% increasing returns).  With scaleEff < 1, thetaBCC =
% thetaNIRS marks decreasing returns (the branch is
% too big) and thetaBCC > thetaNIRS increasing
% returns (too small); scaleEff = 1 is constant
% returns / most productive scale size.  Here 1, 2, 3
% and the inefficient 5 are CRS, 4, 6, 7, 10 are DRS
% and the two small weakly-efficient branches 8, 9
% are IRS -- the scale story matches their sizes.
thetaN = dea_radial(X, Y, 3);
rts = zeros(n, 1);
for i = 1:n
    if scaleEff(i) > 1 - 1e-9
        rts(i) = 0;
    elseif abs(thetaB(i) - thetaN(i)) < 1e-9
        rts(i) = -1;
    else
        rts(i) = 1;
    end
end
pr(thetaN);
pr(rts);
pr([sum(rts == 1) sum(rts == 0) sum(rts == -1)]);

% Output orientation: maximise the proportional
% output expansion phi at fixed inputs.  Under CRS
% the two orientations are exact reciprocals,
% 1/phiCCR = thetaCCR; under VRS they are not --
% branch 5 reads 0.6667 input-oriented but 0.8182
% output-oriented, branch 6 reads 0.8333 against
% 0.9429, and branches 8, 9, radially BCC-efficient
% on the input side (thetaBCC = 1), still expand
% outputs by phiBCC = 1.2 and 1.2222: their weak
% efficiency is exactly the slack the input radial
% measure cannot see.
phiC = dea_radial(X, Y, 4);
phiB = dea_radial(X, Y, 5);
pr(phiC);
pr(1 ./ phiC);
pr(phiB);
pr(1 ./ phiB);
pr(max(abs(1 ./ phiC - basetheta)));
[diffB, diffBidx] = max(abs(1 ./ phiB - thetaB));
pr(diffB);
pr(diffBidx);

% Super-efficiency (Andersen and Petersen 1993):
% re-solve each branch with itself removed from the
% reference set, so efficient branches can score
% above 1 and be ranked.  CCR ranks 3 > 2 > 1
% (1.1579, 1.1364, 1.0843); inefficient branches are
% unchanged, as theory requires.  The BCC version
% breaks honestly: branch 7, the largest, has no
% convex combination of the others reaching its
% outputs, so its super-efficiency LP is infeasible
% (linprog exitflag -2, printed as value 0) -- VRS
% super-efficiency is not always defined.  Branches
% 8 and 9 score exactly 1 even without themselves:
% weak efficiency again.
supC = dea_radial(X, Y, 6);
[supSorted, supOrder] = sort(supC, 'descend');
[supB, supBef] = dea_radial(X, Y, 7);
pr(supC);
pr(supOrder);
pr(supB);
pr(supBef);
pr(sum(supBef == -2));

% Honest failure 1: weight flexibility.  In the CCR
% multiplier form each branch chooses its own output
% weights u and input weights v (v'x_i = 1, u'y_i =
% theta_i at the optimum, u'Y - v'X <= 0).  The
% virtual share of output 1, u1*y_i1/theta_i, and of
% input 1, v1*x_i1, are not identified by the score:
% below, each share is minimised and maximised over
% ALL optimal weights (two extra LPs per share).
% Branches 1, 2, 3 and 5 can put share anywhere in
% [0, 1] on output 1 -- the same score is consistent
% with ignoring either output entirely.  Worse,
% branches 6 and 10 are forced to share 0 (judged
% solely on on-time cases, total cases weightless)
% and 4, 7, 8, 9 to share 1 (on-time weightless).
% A DEA score without weight restrictions is a best
% case each branch argues for itself, not a price.
outMin = zeros(n, 1);
outMax = zeros(n, 1);
inMin = zeros(n, 1);
inMax = zeros(n, 1);
for i = 1:n
    A = [Y, -X];
    Aeq = [0, 0, X(i, :); Y(i, :), 0, 0];
    beq = [1; basetheta(i)];
    lb = zeros(4, 1);
    f = [Y(i, 1) / basetheta(i); 0; 0; 0];
    [z, fv, ef] = linprog(f, A, zeros(n, 1), ...
                          Aeq, beq, lb, []);
    outMin(i) = fv;
    [z, fv, ef] = linprog(-f, A, zeros(n, 1), ...
                          Aeq, beq, lb, []);
    outMax(i) = -fv;
    f = [0; 0; X(i, 1); 0];
    [z, fv, ef] = linprog(f, A, zeros(n, 1), ...
                          Aeq, beq, lb, []);
    inMin(i) = fv;
    [z, fv, ef] = linprog(-f, A, zeros(n, 1), ...
                          Aeq, beq, lb, []);
    inMax(i) = -fv;
end
pr(outMin);
pr(outMax);
pr(inMin);
pr(inMax);
pr(max(outMax - outMin));
pr(sum(outMax - outMin > 0.999));
pr(sum(outMax < 1e-9));
pr(sum(outMin > 1 - 1e-9));

% Honest failure 2: one outlier.  Branch 11 is a
% data error -- inputs [2 2], outputs [20 18], far
% outside the observed technology (say its cases
% were double-counted).  DEA has no noise term, so
% the error becomes the frontier: every original
% branch collapses, mean theta 0.8452 -> 0.2366,
% the best original branch reaches only 0.30, and
% branch 3 loses 0.74 of its score to a typo.  One
% bad row out of eleven destroys the ranking; the
% model cannot tell an outlier from a miracle.
xOut = [2 2];
yOut = [20 18];
thetaOut = dea_radial([X; xOut], [Y; yOut], 1);
dropOut = basetheta - thetaOut(1:n);
[maxDropOut, maxDropOutIdx] = max(dropOut);
pr(xOut);
pr(yOut);
pr(thetaOut);
pr(mean(thetaOut(1:n)));
pr(mean(dropOut));
pr(maxDropOut);
pr(maxDropOutIdx);
pr(sum(thetaOut(1:n) > 1 - 1e-9));

% Honest failure 3: a zero input.  Branch 11 now
% reports inputs [0 6] -- no staff at all -- with
% branch 1's outputs [12 9] (staff booked to another
% cost centre).  It joins the frontier at theta = 1
% and drags down every branch it dominates: branch
% 8 falls 0.8333 -> 0.4902, branch 10 0.9778 ->
% 0.7368, branch 1 itself 1 -> 0.8333, while six
% branches are untouched.  Note also what cannot be
% printed for it: the phase-2 normalised slacks
% divide by X(i,:), so a zero input makes that
% phase undefined (1/0), and the multiplier form
% leaves the staff weight v1 completely free.
xZero = [0 6];
yZero = [12 9];
thetaZero = dea_radial([X; xZero], [Y; yZero], 1);
dropZero = basetheta - thetaZero(1:n);
[maxDropZero, maxDropZeroIdx] = max(dropZero);
pr(xZero);
pr(yZero);
pr(thetaZero);
pr(maxDropZero);
pr(maxDropZeroIdx);
pr(sum(dropZero > 1e-9));
pr(mean(thetaZero(1:n)));

% Honest failure 4: dimensionality.  Adding inputs
% or outputs can never lower any theta (more
% dimensions, more ways to be extreme), so junk
% dimensions manufacture efficiency.  One unrelated
% input and output (say floor area and social-media
% posts, values below) lift radially efficient
% branches 3 -> 6 and mean theta 0.8452 -> 0.9040;
% a second junk pair makes all ten radially
% efficient, mean theta 1: the measure stops
% discriminating entirely.  The usual rule of thumb
% n >= 3*(m+s) already fails for the base data
% (10 < 12) and fails worse with junk (10 < 18,
% 10 < 24) -- this course instance is, by that rule,
% too small for its own dimensions, which is part
% of why eight branches are BCC-radially efficient.
junkIn1 = [7; 3; 9; 2; 8; 4; 6; 5; 10; 1];
junkOut1 = [2; 9; 4; 10; 1; 7; 3; 8; 5; 6];
junkIn2 = [2; 9; 4; 10; 1; 7; 3; 8; 5; 6];
junkOut2 = [8; 1; 7; 3; 9; 2; 10; 4; 6; 5];
thetaJ1 = dea_radial([X, junkIn1], [Y, junkOut1], 1);
thetaJ2 = dea_radial([X, junkIn1, junkIn2], ...
                     [Y, junkOut1, junkOut2], 1);
pr(junkIn1);
pr(junkOut1);
pr(thetaJ1);
pr(sum(thetaJ1 > 1 - 1e-9));
pr(mean(thetaJ1));
pr(junkIn2);
pr(junkOut2);
pr(thetaJ2);
pr(sum(thetaJ2 > 1 - 1e-9));
pr(mean(thetaJ2));
pr([n, 3 * (m + s), 3 * (m + s + 2), ...
    3 * (m + s + 4)]);

% Flags.
pr(double(sum(rts == 1) == 2 ...
    && sum(rts == 0) == 4 && sum(rts == -1) == 4));
pr(double(max(abs(1 ./ phiC - basetheta)) < 1e-9 ...
    && diffB > 0.15));
pr(double(supOrder(1) == 3 && supOrder(2) == 2 ...
    && supOrder(3) == 1 && supC(3) > 1.15));
pr(double(sum(supBef == -2) == 1 ...
    && supBef(7) == -2 && abs(supB(8) - 1) < 1e-9));
pr(double(sum(outMax - outMin > 0.999) == 4 ...
    && sum(outMax < 1e-9) == 2 ...
    && sum(outMin > 1 - 1e-9) == 4));
pr(double(mean(dropOut) > 0.6 ...
    && sum(thetaOut(1:n) > 1 - 1e-9) == 0 ...
    && thetaOut(11) > 1 - 1e-9));
pr(double(maxDropZeroIdx == 8 ...
    && thetaZero(8) < 0.5 ...
    && sum(dropZero > 1e-9) == 4));
pr(double(sum(thetaJ1 > 1 - 1e-9) == 6 ...
    && sum(thetaJ2 > 1 - 1e-9) == 10 ...
    && all(thetaJ1 >= basetheta - 1e-9) ...
    && all(thetaJ2 >= thetaJ1 - 1e-9)));

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function [t, ef] = dea_radial(X, Y, mode)
    % Radial DEA score of every row of X, Y.
    % mode: 1 CCR input, 2 BCC input, 3 NIRS input
    % (sum lambda <= 1), 4 CCR output (phi), 5 BCC
    % output, 6 CCR super-efficiency input (own row
    % excluded), 7 BCC super-efficiency input.
    % Variables [t; lambda]; t = 0 and ef = -2 where
    % the LP is infeasible (only BCC super-efficiency
    % can be: no convex combination of the others
    % reaches the branch's outputs).
    nn = size(X, 1);
    mm = size(X, 2);
    ss = size(Y, 2);
    t = zeros(nn, 1);
    ef = zeros(nn, 1);
    for i = 1:nn
        if mode == 4 || mode == 5
            f = [-1; zeros(nn, 1)];
            A = [zeros(mm, 1), X'; ...
                 Y(i, :)', -Y'];
            b = [X(i, :)'; zeros(ss, 1)];
        else
            f = [1; zeros(nn, 1)];
            A = [-X(i, :)', X'; ...
                 zeros(ss, 1), -Y'];
            b = [zeros(mm, 1); -Y(i, :)'];
        end
        Aeq = [];
        beq = [];
        if mode == 2 || mode == 5 || mode == 7
            Aeq = [0, ones(1, nn)];
            beq = 1;
        elseif mode == 3
            A = [A; 0, ones(1, nn)];
            b = [b; 1];
        end
        lb = zeros(nn + 1, 1);
        ub = [];
        if mode == 6 || mode == 7
            % ones*inf, not inf(nn+1,1): the sized
            % inf(n,m) form errors in this interpreter
            % (index out of range), a semantic gap.
            ub = ones(nn + 1, 1) * inf;
            ub(i + 1) = 0;
        end
        [z, fv, efi] = linprog(f, A, b, Aeq, beq, ...
                               lb, ub);
        ef(i) = efi;
        if efi == 1
            t(i) = z(1);
        else
            t(i) = 0;
        end
    end
end
