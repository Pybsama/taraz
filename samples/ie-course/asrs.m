% AS/RS crane travel, single- and dual-command cycles
% (Bozer-White travel-time model): one aisle of an
% automated storage/retrieval system, rack length L
% and height H, a stacker crane that moves
% horizontally and vertically at the same time
% (Chebyshev travel), randomized storage, input/output
% point at the lower-left corner.  How long are the
% single-command cycle (store or retrieve one load)
% and the dual-command cycle (store one load and
% retrieve another in one tour), how much does
% interleaving the two save, what rack shape
% minimises travel at fixed rack area, where do the
% two crane axes swap the bottleneck, and how many
% aisles does a given load rate need?
%
% The course set had layout by quadratic assignment
% (qaplayout.m), cell formation (cellform.m), line
% balancing (linebalance.m and uline.m) and vehicle
% routing (vrp.m, vrp2opt.m, vrptw.m), but no
% warehousing travel model: nowhere does a crane
% travel to a random rack location, nowhere are
% single- and dual-command cycles compared, and
% nowhere is rack shape optimised.  This workflow
% is the absent one.
%
% Instance, constructed for this workflow (synthetic,
% not measured from a real warehouse): L = 120 m,
% H = 24 m, horizontal speed vh = 3 m/s, vertical
% speed vv = 0.8 m/s, pick-or-deposit handling time
% t_h = 5 s per event, demand = 240 loads/hour
% (stores plus retrievals), utilisation cap
% util_cap = 0.85 for aisle sizing, a discrete rack
% of nx = 60 bays by ny = 12 levels (2 m by 2 m
% cells, one rack face), and axis accelerations
% ah = 0.5 m/s^2 and av = 0.3 m/s^2 for the last
% block.  A single-command (SC) cycle handles one
% load with two handling events (pick at the I/O
% point, deposit at the rack, or the reverse); a
% dual-command (DC) cycle handles two loads with
% four handling events.  The crane dwells at the
% I/O point between cycles.
%
% Model.  A random location has horizontal travel
% time A uniform on [0, a], a = L/vh, and vertical
% travel time B uniform on [0, c], c = H/vv,
% independent; one-way travel is max(A, B) because
% the axes move simultaneously.  With T = max(a, c)
% and shape factor b = min(a, c)/max(a, c) in [0, 1]
% (b = 1 is square-in-time), the Bozer-White means
% are
%   E[one-way]  = (T/2)*(1 + b^2/3),
%   E[between]  = T*(1/3 + b^2/6 - b^3/30),
%   E[SC travel] = T*(1 + b^2/3),
%   E[DC travel] = T*(4/3 + b^2/2 - b^3/30),
% where E[between] is the mean Chebyshev travel
% between two independent random locations, so DC
% travel is two one-way legs plus the between leg.
% At b = 1 these are 2T/3, 7T/15, 4T/3 and 9T/5;
% at b = 0 (a line rack) T/2, T/3, T and 4T/3.
% DC always beats two SC cycles on travel, by the
% factor E[DC]/(2*E[SC]) printed below, but the
% saving per load is diluted by handling time,
% which is the same two events per load either way.
%
% At fixed rack area S = L*H (fixed storage
% capacity at fixed cell size) and fixed speeds,
% both E[SC] and E[DC] are minimised exactly at
% square-in-time, a = c, i.e. L* = sqrt(S*vh/vv) and
% H* = sqrt(S*vv/vh); any other aspect ratio pays
% the penalties printed in the fixed-area sweep.
% The axis bottleneck swaps where a = c: raising vh
% past vh_star = L*vv/H (or vv past vv_star =
% H*vh/L) leaves the other axis setting T, and
% travel tends to the one-axis limits printed below
% instead of to zero: a faster crane on one axis
% alone cannot beat the slow axis.
%
% One-way travel M = max(A, B) has distribution
% F(m) = m^2/(a*c) for m <= min(a, c) and
% F(m) = m/T for min(a, c) <= m <= T, so its
% p-quantile is T*sqrt(p*b) for p <= b and T*p for
% p >= b; E[M^2] = T^2*(1/3 + b^3/6).  The
% horizontal axis is the binding one with
% probability 1 - b/2 when a >= c.  The discrete
% block replaces the continuous rack by cell
% centres and enumerates exactly (difference counts
% aggregated), so the continuous formulas are
% checked against the finite rack they approximate.
% The last block prices acceleration on single
% trips: an axis covering distance d with speed v
% and acceleration acc takes d/v + v/acc if
% d >= v^2/acc (trapezoidal profile) and
% 2*sqrt(d/acc) if d < v^2/acc (triangular
% profile); constant-speed travel understates
% short trips most.
%
% Blocks printed, in order, one value per line, %.10g:
%   header: L, H, vh, vv, t_h, demand, a, c, T, b,
%     E one-way, E between, SC travel, DC travel,
%     SC cycle, DC cycle, SC time per load, DC time
%     per load, SC throughput per aisle, DC
%     throughput per aisle, per-load saving percent,
%     throughput gain percent, aisles needed SC,
%     aisles needed DC, utilisation SC at that many
%     aisles, utilisation DC;
%   shape sweep at fixed T = 40, b in [0 0.1 0.25
%     0.5 0.75 0.9 1]: b, E one-way, E between, SC
%     travel, DC travel, DC/(2 SC), travel saving
%     per load percent, P(horizontal axis binds);
%   fixed area S = L*H: S, L*, H*, T*, SC minimum,
%     DC minimum, current SC penalty percent,
%     current DC penalty percent; then aspect ratio
%     r = L/L* in [0.25 0.5 0.75 1 1.5 2 4]: r, L, H,
%     a, c, T, b, SC travel, DC travel, SC penalty
%     percent, DC penalty percent;
%   speed sweeps, vh in [1.5 2 3 4 6 10] at vv = 0.8
%     then vv in [0.3 0.45 0.6 0.8 1.2 2] at vh = 3:
%     speed, a, c, T, b, SC travel, DC travel, DC
%     throughput; then vh_star, vv_star, SC limit as
%     vh grows without bound, DC limit, SC limit as
%     vv grows without bound, DC limit;
%   travel-time distribution at the base instance:
%     Var one-way, sd one-way, coefficient of
%     variation, E[one-way^2], Var between, sd
%     between, P(horizontal binds); then p in [0.5
%     0.8 0.9 0.95 0.99]: p, one-way quantile, SC
%     travel quantile;
%   handling sweep, t_h in [0 2 5 10 20 40]: t_h, SC
%     cycle, DC cycle, SC throughput, DC
%     throughput, throughput gain percent, per-load
%     saving percent; then t_h where the per-load
%     saving is exactly 25 percent, t_h where it is
%     exactly 10 percent;
%   aisle sizing, demand in [60 120 180 240 360
%     480] loads/hour: demand, aisles SC, aisles DC,
%     utilisation SC, utilisation DC, spare SC
%     capacity, spare DC capacity; then dual-command
%     share phi in [0 0.25 0.5 0.75 1] (fraction of
%     loads handled in DC cycles) at demand 240:
%     phi, time per load, throughput per aisle,
%     aisles needed, utilisation; then util_cap,
%     largest demand 3 aisles serve at the cap under
%     SC, under DC;
%   discrete rack: nx, ny, locations, bay width,
%     level height, E one-way discrete, E between
%     discrete, SC discrete, DC discrete, continuous
%     error percent one-way, between, SC, DC; then
%     grids (nx, ny) in [(15,3) (30,6) (60,12)
%     (120,24)]: nx, ny, E one-way, E between,
%     error percent one-way, error percent between;
%   acceleration, points (x, y) in [(120,24) (60,12)
%     (30,6) (10,4) (4,1)]: x, y, horizontal time
%     constant speed, vertical time constant speed,
%     trip constant speed, horizontal time with
%     acceleration, vertical time with acceleration,
%     trip with acceleration, penalty percent; then
%     horizontal threshold distance vh^2/ah, vertical
%     threshold vv^2/av, horizontal time penalty
%     vh/ah, vertical time penalty vv/av.

