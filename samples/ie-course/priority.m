% Multi-class priority queue: one server, K = 4 job
% classes, Poisson arrivals, general service times
% (M/G/1 with priorities). Class 1 is served first.
% This workflow is absent from the other samples:
% queue.m / mg1.m / erlangc.m treat a single class and
% jackson.m a network; here the question is what a
% priority order does to each class on ONE server.
%
% Data provenance, stated plainly: the parameters are
% SYNTHETIC, chosen for this workflow, not measured
% from a real station. A repair desk / triage station
% story: class 1 urgent short jobs, class 4 long
% highly variable background jobs.
%   lam  = arrival rate          [0.24 0.20 0.16 0.08]
%   ms   = mean service E[S]     [0.8  1.2  1.5  2.0]
%   cv   = service coeff. of variation [0.5 1 1.5 2]
%   cost = holding cost rate c   [4    9    3    6]
% Only the first two service moments enter the exact
% formulas: E[S^2] = (1 + cv^2) * E[S]^2.
% rho_k = lam_k * E[S_k], sigma_k = sum_{i<=k} rho_i,
% W0 = (1/2) * sum_k lam_k * E[S_k^2] is the mean
% residual service time seen by an arrival.
%
% Three disciplines on the same data:
% (a) Nonpreemptive priority (Cobham 1954): a job in
%     service is never interrupted,
%       Wq_k = W0 / ((1 - sigma_{k-1}) (1 - sigma_k)),
%       T_k = Wq_k + E[S_k], Lq_k = lam_k Wq_k,
%       L_k = lam_k T_k (Little).
% (b) FCFS baseline (Pollaczek-Khinchine):
%       Wq = W0 / (1 - rho) for every class.
% (c) Preemptive-resume priority: a higher class
%     interrupts at once, the interrupted job resumes
%     later with no loss,
%       T_k = E[S_k] / (1 - sigma_{k-1})
%             + W0_k / ((1 - sigma_{k-1})(1 - sigma_k)),
%       W0_k = (1/2) sum_{i<=k} lam_i E[S_i^2].
% Kleinrock's conservation law for work-conserving
% nonpreemptive disciplines:
%   sum_k rho_k Wq_k = rho * W0 / (1 - rho),
% the same value under FCFS and under any priority
% order: priority only redistributes waiting.
%
% Which order? Holding-cost rate sum_k c_k L_k is
% minimised by the c-mu rule (order by decreasing
% c_k / E[S_k]); all 24 orders are also enumerated
% here by brute force and the best is printed.
%
% What-if: all arrival rates scaled by alpha. The
% system is stable iff alpha * rho < 1, so
% alpha_max = 1 / rho. Wq at alpha = 1.05, 1.10, 1.15
% and the alpha where class-4 Wq reaches 50 (bisection)
% are printed. A swap of classes 1 and 2 is priced too.
%
% Hand case (2 classes, M/M/1 each): lam = [0.3 0.2],
% E[S] = [1 2], cv = [1 1]. rho = [0.3 0.4],
% E[S^2] = [2 8], W0 = 0.5*(0.3*2 + 0.2*8) = 1.1,
% Wq_1 = 1.1/(1*0.7) = 1.5714..., Wq_2 =
% 1.1/(0.7*0.3) = 5.2381..., worked in the witness.
%
% Printed values, in order, one per line (115 total):
%   K; lam; ms; cv; cost.                     (1+16)
%   rho; rho total; E[S^2]; W0; sigma.      (4+1+4+1+4)
%   Nonpreemptive: Wq; T; Lq; L; L total;
%     arrival-weighted mean T; conservation LHS;
%     conservation RHS.                  (16+1+1+1+1)
%   FCFS: Wq; T; L total.                     (1+4+1)
%   Preemptive: T; T - E[S]; L total.         (4+4+1)
%   c-mu values; cost rate of order 1-2-3-4;
%     best order (brute force, 24 orders);
%     its cost rate; saving percent vs 1-2-3-4;
%     FCFS cost rate.                    (4+1+4+1+1+1)
%   What-if alpha = 1.05, 1.10, 1.15, each:
%     alpha; rho total; Wq.                  (3*6)
%   alpha_max; alpha where Wq_4 = 50; Wq_4 there. (3)
%   Swap order 2-1-3-4: Wq by class; cost rate. (4+1)
%   Hand case: lam; ms; rho; W0; Wq; T.   (2+2+2+1+2+2)
K = 4;
lam = [0.24 0.20 0.16 0.08];
ms = [0.8 1.2 1.5 2.0];
cv = [0.5 1.0 1.5 2.0];
cost = [4 9 3 6];

