% Milk-run design for inbound logistics: one
% plant, n suppliers, cyclic collection routes
% against direct shipping -- how many routes,
% which suppliers on each, and how often each
% route runs, when transport cost fights cycle
% inventory and truck capacity binds.
%
% Model.  Supplier i consumes (the plant
% consumes from i) d(i) pallets per day at a
% constant rate and stock held at the plant
% from supplier i costs h(i) per pallet-day.
% A route is a set S of suppliers served by
% one cyclic tour from the plant, repeated
% f times per day (f real: f = 0.5 is every
% second day, f = 2 twice a day).  Each trip
% collects d(i)/f pallets at supplier i, so
% plant stock from i saw-tooths between
% d(i)/f and 0 and averages d(i)/(2f).  The
% tour length T(S) is the exact TSP tour from
% the plant through S (Held-Karp over subsets,
% n = 8).  One trip costs F fixed (driver,
% dispatch) plus c per km, so a route costs
% per day
%   C(S, f) = f (F + c T(S)) + H(S) / (2 f),
%   H(S) = sum_{i in S} h(i) d(i),
% subject to the truck capacity
%   D(S) / f <= Q,   D(S) = sum_{i in S} d(i).
% For fixed S the unconstrained minimiser is
% f* = sqrt(H(S) / (2 (F + c T(S)))) -- the
% EOQ square root with the trip cost in place
% of the setup cost -- and the constrained
% optimum is max(f*, D(S)/Q): when capacity
% binds, the truck runs full and frequency is
% set by volume, not by the cost balance.
% Direct shipping is the partition into
% singletons, each with its own optimal f;
% the single milk run is the partition with
% one route.  The design problem is the exact
% set partition minimising total daily cost,
% solved by DP over the 2^n subsets with the
% closed-form route cost above.  A practical
% variant restricts f to a timetable menu
% [1/5 1/3 1/2 2/3 1 3/2 2 3] trips per day
% (weekly to thrice-daily), capacity still
% enforced, and re-optimises the partition.
% Out of scope: demand variability and safety
% stock, time windows, driver shift length,
% empty-container backhaul, and supplier-side
% finished-goods stock; every number is the
% deterministic cycle-stock trade-off only.
%
% Instance, constructed for this workflow
% (synthetic, seeded, not measured): n = 8
% suppliers around the plant at the origin,
% angle uniform on [0, 2 pi), radius uniform
% on [10, 40] km, d(i) uniform on [1, 4]
% pallets/day, h(i) uniform on [10, 25] per
% pallet-day (valuable parts).  Draws are
% Park-Miller (48271 mod 2147483647) written
% out in the script, seed 20261226, four draws
% per supplier in the order angle, radius,
% demand, holding cost, so the instance does
% not depend on the host rand.  Base economics:
% F = 80 per trip, c = 1.2 per km, Q = 14
% pallets.
%
% Blocks printed, in order, one value per
% line, %.10g:
%   header: n, F, c, Q, seed;
%   per supplier: x, y, d, h;
%   direct shipping: total cost, trips/day,
%     km/day, mean cycle stock (pallets), then
%     per supplier optimal f and route cost;
%   single milk run: tour km, f, cost, load
%     per trip, capacity-bound flag (1 if
%     f = D/Q), trips/day, km/day, mean stock;
%   optimal partition: route count, total
%     cost, trips/day, km/day, mean stock, then
%     per route: size, member indices, tour km,
%     f, cost, load per trip, bound flag;
%   timetable-menu optimum: route count, total
%     cost, penalty percent over the continuous
%     optimum, then per route: size, members,
%     f, cost;
%   sensitivity sweeps, each row: parameter
%     value, optimal-partition cost, its route
%     count, single-route cost, direct cost --
%     Q in [8 10 12 14 16 18 24], then F, h and
%     c multipliers each in [0.25 0.5 1 2 4];
%   capacity break-even: first Q on the grid
%     8 : 0.25 : 28 at which one route is
%     optimal, with the optimal-partition and
%     single-route costs there and one grid
%     step below.

