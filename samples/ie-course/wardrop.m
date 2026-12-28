% Wardrop equilibrium, the Braess paradox
% and Pigouvian tolls: when adding a road
% makes every driver slower, what selfish
% routing costs against the system optimum,
% and what a toll buys and whom it hurts.
% The course set had queues, location and
% scheduling, but no traffic-assignment
% workflow: no user equilibrium, no price
% of anarchy, no toll design.  This is that
% workflow.
%
% References: Wardrop (1952) for the user-
% equilibrium principle; Beckmann, McGuire
% and Winsten (1956) for the potential whose
% minimiser is the equilibrium; Braess
% (1968) for the paradox network; Pigou
% (1920) for the two-link example and the
% marginal-externality toll; Roughgarden and
% Tardos (2002) for the price of anarchy
% 4/3 bound on linear latencies; the BPR
% function after the US Bureau of Public
% Roads (1964), t = t0 (1 + 0.15 (x/c)^4).
%
% Braess network.  Origin s, destination t,
% intermediate A and B.  Links s-A and B-t
% are congestible, latency x/100; links A-t
% and s-B are fixed at 45; the cross link
% A-B has latency c0, zero in the headline
% case.  Three paths: 1 = s-A-t, 2 = s-B-t,
% 3 = s-A-B-t, flows f1, f2, f3 summing to
% demand D.  Path costs are M f + b with
% M = [0.01 0 0.01; 0 0.01 0.01;
%      0.01 0.01 0.02], b = [45; 45; c0].
% User equilibrium (UE) is the KKT point of
% Beckmann's potential: used paths share one
% cost lambda, unused paths cost no less.
% System optimum (SO) minimises total cost
% f' M f + b' f, so its KKT system replaces
% M by 2M (marginal path costs).  Both are
% solved exactly by enumerating the seven
% path supports, solving the linear KKT
% system on each, and keeping the support
% whose flows are nonnegative and whose
% unused paths are no cheaper.  No iteration,
% no tolerance in the headline numbers.
%
% Headline, D = 4000, c0 = 0.  Without the
% cross link the flow splits 2000/2000 and
% everyone pays 65.  With it, every driver
% takes s-A-B-t and pays 80: the new road
% makes all 4000 drivers 15 minutes slower,
% because at the split flow the cross path
% costs 20 + 0 + 20 = 40 and nobody can be
% kept off it.  The paradox is not a point
% accident: it holds for 3000 < D < 9000,
% the with-link cost is capped at 90 over
% 4500 <= D <= 9000 while the without-link
% cost keeps rising, and at D = 4500 the
% price of anarchy is exactly 4/3, the
% Roughgarden-Tardos bound for linear
% latencies, attained.  The system optimum
% at D = 4000 sends only 500 over the cross
% link and averages 64.69, barely under the
% 65 the unbuilt road would have given.
%
% Tolls.  A Pigouvian toll tau = x l'(x) on
% each congestible link (22.5 at the D =
% 4000 optimum) makes the tolled UE coincide
% with the SO exactly.  But the money does
% not vanish: revenue per driver is 25.31
% against a travel-time saving of 15.31, so
% a driver who values time at the toll's
% units pays 90 all-in, more than the 80 of
% the untolled paradox.  Without rebating
% the revenue, the efficient toll makes
% every user worse off in money terms while
% making the road faster.  That is the
% honest failure of the naive prescription
% "just price the externality".
%
% Cross-link quality.  As c0 rises at
% D = 4000 the SO abandons the cross link
% already at c0 > 5, while selfish drivers
% keep using it until c0 = 25, and the
% paradox (with-link UE above the 65 of no
% link) survives the whole interval
% c0 < 25.  A mediocre new road is worse
% than a useless one: useless at c0 >= 25
% it is ignored, mediocre it is overused.
%
% Pigou anchors.  One congestible link
% l(x) = x^p against a fixed link l = 1,
% demand 1: UE puts everyone on the
% congestible link at cost 1, SO holds back
% to x = (p+1)^(-1/p), and the price of
% anarchy grows with p -- 4/3 at p = 1,
% above 3 at p = 8 -- so the 4/3 comfort is
% a property of linear latency, not of
% selfish routing.  The demand sweep at
% p = 1 shows the anarchy is worst exactly
% at D = 1, where the fixed link is just
% unattractive enough to stay empty.
%
% BPR corridor.  Two parallel roads,
% t0 = [12, 14], capacities [2500, 3000],
% BPR exponent 4.  UE and SO splits by
% bisection on the cost difference and the
% marginal-cost difference, with corner
% handling (at D = 2000 the fast road takes
% everyone in UE).  The price of anarchy
% peaks at moderate load (1.068 at
% D = 3000) and falls toward 1 as demand
% saturates both roads, while the tolls
% needed
% to enforce the optimum grow without bound
% relative to the saving they buy.
%
% Elastic demand.  Demand answers cost,
% D = 8000 - k c.  Fixed points with and
% without the cross link by bisection on D.
% Mild elasticity does not cure the paradox
% (k = 50: cost 80 against 68, throughput
% down from 4600 to 4000); only at k = 100
% does demand fall far enough that the
% cross link finally helps.  Building the
% road and letting demand adjust is not a
% substitute for pricing it.
%
% Algorithms, and the naive one failing.
% All-or-nothing best response at D = 6000
% oscillates with period 2 between paths 1
% and 2 forever: each switch is promised 45
% and delivers 105, against an equilibrium
% cost of 90 it never visits.  Frank-Wolfe
% on Beckmann's potential with exact line
% search drives the relative gap under
% 3e-6 in 20 iterations.  The method of
% successive averages (step 1/k) on an
% asymmetric variant (fixed links 45 and
% 52, c0 = 2, exact UE [1700; 1000; 3300]
% at cost 95) still has gap 2.6e-5 after
% 5000 iterations: correct, and slow enough
% to matter.  Gap here is (f'c - D min c) /
% f'c, the standard relative equilibrium
% gap.
%
% Printed stream, in order: parameters
% (fixed latency, congestion denominator,
% headline demand, algorithm demand); Pigou
% exponent rows (SO flow, SO average, price
% of anarchy, toll) for p in [1 2 3 4 6 8];
% Pigou demand rows at p = 1 (UE flow, UE
% average, SO flow, price of anarchy) for
% D in [0.25 0.5 0.75 1 1.5 2 3]; Braess
% demand rows (f1, f3, UE cost with link,
% UE cost without, SO f1, SO f3, SO
% average, price of anarchy, toll) for D in
% [1000 2000 2500 3000 3500 4000 4500 5000
% 6000 8000], f2 = f1 by symmetry; cross-
% link rows at D = 4000 (f1, f3, UE cost,
% SO f3, price of anarchy) for c0 in
% [0 2.5 5 10 15 20 24 25 30]; BPR rows
% (UE flow road 1, UE cost, SO flow road 1,
% SO average, price of anarchy, toll 1,
% toll 2) for D in 2000:1000:9000; elastic
% rows (demand without, cost without,
% demand with, cost with, demand change)
% for k in [0 10 25 50 75 100]; Frank-Wolfe
% checkpoints (k, f3, gap) at k in
% [1 2 3 5 10 20 50]; MSA checkpoints
% (k, f3, gap) at k in
% [10 50 100 500 1000 2000 5000];
% all-or-nothing rows (path chosen,
% perceived cost, realised cost) for 6
% switches; headline D = 4000 detail (UE
% link flows s-A, A-t, A-B, unused path
% cost, SO link flow s-A, toll, tolled-UE
% f1, tolled-UE f3, all-in cost, revenue
% per driver, saving per driver, revenue /
% saving); eight flags.
%
% Interpreter note: postfix transpose A'
% does not parse in Taraz (known from
% kalman.m); transpose(A) is used.  The
% backslash solve and min-with-index are
% exercised here.

M = [0.01 0 0.01; 0 0.01 0.01; 0.01 0.01 0.02];
fprintf('%.10g\n', 45);
fprintf('%.10g\n', 100);
fprintf('%.10g\n', 4000);
fprintf('%.10g\n', 6000);

% Pigou exponent sweep, demand 1.
ps = [1 2 3 4 6 8];
pigouPoa8 = 0;
for i = 1:6
    p = ps(i);
    xso = (p + 1)^(-1 / p);
    avgso = xso^(p + 1) + 1 - xso;
    poa = 1 / avgso;
    tau = p * xso^p;
    fprintf('%.10g\n', xso);
    fprintf('%.10g\n', avgso);
    fprintf('%.10g\n', poa);
    fprintf('%.10g\n', tau);
    if p == 8
        pigouPoa8 = poa;
    end
end

% Pigou demand sweep, p = 1.
ds = [0.25 0.5 0.75 1 1.5 2 3];
for i = 1:7
    D = ds(i);
    xue = min(D, 1);
    if D <= 1
        avgue = D;
    else
        avgue = 1;
    end
    xso = min(D, 0.5);
    avgso = (xso^2 + (D - xso)) / D;
    fprintf('%.10g\n', xue);
    fprintf('%.10g\n', avgue);
    fprintf('%.10g\n', xso);
    fprintf('%.10g\n', avgue / avgso);
end

% Braess demand sweep, c0 = 0.
b = [45; 45; 0];
Ds = [1000 2000 2500 3000 3500 4000 4500 ...
      5000 6000 8000];
poa4500 = 0;
costW4000 = 0;
costWO4000 = 0;
for i = 1:10
    D = Ds(i);
    [f, lam] = kktSolve(M, D, b, 1);
    [g, lamg] = kktSolve(M, D, b, 2);
    costWO = 45 + D / 200;
    avgso = (transpose(g) * (M * g + b)) / D;
    poa = lam / avgso;
    tau = (g(1) + g(3)) / 100;
    fprintf('%.10g\n', f(1));
    fprintf('%.10g\n', f(3));
    fprintf('%.10g\n', lam);
    fprintf('%.10g\n', costWO);
    fprintf('%.10g\n', g(1));
    fprintf('%.10g\n', g(3));
    fprintf('%.10g\n', avgso);
    fprintf('%.10g\n', poa);
    fprintf('%.10g\n', tau);
    if D == 4500
        poa4500 = poa;
    end
    if D == 4000
        costW4000 = lam;
        costWO4000 = costWO;
    end
end

% Cross-link latency sweep, D = 4000.
c0s = [0 2.5 5 10 15 20 24 25 30];
ueF3c10 = 0;
soF3c10 = 0;
for i = 1:9
    bc = [45; 45; c0s(i)];
    [f, lam] = kktSolve(M, 4000, bc, 1);
    [g, lamg] = kktSolve(M, 4000, bc, 2);
    avgso = (transpose(g) * (M * g + bc)) / 4000;
    fprintf('%.10g\n', f(1));
    fprintf('%.10g\n', f(3));
    fprintf('%.10g\n', lam);
    fprintf('%.10g\n', g(3));
    fprintf('%.10g\n', lam / avgso);
    if c0s(i) == 10
        ueF3c10 = f(3);
        soF3c10 = g(3);
    end
end

% BPR corridor, demands 2000:1000:9000.
for i = 1:8
    D = 1000 + 1000 * i;
    xue = bprSplit(D, 0);
    cue = bprTime(xue, 1);
    xso = bprSplit(D, 1);
    avgso = (xso * bprTime(xso, 1) ...
        + (D - xso) * bprTime(D - xso, 2)) / D;
    tau1 = bprToll(xso, 1);
    tau2 = bprToll(D - xso, 2);
    fprintf('%.10g\n', xue);
    fprintf('%.10g\n', cue);
    fprintf('%.10g\n', xso);
    fprintf('%.10g\n', avgso);
    fprintf('%.10g\n', cue / avgso);
    fprintf('%.10g\n', tau1);
    fprintf('%.10g\n', tau2);
end

% Elastic demand, D = 8000 - k c.
ks = [0 10 25 50 75 100];
for i = 1:6
    k = ks(i);
    Dwo = elasticDemand(M, k, 0);
    Dw = elasticDemand(M, k, 1);
    cwo = 45 + Dwo / 200;
    [fw, cw] = kktSolve(M, Dw, b, 1);
    fprintf('%.10g\n', Dwo);
    fprintf('%.10g\n', cwo);
    fprintf('%.10g\n', Dw);
    fprintf('%.10g\n', cw);
    fprintf('%.10g\n', Dw - Dwo);
end

% Frank-Wolfe on Beckmann potential, D=6000.
D = 6000;
f = [0; 0; D];
fwGap20 = 0;
for k = 1:50
    c = M * f + b;
    [mc, path] = min(c);
    gap = (transpose(f) * c - D * mc) ...
        / (transpose(f) * c);
    if k == 1 || k == 2 || k == 3 || k == 5 ...
            || k == 10 || k == 20 || k == 50
        fprintf('%.10g\n', k);
        fprintf('%.10g\n', f(3));
        fprintf('%.10g\n', gap);
    end
    if k == 20
        fwGap20 = gap;
    end
    y = zeros(3, 1);
    y(path) = D;
    d = y - f;
    denom = transpose(d) * M * d;
    if denom > 0
        alpha = -(transpose(c) * d) / denom;
    else
        alpha = 0;
    end
    if alpha > 1
        alpha = 1;
    end
    if alpha < 0
        alpha = 0;
    end
    f = f + alpha * d;
end

% All-or-nothing best response at D = 6000
% oscillates with period 2 between paths 1
% and 2 forever: each switch is promised 45
% and delivers 105, against an equilibrium
% cost of 90 it never visits.  Frank-Wolfe
% on Beckmann's potential with exact line
% search drives the relative gap under
% 3e-6 in 20 iterations.  The method of
% successive averages (step 1/k) on an
% asymmetric variant (fixed links 45 and
% 52, c0 = 2, exact UE [1700; 1000; 3300]
% at cost 95) still has gap 2.6e-5 after
% 5000 iterations: correct, and slow enough
% to matter.  Gap here is (f'c - D min c) /
% f'c, the standard relative equilibrium
% gap.
%
% Printed stream, in order: parameters
% (fixed latency, congestion denominator,
% headline demand, algorithm demand); Pigou
% exponent rows (SO flow, SO average, price
% of anarchy, toll) for p in [1 2 3 4 6 8];
% MSA, asymmetric variant, D = 6000.
% Scalar form of the same path-cost map:
% c1 = (f1+f3)/100 + 45, c2 = (f2+f3)/100
% + 52, c3 = (f1+f2+2 f3)/100 + 2.
g1 = 0;
g2 = 0;
g3 = D;
msaGap5000 = 0;
for k = 1:5000
    c1 = (g1 + g3) / 100 + 45;
    c2 = (g2 + g3) / 100 + 52;
    c3 = (g1 + g2 + 2 * g3) / 100 + 2;
    if c1 <= c2 && c1 <= c3
        y1 = D; y2 = 0; y3 = 0;
    elseif c2 <= c3
        y1 = 0; y2 = D; y3 = 0;
    else
        y1 = 0; y2 = 0; y3 = D;
    end
    g1 = (1 - 1 / k) * g1 + (1 / k) * y1;
    g2 = (1 - 1 / k) * g2 + (1 / k) * y2;
    g3 = (1 - 1 / k) * g3 + (1 / k) * y3;
    if k == 10 || k == 50 || k == 100 ...
            || k == 500 || k == 1000 ...
            || k == 2000 || k == 5000
        c1 = (g1 + g3) / 100 + 45;
        c2 = (g2 + g3) / 100 + 52;
        c3 = (g1 + g2 + 2 * g3) / 100 + 2;
        mc = min([c1 c2 c3]);
        tot = g1 * c1 + g2 * c2 + g3 * c3;
        gap = (tot - D * mc) / tot;
        fprintf('%.10g\n', k);
        fprintf('%.10g\n', g3);
        fprintf('%.10g\n', gap);
        if k == 5000
            msaGap5000 = gap;
        end
    end
end


% All-or-nothing best response, D = 6000.
f = [0; 0; D];
aonPaths = zeros(1, 6);
for k = 1:6
    c = M * f + b;
    [mc, path] = min(c);
    aonPaths(k) = path;
    f = zeros(3, 1);
    f(path) = D;
    cnew = M * f + b;
    fprintf('%.10g\n', path);
    fprintf('%.10g\n', mc);
    fprintf('%.10g\n', cnew(path));
end

% Headline detail, D = 4000, c0 = 0.
[f, lam] = kktSolve(M, 4000, b, 1);
[g, lamg] = kktSolve(M, 4000, b, 2);
costs = M * f + b;
tau = (g(1) + g(3)) / 100;
bt = b + [tau; tau; 2 * tau];
[ft, lamt] = kktSolve(M, 4000, bt, 1);
avgso = (transpose(g) * (M * g + b)) / 4000;
revPer = tau * 2 * (g(1) + g(3)) / 4000;
savePer = lam - avgso;
fprintf('%.10g\n', f(1) + f(3));
fprintf('%.10g\n', f(1));
fprintf('%.10g\n', f(3));
fprintf('%.10g\n', costs(1));
fprintf('%.10g\n', g(1) + g(3));
fprintf('%.10g\n', tau);
fprintf('%.10g\n', ft(1));
fprintf('%.10g\n', ft(3));
fprintf('%.10g\n', lamt);
fprintf('%.10g\n', revPer);
fprintf('%.10g\n', savePer);
fprintf('%.10g\n', revPer / savePer);

% Flags.
fprintf('%.10g\n', flag(costW4000 > costWO4000));
fprintf('%.10g\n', ...
    flag(abs(poa4500 - 4 / 3) < 1e-9));
fprintf('%.10g\n', ...
    flag(soF3c10 == 0 && ueF3c10 > 0));
fprintf('%.10g\n', flag( ...
    abs(ft(1) - g(1)) < 1e-6 ...
    && abs(ft(3) - g(3)) < 1e-6));
fprintf('%.10g\n', flag(lamt > lam));
fprintf('%.10g\n', flag(aonPaths(1) == 1 ...
    && aonPaths(2) == 2 && aonPaths(3) == 1 ...
    && aonPaths(4) == 2));
fprintf('%.10g\n', flag(msaGap5000 > fwGap20));
fprintf('%.10g\n', flag(pigouPoa8 > 3));

function [f, lam] = kktSolve(M, D, b, scale)
    % Exact KKT point of min over the simplex
    % of (scale/2) f' M f + b' f, by support
    % enumeration: scale 1 is Wardrop UE
    % (Beckmann), scale 2 is system optimum.
    A = scale * M;
    f = zeros(3, 1);
    lam = 0;
    for mask = 1:7
        S = zeros(1, 3);
        kk = 0;
        for i = 1:3
            bit = mod(floor(mask / 2^(i - 1)), 2);
            if bit == 1
                kk = kk + 1;
                S(kk) = i;
            end
        end
        K = zeros(kk + 1, kk + 1);
        rhs = zeros(kk + 1, 1);
        for r = 1:kk
            for cc = 1:kk
                K(r, cc) = A(S(r), S(cc));
            end
            K(r, kk + 1) = -1;
            K(kk + 1, r) = 1;
            rhs(r) = -b(S(r));
        end
        rhs(kk + 1) = D;
        sol = K \ rhs;
        cand = zeros(3, 1);
        ok = 1;
        for r = 1:kk
            cand(S(r)) = sol(r);
            if sol(r) < -1e-9
                ok = 0;
            end
        end
        costs = A * cand + b;
        for i = 1:3
            if costs(i) < sol(kk + 1) - 1e-7
                ok = 0;
            end
        end
        if ok == 1
            f = cand;
            lam = sol(kk + 1);
            return;
        end
    end
end

function t = bprTime(x, road)
    if road == 1
        t = 12 * (1 + 0.15 * (x / 2500)^4);
    else
        t = 14 * (1 + 0.15 * (x / 3000)^4);
    end
end

function m = bprMarginal(x, road)
    if road == 1
        m = 12 * (1 + 0.75 * (x / 2500)^4);
    else
        m = 14 * (1 + 0.75 * (x / 3000)^4);
    end
end

function tau = bprToll(x, road)
    if road == 1
        tau = 12 * 0.6 * (x / 2500)^4;
    else
        tau = 14 * 0.6 * (x / 3000)^4;
    end
end

function x1 = bprSplit(D, marginal)
    % Bisection on road-1 flow; mode 0 equal
    % times (UE), mode 1 equal marginal times
    % (SO).  Corners checked first.
    if marginal == 0
        if bprTime(D, 1) <= bprTime(0, 2)
            x1 = D;
            return;
        end
        if bprTime(0, 1) >= bprTime(D, 2)
            x1 = 0;
            return;
        end
    else
        if bprMarginal(D, 1) <= bprMarginal(0, 2)
            x1 = D;
            return;
        end
        if bprMarginal(0, 1) >= bprMarginal(D, 2)
            x1 = 0;
            return;
        end
    end
    lo = 0;
    hi = D;
    for it = 1:80
        mid = (lo + hi) / 2;
        if marginal == 0
            diff = bprTime(mid, 1) ...
                - bprTime(D - mid, 2);
        else
            diff = bprMarginal(mid, 1) ...
                - bprMarginal(D - mid, 2);
        end
        if diff > 0
            hi = mid;
        else
            lo = mid;
        end
    end
    x1 = (lo + hi) / 2;
end

function D = elasticDemand(M, k, withLink)
    % Fixed point of D = 8000 - k c(D) by
    % bisection; c(D) is UE cost with or
    % without the cross link.
    if k == 0
        D = 8000;
        return;
    end
    b = [45; 45; 0];
    lo = 0;
    hi = 8000;
    for it = 1:60
        mid = (lo + hi) / 2;
        if withLink == 1
            [fm, cm] = kktSolve(M, mid, b, 1);
        else
            cm = 45 + mid / 200;
        end
        if mid + k * cm > 8000
            hi = mid;
        else
            lo = mid;
        end
    end
    D = (lo + hi) / 2;
end

function f = flag(cond)
    if cond
        f = 1;
    else
        f = 0;
    end
end