fprintf('%.10g\n', K);
for k = 1:K
    fprintf('%.10g\n', lam(k));
end
for k = 1:K
    fprintf('%.10g\n', ms(k));
end
for k = 1:K
    fprintf('%.10g\n', cv(k));
end
for k = 1:K
    fprintf('%.10g\n', cost(k));
end

rho = zeros(1, K);
es2 = zeros(1, K);
sigma = zeros(1, K);
rhot = 0;
W0 = 0;
for k = 1:K
    rho(k) = lam(k) * ms(k);
    es2(k) = (1 + cv(k) * cv(k)) * ms(k) * ms(k);
    rhot = rhot + rho(k);
    sigma(k) = rhot;
    W0 = W0 + 0.5 * lam(k) * es2(k);
end
for k = 1:K
    fprintf('%.10g\n', rho(k));
end
fprintf('%.10g\n', rhot);
for k = 1:K
    fprintf('%.10g\n', es2(k));
end
fprintf('%.10g\n', W0);
for k = 1:K
    fprintf('%.10g\n', sigma(k));
end

% (a) Nonpreemptive priority, order 1-2-3-4.
Wq = zeros(1, K);
T = zeros(1, K);
Lq = zeros(1, K);
L = zeros(1, K);
sprev = 0;
for k = 1:K
    Wq(k) = W0 / ((1 - sprev) * (1 - sigma(k)));
    T(k) = Wq(k) + ms(k);
    Lq(k) = lam(k) * Wq(k);
    L(k) = lam(k) * T(k);
    sprev = sigma(k);
end
for k = 1:K
    fprintf('%.10g\n', Wq(k));
end
for k = 1:K
    fprintf('%.10g\n', T(k));
end
for k = 1:K
    fprintf('%.10g\n', Lq(k));
end
for k = 1:K
    fprintf('%.10g\n', L(k));
end
Ltot = 0;
lamt = 0;
cons = 0;
for k = 1:K
    Ltot = Ltot + L(k);
    lamt = lamt + lam(k);
    cons = cons + rho(k) * Wq(k);
end
fprintf('%.10g\n', Ltot);
fprintf('%.10g\n', Ltot / lamt);
fprintf('%.10g\n', cons);
fprintf('%.10g\n', rhot * W0 / (1 - rhot));

% (b) FCFS baseline.
Wqf = W0 / (1 - rhot);
fprintf('%.10g\n', Wqf);
Ltotf = 0;
for k = 1:K
    fprintf('%.10g\n', Wqf + ms(k));
    Ltotf = Ltotf + lam(k) * (Wqf + ms(k));
end
fprintf('%.10g\n', Ltotf);

% (c) Preemptive-resume priority.
Tp = zeros(1, K);
sprev = 0;
cum = 0;
for k = 1:K
    cum = cum + 0.5 * lam(k) * es2(k);
    Tp(k) = ms(k) / (1 - sprev) + cum / ((1 - sprev) * (1 - sigma(k)));
    sprev = sigma(k);
end
for k = 1:K
    fprintf('%.10g\n', Tp(k));
end
for k = 1:K
    fprintf('%.10g\n', Tp(k) - ms(k));
end
Ltotp = 0;
for k = 1:K
    Ltotp = Ltotp + lam(k) * Tp(k);
end
fprintf('%.10g\n', Ltotp);

% c-mu values and brute force over all 24 orders.
for k = 1:K
    fprintf('%.10g\n', cost(k) / ms(k));
