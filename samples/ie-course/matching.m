% Two-sided matching markets:
% Gale-Shapley deferred acceptance
% (DA), stability, optimality,
% incentives, welfare and the ways
% the theory breaks.  The course set
% had assignment (hungarian),
% auctions (auction) and Shapley
% values (shapley), but no matching
% market: no blocking pair, no
% proposer advantage, no rural
% hospitals, no couples.  This is it.
%
% References: Gale and Shapley
% (1962), American Mathematical
% Monthly 69, 9-15, college
% admissions and the stability of
% marriage; Roth (1982),
% Econometrica 50, 457-471, the
% economics of matching and
% incentive compatibility (proposers
% cannot gain by lying, receivers
% can); Roth (1986), Econometrica
% 54, 425-427, on the allocation of
% residents to rural hospitals (the
% rural hospitals theorem); Roth and
% Sotomayor (1990), Two-Sided
% Matching, Cambridge; Roth and
% Peranson (1999), American Economic
% Review 89, 748-780, the redesign
% of the matching market for
% American physicians (couples);
% Anshelevich et al. (2008), SIAM
% Journal on Computing 38,
% 1602-1625, the price of stability;
% Knuth (1976), Marriages stables
% (proposer rank ~ log n, receiver
% rank ~ n / log n in random
% markets).
%
% Main market.  n = 8 proposers P
% and 8 receivers R, complete strict
% preferences printed below (row i
% lists partners best first).  A
% matching is stable if no blocking
% pair (p, r) exists: p prefers r to
% his partner and r prefers p to
% hers.  DA: proposers propose down
% their lists, receivers hold the
% best offer so far and reject the
% rest.  Cardinal welfare uses
% utility (n+1-rank)^2 on each side,
% summed over all 16 agents.
%
% Headline.  Proposer-DA: 15
% proposals, average proposer rank
% 1.875, average receiver rank
% 4.875, welfare 598.  Receiver-DA:
% 17 proposals, average ranks 4.625
% and 2.125, welfare 584.  Who
% proposes is worth 2.75 ranks to
% the proposing side.  Of all 40320
% matchings exactly 6 are stable,
% welfare 545 to 598; proposer-DA is
% not only proposer-optimal, here
% it is also the best stable
% matching by welfare.  The
% unconstrained welfare maximum is
% 639, with 3 blocking pairs: price
% of stability 639/598 = 1.0686,
% price of anarchy over stable
% matchings 639/545 = 1.1725.  The
% egalitarian stable matching (least
% total rank) sums to 52; the
% sex-equal one balances the rank
% sums to within 3.
%
% Incentives.  Receiver 1 gets
% proposer 2 (her rank 7) under
% truthful proposer-DA.  If she
% truncates her list to her top 2
% and rejects everyone else as
% unacceptable, the rejection chain
% delivers proposer 8, her rank 2,
% and the outcome is another stable
% matching.  Exhaustively, in a
% 5x5 market, no proposer gains from
% any of the 120 possible reports
% (0 profitable of 600), while
% receiver 3 gains from 20 of her
% 120 reports, reaching rank 1
% instead of 2, and receiver 2 from
% 10 of hers.  The witness also
% checks every proposer report in
% the 8x8 main market (40320 each).  Short proposer
% lists are the dual failure: top-2
% lists leave 2 proposers unmatched
% with 9 true blocking pairs; top-3
% already reproduces the full-list
% outcome because no proposer ranks
% his DA partner below 3.
%
% Rural hospitals.  7 doctors, 3
% hospitals, quotas [3 2 2],
% acceptable lists only.  Exactly 3
% stable assignments exist.  In all
% of them doctors 4 and 7 are
% unmatched, fills are (1, 2, 2),
% and hospital 1, quota 3, fills 1
% seat with the same doctor 5: an
% underfilled hospital cannot gain
% by any stable rearrangement, and
% doctor-DA (11 proposals) and
% hospital-DA (9) differ only in
% which full hospital gets whom.
%
% Honest failure: couples.  Two
% couples, one single, 4 hospitals
% with one seat each; each couple
% finds only 3 ordered pairs
% acceptable (the same-city pairs),
% everything else worse than both
% unmatched.  Of 25 individually
% rational matchings, 0 are stable:
% every one has a blocking single
% or couple, mean 4.28 blocking
% coalitions, minimum 1.  Even with
% both couples at their top pair
% and every hospital full, the
% unmatched single blocks with
% hospital 2, which ranks him
% first.  Complementarity kills the
% existence theorem, which is why
% the real residency match needs
% the Roth-Peranson algorithm
% rather than plain DA.
%
% Scaling.  Deterministic hash-key
% random preferences, n = 8..128:
% mean proposer rank 2.37, 3.03,
% 3.83, 4.48, 4.84 against log n
% 2.08, 2.77, 3.47, 4.16, 4.85;
% mean receiver rank 2.96, 4.89,
% 8.12, 13.69, 25.08 against
% n/log n 3.85, 5.77, 9.23, 15.39,
% 26.38.  The proposer advantage is
% not a small-market artefact; it
% grows without bound.  Every
% printed value is recomputed by
% matching_witness.py by brute-force
% enumeration of all matchings,
% assignments and reports, a
% Hungarian welfare maximum, and a
% round-based DA.
%
% Printed stream, in order: n; P
% rows; R rows; proposer-DA
% (partnerP, partnerR, proposals,
% avg proposer rank, avg receiver
% rank, rank sums, welfare,
% proposer rank vector, receiver
% rank vector); receiver-DA (same);
% enumeration headline (total
% matchings, stable count, max
% welfare, price of stability,
% price of anarchy, egalitarian
% rank sum, sex-equal gap); stable
% rows by welfare ascending
% (matching, welfare, rank sums);
% max-welfare matching and its
% blocking-pair count; egalitarian
% matching; sex-equal matching;
% curvature rows gamma in
% [0.5 1 1.5 2 3] (gamma, max
% welfare, best stable, worst
% stable, price of stability, price
% of anarchy); receiver-1 truncation
% rows k = 1..8 (k, partner or 0,
% true rank or 9, proposals,
% matched count, matching);
% short-proposer-list rows k = 1..8
% (k, matched, proposals, true
% blocking pairs, avg matched
% proposer rank, avg matched
% receiver rank, matching);
% strategy market [n5, reports per
% agent], PS rows, RS rows,
% truthful matching, proposer rows
% (p, base rank, best rank over all
% reports, profitable reports),
% receiver rows (same); rural
% hospitals [D, H], quotas, doctor
% lists padded with 0, hospital
% lists padded with 0, doctor-DA
% assignment, fills, proposals,
% unmatched count, held indicator
% rows, hospital-DA (same), stable
% count and total assignments,
% stable assignment rows sorted,
% common fills, unmatched
% indicator, underfilled indicator;
% couples acceptable pairs A, pairs
% B, single preference, hospital
% preference rows, headline
% (individually rational count,
% stable count, min blocking
% coalitions, count attaining min,
% max, mean), blocking-count
% histogram 0..10, first min-block
% matching; scaling rows n in
% [8 16 32 64 128] (n, reps, mean
% proposals, mean proposer rank,
% mean receiver rank, log n,
% n/log n, proposer ratio, receiver
% ratio); eight flags.

