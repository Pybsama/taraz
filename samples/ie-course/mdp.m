% Machine maintenance / replacement as a Markov decision
% process: keep, overhaul, or replace -- and when does the
% answer flip?
%
% A machine is inspected each period and graded into one
% of S = 5 condition states (1 = as new, 5 = worn out).
% In every state three actions are available:
%   1 keep:     pay the operating cost op(s), which rises
%               steeply with wear; the machine stays in
%               state s with probability 0.25 and slips one
%               grade worse with probability 0.75 (state 5
%               can slip no further and stays at 5).
%   2 overhaul: pay a flat overhaul cost (parts, labour
%               and downtime for the period); the machine
%               improves one grade with probability 0.7 and
%               is unchanged with probability 0.3 (state 1
%               cannot improve, so it stays at 1 either
%               way -- overhauling a new machine is pure
%               waste, and the optimiser must discover so).
%   3 replace:  pay the purchase price R plus the new
%               machine's first operating cost op(1); the
%               replacement starts in state 1 with
%               probability 0.8 and state 2 with
%               probability 0.2 (installation / teething
%               wear), whatever the old state was.
% Costs are discounted by gamma per period; the aim is
% the policy (one action per state) minimising the total
% expected discounted cost from every state. The instance
% is chosen so all three actions appear in the optimum:
% keep a good machine, overhaul a middling one, replace
% a worn one -- and so that both what-ifs below flip at
% least one state's action.
%
% Method: exact policy iteration, using only matrices and
% loops (no MDP toolbox). Start from keep-everywhere;
% evaluate the current policy exactly by solving the
% linear system (I - gamma*P_pi) V = c_pi; improve every
% state greedily against Q(s,a) = C(s,a) + gamma*P_a V;
% repeat until the policy stops changing, which for a
% finite discounted MDP certifies optimality (the printed
% Bellman residual max|V - min_a Q| is then zero up to
% rounding, and every printed advantage Q(s,a) - V(s) is
% nonnegative with equality only at the chosen action).
% The long-run reading of the optimal policy is also
% printed: its stationary state distribution (solving
% pi*P_pi = pi, sum pi = 1), the undiscounted average
% cost per period sum_s pi(s)*c_pi(s), and the equivalent
% per-period annuity (1-gamma)*V(1) of the discounted
% value of a new machine.
%
% What-ifs, each re-solved by the same policy iteration,
% and each also pricing the OLD policy under the new
% conditions so the cost of not adapting is a number:
% (1) Replacement price R rises 80 -> 120: replacement
%     should retreat, overhaul taking over the worn
%     states.
% (2) Discount factor gamma falls 0.95 -> 0.80 (a much
%     more myopic firm): future wear matters less, so
%     preventive overhaul should retreat. Discounted
%     values across different gamma are not comparable;
%     the annuity (1-gamma)*V(1) is printed instead.
%
% Printed values, in order: S, number of actions, gamma,
% R, overhaul cost; op by state; the cost matrix C(s,a)
% row by row; the transition matrices of keep, overhaul
% and replace, each row by row. Base case: policy-
% iteration rounds to convergence (counting the final
% confirming round), optimal policy by state, value
% function V by state, Q(s,a) row by row, advantages
% Q(s,a)-V(s) row by row, margin per state (second-best
% Q minus best Q), Bellman residual, stationary
% distribution, average cost per period, annuity
% (1-gamma)*V(1). What-if (1): new R, policy, V, V(1)
% rise versus base, number of states whose action
% flipped, V(1) of the old policy under the new price,
% cost of not adapting (that minus the new optimum).
% What-if (2): new gamma, policy, V, annuity, flipped
% count, V(1) of the old policy under the new gamma,
% cost of not adapting.
S = 5;
gamma = 0.95;
R = 80;
ovh = 48;
op = [10; 16; 26; 42; 75];

% Cost matrix C(s,a) and one transition matrix per action.
C = zeros(S, 3);
Pkeep = zeros(S, S);
Povh = zeros(S, S);
Prep = zeros(S, S);
for s = 1:S
    C(s, 1) = op(s);
    if s < S
        Pkeep(s, s) = 0.25;
        Pkeep(s, s + 1) = 0.75;
    else
        Pkeep(s, s) = 1;
    end
    C(s, 2) = ovh;
    Povh(s, max(s - 1, 1)) = Povh(s, max(s - 1, 1)) + 0.7;
    Povh(s, s) = Povh(s, s) + 0.3;
    C(s, 3) = R + op(1);
    Prep(s, 1) = 0.8;
    Prep(s, 2) = 0.2;
