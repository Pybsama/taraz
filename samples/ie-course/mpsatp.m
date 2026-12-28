% Master production schedule (MPS) with available-to-promise
% (ATP): lot-sizing the MPS three ways, projected available
% balance, discrete and cumulative ATP, sequential customer
% order promising, demand/planning time fences, and a
% rough-cut capacity check of the MPS load.
%
% Why this workflow: mrp.m already explodes a GIVEN MPS
% through a three-level bill of material under LFL / FOQ /
% POQ, and lotsize.m already costs lot-sizing rules on a
% single item. Neither builds the MPS itself from forecast
% plus booked customer orders, and neither promises orders
% against it. ATP is the missing master-scheduling step:
% the MPS says what will be built, ATP says what may still
% be promised, and the two are not the same number.
%
% Model (textbook / APICS definitions, stated once here).
% Horizon T = 10 weeks, one end item. F(t) forecast,
% CO(t) booked customer orders, on hand OH = 60, safety
% stock SS = 20. Demand time fence DTF = week 2, planning
% time fence PTF = week 5. Demand driving the MPS:
%   D(t) = CO(t)            for t <= DTF (inside the fence
%                           only real orders count),
%   D(t) = max(F(t), CO(t)) for t >  DTF.
% Projected available balance, PAB(0) = OH:
%   PAB(t) = PAB(t-1) + MPS(t) - D(t),
% and an MPS receipt is planned in week t whenever PAB(t)
% would otherwise fall below SS. Three lot-sizing rules:
%   1. LFL: receipt = exact net requirement.
%   2. FOQ: receipt = net requirement rounded up to a
%      multiple of the fixed lot 200 (a pack/container
%      size, given, not optimised).
%   3. POQ: receipt covers the net requirement of P = 3
%      weeks (t .. t+P-1) in one lot.
% Policy cost = setups * 500 + 1.2 * sum of weekly PAB.
% Rough-cut capacity: load(t) = 0.8 h/unit * MPS(t) plus
% 8 h setup in any week with MPS(t) > 0, against
% 180 h/week regular capacity. A policy that overloads a
% week is infeasible however cheap its inventory cost is;
% the chosen MPS is the cheapest FEASIBLE policy (FOQ).
%
% ATP on the chosen MPS. Discrete ATP (APICS): the first
% bucket is OH + MPS(1) minus all customer orders until
% the week before the next MPS receipt; a later MPS week t
% carries MPS(t) minus customer orders from t until the
% week before the next MPS receipt; weeks without an MPS
% receipt carry discrete ATP 0. Cumulative ATP (without
% look-ahead): C(0) = OH, C(t) = C(t-1) + MPS(t) - CO(t).
% Cumulative ATP in week 1 exceeds the first discrete
% bucket by exactly week 2's booked orders: promising
% against the cumulative figure inside a bucket steals
% orders already booked later in that bucket, which is
% why promising below consumes discrete buckets only.
%
% Order promising. Six new requests arrive in sequence
% (quantity, due week). A request may consume discrete
% ATP buckets at or before its due week -- the due bucket
% first, then earlier buckets nearest-first -- never a
% later bucket on time. If the on-time buckets fall short
% but the shortfall fits the next future bucket at most
% one week late, the order is accepted split (verdict 2).
% If the shortfall would be more than one week late, the
% order is rejected whole (verdict 0, nothing consumed,
% the next bucket week is reported as the counteroffer).
% Verdict 1 is a full on-time promise. Remaining ATP is
% the sum of unconsumed discrete buckets.
%
% Time fences. Three MPS change requests (+50 in week 1,
% +50 in week 4, +100 in week 9) are judged by zone:
% frozen (t <= DTF, zone 1) rejected outright; slushy
% (DTF < t <= PTF, zone 2) conditional on capacity and
% materials, verdict 2, with any new-lot setup cost
% charged; liquid (t > PTF, zone 3) accepted, verdict 1,
% if capacity allows. Load after the change includes the
% 8 h setup when the week currently has no MPS receipt.
%
% Sections:
%   1. Parameters, forecast / orders / MPS demand rows.
%   2. LFL vs FOQ vs POQ: MPS, PAB, cost split, capacity.
%   3. Chosen (FOQ) load and utilisation rows.
%   4. Discrete ATP and cumulative ATP rows.
%   5. Six order-promising cases, remaining ATP buckets.
%   6. Three time-fence change requests.
%   7. FOQ lot-size sensitivity (100..300): cost against
%      peak load, the feasibility frontier.
%   8. Closing identities.
%
% Printed values, in order, one per line: T; OH; SS; DTF;
% PTF; setup cost; holding rate; FOQ lot; POQ period;
% run hours per unit; setup hours; weekly capacity. Then
% the F, CO and D rows (10 each). Then per policy (LFL,
% FOQ, POQ): MPS row; PAB row; setups; sum PAB; setup
% cost; holding cost; total cost; peak load; total load;
% overload weeks; excess hours; ending PAB. Then chosen
% load row and utilisation row. Then discrete ATP row and
% cumulative ATP row. Then per request: quantity; due
% week; on-time ATP available; promised on time; promised
% late; late / counteroffer week (0 if none); verdict;
% remaining ATP total after. Then remaining ATP bucket
% row. Then per change request: week; delta; zone; load
% before; load after; slack before; added setup cost;
% verdict. Then per lot size in [100 150 200 250 300]:
% lot; setups; total cost; peak load; overload weeks;
% ending PAB. Finally five identities: sum discrete ATP
% - (OH + sum MPS - sum CO); cumulative ATP(T) - sum
% discrete ATP; max PAB recursion residual (chosen);
% promised total + remaining ATP - initial ATP; (sum MPS
% - sum D) - (ending PAB - OH), all for the chosen MPS.

