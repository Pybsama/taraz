# گام ۷۵۳ — سازگاری Simscape Electrical (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz750-fa.md در
ext_compat753.py رسیدگی شد: ۴ نام تازهٔ مستند رسمی
MathWorks (power_fftscope و spsConversionFindBlocks و
spsConversionAssistant و ee_updateSolver؛ غیبت هر ۴
پیش از ساخت در برابر mr.BUILTINS با جمع کل ۶۰۲۸
راستی‌آزمایی شد و جمع با لاین‌های موازی در حرکت است)
و ۳۸ override (۲۶ نام گام ۷۵۰، و ۱۲ نام عمومی class
و isa و isobject و properties و methods و get و set
و isvalid و eq و ne و delete و copyobj با واگذاری به
رفتار پیشین برای ورودی غیرمدار)؛ ثبت با glob خودکار
ext_compat* پس از ext_fuzz750 و ext_compat749،
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
power_analyze('sys','structure'/'sort'/'ss'/
'getSwitchStatus'/'setSwitchStatus') و خروجی
۱۳گانهٔ آن، power_lineparam با units متریک و
انگلیسی و frequency پیش‌فرض ۶۰ و groundResistivity
و آرگومان بلوک، ee_plotHarmonics با nHarmonic
پیش‌فرض ۳۰ و تشخیص بسامد اصلی از عبور آستانه در
ee_getHarmonics، ee_generateIdealPMSMfluxData با
شبکهٔ dq سه‌بعدی و abc چهاربعدی و خروجی‌های
[F,T,dFdA,dFdB,dFdC,dFdX]،
ee_importDeviceParameters(file,format,blockPath)،
ee_comtradeDataset با Configuration و Data و
Information، power_fftscope با ScopeData و
میدان‌های FFTDATA، spsConversionAssistant و
spsConversionFindBlocks و ee_updateSolver.
نام‌های subcircuit2ssc و
generateSemiconductorSwitchROM و
generateSemiconductorSubcircuitROM و
generateDCDCConverterROM و generateMotorDriveROM و
ee_lib و powergui ساخته نشدند و صادقانه غایب و در
نگهبان پین‌اند و نام‌های غلط‌حروف گام ۷۵۰ همچنان
غایب و پین‌اند.

