% Ergonomics / manual material handling: the Revised
% NIOSH Lifting Equation (Waters et al., 1993;
% NIOSH Applications Manual for the Revised Lifting
% Equation, DHHS (NIOSH) Pub. No. 94-110).
%
%   RWL = LC * HM * VM * DM * AM * FM * CM,  LC = 23 kg
%   LI  = load / RWL   (LI <= 1: acceptable for most
%                       healthy workers; LI > 1: risk
%                       rises, redesign indicated)
% Multipliers (metric, cm / degrees / lifts per min):
%   HM = 25/H        (H <= 25 -> 1; H > 63 -> 0)
%   VM = 1 - 0.003*|V - 75|   (V > 175 -> 0)
%   DM = 0.82 + 4.5/D         (D < 25 -> 1)
%   AM = 1 - 0.0032*A         (A > 135 -> 0)
%   FM from the frequency table (rows F = 0.2..15,
%      columns: duration <=1h, 1-2h, 2-8h, each split
%      V < 75 / V >= 75; F > 15 -> 0)
%   CM coupling: good 1.00/1.00, fair 0.95/1.00,
%      poor 0.90/0.90 (V < 75 / V >= 75)
% RWL is evaluated at BOTH origin and destination;
% the smaller governs.
%
% Workflow (carton handling at a packing station;
% measurements are a stated design scenario, not a
% field extract):
%   Baseline: 18 kg carton, pallet on floor to conveyor,
%     origin H=45 V=30, destination H=40 V=110, D=80,
%     twist A=45 origin / 30 destination, F=2/min,
%     duration 1-2 h, fair coupling.
%   Redesign (geometry only): pallet raised and brought
%     close, twist removed, handles fitted (good
%     coupling): origin H=30 V=70, destination H=28
%     V=95, D=25, A=0; load and frequency unchanged.
%   Full redesign: additionally carton split to 15 kg
%     and frequency halved to F=1/min by job rotation.
% Plus: log-loss waterfall of the baseline origin
% multipliers, inverse design (horizontal distance H*
% that would make LI = 1, and whether it is feasible
% given HM <= 1; largest table frequency keeping the
% full redesign at LI <= 1), sensitivity sweeps in
% H, A, F and load, and multiplier boundary checks.
%
% Printed values, one per line, 139 total:
%   load, F, duration code, coupling code, full load,
%     full F.                                        (6)
%   Hand case 1 (ideal: H25 V75 D25 A0 F0.2 dur1
%     good, load 23): HM VM DM AM FM CM RWL LI.      (8)
%   Hand case 2 (H50 V25 D75 A62.5 F1 dur1 poor,
%     load 10): same layout.                        (8)
%   Baseline origin [HM VM DM AM FM CM RWL],
%     destination same, min RWL, LI.               (16)
%   Redesign geometry-only: same layout.           (16)
%   Full redesign: same layout.                    (16)
%   Waterfall, baseline origin: log of each of the
%     six multipliers, their sum, log(RWL/23).       (8)
%   Inverse design: baseline HM needed for LI=1,
%     H* = 25/HMneeded, feasible flag (HMneeded<=1);
%     redesign-geometry same three; largest table F
%     with full-redesign LI<=1 and its FM.           (8)
%   Sweeps of baseline-origin RWL: H = 25:5:65 (9);
%     A = 0:15:150 (11); F in [0.2 0.5 1 2 3 4 5 6
%     8 10] at duration 1-2h (10); full-redesign LI
%     at loads [10 12 14 15 16 18 20].              (37)
%   Boundaries: HM at H=20,63,64; VM at V=175,176;
%     DM at D=10,25; AM at A=135,136; FM at F=9,
%     duration 2-8h, V<75 then V>=75; CM fair V<75
%     then V>=75.                                   (13)
%   Identities: RWL_o/(23*prod multipliers)-1
%     (baseline); LI*minRWL-load (baseline);
%     LI*minRWL-load (full redesign).                (3)

load = 18;
F = 2;
dur = 2;
coup = 2;
load_full = 15;
F_full = 1;
fprintf('%.10g\n', load);
fprintf('%.10g\n', F);
fprintf('%.10g\n', dur);
fprintf('%.10g\n', coup);
fprintf('%.10g\n', load_full);
fprintf('%.10g\n', F_full);

