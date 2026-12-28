# گام ۴۶۹ — بستن نقص‌های D1 تا D6 لیدار و ابر نقطه‌ای (Lane 1)

منبع نقص‌ها: `fuzz466-fa.md`. شاهد هر حکم: صفحه‌های رسمی
MathWorks (خوانده‌شده ۲۰۲۶-۱۲-۲۶: فهرست Preprocessing و
Point Cloud Processing و صفحه‌های `pcorganize` و
`lidarParameters` و `pcregistericp` و `pcregisterndt` و
`pcregistercpd` و `pc2scan` و `lidarScan` و `pcmedian` و
`pccat` و `pcalign` و `blockedPointCloud` و `pcshow` و
`cuboidModel`) و مثال‌های عددی مستند آن‌ها در
`test_compat469.py`. عددها از اجرای واقعی‌اند.

## حکم هر نقص

- **D1 — بسته، ماندهٔ میدان متد.** `pc.select` و
  `pc.findPointsInROI` و `pc.removeInvalidPoints` کار
  می‌کنند و `class` و `isa` نام `pointCloud` و
  `lidarScan` و `lidarParameters` و `blockedPointCloud`
  و مدل‌ها و tform را می‌گویند؛ ورودی دیگر به تابع اصلی
  خانه می‌رسد (ساختار عادی `struct` و فیلتر گام ۴۶۵
  دست‌نخورده). مانده: متدها دستگیره در میدان ساختار
  خانه‌اند و در `fieldnames` دیده می‌شوند، `isequal` ابر
  با خودش نادرست است و پس از جهش `pc.Location` متد
  نسخهٔ گرفته‌شده را می‌بیند. نام برهنهٔ `rigidtform3d`
  و `affinetform3d` به فهرست mr.py افزوده شد و صورت
  بی‌ورودی و `rotationAngles` درجه‌ای آن‌ها ساخته شد.
- **D2 — بسته.** ورودی سازمان‌یافتهٔ M×N×3 با
  `IsOrganized` درست و `Count` برابر M×N، `select` با
  نقاب منطقی و `OutputSize` برابر full/compact،
  `removeInvalidPoints` سازمان‌یافته را ناسازمان می‌کند،
  `lidarParameters` هر سه صورت مستند (نام حسگر، یکنواخت،
  گرادیانی) با `HorizontalFoV` و `SweepStartAngle` و
  `RotateClockwise`، و `pcorganize` با تصویر کروی روی
  زاویه‌های پرتو. مانده: زاویه‌های پرتوی حسگر نام‌دار
  (OS1Gen1-128/64/32 و HDL64E و HDL32E و VLP16) تقریب
  یکنواخت روی FoV مستند حسگر است، نه جدول کارخانه‌ای؛
  مثال مستند یکنواخت نیز زاویهٔ غیریکنواخت دارد و خانه
  یکنواخت می‌سازد.
- **D3 — بسته.** `random` از جریان RNG خانه می‌کشد
  (`rng(42)` بازتولیدپذیر، دو فراخوانی پیاپی زیرمجموعهٔ
  متفاوت) و صورت نام-مقداری `pcdownsample(pc,random=0.1)`
  هم هست. `nonuniformGridSample` اکت‌تری است: برگ‌ها تا
  سقف maxNumPoints شکافته می‌شوند و نمایندهٔ هر برگ
  نزدیک‌ترین نقطه به مرکز برگ است؛ خروجی زیرمجموعهٔ
  ورودی است، نه میانگین وکسل.
- **D4 — هر ۱۵ نام بسته.** ساخته شد: pcshow و
  pcregistericp (Metric سه‌گانه و InlierRatio و
  MaxIterations و Tolerance و InitialTransform و
  Extrapolate) و pcregisterndt (gridStep و OutlierRatio)
  و pcregistercpd (Transform برابر Rigid/Affine/Nonrigid
  و OutlierRatio) و pcorganize و lidarParameters و
  pc2scan (ElevationAngleTolerance و ScanAngleResolution
  و ScanRangeLimits و ScanAngleLimits) و pcfitcuboid و
  segmentGroundFromLidarData و pccat و pcalign و pcmedian
  و pcbin و blockedPointCloud و lidarScan؛ به‌علاوهٔ
  `getblock` مستند و `gather` روی blockedPointCloud.
  هیچ نامی رد نشد؛ `organizePointCloud` و
  `lidarPointCloud` و `pcFitPlane` همچنان رد و پین‌اند
  (`exist` هر سه 0). مانده‌ها: pcshow تصویر ASCII خانه
  روی صفحهٔ عمود بر VerticalAxis است، نه نمایش
  سه‌بعدی؛ planeToPlane تقریب pointToPlane با نرمال هر
  دو ابر است؛ Nonrigid در CPD میدان جابه‌جایی ساختار
  خانه است؛ Adapter در blockedPointCloud فقط InMemory
  است؛ پیش‌فرض‌های pcmedian و ElevationAngleDelta و
  MaxIterations ثبت‌ها خانه است و با MATLAB زنده وارسی
  نشده.
