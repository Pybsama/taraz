% Fault-tree analysis of a redundant cooling system:
% minimal cut sets, exact top-event probability, rare-event
% and Bonferroni bounds, Birnbaum / criticality /
% Fussell-Vesely / RAW / RRW importance, an exact
% upgrade-budget decision against ratio-greedy, and
% mission reliability, MTTF and B10 life under exponential
% component lives.
%
% Why this workflow: reliability.m allocates parallel units
% over five series subsystems by enumeration and greedy
% rules; it never builds a fault tree. Here the structure
% has SHARED basic events (common power, controller, heat
% exchanger), so the tree is not a series-parallel diagram
% that can be reduced block by block, and the questions are
% the fault-tree ones: which minimal cut sets drive the top
% event, which component matters most by each importance
% measure (the measures disagree), and where a fixed
% upgrade budget buys the largest exact reduction.
%
% System. Two cooling trains in parallel; either train
% alone can carry the load. Train 1 = pump A (1) and valve
% V1 (4) in series. Train 2 = pump B (2), valve V2 (5) and
% the operator who must start the standby train (8), in
% series. Both trains share one power supply (3), one
% controller (6) and one heat exchanger (7). Basic events
% are independent failures over a 1000 h mission with
% probabilities q(i); no repair during the mission.
% Top event T (loss of cooling):
%   T = 3 OR 6 OR 7 OR [ (1 OR 4) AND (2 OR 5 OR 8) ].
% Minimal cut sets (MCS), read off the tree: three
% singletons {3} {6} {7} -- the common causes, each alone
% kills cooling -- and six pairs {1,2} {1,5} {1,8} {4,2}
% {4,5} {4,8}: one failure in each train.
%
% Exact P(T) by enumeration of all 2^8 = 256 basic-event
% states. Rare-event approximation S1 = sum of MCS
% probabilities (an upper bound); second-order Bonferroni
% lower bound S1 - S2 with S2 the sum over MCS pairs of
% the probability of their union of basic events.
%
% Importance of component i (textbook definitions):
%   Birnbaum     B(i)  = P(T | i failed) - P(T | i works)
%   criticality  C(i)  = B(i) * q(i) / P(T)
%   Fussell-Ves. FV(i) = P(some MCS containing i has
%                        occurred) / P(T)
%   RAW(i) = P(T | i failed) / P(T)
%   RRW(i) = P(T) / P(T | i works)
% Birnbaum ranks structural leverage alone; criticality
% and FV weight it by how likely the failure is, so the
% operator (8, the likeliest failure, q = 0.04) climbs
% under criticality while pump A (1) falls.
%
% Upgrade decision. Halving q(i) (better component,
% proof test, training for the operator) costs cost(i)
% thousand monetary units; budget 100. Because P(T) is
% multilinear in each q(i), the exact gain of halving is
% B(i) * q(i) / 2 -- no approximation. All 256 upgrade
% subsets are enumerated for the exact optimum and set
% against ratio-greedy by gain per unit cost, which is
% NOT optimal here: greedy fills the budget with the heat
% exchanger, operator and valve V2, while the optimum
% pairs the heat exchanger with pump A.
%
% Time domain. Component lives are exponential with rate
% lambda(i) = -log(1 - q(i)) / 1000 per hour, so q(i) is
% the 1000 h failure probability. R(t) = 1 - P(T) with
% q(i,t) = 1 - exp(-lambda(i) t), evaluated by the same
% state enumeration at t = 250, 500, 1000, 2000, 5000 h.
% MTTF = integral of R(t) dt by Simpson's rule on
% [0, 250000] h with step 25 h, using the closed form
%   R(t) = (1-q3)(1-q6)(1-q7) *
%          (1 - [1-(1-q1)(1-q4)] [1-(1-q2)(1-q5)(1-q8)])
% with q(i) = q(i,t); median life and B10 life (R = 0.90)
% by bisection on the same closed form. The enumeration
% and the closed form are tied by a closing identity.
%
% Sensitivity: P(T) with every q halved and doubled, and
% with the three common causes removed (q3 = q6 = q7 = 0),
% which isolates how much of the top event the shared
% components own.
%
% Printed values, in order, one per line: n; mission hours;
% budget. Then the q row and the cost row (8 each). Then
% P(T) exact; R = 1 - P(T); S1; S2; S1 - S2; rare-event
% relative error in percent. Then MCS count; then per MCS:
% first index; second index (0 for a singleton); size;
% probability; share of S1 in percent. Then per component
% i = 1..8: P(T|i failed); P(T|i works); Birnbaum;
% criticality; Fussell-Vesely; RAW; RRW. Then the
% Birnbaum rank row and the criticality rank row (8 each,
% rank 1 = most important, ties share a rank). Then the
% halving-gain row and the gain-per-cost row (8 each).
% Then best single upgrade index; P(T) after it. Then the
% exact optimum: 0/1 selection row; cost; P(T); R;
% failure-probability reduction in percent; feasible
% subset count. Then ratio-greedy: 0/1 selection row; cost;
% P(T); its excess failure probability over the optimum in
% percent. Then lambda(i) * 1e6 row (8). Then R(t) at the
% five times. Then MTTF; median life; B10 life. Then
% P(T) all-halved; all-doubled; common causes removed;
% ratio of the last to P(T). Finally five identities:
% enumeration P(T) minus closed-form P(T); total state
% probability minus 1; max over i of |P(T) - (q(i) P(T|i
% failed) + (1-q(i)) P(T|i works))|; max over i of
% |gain(i) - B(i) q(i)/2| with gain(i) recomputed by
% enumeration; R(1000) - (1 - P(T)).

