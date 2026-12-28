% Erlang A queue M/M/c+M: c agents, unbounded queue,
% but a waiting customer abandons after an exponential
% patience time of rate theta (mean patience 1/theta).
% This is the call-centre model. It is absent from the
% other samples: erlangc.m has infinitely patient
% customers (nobody ever leaves, unstable for c <= a),
% mmck.m has finite room and blocking at the door;
% here everyone joins, the queue sheds load by
% abandonment, and the system is stationary for EVERY
% c, even c below the offered load. Questions: what
% share abandons, what share waits, how long is the
% queue, what service level is delivered, and how
% many agents to staff when agents, waiting and
% abandonment all cost money.
%
% Data provenance, stated plainly: the parameters are
% SYNTHETIC, chosen for this workflow (same load as
% erlangc.m so the three Erlang models compare on one
% instance), not measured from a real centre. Per hour:
%   lam = 300 calls/hour, mu = 15/hour per agent
%         (4-minute mean handling), offered load
%         a = lam/mu = 20 Erlangs,
%   theta = 6/hour (mean patience 10 minutes),
%   base staffing c0 = 22 agents.
%   cs  = 25 per agent-hour,
%   cw  = 30 per queued customer-hour (on Lq),
%   cab = 15 per abandoned call.
% Hourly cost = cs*c + cw*Lq + cab*lam*Pab.
% Service level SL(20 s): share of ALL calls answered
% within 20 seconds (abandoned calls count as not
% answered, as in practice).
%
% Stationary law (birth-death, PASTA): birth rate lam
% in every state; death rate in state n is
%   d_n = min(n,c)*mu + max(0,n-c)*theta
% (service completions plus abandonments from the
% queue). Weights w_0 = 1, w_n = w_{n-1}*lam/d_n,
% p_n = w_n/sum(w), summed until the weight falls
% below 1e-17 of the running sum past the queue
% (cap n = 800; the omitted tail is below double
% precision for every case printed, and the witness
% truncates by a log-weight tail bound instead).
%   P(wait)   = sum_{n>=c} p_n      (PASTA)
%   Lq        = sum_{n>c} (n-c) p_n,  L = sum n p_n
%   Pab       = theta*Lq/lam  (abandonment rate
%               theta*Lq over arrival rate lam)
%   ASA       = Lq/lam  (mean queue time of ALL calls,
%               served and abandoned alike, by Little)
%   busy      = L - Lq, utilisation = busy/c,
%   served rate = lam*(1 - Pab).
% Flow check: lam = served + abandoned exactly.
%
% SL(t) by uniformisation of the tagged customer: an
% arrival who finds n >= c present takes queue
% position m = n - c + 1 (m = 1 is the front). From
% position m the customer advances to m - 1 at rate
% c*mu + (m-1)*theta (a service completion, or an
% abandonment ahead) and abandons at rate theta;
% m = 0 means in service. The initial position law is
% the PASTA distribution above (m = 0 with probability
% 1 - P(wait)); the position chain is uniformised at
% rate nu = c*mu + M*theta and summed against the
% Poisson(nu*t) weights. The witness instead builds
% the tagged generator and exponentiates it (scipy
% expm), a different route to the same number.
%
% Staffing: c sweep 18..28 printed; cost optimum by
% exhaustive scan c = 18..28; smallest c with
% SL(20 s) >= 0.80 and smallest c with Pab <= 0.01,
% each with the value at c - 1. Sensitivity: patience
% theta = 1.5, 3, 6, 12, 24 (mean patience 40, 20, 10,
% 5, 2.5 minutes), base staffing priced and staffing
% re-optimised at each theta; then six cost scenarios
% re-optimised. Comparison on the same load at
% c = 21, 22, 25: Erlang A against Erlang C (theta -> 0,
% infinite patience: Pw, Lq = Pw*rho/(1-rho),
% SL = 1 - Pw*exp(-(c*mu-lam)*t)) and Erlang B (no
% queue at all: blocking recursion). Limit cases at
% c = 22: theta = 0.06 (mean patience 1000 minutes,
% near Erlang C) and theta = 6000 (mean patience
% 0.6 seconds, near Erlang B: Pab -> B(a,c)).
% Hand case M/M/1+M, lam = mu = theta = 1: weights
% w_n = 1/n!, so N ~ Poisson(1): P(wait) = 1 - e^-1,
% L = 1, Lq = e^-1, Pab = e^-1, busy = 1 - e^-1,
% checked against e^-1 in the witness.
%
% Printed values, in order, one per line (253 total):
%   lam; mu; theta; c0; cs; cw; cab; tSL seconds. (8)
%   Base: a; a/c0; Pab; P(wait); 1-P(wait);
%     Pab/P(wait); L; Lq; ASA seconds; busy;
%     utilisation; served rate; abandoned rate;
%     SL(20 s); p0.                              (15)
%   Stationary p_0 .. p_32; tail P(N > 32).      (34)
%   Base cost: agents; waiting; abandonment;
%     total.                                      (4)
%   c sweep 18..28, each: c; Pab; P(wait); Lq;
%     SL(20 s); cost.                        (11*6)
%   Cost optimum: c; cost; Pab; P(wait); Lq;
%     SL(20 s); saving percent vs base.           (7)
%   Smallest c with SL >= 0.80: c; SL(c); SL(c-1);
%     smallest c with Pab <= 0.01: c; Pab(c);
%     Pab(c-1).                                   (6)
%   Theta sensitivity, 5 thetas, each: theta;
%     patience minutes; Pab at c0; P(wait) at c0;
%     Lq at c0; SL at c0; cost at c0; optimal c;
%     optimal cost.                           (5*9)
%   Cost sensitivity, 6 scenarios, each: cs; cw;
%     cab; best c; cost.                      (6*5)
%   A/C/B comparison c = 21, 22, 25, each: c;
%     A Pab; A P(wait); A Lq; A SL; C Pw; C Lq;
%     C SL; B blocking.                       (3*9)
%   Limits at c = 22: theta=0.06 Pab; P(wait); Lq;
%     theta=6000 Pab; P(wait); Lq.                (6)
%   Hand case: Pab; P(wait); L; Lq; busy.         (5)
lam = 300;
mu = 15;
theta = 6;
c0 = 22;
cs = 25;
cw = 30;
cab = 15;
tsl = 20 / 3600;

