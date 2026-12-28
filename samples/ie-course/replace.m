% Engineering-economy replacement analysis:
% defender versus challenger, economic service
% life, marginal costs, and the sunk-cost trap.
%
% The course set prices projects in bayesdec.m
% (NPV only as a unit) and tracks project cost in
% evm.m, but nowhere does it do engineering
% economy: no equivalent annual cost, no economic
% service life, no defender-challenger comparison.
% This workflow is the absent one.
%
% Method, after Blank and Tarquin, Engineering
% Economy, ch. 11 (replacement analysis), and
% Sullivan, Wicks and Koelling, Engineering
% Economy, ch. 9: before-tax, MARR i, outsider
% viewpoint, repeatability assumed for the
% challenger (each replacement cycle identical,
% so unequal lives compare by equivalent annual
% cost, EAC, not by present worth over one life).
%
% Instance, constructed for this workflow
% (synthetic, not measured from a real plant):
% an existing machine (the defender) can be kept
% up to 6 more years; a new machine (the
% challenger) costs P_c now and can be kept up
% to 12 years.  Salvage (market) values and
% annual operating and maintenance (O&M) costs
% are the vectors below; O&M is paid at each
% year end, salvage received at the year end of
% disposal.  The defender's current market value
% is MV0; its book value is higher, and the
% difference is a sunk cost that no correct
% analysis may charge to keeping it.  MARR
% i = 0.10 throughout except the sensitivity and
% break-even blocks.  All money in currency
% units, no tax, no inflation (constant-worth
% dollars, so i is a real MARR).
%
% Formulas.  Challenger kept n years:
%   PW(n) = P_c - S(n)/(1+i)^n
%           + sum_{t=1..n} OM(t)/(1+i)^t,
%   EAC(n) = PW(n) * (A/P,i,n),
%   (A/P,i,n) = i(1+i)^n / ((1+i)^n - 1)
% (capital recovery factor).  The economic
% service life (ESL) is argmin_n EAC(n) and
% EAC* = min_n EAC(n); under repeatability the
% challenger chain is a perpetuity of EAC* per
% year, present worth EAC*/i at any cycle start.
% Defender marginal cost of year k (the cost of
% keeping it one more year, outsider viewpoint:
% the defender is "bought" today for MV0):
%   MC(k) = (MV(k-1) - MV(k)) + i*MV(k-1)
%           + OM_d(k),
% loss in market value plus forgone interest on
% the value tied up plus that year's O&M.  Keep
% the defender while MC(k) < EAC*, replace
% before the first year with MC(k) > EAC*.
% Strategy "keep k years, then challenger chain
% forever", present worth of cost from today:
%   PWstrat(k) = sum_{t=1..k} OM_d(t)/(1+i)^t
%                - MV(k)/(1+i)^k
%                + (EAC*/i)/(1+i)^k,
% with PWstrat(0) = -MV0 + EAC*/i (sell today).
% The marginal rule and the strategy table are
% the same statement:
%   PWstrat(k) - PWstrat(k-1)
%       = (MC(k) - EAC*) / (1+i)^k,
% which the witness certifies exactly.
%
% Blocks printed, in order, one value per line,
% %.10g:
%   header: i, P_c, MV0, book value, sunk cost
%     (book - MV0), defender max years, challenger
%     max years;
%   challenger table, n = 1..12: n, salvage S(n),
%     O&M(n), PW(n), (A/P,i,n), EAC(n);
%   ESL block: ESL, EAC*, EAC(ESL-1), EAC(ESL+1),
%     EAC(12) (forced physical life), penalty
%     EAC(12)-EAC*, penalty percent of EAC*;
%   defender marginal-cost table, k = 1..6: k,
%     MV(k-1), MV(k), loss in value, forgone
%     interest i*MV(k-1), O&M_d(k), MC(k),
%     MC(k)-EAC*, keep flag (1 if MC(k) < EAC*);
%   strategy table, k = 0..6: k, PWstrat(k),
%     excess over the best strategy, equivalent
%     annual cost i*PWstrat(k);
%   decision: optimal keep years k*, PWstrat(k*),
%     saving against replacing now,
%     PWstrat(0)-PWstrat(k*);
%   defender EAC by remaining life, outsider
%     viewpoint (first cost MV0), n = 1..6: n,
%     PW, EAC; then its minimum and argmin (the
%     n = 1 row equals MC(1): keeping one year
%     and selling is exactly the marginal cost);
%   the sunk-cost trap: defender EAC by remaining
%     life with the book value wrongly charged as
%     first cost, n = 1..6: n, EAC_wrong; then
%     its minimum, argmin, wrong-decision flag
%     (1 if min EAC_wrong > EAC*, i.e. the book
%     analysis says replace now), and the present
%     worth that wrong decision throws away,
%     PWstrat(0)-PWstrat(k*);
%   MARR sensitivity, i in [0.05 0.08 0.10 0.12
%     0.15 0.20]: i, ESL, EAC*, k* (argmin of
%     PWstrat over k = 0..6 at that i),
%     PWstrat(k*), PWstrat(0);
%   break-evens by bisection: the MARR at which
%     MC(3) = EAC* (keeping the third year stops
%     paying below it), the MARR at which
%     MC(4) = EAC*, the challenger first cost
%     P* at which EAC* = MC(1) (replace now pays
%     below it), and the challenger O&M scale
%     s* at which EAC* = MC(1); per break-even:
%     the solved value, the two sides that meet
%     (one value where they are equal by
%     construction: EAC*), and the ESL there.
%     First two rows print i*, MC(k), EAC*, ESL;
%     last two print P* (resp. s*), EAC*, ESL.

