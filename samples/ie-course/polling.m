% Cyclic polling system: one server visiting
% N queues in fixed cyclic order, exhaustive
% against gated service, with switchover times,
% exact mean waiting times, the stability
% condition, a comparison against dedicated
% M/M/1 servers, sensitivity over load,
% switchover, queue count and variability, an
% asymmetric pseudo-conservation-law example,
% and design limits for a waiting-time target.
% After Fuhrmann and Cooper, "Stochastic
% decompositions in the M/G/1 queue with
% generalized vacations" (1985), for the
% decomposition of waiting into an M/G/1 part
% and a residual intervisit part, and Boxma
% and Groenendijk, "Pseudo-conservation laws
% in cyclic-service systems" (1987), for the
% exact weighted mean waiting time
% sum_i rho_i E[W_i] in asymmetric systems;
% see also Takagi, "Queueing Analysis: A
% Foundation of Performance Evaluation", vol. 1
% (1991), ch. on polling systems.  The
% symmetric closed forms below are the
% pseudo-conservation law specialised to
% identical queues (derivation in the witness
% and the Persian note).
%
% Model.  N queues, Poisson arrivals at rate
% lam per queue, i.i.d. service times with
% mean b and second moment b2, i.i.d.
% switchover times with mean s and second
% moment s2, FCFS within each queue.  The
% server cycles 1, 2, ..., N, 1, ...; under
% exhaustive service it serves a queue until
% empty, under gated service it serves only
% the customers present at the polling instant
% (the gate then closes).  Base case: N = 5,
% lam = 0.12 per minute, b = 1 minute with
% exponential service (b2 = 2), deterministic
% switchover s = 1 minute (s2 = 1).  Synthetic
% teaching values.  rho_i = lam b is the load
% of one queue, rho = N rho_i the total load.
%
% Stability and cycle.  The system is stable
% iff rho < 1: the server must serve work
% arriving at rate rho and loses the rest of
% its time to switchovers, so the mean cycle
% time (polling instant to polling instant at
% one queue) is E[C] = N s / (1 - rho), the
% mean visit time E[V] = rho_i E[C] and the
% mean intervisit time E[I] = (1 - rho_i) E[C],
% under both disciplines.
%
% Exact mean waiting, symmetric case.  With
% W the waiting time in queue (before service
% starts),
%   E[W_exh]   = [N lam b2 / 2 + (N - 1) s / 2]
%                  / (1 - rho) + s2 / (2 s),
%   E[W_gated] = [N lam b2 / 2
%                  + (N - 1 + 2 rho) s / 2]
%                  / (1 - rho) + s2 / (2 s),
% so gated exceeds exhaustive by exactly
% rho s / (1 - rho).  Checks: N = 1 exhaustive
% is the M/G/1 vacation formula
% lam b2 / (2 (1 - rho)) + s2 / (2 s); s = 0
% gives N lam b2 / (2 (1 - rho)) under both
% disciplines (work-conserving server);
% rho -> 0 gives N s / 2 under both (residual
% of an empty cycle).  Dedicated comparison:
% N separate M/M/1 servers, one per queue,
% E[W_ded] = lam b2 / (2 (1 - rho_i)); that
% system has N servers against polling's one,
% and the note states the capacity difference
% beside the waiting gap.
%
% Asymmetric case.  Individual E[W_i] has no
% elementary closed form, but the
% pseudo-conservation law gives the exact
% weighted sum.  With S = sum s_i,
% E[C] = S / (1 - rho), E[V_i] = rho_i E[C],
% and U_i^+ the mean total work in the system
% at the end of a visit to queue i under
% exhaustive service (queue i empty; queue j
% holds the work arrived since its own visit
% ended),
%   sum_i rho_i E[W_i]
%     = rho sum_i lam_i b2_i / (2 (1 - rho))
%       + sum_i s_i U_i^+ / S
%       + rho sum_i s2_i / (2 S),
% and gated service adds exactly
% S sum_i rho_i^2 / (1 - rho) to the weighted
% sum.  The example has N = 3,
% lam = [0.3 0.1 0.05], b = [1 2 1] with
% exponential service, s = [0.5 1 1.5]
% deterministic.  Mean total work follows as
% E[U] = sum_i rho_i E[W_i]
%        + sum_i lam_i b2_i / 2.
%
% Sweeps.  Load rho in
% [0.2 0.4 0.6 0.8 0.9 0.95] at s = 1;
% switchover s in [0 0.25 0.5 1 2 4]
% deterministic at rho = 0.6; queue count
% N in [1 2 4 5 8 10 20] at fixed total
% rho = 0.6 (lam = rho / (N b), s = 1);
% service CV in [0 0.5 1 1.5 2]
% (b2 = (1 + CV^2) b^2) and switchover CV in
% [0 0.5 1 2] (s2 = (1 + CV^2) s^2), each at
% the base case otherwise.
%
% Design question.  Target mean waiting
% Wtarget = 10 minutes at the base case:
% largest deterministic switchover s meeting
% the target under each discipline and largest
% queue count N at fixed rho = 0.6, s = 1
% (both by bisection / direct scan on the
% exact formulas), and largest total load rho
% at N = 5, s = 1 meeting the target.
%
% Printed values, in order (209 numbers):
% parameters N, lam, b, b2, s, s2; base
% rho_i, rho, total switchover N s, E[C],
% E[V], E[I], busy fraction, switchover
% fraction, total throughput N lam, stability
% margin 1 - rho, largest stable lam
% 1 / (N b); base E[W] exhaustive, gated,
% gated minus exhaustive, that difference as
% a percentage of exhaustive, dedicated,
% exhaustive / dedicated, gated / dedicated,
% mean queue length per queue lam E[W] for
% exhaustive, gated, dedicated, mean sojourn
% E[W] + b for exhaustive, gated, dedicated;
% load sweep rows rho, lam, E[C], E[W]
% exhaustive, gated, dedicated (6 x 6);
% switchover sweep rows s, E[C], E[W]
% exhaustive, gated (6 x 4); queue-count rows
% N, lam, E[C], E[W] exhaustive, gated,
% dedicated (7 x 6); service-CV rows CV, b2,
% E[W] exhaustive, gated (5 x 4); switchover-
% CV rows CV, s2, E[W] exhaustive, gated
% (4 x 4); asymmetric N, rho_i (3), rho, S,
% E[C], E[V_i] (3), U_i^+ (3), weighted sum
% exhaustive, gated, their difference, E[U]
% exhaustive, gated; design Wtarget, largest
% s exhaustive, gated, E[W] at those s (2),
% largest N, E[W] exhaustive at that N and at
% N + 1, largest rho exhaustive, gated, the
% corresponding lam (2); residuals and flags:
% gated above exhaustive flag, exhaustive
% above dedicated flag, E[C] (1 - rho) - N s,
% E[V] + E[I] - E[C], rho E[W] minus the
% pseudo-conservation weighted sum for the
% symmetric base case, exhaustive and gated,
% rho -> 0 limit residual, N = 1 vacation
% residual, s = 0 residual, load-sweep
% monotone flag, switchover-sweep monotone
% flag.  One number per line, %.10g.

