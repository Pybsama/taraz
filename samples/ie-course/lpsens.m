% LP sensitivity analysis (production planning): what is
% one more unit of each resource worth, how far can each
% right-hand side and each profit coefficient move before
% the answer changes character, and do the shadow-price
% predictions survive an actual re-solve?
%
% A plant makes four products. Product j earns profit
% c(j) per unit and consumes A(i,j) of resource i
% (1 labour hours, 2 machine hours, 3 raw material,
% 4 warehouse space); resource i has b(i) available:
%     maximise  c' x   s.t.  A x <= b,  x >= 0.
% The instance is chosen so the sensitivity story is
% complete in one picture: three resources bind and one
% (warehouse) has slack, three products are made and one
% (product 4) is not, so there is a zero shadow price
% and a nonzero reduced cost to read. The optimum is
% nondegenerate (every basic variable positive, every
% nonbasic reduced cost nonzero), so shadow prices and
% allowable ranges are unique.
%
% Method: linprog solves the LP; lpsens returns shadow
% prices shadow(i) = d(optimal profit)/d b(i), the
% absolute b-ranges over which that shadow price stays
% valid, reduced costs (for this maximisation, the
% profit shortfall of forcing one unit of a nonbasic
% product in: reducedCosts(j) <= 0, zero for products
% made), and the absolute c-ranges over which the
% current optimal solution stays optimal. Allowable
% decrease/increase are b(i) minus the range low end
% and the high end minus b(i) (likewise for c), so an
% infinite end prints Inf. Strong duality is checked
% in the output: sum_i b(i)*shadow(i) must equal the
% optimal profit, and complementary slackness
% shadow(i)*slack(i) = 0 must hold resource by
% resource.
%
% Decisions and what-ifs, each re-solved with linprog
% rather than trusted from the sensitivity report:
% (1) Extra resource can be bought at market prices
%     p = [5; 5; 12; 1]: buy while p(i) < shadow(i),
%     net gain shadow(i) - p(i) per unit. (For the
%     slack warehouse the shadow price is 0, so any
%     positive price is refused.)
% (2) Labour +10, inside its allowable increase: the
%     shadow-price prediction fval + 10*shadow(1)
%     must match the re-solved optimum exactly.
% (3) Raw material +100, beyond its allowable
%     increase: the same linear prediction must now
%     overshoot, because another constraint takes over
%     as the bottleneck partway.
% (4) Product 4's profit raised from 25 to 26, past
%     the top of its c-range (25.2941...): product 4
%     must enter the mix. The new mix is also priced
%     at the old coefficients to show it was correctly
%     excluded before.
% (5) The 100% rule: labour +6, machine -10 and raw
%     material +20 at once. Each change as a fraction
%     of its allowable increase/decrease sums to less
%     than 1, so the current basis (and hence the
%     shadow prices) is guaranteed to survive the
%     simultaneous change; the re-solve checks the
%     predicted profit fval + sum_i delta(i)*shadow(i).
%
% Printed values, in order: n, m; c; A row by row; b.
% Optimal x; optimal profit; slack b - A*x; resource
% utilisation in percent. Shadow prices; sum b.*shadow;
% that sum minus optimal profit; shadow(i)*slack(i)
% per resource. Per resource: b-range low, high,
% allowable decrease, allowable increase. Per product:
% reduced cost, c-range low, high, allowable decrease,
% allowable increase. Per resource: market price,
% shadow minus price, buy flag (1 if positive). What-if
% (2): delta, predicted profit, re-solved x, re-solved
% profit, actual gain, predicted gain, prediction
% error (actual minus predicted profit). What-if (3):
% same seven items. What-if (4): new c(4), c-range high
% end for product 4, re-solved x, profit at new c,
% profit of the new mix at old c, gain over old optimum
% at new c. What-if (5): the four deltas, the three
% fractions of allowable change (labour, machine, raw
% material), their sum, predicted profit, re-solved x,
% re-solved profit, prediction error.
n = 4;
m = 4;
c = [50; 40; 35; 25];
A = [2 1 3 1; 1 3 1 2; 3 2 1 1; 1 1 2 3];
b = [120; 100; 110; 90];

fprintf('%.10g\n', n);
fprintf('%.10g\n', m);
for j = 1:n
    fprintf('%.10g\n', c(j));
end
for i = 1:m
    for j = 1:n
        fprintf('%.10g\n', A(i, j));
    end
end
for i = 1:m
    fprintf('%.10g\n', b(i));
end

% Optimum and sensitivity report.
x = linprog(-c, A, b, [], [], zeros(n, 1), []);
fval = c' * x;
slack = b - A * x;
for j = 1:n
    fprintf('%.10g\n', x(j));
