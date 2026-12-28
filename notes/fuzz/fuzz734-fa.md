# گام ۷۳۴ — هستهٔ Simulink Coverage (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها با grep در PHASES-fa.md و BACKLOG-fa.md سنجیده
شدند: Database Toolbox (گام ۶۵۰) و Financial Toolbox
(۵۸۶) و Econometrics Toolbox (۵۲۲) و Risk Management
Toolbox (۵۹۴) پیش‌تر فاز شده بودند و تکرار نشدند.
Simulink Requirements و Simulink Test و MATLAB Report
Generator و Simulink Report Generator APIشان تقریباً
سراسر نقطه‌دار است (slreq.* و sltest.* و mlreportgen.* و
slreportgen.* که به BUILTINS نمی‌رسند) و MATLAB Compiler
و Spreadsheet Link و Trading Toolbox و Datafeed Toolbox
نام سادهٔ مستند غایبِ دست‌کم بیست‌تایی نمی‌دهند؛ هر هشت
صادقانه رد شدند و Simulink Coverage برگزیده شد. غیبت هر
۲۸ نام زیر پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی
شد (جمع کل هنگام بررسی ۵۸۵۴ بود و با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۲۸ است). قرارداد هر
نام از صفحه‌های رسمی MathWorks Simulink Coverage خوانده
شد: cvtest با settings.decision و condition و mcdc و
modelRefSettings.enable و excludeTopModel، cvsim با نام
مدل یا cvtest و paramStruct و خروجی دوم، cvdata با
modelinfo و checksum و type از نوع TEST_DATA و
DERIVED_DATA و عملگرهای اجتماع و تفاضل و اشتراک، توابع
info با خروجی [satisfied total] و ignoreDescendants و
مثال مستند decisioninfo بلوک Saturation با [3 4] و ۷۵
درصد، complexityinfo با [total local] و مثال‌های Gain با
[1 0] و Switch با [1 1]، sigrangeinfo با [min max] و
برگِ غیربرگی خالی، tableinfo با شمارش بازه‌ها و برابری
نقطهٔ شکست، cvhtml با گزینهٔ '-sRT=0'، cvsave و cvload و
cvresults و cvexit و cvmodelview و slcovmex و allNames
گروه و روش‌های فیلتر rules و removeRule و setFilterName
و filterName و setFilterDescription و
filterDescription. مدل واقعی Simulink نیست: مدل
شبیه‌سازی‌شدهٔ درون‌حافظه‌ای با بلوک‌های Saturation و
Gain/Logic و Gain/Gain Table و Switch و Relational و
Overflow و تحریک تحلیلی قطعی روی شبکهٔ ۰٫۱ ثانیه تا
StopTime است؛ این مرز در D1 تا D8 ثبت است و هیچ عددی
ساخته نشد. نام‌های نقطه‌دار cv.cvdatagroup و
slcoverage.Filter به BUILTINS نمی‌رسند و ساخته نشدند و
نام موجودی override نشد. سیم‌کشی با glob خودکار
ext_*.py در mr.py است؛ mr.py دست نخورد و وابستگی
تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۳۴ و ۱۷۳۴ و ۲۷۳۴) در برابر مرجع
مستقل پایتون خالص در تست اجرا شد: در هر کیس StopTime
تصادفی از مجموعهٔ {۰٫۵، ۱، ۲٫۳، ۵، ۱۰} و ترکیب تصادفی
settings.decision و condition و mcdc و نام مدل تصادفی، و
executioninfo و decisioninfo ریشه و Saturation و Gain و
conditioninfo و mcdcinfo و relationalboundaryinfo و
overflowsaturationinfo و tableinfo با شمارش بازه‌ها و
sigrangeinfo سه بلوک و complexityinfo و getCoverageInfo
و sigsizeinfo و اجرای دوم و تجمیع cvresults و
cvsave و cvload و allNames و cvhtml با مرجع سنجیده شد.
نتیجه:
cases=270 elements=10403 mismatches=0
(پیش از ساخت هر ۲۸ نام غایب بود، پس ناهمخوانی ۱۰٬۴۰۳ به
۰ رسید). مثال‌های مستند cvtest و cvsim و complexityinfo
و sigrangeinfo غیربرگی و cvhtml با '-sRT=0' و
cvsave و cvload و cvresults با 'clear' و ده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد: ۵ سبز و
۸ expectedFailure برای D1 تا D8. نگهبان گام ۷۳۰ نیز پس
از این فایل سبز ماند (۱۳ تست، ۸ expectedFailure،
ناهمخوانی ۰ از ۴۶٬۶۷۲).