D1 نیمه‌بسته: class مدار 'Simulink.BlockDiagram'
می‌دهد و Blocks شامل Powergui است و نحو متدی و get
و set و properties و methods و isa و isobject و eq
و ne و isvalid و copyobj مستقل و delete برقرار است
و روی آردوینو و مقدار ساده به رفتار پیشین واگذار
می‌شود؛ مدل واقعی سیمولینک و بلوک واقعی Powergui
نیست و دسترسی ویژگی پس از delete خطا نمی‌دهد و
ویرایش تودرتوی Powergui در copyobj به Solver
بازگشت نمی‌خورد و هر دو سنجاق دارند. D2 نیمه‌بسته:
نام مدل ثبت‌شده در power_new در power_analyze و
power_statespace و power_steadystate و power_init
و power_initstates و power_loadflow و power_report
و power_customize و ee_getBillOfMaterials پذیرفته
می‌شود و حالت‌های sort و ss و getSwitchStatus و
setSwitchStatus و خروجی ۱۳گانهٔ power_analyze هست
و نام مدل ناشناخته خطای صادقانه می‌دهد؛ حل‌گر
واقعی Simscape و کلید و دیود و ماشین و پخش بار
نامتعادل نیست و حالت net فایل نت‌لیست نمی‌نویسد و
سنجاق دارد. D3 نیمه‌بسته: ee_getHarmonics بسامد
اصلی را از عبور آستانهٔ صعودی برآورد می‌کند و گرهٔ
لاگ شبیه‌سازی struct با Time و Values می‌پذیرد و
ee_plotHarmonics در جملهٔ بی‌خروجی تهی برمی‌گرداند
و با انتساب درصد هارمونیک می‌دهد؛ نمودار میله‌ای
واقعی کشیده نمی‌شود و سنجاق ماند. D4 نیمه‌بسته:
units انگلیسی خط (اینچ و فوت و اهم بر مایل) به
متریک بدل می‌شود و groundResistivity صفر مقاومت
برگشت زمین را صفر می‌کند و آرگومان دوم بلوک RLC خط
و کابل را روی مدار می‌نشاند و کابل امپدانس مشخصه و
سرعت انتشار می‌دهد؛ فایل MAT خوانده نمی‌شود و
برازش وابسته‌به‌بسامد و اثر پوستی نیست و سنجاق
ماند. D5 نیمه‌بسته: power_hysteresis از منحنی
عددی بیشینهٔ شیب و اتلاف انرژی چرخه و جریان اشباع
می‌افزاید؛ ابزار طراحی GUI نیست و فراخوانی
بی‌آرگومان خطای صادقانه می‌دهد و سنجاق ماند. D6
نیمه‌بسته: ee_comtradeDataset ساختارهای تودرتوی
Configuration و Data و Information می‌دهد و
ee_importDeviceParameters متن XML درون‌خطی را
تجزیه می‌کند؛ فایل COMTRADE و XML از دیسک خوانده
نمی‌شود و سنجاق ماند. D7 نیمه‌بسته: شبکهٔ جریان و
زاویهٔ dq دادهٔ سه‌بعدی و abc دادهٔ چهاربعدی شار
فاز A و گشتاور بر جفت‌قطب و مشتق‌های جزئی dFdA تا
dFdX می‌سازد و حالت اسکالر گام ۷۵۰ دست‌نخورده ماند
و مشتق زاویه با تفاضل متناهی مستقل سنجیده شد؛
دادهٔ FEM واقعی و شمار جفت‌قطب در ورودی نیست.
D8 نیمه‌بسته: ee_getEfficiency و خلاصه و سری تلفات
و dv/dt گرهٔ لاگ شبیه‌سازی struct می‌پذیرند و
spsConversionFindBlocks بلوک‌های SPS مدار و
spsConversionAssistant گزارش تبدیل و ee_updateSolver
تنظیم حل‌گر Partitioning روی مدار شبیه‌سازی هست و
power_fftscope تحلیل FFT با mag و phase و freq و
THD می‌دهد؛ لاگ و مدل واقعی و گزارش HTML و SPICE
و ROM نیست و سنجاق دارد. حدس‌های برچسب‌خورده در
docstring فایل‌اند: نام بلوک‌های Blocks و حل‌گر
پیش‌فرض Continuous و روش‌های methods مدار، شکل
struct حالت sort و ss و getSwitchStatus، گرهٔ لاگ
Time/Values و میدان‌های LoadPower و LossPower و
PowerDissipated، تبدیل مقاومت بر مایل در units
انگلیسی، نشاندن RLC خط و کابل روی مدار با آرگومان
بلوک، فاز سینوسی power_fftscope و بسامد و
maxFrequency پیش‌فرض آن، سلولی بودن خروجی
spsConversionFindBlocks و شکل گزارش تبدیل، بازگشت
مدار از ee_updateSolver، زاویهٔ الکتریکی برابر
زاویهٔ روتور در PMSM، و بازگشت درصد هارمونیک با
انتساب در ee_plotHarmonics. هیچ معنای ساختگی
تمام‌بسته اعلام نشد.

۴ پین test_fuzz750 برداشته شد (D1 و D2 و D7 و D8) و
۴ پین ماند (D3 و D4 و D5 و D6)؛ آن نگهبان اکنون ۱۳
تست دارد. فازینگ خود گام: ۱۸۰ کیس و ۳٬۴۲۰ عنصر،
ناهمخوانی ۰، سه بذر ۷۵۳/۱۷۵۳/۲۷۵۳، در برابر مرجع
مستقل فرم بستهٔ فازور RLC و هارمونیک و THD و FFT و
شار و گشتاور و مشتق PMSM و بازده و پارامتر دستگاه؛
بازاجرای سبد ۷۵۰: ۲۷۰ کیس و ۱۳٬۲۳۰ عنصر،
ناهمخوانی ۰. نگهبان test_compat753: ۲۱ تست (۸
سنجاق مانده: مدل واقعی سیمولینک، نمودار هارمونیک،
فایل MAT خط، رابط پسماند، فایل XML دستگاه، دسترسی
پس از delete، ویرایش تودرتوی copyobj، تولید ROM
نیمه‌هادی) و test_fuzz750: ۱۳ تست (۴ سنجاق).
نگهبان‌های test_compat749 و test_fuzz746 نیز سبز
ماندند (مجموع چهار نگهبان ۶۷ تست، ۲۴ سنجاق؛
فازینگ ۱۸۰ کیس و ۹٬۳۶۰ عنصر و ۲۷۰ کیس و ۶٬۴۸۰
عنصر، ناهمخوانی ۰) و test_compat745 و
test_fuzz742 نیز سبز ماندند (۲۷ تست، ۱۰ سنجاق؛
فازینگ ۱۸۰ کیس و ۳٬۷۸۰ عنصر و ۲۷۰ کیس و ۵٬۱۳۰
عنصر، ناهمخوانی ۰) تا تداخل hookها و overrideهای
عمومی سنجیده شود.