N = 5;
lam = 0.12;
b = 1;
b2 = 2;
s = 1;
s2 = 1;
Wtarget = 10;

fprintf('%.10g\n', N);
fprintf('%.10g\n', lam);
fprintf('%.10g\n', b);
fprintf('%.10g\n', b2);
fprintf('%.10g\n', s);
fprintf('%.10g\n', s2);

rhoi = lam * b;
rho = N * rhoi;
Stot = N * s;
EC = Stot / (1 - rho);
EV = rhoi * EC;
EI = (1 - rhoi) * EC;
fprintf('%.10g\n', rhoi);
fprintf('%.10g\n', rho);
fprintf('%.10g\n', Stot);
fprintf('%.10g\n', EC);
fprintf('%.10g\n', EV);
fprintf('%.10g\n', EI);
fprintf('%.10g\n', rho);
fprintf('%.10g\n', 1 - rho);
fprintf('%.10g\n', N * lam);
fprintf('%.10g\n', 1 - rho);
fprintf('%.10g\n', 1 / (N * b));

ewExh = ewExhaustive(N, lam, rho, b2, s, s2);
ewGat = ewGated(N, lam, rho, b2, s, s2);
ewDed = ewDedicated(lam, b, b2);
fprintf('%.10g\n', ewExh);
fprintf('%.10g\n', ewGat);
fprintf('%.10g\n', ewGat - ewExh);
fprintf('%.10g\n', 100 * (ewGat - ewExh) / ewExh);
fprintf('%.10g\n', ewDed);
fprintf('%.10g\n', ewExh / ewDed);
fprintf('%.10g\n', ewGat / ewDed);
fprintf('%.10g\n', lam * ewExh);
fprintf('%.10g\n', lam * ewGat);
fprintf('%.10g\n', lam * ewDed);
fprintf('%.10g\n', ewExh + b);
fprintf('%.10g\n', ewGat + b);
fprintf('%.10g\n', ewDed + b);