L = 120;
H = 24;
vh = 3;
vv = 0.8;
t_h = 5;
demand = 240;
util_cap = 0.85;
nx = 60;
ny = 12;
ah = 0.5;
av = 0.3;

a = L / vh;
c = H / vv;
T = max(a, c);
b = min(a, c) / T;
e_one = eone(T, b);
e_bet = ebet(T, b);
sc_trav = esc(T, b);
dc_trav = edc(T, b);
sc_cyc = sc_trav + 2 * t_h;
dc_cyc = dc_trav + 4 * t_h;
sc_thr = 3600 / sc_cyc;
dc_thr = 7200 / dc_cyc;
n_sc = ceil(demand / sc_thr);
n_dc = ceil(demand / dc_thr);

fprintf('%.10g\n', L);
fprintf('%.10g\n', H);
fprintf('%.10g\n', vh);
fprintf('%.10g\n', vv);
fprintf('%.10g\n', t_h);
fprintf('%.10g\n', demand);
fprintf('%.10g\n', a);
fprintf('%.10g\n', c);
fprintf('%.10g\n', T);
fprintf('%.10g\n', b);
fprintf('%.10g\n', e_one);
fprintf('%.10g\n', e_bet);
fprintf('%.10g\n', sc_trav);
fprintf('%.10g\n', dc_trav);
fprintf('%.10g\n', sc_cyc);
fprintf('%.10g\n', dc_cyc);
fprintf('%.10g\n', sc_cyc);
fprintf('%.10g\n', dc_cyc / 2);
fprintf('%.10g\n', sc_thr);
fprintf('%.10g\n', dc_thr);
fprintf('%.10g\n', 100 * (1 - (dc_cyc / 2) / sc_cyc));
fprintf('%.10g\n', 100 * (dc_thr / sc_thr - 1));
fprintf('%.10g\n', n_sc);
fprintf('%.10g\n', n_dc);
fprintf('%.10g\n', demand / (n_sc * sc_thr));
fprintf('%.10g\n', demand / (n_dc * dc_thr));

