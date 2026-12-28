% Observable-queue admission and tolls (Naor):
% when customers can see the queue before joining,
% how many join, how many should join, and what
% toll closes the gap?  After Naor, "The
% regulation of queue size by levying tolls",
% Operations Research 17(5), 895-900, 1969.  This
% workflow is absent from the other samples:
% staffing.m and erlangc.m choose the number of
% servers, mmck.m and queue.m evaluate a given
% system, and priority.m orders classes already
% inside; here capacity is fixed at one server
% and the decision is admission itself -- the
% joining threshold customers choose for
% themselves, the threshold a planner would
% choose, the toll that implements the planner's
% threshold, the toll a revenue-maximising
% operator would charge instead, and what queue
% visibility itself is worth against the
% unobservable queue where customers decide on
% the expected wait alone.
%
% Model.  Potential customers arrive as a Poisson
% process at rate lam per hour; service is
% exponential at rate mu, first come first served,
% one server.  A customer who joins collects
% reward R and pays waiting cost c per hour in
% the system (queue plus service), plus a toll p
% if one is charged.  In the observable queue an
% arrival sees n customers already present, so
% the expected sojourn if she joins is (n + 1)/mu
% and she joins exactly when R - p - c(n + 1)/mu
% >= 0 (indifferent customers join).  With no
% toll the equilibrium is therefore a cap: the
% system never holds more than Ke = floor(mu R/c)
% customers, because the marginal joiner counts
% only her own wait and ignores the delay she
% imposes on everyone behind her.  A cap K makes
% the system an M/M/1/K birth-death process with
% rho = lam/mu and stationary probabilities
% pi_n = (1 - rho) rho^n / (1 - rho^(K + 1)),
% n = 0..K; arrivals finding K present balk, so
% the effective arrival (throughput) rate is
% lam (1 - pi_K), the mean number in system is
% L(K) = rho/(1 - rho)
%        - (K + 1) rho^(K + 1)/(1 - rho^(K + 1)),
% and the welfare rate (reward minus waiting
% cost, tolls being transfers) is
%   S(K) = R lam (1 - pi_K) - c L(K).
% The planner's cap Ks maximises S(K) over
% integer K; Naor's point is Ks < Ke, the gap
% being the congestion externality.  A toll p
% implements cap K exactly when
%   R - c(K + 1)/mu < p <= R - c K/mu,
% an interval, not a point, because the cap is
% integer; the script reports both ends and the
% midpoint.  An operator maximising toll revenue
% instead picks the cap Kr maximising
% (R - c K/mu) lam (1 - pi_K) over K = 1..Ke,
% charging the top toll of the interval.  In the
% unobservable queue customers cannot see n and
% join with probability q based on the mean
% sojourn W = 1/(mu - lam q); equilibrium qe
% solves R - c W = 0 (capped at 1), the planner
% chooses q to maximise R lam q - c lam q/(mu -
% lam q) by golden section, and the implementing
% toll R - c W at that q extracts the whole
% surplus, unlike the observable midpoint toll
% which leaves the discrete-threshold slack with
% customers.
%
% Base parameters are synthetic teaching values:
% lam = 9/h, mu = 10/h, R = 29, c = 20/h.
%
% Printed values, in order (346 numbers):
% parameters and observable equilibrium: lam, mu,
% R, c, rho, mu R/c, Ke, mean service time, balk
% probability pi_Ke, join probability, effective
% arrival rate, L, Lq, mean sojourn W, mean queue
% wait Wq, reward rate, waiting-cost rate,
% welfare rate, surplus per joiner R - c W,
% balked arrivals per hour, idle probability
% pi_0 (21);
% social optimum: Ks, balk probability, effective
% arrival rate, L, W, reward rate, waiting-cost
% rate, welfare rate, gain over equilibrium, gain
% percent, deadweight loss of equilibrium as a
% percent of social welfare, implementing toll
% interval low end (exclusive) and high end
% (inclusive), midpoint toll, revenue rate at the
% midpoint, customer surplus rate at the
% midpoint, revenue rate at the high end, surplus
% rate at the high end (18);
% revenue-maximising operator: Kr, toll, balk
% probability, effective arrival rate, L, W,
% revenue rate, welfare rate, customer surplus
% rate, welfare loss against the social optimum
% in percent, revenue gain against the social
% midpoint toll in percent (11);
% unobservable queue: equilibrium join
% probability qe, effective arrival rate, W, L,
% welfare rate; planner join probability, effective
% arrival rate, W, L, welfare rate, implementing
% toll, revenue rate, customer surplus rate; value
% of visibility at the social optimum and in
% percent, effect of visibility in equilibrium
% and in percent (17);
% cap table K = 0..14, each K, balk probability,
% effective arrival rate, L, welfare rate,
% marginal welfare S(K) - S(K - 1) (0 for K = 0),
% revenue rate at the top toll R - c K/mu
% (15 x 7);
% stationary distribution and joining incentive,
% n = 0..14, each n, pi_n at Ks, pi_n at Ke, net
% benefit of joining on seeing n with no toll,
% R - c(n + 1)/mu (15 x 4);
% sensitivity, each row the varied value, Ke, Ks,
% Kr, equilibrium welfare rate, social welfare
% rate: lam in [5 7 9 11 14] (5 x 6); R in
% [12 20 29 40] (4 x 6); c in [5 10 20 40]
% (4 x 6); mu in [8 10 12 15] (4 x 6);
% residuals and flags: flow-balance residual
% |lam(1 - pi_K) - mu(1 - pi_0)| at Ke and at Ks,
% marginal welfare of the last social step
% S(Ks) - S(Ks - 1) and of the next step
% S(Ks + 1) - S(Ks), revenue advantage of Kr over
% Kr - 1 and over Kr + 1 at their top tolls,
% |customer surplus rate| under the unobservable
% implementing toll, net benefit of joining at
% n = Ks - 1 and at n = Ks under the midpoint
% toll, flags Ks < Ke, Kr < Ks, and welfare
% ordering social > revenue-max > equilibrium
% (12).
% One number per line, %.10g.

