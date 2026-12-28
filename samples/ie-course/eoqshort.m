% EOQ with planned shortages (backorders), and its
% finite-production-rate (EPQ) extension.
%
% Instance (designed exercise data, stated assumptions,
% not measurements of a real warehouse). A spare part
% sells at a constant deterministic rate D = 18000
% units/year. Each replenishment order costs a fixed
% K = 120, holding one unit for a year costs h = 3.6,
% and one unit backordered for a year costs p = 14.4
% (expediting, penalty and goodwill, all rolled into a
% per-unit-per-year rate). Shortages are planned: every
% customer waits (full backordering, no lost sales), so
% the inventory level is allowed to go negative down to
% -S, the maximum backorder, before a lot of Q arrives
% and lifts it to Imax = Q - S. Lead time L = 10 days.
% The same part can instead be made in-house at finite
% rate P = 60000 units/year (EPQ section below).
%
% Annual cost of a policy (Q, S), from the triangular
% inventory trajectory over a cycle of length Q/D:
%   C(Q,S) = K*D/Q                     ordering
%          + h*Imax^2/(2*Q)            holding
%          + p*S^2/(2*Q)               shortage
% (average on-hand inventory Imax^2/(2Q), average
% backorder S^2/(2Q)). Closed-form optimum:
%   Q*    = sqrt(2*K*D/h * (h+p)/p)
%   S*    = Q* * h/(h+p)
%   Imax* = Q* * p/(h+p)
% so the fill rate (fraction of demand met from stock,
% = Imax/Q, also the fraction of the cycle in stock)
% is p/(h+p), and at the optimum the ordering cost
% equals holding plus shortage cost. As p -> infinity
% this collapses to the plain EOQ sqrt(2*K*D/h) with
% cost sqrt(2*K*D*h); the no-shortage policy is priced
% beside the planned-shortage one so the saving from
% tolerating backorders is a number, not a claim.
%
% Reorder point: the lot must arrive exactly when the
% backorder peaks at S, so the order is placed L days
% earlier, when the (net) inventory level is
%   r = d*L - S,   d = D/365 units/day.
% L = 10 days is shorter than the cycle, so no order
% is outstanding at that moment and inventory position
% equals net inventory.
%
% Cost curve: for Q a multiple of Q*, S is re-optimised
% for that Q (S = Q*h/(h+p)), giving the flatness of
% the cost around the optimum.
%
% Sensitivity: shortage rate p over two orders of
% magnitude, holding rate h halved/doubled, demand D
% halved/doubled; each row the full optimum.
%
% Two constrained policies, each closed form:
%   (1) backorder cap S <= S_cap = 150 (warehouse
%       service promise): S sits at the cap and
%       Q = sqrt((2*K*D + (h+p)*S_cap^2)/h);
%   (2) fill rate at least 0.90: S = 0.10*Q and
%       Q = sqrt(2*K*D/(h*0.9^2 + p*0.1^2)).
% Each is priced against the unconstrained optimum.
%
% EPQ with shortages: production at rate P > D, so
% during the production run Q/P the level climbs at
% P - D from -S to Imax = Q*(1 - D/P) - S, then falls
% at rate D back to -S. With rho = D/P:
%   Q*    = sqrt(2*K*D/h * (h+p)/p / (1 - rho))
%   S*    = Q*(1 - rho) * h/(h+p)
%   Imax* = Q*(1 - rho) * p/(h+p)
%   C     = K*D/Q + h*Imax^2/(2*Q*(1-rho))
%                 + p*S^2/(2*Q*(1-rho)).
% The no-shortage EPQ (Q = sqrt(2*K*D/(h*(1-rho))),
% cost sqrt(2*K*D*h*(1-rho))) is priced beside it.
%
% Finally the practical integer policy Q, S rounded to
% whole units, priced against the exact optimum.
%
% Printed values, in order: D; K; h; p; L; P; S_cap;
% fill_target; base optimum Q, S, Imax, cycle days,
% in-stock days, shortage days, orders/year, fill
% rate, average inventory, average backorder, average
% net inventory, ordering cost, holding cost, shortage
% cost, total cost; no-shortage EOQ Q, cycle days,
% orders/year, ordering (= holding) cost, total cost,
% saving of planned shortages (absolute, percent);
% daily demand d, lead-time demand, reorder point r,
% r in days of demand; cost-curve rows for multipliers
% 0.5 0.7 0.85 1 1.15 1.3 1.6 2, per row: multiplier,
% Q, re-optimised S, total cost, cost ratio to optimum;
% p-sensitivity rows p = 1.8 3.6 7.2 14.4 28.8 57.6
% 144, per row: p, Q, S, Imax, fill rate, total cost;
% h-sensitivity rows h = 1.8 3.6 7.2, per row: h, Q, S,
% total cost, fill rate; D-sensitivity rows D = 9000
% 18000 36000, per row: D, Q, S, total cost; capped
% policy Q, S, Imax, total cost, penalty absolute,
% penalty percent, fill rate; fill-rate policy likewise;
% EPQ rho, Q, S, Imax, cycle days, production-run days,
% runs/year, average inventory, average backorder,
% ordering cost, holding cost, shortage cost, total
% cost; no-shortage EPQ Q, total cost, saving absolute,
% saving percent; integer policy Q, S, total cost,
% penalty absolute.
% One number per line, %.10g.

