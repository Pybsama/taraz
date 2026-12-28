% Work sampling (ratio-delay study) of a 5-operator
% cell: pilot study, sample-size design, a 10-day
% main study with a p-chart, standard time from the
% sampled productive proportion, and a before/after
% comparison after a kaizen change.
%
% SYNTHETIC DATA (invented for teaching, labelled as
% such).  Five mutually exclusive activity categories,
% in order: 1 productive machining, 2 setup,
% 3 material handling, 4 waiting for material/crane,
% 5 idle/personal.  An observer tours the cell at
% random times; each tour records all 5 operators
% once, so one round = 5 observations.  Observations
% are treated as independent Bernoulli draws for any
% one category (the standard textbook assumption;
% the note discusses why tours of the same operators
% strain it).
%
% Pilot: 120 observations.  Design target: estimate
% the productive proportion within absolute error
% eAbs = 0.03 at 95% confidence,
%   n = ceil(z^2 * p*(1-p) / eAbs^2),
% with p from the pilot, and also at the worst case
% p = 0.5 and for relative error eRel = 5% of p,
%   n = ceil(z^2 * (1-p) / (p * eRel^2)).
% The plan rounds up to whole tours: 22 rounds/day
% for 10 days = 110/day, 1100 observations.
%
% Main study: daily productive counts and units.
% A p-chart (pbar +/- 3*sqrt(pbar*(1-pbar)/110))
% flags day 7, a breakdown day.  Excluding it is
% shown, not hidden: the revised proportion rises,
% but the margin of error grows past the 0.03
% target because 110 observations were thrown away,
% so extra observations are owed.  Category totals
% over the 10 days must reconcile with the daily
% productive counts and with 1100.
%
% Standard time from sampling:
%   normal = totalOperatorMin * pProd * rating / units
%   standard = normal * (1 + allowance)
% The divisor convention normal/(1-allowance) is
% also printed; the two differ and mixing them up
% is a classic error.  Both the all-days and the
% day-7-excluded versions are computed, each with
% its own minutes and units.
%
% Tests: management claims idle is at most 10%
% (one-sided z test on the idle count); after a
% kaizen change a fresh 800-observation study is
% compared with the main study (pooled z for the
% test, unpooled SE for the difference interval).
% Sample size per group to detect a 5-point rise
% from 0.55 with 80% power is also computed.
% Observer cost: 9 minutes per round at wage/hour,
% against continuous observation of all 5 operators
% for all 10 shifts.
%
% Printed values, in order (218 numbers): per pilot
% category count, proportion, SE, Wald lo, Wald hi.
% Parameters eAbs, eRel, days, ops, roundsPerDay,
% shiftMin, rating, allow, claimIdle, tourMin, wage.
% Design: z95, pilot pProd, nAbs, nWorst, nRel,
% rounds needed, rounds/day needed, nPerDay, nMain,
% spare observations, Wilson lo/hi for pilot pProd.
% p-chart pbar, LCL, UCL; per day productive count,
% units, pDay, in-control flag.  Per main category
% count, proportion.  Main summary: pMain, SE, MOE,
% Wald lo/hi, Wilson lo/hi, relative MOE %, meets
% absolute flag, meets relative flag.  Revised
% (day 7 excluded): n, productive, p, SE, MOE,
% Wilson lo/hi, LCL, UCL, n required at revised p,
% extra observations owed, remaining-days-in-control
% flag.  Standard time per state (all days, revised):
% operator minutes, units, p, normal min/unit,
% standard (1+allow), standard /(1-allow), units per
% standard hour, operator minutes per unit.  Idle
% test: count, pIdle, SE under claim, z, one-sided
% p-value, Wilson lo/hi, reject flag.  After study:
% nAfter, productive, idle, pProdAfter, pIdleAfter,
% difference vs main, pooled SE, z, two-sided
% p-value, difference CI lo/hi, significant flag.
% Detectable-difference design: pBase, delta, zBeta,
% n per group, n total.  Observer cost: pilot rounds,
% main rounds, pilot hours, main hours, pilot cost,
% main cost, cost per main observation, continuous-
% observation hours, continuous/main ratio, hours
% saved.  Sweeps: eAbs in [0.01 0.02 0.03 0.05]
% (e, n); confidence in [0.90 0.95 0.99] (conf, z, n);
% p in [0.1 0.3 0.5 0.7 0.9] (p, n); allowance in
% [0 0.10 0.15 0.20] (allow, standard-plus revised,
% standard-divisor revised).  Residuals: |sum pilot
% proportions - 1|, |sum main proportions - 1|,
% |sum daily productive - main productive|,
% |sum main counts - nMain|, |sum daily units -
% total units|.  One number per line, %.10g.

