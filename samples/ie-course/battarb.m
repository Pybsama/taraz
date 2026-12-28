% Industrial battery dispatch: price arbitrage
% plus peak shaving under a contracted grid
% capacity, sized and priced by exact dynamic
% programming -- when does the battery earn,
% how large should it be, and what capital
% cost can its daily saving carry?
%
% Model.  One plant, T = 24 hourly steps.
% Load L(t) kW and energy price p(t) per kWh
% are given.  A battery of capacity E kWh and
% power Pw kW (stored-energy rate) holds
% state of charge on a grid of delta = 20 kWh;
% each hour it moves ds grid steps, |ds| delta
% <= Pw, staying inside [0, E].  Charging
% ds > 0 draws ds delta / eta from the grid;
% discharging ds < 0 delivers |ds| delta eta
% to the plant (eta = 0.9 each way).  Grid
% import is therefore
%   g(t) = L(t) + ds delta / eta   (ds > 0)
%   g(t) = L(t) + ds delta eta     (ds < 0)
% and must satisfy 0 <= g(t) <= cap, where cap
% is the contracted grid capacity, chosen from
% the menu peak - (0:10:100) kW (contracts in
% 10 kW blocks) and charged D per kW-day.
% Operating cost is sum_t p(t) g(t) plus a
% degradation charge w per kWh of stored
% throughput |ds| delta.  The day is cyclic:
% initial SOC is the largest grid point at or
% below E/2 and terminal SOC must equal it, so
% no saving is borrowed from tomorrow.  For a
% fixed cap the dispatch is solved exactly by
% backward DP over (hour, SOC grid); the cap
% menu is then enumerated.  Baselines: no
% battery (cap = peak load), and a greedy rule
% (charge full when p <= 0.060, discharge full
% when p >= 0.110, restore initial SOC over
% the last three hours, cap = its own peak).
% Inverse design: smallest capacity on the
% grid 300:20:400 kWh whose optimal daily
% saving reaches 50; the degradation price at
% which the saving vanishes on the grid
% 0:0.01:0.10; and the capital cost per kWh
% that the base saving repays in five years.
% Out of scope: forecast error, sub-hourly
% peaks, export, reserve markets, calendar
% ageing and depth-of-discharge-dependent
% degradation; every number is the perfect-
% foresight deterministic day only.
%
% Instance, constructed for this workflow
% (synthetic, seeded, not measured): base load
% / price-milli profiles by block -- hours
% 1-6: 180 kW / 40, 7-10: 340 / 85, 11-16:
% 400 / 55 (midday solar dip), 17-21: 540 /
% 140 (evening peak), 22-24: 280 / 70 -- plus
% seeded jitter, load uniform integer on
% [-30, 30] kW and price uniform integer on
% [-10, 10] milli-units per kWh.  Draws are
% Park-Miller (48271 mod 2147483647) written
% out in the script, seed 20261226, two draws
% per hour in the order load, price, so the
% instance does not depend on the host rand.
% Base battery: E = 400 kWh, Pw = 100 kW,
% eta = 0.9, w = 0.015 per kWh throughput,
% D = 0.6 per kW-day, delta = 20 kWh.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: T, E, Pw, eta, w, D, delta, seed;
%   per hour: load kW, price milli per kWh;
%   no battery: energy kWh, energy cost, peak,
%     demand charge, total;
%   greedy: operating cost, peak, demand
%     charge, total, throughput, final SOC,
%     saving, saving percent;
%   cap menu rows: cap, operating cost (-1 if
%     infeasible), total (-1 if infeasible);
%   optimal: cap, operating cost, demand
%     charge, total, saving, saving percent,
%     throughput, grid charge kWh, delivered
%     discharge kWh, equivalent full cycles
%     (discharged stored energy / E), min SOC,
%     max SOC, final SOC;
%   optimal trajectory per hour: SOC at hour
%     start, stored-energy change, grid import;
%   capacity sweep E in [0 100 200 300 400
%     600 800]: E, total, cap, saving, saving
%     percent;
%   efficiency sweep eta in [0.8 0.85 0.9 0.95
%     1]: eta, total, cap, saving;
%   power sweep Pw in [40 80 100 120 160]:
%     Pw, total, cap, saving;
%   degradation sweep w in 0:0.01:0.10: w,
%     total, cap, saving;
%   demand-charge sweep D in [0 0.3 0.6 1.2]:
%     D, no-battery total, total, cap, saving;
%   inverse capacity: target saving, smallest
%     E on 300:20:400 reaching it, saving
%     there, saving one grid step below;
%   degradation threshold: first w on
%     0:0.01:0.10 with saving <= 0.001, saving
%     there, saving one grid step below;
%   capital: assumed capex per kWh, payback
%     days, payback years, largest capex per
%     kWh repaid within five years (1825 days).

