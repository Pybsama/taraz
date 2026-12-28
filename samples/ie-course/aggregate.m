% Aggregate production planning over 6 months: chase vs level vs mixed.
% Monthly demand D(t) is known; one worker makes 20 units/month on
% regular time. Workforce can be hired/fired at the start of a month;
% overtime adds at most 25% of regular capacity. No shortages and no
% backorders: ending inventory must stay >= 0 every month.
%   chase: workforce follows demand exactly, inventory stays zero.
%   level: smallest constant workforce that never stocks out,
%          regular time only; peaks are covered from inventory.
%   mixed: constant base workforce plus overtime in peak months;
%          the base workforce is chosen by searching 60..120 workers
%          for the cheapest feasible plan.
% Costs: wage 2000/worker/month, hire 800, fire 1200,
% holding 20/unit/month on ending inventory, overtime 130/unit
% (1.3x the regular labour cost of 2000/20 = 100 per unit).
D = [1600 1400 1800 2200 2000 1600];
T = length(D);
prod = 20;              % units per worker per month, regular time
W0 = 80;                % workforce before month 1
I0 = 0;                 % starting inventory
wage = 2000; hire_c = 800; fire_c = 1200;
hold_c = 20; ot_c = 130; ot_frac = 0.25;

total_demand = sum(D);
avg_demand = total_demand / T;

% --- workforce plan of each strategy (row per strategy) ---
Wplan = zeros(3, T);
Wplan(1, :) = D / prod;             % chase

level_W = 0;                        % level: first feasible constant W
for W = 1:200
    inv = I0; feasible = 1;
    for t = 1:T
        inv = inv + prod * W - D(t);
        if inv < 0
            feasible = 0;
        end
    end
    if feasible == 1
        level_W = W;
        break;
    end
end
Wplan(2, :) = level_W;

mixed_W = 0; mixed_best = inf;      % mixed: search the base workforce
for W = 60:120
    inv = I0; cost = 0; feasible = 1;
    if W > W0
        cost = cost + hire_c * (W - W0);
    else
        cost = cost + fire_c * (W0 - W);
    end
    for t = 1:T
        cost = cost + wage * W;
        reg = prod * W;
        ot = 0;
        if inv + reg < D(t)
            ot = min(ot_frac * reg, D(t) - inv - reg);
            cost = cost + ot_c * ot;
        end
        inv = inv + reg + ot - D(t);
        if inv < 0
            feasible = 0;
        end
        cost = cost + hold_c * inv;
    end
    if feasible == 1 && cost < mixed_best
        mixed_best = cost; mixed_W = W;
    end
end
Wplan(3, :) = mixed_W;

% --- evaluate every plan month by month ---
% Overtime is used only by the mixed plan, and only to avoid a
% stockout; regular production always runs at full capacity.
cost = zeros(1, 3); hires = zeros(1, 3); fires = zeros(1, 3);
ot_units = zeros(1, 3); peak_inv = zeros(1, 3); end_inv = zeros(1, 3);
for k = 1:3
    inv = I0; prev_W = W0;
    for t = 1:T
        W = Wplan(k, t);
        if W > prev_W
            hires(k) = hires(k) + (W - prev_W);
            cost(k) = cost(k) + hire_c * (W - prev_W);
        else
            fires(k) = fires(k) + (prev_W - W);
            cost(k) = cost(k) + fire_c * (prev_W - W);
        end
        prev_W = W;
        cost(k) = cost(k) + wage * W;
        reg = prod * W;
        ot = 0;
        if k == 3 && inv + reg < D(t)
            ot = min(ot_frac * reg, D(t) - inv - reg);
            ot_units(k) = ot_units(k) + ot;
            cost(k) = cost(k) + ot_c * ot;
        end
        inv = inv + reg + ot - D(t);
        cost(k) = cost(k) + hold_c * inv;
        if inv > peak_inv(k)
            peak_inv(k) = inv;
        end
    end
    end_inv(k) = inv;
end

saving_vs_chase_pct = 100 * (cost(1) - cost(3)) / cost(1);
saving_vs_level_pct = 100 * (cost(2) - cost(3)) / cost(2);
mixed_cost_per_unit = cost(3) / total_demand;

fprintf('%.10g\n', total_demand);
fprintf('%.10g\n', avg_demand);
fprintf('%.10g\n', cost(1));            % chase cost
fprintf('%.10g\n', hires(1));           % chase hires
fprintf('%.10g\n', fires(1));           % chase fires
fprintf('%.10g\n', level_W);            % level workforce
fprintf('%.10g\n', cost(2));            % level cost
fprintf('%.10g\n', peak_inv(2));        % level peak inventory
fprintf('%.10g\n', end_inv(2));         % level ending inventory
fprintf('%.10g\n', mixed_W);            % mixed base workforce
fprintf('%.10g\n', cost(3));            % mixed cost
fprintf('%.10g\n', ot_units(3));        % mixed overtime units
fprintf('%.10g\n', peak_inv(3));        % mixed peak inventory
fprintf('%.10g\n', end_inv(3));         % mixed ending inventory
fprintf('%.10g\n', saving_vs_chase_pct);
fprintf('%.10g\n', saving_vs_level_pct);
fprintf('%.10g\n', mixed_cost_per_unit);