D = 18000;
K = 120;
h = 3.6;
p = 14.4;
L = 10;
P = 60000;
S_cap = 150;
fill_target = 0.90;

fprintf('%.10g\n', D);
fprintf('%.10g\n', K);
fprintf('%.10g\n', h);
fprintf('%.10g\n', p);
fprintf('%.10g\n', L);
fprintf('%.10g\n', P);
fprintf('%.10g\n', S_cap);
fprintf('%.10g\n', fill_target);

% Base optimum with planned shortages.
[Q, S, Imax, total] = opt_short(D, K, h, p);
avg_inv = Imax^2 / (2 * Q);
avg_back = S^2 / (2 * Q);
fprintf('%.10g\n', Q);
fprintf('%.10g\n', S);
fprintf('%.10g\n', Imax);
fprintf('%.10g\n', Q / D * 365);
fprintf('%.10g\n', Imax / D * 365);
fprintf('%.10g\n', S / D * 365);
fprintf('%.10g\n', D / Q);
fprintf('%.10g\n', Imax / Q);
fprintf('%.10g\n', avg_inv);
fprintf('%.10g\n', avg_back);
fprintf('%.10g\n', avg_inv - avg_back);
fprintf('%.10g\n', K * D / Q);
fprintf('%.10g\n', h * avg_inv);
fprintf('%.10g\n', p * avg_back);
fprintf('%.10g\n', total);

% No-shortage EOQ beside it.
Q0 = sqrt(2 * K * D / h);
total0 = sqrt(2 * K * D * h);
fprintf('%.10g\n', Q0);
fprintf('%.10g\n', Q0 / D * 365);
fprintf('%.10g\n', D / Q0);
fprintf('%.10g\n', K * D / Q0);
fprintf('%.10g\n', total0);
fprintf('%.10g\n', total0 - total);
fprintf('%.10g\n', 100 * (total0 - total) / total0);

% Reorder point for lead time L days.
d = D / 365;
r = d * L - S;
fprintf('%.10g\n', d);
fprintf('%.10g\n', d * L);
fprintf('%.10g\n', r);
fprintf('%.10g\n', r / d);

% Cost curve, S re-optimised at each Q.
mult = [0.5 0.7 0.85 1 1.15 1.3 1.6 2];
for i = 1:8
    Qm = mult(i) * Q;
    Sm = Qm * h / (h + p);
    cm = cost_short(Qm, Sm, D, K, h, p);
    fprintf('%.10g\n', mult(i));
    fprintf('%.10g\n', Qm);
    fprintf('%.10g\n', Sm);
    fprintf('%.10g\n', cm);
    fprintf('%.10g\n', cm / total);
end

% Sensitivity to the shortage rate p.
p_grid = [1.8 3.6 7.2 14.4 28.8 57.6 144];
for i = 1:7
    [Qp, Sp, Ip, cp] = opt_short(D, K, h, p_grid(i));
    fprintf('%.10g\n', p_grid(i));
    fprintf('%.10g\n', Qp);
    fprintf('%.10g\n', Sp);
    fprintf('%.10g\n', Ip);
    fprintf('%.10g\n', Ip / Qp);
    fprintf('%.10g\n', cp);
end

