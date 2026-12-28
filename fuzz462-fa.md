# گام ۴۶۲ — فازینگ هستهٔ Sensor Fusion and Tracking Toolbox (Lane 2)

## شاهد و روش

خانوادهٔ برگزیده Sensor Fusion and Tracking Toolbox است؛
خانواده‌ای نو برای خانه. پیش از ساخت هر ۲۸ نام زیر در
`mr.BUILTINS` غایب بودند (`exist` برابر 0؛ شمار builtinها در
آغاز ۳٬۵۴۳ بود). از همسایه‌های نام‌برده در تکلیف، `cart2sph`
و `sph2cart` و `predict` و `distance` از پیش در خانه بودند و
دست نخوردند؛ بقیهٔ هسته غایب بود، پس خانواده عوض نشد.

شاهد `fuzz_462.py` است با سه بذر 462462 و 2718 و 42:
۲۵۹ کیس و ۷٬۲۰۲ عنصر. مرجع‌ها مستقل در خود فازر پیاده
شده‌اند و هیچ‌یک پیاده‌سازی تراز را صدا نمی‌زنند؛ سوی تراز
فقط از `mr.run_source` رانده می‌شود. مرجع‌ها: مدل‌های حرکتی
سرعت ثابت و شتاب ثابت و نرخ چرخش ثابت با چیدمان مستند حالت،
اندازه‌گیری rectangular برابر `[x;y;z]` و spherical برابر
`[az;el;r;rr]` به درجه با مبدأ و سرعت و محور حسگر و انتخاب
مؤلفه با ساختار پارامتر، ژاکوبین‌ها با تفاضل مرکزی مرجع،
معادلات کالمن خطی و EKF و تبدیل بی‌بو (UKF و CKF هم‌ارز
مستند آن با Alpha=1 و Beta=0 و Kappa=0) برای `correct` و
`residual` و `likelihood` گاوسی، و مقداردهی `init*` از
آشکارسازی مکانی با کوواریانس 100 برای مؤلفه‌های نامقاس.
ورودی نامعتبر فقط وقتی گذر می‌کند که `EvalError` بی‌نشانهٔ
«تعریف‌نشده» برخیزد.

| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |
|---|---:|---:|---:|---:|
| ekf | 27 | 1,284 | 1,284 | 0 |
| init_detect | 27 | 1,094 | 1,094 | 0 |
| invalid | 84 | 84 | 84 | 0 |
| jac | 12 | 1,029 | 1,029 | 0 |
| kf | 18 | 1,077 | 1,077 | 0 |
| meas | 38 | 795 | 795 | 0 |
| motion | 29 | 951 | 951 | 0 |
| ukf_ckf | 24 | 888 | 888 | 0 |
| **جمع** | **259** | **7,202** | **7,202** | **0** |

مثال‌های مستند در شاهد نشسته‌اند: `constvel([1;1;2;1])`
برابر `[2;1;3;1]` و با dt=1.5 برابر `[2.5;1;3.5;1]`،
`cvmeas([1;10;2;20])` برابر `[1;2;0]` و صورت spherical آن
با آزیموت 63.4349 و برد 2.2361 و نرخ برد 22.3607، صورت
spherical با حسگر در `[20;40;0]` و سرعت `[0;5;0]`، ساختار
پارامتر با فقط آزیموت و برد (`[45;14.1421]` و کران
`[-180 180;-Inf Inf]`)، `constturn([500;0;0;100;12])`، و
`initcvkf` از آشکارسازی `[10;20]` با حالت `[10;0;20;0]` و
ماتریس انتقال و اندازه‌گیری مستند. عدد پیشین با برداشتن
موقت `ext_fuzz462.py` و بازاجرای همان فازر در درخت واقعی
دوباره گرفته شد و همان ۷٬۲۰۲ از ۷٬۲۰۲ ماند.

نگهبان `test_fuzz462.py`: ‏14 تست، 8 گذر و 6 شکست
موردانتظار (D1 تا D6). این لاین builtinها را از ۳٬۵۴۳ به
۳٬۵۷۱ رساند (+۲۸)؛ شمار مشاهده‌شدهٔ درخت هنگام پایان
۳٬۶۰۱ بود چون لاین موازی سازگاری هم‌زمان نام‌های خودش را
افزوده بود.