i = 0.10;
P_c = 46000;
MV0 = 14000;
book = 26000;
salv_c = [34000 27000 21000 16000 12000 9000 ...
          6500 4500 3000 2000 1200 600];
om_c = [5000 5600 6300 7100 8000 9000 ...
        10100 11300 12600 14000 15500 17100];
mv_d = [11000 8500 6200 4200 2600 1200];
om_d = [9500 10800 12300 14000 15900 18000];

fprintf('%.10g\n', i);
fprintf('%.10g\n', P_c);
fprintf('%.10g\n', MV0);
fprintf('%.10g\n', book);
fprintf('%.10g\n', book - MV0);
fprintf('%.10g\n', length(mv_d));
fprintf('%.10g\n', length(salv_c));

% --- challenger: EAC by life, economic life -----
tab_c = eac_table(P_c, salv_c, om_c, i);
for n = 1:12
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', salv_c(n));
    fprintf('%.10g\n', om_c(n));
    fprintf('%.10g\n', tab_c(n, 1));
    fprintf('%.10g\n', tab_c(n, 2));
    fprintf('%.10g\n', tab_c(n, 3));
end
[estar, esl] = min(tab_c(:, 3));
fprintf('%.10g\n', esl);
fprintf('%.10g\n', estar);
fprintf('%.10g\n', tab_c(esl - 1, 3));
fprintf('%.10g\n', tab_c(esl + 1, 3));
fprintf('%.10g\n', tab_c(12, 3));
fprintf('%.10g\n', tab_c(12, 3) - estar);
fprintf('%.10g\n', 100 * (tab_c(12, 3) / estar - 1));

% --- defender marginal costs ---------------------
mvs = [MV0 mv_d];
mc = zeros(1, 6);
for k = 1:6
    loss = mvs(k) - mvs(k + 1);
    forgone = i * mvs(k);
    mc(k) = loss + forgone + om_d(k);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', mvs(k));
    fprintf('%.10g\n', mvs(k + 1));
    fprintf('%.10g\n', loss);
    fprintf('%.10g\n', forgone);
    fprintf('%.10g\n', om_d(k));
    fprintf('%.10g\n', mc(k));
    fprintf('%.10g\n', mc(k) - estar);
    fprintf('%.10g\n', double(mc(k) < estar));
end

% --- strategies: keep k years, then chain --------
pwstrat = zeros(1, 7);
for k = 0:6
    pwstrat(k + 1) = pw_strategy(k, om_d, mvs, ...
                                 estar, i);
end
[pwbest, kidx] = min(pwstrat);
kstar = kidx - 1;
for k = 0:6
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', pwstrat(k + 1));
    fprintf('%.10g\n', pwstrat(k + 1) - pwbest);
    fprintf('%.10g\n', i * pwstrat(k + 1));
end
fprintf('%.10g\n', kstar);
fprintf('%.10g\n', pwbest);
fprintf('%.10g\n', pwstrat(1) - pwbest);

% --- defender EAC, outsider viewpoint ------------
tab_d = eac_table(MV0, mv_d, om_d, i);
for n = 1:6
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', tab_d(n, 1));
    fprintf('%.10g\n', tab_d(n, 3));
end
[dmin, darg] = min(tab_d(:, 3));
fprintf('%.10g\n', dmin);
fprintf('%.10g\n', darg);

% --- the sunk-cost trap: book value as cost ------
tab_w = eac_table(book, mv_d, om_d, i);
for n = 1:6
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', tab_w(n, 3));
end
[wmin, warg] = min(tab_w(:, 3));
fprintf('%.10g\n', wmin);
fprintf('%.10g\n', warg);
fprintf('%.10g\n', double(wmin > estar));
fprintf('%.10g\n', pwstrat(1) - pwbest);