n = 8;
P = [8 4 1 5 2 3 6 7;
     6 1 5 3 2 8 4 7;
     7 3 5 8 4 2 1 6;
     5 3 2 7 1 4 6 8;
     8 7 1 3 6 2 5 4;
     6 7 1 4 8 3 2 5;
     7 8 2 5 6 1 3 4;
     8 3 4 7 6 1 2 5];
R = [3 8 6 1 7 4 2 5;
     3 2 8 1 4 5 6 7;
     1 7 3 5 2 4 6 8;
     3 2 4 7 5 1 8 6;
     5 8 6 2 1 7 4 3;
     6 5 8 4 2 3 1 7;
     1 5 3 6 7 8 2 4;
     4 2 3 1 5 7 8 6];
rankP = rankmat(P);
rankR = rankmat(R);
pr(n);
for i = 1:n
    pr(P(i, :));
end
for i = 1:n
    pr(R(i, :));
end

% --- proposer-DA and receiver-DA ---
acc = ones(n, n);
[po, poR, propP] = da(P, rankR, acc);
[roR, ro, propR] = da(R, rankP, acc);
% roR(r) = proposer matched to r in
% receiver-DA; ro(p) = receiver of p
printda(po, poR, propP, rankP, rankR, n);
printda(ro, roR, propR, rankP, rankR, n);
wpo = welfare(po, rankP, rankR, 2);
wro = welfare(ro, rankP, rankR, 2);

