# گام ۵۷۷ — مسیر ۱ (سازگاری): بستن کاتالوگ D1 تا D8 لیدار گام ۵۷۴

تاریخ: ۲۶ دسامبر ۲۰۲۶. مبنا: `fuzz574-fa.md` و روش ثبت و بازنویسی
`ext_compat573.py`. همهٔ کار در `ext_compat577.py` نشسته است؛
`mr.py` و پرونده‌های مسیرهای دیگر دست‌نخورده‌اند و هیچ commitی
انجام نشده است. شمار builtins از ۴۵۴۳ به ۴۵۵۸ رسید: **۱۵ نام
تازه** و **۲۲ بازنویسی**.

نام‌های تازه: `eigenFeature`، `velodyneFileReader`،
`ousterFileReader`، `hesaiFileReader`، `e57FileReader`،
`ibeoLidarReader`، `readFrame`، `hasFrame`، `readMessages`،
`hasPointCloud`، `readCRS`، `pointPillarsObjectDetector`،
`estimateCheckerboardCorners3d`، `estimateBoardCornersCamera`،
`estimateBoardCornersLidar`.

بازنویسی‌ها: `class`، `isa`، `isobject`، `fieldnames`،
`properties`، `methods`، `disp`، `length`، `isempty`، `size`،
`extractEigenFeatures`، `scanContextDescriptor`،
`pcmatchfeatures`، `pcshowpair`، `pcshowMatchedFeatures`،
`lasFileWriter`، `writePointCloud`، `lasFileReader`،
`readPointCloud`، `reset`، `detect`،
`estimateLidarCameraTransform`.

شاهد هر بستن، مثال مستند یا سنجش تحلیلی مستقل است؛ آن‌چه در
مستندات رسمی یافت نشد، پین ماند و ساخته نشد. برابری عددی با
MATLAB زنده هیچ‌جا ادعا نمی‌شود.

## حکم هر نقص

### D1 — نیمه‌بسته

پروتکل شیء برای شیءهای `LidarClass574` نشست: `class` نام کلاس
را برمی‌گرداند (`planeModel`، `lasFileWriter`،
`velodyneFileReader`، `pointPillarsObjectDetector` و مانند
آن‌ها)، `isa` و `isobject` درست‌اند، `fieldnames` و
`properties` فقط میدان‌های عمومی را نشان می‌دهند، `methods`
روش‌های مستند را فهرست می‌کند، `disp` سرخط
«planeModel with properties» را چاپ می‌کند و `length` و
`isempty` و `size` اندازهٔ آرایهٔ شیء را می‌دهند. پین D1 در
`test_fuzz574.py` بسته و به آزمون عادی بدل شد.
باقی‌مانده در پین نگهبان تازه: پایه هنوز struct خانه است و
نحو نقطه‌ای روش (`reader.readFrame(...)`) به قلاب `mr.py`
نیاز دارد؛ خواننده‌ها معنای مقداری دارند، پس `readFrame(reader)`
پیاپی `CurrentTime` فراخواننده را پیش نمی‌برد و صورت
شماره‌دار `readFrame(reader,frameNumber)` راه مطمئن است.

### D2 — پین ماند

LAZ فشرده (LASzip) ساخته نشد و .laz ساختگی داده نمی‌شود؛
خطای نام‌دار گام ۵۷۴ برقرار است. پین D2 در هر دو نگهبان
برجاست.

### D3 — نیمه‌بسته

هر پنج خواننده با امضای مستند ثبت شدند و پین D3 بسته شد.
شاهدها: `velodyneFileReader(fileName,deviceModel)` و
`hesaiFileReader(fileName,deviceModel)` با deviceModel
اجباری، `ousterFileReader(pcapFileName,calibrationFile)` با
calibration JSON اجباری، `e57FileReader(fileName)` با
ویژگی‌های `FileName` و `FormatName` و `GUID` و `Version` و
`LibraryVersion` و `CreationDate` و `NumPointClouds` و
`PointCloudIndex` و روش‌های `readPointCloud` و
`hasPointCloud` و `readCRS` و `reset`، و
`ibeoLidarReader(fileName)` با `readMessages`.
تجزیهٔ PCAP واقعی است (magicهای دو سو، Ethernet و raw IP و
Linux cooked، IPv4/UDP) و قاب VLP-16 از روی دفترچهٔ Velodyne
گشوده می‌شود: بار ۱۲۰۶ بایتی، دوازده بلوک ۱۰۰ بایتی، پرچم
FFEE، آزیموت بر حسب صدم درجه، واحد فاصله ۲ میلی‌متر و جدول
زاویهٔ عمودی شانزده کانال؛ در آزمون، ۳۸۴ نقطهٔ قاب دست‌ساخته
با مختصات تحلیلی کانال صفر و شدت ۷۷ سنجیده شد.
خواندن E57 واقعی است: سربرگ ۴۸ بایتی ASTM-E57، صفحه‌های
۱۰۲۴ بایتی با CRC چهاربایتی، XML، و CompressedVector با
بسته‌های داده و bytestreamهای bit-packشده؛ میدان‌های Float و
Integer و ScaledInteger، مختصات کارتزین و کروی، رنگ و شدت و
طبقه‌بندی، pose و CRS خوانده می‌شوند و در آزمون پروندهٔ
دست‌ساختهٔ ۵۰ نقطه‌ای عیناً برگشت.
باقی‌مانده در پین: کالیبراسیون مدل‌های دیگر Velodyne، بار
دادهٔ Ouster و Hesai و پیام‌های IDC ایبئو خطای صادقانهٔ
نام‌دار می‌دهند.