n = 8;
F = 80;
c = 1.2;
Q = 14;
seed = 20261226;
menu = [1/5 1/3 1/2 2/3 1 3/2 2 3];

fprintf('%.10g\n', n);
fprintf('%.10g\n', F);
fprintf('%.10g\n', c);
fprintf('%.10g\n', Q);
fprintf('%.10g\n', seed);

% --- seeded synthetic instance -----------------
state = seed;
x = zeros(1, n);
y = zeros(1, n);
d = zeros(1, n);
h = zeros(1, n);
for i = 1:n
    state = mod(48271 * state, 2147483647);
    ang = 2 * pi * state / 2147483647;
    state = mod(48271 * state, 2147483647);
    rad = 10 + 30 * state / 2147483647;
    state = mod(48271 * state, 2147483647);
    d(i) = 1 + 3 * state / 2147483647;
    state = mod(48271 * state, 2147483647);
    h(i) = 10 + 15 * state / 2147483647;
    x(i) = rad * cos(ang);
    y(i) = rad * sin(ang);
    fprintf('%.10g\n', x(i));
    fprintf('%.10g\n', y(i));
    fprintf('%.10g\n', d(i));
    fprintf('%.10g\n', h(i));
end

% --- distances and subset aggregates -----------
r = sqrt(x.^2 + y.^2);
dmat = zeros(n, n);
for i = 1:n
    for j = 1:n
        dmat(i, j) = sqrt((x(i) - x(j))^2 ...
            + (y(i) - y(j))^2);
    end
end
nmask = 2^n;
Dsub = zeros(1, nmask);
Hsub = zeros(1, nmask);
for mask = 1:nmask - 1
    for i = 1:n
        if bitand(mask, 2^(i - 1)) > 0
            Dsub(mask + 1) = Dsub(mask + 1) + d(i);
            Hsub(mask + 1) = Hsub(mask + 1) ...
                + h(i) * d(i);
        end
    end
end

% --- exact TSP tour of every subset ------------
% Held-Karp: dp(mask, last) shortest path from
% the plant visiting mask and ending at last.
dp = 1e100 * ones(nmask, n);
for i = 1:n
    dp(2^(i - 1) + 1, i) = r(i);
end
for mask = 1:nmask - 1
    for last = 1:n
        cur = dp(mask + 1, last);
        if cur < 1e99
            for nxt = 1:n
                if bitand(mask, 2^(nxt - 1)) == 0
                    nm = mask + 2^(nxt - 1);
                    val = cur + dmat(last, nxt);
                    if val < dp(nm + 1, nxt)
                        dp(nm + 1, nxt) = val;
                    end
                end
            end
        end
    end
end
Tsub = zeros(1, nmask);
for mask = 1:nmask - 1
    best = 1e100;
    for last = 1:n
        if bitand(mask, 2^(last - 1)) > 0
            best = min(best, dp(mask + 1, last) ...
                + r(last));
        end
    end
    Tsub(mask + 1) = best;
end

full = nmask - 1;

% --- direct shipping: singleton partition ------
dir_cost = 0;
dir_trips = 0;
dir_km = 0;
dir_stock = 0;
dir_f = zeros(1, n);
dir_rc = zeros(1, n);
for i = 1:n
    rc = route_cost(2^(i - 1), F, c, Q, 1, 0, ...
        menu, Tsub, Dsub, Hsub);
    dir_rc(i) = rc(1);
    dir_f(i) = rc(2);
    dir_cost = dir_cost + rc(1);
    dir_trips = dir_trips + rc(2);
    dir_km = dir_km + rc(2) * rc(3);
    dir_stock = dir_stock + d(i) / (2 * rc(2));
end
fprintf('%.10g\n', dir_cost);
fprintf('%.10g\n', dir_trips);
fprintf('%.10g\n', dir_km);
fprintf('%.10g\n', dir_stock);
for i = 1:n
    fprintf('%.10g\n', dir_f(i));
    fprintf('%.10g\n', dir_rc(i));
end

