% Finite-capacity queue M/M/c/K: c servers, room for
% K customers in total (in service + waiting); an
% arrival who finds K present is blocked and lost.
% This workflow is absent from the other samples:
% queue.m / erlangc.m treat infinite waiting room
% (nobody is ever lost) and priority.m one server;
% here the questions are how many are turned away,
% what the admitted stream actually experiences, and
% how many servers and how much buffer to buy.
%
% Data provenance, stated plainly: the parameters are
% SYNTHETIC, chosen for this workflow, not measured
% from a real station. A service desk story, per hour:
%   lam = 20 arrivals/hour, mu = 6/hour per server
%         (10-minute mean service), base design
%         c = 3 servers, K = 9 places (6 waiting).
% Offered load a = lam/mu = 3.333..., offered
% utilisation rho = a/c = 1.111... > 1: an infinite
% queue would be unstable, yet the finite room keeps
% this system stationary by shedding load. That is
% the point of the model.
%   cs    = 40 per server-hour,
%   cw    = 15 per queued customer-hour (on Lq),
%   clost = 25 per blocked (lost) customer.
% Hourly cost = cs*c + cw*Lq + clost*lam*pK.
%
% Stationary law (birth-death, PASTA): with weights
% w_0 = 1, w_n = w_{n-1} * a / min(n, c), p_n =
% w_n / sum(w). Blocking pK = p_K; admitted rate
% lam_eff = lam*(1 - pK); lost rate lam*pK;
% L = sum n p_n, Lq = sum_{n>c} (n-c) p_n;
% W = L/lam_eff, Wq = Lq/lam_eff (Little, admitted
% stream only -- using lam here would be wrong);
% mean busy servers = lam_eff/mu, utilisation
% = lam_eff/(c*mu). P(wait) below is the PASTA share
% of arrivals who are admitted but must queue,
% sum_{c<=n<K} p_n; P(empty) = p_0. The weight
% recurrence needs no division by (1 - rho), so
% rho = 1 and rho > 1 are handled by the same code
% (a rho = 1 case is printed near the end).
%
% Design search: c = 2..6, buffer K - c = 0..25
% (130 designs), hourly cost as above. Sweeps first:
% K at fixed c = 3, then c at fixed total room K = 9
% (more servers, less buffer). Sensitivity: six cost
% scenarios (waiting / lost / server cost halved,
% doubled, ...), each re-optimised over the grid;
% then arrival rate scaled by 0.8, 0.9, 1.1, 1.2,
% pricing the base design and the re-optimised one.
%
% Special cases printed at the end: rho = 1 exactly
% (lam = 18, c = 3, K = 8); the pure loss system
% K = c = 3 (Erlang B, Lq = 0); and a hand case
% M/M/1/2, lam = 2, mu = 3: weights 1, 2/3, 4/9,
% p = [9/19, 6/19, 4/19], pK = 4/19,
% lam_eff = 30/19, L = 14/19, Lq = 4/19,
% W = 7/15, Wq = 2/15, utilisation = 10/19,
% worked in exact fractions in the witness.
%
% Printed values, in order, one per line (216 total):
%   lam; mu; c; K; cs; cw; clost.               (7)
%   Base: a; rho; pK; lam_eff; lost rate; L; Lq;
%     W; Wq; busy servers; utilisation; P(wait);
%     P(empty).                                (13)
%   Stationary p_0 .. p_K.                     (10)
%   Base cost: server; waiting; lost; total.    (4)
%   K sweep, c = 3, K = 3..15, each:
%     K; pK; Lq; total cost.               (13*4)
%   c sweep, K = 9, c = 2..6, each:
%     c; pK; Lq; utilisation; total cost.   (5*5)
%   Grid optimum: c; K; buffer; cost; pK; Lq;
%     lam_eff; utilisation; Wq;
%     saving percent vs base.                 (10)
%   Best per c = 2..6, each: c; best K; cost.(5*3)
%   Cost sensitivity, 6 scenarios, each:
%     cs; cw; clost; best c; best K; cost.  (6*6)
%   Arrival sensitivity, factors 0.8 0.9 1.1 1.2,
%     each: factor; base pK; base cost;
%     optimal c; optimal K; optimal cost.   (4*6)
%   rho = 1 case: lam; pK; lam_eff; L; Lq; Wq;
%     utilisation.                              (7)
%   Loss case K = c: pK; lam_eff; L; utilisation.(4)
%   Hand case M/M/1/2: lam; mu; pK; lam_eff; L;
%     Lq; W; Wq; utilisation.                   (9)
lam = 20;
mu = 6;
c0 = 3;
K0 = 9;
cs = 40;
cw = 15;
clost = 25;

