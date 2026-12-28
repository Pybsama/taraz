# گام ۵۷۰ — هستهٔ Medical Imaging Toolbox (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، هستهٔ Medical Imaging Toolbox، در تراز
پوشش نیافته بود: هیچ‌یک از نام‌های `medicalVolume` و
`medicalref3d` و `extractSlice` و `sliceLimits` و
`sliceCorners` و `intrinsicToWorldMapping` و
`oneSliceIntrinsicToWorldMapping` و `dicomread` و
`dicominfo` و `dicomwrite` و `dicomCollection` و
`dicomreadVolume` و `dicomlookup` و `dicomuid` و
`dicomanon` و `dicomdict` و `niftiinfo` و `niftiread` و
`niftiwrite` و `analyze75info` و `analyze75read` و
`imsegkmeans` و `imsegkmeans3` و `grayconnected` و
`activecontour` و `imsegfmm` و `imseggeodesic` و
`gradientweight` در آغاز لاین builtin نبود و با
`mr.BUILTINS` و `exist` وارسی شد؛ شمار builtin در آغاز
لاین ۴٬۴۴۸ بود و با سهم این لاین بیست‌وهشت نام مستند
افزوده شد، پیش از سهم لاین‌های موازی همان اجرا.
`intrinsicToWorld` و `worldToIntrinsic` و `affinetform3d`
و `imref3d` و `graydiffweight` پیش‌تر پوشش یافته بودند و
دست نخوردند. نامزدهای دیگر سنجیده شدند: هستهٔ
Reinforcement Learning در گام ۴۹۰ و ماندهٔ Text Analytics
در گام ۴۵۸ پوشش یافته بودند و هستهٔ ROS بیشتر شیء شبکه‌ای
بی‌مرجع تحلیلی است؛ Medical Imaging برگزیده شد.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `medicalVolume` از DICOM و NIfTI و
NRRD می‌خواند و `Voxels` و `VolumeGeometry` و
`SpatialUnits` و `Orientation` و `VoxelSpacing` با مثال
[0.7285 0.7285 2.5] و `NormalVector` برابر [0 0 1] و
`NumCoronalSlices` و `NumSagittalSlices` و
`NumTransverseSlices` و `PlaneMapping` برابر
["sagittal" "coronal" "transverse"] و `Modality` و
`WindowCenters` و `WindowWidths` دارد و rescale شیب و
عرض از مبدأ را خودکار اعمال می‌کند؛ `medicalref3d` با
`(volumeSize,tform)` و
`(volumeSize,position,pixelSpacing,cosines)` با cosines
به صورت 2-by-3-by-p و `VolumeSize` و `Position` و
`VoxelDistances` و `PatientCoordinateSystem` و
`PixelSpacing` و `IsAffine` و `IsAxesAligned` و
`IsMixed`؛ `extractSlice(medVol,slice,direction)` با
direction از transverse و coronal و sagittal و خروجی برش
و position و spacings؛ `sliceLimits` با
`[XLim,YLim,ZLim]`؛ `sliceCorners` با ماتریس 4x3 گوشه‌ها
ساعتگرد از بالا-چپ و مثال برش دوم coronal؛ `dicomwrite`
با `(X,filename)` و `(X,cmap,filename)` و meta_struct و
info و Name-Value و `Endian` پیش‌فرض ieee-le و `VR`
پیش‌فرض implicit و مثال `CreateMode` برابر copy و
نوع‌های int8 و int16 و uint8 و uint16؛ `dicomread` با
filename و info و قاب‌ها و `UseVRHeuristic` پیش‌فرض true؛
`dicomlookup` با مثال‌های `('7FE0','0010')` و `(40,4)` و
`('TransferSyntaxUID')`؛ `dicomanon` با keep و update و
`WritePrivate` پیش‌فرض false و حذف اطلاعات محرمانه با
حفظ دادهٔ تصویر؛ `dicomCollection` با
`IncludeSubfolders` و جدول چهارده‌ستونی از StudyDateTime
تا Filenames و یک ردیف برای هر سری؛ `dicomreadVolume`
حجم چهاربعدی rows و columns و samples و slices؛
`niftiwrite` با `Combined` و `Endian` پیش‌فرض little و
`Version` پیش‌فرض NIfTI1 و افزودن پسوند .nii و جفت .hdr
و .img در Combined برابر false و خطا در ناهم‌خوانی
اندازهٔ info؛ `niftiinfo` و `niftiread` با filename و
info و `PixelDimensions` و `Description`؛
`analyze75info` با `ByteOrder` از ieee-le و ieee-be و
جفت .hdr و .img؛ `imsegkmeans` و `imsegkmeans3` با
`NormalizeInput` پیش‌فرض true و `NumAttempts` پیش‌فرض 3
و `MaxIterations` پیش‌فرض 100 و `Threshold` پیش‌فرض
1e-4 و centers؛ `grayconnected` با همسایگی ۸تایی و
tolerance پیش‌فرض 32 برای صحیح و 0.1 برای شناور و بازهٔ
seed±tolerance؛ `activecontour` با n پیش‌فرض 100 و
method پیش‌فرض Chan-Vese و edge و `SmoothFactor` و مثال
300 تکرار و edge برای تصویر رنگی ممنوع؛ `imsegfmm` با
`(W,mask,thresh)` و `(W,C,R,thresh)` و `(W,C,R,P,thresh)`
و thresh در [0,1] و D نرمال‌شده و Inf برای وزن صفر یا
NaN و مثال‌های thresh برابر 0.01 و 0.002؛
`imseggeodesic` با دو یا سه scribble بی‌هم‌پوشانی و
`AdaptiveChannelWeighting` پیش‌فرض false و `[L,P]`؛ و
`gradientweight` با sigma و `RolloffFactor` و
`WeightCutoff` در [1e-3,1] و سرکوب وزن‌های زیر cutoff به
1e-3 و مثال sigma برابر 1.5 و RolloffFactor برابر 3 و
WeightCutoff برابر 0.25. شیءها ساختار خانه‌اند با میدان
کلاس درونی `MedClass570`؛ DICOM با پیش‌درآمد 128 بایتی و
نشان DICM و فرااطلاعات explicit و مجموعه‌دادهٔ
explicit/implicit و little/big-endian واقعی نوشته و
خوانده می‌شود؛ NIfTI-1 با سرآیند 348 بایتی و sform و
qform و magic درست و Analyze 7.5 با همان خانوادهٔ
سرآیند؛ هندسه با آفین ذاتی-به-بیمار یک‌مبنا؛ و
بخش‌بندی با k-means قطعی، flood-fill، سطح‌تراز
Chan-Vese و edge، Dijkstra ژئودزیک برای fast marching و
geodesic و وزن گرادیان گاوسی ساخته شد. لنگرهای مستند
عیناً در نگهبان سنجیده شدند: سه مثال `dicomlookup`؛
`VoxelSpacing` مثال [0.7285 0.7285 2.5] و
`NormalVector` برابر [0 0 1]؛ و toleranceهای پیش‌فرض
`grayconnected`. ثبت ماژول با glob خودکار `ext_*.py` در
`mr.py` است؛ `mr.py` و `aot.py` و `PHASES-fa.md` و
`DOCS-fa.md` دست نخوردند.

