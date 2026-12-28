% Job search: the reservation wage.
% How picky should an unemployed worker
% be, and what breaks when the textbook
% assumptions break?  The course set had
% secretary (optimal stopping with no
% recall and no payoff for waiting) and
% pandora (search with inspection costs),
% but no McCall search: no benefit paid
% while waiting, no offer-arrival rate,
% no reservation wage.  This is it.
%
% References: McCall (1970), Quarterly
% Journal of Economics 84, 113-126, for
% the reservation-wage rule; Mortensen
% (1970), Review of Economic Studies,
% for the same rule with benefits;
% Lippman and McCall (1976),
% Econometrica, the survey; Rogerson,
% Shimer and Wright (2005), Journal of
% Economic Literature 43, 959-988, for
% the modern search-and-matching frame.
%
% Model.  Discrete periods.  While
% unemployed the worker collects benefit
% b each period; an offer arrives with
% probability lambda per period; the
% wage offer is iid uniform on [0, A];
% an accepted job pays w every period
% forever; discount factor beta per
% period.  Timing: benefit first, then
% the offer, the job starts next period.
% The optimal policy is a reservation
% wage r: accept iff w >= r, where
%   r = b + (beta*lambda/(1-beta))
%         * E[(w - r)+],
% the benefit plus the option value of
% one more draw, and the value of
% unemployment is U = r/(1-beta).
% Base case: beta = 0.95, lambda = 0.5,
% b = 40, A = 100 (thousand toman a
% week, or any unit; everything scales
% in b and A together).
%
% Headline.  r = 73.46, far above the
% mean offer 50 and the benefit 40:
% patience is worth 33.46 of pickiness.
% U = 1469.19.  An offer clears the bar
% with probability 0.2654, so the
% per-period hazard is 0.1327, expected
% search lasts 7.54 periods (median
% 4.87), 24.08% are still searching
% after 10 periods and 5.80% after 20,
% and the accepted wage averages 86.73.
% The present value of benefits paid
% during search is 227.18.
%
% Where naive rules break.  Accept the
% first offer: value 980.95, a 33.23%
% loss, done in 2 periods at wage 50.
% Accept anything above the benefit
% (t = 40): 1310.45, loss 10.80%.
% Accept above the mean offer (t = 50):
% 1378.26, loss 6.19%, duration 4.00.
% Wait for 90: 1335.90, loss 9.07%,
% duration 20.00.  The value curve is
% flat near the top (t = 70 loses only
% 0.20%, t = 80 loses 0.95%) and steep
% at the edges: being roughly right
% about r is nearly free, being greedy
% or desperate is not.
%
% Sensitivity.  Patience raises the bar
% and lengthens search: beta = 0.80
% gives r = 57.80 and duration 4.74;
% beta = 0.99 gives r = 86.32 and
% duration 14.62.  Faster offer arrival
% also raises r (lambda = 0.1: r =
% 57.31, duration 23.43; lambda = 1:
% r = 79.59, duration 4.90): a worker
% who hears offers often can afford to
% refuse.  Benefits raise r less than
% one-for-one at first and then more:
% b = 0 gives r = 63.45 (search pays
% even with no benefit), b = 80 gives
% r = 87.46 and duration 15.95, b = 90
% gives r = 92.60 and duration 27.03.
%
% Distribution shape.  Same mean 50,
% exponential offers instead of uniform
% [0,100]: the fat right tail pushes r
% to 101.89, above the uniform maximum,
% duration 15.35, accepted wage 151.89,
% U = 2037.89.  Misspecification is
% asymmetric.  Assume uniform, live in
% the exponential world: using r = 73.46
% there loses 4.54%.  Assume
% exponential, live in the uniform
% world: r = 101.89 exceeds every wage
% that exists, the worker never accepts,
% value collapses to b/(1-beta) = 800,
% a 45.55% loss.  Overestimating the
% tail is catastrophic; underestimating
% it is merely costly.
%
% Finite horizon.  With k periods of
% search left and nothing after, the
% reservation wage falls as the deadline
% nears: r = 0 with 1 period left
% (accept anything), 25.75 with 2,
% 54.20 with 5, 67.38 with 10, 72.65
% with 20, and the stationary 73.46 by
% about 50.  A stationary threshold used
% near a deadline (benefits expiring, a
% visa, a lease) leaves money on the
% table.
%
% Job destruction.  If an accepted job
% ends with probability delta per period
% and the worker returns to search, r
% falls: delta = 0.01 gives 71.78,
% delta = 0.05 gives 66.82, delta = 0.2
% gives 57.70.  Insecure jobs are worth
% less, so the bar drops and search
% shortens (duration 4.73 at delta =
% 0.2 against 7.54 at delta = 0).
%
% Printed stream, in order: beta,
% lambda, b, A; headline (r, U, accept
% prob per offer, hazard, expected
% duration, expected accepted wage,
% median duration, P(searching after
% 10), P(after 20), PV of benefits);
% threshold sweep t = 0:5:95 (t, policy
% value, loss % vs optimal, hazard,
% expected duration, expected accepted
% wage); beta sweep [0.8 0.9 0.95 0.98
% 0.99 0.995], lambda sweep [0.05 0.1
% 0.25 0.5 0.75 1], benefit sweep
% [0 20 40 60 80 90], each (parameter,
% r, U, hazard, expected duration,
% expected accepted wage); distribution
% rows mean mu in [25 50 75 100] (mu,
% r_exp, U_exp, duration_exp,
% accepted_exp, r_unif, U_unif,
% duration_unif, accepted_unif);
% finite-horizon rows k in [1 2 3 4 5 7
% 10 15 20 30 50 100 200] (k, r_k, U_k,
% accept prob per offer); separation
% rows delta in [0 0.01 0.02 0.05 0.1
% 0.2] (delta, r, U, hazard, expected
% duration, expected accepted wage,
% job discount factor 1/(1-beta*(1-
% delta))); misspecification rows
% (uniform assumed/uniform true,
% exponential/exponential, uniform
% assumed/exponential true, exponential
% assumed/uniform true), each (r used,
% value in true world, optimal value in
% true world, loss %, hazard in true
% world, P(accept within 52 periods));
% naive rows t in [0 40 50 90] (t, value,
% loss %, expected duration, expected
% accepted wage); eight flags.