% --- enumerate all matchings ---
% Perms(t, p) = receiver of p in
% matching t; vectorised blocking
% count over all 40320 rows.
Perms = perms(1:n);
M = size(Perms, 1);
% invPerms(t, r) = proposer matched
% to r in matching t: the position
% of r in row t, i.e. sort index
[sortedPerms, invPerms] = sort(Perms, 2);
block = zeros(M, 1);
sumP = zeros(M, 1);
sumR = zeros(M, 1);
for p = 1:n
    sumP = sumP + rankP(p ...
        + (Perms(:, p) - 1) * n);
    sumR = sumR + rankR(Perms(:, p) ...
        + (p - 1) * n);
end
for p = 1:n
    curP = rankP(p + (Perms(:, p) - 1) * n);
    for r = 1:n
        curR = rankR(r ...
            + (invPerms(:, r) - 1) * n);
        block = block + (rankP(p, r) < curP ...
            & rankR(r, p) < curR);
    end
end
stableIdx = find(block == 0);
nStable = numel(stableIdx);
Wvec = welfvec(Perms, rankP, rankR, 2);
[maxW, maxIdx] = max(Wvec);
bestStableW = max(Wvec(stableIdx));
worstStableW = min(Wvec(stableIdx));
[egalSum, egalRel] = min( ...
    sumP(stableIdx) + sumR(stableIdx));
[sexGap, sexRel] = min(abs( ...
    sumP(stableIdx) - sumR(stableIdx)));
pr([M nStable maxW maxW / bestStableW ...
    maxW / worstStableW egalSum sexGap]);
[~, ord] = sort(Wvec(stableIdx));
for i = 1:nStable
    t = stableIdx(ord(i));
    pr([Perms(t, :) Wvec(t) sumP(t) ...
        sumR(t)]);
end
pr(Perms(maxIdx, :));
pr(block(maxIdx));
pr(Perms(stableIdx(egalRel), :));
pr(Perms(stableIdx(sexRel), :));

% --- utility curvature sweep ---
gammas = [0.5 1 1.5 2 3];
for i = 1:numel(gammas)
    Wg = welfvec(Perms, rankP, rankR, ...
        gammas(i));
    mw = max(Wg);
    bs = max(Wg(stableIdx));
    ws = min(Wg(stableIdx));
    pr([gammas(i) mw bs ws mw / bs ...
        mw / ws]);
end

% --- receiver 1 truncation ---
truncRank = zeros(1, n);
for k = 1:n
    accK = ones(n, n);
    for j = k + 1:n
        accK(1, R(1, j)) = 0;
    end
    [mK, ~, propK] = da(P, rankR, accK);
    partner = 0;
    tr = n + 1;
    for p = 1:n
        if mK(p) == 1
            partner = p;
            tr = rankR(1, p);
        end
    end
    truncRank(k) = tr;
    pr([k partner tr propK ...
        sum(mK > 0) mK]);
end

