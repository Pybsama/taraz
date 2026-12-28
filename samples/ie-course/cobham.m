% Cobham's formula: nonpreemptive priority
% in the M/G/1 queue, the conservation law
% that priority cannot break, the c-mu rule
% for the best priority order, preemptive
% resume against nonpreemption, and the
% starvation of the lowest class.
% The course set had single-class queues,
% but no priority workflow: no class-wise
% waiting, no statement of what priority
% can and cannot buy, no ordering rule.
% This is that workflow.
%
% References: Cobham (1954) for the mean
% waiting time under nonpreemptive
% priority; Kleinrock (1975), Queueing
% Systems vol. 1, for the conservation law
% and the preemptive-resume mean response;
% Smith (1956) for the c-mu ordering rule
% (order by decreasing h_k / E[S_k] to
% minimise the holding-cost rate);
% Pollaczek-Khinchine for the single-class
% reduction.  Standard statements also in
% Gross, Shortle, Thompson and Harris,
% Fundamentals of Queueing Theory.
%
% Model.  Three classes, Poisson arrivals
% lambda = [0.4 0.3 0.2], mean services
% E[S] = [0.5 1.0 1.5], squared coeffi-
% cients of variation Cs^2 = [0.5 1 2], so
% E[S^2] = (1 + Cs^2) E[S]^2.  Loads
% rho = [0.2 0.3 0.3], total 0.8; cumulative
% loads sigma = [0.2 0.5 0.8].  A job in
% service is never interrupted; at each
% completion the waiting job of highest
% priority (class 1 first) enters service,
% first-come first-served within a class.
% Cobham: with the mean residual work
% W0 = (1/2) sum_k lambda_k E[S_k^2],
%   Wq_k = W0 / ((1 - sigma_{k-1})
%                (1 - sigma_k)).
% Here W0 = 1.05, of which class 3 alone
% contributes 0.675 (64.3%): the long,
% variable low-priority jobs dominate the
% residual work every arrival must wait
% behind, including class 1.  That is the
% price of nonpreemption, and no priority
% assignment removes it.
%
% Headline.  Wq = [1.3125 2.625 10.5]
% against 5.25 for every class under FCFS
% (W0 / (1 - rho)): class 1 waits a
% quarter of FCFS, class 3 waits double.
% Priority creates no capacity.  Klein-
% rock's conservation law,
%   sum_k rho_k Wq_k = rho W0 / (1 - rho)
%                    = 4.2,
% holds for every work-conserving order:
% the witness checks it on all six
% priority permutations.  What the order
% does move is the holding-cost rate
% sum_k h_k lambda_k Wq_k with
% h = [10 4 1]: 10.5 in the c-mu order
% 1-2-3 (h_k / E[S_k] = [20 4 0.667],
% decreasing), 28.35 under FCFS, and
% 57.3 in the reversed order 3-2-1, 5.46
% times the best.  Same server, same work,
% same conservation sum; only who waits.
%
% Preemptive resume.  If a class-1 arrival
% may interrupt a lower job (resumed later
% with no loss), the mean response is
%   T_k = E[S_k] / (1 - sigma_{k-1})
%       + W0_k / ((1 - sigma_{k-1})
%                 (1 - sigma_k)),
% W0_k the residual sum over classes up to
% k.  T falls to [0.59375 2.1875] for
% classes 1-2 against nonpreemptive
% [1.8125 3.625], but class 3 rises from
% 12 to 13.5: its service is stretched by
% every higher arrival.  Preemption is a
% transfer, not a gain, and it is bought
% with interruption the model prices at
% zero -- setup loss, cache loss and human
% context loss are all outside it.
%
% Variance.  Wq is exactly proportional to
% (1 + Cs^2) when all classes share one
% Cs^2: deterministic service (Cs^2 = 0)
% gives Wq_3 = 4.25, exponential 8.5,
% Cs^2 = 9 gives 42.5, a factor 10 for a
% factor 10 in (1 + Cs^2).  Worse, class
% 3's variance alone taxes class 1 through
% W0: raising only Cs_3^2 from 2 to 19
% lifts Wq_1 from 1.3125 to 6.09375 --
% above the FCFS wait of the headline
% system -- while class 3's share of W0
% rises to 92.3%.  Priority cannot shield
% the top class from the bottom class's
% variability under nonpreemption.
%
% Starvation, the honest failure.  Hold
% classes 2-3 fixed and raise rho_1 toward
% 0.4, where total load reaches 1.  At
% rho_1 = 0.395 (total 0.995) Wq_1 is still
% only 1.856, Wq_2 is 6.087, and Wq_3 is
% 736.5, 397 times Wq_1.  Past the edge
% there is no steady state for the low
% class at all: at rho_1 = 0.6 the cumu-
% lative load sigma_2 = 0.9 still leaves
% Wq_1 = 3 and Wq_2 = 30 finite, but total
% load 1.2 means class 3's queue grows
% without bound -- starvation proper, while
% the top classes look healthy on every
% dashboard that averages or samples them.
% The same asymmetry appears when all loads
% scale together: at scale 1.24 (rho =
% 0.992) Wq_3 / Wq_1 = 247.  A priority
% system without aging, admission control
% or a load cap on the top classes has no
% floor under the bottom class; Cobham's
% formula is the warning, not the remedy.
%
% Printed stream, in order: parameters
% (lambda, E[S], Cs^2, h, three each);
% headline class rows (rho, sigma, W0
% contribution, Wq, T, Lq, L, Wq/FCFS) for
% classes 1-3; summary (W0, total rho,
% FCFS Wq, conservation left, conservation
% right, cost rate priority, cost rate
% FCFS); preemptive rows (T preemptive,
% ratio to nonpreemptive T) for classes
% 1-3; permutation rows (order code,
% Wq_1, Wq_2, Wq_3, cost rate, conserva-
% tion sum) for the six orders 123, 132,
% 213, 231, 312, 321; common-Cs^2 rows
% (Cs^2, W0, Wq_1, Wq_2, Wq_3) for Cs^2 in
% [0 0.5 1 2 4 9]; class-3-Cs^2 rows
% (Cs_3^2, W0, Wq_1, Wq_3, class-3 share
% of W0) for Cs_3^2 in [0 1 2 4 9 19];
% starvation rows (rho_1, sigma_3, W0,
% Wq_1, Wq_2, Wq_3) for rho_1 in
% [0.2 0.3 0.35 0.38 0.39 0.395]; load-
% scale rows (scale, rho, W0, Wq_1, Wq_3,
% FCFS Wq, Wq_3/Wq_1) for scale in
% [0.5 0.8 1 1.1 1.2 1.24]; instability
% case (rho_1, sigma_2, sigma_3, W0, Wq_1,
% Wq_2) at rho_1 = 0.6; eight flags.

