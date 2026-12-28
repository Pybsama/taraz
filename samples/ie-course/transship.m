% Transshipment as a minimum-cost flow: two plants
% with production costs and capacities, three
% distribution hubs linked to each other, four
% customers with fixed weekly demand, capacitated
% arcs everywhere and expensive direct plant-to-
% customer arcs as a fallback. Solved exactly from
% scratch by successive shortest augmenting paths
% (SSAP): repeatedly send as much as possible along
% a cheapest residual source-to-sink path, found by
% Bellman-Ford because reverse residual arcs carry
% negative cost. No linprog is used.
%
% Instance (stated assumptions of the exercise, not
% quotations from a real network). Weekly units.
% Nodes: 1 source S, 2-3 plants P1 P2, 4-6 hubs
% H1 H2 H3, 7-10 customers C1..C4, 11 sink T.
% Arc 1-2: P1 capacity 420, production cost 18/unit;
% arc 1-3: P2 capacity 380, production cost 22.
% Plant-to-hub arcs (capacity, transport cost):
%   P1: H1 (260,3)  H2 (200,5)  H3 (180,8)
%   P2: H1 (200,7)  H2 (240,4)  H3 (230,3)
% Hub-to-hub: H1->H2 (90,2), H2->H3 (90,2),
% H3->H2 (60,3): stock can be rebalanced sideways.
% Hub-to-customer capacities / costs:
%   H1: C1 (120,4) C2 (160,7) C3 (140,11) C4 (120,14)
%   H2: C1 (170,6) C2 (140,4) C3 (170,6)  C4 (150,9)
%   H3: C1 (140,10) C2 (160,7) C3 (140,4) C4 (110,5)
% Direct fallback: P1->C1 (120,16), P1->C2 (120,18),
% P2->C3 (120,17), P2->C4 (120,15) -- transport only,
% production is still paid on arcs 1-2 / 1-3.
% Demand: C1 150, C2 180, C3 170, C4 140; total 640.
% Customer-to-sink arcs have capacity = demand and
% zero cost, so meeting total demand forces every
% customer to receive exactly its demand. Total
% plant capacity 800 > 640, so production itself is
% a choice: P1 is cheaper but cannot serve everyone
% through the cheap arcs.
%
% Method. SSAP on the residual network: a forward
% residual arc exists while flow < capacity at the
% arc cost, a backward residual arc while flow > 0
% at minus the arc cost (cancelling earlier flow).
% Each augmentation takes a cheapest S-T residual
% path (Bellman-Ford, ties to the lowest arc index)
% and pushes the path bottleneck. Augmenting along
% cheapest paths in nondecreasing unit-cost order
% keeps the partial flow optimal for its value at
% every step, so the flow at 640 units is a minimum-
% cost flow; the printed augmentation amounts and
% unit costs show that staircase. All data are
% integers, so every flow and cost is integral.
%
% Analyses printed after the base optimum:
% (a) an uncapacitated lower bound: each customer
%     charged its cheapest production-plus-transport
%     path ignoring every capacity (Bellman-Ford on
%     the original arcs); the gap to the optimum is
%     the price of the capacity constraints;
% (b) demand surge: every demand +20% (768 units),
%     re-solved exactly;
% (c) hub closure: each hub in turn removed (all its
%     arcs capacity zero), re-solved exactly -- the
%     cost of losing that hub for a week;
% (d) capacity sensitivity: each non-demand arc in
%     turn given +10 capacity and re-solved, the
%     saving recorded; the best arc is then also
%     given +50 to show diminishing returns. Demand
%     arcs are excluded: widening them would change
%     the demand itself, not the network.
%
% Printed values, in order: nn; na; total demand;
% U (na); V (na); CAP (na); COST (na); demand (4);
% base total cost; base average cost per unit;
% number of augmentations; augmentation amounts;
% augmentation unit costs; base flows (na);
% saturated arc count; saturated arc ids; plant
% production (2); hub gross inflow (3); customer
% receipts (4); direct-arc flow total; hub-to-hub
% flow total; production cost subtotal; transport
% cost subtotal; lower-bound total; lower-bound unit
% cost per customer (4); bound gap; bound gap %;
% surge total; surge delta; surge delta %; surge
% average; then per closed hub (3): total, delta,
% delta %; expansion savings for arcs 1..27 (+10);
% best expansion arc; its +10 saving; its saving
% per added unit; its +50 saving; its +50 saving
% per added unit. One number per line, %.10g.