% --- single milk run ---------------------------
rc = route_cost(full, F, c, Q, 1, 0, menu, ...
    Tsub, Dsub, Hsub);
fprintf('%.10g\n', rc(3));
fprintf('%.10g\n', rc(2));
fprintf('%.10g\n', rc(1));
fprintf('%.10g\n', rc(4));
fprintf('%.10g\n', rc(5));
fprintf('%.10g\n', rc(2));
fprintf('%.10g\n', rc(2) * rc(3));
fprintf('%.10g\n', Dsub(full + 1) / (2 * rc(2)));

% --- optimal partition, continuous f -----------
opt = partition(F, c, Q, 1, 0, menu, n, ...
    Tsub, Dsub, Hsub);
print_partition(opt, F, c, Q, 1, 0, menu, n, d, ...
    Tsub, Dsub, Hsub);

% --- optimal partition, timetable menu ---------
mopt = partition(F, c, Q, 1, 1, menu, n, ...
    Tsub, Dsub, Hsub);
fprintf('%.10g\n', mopt(2));
fprintf('%.10g\n', mopt(1));
fprintf('%.10g\n', 100 * (mopt(1) / opt(1) - 1));
for k = 1:mopt(2)
    mask = mopt(2 + k);
    members = mask_members(mask, n);
    rc = route_cost(mask, F, c, Q, 1, 1, menu, ...
        Tsub, Dsub, Hsub);
    fprintf('%.10g\n', length(members));
    for i = 1:length(members)
        fprintf('%.10g\n', members(i));
    end
    fprintf('%.10g\n', rc(2));
    fprintf('%.10g\n', rc(1));
end

% --- sensitivity sweeps ------------------------
for qv = [8 10 12 14 16 18 24]
    sweep_row(qv, F, c, qv, 1, menu, n, full, ...
        Tsub, Dsub, Hsub);
end
for mult = [0.25 0.5 1 2 4]
    sweep_row(mult, F * mult, c, Q, 1, menu, n, ...
        full, Tsub, Dsub, Hsub);
end
for mult = [0.25 0.5 1 2 4]
    sweep_row(mult, F, c, Q, mult, menu, n, ...
        full, Tsub, Dsub, Hsub);
end
for mult = [0.25 0.5 1 2 4]
    sweep_row(mult, F, c * mult, Q, 1, menu, n, ...
        full, Tsub, Dsub, Hsub);
end

% --- capacity break-even for one route ---------
qstar = -1;
prev_opt = 0;
prev_single = 0;
for qv = 8:0.25:28
    p = partition(F, c, qv, 1, 0, menu, n, ...
        Tsub, Dsub, Hsub);
    s = route_cost(full, F, c, qv, 1, 0, menu, ...
        Tsub, Dsub, Hsub);
    if p(2) == 1
        qstar = qv;
        fprintf('%.10g\n', qstar);
        fprintf('%.10g\n', p(1));
        fprintf('%.10g\n', s(1));
        fprintf('%.10g\n', prev_opt);
        fprintf('%.10g\n', prev_single);
        break;
    end
    prev_opt = p(1);
    prev_single = s(1);
end
if qstar < 0
    fprintf('%.10g\n', -1);
    fprintf('%.10g\n', prev_opt);
    fprintf('%.10g\n', prev_single);
    fprintf('%.10g\n', prev_opt);
    fprintf('%.10g\n', prev_single);
end

function rc = route_cost(mask, F, c, Q, hs, ...
        usemenu, menu, Tsub, Dsub, Hsub)
    % [cost, f, tour, load, bound flag] of one
    % route at its optimal frequency; hs scales
    % every holding cost.
    tour = Tsub(mask + 1);
    D = Dsub(mask + 1);
    H = hs * Hsub(mask + 1);
    K = F + c * tour;
    fmin = D / Q;
    if usemenu == 1
        f = menu(end);
        best = 1e100;
        for m = 1:length(menu)
            if menu(m) >= fmin - 1e-12
                val = menu(m) * K + H / (2 * menu(m));
                if val < best
                    best = val;
                    f = menu(m);
                end
            end
        end
    else
        f = max(sqrt(H / (2 * K)), fmin);
    end
    cost = f * K + H / (2 * f);
    bound = 0;
    if abs(f - fmin) <= 1e-9 * max(1, fmin)
        bound = 1;
    end
    rc = [cost f tour D / f bound];
