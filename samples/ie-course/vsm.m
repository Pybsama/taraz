% Lean production: Value Stream Mapping (VSM),
% current state and future state of one line
% (Rother & Shook, Learning to See).
%
%   takt time = available time / customer demand
%   effective cycle of a station
%     = (cycle + changeover/batch) / (uptime*yield)
%   station capacity (good units/day)
%     = available time / effective cycle
%   utilisation vs takt = effective cycle / takt
%     (> 1: the station cannot keep takt; the largest
%      effective cycle is the bottleneck and sets the
%      line capacity)
%   inventory waiting time (Little's law, demand
%     rate): wait = inventory / demand, in days;
%     equivalently inventory * takt in seconds
%   lead time = sum of waits + sum of cycle times
%     (the value-added time); process cycle
%     efficiency PCE = value-added / lead time
%   rolled throughput yield RTY = product of yields
%   kanban cards K = demand * replenishment time
%     * (1 + safety) / container size, rounded up;
%     max supermarket inventory = K * container
% Uptime here excludes changeover (changeover is
% charged separately, amortised over the batch), so
% nothing is counted twice. Lead time is stated in
% available-time days (one day = available seconds),
% the VSM convention of Rother & Shook: inventory
% divided by daily demand. Because the current line
% cannot meet demand, a second lead time at the
% actual bottleneck output rate (Little's law with
% the real throughput) is printed beside it.
%
% Workflow (one product family, five stations;
% measurements are a stated design scenario, not a
% field extract):
%   Shift 480 min, breaks 30, available 450 min
%     = 27000 s/day, demand 900 units/day,
%     takt 30 s/unit.
%   Current stations (cycle s, changeover min,
%     batch, uptime, yield, operators):
%     stamping  18, 60, 600, 0.90, 0.980, 1
%     welding   24, 30, 300, 0.85, 0.960, 2
%     machining 22, 45, 450, 0.92, 0.990, 1
%     assembly  26, 10, 300, 0.95, 0.970, 3
%     test/pack 15,  5, 300, 0.98, 0.995, 1
%   Current inventories (raw, between the four
%     station pairs, finished goods):
%     1800 2700 1350 900 450 1800  (total 9000)
%   Future state (SMED changeover cuts, smaller
%     pull batches, uptime/yield kaizen, work
%     rebalanced assembly -> test):
%     stamping  18, 20, 200, 0.94, 0.990, 1
%     welding   21,  8, 100, 0.93, 0.990, 1
%     machining 20, 15, 150, 0.95, 0.995, 1
%     assembly  24,  5, 100, 0.97, 0.990, 2
%     test/pack 17,  2, 100, 0.98, 0.995, 1
%   Future inventories (kanban-capped supermarkets):
%     450 300 200 150 100 450  (total 1650)
% Plus: kanban sizing for two pull loops, inverse
% design (inventory allowed for a 2-day lead time
% and for PCE targets, changeover ceiling at takt,
% cycle needed for demand + 10% capacity, demand
% headroom), demand/inventory/changeover/batch
% sweeps, and boundary/identity checks.
%
% Printed values, one per line, 245 total:
%   Scenario: shift, breaks, available min,
%     available s, demand, takt.                  (6)
%   Hand cases: effective cycle (cycle 10,
%     changeover 10 min, batch 100, uptime 0.8,
%     yield 0.9); Little wait (W 100 at 2/min);
%     PCE (value-added 60 of lead 3600); kanban
%     exact cards (demand 100/day, replenishment
%     0.5 day, safety 0.2, container 10).         (4)
%   Current station table, 5 stations x [cycle,
%     changeover, batch, uptime, yield, operators,
%     effective cycle, capacity/day, utilisation].
%                                                (45)
%   Current summary: value-added time, RTY,
%     bottleneck index, bottleneck effective cycle,
%     line capacity, shortfall vs demand, stations
%     over takt, operators, output rate, units per
%     operator-day, demand-met flag, max utilisation.
%                                                (12)
%   Current inventory: 6 inventories, 6 waits in
%     days, total inventory, total wait days, lead
%     time s, lead time days, PCE, wait share,
%     lead days at actual output rate.          (19)
%   Future station table, same layout.          (45)
%   Future summary, same layout.                (12)
%   Future inventory, same layout.              (19)
%   Improvement deltas: lead days cut, lead cut
%     fraction, inventory cut, inventory cut
%     fraction, PCE ratio future/current, line
%     capacity gain, capacity gain fraction,
%     operators saved, RTY gain (fraction).       (9)
%   Kanban loops (welding->machining supermarket,
%     finished-goods supermarket), each:
%     replenishment days, safety, container, exact
%     cards, cards rounded up, max inventory,
%     matches future cap flag.                  (14)
%   Inverse design: inventory allowed for 2-day
%     lead (future value-added), slack vs future
%     inventory, inventory for PCE 0.25% (future),
%     extra cut from future inventory, inventory
%     for PCE 0.10% (current), cut from current
%     inventory, welding future changeover ceiling
%     at takt (min), changeover headroom (min),
%     welding cycle ceiling for 990/day capacity,
%     effective cycle required for 990/day, future
%     demand headroom units, headroom fraction,
%     takt at demand 1000, future stations over
%     takt at demand 1000.                      (14)
%   Sweeps: demand [700 800 900 1000 1100] takt
%     and future bottleneck utilisation (10);
%     total inventory [9000 6000 3000 1650 1000
%     500] at future value-added: lead days and
%     PCE (12); welding future changeover min
%     [30 20 10 8 5 0] effective cycle (6);
%     welding future batch [300 200 100 50 25]
%     at changeover 8 min effective cycle (5).  (33)
%   Boundaries/identities: zero-inventory lead s,
%     zero-inventory PCE, current PCE + wait share
%     - 1, future same, current lead - (wait s +
%     value-added), future same, current sum of
%     waits - total wait days, current line
%     capacity * bottleneck cycle - available,
%     future same, kanban max - cap (loop 1),
%     kanban max - cap (finished goods), current
%     bottleneck utilisation > 1 flag, future max
%     utilisation < 1 flag.                     (13)

