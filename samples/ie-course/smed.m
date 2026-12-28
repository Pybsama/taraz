% SMED changeover reduction on a press, and what it
% does (and does not) do to the economic lot size.
%
% SYNTHETIC DATA (invented for teaching, labelled as
% such).  A 12-task die changeover is timed task by
% task.  Before SMED every task is internal: the press
% stands stopped for all of them.  Stage 1 separates
% internal from external work and externalises the
% tasks that never needed a stopped press (fetch die
% and tools, paperwork, fetch material coil; flag 1):
% that work still takes labour minutes, it just no
% longer takes press minutes.  Stage 2 streamlines
% the remaining internal tasks (quick clamps, a
% dedicated hoist, guide pins, a centring jig, quick
% couplers, preset parameters).  Downtime falls from
% the sum of internal-before to the sum of
% internal-after; labour falls by less, because
% externalised work is still work.  That gap is the
% first trap: setup TIME and setup COST are different
% objects, and only the downtime part is valued at
% the downtime rate.
%
% Setup cost per changeover:
%   A = fixed + cLab*laborHours + cDown*downHours
% cDown is the value of a press hour (lost
% contribution plus overhead) and is only real if
% the press is a bottleneck or the freed hour has
% another use; the sweep below includes cDown = 0.
%
% Lot sizing is EPQ, not EOQ: production at finite
% rate p, demand D, rho = D/p, holding h per unit
% per year.  Annual relevant cost of lot Q:
%   TC(Q) = (D/Q)*A + h*(1-rho)*Q/2
%   Q* = sqrt(2*D*A/(h*(1-rho)))
%   Imax = Q*(1-rho), Iavg = Imax/2,
%   flow days = Iavg / daily demand   (Little)
% The EOQ formula (rho ignored) is evaluated as a
% policy and loses heavily at rho = 0.8, because it
% sizes the lot for inventory that production never
% lets accumulate.
%
% Capacity: production takes D/p of the H available
% hours; setups must fit in the slack, so there is
% a minimum feasible lot Qmin = D*S/slackHours.
% A daily lot (D/days) is infeasible before SMED
% and feasible after, yet still economically absurd
% at the stated downtime value: feasibility and
% optimality are different questions.  The setup
% cost that would make a weekly (then daily) lot
% optimal is solved for, including the floor set by
% fixed cost plus external labour at zero internal
% minutes.
%
% Investment: SMED project cost invest, life years,
% discount disc; annual saving is total cost before
% minus after, each at its own optimal lot.  Keeping
% the old lot after SMED is also evaluated: resizing
% the lot is where part of the saving lives.
%
% Printed values, in order (210 numbers): nTasks;
% per task bI, aI, aE, extFlag (minutes).  Stage
% sums: internal before, internal after stage 1,
% internal after, external after, labour before,
% labour after, downtime reduction %, labour
% reduction %.  Parameters D, p, h, days, H, cDown,
% cLab, fixed, invest, life, disc, Qtarget; then
% rho, production hours, slack hours, daily demand.
% Per state (before, after): setup minutes, labour
% minutes, A, Q*, setups/year, setup cost/year,
% holding cost/year, total, cycle days, Imax, Iavg,
% flow days, setup hours/year, utilisation %,
% Qmin capacity, daily-lot feasible flag.  Policies
% after SMED (keep old lot, EOQ lot, weekly lot,
% daily lot): Q, setups, setup cost, holding cost,
% total, penalty % vs optimum, setup hours,
% capacity-feasible flag.  Required setup cost for
% the weekly lot, A floor at zero internal minutes,
% required internal minutes for weekly optimality,
% required A for the daily lot, daily-possible flag.
% Investment: annual saving, payback years, annuity
% factor, NPV, IRR %.  Sweeps: cDown in
% [0 300 900 1800] (cDown, A before, A after, total
% before, total after, saving, NPV); demand scale
% [0.5 1 2] with p scaled to hold rho (scale, Q*
% after, total after); h in [6 18 54] (h, Q* after,
% total after); rho in [0.5 0.8 0.95] (rho, Q*
% after, total after, EOQ-lot penalty %).  Residuals:
% |total-(setup+holding)| before and after,
% |setups*Q-D| before and after, |Iavg - flow*daily|
% after.  One number per line, %.10g.

nTasks = 12;
bI = [28 32 22 18 30 38 26 16 34 20 12 24];
aI = [0 9 12 10 14 11 7 5 13 6 0 0];
aE = [28 0 0 0 0 0 0 0 0 0 12 24];
extFlag = [1 0 0 0 0 0 0 0 0 0 1 1];

