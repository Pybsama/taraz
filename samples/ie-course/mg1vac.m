% M/G/1 queue with server vacations: what switching
% the server off costs in waiting, which switch-off
% policy is cheapest, and how badly a planner who
% ignores the vacations (or their variability)
% misprices the queue.
%
% The course set had the plain M/G/1 (mg1.m), a
% polling system whose switch-over times are
% vacations in disguise (polling.m), and size-based
% disciplines (srpt.m), but no dedicated vacation
% workflow: no multiple- versus single-vacation
% comparison, no N-policy, and no optimisation of
% the vacation length against a switching cost.
% This is that workflow.
%
% References: Levy and Yechiali (1975) for the
% M/G/1 vacation model; Fuhrmann and Cooper (1985)
% for the stochastic decomposition of vacation
% queues; Doshi (1986), "Queueing systems with
% vacations -- a survey"; Takagi (1991), Queueing
% Analysis vol. 1, for the single-vacation and
% N-policy mean formulas collected here.
%
% Model.  Poisson arrivals at rate lambda = 0.8,
% service with E[S] = 1 and E[S^2] = 4 (Cs^2 = 3),
% so rho = 0.8 and the Pollaczek-Khinchine mean
% wait of the always-on server is
%   Wq0 = lambda E[S^2] / (2 (1 - rho)) = 8,
% mean sojourn 9, mean number 7.2.  The server
% works exhaustively: once it starts, it serves
% until the system empties, then switches off.
% Three switch-off policies:
%   MV  multiple vacations: take vacations of
%       length V back to back until a vacation ends
%       with work waiting.  Extra mean wait is the
%       mean residual vacation,
%         E[V^2] / (2 E[V]).
%   SV  single vacation: one vacation V, then idle
%       on standby if still empty.  With
%       q = E[exp(-lambda V)] the probability that
%       no job arrives during a vacation, the extra
%       mean wait is
%         E[V^2] / (2 (E[V] + q / lambda)),
%       smaller than MV because the standby period
%       dilutes the residual vacation; the server
%       is on vacation a fraction
%       (1-rho) E[V] / (E[V] + q/lambda) of the time
%       and idle the rest of the 1-rho.
%   N   N-policy: stay off until N jobs have
%       accumulated, then serve exhaustively.  Extra
%       mean wait is (N-1) / (2 lambda), independent
%       of everything else.
% The parameters are synthetic, chosen for this
% workflow.  The witness recomputes every number
% from these formulas with adaptive quadrature for
% the lognormal q, and additionally verifies the
% MV, SV and N-policy formulas against a truncated
% continuous-time Markov chain in the exponential
% special case, sharing no code with this script.
%
% Vacation shape at fixed mean.  With E[V] = 2 the
% extra MV wait is 1 (deterministic), 1.5
% (Erlang-2), 2 (exponential) and 10 (lognormal,
% Cv^2 = 9): mean wait 9, 9.5, 10 and 18 against 8
% always-on.  Only E[V^2] matters for MV, so a
% heavy-tailed vacation of the same mean costs ten
% times the deterministic one.  SV softens every
% case (extra 0.888, 1.257, 1.612, 7.480) but does
% not change the ordering.
%
% Cheapest switch-off.  Waiting costs cw = 1 per
% job per unit time and each switch-on costs
% cs = 50, so the cost rate is
% lambda Wq + cs * (switch-on rate).  Deterministic
% MV vacations have switch-on rate (1-rho)/v and
% extra wait v/2, optimised at v* = 5 with cost
% rate 10.40, against 16.80 at the naive v = 1.
% Deterministic SV optimises at v* = 4.88, cost
% 10.381.  The N-policy optimises at N* = 4, cost
% 9.90, cheaper than either vacation policy: it
% waits for a batch instead of guessing a duration,
% so it never wakes to an empty system and never
% sleeps through a queue.  Staying on (N = 1) costs
% 14.40 in switch-ons alone under this cs.
%
% Load.  The vacation penalty is an additive
% constant (2 for exponential V, mean 2) while the
% PK wait explodes with rho, so vacations double
% the wait at rho = 0.5 (4 against 2) but add only
% 5.26 percent at rho = 0.95 (40 against 38).  At
% low load the switch-off policy IS the queue; at
% high load it is a rounding error, because the
% server is almost never off.
%
% The honest failures.  A planner who ignores the
% vacations predicts Wq = 8 against the actual 10
% (exponential V): 25 percent low.  Assuming a
% deterministic vacation when it is exponential
% predicts 9 against 10; when it is lognormal with
% Cv^2 = 9, 9 against 18, a factor 2 low.  Assuming
% exponential service (E[S^2] = 2) and a
% deterministic vacation together predicts 5
% against 10.  Every simplification errs in the
% same direction -- down -- because each one
% deletes a variability term from a residual-life
% formula.
%
% Printed, in order: lambda, E[S], E[S^2], rho,
% Wq0, mean sojourn, mean number (7).  Then four
% vacation-shape rows (deterministic, Erlang-2,
% exponential, lognormal Cv^2 = 9; E[V] = 2), ten
% numbers each: Cv^2, E[V^2], q, MV extra wait,
% MV Wq, SV extra wait, SV Wq, MV mean number,
% SV vacation fraction, SV idle fraction.  Then
% eight N-policy rows for N = 1, 2, 3, 4, 5, 8, 10,
% 20, six numbers each: N, extra wait, Wq, mean
% number, switch-on rate, cost rate.  Then a
% deterministic-MV sweep, seven rows for
% v = 0.5, 1, 2, 4, 5, 8, 10, eight numbers each:
% v, Wq, switch-on rate, cost rate, mean off
% period, vacations per off period, mean busy
% period, mean cycle.  Then a deterministic-SV
% sweep at the same v, seven numbers each: v, q,
% Wq, vacation fraction, idle fraction, switch-on
% rate, cost rate.  Then nine optima numbers: MV
% v*, MV cost*, MV cost at v = 1, SV v*, SV cost*,
% SV cost at v = 1, N*, N cost*, N cost at N = 1.
% Then a load sweep, five rows for
% rho = 0.5, 0.7, 0.8, 0.9, 0.95 (exponential V,
% mean 2; N = 5), six numbers each: rho, Wq0, MV
% Wq, SV Wq, N-policy Wq, MV/Wq0.  Then four
% mis-specification rows, four numbers each:
% predicted Wq, actual Wq, actual/predicted,
% absolute error.  Finally eight boolean checks.

