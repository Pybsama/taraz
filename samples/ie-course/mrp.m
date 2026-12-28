% Material requirements planning (MRP): a three-level bill of
% material with a shared component, planned over ten weeks
% under three lot-sizing rules and costed.
%
% Items 1..6 are A, B, C, D, E, F. The bill of material
% (parent -> component, quantity per parent) is
%   A -> 2 B,  A -> 1 C,
%   B -> 3 D,  B -> 2 E,
%   C -> 2 E,  C -> 4 F,
% so E is a shared (common) component: its gross requirements
% are the sum of the pegged requirements from B and from C,
% and it is planned once, at its low-level code 2, after both
% parents. A is the end item; its gross requirements are the
% master production schedule (MPS) mps(t), t = 1..10 weeks.
% Per item the data are the on-hand inventory at the start of
% week 1, a safety stock, a fixed lead time in weeks, a
% fixed-order-quantity lot multiple, a setup (ordering) cost
% per planned order, and a holding cost per unit of projected
% available balance (PAB) per week. Scheduled receipts (firm
% open orders) arrive in the weeks given by the matrix sched.
%
% MRP logic, item by item in low-level-code order. For week t,
% with PAB(0) the on-hand inventory,
%   net(t) = max(0, gross(t) + safety
%                   - PAB(t-1) - sched(t)),
%   PAB(t) = PAB(t-1) + sched(t) + receipt(t) - gross(t),
% where receipt(t) is the planned order receipt fixed by the
% lot-sizing rule below. The planned order release is offset
% by the lead time: release(t - lead) += receipt(t). A receipt
% whose release would fall before week 1 is counted as
% expedited quantity (it cannot be released in time); the MPS
% starts in week 6, exactly one week after the cumulative
% lead time of 5 weeks (path A-B-D: 1 + 2 + 2), so no policy
% here needs expediting. After an item is planned, its
% releases explode into the gross requirements of its
% components: gross(comp, t) += release(parent, t) *
% usage(parent, comp), accumulating the pegging totals.
%
% Lot-sizing rules (A, the MPS item, is lot-for-lot under
% every rule, lot multiple 1):
%   1. LFL (lot-for-lot): receipt(t) = net(t).
%   2. FOQ (fixed order quantity): receipt(t) is net(t)
%      rounded up to a whole multiple of the item's lot size.
%   3. POQ (period order quantity, period P = 3 weeks):
%      receipt(t) = net(t) plus the extra quantity that keeps
%      PAB at or above safety stock through week t + P - 1.
%      Covering net(t) leaves PAB(t) = safety, so the extra
%      is the largest prefix excess of gross over scheduled
%      receipts in weeks t+1 .. t+P-1, floored at zero:
%        extra = max over v in t+1..t+P-1 of
%                max(0, sum_{u=t+1..v} (gross(u) - sched(u))).
% Costs per policy: setup cost times the number of planned
% orders (receipts > 0), plus holding cost times the sum of
% weekly PAB, summed over items. The cheapest policy is then
% re-planned and its full time-phased MRP record and planned
% order action list (item, release week, receipt week,
% quantity, in release-week then item order) are printed.
%
% Printed values, in order: number of items; horizon in
% weeks; POQ period P; total MPS quantity; the MPS row; the
% six BOM edges as (parent, component, quantity per) in
% parent-then-component order; the explosion coefficient of
% each item (units needed per unit of A); then per item: low-
% level code, cumulative lead time to A inclusive, on-hand,
% safety stock, lead time, FOQ lot multiple, setup cost,
% holding cost, total scheduled receipts; the cumulative
% lead time (maximum over items), the first MPS week, and
% its slack over cumulative lead time + 1. Then for each
% policy 1 (LFL), 2 (FOQ), 3 (POQ): the policy id; per item
% the number of planned orders, total gross, total net,
% total planned receipts, total planned releases, ending
% PAB, average PAB, setup cost, holding cost, total cost;
% the policy totals: planned orders, setup cost, holding
% cost, total cost, expedited quantity, minimum PAB minus
% safety stock over all items and weeks, total ending
% inventory, average total PAB, cost per MPS unit; and the
% pegging of shared component E: gross from B, gross from C,
% their total, and the B share in percent. Then the FOQ and
% POQ savings over LFL (absolute and percent), the best
% policy id, its total cost, the runner-up total cost, and
% the runner-up margin over the best (absolute and percent).
% Finally the chosen (best) policy id, its full record as six
% item-by-week matrices in row-major order (gross, net,
% scheduled receipts, planned receipts, planned releases,
% PAB), the number of planned orders in the action list,
% each action as (item, release week, receipt week,
% quantity), the first release week and the last receipt
% week.
n_items = 6;
horizon = 10;
poq_p = 3;
mps = [0 0 0 0 0 20 0 30 0 25];
usage = [0 2 1 0 0 0;
         0 0 0 3 2 0;
         0 0 0 0 2 4;
         0 0 0 0 0 0;
         0 0 0 0 0 0;
         0 0 0 0 0 0];