T = 24;
E = 400;
Pw = 100;
eta = 0.9;
w = 0.015;
D = 0.6;
delta = 20;
seed = 20261226;

fprintf('%.10g\n', T);
fprintf('%.10g\n', E);
fprintf('%.10g\n', Pw);
fprintf('%.10g\n', eta);
fprintf('%.10g\n', w);
fprintf('%.10g\n', D);
fprintf('%.10g\n', delta);
fprintf('%.10g\n', seed);

% --- seeded synthetic instance -----------------
state = seed;
L = zeros(1, T);
pmilli = zeros(1, T);
for t = 1:T
    if t <= 6
        bl = 180; bp = 40;
    elseif t <= 10
        bl = 340; bp = 85;
    elseif t <= 16
        bl = 400; bp = 55;
    elseif t <= 21
        bl = 540; bp = 140;
    else
        bl = 280; bp = 70;
    end
    state = mod(48271 * state, 2147483647);
    L(t) = bl + floor(61 * state / 2147483647) - 30;
    state = mod(48271 * state, 2147483647);
    pmilli(t) = bp + floor(21 * state / 2147483647) - 10;
    fprintf('%.10g\n', L(t));
    fprintf('%.10g\n', pmilli(t));
end
price = pmilli / 1000;
peak = max(L);
caps = peak - (0:10:100);

% --- no battery --------------------------------
base_energy = sum(L);
base_ecost = sum(price .* L);
base_total = base_ecost + D * peak;
fprintf('%.10g\n', base_energy);
fprintf('%.10g\n', base_ecost);
fprintf('%.10g\n', peak);
fprintf('%.10g\n', D * peak);
fprintf('%.10g\n', base_total);

% --- greedy rule -------------------------------
soc0 = floor(E / delta / 2) * delta;
soc = soc0;
g_op = 0;
g_peak = 0;
g_thr = 0;
for t = 1:T
    if t >= T - 2
        ds_kwh = max(-Pw, min(Pw, soc0 - soc));
    elseif price(t) <= 0.060
        ds_kwh = min(Pw, E - soc);
    elseif price(t) >= 0.110
        ds_kwh = -min(Pw, soc);
    else
        ds_kwh = 0;
    end
    if ds_kwh > 0
        g = L(t) + ds_kwh / eta;
    elseif ds_kwh < 0
        g = L(t) + ds_kwh * eta;
    else
        g = L(t);
    end
    g_op = g_op + price(t) * g + w * abs(ds_kwh);
    g_peak = max(g_peak, g);
    g_thr = g_thr + abs(ds_kwh);
    soc = soc + ds_kwh;
end
g_total = g_op + D * g_peak;
fprintf('%.10g\n', g_op);
fprintf('%.10g\n', g_peak);
fprintf('%.10g\n', D * g_peak);
fprintf('%.10g\n', g_total);
fprintf('%.10g\n', g_thr);
fprintf('%.10g\n', soc);
fprintf('%.10g\n', base_total - g_total);
fprintf('%.10g\n', 100 * (base_total - g_total) ...
    / base_total);

% --- cap menu at base parameters ---------------
cap_energy = zeros(1, length(caps));
best_total = 1e100;
best_cap = peak;
best_op = 0;
for k = 1:length(caps)
    r = solve_cap(E, Pw, eta, w, caps(k), ...
        L, price, delta);
    if r(2) > 0
        cap_energy(k) = r(1);
        tot = r(1) + D * caps(k);
        fprintf('%.10g\n', caps(k));
        fprintf('%.10g\n', r(1));
        fprintf('%.10g\n', tot);
        if tot < best_total
            best_total = tot;
            best_cap = caps(k);
            best_op = r(1);
        end
    else
        cap_energy(k) = -1;
        fprintf('%.10g\n', caps(k));
        fprintf('%.10g\n', -1);
        fprintf('%.10g\n', -1);
    end
end

% --- optimal trajectory (forward reconstruction)
Vall = dp_table(E, Pw, eta, w, best_cap, ...
    L, price, delta);
