% Earned value management (EVM) with earned schedule:
% a complete project-controls course workflow. Eight
% work packages, budget at completion BAC = 1,200,000,
% planned duration PD = 12 months, status taken at the
% end of month AT = 7. For each package the planned
% percent complete, the earned (physical) percent
% complete and the actual cost AC are given; planned
% value PV = BAC * planned pct and earned value
% EV = BAC * earned pct follow package by package.
%
% Instance (designed exercise data, stated assumptions,
% not measurements of a real project; money units are
% plain currency units):
%   BAC (k):      120 180  90 240 150 200  80 140
%   planned pct: 1.00 .90 .80 .60 .50 .40 .30 .20
%   earned pct:  1.00 .85 .75 .55 .45 .35 .35 .15
%   AC (k):       128 165  70 145  72  78  30  24
% Package 7 is ahead of schedule (earned .35 against
% planned .30); every other package is on or behind
% plan, and every package has spent more than it has
% earned. The cumulative planned-value (S) curve by
% month, in thousands, is
%   40 110 205 320 445 575 705 825 935 1030 1110 1200
% whose month-7 entry equals total PV and whose final
% entry equals BAC, as consistency requires.
%
% Method. Variances CV = EV - AC and SV = EV - PV,
% indices CPI = EV/AC and SPI = EV/PV, per package and
% in total; CV% = CV/EV, SV% = SV/PV; percent complete
% EV/BAC, percent spent AC/BAC, percent planned PV/BAC.
% Three estimate-at-completion variants:
%   atypical:   EAC = AC + (BAC - EV)
%     (the cost variance so far will not recur)
%   CPI:        EAC = BAC / CPI
%     (the cost efficiency so far persists)
%   composite:  EAC = AC + (BAC - EV) / (CPI * SPI)
%     (cost and schedule efficiency both persist)
% with ETC = EAC - AC and VAC = BAC - EAC for each.
% To-complete performance index
%   TCPI(BAC) = (BAC - EV) / (BAC - AC),
%   TCPI(EAC) = (BAC - EV) / (EAC_CPI - AC),
% the cost efficiency the remaining work must achieve
% to finish on BAC, resp. on the CPI-based EAC; above
% about 1.10 recovery to BAC is conventionally judged
% infeasible. The IEAC range is the min/max of the
% three EAC variants. Earned schedule ES is read off
% the S-curve by linear interpolation: the time at
% which cumulative PV first equals current EV, so
% SV(t) = ES - AT (in months, unlike money SV) and
% SPI(t) = ES / AT. Duration forecasts are PD / SPI
% and PD / SPI(t). Finally a scenario table prices the
% remaining work BAC - EV at future cost efficiencies
% f = 0.8, 0.9, 1.0, 1.1: EAC = AC + (BAC - EV)/f.
% Each package's share of total CV and of total SV
% (percent) shows where the variances sit.
%
% Printed values, in order: n; PD; AT; BAC (8);
% planned pct (8); earned pct (8); AC (8); PV per
% package (8); EV (8); CV (8); SV (8); CPI (8);
% SPI (8); totals BAC, PV, EV, AC, CV, SV, CPI, SPI,
% CV%, SV%, percent complete, percent spent, percent
% planned (13); EAC atypical, CPI, composite (3);
% ETC (3); VAC (3); VAC as percent of BAC (3);
% TCPI(BAC); TCPI(EAC); IEAC low; IEAC high;
% cumulative PV curve (12); ES; SV(t); SPI(t);
% duration forecast PD/SPI; PD/SPI(t); flags over
% budget (CPI<1), behind schedule (SPI<1),
% TCPI(BAC)>1.10, VAC(CPI)<0 (4); scenario f (4);
% scenario EAC (4); scenario VAC (4); CV share
% percent per package (8); SV share percent (8);
% PV interpolated at ES (must return EV).
% One number per line, %.10g.

n = 8;
PD = 12;
AT = 7;
BAC = [120000 180000 90000 240000 150000 200000 ...
       80000 140000];
plan_pct = [1.00 0.90 0.80 0.60 0.50 0.40 0.30 0.20];
earn_pct = [1.00 0.85 0.75 0.55 0.45 0.35 0.35 0.15];
AC = [128000 165000 70000 145000 72000 78000 ...
      30000 24000];
cum_pv = [40000 110000 205000 320000 445000 575000 ...
          705000 825000 935000 1030000 1110000 ...
          1200000];

