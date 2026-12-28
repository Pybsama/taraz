# گام ۵۵۴ — هستهٔ UAV Toolbox (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، هستهٔ UAV Toolbox، در تراز پوشش نیافته
بود: هیچ‌یک از شش نام `uavScenario` و `uavPlatform` و
`uavSensor` و `uavWaypointFollower` و `multirotor` و
`fixedwing` در آغاز لاین builtin نبود و با `mr.BUILTINS` و
`exist` وارسی شد. شمار builtin در آغاز لاین ۴٬۲۷۹ بود و با
سهم این لاین هجده نام افزوده شد (هفده نام مستند و نام
داخلی اجرای `step554`)؛ پیش از سهم لاین‌های موازی همان
اجرا. نام‌های `gpsSensor` و `insSensor` از گام ۵۵۰ و
`derivative` و `read` و `move` از پیش builtin بودند و
override نشدند. نام `fixedWing` با W بزرگ سند رسمی ندارد و
صورت مستند `fixedwing` است؛ همان ساخته شد.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `uavScenario` با `UpdateRate` و
`StopTime` و `ReferenceLocation` و `CurrentTime` و حلقهٔ
`setup` و `advance` و `addMesh(scene,type,geometry,color)`
با گونه‌های `polygon` و `cylinder` و `surface` و
`terrain` و `buildings` و `custom` و مثال مستند نرخ ۲ و
مکان مرجع `[75 -46 0]` و مش چندضلعی ساختمان؛
`uavPlatform(name,scene)` با `StartTime` و
`InitialPosition` و `InitialOrientation` کواترنیون
`[w x y z]` و `InitialVelocity` و `InitialAcceleration` و
`InitialAngularVelocity` و `ReferenceFrame` و حسگرهای
`gpsSensor` و `insSensor` و `uavLidarPointCloudGenerator`
و بادهای `uavWindSteady` و `uavWindGust` و
`uavWindTurbulence` با `addWind` و `windVelocity`؛
`uavSensor(name,platform,model)` با `MountingLocation` و
`MountingAngles` به صورت `[z y x]` درجه و `UpdateRate`
از مدل؛ `uavWaypointFollower` با `UAVType` از
`"fixed-wing"` یا `"multirotor"` و `StartFrom` از
`"first"` یا `"closest"` و `Waypoints` ماتریس n-by-3 در
NED و `YawAngles` در ‎(-pi,pi]‎ و `TransitionRadius`
مثبت و `MinLookaheadDistance` مثبت و `InterpolateYaw` و
خروجی `[lookaheadPoint,desiredCourse,desiredYaw,
lookaheadDistFlag,crossTrackError,status,waypointIndex]`
با course و yaw در ‎(-pi,pi]‎ و برابری‌شان برای
fixed-wing و مثال مستند نقاط `[0 0 -5; 0 20 -5; 20 20 -5]`
با شعاع گذار ۱؛ `multirotor` با `Configuration` پیش‌فرض
`PDRoll` و `PDPitch` برابر `[3402.97 116.67]` و
`PYawRate` برابر 1950 و `PThrust` برابر 3900 و `Mass`
برابر 0.1 کیلوگرم و `Type` برابر `'MultirotorGuidance'`
و حالت سیزده‌عضوی NED با roll در ردیف نهم و مثال مستند
حالت `[3;2;1]` و فرمان `Roll` برابر pi/12 و `Thrust`
برابر ۱؛ `fixedwing` با `PDRoll` همان و `PHeight` برابر
3.9 و `PFlightPathAngle` برابر 39 و `PAirspeed` برابر
0.39 و `FlightPathAngleLimits` برابر `[-pi/2 pi/2]` و
`Type` برابر `'FixedWingGuidance'` و حالت هشت‌عضوی با
airspeed در عضو چهارم و roll در ردیف هفتم و مثال مستند
سرعت ۵ و `RollAngle` برابر pi/12؛ `state` و `control` و
`environment` سازندهٔ حالت و فرمان و محیط مدل راهنمایی؛
`uavLidarPointCloudGenerator` با `UpdateRate` و
`MaxRange` و `RangeAccuracy` و `AzimuthResolution` و
`ElevationResolution` و `AzimuthLimits` و
`ElevationLimits` و `HasNoise` و `HasOrganizedOutput` و
مثال مستند وضوح سمتی 0.3324099 و حدود ارتفاعی `[-10 30]`
و برد ۱۰ و نرخ ۲؛ `uavWindSteady` با `Velocity` و مثال
`[3.5 3.5 0]` و `uavWindGust` با `GustAmplitude` و
`StartTime` و مثال دامنهٔ `[3.5 3.5 0]` و آغاز ۳۰. شیءها
ساختار خانه‌اند با میدان کلاس درونی `UAVClass554` و
جهش‌ها درجا روی همان شیء انجام می‌شود. لنگرهای مستند
عیناً در نگهبان سنجیده شدند: مثال دنبال‌کننده با نقطهٔ
پیش‌نگر `[0 6 -5]` و course برابر pi/2؛ مثال چندپروانه
با جرم و بهره‌های پیش‌فرض؛ مثال بال‌ثابت با سرعت ۵؛ مثال
صحنه و سکو و لیدار با نرخ ۲ و گام زمانی 0.5؛ و مثال باد
پایدار و تندباد. ثبت ماژول با glob خودکار `ext_*.py` در
`mr.py` است؛ `mr.py` و `PHASES-fa.md` و `DOCS-fa.md` دست
نخوردند.