% Hand cases.
h1 = mults(25, 75, 25, 0, 0.2, 1, 1);
for j = 1:7
    fprintf('%.10g\n', h1(j));
end
fprintf('%.10g\n', 23 / h1(7));
h2 = mults(50, 25, 75, 62.5, 1, 1, 3);
for j = 1:7
    fprintf('%.10g\n', h2(j));
end
fprintf('%.10g\n', 10 / h2(7));

% Baseline, redesign geometry-only, full redesign.
bo = mults(45, 30, 80, 45, F, dur, coup);
bd = mults(40, 110, 80, 30, F, dur, coup);
bmin = min(bo(7), bd(7));
bli = load / bmin;
for j = 1:7
    fprintf('%.10g\n', bo(j));
end
for j = 1:7
    fprintf('%.10g\n', bd(j));
end
fprintf('%.10g\n', bmin);
fprintf('%.10g\n', bli);

ro = mults(30, 70, 25, 0, F, dur, 1);
rd = mults(28, 95, 25, 0, F, dur, 1);
rmin = min(ro(7), rd(7));
rli = load / rmin;
for j = 1:7
    fprintf('%.10g\n', ro(j));
end
for j = 1:7
    fprintf('%.10g\n', rd(j));
end
fprintf('%.10g\n', rmin);
fprintf('%.10g\n', rli);

fo = mults(30, 70, 25, 0, F_full, dur, 1);
fd = mults(28, 95, 25, 0, F_full, dur, 1);
fmin = min(fo(7), fd(7));
fli = load_full / fmin;
for j = 1:7
    fprintf('%.10g\n', fo(j));
end
for j = 1:7
    fprintf('%.10g\n', fd(j));
end
fprintf('%.10g\n', fmin);
fprintf('%.10g\n', fli);

% Log-loss waterfall, baseline origin.
lsum = 0;
for j = 1:6
    lj = log(bo(j));
    lsum = lsum + lj;
    fprintf('%.10g\n', lj);
end
fprintf('%.10g\n', lsum);
fprintf('%.10g\n', log(bo(7) / 23));

% Inverse design: HM that LI = 1 would require at the
% origin, other multipliers held at their scenario
% values; H* from HM = 25/H; feasible iff HM <= 1.
hm_need_b = load / (23 * bo(2) * bo(3) * bo(4) * bo(5) * bo(6));
fprintf('%.10g\n', hm_need_b);
fprintf('%.10g\n', 25 / hm_need_b);
fprintf('%.10g\n', hm_need_b <= 1);
hm_need_r = load / (23 * ro(2) * ro(3) * ro(4) * ro(5) * ro(6));
fprintf('%.10g\n', hm_need_r);
fprintf('%.10g\n', 25 / hm_need_r);
fprintf('%.10g\n', hm_need_r <= 1);
% Largest table frequency keeping full redesign LI <= 1
% (origin governs; destination checked in witness).
flist = [0.2 0.5 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15];
fmax = 0;
fm_at_fmax = 0;
for i = 1:17
    t = mults(30, 70, 25, 0, flist(i), dur, 1);
    if load_full / t(7) <= 1
        fmax = flist(i);
        fm_at_fmax = t(5);
    end
end
fprintf('%.10g\n', fmax);
fprintf('%.10g\n', fm_at_fmax);

% Sensitivity sweeps, baseline origin RWL.
for H = 25:5:65
    t = mults(H, 30, 80, 45, F, dur, coup);
    fprintf('%.10g\n', t(7));
end
for A = 0:15:150
    t = mults(45, 30, 80, A, F, dur, coup);
    fprintf('%.10g\n', t(7));
end
fsweep = [0.2 0.5 1 2 3 4 5 6 8 10];
for i = 1:10
    t = mults(45, 30, 80, 45, fsweep(i), dur, coup);
    fprintf('%.10g\n', t(7));
end
loads = [10 12 14 15 16 18 20];
for i = 1:7
    fprintf('%.10g\n', loads(i) / fmin);
end