fprintf('%.10g\n', lam);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', theta);
fprintf('%.10g\n', c0);
fprintf('%.10g\n', cs);
fprintf('%.10g\n', cw);
fprintf('%.10g\n', cab);
fprintf('%.10g\n', 20);

% Base staffing.
[pab, pwait, L, Lq, p0, busy] = erlanga_metrics(lam, mu, c0, theta);
a = lam / mu;
fprintf('%.10g\n', a);
fprintf('%.10g\n', a / c0);
fprintf('%.10g\n', pab);
fprintf('%.10g\n', pwait);
fprintf('%.10g\n', 1 - pwait);
fprintf('%.10g\n', pab / pwait);
fprintf('%.10g\n', L);
fprintf('%.10g\n', Lq);
fprintf('%.10g\n', 3600 * Lq / lam);
fprintf('%.10g\n', busy);
fprintf('%.10g\n', busy / c0);
fprintf('%.10g\n', lam * (1 - pab));
fprintf('%.10g\n', lam * pab);
fprintf('%.10g\n', erlanga_sl(lam, mu, c0, theta, tsl));
fprintf('%.10g\n', p0);

% Stationary distribution of the base design.
w = zeros(1, 801);
w(1) = 1;
wsum = 1;
nlast = 800;
for n = 1:800
    if n <= c0
        dn = n * mu;
    else
        dn = c0 * mu + (n - c0) * theta;
    end
    w(n + 1) = w(n) * lam / dn;
    wsum = wsum + w(n + 1);
    if n > c0 + 20 && w(n + 1) < 1e-17 * wsum
        nlast = n;
        break;
    end
end
head = 0;
for n = 0:32
    fprintf('%.10g\n', w(n + 1) / wsum);
    head = head + w(n + 1) / wsum;
end
fprintf('%.10g\n', 1 - head);

basecost = cs * c0 + cw * Lq + cab * lam * pab;
fprintf('%.10g\n', cs * c0);
fprintf('%.10g\n', cw * Lq);
fprintf('%.10g\n', cab * lam * pab);
fprintf('%.10g\n', basecost);