## نام‌های افزوده (۲۸)

cvtest، cvsim، cvdata، cvload، cvsave، cvresults،
cvhtml، cvmodelview، cvexit، slcovmex، allNames،
executioninfo، conditioninfo، decisioninfo، mcdcinfo،
getCoverageInfo، complexityinfo، overflowsaturationinfo،
relationalboundaryinfo، sigrangeinfo، sigsizeinfo،
tableinfo، rules، removeRule، setFilterName، filterName،
setFilterDescription، filterDescription.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

cvTest2 و cvSim و cvData و cvLoad و cvSave و cvHTML و
cvModelView و cvExit و decisionInfo و conditionInfo و
mcdcInfo و tableInfo؛ غیبتشان در تست نگهبان پین شده است.
cvTest نام واقعی جعبه‌ابزار دیگری است و از پیش در
BUILTINS بود، پس پین غلط‌حروف با cvTest2 جایگزین شد.
نام‌های مستند ساخته‌نشده (extract و addRule که نام موجود
جعبه‌ابزارهای دیگرند و مانند آن‌ها) در مانده می‌مانند و
در D1 و D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: extract و addRule نام‌های موجود جعبه‌ابزارهای
  دیگرند و ماژول fuzz حق override ندارد؛ پس استخراج
  زیرسیستم و افزودن قاعدهٔ فیلتر با آن نام‌ها کار
  نمی‌کند و قاعده فقط از کانال شرح فیلتر با قالب
  selector|rationale ثبت می‌شود.
- D2: cvtest و cvdata و گروه struct‌اند نه کلاس‌های
  cvtest و cvdata و cv.cvdatagroup؛ class نام مستند را
  نمی‌دهد و نحو متدی و عملگرهای + و - و * روی cvdata
  (اجتماع و تفاضل و اشتراک مستند) کار نمی‌کنند و تجمیع
  فقط از راه cvresults تجمیعی و cvhtml چندتایی است.
- D3: هر نام مدلی به همان مدل شبیه‌سازی‌شدهٔ ثابت با شش
  بلوک برگ می‌رسد؛ مدل واقعی Simulink و بلوک‌های
  کاربر و Stateflow و مدل مرجع و harness نیست و
  modelRefSettings فقط ثبت می‌شود.
- D4: تحریک و پارامترهای بلوک ساخت تراز است (شبکهٔ ۰٫۱
  ثانیه، سیگنال تحلیلی، اشباع ±۱، جدول شکست‌های ‎-۲ تا
  ۲، مرز رابطه‌ای ۰٫۵ با تلرانس ۰٫۰۵، سرریز int8)؛ پس
  مثال مستند Saturation با [3 4] و ۷۵ درصد بازتولید
  نمی‌شود و در StopTime ده ثانیه [4 4] است.
- D5: خروجی دوم توابع info struct خلاصه است نه
  description مستند با decision و outcome و
  executionCount، و شکل sigsizeinfo و پیش‌فرض‌های
  settings جز decision و نام‌های settings جدول و دامنهٔ
  سیگنال از سند قطعی وریفای نشدند و ساخته نشدند.
- D6: structها عکس لحظه‌ای‌اند و cvsave و cvload و
  cvhtml فایل واقعی نمی‌نویسند (رجیستری درون‌حافظه‌ای و
  بازگشت متن گزارش) و cvsave و cvexit برخلاف سند خروجی
  برمی‌گردانند و cvdata با بستن یا ویرایش مدل باطل
  نمی‌شود.
- D7: اشیای نقطه‌دار cv.cvdatagroup و slcoverage.Filter
  و slcoverage.FilterRule نیستند؛ روش‌های فیلتر به جای
  شیء فیلتر نام فیلتر می‌گیرند و selector ساختاری
  Simulink نیست و فایل CVF خوانده و نوشته نمی‌شود.
- D8 (مرز واقعی موتور): شبیه‌سازی واقعی Simulink و
  پوشش کد و SIL و PIL و slcovmex واقعی (کامپایل MEX
  سازگار با پوشش) و برجسته‌سازی گرافیکی cvmodelview و
  Results Explorer و فیلتر اعمال‌شده بر گزارش نیست؛
  slcovmex فقط نام برمی‌گرداند و cvmodelview خلاصهٔ
  ساختاری می‌دهد.