nn = 11;
U = [1 1 2 2 2 3 3 3 4 5 6 ...
     4 4 4 4 5 5 5 5 6 6 6 6 ...
     2 2 3 3 7 8 9 10];
V = [2 3 4 5 6 4 5 6 5 6 5 ...
     7 8 9 10 7 8 9 10 7 8 9 10 ...
     7 8 9 10 11 11 11 11];
CAP = [420 380 260 200 180 200 240 230 90 90 60 ...
       120 160 140 120 170 140 170 150 ...
       140 160 140 110 ...
       120 120 120 120 150 180 170 140];
COST = [18 22 3 5 8 7 4 3 2 2 3 ...
        4 7 11 14 6 4 6 9 10 7 4 5 ...
        16 18 17 15 0 0 0 0];
demand = [150 180 170 140];
na = length(U);
total_demand = sum(demand);

% Base optimum by SSAP.
[flow, base_cost, aug_amt, aug_unit] = ...
    mincostflow(nn, U, V, CAP, COST, total_demand);
naug = length(aug_amt);

sat_ids = zeros(1, na);
nsat = 0;
for k = 1:na
    if flow(k) >= CAP(k) - 1e-9
        nsat = nsat + 1;
        sat_ids(nsat) = k;
    end
end
sat_ids = sat_ids(1:nsat);

production = [flow(1) flow(2)];
hub_inflow = zeros(1, 3);
for h = 1:3
    s = 0;
    for k = 1:na
        if V(k) == 3 + h
            s = s + flow(k);
        end
    end
    hub_inflow(h) = s;
end
receipts = flow(28:31);
direct_total = sum(flow(24:27));
hubhub_total = sum(flow(9:11));
prod_cost = COST(1) * flow(1) + COST(2) * flow(2);
trans_cost = base_cost - prod_cost;

% (a) Uncapacitated lower bound: cheapest path from
% S to each customer ignoring capacities.
dist = shortest_paths(nn, U, V, COST, 1);
lb_unit = dist(7:10);
lb_total = sum(lb_unit .* demand);
lb_gap = base_cost - lb_total;
lb_gap_pct = 100 * lb_gap / base_cost;

% (b) Demand surge +20%: demand arcs and target
% scaled; 768 units against 800 plant capacity.
CAP_surge = CAP;
CAP_surge(28:31) = CAP(28:31) * 1.2;
[flow_s, surge_cost] = mincostflow(nn, U, V, ...
    CAP_surge, COST, total_demand * 1.2);
surge_delta = surge_cost - base_cost;
surge_pct = 100 * surge_delta / base_cost;
surge_avg = surge_cost / (total_demand * 1.2);

% (c) Hub closures.
close_cost = zeros(1, 3);
for h = 1:3
    CAP_c = CAP;
    for k = 1:na
        if U(k) == 3 + h || V(k) == 3 + h
            CAP_c(k) = 0;
        end
    end
    [flow_c, close_cost(h)] = mincostflow(nn, U, V, ...
        CAP_c, COST, total_demand);
end
close_delta = close_cost - base_cost;
close_pct = 100 * close_delta / base_cost;

% (d) Capacity sensitivity: +10 on each non-demand
% arc, exact re-solve; then +50 on the best arc.
savings = zeros(1, 27);
for k = 1:27
    CAP_e = CAP;
    CAP_e(k) = CAP(k) + 10;
    [flow_e, cost_e] = mincostflow(nn, U, V, ...
        CAP_e, COST, total_demand);
    savings(k) = base_cost - cost_e;
end
[best_saving, best_arc] = max(savings);
CAP_e50 = CAP;
CAP_e50(best_arc) = CAP(best_arc) + 50;
[flow_e50, cost_e50] = mincostflow(nn, U, V, ...
    CAP_e50, COST, total_demand);
saving50 = base_cost - cost_e50;