fprintf('%.10g\n', lam);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', c0);
fprintf('%.10g\n', K0);
fprintf('%.10g\n', cs);
fprintf('%.10g\n', cw);
fprintf('%.10g\n', clost);

% Base design.
[pK, L, Lq, pwait, pempty] = mmck_metrics(lam, mu, c0, K0);
a = lam / mu;
lameff = lam * (1 - pK);
fprintf('%.10g\n', a);
fprintf('%.10g\n', a / c0);
fprintf('%.10g\n', pK);
fprintf('%.10g\n', lameff);
fprintf('%.10g\n', lam * pK);
fprintf('%.10g\n', L);
fprintf('%.10g\n', Lq);
fprintf('%.10g\n', L / lameff);
fprintf('%.10g\n', Lq / lameff);
fprintf('%.10g\n', lameff / mu);
fprintf('%.10g\n', lameff / (c0 * mu));
fprintf('%.10g\n', pwait);
fprintf('%.10g\n', pempty);

% Stationary distribution of the base design.
w = zeros(1, K0 + 1);
w(1) = 1;
for n = 1:K0
    w(n + 1) = w(n) * a / min(n, c0);
end
wsum = 0;
for n = 1:(K0 + 1)
    wsum = wsum + w(n);
end
for n = 1:(K0 + 1)
    fprintf('%.10g\n', w(n) / wsum);
end

basecost = cs * c0 + cw * Lq + clost * lam * pK;
fprintf('%.10g\n', cs * c0);
fprintf('%.10g\n', cw * Lq);
fprintf('%.10g\n', clost * lam * pK);
fprintf('%.10g\n', basecost);

% K sweep at c = 3.
for K = 3:15
    [pk, ll, lq, pw, pe] = mmck_metrics(lam, mu, c0, K);
    fprintf('%.10g\n', K);
    fprintf('%.10g\n', pk);
    fprintf('%.10g\n', lq);
    fprintf('%.10g\n', cs * c0 + cw * lq + clost * lam * pk);
end

% c sweep at fixed total room K = 9.
for c = 2:6
    [pk, ll, lq, pw, pe] = mmck_metrics(lam, mu, c, K0);
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', pk);
    fprintf('%.10g\n', lq);
    fprintf('%.10g\n', lam * (1 - pk) / (c * mu));
    fprintf('%.10g\n', cs * c + cw * lq + clost * lam * pk);
end

% Grid optimum and best design per c.
bestcost = 1e30;
bestc = 0;
bestK = 0;
for c = 2:6
    for buf = 0:25
        K = c + buf;
        [pk, ll, lq, pw, pe] = mmck_metrics(lam, mu, c, K);
        cost = cs * c + cw * lq + clost * lam * pk;
        if cost < bestcost
            bestcost = cost;
            bestc = c;
            bestK = K;
        end
    end
end
[pk, ll, lq, pw, pe] = mmck_metrics(lam, mu, bestc, bestK);
fprintf('%.10g\n', bestc);
fprintf('%.10g\n', bestK);
fprintf('%.10g\n', bestK - bestc);
fprintf('%.10g\n', bestcost);
fprintf('%.10g\n', pk);
fprintf('%.10g\n', lq);
fprintf('%.10g\n', lam * (1 - pk));
fprintf('%.10g\n', lam * (1 - pk) / (bestc * mu));
fprintf('%.10g\n', lq / (lam * (1 - pk)));
fprintf('%.10g\n', 100 * (basecost - bestcost) / basecost);
for c = 2:6
    bc = 1e30;
    bK = 0;
    for buf = 0:25
        K = c + buf;
        [pk, ll, lq, pw, pe] = mmck_metrics(lam, mu, c, K);
        cost = cs * c + cw * lq + clost * lam * pk;
        if cost < bc
            bc = cost;
            bK = K;
        end
    end
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', bK);
    fprintf('%.10g\n', bc);