pilotCounts = [68 14 12 10 16];
nPilot = 120;
dailyProd = [64 61 66 59 63 65 38 62 60 64];
dailyUnits = [1860 1795 1910 1740 1835 1880 1210 ...
    1815 1770 1855];
mainCounts = [602 118 132 96 152];
nAfter = 800;
prodAfter = 512;
idleAfter = 72;

eAbs = 0.03;
eRel = 0.05;
days = 10;
ops = 5;
roundsPerDay = 22;
shiftMin = 480;
rating = 1.08;
allow = 0.15;
claimIdle = 0.10;
tourMin = 9;
wage = 38;

z95 = norminv(0.975);

for c = 1:5
    pc = pilotCounts(c) / nPilot;
    se = sqrt(pc * (1 - pc) / nPilot);
    fprintf('%.10g\n', pilotCounts(c));
    fprintf('%.10g\n', pc);
    fprintf('%.10g\n', se);
    fprintf('%.10g\n', pc - z95 * se);
    fprintf('%.10g\n', pc + z95 * se);
end

fprintf('%.10g\n', eAbs);
fprintf('%.10g\n', eRel);
fprintf('%.10g\n', days);
fprintf('%.10g\n', ops);
fprintf('%.10g\n', roundsPerDay);
fprintf('%.10g\n', shiftMin);
fprintf('%.10g\n', rating);
fprintf('%.10g\n', allow);
fprintf('%.10g\n', claimIdle);
fprintf('%.10g\n', tourMin);
fprintf('%.10g\n', wage);

pPilot = pilotCounts(1) / nPilot;
nAbs = nReq(pPilot, z95, eAbs);
nWorst = nReq(0.5, z95, eAbs);
nRel = ceil(z95 * z95 * (1 - pPilot) ...
    / (pPilot * eRel * eRel));
roundsNeeded = ceil(nAbs / ops);
roundsDayNeeded = ceil(roundsNeeded / days);
nPerDay = ops * roundsPerDay;
nMain = nPerDay * days;
fprintf('%.10g\n', z95);
fprintf('%.10g\n', pPilot);
fprintf('%.10g\n', nAbs);
fprintf('%.10g\n', nWorst);
fprintf('%.10g\n', nRel);
fprintf('%.10g\n', roundsNeeded);
fprintf('%.10g\n', roundsDayNeeded);
fprintf('%.10g\n', nPerDay);
fprintf('%.10g\n', nMain);
fprintf('%.10g\n', nMain - nAbs);
fprintf('%.10g\n', wLo(pilotCounts(1), nPilot, z95));
fprintf('%.10g\n', wHi(pilotCounts(1), nPilot, z95));

pMain = mainCounts(1) / nMain;
seDay = sqrt(pMain * (1 - pMain) / nPerDay);
lcl = pMain - 3 * seDay;
ucl = pMain + 3 * seDay;
fprintf('%.10g\n', pMain);
fprintf('%.10g\n', lcl);
fprintf('%.10g\n', ucl);
for d = 1:days
    pd = dailyProd(d) / nPerDay;
    fprintf('%.10g\n', dailyProd(d));
    fprintf('%.10g\n', dailyUnits(d));
    fprintf('%.10g\n', pd);
    fprintf('%.10g\n', pd >= lcl && pd <= ucl);
end

for c = 1:5
    fprintf('%.10g\n', mainCounts(c));
    fprintf('%.10g\n', mainCounts(c) / nMain);
end