end
costgiven = 0;
for k = 1:K
    costgiven = costgiven + cost(k) * L(k);
end
fprintf('%.10g\n', costgiven);
bestcost = 1e30;
bestord = [1 2 3 4];
for a = 1:K
    for b = 1:K
        for c2 = 1:K
            for d = 1:K
                if a ~= b && a ~= c2 && a ~= d && b ~= c2 && b ~= d && c2 ~= d
                    ord = [a b c2 d];
                    sp = 0;
                    cc = 0;
                    for j = 1:K
                        k = ord(j);
                        sp2 = sp + rho(k);
                        w = W0 / ((1 - sp) * (1 - sp2));
                        cc = cc + cost(k) * lam(k) * (w + ms(k));
                        sp = sp2;
                    end
                    if cc < bestcost
                        bestcost = cc;
                        bestord = ord;
                    end
                end
            end
        end
    end
end
for k = 1:K
    fprintf('%.10g\n', bestord(k));
end
fprintf('%.10g\n', bestcost);
fprintf('%.10g\n', 100 * (costgiven - bestcost) / costgiven);
costfcfs = 0;
for k = 1:K
    costfcfs = costfcfs + cost(k) * lam(k) * (Wqf + ms(k));
end
fprintf('%.10g\n', costfcfs);

% What-if: scale all arrival rates by alpha.
alphas = [1.05 1.10 1.15];
for ai = 1:3
    al = alphas(ai);
    fprintf('%.10g\n', al);
    fprintf('%.10g\n', al * rhot);
    sp = 0;
    for k = 1:K
        sp2 = sp + al * rho(k);
        fprintf('%.10g\n', al * W0 / ((1 - sp) * (1 - sp2)));
        sp = sp2;
    end
end
fprintf('%.10g\n', 1 / rhot);
% Bisection: alpha where class-4 Wq = 50.
lo = 1;
hi = 1 / rhot - 0.001;
for it = 1:80
    mid = 0.5 * (lo + hi);
    sp3 = mid * sigma(3);
    sp4 = mid * sigma(4);
    w4 = mid * W0 / ((1 - sp3) * (1 - sp4));
    if w4 < 50
        lo = mid;
    else
        hi = mid;
    end
end
fprintf('%.10g\n', lo);
sp3 = lo * sigma(3);
sp4 = lo * sigma(4);
fprintf('%.10g\n', lo * W0 / ((1 - sp3) * (1 - sp4)));

% Swap classes 1 and 2: order 2-1-3-4.
ord = [2 1 3 4];
Wqs = zeros(1, K);
sp = 0;
for j = 1:K
    k = ord(j);
    sp2 = sp + rho(k);
    Wqs(k) = W0 / ((1 - sp) * (1 - sp2));
    sp = sp2;
end
for k = 1:K
    fprintf('%.10g\n', Wqs(k));
end
costswap = 0;
for k = 1:K
    costswap = costswap + cost(k) * lam(k) * (Wqs(k) + ms(k));
end
fprintf('%.10g\n', costswap);

% Hand case: 2 classes, M/M/1 each.
hlam = [0.3 0.2];
hms = [1 2];
hrho = [hlam(1) * hms(1) hlam(2) * hms(2)];
hW0 = 0.5 * (hlam(1) * 2 * hms(1) * hms(1) + hlam(2) * 2 * hms(2) * hms(2));
hWq1 = hW0 / (1 - hrho(1));
hWq2 = hW0 / ((1 - hrho(1)) * (1 - hrho(1) - hrho(2)));
for k = 1:2
    fprintf('%.10g\n', hlam(k));
end
for k = 1:2
    fprintf('%.10g\n', hms(k));
end
for k = 1:2
    fprintf('%.10g\n', hrho(k));
end
fprintf('%.10g\n', hW0);
fprintf('%.10g\n', hWq1);
fprintf('%.10g\n', hWq2);
fprintf('%.10g\n', hWq1 + hms(1));
fprintf('%.10g\n', hWq2 + hms(2));