onhand = [5 10 4 50 30 20];
safety = [0 5 0 10 10 0];
lead = [1 2 1 2 1 2];
lot = [1 20 40 150 120 50];
setup_cost = [200 250 200 300 250 250];
hold_cost = [2 1 0.8 0.2 0.3 0.15];
sched = [0 0 0 0 0 0 0 0 0 0;
         0 0 20 0 0 0 0 0 0 0;
         0 0 0 0 0 0 0 0 0 0;
         0 40 0 0 0 0 0 0 0 0;
         0 0 50 0 0 0 0 0 0 0;
         0 30 0 0 0 0 0 0 0 0];

% Low-level codes, cumulative lead times and explosion
% coefficients. Items are numbered so every parent precedes
% its components, so one pass in item order suffices.
llc = zeros(1, n_items);
cum_lead = zeros(1, n_items);
coeff = zeros(1, n_items);
coeff(1) = 1;
cum_lead(1) = lead(1);
for i = 2:n_items
    best_llc = 0;
    best_cum = 0;
    c = 0;
    for par = 1:n_items
        if usage(par, i) > 0
            best_llc = max(best_llc, llc(par) + 1);
            best_cum = max(best_cum, cum_lead(par));
            c = c + coeff(par) * usage(par, i);
        end
    end
    llc(i) = best_llc;
    cum_lead(i) = lead(i) + best_cum;
    coeff(i) = c;
end
cum_lt = max(cum_lead);
first_mps = horizon;
for t = 1:horizon
    if mps(t) > 0
        first_mps = t;
        break;
    end
end

fprintf('%.10g\n', n_items);
fprintf('%.10g\n', horizon);
fprintf('%.10g\n', poq_p);
fprintf('%.10g\n', sum(mps));
print_row(mps);
for par = 1:n_items
    for comp = 1:n_items
        if usage(par, comp) > 0
            fprintf('%.10g\n', par);
            fprintf('%.10g\n', comp);
            fprintf('%.10g\n', usage(par, comp));
        end
    end
end
print_row(coeff);
for i = 1:n_items
    fprintf('%.10g\n', llc(i));
    fprintf('%.10g\n', cum_lead(i));
    fprintf('%.10g\n', onhand(i));
    fprintf('%.10g\n', safety(i));
    fprintf('%.10g\n', lead(i));
    fprintf('%.10g\n', lot(i));
    fprintf('%.10g\n', setup_cost(i));
    fprintf('%.10g\n', hold_cost(i));
    fprintf('%.10g\n', sum(sched(i, :)));
end
fprintf('%.10g\n', cum_lt);
fprintf('%.10g\n', first_mps);
fprintf('%.10g\n', first_mps - (cum_lt + 1));

% Plan and cost the three lot-sizing policies.
policy_total = zeros(1, 3);
for policy = 1:3
    [gross, net, rec, rel, pab, peg, expedited] = run_mrp( ...
        policy, mps, usage, onhand, safety, lead, sched, ...
        lot, poq_p, n_items, horizon);
    fprintf('%.10g\n', policy);
    tot_orders = 0;
    tot_setup = 0;
    tot_hold = 0;
    min_margin = Inf;
    end_inv = 0;
    pab_sum = 0;
    for i = 1:n_items
        orders = 0;
        for t = 1:horizon
            if rec(i, t) > 0
                orders = orders + 1;
            end
            min_margin = min(min_margin, pab(i, t) - safety(i));
        end
        item_setup = orders * setup_cost(i);
        item_hold = hold_cost(i) * sum(pab(i, :));
        fprintf('%.10g\n', orders);
        fprintf('%.10g\n', sum(gross(i, :)));
        fprintf('%.10g\n', sum(net(i, :)));
        fprintf('%.10g\n', sum(rec(i, :)));
        fprintf('%.10g\n', sum(rel(i, :)));
        fprintf('%.10g\n', pab(i, horizon));
        fprintf('%.10g\n', sum(pab(i, :)) / horizon);
        fprintf('%.10g\n', item_setup);
        fprintf('%.10g\n', item_hold);
        fprintf('%.10g\n', item_setup + item_hold);
        tot_orders = tot_orders + orders;
        tot_setup = tot_setup + item_setup;
        tot_hold = tot_hold + item_hold;
        end_inv = end_inv + pab(i, horizon);
        pab_sum = pab_sum + sum(pab(i, :));
    end
    policy_total(policy) = tot_setup + tot_hold;
    fprintf('%.10g\n', tot_orders);
    fprintf('%.10g\n', tot_setup);
    fprintf('%.10g\n', tot_hold);
    fprintf('%.10g\n', policy_total(policy));
    fprintf('%.10g\n', expedited);
    fprintf('%.10g\n', min_margin);
    fprintf('%.10g\n', end_inv);
    fprintf('%.10g\n', pab_sum / horizon);
    fprintf('%.10g\n', policy_total(policy) / sum(mps));
    peg_b = peg(2, 5);
    peg_c = peg(3, 5);
    fprintf('%.10g\n', peg_b);
    fprintf('%.10g\n', peg_c);
    fprintf('%.10g\n', peg_b + peg_c);
    fprintf('%.10g\n', 100 * peg_b / (peg_b + peg_c));