S = E / delta;
step = Pw / delta;
s = floor(S / 2);
traj_soc = zeros(1, T);
traj_ds = zeros(1, T);
traj_g = zeros(1, T);
thr = 0;
charge_grid = 0;
dis_delivered = 0;
dis_stored = 0;
min_soc = s * delta;
max_soc = s * delta;
for t = 1:T
    best_val = 1e100;
    best_ds = 0;
    best_g = L(t);
    for ds = -step:step
        ns = s + ds;
        if ns >= 0 && ns <= S
            d_kwh = ds * delta;
            if ds > 0
                g = L(t) + d_kwh / eta;
            elseif ds < 0
                g = L(t) + d_kwh * eta;
            else
                g = L(t);
            end
            if g >= 0 && g <= best_cap
                val = price(t) * g ...
                    + w * abs(d_kwh) ...
                    + Vall(t + 1, ns + 1);
                if val < best_val
                    best_val = val;
                    best_ds = ds;
                    best_g = g;
                end
            end
        end
    end
    traj_soc(t) = s * delta;
    traj_ds(t) = best_ds * delta;
    traj_g(t) = best_g;
    thr = thr + abs(best_ds * delta);
    if best_ds > 0
        charge_grid = charge_grid ...
            + best_ds * delta / eta;
    elseif best_ds < 0
        dis_delivered = dis_delivered ...
            - best_ds * delta * eta;
        dis_stored = dis_stored - best_ds * delta;
    end
    s = s + best_ds;
    min_soc = min(min_soc, s * delta);
    max_soc = max(max_soc, s * delta);
end
saving = base_total - best_total;
fprintf('%.10g\n', best_cap);
fprintf('%.10g\n', best_op);
fprintf('%.10g\n', D * best_cap);
fprintf('%.10g\n', best_total);
fprintf('%.10g\n', saving);
fprintf('%.10g\n', 100 * saving / base_total);
fprintf('%.10g\n', thr);
fprintf('%.10g\n', charge_grid);
fprintf('%.10g\n', dis_delivered);
fprintf('%.10g\n', dis_stored / E);
fprintf('%.10g\n', min_soc);
fprintf('%.10g\n', max_soc);
fprintf('%.10g\n', s * delta);
for t = 1:T
    fprintf('%.10g\n', traj_soc(t));
    fprintf('%.10g\n', traj_ds(t));
    fprintf('%.10g\n', traj_g(t));
end

% --- capacity sweep ----------------------------
for Ev = [0 100 200 300 400 600 800]
    if Ev == 0
        tot = base_total;
        capv = peak;
    elseif Ev == E
        tot = best_total;
        capv = best_cap;
    else
        r = best_over_caps(Ev, Pw, eta, w, D, ...
            caps, L, price, delta);
        tot = r(1);
        capv = r(2);
    end
    fprintf('%.10g\n', Ev);
    fprintf('%.10g\n', tot);
    fprintf('%.10g\n', capv);
    fprintf('%.10g\n', base_total - tot);
    fprintf('%.10g\n', 100 * (base_total - tot) ...
        / base_total);
end

% --- efficiency sweep --------------------------
for etav = [0.8 0.85 0.9 0.95 1]
    if etav == eta
        tot = best_total;
        capv = best_cap;
    else
        r = best_over_caps(E, Pw, etav, w, D, ...
            caps, L, price, delta);
        tot = r(1);
        capv = r(2);
    end
    fprintf('%.10g\n', etav);
    fprintf('%.10g\n', tot);
    fprintf('%.10g\n', capv);
    fprintf('%.10g\n', base_total - tot);
end

% --- power sweep -------------------------------
for Pwv = [40 80 100 120 160]
    if Pwv == Pw
        tot = best_total;
        capv = best_cap;
    else
        r = best_over_caps(E, Pwv, eta, w, D, ...
            caps, L, price, delta);
        tot = r(1);
        capv = r(2);
    end
    fprintf('%.10g\n', Pwv);
    fprintf('%.10g\n', tot);
    fprintf('%.10g\n', capv);
    fprintf('%.10g\n', base_total - tot);
end

% --- degradation sweep -------------------------
w_grid = 0:0.01:0.10;
w_saving = zeros(1, length(w_grid));
for k = 1:length(w_grid)
    r = best_over_caps(E, Pw, eta, w_grid(k), D, ...
        caps, L, price, delta);
    w_saving(k) = base_total - r(1);
    fprintf('%.10g\n', w_grid(k));
    fprintf('%.10g\n', r(1));
    fprintf('%.10g\n', r(2));
    fprintf('%.10g\n', w_saving(k));
