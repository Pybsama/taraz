% Engineering economy: mutually exclusive alternatives
% with unequal lives, and where the naive rules break.
%
% SYNTHETIC DATA (invented for teaching, labelled as
% such; units are thousand currency units, k).  Two
% machines do the same job; exactly one is bought.
%   A (small): first cost P = 100, net annual benefit
%     A = 38, salvage S = 10, life n = 4 years.
%   B (large): P = 180, A = 52, S = 20, n = 6 years.
% MARR (minimum attractive rate of return) = 10%/yr,
% tax rate 25% for the after-tax section, inflation 4%
% for the real-rate section.  Lives differ, so a raw
% NPV over each own life compares 4 years of service
% against 6; the honest comparisons are EUAW (annual
% worth) and NPV over the least-common-multiple horizon
% LCM(4,6) = 12 years with repeatability (each machine
% replaced like-for-like at end of life).
%
% Method in this script: closed-form annuity factors.
%   (P/A,r,n) = (1-(1+r)^-n)/r,  (A/P) = 1/(P/A),
%   (A/F,r,n) = r/((1+r)^n-1),
%   NPV = -P + A*(P/A) + S/(1+r)^n,
%   capital recovery CR = P*(A/P) - S*(A/F),
%   EUAW = A - CR = NPV*(A/P),
%   NPV over LCM = EUAW*(P/A,r,12).
% IRR by bisection on NPV(r) = 0 over [0,1]; discounted
% payback by cumulating discounted yearly cash flows
% with linear interpolation inside the crossing year;
% benefit-cost ratio = PV(benefits+salvage)/P.  The
% witness recomputes everything from explicit year-by-
% year cash-flow tables (LCM by literally repeating the
% machines), exact rational arithmetic at r = 1/10, and
% its own root bracketing -- no annuity formula shared.
%
% The structural traps, with numbers:
% (1) IRR and simple payback both rank A first (smaller
%     denominator, faster payback), yet B creates more
%     wealth: EUAW and LCM-NPV rank B first.  Ranking
%     mutually exclusive alternatives by IRR is wrong;
%     the incremental IRR of B-over-A (the crossover
%     rate where EUAWs tie) is the correct IRR-family
%     test, and it exceeds the MARR, so B.
% (2) Naive own-life NPV understates the gap because
%     it gives A only 4 years and B 6; LCM/EUAW fix it.
% (3) Project C, cash flow [-100, +230, -132] (a plant
%     with a large decommissioning cost in year 2), is
%     non-conventional: two sign changes, two IRRs
%     (exactly 10% and 20%), NPV negative below 10%,
%     positive between, negative above 20%.  "Accept
%     if IRR > MARR" is meaningless here; only the NPV
%     profile decides.  Roots are found in this script
%     by a sign scan plus bisection, not assumed.
%
% Sensitivity: EUAW of both machines over MARR from
% 0% to 30% (winner code: 1 = A, 2 = B, 0 = neither,
% i.e. best EUAW <= 0); B's annual benefit scaled
% 0.7..1.2 with the break-even benefit where EUAW_B
% ties EUAW_A; one-at-a-time +-20% tornado on B's P, A
% and S.  After-tax EUAW uses straight-line
% depreciation (P-S)/n, tax on (A - depreciation),
% salvage untaxed (book value = salvage).  Real rate
% from Fisher: (1+nominal)/(1+inflation)-1, EUAWs of
% the constant-dollar benefits at the real rate.
%
% Printed values, in order (170 numbers): marr; tax;
% inflation; LCM; per alternative P; A; S; n.  Then per
% alternative: i; NPV own life; EUAW; CR; B/C ratio;
% simple payback; discounted payback; IRR; NPV over
% LCM; after-tax NPV; after-tax EUAW.  Then EUAW diff
% B-A; LCM-NPV diff B-A; IRR diff A-B; payback diff
% B-A; incremental (crossover) IRR; marr; winner code
% at marr.  Then project C: its 3 cash flows; per rate
% in 0:0.05:0.30 the rate and NPV_C; the two roots
% found by scan; NPV_C at each root.  Then per MARR in
% 0:0.025:0.30: rate; EUAW_A; EUAW_B; diff B-A; winner
% code.  Then per benefit scale in
% [0.7 0.8 0.9 1 1.1 1.2]: scale; scaled A_B; EUAW_B;
% diff vs EUAW_A.  Then break-even A_B; break-even
% scale; EUAW_B at break-even.  Then tornado for B,
% factors P, A, S in order: EUAW at -20%; EUAW at
% +20%; swing.  Then real rate; EUAW_A at real rate;
% EUAW_B at real rate; diff.  Finally residuals:
% max |EUAW-(A-CR)|; max |NPV_LCM - EUAW*(P/A,12)|;
% |NPV_C(root1)|+|NPV_C(root2)|.  One number per line,
% %.10g.

