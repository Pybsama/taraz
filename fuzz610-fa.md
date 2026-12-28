# گام ۶۱۰ — ماندهٔ مستند System Identification Toolbox (لاین ۲)

## شاهد

- فرض آغازین لاین نادرست بود و اصلاح شد: هستهٔ شناسایی خطی
  در گام ۴۳۸ (`fuzz438-fa.md`) و بستن نقص‌های آن در گام ۴۴۱
  ساخته شده بود؛ پس این گام «ماندهٔ مستند» است، نه هستهٔ
  تازه. نام‌های موجود (`iddata` و `idpoly` و `idss` و
  `idtf` و `idfrd` و `arx` و `armax` و `oe` و `bj` و
  `n4sid` و `ssest` و `tfest` و `procest` و `pem` و
  `getpvec` و `setpvec` و جز آن‌ها) دست نخورده‌اند.
- در آغاز لاین شمار builtinها ۴٬۸۵۵ بود و هر ۲۴ نام زیر
  غایب بودند (`exist` صفر).
- فازینگ سه‌بذری (بذرهای 610610 و 2718 و 42) در برابر
  مرجع‌های مستقل جداگانه‌نوشته در نگهبان — گسسته‌سازی دقیق
  ZOH و شبیه‌سازی تحلیلی برای بازیابی خاکستری، شبیه‌سازی
  مستقیم غیرخطی و هامرشتاین-وینر، `resample_poly` از
  SciPy برای بازنمونه‌برداری و کمترین مربعات خطی برای
  حالت آغازین — انجام شد:
  **۱۹۵ case و ۳٬۳۷۵ element؛ ناهمخوانی ۳٬۳۷۵ ← ۰**.
- نگهبان `test_fuzz610.py`: ۱۰ تست = ۳ گذر + ۷ شکست
  موردانتظار (قیدهای D1 تا D7)؛ ۱۸ ورودی نامعتبر با خطای
  صریح رد می‌شوند.
- مثال‌های رسمی MathWorks در نگهبان قید شده‌اند: پیش‌فرض
  NaN در `idproc('P1')` و مقادیر مثال `P1D` یعنی
  Kp=0.2 و Tp1=2 و Td=1.57؛ مثال موتور `idgrey` با
  A(2,2)=-1/tau؛ شکل مثال DC-motor در `idnlgrey` با
  Order=[2 1 2] و پارامترهای [1;0.28]؛ انتساب سلولی B و F
  در `idnlhw`؛ الگوی `merge` و `getexp`؛ و مثال
  `procestOptions('Focus','simulation','Display','on')`
  با AutoInitThreshold پیش‌فرض 1.05.

## نام‌های افزوده (۲۴)

`idproc, idgrey, idnlgrey, idnlhw, greyest, nlgreyest,
nlhw, init, getpar, setpar, findstates, data2state,
merge, getexp, idresamp, arxOptions, n4sidOptions,
ssestOptions, tfestOptions, procestOptions,
greyestOptions, nlgreyestOptions, nlhwOptions,
idresampOptions`

قراردادها، از صفحه‌های رسمی MathWorks (R2026b):

- `idproc(Type,Name,Value)`: مدل فرایندی پیوسته با ساختار
  Pk و پرچم‌های Z و D و U و I؛ همهٔ پارامترها پیش‌فرض NaN
  هستند و با نام-مقدار (Kp و Tp1 و Td و جز آن‌ها) نشانده
  می‌شوند. ساختار در فیلد `Structure` نگه داشته می‌شود تا
  با قرارداد خانه (`Type='idproc'`) و خروجی `procest`
  موجود سازگار بماند.
- `idgrey(odefun,parameters,fcn_type,extra,Ts)`:
  ‏odefun پارامترها (و آرگومان‌های اضافی) را می‌گیرد و
  `[A,B,C]` تا `[A,B,C,D,K,x0]` برمی‌گرداند؛ `fcn_type`
  یکی از `'c'` و `'d'` و `'cd'` است. `greyest(data,sys)`
  پارامترهای آزاد را با کمینه‌سازی خطای شبیه‌سازی برآورد
  می‌کند؛ مدل پیوسته با گسسته‌سازی دقیق ZOH روی داده
  می‌نشیند و کران‌های Minimum و Maximum رعایت می‌شوند.
- `idnlgrey(FileName,Order,Parameters,InitialStates,Ts)`:
  ‏Order برابر `[ny nu nx]` و Parameters بردار یا سلول یا
  ساختار است؛ تابع مدل `[dx,y]=f(t,x,u,p1,...)` است.
  ‏`nlgreyest` پارامترهای آزاد و حالت‌های آغازین آزاد
  (Fixed=false) را برآورد می‌کند؛ پیوسته با RK4 و گسسته
  مستقیم.
- `idnlhw([nb nf nk],InputNL,OutputNL)` و
  `nlhw(data,Orders,InputNL,OutputNL)`: بلوک خطی B/F با
  تأخیر nk میان دو غیرخطی‌ساز ایستا؛ صورت‌های
  `idUnitGain` و `idSaturation` و `idDeadZone` و
  `idPiecewiseLinear` و `[]` (بدون غیرخطی‌ساز) و انتساب
  سلولی `'B',{[...]}` و `'F',{[...]}` هست. برآورد با
  آغاز خطی کمترین مربعات و پالایش غیرخطی است و در فازینگ
  اشباع ورودی با بازیابی دقیق B و F و کران‌ها سنجیده شد.
