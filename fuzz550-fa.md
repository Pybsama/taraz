# گام ۵۵۰ — هستهٔ INS/GPS/IMU همجوشی حسگر (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، هستهٔ INS/GPS/IMU همجوشی حسگر، در تراز
پوشش نیافته بود: هیچ‌یک از پنج نام `insEKF` و `gpsSensor`
و `imuSensor` و `insSensor` و `complementaryFilter` در
آغاز لاین builtin نبود و با `mr.BUILTINS` و `exist` وارسی
شد. شمار builtin در آغاز لاین ۴٬۲۵۴ بود و با سهم این لاین
شانزده نام افزوده شد (پنج نام خانواده، حسگرها و مدل‌های
`insAccelerometer` و `insGyroscope` و `insMagnetometer`
و `insGPS` و `insMotionOrientation` و `insMotionPose` و
`insOptions`، روش‌های `fuse` و `stateparts` و
`stateinfo`، و نام داخلی اجرای `step550`)؛ پیش از سهم
لاین‌های موازی همان اجرا. نام‌های `ahrsfilter` و
`imufilter` از پیش builtin بودند و کنار گذاشته شدند و
override نشدند. نام `gyrocal` سند رسمی MathWorks ندارد:
فهرست رسمی Sensor Models فقط `accelcal` و `magcal` و
`gyroparams` و `allanvar` را دارد و `gyrocal` در گام ۴۶۵
رد و پین شده بود؛ پس ساخته نشد و بازیابی بایاس ژیروسکوپ
از راه حالت `Gyroscope_Bias` فیلتر `insEKF` سنجیده شد.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `insEKF` پیش‌فرض شتاب‌سنج و
ژیروسکوپ با حرکت جهت‌تنها و `State` سیزده‌عضوی و
`SensorNames` برابر `{'Accelerometer' 'Gyroscope'}` و
`ReferenceFrame` پیش‌فرض `'NED'` و ساخت با حسگرهای
`ins*` و مدل‌های حرکت و `insOptions` و `fuse` و
`stateparts` و `stateinfo` و مثال مستند ژیروسکوپ و GPS
با نوزده حالت و قاب `'ENU'`؛ `gpsSensor` با `SampleRate`
پیش‌فرض 1 و `ReferenceLocation` پیش‌فرض `[0 0 0]` و
`PositionInputFormat` پیش‌فرض `'Local'` و
`HorizontalPositionAccuracy` پیش‌فرض 1.6 و
`VerticalPositionAccuracy` پیش‌فرض 3 و
`VelocityAccuracy` پیش‌فرض 0.1 و `DecayFactor` پیش‌فرض
0.999 و `Seed` پیش‌فرض 67 و خروجی
`[position,velocity,groundspeed,course]` با `course` در
[0,360] و شمال 360 و شرق 90 و مثال مستند Natick با
`[42.2825 -71.343 53.0352]`؛ `imuSensor` با `IMUType`
پیش‌فرض `'accel-gyro'` و `SampleRate` پیش‌فرض 100 و
`Temperature` پیش‌فرض 25 و `MagneticField` پیش‌فرض
`[27.5550 -2.4169 -16.0849]` و گرانش NED برابر
`[0 0 9.81]` و ENU برابر `[0 0 -9.81]` و خوانش
شتاب‌سنج منفی شتاب ورودی به‌علاوهٔ گرانش در قاب بدنه؛
`insSensor` با `MountingLocation` پیش‌فرض `[0 0 0]` و
`RollAccuracy` و `PitchAccuracy` پیش‌فرض 0.2 درجه و
`YawAccuracy` پیش‌فرض 1 و `PositionAccuracy` پیش‌فرض
`[1 1 1]` و `VelocityAccuracy` پیش‌فرض 0.05 و
`AccelerationAccuracy` و `AngularVelocityAccuracy`
پیش‌فرض 0 و `TimeInput` پیش‌فرض false و `HasGNSSFix`
پیش‌فرض true و `PositionErrorFactor` پیش‌فرض
`[0 0 0]` و خطای موقعیت بی‌GNSS برابر `0.5*alpha*t^2`؛
`complementaryFilter` با بهره‌های `AccelerometerGain` و
`MagnetometerGain` در [0,1] و `HasMagnetometer` و
`OrientationFormat` از `'quaternion'` یا
`'Rotation matrix'` و گرانش 9.81 و جهت آغازین هم‌قاب
مرجع و معنای بهرهٔ صفر و یک از سند. شیءها ساختار خانه‌اند
با میدان کلاس درونی `FusionClass550` و جهش‌ها درجا روی
همان شیء انجام می‌شود. لنگرهای مستند عیناً در نگهبان
سنجیده شدند: `insEKF` پیش‌فرض با سیزده حالت و شاخص‌های
`stateinfo` و مثال ژیروسکوپ و GPS نوزده‌حالتهٔ ENU؛
مثال Natick در `gpsSensor` با نویز صفر؛ پیش‌فرض‌های
`imuSensor` و میدان مغناطیسی؛ رانش بی‌GNSS در
`insSensor` با `0.5*[0.1 0.2 0.3]*100`؛ و بهرهٔ صفر
`complementaryFilter` با جهت همانی. ثبت ماژول با glob
خودکار `ext_*.py` در `mr.py` است؛ `mr.py` و
`PHASES-fa.md` و `DOCS-fa.md` دست نخوردند.

