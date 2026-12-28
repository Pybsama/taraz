# گام ۴۴۶ — فازینگ هستهٔ Curve Fitting Toolbox (Lane 2)

## شاهد و روش

این گذر بر خانواده‌ای است که در خانه هیچ نامی نداشت: هر ۲۲
نام زیر غایب بودند (`exist` صفر؛ شمار builtin در آغاز گام
۳۴۰۹ بود): `fit` و `fittype` و `fitoptions` و
`prepareCurveData` و `prepareSurfaceData` و `excludedata`
و `coeffvalues` و `coeffnames` و `formula` و `confint` و
`predint` و `differentiate` و `integrate` و `argnames` و
`category` و `numcoeffs` و `islinear` و `setoptions` و
`probnames` و `probvalues` و `indepnames` و
`dependnames`. شیءهای `cfit` و `sfit` و `fittype` و
`fitoptions` ساختار (struct) هستند؛ میدان‌های شیء برازش:
`type` و `category` و `formula` و `coeffnames` و
`coefficients` و `independent` و `dependent` و `problem`
و `probvalues` و `islinear` و `numcoeffs` و `normalize` و
`center` و `scale` و `xdata` و `ydata` و `weights` و
`residuals` و `jacobian` و `sse` و `rsquare` و `dfe` و
`adjrsquare` و `rmse` و `breaks` و `values` و
`smoothingparam` و `span` و `options`.

فازر دیفرانسیلی با سه بذر 446446 و 2718 و 42، شمارش ۶۰۶
کیس و ۱۷٬۹۱۰ عنصر، در برابر قرارداد مستند MathWorks
خوانده‌شده در همین گام (فهرست مدل‌های کتابخانه‌ای با
معادله‌هایشان: `poly1` تا `poly9`، سطح `polyij` با درجهٔ
کل `max(i,j)` و جمله‌های `p00` و `p10` و `p01` و مانند
آن، `exp1` و `exp2`، `power1` و `power2` با صورت
`a*x^b+c`، `log` و `log10` و `log2`، `gauss1` تا
`gauss8`، `sin1` تا `sin8`، `fourier1` تا `fourier8` با
ضریب بسامد `w`، `ratij` با مخرج تک‌جمله‌ای پیشرو،
`weibull` با `a*b*x^(b-1)*exp(-a*x^b)`، `logistic` و
`logistic4` و `gompertz`، درون‌یاب‌های `linearinterp` و
`nearestinterp` و `cubicinterp` و `pchipinterp`،
`cubicspline` و `smoothingspline`، و سطح `lowess` و
`loess`؛ امضای `fit(x,y,fitType)` و `fit([x,y],z,fitType)`
با خروجی‌های gof و output؛ پیش‌فرض‌های `fitoptions` از
جمله کران پایین صفر برای پهنای gauss و `MaxIter` برابر
400 و `TolFun` برابر 1e-6؛ `prepareCurveData` ستونی و
حذف NaN و Inf و x تهی به معنای شاخص؛ `excludedata` با
`box` و `domain` و `range` و `indices`؛
`differentiate` با دو خروجی و `integrate(f,x,x0)`) و
مرجع‌های مستقل scipy و numpy: `lstsq` برای مدل‌های خطی،
`lsq_linear` برای کران، `least_squares` با پولیش
Levenberg-Marquardt از نقطهٔ آغاز نزدیک حقیقت برای
مدل‌های غیرخطی، `CubicSpline` و `PchipInterpolator` و
درون‌یاب‌های ND برای درون‌یاب‌ها، فرمول بستهٔ بازهٔ t
برای `confint` و `predint`، حساب چندجمله‌ای برای مشتق و
انتگرال، و انتگرال دقیق تکه‌ای برای درون‌یاب خطی و
نزدیک‌ترین. داده‌ها از پارامتر حقیقی با نویز کوچک
ساخته شدند و برای مدل‌های دارای نام مستعار (gauss و sin
چندجمله‌ای) به جای ضریب خام، SSE و gof و مرکز `predint`
و مشتق و انتگرال سنجیده شد. یک عنصر یک اسکالر سنجیده
است (مقدار یا درایهٔ شکل) و خطا به‌جای مقدار همهٔ عناصر
را ناهمخوان می‌کند؛ ۹۰ ورودی نامعتبر (۳۰ در هر بذر) باید
`EvalError` بدهند و پیام «تعریف‌نشده» در شمارش خطای معتبر
نمی‌آید تا اجرای پیش از ساخت کاذب سبز نشود. تلرانس بخش
چندجمله‌ای و گزینه‌ها و دسترسی‌ها 1e-7 تا 1e-8 نسبی و
بخش‌های غیرخطی 2e-5 است، جز ضرایب `rat` با 1e-4: در
`rat32` هر دو حل‌گر در درهٔ تخت بدشرط به ضرایبی با
اختلاف تا 6e-5 می‌رسند و SSE و gof و `predint` و مشتق و
انتگرال در 2e-5 یکی‌اند.