end
fprintf('%.10g\n', fval);
for i = 1:m
    fprintf('%.10g\n', slack(i));
end
for i = 1:m
    fprintf('%.10g\n', 100 * (A(i, :) * x) / b(i));
end

[shadow, bRanges, info] = lpsens(c, A, b, 'Sense', 'max');
for i = 1:m
    fprintf('%.10g\n', shadow(i));
end
fprintf('%.10g\n', b' * shadow);
fprintf('%.10g\n', b' * shadow - fval);
for i = 1:m
    fprintf('%.10g\n', shadow(i) * slack(i));
end
for i = 1:m
    fprintf('%.10g\n', bRanges(i, 1));
    fprintf('%.10g\n', bRanges(i, 2));
    fprintf('%.10g\n', b(i) - bRanges(i, 1));
    fprintf('%.10g\n', bRanges(i, 2) - b(i));
end
for j = 1:n
    fprintf('%.10g\n', info.reducedCosts(j));
    fprintf('%.10g\n', info.cRanges(j, 1));
    fprintf('%.10g\n', info.cRanges(j, 2));
    fprintf('%.10g\n', c(j) - info.cRanges(j, 1));
    fprintf('%.10g\n', info.cRanges(j, 2) - c(j));
end

% (1) Buy extra resource while the market price is
% below the shadow price.
p = [5; 5; 12; 1];
for i = 1:m
    fprintf('%.10g\n', p(i));
    fprintf('%.10g\n', shadow(i) - p(i));
    fprintf('%.10g\n', double(shadow(i) > p(i)));
end

% (2) Labour +10: inside the allowable increase, so
% the shadow price predicts the new optimum exactly.
delta2 = 10;
b2 = b;
b2(1) = b2(1) + delta2;
x2 = linprog(-c, A, b2, [], [], zeros(n, 1), []);
f2 = c' * x2;
pred2 = fval + delta2 * shadow(1);
fprintf('%.10g\n', delta2);
fprintf('%.10g\n', pred2);
for j = 1:n
    fprintf('%.10g\n', x2(j));
end
fprintf('%.10g\n', f2);
fprintf('%.10g\n', f2 - fval);
fprintf('%.10g\n', delta2 * shadow(1));
fprintf('%.10g\n', f2 - pred2);

% (3) Raw material +100: beyond the allowable
% increase, so the linear prediction overshoots.
delta3 = 100;
b3 = b;
b3(3) = b3(3) + delta3;
x3 = linprog(-c, A, b3, [], [], zeros(n, 1), []);
f3 = c' * x3;
pred3 = fval + delta3 * shadow(3);
fprintf('%.10g\n', delta3);
fprintf('%.10g\n', pred3);
for j = 1:n
    fprintf('%.10g\n', x3(j));
end
fprintf('%.10g\n', f3);
fprintf('%.10g\n', f3 - fval);
fprintf('%.10g\n', delta3 * shadow(3));
fprintf('%.10g\n', f3 - pred3);

% (4) Product 4 profit 25 -> 26, past its c-range top:
% it must enter the mix.
c4new = 26;
c_new = c;
c_new(4) = c4new;
x4 = linprog(-c_new, A, b, [], [], zeros(n, 1), []);
fprintf('%.10g\n', c4new);
fprintf('%.10g\n', info.cRanges(4, 2));
for j = 1:n
    fprintf('%.10g\n', x4(j));
end
fprintf('%.10g\n', c_new' * x4);
fprintf('%.10g\n', c' * x4);
fprintf('%.10g\n', c_new' * x4 - fval);

% (5) 100% rule: three simultaneous RHS changes whose
% fractions of the allowable changes sum below 1.
delta5 = [6; -10; 20; 0];
frac5 = [delta5(1) / (bRanges(1, 2) - b(1)); ...
         -delta5(2) / (b(2) - bRanges(2, 1)); ...
         delta5(3) / (bRanges(3, 2) - b(3))];
b5 = b + delta5;
x5 = linprog(-c, A, b5, [], [], zeros(n, 1), []);
f5 = c' * x5;
pred5 = fval + delta5' * shadow;
for i = 1:m
    fprintf('%.10g\n', delta5(i));
end
for i = 1:3
    fprintf('%.10g\n', frac5(i));
end
fprintf('%.10g\n', sum(frac5));
fprintf('%.10g\n', pred5);
for j = 1:n
    fprintf('%.10g\n', x5(j));
end
fprintf('%.10g\n', f5);
fprintf('%.10g\n', f5 - pred5);