شاهد، فازینگ بذردار سه‌بذری (570570 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است: ۴۸۰ کیس
و ۷۰۶٬۵۶۶ عنصر و ناهمخوانی از ۷۰۶٬۵۶۶ (نبود نام) به
صفر، به‌علاوهٔ ۲۷ کیس ورودی نامعتبر قیدشکن. بخش‌ها در
هر بذر: ۳۰ کیس هندسه با چرخش و فاصله و مبدأ تصادفی که
`medicalref3d` در هر دو صورت سازنده و
`intrinsicToWorldMapping` و
`oneSliceIntrinsicToWorldMapping` در برابر آفین تحلیلی
سنجیده شد؛ ۱۵ کیس `medicalVolume` از NIfTI با
`extractSlice` و `sliceCorners` و `sliceLimits` در برابر
برش و گوشهٔ تحلیلی؛ ۱۵ کیس پوشهٔ DICOM با ترتیب
InstanceNumber درهم که `medicalVolume` و
`dicomCollection` و `dicomreadVolume` در برابر پشتهٔ
کاشته‌شده سنجیده شد؛ ۳۰ کیس DICOM تک‌پرونده در هر ترکیب
VR و Endian با وارسی بایتی مستقل نشان DICM و خواندن
`dicomread` و `dicominfo` و بی‌نام‌سازی `dicomanon`؛ ۵
کیس DICOM دست‌ساختهٔ نگهبان که خوانندهٔ تراز خواند؛ ۳۰
کیس NIfTI در هر ترکیب Combined و Endian و نوع داده با
تجزیهٔ مستقل سرآیند در نگهبان؛ ۵ کیس جفت Analyze
دست‌ساختهٔ نگهبان؛ و ۳۰ کیس بخش‌بندی با زمین‌حقیقت
کاشته‌شده که `imsegkmeans` و `imsegkmeans3` با دقت
برچسب و مرکز، `grayconnected` در برابر برچسب‌گذاری
`scipy.ndimage`، `activecontour` با Dice در برابر دیسک
کاشته‌شده، `imsegfmm` در برابر Dijkstra جداگانه‌نوشتهٔ
نگهبان، `imseggeodesic` با دقت و جمع احتمال یک، و
`gradientweight` با خواص تحلیلی سنجیده شد. دوازده نام
بی‌سند رد شد و `exist` صفر می‌دهند: `dicomVolume` و
`niftiVolume` و `niftiSave` و `analyze75write` و
`medicalVolumeReader` و `segmentMedicalVolume` و
`dicomSeries` و `volumeSegmentation` و `grayconnected3`
و `activecontour3` و `imsegkmeans2` و `watershed3`.
نگهبان `test_fuzz570.py` یازده تست دارد: چهار گذر و هفت
شکست مورد انتظار. مثال راهنمای هر بیست‌وهشت نام
خودبسنده اجرا شد.

## کاتالوگ انحراف‌ها

- D1: شیء ساختار خانه است: `class(mv)` برابر `'struct'`
  است نه `'medicalVolume'` و `updateOrientation` ساخته
  نشده است. نگهبان دارد.
- D2: `medicalImage` و نمایشگرها (`volshow` و
  `labelvolshow` و `medicalImageLabeler`) ساخته نشده‌اند
  و خواندن NRRD و Interfile در `medicalVolume` نیست.
  نگهبان دارد.
- D3: بخش‌بندی تقریب تحلیلی است، نه الگوریتم دقیق متلب:
  k-means قطعی با برچسب مرتب‌شده است (متلب
  غیرقطعی است) و کانتور فعال edge روی مربع کاشته‌شده به
  165 پیکسل می‌رسد نه 121 پیکسل دقیق؛ برابری عددی با
  MATLAB زنده وارسی نشده است. نگهبان دارد.
- D4: `dicomContours` و `dicomfind` و `dicomupdate` و
  `dicomdisp` ساخته نشده‌اند و DICOM فشرده
  (JPEG/JPEG2000/RLE) و طول نامعین و توالی‌های تو‌در‌تو
  خوانده نمی‌شود؛ فرهنگ داده زیرمجموعهٔ مستند است نه
  فرهنگ کامل. نگهبان دارد.
- D5: `Version` برابر NIfTI2 در `niftiwrite` ساخته نشده
  و خطا می‌دهد. نگهبان دارد.
- D6: ستون‌های تاریخ `dicomCollection` رشته‌اند نه
  datetime و `Filenames` سلول آرایهٔ رشته‌ای است؛ نوع
  دقیق جدول متلب بازتولید نشده است. نگهبان دارد.
- D7: `superpixels3` و `edge3` و `regionprops3` و
  `grabcut` ساخته نشده‌اند. نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): چند معنا در متن صفحه‌های
  خوانده‌شده نیامد و وریفای نشده‌اند: قرارداد یک‌مبنای
  مرکز وکسل در آفین ذاتی-به-بیمار و ترتیب سلول
  `VoxelDistances` و پیش‌فرض `PatientCoordinateSystem`
  برابر LPS+ و `PlaneMapping` ثابت برای همهٔ جهت‌گیری‌ها
  و کران نیم‌وکسلی `sliceLimits` و جهت‌گیری دقیق برش
  `extractSlice` در coronal و sagittal؛ ریشهٔ UID در
  `dicomuid` و میدان‌های status در `dicomwrite` و
  مجموعهٔ دقیق میدان‌های `dicominfo` و `niftiinfo` و
  `analyze75info` و struct فضایی `dicomreadVolume` و
  فهرست دقیق میدان‌های محرمانهٔ `dicomanon` و مقدار
  جایگزین تهی آن‌ها و مرتب‌سازی سری با InstanceNumber؛
  اعمال‌نشدن scl_slope در `niftiread` و `Transform.T`
  برابر ترانهادهٔ آفین و بازمقیاس ستون‌های تبدیل با
  ویرایش `PixelDimensions` و نوع logical در NIfTI؛
  تشخیص صحیح‌بودن تصویر در tolerance پیش‌فرض
  `grayconnected` از روی مقدارها؛ پیش‌فرض‌های
  `SmoothFactor` و `ContractionBias` و نرمال‌سازی سرعت
  سطح‌تراز؛ نرمال‌سازی D بر بیشینهٔ متناهی در
  `imsegfmm` و مدل هزینهٔ گراف آن؛ هزینهٔ
  log-likelihood در `imseggeodesic` و مقیاس احتمال P؛ و
  فرمول و پیش‌فرض‌های sigma و RolloffFactor و
  WeightCutoff در `gradientweight`. برابری عددی با
  MATLAB زنده وارسی نشده است.
