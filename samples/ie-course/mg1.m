% M/G/1 queue: Pollaczek-Khinchine mean-value analysis,
% service-variability comparison, capacity choice, and the
% value of variability reduction.
%
% Jobs arrive as a Poisson process at rate lam = 8 per hour
% to a single server. The mean service time is fixed at
% E[S] = 0.1 hour (mu = 10 per hour, rho = 0.8) in every
% comparison; only the squared coefficient of variation of
% service, Cs2 = Var(S)/E[S]^2, changes. Five cases:
%   Cs2 = 0    deterministic service        (M/D/1)
%   Cs2 = 0.5  Erlang-2 service
%   Cs2 = 1    exponential service          (M/M/1)
%   Cs2 = 2    moderately variable service
%   Cs2 = 4    highly variable service (e.g. lognormal)
% The Pollaczek-Khinchine formula gives the mean number
% waiting,
%   Lq = lam^2 * E[S^2] / (2*(1-rho)),
%      = rho^2 * (1+Cs2) / (2*(1-rho)),
% with E[S^2] = (1+Cs2)*E[S]^2, L = Lq + rho, and Little's
% law Wq = Lq/lam, W = Wq + E[S]. Mean waiting therefore
% grows linearly in (1+Cs2) at fixed utilisation, and
% blows up like 1/(1-rho) as rho approaches 1.
%
% Decisions studied:
%   (a) Required speed: the smallest mu meeting a mean-wait
%       target Wq <= 0.25 hour (15 minutes) for each Cs2.
%       Wq = lam*(1+Cs2)/(2*mu*(mu-lam)), so mu solves
%       mu*(mu-lam) = lam*(1+Cs2)/(2*0.25), a quadratic.
%   (b) Capacity choice at Cs2 = 2: server capacity costs
%       a = 12 per unit of mu per hour and each job in the
%       system costs h = 30 per hour, total a*mu + h*L(mu),
%       minimised over the grid mu = 9:0.25:20. The same
%       grid optimum is also reported for Cs2 = 0 and 4.
%   (c) Variability reduction at mu = 10: standardising
%       work cuts Cs2 from 4 to 1 at a programme cost of
%       90 per hour; compare the holding-cost saving, the
%       net benefit, the break-even programme cost, and
%       the mu that would be needed at Cs2 = 4 (grid step
%       0.01 from 10 upward) to match the L achieved by
%       standardisation at mu = 10.
%
% Printed values, in order: lam; mu; rho; E[S] in hours;
% the Wq target in hours; a; h. Then for each of the five
% Cs2 cases: Cs2; E[S^2]; Lq; L; Wq in minutes; W in
% minutes; Wq relative to the M/M/1 case. Then the rho
% sensitivity: for rho = 0.5, 0.7, 0.8, 0.9, 0.95 (mu = 10
% fixed, lam = 10*rho): rho; Wq in minutes at Cs2 = 0, 1, 4.
% Then required speed: for each Cs2 case: Cs2; required mu;
% rho at that mu; Wq in minutes at that mu (the target).
% Then capacity choice: best grid mu at Cs2 = 2; rho there;
% L there; server cost; holding cost; total cost; total
% cost at mu = 10; saving versus mu = 10 in percent; best
% grid mu and total cost at Cs2 = 0; best grid mu and total
% cost at Cs2 = 4. Finally variability reduction: L at
% Cs2 = 4, mu = 10; L at Cs2 = 1, mu = 10; the reduction in
% L; holding saving per hour; programme cost per hour; net
% benefit per hour; break-even programme cost per hour;
% the mu needed at Cs2 = 4 to match the standardised L;
% L at that mu.
lam = 8;
mu = 10;
rho = lam / mu;
es = 1 / mu;
wq_target = 0.25;
a = 12;
h = 30;
cs2_cases = [0 0.5 1 2 4];

fprintf('%.10g\n', lam);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', rho);
fprintf('%.10g\n', es);
fprintf('%.10g\n', wq_target);
fprintf('%.10g\n', a);
fprintf('%.10g\n', h);