## نام ردشده

`constvelmeas` و `trackingKalmanFilter` و `kalmanFilter`
تابع مستند Sensor Fusion and Tracking نیستند و ساخته نشدند؛
`exist` هر سه 0 ماند و در نگهبان پین شد. صورت مستند
`cvmeas` و `trackingKF` است.

## نام‌های ساخته‌شده (۲۸)

همه فقط در `ext_fuzz462.py`، با راهنمای فارسی و
اعتبارسنجی سخت‌گیرانهٔ `EvalError`:

- مدل حرکتی و اندازه‌گیری: `constvel` و `constveljac` و
  `cvmeas` و `cvmeasjac` و `constacc` و `constaccjac` و
  `cameas` و `cameasjac` و `constturn` و `constturnjac` و
  `ctmeas` و `ctmeasjac`
- فیلتر: `trackingKF` و `trackingEKF` و `trackingUKF` و
  `trackingCKF` و `correct` و `likelihood` و `residual`
- آشکارسازی و مقداردهی: `objectDetection` و `initcvkf` و
  `initcakf` و `initcvekf` و `initcaekf` و `initctekf` و
  `initcvukf` و `initcaukf` و `initctukf`

`trackingKF` مدل‌های 1D/2D/3D Constant Velocity و
Acceleration و Custom را دارد؛ فیلترهای غیرخطی صورت
`(transitionfcn,measurementfcn,state)` و نام-مقدار را دارند
و `trackingUKF` گزینه‌های `Alpha` (پیش‌فرض 1e-3) و `Beta`
(2) و `Kappa` (0) مستند را اعتبارسنجی می‌کند. `correct` و
`residual` و `likelihood` پارامتر اندازه‌گیری اختیاری
می‌گیرند (جز `trackingKF` که مستند نمی‌گیرد).

## کاتالوگ نقص‌ها

- **D1 — فیلتر ساختار است نه کلاس و predict/distance دیسپچ
  نمی‌شوند.** `class` روی فیلتر `struct` می‌گوید و
  `predict(filter)` و `distance(filter,z)` نام‌های موجود
  خانه‌اند (پیش‌بینی مدل شناسایی و فاصلهٔ دایرهٔ بزرگ) و
  این لاین حق بازنویسی نام موجود ندارد؛ پیش‌بینی فیلتر
  هنوز راه مستند ندارد. در نگهبان پین شد.
- **D2 — correct ساختار ورودی را عوض نمی‌کند.** در MATLAB
  فیلتر handle class است و `correct` حالت درونی را به‌روز
  می‌کند؛ خانه فقط `[x,P]` برمی‌گرداند و `f.State` پس از
  آن همان پیشین است. در نگهبان پین شد.
- **D3 — همسایه‌های مستند هنوز غایب‌اند.** `trackingABF` و
  `trackingGSF` و `trackingPF` و `trackingIMM` و
  `trackingMSCEKF` و `singer` و خانواده‌اش و `ctrv` و
  `ctra` و خانواده‌هایشان و `initcvabf` و `initcaabf` و
  `objectTrack` و ردیاب‌های چندشیئی (`multiObjectTracker`
  و `trackerGNN` و `trackerJPDA` و `trackerTOMHT` و
  `trackerPHD`) و فیلترهای اینرسی (`ahrsfilter` و
  `imufilter` و `insfilter` و `insfilterMARG` و
  `insfilterAsync` و `ecompass` و `fuse`) و کالیبراسیون‌ها
  (`accelcal` و `gyrocal` و `magcal`) و `correctjpda`
  ساخته نشدند و برای گام بعد ماندند؛ بردار `exist` آن‌ها
  در نگهبان پین شد.
- **D4 — نام برهنهٔ سازنده‌ها.** صورت مستند
  `filter = trackingEKF` بی پرانتز در خانه متغیر
  تعریف‌نشده خوانده می‌شود؛ صورت پرانتزی کار می‌کند. در
  نگهبان پین شد.