- `init(m0)` و `init(m0,R,pars,sp)`: تصادفی‌سازی حول pars
  با واریانس R؛ R صفر یعنی pars دقیق (مستند). `getpar` و
  `setpar` مقادیر و Fixed و Minimum و Maximum را
  می‌خوانند و می‌نشانند.
- `findstates(sys,data,Horizon)` حالت آغازین بهترین برازش
  شبیه‌سازی را (خطی با کمترین مربعات دقیق، خاکستری
  غیرخطی با بهینه‌سازی روی حالت‌های آزاد) و گزارش
  Horizon و Cost و FitPercent می‌دهد؛ `data2state` دادهٔ
  گذشته را به حالت پایان بازه نگاشت می‌کند.
- `merge(data1,...)` دادهٔ چندآزمایشی می‌سازد و
  `getexp(data,i)` آزمایش را بیرون می‌کشد؛ برابری ابعاد و
  Ts وارسی می‌شود.
- `idresamp(data,[P Q])` نرخ نمونه‌برداری را P/Q برابر و
  `idresamp(data,R)` زمان نمونه را R برابر می‌کند و
  `res_fact` را برمی‌گرداند؛ پالایش چندفازی SciPy است و
  در فازینگ عین `resample_poly` نشست.
- مجموعه‌گزینه‌ها با نام-مقدار ساخته می‌شوند و
  Focus و Display و SearchMethod و SearchOptions
  (MaxIterations و Tolerance و AutoInitThreshold=1.05) و
  Regularization در `arxOptions` (Lambda پیش‌فرض صفر) و
  InitializeMethod در `tfestOptions` را حمل می‌کنند؛
  برآوردگرهای این گام آن‌ها را می‌پذیرند.

## نام‌های ردشده (۱۲)

نام بی‌سند یا بی‌سازنده ساخته نشد و غیبتشان با `exist`
قید شد:
`nlhwest, idhw, greyModel, nlgrey, procModel, idresample,
mergeData, getExperiment, findStates, data2states,
arxOption, nlhwOption`
(برآوردگر مستند هامرشتاین-وینر `nlhw` است نه `nlhwest`؛
بازنمونه‌برداری مستند `idresamp` است نه `idresample`.)

## کاتالوگ نقص‌های باقی‌مانده

- **D1** — شیءها ساختارند نه کلاس؛ `class` آن‌ها
  `'struct'` است و نمایه‌سازی آرایه‌ساختاری
  `Parameters(1).Value` رفتار متلبی ندارد؛ پارامترها در
  ساختار اسکالر با بردار Value نگه داشته می‌شوند.
- **D2** — فایل مدل `idnlgrey` با نام رشته‌ای اجرا
  نمی‌شود؛ فقط function handle برآورد می‌شود و نام فایل
  خطای صریح می‌دهد.
- **D3** — غیرخطی‌سازهای شبکه‌ای `idWaveletNetwork` و
  `idSigmoidNetwork` و `idGaussianProcess` و جز آن‌ها
  نیستند؛ فقط واحد و اشباع و ناحیهٔ مرده و خطی‌تکه‌ای
  با مقادیر برآوردشونده هست.
- **D4** — `merge` مدل‌های برآوردشده (میانگین وزن‌دار
  آماری پارامترها) نیست؛ `merge` فقط دادهٔ `iddata` را
  ادغام می‌کند.
- **D5** — ماندهٔ مستند هنوز غایب است: `findstatesOptions`
  و `idpar` و `getinit` و `setinit` و `idnlarx` و
  `nlarx` و `compareOptions` و `predictOptions` و
  `residOptions` و `simOptions` و `armaxOptions` و
  `ssregest` و `absorbDelay` و `compreal` و `idplot` و
  `identpref` ساخته نشده‌اند.
- **D6** — `procest` پارامتربندی آغازین `idproc` و
  قیود `Structure.Tp1.Free` و Minimum و Maximum آن را
  نمی‌گیرد؛ فقط رشتهٔ ساختار می‌گیرد (رفتار پیشین گام
  ۴۴۱، دست‌نخورده).
- **D7** — تصادفی‌سازی `init` بذر داخلی ثابت دارد تا
  اجراها بازتولیدپذیر باشند؛ فراخوانی‌های پیاپی یکسان
  می‌شوند و جریان rng متلب بازسازی نشده است.
- **D8** — مانده‌های بی‌قید: پیش‌فرض‌های کامل
  مجموعه‌گزینه‌ها (همهٔ فیلدها و مقادیر) و کران پیش‌فرض
  اشباع و ناحیهٔ مرده و نقطه‌های شکست خطی‌تکه‌ای با
  صفحهٔ رسمی به‌طور کامل وارسی نشده‌اند؛ برآورد خاکستری
  فقط خطای شبیه‌سازی است و Focus پیش‌بینی و مدل نویز K و
  کوواریانس پارامتر و Report کامل نیست؛ انتگرال پیوستهٔ
  `nlgreyest` RK4 با گام ثابت است نه ode45؛ `nlhw`
  فقط SISO است و InitialCondition گزینه‌ها اجرا نمی‌شود؛
  `findstates` برای `idnlhw` خطای صریح می‌دهد و Horizon
  متناهی همان برازش شبیه‌سازی کامل است؛ `idresamp`
  رفتار میان‌نمونه‌ای ورودی و مرتبهٔ پالایهٔ گزینه‌ها را
  اجرا نمی‌کند؛ `NoiseVariance` مدل‌های ساخته‌شده ۱ است.
