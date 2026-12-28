# گام ۷۳۷ — سازگاری Simulink Coverage (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz734-fa.md در
ext_compat737.py رسیدگی شد: ۲ نام تازهٔ مستند (getAll و
allSimulationModes، روش‌های مستند cv.cvdatagroup؛ غیبت
هر ۲ پیش از ساخت در برابر mr.BUILTINS با جمع کل ۵۸۸۵
راستی‌آزمایی شد) و ۴۴ override (۲۸ نام گام ۷۳۴ روی
رجیستری کناری با IDهای همان گام، و ۱۶ نام عمومی extract
و addRule و class و isa و isobject و properties و
methods و delete و isvalid و get و set و plus و minus و
mtimes و eq و ne با واگذاری به رفتار پیشین برای
غیرپوشش)؛ ثبت با glob خودکار ext_compat*، mr.py دست
نخورد. قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
extract استخراج زیرسیستم، عملگرهای + اجتماع و - تفاضل و
* اشتراک cvdata، description توابع info، cvsave با
پسوند .cvt و cvload با restoreTotal، cvhtml با
'-sRT=0'، روش‌های گروه allNames و get و getAll و
allSimulationModes، روش‌های slcoverage.Filter و اعمال
فیلتر با انتساب cvdata.filter. نام‌های cvfilter و
cvreport و justifyOutcome و getJustifiedOutcomes و
setJustifiedOutcomes و isFiltered و cvdisplay در
صفحه‌های رسمی یافت نشدند و ساخته نشدند و ردشان در
نگهبان پین است.

D1 نیمه‌بسته: extract(d,'model/Gain') دادهٔ زیرسیستم
می‌دهد و decisioninfo آن [2 2] است و addRule روی کانال
نام فیلتر قاعدهٔ Exclude می‌نشاند و با انتساب
d.filter بر شمارش ریشه اثر می‌گذارد ([12 12] به
[8 8])؛ سازندهٔ نقطه‌دار selector و Filter نیست و
قاعده selector متنی یا struct می‌گیرد و این مانده در
D7 سنجاق دارد. D2 نیمه‌بسته: class نام‌های مستند
cvtest و cvdata و cv.cvdatagroup را می‌دهد، نحو متدی
d.decisioninfo و عملگرهای + و - و * و plus و minus و
mtimes با type برابر DERIVED_DATA و delete و isvalid و
get و set و properties و methods و isa و isobject
برقرار است و ویژگی فقط‌خواندنی با hook انتساب خطا
می‌دهد؛ شیء واقعی کلاس نیست و دسترسی ویژگی پس از
delete خطا نمی‌دهد و سنجاق دارد. D3 نیمه‌بسته: هر نام
مدل همان مدل شبیه‌سازی‌شدهٔ ثابت شش‌بلوکی است؛ مدل
واقعی Simulink و بلوک کاربر و Stateflow و مدل مرجع و
harness نیست و سنجاق ماند. D4 نیمه‌بسته: تحریک تحلیلی
ساخت تراز است و مثال مستند Saturation با [3 4] و ۷۵
درصد در StopTime پیش‌فرض بازتولید نمی‌شود ([4 4] است)
و سنجاق ماند. D5 نیمه‌بسته: description مستند با
isFiltered و justifiedCoverage و isJustified و
filterRationale و decision(1).text برابر 'U >= LL' و
outcome.executionCount واقعی ساخته شد (جمع پیامدهای هر
تصمیم Saturation برابر ۱۰۱ نمونه است) و getCoverageInfo
خروجی دوم دارد؛ شکل sigsizeinfo و پیش‌فرض‌های settings
جز decision از سند قطعی وریفای نشد و ساخته نشد. D6
نیمه‌بسته: cvsave فایل واقعی .cvt می‌نویسد و cvload آن
را با restoreTotal می‌خواند و cvhtml فایل گزارش HTML
می‌نویسد و cvsave و cvexit و setFilterName و
setFilterDescription و removeRule خروجی ندارند؛ cvdata
با بستن مدل یا cvexit باطل نمی‌شود و سنجاق دارد و
بازگشت cvhtml متن گزارش است نه reportInfo مستند. D7
نیمه‌بسته: get و getAll و allSimulationModes و
allNames گروه و نام گروه و فیلتر نام‌کانالی کار
می‌کند؛ اشیای نقطه‌دار cv.cvdatagroup و
slcoverage.Filter و selector ساختاری Simulink و فایل
CVF واقعی نیست و سنجاق ماند. D8 نیمه‌بسته: فیلتر
اعمال‌شده بر info و گزارش اثر می‌گذارد، توجیه پیامد
ناراضی Saturation در StopTime نیم‌ثانیه [3 4] را به
[4 4] می‌رساند و justifiedCoverage یک و
filterRationale متن قاعده است و cvmodelview خلاصهٔ
ساختاری شش بلوک می‌دهد؛ شبیه‌سازی واقعی Simulink و
پوشش کد و SIL و PIL و باینری MEX و برجسته‌سازی
گرافیکی و Results Explorer نیست و سنجاق دارد.
حدس‌های برچسب‌خورده در docstring فایل‌اند: متن تصمیم
دوم Saturation و متن پیامدها، شمارش تفاضل و اشتراک،
قالب JSON فایل .cvt، پسوند .html گزارش بی‌پسوند، فیلد
version و name گروه، و معنای کانال نام فیلتر.

۴ پین test_fuzz734 برداشته شد (D1 و D2 و D5 و D6) و ۴
پین ماند (D3 و D4 و D7 و D8)؛ آن نگهبان اکنون ۱۳ تست
دارد. فازینگ خود گام: ۱۸۰ کیس و ۱٬۸۶۵ عنصر،
ناهمخوانی ۰، سه بذر ۷۳۷/۱۷۳۷/۲۷۳۷؛ بازاجرای سبد ۷۳۴:
۲۷۰ کیس و ۱۰٬۴۰۳ عنصر، ناهمخوانی ۰. نگهبان
test_compat737: ۱۷ تست (۶ سنجاق مانده: مدل واقعی،
مثال مستند Saturation، سازندهٔ نقطه‌دار، باینری MEX،
ابطال با cvexit، دسترسی پس از delete) و test_fuzz734:
۱۳ تست (۴ سنجاق). نگهبان test_compat733 نیز سبز ماند
(۲۱ تست، ۹ سنجاق) تا تداخل hookها و overrideهای عمومی
سنجیده شود. هیچ معنای ساختگی تمام‌بسته اعلام نشد.