- **D5 — هموارسازی و OOSM و نویز غیرجمعی پیاده نیست.**
  `EnableSmoothing` پذیرفته و نگه داشته می‌شود ولی `smooth`
  نیست و `MaxNumOOSMSteps` و پیش‌بینی با نویز غیرجمعی
  (`HasAdditiveProcessNoise` برابر false) راه اجرا ندارند،
  چون `predict` دیسپچ نمی‌شود (D1). در نگهبان پین شد.
- **D6 — مقداردهی از آشکارسازی کروی نیست.** `init*` فقط
  آشکارسازی مکانی rectangular یک تا سه‌بعدی می‌گیرد؛
  آشکارسازی spherical با `MeasurementParameters` به حالت
  بدل نمی‌شود. در نگهبان پین شد.

## قراردادهای پین‌شده و مانده‌های صادقانه

MATLAB زنده وارسی نشده است؛ این‌ها قرارداد پین‌شده‌اند و
در راهنمای هر تابع نیز نشسته‌اند:

- فیلتر و آشکارسازی میدان افزودهٔ `FilterClass` دارند تا
  `correct` گونه را بشناسد؛ میدان‌های دیگر نام‌های مستند
  ویژگی‌ها هستند.
- نویز مدل حرکتی `w` شتاب هر بُعد است (`constvel`:
  مکان `dt^2/2` و سرعت `dt`)، برای `constacc` جرک است
  (`dt^3/6` و `dt^2/2` و `dt`) و برای `constturn`
  `[ax;ay;alpha]` با همان ضرایب سرعت ثابت؛ صفحه‌های مستند
  فرمول نویز را در متن خوانده‌شده ندادند.
- پیش‌فرض‌ها پین شده‌اند: `StateCovariance` همانی،
  `ProcessNoise` و `MeasurementNoise` برابر 1، حالت
  پیش‌فرض فیلتر غیرخطی `[0;0;0;0]` با `@constvel` و
  `@cvmeas`، `HasAdditiveProcessNoise` برای EKF درست و
  برای UKF/CKF نادرست، و `ProcessNoise` مقداردهی `init*`
  همانی بُعد نویز (مستند فقط گام یک‌ثانیه و انحراف شتاب 1
  را می‌گوید).
- ژاکوبین اندازه‌گیری EKF وقتی دستگیرهٔ ژاکوبین با تابع
  اندازه‌گیری جفت مستند باشد تحلیلی است و جز آن تفاضل
  مرکزی با گام `1e-6` است؛ ژاکوبین‌های `*jac` تحلیلی‌اند
  و با تفاضل مرکزی مرجع سنجیده شدند.
- `likelihood` درست‌نمایی گاوسی کامل
  `exp(-(d2+log|S|+m log 2pi)/2)` است و برای چند ستون
  اندازه‌گیری بردار سطری برمی‌گرداند؛ `residual` ستون‌های
  اندازه‌گیری را می‌پذیرد.
- چرخش محور حسگر `laxes` به صورت `laxes'` اعمال می‌شود و
  `IsParentToChild` درست آن را برمی‌گرداند؛ مثال مستند فقط
  `eye(3)` است و جهت چرخش با MATLAB زنده وارسی نشده.
- پیچش باقیمانده فقط با `HasMeasurementWrapping` درست و
  کران خروجی دوم تابع اندازه‌گیری انجام می‌شود.

## منابع قرارداد

صفحه‌های MathWorks Sensor Fusion and Tracking Toolbox
(خوانده‌شده در 2026-12-25): فهرست Estimation Filters و
Tracking Filters and Motion Models و صفحه‌های `constvel` و
`cvmeas` و `constacc` و `constturn` و `trackingEKF` و
`trackingUKF` و `trackingCKF` و `predict` و `distance` و
`residual` و `likelihood` و `initcvkf` و `initcvukf` و
`objectDetection`. معادلات کالمن و تبدیل بی‌بو فرمول‌های
استاندارد منتشرشده‌اند و مثال‌های عددی مستند بالا آن‌ها را
در شاهد بستند.