% Multiplier boundaries.
t = mults(20, 75, 25, 0, 0.2, 1, 1);
fprintf('%.10g\n', t(1));
t = mults(63, 75, 25, 0, 0.2, 1, 1);
fprintf('%.10g\n', t(1));
t = mults(64, 75, 25, 0, 0.2, 1, 1);
fprintf('%.10g\n', t(1));
t = mults(25, 175, 25, 0, 0.2, 1, 1);
fprintf('%.10g\n', t(2));
t = mults(25, 176, 25, 0, 0.2, 1, 1);
fprintf('%.10g\n', t(2));
t = mults(25, 75, 10, 0, 0.2, 1, 1);
fprintf('%.10g\n', t(3));
t = mults(25, 75, 25, 0, 0.2, 1, 1);
fprintf('%.10g\n', t(3));
t = mults(25, 75, 25, 135, 0.2, 1, 1);
fprintf('%.10g\n', t(4));
t = mults(25, 75, 25, 136, 0.2, 1, 1);
fprintf('%.10g\n', t(4));
t = mults(25, 50, 25, 0, 9, 3, 1);
fprintf('%.10g\n', t(5));
t = mults(25, 100, 25, 0, 9, 3, 1);
fprintf('%.10g\n', t(5));
t = mults(25, 50, 25, 0, 0.2, 1, 2);
fprintf('%.10g\n', t(6));
t = mults(25, 100, 25, 0, 0.2, 1, 2);
fprintf('%.10g\n', t(6));

% Identities.
prod_b = bo(1) * bo(2) * bo(3) * bo(4) * bo(5) * bo(6);
fprintf('%.10g\n', bo(7) / (23 * prod_b) - 1);
fprintf('%.10g\n', bli * bmin - load);
fprintf('%.10g\n', fli * fmin - load_full);

function m = mults(H, V, D, A, F, dur, coup)
    % [HM VM DM AM FM CM RWL]; dur 1/2/3 = <=1h, 1-2h,
    % 2-8h; coup 1/2/3 = good/fair/poor.
    if H <= 25
        hm = 1;
    elseif H > 63
        hm = 0;
    else
        hm = 25 / H;
    end
    if V > 175
        vm = 0;
    else
        vm = 1 - 0.003 * abs(V - 75);
    end
    if D < 25
        dm = 1;
    else
        dm = 0.82 + 4.5 / D;
    end
    if A > 135
        am = 0;
    else
        am = 1 - 0.0032 * A;
    end
    flist = [0.2 0.5 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15];
    fmtab = [1.00 1.00 0.95 0.95 0.85 0.85;
             0.97 0.97 0.92 0.92 0.81 0.81;
             0.94 0.94 0.88 0.88 0.75 0.75;
             0.91 0.91 0.84 0.84 0.65 0.65;
             0.88 0.88 0.79 0.79 0.55 0.55;
             0.84 0.84 0.72 0.72 0.45 0.45;
             0.80 0.80 0.60 0.60 0.35 0.35;
             0.75 0.75 0.50 0.50 0.27 0.27;
             0.70 0.70 0.42 0.42 0.22 0.22;
             0.60 0.60 0.35 0.35 0.18 0.18;
             0.52 0.52 0.30 0.30 0.00 0.15;
             0.45 0.45 0.26 0.26 0.00 0.13;
             0.41 0.41 0.00 0.23 0.00 0.00;
             0.37 0.37 0.00 0.21 0.00 0.00;
             0.34 0.34 0.00 0.00 0.00 0.00;
             0.31 0.31 0.00 0.00 0.00 0.00;
             0.28 0.28 0.00 0.00 0.00 0.00];
    fm = 0;
    col = (dur - 1) * 2 + (V >= 75) + 1;
    for i = 1:17
        if F == flist(i)
            fm = fmtab(i, col);
        end
    end
    if coup == 1
        cm = 1;
    elseif coup == 2
        if V < 75
            cm = 0.95;
        else
            cm = 1;
        end
    else
        cm = 0.90;
    end
    m = zeros(1, 7);
    m(1) = hm;
    m(2) = vm;
    m(3) = dm;
    m(4) = am;
    m(5) = fm;
    m(6) = cm;
    m(7) = 23 * hm * vm * dm * am * fm * cm;
end
