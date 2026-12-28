% Theory of Constraints (TOC): drum-buffer-rope
% (DBR) scheduling and throughput accounting for one
% serial line (Goldratt, The Goal; Schragenheim &
% Dettmer, Manufacturing at Warp Speed).
%
%   throughput per unit T = price - totally variable
%     cost (TVC); only TVC is deducted, labour and
%     overhead sit in operating expense OE, never
%     allocated to a unit
%   net profit NP = T(day) - OE(day)
%   return on investment ROI = NP(year) / inventory
%     investment I;  productivity = T / OE;
%     inventory turns = T(year) / I
%   the drum: the capacity-constrained resource (CCR)
%     schedule, which sets the pace of the whole line;
%     throughput = min(demand, CCR capacity, every
%     other station capacity)
%   the constraint buffer: a time buffer in front of
%     the CCR (here 225 min), of which the upstream
%     batch processing is a part and the rest is pure
%     queue protection; buffer units = buffer time /
%     CCR cycle.  Buffer management splits the buffer
%     in thirds: green (first third consumed), yellow,
%     red (last third; expedite)
%   the rope: material release tied to the drum,
%     release = drum start - constraint buffer, so
%     work is never released earlier than the CCR can
%     consume it and WIP stays capped
%   the shipping buffer: a time buffer after the CCR
%     protecting the due date; an order is on time if
%     drum finish + shipping buffer <= due time
%   quoted lead time = constraint buffer + CCR batch
%     time + shipping buffer; WIP by Little's law at
%     the drum throughput
%   five focusing steps priced: improving a
%     non-constraint changes throughput by exactly
%     zero; only exploiting/elevating the CCR (setup
%     cut, overtime, parallel machine) or the market
%     moves NP.  Payback = investment / delta NP per
%     day, printed 0 when there is no investment or
%     no delta (the two cases are told apart by the
%     investment and delta fields themselves).
%     Constraint code: 1 = CCR, 2 = market (demand),
%     3 = another station.
%   product mix on the drum: rank by throughput per
%     CCR minute, not by throughput per unit (the
%     cost-world ranking); the integer optimum is
%     also found by complete enumeration in this
%     script and the fractional (LP) greedy bound is
%     printed beside it.
%
% Workflow (one product family, six stations;
% measurements are a stated design scenario, not a
% field extract; money in currency units):
%   Available 450 min/day, demand 120 units/day,
%   price 850, TVC 510, OE 18000/day, inventory
%   investment 420000, 250 working days/year.
%   Stations (process min/unit): cutting 2.0,
%     forming 2.5, heat-treat 4.5 (the CCR),
%     machining 3.0, assembly 2.2, pack 1.5.
%     Capacities 225, 180, 100, 150, 204.5, 300
%     per day: demand 120 exceeds the CCR's 100, so
%     the constraint is internal, not the market.
%   Transfer batch 20; constraint buffer 225 min
%     (upstream batch lead 90 min + 135 protection),
%     shipping buffer 180 min (downstream batch lead
%     134 min + 46 protection).
%   Six jobs sit in the constraint buffer with
%     remaining buffer 200 160 140 90 60 20 min.
%   Drum orders (units, due min from day start):
%     30/360, 45/540, 25/720, 50/900, 40/1080.
%   Elevation options (investment, extra OE/day,
%     CCR available min, CCR process min/unit,
%     best other-station capacity):
%     A improve cutting 2.0 -> 1.0 (non-constraint):
%       30000, 0, 450, 4.5, 150
%     B exploit: CCR setup cut 4.5 -> 3.9:
%       20000, 200, 450, 3.9, 150
%     C elevate: CCR overtime +120 min at 10/min:
%       0, 1200, 570, 4.5, 150
%     D elevate: parallel CCR machine:
%       600000, 6000, 900, 4.5, 150
%     E setup cut + 60 min overtime:
%       20000, 800, 510, 3.9, 150
%   Product mix on the same 450 CCR minutes:
%     P price 900, TVC 540, CCR 4.5 min, demand 70;
%     Q price 650, TVC 390, CCR 2.6 min, demand 90.
%
% Printed values, one per line, 308 total:
%   Scenario: available, demand, price, TVC,
%     T/unit, OE, I, days/year.                  (8)
%   Hand cases: T per CCR minute (360/4.5), buffer
%     penetration (150 of 225 consumed), rope offset
%     for a drum start at 450 with buffer 225, NP
%     (T 34000 - OE 18000).                      (4)
%   Station table, 6 x [process, capacity/day,
%     utilisation at demand, utilisation at drum
%     throughput, slack min/day at demand,
%     is-CCR flag].                             (36)
%   Base summary: CCR index, CCR capacity,
%     throughput, demand-met flag, shortfall,
%     T/day, OE, NP/day, NP/year, ROI/year,
%     productivity, inventory turns, T/CCR-min,
%     CCR utilisation at throughput, market-
%     constraint flag, lost T/day.              (16)
%   Buffers and rope: transfer batch, upstream
%     batch lead, constraint buffer, queue
%     protection, buffer days, buffer units, rope
%     offset, rope offset days, downstream batch
%     lead, shipping buffer, shipping protection,
%     shipping buffer days, shipping buffer units,
%     CCR batch time, quoted lead min, quoted lead
%     days, WIP by Little.                      (17)
%   Buffer management, 6 jobs x [remaining min,
%     penetration, zone code, expedite flag] (24),
%     then green/yellow/red counts, max and mean
%     penetration.                             (29)
%   Drum schedule, 5 orders x [units, CCR min,
%     drum start, drum finish, due, slack after
%     shipping buffer, rope release, on-time flag]
%     (40), then total units, total CCR min, drum
%     days, min slack, late count, makespan incl.
%     shipping buffer, first rope release in days.
%                                               (47)
%   Elevation, 5 options x [investment, extra OE,
%     CCR capacity, throughput, T/day, NP/day,
%     delta NP, payback days, constraint code,
%     CCR utilisation, demand-met flag, shortfall]
%     (60), then best option index, best NP, best
%     delta NP, options meeting demand, non-
%     constraint delta-is-zero flag.           (65)
%   Product mix: 2 products x [price, TVC, T/unit,
%     CCR min, T/CCR-min, demand cap, CCR min for
%     full demand] (14); greedy by T/CCR-min
%     [Q units, P units, CCR used, CCR idle, T,
%     unmet P, unmet Q] (7); greedy by T/unit
%     [P units, Q units, CCR used, CCR idle, T,
%     unmet P, unmet Q] (7); then T delta, delta
%     fraction, enumerated optimum P, Q, T, CCR
%     used, LP bound, integrality gap.         (36)
%   Sweeps: demand [80 100 110 120 140] throughput
%     and NP/day (10); CCR process [5 4.5 4 3.9
%     3.6 3] capacity and throughput (12); buffer
%     [90 135 180 225 270 360] penetration of a job
%     with 60 min remaining and buffer units (12);
%     OE [12000 18000 24000 34000] NP/day.      (38)
%   Boundaries/identities: T/unit - (price - TVC),
%     NP - (T - OE), drum CCR min - units*4.5,
%     first rope release + buffer, job-1 penetration
%     + remaining/buffer - 1, mix CCR used + idle
%     - 450, mix T - (48*360 + 90*260), option-E NP
%     - base NP - delta, throughput at demand 100
%     - 100, CCR capacity*process - available,
%     zone counts - 6, min slack - 22.5.        (12)