lam = [0.4 0.3 0.2];
mean = [0.5 1.0 1.5];
cs2 = [0.5 1.0 2.0];
h = [10 4 1];
ord = [1 2 3];
for k = 1:3
    fprintf('%.10g\n', lam(k));
end
for k = 1:3
    fprintf('%.10g\n', mean(k));
end
for k = 1:3
    fprintf('%.10g\n', cs2(k));
end
for k = 1:3
    fprintf('%.10g\n', h(k));
end

[Wq, W0] = cobham(lam, mean, cs2, ord);
rhoTot = 0;
for k = 1:3
    rhoTot = rhoTot + lam(k) * mean(k);
end
fcfs = W0 / (1 - rhoTot);
sig = 0;
cons = 0;
costPri = 0;
costFcfs = 0;
for k = 1:3
    rho = lam(k) * mean(k);
    sig = sig + rho;
    contrib = 0.5 * lam(k) ...
        * (1 + cs2(k)) * mean(k)^2;
    T = Wq(k) + mean(k);
    fprintf('%.10g\n', rho);
    fprintf('%.10g\n', sig);
    fprintf('%.10g\n', contrib);
    fprintf('%.10g\n', Wq(k));
    fprintf('%.10g\n', T);
    fprintf('%.10g\n', lam(k) * Wq(k));
    fprintf('%.10g\n', lam(k) * T);
    fprintf('%.10g\n', Wq(k) / fcfs);
    cons = cons + rho * Wq(k);
    costPri = costPri + h(k) * lam(k) * Wq(k);
    costFcfs = costFcfs + h(k) * lam(k) * fcfs;