T = 10;
F = [80 90 100 110 120 130 120 110 100 90];
CO = [95 85 70 60 45 30 15 5 0 0];
OH = 60;
SS = 20;
DTF = 2;
PTF = 5;
setup_cost = 500;
hold_rate = 1.2;
foq_lot = 200;
poq_p = 3;
run_h = 0.8;
setup_h = 8;
capacity = 180;

D = zeros(1, T);
for t = 1:T
    if t <= DTF
        D(t) = CO(t);
    else
        D(t) = max(F(t), CO(t));
    end
end

fprintf('%.10g\n', T);
fprintf('%.10g\n', OH);
fprintf('%.10g\n', SS);
fprintf('%.10g\n', DTF);
fprintf('%.10g\n', PTF);
fprintf('%.10g\n', setup_cost);
fprintf('%.10g\n', hold_rate);
fprintf('%.10g\n', foq_lot);
fprintf('%.10g\n', poq_p);
fprintf('%.10g\n', run_h);
fprintf('%.10g\n', setup_h);
fprintf('%.10g\n', capacity);
print_vec(F);
print_vec(CO);
print_vec(D);

% Policies 1 = LFL, 2 = FOQ, 3 = POQ.
chosen_mps = zeros(1, T);
chosen_pab = zeros(1, T);
for rule = 1:3
    if rule == 2
        param = foq_lot;
    elseif rule == 3
        param = poq_p;
    else
        param = 1;
    end
    [mps, pab] = plan_mps(D, OH, SS, rule, param);
    if rule == 2
        chosen_mps = mps;
        chosen_pab = pab;
    end
    setups = 0;
    for t = 1:T
        if mps(t) > 0
            setups = setups + 1;
        end
    end
    sum_pab = sum(pab);
    [peak, tot_load, over_wk, excess] = ...
        cap_stats(mps, run_h, setup_h, capacity);
    print_vec(mps);
    print_vec(pab);
    fprintf('%.10g\n', setups);
    fprintf('%.10g\n', sum_pab);
    fprintf('%.10g\n', setups * setup_cost);
    fprintf('%.10g\n', hold_rate * sum_pab);
    fprintf('%.10g\n', setups * setup_cost ...
        + hold_rate * sum_pab);
    fprintf('%.10g\n', peak);
    fprintf('%.10g\n', tot_load);
    fprintf('%.10g\n', over_wk);
    fprintf('%.10g\n', excess);
    fprintf('%.10g\n', pab(T));
end

load = load_vec(chosen_mps, run_h, setup_h);
print_vec(load);
print_vec(load / capacity);

% Discrete ATP buckets on the chosen MPS.
atp = zeros(1, T);
for t = 1:T
    if chosen_mps(t) > 0 || t == 1
        nxt = T + 1;
        for u = t + 1:T
            if chosen_mps(u) > 0
                nxt = u;
                break;
            end
        end
        bucket_orders = 0;
        for u = t:nxt - 1
            bucket_orders = bucket_orders + CO(u);
        end
        if t == 1
            atp(t) = OH + chosen_mps(t) - bucket_orders;
        else
            atp(t) = chosen_mps(t) - bucket_orders;
        end
    end
end
cum_atp = zeros(1, T);
running = OH;
for t = 1:T
    running = running + chosen_mps(t) - CO(t);
    cum_atp(t) = running;
end
print_vec(atp);
print_vec(cum_atp);
initial_atp = sum(atp);

% Sequential order promising against discrete buckets.
req_qty = [50 40 100 200 300 60];
req_due = [2 2 5 7 8 7];
atp_rem = atp;
promised_total = 0;
for i = 1:length(req_qty)
    qty = req_qty(i);
    due = req_due(i);
    avail = 0;
    for t = 1:due
        avail = avail + atp_rem(t);
    end
    on_time = min(qty, avail);
    short = qty - on_time;
    late_qty = 0;
    late_week = 0;
    verdict = 1;
    if short > 0
        fw = 0;
        for u = due + 1:T
            if atp_rem(u) > 0
                fw = u;
                break;
            end
        end
        late_week = fw;
        if fw > 0 && fw - due <= 1 && atp_rem(fw) >= short
            verdict = 2;
            late_qty = short;
        else
            verdict = 0;
            on_time = 0;
        end
    end
    if verdict > 0
        % Consume due bucket first, then earlier buckets
        % nearest-first.
        need = on_time;
        take = min(need, atp_rem(due));
        atp_rem(due) = atp_rem(due) - take;
        need = need - take;
        for t = due - 1:-1:1
            if need > 0
                take = min(need, atp_rem(t));
                atp_rem(t) = atp_rem(t) - take;
                need = need - take;
            end
        end
        if late_qty > 0
            atp_rem(late_week) = atp_rem(late_week) ...
                - late_qty;
        end
        promised_total = promised_total + qty;
    end
    fprintf('%.10g\n', qty);
    fprintf('%.10g\n', due);
    fprintf('%.10g\n', avail);
    fprintf('%.10g\n', on_time);
    fprintf('%.10g\n', late_qty);
    fprintf('%.10g\n', late_week);
    fprintf('%.10g\n', verdict);
    fprintf('%.10g\n', sum(atp_rem));
