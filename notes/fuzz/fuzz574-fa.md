# گام ۵۷۴ — ماندهٔ مستند Lidar Toolbox (لاین ۲)

## شاهد و روش

هستهٔ Lidar Toolbox پیش‌تر پوشش یافته بود و دوباره ساخته
نشد: گام ۴۶۶ هستهٔ ابر نقطه‌ای را فاز کرد و گام ۴۶۹
نقص‌های D1 تا D6 آن را بست؛ در آغاز این لاین هر سی‌وسه نام
`pointCloud` و `pcdownsample` و `pcdenoise` و `pcnormals` و
`pcfitplane` و `pcfitsphere` و `pcfitcylinder` و `pcsegdist`
و `pcmerge` و `pctransform` و `rigidtform3d` و
`affinetform3d` و `pcwrite` و `pcread` و
`removeInvalidPoints` و `findPointsInROI` و `select` و
`pcshow` و `pcregistericp` و `pcregisterndt` و
`pcregistercpd` و `pcorganize` و `lidarParameters` و
`pc2scan` و `pcfitcuboid` و `segmentGroundFromLidarData` و
`pccat` و `pcalign` و `pcmedian` و `pcbin` و
`blockedPointCloud` و `lidarScan` و `getblock` و `gather`
builtin بودند (شمار builtin در آغاز لاین ۴٬۴۹۶) و دست
نخوردند. این گام ماندهٔ مستند و غایب را ساخت: بیست‌وهشت
نام `planeModel` و `sphereModel` و `cylinderModel` و
`cuboidModel` و `findNearestNeighbors` و
`extractFPFHFeatures` و `extractEigenFeatures` و
`pcmatchfeatures` و `pcshowMatchedFeatures` و `pcshowpair` و
`scanContextDescriptor` و `lasFileReader` و `lasFileWriter`
و `readPointCloud` و `writePointCloud` و
`lidarPointAttributes` و `estimateLidarCameraTransform` و
`projectLidarPointsOnImage` و `fuseCameraToLidar` و
`bboxCameraToLidar` و `bboxLidarToCamera` و
`detectRectangularPlanePoints` و `lidarCameraCalibrator` و
`pcplayer` و `pcviewer` و `pcfitcuboidalign` و
`estgeotform3d` و `showShape`؛ سهم این لاین +۲۸ نام، پیش
از سهم لاین‌های موازی همان اجرا.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `planeModel` با بردار 1x4 پارامتر و
`Normal` نانرمال‌شده و `d` فاصله از مبدأ در راستای نرمال؛
`cuboidModel` با `Parameters` نه‌تایی
[xctr yctr zctr xlen ylen zlen xrot yrot zrot] و مثال
[11.4873 8.5997 -1.6138 3.6713 1.3220 1.7576 0 0 0.9999] و
`Center` و `Dimensions` و `Orientation` درجه‌ای؛
`findNearestNeighbors(ptCloud,point,K)` با صورت `camMatrix`
چهار در سه و گزینه‌های `Sort` و `MaxLeafChecks` و خروجی
ستونی `indices` و `dists`؛ `lasFileWriter` با
`PointDataFormat` پیش‌فرض 3 و قالب‌های 0 و 1 و 2 و 3 و 6 و
7 و 8 و `XYZScale` و `XYZOffset` و پسوند پیش‌فرض `.laz` و
پشتیبانی تا LAS 1.4 و فقط ابر ناسازمان‌یافته؛
`readPointCloud` با پالایهٔ `Classification` و خروجی دوم
`lidarPointAttributes` و `writePointCloud` با سه ورودی برای
حفظ ویژگی‌ها؛ `estimateLidarCameraTransform` با
`ptCloudPlanes` و `imageCorners` به صورت 4x2xP یا 4x3xP و
`intrinsics` و `Lidar3DCorners` و خروجی `[tform,errors]`؛
`projectLidarPointsOnImage(ptCloudIn|worldPoints,intrinsics,
tform)` با `ImageSize` و `[imPts,indices]`؛
`fuseCameraToLidar(I,ptCloud,intrinsics,cameraToLidarTform)`؛
`bboxCameraToLidar(bboxesCamera,ptCloudIn,intrinsics,tform)`
با `ClusterThreshold` پیش‌فرض 1 و خروجی N-by-9 و `indices`
و `boxesUsed`؛ `bboxLidarToCamera(bboxesLidar,intrinsics,
tform[,L])` با `ProjectedCuboid` و خروجی M-by-4 به صورت
[x y width height]؛ `detectRectangularPlanePoints` با
`planeDimensions` میلی‌متری و `MinDistance` و `ROI` و
`RemoveGround` و خروجی `[ptCloudPlanes,ptCloudUsed,
indicesCell]`؛ `estgeotform3d` با `MaxDistance` پیش‌فرض 1.5
و `MaxNumTrials` پیش‌فرض 1000 و `[tform,inlierIndex,status]`
و قرارداد premultiply؛ و `extractFPFHFeatures` و
`pcmatchfeatures` با `Method` و `pcshowMatchedFeatures` و
`pcshowpair` و `pcplayer` و `pcviewer` و
`scanContextDescriptor` و `extractEigenFeatures` و
`showShape` و `pcfitcuboidalign` از فهرست‌های رسمی توابع
Lidar و Point Cloud. شیءها ساختار خانه‌اند با میدان کلاس
درونی `LidarClass574`؛ LAS واقعی با سرآیند 227 بایتی و نشان
LASF و قالب‌های نقطهٔ 0 تا 3 و 6 تا 8 نوشته و خوانده
می‌شود؛ هندسه و کالیبراسیون با جبر تحلیلی (Kabsch و تصویر
دوربین سوراخ‌سوزنی) ساخته شد. لنگرهای مستند عیناً در
نگهبان سنجیده شدند: مثال `cuboidModel` و پیش‌فرض قالب 3 در
`lasFileWriter` و هندسهٔ 3-4-5 در `findNearestNeighbors`.
ثبت ماژول با glob خودکار `ext_*.py` در `mr.py` است؛
`mr.py` و `aot.py` دست نخوردند.