par = [9, 10, 29, 20];
lam = par(1);
mu = par(2);
R = par(3);
c = par(4);
rho = lam / mu;
nu = mu * R / c;
ke = floor(nu);
ks = optSocial(par);
kr = optRevenue(par, ke);

% Parameters and observable equilibrium (cap Ke).
balkE = balkP(ke, par);
leffE = leffK(ke, par);
lE = meanLK(ke, par);
pi0E = piN(0, ke, par);
lqE = lE - (1 - pi0E);
wE = lE / leffE;
welfE = welfareK(ke, par);
fprintf('%.10g\n', lam);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', R);
fprintf('%.10g\n', c);
fprintf('%.10g\n', rho);
fprintf('%.10g\n', nu);
fprintf('%.10g\n', ke);
fprintf('%.10g\n', 1 / mu);
fprintf('%.10g\n', balkE);
fprintf('%.10g\n', 1 - balkE);
fprintf('%.10g\n', leffE);
fprintf('%.10g\n', lE);
fprintf('%.10g\n', lqE);
fprintf('%.10g\n', wE);
fprintf('%.10g\n', lqE / leffE);
fprintf('%.10g\n', R * leffE);
fprintf('%.10g\n', c * lE);
fprintf('%.10g\n', welfE);
fprintf('%.10g\n', R - c * wE);
fprintf('%.10g\n', lam * balkE);
fprintf('%.10g\n', pi0E);

% Social optimum (cap Ks) and its toll interval.
balkS = balkP(ks, par);
leffS = leffK(ks, par);
lS = meanLK(ks, par);
wS = lS / leffS;
welfS = welfareK(ks, par);
tollLo = R - c * (ks + 1) / mu;
tollHi = R - c * ks / mu;
tollMid = (tollLo + tollHi) / 2;
fprintf('%.10g\n', ks);
fprintf('%.10g\n', balkS);
fprintf('%.10g\n', leffS);
fprintf('%.10g\n', lS);
fprintf('%.10g\n', wS);
fprintf('%.10g\n', R * leffS);
fprintf('%.10g\n', c * lS);
fprintf('%.10g\n', welfS);
fprintf('%.10g\n', welfS - welfE);
fprintf('%.10g\n', 100 * (welfS / welfE - 1));
fprintf('%.10g\n', 100 * (welfS - welfE) / welfS);
fprintf('%.10g\n', tollLo);
fprintf('%.10g\n', tollHi);
fprintf('%.10g\n', tollMid);
fprintf('%.10g\n', tollMid * leffS);
fprintf('%.10g\n', welfS - tollMid * leffS);
fprintf('%.10g\n', tollHi * leffS);
fprintf('%.10g\n', welfS - tollHi * leffS);