D = 120000;
p = 150000;
h = 18;
days = 250;
H = 6000;
cDown = 900;
cLab = 45;
fixed = 30;
invest = 60000;
life = 5;
disc = 0.10;
Qtarget = 2400;

fprintf('%.10g\n', nTasks);
for i = 1:nTasks
    fprintf('%.10g\n', bI(i));
    fprintf('%.10g\n', aI(i));
    fprintf('%.10g\n', aE(i));
    fprintf('%.10g\n', extFlag(i));
end

sumBI = sum(bI);
extBefore = 0;
for i = 1:nTasks
    if extFlag(i) == 1
        extBefore = extBefore + bI(i);
    end
end
stage1 = sumBI - extBefore;
sumAI = sum(aI);
sumAE = sum(aE);
labBefore = sumBI;
labAfter = sumAI + sumAE;
fprintf('%.10g\n', sumBI);
fprintf('%.10g\n', stage1);
fprintf('%.10g\n', sumAI);
fprintf('%.10g\n', sumAE);
fprintf('%.10g\n', labBefore);
fprintf('%.10g\n', labAfter);
fprintf('%.10g\n', (1 - sumAI / sumBI) * 100);
fprintf('%.10g\n', (1 - labAfter / labBefore) * 100);

fprintf('%.10g\n', D);
fprintf('%.10g\n', p);
fprintf('%.10g\n', h);
fprintf('%.10g\n', days);
fprintf('%.10g\n', H);
fprintf('%.10g\n', cDown);
fprintf('%.10g\n', cLab);
fprintf('%.10g\n', fixed);
fprintf('%.10g\n', invest);
fprintf('%.10g\n', life);
fprintf('%.10g\n', disc);
fprintf('%.10g\n', Qtarget);

rho = D / p;
prodHours = H * rho;
slackHours = H - prodHours;
dailyDemand = D / days;
fprintf('%.10g\n', rho);
fprintf('%.10g\n', prodHours);
fprintf('%.10g\n', slackHours);
fprintf('%.10g\n', dailyDemand);

% Per state: 1 = before, 2 = after.
Smin = [sumBI, sumAI];
labMin = [labBefore, labAfter];
A = zeros(1, 2);
Qopt = zeros(1, 2);
tot = zeros(1, 2);
setups = zeros(1, 2);
scost = zeros(1, 2);
hcost = zeros(1, 2);
iavg = zeros(1, 2);
flow = zeros(1, 2);
for s = 1:2
    A(s) = setupCost(Smin(s), labMin(s), cDown, ...
        cLab, fixed);
    Qopt(s) = sqrt(2 * D * A(s) / (h * (1 - rho)));
    setups(s) = D / Qopt(s);
    scost(s) = setups(s) * A(s);
    hcost(s) = h * (1 - rho) * Qopt(s) / 2;
    tot(s) = scost(s) + hcost(s);
    imax = Qopt(s) * (1 - rho);
    iavg(s) = imax / 2;
    flow(s) = iavg(s) / dailyDemand;
    setupHours = setups(s) * Smin(s) / 60;
    util = (prodHours + setupHours) / H * 100;
    qmin = D * (Smin(s) / 60) / slackHours;
    fprintf('%.10g\n', Smin(s));
    fprintf('%.10g\n', labMin(s));
    fprintf('%.10g\n', A(s));
    fprintf('%.10g\n', Qopt(s));
    fprintf('%.10g\n', setups(s));
    fprintf('%.10g\n', scost(s));
    fprintf('%.10g\n', hcost(s));
    fprintf('%.10g\n', tot(s));
    fprintf('%.10g\n', Qopt(s) / dailyDemand);
    fprintf('%.10g\n', imax);
    fprintf('%.10g\n', iavg(s));
    fprintf('%.10g\n', flow(s));
    fprintf('%.10g\n', setupHours);
    fprintf('%.10g\n', util);
    fprintf('%.10g\n', qmin);
    fprintf('%.10g\n', dailyDemand >= qmin);
end

% Policies after SMED.
qEoq = sqrt(2 * D * A(2) / h);
polQ = [Qopt(1), qEoq, Qtarget, dailyDemand];
for k = 1:4
    q = polQ(k);
    su = D / q;
    sc = su * A(2);
    hc = h * (1 - rho) * q / 2;
    tc = sc + hc;
    sh = su * Smin(2) / 60;
    fprintf('%.10g\n', q);
    fprintf('%.10g\n', su);
    fprintf('%.10g\n', sc);
    fprintf('%.10g\n', hc);
    fprintf('%.10g\n', tc);
    fprintf('%.10g\n', (tc / tot(2) - 1) * 100);
    fprintf('%.10g\n', sh);
    fprintf('%.10g\n', sh <= slackHours);