% Load sweep at s = 1.
rhos = [0.2 0.4 0.6 0.8 0.9 0.95];
loadExh = zeros(1, 6);
for ri = 1:6
    r = rhos(ri);
    l = r / (N * b);
    loadExh(ri) = ewExhaustive(N, l, r, b2, s, s2);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', l);
    fprintf('%.10g\n', N * s / (1 - r));
    fprintf('%.10g\n', loadExh(ri));
    fprintf('%.10g\n', ewGated(N, l, r, b2, s, s2));
    fprintf('%.10g\n', ewDedicated(l, b, b2));
end

% Switchover sweep, deterministic, rho = 0.6.
ss = [0 0.25 0.5 1 2 4];
switchExh = zeros(1, 6);
for si = 1:6
    sv = ss(si);
    switchExh(si) = ewExhaustive(N, lam, rho, b2, ...
        sv, sv * sv);
    fprintf('%.10g\n', sv);
    fprintf('%.10g\n', N * sv / (1 - rho));
    fprintf('%.10g\n', switchExh(si));
    fprintf('%.10g\n', ewGated(N, lam, rho, b2, ...
        sv, sv * sv));
end

% Queue-count sweep at fixed total rho = 0.6.
Ns = [1 2 4 5 8 10 20];
for ni = 1:7
    nn = Ns(ni);
    l = rho / (nn * b);
    fprintf('%.10g\n', nn);
    fprintf('%.10g\n', l);
    fprintf('%.10g\n', nn * s / (1 - rho));
    fprintf('%.10g\n', ewExhaustive(nn, l, rho, b2, s, s2));
    fprintf('%.10g\n', ewGated(nn, l, rho, b2, s, s2));
    fprintf('%.10g\n', ewDedicated(l, b, b2));
end

% Service variability sweep.
cvs = [0 0.5 1 1.5 2];
for vi = 1:5
    cv = cvs(vi);
    bb2 = (1 + cv * cv) * b * b;
    fprintf('%.10g\n', cv);
    fprintf('%.10g\n', bb2);
    fprintf('%.10g\n', ewExhaustive(N, lam, rho, bb2, s, s2));
    fprintf('%.10g\n', ewGated(N, lam, rho, bb2, s, s2));
end

% Switchover variability sweep.
scvs = [0 0.5 1 2];
for vi = 1:4
    cv = scvs(vi);
    ss2 = (1 + cv * cv) * s * s;
    fprintf('%.10g\n', cv);
    fprintf('%.10g\n', ss2);
    fprintf('%.10g\n', ewExhaustive(N, lam, rho, b2, s, ss2));
    fprintf('%.10g\n', ewGated(N, lam, rho, b2, s, ss2));
end

% Asymmetric pseudo-conservation example.
lamA = [0.3 0.1 0.05];
bA = [1 2 1];
sA = [0.5 1 1.5];
rhoA = lamA .* bA;
rhoAtot = sum(rhoA);
SA = sum(sA);
ECA = SA / (1 - rhoAtot);
pclExh = pclWeighted(lamA, bA, sA, 0);
pclGat = pclWeighted(lamA, bA, sA, 1);
workTerm = sum(lamA .* (2 * bA .^ 2)) / 2;
fprintf('%.10g\n', 3);
for i = 1:3
    fprintf('%.10g\n', rhoA(i));