% Revenue-maximising operator (cap Kr, top toll).
tollR = R - c * kr / mu;
balkR = balkP(kr, par);
leffR = leffK(kr, par);
lR = meanLK(kr, par);
wR = lR / leffR;
revR = tollR * leffR;
welfR = welfareK(kr, par);
fprintf('%.10g\n', kr);
fprintf('%.10g\n', tollR);
fprintf('%.10g\n', balkR);
fprintf('%.10g\n', leffR);
fprintf('%.10g\n', lR);
fprintf('%.10g\n', wR);
fprintf('%.10g\n', revR);
fprintf('%.10g\n', welfR);
fprintf('%.10g\n', welfR - revR);
fprintf('%.10g\n', 100 * (1 - welfR / welfS));
fprintf('%.10g\n', 100 * (revR / (tollMid * leffS) - 1));

% Unobservable queue: equilibrium, planner, toll.
if R - c / mu <= 0
    qe = 0;
else
    qRaw = (mu - c / R) / lam;
    if qRaw >= 1
        qe = 1;
    else
        qe = qRaw;
    end
end
leffUe = lam * qe;
if leffUe > 0
    wUe = 1 / (mu - leffUe);
else
    wUe = 0;
end
lUe = leffUe * wUe;
welfUe = R * leffUe - c * lUe;
qs = optQ(par);
leffUs = lam * qs;
wUs = 1 / (mu - leffUs);
lUs = leffUs * wUs;
welfUs = R * leffUs - c * lUs;
tollUs = R - c * wUs;
fprintf('%.10g\n', qe);
fprintf('%.10g\n', leffUe);
fprintf('%.10g\n', wUe);
fprintf('%.10g\n', lUe);
fprintf('%.10g\n', welfUe);
fprintf('%.10g\n', qs);
fprintf('%.10g\n', leffUs);
fprintf('%.10g\n', wUs);
fprintf('%.10g\n', lUs);
fprintf('%.10g\n', welfUs);
fprintf('%.10g\n', tollUs);
fprintf('%.10g\n', tollUs * leffUs);
fprintf('%.10g\n', welfUs - tollUs * leffUs);
fprintf('%.10g\n', welfS - welfUs);
fprintf('%.10g\n', 100 * (welfS / welfUs - 1));
fprintf('%.10g\n', welfE - welfUe);
fprintf('%.10g\n', 100 * (welfE / welfUe - 1));

% Cap table: every cap from empty to equilibrium.
for k = 0:14
    if k == 0
        deltaS = 0;
    else
        deltaS = welfareK(k, par) - welfareK(k - 1, par);
    end
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', balkP(k, par));
    fprintf('%.10g\n', leffK(k, par));
    fprintf('%.10g\n', meanLK(k, par));
    fprintf('%.10g\n', welfareK(k, par));
    fprintf('%.10g\n', deltaS);
    fprintf('%.10g\n', (R - c * k / mu) * leffK(k, par));
end

% Stationary distribution and joining incentive.
for n = 0:14
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', piN(n, ks, par));
    fprintf('%.10g\n', piN(n, ke, par));
    fprintf('%.10g\n', R - c * (n + 1) / mu);
end

% Sensitivity: one parameter at a time.
sensIdx = [1, 3, 4, 2];
sensVals1 = [5, 7, 9, 11, 14];
sensVals2 = [12, 20, 29, 40];
sensVals3 = [5, 10, 20, 40];
sensVals4 = [8, 10, 12, 15];
for blk = 1:4
    if blk == 1
        vals = sensVals1;
    elseif blk == 2
        vals = sensVals2;
    elseif blk == 3
        vals = sensVals3;
    else
        vals = sensVals4;
    end
    for i = 1:length(vals)
        par2 = par;
        par2(sensIdx(blk)) = vals(i);
        ke2 = floor(par2(2) * par2(3) / par2(4));
        ks2 = optSocial(par2);
        kr2 = optRevenue(par2, ke2);
        fprintf('%.10g\n', vals(i));
        fprintf('%.10g\n', ke2);
        fprintf('%.10g\n', ks2);
        fprintf('%.10g\n', kr2);
        fprintf('%.10g\n', welfareK(ke2, par2));
        fprintf('%.10g\n', welfareK(ks2, par2));
    end
