% Staffing optimisation for an M/M/c service desk: how
% many agents should be on shift in the busy hour?
%
% Calls arrive as a Poisson process at lam per hour and
% each agent serves at rate mu per hour (mean handling
% time 1/mu), so the offered load is a = lam/mu Erlangs.
% With c agents the queue is stable only for c > a; the
% occupancy is rho = a/c. The Erlang C formula gives the
% probability Pw that an arriving call must wait:
%   Pw = T / (S + T),
%   S  = sum_{k=0}^{c-1} a^k/k!,
%   T  = a^c / (c! (1-rho)).
% From Pw follow the mean queue length
% Lq = Pw*rho/(1-rho), the mean wait (ASA) Wq = Lq/lam,
% and the service level, the probability a call is
% answered within t0 hours,
%   SL = 1 - Pw*exp(-(c*mu - lam)*t0).
%
% Two decision rules are compared over every stable c
% from floor(a)+1 to floor(a)+9:
%   (1) least hourly cost: c*cs + cw*Lq, with cs the
%       hourly cost of one agent and cw the cost of one
%       customer-hour spent waiting in queue;
%   (2) cheapest staffing meeting the service target
%       SL >= slTarget (answered within t0).
% The instance is chosen so the two rules disagree by
% one agent in the base case: the cost optimum sits a
% hair below the service target.
%
% Three scenarios share one loop:
%   k = 1  base:            lam = 42,   cw = 25;
%   k = 2  demand surge:    lam = 50.4 (base +20%),
%                           cw = 25;
%   k = 3  waiting dearer:  lam = 42,   cw = 60.
% mu = 6 per hour (10-minute mean handling time),
% cs = 18 per agent-hour, t0 = 20 seconds,
% slTarget = 0.80 throughout.
%
% Printed values, in order: mu, cs, t0 in seconds,
% slTarget; then per scenario: lam, cw, a, cMin, cMax;
% per c in cMin..cMax: c, rho, Pw, Lq, ASA in seconds,
% SL, agent cost, waiting cost, total cost; then the
% cost-optimal c, its total cost and its SL; the
% smallest c meeting the service target, its total
% cost, its SL, and its extra cost over the cost
% optimum; and the total-cost change of the last agent
% added before the cost optimum and of the first agent
% added beyond it (the marginal test: negative then
% positive certifies the optimum on this grid).
mu = 6;
cs = 18;
t0sec = 20;
t0 = t0sec / 3600;
slTarget = 0.80;
lams = [42, 50.4, 42];
cws = [25, 25, 60];

fprintf('%.10g\n', mu);
fprintf('%.10g\n', cs);
fprintf('%.10g\n', t0sec);
fprintf('%.10g\n', slTarget);

for k = 1:3
    lam = lams(k);
    cw = cws(k);
    a = lam / mu;
    cMin = floor(a) + 1;
    cMax = floor(a) + 9;
    nc = cMax - cMin + 1;
    total = zeros(nc, 1);
    sl = zeros(nc, 1);
    fprintf('%.10g\n', lam);
    fprintf('%.10g\n', cw);
    fprintf('%.10g\n', a);
    fprintf('%.10g\n', cMin);
    fprintf('%.10g\n', cMax);
    for i = 1:nc
        c = cMin + i - 1;
        rho = a / c;
        s = 0;
        for j = 0:c-1
            s = s + a^j / factorial(j);
        end
        term = a^c / (factorial(c) * (1 - rho));
        pw = term / (s + term);
        lq = pw * rho / (1 - rho);
        asaSec = (lq / lam) * 3600;
        sl(i) = 1 - pw * exp(-(c * mu - lam) * t0);
        agentCost = c * cs;
        waitCost = cw * lq;
        total(i) = agentCost + waitCost;
        fprintf('%.10g\n', c);
        fprintf('%.10g\n', rho);
        fprintf('%.10g\n', pw);
        fprintf('%.10g\n', lq);
        fprintf('%.10g\n', asaSec);
        fprintf('%.10g\n', sl(i));
        fprintf('%.10g\n', agentCost);
        fprintf('%.10g\n', waitCost);
        fprintf('%.10g\n', total(i));
    end
    % Rule 1: least total cost.
    [bestCost, bestIdx] = min(total);
    bestC = cMin + bestIdx - 1;
    % Rule 2: smallest c meeting the service target.
    slIdx = 0;
    for i = 1:nc
        if slIdx == 0 && sl(i) >= slTarget
            slIdx = i;
        end
    end
    slC = cMin + slIdx - 1;
    fprintf('%.10g\n', bestC);
    fprintf('%.10g\n', bestCost);
    fprintf('%.10g\n', sl(bestIdx));
    fprintf('%.10g\n', slC);
    fprintf('%.10g\n', total(slIdx));
    fprintf('%.10g\n', sl(slIdx));
    fprintf('%.10g\n', total(slIdx) - bestCost);
    fprintf('%.10g\n', total(bestIdx) - total(bestIdx - 1));
    fprintf('%.10g\n', total(bestIdx + 1) - total(bestIdx));
end
