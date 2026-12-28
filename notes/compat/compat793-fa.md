# گام ۷۹۳ — سازگاری Simulink Design Verifier (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz790-fa.md در
ext_compat793.py رسیدگی شد: ۹ نام تازهٔ مستند رسمی
MathWorks (sldvreport و sldvruntestopts و
sldvharnessopts و sldvmakefilter و sldvgencov و
sldvgenspreadsheet و sldvtimer و sldvmergedata و
sldvruncgvtest، هر نه همان نام‌های سادهٔ مستند
ساخته‌نشدهٔ کاتالوگ گام ۷۹۰؛ غیبت هر ۹ پیش از ساخت در
برابر mr.BUILTINS با جمع کل ۶۳۷۶ راستی‌آزمایی شد و جمع
با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۹
است) و ۸ override (هر ۸ نام گام ۷۹۰)؛ ثبت با glob
خودکار ext_compat* پس از ext_fuzz790، mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد. سبد فازینگ گام ۷۹۰ عیناً
حفظ شد و در بازاجرا ۲۷۰ کیس و ۲۰٬۵۲۰ عنصر و ناهمخوانی
۰ داد؛ فقط رفتار واقعیِ قابل‌سنجش و میدان‌های صادقانه
افزوده شد. هیچ موفقیتی جعل نشد: Status و Analyzed و
Checked و Compatible و Created و Merged و Logged و Ran
و Coverage و Extracted و Generated و FilterCreated و
MergedData و Elapsed همیشه صفرند و هیچ تحلیل صوری
رانده و هیچ نتیجهٔ تحلیل (مورد آزمون و اثبات ویژگی و
خطای طراحی) ساخته نمی‌شود.