fprintf('%.10g\n', nn);
fprintf('%.10g\n', na);
fprintf('%.10g\n', total_demand);
print_row(U);
print_row(V);
print_row(CAP);
print_row(COST);
print_row(demand);
fprintf('%.10g\n', base_cost);
fprintf('%.10g\n', base_cost / total_demand);
fprintf('%.10g\n', naug);
print_row(aug_amt);
print_row(aug_unit);
print_row(flow);
fprintf('%.10g\n', nsat);
print_row(sat_ids);
print_row(production);
print_row(hub_inflow);
print_row(receipts);
fprintf('%.10g\n', direct_total);
fprintf('%.10g\n', hubhub_total);
fprintf('%.10g\n', prod_cost);
fprintf('%.10g\n', trans_cost);
fprintf('%.10g\n', lb_total);
print_row(lb_unit);
fprintf('%.10g\n', lb_gap);
fprintf('%.10g\n', lb_gap_pct);
fprintf('%.10g\n', surge_cost);
fprintf('%.10g\n', surge_delta);
fprintf('%.10g\n', surge_pct);
fprintf('%.10g\n', surge_avg);
for h = 1:3
    fprintf('%.10g\n', close_cost(h));
    fprintf('%.10g\n', close_delta(h));
    fprintf('%.10g\n', close_pct(h));
end
print_row(savings);
fprintf('%.10g\n', best_arc);
fprintf('%.10g\n', best_saving);
fprintf('%.10g\n', best_saving / 10);
fprintf('%.10g\n', saving50);
fprintf('%.10g\n', saving50 / 50);

function [flow, total, aug_amt, aug_unit] = ...
        mincostflow(nn, U, V, CAP, COST, target)
    % Successive shortest augmenting paths with
    % Bellman-Ford on the residual network. Augment
    % amounts/unit costs are recorded in order; unit
    % costs are nondecreasing along the sequence.
    na = length(U);
    flow = zeros(1, na);
    sent = 0;
    aug_amt = zeros(1, 0);
    aug_unit = zeros(1, 0);
    while sent < target - 1e-9
        % Taraz gap: inf(1, nn) indexes the scalar inf
        % and errors; zeros + inf is the workaround.
        dist = zeros(1, nn) + inf;
        dist(1) = 0;
        prev_arc = zeros(1, nn);
        prev_dir = zeros(1, nn);
        for it = 1:nn-1
            changed = 0;
            for k = 1:na
                % forward residual arc U(k) -> V(k)
                if flow(k) < CAP(k) - 1e-9 && ...
                        dist(U(k)) + COST(k) < ...
                        dist(V(k)) - 1e-12
                    dist(V(k)) = dist(U(k)) + COST(k);
                    prev_arc(V(k)) = k;
                    prev_dir(V(k)) = 1;
                    changed = 1;
                end
                % backward residual arc V(k) -> U(k)
                if flow(k) > 1e-9 && ...
                        dist(V(k)) - COST(k) < ...
                        dist(U(k)) - 1e-12
                    dist(U(k)) = dist(V(k)) - COST(k);
                    prev_arc(U(k)) = k;
                    prev_dir(U(k)) = -1;
                    changed = 1;
                end
            end
            if changed == 0
                break;
            end
        end
        if isinf(dist(nn))
            error('mincostflow: target unreachable');
        end
        % Bottleneck along the predecessor path.
        bottleneck = target - sent;
        node = nn;
        while node ~= 1
            k = prev_arc(node);
            if prev_dir(node) == 1
                room = CAP(k) - flow(k);
                node = U(k);
            else
                room = flow(k);
                node = V(k);
            end
            if room < bottleneck
                bottleneck = room;
            end
        end
        node = nn;
        while node ~= 1
            k = prev_arc(node);
            if prev_dir(node) == 1
                flow(k) = flow(k) + bottleneck;
                node = U(k);
            else
                flow(k) = flow(k) - bottleneck;
                node = V(k);
            end
        end
        sent = sent + bottleneck;
        aug_amt(end+1) = bottleneck;
        aug_unit(end+1) = dist(nn);
    end
    total = sum(flow .* COST);
end

function dist = shortest_paths(nn, U, V, COST, src)
    % Bellman-Ford on the original arcs, capacities
    % ignored (the uncapacitated relaxation).
    na = length(U);
    dist = zeros(1, nn) + inf;  % see gap note above
    dist(src) = 0;
    for it = 1:nn-1
        changed = 0;
        for k = 1:na
            if dist(U(k)) + COST(k) < dist(V(k)) - 1e-12
                dist(V(k)) = dist(U(k)) + COST(k);
                changed = 1;
            end
        end
        if changed == 0
            break;
        end
    end
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