% Shape sweep at fixed T: b = 1 square-in-time,
% b = 0 a line rack.
bs = [0 0.1 0.25 0.5 0.75 0.9 1];
for i = 1:7
    bb = bs(i);
    sc = esc(40, bb);
    dc = edc(40, bb);
    fprintf('%.10g\n', bb);
    fprintf('%.10g\n', eone(40, bb));
    fprintf('%.10g\n', ebet(40, bb));
    fprintf('%.10g\n', sc);
    fprintf('%.10g\n', dc);
    fprintf('%.10g\n', dc / (2 * sc));
    fprintf('%.10g\n', 100 * (1 - dc / (2 * sc)));
    fprintf('%.10g\n', 1 - bb / 2);
end

% Fixed rack area: square-in-time is the optimum.
S = L * H;
l_star = sqrt(S * vh / vv);
h_star = sqrt(S * vv / vh);
t_star = l_star / vh;
sc_min = esc(t_star, 1);
dc_min = edc(t_star, 1);
fprintf('%.10g\n', S);
fprintf('%.10g\n', l_star);
fprintf('%.10g\n', h_star);
fprintf('%.10g\n', t_star);
fprintf('%.10g\n', sc_min);
fprintf('%.10g\n', dc_min);
fprintf('%.10g\n', 100 * (sc_trav / sc_min - 1));
fprintf('%.10g\n', 100 * (dc_trav / dc_min - 1));
rs = [0.25 0.5 0.75 1 1.5 2 4];
for i = 1:7
    r = rs(i);
    ll = r * l_star;
    hh = S / ll;
    aa = ll / vh;
    cc = hh / vv;
    tt = max(aa, cc);
    bb = min(aa, cc) / tt;
    sc = esc(tt, bb);
    dc = edc(tt, bb);
    fprintf('%.10g\n', r);
    fprintf('%.10g\n', ll);
    fprintf('%.10g\n', hh);
    fprintf('%.10g\n', aa);
    fprintf('%.10g\n', cc);
    fprintf('%.10g\n', tt);
    fprintf('%.10g\n', bb);
    fprintf('%.10g\n', sc);
    fprintf('%.10g\n', dc);
    fprintf('%.10g\n', 100 * (sc / sc_min - 1));
    fprintf('%.10g\n', 100 * (dc / dc_min - 1));
end

% Speed sweeps: past the swap point the other axis
% sets T and returns diminish to a hard limit.
vhs = [1.5 2 3 4 6 10];
for i = 1:6
    aa = L / vhs(i);
    tt = max(aa, c);
    bb = min(aa, c) / tt;
    dc = edc(tt, bb);
    fprintf('%.10g\n', vhs(i));
    fprintf('%.10g\n', aa);
    fprintf('%.10g\n', c);
    fprintf('%.10g\n', tt);
    fprintf('%.10g\n', bb);
    fprintf('%.10g\n', esc(tt, bb));
    fprintf('%.10g\n', dc);
    fprintf('%.10g\n', 7200 / (dc + 4 * t_h));
