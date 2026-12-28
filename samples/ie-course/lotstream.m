% Lot streaming (transfer batches) on a two-machine
% flow shop: split one production lot into sublots
% that move downstream as soon as they finish, so
% machine 2 starts long before machine 1 finishes
% the whole lot.  How much makespan and flow time
% does streaming buy, what does each extra transfer
% cost, and how much better are unequal (variable)
% sublots than equal (consistent) ones?
%
% The course set had kanban/CONWIP WIP caps
% (kanban.m), drum-buffer-rope (dbr.m), lot sizing
% (lotsize.m, ww.m, clsp.m, elsp.m) and flow-shop
% sequencing (flowshop.m), but no lot streaming:
% nowhere is a lot split into transfer batches, and
% nowhere is the consistent-versus-variable sublot
% question asked.  This workflow is the absent one.
%
% Instance, constructed for this workflow (synthetic,
% not measured from a real line): one lot of Q = 1200
% units visits machine 1 then machine 2.  Per-unit
% processing times are p1 = 2 and p2 = 3 minutes, so
% machine 2 is the bottleneck; setups are s1 = 30
% and s2 = 45 minutes, each done once, machine 2's
% setup overlapping machine 1's work.  A sublot may
% move downstream only whole (batch availability).
% Sublot sizes are treated as fluid (real-valued);
% the witness certifies the fluid optimum against an
% exact integer-partition dynamic program on a scaled
% instance.  Costs: makespan time is worth
% c_time = 2 per minute and each sublot transfer
% (handling, transport, paperwork) costs
% c_move = 100, so total cost at n sublots is
% c_time * T(n) + c_move * n.
%
% Model.  With sublot sizes x(1..n) summing to Q,
% completion times follow the flow-shop recurrence
%   C1(k) = C1(k-1) + p1*x(k),        C1(0) = s1,
%   C2(k) = max(C2(k-1), C1(k)) + p2*x(k),
%                                             C2(0) = s2,
% and the makespan is T = C2(n).  Mean flow time is
% the unit-weighted mean of sublot completions,
% sum(x(k)*C2(k))/Q (every unit of a sublot is
% credited with the sublot's completion time), and
% mean work in process over [0, T] is Q*flow/T.
% Consistent sublots have x(k) = Q/n.  When p2 >= p1
% machine 2 never idles once started, so the
% consistent makespan has the closed form
%   T(n) = max(s2, s1 + p1*Q/n) + p2*Q,
% which the cost scans below use; the table rows use
% the recurrence, and the witness checks the two
% agree.  Streaming can never beat the infimum
%   LB = max(s1, s2) + p2*Q,
% machine 2's total work after the later setup, and
% T(n) approaches LB only as n grows without bound:
% the first sublot must still be processed upstream.
%
% Variable sublots.  For two machines the makespan-
% optimal sublot sizes at fixed n form a geometric
% progression with ratio rho = p2/p1 (Trietsch's
% lot-streaming result): increasing sublots when the
% bottleneck is downstream (a small first sublot
% starts machine 2 early, later sublots grow so it
% never starves), decreasing when the bottleneck is
% upstream.  The script builds the geometric sizes
%   x(k) = x(1) * rho^(k-1),
%   x(1) = Q*(rho-1)/(rho^n - 1),
% and simulates them; the witness re-derives the
% optimum with SciPy SLSQP from the recurrence alone
% and checks the geometric construction matches it,
% in both bottleneck directions.
%
% Blocks printed, in order, one value per line, %.10g:
%   header: Q, p1, p2, s1, s2, c_time, c_move,
%     rho = p2/p1, total work machine 1 p1*Q, total
%     work machine 2 p2*Q, streaming infimum LB,
%     no-streaming makespan T(1), T(1)/LB;
%   consistent rows, n in [1 2 3 4 5 6 8 10 12 15 20
%     24 30 40 60 120]: n, sublot size Q/n, makespan,
%     saving against n = 1 in percent, machine-2 idle
%     T - s2 - p2*Q, mean flow time, mean WIP,
%     machine-2 utilisation p2*Q/T, total cost, cost
%     gap against the cost optimum in percent;
%   cost optimum (scan n = 1..240 by closed form):
%     n_star, Q/n_star, T(n_star), cost(n_star),
%     makespan saved by one more sublot
%     T(n_star) - T(n_star+1), its value
%     c_time*(that saving), smallest n with T within
%     5 percent of LB, smallest n within 1 percent
%     of LB (both by scan to n = 1200);
%   variable rows downstream bottleneck (p1 = 2,
%     p2 = 3), n in [2 3 4 5 6 8 10]: n, rho, first
%     sublot, last sublot, variable makespan,
%     consistent makespan at same n, improvement in
%     percent, variable mean flow time;
%   variable rows upstream bottleneck (p1 = 3,
%     p2 = 2, setups stay with the position, s1 = 30,
%     s2 = 45), same n list and fields; the mirror
%     image of the downstream case, so the optimal
%     makespans agree exactly and only the sublot
%     order reverses;
%   three-machine consistent rows, p = [2 3 2.5],
%     s = [30 45 20], n in [1 2 4 6 10 20 60]: n,
%     sublot size, makespan, saving against n = 1 in
%     percent, mean flow time, mean WIP;
%   transfer-cost sensitivity, c_move in [10 25 50
%     100 200 400 800] (scan n = 1..1200): c_move,
%     n_star, Q/n_star, T(n_star), cost(n_star);
%   bottleneck-ratio sensitivity, p2 in [2.2 2.5 3
%     3.5 4] at p1 = 2, n = 6: p2, rho, no-streaming
%     makespan, consistent T(6), variable T(6),
%     variable improvement in percent, infimum LB.

Q = 1200;
p1 = 2;
p2 = 3;
s1 = 30;
s2 = 45;
c_time = 2;
c_move = 100;

rho = p2 / p1;
lb = max(s1, s2) + p2 * Q;
t1 = t_cons(Q, p1, p2, s1, s2, 1);

fprintf('%.10g\n', Q);
fprintf('%.10g\n', p1);
fprintf('%.10g\n', p2);
fprintf('%.10g\n', s1);
fprintf('%.10g\n', s2);
fprintf('%.10g\n', c_time);
fprintf('%.10g\n', c_move);
fprintf('%.10g\n', rho);
fprintf('%.10g\n', p1 * Q);
fprintf('%.10g\n', p2 * Q);
fprintf('%.10g\n', lb);
fprintf('%.10g\n', t1);
fprintf('%.10g\n', t1 / lb);

% Cost optimum first: table gaps are measured
% against it.
[n_star, t_star, cost_star] = cost_opt( ...
    Q, p1, p2, s1, s2, c_time, c_move, 240);

% Consistent-sublot table by the recurrence.
ns = [1 2 3 4 5 6 8 10 12 15 20 24 30 40 60 120];
for i = 1:16
    n = ns(i);
    x = Q / n;
    xs = x * ones(1, n);
    [T, mf] = sim2(xs, p1, p2, s1, s2);
    cost = c_time * T + c_move * n;
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', x);
    fprintf('%.10g\n', T);
    fprintf('%.10g\n', 100 * (1 - T / t1));
    fprintf('%.10g\n', T - s2 - p2 * Q);
    fprintf('%.10g\n', mf);
    fprintf('%.10g\n', Q * mf / T);
    fprintf('%.10g\n', p2 * Q / T);
    fprintf('%.10g\n', cost);
    fprintf('%.10g\n', 100 * (cost / cost_star - 1));
end

% Cost-optimum certificate block.
t_next = t_cons(Q, p1, p2, s1, s2, n_star + 1);
n_5 = 0;
n_1 = 0;
for n = 1:1200
    tn = t_cons(Q, p1, p2, s1, s2, n);
    if n_5 == 0 && tn <= 1.05 * lb
        n_5 = n;
    end
    if n_1 == 0 && tn <= 1.01 * lb
        n_1 = n;
    end
end
fprintf('%.10g\n', n_star);
fprintf('%.10g\n', Q / n_star);
fprintf('%.10g\n', t_star);
fprintf('%.10g\n', cost_star);
fprintf('%.10g\n', t_star - t_next);
fprintf('%.10g\n', c_time * (t_star - t_next));
fprintf('%.10g\n', n_5);
fprintf('%.10g\n', n_1);

% Variable (geometric) sublots, downstream then
% upstream bottleneck.
nvs = [2 3 4 5 6 8 10];
for dir = 1:2
    if dir == 1
        pa = p1;
        pb = p2;
        sa = s1;
        sb = s2;
    else
        pa = p2;
        pb = p1;
        sa = s1;
        sb = s2;
    end
    r = pb / pa;
    for i = 1:7
        n = nvs(i);
        x1 = Q * (r - 1) / (r ^ n - 1);
        xs = zeros(1, n);
        for k = 1:n
            xs(k) = x1 * r ^ (k - 1);
        end
        [T, mf] = sim2(xs, pa, pb, sa, sb);
        xc = (Q / n) * ones(1, n);
        [tc, mfc] = sim2(xc, pa, pb, sa, sb);
        fprintf('%.10g\n', n);
        fprintf('%.10g\n', r);
        fprintf('%.10g\n', xs(1));
        fprintf('%.10g\n', xs(n));
        fprintf('%.10g\n', T);
        fprintf('%.10g\n', tc);
        fprintf('%.10g\n', 100 * (1 - T / tc));
        fprintf('%.10g\n', mf);
    end
end

% Three machines, consistent sublots.
p3 = [2 3 2.5];
s3 = [30 45 20];
n3s = [1 2 4 6 10 20 60];
t3_1 = 0;
for i = 1:7
    n = n3s(i);
    x = Q / n;
    xs = x * ones(1, n);
    [T, mf] = simm(xs, p3, s3);
    if i == 1
        t3_1 = T;
    end
    fprintf('%.10g\n', n);
    fprintf('%.10g\n', x);
    fprintf('%.10g\n', T);
    fprintf('%.10g\n', 100 * (1 - T / t3_1));
    fprintf('%.10g\n', mf);
    fprintf('%.10g\n', Q * mf / T);
end

% Transfer-cost sensitivity.
cms = [10 25 50 100 200 400 800];
for i = 1:7
    cm = cms(i);
    [nn, tt, cc] = cost_opt(Q, p1, p2, s1, s2, ...
        c_time, cm, 1200);
    fprintf('%.10g\n', cm);
    fprintf('%.10g\n', nn);
    fprintf('%.10g\n', Q / nn);
    fprintf('%.10g\n', tt);
    fprintf('%.10g\n', cc);
end

% Bottleneck-ratio sensitivity at n = 6.
p2s = [2.2 2.5 3 3.5 4];
for i = 1:5
    pb = p2s(i);
    r = pb / p1;
    x1 = Q * (r - 1) / (r ^ 6 - 1);
    xs = zeros(1, 6);
    for k = 1:6
        xs(k) = x1 * r ^ (k - 1);
    end
    [tv, mfv] = sim2(xs, p1, pb, s1, s2);
    tc = t_cons(Q, p1, pb, s1, s2, 6);
    t1b = t_cons(Q, p1, pb, s1, s2, 1);
    fprintf('%.10g\n', pb);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', t1b);
    fprintf('%.10g\n', tc);
    fprintf('%.10g\n', tv);
    fprintf('%.10g\n', 100 * (1 - tv / tc));
    fprintf('%.10g\n', max(s1, s2) + pb * Q);
end

function [T, mf] = sim2(xs, pa, pb, sa, sb)
    % Two-machine flow-shop recurrence over sublots
    % xs; mf is the unit-weighted mean completion.
    c1 = sa;
    c2 = sb;
    acc = 0;
    for k = 1:length(xs)
        c1 = c1 + pa * xs(k);
        c2 = max(c2, c1) + pb * xs(k);
        acc = acc + xs(k) * c2;
    end
    T = c2;
    mf = acc / sum(xs);
end

function [T, mf] = simm(xs, p, s)
    % Same recurrence for m machines in series.
    m = length(p);
    c = s;
    acc = 0;
    for k = 1:length(xs)
        prev = 0;
        for i = 1:m
            c(i) = max(c(i), prev) + p(i) * xs(k);
            prev = c(i);
        end
        acc = acc + xs(k) * c(m);
    end
    T = c(m);
    mf = acc / sum(xs);
end

function T = t_cons(Q, pa, pb, sa, sb, n)
    % Closed-form consistent-sublot makespan for
    % pb >= pa: machine 2 never idles once started.
    T = max(sb, sa + pa * Q / n) + pb * Q;
end

function [n_star, t_star, cost_star] = cost_opt( ...
        Q, pa, pb, sa, sb, ct, cm, n_max)
    % Brute scan of total cost over n = 1..n_max.
    n_star = 1;
    t_star = t_cons(Q, pa, pb, sa, sb, 1);
    cost_star = ct * t_star + cm;
    for n = 2:n_max
        tn = t_cons(Q, pa, pb, sa, sb, n);
        cn = ct * tn + cm * n;
        if cn < cost_star
            n_star = n;
            t_star = tn;
            cost_star = cn;
        end
    end
end
