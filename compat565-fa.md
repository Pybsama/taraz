# گام ۵۶۵ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ Automated Driving Toolbox گام ۵۶۲

لاین ۱ (سازگاری). قراردادها پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `advance(scenario)` یک گام `SampleTime`
پیش می‌رود و با گذشتن زمان از `StopTime` یا رسیدن بازیگری به
پایان مسیرش می‌ایستد؛ `record(scenario)` و `state(actor)` و
`chasePlot(actor)`؛ ویژگی رنگ بازیگر `PlotColor` است و `Mesh`
و `RCSPattern` و `RCSAzimuthAngles` برابر `[-180 180]` و
`RCSElevationAngles` برابر `[-90 90]`؛ `smoothTrajectory` با
`TimeOfArrival` و `Course` و `Yaw` با NaN بی‌قید و `Jerk`
دست‌کم 0.1 و `MotionDirection` و `ReferenceSteerPosition`؛
`vehicleCostmap(mapWidth,mapLength[,costVal])` و
`vehicleCostmap(occMap)` و هزینهٔ پیش‌فرض 0.425 و `MapSize`
برابر `[nrows ncols]` و `MapExtent` برابر
`[xmin xmax ymin ymax]` (مثال سند:
`vehicleCostmap(10,20,0.5,'CellSize',0.5)` با `MapSize` برابر
`[40 20]` و `MapExtent` برابر `[0 10 0 20]`) و
`getCosts(costmap)` ماتریس کامل و صورت `grid` در سند نیست؛
`pathPlannerRRT` و `plan` با ژست درجه‌ای؛
`compositeLaneSpec` و `laneSpecConnector`؛ `parkingLot` و
`parkingSpace` با `Width` پیش‌فرض 2.6 و `Length` پیش‌فرض 5.5
و `Angle` پیش‌فرض 90 و `insertParkingSpaces` با یکی از
`Edge` یا `Position`؛ مولدهای تشخیص
`visionDetectionGenerator` و `drivingRadarDataGenerator` و
`ultrasonicDetectionGenerator` با `addSensors` و
`targetPoses(scenario,sensorIndex)`؛ `roadNetwork` برای
OpenDRIVE و OpenStreetMap و `export` برای OpenDRIVE و
OpenSCENARIO. نام‌های بی‌سند (`visionSensor` و `radarSensor`
و `ultrasonicSensor` و نام‌های ردشدهٔ گام ۵۶۲) همچنان رد
می‌شوند و `exist` آن‌ها صفر است.

## حکم هر نقص

- **D1 بسته.** قلاب انتساب (`_HANDLE_STRUCT_ASSIGN_HOOK` با
  زنجیرهٔ قلاب پیشین) انتساب ویژگی بازیگر و سناریو و ابعاد
  خودرو و نقشهٔ هزینه و حسگر و پارکینگ را به حالت مشترک
  می‌نویسد و همهٔ نسخه‌های ثبت‌شدهٔ همان شیء و عکس
  `scenario.Actors` را بی‌درنگ همگام می‌کند؛ انتساب از راه
  `sc.Actors(1).Position` نیز همان بازیگر را جابه‌جا می‌کند.
  ویژگی‌های خواندنی سند (`IsRunning` و `Actors` و `Barriers`
  و `ParkingLots` و `ActorID` و `CellSize` و `MapSize` و
  `MapExtent`) و نام ناشناخته خطا می‌دهند و ناوردایی
  `Length = Wheelbase + FrontOverhang + RearOverhang` در
  انتساب هر چهار ویژگی نگه داشته می‌شود.
- **D2 بسته.** `class` نام مستند می‌دهد
  (`driving.scenario.Vehicle` و `driving.scenario.Actor` و
  `driving.scenario.Barrier` و `driving.scenario.ParkingLot`
  و برای نشانه `SolidMarking` و `DashedMarking` و
  `CompoundMarking`) و `isa` کلاس مستند و `handle` و
  `isobject` و `fieldnames` و `properties` و `methods` و
  `disp` و `copy` و `get` و `set` برای شیءهای این خانواده
  کار می‌کند و جهش از راه alias دیده می‌شود. ماندهٔ برچسب:
  رونوشت بازیگر به سناریوی اصلی اشاره می‌کند و معنای کامل
  رونوشتِ مالک‌دار MATLAB مدل نشده است.