% Five variability cases at fixed mean service.
wq_mm1 = pk_lq(lam, mu, 1) / lam;
for i = 1:length(cs2_cases)
    cs2 = cs2_cases(i);
    es2 = (1 + cs2) * es^2;
    lq = pk_lq(lam, mu, cs2);
    fprintf('%.10g\n', cs2);
    fprintf('%.10g\n', es2);
    fprintf('%.10g\n', lq);
    fprintf('%.10g\n', lq + rho);
    fprintf('%.10g\n', 60 * lq / lam);
    fprintf('%.10g\n', 60 * (lq / lam + es));
    fprintf('%.10g\n', (lq / lam) / wq_mm1);
end

% Utilisation sensitivity of mean wait (minutes).
rho_cases = [0.5 0.7 0.8 0.9 0.95];
cs2_sens = [0 1 4];
for i = 1:length(rho_cases)
    r = rho_cases(i);
    lam_r = mu * r;
    fprintf('%.10g\n', r);
    for j = 1:length(cs2_sens)
        fprintf('%.10g\n', 60 * pk_lq(lam_r, mu, cs2_sens(j)) / lam_r);
    end
end

% Required mu for the mean-wait target, per Cs2 case.
for i = 1:length(cs2_cases)
    cs2 = cs2_cases(i);
    k = lam * (1 + cs2) / (2 * wq_target);
    mu_req = (lam + sqrt(lam^2 + 4 * k)) / 2;
    fprintf('%.10g\n', cs2);
    fprintf('%.10g\n', mu_req);
    fprintf('%.10g\n', lam / mu_req);
    fprintf('%.10g\n', 60 * pk_lq(lam, mu_req, cs2) / lam);
end

% Capacity choice on the mu grid, Cs2 = 2 (then 0 and 4).
[best_mu, best_total] = capacity_grid(lam, 2, a, h);
best_rho = lam / best_mu;
best_l = pk_lq(lam, best_mu, 2) + best_rho;
fprintf('%.10g\n', best_mu);
fprintf('%.10g\n', best_rho);
fprintf('%.10g\n', best_l);
fprintf('%.10g\n', a * best_mu);
fprintf('%.10g\n', h * best_l);
fprintf('%.10g\n', best_total);
total_mu10 = a * mu + h * (pk_lq(lam, mu, 2) + rho);
fprintf('%.10g\n', total_mu10);
fprintf('%.10g\n', 100 * (total_mu10 - best_total) / total_mu10);
[best_mu0, best_total0] = capacity_grid(lam, 0, a, h);
fprintf('%.10g\n', best_mu0);
fprintf('%.10g\n', best_total0);
[best_mu4, best_total4] = capacity_grid(lam, 4, a, h);
fprintf('%.10g\n', best_mu4);
fprintf('%.10g\n', best_total4);

% Variability reduction: Cs2 4 -> 1 at mu = 10.
l_before = pk_lq(lam, mu, 4) + rho;
l_after = pk_lq(lam, mu, 1) + rho;
saving = h * (l_before - l_after);
programme = 90;
fprintf('%.10g\n', l_before);
fprintf('%.10g\n', l_after);
fprintf('%.10g\n', l_before - l_after);
fprintf('%.10g\n', saving);
fprintf('%.10g\n', programme);
fprintf('%.10g\n', saving - programme);
fprintf('%.10g\n', saving);
mu_match = mu;
while pk_lq(lam, mu_match, 4) + lam / mu_match > l_after
    mu_match = mu_match + 0.01;
end
fprintf('%.10g\n', mu_match);
fprintf('%.10g\n', pk_lq(lam, mu_match, 4) + lam / mu_match);

function lq = pk_lq(lam, mu, cs2)
    % Pollaczek-Khinchine mean number waiting.
    rho = lam / mu;
    lq = rho^2 * (1 + cs2) / (2 * (1 - rho));
end

function [best_mu, best_total] = capacity_grid(lam, cs2, a, h)
    % Minimise a*mu + h*L(mu) over mu = 9:0.25:20.
    best_mu = 9;
    best_total = Inf;
    for mu = 9:0.25:20
        total = a * mu + h * (pk_lq(lam, mu, cs2) + lam / mu);
        if total < best_total
            best_total = total;
            best_mu = mu;
        end
    end
end