% --- short proposer lists ---
shortBlock = zeros(1, n);
for k = 1:n
    Pk = zeros(n, k);
    Pk(:, :) = P(:, 1:k);
    [mK, mKR, propK] = da(Pk, rankR, acc);
    matched = mK > 0;
    bp = 0;
    for p = 1:n
        if mK(p) > 0
            cur = rankP(p, mK(p));
        else
            cur = n + 1;
        end
        for r = 1:n
            if rankP(p, r) < cur ...
                    && (mKR(r) == 0 ...
                    || rankR(r, p) ...
                    < rankR(r, mKR(r)))
                bp = bp + 1;
            end
        end
    end
    shortBlock(k) = bp;
    prankSum = 0;
    rrankSum = 0;
    for p = 1:n
        if mK(p) > 0
            prankSum = prankSum ...
                + rankP(p, mK(p));
            rrankSum = rrankSum ...
                + rankR(mK(p), p);
        end
    end
    nm = sum(matched);
    pr([k nm propK bp prankSum / nm ...
        rrankSum / nm mK]);
end

% --- strategy-proofness, exhaustive
% in a 6x6 market: every report of
% every agent, others truthful ---
nS = 5;
PS = [2 3 5 1 4;
      4 2 3 1 5;
      2 3 1 5 4;
      3 1 2 4 5;
      1 5 3 4 2];
RS = [5 4 3 2 1;
      5 2 1 3 4;
      1 4 5 2 3;
      1 3 4 5 2;
      4 5 1 2 3];
rankPS = rankmat(PS);
rankRS = rankmat(RS);
accS = ones(nS, nS);
reports = perms(1:nS);
nReports = size(reports, 1);
[baseS, ~, ~] = da(PS, rankRS, accS);
pr([nS nReports]);
for i = 1:nS
    pr(PS(i, :));
end
for i = 1:nS
    pr(RS(i, :));
end
pr(baseS);
propProfit = 0;
for p = 1:nS
    baseRank = rankPS(p, baseS(p));
    bestRank = nS + 1;
    profit = 0;
    for t = 1:nReports
        Pdev = PS;
        Pdev(p, :) = reports(t, :);
        [mDev, ~, ~] = da(Pdev, rankRS, accS);
        rk = rankPS(p, mDev(p));
        if rk < bestRank
            bestRank = rk;
        end
        if rk < baseRank
            profit = profit + 1;
        end
    end
    propProfit = propProfit + profit;
    pr([p baseRank bestRank profit]);
end
recvProfit = 0;
for r = 1:nS
    basePartner = 0;
    for p = 1:nS
        if baseS(p) == r
            basePartner = p;
        end
    end
    baseRank = rankRS(r, basePartner);
    bestRank = nS + 1;
    profit = 0;
    for t = 1:nReports
        rankDev = rankRS;
        rankDev(r, reports(t, :)) = 1:nS;
        [mDev, ~, ~] = da(PS, rankDev, accS);
        partner = 0;
        for p = 1:nS
            if mDev(p) == r
                partner = p;
            end
        end
        rk = rankRS(r, partner);
        if rk < bestRank
            bestRank = rk;
        end
        if rk < baseRank
            profit = profit + 1;
        end
    end
    recvProfit = recvProfit + profit;
    pr([r baseRank bestRank profit]);
end

% --- rural hospitals ---
D = 7;
H = 3;
quota = [3 2 2];
% doctor acceptable lists, 0-padded
DP = [2 3 0;
      3 1 2;
      2 3 1;
      3 2 0;
      3 2 1;
      3 2 0;
      3 2 0];
% hospital acceptable lists, 0-padded
HP = [1 3 5 4 7 0 0;
      2 6 3 1 5 0 0;
      3 1 2 6 4 0 0];
rankD = 99 * ones(D, H);
for d = 1:D
    for j = 1:H
        if DP(d, j) > 0
            rankD(d, DP(d, j)) = j;
        end
    end
end
rankH = 99 * ones(H, D);
for h = 1:H
    for j = 1:D
        if HP(h, j) > 0
            rankH(h, HP(h, j)) = j;
        end
    end
end
pr([D H]);
pr(quota);
for d = 1:D
    pr(DP(d, :));
end
for h = 1:H
    pr(HP(h, :));
end
[assignD, fillsD, propD] = da_many( ...
    DP, rankH, quota);
printrh(assignD, fillsD, propD, D, H);
[assignH, fillsH, propH] = da_hosp( ...
    HP, rankD, quota);