سه اصلاح مرجع در همین گام ثبت می‌شود تا عدد پیشین صادق
بماند: انتگرال مرجع ذوزنقه‌ای نخست نقطهٔ پایانی بازه را
نداشت و تا 1e-4 خطا می‌ساخت و با افزودن نقطهٔ پایانی
دقیق شد؛ مرجع درون‌یاب خطی بیرون بازه مقدار را ثابت
می‌گرفت و به برون‌یابی خطی پین‌شده بدل شد؛ و انتگرال
مرجع نزدیک‌ترین با شبکهٔ ذوزنقه‌ای در ناپیوستگی‌ها خطا
داشت و به انتگرال دقیق تکه‌ای بدل شد. هر سه اصلاح شمار
عنصرها را عوض نکردند و اجرای «پیش» با همان ۱۷٬۹۱۰ عنصر
همه ناهمخوان بود.

نتیجهٔ نخست ۱۷٬۹۱۰ از ۱۷٬۹۱۰ عنصر ناهمخوان بود؛ پس از
ساخت هر ۲۲ نام در `ext_fuzz446.py` به صفر رسید. دلتای
این لاین ‎+22‎ نام و ۱۷٬۹۱۰ عنصر است؛ شمار کل builtin
هنگام اجرای پسین ۳۴۳۷ بود چون لاین‌های موازی هم‌زمان ۶
نام افزوده بودند. `mr.py` و `PHASES-fa.md` و
`BACKLOG-fa.md` و `DOCS-fa.md` و `aot.py` و فایل‌های
لاین‌های دیگر دست نخوردند؛ ثبت خودکار از glob ‏`ext_*.py`
است و کامیت با هماهنگ‌کننده است. نگهبان `test_fuzz446.py`
۱۷ تست دارد (۱۱ گذرنده و ۶ `expectedFailure`).

| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |
| --- | ---: | ---: | ---: | ---: |
| accessors | ۱۰۸ | ۳۵۱ | ۳۵۱ | ۰ |
| custom | ۴۵ | ۳۵۱ | ۳۵۱ | ۰ |
| exp_power_etc | ۶۶ | ۲٬۷۵۴ | ۲٬۷۵۴ | ۰ |
| fourier | ۱۸ | ۸۱۰ | ۸۱۰ | ۰ |
| gauss_sin | ۳۶ | ۱٬۳۶۲ | ۱٬۳۶۲ | ۰ |
| interp | ۵۴ | ۳٬۱۸۶ | ۳٬۱۸۶ | ۰ |
| invalid | ۹۰ | ۹۰ | ۹۰ | ۰ |
| options | ۵۴ | ۱٬۰۶۲ | ۱٬۰۶۲ | ۰ |
| poly | ۵۴ | ۳٬۵۶۴ | ۳٬۵۶۴ | ۰ |
| rat | ۳۶ | ۱٬۵۵۴ | ۱٬۵۵۴ | ۰ |
| surface | ۴۵ | ۲٬۸۲۶ | ۲٬۸۲۶ | ۰ |
| **جمع** | **۶۰۶** | **۱۷٬۹۱۰** | **۱۷٬۹۱۰** | **۰** |

## نام‌های ساخته‌شده (۲۲)

برازش: `fit(x,y,fitType,...)` و `fit([x,y],z,fitType,...)`
و صورت `fit(x,y,z,fitType,...)` برای سطح، با سه خروجی
شیء برازش و gof (میدان‌های `sse` و `rsquare` و `dfe` و
`adjrsquare` و `rmse`) و output (میدان‌های `numobs` و
`numparam` و `residuals` و `Jacobian` و `exitflag` و
`algorithm` و `iterations` و `funcCount` و `message`).
مدل‌های کتابخانه‌ای منحنی: `poly1` تا `poly9` و `exp1` و
`exp2` و `power1` و `power2` و `log` و `log10` و `log2`
و `gauss1` تا `gauss8` و `sin1` تا `sin8` و `fourier1`
تا `fourier8` و `rat00` تا `rat55` و `weibull` و
`logistic` و `logistic4` و `gompertz` و `linearinterp` و
`nearestinterp` و `cubicinterp` و `pchipinterp` و
`cubicspline` و `smoothingspline`؛ سطح: `polyij` و
درون‌یاب‌های خطی و نزدیک‌ترین و مکعبی و `lowess` و
`loess`. مدل خطی با `lstsq` و در صورت کران با
`lsq_linear` و مدل غیرخطی با `least_squares` چندآغازهٔ
قطعی (آغازهای اکتشافی از داده و برای gauss قله‌ها و برای
fourier حل خطی در بسامد ثابت و برای rat خطی‌سازی) و
پولیش LM در صورت بی‌کرانی حل می‌شود؛ جمله‌های `exp2` بر
توان نزولی و gauss و sin بر مرکز و بسامد صعودی مرتب
می‌شوند تا نام مستعار جمله‌ها خروجی را ناپایدار نکند.
گزینه‌ها: `Normalize` و `Weights` و `Exclude` (ماسک
منطقی یا شاخص) و `Robust` با `Off` و `LAR` و `Bisquare`
و `on` (IRLS با مقیاس MAD و تنظیم 4.685) و `Lower` و
`Upper` و `StartPoint` و `Algorithm` و `TolFun` و
`TolX` و `MaxIter` و `MaxFunEvals` و `Display` و
`SmoothingParam` و `Span` و `problem`؛ ردیف‌های NaN و
Inf پیش از برازش حذف می‌شوند.

