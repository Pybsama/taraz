% Discrete-time Markov chain analysis of one machine:
% steady state, mean first passage times, an absorbing
% variant with its fundamental matrix, steady-state cost
% rates, and a preventive-maintenance policy comparison.
%
% Model. The machine is inspected once a day and graded
% 1 (as new), 2 (minor wear), 3 (moderate wear),
% 4 (severe wear), 5 (down, under repair). One step is
% one day. Two maintenance policies give two transition
% matrices on the same five states.
%
% Policy A, reactive: the machine only degrades until
% it fails; from state 5 repair finishes with
% probability 0.60 per day and returns it to state 1.
% Policy B, preventive: minor service can pull state 2
% back to 1, an inspection overhaul sends state 3 to 1
% with probability 0.10 per day and state 4 to 1 with
% probability 0.55 per day; repair from state 5 is the
% same as in A, so the comparison isolates prevention.
% Both chains are ergodic (every state reaches every
% other, state 1 has a self loop), so each has a unique
% steady-state distribution pi with pi = pi*P.
%
% Costs per day spent in each state (lost production,
% scrap, energy): c = [0 25 70 180 900]. Policy B pays
% for prevention on top: an overhaul costs 400, taken
% with probability 0.10 in state 3 and 0.55 in state 4,
% so its expected daily cost vector is
% cB = c + [0 0 40 220 0]. The long-run cost rate of a
% policy is pi*c; availability is 1 - pi(5).
%
% Steady state is solved as a linear system, not by
% iteration: pi*(P - I) = 0 with the last equation
% replaced by sum(pi) = 1. The residual norm(pi*P - pi)
% is printed as its own check. Eigenvalue magnitudes
% are printed sorted descending; the second largest
% governs how fast P^n forgets the starting state,
% which the printed rows of P^10 and P^30 (started in
% state 1) and their total-variation distance to pi
% show directly.
%
% Mean first passage times for policy A use the
% fundamental matrix of the ergodic chain,
%   Z = (I - P + ones(n,1)*pi)^-1,
%   m(i,j) = (Z(j,j) - Z(i,j)) / pi(j),  i ~= j,
% and the diagonal is the mean recurrence time
% m(j,j) = 1/pi(j). The witness recomputes every
% off-diagonal entry from the first-step equations
% instead, a different formulation of the same numbers.
%
% Absorbing variant. Take the same degradation but no
% repair and no prevention, and add a second absorbing
% state 6 (scrapped on economic grounds): states 1..4
% are transient with submatrix Q, absorption into
% 5 (failed) or 6 (scrapped) has matrix R. The
% fundamental matrix N = (I - Q)^-1 counts expected
% visits: N(i,j) is the expected number of days spent
% in transient state j starting from i. From N come
% the expected days to absorption t = N*ones, its
% standard deviation through
%   Var(T) = (2N - I)*t - t.^2   (elementwise),
% and the absorption probabilities B = N*R. The
% witness solves the first-step equations for t, B and
% the second moment directly and also sums the series
% I + Q + Q^2 + ... for N.
%
% Sensitivity. (a) Repair speed under policy A: the
% probability of staying down, P(5,5), in
% [0.2 0.4 0.6]; printed are pi(5) and the cost rate.
% (b) Overhaul intensity under policy B: the state-4
% overhaul probability q in [0.3 0.55 0.8], with the
% state-4 row [q 0 0 0.85-q 0.15] and expected
% prevention cost 180 + 400*q; printed are pi(5) and
% the cost rate. More prevention keeps buying
% availability at a falling rate; whether it still pays
% is read off the cost column, not assumed.
%
% Instance (stated assumptions of the exercise, not
% measurements of a real machine). All probabilities
% and costs above are the exercise data.
%
% Printed values, in order: n; P_A row by row; P_B row
% by row; c; cB; min and max row sum of P_A; min and
% max row sum of P_B; smallest entry of P_A; smallest
% entry of P_B; pi_A; pi_B; residual norm(pi_A*P_A -
% pi_A); residual for B; sum(pi_A); sum(pi_B); cost
% rate A; cost rate B; saving B against A; saving in
% percent of A; availability A; availability B;
% eigenvalue magnitudes of P_A descending; of P_B
% descending; row 1 of P_A^10; row 1 of P_A^30;
% total-variation distance of those rows to pi_A (two
% values); mean first passage matrix of A row by row
% (diagonal = recurrence); recurrence times 1./pi_A;
% 1./pi_B; Q row by row; R row by row; N row by row;
% expected days to absorption t; its standard
% deviation; absorption probabilities B row by row;
% residual norm(N*(I-Q) - I); row sums of B; then per
% repair-stay value: the value, pi(5), cost rate; then
% per overhaul probability q: q, pi(5), cost rate.
% One number per line, %.10g.

PA = [0.80 0.15 0.04 0.01 0.00;
      0.00 0.75 0.18 0.05 0.02;
      0.00 0.00 0.70 0.22 0.08;
      0.00 0.00 0.00 0.65 0.35;
      0.60 0.00 0.00 0.00 0.40];