seMain = sqrt(pMain * (1 - pMain) / nMain);
moeMain = z95 * seMain;
fprintf('%.10g\n', pMain);
fprintf('%.10g\n', seMain);
fprintf('%.10g\n', moeMain);
fprintf('%.10g\n', pMain - moeMain);
fprintf('%.10g\n', pMain + moeMain);
fprintf('%.10g\n', wLo(mainCounts(1), nMain, z95));
fprintf('%.10g\n', wHi(mainCounts(1), nMain, z95));
fprintf('%.10g\n', moeMain / pMain * 100);
fprintf('%.10g\n', moeMain <= eAbs);
fprintf('%.10g\n', moeMain / pMain <= eRel);

% Revised study with day 7 excluded.
nRev = nMain - nPerDay;
prodRev = mainCounts(1) - dailyProd(7);
pRev = prodRev / nRev;
seRev = sqrt(pRev * (1 - pRev) / nRev);
moeRev = z95 * seRev;
seDayRev = sqrt(pRev * (1 - pRev) / nPerDay);
lclRev = pRev - 3 * seDayRev;
uclRev = pRev + 3 * seDayRev;
nReqRev = nReq(pRev, z95, eAbs);
restOk = 1;
for d = 1:days
    if d ~= 7
        pd = dailyProd(d) / nPerDay;
        if pd < lclRev || pd > uclRev
            restOk = 0;
        end
    end
end
fprintf('%.10g\n', nRev);
fprintf('%.10g\n', prodRev);
fprintf('%.10g\n', pRev);
fprintf('%.10g\n', seRev);
fprintf('%.10g\n', moeRev);
fprintf('%.10g\n', wLo(prodRev, nRev, z95));
fprintf('%.10g\n', wHi(prodRev, nRev, z95));
fprintf('%.10g\n', lclRev);
fprintf('%.10g\n', uclRev);
fprintf('%.10g\n', nReqRev);
fprintf('%.10g\n', max(0, nReqRev - nRev));
fprintf('%.10g\n', restOk);

% Standard time, all days then revised.
totMinAll = ops * days * shiftMin;
totUnitsAll = sum(dailyUnits);
totMinRev = ops * (days - 1) * shiftMin;
totUnitsRev = totUnitsAll - dailyUnits(7);
stateMin = [totMinAll, totMinRev];
stateUnits = [totUnitsAll, totUnitsRev];
stateP = [pMain, pRev];
normalRev = 0;
for s = 1:2
    normal = stateMin(s) * stateP(s) * rating ...
        / stateUnits(s);
    if s == 2
        normalRev = normal;
    end
    stdPlus = normal * (1 + allow);
    fprintf('%.10g\n', stateMin(s));
    fprintf('%.10g\n', stateUnits(s));
    fprintf('%.10g\n', stateP(s));
    fprintf('%.10g\n', normal);
    fprintf('%.10g\n', stdPlus);
    fprintf('%.10g\n', normal / (1 - allow));
    fprintf('%.10g\n', 60 / stdPlus);
    fprintf('%.10g\n', stateMin(s) / stateUnits(s));
end

% Idle claim test (one-sided).
pIdle = mainCounts(5) / nMain;
seNull = sqrt(claimIdle * (1 - claimIdle) / nMain);
zIdle = (pIdle - claimIdle) / seNull;
pValIdle = 1 - normcdf(zIdle);
fprintf('%.10g\n', mainCounts(5));
fprintf('%.10g\n', pIdle);
fprintf('%.10g\n', seNull);
fprintf('%.10g\n', zIdle);
fprintf('%.10g\n', pValIdle);
fprintf('%.10g\n', wLo(mainCounts(5), nMain, z95));
fprintf('%.10g\n', wHi(mainCounts(5), nMain, z95));
fprintf('%.10g\n', pValIdle < 0.05);

% After-kaizen comparison.
pAfter = prodAfter / nAfter;
pIdleAfter = idleAfter / nAfter;
diff = pAfter - pMain;
pPool = (mainCounts(1) + prodAfter) / (nMain + nAfter);
sePool = sqrt(pPool * (1 - pPool) ...
    * (1 / nMain + 1 / nAfter));
zDiff = diff / sePool;
pValDiff = 2 * (1 - normcdf(abs(zDiff)));
seDiff = sqrt(pMain * (1 - pMain) / nMain ...
    + pAfter * (1 - pAfter) / nAfter);
