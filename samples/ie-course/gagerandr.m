% Gage R&R, crossed ANOVA method (measurement systems
% analysis): 10 parts measured by 3 operators, 3 trials
% each, two-way random-effects ANOVA with interaction,
% variance components (repeatability EV, reproducibility
% AV, part-to-part PV), percent study variation, percent
% tolerance, number of distinct categories (ndc), the
% AIAG acceptability verdict, the pooled no-interaction
% variant, and a sensitivity check on two subsets
% (2 trials only; 2 operators only).
%
% Instance (designed data, stated assumptions of the
% exercise, not measurements of a real gauge). Response:
% a shaft diameter in mm, nominal 25.000, specification
% 24.900 to 25.100, so the tolerance width is 0.200 mm.
% The 90 readings in Y were generated once, outside
% Taraz, from the crossed random-effects model
%   y_ijk = 25 + P_i + O_j + (PO)_ij + e_ijk
% with P_i ~ N(0, 0.030^2), O_j ~ N(0, 0.004^2),
% (PO)_ij ~ N(0, 0.003^2), e_ijk ~ N(0, 0.005^2),
% drawn in that order (parts, operators, interactions,
% errors) from numpy.random.default_rng(2613) and
% rounded to 0.001 mm, the gauge resolution. The
% witness regenerates the data from that seed and model
% and checks every entry of Y. Y has one row per
% part-operator cell, part-major then operator (row
% (i-1)*3 + j is part i, operator j), and one column
% per trial. The analysis must recover, from the numbers
% alone, a part-to-part sd near 0.030, repeatability
% near 0.005 and a smaller operator component.
%
% Method. Balanced crossed design, p = 10 parts,
% o = 3 operators, r = 3 trials, N = 90. Sums of
% squares from the cell, part and operator means:
%   SS_P  = o*r*sum_i  (mean_i.. - grand)^2,  df p-1
%   SS_O  = p*r*sum_j  (mean_.j. - grand)^2,  df o-1
%   SS_PO = r*sum_ij (mean_ij. - mean_i.. - mean_.j.
%                     + grand)^2,            df (p-1)(o-1)
%   SS_E  = sum_ijk (y_ijk - mean_ij.)^2,     df p*o*(r-1)
% Parts and operators are random effects, so the F
% denominators are the interaction mean square:
% F_P = MS_P/MS_PO, F_O = MS_O/MS_PO and
% F_PO = MS_PO/MS_E, with p-values from fcdf. Alpha is
% 0.05 for the F tests; the AIAG pooling rule below
% uses 0.25 for the interaction.
%
% Variance components by expected mean squares:
%   var_e  = MS_E                          (repeatability)
%   var_PO = (MS_PO - MS_E) / r            (interaction)
%   var_O  = (MS_O - MS_PO) / (p*r)        (operator)
%   var_P  = (MS_P - MS_PO) / (o*r)        (part-to-part)
% A negative component estimate is truncated to zero
% before any sum is formed (the raw estimates are
% printed so the truncation is auditable). Then
%   EV  = sqrt(var_e)
%   AV  = sqrt(var_O + var_PO)   (reproducibility,
%         operator plus operator-by-part interaction)
%   GRR = sqrt(var_e + var_O + var_PO)
%   PV  = sqrt(var_P)
%   TV  = sqrt(GRR^2 + PV^2)     (total variation)
% For each component the script prints variance, sd,
% percent contribution (100*var/TV^2), percent study
% variation (100*sd/TV, the 6-sigma study spread ratio,
% identical with or without the 6), 6*sd, and percent
% tolerance (100*6*sd / 0.200). The number of distinct
% categories is ndc = floor(1.41*PV/GRR), truncated as
% AIAG prescribes; the untruncated ratio is printed
% too. Verdict codes, applied separately to percent
% study variation and to percent tolerance: 1 if under
% 10 (acceptable), 2 if 10 to 30 (conditional: may be
% acceptable for the application, improvement should be
% sought), 3 if over 30 (unacceptable). ndc >= 5 is the
% companion AIAG requirement for process control use.
%
% Pooled variant. If the interaction is not significant
% at the AIAG pooling level 0.25, SS_PO is pooled into
% the error: SS_Epool = SS_PO + SS_E on
% (p-1)(o-1) + p*o*(r-1) df, F tests use MS_Epool as
% denominator, and the components become
% var_e = MS_Epool, var_O = (MS_O - MS_Epool)/(p*r),
% var_P = (MS_P - MS_Epool)/(o*r), with no interaction
% component; AV is then the operator sd alone. Printed
% are the pooled table entries, components, percent GRR
% (study and tolerance), ndc, and the change in both
% percentages against the full model.
%
% Sensitivity. The same full-model analysis is rerun
% on two subsets of the same readings: trials 1-2 only
% (p = 10, o = 3, r = 2) and operators 1-2 only
% (p = 10, o = 2, r = 3). These are recomputations on
% fewer readings, not precision formulas: the point
% estimates themselves move, a component can truncate
% to zero, and the verdict is re-read on each subset.
%
% Printed values, in order: p; o; r; N; spec lo; spec
% hi; tolerance width; alpha; pooling alpha; Y row by
% row (30x3); grand mean; part means (10); operator
% means (3); cell means row by row (30); operator mean
% range; part mean range; ANOVA SS for part, operator,
% interaction, repeatability (4); df (4); MS (4);
% F for part, operator, interaction (3); p-values (3);
% SS total; df total; SS parts sum minus SS total (a
% zero check); raw variance estimates for operator,
% interaction, part (3); then for the components EV,
% operator, interaction, AV, GRR, PV, TV in that
% order: used variance (7), sd (7), percent
% contribution (7), percent study variation (7),
% 6*sd (7), percent tolerance (7); ndc raw ratio; ndc
% truncated; verdict code on percent study variation;
% verdict code on percent tolerance; flag ndc >= 5;
% flag interaction p over 0.25 (pooling recommended);
% sd AV / sd EV; pooled: SS error pooled; df; MS;
% F part; p part; F operator; p operator; variance
% (EV, AV, GRR, PV, TV: 5); sd (5); percent study
% variation (5); percent tolerance of GRR; ndc raw;
% ndc truncated; percent GRR study pooled minus full;
% percent tolerance pooled minus full; then for each
% sensitivity subset, trials-2 first and operators-2
% second: p; o; r; MS interaction; MS repeatability;
% F interaction; p interaction; raw interaction
% variance estimate; sd (EV, AV, GRR, PV, TV: 5);
% percent GRR study; percent tolerance; ndc raw; ndc
% truncated; percent GRR study minus full.
% One number per line, %.10g.