end

fprintf('%.10g\n', S);
fprintf('%.10g\n', 3);
fprintf('%.10g\n', gamma);
fprintf('%.10g\n', R);
fprintf('%.10g\n', ovh);
for s = 1:S
    fprintf('%.10g\n', op(s));
end
for s = 1:S
    for a = 1:3
        fprintf('%.10g\n', C(s, a));
    end
end
for s = 1:S
    for t = 1:S
        fprintf('%.10g\n', Pkeep(s, t));
    end
end
for s = 1:S
    for t = 1:S
        fprintf('%.10g\n', Povh(s, t));
    end
end
for s = 1:S
    for t = 1:S
        fprintf('%.10g\n', Prep(s, t));
    end
end

% Three scenarios share one policy-iteration loop:
% k = 1 base, k = 2 dearer replacement, k = 3 myopic.
for k = 1:3
    if k == 1
        gk = gamma;
        Ck = C;
    elseif k == 2
        gk = gamma;
        Ck = C;
        Ck(:, 3) = 120 + op(1);
    else
        gk = 0.8;
        Ck = C;
    end

    pol = ones(S, 1);
    rounds = 0;
    changed = 1;
    while changed == 1
        rounds = rounds + 1;
        Ppi = zeros(S, S);
        cpi = zeros(S, 1);
        for s = 1:S
            if pol(s) == 1
                Ppi(s, :) = Pkeep(s, :);
            elseif pol(s) == 2
                Ppi(s, :) = Povh(s, :);
            else
                Ppi(s, :) = Prep(s, :);
            end
            cpi(s) = Ck(s, pol(s));
        end
        V = (eye(S) - gk * Ppi) \ cpi;
        Q = zeros(S, 3);
        Q(:, 1) = Ck(:, 1) + gk * Pkeep * V;
        Q(:, 2) = Ck(:, 2) + gk * Povh * V;
        Q(:, 3) = Ck(:, 3) + gk * Prep * V;
        [qmin, newpol] = min(Q, [], 2);
        changed = double(sum(newpol ~= pol) > 0);
        pol = newpol;
    end

    if k == 1
        basepol = pol;
        baseV = V;
        fprintf('%.10g\n', rounds);
        for s = 1:S
            fprintf('%.10g\n', pol(s));
        end
        for s = 1:S
            fprintf('%.10g\n', V(s));
        end
        for s = 1:S
            for a = 1:3
                fprintf('%.10g\n', Q(s, a));
            end
        end
        for s = 1:S
            for a = 1:3
                fprintf('%.10g\n', Q(s, a) - V(s));
            end
        end
        for s = 1:S
            best = Q(s, pol(s));
            second = Inf;
            for a = 1:3
                if a ~= pol(s) && Q(s, a) < second
                    second = Q(s, a);
                end
            end
            fprintf('%.10g\n', second - best);
        end
        fprintf('%.10g\n', max(abs(V - qmin)));
        % Stationary distribution of the optimal policy.
        Asys = Ppi' - eye(S);
        Asys(S, :) = ones(1, S);
        rhs = zeros(S, 1);
        rhs(S) = 1;
        dist = Asys \ rhs;
        for s = 1:S
            fprintf('%.10g\n', dist(s));
        end
        fprintf('%.10g\n', dist' * cpi);
        fprintf('%.10g\n', (1 - gk) * V(1));
    else
        if k == 2
            fprintf('%.10g\n', 120);
        else
            fprintf('%.10g\n', gk);
        end
        for s = 1:S
            fprintf('%.10g\n', pol(s));
        end
        for s = 1:S
            fprintf('%.10g\n', V(s));
        end
        if k == 2
            fprintf('%.10g\n', V(5) - baseV(5));
        else
            fprintf('%.10g\n', (1 - gk) * V(1));
        end
        fprintf('%.10g\n', sum(pol ~= basepol));
        % Price the old (base) policy under new conditions.
        Pold = zeros(S, S);
        cold = zeros(S, 1);
        for s = 1:S
            if basepol(s) == 1
                Pold(s, :) = Pkeep(s, :);
            elseif basepol(s) == 2
                Pold(s, :) = Povh(s, :);
            else
                Pold(s, :) = Prep(s, :);
            end
            cold(s) = Ck(s, basepol(s));
        end
        Vold = (eye(S) - gk * Pold) \ cold;
        fprintf('%.10g\n', Vold(5));
        fprintf('%.10g\n', Vold(5) - V(5));
    end
end