printrh(assignH, fillsH, propH, D, H);

% enumerate all assignments: digit
% 0 = unmatched, 1..H = hospital
totalRH = (H + 1) ^ D;
tt = (0:totalRH - 1)';
A = zeros(totalRH, D);
for d = 1:D
    A(:, d) = mod(floor(tt ...
        / (H + 1) ^ (d - 1)), H + 1);
end
fillsA = zeros(totalRH, H);
for h = 1:H
    fillsA(:, h) = sum(A == h, 2);
end
okRH = ones(totalRH, 1);
for h = 1:H
    okRH = okRH & (fillsA(:, h) ...
        <= quota(h));
end
for d = 1:D
    a = A(:, d);
    okRH = okRH & (a == 0 ...
        | (rankD(d + (max(a, 1) - 1) * D) ...
        < 99 & rankH(max(a, 1) ...
        + (d - 1) * H) < 99));
end
blockRH = zeros(totalRH, 1);
for d = 1:D
    a = A(:, d);
    curRank = rankD(d ...
        + (max(a, 1) - 1) * D);
    curRank(a == 0) = 99;
    for h = 1:H
        if rankD(d, h) < 99 ...
                && rankH(h, d) < 99
            worst = zeros(totalRH, 1);
            for d2 = 1:D
                worst = max(worst, ...
                    (A(:, d2) == h) ...
                    * rankH(h, d2));
            end
            wantsD = rankD(d, h) < curRank ...
                & a ~= h;
            wantsH = fillsA(:, h) ...
                < quota(h) ...
                | rankH(h, d) < worst;
            blockRH = blockRH ...
                | (wantsD & wantsH);
        end
    end
end
stableRH = A(okRH & blockRH == 0, :);
stableRH = sortrows(stableRH);
nStableRH = size(stableRH, 1);
pr([nStableRH totalRH]);
for i = 1:nStableRH
    pr(stableRH(i, :));
end
commonFills = zeros(1, H);
for h = 1:H
    commonFills(h) = sum( ...
        stableRH(1, :) == h);
end
pr(commonFills);
pr(stableRH(1, :) == 0);
pr(commonFills < quota);

% --- couples: no stable matching ---
pairsA = [4 2; 2 4; 2 3];
pairsB = [1 3; 3 4; 1 2];
singlePref = [4 1 2 3];
hospPref = [1 4 2 3 5;
            5 3 4 2 1;
            4 3 5 2 1;
            2 1 4 3 5];
rankS = zeros(1, 5);
for j = 1:4
    rankS(singlePref(j)) = j;
end
rankS(5) = 5;
rankHosp = rankmat(hospPref);
for i = 1:3
    pr(pairsA(i, :));
end
for i = 1:3
    pr(pairsB(i, :));
end
pr(singlePref);
for h = 1:4
    pr(hospPref(h, :));
end
% assignments of 5 doctors to
% 0..4 (0 unmatched), vectorised
totalC = 5 ^ 5;
tt = (0:totalC - 1)';
Ac = zeros(totalC, 5);
for d = 1:5
    Ac(:, d) = mod(floor(tt ...
        / 5 ^ (d - 1)), 5);
end
okC = ones(totalC, 1);
for h = 1:4
    okC = okC & (sum(Ac == h, 2) <= 1);
end
okC = okC & ((Ac(:, 1) == 0) ...
    == (Ac(:, 2) == 0));
okC = okC & ((Ac(:, 3) == 0) ...
    == (Ac(:, 4) == 0));
okA = (Ac(:, 1) == 0 & Ac(:, 2) == 0);
okB = (Ac(:, 3) == 0 & Ac(:, 4) == 0);
rankA = 4 * ones(totalC, 1);
rankB = 4 * ones(totalC, 1);
for i = 1:3
    hitA = Ac(:, 1) == pairsA(i, 1) ...
        & Ac(:, 2) == pairsA(i, 2);
    okA = okA | hitA;
    rankA(hitA) = i;
    hitB = Ac(:, 3) == pairsB(i, 1) ...
        & Ac(:, 4) == pairsB(i, 2);
    okB = okB | hitB;
    rankB(hitB) = i;
