% M/M/c queueing: Erlang B loss probability, Erlang C
% delay probability, service level, ASA, occupancy, and
% staffing optimisation (minimum c meeting a target,
% and the cost trade-off curve).
%
% Instance (designed exercise data, stated assumptions,
% not measurements of a real centre). A service desk in
% its busy hour: calls arrive as a Poisson process at
% lam = 300 per hour, each agent serves at mu = 15 per
% hour (mean handling time 4 minutes), so the offered
% load is a = lam/mu = 20 Erlangs. Two systems on the
% same load are compared:
%   loss system  M/M/c/c: no waiting room; a call that
%     finds all c agents busy is blocked and cleared.
%     Erlang B gives the blocking probability B(a,c).
%   delay system M/M/c: unbounded queue, stable only
%     for c > a, occupancy rho = a/c. Erlang C gives
%     the delay probability Pw = C(a,c) that an arrival
%     must wait.
%
% Erlang B is computed by the stable recursion
%   B(a,0) = 1,  B(a,k) = a*B(a,k-1)/(k + a*B(a,k-1)).
% Erlang C is computed from its defining sum, with the
% terms a^k/k! built by recurrence:
%   S = sum_{k=0}^{c-1} a^k/k!,  T = a^c/(c!*(1-rho)),
%   Pw = T/(S + T).
% The identity C(a,c) = c*B(a,c)/(c - a*(1 - B(a,c)))
% linking the two is checked numerically over the whole
% delay table (maximum absolute difference printed).
%
% Delay-system measures at each c:
%   Lq = Pw*rho/(1-rho)          mean number waiting
%   ASA = Lq/lam                  mean wait, all calls
%   E[wait | wait] = 1/(c*mu-lam) conditional mean wait
%   SL(t) = 1 - Pw*exp(-(c*mu-lam)*t)
%           fraction answered within t (service level)
%   beta = (c-a)/sqrt(a)          square-root staffing
%   Halfin-Whitt approximation Pw ~ 1/(1 + beta*Phi(beta)
%           /phi(beta)), printed beside the exact Pw.
% Loss-system measures at each c: carried load
% a*(1-B), agent utilisation a*(1-B)/c, blocked calls
% per hour lam*B.
%
% Staffing decisions, each by exhaustive scan:
%   (1) smallest c with SL(20 s) >= 0.80 (the 80/20
%       rule), with SL at that c and at c-1;
%   (2) smallest c with ASA <= 30 s, likewise;
%   (3) smallest c with Erlang B <= 0.01 (1% blocking,
%       the trunking rule), likewise;
%   (4) cheapest c for the delay system at agent cost
%       cs = 25 per agent-hour plus waiting cost
%       cw = 30 per customer-hour in queue:
%       cost = cs*c + cw*Lq, with cost at c-1 and c+1;
%   (5) cheapest c for the loss system at the same cs
%       plus cl = 10 per blocked call:
%       cost = cs*c + cl*lam*B, likewise.
% The full cost curves are the two tables themselves.
%
% The chosen staffing c = 25 (the 80/20 answer) is then
% detailed: rho, Pw, Lq, L = Lq + a, ASA, mean time in
% system W = ASA + 1/mu, conditional mean wait, SL at
% t = 0, 10, 20, 30, 60, 120 s, the 90th and 95th
% percentiles of the wait (from P(wait>t) =
% Pw*exp(-(c*mu-lam)*t), solved for t), and idle agents
% c - a on average.
%
% Sensitivity: arrival rate 240 and 360 per hour
% (a = 16 and 24) at the same mu: the 80/20 staffing
% for each, and ASA and SL(20 s) if staffing stays at
% c = 25.
%
% Printed values, in order: lam; mu; a; t0 in seconds;
% SL target; ASA target in seconds; B target; cs; cw;
% cl; loss table for c = 16..32, per row: c, B, carried
% load, utilisation, blocked per hour, loss cost;
% delay table for c = 21..32, per row: c, rho, Pw, Lq,
% ASA in seconds, SL(20 s), conditional mean wait in
% seconds, beta, Halfin-Whitt Pw, delay cost; maximum
% |C - c*B/(c-a*(1-B))| over the delay table; then for
% decisions (1)-(3): c, value at c, value at c-1; for
% decisions (4)-(5): c, cost at c, cost at c-1, cost at
% c+1; chosen c = 25 detail: rho, Pw, Lq, L, ASA in
% seconds, W in seconds, conditional mean wait in
% seconds, SL at 0/10/20/30/60/120 s (6), wait p90 in
% seconds, wait p95 in seconds, idle agents; then per
% sensitivity scenario: lam, a, 80/20 c, SL at that c,
% SL at c-1, ASA in seconds at c = 25, SL(20 s) at
% c = 25.
% One number per line, %.10g.