end
fprintf('%.10g\n', W0);
fprintf('%.10g\n', rhoTot);
fprintf('%.10g\n', fcfs);
fprintf('%.10g\n', cons);
fprintf('%.10g\n', rhoTot * W0 / (1 - rhoTot));
fprintf('%.10g\n', costPri);
fprintf('%.10g\n', costFcfs);

% Preemptive resume mean response.
sigPrev = 0;
sig = 0;
W0k = 0;
Tpr = zeros(1, 3);
for k = 1:3
    sig = sig + lam(k) * mean(k);
    W0k = W0k + 0.5 * lam(k) ...
        * (1 + cs2(k)) * mean(k)^2;
    Tpr(k) = mean(k) / (1 - sigPrev) ...
        + W0k / ((1 - sigPrev) * (1 - sig));
    fprintf('%.10g\n', Tpr(k));
    fprintf('%.10g\n', ...
        Tpr(k) / (Wq(k) + mean(k)));
    sigPrev = sig;
end

% All six priority orders.
perms = [1 2 3; 1 3 2; 2 1 3; ...
         2 3 1; 3 1 2; 3 2 1];
bestCost = 1e30;
worstCost = 0;
for i = 1:6
    o = [perms(i, 1) perms(i, 2) perms(i, 3)];
    [Wp, W0p] = cobham(lam, mean, cs2, o);
    cp = 0;
    kp = 0;
    for k = 1:3
        cp = cp + h(k) * lam(k) * Wp(k);
        kp = kp + lam(k) * mean(k) * Wp(k);
    end
    fprintf('%.10g\n', ...
        o(1) * 100 + o(2) * 10 + o(3));
    fprintf('%.10g\n', Wp(1));
    fprintf('%.10g\n', Wp(2));
    fprintf('%.10g\n', Wp(3));
    fprintf('%.10g\n', cp);
    fprintf('%.10g\n', kp);
    if cp < bestCost
        bestCost = cp;
    end
    if cp > worstCost
        worstCost = cp;
    end
end

% Common Cs^2 sweep.
cs = [0 0.5 1 2 4 9];
for i = 1:6
    c = cs(i);
    [Wc, W0c] = cobham(lam, mean, ...
        [c c c], ord);
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', W0c);
    fprintf('%.10g\n', Wc(1));
    fprintf('%.10g\n', Wc(2));
    fprintf('%.10g\n', Wc(3));
end

% Class-3 Cs^2 sweep: variance of the
% bottom class taxes the top class.
cs3 = [0 1 2 4 9 19];
wq1At19 = 0;
for i = 1:6
    c = cs3(i);
    [Wc, W0c] = cobham(lam, mean, ...
        [cs2(1) cs2(2) c], ord);
    contrib3 = 0.5 * lam(3) ...
        * (1 + c) * mean(3)^2;
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', W0c);
    fprintf('%.10g\n', Wc(1));
    fprintf('%.10g\n', Wc(3));
    fprintf('%.10g\n', contrib3 / W0c);
    if c == 19
        wq1At19 = Wc(1);
    end
end

