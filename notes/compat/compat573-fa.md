# گام ۵۷۳ — سازگاری تصویربرداری پزشکی (پاسخ به کاتالوگ D1–D8 گام ۵۷۰)

پیاده‌سازی در `ext_compat573.py` (ثبت خودکار پس از ماژول‌های
سازگاری پیشین، بی‌دست‌کاری `mr.py`)، نگهبان در
`test_compat573.py`. قراردادها از مستندات رسمی MathWorks و
مشخصات قالب‌ها در ۲۰۲۶-۱۲-۲۶ خوانده شد.

## حکم هر انحراف

- **D1 نیم‌بسته:** پروتکل شیء (`class` و `isa` و `isobject` و
  `fieldnames` و `properties` و `methods` و `disp` و `length` و
  `isempty` و `size`) برای شیءهای `MedClass570`،
  `updateOrientation` هر دو صورت (نام جهت و کد سه‌جهته)، و
  `DataDimensionMeaning`. پین مانده: نحو نقطه‌ای
  `mv.updateOrientation('coronal')` که قلاب میدان/روش در
  `mr.py` می‌خواهد؛ شیءها همچنان ساختارپایه‌اند.
- **D2 نیم‌بسته:** `medicalImage` و `extractFrame` و `volshow` و
  `labelvolshow` (صورت قدیمی؛ در MATLAB کنونی حذف شده و جایش
  `volshow` با `OverlayData` است) و `medicalImageLabeler`، و
  خواندن NRRD و Interfile در `medicalVolume` و `medicalImage`.
  پین مانده: رسم تعاملی و رابط گرافیکی برچسب‌گذاری؛ شیءهای
  نمایش بی‌سر داده و گزینه‌ها را نگه می‌دارند.
- **D3 نیم‌بسته:** روش edge در `activecontour` کانتور فعال
  ژئودزیک با جملهٔ همرفتی `grad(g).grad(phi)` و پیش‌فرض‌های
  مستند (`SmoothFactor` برابر ۱، `ContractionBias` برابر ۰٫۳)
  شد؛ مربع کاشتهٔ گام ۵۷۰ دقیق ۱۲۱ پیکسل می‌دهد. برچسب مانده:
  k-means قطعی با برچسب مرتب است و MATLAB ناقطعی؛ برابری عددی
  با MATLAB زنده ادعا نمی‌شود.
- **D4 نیم‌بسته:** `dicomContours` و `plotContour` و
  `addContour` و `deleteContour` و `convertToInfo` و
  `createMask` و `dicomfind` و `dicomupdate` و `dicomdisp`؛
  توالی‌های تودرتو با طول معین و نامعین؛ پیکسل کپسوله‌شدهٔ
  RLE و JPEG پایه؛ نحو انتقال deflated؛ فرهنگ گسترده‌تر
  (از جمله برچسب‌های RT). پین مانده: JPEG2000 و JPEG-LS و
  JPEG lossless خوانده نمی‌شود و خطای صادقانه می‌دهد؛ فرهنگ
  همچنان زیرمجموعهٔ مستند است، نه کامل.
- **D5 بسته:** NIfTI-2 واقعی — سربرگ ۵۴۰ بایتی، `dim` از نوع
  int64 در آفست ۱۶، `pixdim` از نوع double در ۱۰۴،
  `vox_offset` برابر ۵۴۴ — در نوشتن و خواندن و `niftiinfo` و
  `medicalVolume`، صورت ترکیبی و جفتی، هر دو endian.
- **D6 بسته:** `dicomCollection` ستون `StudyDateTime` از نوع
  `datetime`، `SeriesDateTime` سلول `datetime` (یا دوبل تهی)،
  نام سطرها `s1` و `s2`، و `Filenames` سلول آرایهٔ رشته.
- **D7 نیم‌بسته:** `superpixels3` (SLIC سه‌بعدی، `slic0`
  پیش‌فرض، Compactness پیش‌فرض ۰٫۰۰۱ و ۰٫۰۵)، `edge3`
  (`approxcanny` با آستانهٔ پایین ۰٫۴ آستانهٔ بالا، و Sobel با
  thinning پیش‌فرض)، `regionprops3` (basic و all؛ لنگرهای
  مستند مکعب ۳×۳×۳: Volume 27 و Centroid [5 5 2] و
  BoundingBox [3.5 3.5 0.5 3 3 3] و EquivDiameter 3.7221 و
  PrincipalAxisLength 3.873 و ConvexVolume 27 و Solidity 1)،
  و `grabcut` (برش گراف روی ناحیه‌های برچسب با مدل گاوسی
  پیش‌زمینه/پس‌زمینه و قید سخت fore/back). پین مانده:
  `SurfaceArea` شمارش وجه است (مکعب ۵۴) نه برآوردگر Crofton
  متلب (۴۱٫۰۷)؛ قرارداد دقیق `Orientation` و برابری عددی با
  MATLAB ادعا نمی‌شود.