end

function out = partition(F, c, Q, hs, usemenu, ...
        menu, n, Tsub, Dsub, Hsub)
    % Exact set partition by DP over subsets.
    % Returns [total, route count, route masks
    % padded with zeros to length n].
    nmask = 2^n;
    rcost = zeros(1, nmask);
    for mask = 1:nmask - 1
        rc = route_cost(mask, F, c, Q, hs, ...
            usemenu, menu, Tsub, Dsub, Hsub);
        rcost(mask + 1) = rc(1);
    end
    best = 1e100 * ones(1, nmask);
    best(1) = 0;
    choice = zeros(1, nmask);
    for mask = 1:nmask - 1
        lb = 1;
        while bitand(mask, lb) == 0
            lb = lb * 2;
        end
        sub = mask;
        while sub > 0
            if bitand(sub, lb) > 0
                val = rcost(sub + 1) ...
                    + best(mask - sub + 1);
                if val < best(mask + 1)
                    best(mask + 1) = val;
                    choice(mask + 1) = sub;
                end
            end
            sub = bitand(sub - 1, mask);
        end
    end
    masks = zeros(1, n);
    nr = 0;
    mask = nmask - 1;
    while mask > 0
        nr = nr + 1;
        masks(nr) = choice(mask + 1);
        mask = mask - choice(mask + 1);
    end
    out = [best(nmask) nr masks];
end

function members = mask_members(mask, n)
    members = [];
    for i = 1:n
        if bitand(mask, 2^(i - 1)) > 0
            members = [members i];
        end
    end
end

function print_partition(opt, F, c, Q, hs, ...
        usemenu, menu, n, d, Tsub, Dsub, Hsub)
    trips = 0;
    km = 0;
    stock = 0;
    for k = 1:opt(2)
        mask = opt(2 + k);
        rc = route_cost(mask, F, c, Q, hs, ...
            usemenu, menu, Tsub, Dsub, Hsub);
        trips = trips + rc(2);
        km = km + rc(2) * rc(3);
        stock = stock + Dsub(mask + 1) / (2 * rc(2));
    end
    fprintf('%.10g\n', opt(2));
    fprintf('%.10g\n', opt(1));
    fprintf('%.10g\n', trips);
    fprintf('%.10g\n', km);
    fprintf('%.10g\n', stock);
    for k = 1:opt(2)
        mask = opt(2 + k);
        members = mask_members(mask, n);
        rc = route_cost(mask, F, c, Q, hs, ...
            usemenu, menu, Tsub, Dsub, Hsub);
        fprintf('%.10g\n', length(members));
        for i = 1:length(members)
            fprintf('%.10g\n', members(i));
        end
        fprintf('%.10g\n', rc(3));
        fprintf('%.10g\n', rc(2));
        fprintf('%.10g\n', rc(1));
        fprintf('%.10g\n', rc(4));
        fprintf('%.10g\n', rc(5));
    end
end

function sweep_row(param, F, c, Q, hs, menu, n, ...
        full, Tsub, Dsub, Hsub)
    p = partition(F, c, Q, hs, 0, menu, n, ...
        Tsub, Dsub, Hsub);
    s = route_cost(full, F, c, Q, hs, 0, menu, ...
        Tsub, Dsub, Hsub);
    direct = 0;
    for i = 1:n
        rc = route_cost(2^(i - 1), F, c, Q, hs, 0, ...
            menu, Tsub, Dsub, Hsub);
        direct = direct + rc(1);
    end
    fprintf('%.10g\n', param);
    fprintf('%.10g\n', p(1));
    fprintf('%.10g\n', p(2));
    fprintf('%.10g\n', s(1));
    fprintf('%.10g\n', direct);
end