beta = 0.95;
lam = 0.5;
b = 40;
A = 100;
fprintf('%.10g\n', beta);
fprintf('%.10g\n', lam);
fprintf('%.10g\n', b);
fprintf('%.10g\n', A);

% --- headline ---
r = res_unif(beta, lam, b, A);
U = r / (1 - beta);
pacc = 1 - r / A;
haz = lam * pacc;
fprintf('%.10g\n', r);
fprintf('%.10g\n', U);
fprintf('%.10g\n', pacc);
fprintf('%.10g\n', haz);
fprintf('%.10g\n', 1 / haz);
fprintf('%.10g\n', (r + A) / 2);
fprintf('%.10g\n', log(0.5) / log(1 - haz));
fprintf('%.10g\n', (1 - haz)^10);
fprintf('%.10g\n', (1 - haz)^20);
fprintf('%.10g\n', b / (1 - beta * (1 - haz)));

% --- threshold sweep ---
for i = 0:19
    t = 5 * i;
    V = pol_unif(t, beta, lam, b, A);
    hz = lam * (1 - t / A);
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', V);
    fprintf('%.10g\n', 100 * (U - V) / U);
    fprintf('%.10g\n', hz);
    fprintf('%.10g\n', 1 / hz);
    fprintf('%.10g\n', (t + A) / 2);
end

% --- beta sweep ---
betas = [0.8 0.9 0.95 0.98 0.99 0.995];
for i = 1:6
    bb = betas(i);
    rr = res_unif(bb, lam, b, A);
    hz = lam * (1 - rr / A);
    fprintf('%.10g\n', bb);
    fprintf('%.10g\n', rr);
    fprintf('%.10g\n', rr / (1 - bb));
    fprintf('%.10g\n', hz);
    fprintf('%.10g\n', 1 / hz);
    fprintf('%.10g\n', (rr + A) / 2);
end

% --- lambda sweep ---
lams = [0.05 0.1 0.25 0.5 0.75 1];
for i = 1:6
    ll = lams(i);
    rr = res_unif(beta, ll, b, A);
    hz = ll * (1 - rr / A);
    fprintf('%.10g\n', ll);
    fprintf('%.10g\n', rr);
    fprintf('%.10g\n', rr / (1 - beta));
    fprintf('%.10g\n', hz);
    fprintf('%.10g\n', 1 / hz);
    fprintf('%.10g\n', (rr + A) / 2);
end