- **D5 — بسته، ماندهٔ LAS/PCAP.** PLY و PCD باینری و
  `Encoding` برابر binary و PCD فشردهٔ LZF
  (binary_compressed) با Color و Intensity و Normal و
  ابر سازمان‌یافته در PCD (WIDTH/HEIGHT) رفت‌وبرگشت
  می‌شوند؛ باینری float32 است. سند: pcread و pcwrite
  فقط PLY/PCD‌اند و LAS راهش lasFileReader و PCAP راهش
  velodyneFileReader است؛ آن دو ساخته نشده‌اند و
  pcread/pcwrite روی آن پسوندها خطای نام‌دار به همان
  راه می‌دهد. پیش‌فرض Encoding در خانه ascii ماند
  (قرارداد گام ۴۶۶؛ پیش‌فرض تازهٔ MATLAB وارسی نشد).
- **D6 — بسته.** `Confidence` (پیش‌فرض 99، بازهٔ
  (0,100)) و `MaxNumTrials` (پیش‌فرض 1000) و
  `sampleIndices` هر سه برازش و صورت موضعی
  referenceVector/maxAngularDistance صفحه و استوانه
  پذیرفته می‌شوند؛ شمار آزمون از روی نسبت درون‌نهاده و
  Confidence سازگار می‌شود و نمونه‌برداری از جریان RNG
  خانه است. محور استوانه بی ReferenceVector از میان سه
  محور PCA بهترین درون‌نهاده را می‌گیرد.

## شاهدهای عددی

- ثبت: چرخش ۱۰ درجه و انتقال [1 -2 0.5] معلوم؛
  pcregistericp هر دو Metric و pcregistercpd با
  rmse زیر 1e-9 و خطای بیشینهٔ نقطه زیر 1e-9 بازگشتند؛
  pcregisterndt روی شبکهٔ چگال انتقال [-0.3 0.2 -0.1] را
  با خطای کمتر از 0.01 داد.
- pcfitcuboid روی گوشه‌های مکعب چرخیدهٔ ۳۰ درجه:
  Parameters دقیق [1 2 0.5 4 2 1 0 0 30].
- segmentGroundFromLidarData روی صفحهٔ z=-2 با یک نقطهٔ
  مانع: ۱۱ از ۱۲ نقطه زمین و مانع بیرون.
- lidarParameters مثال مستند: HorizontalAngResolution
  برابر 360/512 و مثال گرادیانی VerticalFoV برابر
  [15 -13] و VerticalResolution برابر 16.
- pcorganize: نقطهٔ آزیموت ۰ در ستون ۱ و آزیموت ۹۰ در
  ستون ۷ از ۸ ستون ۴۵ درجه‌ای (جاروب ساعت‌گرد از ۰).
- فایل: PLY/PCD باینری و PCD فشرده با Color دقیق و
  Location با خطای float32 زیر 1e-6؛ PCD سازمان‌یافته
  4×6×3 با IsOrganized درست بازگشت.

## شمارها

- builtin پیش از گام ۳٬۶۵۰ و پس از آن در درخت ۳٬۶۷۴؛
  سهم این لاین +۱۶ نام تازه (۱۵ همسایه و getblock) و
  +۸ از لاین موازی ext_fuzz470 است.
- `fuzz_466.py` بازاجرا: ۶۷۴ کیس و ۱۴٬۳۲۲ عنصر و
  ۰ ناهمخوان.
- نگهبان `test_compat469.py`: ‏۹ تست سبز؛
  `test_fuzz466.py` با برداشتن expectedFailureهای
  D1 تا D6: ‏۱۰ تست سبز.
- مثال راهنمای هر ۳۱ نام ساخته/بازنویسی‌شده اجرا شد.
