% Kalman filter for demand-level tracking:
% the scalar local-level model, its steady
% state and exact equivalence to exponential
% smoothing (EWMA), transient gain, signal-
% to-noise sweep, a worked demand series whose
% drift the scalar model cannot represent,
% EWMA alpha mismatch cost, missing
% observations, forecast horizons, lead-time
% demand variance and safety stock, sensor
% (observation-noise) design, and the
% two-state local-linear-trend filter that
% repairs the drift failure.  The course set
% had forecasting (forecast.m), Croston
% (croston.m) and simulation output analysis
% (simout.m), but no state-space workflow:
% no gain, no Riccati recursion, no statement
% of what the optimal smoothing constant is
% or what a wrong one costs.  That gap is
% this workflow.
%
% References: Kalman, "A new approach to
% linear filtering and prediction problems",
% Trans. ASME J. Basic Eng. 82 (1960);
% Harvey, Forecasting, Structural Time
% Series Models and the Kalman Filter
% (1989), ch. 3, for the local level and
% local linear trend models and the EWMA
% equivalence; Muth, "Optimal properties of
% exponentially weighted forecasts", JASA
% 55 (1960); Snyder, "Forecasting sales of
% slow and fast moving inventories", EJOR
% 3 (1979), for the inventory reading.
%
% Model.  True daily demand level x_t follows
% a random walk, x_t = x_{t-1} + w_t with
% Var(w) = Q; observed demand y_t = x_t + v_t
% with Var(v) = R.  Signal-to-noise ratio
% q = Q/R.  One filter step from filtered
% variance P: predicted variance Pp = P + Q,
% innovation variance S = Pp + R, gain
% K = Pp/S, filtered variance P = (1-K) Pp,
% estimate x = x_pred + K (y - x_pred).
% Steady state solves Pp^2 - Q Pp - Q R = 0,
% Pp = (Q + sqrt(Q^2 + 4 Q R))/2, and then
% P_filt = K R exactly and q = K^2/(1-K):
% the steady-state Kalman filter IS EWMA
% with alpha = K, which is Muth's result
% read backwards.  An EWMA with any other
% alpha has steady error variance
% ((1-a)^2 Q + a^2 R)/(1 - (1-a)^2), printed
% against the optimum so the cost of a
% guessed smoothing constant is a number,
% not an opinion.
%
% Base case (synthetic teaching values):
% Q = 4 (level moves with sd 2/day),
% R = 100 (daily demand noise sd 10), so
% q = 0.04.  Transient starts from prior
% variance P0 = R = 100 at level 100.
%
% Worked series: 24 days of demand drifting
% upward about 1.1/day, a drift the scalar
% model has no state for.  The script prints
% every innovation; they turn systematically
% positive, which is the model-misspecifi-
% cation diagnostic, and the one-step RMSE
% ends worse than the naive forecast.  The
% local-linear-trend filter (level + slope,
% Q = diag(1, 0.01), same R) on the same
% series is the repair, with its steady
% Riccati solution iterated 500 steps here
% and solved by discrete algebraic Riccati
% equation in the witness.
%
% Inventory reading.  After filtering, level
% uncertainty P_filt remains.  Lead-time
% demand over L days, sum of y_{t+1..t+L},
% has variance L^2 P_filt + Q sum_{k=1}^L k^2
% + L R: the level error is common to all L
% days, so it enters squared in L, not
% linearly.  Safety stock at z = 1.6449
% (95% cycle service) from that variance is
% compared with the naive L R calculation
% that ignores level uncertainty entirely.
%
% Design.  Halving observation noise R
% (better demand sensing) against the
% filtered variance it buys, and the R
% required for a target P_filt = 10 by
% bisection here, closed form in the witness
% (K = Q/(Q + P_target), R = P_target/K).
% Missing observations: g skipped days, the
% gain on return; forecast horizon h:
% variance P_filt + h Q.
%
% Printed stream, one number per line, %.10g:
% base Q, R, q, sd(w), sd(v); steady Pp, K,
% P_filt, S, sd(S), P_filt/R, q from K,
% naive-level MSE ratio R/P_filt, naive
% one-step forecast MSE ratio (Q+2R)/S;
% transient rows t, Pp, K, P_filt (12 x 4);
% iterations to |K-Kss| < 1e-4, to < 1e-6,
% final |K-Kss|; q sweep rows q, K, Pp/R,
% P_filt/R, S/R at R = 1 (8 x 5); series
% rows y, x_pred, innovation, standardised
% innovation, x_filt (24 x 5); series RMSE,
% MAE, mean innovation, mean standardised
% innovation, positive-innovation count,
% final x_filt, final P, naive RMSE, EWMA
% (alpha = Kss) RMSE, EWMA final level;
% EWMA rows alpha, MSE, MSE/P_filt (8 x 3,
% fourth alpha is Kss itself); grid-optimal
% alpha, its MSE, alpha - Kss; gap rows g,
% Pp on return, K on return, S (6 x 4);
% horizon rows h, variance, sd, 95%
% half-width (5 x 4); lead-time rows L,
% variance, sd, safety stock, naive sd,
% sd ratio (4 x 6); sensor rows R, K,
% P_filt, S at fixed Q (5 x 4); design
% P_target, K required, R required, P_filt
% at R required; trend steady Pp11, Pp12,
% Pp22, K1, K2, Pf11, Pf12, Pf22, S; trend
% series final level, slope, P11, P22, RMSE,
% MAE, next-day forecast, 4-day forecast;
% residuals and flags: scalar Riccati
% residual Pp^2-Q Pp-Q R, K in (0,1) flag,
% q-sweep K monotone flag, grid alpha within
% 0.002 of Kss flag, P_filt < R flag, trend
% Riccati one-step max change, lead-time
% variance above naive flag, gap K monotone
% flag.
%
% Interpreter note: the postfix transpose
% operator A' does not parse in Taraz (found
% by this workflow); transpose(A) is used.

