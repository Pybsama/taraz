# گام ۵۳۸ — هستهٔ Navigation Toolbox (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، هستهٔ نقشه‌برداری و فضای حالت
Navigation Toolbox، در تراز پوشش نیافته بود: جست‌وجو در
`PHASES-fa.md` و `ext_*.py` برای نام‌های خانواده هیچ
ساختی نشان نداد و هیچ‌یک از هجده نام
`binaryOccupancyMap` و `occupancyMap` و `getOccupancy` و
`setOccupancy` و `checkOccupancy` و `inflate` و
`occupancyMatrix` و `world2grid` و `grid2world` و
`local2grid` و `grid2local` و `world2local` و
`local2world` و `stateSpaceSE2` و `stateSpaceDubins` و
`stateSpaceReedsShepp` و `enforceStateBounds` و
`interpolate` در آغاز لاین builtin نبود. شمار builtin در
آغاز لاین ۴٬۱۱۶ بود و با سهم این لاین هجده نام افزوده شد
(۴٬۱۳۴، پیش از سهم لاین‌های موازی همان اجرا).

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `occupancyMap(width,height)` با
`Resolution` پیش‌فرض 1 سلول بر متر و صورت‌های
`(rows,cols,resolution,'grid')` و `(p)` و `(p,resolution)`
و `(sourcemap)`؛ خانهٔ `(1,1)` گوشهٔ بالا-چپ شبکه و
`GridLocationInWorld` گوشهٔ پایین-چپ است؛ `getOccupancy`
بیرون نقشه `DefaultValue` می‌دهد و خروجی دوم `validPts`
است و `getOccupancy(map)` ماتریس کامل و صورت زیرماتریس با
گوشه و `matSize` در هر سه قاب ساخته شد؛ `checkOccupancy`
آزاد 0 و اشغال 1 و نامعلوم ‎-1‎ است؛ `setOccupancy` در
قاب world و `'local'` و `'grid'` با خروجی `validPts` و
صورت ماتریس کامل و جایگذاری ماتریس با گوشه؛ `inflate`
شعاع متری را با `ceil(Resolution*radius)` به سلول بدل
می‌کند و صورت `'grid'` شعاع سلولی است و در نقشهٔ احتمالی
بادکردن خاکستری با منبع‌های بالای `OccupiedThreshold`
است؛ `stateSpaceSE2` با `Name` برابر `'SE2'` و
`StateBounds` پیش‌فرض
`[-100 100; -100 100; -3.1416 3.1416]` و
`NumStateVariables` برابر 3 و `WeightXY` برابر 1 و
`WeightTheta` برابر 0.1؛ `stateSpaceDubins` با `Name`
برابر `'SE2 Dubins'` و `MinTurningRadius` پیش‌فرض 1؛
`stateSpaceReedsShepp` با `MinTurningRadius` و
`ForwardCost` و `ReverseCost` پیش‌فرض 1؛
`interpolate(space,state1,state2,ratio)` با `ratio` در
[0,1]. قرارداد مرزی سلول از دو لنگر رسمی گرفته شد:
نشاندن روی `[5 5]` در نقشهٔ 10x10 با `Resolution=5`
مرکز سلول `[4.9 4.9]` دارد و مثال رسمی p (زیر)؛ پس
شاخص ستون `ceil((x-x0)*Resolution)` و ردیف از بالا
`rows-ceil((y-y0)*Resolution)+1` است و `grid2world`
مرکز سلول را می‌دهد. شیءها ساختار خانه‌اند با میدان کلاس
درونی و شبکهٔ درونی؛ `setOccupancy` و `inflate` درجا
جهش می‌دهند. لنگرهای رسمی عیناً در نگهبان سنجیده شدند:
مثال p با `p(11:20,11:20)=0.75` و resolution برابر 10
و `getOccupancy(map,[1.5 1])=0.75` و
`checkOccupancy=1` و `getOccupancy(map,[5 5],'grid')=0.5`
و `checkOccupancy=-1`؛ مرکز سلول `[4.9 4.9]`؛ و
`interpolate` نیمه‌راه `[2 10 -pi]` و `[0 -2.5 -pi/4]`
برابر `[1 3.7500 -1.9635]`. ثبت ماژول با glob خودکار
`ext_*.py` در `mr.py` است؛ `mr.py` و `PHASES-fa.md` و
`DOCS-fa.md` و `aot.py` دست نخوردند و `distance` موجود
(Mapping) override نشد.