lam = 300;
mu = 15;
a = lam / mu;
t0_sec = 20;
sl_target = 0.80;
asa_target_sec = 30;
b_target = 0.01;
cs = 25;
cw = 30;
cl = 10;

fprintf('%.10g\n', lam);
fprintf('%.10g\n', mu);
fprintf('%.10g\n', a);
fprintf('%.10g\n', t0_sec);
fprintf('%.10g\n', sl_target);
fprintf('%.10g\n', asa_target_sec);
fprintf('%.10g\n', b_target);
fprintf('%.10g\n', cs);
fprintf('%.10g\n', cw);
fprintf('%.10g\n', cl);

% Loss table, c = 16..32 (B is defined also for c <= a).
loss_cost = zeros(17, 1);
for i = 1:17
    c = 15 + i;
    b = erlang_b(a, c);
    carried = a * (1 - b);
    util = carried / c;
    blocked_hr = lam * b;
    loss_cost(i) = cs * c + cl * blocked_hr;
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', b);
    fprintf('%.10g\n', carried);
    fprintf('%.10g\n', util);
    fprintf('%.10g\n', blocked_hr);
    fprintf('%.10g\n', loss_cost(i));
end

% Delay table, c = 21..32 (stable c > a only).
sl_tab = zeros(12, 1);
asa_tab = zeros(12, 1);
delay_cost = zeros(12, 1);
max_id_diff = 0;
for i = 1:12
    c = 20 + i;
    rho = a / c;
    pw = erlang_c(a, c);
    b = erlang_b(a, c);
    c_from_b = c * b / (c - a * (1 - b));
    if abs(pw - c_from_b) > max_id_diff
        max_id_diff = abs(pw - c_from_b);
    end
    lq = pw * rho / (1 - rho);
    asa_sec = lq / lam * 3600;
    sl = 1 - pw * exp(-(c * mu - lam) * t0_sec / 3600);
    cond_wait_sec = 3600 / (c * mu - lam);
    beta = (c - a) / sqrt(a);
    hw = 1 / (1 + beta * normcdf(beta) / normpdf(beta));
    delay_cost(i) = cs * c + cw * lq;
    sl_tab(i) = sl;
    asa_tab(i) = asa_sec;
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', rho);
    fprintf('%.10g\n', pw);
    fprintf('%.10g\n', lq);
    fprintf('%.10g\n', asa_sec);
    fprintf('%.10g\n', sl);
    fprintf('%.10g\n', cond_wait_sec);
    fprintf('%.10g\n', beta);
    fprintf('%.10g\n', hw);
    fprintf('%.10g\n', delay_cost(i));
end
fprintf('%.10g\n', max_id_diff);

% Decision (1): smallest c with SL(20 s) >= 0.80.
c_sl = 0;
for i = 1:12
    if c_sl == 0 && sl_tab(i) >= sl_target
        c_sl = 20 + i;
    end
end
fprintf('%.10g\n', c_sl);
fprintf('%.10g\n', sl_tab(c_sl - 20));
fprintf('%.10g\n', sl_tab(c_sl - 21));

% Decision (2): smallest c with ASA <= 30 s.
c_asa = 0;
for i = 1:12
    if c_asa == 0 && asa_tab(i) <= asa_target_sec
        c_asa = 20 + i;
    end
end
fprintf('%.10g\n', c_asa);
fprintf('%.10g\n', asa_tab(c_asa - 20));
fprintf('%.10g\n', asa_tab(c_asa - 21));

% Decision (3): smallest c with Erlang B <= 0.01.
c_b = 0;
for c = 16:40
    if c_b == 0 && erlang_b(a, c) <= b_target
        c_b = c;
    end
