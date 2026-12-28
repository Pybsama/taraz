% Intermittent-demand forecasting for spare parts:
% Croston (1972), SBA (Syntetos & Boylan 2005) and TSB
% (Teunter, Syntetos & Babai 2011), against naive SES and
% a moving average, with the Syntetos-Boylan-Croston
% ADI/CV^2 demand classification. Weekly demand, 12 SKUs,
% 260 weeks (5 years). Rolling-origin one-step-ahead
% evaluation over weeks 131..260 (130 origins per SKU;
% the recursions are online, so recording the forecast
% issued each week is exactly expanding-window refitting),
% plus 4-week lead-time-demand coverage.
%
% Data provenance, stated plainly: the panel is SYNTHETIC,
% generated for this workflow, not a real warehouse
% extract. Generator (NumPy default_rng, seed 20261225),
% per SKU in order, occurrence Bernoulli(p) independent
% of size: SKUs 1-3 p=0.90, size 6+Poisson(6) (designed
% smooth); SKUs 4-6 p=0.90, size max(1,round(LogNormal(
% mu=2.0,sigma=1.0))) (erratic); SKUs 7-9 p=0.20, size
% 2+Poisson(2) (intermittent); SKUs 10-12 p=0.15, size
% max(1,round(LogNormal(mu=1.6,sigma=1.0))) (lumpy).
% The realised series are embedded below as literals and
% printed back; croston_witness.py regenerates them from
% the seed and asserts equality, so the provenance claim
% is checked, not trusted. SKU 7 (first intermittent) is
% the main series. The evaluation panel for the method
% comparison is the slow-moving subset SKUs 7-12, the
% domain Croston-family methods exist for; smooth and
% erratic SKUs serve the classification.
%
% Classification (Syntetos, Boylan & Croston 2005):
% ADI = T / (number of nonzero weeks); CV^2 = population
% variance of nonzero sizes / (mean nonzero size)^2.
% Cut-offs ADI = 1.32, CV^2 = 0.49: smooth (ADI<1.32,
% CV^2<0.49), erratic (ADI<1.32, CV^2>=0.49),
% intermittent (ADI>=1.32, CV^2<0.49), lumpy (both >=).
% Category codes printed: 1 smooth, 2 erratic,
% 3 intermittent, 4 lumpy.
%
% Methods, one smoothing constant alpha for every
% recursion (primary alpha = 0.2; sensitivity 0.1/0.3):
%   SES      level l <- l + alpha*(y_t - l) every week,
%            l initialised to y_1; forecast = l.
%   MA       mean of the previous k = 13 weeks.
%   Croston  separate exponential smoothing of nonzero
%            size z and inter-arrival interval q, updated
%            ONLY in weeks with demand:
%              z <- z + alpha*(y_t - z),
%              p <- p + alpha*(q_t - p),
%            q_t = weeks since the previous demand.
%            Forecast per week f = z/p, held constant
%            between demands (Croston 1972).
%   SBA      f_SBA = (1 - alpha/2) * z/p, same states:
%            the Syntetos-Boylan approximation correcting
%            Croston's positive bias (Syntetos & Boylan
%            2005).
%   TSB      demand probability pi smoothed EVERY week,
%              pi <- pi + alpha*(1{y_t>0} - pi),
%            size z smoothed only on demand as above;
%            f = pi*z (Teunter, Syntetos & Babai 2011).
%            Unlike Croston/SBA, the TSB forecast decays
%            during a zero run (obsolescence handling).
% Initialisation of the Croston family at the first
% demand week t1: z = y_{t1}, p = t1, pi = 1/t1;
% forecasts start week t1+1. (Other initialisations
% exist; this one is stated so the witness can check it,
% and the 130-week training window makes the choice
% immaterial for the evaluation.)
%
% Metrics per method, errors e_t = y_t - f_t over the
% evaluation weeks: ME = mean(e) (negative = systematic
% overforecast); relbias = sum(f)/sum(y) - 1; MAE; RMSE;
% MASE = MAE / mean|y_t - y_{t-1}| and RMSSE =
% sqrt(MSE / mean((y_t - y_{t-1})^2), both scales from
% the training weeks 2..130 (Hyndman & Koehler 2006
% scaling, naive one-step benchmark); cover1 = share of
% weeks with f_t >= y_t; cover4 = share of origins
% s = 130..256 with 4*f_{s+1} >= y_{s+1}+...+y_{s+4},
% i.e. the mean forecast used as a zero-safety-stock
% order-up-to level over a 4-week lead time. cover1 and
% cover4 are coverage of a MEAN forecast, not promised
% service levels. Pooled figures are simple means of
% per-SKU values over SKUs 7-12 (equal weight per SKU).
%
% Printed values, in order, one per line (4049 total):
%   T; nSKU; alpha; kMA; train_end; h_lead.          (6)
%   Panel Y row by row, SKU 1..12, weeks 1..260.  (3120)
%   Per SKU 1..12: nonzero count; ADI; CV^2;
%     category code; mean weekly demand.            (60)
%   Category counts: smooth, erratic, intermittent,
%     lumpy.                                         (4)
%   Hand case y = [0 4 0 0 6 0 2], alpha = 0.5, k = 3:
%     forecast rows SES, MA, Croston, SBA, TSB for
%     weeks 1..7 (0 where a method is not yet defined:
%     SES week 1, MA weeks 1..3, Croston family
%     weeks 1..2); final states z, p, pi, SES level;
%     next-week forecasts of the five methods.      (44)
%   Main SKU 7, alpha = 0.2: final states z, p, pi,
%     SES level; next-week forecasts, five methods;
%     evaluation-week forecasts weeks 131..260, rows
%     SES, MA, Croston, SBA, TSB; metrics per method
%     in that order, each [ME relbias MAE RMSE MASE
%     RMSSE cover1 cover4].                (4+5+650+40)
%   Pooled SKUs 7-12, alpha = 0.2: metrics per method
%     (mean of per-SKU values), same layout.        (40)
%   Per-SKU relbias, SKUs 7..12, five methods each. (30)
%   Alpha sensitivity, pooled SKUs 7-12: for alpha in
%     {0.1, 0.2, 0.3}, for methods SES, Croston, SBA,
%     TSB: relbias, MASE, RMSSE.                    (36)
%   Identities: SBA/Croston next-week forecast ratio
%     (SKU 7); 1 - alpha/2; max |ADI*nz - T| over the
%     12 SKUs; sum of category counts; final TSB pi
%     for SKUs 7..12.                               (10)
T = 260;
nSKU = 12;
alpha = 0.2;
kMA = 13;
train_end = 130;
h_lead = 4;
Y = [10 0 13 10 10 0 13 14 10 10 14 14 10 14 10 13 10 10 11 13 20 13 14 14 11 13 0 12 13 15 15 9 14 12 9 0 11 17 10 14 17 13 8 17 10 0 0 0 0 11 12 12 13 13 15 12 12 0 12 15 0 11 11 12 12 11 9 11 10 17 9 10 8 10 16 23 13 13 16 12 11 11 16 7 12 0 14 14 8 12 11 10 10 14 13 19 0 15 14 14 13 0 13 9 11 10 11 12 14 8 11 15 10 11 13 12 9 9 12 10 13 10 15 17 0 12 12 11 14 15 11 13 0 11 13 11 10 11 10 14 9 16 17 0 13 11 10 8 14 11 12 0 11 13 12 18 13 12 14 10 10 7 11 12 10 12 12 10 14 10 10 0 16 14 19 8 14 12 0 10 12 9 14 15 12 11 16 9 11 12 0 0 9 0 13 18 8 0 10 14 13 12 11 11 0 14 10 15 12 0 9 11 11 16 14 10 13 8 11 11 14 10 11 14 10 15 16 12 12 13 10 9 8 10 10 15 12 0 14 12 12 9 12 10 0 12 0 16 12 11 9 9 0 0 14 8 14 8 0 11;
11 0 8 14 11 13 11 13 12 0 14 15 9 0 12 12 10 10 10 14 0 8 0 9 0 11 13 19 12 11 9 9 14 14 9 12 8 15 13 8 15 7 0 9 11 13 12 9 13 14 10 11 13 10 10 10 17 10 10 11 10 8 0 11 10 11 9 11 10 12 10 14 18 15 0 12 7 12 9 10 0 13 0 16 10 15 0 11 14 14 18 0 13 12 14 12 12 10 11 8 12 11 8 13 9 13 15 12 9 13 14 10 0 9 0 19 9 14 0 14 15 16 15 11 9 9 9 12 11 0 0 11 13 12 10 13 10 10 11 0 15 12 19 13 0 11 10 0 14 19 13 10 10 10 11 0 11 13 14 10 15 11 8 10 13 13 12 11 13 9 9 16 16 11 14 11 12 12 10 0 15 13 10 14 10 10 12 17 7 13 13 12 7 16 14 0 13 16 14 10 7 13 0 15 11 0 14 0 14 14 8 9 11 15 10 14 13 11 15 15 15 0 10 11 9 10 11 13 14 9 12 10 13 16 16 12 8 0 11 17 14 13 11 10 12 10 12 15 18 11 12 11 11 19 12 11 12 12 15 15;
12 0 0 12 12 14 13 0 12 15 15 13 13 10 14 15 9 8 10 16 10 11 15 13 12 19 10 12 13 13 14 13 17 13 10 9 14 15 12 13 0 9 15 11 14 13 11 14 10 13 14 14 15 9 8 13 11 14 7 14 12 10 12 0 11 14 13 9 11 9 11 18 0 13 11 0 12 12 10 12 10 10 10 13 12 10 9 13 13 10 17 16 0 14 11 8 8 9 13 9 0 13 0 15 11 9 13 13 11 12 14 10 12 9 12 14 16 11 13 0 13 14 11 11 12 0 13 13 13 17 10 15 11 12 12 13 11 8 12 10 14 11 9 13 13 10 12 9 9 10 10 0 13 0 11 11 0 11 8 9 8 12 10 0 10 8 13 13 11 11 9 0 0 0 13 13 12 14 16 9 14 10 11 0 17 11 12 11 11 0 12 6 14 9 9 11 12 12 12 13 13 10 11 9 9 12 0 0 11 12 13 13 7 13 15 14 8 19 15 12 11 11 12 14 10 9 16 15 12 10 13 13 11 14 0 15 11 16 10 12 0 13 12 9 0 9 16 0 14 11 0 14 11 10 12 13 12 16 16 12;
7 5 14 5 5 6 18 0 5 6 30 14 23 19 6 2 34 21 1 9 15 7 7 5 19 5 36 4 15 2 12 9 9 18 32 8 6 0 13 103 8 25 2 5 15 3 5 8 20 18 3 47 2 22 4 1 18 9 15 5 12 3 2 7 21 0 11 36 22 59 25 5 23 0 0 10 0 5 4 15 8 10 16 6 2 6 5 16 2 20 8 0 4 0 1 12 10 0 0 8 17 31 7 4 10 0 6 2 16 1 13 6 70 34 12 13 17 8 4 3 30 10 18 16 15 4 16 2 7 5 8 13 11 16 3 7 11 24 14 10 7 4 45 18 3 17 33 7 0 7 11 8 8 2 3 0 3 8 10 9 0 28 5 10 2 4 54 0 3 0 6 2 25 5 14 0 30 7 0 26 8 1 3 14 9 1 11 9 12 16 3 4 44 8 18 2 103 27 0 5 2 7 14 16 1 21 0 2 1 1 14 6 4 13 8 1 6 5 4 3 12 0 3 7 7 2 41 33 2 2 2 4 8 7 4 0 4 0 26 7 0 18 6 7 6 6 11 11 5 1 18 14 12 15 4 32 28 19 1 8;
1 0 3 8 0 7 18 10 3 1 4 0 10 4 1 3 22 69 6 12 2 3 15 8 24 5 25 2 19 3 8 1 0 8 6 4 3 13 1 7 5 8 1 11 2 6 7 3 10 1 26 14 3 4 8 12 3 0 1 6 1 34 2 10 11 5 13 0 2 5 9 14 11 53 1 4 15 2 4 6 3 0 24 2 1 18 12 5 4 5 10 2 7 4 51 1 27 3 0 4 0 9 5 16 4 15 23 23 24 1 25 8 17 5 12 11 10 5 3 51 11 4 9 7 7 172 4 8 19 2 2 4 11 15 5 9 7 9 5 5 6 9 2 0 1 6 0 6 4 6 17 9 14 10 9 2 0 3 9 14 0 4 7 0 3 7 5 13 8 3 13 9 9 13 29 0 4 1 5 4 55 5 6 0 7 2 6 30 8 16 10 0 5 14 4 2 16 3 7 4 7 4 3 0 16 5 30 17 0 1 5 15 9 8 9 5 26 6 3 6 0 3 16 0 8 12 8 24 8 18 14 5 21 3 5 13 16 4 2 3 4 2 1 11 5 4 6 27 13 7 5 1 12 6 4 10 24 14 7 1;
2 2 14 21 9 12 0 17 21 2 10 0 24 5 7 0 4 5 28 0 3 25 4 53 3 4 4 22 5 16 17 49 5 7 3 9 11 14 11 0 11 3 2 5 0 4 39 2 9 9 3 3 0 3 4 17 5 6 3 7 5 0 0 10 5 4 2 7 17 0 23 13 4 0 69 5 4 24 37 3 19 1 7 25 54 29 18 2 5 2 8 10 2 31 35 9 7 9 12 17 0 6 3 2 10 15 41 11 0 6 0 17 27 0 14 38 72 0 5 10 0 2 1 2 6 7 0 31 7 1 2 3 16 3 6 19 8 22 12 12 3 6 5 16 7 11 3 8 4 23 10 5 0 0 16 9 20 41 20 2 0 5 5 4 3 8 6 49 8 1 4 0 12 15 0 8 7 21 0 0 45 0 15 3 1 8 4 34 0 41 10 22 10 54 13 9 2 6 36 16 6 4 10 2 18 7 5 3 13 11 24 8 3 0 8 2 5 38 4 39 11 10 0 14 11 7 1 5 8 3 17 0 10 31 14 47 20 5 1 0 4 1 8 1 9 4 1 4 10 18 9 0 50 17 9 0 14 5 3 9;
8 5 0 0 5 0 4 0 0 0 0 0 0 0 0 0 0 3 0 5 0 3 0 0 0 0 0 0 0 0 0 4 0 0 0 0 3 3 0 0 0 0 0 0 0 0 0 0 0 0 3 0 0 0 0 0 0 0 0 0 3 0 6 0 0 0 0 0 5 0 4 0 0 5 0 0 0 0 0 0 0 0 5 8 0 3 0 0 0 0 0 0 0 0 0 0 2 0 0 0 0 5 0 0 0 4 0 0 0 0 0 0 0 0 0 3 0 0 0 0 0 2 0 3 6 0 5 0 2 0 0 0 0 6 0 0 0 0 0 0 0 0 0 0 0 5 0 0 0 0 0 0 0 0 0 0 0 0 0 4 3 0 0 0 0 0 2 0 0 0 0 0 0 0 0 0 3 0 0 0 0 0 0 0 0 0 5 4 0 0 5 0 0 0 0 0 0 3 0 4 0 3 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 3 4 0 0 0 0 0 2 0 3 0 3 6 0 0 0 4 6 0 0 0 0 0 3 0 0 4 0 0 0 0 0 0 0 0;
0 0 0 0 0 0 0 0 0 0 4 0 0 0 0 3 0 4 0 0 5 3 0 0 0 0 0 3 0 4 0 0 0 0 0 0 7 0 0 0 0 3 0 6 0 0 0 0 0 0 0 0 0 4 0 0 0 0 0 3 0 0 2 4 0 2 0 0 0 0 0 0 0 2 0 6 0 0 0 6 0 7 6 0 3 0 0 0 0 0 4 0 0 0 0 4 0 6 0 3 7 0 0 0 0 0 0 0 6 0 0 0 0 0 3 0 6 3 0 0 0 6 0 0 0 0 0 4 0 0 0 0 0 5 0 0 0 0 2 0 4 7 0 0 0 0 0 0 4 0 0 4 0 0 0 5 3 0 5 0 0 0 2 0 0 2 0 0 0 0 0 0 0 0 0 0 0 2 0 0 0 0 0 0 0 0 2 0 0 0 3 0 0 4 0 0 0 0 0 0 0 0 0 3 0 0 0 3 0 0 0 0 0 3 0 0 4 2 5 4 0 0 0 0 0 3 0 0 5 0 5 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 4 0 4 0 0 7 4 0 6 0 0 0 0;
0 0 0 0 3 0 0 0 0 0 0 2 3 0 0 0 0 0 0 0 0 0 0 0 4 0 0 0 0 0 0 4 0 0 0 0 2 0 0 0 0 0 0 0 0 8 5 0 0 0 5 0 0 0 0 0 0 0 7 0 0 6 0 3 3 0 0 0 0 0 0 0 0 0 0 0 0 0 3 6 0 0 0 0 6 0 0 0 0 0 3 0 2 0 0 0 0 5 0 0 0 5 0 4 0 3 4 0 3 0 0 0 0 2 0 2 0 0 0 0 0 3 0 0 0 0 0 3 0 0 0 0 0 0 2 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 3 0 0 0 0 0 5 0 0 0 0 0 4 0 3 0 4 0 0 0 6 0 4 0 0 4 0 0 0 0 0 0 0 0 0 0 0 0 0 5 6 0 0 0 0 0 0 0 0 3 0 2 3 5 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 4 3 0 0 3 7 0 0 0 0 0 2 0 0 5 0 0 0 0 0 0 4 0 2 0 0 0 0 0 0 0 0 4 4 0 0 0;
7 0 9 0 3 0 2 15 0 0 0 1 0 0 0 0 0 0 0 10 0 0 0 18 0 0 0 0 5 0 0 5 0 0 0 0 0 11 0 0 0 0 0 0 0 6 0 0 0 0 0 2 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 2 1 0 0 0 0 0 0 0 0 8 2 0 0 0 10 0 5 0 0 0 0 0 0 0 3 4 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 3 0 6 8 38 0 19 0 3 0 0 6 4 0 0 0 5 0 0 0 0 20 0 0 1 4 128 0 0 0 0 0 0 0 0 13 0 0 0 0 0 0 0 1 3 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 14 0 0 0 0 0 0 0 7 0 0 0 0 2 0 2 1 0 0 0 0 0 0 0 20 0 0 6 0 0 0 0 0 0 7 0 0 0 0 0 13 0 0 0 9 12 0 0 0 6 0 0 0 0 7 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 16 0 0 0 3 3 5;
28 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 12 0 8 0 0 0 0 0 0 0 1 0 0 0 5 0 0 0 7 1 0 0 4 14 0 0 0 8 0 0 0 0 0 0 0 0 0 5 0 0 0 6 8 0 0 6 0 0 0 0 0 0 0 0 0 0 39 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 20 0 0 0 0 0 0 0 0 0 5 0 0 5 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 15 0 0 0 3 0 0 0 0 0 0 0 0 0 0 0 0 0 14 0 0 0 0 0 0 0 0 0 0 8 0 0 0 0 0 0 0 0 0 0 6 0 0 5 4 0 0 3 0 0 0 0 0 0 2 0 0 0 0 0 0 0 0 0 0 0 4 0 0 19 0 0 0 0 0 0 0 0 0 0 0 11 0 4 0 0 0 0 0 0 0 0 0 0 1 4 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0;
6 0 0 9 0 0 4 0 0 5 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 5 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 3 0 0 0 0 0 0 3 0 0 0 0 0 0 0 0 3 0 0 0 0 0 0 0 0 0 0 35 0 3 0 0 0 0 0 0 0 0 0 6 0 0 12 0 0 0 2 0 3 0 4 0 0 0 0 0 0 0 14 3 0 0 0 0 0 0 0 0 0 0 6 0 0 7 0 0 0 12 0 0 0 0 0 3 0 0 0 0 0 0 0 6 0 3 4 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 5 0 0 0 0 0 0 0 8 21 0 0 0 0 0 0 0 17 0 0 2 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 7 0 12 0 0 0 12 0 0 0 0 11 0 1 0 0 0 0 0 0 0 1 0 0 13 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0];

fprintf('%.10g\n', T);
fprintf('%.10g\n', nSKU);
fprintf('%.10g\n', alpha);
fprintf('%.10g\n', kMA);
fprintf('%.10g\n', train_end);
fprintf('%.10g\n', h_lead);
for i = 1:nSKU
    for t = 1:T
        fprintf('%.10g\n', Y(i, t));
    end
end

% Classification of all 12 SKUs.
counts = zeros(1, 4);
max_adi_resid = 0;
for i = 1:nSKU
    y = Y(i, :);
    nz = 0;
    ssum = 0;
    for t = 1:T
        if y(t) > 0
            nz = nz + 1;
            ssum = ssum + y(t);
        end
    end
    adi = T / nz;
    mu_nz = ssum / nz;
    var_nz = 0;
    for t = 1:T
        if y(t) > 0
            var_nz = var_nz + (y(t) - mu_nz) * (y(t) - mu_nz);
        end
    end
    var_nz = var_nz / nz;
    cv2 = var_nz / (mu_nz * mu_nz);
    if adi < 1.32 && cv2 < 0.49
        cat = 1;
    elseif adi < 1.32
        cat = 2;
    elseif cv2 < 0.49
        cat = 3;
    else
        cat = 4;
    end
    counts(cat) = counts(cat) + 1;
    resid = abs(adi * nz - T);
    if resid > max_adi_resid
        max_adi_resid = resid;
    end
    fprintf('%.10g\n', nz);
    fprintf('%.10g\n', adi);
    fprintf('%.10g\n', cv2);
    fprintf('%.10g\n', cat);
    fprintf('%.10g\n', sum(y) / T);
end
for c = 1:4
    fprintf('%.10g\n', counts(c));
end

% Hand case.
yh = [0 4 0 0 6 0 2];
Fh = fc_series(yh, 0.5, 3);
for m = 1:5
    for t = 1:7
        fprintf('%.10g\n', Fh(m, t));
    end
end
for j = 1:4
    fprintf('%.10g\n', Fh(6, j));
end
nxt_h = next_fc(yh, Fh, 0.5, 3);
for m = 1:5
    fprintf('%.10g\n', nxt_h(m));
end

% Main SKU 7 at alpha = 0.2.
y7 = Y(7, :);
F7 = fc_series(y7, alpha, kMA);
for j = 1:4
    fprintf('%.10g\n', F7(6, j));
end
nxt7 = next_fc(y7, F7, alpha, kMA);
for m = 1:5
    fprintf('%.10g\n', nxt7(m));
end
for m = 1:5
    for t = train_end + 1:T
        fprintf('%.10g\n', F7(m, t));
    end
end
for m = 1:5
    mm = eval_metrics(y7, F7(m, :), train_end, h_lead);
    for j = 1:8
        fprintf('%.10g\n', mm(j));
    end
end

% Pooled slow-moving panel SKUs 7-12 at alpha = 0.2.
pool = zeros(5, 8);
relbias_sku = zeros(6, 5);
pi_final = zeros(1, 6);
for i = 7:12
    y = Y(i, :);
    F = fc_series(y, alpha, kMA);
    pi_final(i - 6) = F(6, 3);
    for m = 1:5
        mm = eval_metrics(y, F(m, :), train_end, h_lead);
        for j = 1:8
            pool(m, j) = pool(m, j) + mm(j) / 6;
        end
        relbias_sku(i - 6, m) = mm(2);
    end
end
for m = 1:5
    for j = 1:8
        fprintf('%.10g\n', pool(m, j));
    end
end
for i = 1:6
    for m = 1:5
        fprintf('%.10g\n', relbias_sku(i, m));
    end
end

% Alpha sensitivity, pooled SKUs 7-12,
% methods SES(1), Croston(3), SBA(4), TSB(5).
alphas = [0.1 0.2 0.3];
meth = [1 3 4 5];
for a = 1:3
    acc = zeros(4, 3);
    if alphas(a) == alpha
        for mi = 1:4
            acc(mi, 1) = pool(meth(mi), 2);
            acc(mi, 2) = pool(meth(mi), 5);
            acc(mi, 3) = pool(meth(mi), 6);
        end
    end
    for i = 7:12
        if alphas(a) == alpha
            continue;
        end
        y = Y(i, :);
        F = fc_series(y, alphas(a), kMA);
        for mi = 1:4
            mm = eval_metrics(y, F(meth(mi), :), train_end, h_lead);
            acc(mi, 1) = acc(mi, 1) + mm(2) / 6;
            acc(mi, 2) = acc(mi, 2) + mm(5) / 6;
            acc(mi, 3) = acc(mi, 3) + mm(6) / 6;
        end
    end
    for mi = 1:4
        for j = 1:3
            fprintf('%.10g\n', acc(mi, j));
        end
    end
end

% Identities.
fprintf('%.10g\n', nxt7(4) / nxt7(3));
fprintf('%.10g\n', 1 - alpha / 2);
fprintf('%.10g\n', max_adi_resid);
fprintf('%.10g\n', sum(counts));
for i = 1:6
    fprintf('%.10g\n', pi_final(i));
end

function F = fc_series(y, alpha, k)
    % Rows 1..5: one-step-ahead forecasts SES, MA,
    % Croston, SBA, TSB (0 where not yet defined).
    % Row 6, cols 1..4: final states z, p, pi, SES level.
    n = length(y);
    F = zeros(6, n);
    lev = y(1);
    for t = 2:n
        F(1, t) = lev;
        lev = lev + alpha * (y(t) - lev);
    end
    wsum = sum(y(1:k));
    for t = k + 1:n
        F(2, t) = wsum / k;
        wsum = wsum + y(t) - y(t - k);
    end
    t1 = 1;
    while y(t1) == 0
        t1 = t1 + 1;
    end
    z = y(t1);
    phat = t1;
    pi = 1 / t1;
    tlast = t1;
    for t = t1 + 1:n
        F(3, t) = z / phat;
        F(4, t) = (1 - alpha / 2) * z / phat;
        F(5, t) = pi * z;
        if y(t) > 0
            q = t - tlast;
            z = z + alpha * (y(t) - z);
            phat = phat + alpha * (q - phat);
            tlast = t;
            pi = pi + alpha * (1 - pi);
        else
            pi = pi + alpha * (0 - pi);
        end
    end
    F(6, 1) = z;
    F(6, 2) = phat;
    F(6, 3) = pi;
    F(6, 4) = lev;
end

function nxt = next_fc(y, F, alpha, k)
    n = length(y);
    z = F(6, 1);
    phat = F(6, 2);
    pi = F(6, 3);
    lev = F(6, 4);
    nxt = zeros(1, 5);
    nxt(1) = lev;
    nxt(2) = sum(y(n - k + 1:n)) / k;
    nxt(3) = z / phat;
    nxt(4) = (1 - alpha / 2) * z / phat;
    nxt(5) = pi * z;
end

function mm = eval_metrics(y, f, train_end, h)
    % [ME relbias MAE RMSE MASE RMSSE cover1 cover4]
    n = length(y);
    scale_mae = 0;
    scale_mse = 0;
    for t = 2:train_end
        d = y(t) - y(t - 1);
        scale_mae = scale_mae + abs(d);
        scale_mse = scale_mse + d * d;
    end
    scale_mae = scale_mae / (train_end - 1);
    scale_mse = scale_mse / (train_end - 1);
    ne = n - train_end;
    se = 0;
    sae = 0;
    sse = 0;
    sf = 0;
    sy = 0;
    cov1 = 0;
    for t = train_end + 1:n
        e = y(t) - f(t);
        se = se + e;
        sae = sae + abs(e);
        sse = sse + e * e;
        sf = sf + f(t);
        sy = sy + y(t);
        if f(t) >= y(t)
            cov1 = cov1 + 1;
        end
    end
    mae = sae / ne;
    mse = sse / ne;
    pref = zeros(1, n + 1);
    for t = 1:n
        pref(t + 1) = pref(t) + y(t);
    end
    cov4 = 0;
    norig = 0;
    for s = train_end:n - h
        ltd = pref(s + h + 1) - pref(s + 1);
        if h * f(s + 1) >= ltd
            cov4 = cov4 + 1;
        end
        norig = norig + 1;
    end
    mm = zeros(1, 8);
    mm(1) = se / ne;
    mm(2) = sf / sy - 1;
    mm(3) = mae;
    mm(4) = sqrt(mse);
    mm(5) = mae / scale_mae;
    mm(6) = sqrt(mse / scale_mse);
    mm(7) = cov1 / ne;
    mm(8) = cov4 / norig;
end
