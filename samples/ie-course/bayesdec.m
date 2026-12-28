% Bayesian decision analysis with sample information:
% a complete decision-under-uncertainty course
% workflow. A firm must choose a plant size before
% demand is known, and may first buy a market survey
% whose signal revises the demand probabilities by
% Bayes' rule. The workflow runs the full chain:
% prior analysis and the classical criteria, expected
% value of perfect information, posterior analysis per
% signal, expected value of sample information priced
% against the survey cost, the risk profile of both
% strategies, exponential-utility certainty equivalents
% (where the survey verdict flips with risk tolerance),
% and one-way sensitivity on the prior and on the
% Hurwicz optimism weight.
%
% Instance (constructed exercise data, stated
% assumptions, not measurements of a real firm; money
% units are thousands of currency units of NPV):
%   states (demand):  1 low, 2 medium, 3 high
%   prior:            0.30, 0.45, 0.25
%   acts (plant):     1 small, 2 medium, 3 large
%   payoff(a, s):     small   120  160  180
%                     medium   40  220  300
%                     large   -80  180  450
%   survey signals:   1 favourable, 2 neutral,
%                     3 unfavourable, with likelihood
%   lik(g, s) = P(signal g | state s):
%                     fav.    0.10 0.30 0.70
%                     neut.   0.30 0.50 0.20
%                     unfav.  0.60 0.20 0.10
%   survey cost 12 (paid whatever the signal),
%   Hurwicz optimism weight alpha = 0.60.
%
% Prior analysis. EMV(a) = sum_s prior(s)*payoff(a, s);
% the Bayes act maximises EMV. With perfect information
% the firm would take the best act in each state, so
% EPPI = sum_s prior(s)*max_a payoff(a, s) and
% EVPI = EPPI - max_a EMV(a) caps what any information
% about demand can be worth. Regret(a, s) =
% max_b payoff(b, s) - payoff(a, s), expected
% opportunity loss EOL(a) = sum_s prior(s)*regret(a, s);
% the identity EVPI = min_a EOL(a) must hold.
% Classical criteria on the same table: maximin (best
% worst case), maximax (best best case), Laplace
% (equal state weights), Hurwicz H(a) = alpha*max_s
% payoff + (1-alpha)*min_s payoff, and minimax regret
% (smallest largest regret). The Hurwicz switch weights
% alpha12 and alpha23, where the leading act changes
% between acts 1-2 and 2-3, come from equating the
% lines H(a) = min(a) + alpha*(max(a) - min(a)).
%
% Sample information. Joint(g, s) = lik(g, s)*prior(s),
% marginal(g) = sum_s joint(g, s), and the posterior
% P(state s | signal g) = joint(g, s)/marginal(g).
% Posterior EMV(g, a) re-weights the payoffs by the
% posterior; the survey strategy takes the best act
% for each signal. Its gross expected value is
% EV_sample = sum_g marginal(g)*max_a postEMV(g, a),
% EVSI = EV_sample - max_a EMV(a) is what the survey
% information itself is worth, ENGS = EVSI - cost is
% the expected net gain of sampling, efficiency is
% 100*EVSI/EVPI percent, and the break-even survey
% price is EVSI itself. Buy the survey iff ENGS > 0
% under risk neutrality.
%
% Risk and utility. Both strategies are reduced to
% payoff distributions: the prior Bayes act over the
% three states, and the survey strategy over the nine
% (signal, state) pairs with joint probabilities.
% Mean, variance, standard deviation and P(payoff < 0)
% are reported for each (survey gross, then net mean
% after the cost). With exponential utility and risk
% tolerance R the certainty equivalent of a distribution
% is CE = -R*log(sum p*exp(-x/R)); CE rises toward the
% mean as R grows. CE is tabulated at R = 100, 200,
% 400, 1000 for the prior act and for the survey
% strategy net of cost, and the tolerance R_star at
% which the two CEs cross is bisected on [200, 400]:
% a decision maker more risk-averse than R_star
% rationally refuses a survey that ENGS approves.
%
% Sensitivity. P(high) = p is swept over 0:0.1:1 with
% the low:medium prior ratio held at 0.30:0.45 = 2:3,
% so prior = [0.4*(1-p), 0.6*(1-p), p]; each EMV is
% linear in p and the medium/large switch p_star is
% solved from the two lines.
%
% Print order (one number per line): na ns ng alpha
% cost; prior; payoff rows; lik rows; EMV, Bayes act,
% best EMV, EPPI, EVPI; regret rows; EOL; max regret;
% minimax-regret act; row minima; row maxima; maximin
% act; maximax act; Laplace means; Laplace act;
% Hurwicz values; Hurwicz act; alpha12 alpha23;
% joint rows; marginal; posterior rows; posterior EMV
% rows (signal by act); best act per signal; best
% posterior EMV per signal; EV_sample EVSI ENGS
% efficiency_pct break_even do_survey; prior-strategy
% mean var sd P(loss); survey-strategy mean var sd
% P(loss); survey net mean; R grid; CE prior act;
% CE survey net; R_star; p grid; EMV scan rows (act by
% p); best act per p; p_star; checks: sum prior, sum
% marginal, posterior row sums, min EOL - EVPI.