shift = 480;
breaks = 30;
avail_min = shift - breaks;
avail = avail_min * 60;
demand = 900;
takt = avail / demand;
fprintf('%.10g\n', shift);
fprintf('%.10g\n', breaks);
fprintf('%.10g\n', avail_min);
fprintf('%.10g\n', avail);
fprintf('%.10g\n', demand);
fprintf('%.10g\n', takt);

% Hand cases.
fprintf('%.10g\n', eff_cycle(10, 10, 100, 0.8, 0.9));
fprintf('%.10g\n', 100 / 2);
fprintf('%.10g\n', 60 / 3600);
fprintf('%.10g\n', 100 * 0.5 * 1.2 / 10);

% Station data: cycle, changeover, batch, uptime,
% yield, operators.
cur = [18 60 600 0.90 0.980 1;
       24 30 300 0.85 0.960 2;
       22 45 450 0.92 0.990 1;
       26 10 300 0.95 0.970 3;
       15  5 300 0.98 0.995 1];
fut = [18 20 200 0.94 0.990 1;
       21  8 100 0.93 0.990 1;
       20 15 150 0.95 0.995 1;
       24  5 100 0.97 0.990 2;
       17  2 100 0.98 0.995 1];
inv_cur = [1800 2700 1350 900 450 1800];
inv_fut = [450 300 200 150 100 450];

% Current state.
eff_cur = zeros(1, 5);
for i = 1:5
    eff_cur(i) = eff_cycle(cur(i, 1), cur(i, 2), ...
        cur(i, 3), cur(i, 4), cur(i, 5));
    for j = 1:6
        fprintf('%.10g\n', cur(i, j));
    end
    fprintf('%.10g\n', eff_cur(i));
    fprintf('%.10g\n', avail / eff_cur(i));
    fprintf('%.10g\n', eff_cur(i) / takt);
end
sum_cur = line_summary(cur, eff_cur, avail, takt, demand);
for j = 1:12
    fprintf('%.10g\n', sum_cur(j));
end
flow_cur = flow_summary(inv_cur, sum_cur(1), takt, ...
    avail, demand, sum_cur(9));
for j = 1:19
    fprintf('%.10g\n', flow_cur(j));
end

