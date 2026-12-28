# گام ۸۰۶ — هستهٔ Simulink Code Inspector (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

Simulink Code Inspector در PHASES-fa.md و DOCS-fa.md
صفر بار آمده و هرگز ساخته نشده بود. دوازده نام سادهٔ
مستند از صفحه‌ها و مثال رسمی MathWorks شمرده شد:
slciadvisor و checkCompatibility و setTopModel و
setCodeFolder و setCodePlacement و setReportFolder و
setShowReport و setGenerateCode و
fixIncompatibilities و setFollowModelLinks و
setTerminateOnIncompatibility و inspect. یازده نام
نخست غایب و inspect از پیش حاضر بود؛ غیبت هر یازده
نام پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل هنگام بررسی ۶۴۱۶ بود و با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۸ است) و چون از
آستانهٔ هشت گذشت، Requirements Toolbox و Simulink
Check و DO Qualification Kit سنجیده نشدند و
ردشده‌ای در این گام نیست. این گام هشت نام هسته را
می‌سازد و سه نام مستند دیگر غایب و در مانده‌اند و
ساخته نشدند: fixIncompatibilities و
setFollowModelLinks و setTerminateOnIncompatibility.
قرارداد هر نام از مستندات رسمی MathWorks خوانده شد:
slciadvisor('model_name') نشست SLCI Advisor را برای
مدل باز می‌کند؛ checkCompatibility(cfgObj
[,'DisplayResults',value]) سازگاری مدل با بازرسی کد
را می‌سنجد و نتیجه برمی‌گرداند؛ setTopModel(cfgObj,
flag) مدل را مدل سطح‌بالا می‌نشاند؛
setCodeFolder(cfgObj,folder) و
setCodePlacement(cfgObj,placement) جای کد ساخته‌شده
را مشخص می‌کنند؛ setReportFolder(cfgObj,folder)
پوشهٔ گزارش بازرسی و setShowReport(cfgObj,flag)
گشودن خودکار گزارش و setGenerateCode(cfgObj,flag)
تولید کد پیش از بازرسی را می‌نشانند. هیچ نام
نقطه‌داری (slci.Configuration) شبیه‌سازی نشد. موتور
واقعی نیست: هیچ نشست مشاوری گشوده نمی‌شود، هیچ
سازگاری و بازرسی‌ای اجرا نمی‌شود، هیچ کدی تولید و
هیچ گزارشی نوشته و گشوده نمی‌شود و Opened و
Checked و Inspected و Generated و ReportShown و
NumPass و NumWarn و NumFail همیشه صفرند و هیچ
موفقیتی جعل نشد؛ هستهٔ واقعی حالت و رجیستری
درحافظه است: نشاندن‌ها واقعاً در رجیستری این فرایند
ذخیره می‌شوند (Stored یک و NumSettings شمار
تنظیم‌های همان پیکربندی) و checkCompatibility همان
رجیستری را می‌خواند (HasConfig و NumSettings)، با
Simulated یک. این مرز در D1 تا D8 ثبت است. سیم‌کشی
با glob خودکار ext_*.py در mr.py است؛ mr.py دست
نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۸۰۶ و ۱۸۰۶ و ۲۸۰۶) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس نام مدل و
پیکربندی تازه و پرچم‌های سطح‌بالا و نمایش گزارش و
تولید کد و پیشوند پوشه و جای کد و گزینهٔ
DisplayResults تصادفی ساخته شد و هر هشت تابع با
طول و برگ و عمق مسیر و چک‌سام و شمار تنظیم‌های
رجیستری سنجیده شد؛ مرجع فرم بستهٔ مستقل پایتون
خالص است. نتیجه:
cases=270 elements=19980 mismatches=0
(پیش از ساخت هر ۸ نام غایب بود، پس ناهمخوانی
۱۹٬۹۸۰ به ۰ رسید). جریان مستند و دوازده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۸)

slciadvisor، checkCompatibility، setTopModel،
setCodeFolder، setCodePlacement، setReportFolder،
setShowReport، setGenerateCode.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

Slciadvisor و slciadvisors و checkCompatibilities و
checkcompatibility و setTopModels و setCodeFolders و
setCodePlacements و setReportFolders و setShowReports
و setGenerateCodes و slciadviso و setTopMode؛
غیبتشان در تست نگهبان پین شده است. نام‌های مستند
ساخته‌نشده (سه نام fixIncompatibilities و
setFollowModelLinks و setTerminateOnIncompatibility)
در مانده می‌مانند و inspect از پیش حاضر بود و
ساخته نشد.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار رجیستری است؛ اشیای نتیجهٔ
  واقعی در checkCompatibility برنمی‌گردد و Checked
  صفر است.
- D2: slciadvisor هیچ نشست SLCI Advisor واقعی‌ای
  نمی‌گشاید؛ Opened و NumChecks صفرند.
- D3: checkCompatibility هیچ سازگاری واقعی‌ای
  نمی‌سنجد؛ Checked و NumPass و NumWarn و NumFail
  صفرند و فقط رجیستری خوانده می‌شود.
- D4: setTopModel فقط در رجیستری می‌نشیند و به
  بازرسی واقعی نمی‌رسد؛ Inspected صفر است.
- D5: setCodeFolder و setCodePlacement فقط در
  رجیستری می‌نشینند و هیچ کد ساخته‌شدهٔ واقعی‌ای
  خوانده نمی‌شود؛ Inspected صفر است.
- D6: setReportFolder فقط در رجیستری می‌نشیند و
  هیچ گزارش بازرسی واقعی‌ای نوشته نمی‌شود؛
  ReportWritten صفر است.
- D7: setShowReport و setGenerateCode فقط در
  رجیستری می‌نشینند؛ هیچ گزارشی گشوده و هیچ کدی
  تولید نمی‌شود و ReportShown و Generated صفرند.
- D8 (مرز واقعی موتور): سه نام مستند
  fixIncompatibilities و setFollowModelLinks و
  setTerminateOnIncompatibility ساخته نشدند و هیچ
  بازرسی واقعی‌ای اجرا نمی‌شود؛ Inspected صفر است
  و هیچ‌یک شبیه‌سازی نشدند و صادقانه غایب‌اند.