p = 10;
o = 3;
r = 3;
N = p * o * r;
spec_lo = 24.900;
spec_hi = 25.100;
tol_width = spec_hi - spec_lo;
alpha = 0.05;
pool_alpha = 0.25;

% Readings (mm), rows part-major then operator,
% columns trials 1..3. Generated as stated above.
Y = [24.992 24.983 24.998;
     24.993 24.994 24.986;
     24.992 25.000 24.989;
     24.999 25.004 25.002;
     25.008 25.004 24.998;
     25.014 25.007 25.008;
     25.020 25.013 25.015;
     25.017 25.017 25.023;
     25.019 25.024 25.018;
     25.001 25.012 25.011;
     25.009 25.011 25.018;
     25.026 25.026 25.019;
     25.008 25.008 25.011;
     25.024 25.021 25.019;
     25.032 25.018 25.020;
     25.015 25.032 25.019;
     25.035 25.028 25.026;
     25.036 25.030 25.028;
     24.958 24.969 24.977;
     24.971 24.964 24.964;
     24.969 24.975 24.975;
     24.957 24.969 24.963;
     24.978 24.968 24.975;
     24.974 24.973 24.967;
     25.013 25.002 25.013;
     25.012 25.004 25.010;
     25.010 25.009 25.021;
     24.929 24.930 24.932;
     24.939 24.942 24.934;
     24.942 24.940 24.945];

% Means of the full study.
cell_means = zeros(p * o, 1);
for c = 1:p * o
    cell_means(c) = sum(Y(c, :)) / r;