end
vvs = [0.3 0.45 0.6 0.8 1.2 2];
for i = 1:6
    cc = H / vvs(i);
    tt = max(a, cc);
    bb = min(a, cc) / tt;
    dc = edc(tt, bb);
    fprintf('%.10g\n', vvs(i));
    fprintf('%.10g\n', a);
    fprintf('%.10g\n', cc);
    fprintf('%.10g\n', tt);
    fprintf('%.10g\n', bb);
    fprintf('%.10g\n', esc(tt, bb));
    fprintf('%.10g\n', dc);
    fprintf('%.10g\n', 7200 / (dc + 4 * t_h));
end
fprintf('%.10g\n', L * vv / H);
fprintf('%.10g\n', H * vh / L);
fprintf('%.10g\n', esc(c, 0));
fprintf('%.10g\n', edc(c, 0));
fprintf('%.10g\n', esc(a, 0));
fprintf('%.10g\n', edc(a, 0));

% One-way travel distribution at the base instance.
e2_one = T ^ 2 * (1 / 3 + b ^ 3 / 6);
var_one = e2_one - e_one ^ 2;
var_bet = T ^ 2 * (-b ^ 6 / 900 + b ^ 5 / 90 ...
    - 11 * b ^ 4 / 180 + 7 * b ^ 3 / 45 ...
    - b ^ 2 / 9 + 1 / 18);
fprintf('%.10g\n', var_one);
fprintf('%.10g\n', sqrt(var_one));
fprintf('%.10g\n', sqrt(var_one) / e_one);
fprintf('%.10g\n', e2_one);
fprintf('%.10g\n', var_bet);
fprintf('%.10g\n', sqrt(var_bet));
fprintf('%.10g\n', 1 - b / 2);
ps = [0.5 0.8 0.9 0.95 0.99];
for i = 1:5
    p = ps(i);
    if p <= b
        q = T * sqrt(p * b);
    else
        q = T * p;
    end
    fprintf('%.10g\n', p);
    fprintf('%.10g\n', q);
    fprintf('%.10g\n', 2 * q);
end

% Handling dilutes the dual-command saving.
ths = [0 2 5 10 20 40];
for i = 1:6
    th = ths(i);
    scc = sc_trav + 2 * th;
    dcc = dc_trav + 4 * th;
    fprintf('%.10g\n', th);
    fprintf('%.10g\n', scc);
    fprintf('%.10g\n', dcc);
    fprintf('%.10g\n', 3600 / scc);
    fprintf('%.10g\n', 7200 / dcc);
    fprintf('%.10g\n', 100 * ((7200 / dcc) ...
        / (3600 / scc) - 1));
    fprintf('%.10g\n', 100 * (1 - (dcc / 2) / scc));
end
% Saving per load = (sc_trav - dc_trav/2) /
% (sc_trav + 2 t_h); solve for t_h at 25 and 10
% percent.
gap = sc_trav - dc_trav / 2;
fprintf('%.10g\n', (gap / 0.25 - sc_trav) / 2);
fprintf('%.10g\n', (gap / 0.10 - sc_trav) / 2);

% Aisle sizing against demand.
dems = [60 120 180 240 360 480];
for i = 1:6
    d = dems(i);
    ns = ceil(d / sc_thr);
    nd = ceil(d / dc_thr);
    fprintf('%.10g\n', d);
    fprintf('%.10g\n', ns);
    fprintf('%.10g\n', nd);
    fprintf('%.10g\n', d / (ns * sc_thr));
    fprintf('%.10g\n', d / (nd * dc_thr));
    fprintf('%.10g\n', ns * sc_thr - d);
    fprintf('%.10g\n', nd * dc_thr - d);
end
phis = [0 0.25 0.5 0.75 1];
for i = 1:5
    phi = phis(i);
    per_load = (1 - phi) * sc_cyc + phi * dc_cyc / 2;
    thr = 3600 / per_load;
    nn = ceil(demand / thr);
    fprintf('%.10g\n', phi);
    fprintf('%.10g\n', per_load);
    fprintf('%.10g\n', thr);
    fprintf('%.10g\n', nn);
    fprintf('%.10g\n', demand / (nn * thr));
end
fprintf('%.10g\n', util_cap);
fprintf('%.10g\n', 3 * util_cap * sc_thr);
fprintf('%.10g\n', 3 * util_cap * dc_thr);