PV = zeros(1, n);
EV = zeros(1, n);
CV = zeros(1, n);
SV = zeros(1, n);
CPI = zeros(1, n);
SPI = zeros(1, n);
for i = 1:n
    PV(i) = BAC(i) * plan_pct(i);
    EV(i) = BAC(i) * earn_pct(i);
    CV(i) = EV(i) - AC(i);
    SV(i) = EV(i) - PV(i);
    CPI(i) = EV(i) / AC(i);
    SPI(i) = EV(i) / PV(i);
end

BAC_t = sum(BAC);
PV_t = sum(PV);
EV_t = sum(EV);
AC_t = sum(AC);
CV_t = EV_t - AC_t;
SV_t = EV_t - PV_t;
CPI_t = EV_t / AC_t;
SPI_t = EV_t / PV_t;
CV_pct = 100 * CV_t / EV_t;
SV_pct = 100 * SV_t / PV_t;
pct_complete = 100 * EV_t / BAC_t;
pct_spent = 100 * AC_t / BAC_t;
pct_planned = 100 * PV_t / BAC_t;

EAC = zeros(1, 3);
EAC(1) = AC_t + (BAC_t - EV_t);
EAC(2) = BAC_t / CPI_t;
EAC(3) = AC_t + (BAC_t - EV_t) / (CPI_t * SPI_t);
ETC = EAC - AC_t;
VAC = BAC_t - EAC;
VAC_pct = 100 * VAC / BAC_t;

TCPI_BAC = (BAC_t - EV_t) / (BAC_t - AC_t);
TCPI_EAC = (BAC_t - EV_t) / (EAC(2) - AC_t);
IEAC_low = min(EAC);
IEAC_high = max(EAC);

% Earned schedule: locate EV on the cumulative PV
% curve and interpolate linearly inside that month.
ES = 0;
for m = 1:PD
    if cum_pv(m) >= EV_t
        if m == 1
            prev = 0;
        else
            prev = cum_pv(m - 1);
        end
        ES = (m - 1) + (EV_t - prev) / (cum_pv(m) - prev);
        break;
    end
end
SV_t_months = ES - AT;
SPI_t_time = ES / AT;
dur_SPI = PD / SPI_t;
dur_SPIt = PD / SPI_t_time;

flags = [double(CPI_t < 1) double(SPI_t < 1) ...
         double(TCPI_BAC > 1.10) double(VAC(2) < 0)];

f = [0.8 0.9 1.0 1.1];
EAC_scen = zeros(1, 4);
VAC_scen = zeros(1, 4);
for k = 1:4
    EAC_scen(k) = AC_t + (BAC_t - EV_t) / f(k);
    VAC_scen(k) = BAC_t - EAC_scen(k);
end

CV_share = 100 * CV / CV_t;
SV_share = 100 * SV / SV_t;

% PV read back off the curve at ES (identity: EV).
m_es = floor(ES);
if m_es == 0
    prev = 0;
else
    prev = cum_pv(m_es);
end
PV_at_ES = prev + (ES - m_es) * (cum_pv(m_es + 1) - prev);

fprintf('%.10g\n', n);
fprintf('%.10g\n', PD);
fprintf('%.10g\n', AT);
print_row(BAC);
print_row(plan_pct);
print_row(earn_pct);
print_row(AC);
print_row(PV);
print_row(EV);
print_row(CV);
print_row(SV);
print_row(CPI);
print_row(SPI);
print_row([BAC_t PV_t EV_t AC_t CV_t SV_t CPI_t ...
           SPI_t CV_pct SV_pct pct_complete ...
           pct_spent pct_planned]);
print_row(EAC);
print_row(ETC);
print_row(VAC);
print_row(VAC_pct);
fprintf('%.10g\n', TCPI_BAC);
fprintf('%.10g\n', TCPI_EAC);
fprintf('%.10g\n', IEAC_low);
fprintf('%.10g\n', IEAC_high);
print_row(cum_pv);
fprintf('%.10g\n', ES);
fprintf('%.10g\n', SV_t_months);
fprintf('%.10g\n', SPI_t_time);
fprintf('%.10g\n', dur_SPI);
fprintf('%.10g\n', dur_SPIt);
print_row(flags);
print_row(f);
print_row(EAC_scen);
print_row(VAC_scen);
print_row(CV_share);
print_row(SV_share);
fprintf('%.10g\n', PV_at_ES);

function print_row(v)
    for i = 1:length(v)
        fprintf('%.10g\n', v(i));
    end
end