end

% Residuals and flags.
pi0S = piN(0, ks, par);
fprintf('%.10g\n', abs(leffE - mu * (1 - pi0E)));
fprintf('%.10g\n', abs(leffS - mu * (1 - pi0S)));
fprintf('%.10g\n', welfareK(ks, par) - welfareK(ks - 1, par));
fprintf('%.10g\n', welfareK(ks + 1, par) - welfareK(ks, par));
fprintf('%.10g\n', revR - (R - c * (kr - 1) / mu) ...
    * leffK(kr - 1, par));
fprintf('%.10g\n', revR - (R - c * (kr + 1) / mu) ...
    * leffK(kr + 1, par));
fprintf('%.10g\n', abs(welfUs - tollUs * leffUs));
fprintf('%.10g\n', R - tollMid - c * ks / mu);
fprintf('%.10g\n', R - tollMid - c * (ks + 1) / mu);
fprintf('%.10g\n', ks < ke);
fprintf('%.10g\n', kr < ks);
fprintf('%.10g\n', (welfS > welfR) && (welfR > welfE));

function p = piN(n, k, par)
    % Stationary pi_n of the M/M/1/K cap-k system.
    if n > k
        p = 0;
        return;
    end
    rho = par(1) / par(2);
    if rho == 1
        p = 1 / (k + 1);
    else
        p = (1 - rho) * rho^n / (1 - rho^(k + 1));
    end
end

function b = balkP(k, par)
    % Balk probability: an arrival finds k present.
    b = piN(k, k, par);
end

function le = leffK(k, par)
    % Effective arrival (throughput) rate at cap k.
    le = par(1) * (1 - balkP(k, par));
end

function l = meanLK(k, par)
    % Mean number in system at cap k, closed form.
    if k == 0
        l = 0;
        return;
    end
    rho = par(1) / par(2);
    if rho == 1
        l = k / 2;
    else
        l = rho / (1 - rho) ...
            - (k + 1) * rho^(k + 1) / (1 - rho^(k + 1));
    end
end

function s = welfareK(k, par)
    % Welfare rate at cap k: reward minus waiting.
    s = par(3) * leffK(k, par) - par(4) * meanLK(k, par);
end

function ks = optSocial(par)
    % Planner cap: integer argmax of welfare.
    ks = 0;
    best = welfareK(0, par);
    for k = 1:200
        s = welfareK(k, par);
        if s > best
            best = s;
            ks = k;
        end
    end
end

function kr = optRevenue(par, ke)
    % Operator cap: argmax of top-toll revenue
    % over caps the toll can implement, 1..ke.
    kr = 0;
    best = 0;
    for k = 1:ke
        rev = (par(3) - par(4) * k / par(2)) ...
            * leffK(k, par);
        if rev > best
            best = rev;
            kr = k;
        end
    end
end

function s = welfareUnobs(q, par)
    % Unobservable welfare rate at join prob. q.
    if q <= 0
        s = 0;
        return;
    end
    le = par(1) * q;
    s = par(3) * le - par(4) * le / (par(2) - le);
end

function q = optQ(par)
    % Golden-section planner join probability.
    a = 0;
    if par(1) < par(2)
        b = 1;
    else
        b = par(2) / par(1) * 0.999999;
    end
    gr = (sqrt(5) - 1) / 2;
    cc = b - gr * (b - a);
    d = a + gr * (b - a);
    fc = welfareUnobs(cc, par);
    fd = welfareUnobs(d, par);
    for i = 1:300
        if fc > fd
            b = d;
            d = cc;
            fd = fc;
            cc = b - gr * (b - a);
            fc = welfareUnobs(cc, par);
        else
            a = cc;
            cc = d;
            fc = fd;
            d = a + gr * (b - a);
            fd = welfareUnobs(d, par);
        end
    end
    q = (a + b) / 2;
end
