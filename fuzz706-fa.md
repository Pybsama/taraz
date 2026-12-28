# گام ۷۰۶ — ماندهٔ Sensor Fusion and Tracking Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

هر هفت نامزد پیش‌تر پوشش گرفته بودند و هیچ‌یک غایب کامل
نبود: Phased Array در گام‌های ۴۷۰ و ۴۹۸ و ۵۰۱ و ۶۲۶،
Automated Driving در ۵۶۲ و ۵۶۵، Sensor Fusion and
Tracking در ۴۶۲ و ۴۶۵، Navigation در ۵۳۸ و ۵۴۱، UAV در
۵۵۴ و ۵۵۷، Medical Imaging در ۵۷۰ و ۵۷۳ و Text
Analytics در ۴۵۸ و ۴۶۱؛ شمار اشاره در PHASES-fa.md
به‌ترتیب ۴ و ۲ و ۲ و ۱ و ۱ و ۲ و ۲ بود. کم‌پوشش‌ترین
هستهٔ محاسباتی مستندِ غایب، هستهٔ تخصیص و همجوشی
کوواریانس و متریک و منطق رد و سناریوی Sensor Fusion
بود: مدل‌های حرکتی و فیلترها در ۴۶۲ و ۴۶۵ ساخته شده
بود، اما هیچ‌یک از ۲۴ نام زیر در mr.BUILTINS نبود و
غیبت هر ۲۴ پیش از ساخت راستی‌آزمایی شد (جمع کل هنگام
نخستین بررسی ۵۵۶۹ بود و با لاین‌های موازی در حرکت است؛
افزودهٔ این فایل دقیقاً ۲۴ است). قراردادها از فهرست رسمی
MathWorks Sensor Fusion and Tracking Toolbox و صفحات
رسمی هر تابع خوانده شد: assignmunkres و assignjv و
assignauction و assignkbest با costmatrix و
costofnonassignment و مثال مستند assignmunkres (دو رد و
سه آشکارسازی و آشکارسازی سوم بی‌تخصیص) و مثال مستند
assignkbest (ماتریس ۵×۴ با Inf و k=5 و هزینه‌های
۱۴۷ و ۱۵۱ و ۱۵۲ و ۱۵۳ و ۱۵۴ با شمارش مستقل)؛ assignsd
و assignkbestsd با شاخص ساختگی ۱ و خروجی assignments و
cost و solutionGap؛ fusecovunion با مثال مستند سه رد و
قید کران اجتماع کوواریانس؛ trackHistoryLogic با
پیش‌فرض [2 3] و [6 6] و trackScoreLogic با 20 و ‎-5؛
trackAssignmentMetrics با آستانه‌های 1 و 2؛
trackingScenario با UpdateRate برابر 10 و
geoTrajectory با مثال مستند راه‌نقطه‌ها و
trackOSPAMetric و trackGOSPAMetric با مثال‌های
CutoffDistance و LabelingError و SwitchingPenalty.
هسته تحلیلی است: تخصیص دقیق دوبعدی و S-D و همجوشی
کوواریانس؛ شیءهای سیستمی ساختارند و موتور گام و سناریو
و رندر نیست (مرز صریح D6 و D8). وابستگی تازه‌ای افزوده
نشد؛ حل‌گر از SciPy موجود است.

فازینگ سه‌بذری (بذرهای ۷۰۶ و ۱۷۰۶ و ۲۷۰۶) در برابر
مرجع مستقل شمارشی اجرا شد: ماتریس هزینهٔ تصادفی با
Inf و هزینهٔ عدم‌تخصیص نامتقارن رد و ستون و سه تخصیص
برتر Murty و تنسور S-D سه‌بعدی و سه جواب برتر آن در
برابر شمارش کامل همهٔ جفت‌سازی‌ها و پوشش‌ها؛
fusecovint در برابر شبکهٔ وزن ۲۰۰۱ نقطه‌ای؛
fusecovunion در یک‌ششم کیس‌ها با خاصیت کران هر رد و
برتری بر نامزد شدنی مستقل؛ fusexcov در برابر فرمول
مستقیم Bar-Shalom. نتیجه:
cases=360 elements=7380 mismatches=0. هر ۲۴ مثال
راهنما و مثال‌های مستند بالا و هشت خطای اعتبارسنجی نیز
اجرا شد. تست نگهبان ۱۳ تست دارد: ۵ سبز و ۸
expectedFailure برای D1 تا D8.