### D4 — نیمه‌بسته، با اصلاح کاتالوگ

`pointPillarsObjectDetector(pcRange,class,anchorBox)` با
ویژگی‌های مستند نشست: `VoxelSize` پیش‌فرض `[0.16 0.16]`،
`NumPillars` پیش‌فرض 12000، `NumPointsPerPillar` پیش‌فرض
100، `ModelName` پیش‌فرض `' '` و `PointCloudRange`
شش‌عنصری؛ `detect` گزینه‌های مستند `Threshold` (پیش‌فرض
0.5) و `SelectStrongest` (پیش‌فرض true) و `MiniBatchSize`
(پیش‌فرض 8) را وارسی می‌کند و سپس، چون شبکهٔ آموزش‌دیده و
موتور یادگیری عمیق در خانه نیست، خطای صادقانه می‌دهد.
اصلاح لازم: `squeezesegv2ObjectDetector` و
`pointnetplusObjectDetector` نام MathWorks نیستند؛ سطح رسمی
فقط `squeezesegv2Layers` و `pointnetplusLayers` است. از این
رو آن دو نام ساخته نشدند و نگهبان بودنشان را صفر می‌سنجد؛
پین D4 در `test_fuzz574.py`، که هر سه نام را می‌خواست،
برجاست.

### D5 — نیمه‌بسته

شیءهای نمایش پروتکل D1 را گرفتند و گزینهٔ مستند `Method` با
`overlay` پیش‌فرض و `montage` در `pcshowpair` و
`pcshowMatchedFeatures` پذیرفته و نگه داشته می‌شود؛ `class`
آن‌ها `'axes'` و `'pcplayer'` و `'pcviewer'` است. رسم واقعی
و کلاس `'matlab.graphics.axis.Axes'` در پین ماند؛ کلاس
ساختگی داده نشد.

### D6 — نیمه‌بسته

`extractEigenFeatures` به بردار هفت‌عنصری مستند
[linearity، planarity، scattering، omnivariance،
anisotropy، eigenentropy، changeInCurvature] اصلاح شد و
خروجی دوم `segments` و سازندهٔ `eigenFeature` نشست؛ خط و
صفحهٔ تحلیلی و مرکزها و شمار segmentها سنجیده شدند.
`scanContextDescriptor` گزینه‌های مستند گرفت: `NumBins`
پیش‌فرض `[20 60]`، `MinPointsPerBin` پیش‌فرض 5،
`SensorOrigin` پیش‌فرض `[0 0]` و `RadialRange`؛ گزینه‌های
خانهٔ گام ۵۷۴ نیز برای نگهبان پیشین پذیرفته می‌مانند.
`pcmatchfeatures` صورت دوورودی ویژگی‌ها را گرفت و
`RejectRatio` پیش‌فرض 0.95 است.
باقی‌مانده در پین: مقیاس ×۱۰۰ برای FPFH در مستندات MathWorks
یافت نشد، پس نرمال‌سازی جمع-۱ ماند و پین D6 برجاست.

### D7 — نیمه‌بسته