Q = 4;
R = 100;
q = Q / R;
fprintf('%.10g\n', Q);
fprintf('%.10g\n', R);
fprintf('%.10g\n', q);
fprintf('%.10g\n', sqrt(Q));
fprintf('%.10g\n', sqrt(R));

Pp = steadyPp(Q, R);
Kss = Pp / (Pp + R);
Pf = Pp - Q;
S = Pp + R;
fprintf('%.10g\n', Pp);
fprintf('%.10g\n', Kss);
fprintf('%.10g\n', Pf);
fprintf('%.10g\n', S);
fprintf('%.10g\n', sqrt(S));
fprintf('%.10g\n', Pf / R);
fprintf('%.10g\n', Kss * Kss / (1 - Kss));
fprintf('%.10g\n', R / Pf);
fprintf('%.10g\n', (Q + 2 * R) / S);

% Transient gain from prior variance P0 = R.
P = R;
for t = 1:12
    pp = P + Q;
    k = pp / (pp + R);
    P = (1 - k) * pp;
    fprintf('%.10g\n', t);
    fprintf('%.10g\n', pp);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', P);
end

% Convergence of the gain to steady state.
P = R;
n4 = 0;
n6 = 0;
k = 0;
for t = 1:300
    pp = P + Q;
    k = pp / (pp + R);
    P = (1 - k) * pp;
    if n4 == 0
        if abs(k - Kss) < 0.0001
            n4 = t;
        end
    end
    if n6 == 0
        if abs(k - Kss) < 0.000001
            n6 = t;
        end
    end
end
fprintf('%.10g\n', n4);
fprintf('%.10g\n', n6);
fprintf('%.10g\n', abs(k - Kss));

% Signal-to-noise sweep at R = 1.
qs = [0.001 0.01 0.05 0.1 0.5 1 2 10];
qK = zeros(1, 8);
for i = 1:8
    qq = qs(i);
    pp = steadyPp(qq, 1);
    k = pp / (pp + 1);
    qK(i) = k;
    fprintf('%.10g\n', qq);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', pp);
    fprintf('%.10g\n', pp - qq);
    fprintf('%.10g\n', pp + 1);
end

% Worked series: upward drift the scalar
% model cannot represent.
y = [102 97 105 99 108 104 101 110 106 112 ...
     108 115 111 118 113 120 116 122 117 124 ...
     119 126 121 128];
