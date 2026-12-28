% Production / TPM: Overall Equipment Effectiveness
% (OEE) and the six big losses (Nakajima, TPM).
%
%   OEE = Availability * Performance * Quality
%   A = run time / planned production time
%   P = ideal cycle time * total count / run time
%   Q = good count / total count
% Planned production time (PPT) excludes planned stops
% (breaks, planned maintenance); unplanned stops are
% losses inside OEE. TEEP = loading * OEE with
% loading = PPT / shift time, so TEEP also charges
% planned stops. Six big losses, in time equivalents:
%   availability: (1) breakdowns, (2) setup/adjustment
%   performance:  (3) idling/minor stops,
%                 (4) reduced speed
%   quality:      (5) process defects,
%                 (6) startup rejects
% The waterfall telescopes exactly:
%   PPT = breakdown + setup + minor + reduced-speed
%         + ideal*(process + startup defects)
%         + ideal*good count   (fully productive time)
% and OEE = fully productive time / PPT. Performance
% splits as minor-stop factor * speed factor, with
% minor factor = (run - minor)/run and speed factor
% = ideal*total/(run - minor). P > 1 is impossible
% under a true ideal cycle: it flags a wrong ideal
% cycle time, not superhuman performance.
% Reference benchmark ("world class", Nakajima):
% A 0.90 * P 0.95 * Q 0.999 = 0.854145, often quoted
% rounded as 85%.
%
% Workflow (one bottleneck machine, one 8 h shift;
% measurements are a stated design scenario, not a
% field extract):
%   Baseline: shift 480 min, planned stops 40
%     (breaks + planned maintenance), breakdown 45,
%     setup 35, minor stops/idling 24, ideal cycle
%     0.5 min/unit, total count 600, process defects
%     18, startup rejects 12.
%   Improvement plan (TPM): breakdown 45 -> 20,
%     setup 35 -> 15 (SMED), minor stops 24 -> 10,
%     reduced-speed loss halved, defects 18+12 ->
%     8+4; total count 754 follows from the freed
%     time at the stated losses (see witness).
% Plus: loss waterfall with shares, inverse design
% (availability needed for target OEE 0.85 and 0.75,
% feasibility, stop-minute budgets; single-lever
% performance/quality needed for 0.85), marginal
% sensitivities, factor and operational sweeps, and
% boundary/identity checks.
%
% Printed values, one per line, 145 total:
%   Baseline raw inputs: shift, planned stops,
%     breakdown, setup, minor, ideal cycle, total,
%     process defects, startup rejects ... and the
%     planned-stop split check 40 = 30 + 10 is in
%     the witness; here: 9 inputs + target 0.85.  (10)
%   Hand case 1 (perfect: PPT 400, no stops, ideal
%     cycle 2, total = good = 200): A P Q OEE.    (4)
%   Hand case 2 (PPT 400, breakdown 30, setup 10,
%     minor 20, ideal cycle 1, total 300, defects
%     10 + 5): A P Q OEE.                         (4)
%   Baseline vector: PPT, run, A, P, Q, OEE, good,
%     fully productive, reduced-speed loss, quality
%     loss time, loading, TEEP, minor factor,
%     speed factor.                              (14)
%   Improvement raw inputs: breakdown, setup,
%     minor, total, process defects, startup.     (6)
%   Improvement vector, same layout.             (14)
%   Baseline waterfall: six losses, total loss,
%     fully productive, losses + fully; six shares
%     of total loss; category losses (availability,
%     performance, quality) and their shares.     (21)
%   Improvement waterfall: six losses, total loss,
%     fully productive.                           (8)
%   Inverse design: baseline A needed for 0.85,
%     feasible flag, max OEE at A = 1, A needed for
%     0.75, max unplanned minutes for 0.75, cut
%     needed from current unplanned, P needed for
%     0.85, Q needed for 0.85; improvement A needed
%     for 0.85, max unplanned minutes, additional
%     cut needed, gap to 0.85; world-class product
%     0.90*0.95*0.999.                           (13)
%   Marginals (percentage points of OEE): per +1 pp
%     of A, of P, of Q; per minute of unplanned
%     stop removed (P, Q held); per defect converted
%     to good (total held).                       (5)
%   Sweeps: A = 0.70:0.05:1.00 (7) and P likewise
%     (7), other factors at baseline; Q =
%     0.85:0.03:1.00 (6); breakdown minutes
%     [0 15 30 45 60 90] with setup, P, Q held (6);
%     total defects [0 10 20 30 45 60] with total
%     count held (6); minor-stop minutes
%     [0 12 24 36 48] with run time and speed
%     factor held (5).                           (37)
%   Boundaries/identities: P if total were 800 in
%     the baseline run time, its >1 flag, run/shift
%     (the wrong "availability" that charges planned
%     stops); baseline waterfall - PPT, OEE -
%     fully/PPT, TEEP - loading*OEE, P - minor
%     factor*speed factor, loss shares sum - 1;
%     improvement waterfall - PPT.                (9)

