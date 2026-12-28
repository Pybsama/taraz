# گام ۵۶۹ — رسیدگی به کاتالوگ D1 تا D8 Computer Vision Toolbox گام ۵۶۶

لاین ۱ (سازگاری). قراردادها پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد (۲۰۲۶-۱۲-۲۶):
`selectStrongest` و `selectUniform(points,N,imageSize)` و
`selectMetricThreshold` روش‌های شیء نقطه‌اند؛
`estimateCameraParameters(imagePoints,worldPoints)` تک‌دوربین
با `imagePoints` به صورت M در 2 در numImages (دست‌کم ۲ نما) و
استریو به صورت M در 2 در numPairs در 2، الگوی جزئی با
`[NaN NaN]` و گزینه‌های `ImageSize` و `WorldUnits` و
`EstimateSkew` و `EstimateTangentialDistortion` و
`NumRadialDistortionCoefficients` (۲ یا ۳) و
`InitialRadialDistortion`؛
`stereoParameters(cameraParameters1,cameraParameters2,poseCamera2)`
با `PoseCamera2` و `FundamentalMatrix` و `EssentialMatrix`؛
`rectifyStereoImages(I1,I2,stereoParams)` با خروجی
`reprojectionMatrix` و `camMatrix1` و `camMatrix2` و `R1` و
`R2` و `interp` برابر `linear` (پیش‌فرض) و `nearest` و
`cubic` و `OutputView` برابر `valid` (پیش‌فرض) و `full` و
`FillValues`؛ `fisheyeIntrinsics` با
`MappingCoefficients` و `DistortionCenter` و `ImageSize` و
`StretchMatrix` و مدل Scaramuzza و
`undistortFisheyeImage(I,intrinsics)` با `OutputView` و
`ScaleFactor` و `FillValues`؛ `detectCheckerboardPoints` با
ورودی تصویر و نام فایل و cell نام‌ها و صورت استریو و
`PartialDetections` پیش‌فرض `true` با پرکردن `[NaN NaN]` و
`HighDistortion` پیش‌فرض `false`؛
`triangulateMultiview(pointTracks,cameraPoses,intrinsics)` با
جدول `cameraPoses` دارای `ViewId` و `AbsolutePose` یا
`Orientation` و `Location`؛
`bundleAdjustment(xyzPoints,pointTracks,cameraPoses,intrinsics)`
خطای بازتصویر را کمینه می‌کند؛
`reconstructScene(disparityMap,reprojectionMatrix)` خروجی
M در N در 3 می‌دهد؛ `extractFeatures` با `Method` پیش‌فرض
`Auto` و روش‌های `SIFT` و `SURF` و `KAZE` و `BRISK` و `ORB`
و `FREAK` و `Block` و `BlockSize` پیش‌فرض 11 و
`FeatureSize` برابر 64 یا 128؛ `insertObjectAnnotation` با
`rectangle` و `circle` و `line` و `Color` و `LineWidth`؛
`acfObjectDetector(classifier,trainingOptions)` از
`trainACFObjectDetector` ساخته و با `detect(detector,I)` به
کار می‌رود؛ `peopleDetector` مدل عمیق پیش‌آموزش‌دیده است و
`vision.PeopleDetector` حذف شده و جانشین آن
`peopleDetectorACF` است؛ نام مستند آبشار
`vision.CascadeObjectDetector` است و `cascadeObjectDetector`
برهنه در سند نیست؛ `estimateStereoParameters` در مستندات
کنونی MathWorks یافت نشد. نام‌های بی‌سند رد می‌شوند و
`exist` آن‌ها صفر است و هیچ نامی جعل نشد.

## حکم هر نقص

- **D1 نیمه.** `class` نام مستند شیءهای Computer Vision را
  می‌دهد (`cameraIntrinsics` و `SURFPoints` و مانند آن) و
  `isa` و `isobject` و `fieldnames` و `properties` و
  `methods` و `disp` و `length` و `isempty` و `size` برای
  این شیءها کار می‌کند و میدان درونی `CVClass566` در
  فهرست‌ها نمی‌آید؛ صورت تابعی `selectStrongest` و
  `selectUniform` و `selectMetricThreshold` با خروجی شاخص‌ها
  ساخته شد و کلاس نقطه را نگه می‌دارد. مانده با پین: نحو
  نقطه‌ای `p.selectStrongest(1)` قلاب میدان/روش در `mr.py`
  می‌خواهد و ساخته نشد؛ شیءها همچنان ساختارپایه‌اند.