end

% --- demand-charge sweep (cap energies reused) -
for Dv = [0 0.3 0.6 1.2]
    tot = 1e100;
    capv = peak;
    for k = 1:length(caps)
        if cap_energy(k) >= 0
            val = cap_energy(k) + Dv * caps(k);
            if val < tot
                tot = val;
                capv = caps(k);
            end
        end
    end
    btot = base_ecost + Dv * peak;
    fprintf('%.10g\n', Dv);
    fprintf('%.10g\n', btot);
    fprintf('%.10g\n', tot);
    fprintf('%.10g\n', capv);
    fprintf('%.10g\n', btot - tot);
end

% --- inverse capacity for a saving target ------
target = 50;
e_star = -1;
sav_star = 0;
sav_below = 0;
prev_sav = 0;
for Ev = 300:20:400
    if Ev == E
        tot = best_total;
    else
        r = best_over_caps(Ev, Pw, eta, w, D, ...
            caps, L, price, delta);
        tot = r(1);
    end
    sav = base_total - tot;
    if e_star < 0 && sav >= target
        e_star = Ev;
        sav_star = sav;
        sav_below = prev_sav;
    end
    prev_sav = sav;
end
fprintf('%.10g\n', target);
fprintf('%.10g\n', e_star);
fprintf('%.10g\n', sav_star);
fprintf('%.10g\n', sav_below);

% --- degradation threshold ---------------------
w_star = -1;
wsav_star = 0;
wsav_below = 0;
for k = 1:length(w_grid)
    if w_star < 0 && w_saving(k) <= 0.001
        w_star = w_grid(k);
        wsav_star = w_saving(k);
        if k > 1
            wsav_below = w_saving(k - 1);
        end
    end
end
fprintf('%.10g\n', w_star);
fprintf('%.10g\n', wsav_star);
fprintf('%.10g\n', wsav_below);

% --- capital payback ---------------------------
capex = 250;
fprintf('%.10g\n', capex);
fprintf('%.10g\n', capex * E / saving);
fprintf('%.10g\n', capex * E / saving / 365);
fprintf('%.10g\n', saving * 1825 / E);

function Vall = dp_table(E, Pw, eta, w, cap, ...
        L, price, delta)
    % Backward DP over (hour, SOC grid):
    % Vall(t, s+1) is the least operating cost
    % from hour t at SOC s*delta to the cyclic
    % terminal SOC.  Vectorised over SOC for
    % each stored-energy step ds.
    T = length(L);
    S = E / delta;
    step = Pw / delta;
    Vall = 1e100 * ones(T + 1, S + 1);
    Vall(T + 1, floor(S / 2) + 1) = 0;
    for t = T:-1:1
        M = 1e100 * ones(S + 1, 2 * step + 1);
        for ds = -step:step
            d_kwh = ds * delta;
            if ds > 0
                g = L(t) + d_kwh / eta;
            elseif ds < 0
                g = L(t) + d_kwh * eta;
            else
                g = L(t);
            end
            if g >= 0 && g <= cap
                c = price(t) * g + w * abs(d_kwh);
                if ds >= 0
                    M(1:S - ds + 1, ds + step + 1) ...
                        = c + Vall(t + 1, ...
                        ds + 1:S + 1)';
                else
                    M(1 - ds:S + 1, ds + step + 1) ...
                        = c + Vall(t + 1, ...
                        1:S + ds + 1)';
                end
            end
        end
        Vall(t, :) = min(M, [], 2)';
    end
end

function r = solve_cap(E, Pw, eta, w, cap, ...
        L, price, delta)
    % [operating cost, feasible flag] at one cap.
    Vall = dp_table(E, Pw, eta, w, cap, ...
        L, price, delta);
    S = E / delta;
    op = Vall(1, floor(S / 2) + 1);
    if op < 1e99
        r = [op 1];
    else
        r = [-1 0];
    end
end

function r = best_over_caps(E, Pw, eta, w, D, ...
        caps, L, price, delta)
    % [total, cap, operating cost] minimised
    % over the contracted-capacity menu.
    tot = 1e100;
    capv = caps(1);
    opv = 0;
    for k = 1:length(caps)
        s = solve_cap(E, Pw, eta, w, caps(k), ...
            L, price, delta);
        if s(2) > 0
            val = s(1) + D * caps(k);
            if val < tot
                tot = val;
                capv = caps(k);
                opv = s(1);
            end
        end
    end
    r = [tot capv opv];
end