% --- MARR sensitivity ----------------------------
for ii = [0.05 0.08 0.10 0.12 0.15 0.20]
    t2 = eac_table(P_c, salv_c, om_c, ii);
    [e2, esl2] = min(t2(:, 3));
    pw2 = zeros(1, 7);
    for k = 0:6
        pw2(k + 1) = pw_strategy(k, om_d, mvs, e2, ii);
    end
    [b2, idx2] = min(pw2);
    fprintf('%.10g\n', ii);
    fprintf('%.10g\n', esl2);
    fprintf('%.10g\n', e2);
    fprintf('%.10g\n', idx2 - 1);
    fprintf('%.10g\n', b2);
    fprintf('%.10g\n', pw2(1));
end

% --- break-evens by bisection --------------------
% MARR where MC(k) = EAC*(i), k = 3 then k = 4.
for k = [3 4]
    lo = 0.01;
    hi = 0.30;
    flo = mc_at(k, mvs, om_d, lo) ...
        - min_eac(P_c, salv_c, om_c, lo);
    for it = 1:80
        mid = (lo + hi) / 2;
        fm = mc_at(k, mvs, om_d, mid) ...
            - min_eac(P_c, salv_c, om_c, mid);
        if (flo > 0) == (fm > 0)
            lo = mid;
            flo = fm;
        else
            hi = mid;
        end
    end
    istar = (lo + hi) / 2;
    t3 = eac_table(P_c, salv_c, om_c, istar);
    [e3, esl3] = min(t3(:, 3));
    fprintf('%.10g\n', istar);
    fprintf('%.10g\n', mc_at(k, mvs, om_d, istar));
    fprintf('%.10g\n', e3);
    fprintf('%.10g\n', esl3);
end
% Challenger first cost P* where EAC* = MC(1).
lo = 20000;
hi = P_c;
flo = min_eac(lo, salv_c, om_c, i) - mc(1);
for it = 1:80
    mid = (lo + hi) / 2;
    fm = min_eac(mid, salv_c, om_c, i) - mc(1);
    if (flo > 0) == (fm > 0)
        lo = mid;
        flo = fm;
    else
        hi = mid;
    end
end
pstar = (lo + hi) / 2;
t4 = eac_table(pstar, salv_c, om_c, i);
[e4, esl4] = min(t4(:, 3));
fprintf('%.10g\n', pstar);
fprintf('%.10g\n', e4);
fprintf('%.10g\n', esl4);
% Challenger O&M scale s* where EAC* = MC(1).
lo = 0.5;
hi = 1;
flo = min_eac(P_c, salv_c, lo * om_c, i) - mc(1);
for it = 1:80
    mid = (lo + hi) / 2;
    fm = min_eac(P_c, salv_c, mid * om_c, i) - mc(1);
    if (flo > 0) == (fm > 0)
        lo = mid;
        flo = fm;
    else
        hi = mid;
    end
end
sstar = (lo + hi) / 2;
t5 = eac_table(P_c, salv_c, sstar * om_c, i);
[e5, esl5] = min(t5(:, 3));
fprintf('%.10g\n', sstar);
fprintf('%.10g\n', e5);
fprintf('%.10g\n', esl5);

function A = eac_table(P, salv, om, i)
    % Rows n = 1..length(salv): PW(n), (A/P,i,n),
    % EAC(n) for first cost P, salvage salv(n) and
    % year-end O&M om(1..n).
    N = length(salv);
    A = zeros(N, 3);
    for n = 1:N
        pw = P - salv(n) / (1 + i) ^ n ...
            + sum(om(1:n) ./ (1 + i) .^ (1:n));
        crf = i * (1 + i) ^ n / ((1 + i) ^ n - 1);
        A(n, 1) = pw;
        A(n, 2) = crf;
        A(n, 3) = pw * crf;
    end
end

function e = min_eac(P, salv, om, i)
    % EAC* = min over lives of EAC(n).
    A = eac_table(P, salv, om, i);
    e = min(A(:, 3));
end

function m = mc_at(k, mvs, om_d, i)
    % Defender marginal cost of year k at rate i;
    % mvs(1) is today's market value.
    m = (mvs(k) - mvs(k + 1)) + i * mvs(k) + om_d(k);
end

function pw = pw_strategy(k, om_d, mvs, estar, i)
    % Present worth of "keep defender k years,
    % then challenger chain (EAC* perpetuity)
    % forever"; k = 0 sells today for mvs(1).
    pw = -mvs(k + 1) / (1 + i) ^ k ...
        + (estar / i) / (1 + i) ^ k;
    if k > 0
        pw = pw + sum(om_d(1:k) ...
                      ./ (1 + i) .^ (1:k));
    end
end