% Staffing sweep; the table is kept (index c - 17)
% and reused by the optimum, the staffing rules, the
% cost sensitivity and the A/C/B comparison below.
pabtab = zeros(1, 11);
pwaittab = zeros(1, 11);
lqtab = zeros(1, 11);
sltab = zeros(1, 11);
for c = 18:28
    [pb, pw, ll, lq, pp, bb] = erlanga_metrics(lam, mu, c, theta);
    pabtab(c - 17) = pb;
    pwaittab(c - 17) = pw;
    lqtab(c - 17) = lq;
    sltab(c - 17) = erlanga_sl(lam, mu, c, theta, tsl);
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', pb);
    fprintf('%.10g\n', pw);
    fprintf('%.10g\n', lq);
    fprintf('%.10g\n', sltab(c - 17));
    fprintf('%.10g\n', cs * c + cw * lq + cab * lam * pb);
end

% Cost optimum over c = 18..28.
bestcost = 1e30;
bestc = 0;
for c = 18:28
    cost = cs * c + cw * lqtab(c - 17) + cab * lam * pabtab(c - 17);
    if cost < bestcost
        bestcost = cost;
        bestc = c;
    end
end
fprintf('%.10g\n', bestc);
fprintf('%.10g\n', bestcost);
fprintf('%.10g\n', pabtab(bestc - 17));
fprintf('%.10g\n', pwaittab(bestc - 17));
fprintf('%.10g\n', lqtab(bestc - 17));
fprintf('%.10g\n', sltab(bestc - 17));
fprintf('%.10g\n', 100 * (basecost - bestcost) / basecost);

% Service-level and abandonment staffing rules.
csl = 0;
cab1 = 0;
for c = 18:28
    if csl == 0
        if sltab(c - 17) >= 0.80
            csl = c;
        end
    end
    if cab1 == 0
        if pabtab(c - 17) <= 0.01
            cab1 = c;
        end
    end
end
fprintf('%.10g\n', csl);
fprintf('%.10g\n', sltab(csl - 17));
fprintf('%.10g\n', sltab(csl - 18));
fprintf('%.10g\n', cab1);
fprintf('%.10g\n', pabtab(cab1 - 17));
fprintf('%.10g\n', pabtab(cab1 - 18));

% Patience sensitivity.
thetas = [1.5 3 6 12 24];
for ti = 1:5
    th = thetas(ti);
    [pb, pw, ll, lq, pp, bb] = erlanga_metrics(lam, mu, c0, th);
    fprintf('%.10g\n', th);
    fprintf('%.10g\n', 60 / th);
    fprintf('%.10g\n', pb);
    fprintf('%.10g\n', pw);
    fprintf('%.10g\n', lq);
    fprintf('%.10g\n', erlanga_sl(lam, mu, c0, th, tsl));
    fprintf('%.10g\n', cs * c0 + cw * lq + cab * lam * pb);
    bc = 1e30;
    bcc = 0;
    for c = 18:28
        [pb2, pw2, ll2, lq2, pp2, bb2] = erlanga_metrics(lam, mu, c, th);
        cost = cs * c + cw * lq2 + cab * lam * pb2;
        if cost < bc
            bc = cost;
            bcc = c;
        end
    end
    fprintf('%.10g\n', bcc);
    fprintf('%.10g\n', bc);
end

% Cost sensitivity: six scenarios, re-optimised.
scen = [25 15 15; 25 60 15; 25 30 7.5; ...
        25 30 30; 20 30 15; 35 30 15];
for s = 1:6
    scs = scen(s, 1);
    scw = scen(s, 2);
    sca = scen(s, 3);
    bc = 1e30;
    bcc = 0;
    for c = 18:28
        cost = scs * c + scw * lqtab(c - 17) + sca * lam * pabtab(c - 17);
        if cost < bc
            bc = cost;
            bcc = c;
        end
    end
    fprintf('%.10g\n', scs);
    fprintf('%.10g\n', scw);
    fprintf('%.10g\n', sca);
    fprintf('%.10g\n', bcc);
    fprintf('%.10g\n', bc);
end

% Erlang A against Erlang C and Erlang B, same load.
for ci = 1:3
    c = 20 + ci;
    if ci == 3
        c = 25;
    end
    pwc = erlangc_pw(a, c);
    rho = a / c;
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', pabtab(c - 17));
    fprintf('%.10g\n', pwaittab(c - 17));
    fprintf('%.10g\n', lqtab(c - 17));
    fprintf('%.10g\n', sltab(c - 17));
    fprintf('%.10g\n', pwc);
    fprintf('%.10g\n', pwc * rho / (1 - rho));
    fprintf('%.10g\n', 1 - pwc * exp(-(c * mu - lam) * tsl));
    fprintf('%.10g\n', erlangb_block(a, c));