n = 8;
mission = 1000;
budget = 100;
q = [0.02 0.03 0.005 0.01 0.015 0.008 0.012 0.04];
cost = [30 25 90 20 18 60 70 12];

% Minimal cut sets, one row each, 0 pads a singleton.
mcs = [3 0; 6 0; 7 0; 1 2; 1 5; 1 8; 4 2; 4 5; 4 8];
n_mcs = 9;

fprintf('%.10g\n', n);
fprintf('%.10g\n', mission);
fprintf('%.10g\n', budget);
print_vec(q);
print_vec(cost);

p_top = p_top_enum(q);
fprintf('%.10g\n', p_top);
fprintf('%.10g\n', 1 - p_top);

% Rare-event sum and Bonferroni second order.
s1 = 0;
mcs_prob = zeros(1, n_mcs);
for k = 1:n_mcs
    pr = q(mcs(k, 1));
    if mcs(k, 2) > 0
        pr = pr * q(mcs(k, 2));
    end
    mcs_prob(k) = pr;
    s1 = s1 + pr;
end
s2 = 0;
for a = 1:n_mcs
    for b = a + 1:n_mcs
        % Probability of the union of the two cut sets'
        % basic events (shared events counted once).
        idx = [mcs(a, 1) mcs(a, 2) mcs(b, 1) mcs(b, 2)];
        pr = 1;
        for u = 1:4
            if idx(u) > 0
                seen = 0;
                for v = 1:u - 1
                    if idx(v) == idx(u)
                        seen = 1;
                    end
                end
                if seen == 0
                    pr = pr * q(idx(u));
                end
            end
        end
        s2 = s2 + pr;
    end
end
fprintf('%.10g\n', s1);
fprintf('%.10g\n', s2);
fprintf('%.10g\n', s1 - s2);
fprintf('%.10g\n', 100 * (s1 - p_top) / p_top);

fprintf('%.10g\n', n_mcs);
for k = 1:n_mcs
    sz = 1;
    if mcs(k, 2) > 0
        sz = 2;
    end
    fprintf('%.10g\n', mcs(k, 1));
    fprintf('%.10g\n', mcs(k, 2));
    fprintf('%.10g\n', sz);
    fprintf('%.10g\n', mcs_prob(k));
    fprintf('%.10g\n', 100 * mcs_prob(k) / s1);
end