x = 100;
P = R;
se = 0;
sae = 0;
sInnov = 0;
sStd = 0;
nPos = 0;
for t = 1:24
    pp = P + Q;
    s = pp + R;
    k = pp / s;
    innov = y(t) - x;
    xf = x + k * innov;
    P = (1 - k) * pp;
    se = se + innov * innov;
    sae = sae + abs(innov);
    sInnov = sInnov + innov;
    sStd = sStd + innov / sqrt(s);
    if innov > 0
        nPos = nPos + 1;
    end
    fprintf('%.10g\n', y(t));
    fprintf('%.10g\n', x);
    fprintf('%.10g\n', innov);
    fprintf('%.10g\n', innov / sqrt(s));
    fprintf('%.10g\n', xf);
    x = xf;
end
rmse = sqrt(se / 24);
fprintf('%.10g\n', rmse);
fprintf('%.10g\n', sae / 24);
fprintf('%.10g\n', sInnov / 24);
fprintf('%.10g\n', sStd / 24);
fprintf('%.10g\n', nPos);
fprintf('%.10g\n', x);
fprintf('%.10g\n', P);

% Naive one-step forecast (previous y, first
% forecast the prior level 100) and EWMA at
% alpha = Kss on the same series.
seN = (y(1) - 100) * (y(1) - 100);
for t = 2:24
    d = y(t) - y(t - 1);
    seN = seN + d * d;
end
fprintf('%.10g\n', sqrt(seN / 24));
xh = 100;
seE = 0;
for t = 1:24
    d = y(t) - xh;
    seE = seE + d * d;
    xh = xh + Kss * d;
end
fprintf('%.10g\n', sqrt(seE / 24));
fprintf('%.10g\n', xh);

% EWMA alpha mismatch cost at the true q.
alphas = [0.02 0.05 0.1 Kss 0.25 0.4 0.6 1];
for i = 1:8
    a = alphas(i);
    mse = ewmaMse(a, Q, R);
    fprintf('%.10g\n', a);
    fprintf('%.10g\n', mse);
    fprintf('%.10g\n', mse / Pf);
end

% Grid search for the best alpha: it must
% land on Kss (Muth), checked by the witness
% against the closed form.
bestA = 0;
bestMse = 1e18;
for ai = 1:999
    a = ai / 1000;
    mse = ewmaMse(a, Q, R);
    if mse < bestMse
        bestMse = mse;
        bestA = a;
    end
end
fprintf('%.10g\n', bestA);
fprintf('%.10g\n', bestMse);
fprintf('%.10g\n', bestA - Kss);

% Missing observations: g skipped days from
% steady state, gain on the return day.
gaps = [0 1 2 3 5 10];
gapK = zeros(1, 6);
for i = 1:6
    g = gaps(i);
    pp = Pf + (g + 1) * Q;
    k = pp / (pp + R);
    gapK(i) = k;
    fprintf('%.10g\n', g);
    fprintf('%.10g\n', pp);
    fprintf('%.10g\n', k);
    fprintf('%.10g\n', pp + R);
end

% Forecast horizon from steady state.
hs = [1 2 4 8 12];
for i = 1:5
    h = hs(i);
    v = Pf + h * Q;
    fprintf('%.10g\n', h);
    fprintf('%.10g\n', v);
    fprintf('%.10g\n', sqrt(v));
    fprintf('%.10g\n', 1.959963984540054 * sqrt(v));
end

% Lead-time demand variance and safety stock.
Ls = [1 2 4 8];
z95 = 1.6448536269514722;
ltdAbove = 1;
for i = 1:4
    L = Ls(i);
    sq = 0;
    for kk = 1:L
        sq = sq + kk * kk;
    end
    v = L * L * Pf + Q * sq + L * R;
    if v <= L * R
        ltdAbove = 0;
    end
    fprintf('%.10g\n', L);
    fprintf('%.10g\n', v);
    fprintf('%.10g\n', sqrt(v));
    fprintf('%.10g\n', z95 * sqrt(v));
    fprintf('%.10g\n', sqrt(L * R));
    fprintf('%.10g\n', sqrt(v / (L * R)));
end

% Sensor design: observation noise sweep at
% fixed Q, then R required for P_filt = 10.
Rs = [25 50 100 200 400];
for i = 1:5
    rr = Rs(i);
    pp = steadyPp(Q, rr);
    fprintf('%.10g\n', rr);
    fprintf('%.10g\n', pp / (pp + rr));
    fprintf('%.10g\n', pp - Q);
    fprintf('%.10g\n', pp + rr);
end
pTarget = 10;
lo = 1;
hi = 100;
for it = 1:100
    mid = (lo + hi) / 2;
    if steadyPp(Q, mid) - Q < pTarget
        lo = mid;
    else
        hi = mid;
    end