marr = 0.10;
tax = 0.25;
infl = 0.04;
lcmH = 12;
P = [100 180];
A = [38 52];
S = [10 20];
n = [4 6];

fprintf('%.10g\n', marr);
fprintf('%.10g\n', tax);
fprintf('%.10g\n', infl);
fprintf('%.10g\n', lcmH);
for i = 1:2
    fprintf('%.10g\n', P(i));
    fprintf('%.10g\n', A(i));
    fprintf('%.10g\n', S(i));
    fprintf('%.10g\n', n(i));
end

euawAll = zeros(1, 2);
npvLcmAll = zeros(1, 2);
irrAll = zeros(1, 2);
payAll = zeros(1, 2);
crAll = zeros(1, 2);
maxRes1 = 0;
maxRes2 = 0;
paLcm = (1 - (1 + marr)^(-lcmH)) / marr;
for i = 1:2
    r = marr;
    ni = n(i);
    pa = (1 - (1 + r)^(-ni)) / r;
    ap = 1 / pa;
    af = r / ((1 + r)^ni - 1);
    npv = -P(i) + A(i) * pa + S(i) * (1 + r)^(-ni);
    cr = P(i) * ap - S(i) * af;
    euaw = A(i) - cr;
    bcr = (A(i) * pa + S(i) * (1 + r)^(-ni)) / P(i);
    payback = P(i) / A(i);
    % Discounted payback, salvage in the final year.
    cum = -P(i);
    dpb = ni;
    found = 0;
    for t = 1:ni
        cf = A(i);
        if t == ni
            cf = cf + S(i);
        end
        disc = cf * (1 + r)^(-t);
        if found == 0 && cum + disc >= 0
            dpb = (t - 1) + (-cum) / disc;
            found = 1;
        end
        cum = cum + disc;
    end
    % IRR by bisection on NPV(r), bracket [0, 1].
    lo = 0;
    hi = 1;
    for it = 1:200
        mid = (lo + hi) / 2;
        paM = (1 - (1 + mid)^(-ni)) / mid;
        npvM = -P(i) + A(i) * paM + S(i) * (1 + mid)^(-ni);
        if npvM > 0
            lo = mid;
        else
            hi = mid;
        end
    end
    irr = (lo + hi) / 2;
    npvLcm = euaw * paLcm;
    % After tax: straight-line depreciation to salvage.
    depr = (P(i) - S(i)) / ni;
    aAt = A(i) - tax * (A(i) - depr);
    npvAt = -P(i) + aAt * pa + S(i) * (1 + r)^(-ni);
    euawAt = npvAt * ap;
    euawAll(i) = euaw;
    npvLcmAll(i) = npvLcm;
    irrAll(i) = irr;
    payAll(i) = payback;
    crAll(i) = cr;
    maxRes1 = max(maxRes1, abs(euaw - npv * ap));
    maxRes2 = max(maxRes2, abs(npvLcm - euaw * paLcm));
    fprintf('%.10g\n', i);
    fprintf('%.10g\n', npv);
    fprintf('%.10g\n', euaw);
    fprintf('%.10g\n', cr);
    fprintf('%.10g\n', bcr);
    fprintf('%.10g\n', payback);
    fprintf('%.10g\n', dpb);
    fprintf('%.10g\n', irr);
    fprintf('%.10g\n', npvLcm);
    fprintf('%.10g\n', npvAt);
    fprintf('%.10g\n', euawAt);
end

% Incremental / crossover rate: bisection on
% EUAW_B(r) - EUAW_A(r), bracket [0, 0.5].
lo = 0;
hi = 0.5;
for it = 1:200
    mid = (lo + hi) / 2;
    diffM = 0;
    for i = 1:2
        ni = n(i);
        if mid == 0
            eu = A(i) - (P(i) - S(i)) / ni;
        else
            paM = (1 - (1 + mid)^(-ni)) / mid;
            afM = mid / ((1 + mid)^ni - 1);
            eu = A(i) - (P(i) / paM - S(i) * afM);
        end
        if i == 1
            diffM = diffM - eu;
        else
            diffM = diffM + eu;
        end
    end
    if diffM > 0
        lo = mid;
    else
        hi = mid;
    end
end
incrIrr = (lo + hi) / 2;
winner = 0;
if max(euawAll) > 0
    if euawAll(2) > euawAll(1)
        winner = 2;
    else
        winner = 1;
    end
end
fprintf('%.10g\n', euawAll(2) - euawAll(1));
fprintf('%.10g\n', npvLcmAll(2) - npvLcmAll(1));
fprintf('%.10g\n', irrAll(1) - irrAll(2));
fprintf('%.10g\n', payAll(2) - payAll(1));
fprintf('%.10g\n', incrIrr);
fprintf('%.10g\n', marr);
fprintf('%.10g\n', winner);