lam = 0.8;
ES = 1;
ES2 = 4;
rho = lam * ES;
Wq0 = lam * ES2 / (2 * (1 - rho));
cw = 1;
cs = 50;
vMean = 2;

% Vacation shapes at E[V] = 2.  q for the lognormal
% by trapezoid quadrature in u = log V.
cv2List = [0, 0.5, 1, 9];
shapeRows = zeros(4, 10);
for i = 1:4
    cv2 = cv2List(i);
    EV2 = vMean * vMean * (1 + cv2);
    if i == 1
        q = exp(-lam * vMean);
    elseif i == 2
        q = (1 + lam * vMean / 2) ^ (-2);
    elseif i == 3
        q = 1 / (1 + lam * vMean);
    else
        s2 = log(1 + cv2);
        sig = sqrt(s2);
        mu = log(vMean) - s2 / 2;
        u = linspace(-15, 15, 60001);
        dens = exp(-0.5 * ((u - mu) / sig) .^ 2) ...
            / (sig * sqrt(2 * pi));
        q = trapz(u, exp(-lam * exp(u)) .* dens);
    end
    mvExtra = EV2 / (2 * vMean);
    svExtra = EV2 / (2 * (vMean + q / lam));
    pVac = (1 - rho) * vMean / (vMean + q / lam);
    pIdle = (1 - rho) - pVac;
    shapeRows(i, :) = [cv2, EV2, q, mvExtra, ...
        Wq0 + mvExtra, svExtra, Wq0 + svExtra, ...
        lam * (Wq0 + mvExtra + ES), pVac, pIdle];
end

% N-policy rows.
nList = [1, 2, 3, 4, 5, 8, 10, 20];
nRows = zeros(numel(nList), 6);
for i = 1:numel(nList)
    N = nList(i);
    extra = (N - 1) / (2 * lam);
    startRate = lam * (1 - rho) / N;
    nRows(i, :) = [N, extra, Wq0 + extra, ...
        lam * (Wq0 + extra + ES), startRate, ...
        cw * lam * (Wq0 + extra) + cs * startRate];
end

