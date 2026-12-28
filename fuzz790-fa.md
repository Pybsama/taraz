# گام ۷۹۰ — هستهٔ Simulink Design Verifier (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدهای دستور سنجیده شدند: Simulink Coverage در
گام ۷۳۴ بسته شده بود؛ Simulink Test و Requirements
Toolbox و System Composer سطحشان عمدتاً نقطه‌دار است
(sltest.* و slreq.* و systemcomposer.*) و MATLAB Test
نیز عمدتاً نقطه‌دار و روش‌های عمومی است
(matlabtest.* و build و execute که execute از پیش در
هسته هست)؛ پس هر پنج صادقانه رد شدند و هیچ نام
نقطه‌دار یا بی‌سندی شبیه‌سازی نشد. محور به Simulink
Design Verifier چرخید که در PHASES-fa.md صفر بار آمده
و هرگز فاز نشده بود: ۱۷ نام سادهٔ مستند و غایب شمرده
شد و این گام هشت نام هسته را می‌سازد. نه نام سادهٔ
مستند دیگر غایب و در مانده‌اند و ساخته نشدند:
sldvreport و sldvruntestopts و sldvharnessopts و
sldvmakefilter و sldvgencov و sldvgenspreadsheet و
sldvtimer و sldvmergedata و sldvruncgvtest.
نامزدهای نقطه‌دار صادقانه رد و در D8 ثبت شدند و
هیچ‌یک شبیه‌سازی نشد: sldv.test و sldv.condition و
Sldv.Options و هر sltest.* و slreq.* و
systemcomposer.* و matlabtest.* مرتبط. غیبت هر هشت
نام زیر پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۳۶۲ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۸ است). قرارداد هر نام از صفحه‌های رسمی MathWorks
خوانده شد: sldvoptions بی آرگومان یا با نام مدل شیء
گزینه با پیش‌فرض‌های Mode برابر TestGeneration و
MaxProcessTime برابر ۳۰۰ و ModelCoverageObjectives
برابر ConditionDecision و MaxTestCaseSteps برابر
۱۰۰۰۰ می‌سازد؛ sldvrun بی آرگومان یا با مدل و گزینه
و showUI و startCov تحلیل می‌راند و status
برمی‌گرداند؛ sldvcompat سازگاری مدل با تحلیل را
می‌سنجد؛ sldvmakeharness از مدل و دادهٔ لاگ‌شده مدل
هارنس ‎<model>_harness می‌سازد؛ sldvmergeharness چند
هارنس را یکی می‌کند؛ sldvlogsignals مقادیر پورت
ورودی زیرسامانه را لاگ می‌کند؛ sldvruntest مدل را با
دادهٔ آزمون شبیه‌سازی می‌کند؛ sldvextract زیرسامانه
را به مدل تازه می‌کشد. موتور واقعی نیست: هیچ تحلیلی
رانده، هیچ مدلی خوانده یا ساخته یا ادغام یا
شبیه‌سازی و هیچ سیگنالی لاگ نمی‌شود و Status و
Analyzed و Checked و Compatible و Created و Merged و
Logged و Ran و Coverage و Extracted همیشه صفرند و
هیچ موفقیتی جعل نشد؛ هستهٔ تحلیلی درحافظه است
(تجزیهٔ مسیر و برگ و پرچم و گزینه، با Simulated
یک). این مرز در D1 تا D8 ثبت است. سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۹۰ و ۱۷۹۰ و ۲۷۹۰) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس نام و پیشوند
مسیر و مدل‌دار بودن sldvoptions و showUI و گزینهٔ
sldvcompat و دادهٔ sldvmakeharness و شمار هارنس‌ها و
گزینهٔ sldvruntest و نام تازهٔ sldvextract تصادفی
ساخته شد و هر هشت تابع با طول و برگ و عمق مسیر و
پرچم و چک‌سام سنجیده شد؛ مرجع فرم بستهٔ مستقل است.
نتیجه:
cases=270 elements=20520 mismatches=0
(پیش از ساخت هر ۸ نام غایب بود، پس ناهمخوانی
۲۰٬۵۲۰ به ۰ رسید). جریان مستند و شانزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۸)

sldvoptions، sldvrun، sldvcompat، sldvmakeharness،
sldvmergeharness، sldvlogsignals، sldvruntest،
sldvextract.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

Sldvrun و sldvRun و sldvoption و sldvOptions و
sldvCompat و sldvmakeHarness و sldvmergeHarness و
sldvlogSignals و sldvrunTest و sldvExtract و sldvruns
و sldvmakeharnes؛ غیبتشان در تست نگهبان پین شده
است. نام‌های مستند ساخته‌نشده (نه نام سادهٔ
sldvreport و sldvruntestopts و sldvharnessopts و
sldvmakefilter و sldvgencov و sldvgenspreadsheet و
sldvtimer و sldvmergedata و sldvruncgvtest و API
نقطه‌دار sldv.test و sldv.condition و Sldv.Options)
در مانده می‌مانند و نقطه‌دارها در D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار تحلیلی است؛ status عددی
  sldvrun و sldvcompat و مسیر فایل هارنس
  sldvmakeharness و دادهٔ لاگ sldvlogsignals
  برنمی‌گردد و صورت بی‌پرانتز مستند (sldvoptions
  تنها) در مفسر پشتیبانی نمی‌شود.
- D2: هیچ تحلیل صوری واقعی (تولید آزمون و اثبات
  ویژگی و کشف خطای طراحی) رانده نمی‌شود؛ Status و
  Analyzed همیشه صفرند.
- D3: sldvcompat هیچ مدل واقعی‌ای را برای بلوک‌های
  ناسازگار نمی‌سنجد؛ Checked و Compatible صفرند.
- D4: sldvmakeharness و sldvmergeharness هیچ مدل
  هارنسی نمی‌سازند و ادغام نمی‌کنند؛ Created و
  Merged صفرند.
- D5: sldvlogsignals هیچ شبیه‌سازی‌ای نمی‌راند و
  مقادیر پورت ورودی لاگ نمی‌شود؛ Logged و
  NumSignals صفرند.
- D6: شیء گزینهٔ sldvoptions قابل تنظیم نیست؛ Mode
  و MaxProcessTime و ModelCoverageObjectives و
  MaxTestCaseSteps فقط پیش‌فرض‌های مستند به صورت کد
  و طول و عددند.
- D7: sldvruntest هیچ مورد آزمونی را شبیه‌سازی
  نمی‌کند و پوششی ثبت نمی‌شود و sldvextract هیچ مدل
  تازه‌ای نمی‌سازد؛ Ran و Coverage و Extracted
  صفرند و مدل واقعی خوانده نمی‌شود.
- D8 (مرز واقعی موتور): API نقطه‌دار sldv.test و
  sldv.condition و Sldv.Options و سطح‌های نقطه‌دار
  نامزدهای ردشده (sltest.* و slreq.* و
  systemcomposer.* و matlabtest.*) نیست؛ هیچ‌یک
  شبیه‌سازی نشدند و صادقانه غایب‌اند.
