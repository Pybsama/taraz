# گام ۵۴۱ — بستن کاتالوگ D1 تا D8 هستهٔ Navigation Toolbox گام ۵۳۸

قرارداد هر نام پیش از ساخت از صفحه‌های رسمی MathWorks خوانده شد.
پیاده‌سازی در `ext_compat541.py` است؛ ثبت با glob خودکار
`ext_*.py` انجام می‌شود و هیچ فایل مشترکی ویرایش نشد؛ `mr.py`
دست‌نخورده ماند. شیءها struct نشانگردار با میدان `NavClass538`
گام ۵۳۸‌اند و اجرای شیء سیستمی با `step(obj,...)` مستند انجام
می‌شود، زیرا فراخوانی مستقیم `obj(x)` در مفسر نمایه‌سازی struct
است.

## حکم هر نقص

- **D1 نیمه‌بسته، پین ماند.** هر نام مستند ساخته شد:
  `plannerRRT` و `plannerAStarGrid` و `validatorOccupancyMap`
  و `controllerPurePursuit` و `controllerVFH` و
  `mobileRobotPRM` و `rangeSensor` و `lidarSensor`، با
  نام‌های پشتیبان مستند `plan` و `isStateValid` و
  `isMotionValid` و `findpath` و `update`. نام کاتالوگ
  `stateValidatorOccupancyMap` در سند MathWorks نیست و نام
  مستند `validatorOccupancyMap` است؛ پس آن نام رد شد
  (`exist` آن ۰ است) و پین D1 در `test_fuzz538.py` ماند، به
  پیشینهٔ `gate`/`noiseGate` گام ۵۳۷. مانده‌های برچسب‌خورده:
  اجرای مستقیم شیء سیستمی ممکن نیست و `step` به کار می‌رود؛
  `lidarSensor` ویژگی‌های مستند را دارد ولی اجرا سناریوی
  رانندگی می‌خواهد و خطای صریح می‌دهد؛ پیش‌فرض `MaxCurvature`
  و پیش‌فرض‌های `controllerVFH` و `mobileRobotPRM` و
  `rangeSensor` از صفحهٔ رسمی شیء استخراج نشد و از آینهٔ
  رسمی بلوک Simulink یا مقدار برچسب‌خورده آمده است؛ چگالی
  دقیق هیستوگرام VFH استخراج نشد.
- **D2 نیمه‌بسته، پین برداشته شد.** `occupancyMap3D` و
  `signedDistanceMap` و `mapLayer` و `multiLayerMap` با
  `getMapData` و `setMapData` و `closestBoundary` و
  `insertPointCloud` و `getLayer` ساخته شدند. مانده:
  `occupancyMap3D` دیکشنری واکسل است، نه octree؛ همگام‌سازی
  کامل ویژگی‌های مشترک لایه‌ها در `multiLayerMap` جزئی است.
- **D3 نیمه‌بسته، پین برداشته شد.** `raycast` و
  `rayIntersection` و `insertRay` و `updateOccupancy` و
  `buildMap` و `move` و `syncWith` ساخته شدند. مانده: قرارداد
  دقیق پیمایش سلول `raycast` و گسترهٔ پیش‌فرض `buildMap` و
  معنای آرگومان `move` از استخراج سند کامل نبود و تفسیر
  برچسب‌خورده به کار رفت.
- **D4 نیمه‌بسته، پین برداشته شد.** `navPath` و
  `stateSpaceSE3` و `sampleUniform` و `sampleGaussian` و
  dispatch ‏`distance` برای فضاهای حالت و `signedDistanceMap`
  ساخته شدند. مانده: فرمول دقیق وزن‌دهی فاصلهٔ SE2 و SE3 در
  استخراج سند کامل نبود.
- **D5 نیمه‌بسته، پین برداشته شد.** `interpolate` منحنی
  Dubins با هر شش خانوادهٔ بهینه و Reeds-Shepp با بهترین
  خانوادهٔ جلو/عقب Dubins ساخته شد و `distance` با آن
  سازگار است. مانده: مجموعهٔ کامل ۴۸ کلمه‌ای Reeds-Shepp
  ساخته نشد، پس فاصلهٔ آن کران بالای بهینه است.
- **D6 نیمه‌بسته، پین برداشته شد.** سازندهٔ بی‌آرگومان نقشه
  و بازنمونه‌برداری نقشهٔ منبع به وضوح دیگر ساخته شد. مانده:
  سازندهٔ بی‌پرانتز `ss = stateSpaceSE2` بدون تغییر `mr.py`
  ممکن نیست؛ اندازهٔ پیش‌فرض ۱۰×۱۰ متر با وضوح ۱ استنتاج
  برچسب‌خورده از نقشهٔ پیش‌فرض `plannerAStarGrid` و
  `validatorOccupancyMap` است.
- **D7 نیمه‌بسته، پین برداشته شد.** `class` و `isa` و
  `isobject` و `fieldnames` و `properties` برای شیءهای
  ناوبری درست شد و میدان‌های درونی پنهان‌اند؛ جهش شبکه از
  راه alias از گام ۵۳۸ کار می‌کرد. مانده: میدان‌های مشتق پس
  از انتساب ویژگی و انتساب ویژگی از راه alias خودکار
  به‌روز نمی‌شوند.
