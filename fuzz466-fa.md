# گام ۴۶۶ — فازینگ هستهٔ Lidar / ابر نقطه‌ای (Lane 2)

## شاهد و روش

خانوادهٔ برگزیده Lidar Toolbox و هستهٔ ابر نقطه‌ای آن است؛
خانواده‌ای نو برای خانه: در `PHASES-fa.md` و همهٔ `fuzz*-fa.md`
هیچ نشانی از lidar و pointCloud و pcfit و pcdownsample نیست
(تنها Robotics گام ۴۳۴ و Sensor Fusion گام ۴۶۲ همسایه‌اند).
پیش از ساخت هر ۱۷ نام زیر در `mr.BUILTINS` غایب بودند
(بردار حضور همه false، شمار builtinها ۳٬۶۰۱)؛ پس از ساخت
۳٬۶۱۸ شد (+۱۷، مشاهدهٔ همین لاین؛ لاین‌های موازی ممکن است
شمار درخت را جابه‌جا کرده باشند).

شاهد `fuzz_466.py` بازاجرا‌پذیر است با سه بذر 466466 و 2718 و
42: ‏۶۷۴ کیس و ۱۴٬۳۲۲ عنصر. مرجع‌ها مستقل در خود فازرند و
هیچ‌یک پیاده‌سازی تراز را صدا نمی‌زنند؛ سوی تراز فقط از
`mr.run_source` رانده می‌شود. مرجع‌ها: میانگین وکسل با
گروه‌بندی دیکشنری، قاعدهٔ مستند pcdenoise (میانگین فاصلهٔ k
همسایه، حذف بالای میانگین + Threshold×انحراف معیار، پیش‌فرض
k=4 و Threshold=1)، نرمال PCA با تجزیهٔ ویژهٔ کوواریانس،
پارامتر صفحه و کره و استوانه از هندسهٔ مولّد (حقیقت معلوم، نه
برازش دوباره) با نقطه‌های پرت کاشته‌شده، خوشه‌بندی اقلیدسی
pcsegdist با BFS، تبدیل صلب با جبر ماتریسی مستقیم، و رفت‌وبرگشت
PLY و PCD اسکی. ورودی نامعتبر فقط وقتی گذر می‌کند که
`EvalError` بی‌نشانهٔ «تعریف‌نشده» برخیزد.

| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |
|---|---:|---:|---:|---:|
| props | 90 | 1,422 | 1,422 | 0 |
| grid | 18 | 1,233 | 1,233 | 0 |
| denoise | 36 | 2,160 | 2,160 | 0 |
| normals | 36 | 900 | 900 | 0 |
| plane | 72 | 558 | 558 | 0 |
| sphere | 54 | 612 | 612 | 0 |
| cylinder | 90 | 846 | 846 | 0 |
| segdist | 72 | 936 | 936 | 0 |
| merge | 36 | 1,959 | 1,959 | 0 |
| transform | 36 | 1,584 | 1,584 | 0 |
| roi_select | 72 | 1,786 | 1,786 | 0 |
| random | 36 | 36 | 36 | 0 |
| io | 6 | 270 | 270 | 0 |
| invalid | 20 | 20 | 20 | 0 |
| **جمع** | **674** | **14,322** | **14,322** | **0** |

عدد پیشین از غیبت کامل است: با برداشتن موقت `ext_fuzz466.py`
بردار حضور هر ۱۷ نام دوباره همه false و شمار ۳٬۶۰۱ خوانده شد و
فازر در نخستین کیس با «تابع تعریف‌نشده: pointCloud» ایستاد؛
پس هر ۱۴٬۳۲۲ عنصر پیش از ساخت ناهمخوان بود (بخش invalid هم
با نشانهٔ تعریف‌نشده رد می‌شود). پس از بازگرداندن فایل همان
فازر ۰ از ۱۴٬۳۲۲ داد.

نگهبان `test_fuzz466.py`: ‏۱۰ تست، ۴ گذر و ۶ شکست موردانتظار
(D1 تا D6).

## نام ردشده

