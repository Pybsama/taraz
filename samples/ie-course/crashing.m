% Project crashing (time-cost tradeoff) on an 8-activity network.
% Each activity has a normal duration/cost and a crash duration/cost;
% crashing is linear between the two points, so the cost slope is
% (crash cost - normal cost) / (normal duration - crash duration)
% per week saved. Durations are whole weeks.
%   A: -        B: A        C: A        D: B
%   E: C        F: D,E      G: E        H: F,G
% The script finds the normal project duration and slacks (CPM
% forward/backward pass), the shortest possible duration, and the
% minimum added direct cost of reaching target durations 24, 21 and
% 18 weeks. With only 3^6 * 2^2 = 2916 crash combinations the exact
% optimum is found by enumerating every combination (mixed-radix
% counter) and running a forward pass on each -- for a large network
% the same model is a linear program in start times and crash
% amounts. Finally, with an indirect (overhead) cost of 400/week,
% the duration minimising direct + indirect cost is reported.
nd = [6 5 7 4 5 6 4 3];            % normal durations, weeks
cd = [4 3 5 2 3 4 3 2];            % crash durations, weeks
nc = [1000 800 1200 900 1100 1500 700 600];     % normal costs
cc = [1600 1600 1600 1900 1800 2000 1300 1050]; % crash costs
pred = [0 0;
        1 0;
        1 0;
        2 0;
        3 0;
        4 5;
        5 0;
        6 7];
n = length(nd);
slope = (cc - nc) ./ (nd - cd);     % added cost per week crashed
maxcrash = nd - cd;
normal_direct = sum(nc);
indirect = 400;                     % overhead cost per week
targets = [24 21 18];

% --- CPM at normal durations: forward and backward pass ---
ES = zeros(1, n); EF = zeros(1, n);
for i = 1:n
    es = 0;
    for j = 1:2
        p = pred(i, j);
        if p > 0
            es = max(es, EF(p));
        end
    end
    ES(i) = es;
    EF(i) = es + nd(i);
end
normal_T = max(EF);
LS = zeros(1, n);
for i = n:-1:1
    lf = normal_T;
    for k = 1:n
        for j = 1:2
            if pred(k, j) == i
                lf = min(lf, LS(k));
            end
        end
    end
    LS(i) = lf - nd(i);
end
slack = LS - ES;                    % zero slack = critical activity

% --- exact search over all crash combinations ---
total_comb = prod(maxcrash + 1);
min_T = inf;
best_added = [inf inf inf];         % per target duration
best_x21 = zeros(1, n);             % crash plan for the 21-week target
opt_total = inf; opt_T = 0; opt_added = 0;
for code = 0:total_comb - 1
    tmp = code; x = zeros(1, n);
    for i = 1:n
        r = maxcrash(i) + 1;
        x(i) = mod(tmp, r);
        tmp = floor(tmp / r);
    end
    dur = nd - x;
    ef = zeros(1, n);
    for i = 1:n
        es = 0;
        for j = 1:2
            p = pred(i, j);
            if p > 0
                es = max(es, ef(p));
            end
        end
        ef(i) = es + dur(i);
    end
    T = max(ef);
    added = sum(slope .* x);
    if T < min_T
        min_T = T;
    end
    for k = 1:3
        if T <= targets(k) && added < best_added(k)
            best_added(k) = added;
            if k == 2
                best_x21 = x;
            end
        end
    end
    total_cost = normal_direct + added + indirect * T;
    if total_cost < opt_total
        opt_total = total_cost; opt_T = T; opt_added = added;
    end
end

normal_total = normal_direct + indirect * normal_T;
saving_vs_normal = normal_total - opt_total;
avg_per_week_full = best_added(3) / (normal_T - min_T);
fullcrash_total = normal_direct + best_added(3) + indirect * min_T;

fprintf('%.10g\n', normal_T);
for i = 1:n
    fprintf('%.10g\n', slack(i));
end
fprintf('%.10g\n', normal_direct);
fprintf('%.10g\n', min_T);
fprintf('%.10g\n', best_added(1));              % added cost, T <= 24
fprintf('%.10g\n', normal_direct + best_added(1));
fprintf('%.10g\n', best_added(2));              % added cost, T <= 21
fprintf('%.10g\n', normal_direct + best_added(2));
fprintf('%.10g\n', best_added(3));              % added cost, T <= 18
fprintf('%.10g\n', normal_direct + best_added(3));
for i = 1:n
    fprintf('%.10g\n', best_x21(i));            % crash plan for T = 21
end
fprintf('%.10g\n', avg_per_week_full);
fprintf('%.10g\n', opt_T);                      % cheapest duration overall
fprintf('%.10g\n', opt_added);
fprintf('%.10g\n', opt_total);                  % direct + indirect at opt_T
fprintf('%.10g\n', normal_total);
fprintf('%.10g\n', saving_vs_normal);
fprintf('%.10g\n', fullcrash_total);