نوع و گزینه: `fittype` مدل کتابخانه‌ای یا عبارت سفارشی
با گزینه‌های `coefficients` و `independent` و
`dependent` و `problem` و `options` می‌سازد؛ ضرایب
عبارت خودکار از روی شناسه‌ها به ترتیب ظهور شناخته
می‌شوند، خطی‌بودن با آزمون برهم‌نهی عددی سنجیده می‌شود
و عبارت با تجزیهٔ امن AST ارزیابی می‌گردد (تابع‌های
`exp` و `log` و `sin` و مانند آن و عملگرهای `^` و `.*`
و `./`). `fitoptions` بی‌آرگومان پایه، با نام مدل
پیش‌فرض همان روش (خطی و غیرخطی و درون‌یاب و اسپلاین
هموار و lowess)، با شیء `fittype` گزینه‌های آن، با
نام-مقدار ساخت، با شیء گزینه اصلاح و با دو شیء ترکیب
مستند را می‌دهد و `setoptions` گزینه را روی `fittype` یا
شیء برازش می‌نشاند.

داده: `prepareCurveData` و `prepareSurfaceData` داده را
ستونی و بی NaN و Inf و بی بخش موهومی می‌کنند (سطح با
`x` و `y` بردار و `z` ماتریس meshgrid نیز) و
`excludedata` ماسک منطقی هم‌شکل `x` برای `box` و
`domain` و `range` و `indices` (شاخص یا ماسک) می‌دهد.

پس‌پردازش: `coeffvalues` و `coeffnames` و `formula` و
`category` و `numcoeffs` و `islinear` و `argnames` و
`probnames` و `probvalues` و `indepnames` و
`dependnames`؛ `confint(f,level)` بازهٔ t ضرایب؛
`predint(f,x,level,interval,simopt)` بازهٔ پیش‌بینی
`observation` یا `functional` و هم‌زمان یا نقطه‌ای، برای
سطح با `predint(sf,x,y,...)`؛ `differentiate` مشتق اول
و دوم منحنی و برای سطح `[dzdx,dzdy]`؛ و
`integrate(f,x,x0)` انتگرال معین از `x0` (چندجمله‌ای و
درون‌یاب دقیق تکه‌ای و اسپلاین با پادمشتق و باقی با
`quad` تطبیقی).

## کاتالوگ نقص‌ها

- **D1 — شیء برازش فراخوانی‌پذیر نیست و `feval` آن را
  نمی‌گیرد** (پروب، پین‌شده): در MATLAB ‏`f(x)` و
  `feval(f,x)` مستندند، اما شیء این گام ساختار است و
  `feval` موجود فقط دستگیرهٔ تابع می‌گیرد و این ماژول حق
  override ندارد. ارزیابی از راه مرکز `predint` و
  `differentiate` و `integrate` و میدان‌های شیء ممکن
  است. بازتولید کمینه:
  `x=(1:5)'; y=2*x+1; f=fit(x,y,'poly1'); z=feval(f,3)`
  خطای feval می‌دهد و باید 7 بدهد؛ `f(3)` نیز خطای
  اندیس می‌دهد.
- **D2 — درون‌یاب‌های سطحی natural و biharmonic و
  thin-plate نیستند** (پروب، پین‌شده):
  `naturalinterp` و `biharmonicinterp` و
  `thinplateinterp` مستندند و خطای نام‌دار می‌دهند، نه
  تقریب خاموش. بازتولید کمینه:
  `fit([0 0;1 0;0 1;1 1;0.5 0.5],[0;1;1;2;1],'naturalinterp')`
  خطا می‌دهد و باید شیء sfit بدهد.
- **D3 — `ConstraintPoints` نیست** (پروب، پین‌شده):
  گزینهٔ مستند نقاط قید در `fitoptions` هست اما در `fit`
  خطای نام‌دار است. بازتولید کمینه:
  `fit((1:5)',2*(1:5)'+1,'poly1','ConstraintPoints',[0 1])`
  خطا می‌دهد و باید برازش بدهد.
