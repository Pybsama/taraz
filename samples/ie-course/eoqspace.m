% Multi-item EOQ under a warehouse-space constraint:
% five items share one store of capacity W, solved by a
% Lagrange multiplier, against the unconstrained EOQs, a
% naive proportional scale-down, and case-pack rounding
% repaired by greedy pack additions. eoq.m is one item,
% eoqdisc.m is quantity discounts and (Q,r), jointrep.m
% coordinates order timing, and elsp.m schedules several
% products on one machine; none sizes several purchased
% items against a shared space limit, which is this
% workflow.
%
% System. Item i has annual demand D(i), fixed order
% cost S(i) per order, holding cost h(i) per unit per
% year, and occupies w(i) cubic metres per unit. An
% order of Q(i) units arrives whole, demand is constant,
% no shortages, so average stock is Q(i)/2 and the
% annual cost of item i is
%   D(i)*S(i)/Q(i) + h(i)*Q(i)/2.
% The store holds at most W cubic metres at the peak,
% i.e. just after every delivery:
%   sum_i w(i)*Q(i) <= W.
% Constructed exercise data, stated assumptions, not a
% real warehouse.
%
% Policies compared:
%   1. Unconstrained EOQ: Q0(i) = sqrt(2*D(i)*S(i)/h(i))
%      item by item. Its peak space sum w.*Q0 exceeds W,
%      so it is infeasible here; its cost is the lower
%      bound every feasible policy pays at least.
%   2. Constrained optimum by Lagrange multiplier.
%      With L = cost + lam*(sum w.*Q - W), the first-
%      order condition for item i is
%        -D(i)*S(i)/Q(i)^2 + h(i)/2 + lam*w(i) = 0,
%      i.e. Q(i) = sqrt(2*D(i)*S(i)/(h(i) + 2*lam*w(i))).
%      Space is strictly decreasing in lam, so lam is
%      found by bisection: lam = 0 if the unconstrained
%      EOQs already fit, else the unique lam >= 0 whose
%      Q(lam) exactly fills W. The multiplier is the
%      shadow price of space: one more cubic metre of
%      store would save lam per year (the witness checks
%      this by finite differences). Bulky items (large
%      w(i) against h(i)) are cut deepest, because the
%      effective holding cost h(i) + 2*lam*w(i) rises
%      most for them.
%   3. Naive proportional scale-down: every Q0(i) scaled
%      by the same factor W/sum(w.*Q0) so the store
%      exactly fits. Feasible, but it cuts cheap-to-store
%      and bulky items alike.
%   4. Case packs: suppliers ship multiples of pack(i).
%      Rounding the constrained Q down to whole packs is
%      feasible but wastes space; rounding to nearest and
%      rounding up are cheaper on paper and infeasible.
%      The implementable pack policy starts from round-
%      down and greedily adds the single pack (any item)
%      that most reduces annual cost while the store
%      still fits, until no pack fits or none helps.
%      The witness proves by exact dynamic programming
%      over pack counts how close this greedy policy sits
%      to the true pack optimum.
%
% Sensitivity: the constrained solve repeated with a
% tighter store W = 20, a larger store W = 40 (the
% constraint stops binding and lam = 0), order costs
% doubled, holding costs doubled (the unconstrained
% EOQs then fit in W = 25, so lam = 0 again), and all
% demands scaled by 1.2.
%
% Print order (one number per line): n; W; D; S; h; w;
% pack; then one detail block per policy in the order
% unconstrained, constrained, proportional, pack-greedy,
% where a detail block is, per item, Q, orders per year
% D/Q, cycle length in days 365*Q/D, average stock Q/2,
% peak space w*Q, ordering cost/year, holding cost/year,
% total cost/year, followed by the policy totals: peak
% space, ordering cost, holding cost, total cost. Between
% the unconstrained and constrained blocks: lambda,
% binding flag (1 if lambda > 0), bisection iterations
% (doublings of the upper bracket plus 100 bisection
% steps; 0 when not binding), penalty of the constraint
% absolute and percent over the unconstrained cost, and
% space saved against the unconstrained peak. After the
% constrained block: per-item ratio Q/Q0 and effective
% holding cost h + 2*lambda*w. After the proportional
% block: the scale factor. After the pack-greedy block:
% round-down, round-nearest and round-up summaries, each
% Q (5), peak space, total cost, feasible flag; then the
% number of packs the greedy repair added. Then five
% sensitivity rows, each: W, lambda, binding flag, peak
% space, constrained cost, unconstrained cost of that
% scenario, penalty percent, Q (5). Finally closing
% identities: constrained space minus W, constrained
% cost minus ordering plus holding, lambda times
% (constrained space minus W) (complementary slackness),
% pack-greedy gap over the continuous optimum absolute
% and percent, proportional gap absolute and percent.