end

% What setup cost would make the target lot optimal?
% A(Q) = Q^2 * h * (1-rho) / (2D).  A as a function
% of internal minutes S: fixed + cLab*(S+sumAE)/60
% + cDown*S/60, so the floor at S = 0 is fixed plus
% external labour, and S follows by inversion.
aReqW = Qtarget * Qtarget * h * (1 - rho) / (2 * D);
aFloor = fixed + cLab * sumAE / 60;
sReqW = (aReqW - aFloor) * 60 / (cLab + cDown);
aReqD = dailyDemand * dailyDemand * h * (1 - rho) ...
    / (2 * D);
fprintf('%.10g\n', aReqW);
fprintf('%.10g\n', aFloor);
fprintf('%.10g\n', sReqW);
fprintf('%.10g\n', aReqD);
fprintf('%.10g\n', aReqD >= aFloor);

% Investment appraisal at the optimal lots.
saving = tot(1) - tot(2);
ann = (1 - (1 + disc) ^ (-life)) / disc;
npv = -invest + saving * ann;
lo = 0;
hi = 2;
for it = 1:200
    mid = (lo + hi) / 2;
    annMid = (1 - (1 + mid) ^ (-life)) / mid;
    if -invest + saving * annMid > 0
        lo = mid;
    else
        hi = mid;
    end
end
irr = (lo + hi) / 2;
fprintf('%.10g\n', saving);
fprintf('%.10g\n', invest / saving);
fprintf('%.10g\n', ann);
fprintf('%.10g\n', npv);
fprintf('%.10g\n', irr * 100);

% Sweep: value of a press hour.
cds = [0 300 900 1800];
for k = 1:4
    a0 = setupCost(Smin(1), labMin(1), cds(k), ...
        cLab, fixed);
    a1 = setupCost(Smin(2), labMin(2), cds(k), ...
        cLab, fixed);
    t0 = sqrt(2 * D * a0 * h * (1 - rho));
    t1 = sqrt(2 * D * a1 * h * (1 - rho));
    fprintf('%.10g\n', cds(k));
    fprintf('%.10g\n', a0);
    fprintf('%.10g\n', a1);
    fprintf('%.10g\n', t0);
    fprintf('%.10g\n', t1);
    fprintf('%.10g\n', t0 - t1);
    fprintf('%.10g\n', -invest + (t0 - t1) * ann);
end

% Sweep: demand scale, p scaled with it (rho fixed).
scales = [0.5 1 2];
for k = 1:3
    d2 = D * scales(k);
    q = sqrt(2 * d2 * A(2) / (h * (1 - rho)));
    t = sqrt(2 * d2 * A(2) * h * (1 - rho));
    fprintf('%.10g\n', scales(k));
    fprintf('%.10g\n', q);
    fprintf('%.10g\n', t);
end

% Sweep: holding cost.
hs = [6 18 54];
for k = 1:3
    q = sqrt(2 * D * A(2) / (hs(k) * (1 - rho)));
    t = sqrt(2 * D * A(2) * hs(k) * (1 - rho));
    fprintf('%.10g\n', hs(k));
    fprintf('%.10g\n', q);
    fprintf('%.10g\n', t);
end

% Sweep: utilisation rho (p = D/rho), with the
% EOQ-lot penalty at each rho.
rhos = [0.5 0.8 0.95];
for k = 1:3
    r = rhos(k);
    q = sqrt(2 * D * A(2) / (h * (1 - r)));
    t = sqrt(2 * D * A(2) * h * (1 - r));
    qe = sqrt(2 * D * A(2) / h);
    te = (D / qe) * A(2) + h * (1 - r) * qe / 2;
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', q);
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', (te / t - 1) * 100);
end

fprintf('%.10g\n', abs(tot(1) - (scost(1) + hcost(1))));
fprintf('%.10g\n', abs(tot(2) - (scost(2) + hcost(2))));
fprintf('%.10g\n', abs(setups(1) * Qopt(1) - D));
fprintf('%.10g\n', abs(setups(2) * Qopt(2) - D));
fprintf('%.10g\n', abs(iavg(2) - flow(2) * dailyDemand));

function a = setupCost(sMin, labMin, cDown, cLab, fixed)
    a = fixed + cLab * labMin / 60 ...
        + cDown * sMin / 60;
end