## نام‌های افزوده (۲۴)

assignmunkres، assignjv، assignauction، assignkbest،
assignsd، assignkbestsd، fusecovint، fusecovunion،
fusexcov، staticDetectionFuser، trackFuser،
fuserSourceConfiguration، trackHistoryLogic،
trackScoreLogic، trackAssignmentMetrics،
trackErrorMetrics، trackOSPAMetric، trackGOSPAMetric،
trackingScenario، platform، kinematicTrajectory،
geoTrajectory، fusionRadarSensor، theaterPlot.

## نام‌های ردشده (۲۷، بی‌سند/نامطمئن و پین‌شده در تست)

assign2d و assign3d و assignmentcost و ospa و gospa و
trackMetrics و assignmentMetrics و ospaMetric و
gospaMetric و trackSwitchMetrics و detectionMetrics و
clutterGenerator و sensorDataGenerator و radarSensor و
assignHungarian و hungarian و munkres و
jonkerVolgenant و covarianceIntersection و
covarianceUnion (نام حدسی؛ در فهرست رسمی Sensor Fusion
and Tracking Toolbox نبودند و ساخته نشدند) و صورت‌های
غلط از نظر بزرگی و کوچکی حروف: assignMunkres و
assignJV و assignAuction و fuseCovInt و
trackOspaMetric و trackingscenario و theaterplot؛
غیبتشان در تست نگهبان پین شده است. matchpairs نام
مستند متلب است اما از این جعبه‌ابزار نیست و در این لاین
ساخته نشد و در فهرست ردشده هم نیست.

## انحراف‌ها D1 تا D8

- D1: assignauction بهینهٔ دقیق می‌دهد، نه تقریب
  حراجی؛ ترتیب شکست تساوی هر سه الگوریتم دوبعدی با
  متلب زنده وریفای نشده است.
- D2: assignsd و assignkbestsd حل‌گر دقیق پوشش‌اند و
  solutionGap همیشه صفر است و شمار موجودیت‌ها به ۲۰
  محدود است؛ آسایش لاگرانژی مقیاس بزرگ ساخته نشد.
- D3: خروجی‌های خالی شکل ۰×۲ و ۰×۱ دارند، نه ۰×۰؛
  assignments از نوع double است، نه uint32.
- D4: معیار بهینه‌سازی وزن fusecovint کمینهٔ logdet
  است و معیار دقیق متلب (logdet یا trace) وریفای نشده
  است؛ fusecovunion با SLSQP و ترمیم کران حل می‌شود و
  بهینگی سراسری آن تضمین‌شده نیست، هرچند از نامزد
  شدنی مستقل بدتر برنمی‌گردد.
- D5: fusexcov برای بیش از دو رد همجوشی ترتیبی
  دوبه‌دو است و کوواریانس متقاطع میان ردهای بعدی
  نادیده گرفته می‌شود؛ صورت crossCov فقط N×N برای دو
  رد یا N×N×M×M است.
- D6 (مرز واقعی موتور): شیءهای سیستمی ساختارند؛
  فراخوانی گام obj(...) و روش‌هایی چون
  checkConfirmation و checkDeletion و advance و
  detect و plotTrack ساخته نشدند و معنای دستگیره و
  جهش درونی ندارند.
- D7: فقط پیش‌فرض‌های وریفای‌شدهٔ سازنده‌ها ذخیره
  می‌شود؛ ویژگی وریفای‌نشده (چون CutoffDistance
  پیش‌فرض trackOSPAMetric) تا وقتی ست نشود غایب است و
  گزینهٔ ناشناخته خطاست.
- D8: platform صحنه را تغییر نمی‌دهد و فهرست سکوها
  نگه داشته نمی‌شود؛ kinematicTrajectory و
  geoTrajectory و fusionRadarSensor و theaterPlot
  فقط پیکربندی ساختاری‌اند و پیشروی و آشکارسازی و
  درون‌یابی مسیر و رندر در کار نیست.