شاهد، فازینگ بذردار سه‌بذری (550550 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است: ۲۲۲ کیس
و ۴۸٬۶۵۷ عنصر و ناهمخوانی از ۴۸٬۶۵۷ (نبود نام) به صفر،
به‌علاوهٔ ۲۴ کیس ورودی نامعتبر قیدشکن. بخش‌ها در هر بذر:
۱۵ کیس `imuSensor` با جهت و شتاب و سرعت زاویه‌ای تصادفی
در هر دو قاب NED و ENU در برابر سینماتیک کواترنیون
SciPy؛ ۱۵ کیس `gpsSensor` بی‌نویز در برابر تبدیل مستقل
ECEF و WGS84؛ ۱۲ کیس بهرهٔ صفر `complementaryFilter`
در برابر چرخش محور-زاویهٔ تحلیلی و ۸ کیس همگرایی بهرهٔ
شتاب‌سنج به شیب ایستای معلوم؛ ۱۰ کیس `insSensor`
بی‌خطا با نصب و رانش بی‌GNSS در برابر مرجع SciPy؛ ۸ کیس
همگرایی ایستای IMU در `insEKF` به جهت و بایاس
ژیروسکوپ معلوم؛ و ۶ کیس همگرایی GPS و ژیروسکوپ به
موقعیت NED معلوم. دوازده نام بی‌سند رد شد و `exist` صفر
می‌دهند: `gyrocal` و `insFilterEKF` و `gpsModel` و
`imuModel` و `insGNSS` و `complementaryFusion` و
`insState` و `fuseGPS` و `fuseIMU` و `statePart` و
`getState` و `predictState`. نگهبان `test_fuzz550.py`
یازده تست دارد: چهار گذر و هفت شکست مورد انتظار. مثال
راهنمای هر شانزده نام خودبسنده اجرا شد.

## کاتالوگ انحراف‌ها

- D1: فراخوانی مستقیم شیء سیستمی (`imu(acc,angVel)`) و
  دیسپچ `step(obj,...)` ساخته نشده است؛ فراخوانی ساختار
  در مفسر نمایه‌سازی است و لاین فاز نام موجود `step` را
  نمی‌تواند بازتعریف کند (ترتیب بارگذاری `ext_compat`
  پس از `ext_fuzz` است). اجرا با نام داخلی `step550`
  انجام می‌شود تا لاین compat بعدی دیسپچ `step` را
  بنشاند. نگهبان دارد.
- D2: سازندهٔ بی‌پرانتز سند (`filt = insEKF`) ساخته
  نشده است؛ صورت پرانتزی کار می‌کند. نگهبان دارد.
- D3: دیسپچ `predict` و `correct` و `residual` و
  `reset` و `release` و `clone` و `class` برای
  کلاس‌های این لاین ساخته نشده است؛ پیش‌بینی `insEKF`
  با `step550(filt,dt)` و همجوشی با `fuse` مستند انجام
  می‌شود. نگهبان دارد.
- D4: `estimateStates` و `tune` و `tunernoise` و
  `tunerconfig` و حسگر و مدل حرکت سفارشی با ارث‌بری از
  `positioning.INSSensorModel` ساخته نشده است. نگهبان
  دارد.
- D5: شیءهای پارامتر `accelparams` و `gyroparams` و
  `magparams` و `loadimupart` ساخته نشده است؛ پارامترها
  ساختار میدان‌های `imuSensor`‌اند و انتساب تو در تو
  (`imu.Gyroscope.ConstantBias`) کار می‌کند. نگهبان
  دارد.
- D6: شیء ساختار خانه است: نام مستعار با انتساب
  (`g = filt`) جهش handle را کامل نمی‌بیند،
  `class(filt)` برابر `'struct'` است نه `'insEKF'` و
  ویژگی‌های فقط‌خواندنی سند از انتساب مستقیم محافظت
  نمی‌شوند. نگهبان دارد.
- D7: اندازهٔ حالت مثال مستند شتاب‌سنج و ژیروسکوپ و
  مغناطیس‌سنج با `insMotionPose` در سند 28 است و این
  پیاده‌سازی 25 می‌دهد (جهت و سرعت زاویه‌ای و موقعیت و
  سرعت و شتاب و سه بایاس)؛ سه حالت افزودهٔ سند از متن
  خوانده‌شده روشن نشد. اندازه‌های 13 و 19 و 22 با سند
  می‌خوانند. نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): چند پیش‌فرض در متن
  صفحه‌های خوانده‌شده نیامد و وریفای نشده‌اند:
  `SampleRate` و بهره‌های `complementaryFilter`
  (100 و 0.01 و 0.01) و `HasMagnetometer` درست و
  `OrientationFormat` برابر `'quaternion'`؛
  `StateCovariance` و `AdditiveProcessNoise` آغازین
  `insEKF`؛ و `Seed` شیء `insSensor` برابر 67.
  بازگشت نویز موقعیت `gpsSensor` خودهمبستهٔ مرتبهٔ یک
  با واریانس ایستای دقت است و فرمول دقیق سند خوانده
  نشد؛ جریان تصادفی همیشه با بذر شیء است و
  `'Global stream'` مشترک نیست. چگالی نویز `imuSensor`
  با انحراف `NoiseDensity*sqrt(SampleRate)` گرفته شد و
  فرمول‌های تصویری الگوریتم (ناپایداری بایاس و گام
  تصادفی) ساخته نشده‌اند؛ گرانش 9.81 است هرچند بخش
  الگوریتم سند 9.8 می‌نویسد. مرجع میدان مغناطیسی
  `complementaryFilter` از نخستین خوانش و مؤلفهٔ افقی
  آن ساخته می‌شود و حذف بایاس ژیروسکوپ در خروجی سرعت
  زاویه‌ای مدل نشده است. `MountingLocation` در
  `insSensor` با چرخش بدنه به قاب محلی برده می‌شود و
  زمان رانش بی‌GNSS همان `simTime` است، نه زمان سپری
  از قطع. ژاکوبین `insEKF` عددی است و نویز اسکالر
  `fuse` واریانس قطری گرفته شد. `fuse` نام روش مستند
  `insEKF` است و ساخته شد، هرچند در گام ۴۶۵ بی‌سند
  پنداشته و در `test_compat465.py` پین شده بود؛ آن پین
  با این گام می‌شکند و به‌روزرسانی‌اش با هماهنگ‌کننده
  است. برابری عددی با MATLAB زنده وارسی نشده است.