هر سه تابع گوشهٔ صفحه نشستند و پین D7 بسته شد:
`estimateBoardCornersCamera` با صورت‌های checkerboard و
charuco-board و aprilgrid و custom، `Padding` میلی‌متری،
گوشه‌های 4x3xP متری و `boardSize` میلی‌متری؛
`estimateBoardCornersLidar(ptCloudArr,clusterThreshold,boardSize)`
با خوشه‌بندی فاصله، برازش صفحه و گزینه‌های
`PlaneFitDistance` و `ROI`؛ و
`estimateCheckerboardCorners3d(I,intrinsics,checkerSize)` با
خروجی‌های `boardSize` و `imagesUsed`.
صورت `imageCorners` دوبعدی 4x2xP در
`estimateLidarCameraTransform` با PnP (DLT و پالایش
گاوس–نیوتن) حل می‌شود. شاهدها کاشته‌شده‌اند: تبدیل معلوم
صفحهٔ شطرنجی عیناً بازیابی شد، مستطیل کاشته‌شدهٔ لیدار با
برون‌افتاده‌ها گوشه‌های دقیق داد، تصویر شطرنجی مصنوعی
گسترهٔ 0.5×0.4 متر و `boardSize` برابر `[500 400]` داد و
PnP تبدیل کاشته‌شده را با خطای زیر 1e-9 برگرداند.
برچسب نامطمئن: ترتیب گوشه‌ها، جهت `Padding`، ترتیب شبکهٔ
ChArUco و AprilGrid و پیش‌فرض `PlaneFitDistance` (0.05 از
مثال مستند) در متن صفحه‌ها ثابت نشد و در کد و این گزارش
نامطمئن خوانده می‌شود. تک‌صفحهٔ تخت در PnP دو جواب دارد؛
فاز نگهبان با دو صفحه سنجیده شد.

### D8 — جزئی

پیش‌فرض‌های وارسی‌شده نشستند: `lasFileWriter` با
`LasVersion` پیش‌فرض `"latest"` و `XYZScale` و `XYZOffset`
پیش‌فرض `"auto"` (فرمول دقیق auto نامطمئن ماند و مقدار عددی
پیشین در درون به کار می‌رود)؛ `lasFileReader` با `Count` و
`NumReturns` و `NumClasses` و `FileSourceID` و `ProjectID` و
`GPSTimeLimits` از نوع duration؛ معادلهٔ صفحهٔ `planeModel`
به صورت ax+by+cz=d با `Normal` نرمال‌نشده؛ پیش‌فرض‌های
scan-context و PointPillars و بردار هفت‌عنصری eigen که در
بالا آمد. پیامد مستند: با `LasVersion` پیش‌فرض `"latest"`،
`PointDataFormat` برابر 6 پذیرفته است؛ نگهبان ۵۷۴ از 6 به
11 اصلاح شد.
نامطمئن‌های باقی: معنای دقیق `NumClasses`، واحد و میدان‌های
خطای `estimateLidarCameraTransform` در صورت دوبعدی (پیکسل)،
`InitialTransform` پذیرفته اما در مقداردهی PnP به کار
نمی‌رود، و همهٔ موارد D8 گام ۵۷۴ که در بالا نیامد.

## عددها

- نگهبان تازه `test_compat577.py`: ۲۳ آزمون، ۱۷ گذر و ۶
  expectedFailure (D1 نحو نقطه‌ای، D2، D3 بار داده، D4
  detect، D5 Axes، D6 مقیاس FPFH)؛ فاز بذرشده ۴۰ مورد و
  ۵۳۰ عنصر و ۰ ناسازگاری.
- `test_fuzz574.py`: ۱۱ آزمون، گذر با ۴ پین باقی (D2 و D4 و
  D5 و D6)؛ فاز ۷۰۸ مورد و ۳۳۱٬۲۵۱ عنصر و ۰ ناسازگاری.
  پین‌های D1 و D3 و D7 به آزمون عادی بدل شدند.
- همسایه `test_compat573.py`: ۲۰ آزمون، گذر با ۴
  expectedFailure؛ فاز ۳۲ مورد و ۱۲۳۶ عنصر و ۰ ناسازگاری.
- مثال راهنمای ۱۵ نام تازه و ۱۱ بازنویسی اجراپذیر سنجیده و
  گذشت.
- builtins: ۴۵۴۳ ← ۴۵۵۸ (+۱۵).

آزمون‌ها نخست در کپی جدا اجرا شدند، زیرا `ext_fuzz578.py`
مسیر ۲ هنگام کار ناتمام بود؛ پس از کامل‌شدن آن، هر سه نگهبان
درجا نیز با هم گذشتند: ۵۴ آزمون، OK با ۱۴ expectedFailure
(builtins درجا با سهم مسیر ۲: ۴۵۸۶).

## پرونده‌ها

- ساخته: `ext_compat577.py`، `test_compat577.py`،
  `compat577-fa.md`.
- دگرگون: `test_fuzz574.py` (فقط سه پین بسته‌شده، یک ورودی
  نامعتبر و یادداشت سربرگ).
- commit انجام نشد؛ `PHASES-fa.md` دست نخورد.