PB = [0.80 0.15 0.04 0.01 0.00;
      0.05 0.72 0.16 0.05 0.02;
      0.10 0.00 0.63 0.20 0.07;
      0.55 0.00 0.00 0.30 0.15;
      0.60 0.00 0.00 0.00 0.40];
c = [0 25 70 180 900];
cB = [0 25 110 400 900];
n = 5;

piA = steady(PA);
piB = steady(PB);
costA = piA * c';
costB = piB * cB';

eigA = sort(abs(eig(PA)), 'descend');
eigB = sort(abs(eig(PB)), 'descend');
P10 = PA ^ 10;
P30 = PA ^ 30;
tv10 = 0.5 * sum(abs(P10(1, :) - piA));
tv30 = 0.5 * sum(abs(P30(1, :) - piA));

% Mean first passage times, policy A, via Z.
Z = inv(eye(n) - PA + ones(n, 1) * piA);
M = zeros(n, n);
for i = 1:n
    for j = 1:n
        if i == j
            M(i, j) = 1 / piA(j);
        else
            M(i, j) = (Z(j, j) - Z(i, j)) / piA(j);
        end
    end
end

% Absorbing variant: states 1..4 transient, 5 failed,
% 6 scrapped.
Q = [0.80 0.15 0.04 0.01;
     0.00 0.75 0.18 0.05;
     0.00 0.00 0.68 0.22;
     0.00 0.00 0.00 0.58];
R = [0.00 0.00;
     0.02 0.00;
     0.08 0.02;
     0.34 0.08];
N = inv(eye(4) - Q);
t_abs = N * ones(4, 1);
var_abs = (2 * N - eye(4)) * t_abs - t_abs .^ 2;
sd_abs = sqrt(var_abs);
B = N * R;

fprintf('%.10g\n', n);
print_matrix(PA);
print_matrix(PB);
print_row(c);
print_row(cB);
fprintf('%.10g\n', min(sum(PA, 2)));
fprintf('%.10g\n', max(sum(PA, 2)));
fprintf('%.10g\n', min(sum(PB, 2)));
fprintf('%.10g\n', max(sum(PB, 2)));
fprintf('%.10g\n', min(min(PA)));
fprintf('%.10g\n', min(min(PB)));
print_row(piA);
print_row(piB);
fprintf('%.10g\n', norm(piA * PA - piA));
fprintf('%.10g\n', norm(piB * PB - piB));
fprintf('%.10g\n', sum(piA));
fprintf('%.10g\n', sum(piB));
fprintf('%.10g\n', costA);
fprintf('%.10g\n', costB);
fprintf('%.10g\n', costA - costB);
fprintf('%.10g\n', 100 * (costA - costB) / costA);
fprintf('%.10g\n', 1 - piA(5));
fprintf('%.10g\n', 1 - piB(5));
print_row(eigA');
print_row(eigB');
print_row(P10(1, :));
print_row(P30(1, :));
fprintf('%.10g\n', tv10);
fprintf('%.10g\n', tv30);
print_matrix(M);
print_row(1 ./ piA);
print_row(1 ./ piB);
print_matrix(Q);
print_matrix(R);
print_matrix(N);
print_row(t_abs');
print_row(sd_abs');
print_matrix(B);
fprintf('%.10g\n', norm(N * (eye(4) - Q) - eye(4)));
print_row(sum(B, 2)');

stays = [0.2 0.4 0.6];
for s = 1:length(stays)
    P_s = PA;
    P_s(5, :) = [1 - stays(s) 0 0 0 stays(s)];
    pi_s = steady(P_s);
    fprintf('%.10g\n', stays(s));
    fprintf('%.10g\n', pi_s(5));
    fprintf('%.10g\n', pi_s * c');
end

qs = [0.3 0.55 0.8];
for s = 1:length(qs)
    q = qs(s);
    P_s = PB;
    P_s(4, :) = [q 0 0 0.85 - q 0.15];
    c_s = cB;
    c_s(4) = 180 + 400 * q;
    pi_s = steady(P_s);
    fprintf('%.10g\n', q);
    fprintf('%.10g\n', pi_s(5));
    fprintf('%.10g\n', pi_s * c_s');
end

function pi_ = steady(P)
    % Steady state from pi*(P - I) = 0, sum(pi) = 1:
    % transpose, replace the last equation by the sum.
    n = size(P, 1);
    A = P' - eye(n);
    A(n, :) = ones(1, n);
    b = zeros(n, 1);
    b(n) = 1;
    pi_ = (A \ b)';
end

function print_row(v)
    for k = 1:length(v)
        fprintf('%.10g\n', v(k));
    end
end

function print_matrix(A)
    for i = 1:size(A, 1)
        for j = 1:size(A, 2)
            fprintf('%.10g\n', A(i, j));
        end
    end
end