% Importance measures by conditioned enumeration.
p_fail = zeros(1, n);
p_work = zeros(1, n);
birn = zeros(1, n);
crit = zeros(1, n);
fv = zeros(1, n);
for i = 1:n
    q1 = q;
    q1(i) = 1;
    q0 = q;
    q0(i) = 0;
    p_fail(i) = p_top_enum(q1);
    p_work(i) = p_top_enum(q0);
    birn(i) = p_fail(i) - p_work(i);
    crit(i) = birn(i) * q(i) / p_top;
    fv(i) = fv_prob(q, i, mcs, n_mcs) / p_top;
    fprintf('%.10g\n', p_fail(i));
    fprintf('%.10g\n', p_work(i));
    fprintf('%.10g\n', birn(i));
    fprintf('%.10g\n', crit(i));
    fprintf('%.10g\n', fv(i));
    fprintf('%.10g\n', p_fail(i) / p_top);
    fprintf('%.10g\n', p_top / p_work(i));
end
print_vec(rank_row(birn));
print_vec(rank_row(crit));

% Upgrade gains: exact by multilinearity, B(i) q(i) / 2.
gain = zeros(1, n);
for i = 1:n
    gain(i) = birn(i) * q(i) / 2;
end
print_vec(gain);
print_vec(gain ./ cost);

best_single = 1;
for i = 2:n
    if gain(i) > gain(best_single)
        best_single = i;
    end
end
q_bs = q;
q_bs(best_single) = q(best_single) / 2;
fprintf('%.10g\n', best_single);
fprintf('%.10g\n', p_top_enum(q_bs));

% Exact optimum over all 256 upgrade subsets.
best_p = p_top;
best_sel = zeros(1, n);
best_cost = 0;
feasible = 0;
for mask = 0:255
    sel = bits_of(mask, n);
    c = sum(sel .* cost);
    if c <= budget
        feasible = feasible + 1;
        qq = q .* (1 - 0.5 * sel);
        p = p_top_enum(qq);
        if p < best_p
            best_p = p;
            best_sel = sel;
            best_cost = c;
        end
    end
end
print_vec(best_sel);
fprintf('%.10g\n', best_cost);
fprintf('%.10g\n', best_p);
fprintf('%.10g\n', 1 - best_p);
fprintf('%.10g\n', 100 * (p_top - best_p) / p_top);
fprintf('%.10g\n', feasible);

% Ratio-greedy by gain per unit cost.
ratio = gain ./ cost;
greedy_sel = zeros(1, n);
greedy_cost = 0;
taken = zeros(1, n);
for step = 1:n
    pick = 0;
    pick_ratio = -1;
    for i = 1:n
        if taken(i) == 0 && ratio(i) > pick_ratio
            pick = i;
            pick_ratio = ratio(i);
        end
    end
    taken(pick) = 1;
    if greedy_cost + cost(pick) <= budget
        greedy_sel(pick) = 1;
        greedy_cost = greedy_cost + cost(pick);
    end
end
q_g = q .* (1 - 0.5 * greedy_sel);
p_greedy = p_top_enum(q_g);
print_vec(greedy_sel);
fprintf('%.10g\n', greedy_cost);
fprintf('%.10g\n', p_greedy);
fprintf('%.10g\n', 100 * (p_greedy - best_p) / best_p);

% Exponential lives matched to the mission probabilities.
lam = zeros(1, n);
for i = 1:n
    lam(i) = -log(1 - q(i)) / mission;
end
print_vec(lam * 1e6);

times = [250 500 1000 2000 5000];
r_at = zeros(1, 5);
for k = 1:5
    qt = zeros(1, n);
    for i = 1:n
        qt(i) = 1 - exp(-lam(i) * times(k));
    end
    r_at(k) = 1 - p_top_enum(qt);
    fprintf('%.10g\n', r_at(k));
end

% MTTF by Simpson on the closed form; median and B10 by
% bisection.
h = 25;
t_end = 250000;
steps = t_end / h;
acc = r_closed(lam, 0) + r_closed(lam, t_end);
for k = 1:steps - 1
    if mod(k, 2) == 1
        acc = acc + 4 * r_closed(lam, k * h);
    else
        acc = acc + 2 * r_closed(lam, k * h);
    end
end
mttf = acc * h / 3;
fprintf('%.10g\n', mttf);
fprintf('%.10g\n', life_at_r(lam, 0.5));
fprintf('%.10g\n', life_at_r(lam, 0.9));

