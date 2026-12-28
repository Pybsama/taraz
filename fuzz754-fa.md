# گام ۷۵۴ — هستهٔ Simulink Control Design (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها سنجیده شدند: MATLAB Compiler و Simulink
Compiler و Embedded Coder و GPU Coder API نقطه‌دار
دارند (compiler.* و coder.* و gpucoder.*) و MATLAB
Report Generator و Simulink Report Generator و System
Composer و AUTOSAR Blockset و Simulink Design
Optimization و Model-Based Calibration Toolbox نیز
نقطه‌دارند (mlreportgen.* و rptgen.* و systemcomposer.*
و autosar.* و sdo.* و mbcmodel.*) و نام سادهٔ مستند
غایبشان کمتر از بیست است و Simscape Fluids و Simscape
Driveline و Simscape Battery بلوک‌محور/نقطه‌دارند و
نام سادهٔ مستند غایبشان کمتر از بیست است؛ هر هشت گروه
رد شدند و Simulink Control Design برگزیده شد که در
هیچ فاز پیشین فازینگ نشده بود. غیبت هر ۲۹ نام زیر پیش
از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل
هنگام بررسی ۶۰۲۸ بود و با لاین‌های موازی در حرکت است؛
افزودهٔ این فایل دقیقاً ۲۹ است). قرارداد هر نام از
صفحه‌های رسمی MathWorks خوانده شد: opspec=operspec(mdl)
و op=findop(mdl,opspec) و opsim=findop(mdl,10) عکس
لحظه‌ای شبیه‌سازی و io(1)=linio('mdl/Controller',1,
'input') و io2 با 'openoutput' و sys=linearize(mdl,op,
io) و sysest=frestimate(mdl,io,input) و st=slTuner(mdl,
{'C1','C2'}) و addPoint و addOpening و removeOpening
روی slLinearizer و getstatestruct و getinputstruct با
time صفر و fastRestartForLinearAnalysis(model,'on').
موتور واقعی Simulink نیست: گیاه غیرخطی دوبعدی
شبیه‌سازی‌شدهٔ struct با هستهٔ تحلیلی است
(dx1=-a*x1-d*x1^3+b*u و dx2=-e*x2+f*x1 و y=g*x2+h*u؛
تریم نیوتنی ورودی‌معلوم و مکعب دقیق خروجی‌معلوم با
ریشهٔ نزدیک به حدس مشخصه، عکس لحظه‌ای RK4، ژاکوبین
تحلیلی و قطب و بهرهٔ DC، پاسخ بسامدی دقیق، قلهٔ
حساسیت حلقه بر شبکهٔ لگاریتمی، درون‌یابی خطی شبکه‌ای)
و هیچ مدل سیمولینکی در کار نیست؛ این مرز در D1 تا D8
ثبت است و هیچ عددی ساخته نشد. سیم‌کشی با glob خودکار
ext_*.py در mr.py است؛ mr.py دست نخورد و وابستگی
تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۵۴ و ۱۷۵۴ و ۲۷۵۴) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس پارامترهای گیاه
و ورودی و حالت آغازین و بهرهٔ حلقه و کران هدف و شبکهٔ
درون‌یابی تصادفی ساخته شد و تریم ورودی‌معلوم و
خروجی‌معلوم و ژاکوبین و قطب و بهرهٔ DC و اندازه و فاز
پاسخ بسامدی در پنج فرکانس و عکس لحظه‌ای و قلهٔ حساسیت
و شمار نقاط و گشودگی و بلوک و درون‌یابی سنجیده شد؛
مرجع تریم SciPy fsolve و عکس لحظه‌ای SciPy solve_ivp
و بقیه فرم بستهٔ مستقل و numpy.interp است (علامت h
هم‌جهت گرفته شد تا مکعب تریم خروجی‌معلوم یکنوا و
ماندگار یکتا باشد). نتیجه:
cases=270 elements=9720 mismatches=0
(پیش از ساخت هر ۲۹ نام غایب بود، پس ناهمخوانی ۹٬۷۲۰
به ۰ رسید). جریان مستند تریم و linio و خطی‌سازی و
پاسخ بسامدی و ده خطای اعتبارسنجی نیز اجرا شد. تست
نگهبان ۱۳ تست دارد: ۵ سبز و ۸ expectedFailure برای
D1 تا D8. نگهبان گام ۷۵۰ نیز پس از این فایل سبز ماند
(۱۳ تست، ناهمخوانی ۰ از ۱۳٬۲۳۰).

