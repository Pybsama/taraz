# گام ۴۶۵ — بستن نقص‌های D1 تا D6 همجوشی حسگر و ردیابی (Lane 1)

منبع نقص‌ها: `fuzz462-fa.md`. شاهد هر حکم: صفحه‌های رسمی
MathWorks (خوانده‌شده ۲۰۲۶-۱۲-۲۶: فهرست Estimation Filters
و Multi-Object Trackers و Inertial Sensor Fusion و Sensor
Models و صفحه‌های `trackingABF` و `initcvabf` و
`trackingGSF` و `trackingPF` و `trackingIMM` و
`initcvmscekf` و `singer` و `singermeas` و `ctrvmeas` و
`objectTrack` و `correctjpda` و `distance` و `smooth` و
`retrodict` و `accelcal` و `insfilterMARG`) و مثال‌های
عددی مستند آن‌ها در `test_compat465.py`. عددها از اجرای
واقعی‌اند.

## حکم هر نقص

- **D1 — بسته.** `predict(filter,dt)` و
  `distance(filter,zmeas)` (فاصلهٔ نرمال‌شدهٔ مستند
  `d2+log|S|`، سطر بردار) و `class(filter)` نام کلاس
  مستند را می‌گوید؛ ورودی غیرفیلتری به تابع اصلی خانه
  می‌رسد (پیش‌بینی شناسایی سیستم و فاصلهٔ دایرهٔ بزرگ
  دست‌نخورده). `correct` و `residual` و `likelihood`
  برای فیلترهای تازه نیز دیسپچ می‌شوند.
- **D2 — بسته، ماندهٔ نام مستعار.** `predict` و `correct`
  و `correctjpda` حالت درونی ساختار ورودی را درجا به‌روز
  می‌کنند، چنان‌که handle class مستند می‌کند. مانده:
  `g=f` در خانه کپی مقدارمحور است و جهش `f` را نمی‌بیند.
- **D3 — ۳۰ از ۳۴ بسته.** ساخته شد: trackingABF و
  trackingGSF و trackingPF و trackingIMM و trackingMSCEKF
  و singer و singerjac و singermeas و singermeasjac و
  ctrv و ctrvjac و ctrvmeas و ctrvmeasjac و initcvabf و
  initcaabf و objectTrack و multiObjectTracker و
  trackerGNN و trackerJPDA و trackerTOMHT و trackerPHD و
  ahrsfilter و imufilter و insfilter و insfilterMARG و
  insfilterAsync و ecompass و accelcal و magcal و
  correctjpda. رد و پین شد: `ctra` و `ctrajac` (در
  فهرست مدل‌های حرکتی MathWorks نیستند؛ مدل مستند
  `ctrv` و `constturn` است و جست‌وجوی دقیق در
  `mathworks.com/help/fusion/ref` بی‌نتیجه ماند) و
  `gyrocal` (فهرست Sensor Models کالیبراسیون
  `accelcal` و `magcal` و پارامتر `gyroparams` دارد و
  gyrocal ندارد) و `fuse` (تابع مستند نیست؛ روش‌های
  insfilterMARG برابر `fusemag` و `fusegps` و `predict`
  است). `exist` هر چهار 0 ماند.
- **D4 — بسته.** نام برهنهٔ trackingKF و trackingEKF و
  trackingUKF و trackingCKF و trackingABF و trackingGSF
  و trackingPF و trackingIMM و trackingMSCEKF و
  objectTrack و پنج ردیاب و پنج فیلتر اینرسی به فهرست
  نام‌های برهنهٔ `mr.py` افزوده شد.
- **D5 — بسته، ماندهٔ retroCorrect.** `smooth` هموارسازی
  پس‌رو RTS روی تاریخچهٔ predict/correct است (با
  `EnableSmoothing` و `MaxNumSmoothingSteps` و خروجی
  سوم ModelProbabilities برای IMM)، `retrodict` با
  `MaxNumOOSMSteps` به گام گذشته بازمی‌گردد و وضعیت
  موفقیت می‌دهد، و پیش‌بینی با نویز غیرجمعی
  (`HasAdditiveProcessNoise` نادرست) برای EKF و UKF و
  CKF اجرا می‌شود (UKF با سیگمای افزودهٔ حالت+نویز).
  `retroCorrect` ساخته نشد.
- **D6 — بسته.** `init*` هشت‌گانه و initcvabf و
  initcaabf آشکارسازی spherical با
  `MeasurementParameters` (آزیموت/ارتفاع/برد/نرخ برد،
  مبدأ و محور حسگر) را به حالت مکانی بدل می‌کنند؛ مثال
  کاتالوگ `[45;0;14.1421]` حالت `[10;0;10;0;0;0]` داد.
  آشکارسازی زاویه‌تنها (بی برد) خطای نام‌دار دارد و
  راهش trackingMSCEKF است.

