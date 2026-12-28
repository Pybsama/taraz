% ABC/XYZ inventory classification with differentiated
% cycle-service-level safety stock: the classic
% two-dimensional segmentation of a stock-keeping
% assortment, carried through to a replenishment
% policy per segment and priced against uniform
% service for every item.
%
% Instance (constructed exercise data, not a measured
% warehouse): n = 12 SKUs, 12 months of demand history
% per SKU (rows of M), unit cost c(i), replenishment
% lead time L(i) in months. Monthly demands are treated
% as iid normal with the sample mean mu(i) and sample
% standard deviation sd(i) (n-1 denominator) of the
% 12 observations; annual demand D(i) = 12*mu(i).
%
% ABC (value): rank SKUs by annual usage value
% D(i)*c(i), descending. Walking down the ranking, an
% item is A while the cumulative value share BEFORE it
% is below cutA = 0.80, B while that share is below
% cutB = 0.95, and C otherwise; the item that crosses
% a cutoff therefore still belongs to the higher class.
% XYZ (predictability): coefficient of variation
% CV(i) = sd(i)/mu(i); X if CV < 0.5, Y if CV < 1.0,
% Z otherwise. The 3x3 grid is summarised by item
% counts and by annual-usage-value shares.
%
% Policy: cycle service level by ABC class only --
% A 99%, B 95%, C 90% -- because a stockout of an A
% item costs the most margin; XYZ does not change the
% target but enters through sd(i), so erratic Z items
% automatically carry more safety stock per unit of
% mean demand. With z = norminv(service), lead-time
% demand sd sigmaL(i) = sd(i)*sqrt(L(i)) (iid months),
% safety stock SS(i) = z*sigmaL(i) and reorder point
% ROP(i) = mu(i)*L(i) + SS(i). Order quantity is the
% EOQ with fixed order cost K = 50 and holding rate
% hrate = 0.25 of unit cost per year, so cycles per
% year = D(i)/Q(i). Expected shortage per cycle is
% ESC(i) = sigmaL(i)*G(z) with the standard normal
% loss function G(z) = phi(z) - z*(1 - Phi(z)); fill
% rate = 1 - ESC(i)/Q(i). Safety-stock investment is
% sum c(i)*SS(i) and its holding cost hrate times that.
%
% Comparisons: the differentiated policy is priced
% against uniform 95% and uniform 99% service for all
% 12 SKUs (same SS/ESC machinery, one z for all), and
% a sensitivity table re-prices five service triples
% (A,B,C). Two classification sensitivities close the
% workflow: ABC cutoffs (0.70,0.90), (0.80,0.95),
% (0.85,0.97) and XYZ CV cutoffs (0.4,0.8), (0.5,1.0),
% (0.6,1.2), each with class counts (and, for ABC,
% value shares), showing how many SKUs change segment
% when the textbook thresholds move.
%
% Printed values, in order (all unlabeled, %.10g):
%   n; months; K; hrate; cutA; cutB; cvX; cvY;
%   service A, B, C; c(1..n); L(1..n);
%   per item: mu, sd, CV, annual D, usage value,
%     value share %, ABC code (1/2/3), XYZ code;
%   ranking: item indices in descending value order,
%     then cumulative value share % after each;
%   ABC summary per class: count, item share %,
%     value, value share %;
%   XYZ summary per class: count, item share %,
%     value, value share %;
%   3x3 grid counts (row-major A..C x X..Z),
%     then 3x3 grid value shares % (row-major);
%   policy per item: service, z, sigmaL, SS units,
%     SS value, ROP, EOQ Q, cycles/year, ESC/cycle,
%     expected shortage units/year, fill rate %;
%   differentiated totals: SS value, holding/year,
%     shortage units/year, overall fill rate %
%     (1 - total shortage / total annual demand);
%   uniform 95% totals (same four), then SS-value
%     difference vs differentiated (absolute, %);
%   uniform 99% totals (same four), then SS-value
%     difference vs differentiated (absolute, %);
%   sensitivity, one row per service triple:
%     service A, B, C, SS value, holding/year,
%     shortage units/year, overall fill rate %;
%   ABC cutoff sensitivity, one row per cutoff pair:
%     cutA, cutB, counts A, B, C, value shares A, B, C;
%   XYZ cutoff sensitivity, one row per cutoff pair:
%     cvX, cvY, counts X, Y, Z.

n = 12;
months = 12;
K = 50;
hrate = 0.25;
cutA = 0.8;
cutB = 0.95;
cvX = 0.5;
cvY = 1;
svc = [0.99 0.95 0.9];
c = [40 80 40 10 25 15 60 3 200 8 20 5];
L = [1 2 1 0.5 1.5 1 2 0.5 3 1 1 2];
M = [980 1020 990 1010 1005 995 1015 985 1000 1025 975 1000; ...
     50 900 20 1200 80 10 800 40 1100 100 30 700; ...
     500 520 480 510 495 505 515 490 500 525 485 500; ...
     20 90 30 100 40 25 85 35 95 28 80 45; ...
     0 200 0 300 5 150 0 250 2 180 0 220; ...
     300 280 320 290 310 295 305 285 315 300 290 310; ...
     30 180 50 200 60 40 170 55 150 45 190 70; ...
     1000 1050 950 1020 980 1010 990 1030 970 1000 1015 985; ...
     20 25 18 22 24 19 21 23 20 22 18 24; ...
     400 100 600 200 500 150 550 250 450 120 580 220; ...
     150 160 140 155 145 150 158 142 152 148 155 150; ...
     0 8 0 10 0 7 0 9 0 8 0 6];

