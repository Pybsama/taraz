# گام ۵۶۲ — هستهٔ Automated Driving Toolbox (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، هستهٔ Automated Driving Toolbox، در تراز
پوشش نیافته بود: هیچ‌یک از نام‌های `drivingScenario` و
`road` و `lanespec` و `laneMarking` و `laneType` و `actor`
و `vehicle` و `barrier` و `trajectory` و
`smoothTrajectory` و `restart` و `actorPoses` و
`actorProfiles` و `roadBoundaries` و `currentLane` و
`laneBoundaries` و `laneMarkingVertices` و `targetPoses` و
`targetOutlines` و `vehicleDimensions` و
`vehicleCostmap` و `inflationCollisionChecker` و
`checkFree` و `checkOccupied` و `getCosts` و `setCosts`
در آغاز لاین builtin نبود و با `mr.BUILTINS` و `exist`
وارسی شد؛ شمار builtin در آغاز لاین ۴٬۳۵۷ بود و با سهم
این لاین بیست‌وشش نام مستند افزوده شد، پیش از سهم
لاین‌های موازی همان اجرا. نام `advance` از گام ۵۵۷
اشغال است و override نشد (D3). Vehicle Network در گام
۵۵۸ و UAV و INS/GPS و Lidar و Robotics و Navigation
پیش‌تر پوشش یافته بودند.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `drivingScenario` با `SampleTime`
پیش‌فرض 0.01 و `StopTime` پیش‌فرض Inf و `GeoReference`
و مثال‌های `drivingScenario('SampleTime',0.1,'StopTime',
60)` و `road(scenario,[-10 0 0;45 -20 0])` و
`vehicle(scenario,'ClassID',1,'Position',[700 0 0],
'Length',3,'Width',2,'Height',1.6)` و
`actor(scenario,'ClassID',3,'Position',[706 376 0]',
'Length',2,'Width',0.45,'Height',1.5)` و
`barrier(scenario,road1,'RoadEdge','left')`؛ پیش‌فرض
خودرو Length برابر 4.7 و Width برابر 1.8 و Height
برابر 1.4 و Wheelbase برابر 2.8 و FrontOverhang برابر
0.9 و RearOverhang برابر 1 و Color برابر
[0 0.447 0.741]؛ `lanespec(numlanes)` با Width پیش‌فرض
3.6 و NumLanes اسکالر یا [NL NR] و نشانه به شمار N+1 و
گونه‌های Unmarked و Solid و Dashed و DoubleSolid و
DoubleDashed و SolidDashed و DashedSolid و خط جداکنندهٔ
زرد در جادهٔ دوطرفه و `laneMarking('Solid','Width',0.3)`
و `laneMarking('Dashed','Space',5)` و Width پیش‌فرض
نشانه 0.15؛ `laneType` با گونه‌های Driving و Border و
Restricted و Shoulder و Parking و رنگ‌های پیش‌فرض
[0.8 0.8 0.8] و [0.72 0.72 0.72] و [0.59 0.56 0.62] و
[0.59 0.59 0.59] و [0.28 0.28 0.28] و Strength پیش‌فرض
1 و مثال `laneType('Parking','Color',[1 0 0],'Strength',
0.1)` و RoadWidth جادهٔ چهارخطه برابر 14.55؛
`trajectory` و `smoothTrajectory` با سرعت پیش‌فرض 30 و
waittime و Yaw؛ `actorPoses` با میدان‌های ActorID و
Position و Velocity و Roll و Pitch و Yaw و
AngularVelocity و `actorProfiles` با ActorID و ClassID
و Length و Width و Height و OriginOffset و
MeshVertices و MeshFaces و RCSPattern و
RCSAzimuthAngles و RCSElevationAngles و شمول قطعه‌های
barrier در هر دو؛ `vehicleDimensions` با همان
پیش‌فرض‌ها و مثال موتور `vehicleDimensions(2.2,0.6,1.5,
'FrontOverhang',0.37,'RearOverhang',0.32,'Wheelbase',
1.51)` و ناوردای Length برابر Wheelbase+FrontOverhang+
RearOverhang؛ و `vehicleCostmap` با CellSize و
MapLocation و MapExtent و آستانه‌های Free و Occupied
(هزینهٔ بزرگ‌تر از OccupiedThreshold مانع و کوچک‌تر از
FreeThreshold آزاد) و `inflationCollisionChecker(dims,3)`
با تقریب دایره‌ای بدنه و `checkFree` و `checkOccupied`
و `getCosts` و `setCosts`. شیءها ساختار خانه‌اند با
میدان کلاس درونی `ADTClass562` و حالت مشترک در
`State562`؛ زمان سناریو از میدان `SimulationTime`
خوانده می‌شود و `restart` آن را صفر می‌کند؛ مسیر
قطعه‌ای با انتظار در نقطه‌ها و سرعت میانگین دو سر قطعه
و هموارسازی smoothstep در `smoothTrajectory` ارزیابی
می‌شود. لنگرهای مستند عیناً در نگهبان سنجیده شدند:
پیش‌فرض‌های سناریو و خودرو و ابعاد و مثال موتور؛
نشانه‌های پیش‌فرض جادهٔ [2 2] با DoubleSolid زرد در
میان؛ RoadWidth برابر 14.55؛ و دو فراخوان barrier که
دو قطعه در `actorPoses` می‌سازند. ثبت ماژول با glob
خودکار `ext_*.py` در `mr.py` است؛ `mr.py` و
`PHASES-fa.md` و `DOCS-fa.md` دست نخوردند.