## نام‌های افزوده (۲۹)

operspec، operpoint، findop، findopOptions،
initopspec، addoutputspec، getStateIndex،
getInputIndex، getOutputIndex، getinputstruct،
getstatestruct، linio، getlinio، linearize،
linearizeOptions، slLinearizer، addPoint، addOpening،
removeOpening، frestimate، frestimateOptions،
fastRestartForLinearAnalysis، slTuner، addBlock،
removeBlock، writeBlockValue، evalGoal، viewGoal،
ssInterpolant.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

OperSpec و findOp و linearise و sllinearizer و
frEstimate و addpoint و getLinIO و operspecs و
findopoptions و linIO و sltuner و evalgoal؛ غیبتشان
در تست نگهبان پین شده است. نام‌های مستند ساخته‌نشده
(getOpenings و setBlockParam و
getBlockParam و getTunedValue و setTunedValue و
TuningGoal.* و frest.* و مانند آن‌ها) در مانده
می‌مانند و در D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: اشیاء struct‌اند نه شیء سیمولینک؛ operspec مدل
  واقعی بارگذاری نمی‌کند و class آن OperatingSpec
  نیست و گیاه ثابت دوبعدی مکعبی است.
- D2: linearize شیء ss برنمی‌گرداند؛ ساختار LinearModel
  با A و B و C و D و قطب و بهرهٔ DC است و بلوک و
  زیرسامانهٔ دلخواه و جایگزینی بلوک و کاهش حالت نیست.
- D3: مشخصهٔ نقطهٔ کار تخت است (KnownU و U و KnownY و
  Y) نه تودرتوی مستند Inputs(1).Known و .u و
  States(1).x و بازه و dxMin/dxMax نیست.
- D4: frestimate ورودی frest.Sinestream/Chirp/PRBS
  نقطه‌دار نمی‌گیرد و frd برنمی‌گرداند؛ بردار فرکانس
  می‌گیرد و پاسخ دقیق ساختار FrequencyResponse است و
  شبیه‌سازی و simout نیست.
- D5: addPoint و addOpening و removeOpening و addBlock
  و removeBlock هندل را درجا عوض نمی‌کنند؛ رابط تازه
  برمی‌گردانند و فراخوانی بی‌تخصیص اثری ندارد.
- D6: evalGoal و viewGoal شیء TuningGoal.* نقطه‌دار
  نمی‌گیرند و viewGoal نمودار نمی‌کشد؛ کران اسکالر
  حساسیت می‌گیرند و مقدار نرمال‌شده برمی‌گردانند و
  systune روی st و هدف‌های زمانی/بسامدی دیگر نیست.
- D7: ssInterpolant شیء مدل LPV از آرایهٔ مدل نمی‌سازد؛
  درون‌یابی خطی اسکالر شبکه‌ای را مستقیم ارزیابی
  می‌کند و offset و برنامه‌ریزی بهره نیست.
- D8 (مرز واقعی موتور): fastRestartForLinearAnalysis
  مدل را کامپایل نمی‌کند و writeBlockValue در مدل
  واقعی نمی‌نویسد و getOpenings و
  setBlockParam و getBlockParam و getTunedValue و
  setTunedValue و TuningGoal.* و frest.* و Model
  Linearizer و Steady State Manager نیست؛ هیچ‌یک
  شبیه‌سازی نشدند و صادقانه غایب‌اند.