avail = 450;
demand = 120;
price = 850;
tvc = 510;
t_unit = price - tvc;
oe = 18000;
inv_i = 420000;
days_yr = 250;
fprintf('%.10g\n', avail);
fprintf('%.10g\n', demand);
fprintf('%.10g\n', price);
fprintf('%.10g\n', tvc);
fprintf('%.10g\n', t_unit);
fprintf('%.10g\n', oe);
fprintf('%.10g\n', inv_i);
fprintf('%.10g\n', days_yr);

% Hand cases.
fprintf('%.10g\n', 360 / 4.5);
fprintf('%.10g\n', 150 / 225);
fprintf('%.10g\n', 450 - 225);
fprintf('%.10g\n', 34000 - 18000);

% Stations and the drum throughput.
proc = [2.0 2.5 4.5 3.0 2.2 1.5];
ccr = 1;
for i = 1:6
    if proc(i) > proc(ccr)
        ccr = i;
    end
end
ccr_cap = avail / proc(ccr);
thr = demand;
if ccr_cap < thr
    thr = ccr_cap;
end
for i = 1:6
    cap = avail / proc(i);
    fprintf('%.10g\n', proc(i));
    fprintf('%.10g\n', cap);
    fprintf('%.10g\n', demand / cap);
    fprintf('%.10g\n', thr / cap);
    fprintf('%.10g\n', avail - demand * proc(i));
    fprintf('%.10g\n', i == ccr);