end
fprintf('%.10g\n', rhoAtot);
fprintf('%.10g\n', SA);
fprintf('%.10g\n', ECA);
for i = 1:3
    fprintf('%.10g\n', rhoA(i) * ECA);
end
for i = 1:3
    fprintf('%.10g\n', pclExh(1 + i));
end
fprintf('%.10g\n', pclExh(1));
fprintf('%.10g\n', pclGat(1));
fprintf('%.10g\n', pclGat(1) - pclExh(1));
fprintf('%.10g\n', pclExh(1) + workTerm);
fprintf('%.10g\n', pclGat(1) + workTerm);

% Design limits for the waiting-time target.
sMaxExh = solveSwitchover(0, N, lam, rho, b2, Wtarget);
sMaxGat = solveSwitchover(1, N, lam, rho, b2, Wtarget);
Nmax = 0;
for nn = 1:50
    l = rho / (nn * b);
    if ewExhaustive(nn, l, rho, b2, s, s2) <= Wtarget
        Nmax = nn;
    end
end
rhoMaxExh = solveRho(0, N, b, b2, s, s2, Wtarget);
rhoMaxGat = solveRho(1, N, b, b2, s, s2, Wtarget);
fprintf('%.10g\n', Wtarget);
fprintf('%.10g\n', sMaxExh);
fprintf('%.10g\n', sMaxGat);
fprintf('%.10g\n', ewExhaustive(N, lam, rho, b2, ...
    sMaxExh, sMaxExh * sMaxExh));
fprintf('%.10g\n', ewGated(N, lam, rho, b2, ...
    sMaxGat, sMaxGat * sMaxGat));
fprintf('%.10g\n', Nmax);
fprintf('%.10g\n', ewExhaustive(Nmax, rho / (Nmax * b), ...
    rho, b2, s, s2));
fprintf('%.10g\n', ewExhaustive(Nmax + 1, ...
    rho / ((Nmax + 1) * b), rho, b2, s, s2));
fprintf('%.10g\n', rhoMaxExh);
fprintf('%.10g\n', rhoMaxGat);
fprintf('%.10g\n', rhoMaxExh / (N * b));
fprintf('%.10g\n', rhoMaxGat / (N * b));

% Residuals and flags.
lamSym = zeros(1, N);
bSym = zeros(1, N);
sSym = zeros(1, N);
for i = 1:N
    lamSym(i) = lam;
    bSym(i) = b;
    sSym(i) = s;
end
pclSymExh = pclWeighted(lamSym, bSym, sSym, 0);
pclSymGat = pclWeighted(lamSym, bSym, sSym, 1);
fprintf('%.10g\n', ewGat > ewExh);
fprintf('%.10g\n', ewExh > ewDed);
fprintf('%.10g\n', EC * (1 - rho) - Stot);
fprintf('%.10g\n', EV + EI - EC);
fprintf('%.10g\n', rho * ewExh - pclSymExh(1));
fprintf('%.10g\n', rho * ewGat - pclSymGat(1));
fprintf('%.10g\n', ewExhaustive(N, 0, 0, b2, s, s2) ...
    - N * s / 2);
fprintf('%.10g\n', ewExhaustive(1, 0.6, 0.6, b2, s, s2) ...
    - (0.6 * b2 / (2 * (1 - 0.6)) + s2 / (2 * s)));
fprintf('%.10g\n', ewExhaustive(N, lam, rho, b2, 0, 0) ...
    - N * lam * b2 / (2 * (1 - rho)));
monoLoad = 1;
for ri = 2:6
    if loadExh(ri) < loadExh(ri - 1)
        monoLoad = 0;
    end
end
fprintf('%.10g\n', monoLoad);
monoSwitch = 1;
for si = 2:6
    if switchExh(si) < switchExh(si - 1)
        monoSwitch = 0;
    end