end
okC = okC & okA & okB;
% assignee of each hospital, 0 vacant
invC = zeros(totalC, 4);
for h = 1:4
    for d = 1:5
        invC(:, h) = invC(:, h) ...
            + d * (Ac(:, d) == h);
    end
end
% cap: non-injective rows are
% filtered out later, but their
% assignee sums must stay in range
invC = min(invC, 5);
blockC = zeros(totalC, 1);
% single blocks with hospital h
curS = rankS(max(Ac(:, 5), 1))';
curS(Ac(:, 5) == 0) = 5;
for h = 1:4
    assignee = invC(:, h);
    rankAssignee = rankHosp(h ...
        + (max(assignee, 1) - 1) * 4);
    rankAssignee(assignee == 0) = 99;
    blockC = blockC + (rankS(h) < curS ...
        & Ac(:, 5) ~= h ...
        & rankHosp(h, 5) < rankAssignee);
end
% couple blocks with an acceptable
% pair it prefers to its current one
blockC = blockC + coupleblocks( ...
    pairsA, rankA, invC, rankHosp, 1, 2);
blockC = blockC + coupleblocks( ...
    pairsB, rankB, invC, rankHosp, 3, 4);
irIdx = find(okC);
irBlocks = blockC(irIdx);
nIR = numel(irIdx);
nStableC = sum(irBlocks == 0);
minBlock = min(irBlocks);
pr([nIR nStableC minBlock ...
    sum(irBlocks == minBlock) ...
    max(irBlocks) mean(irBlocks)]);
histC = zeros(1, 11);
for b = 0:10
    histC(b + 1) = sum(irBlocks == b);
end
pr(histC);
minRows = sortrows(Ac(irIdx( ...
    irBlocks == minBlock), :));
pr(minRows(1, :));

% --- scaling: hash-key random
% preferences, proposer advantage ---
sizes = [8 16 32 64 128];
repsVec = [40 40 24 12 6];
scalePrank = zeros(1, 5);
scaleRrank = zeros(1, 5);
for s = 1:5
    nn = sizes(s);
    reps = repsVec(s);
    totProp = 0;
    totRrank = 0;
    for rep = 1:reps
        Pp = hashprefs(nn, rep, 0);
        Rp = hashprefs(nn, rep, 1);
        rRp = rankmat(Rp);
        [mm, ~, pp] = da(Pp, rRp, ...
            ones(nn, nn));
        totProp = totProp + pp;
        totRrank = totRrank + sum( ...
            rRp(mm + (0:nn - 1) * nn));
    end
    meanProp = totProp / reps;
    meanPrank = meanProp / nn;
    meanRrank = totRrank / reps / nn;
    scalePrank(s) = meanPrank;
    scaleRrank(s) = meanRrank;
    pr([nn reps meanProp meanPrank ...
        meanRrank log(nn) nn / log(nn) ...
        meanPrank / log(nn) ...
        meanRrank / (nn / log(nn))]);
end

% --- flags ---
pr(double(sum(rankP((1:n) ...
    + (po - 1) * n)) ...
    < sum(rankP((1:n) + (ro - 1) * n)) ...
    && sum(rankR((1:n) ...
    + (roR - 1) * n)) ...
    < sum(rankR((1:n) ...
    + (poR - 1) * n))));
pr(double(nStable == 6 ...
    && wpo == bestStableW ...
    && wro < wpo));
pr(double(maxW / bestStableW > 1.05 ...
    && block(maxIdx) == 3));
pr(double(truncRank(2) < rankR(1, 2) ...
    && truncRank(8) == rankR(1, 2)));
pr(double(shortBlock(2) > 0 ...
    && shortBlock(3) == 0));
pr(double(propProfit == 0 ...
    && recvProfit > 0));
pr(double(isequal(fillsD, fillsH) ...
    && isequal(assignD == 0, ...
    assignH == 0) && nStableRH == 3));