end
print_vec(atp_rem);

% Time-fence change requests on the chosen MPS.
chg_week = [1 4 9];
chg_delta = [50 50 100];
for i = 1:length(chg_week)
    t = chg_week(i);
    delta = chg_delta(i);
    if t <= DTF
        zone = 1;
    elseif t <= PTF
        zone = 2;
    else
        zone = 3;
    end
    added_setup_cost = 0;
    load_after = load(t) + delta * run_h;
    if chosen_mps(t) == 0
        load_after = load_after + setup_h;
        added_setup_cost = setup_cost;
    end
    if zone == 1
        verdict = 0;
    elseif zone == 2
        if load_after <= capacity
            verdict = 2;
        else
            verdict = 0;
        end
    else
        if load_after <= capacity
            verdict = 1;
        else
            verdict = 2;
        end
    end
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', delta);
    fprintf('%.10g\n', zone);
    fprintf('%.10g\n', load(t));
    fprintf('%.10g\n', load_after);
    fprintf('%.10g\n', capacity - load(t));
    fprintf('%.10g\n', added_setup_cost);
    fprintf('%.10g\n', verdict);
end

% FOQ lot-size sensitivity: cost against feasibility.
lots = [100 150 200 250 300];
for i = 1:length(lots)
    [mps, pab] = plan_mps(D, OH, SS, 2, lots(i));
    setups = 0;
    for t = 1:T
        if mps(t) > 0
            setups = setups + 1;
        end
    end
    [peak, tot_load, over_wk, excess] = ...
        cap_stats(mps, run_h, setup_h, capacity);
    fprintf('%.10g\n', lots(i));
    fprintf('%.10g\n', setups);
    fprintf('%.10g\n', setups * setup_cost ...
        + hold_rate * sum(pab));
    fprintf('%.10g\n', peak);
    fprintf('%.10g\n', over_wk);
    fprintf('%.10g\n', pab(T));
end

% Closing identities, chosen MPS.
fprintf('%.10g\n', initial_atp ...
    - (OH + sum(chosen_mps) - sum(CO)));
fprintf('%.10g\n', cum_atp(T) - initial_atp);
max_resid = 0;
prev = OH;
for t = 1:T
    resid = abs(chosen_pab(t) ...
        - (prev + chosen_mps(t) - D(t)));
    if resid > max_resid
        max_resid = resid;
    end
    prev = chosen_pab(t);
end
fprintf('%.10g\n', max_resid);
fprintf('%.10g\n', promised_total + sum(atp_rem) ...
    - initial_atp);
fprintf('%.10g\n', (sum(chosen_mps) - sum(D)) ...
    - (chosen_pab(T) - OH));

function [mps, pab] = plan_mps(D, OH, SS, rule, param)
    % rule 1 = LFL, 2 = FOQ (param = lot), 3 = POQ
    % (param = periods covered). Receipt planned whenever
    % PAB would fall below safety stock.
    T = length(D);
    mps = zeros(1, T);
    pab = zeros(1, T);
    prev = OH;
    for t = 1:T
        net = D(t) + SS - prev;
        q = 0;
        if net > 0
            if rule == 1
                q = net;
            elseif rule == 2
                q = ceil(net / param) * param;
            else
                cover_end = min(T, t + param - 1);
                q = sum(D(t:cover_end)) + SS - prev;
                if q < net
                    q = net;
                end
            end
        end
        mps(t) = q;
        pab(t) = prev + q - D(t);
        prev = pab(t);
    end
end

function load = load_vec(mps, run_h, setup_h)
    T = length(mps);
    load = zeros(1, T);
    for t = 1:T
        load(t) = run_h * mps(t);
        if mps(t) > 0
            load(t) = load(t) + setup_h;
        end
    end
end

function [peak, tot, over_wk, excess] = ...
        cap_stats(mps, run_h, setup_h, capacity)
    load = load_vec(mps, run_h, setup_h);
    peak = max(load);
    tot = sum(load);
    over_wk = 0;
    excess = 0;
    for t = 1:length(load)
        if load(t) > capacity
            over_wk = over_wk + 1;
            excess = excess + load(t) - capacity;
        end
    end
end

function print_vec(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