na = 3;
ns = 3;
ng = 3;
alpha = 0.60;
cost = 12;
prior = [0.30 0.45 0.25];
payoff = [120 160 180; 40 220 300; -80 180 450];
lik = [0.10 0.30 0.70; 0.30 0.50 0.20; ...
       0.60 0.20 0.10];

% --- prior analysis ----------------------------------
EMV = zeros(1, na);
for a = 1:na
    for s = 1:ns
        EMV(a) = EMV(a) + prior(s) * payoff(a, s);
    end
end
best_act = 1;
for a = 2:na
    if EMV(a) > EMV(best_act)
        best_act = a;
    end
end
EPPI = 0;
best_in_state = zeros(1, ns);
for s = 1:ns
    best_in_state(s) = payoff(1, s);
    for a = 2:na
        if payoff(a, s) > best_in_state(s)
            best_in_state(s) = payoff(a, s);
        end
    end
    EPPI = EPPI + prior(s) * best_in_state(s);
end
EVPI = EPPI - EMV(best_act);

regret = zeros(na, ns);
EOL = zeros(1, na);
max_regret = zeros(1, na);
for a = 1:na
    for s = 1:ns
        regret(a, s) = best_in_state(s) - payoff(a, s);
        EOL(a) = EOL(a) + prior(s) * regret(a, s);
        if regret(a, s) > max_regret(a)
            max_regret(a) = regret(a, s);
        end
    end
end
minimax_act = 1;
for a = 2:na
    if max_regret(a) < max_regret(minimax_act)
        minimax_act = a;
    end
end

row_min = zeros(1, na);
row_max = zeros(1, na);
laplace = zeros(1, na);
hurwicz = zeros(1, na);
for a = 1:na
    row_min(a) = payoff(a, 1);
    row_max(a) = payoff(a, 1);
    for s = 1:ns
        if payoff(a, s) < row_min(a)
            row_min(a) = payoff(a, s);
        end
        if payoff(a, s) > row_max(a)
            row_max(a) = payoff(a, s);
        end
        laplace(a) = laplace(a) + payoff(a, s) / ns;
    end
    hurwicz(a) = alpha * row_max(a) ...
               + (1 - alpha) * row_min(a);
end
maximin_act = argmax(row_min);
maximax_act = argmax(row_max);
laplace_act = argmax(laplace);
hurwicz_act = argmax(hurwicz);
% H(a) = row_min(a) + alpha*(row_max(a)-row_min(a));
% equate consecutive leading lines.
alpha12 = (row_min(2) - row_min(1)) / ...
    ((row_max(1) - row_min(1)) ...
     - (row_max(2) - row_min(2)));
alpha23 = (row_min(3) - row_min(2)) / ...
    ((row_max(2) - row_min(2)) ...
     - (row_max(3) - row_min(3)));

% --- sample information ------------------------------
joint = zeros(ng, ns);
marginal = zeros(1, ng);
posterior = zeros(ng, ns);
for g = 1:ng
    for s = 1:ns
        joint(g, s) = lik(g, s) * prior(s);
        marginal(g) = marginal(g) + joint(g, s);
    end
    for s = 1:ns
        posterior(g, s) = joint(g, s) / marginal(g);
    end
end
postEMV = zeros(ng, na);
best_act_signal = zeros(1, ng);
best_postEMV = zeros(1, ng);
EV_sample = 0;
for g = 1:ng
    for a = 1:na
        for s = 1:ns
            postEMV(g, a) = postEMV(g, a) ...
                + posterior(g, s) * payoff(a, s);
        end
    end
    best_act_signal(g) = argmax(postEMV(g, :));
    best_postEMV(g) = postEMV(g, best_act_signal(g));
    EV_sample = EV_sample ...
        + marginal(g) * best_postEMV(g);
end
EVSI = EV_sample - EMV(best_act);
ENGS = EVSI - cost;
efficiency = 100 * EVSI / EVPI;
break_even = EVSI;
do_survey = double(ENGS > 0);

% --- risk profiles -----------------------------------
prior_prob = prior;
prior_val = payoff(best_act, :);
[mean_p, var_p, sd_p, ploss_p] = ...
    risk_stats(prior_prob, prior_val);
survey_prob = zeros(1, ng * ns);
survey_val = zeros(1, ng * ns);
k = 0;
for g = 1:ng
    for s = 1:ns
        k = k + 1;
        survey_prob(k) = joint(g, s);
        survey_val(k) = payoff(best_act_signal(g), s);
    end
end
[mean_s, var_s, sd_s, ploss_s] = ...
    risk_stats(survey_prob, survey_val);
net_mean_s = mean_s - cost;

