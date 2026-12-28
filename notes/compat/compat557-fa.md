# گام ۵۵۷ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ UAV Toolbox گام ۵۵۴

قراردادها و مثال‌ها از صفحه‌های رسمی MathWorks خوانده شد.
همهٔ کار در `ext_compat557.py` است؛ `mr.py` دست نخورده.
ثبت با glob خودکار `ext_*.py` و overrideها برای
حالت‌های غیر UAV به پیاده‌سازی پیشین واگذار می‌کنند.

## حکم هر نقص

- **D1 نیمه‌بسته، پین برداشته شد:** دیسپچ
  `step(wf,pose,lookahead)` با هفت خروجی مستند و
  `reset` و `release` و `isLocked` دنبال‌کننده نشست.
  ماندهٔ برچسب‌خورده: فراخوانی مستقیم
  `wf(pose,lookahead)` در مفسر نمایه‌سازی ساختار است و
  بدون تغییر `mr.py` ممکن نیست؛ پینش در نگهبان این گام
  است.
- **D2 پین ماند:** سازندهٔ بی‌پرانتز (`scene =
  uavScenario` و `model = multirotor`) بدون تغییر
  `mr.py` ممکن نیست.
- **D3 نیمه‌بسته، پین برداشته شد:** `derivative` برای
  `multirotor` و `fixedwing` و `read` و `move` برای
  `uavPlatform` با بردار حرکت شانزده‌عضوی مستند
  `[position velocity acceleration orientation
  angularVelocity]` و `read` برای `uavSensor` و
  `class` کار می‌کند. مانده: `lla` خروجی دوم `read`
  با تقریب تخت‌زمین از `ReferenceLocation` است و
  برابری با MATLAB زنده وارسی نشده است.
- **D4 نیمه‌بسته، پین برداشته شد:** `uavMission` و
  `addTakeoff` و `addWaypoint` و `addLand` و
  `addChangeSpeed` و `addLoiter` و `addHover` و
  `waypointTrajectory` و `polynomialTrajectory` و
  `multirotorMissionParser` و
  `fixedwingMissionParser` و `parse` و `lookupPose` و
  `multirotorFlightTrajectory` و
  `fixedwingFlightTrajectory` و مسیر `Trajectory`
  سکو ساخته شد. مانده‌های برچسب‌خورده: درون‌یابی
  `waypointTrajectory` هرمیتی مکعبی این پیاده‌سازی است
  نه اسپلاین سند؛ `parse` تقریب هندسی سرعت ثابت است
  نه مسیر چندجمله‌ای درجهٔ نه سند؛ پیش‌فرض‌های
  پارسرها و `Speed` و `Frame` مأموریت در صفحه‌های
  خوانده‌شده نیامد و انتخاب این پیاده‌سازی است؛
  `PlanFile` مأموریت ساخته نشد.
- **D5 نیمه‌بسته، پین ماند:** مش `custom` با
  `{vertices,faces}` و پرتوافکنی مثلثی لیدار و
  `uavWindTurbulence` با ویژگی‌های مستند و `addWind`
  و سهم باد آن ساخته شد. مانده: `terrain` و
  `buildings` و `unreal scene` دادهٔ بیرونی می‌خواهد
  و ساخته نشد، از این رو پین فاز گام ۵۵۴ برای آن ماند
  و پینش در نگهبان این گام نیز هست؛ تلاطم فیلتر
  شکل‌دهندهٔ فون‌کارمان سند نیست و نویز پالودهٔ
  بذردار این پیاده‌سازی است و برابری آماری با MATLAB
  وارسی نشده است.
- **D6 نیمه‌بسته، پین برداشته شد:** نام مستعار جهش را
  می‌بیند و `class` و `isa` و `isobject` و
  `fieldnames` و `properties` و `disp` و `copy` برای
  شیءهای UAV درست شد. مانده: حفاظت ویژگی‌های
  فقط‌خواندنی و انتساب ویژگی از راه alias در مفسر
  ممکن نیست.
- **D7 نیمه‌بسته، پین برداشته شد:** `updateSensors` و
  `show3D` و `addGeoFence` و `checkPermission` و
  `updateMesh` و `terrainHeight` و
  `windAngularRate` و `removeWind` و `windDetails`
  ساخته شد. مانده: `show3D` گرافیک واقعی نمی‌کشد و
  دستهٔ ساختاری برمی‌گرداند؛ `terrainHeight` بدون مش
  terrain صفر است و از مش‌های `polygon` و `cylinder`
  و `surface` و `custom` بلندترین سطح را می‌گیرد؛
  خوانش `gps` و `ins` در `updateSensors` شکل خروجی
  سند را ندارد.