- **D3 بسته.** `advance` روی `drivingScenario` گام می‌زند،
  `IsRunning` را نگه می‌دارد، با گذشتن از `StopTime` یا
  رسیدن به پایان مسیر می‌ایستد و پس از ایستادن فراخوان
  دوباره زمان را پیش نمی‌برد؛ صورت صحنهٔ پهپاد به
  پیاده‌سازی گام ۵۵۷ واگذار می‌شود. `record(scenario)` از
  آغاز تا پایان اجرا ثبت می‌کند و `state(actor)` حالت زمینی
  (`Position` و `Velocity` و `Acceleration` و جهت) می‌دهد.
- **D4 نیمه.** سه مولد تشخیص مستند با پیش‌فرض‌های سند و
  فراخوان سیستمی `sensor(poses,time)` (از قلاب
  `_STRUCT_CALL_HOOK`) و `addSensors` و
  `targetPoses(scenario,sensorIndex)` با پالایش میدان دید و
  برد و `chasePlot` و `roadNetwork` برای زیرمجموعهٔ
  OpenDRIVE (هندسهٔ خطی planView و عرض خط‌ها) و
  OpenStreetMap (راه‌های highway با تبدیل تقریبی
  هم‌فاصلهٔ عرض جغرافیایی) و `export` برای زیرمجموعهٔ
  OpenDRIVE و OpenSCENARIO (با فایل جادهٔ همراه) ساخته شد و
  رفت‌وبرگشت export و roadNetwork در تست شاهد دارد.
  مانده با پین: `drivingScenarioDesigner` برنامهٔ گرافیکی
  است و جعل نشد؛ `lidarPointCloudGenerator` ساخته نشد؛
  `HEREHDLiveMap` و `ZenrinJapanMap` خدمت وب با اعتبارنامه
  است و خطای صادقانه می‌دهد؛ نویز و انسداد و احتمال تشخیص
  حسگرها مدل نشده و تشخیص‌ها ایده‌آل‌اند؛ وفاداری کامل
  قالب‌های OpenDRIVE و OpenSCENARIO ادعا نمی‌شود.
- **D5 نیمه.** `TimeOfArrival` (رسیدن دقیق در هر زمان) و
  `Course` و `Yaw` با NaN و اعتبارسنجی `Jerk` و
  `MotionDirection` (عددی و رشته‌ای) و
  `ReferenceSteerPosition` و `InitialHeading` ساخته شد و
  مثال وارونهٔ سند (سرعت `[3;0;-2;0]` و Yaw
  `[90 90 180 180]`) شاهد دارد. مانده با پین: نیم‌رخ
  jerk واقعی MathWorks ساخته نشد و هموارسازی smoothstep
  مکعبی گام ۵۶۲ ماند تا شاهد بذری آن نشکند؛ هندسهٔ
  `front-axle` کامل نیست و فقط اعتبارسنجی می‌شود.
- **D6 نیمه.** `getCosts(costmap)` ماتریس کامل و
  `vehicleCostmap(width,length[,costVal])` و صورت
  `occupancyMap` و هزینهٔ پیش‌فرض 0.425 و `MapSize` و
  `MapExtent` مستند و `pathPlannerRRT` (RRT* با بذر ثابت و
  بازسیم‌کشی) و `plan` با ژست درجه‌ای و
  `checkPathValidity` و `interpolate` روی مسیر ساخته شد؛
  صورت `grid` در سند نیست و با خطای روشن رد می‌شود.
  مانده با پین: کنترل‌کننده‌های جانبی و طولی Stanley بلوک
  سیمولینک‌اند و تابع MATLAB آن‌ها وارسی نشد و ساخته
  نشدند؛ اتصال Dubins و Reeds-Shepp تقریب خطی است و
  پیش‌فرض‌های برنامه‌ریز برچسب وارسی‌نشده دارد.
- **D7 نیمه.** `compositeLaneSpec` و `laneSpecConnector`
  (مخروط خطی با `Position` و `TaperLength` و پیش‌فرض
  کوچک‌ترِ 241 متر یا 75 درصد قطعه) در هندسهٔ مرزها و
  `currentLane` و رأس‌های خط‌کشی اثر دارد؛ بانکینگ در
  ارتفاع مرزها اعمال می‌شود (علامت آن برچسب وارسی‌نشده
  دارد) و صورت موقعیتی مستند
  `road(scenario,centers,lanes,bankingangle)` افزوده شد؛
  `parkingLot` و `parkingSpace` و `insertParkingSpaces`
  (لبه و شبکه با `Rows` و `Offset`) و
  `parkingLaneMarkingVertices` و قطعه‌بندی `barrier` با
  `SegmentLength` و `SegmentGap` و `RoadEdgeOffset` و
  `PlotColor` و `ClassID` ساخته شد. مانده: گروه جاده و
  تقاطع ساخته نشد و هندسهٔ دقیق مخروط و پیش‌فرض `Position`
  رابط وارسی نشده است.