fprintf('%.10g\n', n);
fprintf('%.10g\n', months);
fprintf('%.10g\n', K);
fprintf('%.10g\n', hrate);
fprintf('%.10g\n', cutA);
fprintf('%.10g\n', cutB);
fprintf('%.10g\n', cvX);
fprintf('%.10g\n', cvY);
for i = 1:3
    fprintf('%.10g\n', svc(i));
end
for i = 1:n
    fprintf('%.10g\n', c(i));
end
for i = 1:n
    fprintf('%.10g\n', L(i));
end

% --- per-item demand statistics and classification ---
mu = zeros(1, n);
sd = zeros(1, n);
cv = zeros(1, n);
D = zeros(1, n);
val = zeros(1, n);
for i = 1:n
    mu(i) = mean(M(i, :));
    sd(i) = std(M(i, :));
    cv(i) = sd(i) / mu(i);
    D(i) = 12 * mu(i);
    val(i) = D(i) * c(i);
end
total_val = sum(val);
abc = classify_abc(val, n, cutA, cutB);
xyz = classify_xyz(cv, n, cvX, cvY);
for i = 1:n
    fprintf('%.10g\n', mu(i));
    fprintf('%.10g\n', sd(i));
    fprintf('%.10g\n', cv(i));
    fprintf('%.10g\n', D(i));
    fprintf('%.10g\n', val(i));
    fprintf('%.10g\n', 100 * val(i) / total_val);
    fprintf('%.10g\n', abc(i));
    fprintf('%.10g\n', xyz(i));
end

% --- ranking and cumulative value share ---
[sorted_val, idx] = sort(val, 'descend');
for r = 1:n
    fprintf('%.10g\n', idx(r));
end
cum = 0;
for r = 1:n
    cum = cum + sorted_val(r);
    fprintf('%.10g\n', 100 * cum / total_val);
end

% --- ABC and XYZ class summaries ---
for k = 1:3
    cnt = 0;
    v = 0;
    for i = 1:n
        if abc(i) == k
            cnt = cnt + 1;
            v = v + val(i);
        end
    end
    fprintf('%.10g\n', cnt);
    fprintf('%.10g\n', 100 * cnt / n);
    fprintf('%.10g\n', v);
    fprintf('%.10g\n', 100 * v / total_val);
end
for k = 1:3
    cnt = 0;
    v = 0;
    for i = 1:n
        if xyz(i) == k
            cnt = cnt + 1;
            v = v + val(i);
        end
    end
    fprintf('%.10g\n', cnt);
    fprintf('%.10g\n', 100 * cnt / n);
    fprintf('%.10g\n', v);
    fprintf('%.10g\n', 100 * v / total_val);
end

% --- 3x3 grid: counts, then value shares ---
for a = 1:3
    for x = 1:3
        cnt = 0;
        for i = 1:n
            if abc(i) == a && xyz(i) == x
                cnt = cnt + 1;
            end
        end
        fprintf('%.10g\n', cnt);
    end
end
for a = 1:3
    for x = 1:3
        v = 0;
        for i = 1:n
            if abc(i) == a && xyz(i) == x
                v = v + val(i);
            end
        end
        fprintf('%.10g\n', 100 * v / total_val);
    end
end

% --- differentiated policy, per item ---
svc_item = zeros(1, n);
for i = 1:n
    svc_item(i) = svc(abc(i));
end
for i = 1:n
    z = norminv(svc_item(i));
    sigmaL = sd(i) * sqrt(L(i));
    ss = z * sigmaL;
    rop = mu(i) * L(i) + ss;
    Q = sqrt(2 * K * D(i) / (hrate * c(i)));
    esc = sigmaL * loss_g(z);
    fprintf('%.10g\n', svc_item(i));
    fprintf('%.10g\n', z);
    fprintf('%.10g\n', sigmaL);
    fprintf('%.10g\n', ss);
    fprintf('%.10g\n', c(i) * ss);
    fprintf('%.10g\n', rop);
    fprintf('%.10g\n', Q);
    fprintf('%.10g\n', D(i) / Q);
    fprintf('%.10g\n', esc);
    fprintf('%.10g\n', esc * D(i) / Q);
    fprintf('%.10g\n', 100 * (1 - esc / Q));
end

% --- totals: differentiated vs uniform service ---
[ssv_d, hold_d, short_d, fill_d] = ...
    policy_totals(svc_item, mu, sd, D, c, L, n, K, hrate);