% Deterministic MV and SV sweeps.
vList = [0.5, 1, 2, 4, 5, 8, 10];
mvRows = zeros(numel(vList), 8);
svRows = zeros(numel(vList), 7);
for i = 1:numel(vList)
    v = vList(i);
    q = exp(-lam * v);
    mvWq = Wq0 + v / 2;
    mvStart = (1 - rho) / v;
    off = v / (1 - q);
    busy = lam * off * ES / (1 - rho);
    mvRows(i, :) = [v, mvWq, mvStart, ...
        cw * lam * mvWq + cs * mvStart, off, ...
        1 / (1 - q), busy, off + busy];
    svExtra = v * v / (2 * (v + q / lam));
    svWq = Wq0 + svExtra;
    svStart = (1 - rho) / (v + q / lam);
    pVac = (1 - rho) * v / (v + q / lam);
    svRows(i, :) = [v, q, svWq, pVac, ...
        (1 - rho) - pVac, svStart, ...
        cw * lam * svWq + cs * svStart];
end

% Optima: MV analytic, SV grid scan, N brute force.
mvVstar = sqrt(2 * cs * (1 - rho) / (cw * lam));
mvCostStar = cw * lam * (Wq0 + mvVstar / 2) ...
    + cs * (1 - rho) / mvVstar;
mvCost1 = cw * lam * (Wq0 + 0.5) + cs * (1 - rho);
svVstar = 0;
svCostStar = 1e30;
for i = 1:3000
    v = i / 100;
    q = exp(-lam * v);
    c = cw * lam * (Wq0 + v * v / (2 * (v + q / lam))) ...
        + cs * (1 - rho) / (v + q / lam);
    if c < svCostStar
        svCostStar = c;
        svVstar = v;
    end
end
q1 = exp(-lam);
svCost1 = cw * lam * (Wq0 + 1 / (2 * (1 + q1 / lam))) ...
    + cs * (1 - rho) / (1 + q1 / lam);
nStar = 0;
nCostStar = 1e30;
for N = 1:50
    c = cw * lam * (Wq0 + (N - 1) / (2 * lam)) ...
        + cs * lam * (1 - rho) / N;
    if c < nCostStar
        nCostStar = c;
        nStar = N;
    end
end
nCost1 = cw * lam * Wq0 + cs * lam * (1 - rho);
optRow = [mvVstar, mvCostStar, mvCost1, svVstar, ...
    svCostStar, svCost1, nStar, nCostStar, nCost1];

% Load sweep: exponential V mean 2, N = 5.
rhoList = [0.5, 0.7, 0.8, 0.9, 0.95];
loadRows = zeros(numel(rhoList), 6);
for i = 1:numel(rhoList)
    r = rhoList(i);
    l = r / ES;
    w0 = l * ES2 / (2 * (1 - r));
    q = 1 / (1 + l * vMean);
    mvWq = w0 + vMean;
    svWq = w0 + (2 * vMean * vMean) ...
        / (2 * (vMean + q / l));
    nWq = w0 + 4 / (2 * l);
    loadRows(i, :) = [r, w0, mvWq, svWq, nWq, mvWq / w0];
end

% Mis-specification rows.
pred = [Wq0, Wq0 + 1, Wq0 + 1, ...
    lam * 2 / (2 * (1 - rho)) + 1];
act = [shapeRows(3, 5), shapeRows(3, 5), ...
    shapeRows(4, 5), shapeRows(3, 5)];
misRows = zeros(4, 4);
for i = 1:4
    misRows(i, :) = [pred(i), act(i), ...
        act(i) / pred(i), act(i) - pred(i)];
end

pr([lam, ES, ES2, rho, Wq0, Wq0 + ES, lam * (Wq0 + ES)]);
for i = 1:4
    pr(shapeRows(i, :));
end
for i = 1:size(nRows, 1)
    pr(nRows(i, :));
end
for i = 1:size(mvRows, 1)
    pr(mvRows(i, :));
end
for i = 1:size(svRows, 1)
    pr(svRows(i, :));
end
pr(optRow);
for i = 1:size(loadRows, 1)
    pr(loadRows(i, :));
end
for i = 1:4
    pr(misRows(i, :));
end
pr(shapeRows(4, 5) > 2 * shapeRows(1, 5) - 1);
pr(shapeRows(3, 7) < shapeRows(3, 5));
pr(nCostStar < svCostStar);
pr(svCostStar < mvCostStar);
pr(loadRows(1, 6) > 1.9);
pr(loadRows(5, 6) < 1.06);
pr(misRows(3, 3) > 1.99);
pr(mvRows(5, 7) / mvRows(5, 8) > rho - 1e-9);

function pr(v)
    for i = 1:numel(v)
        fprintf('%.10g\n', v(i));
    end
end