## شاهدهای عددی

- singer با tau=20 و dt=1: شتاب `2*exp(-1/20)` و سرعت و
  مکان با انتگرال دقیق نمایی؛ ctrv با سرعت 10 و نرخ
  چرخش 10 درجه بر ثانیه مکان دقیق دایره‌ای و ژاکوبین
  تحلیلی آن با تفاضل مرکزی سنجیده شد.
- initcvabf مثال مستند عیناً: حالت `[1;0;3;0]` و
  MeasurementNoise برابر `[1 0.2;0.2 2]`.
- correctjpda با ضرایب `[0.5 0.3 0.2]` روی دو
  اندازه‌گیری `[1;1;0]` و `[2;2;0]` حالت
  `[0.55;0;0.55;0]` داد.
- ecompass در سکون NED کواترنیون همانی `[1 0 0 0]` داد؛
  accelcal و magcal روی دادهٔ مصنوعی با پارامتر معلوم،
  نرم ردیف‌های کالیبره را به Gravity و expmfs رساندند.
- ردیاب GNN: آشکارسازی `[0;0]` در t=0 و `[1;0]` در t=1
  یک رد تأییدشده با Age برابر 2 داد؛ JPDA و TOMHT و
  PHD و multiObjectTracker نیز رد ساختند و نگه داشتند.

## قراردادهای پین‌شده و مانده‌ها

- ضرایب پیش‌فرض ABF برابر `[0.5 0.5]`، بذر PF برابر
  465، بهرهٔ مکمل اینرسی 0.02 و هستهٔ ردیاب‌ها
  (تخصیص حریصانهٔ GNN، JPDA نرم با ClutterDensity،
  TOMHT تک‌شاخهٔ بهترین، PHD به صورت GNN وزن‌دار) خانه
  است و با MATLAB زنده وارسی نشده است.
- ردیاب و فیلتر اینرسی شیء فراخوانی‌پذیر نیستند:
  به‌روزرسانی ردیاب `correct(tracker,detections,time)`
  و تصحیح insfilter* به صورت `correct(f,'mag'/'gps',...)`
  است؛ `fusemag` و `fusegps` و `pose` و `clone` و
  `initialize` و `switchimm` ساخته نشدند (بیرون کاتالوگ).
- تاریخچهٔ هموارسازی در میدان افزودهٔ `History465` و
  فیلتر درونی رد در `Filter465` نگه داشته می‌شود؛
  smooth برای GSF و PF خطای نام‌دار دارد (مستند نیست).
- اندازه‌گیری دوبعدی در برابر cvmeas سه‌سطری با مؤلفهٔ
  پیش‌بینی‌شده پد می‌شود (نوآوری صفر در راستای z).

## عددها

- builtinها: آغاز گام ۳۶۰۱، سهم این لاین ‎+۳۲ نام تازه
  (۳۰ همسایهٔ D3 و smooth و retrodict؛ ۱۴ بازنویسی
  دیسپچ با دلتای صفر)؛ شمار هم‌زمان با لاین موازی ۴۶۶
  در لحظهٔ سنجش ۳۶۵۰ بود.
- نگهبان: `test_compat465` شانزده از 16؛
  `test_fuzz462` پنج تست D1 و D2 و D4 و D5 و D6 اکنون
  موفقیت نامنتظر دارند (بسته شده‌اند)، D3 به سبب چهار
  نام ردشده همچنان شکست موردانتظار است و یک تست قدیمی
  که `f.State` بی‌تغییر پس از correct می‌خواست اکنون
  شکست می‌خورد (همان D2).
- فازر گام ۴۶۲ (`fuzz_462.py`): پیش 0 از ۷٬۲۰۲
  ناهمخوان، پس ۷۴۱ از ۷٬۲۰۲ — هر ۷۴۱ در بخش‌های ekf
  (۲۸۸) و kf (۲۱۳) و ukf_ckf (۲۴۰) است که در هر کیس
  نخست `correct(f,z)` و سپس `residual(f,z)` و
  `likelihood(f,z)` روی همان فیلتر صدا می‌زنند و مرجع
  فازر حالت پیش از تصحیح را می‌خواهد؛ با بستن D2
  فراخوانی‌های بعدی حالت تصحیح‌شده را می‌بینند، چنان‌که
  MATLAB می‌بیند. اثبات: با خاموش‌کردن موقت جهش correct
  همان فازر دوباره 0 از ۷٬۲۰۲ شد و فایل به حالت نخست
  بازگشت (md5 یکسان). فایل فازر دست نخورد تا
  هماهنگ‌کننده ترتیب کیس‌ها را به‌روز کند.