- **D2 نیمه.** `estimateCameraParameters` تک و استریو با
  کالیبراسیون صفحه‌ای Zhang و پالایش Levenberg–Marquardt
  (SciPy) و ماسک NaN الگوی جزئی و گزینه‌های مستند و
  `imagesUsed`/`pairsUsed` و `estimationErrors` تقریبی
  ساخته شد و در شاهد، فاصلهٔ کانونی و نقطهٔ اصلی و اعوجاج
  شعاعی کاشته‌شده بازیابی شد؛ `stereoParameters` با
  `PoseCamera2` و ماتریس‌های بنیادی و اساسی و
  `rectifyStereoImages` با صورت tform و خروجی‌های گسترش‌یافته
  ساخته شد. مانده: `estimateStereoParameters` بی‌سند است و
  رد می‌شود؛ قرارداد علامت ژست نسبی
  (`Xc2 = R Xc1 + t`) برچسب وارسی‌نشده با MATLAB زنده دارد.
- **D3 نیمه.** `extractFeatures` بازنویسی شد: `Method`
  برابر `Auto` بر پایهٔ کلاس نقطه، توصیف‌گر تحلیلی SIFT
  (هیستوگرام گرادیان ۴×۴×۸، با `FeatureSize` برابر 64
  کاسته) و SURF/KAZE (۶۴ بُعد) و BRISK/ORB/FREAK دودویی
  در `binaryFeatures` و `Block` وصلهٔ نرمال‌شده، و
  `validPoints` کلاس نقطهٔ ورودی را نگه می‌دارد.
  ماندهٔ برچسب: آشکارسازها و توصیف‌گرها تقریب تحلیلی‌اند و
  برابری عددی شمار نقطه و Metric و توصیف‌گر با MATLAB یا
  OpenCV زنده ادعا نمی‌شود.
- **D4 نیمه.** `fisheyeIntrinsics` و
  `undistortFisheyeImage` و `undistortFisheyePoints` با مدل
  Scaramuzza و `OutputView` و `ScaleFactor` و `FillValues`
  ساخته شد؛ در `undistortImage` درون‌یابی `cubic` واقعی
  Catmull-Rom شد و بوم `full` و `valid` از منحنی مرزی
  بی‌اعوجاج‌شده آمد. ماندهٔ برچسب: بوم دقیق MATLAB و معنای
  دقیق `ScaleFactor` وارسی نشده و فاصلهٔ کانونی دوربین
  مجازی از `MappingCoefficients(1)` گرفته می‌شود.
- **D5 نیمه.** `detectCheckerboardPoints` نام فایل و cell
  نام‌ها و جفت استریو و صفحهٔ چرخیده (نقطهٔ زینی Harris با
  آزمون هماهنگ دوم و برازش شبکهٔ RANSAC) و
  `PartialDetections` با `[NaN NaN]` برای گوشهٔ گمشده را
  می‌گیرد؛ فایل نایافت خطای صادقانه می‌دهد و صورت
  محورموازی گام ۵۶۶ بی‌تغییر ماند تا شاهد بذری نشکند.
  مانده با پین: پرسپکتیو شدید و `HighDistortion` واقعی
  ساخته نشد و چرخش‌های بزرگ گوشهٔ NaN می‌دهند.
- **D6 نیمه.** `triangulate` با `stereoParameters` و
  `pointTrack` و `triangulateMultiview` (جدول یا ساختار
  `cameraPoses`) و `bundleAdjustment` (LM روی نقطه‌ها و
  ژست‌ها با `FixedViewId`) و `reconstructScene` ساخته شد.
  مانده: `imageviewset` و `worldpointset` ساخته نشد و
  رد می‌شوند؛ آزادی مقیاس در bundle ذاتی است و در آزمون
  جهت پرتو و خطای بازتصویر سنجیده شد، نه مقیاس مطلق.
- **D7 نیمه.** `insertObjectAnnotation` برای `rectangle`
  و `circle` و `line` و `polygon` با `Color` و
  `LineWidth` و اعتبارسنجی گزینه‌ها و
  `trainACFObjectDetector` (ویژگی گرادیانی HOGمانند و
  طبقه‌بند خطی ridge) و `acfObjectDetector` و `detect`
  عمومی با پنجرهٔ لغزان و سرکوب غیربیشینه ساخته شد و در
  شاهد، الگوی کاشته‌شده بازیابی شد. مانده با پین: وزن
  پیش‌آموزش‌دیدهٔ `peopleDetector` و `peopleDetectorACF`
  در تراز نیست و `detect` آن‌ها خطای صادقانه می‌دهد و
  جعل نمی‌شود؛ `cascadeObjectDetector` برهنه بی‌سند و
  رد است؛ نقش‌حرف برچسب در حاشیه‌نویسی رندر نمی‌شود و
  نوار برچسب کشیده می‌شود.