% Project C: non-conventional cash flow, two IRRs.
cfC = [-100 230 -132];
for t = 1:3
    fprintf('%.10g\n', cfC(t));
end
for gi = 0:6
    r = gi * 0.05;
    npvC = cfC(1) + cfC(2) / (1 + r) + cfC(3) / (1 + r)^2;
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', npvC);
end
% Sign scan (offset grid so no sample lands on a root),
% then bisection on each sign change.
roots = zeros(1, 4);
nRoots = 0;
rPrev = 0.0003;
npvPrev = cfC(1) + cfC(2) / (1 + rPrev) ...
    + cfC(3) / (1 + rPrev)^2;
for gi = 1:400
    r = 0.0003 + gi * 0.001;
    npvC = cfC(1) + cfC(2) / (1 + r) + cfC(3) / (1 + r)^2;
    if npvPrev * npvC < 0
        lo = rPrev;
        hi = r;
        flo = npvPrev;
        for it = 1:200
            mid = (lo + hi) / 2;
            fm = cfC(1) + cfC(2) / (1 + mid) ...
                + cfC(3) / (1 + mid)^2;
            if flo * fm > 0
                lo = mid;
                flo = fm;
            else
                hi = mid;
            end
        end
        nRoots = nRoots + 1;
        roots(nRoots) = (lo + hi) / 2;
    end
    rPrev = r;
    npvPrev = npvC;
end
resC = 0;
for i = 1:2
    fprintf('%.10g\n', roots(i));
end
for i = 1:2
    r = roots(i);
    npvC = cfC(1) + cfC(2) / (1 + r) + cfC(3) / (1 + r)^2;
    resC = resC + abs(npvC);
    fprintf('%.10g\n', npvC);
end

% MARR sensitivity sweep.
for gi = 0:12
    r = gi * 0.025;
    eu = zeros(1, 2);
    for i = 1:2
        ni = n(i);
        if r == 0
            eu(i) = A(i) - (P(i) - S(i)) / ni;
        else
            pa = (1 - (1 + r)^(-ni)) / r;
            af = r / ((1 + r)^ni - 1);
            eu(i) = A(i) - (P(i) / pa - S(i) * af);
        end
    end
    w = 0;
    if max(eu) > 0
        if eu(2) > eu(1)
            w = 2;
        else
            w = 1;
        end
    end
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', eu(1));
    fprintf('%.10g\n', eu(2));
    fprintf('%.10g\n', eu(2) - eu(1));
    fprintf('%.10g\n', w);
end

% Benefit sensitivity for B and break-even benefit.
scales = [0.7 0.8 0.9 1 1.1 1.2];
for si = 1:6
    aB = A(2) * scales(si);
    euB = aB - crAll(2);
    fprintf('%.10g\n', scales(si));
    fprintf('%.10g\n', aB);
    fprintf('%.10g\n', euB);
    fprintf('%.10g\n', euB - euawAll(1));
end
aStar = euawAll(1) + crAll(2);
fprintf('%.10g\n', aStar);
fprintf('%.10g\n', aStar / A(2));
fprintf('%.10g\n', aStar - crAll(2));

% Tornado on B: P, A, S each -20% then +20%.
r = marr;
ni = n(2);
pa = (1 - (1 + r)^(-ni)) / r;
af = r / ((1 + r)^ni - 1);
for fi = 1:3
    eus = zeros(1, 2);
    for si = 1:2
        if si == 1
            f = 0.8;
        else
            f = 1.2;
        end
        pV = P(2);
        aV = A(2);
        sV = S(2);
        if fi == 1
            pV = P(2) * f;
        end
        if fi == 2
            aV = A(2) * f;
        end
        if fi == 3
            sV = S(2) * f;
        end
        eus(si) = aV - (pV / pa - sV * af);
    end
    fprintf('%.10g\n', eus(1));
    fprintf('%.10g\n', eus(2));
    fprintf('%.10g\n', abs(eus(2) - eus(1)));
end

% Real (inflation-adjusted) rate, Fisher relation.
rReal = (1 + marr) / (1 + infl) - 1;
euReal = zeros(1, 2);
for i = 1:2
    ni = n(i);
    paR = (1 - (1 + rReal)^(-ni)) / rReal;
    afR = rReal / ((1 + rReal)^ni - 1);
    euReal(i) = A(i) - (P(i) / paR - S(i) * afR);
end
fprintf('%.10g\n', rReal);
fprintf('%.10g\n', euReal(1));
fprintf('%.10g\n', euReal(2));
fprintf('%.10g\n', euReal(2) - euReal(1));

fprintf('%.10g\n', maxRes1);
fprintf('%.10g\n', maxRes2);
fprintf('%.10g\n', resC);