شاهد، فازینگ بذردار سه‌بذری (538538 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است: ۹۰۰ کیس
و ۱۹۷٬۸۸۳ عنصر و ناهمخوانی از ۱۹۷٬۸۸۳ (نبود نام) به
صفر. بخش‌ها در هر بذر: ۱۲۰ کشش نقشه (شبکهٔ تصادفی
دودویی و احتمالی، ۲۵ نقطهٔ درون و بیرون،
get/check/valid و world2grid و grid2world و ماتریس کامل
و وضعیت کامل، در برابر حساب شاخص سلول و آستانهٔ
جداگانه‌نوشته)؛ ۸۰ کشش نشاندن و بادکردن (نشاندن شبکه‌ای
و `inflate` با شعاع‌های 0 تا 1.2 متر و تبدیل‌های محلی
رفت‌وبرگشت، در برابر بادکردن دیسک اقلیدسی حلقه‌ای)؛
۶۰ کشش فضای حالت (کران تصادفی و `interpolate` با ۹ نسبت
و `enforceStateBounds`، در برابر درون‌یابی کمان کوتاه
جداگانه‌نوشته)؛ و ۴۰ کیس ورودی نامعتبر قیدشکن. دوازده
نام بی‌سند رد شد و `exist` صفر می‌دهند: `occupancyGrid`
و `binaryOccupancyGrid` و `occupancyProb` و
`gridOccupancy` و `stateSpaceSE2Dubins` و `dubinsSpace`
و `reedsSheppSpace` و `purePursuitController` و
`occupancyCheck` و `mapOccupancy` و `worldToGrid` و
`gridToWorld`. نگهبان `test_fuzz538.py` یازده تست دارد:
چهار گذر و هفت شکست مورد انتظار. مثال راهنمای هر هجده
نام خودبسنده اجرا شد.

## کاتالوگ انحراف‌ها

- D1: برنامه‌ریز و اعتبارسنج و کنترلر و حسگر ساخته نشده
  است: `plannerRRT` و `plannerAStarGrid` و
  `stateValidatorOccupancyMap` و `validatorOccupancyMap`
  و `controllerPurePursuit` و `controllerVFH` و
  `mobileRobotPRM` و `rangeSensor` و `lidarSensor`.
  نگهبان دارد.
- D2: گونه‌های دیگر نقشه ساخته نشده است:
  `occupancyMap3D` و `signedDistanceMap` و `mapLayer` و
  `multiLayerMap`. نگهبان دارد.
- D3: پرتو و به‌روزرسانی ساخته نشده است: `raycast` و
  `rayIntersection` و `insertRay` و `updateOccupancy` و
  `buildMap` و `move` و `syncWith`. نگهبان دارد.
- D4: مسیر و نمونه‌برداری ساخته نشده است: `navPath` و
  `stateSpaceSE3` و `sampleUniform` و `sampleGaussian`؛
  دیسپچ `distance(space,...)` نیز ساخته نشده است چون
  `distance` موجود Mapping override نمی‌شود. نگهبان
  دارد.
- D5: درون‌یابی منحنی `stateSpaceDubins` و
  `stateSpaceReedsShepp` ساخته نشده است و خطای صریح
  می‌دهد؛ فقط درون‌یابی SE(2) ساخته شد. نگهبان دارد.
- D6: سازندهٔ بی‌آرگومان نقشه و بازنمونه‌برداری نقشهٔ
  منبع با Resolution دیگر و سازندهٔ بی‌پرانتز فضای حالت
  (`ss = stateSpaceSE2` در سند) ساخته نشده است؛ صورت
  پرانتزی کار می‌کند. نگهبان دارد.
- D7: شیء ساختار خانه است: نام مستعار با انتساب
  (`m2 = m`) جهش handle را نمی‌بیند، `class(m)` برابر
  `'struct'` است نه نام کلاس مستند، و میدان‌های مشتق
  (`XLocalLimits` و خواهران) پس از انتساب
  `GridOriginInLocal` خودکار به‌روز نمی‌شوند، هرچند
  خود تبدیل‌ها مقدار جاری را می‌خوانند. نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): چند مرز در متن استخراج‌شدهٔ
  سند روشن نیست و همان‌سان که سند می‌گوید گرفته شد:
  پیش‌فرض `FreeThreshold` برابر 0.2 و
  `OccupiedThreshold` برابر 0.65 و
  `ProbabilitySaturation` برابر `[0.001 0.999]` از صفحهٔ
  رسمی `occupancyMap3D` و لنگرهای مثال p گرفته شد، چون
  استخراج صفحهٔ دوبعدی مقدار پیش‌فرض این میدان‌ها را
  نیاورد؛ ذخیرهٔ log-odds با کوانتش int16 و دقت ±0.001
  مدل نشده و مقدارها دقیق نگه داشته و فقط به بازهٔ اشباع
  بریده می‌شوند؛ نقطهٔ دقیق روی مبدأ شبکه با قرارداد
  ceil بیرون شمرده می‌شود و لبهٔ بالا و راست درون است؛
  `width*Resolution` ناصحیح با ceil به شمار سلول بدل
  می‌شود؛ دیسک `inflate` اقلیدسی است و شکل دقیق strel
  متلب وارسی نشده؛ `Name` پیش‌فرض
  `stateSpaceReedsShepp` عین متن صفحهٔ رسمی
  `'SE2 Dubins'` گرفته شد؛ در `enforceStateBounds`
  زاویه نخست به [-pi,pi] پیچیده و سپس بریده می‌شود؛
  برابری عددی با MATLAB زنده وارسی نشده است.