end
part_means = zeros(p, 1);
for i = 1:p
    s = 0;
    for j = 1:o
        s = s + cell_means((i - 1) * o + j);
    end
    part_means(i) = s / o;
end
op_means = zeros(o, 1);
for j = 1:o
    s = 0;
    for i = 1:p
        s = s + cell_means((i - 1) * o + j);
    end
    op_means(j) = s / p;
end
grand_mean = sum(part_means) / p;
op_range = max(op_means) - min(op_means);
part_range = max(part_means) - min(part_means);

% Full model, pooled variant and the two subsets all
% come from the one analysis routine below.
res = analyze(Y, p, o, r, tol_width);

Y_r2 = Y(:, 1:2);
res_r2 = analyze(Y_r2, p, o, 2, tol_width);

Y_o2 = zeros(p * 2, r);
row = 0;
for i = 1:p
    for j = 1:2
        row = row + 1;
        Y_o2(row, :) = Y((i - 1) * o + j, :);
    end
end
res_o2 = analyze(Y_o2, p, 2, r, tol_width);

% Component vectors of the full model, order EV,
% operator, interaction, AV, GRR, PV, TV.
comp_var = [res(25) res(26) res(27) res(28) res(29) ...
            res(30) res(31)];
comp_sd = [res(32) res(33) res(34) res(35) res(36) ...
           res(37) res(38)];
pct_contrib = 100 * comp_var / res(31);
pct_study = 100 * comp_sd / res(38);
six_sd = 6 * comp_sd;
pct_tol = 100 * six_sd / tol_width;

% Pooled component vectors, order EV, AV, GRR, PV, TV.
pool_var = [res(50) res(51) res(52) res(53) res(54)];
pool_sd = [res(55) res(56) res(57) res(58) res(59)];
pool_pct_study = 100 * pool_sd / res(59);

