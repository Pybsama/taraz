% Airline/hotel overbooking: choosing the booking
% limit B for a capacity C when each booked customer
% shows up independently with probability q. The
% revenue-management course topic that emsr/emsrb
% (nested fare-class protection) do not cover: here
% there is one fare class and the decision is how
% far past physical capacity to sell.
%
% Instance (constructed exercise data, stated
% assumptions, not a real flight): C = 100 seats,
% fare f = 300 per boarded passenger, denied-
% boarding cost d = 800 per bumped passenger
% (compensation plus reaccommodation, net), show-up
% probability q = 0.90. With S ~ Binomial(B, q)
% show-ups at booking limit B, profit is
%   pi(B) = f*min(S,C) - d*max(S-C,0),
% spoilage is max(C-S,0) empty seats and denied
% boardings are max(S-C,0). Expectations are exact
% sums over the binomial pmf (binopdf).
%
% Marginal analysis: the (B+1)-th booking shows up
% with probability q; it then earns f if the first
% B produced at most C-1 show-ups and costs d if
% they produced C or more, so
%   pi(B+1)-pi(B) = q*(f*P(S_B<=C-1) - d*P(S_B>=C))
% and the booking is accepted while
%   P(S_B>=C) < f/(f+d)   (critical fractile).
% The script checks this identity against the
% differenced profit curve, walks the marginal
% rule to the optimum,
% and compares against no overbooking (B = C) and
% the naive mean-based limit ceil(C/q) that targets
% E[S] = C and ignores the cost asymmetry.
%
% Two distributional robustness checks follow.
% (1) Normal approximation S ~ N(Bq, Bq(1-q)) with
% continuity correction in the marginal rule, and
% the normal loss function for E[max(S-C,0)].
% (2) Beta-binomial show-ups: the show-up rate
% itself is Beta(alpha,beta) with alpha = 45,
% beta = 5 (mean 0.90, same as q, but correlated
% show-ups, e.g. weather or a connecting bank), so
% Var(S) is inflated by (alpha+beta+B)/(alpha+beta+1)
% over the binomial. The beta-binomial pmf is built
% from gammaln. Its optimum is more conservative.
% Sensitivity: optimal B and profit as q varies over
% [0.80 0.85 0.90 0.95] and d over
% [200 400 800 1600 3200].
%
% Print order (one number per line): C f d q alpha
% beta; curve rows B = 100..120, each [B Eprofit
% Edenied Espoil P(denied>0) load_factor];
% marginal rows B = 100..115, each [B P(S_B>=C)
% delta_profit]; crit_fractile d/(f+d); B_star
% profit_star Edenied_star Espoil_star Pdenied_star
% load_star; B_noover profit_noover; B_naive
% profit_naive Edenied_naive Espoil_naive;
% gain_vs_noover gain_vs_noover_pct gain_vs_naive;
% B_norm profit_norm_approx_at_Bstar
% norm_approx_error; bb_var_inflation B_bb
% profit_bb_at_Bbb profit_bb_at_Bstar
% Edenied_bb_at_Bbb Edenied_bb_at_Bstar
% profit_bin_at_Bbb; sensitivity q rows [q B_star
% profit]; sensitivity d rows [d B_star profit];
% checks: max |pmf sum - 1| over curve, max
% |Edenied - Espoil - (Bq - C)| over curve, max
% |marginal delta - profit difference|, bb pmf sum
% at B_bb minus 1.

C = 100;
f = 300;
d = 800;
q = 0.90;
alpha = 45;
beta = 5;

% --- exact binomial curve B = 100..120 ---------------
Bs = 100:120;
nB = length(Bs);
curve = zeros(nB, 6);
chk_pmf = 0;
chk_ident = 0;
for i = 1:nB
    B = Bs(i);
    st = bin_stats(B, q, C, f, d);
    curve(i, :) = [B st(1) st(2) st(3) st(4) st(5) / C];
    if abs(st(6) - 1) > chk_pmf
        chk_pmf = abs(st(6) - 1);
    end
    ident = abs(st(2) - st(3) - (B * q - C));
    if ident > chk_ident
        chk_ident = ident;
    end
end

% --- marginal rule ------------------------------------
marg = zeros(16, 3);
chk_marg = 0;
for i = 1:16
    B = 99 + i;
    p_ge = 1 - binocdf(C - 1, B, q);
    delta = q * (f * (1 - p_ge) - d * p_ge);
    marg(i, :) = [B p_ge delta];
    err = abs(delta - (curve(i + 1, 2) - curve(i, 2)));
    if err > chk_marg
        chk_marg = err;
    end
end
crit = f / (f + d);

% --- optimum by scan, and the two benchmarks ----------
[B_star, profit_star] = opt_bin(q, d, C, f);
st_star = bin_stats(B_star, q, C, f, d);
st_noover = bin_stats(C, q, C, f, d);
B_naive = ceil(C / q);
st_naive = bin_stats(B_naive, q, C, f, d);

% --- normal approximation ------------------------------
B_norm = C;
for B = C:140
    mu = B * q;
    sd = sqrt(B * q * (1 - q));
    p_ge_n = 1 - normcdf((C - 0.5 - mu) / sd);
    if p_ge_n < crit
        B_norm = B + 1;
    end
end
mu_s = B_star * q;
sd_s = sqrt(B_star * q * (1 - q));
z_s = (C - mu_s) / sd_s;
edenied_norm = sd_s * (normpdf(z_s) ...
               - z_s * (1 - normcdf(z_s)));
