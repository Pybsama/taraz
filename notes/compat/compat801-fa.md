# گام ۸۰۱ — سازگاری Simulink Real-Time (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz798-fa.md در
ext_compat801.py رسیدگی شد: ۵ نام تازهٔ مستند رسمی
MathWorks (slrtLogViewer و slrtPerformanceAnalyzer و
addTarget و removeTarget و getDefaultTargetName، هر
پنج همان نام‌های سادهٔ مستند ساخته‌نشدهٔ کاتالوگ گام
۷۹۸ و مستندبودنشان در فهرست توابع رسمی MathWorks برای
Simulink Real-Time دوباره وریفای شد؛ غیبت هر ۵ پیش از
ساخت در برابر mr.BUILTINS با جمع کل ۶۴۰۳ راستی‌آزمایی
شد و جمع با لاین‌های موازی در حرکت است؛ افزودهٔ این
فایل دقیقاً ۵ است) و ۸ override (هر ۸ نام گام ۷۹۸)؛
ثبت با glob خودکار ext_compat* پس از ext_fuzz798،
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد. سبد
فازینگ گام ۷۹۸ عیناً حفظ شد و در بازاجرا ۲۷۰ کیس و
۱۵٬۱۲۰ عنصر و ناهمخوانی ۰ داد؛ فقط رفتار واقعیِ
قابل‌سنجش و میدان‌های صادقانه افزوده شد. هیچ موفقیتی
جعل نشد: Connected و Loaded و Running و Opened و
Generated و Configured و Known و Applied و NumSignals
و NumParameters و NumTasks و MaxTet و STFLength و
NumApps و NumLogEntries و NumThreads و Added و Removed
و Stored و NumTargets و AddressKnown همیشه صفرند و
هیچ رایانهٔ مقصدی وصل و برنامه‌ای بار یا اجرا و
پنجره‌ای گشوده و تعریف رایانه‌ای افزوده یا حذف
نمی‌شود.