end

% Comparison against the LFL baseline and the best policy.
fprintf('%.10g\n', policy_total(1) - policy_total(2));
fprintf('%.10g\n', 100 * (1 - policy_total(2) / policy_total(1)));
fprintf('%.10g\n', policy_total(1) - policy_total(3));
fprintf('%.10g\n', 100 * (1 - policy_total(3) / policy_total(1)));
best_policy = 1;
for policy = 2:3
    if policy_total(policy) < policy_total(best_policy)
        best_policy = policy;
    end
end
runner_up = Inf;
for policy = 1:3
    if policy ~= best_policy
        runner_up = min(runner_up, policy_total(policy));
    end
end
fprintf('%.10g\n', best_policy);
fprintf('%.10g\n', policy_total(best_policy));
fprintf('%.10g\n', runner_up);
fprintf('%.10g\n', runner_up - policy_total(best_policy));
fprintf('%.10g\n', 100 * (runner_up / policy_total(best_policy) - 1));

% Full time-phased record and action list of the best policy,
% re-planned deterministically.
[gross, net, rec, rel, pab, peg, expedited] = run_mrp( ...
    best_policy, mps, usage, onhand, safety, lead, sched, ...
    lot, poq_p, n_items, horizon);
fprintf('%.10g\n', best_policy);
print_matrix(gross, n_items, horizon);
print_matrix(net, n_items, horizon);
print_matrix(sched, n_items, horizon);
print_matrix(rec, n_items, horizon);
print_matrix(rel, n_items, horizon);
print_matrix(pab, n_items, horizon);
n_actions = 0;
for i = 1:n_items
    for t = 1:horizon
        if rel(i, t) > 0
            n_actions = n_actions + 1;
        end
    end
end
fprintf('%.10g\n', n_actions);
first_release = horizon;
last_receipt = 1;
for t = 1:horizon
    for i = 1:n_items
        if rel(i, t) > 0
            fprintf('%.10g\n', i);
            fprintf('%.10g\n', t);
            fprintf('%.10g\n', t + lead(i));
            fprintf('%.10g\n', rel(i, t));
            first_release = min(first_release, t);
            last_receipt = max(last_receipt, t + lead(i));
        end
    end
end
fprintf('%.10g\n', first_release);
fprintf('%.10g\n', last_receipt);

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function print_matrix(M, n_items, horizon)
    for i = 1:n_items
        for t = 1:horizon
            fprintf('%.10g\n', M(i, t));
        end
    end
end

function [gross, net, rec, rel, pab, peg, expedited] = run_mrp( ...
        policy, mps, usage, onhand, safety, lead, sched, ...
        lot, poq_p, n_items, horizon)
    gross = zeros(n_items, horizon);
    net = zeros(n_items, horizon);
    rec = zeros(n_items, horizon);
    rel = zeros(n_items, horizon);
    pab = zeros(n_items, horizon);
    peg = zeros(n_items, n_items);
    expedited = 0;
    for t = 1:horizon
        gross(1, t) = mps(t);
    end
    for i = 1:n_items
        prev = onhand(i);
        for t = 1:horizon
            avail = prev + sched(i, t);
            need = gross(i, t) + safety(i) - avail;
            if need > 0
                net(i, t) = need;
                if policy == 1 || (policy == 3 && i == 1)
                    rec(i, t) = need;
                elseif policy == 2
                    rec(i, t) = ceil(need / lot(i)) * lot(i);
                else
                    extra = 0;
                    run_sum = 0;
                    last = min(horizon, t + poq_p - 1);
                    for u = t + 1:last
                        run_sum = run_sum + gross(i, u) ...
                            - sched(i, u);
                        extra = max(extra, run_sum);
                    end
                    rec(i, t) = need + max(extra, 0);
                end
            end
            pab(i, t) = avail + rec(i, t) - gross(i, t);
            prev = pab(i, t);
            if rec(i, t) > 0
                r = t - lead(i);
                if r >= 1
                    rel(i, r) = rel(i, r) + rec(i, t);
                else
                    expedited = expedited + rec(i, t);
                end
            end
        end
        % Explode releases into component gross requirements.
        for comp = 1:n_items
            if usage(i, comp) > 0
                for t = 1:horizon
                    gross(comp, t) = gross(comp, t) ...
                        + rel(i, t) * usage(i, comp);
                    peg(i, comp) = peg(i, comp) ...
                        + rel(i, t) * usage(i, comp);
                end
            end
        end
    end
end
