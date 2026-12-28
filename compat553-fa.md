# گام ۵۵۳ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ INS/GPS/IMU گام ۵۵۰

قراردادها و مثال‌ها از صفحه‌های رسمی MathWorks خوانده شد.
همهٔ کار در `ext_compat553.py` است؛ `mr.py` دست نخورده.
ثبت با glob خودکار `ext_*.py` و overrideها برای
حالت‌های غیرهمجوشی به پیاده‌سازی پیشین واگذار می‌کنند.

## حکم هر نقص

- **D1 نیمه‌بسته، پین برداشته شد:** دیسپچ
  `step(obj,...)` برای چهار شیء سیستمی (`imuSensor` و
  `gpsSensor` و `insSensor` و `complementaryFilter`)
  نشست و `isLocked` و `release` چرخهٔ قفل را می‌بندد.
  ماندهٔ برچسب‌خورده: فراخوانی مستقیم `imu(acc,angVel)`
  در مفسر نمایه‌سازی ساختار است و بدون تغییر `mr.py`
  ممکن نیست؛ پینش در نگهبان این گام است.
- **D2 پین ماند:** سازندهٔ بی‌پرانتز (`filt = insEKF`)
  بدون تغییر `mr.py` ممکن نیست.
- **D3 نیمه‌بسته، پین برداشته شد:** `predict` و
  `correct` و `residual` و `reset` و `copy` برای
  `insEKF` و `reset` و `release` و `clone` و
  `isLocked` برای شیءهای سیستمی و `class` کار می‌کند؛
  `statecovparts` مستند نیز ساخته شد. مانده: `clone`
  برای `insEKF` سند ندارد و ساخته نشد (`copy` سند
  دارد)؛ امضای `residual` به قیاس `residual` شیءهای
  `insfilter` است و صفحهٔ خودش خوانده نشد.
- **D4 نیمه‌بسته، پین برداشته شد:** `estimateStates`
  (همجوشی دسته‌ای روی timetable و خروجی دوم هموارسازی
  RTS) و `tune` و `tunernoise` و `tunerconfig` ساخته
  شد. مانده‌های برچسب‌خورده: صورت ساختاری `sensorData`
  با میدان `Time` گسترش این پیاده‌سازی است و صورت سند
  timetable است؛ ستون `Orientation` خروجی ماتریس
  N-by-4 عددی است نه timetable کواترنیونی؛ مقدار آغازین
  `tunernoise` (یک برای هر حسگر) و فهرست پیش‌فرض
  `TunableParameters` در صفحه‌های خوانده‌شده نیامد؛
  `tune` فقط `insEKF` است و Cost سفارشی و
  `tunerCostFcnParam` و `createTunerCostTemplate`
  ساخته نشد؛ حسگر و مدل حرکت سفارشی با ارث‌بری از
  `positioning.INSSensorModel` ساخته نشد.
- **D5 نیمه‌بسته، پین برداشته شد:** `accelparams` و
  `gyroparams` و `magparams` با پیش‌فرض‌های مستند و
  صورت `imuSensor(...,'Accelerometer',params)` ساخته
  شد و پارامترهای پیش‌فرض `imuSensor` کلاس درست دارند.
  مانده: `loadimupart` (از R2026b) ساخته نشد، چون
  کاتالوگ قطعه‌های سخت‌افزاری و مقدار پارامترهایش در
  دست نیست و حدس زده نمی‌شود؛ معنای اسکالر
  `AxesMisalignment` همان معنای گام ۵۵۰ است.
- **D6 نیمه‌بسته، پین برداشته شد:** نام مستعار جهش را
  می‌بیند و `class` و `isa` و `isobject` و
  `fieldnames` و `properties` و `disp` برای شیءهای
  همجوشی درست شد. مانده: حفاظت فقط‌خواندنی ویژگی‌ها و
  انتساب ویژگی از راه alias در مفسر ممکن نیست.
- **D7 بسته، پین برداشته شد:** سه حالت افزودهٔ سند
  `GeomagneticVector` است. `insMagnetometer` آن را با
  مقدار آغازین میدان پیش‌فرض
  `[27.5550 -2.4169 -16.0849]` پیش از
  `Magnetometer_Bias` می‌نشاند و `fuse` مغناطیس‌سنج
  بردار حالت را به کار می‌برد. ماندهٔ برچسب‌خورده:
  کوواریانس و نویز فرایند آغازین بخش تازه در سند نیامد
  و مقدار این پیاده‌سازی است.