end
fprintf('%.10g\n', c_b);
fprintf('%.10g\n', erlang_b(a, c_b));
fprintf('%.10g\n', erlang_b(a, c_b - 1));

% Decision (4): cheapest delay staffing, cs*c + cw*Lq.
i_best = 1;
for i = 2:12
    if delay_cost(i) < delay_cost(i_best)
        i_best = i;
    end
end
fprintf('%.10g\n', 20 + i_best);
fprintf('%.10g\n', delay_cost(i_best));
fprintf('%.10g\n', delay_cost(i_best - 1));
fprintf('%.10g\n', delay_cost(i_best + 1));

% Decision (5): cheapest loss staffing, cs*c + cl*lam*B.
i_best_loss = 1;
for i = 2:17
    if loss_cost(i) < loss_cost(i_best_loss)
        i_best_loss = i;
    end
end
fprintf('%.10g\n', 15 + i_best_loss);
fprintf('%.10g\n', loss_cost(i_best_loss));
fprintf('%.10g\n', loss_cost(i_best_loss - 1));
fprintf('%.10g\n', loss_cost(i_best_loss + 1));

% Chosen staffing c = 25 in detail.
c = 25;
rho = a / c;
pw = erlang_c(a, c);
lq = pw * rho / (1 - rho);
asa_sec = lq / lam * 3600;
fprintf('%.10g\n', rho);
fprintf('%.10g\n', pw);
fprintf('%.10g\n', lq);
fprintf('%.10g\n', lq + a);
fprintf('%.10g\n', asa_sec);
fprintf('%.10g\n', asa_sec + 3600 / mu);
fprintf('%.10g\n', 3600 / (c * mu - lam));
t_grid = [0 10 20 30 60 120];
for i = 1:6
    sl_t = 1 - pw * exp(-(c * mu - lam) * t_grid(i) / 3600);
    fprintf('%.10g\n', sl_t);
end
fprintf('%.10g\n', 3600 * log(pw / 0.10) / (c * mu - lam));
fprintf('%.10g\n', 3600 * log(pw / 0.05) / (c * mu - lam));
fprintf('%.10g\n', c - a);

% Sensitivity: lam = 240 and 360, same mu.
lam_scen = [240 360];
for s = 1:2
    lam_s = lam_scen(s);
    a_s = lam_s / mu;
    c_need = 0;
    sl_need = 0;
    sl_below = 0;
    for c = floor(a_s) + 1:60
        pw_s = erlang_c(a_s, c);
        sl_s = 1 - pw_s * exp(-(c * mu - lam_s) ...
                              * t0_sec / 3600);
        if c_need == 0 && sl_s >= sl_target
            c_need = c;
            sl_need = sl_s;
            pw_b = erlang_c(a_s, c - 1);
            sl_below = 1 - pw_b * exp(-((c - 1) * mu ...
                       - lam_s) * t0_sec / 3600);
        end
    end
    pw_25 = erlang_c(a_s, 25);
    rho_25 = a_s / 25;
    lq_25 = pw_25 * rho_25 / (1 - rho_25);
    asa_25 = lq_25 / lam_s * 3600;
    sl_25 = 1 - pw_25 * exp(-(25 * mu - lam_s) ...
                            * t0_sec / 3600);
    fprintf('%.10g\n', lam_s);
    fprintf('%.10g\n', a_s);
    fprintf('%.10g\n', c_need);
    fprintf('%.10g\n', sl_need);
    fprintf('%.10g\n', sl_below);
    fprintf('%.10g\n', asa_25);
    fprintf('%.10g\n', sl_25);
end

% Erlang B blocking probability by the stable recursion.
function b = erlang_b(a, c)
    b = 1;
    for k = 1:c
        b = a * b / (k + a * b);
    end
end

% Erlang C delay probability from its defining sum,
% terms a^k/k! by recurrence. Requires c > a.
function pw = erlang_c(a, c)
    rho = a / c;
    term = 1;
    s = 1;
    for k = 1:c - 1
        term = term * a / k;
        s = s + term;
    end
    term_c = term * a / c;
    t = term_c / (1 - rho);
    pw = t / (s + t);
end