end

% Base throughput accounting.
t_day = thr * t_unit;
np_day = t_day - oe;
fprintf('%.10g\n', ccr);
fprintf('%.10g\n', ccr_cap);
fprintf('%.10g\n', thr);
fprintf('%.10g\n', thr >= demand);
fprintf('%.10g\n', demand - thr);
fprintf('%.10g\n', t_day);
fprintf('%.10g\n', oe);
fprintf('%.10g\n', np_day);
fprintf('%.10g\n', np_day * days_yr);
fprintf('%.10g\n', np_day * days_yr / inv_i);
fprintf('%.10g\n', t_day / oe);
fprintf('%.10g\n', t_day * days_yr / inv_i);
fprintf('%.10g\n', t_unit / proc(ccr));
fprintf('%.10g\n', thr / ccr_cap);
fprintf('%.10g\n', demand <= ccr_cap);
fprintf('%.10g\n', (demand - thr) * t_unit);

% Buffers and rope.
batch = 20;
up_lead = batch * (proc(1) + proc(2));
c_buffer = 225;
down_lead = batch * (proc(4) + proc(5) + proc(6));
s_buffer = 180;
ccr_batch = batch * proc(ccr);
quoted = c_buffer + ccr_batch + s_buffer;
fprintf('%.10g\n', batch);
fprintf('%.10g\n', up_lead);
fprintf('%.10g\n', c_buffer);
fprintf('%.10g\n', c_buffer - up_lead);
fprintf('%.10g\n', c_buffer / avail);
fprintf('%.10g\n', c_buffer / proc(ccr));
fprintf('%.10g\n', c_buffer);
fprintf('%.10g\n', c_buffer / avail);
fprintf('%.10g\n', down_lead);
fprintf('%.10g\n', s_buffer);
fprintf('%.10g\n', s_buffer - down_lead);
fprintf('%.10g\n', s_buffer / avail);
fprintf('%.10g\n', s_buffer / proc(ccr));
fprintf('%.10g\n', ccr_batch);
fprintf('%.10g\n', quoted);
fprintf('%.10g\n', quoted / avail);
fprintf('%.10g\n', thr * quoted / avail);

% Buffer management: penetration thirds.
remaining = [200 160 140 90 60 20];
counts = [0 0 0];
max_pen = 0;
sum_pen = 0;
pen1 = 0;
for j = 1:6
    pen = 1 - remaining(j) / c_buffer;
    if j == 1
        pen1 = pen;
    end
    if pen < 1 / 3
        zone = 1;
    elseif pen < 2 / 3
        zone = 2;
    else
        zone = 3;
    end
    counts(zone) = counts(zone) + 1;
    if pen > max_pen
        max_pen = pen;
    end
    sum_pen = sum_pen + pen;
    fprintf('%.10g\n', remaining(j));
    fprintf('%.10g\n', pen);
    fprintf('%.10g\n', zone);
    fprintf('%.10g\n', zone == 3);
end
fprintf('%.10g\n', counts(1));
fprintf('%.10g\n', counts(2));
fprintf('%.10g\n', counts(3));
fprintf('%.10g\n', max_pen);
fprintf('%.10g\n', sum_pen / 6);