% Sensitivity.
p_half = p_top_enum(q / 2);
p_double = p_top_enum(min(2 * q, 1));
q_nc = q;
q_nc(3) = 0;
q_nc(6) = 0;
q_nc(7) = 0;
p_no_common = p_top_enum(q_nc);
fprintf('%.10g\n', p_half);
fprintf('%.10g\n', p_double);
fprintf('%.10g\n', p_no_common);
fprintf('%.10g\n', p_no_common / p_top);

% Closing identities.
fprintf('%.10g\n', p_top - (1 - r_closed(lam, mission)));
fprintf('%.10g\n', state_prob_total(q) - 1);
max_resid = 0;
for i = 1:n
    resid = abs(p_top - (q(i) * p_fail(i) ...
        + (1 - q(i)) * p_work(i)));
    if resid > max_resid
        max_resid = resid;
    end
end
fprintf('%.10g\n', max_resid);
max_gain_resid = 0;
for i = 1:n
    qq = q;
    qq(i) = q(i) / 2;
    resid = abs((p_top - p_top_enum(qq)) - gain(i));
    if resid > max_gain_resid
        max_gain_resid = resid;
    end
end
fprintf('%.10g\n', max_gain_resid);
fprintf('%.10g\n', r_at(3) - (1 - p_top));

function x = bits_of(mask, n)
    x = zeros(1, n);
    m = mask;
    for i = 1:n
        x(i) = mod(m, 2);
        m = floor(m / 2);
    end
end

function t = top_of(x)
    % x(i) = 1 if basic event i has failed.
    train1_down = max(x(1), x(4));
    train2_down = max(max(x(2), x(5)), x(8));
    both_down = min(train1_down, train2_down);
    t = max(max(max(x(3), x(6)), x(7)), both_down);
end

function p = p_top_enum(q)
    n = length(q);
    p = 0;
    for mask = 0:255
        x = bits_of(mask, n);
        if top_of(x) > 0
            pr = 1;
            for i = 1:n
                if x(i) > 0
                    pr = pr * q(i);
                else
                    pr = pr * (1 - q(i));
                end
            end
            p = p + pr;
        end
    end
end

function tot = state_prob_total(q)
    n = length(q);
    tot = 0;
    for mask = 0:255
        x = bits_of(mask, n);
        pr = 1;
        for i = 1:n
            if x(i) > 0
                pr = pr * q(i);
            else
                pr = pr * (1 - q(i));
            end
        end
        tot = tot + pr;
    end
end

function p = fv_prob(q, comp, mcs, n_mcs)
    % P(at least one MCS containing comp has occurred).
    n = length(q);
    p = 0;
    for mask = 0:255
        x = bits_of(mask, n);
        hit = 0;
        for k = 1:n_mcs
            if mcs(k, 1) == comp || mcs(k, 2) == comp
                if x(mcs(k, 1)) > 0 && (mcs(k, 2) == 0 ...
                        || x(mcs(k, 2)) > 0)
                    hit = 1;
                end
            end
        end
        if hit > 0
            pr = 1;
            for i = 1:n
                if x(i) > 0
                    pr = pr * q(i);
                else
                    pr = pr * (1 - q(i));
                end
            end
            p = p + pr;
        end
    end
end

function r = rank_row(v)
    n = length(v);
    r = zeros(1, n);
    for i = 1:n
        rk = 1;
        for j = 1:n
            if v(j) > v(i)
                rk = rk + 1;
            end
        end
        r(i) = rk;
    end
end

function r = r_closed(lam, t)
    % Closed-form system reliability at time t.
    q = zeros(1, 8);
    for i = 1:8
        q(i) = 1 - exp(-lam(i) * t);
    end
    train1 = 1 - (1 - q(1)) * (1 - q(4));
    train2 = 1 - (1 - q(2)) * (1 - q(5)) * (1 - q(8));
    r = (1 - q(3)) * (1 - q(6)) * (1 - q(7)) ...
        * (1 - train1 * train2);
end

function t = life_at_r(lam, target)
    lo = 0;
    hi = 250000;
    for k = 1:80
        mid = (lo + hi) / 2;
        if r_closed(lam, mid) > target
            lo = mid;
        else
            hi = mid;
        end
    end
    t = (lo + hi) / 2;
end

function print_vec(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