% Discrete rack of cell centres, exact enumeration
% with difference counts aggregated; ordered pairs
% with replacement, the continuous analogue.
disc = disc_stats(nx, ny, L, H, vh, vv);
e_one_d = disc(1);
e_bet_d = disc(2);
sc_d = 2 * e_one_d;
dc_d = 2 * e_one_d + e_bet_d;
fprintf('%.10g\n', nx);
fprintf('%.10g\n', ny);
fprintf('%.10g\n', nx * ny);
fprintf('%.10g\n', L / nx);
fprintf('%.10g\n', H / ny);
fprintf('%.10g\n', e_one_d);
fprintf('%.10g\n', e_bet_d);
fprintf('%.10g\n', sc_d);
fprintf('%.10g\n', dc_d);
fprintf('%.10g\n', 100 * (e_one / e_one_d - 1));
fprintf('%.10g\n', 100 * (e_bet / e_bet_d - 1));
fprintf('%.10g\n', 100 * (sc_trav / sc_d - 1));
fprintf('%.10g\n', 100 * (dc_trav / dc_d - 1));
gnx = [15 30 60 120];
gny = [3 6 12 24];
for i = 1:4
    g = disc_stats(gnx(i), gny(i), L, H, vh, vv);
    fprintf('%.10g\n', gnx(i));
    fprintf('%.10g\n', gny(i));
    fprintf('%.10g\n', g(1));
    fprintf('%.10g\n', g(2));
    fprintf('%.10g\n', 100 * (e_one / g(1) - 1));
    fprintf('%.10g\n', 100 * (e_bet / g(2) - 1));
end

% Acceleration on single trips.
xs = [120 60 30 10 4];
ys = [24 12 6 4 1];
for i = 1:5
    x = xs(i);
    y = ys(i);
    th_c = x / vh;
    tv_c = y / vv;
    t_const = max(th_c, tv_c);
    th_a = axis_time(x, vh, ah);
    tv_a = axis_time(y, vv, av);
    t_acc = max(th_a, tv_a);
    fprintf('%.10g\n', x);
    fprintf('%.10g\n', y);
    fprintf('%.10g\n', th_c);
    fprintf('%.10g\n', tv_c);
    fprintf('%.10g\n', t_const);
    fprintf('%.10g\n', th_a);
    fprintf('%.10g\n', tv_a);
    fprintf('%.10g\n', t_acc);
    fprintf('%.10g\n', 100 * (t_acc / t_const - 1));
end
fprintf('%.10g\n', vh ^ 2 / ah);
fprintf('%.10g\n', vv ^ 2 / av);
fprintf('%.10g\n', vh / ah);
fprintf('%.10g\n', vv / av);

function e = eone(T, b)
    % Mean one-way Chebyshev travel.
    e = (T / 2) * (1 + b ^ 2 / 3);
end

function e = ebet(T, b)
    % Mean Chebyshev travel between two random
    % locations.
    e = T * (1 / 3 + b ^ 2 / 6 - b ^ 3 / 30);
end

function e = esc(T, b)
    % Mean single-command travel.
    e = T * (1 + b ^ 2 / 3);
end

function e = edc(T, b)
    % Mean dual-command travel.
    e = T * (4 / 3 + b ^ 2 / 2 - b ^ 3 / 30);
end

function out = disc_stats(nx, ny, L, H, vh, vv)
    % Exact discrete means over cell centres:
    % one-way from the corner, and between ordered
    % pairs with replacement (difference counts
    % aggregated, so the pair sum is exact).
    bw = L / nx;
    lh = H / ny;
    s1 = 0;
    for i = 1:nx
        for j = 1:ny
            s1 = s1 + max((i - 0.5) * bw / vh, ...
                (j - 0.5) * lh / vv);
        end
    end
    s2 = 0;
    for di = 0:(nx - 1)
        if di == 0
            ci = nx;
        else
            ci = 2 * (nx - di);
        end
        for dj = 0:(ny - 1)
            if dj == 0
                cj = ny;
            else
                cj = 2 * (ny - dj);
            end
            s2 = s2 + ci * cj * max(di * bw / vh, ...
                dj * lh / vv);
        end
    end
    out = [s1 / (nx * ny) s2 / (nx * ny) ^ 2];
end

function t = axis_time(d, v, acc)
    % Trapezoidal if the axis reaches full speed,
    % triangular if it does not.
    if d >= v ^ 2 / acc
        t = d / v + v / acc;
    else
        t = 2 * sqrt(d / acc);
    end
end