end
rReq = (lo + hi) / 2;
ppReq = steadyPp(Q, rReq);
fprintf('%.10g\n', pTarget);
fprintf('%.10g\n', ppReq / (ppReq + rReq));
fprintf('%.10g\n', rReq);
fprintf('%.10g\n', ppReq - Q);

% Local linear trend: steady Riccati by
% iteration, Q = diag(1, 0.01), R = 100.
A = [1 1; 0 1];
H = [1 0];
Qt = [1 0; 0 0.01];
Pt = [100 0; 0 1];
PpT = Pt;
KT = [0; 0];
ST = 0;
for it = 1:500
    PpT = A * Pt * transpose(A) + Qt;
    ST = H * PpT * transpose(H) + R;
    KT = PpT * transpose(H) / ST;
    Pt = PpT - KT * H * PpT;
end
fprintf('%.10g\n', PpT(1, 1));
fprintf('%.10g\n', PpT(1, 2));
fprintf('%.10g\n', PpT(2, 2));
fprintf('%.10g\n', KT(1));
fprintf('%.10g\n', KT(2));
fprintf('%.10g\n', Pt(1, 1));
fprintf('%.10g\n', Pt(1, 2));
fprintf('%.10g\n', Pt(2, 2));
fprintf('%.10g\n', ST(1, 1));

% Trend filter on the worked series.
state = [100; 0];
Pt2 = [100 0; 0 1];
seT = 0;
saeT = 0;
for t = 1:24
    ppT = A * Pt2 * transpose(A) + Qt;
    sT = H * ppT * transpose(H) + R;
    kT = ppT * transpose(H) / sT;
    pred = A * state;
    innov = y(t) - pred(1);
    state = pred + kT * innov;
    Pt2 = ppT - kT * H * ppT;
    seT = seT + innov * innov;
    saeT = saeT + abs(innov);
end
fprintf('%.10g\n', state(1));
fprintf('%.10g\n', state(2));
fprintf('%.10g\n', Pt2(1, 1));
fprintf('%.10g\n', Pt2(2, 2));
fprintf('%.10g\n', sqrt(seT / 24));
fprintf('%.10g\n', saeT / 24);
fprintf('%.10g\n', state(1) + state(2));
fprintf('%.10g\n', state(1) + 4 * state(2));

% Residuals and flags.
fprintf('%.10g\n', Pp * Pp - Q * Pp - Q * R);
kFlag = 0;
if Kss > 0
    if Kss < 1
        kFlag = 1;
    end
end
fprintf('%.10g\n', kFlag);
monoQ = 1;
for i = 2:8
    if qK(i) <= qK(i - 1)
        monoQ = 0;
    end
end
fprintf('%.10g\n', monoQ);
gridFlag = 0;
if abs(bestA - Kss) < 0.002
    gridFlag = 1;
end
fprintf('%.10g\n', gridFlag);
pfFlag = 0;
if Pf < R
    pfFlag = 1;
end
fprintf('%.10g\n', pfFlag);
PpT2 = A * Pt * transpose(A) + Qt;
dMax = abs(PpT2(1, 1) - PpT(1, 1));
if abs(PpT2(1, 2) - PpT(1, 2)) > dMax
    dMax = abs(PpT2(1, 2) - PpT(1, 2));
end
if abs(PpT2(2, 2) - PpT(2, 2)) > dMax
    dMax = abs(PpT2(2, 2) - PpT(2, 2));
end
fprintf('%.10g\n', dMax);
fprintf('%.10g\n', ltdAbove);
monoGap = 1;
for i = 2:6
    if gapK(i) <= gapK(i - 1)
        monoGap = 0;
    end
end
fprintf('%.10g\n', monoGap);

function pp = steadyPp(Q, R)
    % Steady predicted variance: positive
    % root of Pp^2 - Q Pp - Q R = 0.
    pp = (Q + sqrt(Q * Q + 4 * Q * R)) / 2;
end

function mse = ewmaMse(a, Q, R)
    % Steady error variance of EWMA with
    % smoothing constant a on the local-level
    % model: e_t = (1-a)(e_{t-1} - w_t) + a v_t.
    mse = ((1 - a) * (1 - a) * Q + a * a * R) ...
        / (1 - (1 - a) * (1 - a));
end