% --- benefit sweep ---
bs = [0 20 40 60 80 90];
for i = 1:6
    bv = bs(i);
    rr = res_unif(beta, lam, bv, A);
    hz = lam * (1 - rr / A);
    fprintf('%.10g\n', bv);
    fprintf('%.10g\n', rr);
    fprintf('%.10g\n', rr / (1 - beta));
    fprintf('%.10g\n', hz);
    fprintf('%.10g\n', 1 / hz);
    fprintf('%.10g\n', (rr + A) / 2);
end

% --- distribution shape, same mean ---
mus = [25 50 75 100];
for i = 1:4
    mu = mus(i);
    re = res_exp(beta, lam, b, mu);
    hze = lam * exp(-re / mu);
    ru = res_unif(beta, lam, b, 2 * mu);
    hzu = lam * (1 - ru / (2 * mu));
    fprintf('%.10g\n', mu);
    fprintf('%.10g\n', re);
    fprintf('%.10g\n', re / (1 - beta));
    fprintf('%.10g\n', 1 / hze);
    fprintf('%.10g\n', re + mu);
    fprintf('%.10g\n', ru);
    fprintf('%.10g\n', ru / (1 - beta));
    fprintf('%.10g\n', 1 / hzu);
    fprintf('%.10g\n', (ru + 2 * mu) / 2);
end

% --- finite horizon ---
% Uvals(k+1) = value with k periods left;
% U_0 = 0, reservation wage with k left
% is (1-beta)*U_{k-1}.
Uvals = zeros(1, 201);
for k = 1:200
    rk = (1 - beta) * Uvals(k);
    emax = rk + (A - rk)^2 / (2 * A);
    Uvals(k + 1) = b + beta * (1 - lam) ...
        * Uvals(k) + beta * lam * emax ...
        / (1 - beta);
end
ks = [1 2 3 4 5 7 10 15 20 30 50 100 200];
for i = 1:13
    k = ks(i);
    rk = (1 - beta) * Uvals(k);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', rk);
    fprintf('%.10g\n', Uvals(k + 1));
    fprintf('%.10g\n', 1 - rk / A);
end

% --- job destruction ---
deltas = [0 0.01 0.02 0.05 0.1 0.2];
for i = 1:6
    d = deltas(i);
    rr = res_sep(beta, lam, b, A, d);
    hz = lam * (1 - rr / A);
    fprintf('%.10g\n', d);
    fprintf('%.10g\n', rr);
    fprintf('%.10g\n', rr / (1 - beta));
    fprintf('%.10g\n', hz);
    fprintf('%.10g\n', 1 / hz);
    fprintf('%.10g\n', (rr + A) / 2);
    fprintf('%.10g\n', 1 / (1 - beta * (1 - d)));
end

% --- misspecification, mean 50 both ---
mu = 50;
rU = res_unif(beta, lam, b, A);
rE = res_exp(beta, lam, b, mu);
% row 1: uniform assumed, uniform true
fprintf('%.10g\n', rU);
fprintf('%.10g\n', pol_unif(rU, beta, lam, b, A));
fprintf('%.10g\n', U);
fprintf('%.10g\n', 100 * (U ...
    - pol_unif(rU, beta, lam, b, A)) / U);
hz = lam * (1 - rU / A);
fprintf('%.10g\n', hz);
fprintf('%.10g\n', 1 - (1 - hz)^52);
% row 2: exponential assumed and true
UE = rE / (1 - beta);
fprintf('%.10g\n', rE);
fprintf('%.10g\n', pol_exp(rE, beta, lam, b, mu));
fprintf('%.10g\n', UE);
fprintf('%.10g\n', 100 * (UE ...
    - pol_exp(rE, beta, lam, b, mu)) / UE);
hz = lam * exp(-rE / mu);
fprintf('%.10g\n', hz);
fprintf('%.10g\n', 1 - (1 - hz)^52);
% row 3: uniform assumed, exponential true
fprintf('%.10g\n', rU);
fprintf('%.10g\n', pol_exp(rU, beta, lam, b, mu));
fprintf('%.10g\n', UE);
fprintf('%.10g\n', 100 * (UE ...
    - pol_exp(rU, beta, lam, b, mu)) / UE);
hz = lam * exp(-rU / mu);
fprintf('%.10g\n', hz);
fprintf('%.10g\n', 1 - (1 - hz)^52);
% row 4: exponential assumed, uniform true
fprintf('%.10g\n', rE);
fprintf('%.10g\n', pol_unif(rE, beta, lam, b, A));
fprintf('%.10g\n', U);
fprintf('%.10g\n', 100 * (U ...
    - pol_unif(rE, beta, lam, b, A)) / U);
