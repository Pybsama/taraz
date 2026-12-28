# گام ۸۰۹ — سازگاری Simulink Code Inspector (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz806-fa.md در
ext_compat809.py رسیدگی شد: ۳ نام تازهٔ مستند رسمی
MathWorks (fixIncompatibilities و setFollowModelLinks
و setTerminateOnIncompatibility، هر سه همان نام‌های
سادهٔ مستند ساخته‌نشدهٔ کاتالوگ گام ۸۰۶؛ افزودهٔ این
فایل دقیقاً ۳ است) و ۸ override (هر ۸ نام گام ۸۰۶:
slciadvisor و checkCompatibility و setTopModel و
setCodeFolder و setCodePlacement و setReportFolder و
setShowReport و setGenerateCode)؛ ثبت با glob خودکار
ext_compat* پس از ext_fuzz806، mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد. سبد فازینگ گام ۸۰۶ در
طراحی عیناً حفظ شد و فقط رفتار واقعیِ قابل‌سنجش و
میدان‌های صادقانه افزوده شد. هیچ نشست مشاوری گشوده
نمی‌شود، هیچ سازگاری و بازرسی‌ای اجرا نمی‌شود، هیچ
ناسازگاری‌ای اصلاح نمی‌شود، هیچ کدی تولید و هیچ
گزارشی نوشته و گشوده نمی‌شود و هیچ موفقیتی جعل نشد:
Opened و NumChecks و Checked و Inspected و
Generated و ReportShown و ReportWritten و NumPass و
NumWarn و NumFail و Fixed و NumFixed همیشه صفرند.
نشاندن‌های تازه واقعاً در رجیستری سازگاری این فرایند
ذخیره می‌شوند (Stored یک و NumSettings شمار
تنظیم‌های سازگاری همان پیکربندی) و
checkCompatibility و fixIncompatibilities همان
رجیستری را می‌خوانند (HasCompatConfig و
NumCompatSettings و TotalNumSettings).

D1 نیمه‌بسته: هر ۸ نام گام ۸۰۶ میدان Message علت
انجام‌نشدن و متن‌های واقعی یا وجود واقعی روی دیسک
دارند (ModelFileExists و DisplayResults و Folder و
FolderExists و Placement و IsTopModel و ShowReport
و GenerateCode)؛ تک‌خروجی‌ها همچنان ساختار رجیستری‌اند
نه اشیای نتیجهٔ واقعی و Checked صفر ماند و سنجاق
ماند. D2 نیمه‌بسته: slciadvisor وجود واقعی فایل مدل
‎.slx یا ‎.mdl روی دیسک را می‌سنجد (ModelFileExists)؛
هیچ نشست SLCI Advisor واقعی‌ای گشوده نمی‌شود و
Opened و NumChecks صفر ماندند و سنجاق ماند. D3
نیمه‌بسته: checkCompatibility متن واقعی گزینهٔ
DisplayResults را دارد و رجیستری سازگاری را نیز
می‌خواند (HasCompatConfig و NumCompatSettings و
TotalNumSettings)؛ هیچ سازگاری واقعی‌ای سنجیده
نمی‌شود و Checked و NumPass و NumWarn و NumFail صفر
ماندند و سنجاق ماند. D4 نیمه‌بسته: setTopModel مقدار
واقعی نشانده‌شده را دارد (IsTopModel برابر Value)؛
به بازرسی واقعی نمی‌رسد و Inspected صفر ماند و سنجاق
ماند. D5 نیمه‌بسته: setCodeFolder وجود واقعی پوشه
روی دیسک و متن واقعی پوشه را دارد (FolderExists و
Folder) و setCodePlacement متن واقعی جای کد را دارد
(Placement)؛ هیچ کد ساخته‌شدهٔ واقعی‌ای خوانده
نمی‌شود و Inspected صفر ماند و سنجاق ماند. D6
نیمه‌بسته: setReportFolder وجود واقعی پوشه روی دیسک
و متن واقعی پوشه را دارد (FolderExists و Folder)؛
هیچ گزارش بازرسی واقعی‌ای نوشته نمی‌شود و
ReportWritten صفر ماند و سنجاق ماند. D7 نیمه‌بسته:
setShowReport و setGenerateCode مقدار واقعی
نشانده‌شده را دارند (ShowReport و GenerateCode برابر
Value)؛ هیچ گزارشی گشوده و هیچ کدی تولید نمی‌شود و
ReportShown و Generated صفر ماندند و سنجاق ماند. D8
نیمه‌بسته: هر سه نام سادهٔ مستند مانده ساخته شد و دو
نشانندهٔ تازه واقعاً در رجیستری سازگاری می‌نشینند و
fixIncompatibilities همان رجیستری را می‌خواند؛ هیچ
ناسازگاری‌ای اصلاح و هیچ بازرسی واقعی‌ای اجرا
نمی‌شود و Fixed و NumFixed و Inspected صفر ماندند و
سنجاق ماند. حدس‌های برچسب‌خورده در docstring فایل‌اند:
قرارداد آرگومان هر سه نام تازه (روش‌های شیء پیکربندی
slci.Configuration؛ این‌جا متن یا ساختار دارای Name و
شیء نقطه‌داری شبیه‌سازی نشد) و میدان‌های شبیه‌سازی
Message و ModelFileExists و DisplayResults و
HasCompatConfig و NumCompatSettings و
TotalNumSettings و IsTopModel و Folder و FolderExists
و Placement و ShowReport و GenerateCode و
FollowModelLinks و TerminateOnIncompatibility و
Fixed و NumFixed. هیچ معنای ساختگی تمام‌بسته اعلام
نشد و هیچ D تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند و
تمام‌بسته صفر است.

هیچ پین test_fuzz806 برداشته نشد (هر ۸ پین D1 تا D8
ماند، چون مرز موتور بر هر هشت مانده و هیچ‌یک موفقیت
غیرمنتظره نمی‌دهد)؛ آن نگهبان همچنان ۱۳ تست دارد (۵
سبز و ۸ سنجاق). نگهبان test_compat809 در طراحی ۲۱
تست دارد: ۱۳ سبز (نام‌ها، نام‌های ردشده، مثال‌های
راهنما، D1 تا D8، خطاهای مستند، فازینگ سه‌بذری) و ۸
سنجاق expectedFailure برای ماندهٔ مرز موتور. فازینگ
خود گام در طراحی سه بذر ۸۰۹ و ۱۸۰۹ و ۲۸۰۹ و ۱۸۰
کیس و ۲۰٬۷۰۰ عنصر است (۱۱۵ عنصر در هر کیس) در برابر
مرجع مستقل فرم بستهٔ پایتون خالص.

وضعیت اجرا: لاین به‌سبب بررسی خطر اجرای محتوای ریپو
تست‌ها را اجرا نکرد؛ هماهنگ‌کننده هر دو نگهبان را
بازاجرا کرد: ۳۴ تست سبز (۱۶ expectedFailure)، فازینگ
۸۰۹ با ۱۸۰ کیس و ۲۰٬۷۰۰ عنصر و ناهمخوانی ۰، و سبد
۸۰۶ سالم با ۲۷۰ کیس و ۱۹٬۹۸۰ عنصر و ناهمخوانی ۰.
افزودهٔ این فایل به شمار نام‌ها دقیقاً ۳ است (۸
override نام تازه نمی‌سازد) و شمار کل BUILTINS پس از
گام‌های ۸۰۹ و ۸۱۰ برابر ۶٬۴۴۹ سنجیده شد.