% Future state.
eff_fut = zeros(1, 5);
for i = 1:5
    eff_fut(i) = eff_cycle(fut(i, 1), fut(i, 2), ...
        fut(i, 3), fut(i, 4), fut(i, 5));
    for j = 1:6
        fprintf('%.10g\n', fut(i, j));
    end
    fprintf('%.10g\n', eff_fut(i));
    fprintf('%.10g\n', avail / eff_fut(i));
    fprintf('%.10g\n', eff_fut(i) / takt);
end
sum_fut = line_summary(fut, eff_fut, avail, takt, demand);
for j = 1:12
    fprintf('%.10g\n', sum_fut(j));
end
flow_fut = flow_summary(inv_fut, sum_fut(1), takt, ...
    avail, demand, sum_fut(9));
for j = 1:19
    fprintf('%.10g\n', flow_fut(j));
end

% Improvement deltas. flow layout: 13 total inv,
% 16 lead days, 17 PCE. summary: 2 RTY, 5 line
% capacity, 8 operators.
fprintf('%.10g\n', flow_cur(16) - flow_fut(16));
fprintf('%.10g\n', 1 - flow_fut(16) / flow_cur(16));
fprintf('%.10g\n', flow_cur(13) - flow_fut(13));
fprintf('%.10g\n', 1 - flow_fut(13) / flow_cur(13));
fprintf('%.10g\n', flow_fut(17) / flow_cur(17));
fprintf('%.10g\n', sum_fut(5) - sum_cur(5));
fprintf('%.10g\n', sum_fut(5) / sum_cur(5) - 1);
fprintf('%.10g\n', sum_cur(8) - sum_fut(8));
fprintf('%.10g\n', sum_fut(2) - sum_cur(2));

% Kanban loops: replenishment days, safety,
% container, future inventory cap it must match
% (loop 1 caps inv_fut(3), finished goods inv_fut(6)).
kb = [0.20 0.10 50 200;
      0.45 0.10 90 450];
kb_max = zeros(1, 2);
for i = 1:2
    exact = demand * kb(i, 1) * (1 + kb(i, 2)) / kb(i, 3);
    cards = ceil(exact);
    kb_max(i) = cards * kb(i, 3);
    fprintf('%.10g\n', kb(i, 1));
    fprintf('%.10g\n', kb(i, 2));
    fprintf('%.10g\n', kb(i, 3));
    fprintf('%.10g\n', exact);
    fprintf('%.10g\n', cards);
    fprintf('%.10g\n', kb_max(i));
    fprintf('%.10g\n', kb_max(i) == kb(i, 4));
end

% Inverse design. Lead = W*takt + VA, so
% W = (lead - VA)/takt; PCE = VA/lead, so
% lead = VA/PCE. Welding future: uptime*yield
% factor fw, cycle 21, batch 100.
va_cur = sum_cur(1);
va_fut = sum_fut(1);
w_2day = (2 * avail - va_fut) / takt;
fprintf('%.10g\n', w_2day);
fprintf('%.10g\n', w_2day - flow_fut(13));
w_pce_fut = (va_fut / 0.0025 - va_fut) / takt;
fprintf('%.10g\n', w_pce_fut);
fprintf('%.10g\n', flow_fut(13) - w_pce_fut);
w_pce_cur = (va_cur / 0.001 - va_cur) / takt;
fprintf('%.10g\n', w_pce_cur);
fprintf('%.10g\n', flow_cur(13) - w_pce_cur);
fw = fut(2, 4) * fut(2, 5);
co_max_min = (takt * fw - fut(2, 1)) * fut(2, 3) / 60;
fprintf('%.10g\n', co_max_min);
fprintf('%.10g\n', co_max_min - fut(2, 2));
eff_990 = avail / 990;
ct_max_990 = eff_990 * fw - fut(2, 2) * 60 / fut(2, 3);
fprintf('%.10g\n', ct_max_990);
fprintf('%.10g\n', eff_990);
fprintf('%.10g\n', sum_fut(5) - demand);
fprintf('%.10g\n', (sum_fut(5) - demand) / demand);
takt_1000 = avail / 1000;
fprintf('%.10g\n', takt_1000);
over_1000 = 0;
for i = 1:5
    if eff_fut(i) > takt_1000
        over_1000 = over_1000 + 1;
    end
end
fprintf('%.10g\n', over_1000);

