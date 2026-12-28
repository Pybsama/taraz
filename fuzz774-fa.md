# گام ۷۷۴ — هستهٔ MATLAB Compiler و Deployment (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزد دستور سنجیده شد: فهرست رسمی Application
Deployment در MathWorks بیشتر نقطه‌دار است
(compiler.build.* و compiler.package.* و
compiler.runtime.* و simulink.compiler.* و mps.*) و
mclmcrInitialize و MCRVersion نام‌های C و .NET‌اند،
نه تابع متلب، و depfun حذف‌شده و
matlab.codetools.requiredFilesAndProducts نقطه‌دار
است؛ اما با اپ‌های هدف‌ویژهٔ R2025a شمار نام‌های
سادهٔ مستند غایب به ۲۴ رسید و پیوت لازم نشد
(cppSharedLibraryCompiler وارسی نشد و نیامد؛ املای
مستند dotNetAssemblyCompiler و excelAddinCompiler
است و صورت‌های dotNETAssemblyCompiler و
excelAddInCompiler غلط‌حروف‌اند). غیبت هر ۲۴ نام زیر
پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل هنگام بررسی ۶۲۴۶ بود و با لاین‌های موازی
در حرکت است؛ افزودهٔ این فایل دقیقاً ۲۴ است).
قرارداد هر نام از صفحه‌های رسمی MathWorks خوانده
شد: mcc با -m و -e و -l و -W و -o و -a و -d،
deploytool با -build و -package،
createDeploymentScript از فایل PRJ، ctfroot و
isdeployed و ismcc، mcrversion و mcrinstaller،
mbuild با -setup، اپ‌های applicationCompiler تا
dotNetAssemblyCompiler با نام پروژهٔ اختیاری،
componentinfo و figToImStream با قالب تصویر و
getmcruserdata و setmcruserdata با کلید و مقدار.
استقرار واقعی نیست: هیچ اجرایی و کتابخانه و آرشیو
CTF و نصاب و Runtime و پنجرهٔ اپی ساخته نمی‌شود و
Built و AppOpen و Created همیشه صفرند و هیچ
موفقیتی جعل نشد؛ هستهٔ تحلیلی درحافظه است (تجزیهٔ
گزینه‌های mcc و mbuild و استنتاج هدف و نام خروجی،
شمارندهٔ بازشدن اپ‌ها، رجیستری userdata، جریان
بایت شبیه‌سازی‌شدهٔ figToImStream با سرآیند قالب و
چک‌سام فرم‌بسته) و isdeployed و ismcc صادقانه
صفرند، چون این مفسر نه مستقر است و نه در حال
کامپایل. این مرز در D1 تا D8 ثبت است. سیم‌کشی با
glob خودکار ext_*.py در mr.py است؛ mr.py دست
نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۷۴ و ۱۷۷۴ و ۲۷۷۴) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس نام فایل و
خروجی و پروژه و کلید userdata و مقدار عددی و بردار
و ماتریس fig و قالب تصویر و مشخصهٔ -W و اپ کامپایلر
و حالت deploytool تصادفی ساخته شد و هدف و نام
خروجی mcc و شمار فایل و گزینه و فایل افزوده و
mbuild و deploytool و نام اسکریپت استقرار و طول
ctfroot و صفرهای isdeployed و ismcc و میدان‌های
mcrversion و mcrinstaller و هدف و شمارندهٔ اپ و
componentinfo و بایت‌های figToImStream و خواندن و
نوشتن userdata سنجیده شد؛ مرجع فرم بستهٔ مستقل
است. نتیجه:
cases=270 elements=17362 mismatches=0
(پیش از ساخت هر ۲۴ نام غایب بود، پس ناهمخوانی
۱۷٬۳۶۲ به ۰ رسید). جریان مستند استقرار و سیزده
خطای اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست
دارد: ۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۲۴)

mcc، deploytool، createDeploymentScript، ctfroot،
isdeployed، ismcc، mcrversion، mcrinstaller،
mbuild، libraryCompiler، productionServerCompiler،
applicationCompiler، webAppCompiler،
excelAddinCompiler، standaloneApplicationCompiler،
javaPackageCompiler، cSharedLibraryCompiler،
comComponentCompiler، pythonPackageCompiler،
dotNetAssemblyCompiler، componentinfo،
figToImStream، getmcruserdata، setmcruserdata.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

MCC و deployTool و ctfRoot و mcrVersion و
mcrInstaller و isDeployed و applicationcompiler و
librarycompiler و webappcompiler و
excelAddInCompiler و dotNETAssemblyCompiler و
getMcrUserData؛ غیبتشان در تست نگهبان پین شده است.
نام‌های مستند ساخته‌نشده (API نقطه‌دار compiler.*
و simulink.compiler.* و mps.* و نام‌های C و .NET
مانند mclmcrInitialize و MCRVersion و
cppSharedLibraryCompiler وارسی‌نشده) در مانده
می‌مانند و در D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: mcc و mbuild هیچ اجرایی و کتابخانه‌ای
  نمی‌سازند و Built همیشه صفر است؛ فایل خروجی روی
  دیسک نیست.
- D2: deploytool و یازده اپ کامپایلر پنجره و پروژهٔ
  واقعی باز نمی‌کنند و AppOpen همیشه صفر است.
- D3: ctfroot مسیر شبیه‌سازی‌شده است و پوشهٔ واقعی
  آرشیو مستقر نیست؛ isdeployed و ismcc صادقانه
  صفرند و حالت مستقر یا کامپایل شبیه‌سازی نشد.
- D4: mcrversion و mcrinstaller نسخه و نصاب واقعی
  MATLAB Runtime ندارند و عدد نسخه‌ای ساخته نشد
  (Major و Minor صفر و Version برابر simulated).
- D5: createDeploymentScript فایل اسکریپت واقعی
  نمی‌نویسد و Created همیشه صفر است.
- D6: figToImStream تصویر واقعی شکل را رمز نمی‌کند؛
  جریان شبیه‌سازی‌شده فقط سرآیند قالب و ابعاد و
  چک‌سام است.
- D7: componentinfo رجیستری سیستم را نمی‌خواند و
  Registered همیشه صفر است و userdata فقط در
  حافظهٔ همین نشست می‌ماند.
- D8 (مرز واقعی موتور): API نقطه‌دار
  compiler.build.* و compiler.package.* و
  compiler.runtime.download و simulink.compiler.*
  و mps.* نیست؛ هیچ‌یک شبیه‌سازی نشدند و صادقانه
  غایب‌اند.
