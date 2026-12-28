# گام ۶۰۶ — ماندهٔ مستند Model Predictive Control Toolbox (لاین ۲)

## شاهد

- فرض آغازین لاین نادرست بود و اصلاح شد: هستهٔ MPC پیش‌تر در
  گام ۴۸۶ (`fuzz486-fa.md`) و سازنده و تخمین‌گر در گام ۴۸۹
  ساخته شده بود؛ پس این گام «ماندهٔ مستند» است، نه هستهٔ تازه.
  نام‌های موجود (`mpc` و `mpcmove` و `mpcstate` و
  `setmpcsignals` و `mpcverbosity` و `getEstimator` و
  `setEstimator` و `setoutdist` و `setindist` و `mpcprops` و
  `mpcsimopt` و `sim`) دست نخورده‌اند.
- در آغاز لاین شمار builtinها ۴٬۸۰۷ بود و هر ۲۴ نام زیر غایب
  بودند (`exist` صفر).
- فازینگ سه‌بذری (بذرهای 606606 و 2718 و 42) در برابر مرجع‌های
  مستقل جداگانه‌نوشته در نگهبان — شمارش فراگیر مجموعهٔ فعال
  برای QP، ماتریس‌های پیش‌بینی متراکم از شبیه‌سازی پایه برای
  حرکت خطی، شبیه‌سازی مستقیم و SciPy برای حرکت غیرخطی و
  گسسته‌سازی دقیق برای مدل پیوسته — انجام شد:
  **۲۶۰ case و ۱٬۲۸۰ element؛ ناهمخوانی ۱٬۲۸۰ ← ۰**.
- نگهبان `test_fuzz606.py`: ۱۰ تست = ۳ گذر + ۷ شکست موردانتظار
  (قیدهای D1 تا D7)؛ ۱۴ ورودی نامعتبر با خطای صریح رد می‌شوند.
- مثال رسمی MathWorks در نگهبان قید شده است: QP
  ‏`mpcActiveSetSolver` با H=[1 -1;-1 2] و f=[-2;-6] جواب
  [2/3;4/3] و قیود فعال ۳ و ۴ می‌دهد؛ پیش‌فرض گزینه‌ها
  (۲۰۰ و ۵۰ و تلرانس‌های 1e-6 و 1e-8) و `cloffset` صفر با
  مدل اغتشاش انتگرال‌گیر و پیش‌فرض‌های `nlmpc` (افق ۱۰ و ۲)
  نیز قیدند.

## نام‌های افزوده (۲۴)

`mpcActiveSetSolver, mpcInteriorPointSolver,
mpcActiveSetOptions, mpcInteriorPointOptions, mpcqpsolver,
mpcqpsolverOptions, setCustomSolver, mpcmoveAdaptive,
mpcmoveMultiple, mpcmoveExplicit, generateExplicitRange,
generateExplicitOptions, generateExplicitMPC,
getCodeGenerationData, mpcmoveCodeGeneration,
nlmpcmoveCodeGeneration, nlmpc, nlmpcMultistage, nlmpcmove,
nlmpcmoveopt, validateFcns, getSimulationData, cloffset,
review`

قراردادها، از صفحه‌های رسمی MathWorks:

- QP: کمینه‌سازی ‎½x'Hx+f'x با `Ax<=b` و `Aeq x=beq` و H
  مثبت‌معین؛ `iA` قیود فعال و `lambda.ineqlin/eqlin`
  ضرایب لاگرانژ؛ با `UseHessianAsInput=false` ورودی نخست
  `Linv` (وارون چولسکی پایینی) است. صورت کهنهٔ `mpcqpsolver`
  همان را با `Ax>=b` و `Linv` می‌گیرد. ناشدنی `exitflag`
  منفی می‌دهد. پیش‌فرض‌ها: مجموعهٔ فعال
  `MaxIterations=200` و `ConstraintTolerance=1e-6`؛ نقطهٔ
  درونی ۵۰ و تلرانس‌های بهینه‌گی 1e-6 و مکملیت و گام 1e-8؛
  کهنه `MaxIter=200` و `FeasibilityTol=1e-6`.
- `setCustomSolver(obj,'quadprog')` حل‌گر سفارشی را برای
  شبیه‌سازی و تولید کد می‌نشاند.
- `mpcmoveAdaptive(obj,xc,plant,nominal,ym,r,...)` مدل گیاه و
  نقطهٔ نامی به‌روز را در هر بازه به کار می‌برد؛
  `mpcmoveMultiple(array,index,xc,ym,r,...)` کنترلر زمان‌بندی‌شدهٔ
  index را؛ هر دو به هستهٔ `mpcmove` موجود واگذار می‌شوند و
  در فازینگ با مرجع متراکم مستقل سنجیده شدند.
- MPC صریح: `generateExplicitRange` ساختار کران
  `State/Reference/ManipulatedVariable/MeasuredDisturbance`
  (حالت کنترلر = گیاه + اغتشاش خروجی)،
  `generateExplicitOptions` گزینه‌ها و
  `generateExplicitMPC` شیء با `MPC` و `Range` و
  `OptimizationOptions` و `PiecewiseAffineSolution` و
  `IsSimplified` می‌سازد؛ `mpcmoveExplicit` قانون بهینه را
  دقیق ارزیابی می‌کند (D1).