شاهد، فازینگ بذردار سه‌بذری (554554 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است: ۵۷۶ کیس
و ۶٬۰۹۰ عنصر و ناهمخوانی از ۶٬۰۹۰ (نبود نام) به صفر،
به‌علاوهٔ ۲۵ کیس ورودی نامعتبر قیدشکن. بخش‌ها در هر بذر:
۳۰ کیس دنبال‌کنندهٔ نقاط مسیر با نقاط و موقعیت تصادفی در
برابر هندسهٔ دایره و خط و قاعدهٔ گذار شعاع و ابرصفحه؛
۶۰ کیس مشتق چندپروانه در برابر فرم بسته با چرخش SciPy؛
۶۰ کیس مشتق بال‌ثابت با باد تصادفی در برابر فرم بسته؛
۱۲ کیس پیش‌برد صحنه با شتاب ثابت در برابر سینماتیک
تحلیلی؛ ۱۲ کیس جمع باد پایدار اینرسی و تندباد قاب بدنه
در برابر چرخش SciPy؛ و ۱۸ کیس پرتوافکنی لیدار در برابر
برد تحلیلی دیوار جعبه‌ای چندضلعی و استوانه. دوازده نام
بی‌سند رد شد و `exist` صفر می‌دهند: `uavCamera` و
`uavGPS` و `uavIMU` و `uavINS` و `uavRateController` و
`uavSensorModel` و `uavController` و `quadrotorModel` و
`droneScenario` و `uavPathFollower` و `windModel` و
`gustModel`. نگهبان `test_fuzz554.py` یازده تست دارد:
چهار گذر و هفت شکست مورد انتظار. مثال راهنمای هر هجده
نام خودبسنده اجرا شد.

## کاتالوگ انحراف‌ها

- D1: فراخوانی مستقیم شیء سیستمی دنبال‌کننده
  (`wf(pose,lookahead)`) و دیسپچ `step(obj,...)` ساخته
  نشده است؛ فراخوانی ساختار در مفسر نمایه‌سازی است و لاین
  فاز نام موجود `step` را نمی‌تواند بازتعریف کند (ترتیب
  بارگذاری `ext_compat` پس از `ext_fuzz` است). اجرا با
  نام داخلی `step554` انجام می‌شود تا لاین compat بعدی
  دیسپچ `step` را بنشاند. نگهبان دارد.
- D2: سازندهٔ بی‌پرانتز سند (`scene = uavScenario` و
  `model = multirotor`) ساخته نشده است؛ صورت پرانتزی کار
  می‌کند. نگهبان دارد.
- D3: دیسپچ `derivative(model,s,u,e)` و `read(platform)`
  و `move` و `class` برای کلاس‌های این لاین ساخته نشده
  است؛ `derivative` و `read` و `move` موجود گام‌های
  پیشین دیسپچ UAV ندارند و لاین فاز نمی‌تواند بازتعریفشان
  کند. مشتق راهنمایی و حرکت سکو با `step554` انجام
  می‌شود. نگهبان دارد.
- D4: `uavMission` و `addTakeoff` و `addWaypoint` و
  `addLand` و `waypointTrajectory` و
  `polynomialTrajectory` و `multirotorMissionParser` و
  `fixedwingMissionParser` و مسیر `Trajectory` سکو ساخته
  نشده است. نگهبان دارد.
- D5: مش‌های `terrain` و `buildings` و `custom` و
  `unreal scene` در `addMesh` و `uavWindTurbulence` با
  طیف فون‌کارمان ساخته نشده است؛ دادهٔ بیرونی و جعبه‌ابزار
  هوافضا می‌خواهد. نگهبان دارد.
- D6: شیء ساختار خانه است: نام مستعار با انتساب
  (`g = scene`) جهش handle را کامل نمی‌بیند،
  `class(scene)` برابر `'struct'` است نه `'uavScenario'`
  و ویژگی‌های فقط‌خواندنی سند از انتساب مستقیم محافظت
  نمی‌شوند. نگهبان دارد.
- D7: `updateSensors` و `show3D` و `addGeoFence` و
  `checkPermission` و `updateMesh` و `terrainHeight` و
  `windAngularRate` و `removeWind` ساخته نشده است؛
  خوانش لیدار با `step554(sensor)` انجام می‌شود. نگهبان
  دارد.
- D8 (بی‌نگهبان، صادقانه): چند پیش‌فرض در متن
  صفحه‌های خوانده‌شده نیامد و وریفای نشده‌اند:
  `UpdateRate` صحنه (100) و `StopTime` بی‌نهایت و
  `HistoryBufferSize`؛ `ReferenceFrame` پیش‌فرض سکو
  (`'ENU'`)؛ `UAVType` دنبال‌کننده (`'fixed-wing'`) و
  `Waypoints` و `TransitionRadius` برابر 10 و
  `MinLookaheadDistance` برابر 1؛ پیش‌فرض‌های لیدار از
  مدل هم‌خانوادهٔ `robotLidarPointCloudGenerator` گرفته
  شد (نرخ 10، برد 120، دقت برد 0.002، وضوح سمتی 0.16،
  وضوح ارتفاعی 1.25، حدود سمتی `[-180 180]` و ارتفاعی
  `[-20 20]`)؛ و `Gravity` محیط 9.8. معادله‌های تصویری
  سند راهنمایی در متن خوانده‌شده نبود: مشتق چندپروانه با
  شتاب گرانش منهای رانش بر جرم در راستای ‎-zb‎ و کنترل
  PD غلتش و گام و P نرخ یاو و رانش، و مشتق بال‌ثابت با
  گردش هماهنگ `g/Va*tan(phi)` و کنترل ارتفاع از راه
  زاویهٔ مسیر پرواز محدود به `FlightPathAngleLimits`
  پیاده شد و عضو هشتم حالت بال‌ثابت نرخ غلتش گرفته شد؛
  میدان‌های فرمان فراتر از مثال سند (`Pitch` و `YawRate`
  چندپروانه، `Height` بال‌ثابت) حدس مستندنما هستند.
  شکل تندباد میان آغاز و پایان کسینوسی
  `0.5*(1-cos(2*pi*phase))` و بی‌پایان پله‌ای گرفته شد و
  قاب پیش‌فرض باد پایدار اینرسی و تندباد بدنه است. نقطهٔ
  پیش‌نگر روی قطعهٔ میانی به انتهای قطعه محدود و روی
  قطعهٔ پایانی آزاد است و گذار با شعاع یا ابرصفحهٔ نقطهٔ
  بعدی انجام می‌شود. پرتوافکنی لیدار فقط مش‌های
  چندضلعی و استوانه را می‌بیند، نویز `HasNoise` اعمال
  نمی‌شود و خروجی سازمان‌یافته ساخته نشده است. پیش‌برد
  صحنه سینماتیک شتاب ثابت است و سکوی دارای `StartTime`
  تا رسیدن زمان ثابت می‌ماند. برابری عددی با MATLAB
  زنده وارسی نشده است.