شاهد، فازینگ بذردار سه‌بذری (562562 و 2718 و 42، در خود
نگهبان) در برابر مرجع تحلیلی جداگانه‌نوشته است:
۵۴۰ کیس و ۵۱٬۰۲۰ عنصر و ناهمخوانی از ۵۱٬۰۲۰
(نبود نام) به صفر، به‌علاوهٔ ۳۴ کیس ورودی نامعتبر
قیدشکن. بخش‌ها در هر بذر: ۴۰ کیس جاده و خط با مرکزها و
شمار خط و پهنای تصادفی که RoadWidth و مرزهای جاده با
آفست نرمال مستقل و `currentLane` و `laneBoundaries` در
چارچوب بازیگر با چرخش مستقل و شمار رأس و وجه
`laneMarkingVertices` سنجیده شد؛ ۴۰ کیس مسیر خطی و
هموار با نقطه و سرعت و انتظار و EntryTime تصادفی که
موقعیت و سرعت در شش زمان نمونه و پس از `restart` در
برابر زمان‌بندی قطعه‌ای مستقل سنجیده شد؛ ۳۰ کیس بازیگر
و هدف که `targetPoses` و `targetOutlines` و مش مکعب
`actorProfiles` در برابر چرخش چارچوب و هندسهٔ مکعب
مستقل سنجیده شد؛ ۴۰ کیس نقشهٔ هزینه با شبکه و CellSize
و MapLocation و آستانهٔ تصادفی که `getCosts` و
`checkFree` و `checkOccupied` نقطه‌ای و ژستی با
دایره‌های تورم در برابر نمایه‌سازی خانه و فاصلهٔ دایره
تا مرکز خانه‌های اشغال مستقل و `setCosts` و MapExtent
سنجیده شد؛ و ۳۰ کیس نشانه و گونهٔ خط و ابعاد خودرو با
ناوردای طول. دوازده نام بی‌سند رد شد و `exist` صفر
می‌دهند: `egoVehicle` و `drivingActor` و
`scenarioVehicle` و `roadSpec` و `laneSpecification` و
`vehiclePose` و `actorTrajectory` و `collisionCostmap`
و `drivingMap` و `trafficScenario` و `laneCenter` و
`roadLane`. نگهبان `test_fuzz562.py` یازده تست دارد:
چهار گذر و هفت شکست مورد انتظار. مثال راهنمای هر
بیست‌وشش نام خودبسنده اجرا شد.