- **D8 جزئی:** پیش‌فرض‌های راستی‌آزمایی‌شده در بالا نشست.
  راستی‌آزمایی‌نشده مانده است: قرارداد آفین مرکز واکسل و
  ترتیب `VoxelDistances` و `PatientCoordinateSystem` پیش‌فرض
  و جهت دقیق برش‌های coronal/sagittal؛ ریشهٔ `dicomuid` و
  میدان‌های وضعیت `dicomwrite` و مجموعهٔ دقیق میدان‌های
  `dicominfo` و `niftiinfo` و `analyze75info` و فهرست دقیق
  میدان‌های محرمانهٔ `dicomanon`؛ اعمال `scl_slope` در
  `niftiread` و قرارداد ترانهادهٔ `Transform.T`؛ نرمال‌سازی
  هزینهٔ `imsegfmm` و `imseggeodesic` و فرمول و پیش‌فرض‌های
  `gradientweight`؛ ترتیب محور واکسل در NRRD و Interfile؛
  پیش‌فرض‌های `medicalImage` هنگام نبود میدان؛ فرمول
  Compactness و شمار تکرار پیش‌فرض `superpixels3`؛ نرمال‌سازی
  آستانه و sigma پیش‌فرض `edge3`؛ انرژی دقیق `grabcut`؛
  قرارداد مختصات `createMask`. برابری با MATLAB زنده برای
  هیچ‌کدام ادعا نمی‌شود.

## شاهد عددی

- نگهبان `test_compat573.py`: ۲۰ آزمون، ۱۶ گذر و ۴
  expectedFailure (نحو نقطه‌ای D1، رسم تعاملی D2، JPEG2000
  در D4، Crofton در D7). فاز بذری: ۳۲ مورد، ۱۲۳۶ عنصر،
  ۰ ناهمخوانی.
- `test_fuzz570.py`: هر ۷ پین D1–D7 واقعاً گذشتند
  (unexpected success) و به آزمون عادی بدل شدند؛ ۱۱ آزمون
  گذر، فاز ۴۸۰ مورد و ۷۰۶۵۶۶ عنصر و ۰ ناهمخوانی.
- همسایه `test_compat569.py`: ۲۲ آزمون گذر (۳ پین)، فاز ۱۲۰
  مورد و ۴۲۰۹ عنصر و ۰ ناهمخوانی؛ پروتکل شیء این گام روی
  شیءهای بینایی رایانه‌ای اثر نکرد.
- نام تازه: ۱۹ (`updateOrientation` و `medicalImage` و
  `extractFrame` و `volshow` و `labelvolshow` و
  `medicalImageLabeler` و `dicomContours` و `plotContour` و
  `addContour` و `deleteContour` و `convertToInfo` و
  `createMask` و `dicomfind` و `dicomupdate` و `dicomdisp` و
  `superpixels3` و `edge3` و `regionprops3` و `grabcut`)؛
  بازنویسی ۲۲ نام موجود. شمار builtins هنگام گزارش ۴۵۴۳
  است؛ سهم این گام ‎+۱۹‎ است (پایهٔ آغاز گام ۴۴۹۶ و باقی
  افزودهٔ خط‌های موازی).
- نام‌های بی‌سند گام ۵۷۰ همچنان غایب‌اند (`exist` برابر ۰).
  نکته: `superpixels` دوبعدی در تراز نیست؛ `grabcut` برچسب
  را از هر منبعی می‌گیرد و آزمون با شبکهٔ برچسب دستی است.

## پرونده‌های تغییرکرده

- `ext_compat573.py` (تازه)
- `test_compat573.py` (تازه)
- `test_fuzz570.py` (برداشتن ۷ پین و به‌روز سربرگ)
- `compat573-fa.md` (همین گزارش)

`mr.py` و پرونده‌های خط‌های دیگر دست نخورده‌اند. کامیت نشده
است.