fprintf('%.10g\n', ssv_d);
fprintf('%.10g\n', hold_d);
fprintf('%.10g\n', short_d);
fprintf('%.10g\n', fill_d);
uniforms = [0.95 0.99];
for u = 1:2
    svc_u = uniforms(u) * ones(1, n);
    [ssv_u, hold_u, short_u, fill_u] = ...
        policy_totals(svc_u, mu, sd, D, c, L, n, K, hrate);
    fprintf('%.10g\n', ssv_u);
    fprintf('%.10g\n', hold_u);
    fprintf('%.10g\n', short_u);
    fprintf('%.10g\n', fill_u);
    fprintf('%.10g\n', ssv_u - ssv_d);
    fprintf('%.10g\n', 100 * (ssv_u - ssv_d) / ssv_d);
end

% --- sensitivity to the service triple ---
triples = [0.99 0.95 0.9; 0.98 0.95 0.9; ...
           0.99 0.97 0.95; 0.95 0.95 0.95; ...
           0.99 0.99 0.99];
for r = 1:5
    svc_r = zeros(1, n);
    for i = 1:n
        svc_r(i) = triples(r, abc(i));
    end
    [ssv_r, hold_r, short_r, fill_r] = ...
        policy_totals(svc_r, mu, sd, D, c, L, n, K, hrate);
    fprintf('%.10g\n', triples(r, 1));
    fprintf('%.10g\n', triples(r, 2));
    fprintf('%.10g\n', triples(r, 3));
    fprintf('%.10g\n', ssv_r);
    fprintf('%.10g\n', hold_r);
    fprintf('%.10g\n', short_r);
    fprintf('%.10g\n', fill_r);
end

% --- sensitivity to the ABC cutoffs ---
abc_cuts = [0.7 0.9; 0.8 0.95; 0.85 0.97];
for r = 1:3
    abc_r = classify_abc(val, n, abc_cuts(r, 1), ...
                         abc_cuts(r, 2));
    fprintf('%.10g\n', abc_cuts(r, 1));
    fprintf('%.10g\n', abc_cuts(r, 2));
    for k = 1:3
        cnt = 0;
        for i = 1:n
            if abc_r(i) == k
                cnt = cnt + 1;
            end
        end
        fprintf('%.10g\n', cnt);
    end
    for k = 1:3
        v = 0;
        for i = 1:n
            if abc_r(i) == k
                v = v + val(i);
            end
        end
        fprintf('%.10g\n', 100 * v / total_val);
    end
end

% --- sensitivity to the XYZ cutoffs ---
xyz_cuts = [0.4 0.8; 0.5 1; 0.6 1.2];
for r = 1:3
    xyz_r = classify_xyz(cv, n, xyz_cuts(r, 1), ...
                          xyz_cuts(r, 2));
    fprintf('%.10g\n', xyz_cuts(r, 1));
    fprintf('%.10g\n', xyz_cuts(r, 2));
    for k = 1:3
        cnt = 0;
        for i = 1:n
            if xyz_r(i) == k
                cnt = cnt + 1;
            end
        end
        fprintf('%.10g\n', cnt);
    end
end

% ABC codes 1/2/3 by cumulative value share before
% the item in descending usage-value order.
function abc = classify_abc(val, n, cutA, cutB)
    [sorted_val, idx] = sort(val, 'descend');
    total = sum(val);
    abc = zeros(1, n);
    cum_before = 0;
    for r = 1:n
        if cum_before < cutA
            abc(idx(r)) = 1;
        elseif cum_before < cutB
            abc(idx(r)) = 2;
        else
            abc(idx(r)) = 3;
        end
        cum_before = cum_before + sorted_val(r) / total;
    end
end

% XYZ codes 1/2/3 by coefficient of variation.
function xyz = classify_xyz(cv, n, cvX, cvY)
    xyz = zeros(1, n);
    for i = 1:n
        if cv(i) < cvX
            xyz(i) = 1;
        elseif cv(i) < cvY
            xyz(i) = 2;
        else
            xyz(i) = 3;
        end
    end
end

% Standard normal loss function G(z) = E[max(Z-z,0)].
function g = loss_g(z)
    phi = exp(-z * z / 2) / sqrt(2 * pi);
    g = phi - z * (1 - normcdf(z));
end

% Totals for a per-item service-level vector:
% safety-stock value, its annual holding cost,
% expected shortage units per year, overall fill %.
function [ssv, hold, short_yr, fill] = ...
        policy_totals(svc_item, mu, sd, D, c, L, n, K, hrate)
    ssv = 0;
    short_yr = 0;
    for i = 1:n
        z = norminv(svc_item(i));
        sigmaL = sd(i) * sqrt(L(i));
        ssv = ssv + c(i) * z * sigmaL;
        Q = sqrt(2 * K * D(i) / (hrate * c(i)));
        esc = sigmaL * loss_g(z);
        short_yr = short_yr + esc * D(i) / Q;
    end
    hold = hrate * ssv;
    fill = 100 * (1 - short_yr / sum(D));
end