n = 5;
W = 25;
D = [12000 8000 20000 5000 30000];
S = [80 120 60 150 40];
h = [2.0 3.5 1.2 5.0 0.8];
w = [0.005 0.012 0.003 0.025 0.002];
pack = [50 25 100 10 200];

% --- unconstrained EOQ (lower bound, infeasible) -----
Q0 = sqrt(2 * D .* S ./ h);
space0 = sum(w .* Q0);
cost0 = sum(D .* S ./ Q0 + h .* Q0 / 2);

% --- constrained optimum by bisection on lambda ------
[lam, Q, binding, iters] = solve_space(D, S, h, w, W);
space_c = sum(w .* Q);
cost_c = sum(D .* S ./ Q + h .* Q / 2);
ord_c = sum(D .* S ./ Q);
hold_c = sum(h .* Q / 2);

% --- naive proportional scale-down -------------------
scale = W / space0;
Q_prop = scale * Q0;
cost_prop = sum(D .* S ./ Q_prop + h .* Q_prop / 2);

% --- case packs --------------------------------------
Q_down = floor(Q ./ pack) .* pack;
Q_near = round(Q ./ pack) .* pack;
Q_up = ceil(Q ./ pack) .* pack;
Q_greedy = Q_down;
added = 0;
improved = 1;
while improved == 1
    improved = 0;
    best_cost = sum(D .* S ./ Q_greedy + h .* Q_greedy / 2);
    best_i = 0;
    for i = 1:n
        cand = Q_greedy;
        cand(i) = cand(i) + pack(i);
        if sum(w .* cand) <= W
            c = sum(D .* S ./ cand + h .* cand / 2);
            if c < best_cost
                best_cost = c;
                best_i = i;
            end
        end
    end
    if best_i > 0
        Q_greedy(best_i) = Q_greedy(best_i) + pack(best_i);
        added = added + 1;
        improved = 1;
    end
end
cost_greedy = sum(D .* S ./ Q_greedy + h .* Q_greedy / 2);

% --- sensitivity -------------------------------------
scen = zeros(5, 12);
scen(1, :) = scen_row(D, S, h, w, 20);
scen(2, :) = scen_row(D, S, h, w, 40);
scen(3, :) = scen_row(D, 2 * S, h, w, W);
scen(4, :) = scen_row(D, S, 2 * h, w, W);
scen(5, :) = scen_row(1.2 * D, S, h, w, W);

% --- print -------------------------------------------
fprintf('%.10g\n', n);
fprintf('%.10g\n', W);
print_vec(D);
print_vec(S);
print_vec(h);
print_vec(w);
print_vec(pack);
print_detail(Q0, D, S, h, w);
fprintf('%.10g\n', lam);
fprintf('%.10g\n', binding);
fprintf('%.10g\n', iters);
fprintf('%.10g\n', cost_c - cost0);
fprintf('%.10g\n', 100 * (cost_c / cost0 - 1));
fprintf('%.10g\n', space0 - space_c);
print_detail(Q, D, S, h, w);
print_vec(Q ./ Q0);
print_vec(h + 2 * lam * w);
print_detail(Q_prop, D, S, h, w);
fprintf('%.10g\n', scale);
print_detail(Q_greedy, D, S, h, w);
print_round(Q_down, D, S, h, w, W);
print_round(Q_near, D, S, h, w, W);
print_round(Q_up, D, S, h, w, W);
fprintf('%.10g\n', added);
for r = 1:5
    print_vec(scen(r, :));