% Drum schedule and rope releases.
units = [30 45 25 50 40];
due = [360 540 720 900 1080];
start = 0;
total_units = 0;
min_slack = 1e18;
late = 0;
first_release = 0;
last_finish = 0;
for k = 1:5
    ccr_min = units(k) * proc(ccr);
    finish = start + ccr_min;
    slack = due(k) - (finish + s_buffer);
    release = start - c_buffer;
    if k == 1
        first_release = release;
    end
    if slack < min_slack
        min_slack = slack;
    end
    if slack < 0
        late = late + 1;
    end
    total_units = total_units + units(k);
    last_finish = finish;
    fprintf('%.10g\n', units(k));
    fprintf('%.10g\n', ccr_min);
    fprintf('%.10g\n', start);
    fprintf('%.10g\n', finish);
    fprintf('%.10g\n', due(k));
    fprintf('%.10g\n', slack);
    fprintf('%.10g\n', release);
    fprintf('%.10g\n', slack >= 0);
    start = finish;
end
fprintf('%.10g\n', total_units);
fprintf('%.10g\n', last_finish);
fprintf('%.10g\n', last_finish / avail);
fprintf('%.10g\n', min_slack);
fprintf('%.10g\n', late);
fprintf('%.10g\n', last_finish + s_buffer);
fprintf('%.10g\n', first_release / avail);

% Elevation options: investment, extra OE, CCR
% available, CCR process, other-station capacity.
opts = [30000 0 450 4.5 150;
        20000 200 450 3.9 150;
        0 1200 570 4.5 150;
        600000 6000 900 4.5 150;
        20000 800 510 3.9 150];
best_idx = 1;
best_np = -1e18;
best_delta = 0;
meet = 0;
delta_a = 0;
np_e = 0;
delta_e = 0;
for o = 1:5
    cap_o = opts(o, 3) / opts(o, 4);
    line_cap = cap_o;
    if opts(o, 5) < line_cap
        line_cap = opts(o, 5);
    end
    thr_o = line_cap;
    if demand < thr_o
        thr_o = demand;
    end
    t_o = thr_o * t_unit;
    np_o = t_o - (oe + opts(o, 2));
    delta = np_o - np_day;
    if opts(o, 1) > 0 && delta > 0
        payback = opts(o, 1) / delta;
    else
        payback = 0;
    end
    if thr_o >= demand
        code = 2;
        meet = meet + 1;
    elseif cap_o <= opts(o, 5)
        code = 1;
    else
        code = 3;
    end
    if o == 1
        delta_a = delta;
    end
    if o == 5
        np_e = np_o;
        delta_e = delta;
    end
    if np_o > best_np
        best_np = np_o;
        best_idx = o;
        best_delta = delta;
    end
    fprintf('%.10g\n', opts(o, 1));
    fprintf('%.10g\n', opts(o, 2));
    fprintf('%.10g\n', cap_o);
    fprintf('%.10g\n', thr_o);
    fprintf('%.10g\n', t_o);
    fprintf('%.10g\n', np_o);
    fprintf('%.10g\n', delta);
    fprintf('%.10g\n', payback);
    fprintf('%.10g\n', code);
    fprintf('%.10g\n', thr_o * opts(o, 4) / opts(o, 3));
    fprintf('%.10g\n', thr_o >= demand);
    fprintf('%.10g\n', demand - thr_o);
end
fprintf('%.10g\n', best_idx);
fprintf('%.10g\n', best_np);
fprintf('%.10g\n', best_delta);
fprintf('%.10g\n', meet);
fprintf('%.10g\n', delta_a == 0);

% Product mix on the drum.
mix = [900 540 4.5 70;
       650 390 2.6 90];
for p = 1:2
    t_p = mix(p, 1) - mix(p, 2);
    fprintf('%.10g\n', mix(p, 1));
    fprintf('%.10g\n', mix(p, 2));
    fprintf('%.10g\n', t_p);
    fprintf('%.10g\n', mix(p, 3));
    fprintf('%.10g\n', t_p / mix(p, 3));
    fprintf('%.10g\n', mix(p, 4));
    fprintf('%.10g\n', mix(p, 4) * mix(p, 3));