end

% Cost sensitivity: six scenarios, re-optimised.
scen = [40 7.5 25; 40 30 25; 40 15 12.5; ...
        40 15 50; 30 15 25; 60 15 25];
for s = 1:6
    scs = scen(s, 1);
    scw = scen(s, 2);
    scl = scen(s, 3);
    bc = 1e30;
    bcc = 0;
    bK = 0;
    for c = 2:6
        for buf = 0:25
            K = c + buf;
            [pk, ll, lq, pw, pe] = mmck_metrics(lam, mu, c, K);
            cost = scs * c + scw * lq + scl * lam * pk;
            if cost < bc
                bc = cost;
                bcc = c;
                bK = K;
            end
        end
    end
    fprintf('%.10g\n', scs);
    fprintf('%.10g\n', scw);
    fprintf('%.10g\n', scl);
    fprintf('%.10g\n', bcc);
    fprintf('%.10g\n', bK);
    fprintf('%.10g\n', bc);
end

% Arrival-rate sensitivity.
factors = [0.8 0.9 1.1 1.2];
for fi = 1:4
    f = factors(fi);
    lamf = f * lam;
    [pk, ll, lq, pw, pe] = mmck_metrics(lamf, mu, c0, K0);
    fprintf('%.10g\n', f);
    fprintf('%.10g\n', pk);
    fprintf('%.10g\n', cs * c0 + cw * lq + clost * lamf * pk);
    bc = 1e30;
    bcc = 0;
    bK = 0;
    for c = 2:6
        for buf = 0:25
            K = c + buf;
            [pk2, ll2, lq2, pw2, pe2] = mmck_metrics(lamf, mu, c, K);
            cost = cs * c + cw * lq2 + clost * lamf * pk2;
            if cost < bc
                bc = cost;
                bcc = c;
                bK = K;
            end
        end
    end
    fprintf('%.10g\n', bcc);
    fprintf('%.10g\n', bK);
    fprintf('%.10g\n', bc);
end

% rho = 1 exactly: lam = 18, c = 3, K = 8.
[pk, ll, lq, pw, pe] = mmck_metrics(18, mu, 3, 8);
fprintf('%.10g\n', 18);
fprintf('%.10g\n', pk);
fprintf('%.10g\n', 18 * (1 - pk));
fprintf('%.10g\n', ll);
fprintf('%.10g\n', lq);
fprintf('%.10g\n', lq / (18 * (1 - pk)));
fprintf('%.10g\n', 18 * (1 - pk) / (3 * mu));

% Pure loss system K = c = 3 (Erlang B).
[pk, ll, lq, pw, pe] = mmck_metrics(lam, mu, 3, 3);
fprintf('%.10g\n', pk);
fprintf('%.10g\n', lam * (1 - pk));
fprintf('%.10g\n', ll);
fprintf('%.10g\n', lam * (1 - pk) / (3 * mu));

% Hand case M/M/1/2, lam = 2, mu = 3.
[pk, ll, lq, pw, pe] = mmck_metrics(2, 3, 1, 2);
fprintf('%.10g\n', 2);
fprintf('%.10g\n', 3);
fprintf('%.10g\n', pk);
fprintf('%.10g\n', 2 * (1 - pk));
fprintf('%.10g\n', ll);
fprintf('%.10g\n', lq);
fprintf('%.10g\n', ll / (2 * (1 - pk)));
fprintf('%.10g\n', lq / (2 * (1 - pk)));
fprintf('%.10g\n', 2 * (1 - pk) / 3);

function [pK, L, Lq, pwait, pempty] = mmck_metrics(lam, mu, c, K)
    a = lam / mu;
    w = zeros(1, K + 1);
    w(1) = 1;
    for n = 1:K
        w(n + 1) = w(n) * a / min(n, c);
    end
    wsum = 0;
    for n = 1:(K + 1)
        wsum = wsum + w(n);
    end
    pK = w(K + 1) / wsum;
    pempty = w(1) / wsum;
    L = 0;
    Lq = 0;
    pwait = 0;
    for n = 0:K
        pn = w(n + 1) / wsum;
        L = L + n * pn;
        if n > c
            Lq = Lq + (n - c) * pn;
        end
        if n >= c && n < K
            pwait = pwait + pn;
        end
    end
end