pr(double(nStableC == 0 ...
    && abs(scalePrank(5) / log(128) - 1) ...
    < 0.15 && abs(scaleRrank(5) ...
    / (128 / log(128)) - 1) < 0.15));

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end

function Rk = rankmat(pref)
    % Rk(i, j) = rank of partner j in
    % row i: the position of j in the
    % row, i.e. the sort index.  (The
    % indexed-assignment form
    % Rk(idx) = repmat(1:m, n, 1) is
    % NOT used: it misassigns in this
    % interpreter, a semantic gap the
    % witness caught.)
    [sortedPref, Rk] = sort(pref, 2);
end

function [partnerP, partnerR, proposals] ...
        = da(Ppref, Rrank, Racc)
    % Deferred acceptance, proposers
    % propose down Ppref rows (0 pads
    % an incomplete list); receiver r
    % rejects p outright if
    % Racc(r, p) = 0, else holds the
    % best offer by Rrank.
    nP = size(Ppref, 1);
    nR = size(Rrank, 1);
    partnerP = zeros(1, nP);
    partnerR = zeros(1, nR);
    nxt = ones(1, nP);
    listLen = size(Ppref, 2);
    queue = zeros(1, nP * (nR + 1));
    queue(1:nP) = 1:nP;
    head = 1;
    tail = nP;
    proposals = 0;
    while head <= tail
        p = queue(head);
        head = head + 1;
        if nxt(p) <= listLen ...
                && Ppref(p, nxt(p)) > 0
            r = Ppref(p, nxt(p));
            nxt(p) = nxt(p) + 1;
            proposals = proposals + 1;
            if Racc(r, p) == 0
                tail = tail + 1;
                queue(tail) = p;
            elseif partnerR(r) == 0
                partnerR(r) = p;
                partnerP(p) = r;
            elseif Rrank(r, p) ...
                    < Rrank(r, partnerR(r))
                old = partnerR(r);
                partnerP(old) = 0;
                tail = tail + 1;
                queue(tail) = old;
                partnerR(r) = p;
                partnerP(p) = r;
            else
                tail = tail + 1;
                queue(tail) = p;
            end
        end
    end
end

function w = welfare(m, rankP, rankR, g)
    n = numel(m);
    w = 0;
    for p = 1:n
        w = w + (n + 1 - rankP(p, m(p))) ^ g ...
            + (n + 1 - rankR(m(p), p)) ^ g;
    end
end

function W = welfvec(Perms, rankP, rankR, g)
    n = size(Perms, 2);
    W = zeros(size(Perms, 1), 1);
    for p = 1:n
        W = W + (n + 1 - rankP(p ...
            + (Perms(:, p) - 1) * n)) .^ g ...
            + (n + 1 - rankR(Perms(:, p) ...
            + (p - 1) * n)) .^ g;
    end
end

function printda(m, mR, proposals, ...
        rankP, rankR, n)
    pr(m);
    pr(mR);
    prankVec = rankP((1:n) + (m - 1) * n);
    % receiver rank vector by receiver:
    % rankR(r, mR(r))
    rrankVec = rankR((1:n) ...
        + (mR - 1) * n);
    pr([proposals mean(prankVec) ...
        mean(rrankVec) sum(prankVec) ...
        sum(rrankVec) ...
        welfare(m, rankP, rankR, 2)]);
    pr(prankVec);
    pr(rrankVec);
end

function printrh(assign, fills, ...
        proposals, D, H)
    pr(assign);
    pr(fills);
    pr([proposals sum(assign == 0)]);
    for h = 1:H
        pr(double(assign == h));
    end
end