- **D8 جزئی، بی‌پین:** `TransitionRadius` برابر 10 و
  `UAVType` برابر `fixed-wing` و `StartFrom` برابر
  `first` از صفحهٔ بلوک Waypoint Follower و
  `SampleRate` مسیر برابر 100 و `ReferenceFrame`
  مسیر برابر `NED` و `Gravity` برابر 9.8 از سند
  وریفای شد. پیش‌فرض‌های صحنه و سکو و لیدار و
  `MinLookaheadDistance` در صفحه‌های خوانده‌شده
  نیامد و برچسب‌خورده سر جایشان‌اند و حدس زده نشدند؛
  برابری عددی با MATLAB زنده وارسی نشده است.

## لنگرهای مستند بازتولیدشده با عدد

- مثال دنبال‌کنندهٔ نقاط مسیر با `step`: نقطهٔ
  پیش‌نگر `[0 6 -5]` و course و yaw برابر pi/2 و
  شاخص قطعه `[1; 2]`.
- مثال `multirotor` با `derivative`: مشتق ردیف ششم
  9.8 و ردیف دهم `3402.97*pi/12` و ردیف سیزدهم 3900.
- مثال `uavMission` با `Frame` برابر `LocalENU` و
  `HomeLocation` برابر `[0 0 0]` و `InitialYaw`
  برابر 0 و `Speed` برابر 5 و `NumMissionItems`
  برابر 0؛ پس از اقلام مثال سند شمار اقلام 9 شد و
  `parse` چندپروانه نقطهٔ برخاست را در NED با z برابر
  ‎-20 و نقطهٔ `[10 0 30]` را `[0 10 -30]` داد.
- مثال پارسرها: `multirotorMissionParser` با
  `TransitionRadius` برابر 2 و `TakeoffSpeed` برابر
  2 و `fixedwingMissionParser` با `TransitionRadius`
  برابر 15 و `TakeoffPitch` برابر 10.
- مش `custom` دیوار x برابر 5: لیدار 13 پرتو زد و
  مختصات x همهٔ نقاط 5 شد.
- ژئوفنس چندضلعی با permission نادرست: موقعیت درون
  `[0 0 10]` نامجاز و بیرون `[20 0 10]` مجاز شد.
- مسیر `waypointTrajectory` از `[0 0 0]` تا
  `[10 0 0]` در 2 ثانیه: `lookupPose` در زمان 1
  نقطهٔ `[5 0 0]` و بیرون عمر مسیر NaN داد و سکوی
  دارای `Trajectory` پس از دو گام نرخ 2 به `[5 0 0]`
  رسید.

## شمارها و شاهد

- نام تازه: **+25** (`uavMission` و `addTakeoff` و
  `addWaypoint` و `addLand` و `addChangeSpeed` و
  `addLoiter` و `addHover` و `waypointTrajectory` و
  `polynomialTrajectory` و `lookupPose` و
  `multirotorMissionParser` و
  `fixedwingMissionParser` و `parse` و
  `multirotorFlightTrajectory` و
  `fixedwingFlightTrajectory` و `uavWindTurbulence` و
  `updateSensors` و `show3D` و `addGeoFence` و
  `checkPermission` و `updateMesh` و `terrainHeight`
  و `windAngularRate` و `removeWind` و
  `windDetails`)؛ override: **21**.
- نگهبان `test_compat557.py`: **13 تست، سبز، 3
  expectedFailure** (پین‌های D2 و فراخوانی مستقیم D1
  و terrain بیرونی D5).
- فاز گام ۵۵۴ دوباره: **576 کیس، 6,090 عنصر، 0
  ناهمخوانی** (پیش از این گام نیز 0 بود؛ نگهبانش 11
  تست سبز با 2 expectedFailure). در
  `test_fuzz554.py` پین‌های D1 و D3 و D4 و D6 و D7
  برداشته شد و پین‌های D2 و D5 ماند.
- نگهبان‌های گام ۵۵۳ و فاز ۵۵۰ نیز سبز ماندند (24
  تست، 3 expectedFailure؛ فاز 48,657 عنصر و 0
  ناهمخوانی).
- مثال help هر 25 نام تازه اجرا شد: بی‌خطا.

فایل‌ها: `ext_compat557.py` و `test_compat557.py` و
`compat557-fa.md` ساخته شد و `test_fuzz554.py` فقط در
برداشتن پین‌ها ویرایش شد. کامیت نشد.