% Sweeps.
demands = [700 800 900 1000 1100];
for i = 1:5
    tk = avail / demands(i);
    fprintf('%.10g\n', tk);
    fprintf('%.10g\n', sum_fut(4) / tk);
end
invs = [9000 6000 3000 1650 1000 500];
for i = 1:6
    lead = invs(i) * takt + va_fut;
    fprintf('%.10g\n', lead / avail);
    fprintf('%.10g\n', va_fut / lead);
end
cos = [30 20 10 8 5 0];
for i = 1:6
    fprintf('%.10g\n', eff_cycle(fut(2, 1), cos(i), ...
        fut(2, 3), fut(2, 4), fut(2, 5)));
end
batches = [300 200 100 50 25];
for i = 1:5
    fprintf('%.10g\n', eff_cycle(fut(2, 1), fut(2, 2), ...
        batches(i), fut(2, 4), fut(2, 5)));
end

% Boundaries and identities. flow layout: 7..12
% waits, 14 wait days, 15 lead s, 17 PCE, 18 wait
% share. summary: 4 bottleneck eff, 5 line cap,
% 12 max utilisation.
fprintf('%.10g\n', va_fut);
fprintf('%.10g\n', va_fut / va_fut);
fprintf('%.10g\n', flow_cur(17) + flow_cur(18) - 1);
fprintf('%.10g\n', flow_fut(17) + flow_fut(18) - 1);
fprintf('%.10g\n', flow_cur(15) ...
    - (flow_cur(14) * avail + va_cur));
fprintf('%.10g\n', flow_fut(15) ...
    - (flow_fut(14) * avail + va_fut));
wsum = 0;
for j = 7:12
    wsum = wsum + flow_cur(j);
end
fprintf('%.10g\n', wsum - flow_cur(14));
fprintf('%.10g\n', sum_cur(5) * sum_cur(4) - avail);
fprintf('%.10g\n', sum_fut(5) * sum_fut(4) - avail);
fprintf('%.10g\n', kb_max(1) - kb(1, 4));
fprintf('%.10g\n', kb_max(2) - kb(2, 4));
fprintf('%.10g\n', sum_cur(12) > 1);
fprintf('%.10g\n', sum_fut(12) < 1);

function e = eff_cycle(ct, co_min, batch, uptime, yield_)
    e = (ct + co_min * 60 / batch) / (uptime * yield_);
end

function s = line_summary(st, eff, avail, takt, demand)
    % [VA RTY bottleneck-idx bottleneck-eff line-cap
    %  shortfall over-takt operators output-rate
    %  units/operator demand-met max-utilisation]
    va = 0;
    rty = 1;
    ops = 0;
    bidx = 1;
    over = 0;
    for i = 1:5
        va = va + st(i, 1);
        rty = rty * st(i, 5);
        ops = ops + st(i, 6);
        if eff(i) > eff(bidx)
            bidx = i;
        end
        if eff(i) > takt
            over = over + 1;
        end
    end
    line_cap = avail / eff(bidx);
    out_rate = line_cap;
    if demand < line_cap
        out_rate = demand;
    end
    s = zeros(1, 12);
    s(1) = va;
    s(2) = rty;
    s(3) = bidx;
    s(4) = eff(bidx);
    s(5) = line_cap;
    s(6) = demand - line_cap;
    s(7) = over;
    s(8) = ops;
    s(9) = out_rate;
    s(10) = out_rate / ops;
    s(11) = line_cap >= demand;
    s(12) = eff(bidx) / takt;
end

function f = flow_summary(inv, va, takt, avail, demand, out_rate)
    % [6 inventories, 6 waits days, total inv, wait
    %  days, lead s, lead days, PCE, wait share,
    %  lead days at actual output rate]
    f = zeros(1, 19);
    total = 0;
    for j = 1:6
        f(j) = inv(j);
        f(6 + j) = inv(j) / demand;
        total = total + inv(j);
    end
    wait_s = total * takt;
    lead_s = wait_s + va;
    f(13) = total;
    f(14) = total / demand;
    f(15) = lead_s;
    f(16) = lead_s / avail;
    f(17) = va / lead_s;
    f(18) = wait_s / lead_s;
    f(19) = total / out_rate;
end
