# گام ۳۱۴، لاین ۲ — فازینگ خانوادهٔ بهینه‌سازی، گذر دوم

شاهد: `fuzz314_scratch.py`، سه بذر 314314 و 2718 و 42،
در برابر SciPy ‏(`linprog` و `nnls` و `lsq_linear`) و
شمارش دقیق (`intlinprog`) و مرجع‌های تحلیلی (درجهٔ دوم با
بهینه و گرادیان و هسین و ضریب‌های KKT شناخته‌شده)،
سازگارشده با قرارداد مستند MathWorks. گام ۲۷۰ مقدار
حل‌گرها را پهن سنجیده بود؛ این گذر فهرست کامل خروجی‌ها و
ایستایی ضریب‌ها و پیش‌فرض‌های الگوریتم و گزینه و تابع هدف
گرادیان‌دار و صورت ساختار مسئله و exitflagها را می‌سنجد:
`fminunc` خروجی `[x,fval,exitflag,output,grad,hessian]` و
`output.stepsize` دارد؛ `fmincon` خروجی
`[x,fval,exitflag,output,lambda,grad,hessian]` با lambdaی
`lower` و `upper` و `ineqlin` و `eqlin` و `ineqnonlin` و
`eqnonlin` و چهار الگوریتم `interior-point` و `sqp` و
`active-set` و `trust-region-reflective`؛ `fminimax`
خروجی `[x,fval,maxfval,exitflag,output,lambda]`؛
`intlinprog` خروجی `output` با `relativegap` و
`absolutegap` و `numfeaspoints` و `numnodes` و
`constrviolation` و `message`؛ `coneprog` ضریب
`lambda.soc`؛ `fseminf` خروجی
`[x,fval,exitflag,output,lambda]` با
`[c,ceq,K1,...,Kntheta,s] = seminfcon(x,s)` و s ماتریس
ntheta×2 فاصله‌های نمونه‌برداری (نخست NaN) و با کران
ناسازگار x برابر x0 و fval تهی؛ `checkGradients` خروجی
`[valid,err]` با `err.Objective` و برای قید
`err.Inequality` و `err.Equality` و گزینه‌های
`IsConstraint` و `Tolerance` و `Display` و صورت سلولی
`{x0,xdata}` برای `lsqcurvefit`؛ `resetoptions` با نام یا
سلول نام‌ها؛ `optimoptions` با پیش‌فرض‌های مستند هر
حل‌گر و صورت‌های `optimoptions(@solver)` و
`optimoptions(solver,oldoptions)` و برای `lsqlin` و
`fgoalattain` و `coneprog` و `fseminf`؛ و صورت ساختار
مسئلهٔ `solver(problem)` برای همهٔ حل‌گرها و
`createOptimProblem` برای `fminimax` و `fgoalattain`.
شمارش عنصر‌به‌عنصر است؛ شکل نادرست یا خطا به‌جای مقدار،
همهٔ عناصر مرجع را ناهمخوان می‌شمارد، نتیجهٔ رشته‌ای یا
ویژگی یک عنصر و ورودی نامعتبر یک عنصر شمرده می‌شود و نشت
خام پایتون نیز شکست است.

تلرانس‌ها: مقدار حل‌گرها نسبی 1e-6؛ ضریب‌ها 1e-5؛ هسین و
ژاکوبین 1e-4؛ `fminbnd` با TolX پیش‌فرض مستند 1e-4؛
`fsolve` با FunctionTolerance پیش‌فرض 1e-6. exitflag مثبت
`lsqnonlin` و `lsqcurvefit` فقط ویژگی سنجیده شد (۱ و ۲ هر
دو همگرایی مستندند و گزینش میانشان قرارداد نیست).

موجودی نام‌ها: هر چهارده نام فهرست گام (`fminsearch` تا
`optimset`) موجود بودند؛ نام‌های مستند گمشدهٔ خانواده سه
تا بودند و در `ext_fuzz314.py` ساخته شدند (شمار builtin
از 2875 به 2878؛ همگام‌سازی DOCS با هماهنگ‌کننده است):
`fseminf` با نمونه‌برداری تطبیقی (حل SLSQP مسئلهٔ
نمونه‌برداری‌شده و نصف‌کردن فاصلهٔ نمونه‌برداری تا
شدنی‌شدن) و lambdaی KKT با NNLS، و `checkGradients` با
تفاضل پیشرو و مرکزی و صورت قید و سلولی، و `resetoptions`
با پیش‌فرض‌های مستند (حل‌گر از فیلد Algorithm خوانده
می‌شود، چون گزینه در تراز ساختار ساده است). لایهٔ
problem-based ‏(`optimproblem` و `optimvar` و
`optimconstr` و `optimvalues` و `prob2struct` و
`infeasibility` و `showbounds` و `writeMPS` و
`fcn2optimexpr`) و `optimtool` (رابط گرافیکی) ساخته نشدند
و در شمارش نیامدند؛ ماندهٔ ثبت‌شدهٔ گام ۲۷۰‌اند.