end
t_p = mix(1, 1) - mix(1, 2);
t_q = mix(2, 1) - mix(2, 2);
% Greedy by T per CCR minute: Q (100) before P (80).
q_g = mix(2, 4);
p_g = floor((avail - q_g * mix(2, 3)) / mix(1, 3));
used_g = p_g * mix(1, 3) + q_g * mix(2, 3);
t_g = p_g * t_p + q_g * t_q;
fprintf('%.10g\n', q_g);
fprintf('%.10g\n', p_g);
fprintf('%.10g\n', used_g);
fprintf('%.10g\n', avail - used_g);
fprintf('%.10g\n', t_g);
fprintf('%.10g\n', mix(1, 4) - p_g);
fprintf('%.10g\n', mix(2, 4) - q_g);
% Greedy by T per unit: P (360) before Q (260).
p_u = mix(1, 4);
q_u = floor((avail - p_u * mix(1, 3)) / mix(2, 3));
used_u = p_u * mix(1, 3) + q_u * mix(2, 3);
t_u = p_u * t_p + q_u * t_q;
fprintf('%.10g\n', p_u);
fprintf('%.10g\n', q_u);
fprintf('%.10g\n', used_u);
fprintf('%.10g\n', avail - used_u);
fprintf('%.10g\n', t_u);
fprintf('%.10g\n', mix(1, 4) - p_u);
fprintf('%.10g\n', mix(2, 4) - q_u);
% Complete enumeration of the integer optimum.
best_t = -1;
best_p = 0;
best_q = 0;
for p = 0:70
    for q = 0:90
        if p * mix(1, 3) + q * mix(2, 3) <= avail
            t_cand = p * t_p + q * t_q;
            if t_cand > best_t
                best_t = t_cand;
                best_p = p;
                best_q = q;
            end
        end
    end
end
used_best = best_p * mix(1, 3) + best_q * mix(2, 3);
p_frac = (avail - mix(2, 4) * mix(2, 3)) / mix(1, 3);
lp_bound = mix(2, 4) * t_q + p_frac * t_p;
fprintf('%.10g\n', t_g - t_u);
fprintf('%.10g\n', (t_g - t_u) / t_u);
fprintf('%.10g\n', best_p);
fprintf('%.10g\n', best_q);
fprintf('%.10g\n', best_t);
fprintf('%.10g\n', used_best);
fprintf('%.10g\n', lp_bound);
fprintf('%.10g\n', lp_bound - best_t);

% Sweeps.
demands = [80 100 110 120 140];
thr_100 = 0;
for i = 1:5
    thr_s = demands(i);
    if ccr_cap < thr_s
        thr_s = ccr_cap;
    end
    if demands(i) == 100
        thr_100 = thr_s;
    end
    fprintf('%.10g\n', thr_s);
    fprintf('%.10g\n', thr_s * t_unit - oe);
end
ccr_procs = [5.0 4.5 4.0 3.9 3.6 3.0];
for i = 1:6
    cap_s = avail / ccr_procs(i);
    thr_s = cap_s;
    if demand < thr_s
        thr_s = demand;
    end
    fprintf('%.10g\n', cap_s);
    fprintf('%.10g\n', thr_s);
end
buffers = [90 135 180 225 270 360];
for i = 1:6
    fprintf('%.10g\n', 1 - 60 / buffers(i));
    fprintf('%.10g\n', buffers(i) / proc(ccr));
end
oes = [12000 18000 24000 34000];
for i = 1:4
    fprintf('%.10g\n', t_day - oes(i));
end

% Boundaries and identities.
fprintf('%.10g\n', t_unit - (price - tvc));
fprintf('%.10g\n', np_day - (t_day - oe));
fprintf('%.10g\n', last_finish - total_units * proc(ccr));
fprintf('%.10g\n', first_release + c_buffer);
fprintf('%.10g\n', pen1 + remaining(1) / c_buffer - 1);
fprintf('%.10g\n', used_g + (avail - used_g) - avail);
fprintf('%.10g\n', t_g - (48 * 360 + 90 * 260));
fprintf('%.10g\n', np_e - np_day - delta_e);
fprintf('%.10g\n', thr_100 - 100);
fprintf('%.10g\n', ccr_cap * proc(ccr) - avail);
fprintf('%.10g\n', counts(1) + counts(2) + counts(3) - 6);
fprintf('%.10g\n', min_slack - 22.5);
