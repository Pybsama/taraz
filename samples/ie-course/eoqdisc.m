% EOQ with all-units quantity discounts, then a continuous-
% review (Q,r) policy under normal lead-time demand.
%
% Part A: all-units discount schedule.  Annual demand D,
% fixed order cost S, holding charged at rate i per year on
% the unit price actually paid.  Price c(j) applies to every
% unit when the order quantity Q reaches break b(j):
%   b = [0 1100 5000],  c = [20 19.8 19.6].
% Total annual cost at quantity Q paying price c is
%   TC(Q) = D*c + (D/Q)*S + (Q/2)*i*c.
% The exact candidate set is every unconstrained EOQ
% sqrt(2*D*S/(i*c(j))) that falls inside its own price
% bracket, plus every price breakpoint; TC is evaluated at
% each candidate with the price the schedule gives that Q,
% and the cheapest candidate wins.  (Inside a bracket TC is
% convex in Q, so no other Q can beat the candidate set.)
%
% Part B: (Q,r) with daily demand normal, mean mu_d = D/365
% and sd sig_d, deterministic lead time L days, so lead-time
% demand is normal with mu_L = mu_d*L, sig_L = sig_d*sqrt(L).
% A cycle-service-level target gives z = norminv(CSL),
% safety stock SS = z*sig_L and reorder point r = mu_L + SS.
% Expected shortage per cycle is sig_L * G(z) with the
% standard normal loss function G(z) = phi(z) - z*(1-Phi(z));
% fill rate = 1 - ESC/Q.
%
% Part C: with a shortage penalty p per unit short, the
% Hadley-Whitin first-order conditions are
%   1 - Phi(z) = Q*i*c/(p*D),
%   Q = sqrt(2*D*(S + p*ESC(z))/(i*c)),
% solved by fixed-point iteration from the Part A optimum.
% Both policies are priced with the same annual cost:
% purchase + ordering + cycle-stock holding + safety-stock
% holding + expected shortage penalty.
%
% Printed, one number per line: the three unconstrained
% EOQs; Q*, c*, TC*; TC with no discount (price c(1) at its
% EOQ) and the saving; orders per year and cycle days at Q*;
% mu_L, sig_L; z, SS, r, ESC, fill rate and expected annual
% shortage units at the 95% service target; then z, r, ESC
% and Q at the penalty optimum; annual cost of the joint
% policy and of the service-level policy; cycle service
% level and fill rate at the penalty optimum.

D = 20000; S = 150; i = 0.20;
b = [0 1100 5000];
c = [20 19.8 19.6];
nb = length(b);

% Part A: candidate set = feasible EOQs + breakpoints.
eoq = zeros(1, nb);
for j = 1:nb
  eoq(j) = sqrt(2*D*S/(i*c(j)));
end
% Taraz gap worked around here: appending to an empty []
% (cand = [cand x]) fails with a dimension mismatch, so the
% candidate list is preallocated and counted explicitly.
cand = zeros(1, 2*nb); ncand = 0;
for j = 1:nb
  hi = inf;
  if j < nb
    hi = b(j+1);
  end
  if eoq(j) >= b(j) && eoq(j) < hi
    ncand = ncand + 1; cand(ncand) = eoq(j);
  end
  if b(j) > 0
    ncand = ncand + 1; cand(ncand) = b(j);
  end
end
Qstar = 0; cstar = 0; TCstar = inf;
for k = 1:ncand
  Q = cand(k);
  price = c(1);
  for j = 1:nb
    if Q >= b(j)
      price = c(j);
    end
  end
  TC = D*price + (D/Q)*S + (Q/2)*i*price;
  if TC < TCstar
    TCstar = TC; Qstar = Q; cstar = price;
  end
end
TCnodisc = D*c(1) + (D/eoq(1))*S + (eoq(1)/2)*i*c(1);
orders = D/Qstar;
cycle_days = 365/orders;

% Part B: service-level (Q,r) at Q*.
sig_d = 12; L = 7; CSL = 0.95;
mu_L = (D/365)*L;
sig_L = sig_d*sqrt(L);
z95 = norminv(CSL);
SS95 = z95*sig_L;
r95 = mu_L + SS95;
ESC95 = sig_L*(normpdf(z95) - z95*(1 - normcdf(z95)));
fill95 = 1 - ESC95/Qstar;
short95 = orders*ESC95;

% Part C: penalty-optimal (Q,z) by fixed-point iteration.
p = 8;
Q = Qstar; z = z95;
for it = 1:200
  ESC = sig_L*(normpdf(z) - z*(1 - normcdf(z)));
  Qnew = sqrt(2*D*(S + p*ESC)/(i*cstar));
  znew = norminv(1 - Qnew*i*cstar/(p*D));
  if abs(Qnew - Q) < 1e-12 && abs(znew - z) < 1e-12
    Q = Qnew; z = znew;
    break;
  end
  Q = Qnew; z = znew;
end
Qjoint = Q; zopt = z;
ESCopt = sig_L*(normpdf(zopt) - zopt*(1 - normcdf(zopt)));
ropt = mu_L + zopt*sig_L;
TCjoint = D*cstar + (D/Qjoint)*S + (Qjoint/2)*i*cstar ...
  + zopt*sig_L*i*cstar + (D/Qjoint)*p*ESCopt;
TCserv = D*cstar + orders*S + (Qstar/2)*i*cstar ...
  + SS95*i*cstar + orders*p*ESC95;
CSLopt = normcdf(zopt);
fillopt = 1 - ESCopt/Qjoint;

fprintf('%.10g\n', eoq(1));
fprintf('%.10g\n', eoq(2));
fprintf('%.10g\n', eoq(3));
fprintf('%.10g\n', Qstar);
fprintf('%.10g\n', cstar);
fprintf('%.10g\n', TCstar);
fprintf('%.10g\n', TCnodisc);
fprintf('%.10g\n', TCnodisc - TCstar);
fprintf('%.10g\n', orders);
fprintf('%.10g\n', cycle_days);
fprintf('%.10g\n', mu_L);
fprintf('%.10g\n', sig_L);
fprintf('%.10g\n', z95);
fprintf('%.10g\n', SS95);
fprintf('%.10g\n', r95);
fprintf('%.10g\n', ESC95);
fprintf('%.10g\n', fill95);
fprintf('%.10g\n', short95);
fprintf('%.10g\n', zopt);
fprintf('%.10g\n', ropt);
fprintf('%.10g\n', ESCopt);
fprintf('%.10g\n', Qjoint);
fprintf('%.10g\n', TCjoint);
fprintf('%.10g\n', TCserv);
fprintf('%.10g\n', CSLopt);
fprintf('%.10g\n', fillopt);