D1 نیمه‌بسته: runnerها و sldvcompat و sldvmakeharness و
sldvmergeharness و sldvlogsignals و sldvruntest و
sldvextract میدان Message علت انجام‌نشدن و وجود واقعی
فایل مدل روی دیسک (ModelFileExists برای ‎.slx و ‎.mdl) و
مسیرهای برنامه‌ریزی‌شده و وجود واقعی آن‌ها دارند
(PlannedHarness و HarnessFileExists و PlannedResultsDir
و ResultsDirExists و ExistingHarnesses و
NewModelFileExists) و sldvrun با دو خروجی شکل مستند
‎[status,files] را واقعاً می‌دهد (status صفر صادقانه و
files متن تهی صادقانه)؛ تک‌خروجی‌ها همچنان ساختارند نه
status عددی یا مسیر فایل هارنس یا دادهٔ لاگ مستند و
سنجاق ماند. D2 نیمه‌بسته: sldvrun وجود واقعی فایل مدل
و پوشهٔ نتایج برنامه‌ریزی‌شده و وجود واقعی آن را
می‌سنجد؛ هیچ تحلیل صوری واقعی رانده نمی‌شود و Status و
Analyzed صفر ماندند و سنجاق ماند. D3 نیمه‌بسته:
sldvcompat وجود واقعی فایل مدل را می‌سنجد؛ هیچ مدل
واقعی‌ای برای بلوک‌های ناسازگار سنجیده نمی‌شود و
Checked و Compatible صفر ماندند و سنجاق ماند. D4
نیمه‌بسته: sldvmakeharness مسیر هارنس برنامه‌ریزی‌شده
‎<leaf>_harness و وجود واقعی فایل آن و
sldvmergeharness شمار هارنس‌های موجود روی دیسک را
واقعاً می‌سنجند؛ هیچ مدل هارنسی ساخته یا ادغام نمی‌شود
و Created و Merged صفر ماندند و سنجاق ماند. D5
نیمه‌بسته: sldvlogsignals وجود واقعی فایل مدلِ ریشهٔ
مسیر را می‌سنجد؛ هیچ شبیه‌سازی‌ای رانده و مقادیر پورت
ورودی لاگ نمی‌شود و Logged و NumSignals صفر ماندند و
سنجاق ماند. D6 نیمه‌بسته: sldvoptions پیش‌فرض‌های مستند
را به صورت متن واقعی دارد (Mode برابر TestGeneration و
ModelCoverageObjectives برابر ConditionDecision) و
Settable صفر صادقانه است و sldvruntestopts و
sldvharnessopts به صورت تحلیلی با شمار جفت‌های نام و
مقدار و Settable صفر ساخته شدند؛ شیء گزینه قابل تنظیم
نیست و انتساب Mode کد ModeCode را همگام نمی‌کند و سنجاق
ماند. D7 نیمه‌بسته: sldvruntest وجود واقعی فایل مدل و
پوشهٔ نتایج برنامه‌ریزی‌شده و sldvextract وجود واقعی
فایل مدل تازه را می‌سنجند و sldvreport و sldvmakefilter
و sldvgencov و sldvgenspreadsheet و sldvtimer و
sldvmergedata و sldvruncgvtest به صورت تحلیلی با صفرهای
صادقانه ساخته شدند؛ هیچ مورد آزمونی شبیه‌سازی و پوششی
ثبت و مدل تازه و گزارش و فیلتر و صفحه‌گسترده‌ای ساخته
نمی‌شود و Ran و Coverage و Extracted و Generated صفر
ماندند و سنجاق ماند. D8 نیمه‌بسته: نه نام سادهٔ مستند
مانده ساخته شد؛ نحو نقطه‌دار sldv.test و sldv.condition
و Sldv.Options و سطح‌های نقطه‌دار نامزدهای ردشدهٔ گام
۷۹۰ (sltest.* و slreq.* و systemcomposer.* و
matlabtest.*) نیست و سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: پوشهٔ نتایج
برنامه‌ریزی‌شدهٔ sldvrun و sldvruntest به صورت
‎sldv_output/<leaf>، متن تهی خروجی دوم sldvrun، گزارش
برنامه‌ریزی‌شده با پسوند ‎_report.html، فیلتر
برنامه‌ریزی‌شده با پسوند ‎_filter.cvf، صفحه‌گستردهٔ
برنامه‌ریزی‌شده با پسوند ‎_testcases.xlsx، قرارداد جفت
نام و مقدار گزینه‌های runtest و harness بدون اعتبارسنجی
نام ویژگی‌ها، قرارداد آرگومان sldvtimer و sldvgencov و
sldvruncgvtest، و میدان‌های شبیه‌سازی Message و
ModelFileExists و PlannedHarness و HarnessFileExists و
PlannedResultsDir و ResultsDirExists و
ExistingHarnesses و NewModelFileExists و Mode و
ModelCoverageObjectives و Settable و DataFile و
DataFileExists و PlannedReport و ReportExists و
NumPairs و PlannedFilter و FilterExists و
FilterCreated و PlannedSpreadsheet و SpreadsheetExists
و Generated و Elapsed و NumFiles و ExistingFiles و
MergedData و HasData و HasOpts. هیچ معنای ساختگی
تمام‌بسته اعلام نشد و هیچ D تمام‌بسته نیست؛ هر هشت
نیمه‌بسته‌اند.

هیچ پین test_fuzz790 برداشته نشد (هر ۸ پین D1 تا D8
ماند، چون هیچ‌یک موفقیت غیرمنتظره نداد)؛ آن نگهبان
همچنان ۱۳ تست دارد. فازینگ خود گام: ۱۸۰ کیس و ۷٬۰۲۰
عنصر، ناهمخوانی ۰، سه بذر ۷۹۳ و ۱۷۹۳ و ۲۷۹۳، در برابر
مرجع مستقل مسیر برنامه‌ریزی‌شده و متن پیش‌فرض‌های
sldvoptions و شمار جفت گزینه‌ها و شمار فایل‌های ادغام
و چک‌سام و صفرهای Status و Analyzed و Generated و Ran؛
بازاجرای سبد ۷۹۰: ۲۷۰ کیس و ۲۰٬۵۲۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat793: ۲۱ تست (۱۳ سبز و ۸ سنجاق مانده:
شکل تک‌خروجی، تحلیل واقعی، سنجش سازگاری، ساخت و ادغام
هارنس، لاگ سیگنال، شیء قابل تنظیم، شبیه‌سازی آزمون و
کشیدن مدل، رابط نقطه‌دار sldv.*) و test_fuzz790:
۱۳ تست (۵ سبز و ۸ سنجاق)؛ مجموع هر دو ۳۴ تست با ۱۸ سبز
و ۱۶ سنجاق، و بازاجرای دوم نیز همان نتیجه را داد.