| | پیش از `ext_fuzz314` | پس از آن |
|---|---|---|
| جمع | 196 / 790 | 139 / 790 |

دلتای ناهمخوانی دقیقاً 57 عنصر نام‌های تازه است
(`checkGradients` ‏30 و `fseminf` ‏15 و `resetoptions`
‏12)، که پس از ساخت در فازر بی‌ناهمخوانی شدند.

بخش‌های بی‌ناهمخوانی پس از اصلاح (شمار عنصر):
`fminunc` و گرادیان‌دار و MaxIterations و output (24 و 15
و 3 و 3)، `fmincon` قید خطی فعال و هسین و چهار الگوریتم و
کران بالا و پایین و nonlcon و گرادیان‌دار (27 و 27 و 60 و
27 و 27 و 15 و 15)، `fminsearch` و حدها (15 و 3)،
`fminbnd` و سر بازه (9 و 6)، `linprog` و KKT و exitflag و
صورت مسئله (6 و 3 و 6 و 6)، `quadprog` KKT و exitflag و
x0 با گزینه و صورت مسئله (3 و 6 و 12 و 12)، `intlinprog`
و exitflag (6 و 6)، `lsqnonneg` با lambda (24)، `lsqlin`
و KKT و صورت مسئله (15 و 3 و 12)، `lsqnonlin` و ژاکوبین و
lambda کران فعال و گرادیان‌دار (12 و 18 و 3 و 9 و 3)،
`lsqcurvefit` و exitflag و شکل باقیمانده (9 و 3 و 3)،
`fsolve` و ژاکوبین و سه الگوریتم و گرادیان‌دار (9 و 12 و
27 و 9)، `fzero` بازه و حدس (9 و 6)، `fminimax` (9)،
`fgoalattain` (9)، مقدار `coneprog` (12 از 15)،
`fseminf` و کران (9 و 6)، `checkGradients` هر شش صورت
(30)، `resetoptions` و سلولی (6 و 6)، `optimget` (2)،
پیش‌فرض `optimset` (2)، و ورودی‌های نامعتبر (22 از 24) —
الگوریتم ناشناختهٔ `fminunc`، ابعاد ناهمخوان A و f و C و
d، intcon بیرون بازه و غیرصحیح، بازهٔ وارونهٔ `fminbnd`،
بازهٔ بی‌تغییر علامت `fzero`، حل‌گر و گزینهٔ ناشناختهٔ
`optimoptions` و `optimset`، گرادیان ناهم‌اندازه و
Tolerance منفی و گزینهٔ ناشناختهٔ `checkGradients`،
گزینهٔ ناشناختهٔ `resetoptions`، ntheta صفر و غیرصحیح
`fseminf`، وزن ناهم‌اندازهٔ `fgoalattain`، lb بزرگ‌تر از
ub در `fminimax`، ابعاد ناهمخوان `secondordercone` و
حل‌گر ناشناختهٔ `createOptimProblem` — همه خطای EvalError
می‌دهند، بی نشت خام.

## نقص‌های باقی‌مانده (هسته؛ ext حق بازتعریف ندارد)

هر هفت در `test_fuzz314.py` با expectedFailure پین شده‌اند.

- **D2 — هسین `fminunc` وارون هسین است و `output.stepsize`
  نیست** (27+3). قرارداد مستند خروجی ششم را هسین در جواب
  می‌داند؛ تراز تقریب وارون هسین BFGS را می‌دهد، هرچند
  هسین `fmincon` درست است. بازتولید کمینه:
  `[x,f,ef,o,g,h]=fminunc(@(x)(x(1)-1)^2+4*(x(2)-2)^2,[0;0])`
  باید h برابر `diag([2 8])` بدهد؛ `diag([0.5 0.125])`
  می‌دهد، و `o.stepsize` خطای «فیلد نیست» می‌دهد. وصلهٔ
  هماهنگ‌کننده: وارون تقریب BFGS برگردد و stepsize افزوده
  شود.
- **D3 — lambda در `fminimax`** (9/9). قرارداد مستند شش
  خروجی `[x,fval,maxfval,exitflag,output,lambda]` است؛
  تراز پنج خروجی دارد و ششمی را رد می‌کند. بازتولید
  کمینه: `[x,f,mx,ef,o,l]=fminimax(@(x)[(x-1)^2;(x+1)^2],0)`
  خطای «5 خروجی دارد، 6 خواسته شد» می‌دهد. وصله: lambda
  با فیلدهای lower و upper و ineqlin و eqlin و ineqnonlin
  و eqnonlin افزوده شود.
- **D4 — فیلدهای output در `intlinprog`** (9+3). قرارداد
  مستند `relativegap` و `absolutegap` و `numfeaspoints` و
  `numnodes` و `constrviolation` و `message` است؛ تراز
  `algorithm` و `message` و `nodes` و `gap` می‌دهد.
  بازتولید کمینه:
  `[x,f,ef,o]=intlinprog([-3;-5],[1 2],[1 0;0 2;3 2],[4;12;18])`
  و خواندن `o.relativegap` خطا می‌دهد. وصله: فیلدهای
  مستند با همان نام و معنا برگردند.