end
fprintf('%.10g\n', monoSwitch);

function w = ewExhaustive(N, lam, rho, b2, s, s2)
    resid = 0;
    if s > 0
        resid = s2 / (2 * s);
    end
    w = (N * lam * b2 / 2 + (N - 1) * s / 2) ...
        / (1 - rho) + resid;
end

function w = ewGated(N, lam, rho, b2, s, s2)
    resid = 0;
    if s > 0
        resid = s2 / (2 * s);
    end
    w = (N * lam * b2 / 2 + (N - 1 + 2 * rho) * s / 2) ...
        / (1 - rho) + resid;
end

function w = ewDedicated(lam, b, b2)
    w = lam * b2 / (2 * (1 - lam * b));
end

function r = pclWeighted(lamV, bV, sV, gatedFlag)
    % Boxma-Groenendijk pseudo-conservation
    % law.  Returns [sum_i rho_i E[W_i],
    % U_1^+ ... U_n^+] with U_i^+ the mean
    % total work at the end of an exhaustive
    % visit to queue i.  Service exponential
    % (b2_i = 2 b_i^2), switchovers
    % deterministic (s2_i = s_i^2) in the
    % examples here.  U_i^+ is built from
    % segment durations a_k = s_k + E[V_{k+1}]
    % (switchover after k plus the next visit):
    % the mean time from the end of visit j to
    % the end of visit i is the cyclic sum of
    % a_j ... a_{i-1}, read off prefix sums.
    n = length(lamV);
    rhoV = lamV .* bV;
    rho = sum(rhoV);
    S = sum(sV);
    C = S / (1 - rho);
    V = rhoV * C;
    a = zeros(1, n);
    for k = 1:n
        knext = k + 1;
        if knext > n
            knext = 1;
        end
        a(k) = sV(k) + V(knext);
    end
    P = zeros(1, n + 1);
    for k = 1:n
        P(k + 1) = P(k) + a(k);
    end
    Uplus = zeros(1, n);
    for i = 1:n
        tot = 0;
        for j = 1:n
            d = 0;
            if i > j
                d = P(i) - P(j);
            end
            if i < j
                d = C - (P(j) - P(i));
            end
            tot = tot + rhoV(j) * d;
        end
        Uplus(i) = tot;
    end
    weighted = rho * sum(lamV .* (2 * bV .^ 2)) ...
        / (2 * (1 - rho)) ...
        + sum(sV .* Uplus) / S ...
        + rho * sum(sV .^ 2) / (2 * S);
    if gatedFlag > 0
        weighted = weighted ...
            + S * sum(rhoV .^ 2) / (1 - rho);
    end
    r = zeros(1, n + 1);
    r(1) = weighted;
    for i = 1:n
        r(1 + i) = Uplus(i);
    end
end

function sMax = solveSwitchover(gatedFlag, N, lam, ...
        rho, b2, target)
    % Largest deterministic switchover meeting
    % the target, by bisection on the exact
    % formula (waiting is increasing in s).
    lo = 0;
    hi = 100;
    for it = 1:80
        mid = (lo + hi) / 2;
        if gatedFlag > 0
            w = ewGated(N, lam, rho, b2, mid, mid * mid);
        else
            w = ewExhaustive(N, lam, rho, b2, mid, ...
                mid * mid);
        end
        if w <= target
            lo = mid;
        else
            hi = mid;
        end
    end
    sMax = (lo + hi) / 2;
end

function rhoMax = solveRho(gatedFlag, N, b, b2, s, ...
        s2, target)
    % Largest total load meeting the target at
    % fixed N, s, by bisection (waiting is
    % increasing in rho; lam = rho / (N b)).
    lo = 0;
    hi = 0.999999;
    for it = 1:80
        mid = (lo + hi) / 2;
        l = mid / (N * b);
        if gatedFlag > 0
            w = ewGated(N, l, mid, b2, s, s2);
        else
            w = ewExhaustive(N, l, mid, b2, s, s2);
        end
        if w <= target
            lo = mid;
        else
            hi = mid;
        end
    end
    rhoMax = (lo + hi) / 2;
end
