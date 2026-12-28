% Open Jackson queueing network with multi-server
% stations: a four-station job shop (1 machining,
% 2 drilling, 3 inspection/rework, 4 packing) with
% Poisson external arrivals, exponential service,
% c(i) parallel servers at station i, and probabilistic
% routing with feedback.  Where does work pile up, how
% long does a job spend in the shop, is it worth adding
% servers at the bottleneck, and how much demand growth
% can the shop absorb before some station saturates?
%
% External jobs arrive at station i at rate gamma(i)
% per hour.  After service at station i a job moves to
% station j with probability P(i,j) and leaves with
% probability 1 - sum_j P(i,j).  Each of the c(i)
% servers at station i serves at rate mu(i) per hour.
% The routing has genuine feedback: inspection (3)
% sends 25% of jobs back to drilling (2) for rework
% and packing (4) sends 15% back to inspection (3),
% so the effective arrival rates lambda are NOT the
% external rates -- they solve the traffic equations
%   lambda = gamma + P' * lambda,
% i.e. lambda = (I - P') \ gamma.  Jackson's theorem
% then says each station behaves in steady state like
% an independent M/M/c queue with arrival rate
% lambda(i): offered load a(i) = lambda(i)/mu(i),
% utilisation rho(i) = a(i)/c(i) (stability needs
% rho(i) < 1 everywhere), Erlang-C probability of
% waiting Pw(i), mean queue Lq(i) = Pw(i)*rho(i)/
% (1-rho(i)), mean number L(i) = Lq(i) + a(i), and by
% Little's law W(i) = L(i)/lambda(i), Wq(i) =
% Lq(i)/lambda(i).  With Gamma = sum(gamma) the
% external rate, the visit ratio v(i) = lambda(i)/Gamma
% is the mean number of visits a job makes to station
% i, and Little's law on the whole shop gives the mean
% time in system Wsys = sum(L)/Gamma.
%
% Decision part.  Work in process costs h per job per
% hour and one extra server at the bottleneck costs
% cs per hour (amortised).  Adding k = 0..3 servers at
% the bottleneck (highest rho) is enumerated exactly:
% relevant cost rate h*Ltot(k) + cs*k, optimum by
% enumeration, with the waiting-cost saving and the
% added server cost at the optimum printed separately.
% For contrast, one extra server at each station in
% turn is also priced (net benefit h*(Ltot-Ltot_i)-cs),
% so "add at the bottleneck" is checked against every
% other placement, not assumed.
%
% Stability boundary.  Scaling all external arrivals
% by s scales lambda by s (traffic equations are
% linear), so station i saturates at s_i =
% c(i)*mu(i)/lambda(i) = 1/rho(i).  The first station
% to saturate sets s* = min_i s_i; at s* its rho is
% exactly 1 and beyond s* no steady state exists.
%
% Printed values, in order (146 numbers):
%   gamma(1..4); mu(1..4); c(1..4); P row by row (16);
%   exit probabilities; h; cs;
%   Gamma; lambda(1..4); visit ratios(1..4);
%   exit flows lambda(i)*exitProb(i); total exit flow;
%   per station i: rho, Pw, Lq, L, Wq, W  (24);
%   Ltot; Lqtot; Wsys; Wqsys; bottleneck index;
%   bottleneck rho; utilisation ranking, station
%   indices highest rho first (4); ranked rho (4);
%   what-if, for k = 0..3 extra bottleneck servers:
%     k; servers there; rho there; Ltot; Wsys;
%     holding cost h*Ltot; added server cost cs*k;
%     relevant total h*Ltot + cs*k   (8 per k, 32);
%   optimal k; relevant total at optimum; saving
%   against k = 0; waiting-cost saving at optimum;
%   added server cost at optimum;
%   one extra server at station i = 1..4: Ltot_i;
%   net benefit h*(Ltot-Ltot_i) - cs   (2 per i, 8);
%   saturation scales s_i (4); s*; saturating station;
%   lambda at s* (4); rho at s* (4); Gamma*s*.
gamma = [6; 0; 1; 0];          % external arrivals /hour
mu = [9; 4; 4; 6.5];           % service rate per server
c = [1; 2; 2; 1];              % servers per station
P = [0 0.7 0.2 0; 0 0 0.6 0.3; 0 0.25 0 0.55; ...
     0 0 0.15 0];
h = 30;                        % WIP holding cost /job/hour
cs = 45;                       % extra server cost /hour
n = 4;
exitProb = ones(n, 1) - P * ones(n, 1);
Gamma = sum(gamma);

for i = 1:n
    fprintf('%.10g\n', gamma(i));
end
for i = 1:n
    fprintf('%.10g\n', mu(i));
end
for i = 1:n
    fprintf('%.10g\n', c(i));
end
for i = 1:n
    for j = 1:n
        fprintf('%.10g\n', P(i, j));
    end
end
for i = 1:n
    fprintf('%.10g\n', exitProb(i));
end
fprintf('%.10g\n', h);
fprintf('%.10g\n', cs);

% Traffic equations and flow conservation.
lambda = (eye(n) - P') \ gamma;
visit = lambda / Gamma;
exitFlow = lambda .* exitProb;
fprintf('%.10g\n', Gamma);
for i = 1:n
    fprintf('%.10g\n', lambda(i));
end
for i = 1:n
    fprintf('%.10g\n', visit(i));
end
for i = 1:n
    fprintf('%.10g\n', exitFlow(i));
end
fprintf('%.10g\n', sum(exitFlow));

% Per-station M/M/c measures (Jackson product form).
[rho, Pw, Lq, L, Wq, W] = mmc(lambda, mu, c);
for i = 1:n
    fprintf('%.10g\n', rho(i));
    fprintf('%.10g\n', Pw(i));
    fprintf('%.10g\n', Lq(i));
    fprintf('%.10g\n', L(i));
    fprintf('%.10g\n', Wq(i));
    fprintf('%.10g\n', W(i));
end

Ltot = sum(L);
Lqtot = sum(Lq);
Wsys = Ltot / Gamma;
Wqsys = Lqtot / Gamma;
[rhoMax, bottleneck] = max(rho);
fprintf('%.10g\n', Ltot);
fprintf('%.10g\n', Lqtot);
fprintf('%.10g\n', Wsys);
fprintf('%.10g\n', Wqsys);
fprintf('%.10g\n', bottleneck);
fprintf('%.10g\n', rhoMax);
% Utilisation ranking by repeated max selection.
% (Taraz gap worked around: [s, idx] = sort(rho,
% 'descend') errors with "not enough outputs".)
rankIdx = zeros(n, 1);
rankRho = zeros(n, 1);
rest = rho;
for r = 1:n
    [rankRho(r), rankIdx(r)] = max(rest);
    rest(rankIdx(r)) = -1;
end
for r = 1:n
    fprintf('%.10g\n', rankIdx(r));
end
for r = 1:n
    fprintf('%.10g\n', rankRho(r));
end

% What-if: k = 0..3 extra servers at the bottleneck,
% optimum by enumeration of the relevant cost rate.
totK = zeros(4, 1);
LtotK = zeros(4, 1);
for k = 0:3
    ck = c;
    ck(bottleneck) = c(bottleneck) + k;
    [rhoK, ~, ~, LK, ~, ~] = mmc(lambda, mu, ck);
    LtotK(k + 1) = sum(LK);
    totK(k + 1) = h * LtotK(k + 1) + cs * k;
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', ck(bottleneck));
    fprintf('%.10g\n', rhoK(bottleneck));
    fprintf('%.10g\n', LtotK(k + 1));
    fprintf('%.10g\n', LtotK(k + 1) / Gamma);
    fprintf('%.10g\n', h * LtotK(k + 1));
    fprintf('%.10g\n', cs * k);
    fprintf('%.10g\n', totK(k + 1));
end
[totOpt, kOptIdx] = min(totK);
kOpt = kOptIdx - 1;
fprintf('%.10g\n', kOpt);
fprintf('%.10g\n', totOpt);
fprintf('%.10g\n', totK(1) - totOpt);
fprintf('%.10g\n', h * (LtotK(1) - LtotK(kOptIdx)));
fprintf('%.10g\n', cs * kOpt);

% Contrast: one extra server at each station in turn.
for i = 1:n
    ci = c;
    ci(i) = c(i) + 1;
    [~, ~, ~, Li, ~, ~] = mmc(lambda, mu, ci);
    fprintf('%.10g\n', sum(Li));
    fprintf('%.10g\n', h * (Ltot - sum(Li)) - cs);
end

% Stability boundary under uniform demand scaling.
sSat = c .* mu ./ lambda;
[sStar, satStation] = min(sSat);
for i = 1:n
    fprintf('%.10g\n', sSat(i));
end
fprintf('%.10g\n', sStar);
fprintf('%.10g\n', satStation);
for i = 1:n
    fprintf('%.10g\n', sStar * lambda(i));
end
for i = 1:n
    fprintf('%.10g\n', sStar * rho(i));
end
fprintf('%.10g\n', sStar * Gamma);

function [rho, Pw, Lq, L, Wq, W] = mmc(lambda, mu, c)
    % M/M/c steady state per station (Erlang C).
    % Pw = [a^c/c! * c/(c-a)] /
    %      [sum_{j=0}^{c-1} a^j/j! + a^c/c! * c/(c-a)],
    % a = lambda/mu; terms built iteratively, no
    % factorials.  Lq = Pw*rho/(1-rho), L = Lq + a.
    n = length(lambda);
    rho = zeros(n, 1); Pw = zeros(n, 1);
    Lq = zeros(n, 1); L = zeros(n, 1);
    Wq = zeros(n, 1); W = zeros(n, 1);
    for i = 1:n
        a = lambda(i) / mu(i);
        rho(i) = a / c(i);
        term = 1;              % a^j/j! for current j
        ssum = 1;              % sum up to j = 0
        for j = 1:c(i) - 1
            term = term * a / j;
            ssum = ssum + term;
        end
        term = term * a / c(i);   % now a^c/c!
        tail = term * c(i) / (c(i) - a);
        Pw(i) = tail / (ssum + tail);
        Lq(i) = Pw(i) * rho(i) / (1 - rho(i));
        L(i) = Lq(i) + a;
        Wq(i) = Lq(i) / lambda(i);
        W(i) = L(i) / lambda(i);
    end
end