- **D8 جزئی.** از سند وارسی و اصلاح شد: `MapSize` و
  `MapExtent` و آستانه‌های 0.2 و 0.65 و `CellSize`
  پیش‌فرض 1 و هزینهٔ پیش‌فرض 0.425 و `PlotColor` و کلاس
  نشانه‌ها و برخوردگیر پیش‌فرض تک‌دایره. ماندهٔ برچسب:
  عرض پیش‌فرض جاده 7.35 و سهم 0.15 نشانه در `RoadWidth` و
  `Length` و `Space` پیش‌فرض نشانهٔ خط‌چین 3 و 9 و ابعاد و
  `ClassID` پیش‌فرض بازیگر و مانع و شماره‌گذاری
  `currentLane` از چپ و صفر بیرون جاده و ظرف cell مرزها و
  وجه‌های چهارگوش خط‌کشی و `OriginOffset` و `RCSPattern`
  صفر و ردیف نخست نقشه در بالای y و هزینهٔ بیرون نقشه NaN
  و شعاع تورم نیم‌قطر قطعه و برخورد با فاصلهٔ مرکز سلول
  اشغال‌شده؛ برابری عددی با MATLAB زنده وارسی نشده است.

## شاهد عددی

- `test_compat565.py`: ۲۷ تست، ۲۲ گذر و ۵ پین
  `expectedFailure` (طراح و لیدار، HERE، نیم‌رخ jerk،
  front-axle، Stanley). فاز بذری با اوراکل مستقل: ۱۸۰
  مورد و ۲۳٬۹۶۹ عنصر و ناسازگاری از ۲۳٬۹۶۹ به ۰ (همگامی
  انتساب و زمان‌بندی advance، رسیدن‌های TimeOfArrival،
  پیش‌فرض‌های نقشهٔ هزینه، پالایش میدان دید حسگر، شمارش
  فضاهای پارک). مثال راهنمای هر ۱۶ نام تازه اجرا شد.
- `test_fuzz562.py`: ۱۳ تست، ۱۱ گذر و ۲ پین (طراح
  گرافیکی و کنترل‌کننده‌های Stanley)؛ فاز بذری ۵۴۰ مورد و
  ۵۱٬۰۲۰ عنصر و ناسازگاری ۰. پین‌های D1 و D2 و D3 و D5 و
  D7 برداشته شد و پین D4 و D6 به ماندهٔ صادقانه بازنویسی
  شد و انتظار `MapExtent` فاز به صورت مستند اصلاح شد.
- همسایه‌ها: `test_compat561` و `test_compat557` و
  `test_compat541` و `test_fuzz538` با هم ۵۰ تست و همه
  سبز (۶ پین پیشین).
- شمار توابع داخلی: پیش از این فایل ۴٬۴۰۴ و اکنون ۴٬۴۴۸؛
  سهم این فایل ۱۶ نام تازه است (`record` و سه مولد تشخیص
  و `addSensors` و `chasePlot` و `roadNetwork` و `export`
  و `compositeLaneSpec` و `laneSpecConnector` و
  `parkingLot` و `parkingSpace` و `insertParkingSpaces` و
  `parkingLaneMarkingVertices` و `pathPlannerRRT` و
  `checkPathValidity`) و ۳۹ بازنویسی روی نام موجود و باقی
  افزایش از لاین‌های موازی است.

## فایل‌ها

- ساخته شد: `ext_compat565.py` (۳٬۷۶۷ خط)،
  `test_compat565.py`، `compat565-fa.md`.
- ویرایش شد: `test_fuzz562.py` (برداشتن و بازنویسی پین‌ها
  و اصلاح انتظار `MapExtent` و سربرگ).
- `mr.py` دست نخورده است؛ هیچ قلابی افزوده نشد و دو قلاب
  موجود با زنجیرهٔ پیشین به کار رفت. `PHASES-fa.md` و
  `DOCS-fa.md` و `aot.py` و فایل لاین‌های دیگر دست نخورده
  است.
- کامیت نشد؛ هماهنگ‌کننده یکپارچه می‌کند.
