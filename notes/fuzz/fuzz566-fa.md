# گام ۵۶۶ — ماندهٔ هستهٔ Computer Vision Toolbox (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، ماندهٔ هستهٔ Computer Vision Toolbox، در
تراز پوشش نیافته بود: هیچ‌یک از نام‌های
`detectSURFFeatures` و `detectSIFTFeatures` و
`detectORBFeatures` و `detectBRISKFeatures` و
`detectKAZEFeatures` و `detectMSERFeatures` و
`SURFPoints` و `SIFTPoints` و `ORBPoints` و
`BRISKPoints` و `KAZEPoints` و `cornerPoints` و
`MSERRegions` و `cameraIntrinsics` و `cameraParameters` و
`undistortPoints` و `undistortImage` و `pointsToWorld` و
`worldToImage` و `extrinsics` و `intrinsics` و
`triangulate` و `estimateFundamentalMatrix` و
`estimateEssentialMatrix` و `generateCheckerboardPoints` و
`detectCheckerboardPoints` و `estimateWorldCameraPose` و
`cameraProjection` در آغاز لاین builtin نبود و با
`mr.BUILTINS` و `exist` وارسی شد؛ شمار builtin در آغاز
لاین ۴٬۴۰۴ بود و با سهم این لاین بیست‌وهشت نام مستند
افزوده شد، پیش از سهم لاین‌های موازی همان اجرا.
`detectHarrisFeatures` و `detectFASTFeatures` و
`extractFeatures` و `matchFeatures` پیش‌تر پوشش یافته
بودند و دست نخوردند.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `detectSURFFeatures` با
`MetricThreshold` و `NumOctaves` و `NumScaleLevels` و
`ROI` و مثال `MetricThreshold` برابر 100؛
`detectSIFTFeatures` با `ContrastThreshold` پیش‌فرض
0.0133 و `EdgeThreshold` پیش‌فرض 10 و
`NumLayersInOctave` پیش‌فرض 3 و `Sigma` پیش‌فرض 1.6؛
`detectORBFeatures` با `ScaleFactor` و `NumLevels` و
`ROI` و مثال `ScaleFactor` برابر 1.01 و `NumLevels`
برابر 3 و کمینهٔ 63 در 63 برای هر سطح؛
`detectBRISKFeatures` با `MinContrast` و
`detectKAZEFeatures` با `Threshold` و `NumOctaves` و
`NumScaleLevels`؛ `detectMSERFeatures` با
`ThresholdDelta` در بازهٔ (0,100] و `RegionAreaRange` و
`MaxAreaVariation` و `ROI` و مثال `RegionAreaRange`
برابر [30 14000]؛ `SURFPoints` با `Location` و `Count` و
`Scale` و `Metric` و `Orientation` و
`SignOfLaplacian`؛ `cameraIntrinsics(focalLength,
principalPoint,imageSize)` با مثال focalLength برابر
[309.4362 344.2161] و principalPoint برابر
[318.9034 257.5352] و imageSize برابر [480 640] و
`RadialDistortion` و `TangentialDistortion` و `Skew` و
`K`؛ مدل اعوجاج شعاعی x(1+k1 r^2+k2 r^4+k3 r^6) و مماسی
[2 p1 x y + p2(r^2+2x^2) , p1(r^2+2y^2)+2 p2 x y]؛
`cameraParameters` با `IntrinsicMatrix` و
`RadialDistortion` دو یا سه یا شش‌ضریبی و
`TangentialDistortion` و `ImageSize` و `Intrinsics`؛
`undistortImage` با `OutputView` پیش‌فرض same و full و
valid و `FillValues` و interp؛ `undistortPoints`؛
`pointsToWorld(intrinsics,rotationMatrix,
translationVector,imagePoints)` روی صفحهٔ X-Y و
`worldToImage` و `extrinsics(imagePoints,worldPoints,
cameraParams)` با دست‌کم چهار نقطهٔ هم‌صفحه و خروجی
rotationMatrix سه‌درسه و translationVector یک‌درسه؛
`triangulate` با ماتریس‌های camProjection و
`reprojectionErrors` و `validIndex`؛
`estimateEssentialMatrix` با `MaxNumTrials` و
`Confidence` در (0,100) و `MaxDistance` و مثال
`MaxNumTrials` برابر 500؛ `estimateFundamentalMatrix` با
`Method` و `NumTrials` و `DistanceThreshold` و
`Confidence`؛ `generateCheckerboardPoints(boardSize,
squareSize)` با M=(boardSize(1)-1)(boardSize(2)-1) و
نقطهٔ [0,0] گوشهٔ پایین‌راست مربع بالا-چپ و مثال [8 8]
با squareSize برابر 10؛ `detectCheckerboardPoints` با
boardSize و شکست با imagePoints تهی و boardSize برابر
[0,0]؛ `estimateWorldCameraPose` با دست‌کم چهار نقطه و
`MaxNumTrials` و `Confidence` و `MaxReprojectionError` و
worldOrientation و worldLocation و inliers و status؛ و
`cameraProjection` با camProjection برابر
K*[tform.R tform.Translation']. شیءها ساختار خانه‌اند با
میدان کلاس درونی `CVClass566`؛ آشکارسازهای لکه‌ای با
بیشینهٔ موضعی لاپلاسین گاوسی مقیاس‌نرمال در فضای مقیاس،
آشکارسازهای گوشه‌ای با پاسخ هریس در هرم مقیاس، و MSER
با مؤلفه‌های همبند پایدار میان آستانه‌ها ساخته شدند؛
هندسهٔ دوربین با تصویر پین‌هول، وارون‌سازی تکراری
اعوجاج، برخورد پرتو با صفحهٔ z=0، هموگرافی صفحه‌ای برای
`extrinsics`، DLT برای ژست و مثلث‌بندی، و هشت‌نقطه‌ای
نرمال‌شده با تصویرکردن روی منیفلد اساسی برای
`estimateEssentialMatrix` ارزیابی می‌شود. لنگرهای مستند
عیناً در نگهبان سنجیده شدند: مثال `cameraIntrinsics` و
پیش‌فرض‌های اعوجاج و Skew صفر؛ `IntrinsicMatrix`
پانصدی و بازیابی آن با `intrinsics`؛ صفحهٔ [8 8] با
49 نقطه و دو نقطهٔ نخست [0,0] و [0,10]؛ و آشکارسازی
SURF و MSER روی مربع کاشته‌شده. ثبت ماژول با glob
خودکار `ext_*.py` در `mr.py` است؛ `mr.py` و `aot.py` و
`PHASES-fa.md` و `DOCS-fa.md` دست نخوردند.

شاهد، فازینگ بذردار سه‌بذری (566566 و 2718 و 42، در خود
نگهبان) در برابر مرجع تحلیلی جداگانه‌نوشته است:
۳۹۰ کیس و ۲۳۹٬۶۲۶ عنصر و ناهمخوانی از ۲۳۹٬۶۲۶
(نبود نام) به صفر، به‌علاوهٔ ۳۴ کیس ورودی نامعتبر
قیدشکن. بخش‌ها در هر بذر: ۴۰ کیس هندسهٔ دوربین با
فاصلهٔ کانونی و نقطهٔ اصلی و اعوجاج شعاعی و مماسی و
Skew و چرخش و انتقال تصادفی که `worldToImage` در برابر
تصویر پین‌هول مستقل و رفت‌وبرگشت `pointsToWorld` و
`undistortPoints` روی نقطه‌های اعوجاج‌یافتهٔ مرجع و
`cameraProjection` و `triangulate` دو دوربینه با خطای
بازتصویر و validIndex سنجیده شد؛ ۳۰ کیس `extrinsics` و
`estimateWorldCameraPose` و ماتریس بنیادی و اساسی که
بازیابی چرخش و انتقال و جهت و مکان دوربین و قید اپی‌پولار
و مقادیر تکین [1,1,0] ماتریس اساسی و inlierها سنجیده
شد؛ ۳۰ کیس آشکارساز با لکهٔ گاوسی و مربع کاشته‌شده در
جای تصادفی که نزدیک‌ترین نقطهٔ SURF و SIFT و KAZE به
مرکز لکه و نزدیک‌ترین نقطهٔ ORB و BRISK به گوشه‌های
مربع و مرکز MSER به مرکز مربع سنجیده شد؛ و ۳۰ کیس
صفحهٔ شطرنجی و شیء نقطه و `undistortImage` که
`generateCheckerboardPoints` و
`detectCheckerboardPoints` در برابر شبکهٔ مرجع و
Location و Metric و Scale شیءها و همانی‌بودن تاب‌برداشت
بی‌اعوجاج روی کل تصویر سنجیده شد. دوازده نام بی‌سند رد
شد و `exist` صفر می‌دهند: `surfFeatures` و
`siftFeatures` و `orbFeatures` و `briskFeatures` و
`kazeFeatures` و `cameraModel` و `pinholeCamera` و
`checkerboardPoints` و `fundamentalMatrix` و
`essentialMatrix` و `featurePoints` و `detectFeatures`.
نگهبان `test_fuzz566.py` دوازده تست دارد: پنج گذر و هفت
شکست مورد انتظار. مثال راهنمای هر بیست‌وهشت نام
خودبسنده اجرا شد.

## کاتالوگ انحراف‌ها

- D1: شیء ساختار خانه است: `class(k)` برابر `'struct'`
  است نه `'cameraIntrinsics'` و روش‌های شیء
  (`selectStrongest` و `selectUniform` و
  `selectMetricThreshold`) ساخته نشده‌اند. نگهبان دارد.
- D2: برآوردگرهای کالیبراسیون (`estimateCameraParameters`
  و `stereoParameters` و `estimateStereoParameters` و
  `rectifyStereoImages`) ساخته نشده‌اند؛
  `cameraParameters` فقط نگهدارندهٔ پارامتر است.
  نگهبان دارد.
- D3: آشکارسازها تقریب تحلیلی‌اند (LoG و هریس و مؤلفهٔ
  پایدار)، نه الگوریتم دقیق OpenCV متلب؛ شمار و Metric
  نقطه‌ها با MATLAB زنده برابر نیست و یکپارچگی با
  `extractFeatures` موجود وارسی نشده است. نگهبان دارد.
- D4: `fisheyeIntrinsics` و `undistortFisheyeImage`
  ساخته نشده‌اند و بوم `OutputView` برابر full و valid
  از کران نقطه‌های مرزی برگرفته می‌شود، نه عین قرارداد
  متلب؛ interp برابر cubic به bilinear فرو می‌نشیند.
  نگهبان دارد.
- D5: `detectCheckerboardPoints` فقط صفحهٔ هم‌محور در
  تصویر خاکستری را می‌یابد؛ ورودی نام فایل و صفحهٔ
  چرخیده و `PartialDetections` واقعی ساخته نشده است.
  نگهبان دارد.
- D6: صورت `triangulate` با `stereoParameters` و
  `bundleAdjustment` و `reconstructScene` و
  `triangulateMultiview` ساخته نشده‌اند. نگهبان دارد.
- D7: آشکارسازهای شیء (`cascadeObjectDetector` و
  `peopleDetector` و `acfObjectDetector`) و
  `insertObjectAnnotation` ساخته نشده‌اند. نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): چند معنا در متن صفحه‌های
  خوانده‌شده نیامد و وریفای نشده‌اند: پیش‌فرض‌های
  `MetricThreshold` برابر 1000 و `NumOctaves` برابر 3 و
  `NumScaleLevels` برابر 4 در SURF و مقیاس Metric آن
  (قدرمطلق LoG در 1e4)؛ `ScaleFactor` برابر 1.2 و
  `NumLevels` برابر 8 در ORB؛ `MinContrast` برابر 0.2 و
  `MinQuality` برابر 0.01 و `NumOctaves` برابر 4 در
  BRISK؛ `Threshold` برابر 0.01 و `NumOctaves` برابر 3
  و `NumScaleLevels` برابر 4 در KAZE؛ `ThresholdDelta`
  برابر 2 و `RegionAreaRange` برابر [30 14000] و
  `MaxAreaVariation` برابر 0.25 در MSER؛ Scale پیش‌فرض
  شیءهای نقطه و مختصات یک‌مبنای مرکز پیکسل در Location
  و ترتیب ستونی نقطه‌های صفحهٔ شطرنجی؛ جای Skew در K
  (K(1,2)=Skew) و `IntrinsicMatrix` برابر ترانهادهٔ K و
  قرارداد پس‌ضربی rotationMatrix در `extrinsics` و
  `pointsToWorld` و `worldToImage`؛ پیش‌فرض‌های
  `DistanceThreshold` برابر 0.01 و `NumTrials` برابر
  2000 و `MaxDistance` برابر 1 و `MaxNumTrials` برابر
  1000 و `Confidence` برابر 99 و
  `MaxReprojectionError` برابر 1 و میانگین‌بودن
  `reprojectionErrors` و NaN برای نقطهٔ پشت دوربین و
  newOrigin در `undistortImage` با cameraParameters؛ و
  نرمال‌سازی شدت تصویر بزرگ‌تر از 1 با تقسیم بر بیشینه.
  برابری عددی با MATLAB زنده وارسی نشده است.
