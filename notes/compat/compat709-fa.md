# گام ۷۰۹ — سازگاری Sensor Fusion and Tracking Toolbox (لاین ۱)

## شاهد

نقص‌های D1 تا D8 گام ۷۰۶ (fuzz706-fa.md) در
ext_compat709.py رسیدگی شد: ۸ نام تازهٔ مستند و ۲۰
override؛ mr.py دست نخورد و ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz706 است. غیبت هر ۸ نام
تازه پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل آن لحظه ۵۵۹۶ و افزودهٔ این لاین دقیقاً ۸ است
و پس از ساخت ۵۶۰۴ شد؛ لاین‌های موازی جمع کل را
جابه‌جا می‌کنند). قراردادها از صفحات رسمی MathWorks
خوانده شد: assignmunkres با خروجی uint32 و L×2 و P×1
(https://www.mathworks.com/help/releases/R2022a/fusion/ref/assignmunkres.html)؛
assignsd با desiredGap و maxIterations و algorithm و
solutionGap و assignments از نوع uint32 در مثال رسمی
و assignkbestsd با سلول uint32
(https://www.mathworks.com/help/fusion/ref/assignsd.html)؛
fusexcov با crossCovFactor اسکالر، نه ماتریس
کوواریانس متقاطع
(https://www.mathworks.com/help/fusion/ref/fusexcov.html)؛
trackFuser با StateFusion پیش‌فرض Cross و
StateFusionParameters تهی و معیار Intersection از نوع
det یا trace؛ trackHistoryLogic با init و hit و miss
و output و checkConfirmation و checkDeletion و
تاریخچهٔ تازه‌ترین‌نخست و مثال رسمی [2 3] و [4 5] که
پس از init حذف و پس از hit تأیید می‌دهد؛
trackScoreLogic با Score آغازین
log(pd*beta*volume/pfa) که هر دو عدد مستند 11.6699
(pd=0.9 و pfa=1e-6) و 4.6444 (pd=0.8 و pfa=1e-3) را
بازتولید می‌کند؛ trackingScenario با UpdateRate
پیش‌فرض 10 و StopTime برابر Inf و InitialAdvance
پیش‌فرض Zero و platform که سکو را به Platforms
می‌افزاید. حدس‌های برچسب‌خورده: شکست تساوی واژگانی
munkres و jv، معیار پیش‌فرض fusecovint برابر det،
فرمول crossCovFactor (عامل در ریشهٔ دوم ماتریسی
کوواریانس‌ها) و پیش‌فرض صفر آن، فرمول hit و miss
امتیازی و پیش‌فرض pd=0.9 و pfa=1e-6، پیش‌فرض‌های
trackGOSPAMetric (Order و Alpha برابر ۲ و Distance
برابر posnees) از صفحهٔ بلوک سیمولینک، درون‌یابی خطی
geoTrajectory به‌جای ژئودتیک. وابستگی تازه‌ای افزوده
نشد؛ حل‌گر MILP از SciPy موجود (HiGHS) است.

فازینگ سه‌بذری (بذرهای ۷۰۹ و ۱۷۰۹ و ۲۷۰۹) در برابر
مرجع مستقل شمارشی و تحلیلی اجرا شد: هزینهٔ صحیح
تساوی‌دار با Inf و شکست تساوی واژگانی munkres و
بهینگی حراج در برابر شمارش کامل، assignsd در برابر
شمارش پوشش دقیق، fusexcov سه‌ردی در برابر GLS
مستقل، fusecovint با معیار trace در برابر شبکهٔ
۴۰۰۱ نقطه‌ای و توالی hit و miss در برابر شبیه‌سازی
مستقل تاریخچه. نتیجه: cases=360 elements=6120
mismatches=0. سبد فازینگ ۷۰۶ نیز دوباره اجرا شد:
cases=360 elements=7380 mismatches=0. تست نگهبان
test_compat709.py سیزده تست دارد: ۵ سبز و ۸
expectedFailure (یک سنجاق مانده برای هر نقص). در
test_fuzz706.py سنجاق‌های D1 و D2 و D3 و D5 و D6 و
D8 برداشته شد چون آن قراردادها اکنون می‌گذرند و
سنجاق‌های D4 و D7 ماند؛ آن فایل ۷ تست با ۲
expectedFailure است. هر دو فایل روی هم ۲۰ تست با ۱۰
expectedFailure سبزند.

## نام‌های تازه (۸) و overrideها (۲۰)

تازه: checkConfirmation، checkDeletion، hit، miss،
output، pose، plotTrack، trackPlotter.
override: assignmunkres، assignjv، assignauction،
assignkbest، assignsd، assignkbestsd، fusecovint،
fusexcov، init، advance، restart، detect،
lookupPose، trackOSPAMetric، trackGOSPAMetric،
trackFuser، trackingScenario، platform،
kinematicTrajectory، geoTrajectory. نام‌های عمومی
init و advance و restart و detect و lookupPose برای
شیءهای دیگر به پیاده‌سازی پیشین واگذار می‌شوند.

## سرنوشت D1 تا D8

- D1 نیمه‌بسته: assignauction حراج واقعی Bertsekas
  با epsilon-scaling است و پاسخش با بهینهٔ دقیق
  سنجیده می‌شود و در صورت نیاز اصلاح می‌گردد
  (برچسب) و munkres و jv شکست تساوی واژگانی قطعی
  دارند و سنجاق D1 گام ۷۰۶ برداشته شد چون حراج روی
  ماتریس یک‌ها [[1 2];[2 1]] می‌دهد. ماندهٔ سنجاق:
  ترتیب تساوی متلب زنده وریفای نشده است و munkres
  روی همان ماتریس پاسخ واژگانی [[1 1];[2 2]] می‌دهد.
- D2 بسته: assignsd و assignkbestsd پوشش دقیق MILP
  است و سقف ۲۰ موجودیت برداشته شد (ماتریس ۸×۸×۸
  یک‌ها هزینهٔ ۷ و solutionGap صفر می‌دهد) و سنجاق
  D2 برداشته شد. ماندهٔ سنجاق: آسایش لاگرانژی متلب
  ساخته نشد و پاسخ ما بهینهٔ دقیق با شکاف صفر است،
  نه جواب زیربهینهٔ لاگرانژی؛ سقف تازه ۲۰۰۰۰۰ تاپل
  است.
- D3 بسته: همهٔ خروجی‌های تخصیص دوبعدی و S-D از
  نوع uint32 و تهی‌ها ۰×۰ است و سنجاق D3 برداشته
  شد. ماندهٔ سنجاق: سند L×2 برای assignments تهی
  ۰×۲ را تداعی می‌کند و شکل تهی با متلب زنده وریفای
  نشده است.
- D4 نیمه‌بسته: fusecovint آرگومان معیار det یا
  trace می‌گیرد و هر دو در برابر مرجع مستقل
  وریفای شد. ماندهٔ سنجاق: پیش‌فرض det حدس
  برچسب‌خورده است و سنجاق trace گام ۷۰۶ ماند و
  fusecovunion همان SLSQP چندآغازهٔ ۷۰۶ است و
  بهینگی سراسری آن تضمین‌شده نیست.
- D5 بسته: fusexcov برای بیش از دو رد GLS مشترک با
  کوواریانس متقاطع کامل N×N×M×M است (عددهای سنجاق
  ۷۰۶ دقیق بازتولید شد) و صورت اسکالر مستند
  crossCovFactor افزوده شد و سنجاق D5 برداشته شد.
  ماندهٔ سنجاق: فرمول عامل و پیش‌فرض آن حدس
  برچسب‌خورده است.
- D6 نیمه‌بسته: روش‌های init و hit و miss و output
  و checkConfirmation و checkDeletion برای هر دو
  منطق رد با جهش درونی ساختار کار می‌کنند و سنجاق
  D6 برداشته شد. ماندهٔ سنجاق: فراخوان گام obj(...)
  و detect حسگری و موتور شیء سیستمی کامل نیست و
  فرمول hit و miss امتیازی حدس برچسب‌خورده است.
- D7 نیمه‌بسته: پیش‌فرض‌های وریفای‌شده افزوده شد:
  InitialAdvance و Platforms در trackingScenario و
  StateFusion و StateFusionParameters در trackFuser
  و Order و Alpha و Distance در trackGOSPAMetric از
  صفحهٔ بلوک. ماندهٔ سنجاق: CutoffDistance پیش‌فرض
  trackOSPAMetric وریفای نشد و تا ست نشود غایب است
  و سنجاق D7 ماند.
- D8 نیمه‌بسته: platform صحنه را تغییر می‌دهد و
  Platforms نگه داشته می‌شود و advance با
  InitialAdvance و restart و pose و lookupPose
  مسیرهای جنبشی و ژئو و trackPlotter و plotTrack
  ساختاری کار می‌کنند و سنجاق D8 برداشته شد.
  ماندهٔ سنجاق: آشکارسازی حسگر و رندر و درون‌یابی
  ژئودتیک دقیق نیست و detect با حسگر خطای صادقانه
  می‌دهد.