## کاتالوگ انحراف‌ها

- D1: انتساب ویژگی بازیگر (`v.Position=[...]`) حالت را
  جابه‌جا نمی‌کند و عکس `scenario.Actors` لحظه‌ای است؛
  شیء ساختار خانه است و هم‌گامی در `trajectory` و
  `actorPoses` انجام می‌شود. نگهبان دارد.
- D2: شیء ساختار خانه است: `class(v)` برابر `'struct'`
  است نه `'driving.scenario.Vehicle'` و نام مستعار با
  انتساب عکس میدان‌ها را تازه نمی‌بیند، هرچند حالت
  مشترک مسیر را می‌برد. نگهبان دارد.
- D3: `advance(scenario)` مستند ساخته نشد چون نام
  `advance` از گام ۵۵۷ به صحنهٔ UAV بسته است و override
  ممنوع بود؛ گام‌زدن شبیه‌سازی با نشاندن
  `SimulationTime` و `restart` انجام می‌شود و
  `IsRunning` و توقف در StopTime خودکار نیست. نگهبان
  دارد.
- D4: حسگرها (`visionSensor` و رادار و اولتراسونیک و
  `addSensors`) و Driving Scenario Designer و
  `roadNetwork` و `chasePlot` و صادرکردن OpenDRIVE و
  OpenSCENARIO ساخته نشده‌اند. نگهبان دارد.
- D5: `smoothTrajectory` محدودیت jerk واقعی ندارد و
  هموارسازی smoothstep قطعه‌ای است و صورت
  `TimeOfArrival` و سرعت و Yaw وارونهٔ کامل ساخته نشده
  است؛ سرعت قطعه میانگین قدرمطلق دو سر است. نگهبان
  دارد.
- D6: صورت نمایهٔ شبکه‌ای `getCosts` و برنامه‌ریز
  `pathPlannerRRT` و کنترل‌کننده‌های جانبی و طولی و
  ساخت costmap از occupancyMap یا تصویر ساخته نشده
  است. نگهبان دارد.
- D7: `compositeLaneSpec` و `laneSpecConnector` و
  `parkingLot` و گروه جاده و بانکینگ و Heading
  تحمیلی در هندسهٔ مرزها اثر کامل ندارند؛ قطعه‌بندی
  barrier یک قطعه به ازای هر قطعهٔ مرکز جاده است.
  نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): چند معنا در متن صفحه‌های
  خوانده‌شده نیامد و وریفای نشده‌اند: پهنای پیش‌فرض
  جادهٔ بی‌مشخصات 7.35 و افزودهٔ 0.15 نشانه در
  RoadWidth از مثال 14.55 برگرفته شد؛ Length و Space
  پیش‌فرض نشانهٔ خط‌چین 3 و 9 گرفته شد؛ ابعاد و
  ClassID پیش‌فرض actor و قطعهٔ barrier (پهنا 0.5 و
  بلندی 0.8) و رنگ آن؛ قرارداد `currentLane` شماره از
  چپ و صفر بیرون جاده و ظرف سلولی `roadBoundaries` و
  `laneBoundaries` و وجه‌های چهارتایی
  `laneMarkingVertices`؛ OriginOffset خودرو مرکز
  هندسی از محور عقب و RCSPattern صفر؛ CellSize
  پیش‌فرض costmap برابر 1 و آستانه‌های 0.2 و 0.65 و
  ردیف نخست نقشه در بالای y و هزینهٔ بیرون نقشه NaN و
  شعاع دایرهٔ تورم نصف قطر مستطیل قطعهٔ بدنه و
  برخورد با فاصلهٔ مرکز خانهٔ اشغال؛ و سرعت منفی فقط
  Yaw را برمی‌گرداند. برابری عددی با MATLAB زنده وارسی
  نشده است.