end

% Limit cases at c = 22.
[pb, pw, ll, lq, pp, bb] = erlanga_metrics(lam, mu, c0, 0.06);
fprintf('%.10g\n', pb);
fprintf('%.10g\n', pw);
fprintf('%.10g\n', lq);
[pb, pw, ll, lq, pp, bb] = erlanga_metrics(lam, mu, c0, 6000);
fprintf('%.10g\n', pb);
fprintf('%.10g\n', pw);
fprintf('%.10g\n', lq);

% Hand case M/M/1+M, lam = mu = theta = 1.
[pb, pw, ll, lq, pp, bb] = erlanga_metrics(1, 1, 1, 1);
fprintf('%.10g\n', pb);
fprintf('%.10g\n', pw);
fprintf('%.10g\n', ll);
fprintf('%.10g\n', lq);
fprintf('%.10g\n', bb);

function [pab, pwait, L, Lq, p0, busy] = erlanga_metrics(lam, mu, c, theta)
    w = zeros(1, 801);
    w(1) = 1;
    wsum = 1;
    nlast = 800;
    for n = 1:800
        if n <= c
            dn = n * mu;
        else
            dn = c * mu + (n - c) * theta;
        end
        w(n + 1) = w(n) * lam / dn;
        wsum = wsum + w(n + 1);
        if n > c + 20 && w(n + 1) < 1e-17 * wsum
            nlast = n;
            break;
        end
    end
    p0 = w(1) / wsum;
    L = 0;
    Lq = 0;
    pwait = 0;
    for n = 0:nlast
        pn = w(n + 1) / wsum;
        L = L + n * pn;
        if n > c
            Lq = Lq + (n - c) * pn;
        end
        if n >= c
            pwait = pwait + pn;
        end
    end
    pab = theta * Lq / lam;
    busy = L - Lq;
end

function sl = erlanga_sl(lam, mu, c, theta, t)
    % Tagged-customer position chain, uniformised.
    w = zeros(1, 801);
    w(1) = 1;
    wsum = 1;
    N = 800;
    for n = 1:800
        if n <= c
            dn = n * mu;
        else
            dn = c * mu + (n - c) * theta;
        end
        w(n + 1) = w(n) * lam / dn;
        wsum = wsum + w(n + 1);
        if n > c + 20 && w(n + 1) < 1e-17 * wsum
            N = n;
            break;
        end
    end
    M = N - c + 1;
    % v(m + 1) = probability at position m, m = 0..M;
    % v(M + 2) = abandoned. Position 0 = in service.
    v = zeros(1, M + 2);
    imm = 0;
    for n = 0:(c - 1)
        imm = imm + w(n + 1) / wsum;
    end
    v(1) = imm;
    for n = c:N
        v(n - c + 2) = w(n + 1) / wsum;
    end
    nu = c * mu + M * theta;
    x = nu * t;
    pmf = exp(-x);
    cum = pmf;
    sl = pmf * v(1);
    k = 0;
    while cum < 1 - 1e-15 && k < 300
        vn = zeros(1, M + 2);
        vn(1) = v(1);
        vn(M + 2) = v(M + 2);
        for m = 1:M
            adv = c * mu + (m - 1) * theta;
            stay = 1 - (adv + theta) / nu;
            vn(m + 1) = vn(m + 1) + v(m + 1) * stay;
            vn(m) = vn(m) + v(m + 1) * adv / nu;
            vn(M + 2) = vn(M + 2) + v(m + 1) * theta / nu;
        end
        v = vn;
        k = k + 1;
        pmf = pmf * x / k;
        cum = cum + pmf;
        sl = sl + pmf * v(1);
    end
end

function pw = erlangc_pw(a, c)
    term = 1;
    s = 1;
    for k = 1:(c - 1)
        term = term * a / k;
        s = s + term;
    end
    term = term * a / c;
    t = term / (1 - a / c);
    pw = t / (s + t);
end

function b = erlangb_block(a, c)
    b = 1;
    for k = 1:c
        b = a * b / (k + a * b);
    end
end