fprintf('%.10g\n', p);
fprintf('%.10g\n', o);
fprintf('%.10g\n', r);
fprintf('%.10g\n', N);
fprintf('%.10g\n', spec_lo);
fprintf('%.10g\n', spec_hi);
fprintf('%.10g\n', tol_width);
fprintf('%.10g\n', alpha);
fprintf('%.10g\n', pool_alpha);
print_matrix(Y);
fprintf('%.10g\n', grand_mean);
print_row(part_means');
print_row(op_means');
print_row(cell_means');
fprintf('%.10g\n', op_range);
fprintf('%.10g\n', part_range);
print_row(res(1:4)');
print_row(res(6:9)');
print_row(res(11:14)');
print_row(res(15:17)');
print_row(res(18:20)');
fprintf('%.10g\n', res(5));
fprintf('%.10g\n', res(10));
fprintf('%.10g\n', res(1) + res(2) + res(3) + res(4) ...
        - res(5));
fprintf('%.10g\n', res(22));
fprintf('%.10g\n', res(23));
fprintf('%.10g\n', res(24));
print_row(comp_var);
print_row(comp_sd);
print_row(pct_contrib);
print_row(pct_study);
print_row(six_sd);
print_row(pct_tol);
fprintf('%.10g\n', res(41));
fprintf('%.10g\n', res(42));
fprintf('%.10g\n', res(64));
fprintf('%.10g\n', res(65));
fprintf('%.10g\n', res(66));
fprintf('%.10g\n', res(67));
fprintf('%.10g\n', res(35) / res(32));
print_row(res(43:49)');
print_row(pool_var);
print_row(pool_sd);
print_row(pool_pct_study);
fprintf('%.10g\n', res(61));
fprintf('%.10g\n', res(62));
fprintf('%.10g\n', res(63));
fprintf('%.10g\n', res(60) - res(39));
fprintf('%.10g\n', res(61) - res(40));
print_subset(p, o, 2, res_r2, res(39));
print_subset(p, 2, r, res_o2, res(39));

function print_subset(pp, oo, rr, sres, pct_full)
    fprintf('%.10g\n', pp);
    fprintf('%.10g\n', oo);
    fprintf('%.10g\n', rr);
    fprintf('%.10g\n', sres(13));
    fprintf('%.10g\n', sres(14));
    fprintf('%.10g\n', sres(17));
    fprintf('%.10g\n', sres(20));
    fprintf('%.10g\n', sres(23));
    fprintf('%.10g\n', sres(32));
    fprintf('%.10g\n', sres(35));
    fprintf('%.10g\n', sres(36));
    fprintf('%.10g\n', sres(37));
    fprintf('%.10g\n', sres(38));
    fprintf('%.10g\n', sres(39));
    fprintf('%.10g\n', sres(40));
    fprintf('%.10g\n', sres(41));
    fprintf('%.10g\n', sres(42));
    fprintf('%.10g\n', sres(39) - pct_full);
end

% Crossed Gage R&R analysis of a balanced study.
% Ysub has pp*oo rows (part-major, then operator) and
% rr trial columns. Returns a 67-vector:
%   1:5   SS part, operator, interaction, error, total
%   6:10  df in the same order
%   11:14 MS part, operator, interaction, error
%   15:17 F part, operator, interaction
%   18:20 p-values in the same order
%   21:24 raw variance estimates: error, operator,
%         interaction, part
%   25:31 used variance: EV, operator, interaction,
%         AV, GRR, PV, TV
%   32:38 sd in the same order
%   39    percent GRR study variation
%   40    percent GRR tolerance
%   41    ndc raw ratio 1.41*PV/GRR
%   42    ndc truncated
%   43:45 pooled SS error, df, MS
%   46:49 pooled F part, p part, F operator, p operator
%   50:54 pooled variance: EV, AV, GRR, PV, TV
%   55:59 pooled sd in the same order
%   60    pooled percent GRR study variation
%   61    pooled percent GRR tolerance
%   62    pooled ndc raw ratio
%   63    pooled ndc truncated
%   64    verdict code on percent study variation
%   65    verdict code on percent tolerance
%   66    flag ndc >= 5
%   67    flag interaction p > 0.25
function res = analyze(Ysub, pp, oo, rr, tolw)
    cm = zeros(pp * oo, 1);
    for c = 1:pp * oo
        cm(c) = sum(Ysub(c, :)) / rr;
    end
    pm = zeros(pp, 1);
    for i = 1:pp
        s = 0;
        for j = 1:oo
            s = s + cm((i - 1) * oo + j);
        end
        pm(i) = s / oo;
    end
    om = zeros(oo, 1);
    for j = 1:oo
        s = 0;
        for i = 1:pp
            s = s + cm((i - 1) * oo + j);
        end
        om(j) = s / pp;
    end
    gm = sum(pm) / pp;

    ss_p = oo * rr * sum((pm - gm) .^ 2);
    ss_o = pp * rr * sum((om - gm) .^ 2);
    ss_po = 0;
    for i = 1:pp
        for j = 1:oo
            d = cm((i - 1) * oo + j) - pm(i) - om(j) + gm;
            ss_po = ss_po + rr * d^2;
        end
    end
    ss_e = 0;
    ss_t = 0;
    for i = 1:pp
        for j = 1:oo
            c = (i - 1) * oo + j;
            for k = 1:rr
                ss_e = ss_e + (Ysub(c, k) - cm(c))^2;
                ss_t = ss_t + (Ysub(c, k) - gm)^2;
            end
        end
    end

    df_p = pp - 1;
    df_o = oo - 1;
    df_po = (pp - 1) * (oo - 1);
    df_e = pp * oo * (rr - 1);
    df_t = pp * oo * rr - 1;
    ms_p = ss_p / df_p;
    ms_o = ss_o / df_o;
    ms_po = ss_po / df_po;
    ms_e = ss_e / df_e;

    f_p = ms_p / ms_po;
    f_o = ms_o / ms_po;
    f_po = ms_po / ms_e;
    p_p = 1 - fcdf(f_p, df_p, df_po);
    p_o = 1 - fcdf(f_o, df_o, df_po);
    p_po = 1 - fcdf(f_po, df_po, df_e);

    raw_e = ms_e;
    raw_o = (ms_o - ms_po) / (pp * rr);
    raw_po = (ms_po - ms_e) / rr;
    raw_part = (ms_p - ms_po) / (oo * rr);
    var_ev = raw_e;
    var_op = max(raw_o, 0);
    var_po = max(raw_po, 0);
    var_pv = max(raw_part, 0);
    var_av = var_op + var_po;
    var_grr = var_ev + var_av;
    var_tv = var_grr + var_pv;
    sd_ev = sqrt(var_ev);
    sd_op = sqrt(var_op);
    sd_po = sqrt(var_po);
    sd_av = sqrt(var_av);
    sd_grr = sqrt(var_grr);
    sd_pv = sqrt(var_pv);
    sd_tv = sqrt(var_tv);
    pct_grr = 100 * sd_grr / sd_tv;
    pct_tol_grr = 100 * 6 * sd_grr / tolw;
    ndc_raw = 1.41 * sd_pv / sd_grr;
    ndc = floor(ndc_raw);

    ss_ep = ss_po + ss_e;
    df_ep = df_po + df_e;
    ms_ep = ss_ep / df_ep;
    f_p_pool = ms_p / ms_ep;
    f_o_pool = ms_o / ms_ep;
    p_p_pool = 1 - fcdf(f_p_pool, df_p, df_ep);
    p_o_pool = 1 - fcdf(f_o_pool, df_o, df_ep);
    var_ev_pool = ms_ep;
    var_av_pool = max((ms_o - ms_ep) / (pp * rr), 0);
    var_pv_pool = max((ms_p - ms_ep) / (oo * rr), 0);
    var_grr_pool = var_ev_pool + var_av_pool;
    var_tv_pool = var_grr_pool + var_pv_pool;
    sd_ev_pool = sqrt(var_ev_pool);
    sd_av_pool = sqrt(var_av_pool);
    sd_grr_pool = sqrt(var_grr_pool);
    sd_pv_pool = sqrt(var_pv_pool);
    sd_tv_pool = sqrt(var_tv_pool);
    pct_grr_pool = 100 * sd_grr_pool / sd_tv_pool;
    pct_tol_pool = 100 * 6 * sd_grr_pool / tolw;
    ndc_raw_pool = 1.41 * sd_pv_pool / sd_grr_pool;
    ndc_pool = floor(ndc_raw_pool);

    if pct_grr < 10
        verdict_study = 1;
    elseif pct_grr <= 30
        verdict_study = 2;
    else
        verdict_study = 3;
    end
    if pct_tol_grr < 10
        verdict_tol = 1;
    elseif pct_tol_grr <= 30
        verdict_tol = 2;
    else
        verdict_tol = 3;
    end
    ndc_ok = double(ndc >= 5);
    pool_flag = double(p_po > 0.25);

    res = [ss_p; ss_o; ss_po; ss_e; ss_t;
           df_p; df_o; df_po; df_e; df_t;
           ms_p; ms_o; ms_po; ms_e;
           f_p; f_o; f_po;
           p_p; p_o; p_po;
           raw_e; raw_o; raw_po; raw_part;
           var_ev; var_op; var_po; var_av; var_grr;
           var_pv; var_tv;
           sd_ev; sd_op; sd_po; sd_av; sd_grr; sd_pv;
           sd_tv;
           pct_grr; pct_tol_grr; ndc_raw; ndc;
           ss_ep; df_ep; ms_ep;
           f_p_pool; p_p_pool; f_o_pool; p_o_pool;
           var_ev_pool; var_av_pool; var_grr_pool;
           var_pv_pool; var_tv_pool;
           sd_ev_pool; sd_av_pool; sd_grr_pool;
           sd_pv_pool; sd_tv_pool;
           pct_grr_pool; pct_tol_pool; ndc_raw_pool;
           ndc_pool;
           verdict_study; verdict_tol; ndc_ok; pool_flag];
end

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end

function print_matrix(A)
    for i = 1:size(A, 1)
        for j = 1:size(A, 2)
            fprintf('%.10g\n', A(i, j));
        end
    end
end