end
fprintf('%.10g\n', space_c - W);
fprintf('%.10g\n', cost_c - ord_c - hold_c);
fprintf('%.10g\n', lam * (space_c - W));
fprintf('%.10g\n', cost_greedy - cost_c);
fprintf('%.10g\n', 100 * (cost_greedy / cost_c - 1));
fprintf('%.10g\n', cost_prop - cost_c);
fprintf('%.10g\n', 100 * (cost_prop / cost_c - 1));

function print_vec(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function print_detail(Q, D, S, h, w)
    % Per item: Q, orders/year, cycle days, average
    % stock, peak space, ordering, holding, total; then
    % policy totals: peak space, ordering, holding,
    % total.
    for i = 1:length(D)
        fprintf('%.10g\n', Q(i));
        fprintf('%.10g\n', D(i) / Q(i));
        fprintf('%.10g\n', 365 * Q(i) / D(i));
        fprintf('%.10g\n', Q(i) / 2);
        fprintf('%.10g\n', w(i) * Q(i));
        fprintf('%.10g\n', D(i) * S(i) / Q(i));
        fprintf('%.10g\n', h(i) * Q(i) / 2);
        fprintf('%.10g\n', D(i) * S(i) / Q(i) ...
            + h(i) * Q(i) / 2);
    end
    fprintf('%.10g\n', sum(w .* Q));
    fprintf('%.10g\n', sum(D .* S ./ Q));
    fprintf('%.10g\n', sum(h .* Q / 2));
    fprintf('%.10g\n', sum(D .* S ./ Q + h .* Q / 2));
end

function print_round(Q, D, S, h, w, W)
    print_vec(Q);
    fprintf('%.10g\n', sum(w .* Q));
    fprintf('%.10g\n', sum(D .* S ./ Q + h .* Q / 2));
    feas = 0;
    if sum(w .* Q) <= W
        feas = 1;
    end
    fprintf('%.10g\n', feas);
end

function sp = space_at(lam, D, S, h, w)
    sp = sum(w .* sqrt(2 * D .* S ./ (h + 2 * lam * w)));
end

function [lam, Q, binding, iters] = solve_space(D, S, h, w, W)
    % Bisection on the multiplier. Space falls strictly
    % in lam, so bracket by doubling, then 100 steps.
    Q0 = sqrt(2 * D .* S ./ h);
    if sum(w .* Q0) <= W
        lam = 0;
        Q = Q0;
        binding = 0;
        iters = 0;
        return;
    end
    binding = 1;
    lo = 0;
    hi = 1;
    iters = 0;
    while space_at(hi, D, S, h, w) > W
        hi = 2 * hi;
        iters = iters + 1;
    end
    for k = 1:100
        mid = (lo + hi) / 2;
        if space_at(mid, D, S, h, w) > W
            lo = mid;
        else
            hi = mid;
        end
        iters = iters + 1;
    end
    lam = (lo + hi) / 2;
    Q = sqrt(2 * D .* S ./ (h + 2 * lam * w));
end

function row = scen_row(D, S, h, w, W)
    % One sensitivity row: [W lambda binding space cost
    % unconstrained cost penalty percent Q(5)]
    Q0 = sqrt(2 * D .* S ./ h);
    cost0 = sum(D .* S ./ Q0 + h .* Q0 / 2);
    [lam, Q, binding, ~] = solve_space(D, S, h, w, W);
    cost = sum(D .* S ./ Q + h .* Q / 2);
    row = [W lam binding sum(w .* Q) cost cost0 ...
        100 * (cost / cost0 - 1) Q];
end