shift = 480;
planned = 40;
bd = 45;
su = 35;
minor = 24;
ic = 0.5;
total = 600;
proc = 18;
startup = 12;
target = 0.85;
fprintf('%.10g\n', shift);
fprintf('%.10g\n', planned);
fprintf('%.10g\n', bd);
fprintf('%.10g\n', su);
fprintf('%.10g\n', minor);
fprintf('%.10g\n', ic);
fprintf('%.10g\n', total);
fprintf('%.10g\n', proc);
fprintf('%.10g\n', startup);
fprintf('%.10g\n', target);

% Hand cases (shift 480, planned stops 80, PPT 400).
h1 = oee_calc(480, 80, 0, 0, 0, 2, 200, 0, 0);
fprintf('%.10g\n', h1(3));
fprintf('%.10g\n', h1(4));
fprintf('%.10g\n', h1(5));
fprintf('%.10g\n', h1(6));
h2 = oee_calc(480, 80, 30, 10, 20, 1, 300, 10, 5);
fprintf('%.10g\n', h2(3));
fprintf('%.10g\n', h2(4));
fprintf('%.10g\n', h2(5));
fprintf('%.10g\n', h2(6));

% Baseline.
b = oee_calc(shift, planned, bd, su, minor, ic, ...
             total, proc, startup);
for j = 1:14
    fprintf('%.10g\n', b(j));
end

% Improvement plan.
bd2 = 20;
su2 = 15;
minor2 = 10;
total2 = 754;
proc2 = 8;
startup2 = 4;
fprintf('%.10g\n', bd2);
fprintf('%.10g\n', su2);
fprintf('%.10g\n', minor2);
fprintf('%.10g\n', total2);
fprintf('%.10g\n', proc2);
fprintf('%.10g\n', startup2);
g = oee_calc(shift, planned, bd2, su2, minor2, ic, ...
             total2, proc2, startup2);
for j = 1:14
    fprintf('%.10g\n', g(j));
end

% Baseline waterfall: six losses in minutes.
loss = zeros(1, 6);
loss(1) = bd;
loss(2) = su;
loss(3) = minor;
loss(4) = b(9);
loss(5) = ic * proc;
loss(6) = ic * startup;
ltot = 0;
for j = 1:6
    ltot = ltot + loss(j);
    fprintf('%.10g\n', loss(j));
end
fprintf('%.10g\n', ltot);
fprintf('%.10g\n', b(8));
fprintf('%.10g\n', ltot + b(8));
shares = zeros(1, 6);
for j = 1:6
    shares(j) = loss(j) / ltot;
    fprintf('%.10g\n', shares(j));
end
cat = zeros(1, 3);
cat(1) = loss(1) + loss(2);
cat(2) = loss(3) + loss(4);
cat(3) = loss(5) + loss(6);
for j = 1:3
    fprintf('%.10g\n', cat(j));
end
for j = 1:3
    fprintf('%.10g\n', cat(j) / ltot);
end

% Improvement waterfall.
loss2 = zeros(1, 6);
loss2(1) = bd2;
loss2(2) = su2;
loss2(3) = minor2;
loss2(4) = g(9);
loss2(5) = ic * proc2;
loss2(6) = ic * startup2;
ltot2 = 0;
for j = 1:6
    ltot2 = ltot2 + loss2(j);
    fprintf('%.10g\n', loss2(j));
end
fprintf('%.10g\n', ltot2);
fprintf('%.10g\n', g(8));