% Starvation: rho_1 rises, classes 2-3
% fixed, total load approaches 1.
rho1s = [0.2 0.3 0.35 0.38 0.39 0.395];
starWq1 = 0;
starWq3 = 0;
for i = 1:6
    r1 = rho1s(i);
    lamS = [r1 / mean(1) lam(2) lam(3)];
    [Ws, W0s] = cobham(lamS, mean, cs2, ord);
    fprintf('%.10g\n', r1);
    fprintf('%.10g\n', r1 + 0.6);
    fprintf('%.10g\n', W0s);
    fprintf('%.10g\n', Ws(1));
    fprintf('%.10g\n', Ws(2));
    fprintf('%.10g\n', Ws(3));
    if r1 == 0.395
        starWq1 = Ws(1);
        starWq3 = Ws(3);
    end
end

% Load scale: all arrival rates scaled.
scales = [0.5 0.8 1 1.1 1.2 1.24];
ratioAt124 = 0;
for i = 1:6
    s = scales(i);
    lamS = [lam(1) * s lam(2) * s lam(3) * s];
    [Ws, W0s] = cobham(lamS, mean, cs2, ord);
    rhoS = rhoTot * s;
    fprintf('%.10g\n', s);
    fprintf('%.10g\n', rhoS);
    fprintf('%.10g\n', W0s);
    fprintf('%.10g\n', Ws(1));
    fprintf('%.10g\n', Ws(3));
    fprintf('%.10g\n', W0s / (1 - rhoS));
    fprintf('%.10g\n', Ws(3) / Ws(1));
    if s == 1.24
        ratioAt124 = Ws(3) / Ws(1);
    end
end

% Instability case rho_1 = 0.6: classes
% 1-2 still have finite Cobham waits
% (sigma_2 = 0.9), class 3 has no steady
% state at total load 1.2.  Wq_3 is not
% printed: the formula's denominator is
% negative there, which is the algebra
% saying the queue diverges.
lamI = [0.6 / mean(1) lam(2) lam(3)];
[Wi, W0i] = cobham(lamI, mean, cs2, ord);
fprintf('%.10g\n', 0.6);
fprintf('%.10g\n', 0.9);
fprintf('%.10g\n', 1.2);
fprintf('%.10g\n', W0i);
fprintf('%.10g\n', Wi(1));
fprintf('%.10g\n', Wi(2));

% Flags.
fprintf('%.10g\n', ...
    flag(Wq(1) < fcfs && Wq(3) > fcfs));
fprintf('%.10g\n', flag(abs(cons ...
    - rhoTot * W0 / (1 - rhoTot)) < 1e-9));
fprintf('%.10g\n', flag( ...
    abs(bestCost - costPri) < 1e-9 ...
    && worstCost > 5 * bestCost));
fprintf('%.10g\n', flag( ...
    Tpr(1) < Wq(1) + mean(1) ...
    && Tpr(3) > Wq(3) + mean(3)));
fprintf('%.10g\n', ...
    flag(starWq3 > 300 * starWq1));
fprintf('%.10g\n', flag(0.9 < 1 && 1.2 > 1 ...
    && Wi(2) > 0));
fprintf('%.10g\n', flag(wq1At19 > fcfs));
fprintf('%.10g\n', flag(ratioAt124 > 200));

function [Wq, W0] = cobham(lam, mean, cs2, ord)
    % Cobham mean queue waits, returned in
    % original class order, for the priority
    % order ord (first element highest).
    W0 = 0;
    for k = 1:3
        W0 = W0 + 0.5 * lam(k) ...
            * (1 + cs2(k)) * mean(k)^2;
    end
    Wq = zeros(1, 3);
    sigPrev = 0;
    sig = 0;
    for i = 1:3
        k = ord(i);
        sig = sig + lam(k) * mean(k);
        Wq(k) = W0 / ((1 - sigPrev) ...
            * (1 - sig));
        sigPrev = sig;
    end
end

function f = flag(cond)
    if cond
        f = 1;
    else
        f = 0;
    end
end