`organizePointCloud` و `lidarPointCloud` و `pcFitPlane` نام
مستند نیستند و ساخته نشدند؛ `exist` هر سه 0 ماند و در نگهبان
پین شد. صورت مستند `pcorganize` و `pointCloud` و `pcfitplane`
است (فهرست توابع Lidar/Point Cloud در مستندات MathWorks:
pcdownsample و pcdenoise و pcnormals و pcfitplane و
pcfitsphere و pcfitcylinder و pcsegdist و pcmerge و
pctransform و pcorganize).

## نام‌های ساخته‌شده (۱۷)

همه فقط در `ext_fuzz466.py`، با راهنمای فارسی و اعتبارسنجی
سخت‌گیرانهٔ `EvalError`؛ `mr.py` دست نخورد:

- ابر و پیش‌پردازش: `pointCloud` و `pcdownsample`
  (gridAverage و random و nonuniformGridSample) و `pcdenoise`
  و `pcnormals` و `pcmerge` و `removeInvalidPoints` و
  `findPointsInROI` و `select`
- برازش و بخش‌بندی: `pcfitplane` (با ReferenceVector و
  MaxAngularDistance) و `pcfitsphere` و `pcfitcylinder` (با
  ReferenceVector) و `pcsegdist` (با NumClusterPoints)
- تبدیل و فایل: `pctransform` و `rigidtform3d` و
  `affinetform3d` و `pcwrite` و `pcread` (PLY/PCD اسکی)

قراردادهای پین‌شده: ابر و مدل و tform ساختارند و میدان افزون
PointCloudClass و ModelClass و TformClass دارند؛ علامت نرمال
صفحه با بزرگ‌ترین مؤلفهٔ مثبت یکتا می‌شود (با ReferenceVector
هم‌جهت آن)؛ جهت نرمال pcnormals به سوی مبدأ است؛ برچسب 0 در
pcsegdist یعنی خوشه بیرون بازهٔ NumClusterPoints؛ pcmerge با
gridStep=0 الحاق ساده است.

## کاتالوگ نقص‌ها

- **D1 — ساختار است نه کلاس.** `class(pc)` برابر `struct`
  می‌گوید و دیسپچ متدی (`pc.select(...)`) راه مستند ندارد؛
  صورت تابعی select و findPointsInROI کار می‌کند. در نگهبان
  پین شد.
- **D2 — ابر سازمان‌یافته نیست.** ورودی M×N×3 رد می‌شود و
  IsOrganized همیشه false است؛ pcorganize و lidarParameters
  ساخته نشدند. در نگهبان پین شد.
- **D3 — نمونه‌برداری تصادفی و nonuniform وفادار نیست.**
  `random` بذر ثابت دارد (دو فراخوانی یک زیرمجموعه می‌دهند،
  نه جریان RNG متلب) و `nonuniformGridSample` نمونه‌برداری
  گامی قطعی با سقف maxNumPoints است نه الگوریتم مستند. در
  نگهبان پین شد.
- **D4 — همسایه‌های مستند هنوز غایب‌اند.** `pcshow` و
  `pcregistericp` و `pcregisterndt` و `pcregistercpd` و
  `pcorganize` و `lidarParameters` و `pc2scan` و
  `pcfitcuboid` و `segmentGroundFromLidarData` و `pccat` و
  `pcalign` و `pcmedian` و `pcbin` و `blockedPointCloud` و
  `lidarScan` ساخته نشدند و برای گام بعد ماندند؛ بردار
  `exist` آن‌ها در نگهبان پین شد.
- **D5 — فایل باینری نیست.** pcwrite و pcread فقط PLY/PCD
  اسکی‌اند؛ Encoding برابر binary و قالب‌های LAS/PCAP راه
  ندارند. در نگهبان پین شد.
- **D6 — سطح گزینه‌های RANSAC نیست.** برازش‌ها RANSAC قطعی
  با بذر ثابت و بازبرازش درون‌نهاده‌اند؛ گزینه‌های مستند
  Confidence و MaxNumTrials پذیرفته نمی‌شوند و محور
  pcfitcylinder بی ReferenceVector از PCA می‌آید (استوانهٔ
  کوتاه ممکن است محور نادرست بگیرد). در نگهبان پین شد.