if rE >= A
    hz = 0;
else
    hz = lam * (1 - rE / A);
end
fprintf('%.10g\n', hz);
fprintf('%.10g\n', 1 - (1 - hz)^52);

% --- naive rules ---
ts = [0 40 50 90];
for i = 1:4
    t = ts(i);
    V = pol_unif(t, beta, lam, b, A);
    hz = lam * (1 - t / A);
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', V);
    fprintf('%.10g\n', 100 * (U - V) / U);
    fprintf('%.10g\n', 1 / hz);
    fprintf('%.10g\n', (t + A) / 2);
end

% --- flags ---
f1 = 0;
if abs(pol_unif(r, beta, lam, b, A) - U) ...
        < 1e-6 * U
    f1 = 1;
end
fprintf('%.10g\n', f1);
f2 = 0;
if r > b && r < A
    f2 = 1;
end
fprintf('%.10g\n', f2);
f3 = 0;
if pol_unif(70, beta, lam, b, A) ...
        > pol_unif(60, beta, lam, b, A) ...
        && pol_unif(70, beta, lam, b, A) ...
        > pol_unif(80, beta, lam, b, A)
    f3 = 1;
end
fprintf('%.10g\n', f3);
f4 = 0;
if res_unif(beta, lam, 90, A) ...
        > res_unif(beta, lam, 0, A)
    f4 = 1;
end
fprintf('%.10g\n', f4);
f5 = 0;
if abs((1 - beta) * Uvals(200) - r) < 1e-4
    f5 = 1;
end
fprintf('%.10g\n', f5);
f6 = 0;
if rE > A
    f6 = 1;
end
fprintf('%.10g\n', f6);
f7 = 0;
if res_sep(beta, lam, b, A, 0.2) ...
        < res_sep(beta, lam, b, A, 0)
    f7 = 1;
end
fprintf('%.10g\n', f7);
f8 = 0;
if res_unif(beta, 1, b, A) ...
        > res_unif(beta, 0.1, b, A)
    f8 = 1;
end
fprintf('%.10g\n', f8);

function r = res_unif(beta, lam, b, A)
    % bisection on r = b + C*(A-r)^2/(2A),
    % C = beta*lam/(1-beta); F decreasing,
    % F(0) > 0, F(A) = b - A <= 0 here.
    C = beta * lam / (1 - beta);
    lo = 0;
    hi = A;
    for i = 1:200
        mid = (lo + hi) / 2;
        F = b + C * (A - mid)^2 / (2 * A) - mid;
        if F > 0
            lo = mid;
        else
            hi = mid;
        end
    end
    r = (lo + hi) / 2;
end

function r = res_exp(beta, lam, b, mu)
    % bisection on r = b + C*mu*exp(-r/mu)
    C = beta * lam / (1 - beta);
    lo = 0;
    hi = 20 * mu;
    for i = 1:200
        mid = (lo + hi) / 2;
        F = b + C * mu * exp(-mid / mu) - mid;
        if F > 0
            lo = mid;
        else
            hi = mid;
        end
    end
    r = (lo + hi) / 2;
end

function r = res_sep(beta, lam, b, A, d)
    % job destruction delta: option value
    % discounted at 1-beta*(1-delta)
    C = beta * lam / (1 - beta * (1 - d));
    lo = 0;
    hi = A;
    for i = 1:200
        mid = (lo + hi) / 2;
        F = b + C * (A - mid)^2 / (2 * A) - mid;
        if F > 0
            lo = mid;
        else
            hi = mid;
        end
    end
    r = (lo + hi) / 2;
end

function V = pol_unif(t, beta, lam, b, A)
    % value of threshold policy t, uniform
    % offers; t >= A never accepts.
    if t >= A
        V = b / (1 - beta);
    else
        S = (A^2 - t^2) / (2 * A);
        F = t / A;
        V = (b + beta * lam / (1 - beta) * S) ...
            / (1 - beta * (1 - lam + lam * F));
    end
end

function V = pol_exp(t, beta, lam, b, mu)
    % value of threshold policy t,
    % exponential offers with mean mu.
    S = (t + mu) * exp(-t / mu);
    F = 1 - exp(-t / mu);
    V = (b + beta * lam / (1 - beta) * S) ...
        / (1 - beta * (1 - lam + lam * F));
end