function [assign, fills, proposals] ...
        = da_many(DP, rankH, quota)
    % Doctors propose; hospital h
    % holds up to quota(h) best
    % acceptable doctors so far.
    D = size(DP, 1);
    H = numel(quota);
    assign = zeros(1, D);
    held = zeros(H, D);
    fills = zeros(1, H);
    nxt = ones(1, D);
    queue = zeros(1, D * (H + 1));
    queue(1:D) = 1:D;
    head = 1;
    tail = D;
    proposals = 0;
    while head <= tail
        d = queue(head);
        head = head + 1;
        if nxt(d) <= H && DP(d, nxt(d)) > 0
            h = DP(d, nxt(d));
            nxt(d) = nxt(d) + 1;
            proposals = proposals + 1;
            if rankH(h, d) >= 99
                tail = tail + 1;
                queue(tail) = d;
            else
                fills(h) = fills(h) + 1;
                held(h, fills(h)) = d;
                assign(d) = h;
                if fills(h) > quota(h)
                    worstPos = 1;
                    for j = 2:fills(h)
                        if rankH(h, held(h, j)) ...
                                > rankH(h, ...
                                held(h, worstPos))
                            worstPos = j;
                        end
                    end
                    worst = held(h, worstPos);
                    held(h, worstPos) = ...
                        held(h, fills(h));
                    held(h, fills(h)) = 0;
                    fills(h) = fills(h) - 1;
                    assign(worst) = 0;
                    tail = tail + 1;
                    queue(tail) = worst;
                end
            end
        end
    end
end

function [assign, fills, proposals] ...
        = da_hosp(HP, rankD, quota)
    % Hospitals propose down their
    % lists until quota tentatively
    % filled; doctors hold the best
    % acceptable offer so far.
    H = size(HP, 1);
    D = size(HP, 2);
    assign = zeros(1, D);
    fills = zeros(1, H);
    nxt = ones(1, H);
    proposals = 0;
    active = 1;
    while active
        active = 0;
        for h = 1:H
            while fills(h) < quota(h) ...
                    && nxt(h) <= D ...
                    && HP(h, nxt(h)) > 0
                d = HP(h, nxt(h));
                nxt(h) = nxt(h) + 1;
                proposals = proposals + 1;
                active = 1;
                if rankD(d, h) < 99
                    if assign(d) == 0
                        assign(d) = h;
                        fills(h) = fills(h) + 1;
                    elseif rankD(d, h) ...
                            < rankD(d, assign(d))
                        old = assign(d);
                        fills(old) = fills(old) - 1;
                        assign(d) = h;
                        fills(h) = fills(h) + 1;
                    end
                end
            end
        end
    end
end

function bc = coupleblocks(pairs, ...
        curRank, invC, rankHosp, d1, d2)
    % Blocking coalitions of one
    % couple over all assignments:
    % target pair preferred to current
    % and each hospital prefers the
    % incoming member to its current
    % assignee (or is vacant).
    bc = zeros(size(invC, 1), 1);
    for i = 1:size(pairs, 1)
        h1 = pairs(i, 1);
        h2 = pairs(i, 2);
        a1 = invC(:, h1);
        rankA1 = rankHosp(h1 ...
            + (max(a1, 1) - 1) * 4);
        rankA1(a1 == 0) = 99;
        a2 = invC(:, h2);
        rankA2 = rankHosp(h2 ...
            + (max(a2, 1) - 1) * 4);
        rankA2(a2 == 0) = 99;
        % <= not <: a member who stays
        % at his current hospital is
        % already acceptable to it
        bc = bc + (i < curRank ...
            & rankHosp(h1, d1) <= rankA1 ...
            & rankHosp(h2, d2) <= rankA2);
    end
end

function Pp = hashprefs(nn, rep, side)
    % Deterministic hash-key random
    % preferences: integer keys from
    % (agent, partner, rep, side),
    % two xorshift32 rounds, sort
    % each row.  Same keys in the
    % witness; the DA there is
    % round-based, not queue-based.
    I = (1:nn)';
    J = 1:nn;
    keys = mod(374761393 * I ...
        + 668265263 * J ...
        + 2246822519 * rep ...
        + 3266489917 * side, 4294967296);
    x = uint32(keys);
    for round = 1:2
        x = bitxor(x, bitshift(x, 13));
        x = bitxor(x, bitshift(x, -17));
        x = bitxor(x, bitshift(x, 5));
        x = bitxor(x, uint32(2654435769));
    end
    [sortedKeys, Pp] = sort(x, 2);
end
