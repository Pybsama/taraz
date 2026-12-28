# گام ۷۹۸ — هستهٔ Simulink Real-Time (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها سنجیده شدند: Simulink 3D Animation در گام
۷۵۸ و Automated Driving Toolbox در گام ۵۶۲ بسته
بودند، Simulink Code Inspector API نقطه‌دار دارد
(slci.*) و Vehicle Dynamics Blockset و Powertrain
Blockset نام سادهٔ مستندشان کمتر از آستانه و بیشتر
بلاک است؛ Simulink Real-Time در PHASES-fa.md و
DOCS-fa.md صفر بار آمده و هرگز ساخته نشده بود (فقط
در گام‌های پیشین به‌سبب کمتر از بیست نام رد شده
بود). سیزده نام سادهٔ مستند و غایب از صفحه‌های رسمی
MathWorks شمرده شد و این گام هشت نام هسته را
می‌سازد. پنج نام سادهٔ مستند دیگر غایب و در
مانده‌اند و ساخته نشدند: slrtLogViewer و
slrtPerformanceAnalyzer و addTarget و removeTarget و
getDefaultTargetName. غیبت هر سیزده نام پیش از ساخت
در برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام
بررسی ۶۳۹۳ بود و با لاین‌های موازی در حرکت است؛
افزودهٔ این فایل دقیقاً ۸ است). قرارداد هر نام از
صفحه‌های رسمی MathWorks خوانده شد: slrealtime بی
آرگومان شیء Target رایانهٔ پیش‌فرض TargetPC1 و با
نام، رایانهٔ نام‌دار را می‌سازد؛ slrtExplorer و
slrtTETMonitor و slrtAppGenerator بی آرگومان
به‌ترتیب Explorer و پایشگر زمان اجرای وظیفه و App
Generator را می‌گشایند؛ slrtApplicationInspector
(path) بازرس ویژگی فایل برنامهٔ .mldatx را
می‌گشاید؛ configureModelForTargetPlatform(target,
model) مدل را برای سکوی رایانهٔ مقصد پیکربندی
می‌کند؛ getSTFName(target) نام فایل هدف سامانه را
برمی‌گرداند؛ setipaddr(target) نشانی IP و netmask
رایانهٔ مقصد را می‌نشاند. هیچ نام نقطه‌داری
(slrealtime.* و slci.*) شبیه‌سازی نشد. موتور واقعی
نیست: هیچ رایانهٔ مقصدی وصل و هیچ برنامه‌ای بار یا
اجرا و هیچ پنجره‌ای گشوده و هیچ مدلی پیکربندی و
هیچ نشانی‌ای نشانده نمی‌شود و Connected و Loaded و
Running و Opened و Generated و Configured و Known
و Applied و NumSignals و NumParameters و NumTasks و
MaxTet و STFLength همیشه صفرند و هیچ موفقیتی جعل
نشد؛ هستهٔ تحلیلی درحافظه است (تجزیهٔ نام و مسیر و
برگ، با Simulated یک). این مرز در D1 تا D8 ثبت
است. سیم‌کشی با glob خودکار ext_*.py در mr.py است؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۹۸ و ۱۷۹۸ و ۲۷۹۸) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس نام‌دار یا
پیش‌فرض بودن رایانه و نام مدل و پیشوند و پسوند مسیر
فایل برنامه تصادفی ساخته شد و هر هشت تابع با طول و
برگ و عمق مسیر و چک‌سام سنجیده شد؛ مرجع فرم بستهٔ
مستقل است. نتیجه:
cases=270 elements=15120 mismatches=0
(پیش از ساخت هر ۸ نام غایب بود، پس ناهمخوانی
۱۵٬۱۲۰ به ۰ رسید). جریان مستند و پانزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۸)

slrealtime، slrtExplorer، slrtTETMonitor،
slrtAppGenerator، slrtApplicationInspector،
configureModelForTargetPlatform، getSTFName،
setipaddr.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

Slrealtime و slRealTime و slrealtimes و
slrtExplorers و slrtexplorer و slrtTETMonitors و
slrtAppGenerators و slrtApplicationInspectors و
configureModelForTargetPlatforms و getSTFNames و
setipaddrs و slrtExplor؛ غیبتشان در تست نگهبان پین
شده است. نام‌های مستند ساخته‌نشده (پنج نام سادهٔ
slrtLogViewer و slrtPerformanceAnalyzer و addTarget
و removeTarget و getDefaultTargetName) در مانده
می‌مانند.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار تحلیلی است؛ شیء Target
  slrealtime و متن نام STF در getSTFName
  برنمی‌گردد.
- D2: هیچ رایانهٔ مقصد واقعی‌ای وصل نمی‌شود و
  برنامه‌ای بار یا اجرا نمی‌شود؛ Connected و
  Loaded و Running همیشه صفرند.
- D3: slrtExplorer هیچ پنجرهٔ Explorer واقعی‌ای
  نمی‌گشاید؛ Opened صفر است.
- D4: slrtTETMonitor هیچ زمان اجرای وظیفهٔ
  واقعی‌ای نشان نمی‌دهد؛ NumTasks و MaxTet صفرند.
- D5: slrtAppGenerator هیچ برنامهٔ پنل ابزار
  واقعی‌ای نمی‌سازد؛ Generated و NumApps صفرند.
- D6: slrtApplicationInspector هیچ فایل .mldatx
  واقعی‌ای را نمی‌خواند و سیگنال و پارامتری فهرست
  نمی‌کند؛ NumSignals و NumParameters صفرند.
- D7: configureModelForTargetPlatform هیچ تنظیمی
  بر مدل نمی‌نشاند و getSTFName سکوی واقعی را
  نمی‌شناسد؛ Configured و Known و STFLength
  صفرند و STFName تهی است.
- D8 (مرز واقعی موتور): پنج نام مستند slrtLogViewer
  و slrtPerformanceAnalyzer و addTarget و
  removeTarget و getDefaultTargetName ساخته نشدند و
  setipaddr هیچ نشانی IP یا netmask واقعی‌ای
  نمی‌نشاند؛ Applied صفر است و هیچ‌یک شبیه‌سازی
  نشدند و صادقانه غایب‌اند.