- **D8 بی‌پین، جزئی روشن شد.** آستانه‌های `FreeThreshold`
  برابر ۰٫۲ و `OccupiedThreshold` برابر ۰٫۶۵ و
  `ProbabilitySaturation` برابر `[0.001 0.999]` و نام
  پیش‌فرض `stateSpaceReedsShepp` برابر `'SE2 Dubins'` از
  سند رسمی تأیید شد. ذخیرهٔ لگاریتمی int16 با دقت ±۰٫۰۰۱،
  شمول مرز سلول، گردکردن ابعاد نام‌صحیح، شکل دقیق `strel`
  در `inflate` و برابری عددی با MATLAB زنده همچنان
  برچسب‌خورده و نامشخص‌اند.

## لنگرهای مستند بازتولیدشده

- `insertRay`: با `map=occupancyMap(10,10,20)` و
  `pose=[5,5,0]` و `ranges=3*ones(100,1)` و
  `angles=linspace(-pi/2,pi/2,100)` و `maxrange=20`، مقدار
  `getOccupancy(map,[8 5])` نخست `0.7000` و پس از درج دوم
  `0.8448` است (در آزمون ۰٫۸۴۴۸۲۷۵۸۶۲).
- `controllerPurePursuit`: با `Waypoints=[0 0;1 1]` و وضعیت
  `[0 0 0]`، نقطهٔ پیش‌نگر `[0.7071 0.7071]` است.
- `plannerRRT`: پیش‌فرض‌های `MaxNumTreeNodes=1e4` و
  `MaxIterations=1e4` و `MaxConnectionDistance=0.1` و
  `GoalBias=0.05`؛ مثال مستند با
  `MaxConnectionDistance=0.3` و آغاز `[0.5 0.5 0]` و هدف
  `[2.5 0.2 0]` مسیر می‌یابد و `ExitFlag=1` است.
- `validatorOccupancyMap`: پیش‌فرض‌های
  `Map=binaryOccupancyMap(10,10)` و
  `ValidationDistance=Inf` و `XYIndices=[1 2]`.
- `plannerAStarGrid`: نقشهٔ پیش‌فرض دودویی ۱۰×۱۰ متر با
  وضوح ۱ و `GCost='Euclidean'` و `HCost='Euclidean'` و
  `TieBreaker='off'` و `DiagonalSearch='on'`؛ هزینهٔ مسیر
  `[1 1]` تا `[10 10]` برابر `9*sqrt(2)` است.
- `occupancyMap3D`: پیش‌فرض‌های `Resolution=1` و
  `FreeThreshold=0.2` و `OccupiedThreshold=0.65` و
  `ProbabilitySaturation=[0.001 0.999]`.
- `stateSpaceSE3`: ‏`Name='SE3'` و `NumStateVariables=7` و
  `WeightXYZ=1` و `WeightQuaternion=0.1` و کران‌های
  `[-100 100;-100 100;-100 100;Inf Inf;Inf Inf;Inf Inf;Inf Inf]`.
- `navPath`: با `stateSpaceDubins([0 25;0 25;-pi pi])`،
  ‏`States` تهی ۰×۳ و `NumStates=0` و `MaxNumStates=Inf` است.
- بازنمونه‌برداری: `occupancyMap(binaryOccupancyMap(10,10,2),5)`
  ‏`GridSize=[50 50]` می‌دهد.
- منحنی: `interpolate` مستقیم Dubins از `[0 0 0]` تا
  `[4 0 0]` در نیمه `[2 0 0]` و فاصله ۴ است؛ Reeds-Shepp
  وارونه از `[0 0 0]` تا `[-2 0 0]` در نیمه `[-1 0 0]` و
  فاصله ۲ است.

## شمارها و راستی‌آزمایی

- نام تازه: ۳۳. override: ‏۲۸. نام ردشدهٔ نامستند:
  `stateValidatorOccupancyMap` با `exist=0`.
- آزمون نگهبان `test_compat541.py`: ‏۱۱ تست، همه سبز.
- فاز تازه `fuzz541_compat.py` در برابر مرجع مستقل NumPy:
  ۵۸۴ کیس، ۲۱٬۸۷۷ عنصر، ۰ ناهمخوانی.
- بازاجرای فاز گام ۵۳۸ در `test_fuzz538.py`: ‏۹۰۰ کیس،
  ۱۹۷٬۸۸۳ عنصر، ۰ ناهمخوانی؛ ۱۱ تست با ۱ شکست موردانتظار
  (پین D1) سبز. یک سنجاق کهنهٔ همان فایل که خطای
  `interpolate` ‏Dubins را می‌خواست به ratio نامعتبر ۱٫۵
  به‌روز شد، چون D5 بسته شد.
- نگهبان گام ۵۳۷ برای وارسی واگذاری overrideها:
  ۱۰ تست سبز، فاز آن ۵۱۰ کیس و ۳۰۷٬۰۴۱ عنصر و ۰ ناهمخوانی.
- هسته `test_mr.py`: ‏۱۰۴۵ چک `ok`، سپس چک نمایهٔ
  `DOCS-fa.md` ایستاد، زیرا نام‌های تازهٔ این لاین و لاین
  موازی هنوز در نمایه نیستند و ویرایش `DOCS-fa.md` در مالکیت
  این لاین نیست؛ هماهنگ‌کننده نمایه را هم‌گام می‌کند.
  مثال help هر ۳۳ نام تازه جداگانه اجرا و همه سبز شد.
- هیچ commit انجام نشد.