- **D4 — `fittype` با دستگیرهٔ تابع نیست** (پروب،
  پین‌شده): صورت مستند `fittype(@(a,b,x) a*x+b)` خطای
  نام‌دار می‌دهد؛ فقط رشتهٔ مدل و عبارت سفارشی هست.
  بازتولید کمینه: `ft=fittype(@(a,b,x) a*x+b)` خطا
  می‌دهد و باید fittype با دو ضریب بدهد.
- **D5 — `fitoptions` بی‌پرانتز نیست** (پروب، پین‌شده):
  در MATLAB ‏`o=fitoptions` گزینهٔ پایه می‌دهد، اما
  تجزیه‌گر خانه نام برهنه را متغیر می‌خواند. بازتولید
  کمینه: `o=fitoptions` خطای «متغیر تعریف‌نشده» می‌دهد
  و باید ساختار گزینه بدهد؛ `fitoptions()` کار می‌کند.
- **D6 — سازنده‌های `cfit` و `sfit` و `numargs` و
  دیسپچ `quad2d` و `plot` روی شیء نیستند** (پروب،
  پین‌شده): هر سه نام مستند غایب‌اند (`exist` صفر) و
  `quad2d(sf,0,1,0,1)` و `plot(f,x,y)` روی ساختار خطا
  می‌دهند. بازتولید کمینه: `exist('cfit')` صفر است و
  باید 5 باشد.

## قراردادهای پین‌شده و مانده‌های صادقانه

قراردادهای پین‌شدهٔ زیر با MATLAB زنده وارسی نشده‌اند و
از اسناد و مرجع‌های مستقل گرفته شده‌اند: `Normalize`
مرکز میانگین و مقیاس انحراف معیار نمونه‌ای است و ضرایب
در مختصات نرمال‌شده گزارش می‌شوند (مرکز و مقیاس در شیء
هست و مشتق و انتگرال و `predint` آن را حساب می‌کنند)؛
gof از باقی‌مانده‌های بی‌وزن است و `confint` و `predint`
با ژاکوبین بی‌وزن و `mse=sse/dfe` و بازهٔ هم‌زمان
functional با `sqrt(p*F)` و observation هم‌زمان با
Bonferroni روی نقاط پرسش؛ `smoothingspline` با نگاشت
`s=((1-p)/p)*n*var(y)` روی `UnivariateSpline` (در p=1
درون‌یاب دقیق و در p=0 خط راست) و پیش‌فرض p برابر
0.999، که با نگاشت داخلی MATLAB یکی بودنش وارسی نشده
است؛ `lowess` و `loess` رگرسیون موضعی خطی و درجه‌دو با
هستهٔ tricube و پهنای باند چندک Span و پیش‌فرض Span
برابر 0.25؛ درون‌یاب بیرون بازه برون‌یابی می‌کند (خطی
خطی، نزدیک‌ترین ثابت، مکعبی و pchip چندجمله‌ای، سطح
خطی و مکعبی بیرون پوستهٔ محدب با نزدیک‌ترین پر می‌شود)
و x تکراری با میانگین وزن‌دار یکی می‌شود؛ کران پایین
پیش‌فرض فقط برای پهنای gauss (مستند) و `weibull` و
`logistic4` صفر است؛ `StartPoint` برای مدل خطی خطاست؛
`type` مدل سفارشی `'custom'` و فرمول درون‌یاب رشتهٔ تهی
است؛ `argnames` ترتیب ضرایب و problem و مستقل را دارد؛
ضرب ضمنی در عبارت سفارشی (`'ax+b'`) پشتیبانی نمی‌شود و
شناسهٔ ناشناخته خطاست. مانده‌ها: D1 تا D6، نگاشت دقیق
SmoothingParam و Span پیش‌فرض MATLAB، و رفتار
`confint` و `predint` در برازش وزن‌دار و مقاوم که
سندشان در این گام قطعی نشد.

## منابع قرارداد

- فهرست مدل‌های کتابخانه‌ای: https://nl.mathworks.com/help/curvefit/list-of-library-models-for-curve-and-surface-fitting.html
- fit: https://www.mathworks.com/help/releases/R2022a/curvefit/fit.html
- fitoptions: https://www.mathworks.com/help/releases/r2026a/curvefit/cfit.fitoptions.html
- prepareCurveData: https://www.mathworks.com/help/releases/R2022a/curvefit/preparecurvedata.html
- excludedata: https://se.mathworks.com/help/curvefit/excludedata.html
- مشتق و انتگرال برازش: https://www.mathworks.com/help/curvefit/example-differentiating-and-integrating-a-fit.html
- پس‌پردازش برازش: https://in.mathworks.com/help/curvefit/fit-postprocessing.html