D1 نیمه‌بسته: هر ۸ نام Message علت انجام‌نشدن و
متن‌های واقعی مستند یا وجود واقعی فایل روی دیسک دارند
و getDefaultTargetName نام پیش‌فرض کارخانهٔ مستند را
به صورت متن واقعی دارد (FactoryDefaultName برابر
TargetPC1)؛ تک‌خروجی‌ها همچنان ساختارند نه شیء Target
یا متن نام STF یا متن نام پیش‌فرض و سنجاق ماند. D2
نیمه‌بسته: slrealtime پیش‌فرض‌بودن نام را واقعاً
می‌سنجد (IsDefaultName)؛ هیچ رایانهٔ مقصد واقعی‌ای
وصل و برنامه‌ای بار یا اجرا نمی‌شود و Connected و
Loaded و Running صفر ماندند و سنجاق ماند. D3
نیمه‌بسته: slrtExplorer عنوان واقعی پنجره و
slrtLogViewer نام واقعی برگهٔ System Log Viewer را به
صورت متن دارند؛ هیچ پنجرهٔ Explorer یا برگهٔ گزارش
واقعی‌ای گشوده نمی‌شود و Opened و NumLogEntries صفر
ماندند و سنجاق ماند. D4 نیمه‌بسته: slrtTETMonitor
نام واقعی برگه و slrtPerformanceAnalyzer وجود واقعی
فایل ردیابی و پسوند مستند آن (IsTraceFile برای ‎.txt و
‎.log) را می‌سنجد؛ هیچ زمان اجرای وظیفه یا خط زمانی
واقعی‌ای نشان داده نمی‌شود و NumTasks و MaxTet و
NumThreads صفر ماندند و سنجاق ماند. D5 نیمه‌بسته:
slrtAppGenerator عنوان واقعی ابزار را به صورت متن
دارد؛ هیچ برنامهٔ پنل ابزار واقعی‌ای ساخته نمی‌شود و
Generated و NumApps صفر ماندند و سنجاق ماند. D6
نیمه‌بسته: slrtApplicationInspector وجود واقعی فایل
‎.mldatx روی دیسک را می‌سنجد (FileExists)؛ هیچ فایل
واقعی‌ای خوانده و سیگنال و پارامتری فهرست نمی‌شود و
NumSignals و NumParameters صفر ماندند و سنجاق ماند.
D7 نیمه‌بسته: configureModelForTargetPlatform وجود
واقعی فایل مدل (ModelFileExists برای ‎.slx و ‎.mdl) و
getSTFName نام STF مستند محصول را به صورت متن واقعی
دارد (DocumentedSTFName برابر slrealtime.tlc، بی‌ادعای
شناخت سکوی رایانهٔ مقصد)؛ هیچ تنظیمی بر مدل نشانده و
سکویی شناخته نمی‌شود و Configured و Known و STFLength
صفر و STFName تهی ماندند و سنجاق ماند. D8 نیمه‌بسته:
پنج نام سادهٔ مستند مانده ساخته شد و setipaddr میدان
Message و AddressKnown صفر صادقانه و پیش‌فرض‌بودن نام
را دارد؛ هیچ تعریف رایانه‌ای افزوده یا حذف یا نگه
داشته نمی‌شود (Added و Removed و Stored و NumTargets
صفرند) و هیچ نشانی IP یا netmask واقعی‌ای نشانده
نمی‌شود و Applied صفر ماند و سنجاق ماند؛
setDefaultTargetName و getTargetNames و
getTargetSettings مستند همچنان ساخته نشده‌اند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: قرارداد
آرگومان addTarget و removeTarget و
getDefaultTargetName (در مستندات رسمی روی شیء Targets
نقطه‌دار slrealtime.Targets و برای addTarget با شیء
TargetSettings؛ این‌جا متن یا ساختار دارای Name و شیء
نقطه‌داری شبیه‌سازی نشد)، قرارداد بی‌آرگومان یا با
فایل ردیابی slrtPerformanceAnalyzer (صورت مستند)، و
میدان‌های شبیه‌سازی Message و DefaultName و
IsDefaultName و WindowTitle و TabName و
GeneratorTitle و FileExists و ModelFileExists و
DocumentedSTFName و AddressKnown و NumLogEntries و
HasFile و IsTraceFile و NumThreads و Added و Removed و
Stored و NumTargets و FactoryDefaultName. هیچ معنای
ساختگی تمام‌بسته اعلام نشد و هیچ D تمام‌بسته نیست؛ هر
هشت نیمه‌بسته‌اند.

هیچ پین test_fuzz798 برداشته نشد (هر ۸ پین D1 تا D8
ماند، چون هیچ‌یک موفقیت غیرمنتظره نداد)؛ آن نگهبان
همچنان ۱۳ تست دارد. فازینگ خود گام: ۱۸۰ کیس و ۱۴٬۹۴۰
عنصر، ناهمخوانی ۰، سه بذر ۸۰۱ و ۱۸۰۱ و ۲۸۰۱، در برابر
مرجع مستقل پیش‌فرض‌بودن نام و متن پیش‌فرض کارخانه و
نام STF مستند و وجود واقعی فایل و پسوند ردیابی و
چک‌سام و صفرهای Connected و Opened و Generated و
Configured و Applied و Added و Removed؛ بازاجرای سبد
۷۹۸: ۲۷۰ کیس و ۱۵٬۱۲۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat801: ۲۱ تست (۱۳ سبز و ۸ سنجاق مانده:
شکل تک‌خروجی، اتصال واقعی، پنجرهٔ Explorer، پایش
TET، ساخت برنامه، بازرسی برنامه، پیکربندی و STF،
ثبت تعریف رایانه) و test_fuzz798: ۱۳ تست (۵ سبز و ۸
سنجاق)؛ مجموع هر دو ۳۴ تست با ۱۸ سبز و ۱۶ سنجاق.