% --- certainty equivalents ---------------------------
R_grid = [100 200 400 1000];
CE_prior = zeros(1, 4);
CE_survey = zeros(1, 4);
survey_net_val = survey_val - cost;
for i = 1:4
    CE_prior(i) = ce_of(prior_prob, prior_val, ...
                        R_grid(i));
    CE_survey(i) = ce_of(survey_prob, ...
                         survey_net_val, R_grid(i));
end
% Bisect the CE crossing on [200, 400]: the survey CE
% minus prior CE is negative at 200, positive at 400.
lo = 200;
hi = 400;
for it = 1:80
    mid = 0.5 * (lo + hi);
    f_mid = ce_of(survey_prob, survey_net_val, mid) ...
          - ce_of(prior_prob, prior_val, mid);
    if f_mid < 0
        lo = mid;
    else
        hi = mid;
    end
end
R_star = 0.5 * (lo + hi);

% --- sensitivity on P(high) --------------------------
p_grid = 0:0.1:1;
np = length(p_grid);
EMV_scan = zeros(na, np);
best_scan = zeros(1, np);
for j = 1:np
    p = p_grid(j);
    w = [0.4 * (1 - p) 0.6 * (1 - p) p];
    for a = 1:na
        for s = 1:ns
            EMV_scan(a, j) = EMV_scan(a, j) ...
                + w(s) * payoff(a, s);
        end
    end
    best_scan(j) = argmax(EMV_scan(:, j)');
end
% EMV lines from the scan endpoints; medium/large
% switch where the two lines meet.
b2 = EMV_scan(2, 1);
m2 = EMV_scan(2, np) - b2;
b3 = EMV_scan(3, 1);
m3 = EMV_scan(3, np) - b3;
p_star = (b2 - b3) / (m3 - m2);

% --- checks ------------------------------------------
post_row_sums = zeros(1, ng);
for g = 1:ng
    post_row_sums(g) = sum(posterior(g, :));
end
min_EOL = min(EOL);

% --- print -------------------------------------------
fprintf('%.10g\n', na);
fprintf('%.10g\n', ns);
fprintf('%.10g\n', ng);
fprintf('%.10g\n', alpha);
fprintf('%.10g\n', cost);
print_row(prior);
print_mat(payoff);
print_mat(lik);
print_row(EMV);
fprintf('%.10g\n', best_act);
fprintf('%.10g\n', EMV(best_act));
fprintf('%.10g\n', EPPI);
fprintf('%.10g\n', EVPI);
print_mat(regret);
print_row(EOL);
print_row(max_regret);
fprintf('%.10g\n', minimax_act);
print_row(row_min);
print_row(row_max);
fprintf('%.10g\n', maximin_act);
fprintf('%.10g\n', maximax_act);
print_row(laplace);
fprintf('%.10g\n', laplace_act);
print_row(hurwicz);
fprintf('%.10g\n', hurwicz_act);
fprintf('%.10g\n', alpha12);
fprintf('%.10g\n', alpha23);
print_mat(joint);
print_row(marginal);
print_mat(posterior);
print_mat(postEMV);
print_row(best_act_signal);
print_row(best_postEMV);
fprintf('%.10g\n', EV_sample);
fprintf('%.10g\n', EVSI);
fprintf('%.10g\n', ENGS);
fprintf('%.10g\n', efficiency);
fprintf('%.10g\n', break_even);
fprintf('%.10g\n', do_survey);
print_row([mean_p var_p sd_p ploss_p]);
print_row([mean_s var_s sd_s ploss_s]);
fprintf('%.10g\n', net_mean_s);
print_row(R_grid);
print_row(CE_prior);
print_row(CE_survey);
fprintf('%.10g\n', R_star);
print_row(p_grid);
print_mat(EMV_scan);
print_row(best_scan);
fprintf('%.10g\n', p_star);
fprintf('%.10g\n', sum(prior));
fprintf('%.10g\n', sum(marginal));
print_row(post_row_sums);
fprintf('%.10g\n', min_EOL - EVPI);

function idx = argmax(v)
    idx = 1;
    for i = 2:length(v)
        if v(i) > v(idx)
            idx = i;
        end
    end
end

function [mu, va, sd, pl] = risk_stats(prob, val)
    mu = 0;
    ex2 = 0;
    pl = 0;
    for i = 1:length(val)
        mu = mu + prob(i) * val(i);
        ex2 = ex2 + prob(i) * val(i) * val(i);
        if val(i) < 0
            pl = pl + prob(i);
        end
    end
    va = ex2 - mu * mu;
    sd = sqrt(va);
end

function ce = ce_of(prob, val, R)
    acc = 0;
    for i = 1:length(val)
        acc = acc + prob(i) * exp(-val(i) / R);
    end
    ce = -R * log(acc);
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function print_mat(M)
    [r, c] = size(M);
    for i = 1:r
        for j = 1:c
            fprintf('%.10g\n', M(i, j));
        end
    end
end
