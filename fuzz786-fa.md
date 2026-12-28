# گام ۷۸۶ — هستهٔ Polyspace (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

خانواده در PHASES-fa.md صفر بار آمده و هرگز فاز نشده
بود. نامزد نخست کافی بود و نامزدهای بعدی (Embedded
Coder و MATLAB Coder و Datafeed Toolbox و Spreadsheet
Link) سنجیده نشدند: ۱۴ نام سادهٔ مستند و غایب شمرده
شد و این گام هشت نام هسته را می‌سازد. شش نام سادهٔ
مستند دیگر غایب و در مانده‌اند و ساخته نشدند:
polyspaceBugFinderServer و polyspaceCodeProverServer
و polyspaceAutosar و pslinkfun و polyspaceArtifact و
pslinkrunCrossRelease. نامزدهای نقطه‌دار صادقانه رد و
در D8 ثبت شدند و هیچ‌یک شبیه‌سازی نشد:
polyspace.Project و polyspace.Options و
polyspace.BugFinderResults و
polyspace.CodeProverResults و
polyspace.CodingRulesOptions و
polyspace.GenericTargetOptions و
polyspace.ModelLinkOptions و هر matlab.* مرتبط.
غیبت هر هشت نام زیر پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۳۴۹ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۸ است). قرارداد هر نام از صفحه‌های رسمی MathWorks
خوانده شد: polyspaceBugFinder و polyspaceCodeProver
بی آرگومان رابط کاربری را می‌گشایند و با فایل پروژه
(.psprj و .psprjx) یا فایل نتایج یا ‎-sources یا
‎-results-dir یا ‎-options-file تحلیل می‌رانند و
status برمی‌گردانند؛ polyspaceConfigure فرمان ساخت
را ردیابی و پروژه یا فایل گزینه می‌سازد (‎-prog و
‎-output-options-file و ‎-output-platform-project و
‎-compilation-database و ‎-no-project و ‎-no-build)؛
polyspaceroot پوشهٔ نصب را برمی‌گرداند؛
polyspacesetup با install و uninstall و
showpolyspacefolders و گزینه‌های polyspaceFolder و
silent پیوند نصب را برقرار یا قطع می‌کند؛
pslinkoptions با 'ec' یا 'codegen' یا نام مدل یا
S-Function شیء گزینه با پیش‌فرض‌های ResultDir برابر
results_$ModelName$ و VerificationSettings برابر
PrjConfig و VerificationMode برابر BugFinder
می‌سازد؛ pslinkrun روی مدل یا ‎-slcc یا
‎-codegenfolder تحلیل می‌راند و پوشه‌های نتایج
برمی‌گرداند؛ polyspacePackNGo گزینه‌های تحلیل کد
تولیدشده از مدل را بسته‌بندی و مسیر بایگانی
برمی‌گرداند. موتور واقعی نیست: هیچ تحلیلی رانده،
هیچ پروژه یا فایل گزینه‌ای ساخته، هیچ نصبی یافته یا
پیوندی برقرار و هیچ بایگانی‌ای بسته نمی‌شود و Status
و Analyzed و Created و Found و Integrated و Packaged
همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ تحلیلی
درحافظه است (تجزیهٔ هدف و پسوند و حالت و پرچم و
گزینه، با Simulated یک). این مرز در D1 تا D8 ثبت
است. سیم‌کشی با glob خودکار ext_*.py در mr.py است؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۸۶ و ۱۷۸۶ و ۲۷۸۶) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس نام و پیشوند
مسیر و پسوند پروژه و منبع و پوشهٔ نتایج و پرچم
‎-nodesktop و گونهٔ polyspaceConfigure و عمل
polyspacesetup و پوشه و silent و هدف pslinkoptions و
گونهٔ pslinkrun و پرچم مدل مرجع تصادفی ساخته شد و هر
هشت تابع با طول و پایه و پسوند و کد حالت و شمار
گزینه و چک‌سام سنجیده شد؛ مرجع فرم بستهٔ مستقل است.
نتیجه:
cases=270 elements=21600 mismatches=0
(پیش از ساخت هر ۸ نام غایب بود، پس ناهمخوانی
۲۱٬۶۰۰ به ۰ رسید). جریان مستند و چهارده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۸)

polyspaceBugFinder، polyspaceCodeProver،
polyspaceConfigure، polyspaceroot، polyspacesetup،
pslinkoptions، pslinkrun، polyspacePackNGo.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

PolyspaceBugFinder و polyspacebugfinder و
polyspacecodeprover و PolyspaceCodeProver و
polyspaceconfigure و polyspaceRoot و polyspaceSetup و
psLinkOptions و psLinkRun و polyspacePackngo و
polyspacepackNGo و polyspacesetups؛ غیبتشان در تست
نگهبان پین شده است. نام‌های مستند ساخته‌نشده (شش نام
سادهٔ polyspaceBugFinderServer و
polyspaceCodeProverServer و polyspaceAutosar و
pslinkfun و polyspaceArtifact و
pslinkrunCrossRelease و API نقطه‌دار
polyspace.Project و polyspace.Options و
polyspace.BugFinderResults و
polyspace.CodeProverResults و
polyspace.CodingRulesOptions و
polyspace.GenericTargetOptions و
polyspace.ModelLinkOptions) در مانده می‌مانند و
نقطه‌دارها در D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار تحلیلی است؛ status عددی
  polyspaceBugFinder و polyspaceCodeProver و مسیر
  پوشهٔ polyspaceroot و پوشه‌های نتایج pslinkrun و
  مسیر بایگانی polyspacePackNGo برنمی‌گردد.
- D2: هیچ تحلیل ایستای واقعی (نقص و خطای زمان اجرا
  و قواعد کدگذاری) رانده نمی‌شود و رابط کاربری
  گشوده نمی‌شود؛ Status و Analyzed همیشه صفرند.
- D3: polyspaceConfigure هیچ فرمان ساختی را ردیابی
  نمی‌کند و پروژه و فایل گزینه و پایگاه دادهٔ
  کامپایل ساخته یا خوانده نمی‌شود؛ Created صفر است.
- D4: polyspaceroot هیچ نصب واقعی‌ای نمی‌یابد و
  مسیر پوشه خالی است؛ Found همیشه صفر است.
- D5: polyspacesetup هیچ پیوند نصبی برقرار یا قطع
  نمی‌کند و پوشه‌ها فهرست نمی‌شوند؛ Integrated
  همیشه صفر است.
- D6: شیء گزینهٔ pslinkoptions قابل تنظیم نیست؛
  VerificationMode و ResultDir و
  VerificationSettings فقط پیش‌فرض‌های مستند به
  صورت کد و طول‌اند.
- D7: pslinkrun هیچ کد تولیدشده‌ای را تحلیل نمی‌کند
  و polyspacePackNGo هیچ بایگانی‌ای نمی‌بندد؛
  Analyzed و Packaged همیشه صفرند و مدل و
  S-Function واقعی خوانده نمی‌شود.
- D8 (مرز واقعی موتور): API نقطه‌دار
  polyspace.Project و polyspace.Options و
  polyspace.BugFinderResults و
  polyspace.CodeProverResults و
  polyspace.CodingRulesOptions و
  polyspace.GenericTargetOptions و
  polyspace.ModelLinkOptions نیست؛ هیچ‌یک
  شبیه‌سازی نشدند و صادقانه غایب‌اند.