- **D8 جزئی، بی‌پین:** `Seed` شیء `insSensor` برابر 67
  از صفحهٔ رسمی وریفای شد. پیش‌فرض‌های
  `complementaryFilter` و `StateCovariance` و
  `AdditiveProcessNoise` آغازین `insEKF` در صفحه‌های
  خوانده‌شده نیامد و برچسب‌خورده سر جایشان‌اند و حدس
  زده نشدند؛ برابری عددی با MATLAB زنده وارسی نشده
  است.

## لنگرهای مستند بازتولیدشده با عدد

- مثال `insMagnetometer`: فیلتر مغناطیس‌سنج تنها 13
  حالت دارد و `stateinfo` آن `Orientation` در 1 تا 4 و
  `AngularVelocity` در 5 تا 7 و `GeomagneticVector` در
  8 تا 10 و `Magnetometer_Bias` در 11 تا 13 است؛ پس
  از `fuse` با `[27 -2 -16]` و نویز `diag([0.1 0.1
  0.1])` بردار ژئومغناطیسی نزدیک
  `[27.5550 -2.4168 -16.0849]` سند ماند و مؤلفهٔ نخست
  جهت نزدیک 0.9957 سند شد.
- مثال مستند `insEKF` با شتاب‌سنج و ژیروسکوپ و
  مغناطیس‌سنج و `insMotionPose`: حالت 28 عضوی با
  `GeomagneticVector` در 23 تا 25 و
  `Magnetometer_Bias` در 26 تا 28.
- مثال `accelparams`: `MeasurementRange` برابر 19.6 و
  `ConstantBias` اسکالر 0.49 به `[0.49 0.49 0.49]`
  بدل شد و خوانش ایستای `imuSensor` با همان پارامتر
  `[0.49 0.49 10.30]` شد؛ پیش‌فرض‌ها `Inf` و
  `[0 0 0]` و `diag([100 100 100])` است.
- `tunerconfig` پیش‌فرض: `StepForward` برابر 1.1 و
  `StepBackward` برابر 0.5 و `MaxIterations` برابر 20
  و `ObjectiveLimit` برابر 0.1؛ `tunernoise` فیلتر
  پیش‌فرض میدان‌های `AccelerometerNoise` و
  `GyroscopeNoise` دارد.
- `estimateStates` روی 40 نمونهٔ ایستای شتاب‌سنج و
  ژیروسکوپ: خروجی و هموارشده هر دو 40 سطر و جهت پایانی
  نزدیک همانی؛ `tune` با دو تکرار روی همان داده
  نویز تنظیم‌شدهٔ مثبت برگرداند.
- `insSensor` پیش‌فرض: `Seed` برابر 67 و
  `RandomStream` برابر `'Global stream'`.

## شمارها و شاهد

- نام تازه: **+9** (`estimateStates` و `tune` و
  `tunernoise` و `tunerconfig` و `accelparams` و
  `gyroparams` و `magparams` و `statecovparts` و
  `isLocked`)؛ override: **17**.
- نگهبان `test_compat553.py`: **12 تست، سبز، 2
  expectedFailure** (پین‌های D2 و فراخوانی مستقیم D1).
- فاز گام ۵۵۰ دوباره: **222 کیس، 48,657 عنصر، 0
  ناهمخوانی**؛ نگهبانش 11 تست سبز با 1 expectedFailure
  (فقط D2). در `test_fuzz550.py` پین‌های D1 و D3 تا
  D7 برداشته شد.
- نگهبان‌های گام ۵۴۵ و ۵۴۹ نیز سبز ماندند (32 تست، 3
  expectedFailure).
- مثال help هر 9 نام تازه اجرا شد: بی‌خطا.

فایل‌ها: `ext_compat553.py` و `test_compat553.py` و
`compat553-fa.md` ساخته شد و `test_fuzz550.py` فقط در
برداشتن پین‌ها ویرایش شد. کامیت نشد.