% Inverse design. A_needed = target/(P*Q); feasible
% iff A_needed <= 1; unplanned budget from
% A = (PPT - unplanned)/PPT.
a_need = target / (b(4) * b(5));
fprintf('%.10g\n', a_need);
fprintf('%.10g\n', a_need <= 1);
fprintf('%.10g\n', b(4) * b(5));
a_need75 = 0.75 / (b(4) * b(5));
fprintf('%.10g\n', a_need75);
budget75 = b(1) * (1 - a_need75);
fprintf('%.10g\n', budget75);
fprintf('%.10g\n', (bd + su) - budget75);
fprintf('%.10g\n', target / (b(3) * b(5)));
fprintf('%.10g\n', target / (b(3) * b(4)));
a_need_g = target / (g(4) * g(5));
fprintf('%.10g\n', a_need_g);
budget_g = g(1) * (1 - a_need_g);
fprintf('%.10g\n', budget_g);
fprintf('%.10g\n', (bd2 + su2) - budget_g);
fprintf('%.10g\n', target - g(6));
fprintf('%.10g\n', 0.90 * 0.95 * 0.999);

% Marginals, in percentage points of OEE. OEE is a
% product, so +1 pp of one factor adds the product
% of the other two, in pp.
fprintf('%.10g\n', b(4) * b(5));
fprintf('%.10g\n', b(3) * b(5));
fprintf('%.10g\n', b(3) * b(4));
fprintf('%.10g\n', 100 * b(4) * b(5) / b(1));
fprintf('%.10g\n', 100 * ic / b(1));

% Sensitivity sweeps.
for i = 0:6
    a = 0.70 + 0.05 * i;
    fprintf('%.10g\n', a * b(4) * b(5));
end
for i = 0:6
    p = 0.70 + 0.05 * i;
    fprintf('%.10g\n', b(3) * p * b(5));
end
for i = 0:5
    q = 0.85 + 0.03 * i;
    fprintf('%.10g\n', b(3) * b(4) * q);
end
bds = [0 15 30 45 60 90];
for i = 1:6
    a = (b(1) - su - bds(i)) / b(1);
    fprintf('%.10g\n', a * b(4) * b(5));
end
defs = [0 10 20 30 45 60];
for i = 1:6
    q = (total - defs(i)) / total;
    fprintf('%.10g\n', b(3) * b(4) * q);
end
mins = [0 12 24 36 48];
for i = 1:5
    p = ((b(2) - mins(i)) / b(2)) * b(14);
    fprintf('%.10g\n', b(3) * p * b(5));
end

% Boundaries and identities.
p_over = ic * 800 / b(2);
fprintf('%.10g\n', p_over);
fprintf('%.10g\n', p_over > 1);
fprintf('%.10g\n', b(2) / shift);
fprintf('%.10g\n', ltot + b(8) - b(1));
fprintf('%.10g\n', b(6) - b(8) / b(1));
fprintf('%.10g\n', b(12) - b(11) * b(6));
fprintf('%.10g\n', b(4) - b(13) * b(14));
ssum = 0;
for j = 1:6
    ssum = ssum + shares(j);
end
fprintf('%.10g\n', ssum - 1);
fprintf('%.10g\n', ltot2 + g(8) - g(1));

function v = oee_calc(shift, planned, bd, su, minor, ...
                      ic, total, proc, startup)
    % [PPT run A P Q OEE good fully reduced quality
    %  loading TEEP minor-factor speed-factor]
    ppt = shift - planned;
    run = ppt - bd - su;
    a = run / ppt;
    p = ic * total / run;
    good = total - proc - startup;
    q = good / total;
    oee = a * p * q;
    fully = ic * good;
    reduced = run - minor - ic * total;
    quality = ic * (proc + startup);
    loading = ppt / shift;
    teep = fully / shift;
    minor_f = (run - minor) / run;
    speed_f = ic * total / (run - minor);
    v = zeros(1, 14);
    v(1) = ppt;
    v(2) = run;
    v(3) = a;
    v(4) = p;
    v(5) = q;
    v(6) = oee;
    v(7) = good;
    v(8) = fully;
    v(9) = reduced;
    v(10) = quality;
    v(11) = loading;
    v(12) = teep;
    v(13) = minor_f;
    v(14) = speed_f;
end