شاهد، فازینگ بذردار سه‌بذری (574574 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است: ۷۰۸ کیس و
۳۳۱٬۲۵۱ عنصر و ناهمخوانی از ۳۳۱٬۲۵۱ (نبود نام) به صفر،
به‌علاوهٔ ۲۸ کیس ورودی نامعتبر قیدشکن. بخش‌ها در هر بذر:
۳۰ کیس مدل‌ها و `pcfitcuboidalign` در برابر پارامتر کاشته‌شده
و کران تحلیلی؛ ۳۰ کیس `findNearestNeighbors` در برابر
`scipy.spatial.cKDTree`؛ ۲۰ کیس `extractFPFHFeatures` با
شکل 33 ستونی و جمع یک هر گروه یازده‌بینی و ناوردایی چرخشی
(با رواداری لبهٔ بین و تساوی جابه‌جایی جفت) و تطبیق خودی
`pcmatchfeatures`؛ ۱۵ کیس `extractEigenFeatures` روی خط و
صفحهٔ کاشته‌شده با مرکز تحلیلی؛ ۱۵ کیس
`scanContextDescriptor` در برابر بین‌بندی تحلیلی
جداگانه‌نوشتهٔ نگهبان؛ ۲۱ کیس رفت‌وبرگشت LAS در هر هفت
قالب 0 و 1 و 2 و 3 و 6 و 7 و 8 با وارسی بایتی مستقل
سرآیند و رکورد و پالایهٔ `Classification`؛ ۵ کیس LAS
دست‌ساختهٔ نگهبان (قالب 1) که خوانندهٔ تراز خواند؛ ۳۰ کیس
`projectLidarPointsOnImage` با چرخش و انتقال تصادفی در
برابر تصویر تحلیلی دوربین؛ ۲۰ کیس `fuseCameraToLidar` و هر
دو جهت `bbox` در برابر نمونه‌برداری و گوشهٔ تحلیلی؛ ۲۰
کیس `estimateLidarCameraTransform` با بازیابی دقیق تبدیل
کاشته‌شده و `detectRectangularPlanePoints` روی صفحهٔ
مستطیلی کاشته‌شده با پرت؛ ۲۰ کیس `estgeotform3d` در هر سه
نوع rigid و similarity و affine با پرت کاشته‌شده؛ و ۱۰
کیس نمایشگرها و `lidarCameraCalibrator` با شمار و حدهای
تحلیلی. دوازده نام بی‌سند رد شد و `exist` صفر می‌دهند:
`lasread` و `laswrite` و `lasinfo` و `pc2image` و
`segmentLidarData` و `detectLidarObject` و
`cuboidObjectDetector` و `lidarObjectTracker` و
`pcinterpolate` و `pcfeatures` و `downsampleLidarData` و
`extractOusterLidarFields`. نگهبان `test_fuzz574.py` یازده
تست دارد: چهار گذر و هفت شکست مورد انتظار. مثال راهنمای
هر بیست‌وهشت نام خودبسنده اجرا شد.

## کاتالوگ انحراف‌ها

- D1: شیء ساختار خانه است: `class(m)` برابر `'struct'`
  است نه `'planeModel'` و مانند آن برای خواننده و
  نویسندهٔ LAS. نگهبان دارد.
- D2: LAZ فشرده خوانده و نوشته نمی‌شود و خطای نام‌دار
  می‌دهد؛ فقط LAS بی‌فشردگی راه دارد، هرچند پسوند
  پیش‌فرض مستند `.laz` است. نگهبان دارد.
- D3: خواننده‌های PCAP و E57 و IDC ساخته نشده‌اند:
  `velodyneFileReader` و `ousterFileReader` و
  `hesaiFileReader` و `e57FileReader` و `ibeoLidarReader`
  غایب‌اند. نگهبان دارد.
- D4: آشکارسازهای یادگیری عمیق ساخته نشده‌اند:
  `pointPillarsObjectDetector` و
  `squeezesegv2ObjectDetector` و
  `pointnetplusObjectDetector` غایب‌اند. نگهبان دارد.
- D5: نمایشگرها (`pcshowpair` و `pcshowMatchedFeatures` و
  `pcplayer` و `pcviewer` و `showShape`) ساختار خانه با
  شمار و حدهایند، نه Axes واقعی و نه نمایش سه‌بعدی.
  نگهبان دارد.
- D6: نرمال‌سازی `extractFPFHFeatures` جمع یک هر گروه
  یازده‌بینی است و برابری عددی با MATLAB زنده (از جمله
  مقیاس صدی PCL) وارسی نشده است؛ `extractEigenFeatures`
  و `scanContextDescriptor` نیز تقریب تحلیلی‌اند.
  نگهبان دارد.
- D7: `estimateCheckerboardCorners3d` و
  `estimateBoardCornersCamera` و
  `estimateBoardCornersLidar` ساخته نشده‌اند؛
  `estimateLidarCameraTransform` با گوشه‌های سه‌بعدی یا
  صفحهٔ ابر کار می‌کند و صورت `imageCorners` دوبعدی
  خطا می‌دهد. نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): چند معنا در متن صفحه‌های
  خوانده‌شده نیامد و وریفای نشده‌اند: علامت `d` در
  `planeModel` (خانه قرارداد `pcfitplane` گام ۴۶۶ را نگه
  داشت) و شمار پارامتر و `Height` پیش‌فرض
  `cylinderModel`؛ پیش‌فرض `Sort` در
  `findNearestNeighbors`؛ پیش‌فرض‌های `NumNeighbors` و
  نرمال‌های FPFH و تعریف دقیق هشت ویژگی
  `extractEigenFeatures` و شمار حلقه و قطاع و شعاع
  `scanContextDescriptor`؛ پیش‌فرض‌های `MatchThreshold` و
  `RejectRatio` در `pcmatchfeatures`؛ نسخه و مقیاس و
  آفست پیش‌فرض نویسندهٔ LAS و نام ستون‌های
  `ClassificationInfo` و نوع `GPSTimeLimits` (خانه بردار
  عددی است نه duration) و میدان‌های دقیق
  `lidarPointAttributes`؛ میدان‌های struct خطای
  `estimateLidarCameraTransform` و ترتیب گوشه‌های صفحه و
  ترتیب چرخش اویلر مکعب در `bbox`ها و پالایهٔ لبه با
  `L` در `bboxLidarToCamera` و خوشه‌بندی دقیق
  `bboxCameraToLidar`؛ پیش‌فرض `MinDistance` و آستانهٔ
  پذیرش `detectRectangularPlanePoints`؛ و امضای دقیق
  `showShape` و `pcplayer` و `pcviewer`. برابری عددی با
  MATLAB زنده وارسی نشده است.