- تولید کد: `getCodeGenerationData` برای خطی سه ساختار
  `configData/stateData/onlineData` (حالت با
  `Plant/Disturbance/Noise/LastMove/Covariance` و آنلاین با
  `signals.ym/ref/md` و `limits.umin/umax/dumin/dumax/
  ymin/ymax`) و برای غیرخطی `coreData/onlineData` با
  `ref/md/X0/MV0/Slack0` می‌دهد؛ `mpcmoveCodeGeneration` و
  `nlmpcmoveCodeGeneration` حرکت را از همان ساختارها حساب
  می‌کنند و در فازینگ با مرجع مستقل نشستند.
- `nlmpc(nx,ny,nu)` یا `nlmpc(nx,ny,'MV',i,'MD',j)`: افق
  پیش‌بینی ۱۰ و کنترل ۲، وزن OV یک و MV صفر و نرخ MV برابر
  ۰٫۱، قیود MV/OV/States با Min/Max/RateMin/RateMax.
  `nlmpcmove` هزینهٔ استاندارد وزن‌های مربع‌شده را با
  بلوک‌بندی افق کنترل، مدل گسسته مستقیم و پیوسته با RK4،
  پیش‌نمایش مرجع و MD و `info` شامل
  `Xopt/MVopt/Yopt/Topt/Cost/ExitFlag/Iterations` حل
  می‌کند؛ `nlmpcmoveopt` گزینه‌ها و `validateFcns` ابعاد و
  متناهی‌بودن `StateFcn/OutputFcn` را وارسی می‌کند.
- `nlmpcMultistage(p,nx,nu)` و `getSimulationData` (ساختار
  `InitialGuess`) ساخته شد؛ اجرای مرحله‌ای D4 است.
- `cloffset`: بهرهٔ DC حلقه‌بسته از اغتشاش خروجی به خروجی
  اندازه‌گیری‌شده؛ با مدل اغتشاش انتگرال‌گیر پیش‌فرض صفر است
  (مثال‌های رسمی) و برای خروجی دست‌نیافتنی حساسیت هدف
  ماندگار داده می‌شود (D6). `review` پایداری گیاه و کران‌ها
  را وارسی می‌کند.

## نام‌های ردشده (۱۲)

نام بی‌سند یا بی‌سازنده ساخته نشد و غیبتشان با `exist` قید شد:
`setmpc, getmpc, mpcblock, createExplicitMPC, mpcCustomSolver,
setnominal, simoptions, explicitMPC, nlmpcOptions,
mpcMoveAdaptive, mpcMoveExplicit, validateFunction`
(`mpcCustomSolver` قالب فایل است نه تابع؛ `explicitMPC` شیء
است و فقط با `generateExplicitMPC` ساخته می‌شود؛
`simoptions` از Simulink است نه این جعبه‌ابزار.)

## کاتالوگ نقص‌های باقی‌مانده

- **D1** — ناحیه‌های چندوجهی MPC صریح شمرده نمی‌شوند؛
  `PiecewiseAffineSolution` یک ناحیهٔ جای‌نگهدار دارد و
  `mpcmoveExplicit` قانون QP را آنلاین و دقیق ارزیابی
  می‌کند و شمارهٔ ناحیه همیشه ۱ است.
- **D2** — آرایهٔ گیاه LTV در `mpcmoveAdaptive` خطای صریح
  می‌دهد؛ فقط گیاه یگانهٔ به‌روز هست.
- **D3** — در `nlmpc` هزینه و قید سفارشی
  (`CustomCostFcn/CustomConstraintFcn`) و ژاکوبین تحلیلی و
  تلرانس‌های حل‌گر اجرا نمی‌شوند؛ انتگرال پیوسته RK4 با گام
  ثابت است و `OutputFcn` خالی یعنی نخستین ny حالت.
- **D4** — توابع هزینه و قید مرحله‌ای `nlmpcMultistage`
  اجرا نمی‌شوند؛ `nlmpcmove` روی آن خطای صریح می‌دهد و فقط
  سازنده و `getSimulationData` هست.
- **D5** — چیدمان فیلدهای دادهٔ تولید کد عین MathWorks
  نیست؛ `configData/coreData` خود کنترلر را حمل می‌کند و
  فیلدهای آنلاین مدل و وزن و افق جزئی‌اند؛ `buildMEX` و
  تولید کد C نیست.
- **D6** — `cloffset` برای مدل اغتشاش غیرانتگرال‌گیر و
  خروجی اندازه‌گیری‌نشده حساسیت هدف ماندگار است، نه حلقهٔ
  بستهٔ کامل با تخمین‌گر.
- **D7** — معنای دقیق `exitflag` و `feasible` و
  `lambda` در حل‌گرهای QP و رفتار زیربهینهٔ
  `MaxIterations` تقریبی است؛ هر دو حل‌گر به یک هستهٔ QP
  می‌رسند و الگوریتم KWIK و نقطهٔ درونی اولیه–دوگان
  بازسازی نشده‌اند.
- **D8** — مانده‌های بی‌قید: شیءها ساختارند نه handle و
  `class` آن‌ها رفتار متلبی ندارد؛ دقت `single` فقط پذیرفته
  می‌شود و محاسبه double است؛ `convertToMPC` و
  `createParameterBus` و `generatePlotParameters` و
  `plotSection` و `getconstraint/setconstraint/setterminal`
  نیستند؛ پیش‌فرض `Ts` در `nlmpc` و فیلدهای
  `generateExplicitOptions` و قالب پیام `review` و
  `validateFcns` با صفحهٔ رسمی به‌طور کامل وارسی نشده‌اند.