eboarded_norm = mu_s - edenied_norm;
profit_norm = f * eboarded_norm - d * edenied_norm;

% --- beta-binomial robustness --------------------------
bb_var_inflation = (alpha + beta + B_star) ...
                   / (alpha + beta + 1);
B_bb = C;
profit_bb_best = -1e18;
for B = 100:115
    st = bb_stats(B, alpha, beta, C, f, d);
    if st(1) > profit_bb_best
        profit_bb_best = st(1);
        B_bb = B;
    end
end
st_bb = bb_stats(B_bb, alpha, beta, C, f, d);
st_bb_at_star = bb_stats(B_star, alpha, beta, C, f, d);
st_bin_at_bb = bin_stats(B_bb, q, C, f, d);

% --- sensitivity ---------------------------------------
qs = [0.80 0.85 0.90 0.95];
sens_q = zeros(4, 3);
for i = 1:4
    [b_i, p_i] = opt_bin(qs(i), d, C, f);
    sens_q(i, :) = [qs(i) b_i p_i];
end
ds = [200 400 800 1600 3200];
sens_d = zeros(5, 3);
for i = 1:5
    [b_i, p_i] = opt_bin(q, ds(i), C, f);
    sens_d(i, :) = [ds(i) b_i p_i];
end

% --- print ----------------------------------------------
fprintf('%.10g\n', C);
fprintf('%.10g\n', f);
fprintf('%.10g\n', d);
fprintf('%.10g\n', q);
fprintf('%.10g\n', alpha);
fprintf('%.10g\n', beta);
print_mat(curve);
print_mat(marg);
fprintf('%.10g\n', crit);
fprintf('%.10g\n', d / (f + d));
fprintf('%.10g\n', B_star);
fprintf('%.10g\n', profit_star);
fprintf('%.10g\n', st_star(2));
fprintf('%.10g\n', st_star(3));
fprintf('%.10g\n', st_star(4));
fprintf('%.10g\n', st_star(5) / C);
fprintf('%.10g\n', C);
fprintf('%.10g\n', st_noover(1));
fprintf('%.10g\n', B_naive);
fprintf('%.10g\n', st_naive(1));
fprintf('%.10g\n', st_naive(2));
fprintf('%.10g\n', st_naive(3));
fprintf('%.10g\n', profit_star - st_noover(1));
fprintf('%.10g\n', 100 * (profit_star - st_noover(1)) ...
        / st_noover(1));
fprintf('%.10g\n', profit_star - st_naive(1));
fprintf('%.10g\n', B_norm);
fprintf('%.10g\n', profit_norm);
fprintf('%.10g\n', profit_norm - profit_star);
fprintf('%.10g\n', bb_var_inflation);
fprintf('%.10g\n', B_bb);
fprintf('%.10g\n', st_bb(1));
fprintf('%.10g\n', st_bb_at_star(1));
fprintf('%.10g\n', st_bb(2));
fprintf('%.10g\n', st_bb_at_star(2));
fprintf('%.10g\n', st_bin_at_bb(1));
print_mat(sens_q);
print_mat(sens_d);
fprintf('%.10g\n', chk_pmf);
fprintf('%.10g\n', chk_ident);
fprintf('%.10g\n', chk_marg);
fprintf('%.10g\n', st_bb(6) - 1);

function st = bin_stats(B, q, C, f, d)
    % [Eprofit Edenied Espoil P(denied>0) Eboarded pmfsum]
    st = zeros(1, 6);
    for k = 0:B
        p = binopdf(k, B, q);
        boarded = min(k, C);
        denied = max(k - C, 0);
        spoil = max(C - k, 0);
        st(1) = st(1) + p * (f * boarded - d * denied);
        st(2) = st(2) + p * denied;
        st(3) = st(3) + p * spoil;
        if k > C
            st(4) = st(4) + p;
        end
        st(5) = st(5) + p * boarded;
        st(6) = st(6) + p;
    end
end

function st = bb_stats(B, alpha, beta, C, f, d)
    % beta-binomial version of bin_stats
    st = zeros(1, 6);
    lbeta_ab = gammaln(alpha) + gammaln(beta) ...
               - gammaln(alpha + beta);
    for k = 0:B
        logp = gammaln(B + 1) - gammaln(k + 1) ...
               - gammaln(B - k + 1) ...
               + gammaln(k + alpha) ...
               + gammaln(B - k + beta) ...
               - gammaln(B + alpha + beta) - lbeta_ab;
        p = exp(logp);
        boarded = min(k, C);
        denied = max(k - C, 0);
        spoil = max(C - k, 0);
        st(1) = st(1) + p * (f * boarded - d * denied);
        st(2) = st(2) + p * denied;
        st(3) = st(3) + p * spoil;
        if k > C
            st(4) = st(4) + p;
        end
        st(5) = st(5) + p * boarded;
        st(6) = st(6) + p;
    end
end

function [b_best, p_best] = opt_bin(q, d, C, f)
    % optimum by the marginal rule: keep accepting
    % while q*(f*P(S_B<=C-1) - d*P(S_B>=C)) > 0;
    % the witness brute-force scans B to confirm
    b_best = C;
    while true
        p_ge = 1 - binocdf(C - 1, b_best, q);
        if q * (f * (1 - p_ge) - d * p_ge) > 0
            b_best = b_best + 1;
        else
            break;
        end
    end
    st = bin_stats(b_best, q, C, f, d);
    p_best = st(1);
end

function print_mat(M)
    [r, c] = size(M);
    for i = 1:r
        for j = 1:c
            fprintf('%.10g\n', M(i, j));
        end
    end
end