- **D5 — `lambda.soc` در `coneprog` صفر است** (3/15).
  ایستایی KKT برای کمینهٔ x1 با قید norm(x)<=1 در
  x=[-1;0] ضریب soc برابر 1 می‌خواهد؛ تراز 0 می‌دهد،
  هرچند x و fval و exitflag درست‌اند. بازتولید کمینه:
  `[x,f,ef,o,l]=coneprog([1;0],secondordercone(eye(2),[0;0],[0;0],-1))`
  و `l.soc` صفر است. وصله: ضریب دوگان مخروط از ایستایی
  حل شود.
- **D6 — صورت ساختار مسئله** (15+12+6+9+18). قرارداد
  مستند `solver(problem)` برای همهٔ حل‌گرها و
  `createOptimProblem` برای `fminimax` و `fgoalattain`
  است؛ تراز صورت مسئله را فقط برای `linprog` و `quadprog`
  و `fsolve` و `lsqlin` می‌پذیرد و `fmincon(p)` و
  `fminunc(p)` و `lsqnonlin(p)` و `intlinprog(p)` را با
  خطای شمار ورودی رد می‌کند و `createOptimProblem` دو
  حل‌گر را ناشناخته می‌داند. بازتولید کمینه:
  `p=createOptimProblem('fminunc','objective',@(x)(x-2)^2,'x0',0); [x,f,ef]=fminunc(p)`
  خطا می‌دهد. وصله: گشودن ساختار مسئله در هر حل‌گر و
  افزودن دو حل‌گر به `createOptimProblem`.
- **D7 — پیش‌فرض‌ها و صورت‌های `optimoptions`** (2+9+2+1+1+1+4+3).
  قرارداد مستند: الگوریتم پیش‌فرض `fmincon` برابر
  `interior-point` و `fsolve` برابر `trust-region-dogleg`
  است (تراز `sqp` و `Levenberg-Marquardt` می‌دهد)؛ Display
  پیش‌فرض `fmincon` و `fminunc` برابر `final` است (تراز
  `off`)؛ `MaxFunctionEvaluations` پیش‌فرض `fmincon`
  برابر 3000 و `MaxIterations` پیش‌فرض `fminunc` برابر
  400 است (تراز تهی می‌دهد)؛ فیلدهای
  `ConstraintTolerance` و `OptimalityTolerance` و
  `FiniteDifferenceType` و `TolCon` در `optimset` نیستند و
  گزینهٔ `FiniteDifferenceType` رد می‌شود؛ صورت‌های
  `optimoptions(@fmincon)` و
  `optimoptions('fminunc',oldoptions)` رد می‌شوند؛ و
  `optimoptions` برای `lsqlin` و `fgoalattain` و
  `coneprog` و `fseminf` حل‌گر ناشناخته می‌گوید. بازتولید
  کمینه: `o=optimoptions('fmincon'); o.Algorithm` باید
  `'interior-point'` بدهد؛ `'sqp'` می‌دهد. وصله: جدول
  پیش‌فرض هر حل‌گر با قرارداد مستند یکی شود و صورت‌ها و
  حل‌گرهای جامانده گشوده شوند.
- **D8 — ورودی نامعتبر پذیرفته‌شده** (2/24). مقدار
  الگوریتم ناشناخته در `fmincon` بی‌صدا پذیرفته می‌شود و
  `optimget` با نام گزینهٔ ناشناخته به‌جای خطا `[]`
  می‌دهد. بازتولید کمینه:
  `fmincon(@(x)x^2,0,[],[],[],[],[],[],[],optimoptions('fmincon','Algorithm','bogus'))`
  بی‌خطا برمی‌گردد و `optimget(optimset(),'NoSuchOption')`
  تهی می‌دهد. وصله: مقدار Algorithm در optimoptions یا
  حل‌گر وارسی شود و نام ناشناختهٔ optimget خطا دهد.

## شمرده نشد (قرارداد نامطمئن)

لایهٔ problem-based و `optimtool` (بالا)؛ متن دقیق
`output.message` و نمایش `iter` و `final`؛ فیلدهای output
فراتر از سنجیده‌شده (مانند `cgiterations` و `lssteplength`
و `bestfeasible`)؛ پیش‌فرض‌های فرمولی
`MaxFunctionEvaluations` به‌صورت رشتهٔ
`100*numberOfVariables`؛ رفتار `fmincon` و `lsqlin` با
lb بزرگ‌تر از ub (خطا یا exitflag منفی)؛ الگوریتم
`levenberg-marquardt` با کران در `lsqnonlin`؛ حفظ کلاس
single و ورودی sparse؛ و حل‌گرهای سراسری (`ga` و
`particleswarm` و مانندشان) که بیرون فهرست این گام‌اند.