% Sensitivity to the holding rate h.
h_grid = [1.8 3.6 7.2];
for i = 1:3
    [Qh, Sh, Ih, ch] = opt_short(D, K, h_grid(i), p);
    fprintf('%.10g\n', h_grid(i));
    fprintf('%.10g\n', Qh);
    fprintf('%.10g\n', Sh);
    fprintf('%.10g\n', ch);
    fprintf('%.10g\n', Ih / Qh);
end

% Sensitivity to demand D.
D_grid = [9000 18000 36000];
for i = 1:3
    [Qd, Sd, Id, cd] = opt_short(D_grid(i), K, h, p);
    fprintf('%.10g\n', D_grid(i));
    fprintf('%.10g\n', Qd);
    fprintf('%.10g\n', Sd);
    fprintf('%.10g\n', cd);
end

% Constrained (1): backorder cap S <= S_cap.
Qc = sqrt((2 * K * D + (h + p) * S_cap^2) / h);
cc = cost_short(Qc, S_cap, D, K, h, p);
fprintf('%.10g\n', Qc);
fprintf('%.10g\n', S_cap);
fprintf('%.10g\n', Qc - S_cap);
fprintf('%.10g\n', cc);
fprintf('%.10g\n', cc - total);
fprintf('%.10g\n', 100 * (cc - total) / total);
fprintf('%.10g\n', (Qc - S_cap) / Qc);

% Constrained (2): fill rate at least fill_target.
f = fill_target;
Qf = sqrt(2 * K * D / (h * f^2 + p * (1 - f)^2));
Sf = (1 - f) * Qf;
cf = cost_short(Qf, Sf, D, K, h, p);
fprintf('%.10g\n', Qf);
fprintf('%.10g\n', Sf);
fprintf('%.10g\n', Qf - Sf);
fprintf('%.10g\n', cf);
fprintf('%.10g\n', cf - total);
fprintf('%.10g\n', 100 * (cf - total) / total);
fprintf('%.10g\n', (Qf - Sf) / Qf);

% EPQ with planned shortages, production rate P.
rho = D / P;
Qe = sqrt(2 * K * D / h * (h + p) / p / (1 - rho));
Se = Qe * (1 - rho) * h / (h + p);
Ie = Qe * (1 - rho) * p / (h + p);
avg_inv_e = Ie^2 / (2 * Qe * (1 - rho));
avg_back_e = Se^2 / (2 * Qe * (1 - rho));
ord_e = K * D / Qe;
hold_e = h * avg_inv_e;
short_e = p * avg_back_e;
total_e = ord_e + hold_e + short_e;
fprintf('%.10g\n', rho);
fprintf('%.10g\n', Qe);
fprintf('%.10g\n', Se);
fprintf('%.10g\n', Ie);
fprintf('%.10g\n', Qe / D * 365);
fprintf('%.10g\n', Qe / P * 365);
fprintf('%.10g\n', D / Qe);
fprintf('%.10g\n', avg_inv_e);
fprintf('%.10g\n', avg_back_e);
fprintf('%.10g\n', ord_e);
fprintf('%.10g\n', hold_e);
fprintf('%.10g\n', short_e);
fprintf('%.10g\n', total_e);

% No-shortage EPQ beside it.
Qe0 = sqrt(2 * K * D / (h * (1 - rho)));
total_e0 = sqrt(2 * K * D * h * (1 - rho));
fprintf('%.10g\n', Qe0);
fprintf('%.10g\n', total_e0);
fprintf('%.10g\n', total_e0 - total_e);
fprintf('%.10g\n', 100 * (total_e0 - total_e) / total_e0);

% Practical integer policy.
Qr = round(Q);
Sr = round(S);
cr = cost_short(Qr, Sr, D, K, h, p);
fprintf('%.10g\n', Qr);
fprintf('%.10g\n', Sr);
fprintf('%.10g\n', cr);
fprintf('%.10g\n', cr - total);

% Annual cost of policy (Q, S) from the triangular
% trajectory: ordering + holding + shortage.
function c = cost_short(Q, S, D, K, h, p)
    Imax = Q - S;
    c = K * D / Q + h * Imax^2 / (2 * Q) ...
        + p * S^2 / (2 * Q);
end

% Closed-form optimum of cost_short.
function [Q, S, Imax, c] = opt_short(D, K, h, p)
    Q = sqrt(2 * K * D / h * (h + p) / p);
    S = Q * h / (h + p);
    Imax = Q - S;
    c = cost_short(Q, S, D, K, h, p);
end