- **D8 جزئی.** از سند وارسی و افزوده شد: `PixelList` و
  `PixelIdxList` ناحیه‌های MSER و پیش‌فرض‌های خوانده‌شدهٔ
  بالا (`OutputView` و `PartialDetections` و `BlockSize`
  و `FeatureSize`). ماندهٔ برچسب: پیش‌فرض‌های آشکارسازها
  که سرخطشان در متن گرفته‌شده از صفحه‌ها افتاده بود،
  مقیاس Metric، مقیاس پیش‌فرض شیء نقطه، قرارداد مرکز
  پیکسل، ترتیب گوشه‌های صفحه، جای skew، ترانهادهٔ ماتریس
  درونی، قرارداد postmultiply چرخش، پیش‌فرض‌های برآوردگر،
  خطای میانگین بازتصویر، NaN پشت دوربین، `newOrigin` و
  نرمال‌سازی شدت همچنان وارسی‌نشده‌اند و برابری عددی با
  MATLAB زنده وارسی نشده است.

## شاهد عددی

- `test_compat569.py`: ۲۲ تست، ۱۹ گذر و ۳ پین
  `expectedFailure` (نحو نقطه‌ای D1، `HighDistortion`
  ‏D5، وزن پیش‌آموزش D7). فاز بذری با مرجع تحلیلی مستقل:
  ۱۲۰ مورد و ۴٬۲۰۹ عنصر و ۰ ناسازگاری (گزینشگرها در برابر
  مرتب‌سازی Metric، مثلث‌بندی استریو در برابر عمق تحلیلی،
  `reconstructScene` در برابر مرجع Q). کالیبراسیون تک و
  استریو روی دادهٔ بی‌نویز کاشته‌شده فاصلهٔ کانونی
  `[700 690]` و نقطهٔ اصلی `[320 240]` و اعوجاج
  `[-0.1 0.02]` را بازیابی کرد و خطای میانگین بازتصویر
  زیر 0.01 پیکسل ماند. مثال راهنمای هر ۲۰ نام تازه اجرا
  شد و ۱۶ نام بی‌سند با `exist` صفر رد شدند.
- `test_fuzz566.py` (بازاجرا): ۱۲ تست، ۱۰ گذر و ۲ پین
  (نحو نقطه‌ای D1 و فایل نایافت/پرسپکتیو D5)؛ فاز بذری
  ۳۹۰ مورد و ۲۳۹٬۶۲۶ عنصر و ناسازگاری ۰. پین‌های D3 و
  D4 و D6 برداشته شد و D2 و D5 و D7 به ماندهٔ صادقانه
  بازنویسی شد.
- همسایه: `test_compat565.py` با ۲۷ تست سبز ماند
  (۵ پین پیشین).
- شمار توابع داخلی: آغاز لاین ۴٬۴۴۸ و اکنون ۴٬۴۹۶؛ سهم
  این فایل ۲۰ نام تازه است (`selectStrongest` و
  `selectUniform` و `selectMetricThreshold` و
  `estimateCameraParameters` و `stereoParameters` و
  `rectifyStereoImages` و `fisheyeIntrinsics` و
  `undistortFisheyeImage` و `undistortFisheyePoints` و
  `pointTrack` و `triangulateMultiview` و
  `bundleAdjustment` و `reconstructScene` و
  `insertObjectAnnotation` و `acfObjectDetector` و
  `trainACFObjectDetector` و `peopleDetector` و
  `peopleDetectorACF` و `detect` و `binaryFeatures`) و
  ۱۶ بازنویسی روی نام موجود و باقی افزایش از لاین‌های
  موازی است.

## فایل‌ها

- ساخته شد: `ext_compat569.py` (۳٬۱۹۵ خط)،
  `test_compat569.py`، `compat569-fa.md`.
- ویرایش شد: `test_fuzz566.py` (برداشتن پین‌های D3 و D4 و
  D6 و بازنویسی D2 و D5 و D7 و سربرگ).
- `mr.py` دست نخورده است؛ هیچ قلابی افزوده نشد.
  `PHASES-fa.md` و `BACKLOG-fa.md` و `DOCS-fa.md` و
  `aot.py` و فایل لاین‌های دیگر دست نخورده است. وابستگی
  تازه‌ای نیامد؛ تنها NumPy و SciPy موجود به کار رفت.
- کامیت نشد؛ هماهنگ‌کننده یکپارچه می‌کند.