fprintf('%.10g\n', nAfter);
fprintf('%.10g\n', prodAfter);
fprintf('%.10g\n', idleAfter);
fprintf('%.10g\n', pAfter);
fprintf('%.10g\n', pIdleAfter);
fprintf('%.10g\n', diff);
fprintf('%.10g\n', sePool);
fprintf('%.10g\n', zDiff);
fprintf('%.10g\n', pValDiff);
fprintf('%.10g\n', diff - z95 * seDiff);
fprintf('%.10g\n', diff + z95 * seDiff);
fprintf('%.10g\n', pValDiff < 0.05);

% n per group to detect delta from pBase, 80% power.
pBase = 0.55;
delta = 0.05;
pAlt = pBase + delta;
pBarD = (pBase + pAlt) / 2;
zBeta = norminv(0.80);
nGroup = ceil((z95 * sqrt(2 * pBarD * (1 - pBarD)) ...
    + zBeta * sqrt(pBase * (1 - pBase) ...
    + pAlt * (1 - pAlt))) ^ 2 / (delta * delta));
fprintf('%.10g\n', pBase);
fprintf('%.10g\n', delta);
fprintf('%.10g\n', zBeta);
fprintf('%.10g\n', nGroup);
fprintf('%.10g\n', 2 * nGroup);

% Observer cost vs continuous observation.
pilotRounds = ceil(nPilot / ops);
mainRounds = roundsPerDay * days;
pilotHours = pilotRounds * tourMin / 60;
mainHours = mainRounds * tourMin / 60;
contHours = ops * days * shiftMin / 60;
fprintf('%.10g\n', pilotRounds);
fprintf('%.10g\n', mainRounds);
fprintf('%.10g\n', pilotHours);
fprintf('%.10g\n', mainHours);
fprintf('%.10g\n', pilotHours * wage);
fprintf('%.10g\n', mainHours * wage);
fprintf('%.10g\n', mainHours * wage / nMain);
fprintf('%.10g\n', contHours);
fprintf('%.10g\n', contHours / mainHours);
fprintf('%.10g\n', contHours - mainHours);

% Sweeps.
es = [0.01 0.02 0.03 0.05];
for k = 1:4
    fprintf('%.10g\n', es(k));
    fprintf('%.10g\n', nReq(pPilot, z95, es(k)));
end
confs = [0.90 0.95 0.99];
for k = 1:3
    zk = norminv((1 + confs(k)) / 2);
    fprintf('%.10g\n', confs(k));
    fprintf('%.10g\n', zk);
    fprintf('%.10g\n', nReq(pPilot, zk, eAbs));
end
ps = [0.1 0.3 0.5 0.7 0.9];
for k = 1:5
    fprintf('%.10g\n', ps(k));
    fprintf('%.10g\n', nReq(ps(k), z95, eAbs));
end
allows = [0 0.10 0.15 0.20];
for k = 1:4
    fprintf('%.10g\n', allows(k));
    fprintf('%.10g\n', normalRev * (1 + allows(k)));
    fprintf('%.10g\n', normalRev / (1 - allows(k)));
end

fprintf('%.10g\n', abs(sum(pilotCounts) / nPilot - 1));
fprintf('%.10g\n', abs(sum(mainCounts) / nMain - 1));
fprintf('%.10g\n', abs(sum(dailyProd) - mainCounts(1)));
fprintf('%.10g\n', abs(sum(mainCounts) - nMain));
fprintf('%.10g\n', abs(sum(dailyUnits) - totUnitsAll));

function n = nReq(p, z, e)
    n = ceil(z * z * p * (1 - p) / (e * e));
end

function lo = wLo(k, n, z)
    ph = k / n;
    den = 1 + z * z / n;
    cen = (ph + z * z / (2 * n)) / den;
    half = z * sqrt(ph * (1 - ph) / n ...
        + z * z / (4 * n * n)) / den;
    lo = cen - half;
end

function hi = wHi(k, n, z)
    ph = k / n;
    den = 1 + z * z / n;
    cen = (ph + z * z / (2 * n)) / den;
    half = z * sqrt(ph * (1 - ph) / n ...
        + z * z / (4 * n * n)) / den;
    hi = cen + half;
end
