# گام ۷۵۷ — سازگاری Simulink Control Design (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz754-fa.md در
ext_compat757.py رسیدگی شد: ۹ نام تازهٔ مستند رسمی
MathWorks (getOpenings و removePoint و
removeAllPoints و removeAllOpenings و getBlockParam
و setBlockParam و getTunedValue و setTunedValue و
systuneOptions؛ غیبت هر ۹ پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۶۰۶۱ راستی‌آزمایی شد و جمع با
لاین‌های موازی در حرکت است) و ۵۳ override (۲۹ نام
گام ۷۵۴، ۱۲ نام عمومی class و isa و isobject و
properties و methods و get و set و isvalid و eq و
ne و delete و copyobj، و getPoints و getBlockValue
و setBlockValue و systune و getSensitivity و
getCompSensitivity و getIOTransfer و getLoopTransfer
و showTunable و sample و get_param و set_param با
واگذاری به رفتار پیشین برای ورودی غیر-SCD)؛ ثبت با
glob خودکار ext_compat* پس از ext_fuzz754 و
ext_compat753، mr.py دست نخورد و وابستگی تازه‌ای
افزوده نشد. قراردادها از صفحه‌های رسمی MathWorks
خوانده شد: opspec.Inputs(1).Known/.u و
States(i).x/.Known/.SteadyState و
Outputs(1).Known/.y و Min/Max و dxMin/dxMax و
Period و PeriodicTolerance، [op,opreport]=findop و
[sys,op,info]=linearize و [sysest,simout]=frestimate
با ورودی frest.Sinestream و خروجی frd،
addPoint(s,blk,port) و getPoints و getOpenings و
removePoint و removeAllPoints و removeAllOpenings،
getIOTransfer و getLoopTransfer و getSensitivity و
getCompSensitivity روی slLinearizer،
setBlockParam(st,blk,mdl) و getBlockParam و
getTunedValue و setTunedValue و writeBlockValue،
systune(st,req,opt) با systuneOptions و
evalGoal/viewGoal روی TuningGoal.Sensitivity و
ssInterpolant سازندهٔ مدل LPV و sample آن. نام‌های
غلط‌حروف گام ۷۵۴ همچنان غایب و پین‌اند و ۱۲ نام
غلط‌حروف تازه نیز در نگهبان پین شد.

D1 نیمه‌بسته: class مشخصه OperatingSpec و نقطهٔ کار
OperatingPoint و رابط‌ها slLinearizer و slTuner
می‌دهد و نحو متدی و get و set و properties و
methods و isa و isobject و eq و ne و isvalid و
copyobj مستقل و delete برقرار است و روی آردوینو و
مدار گام ۷۵۳ و مقدار ساده به رفتار پیشین واگذار
می‌شود؛ مدل واقعی سیمولینک بارگذاری نمی‌شود و گیاه
ثابت دوبعدی مکعبی است و دسترسی ویژگی پس از delete
خطا نمی‌دهد و ویرایش تودرتو سپس نحو متدی کهنه
می‌خواند و هر سه سنجاق دارند. D2 نیمه‌بسته:
linearize شیء class ss با A و B و C و D و Ts و
Numerator و Denominator و Poles و DCGain می‌دهد و
خروجی دوم و سوم op و info هست و getIOTransfer و
getLoopTransfer و getSensitivity و
getCompSensitivity روی رابط ss تحلیلی با تحقق
حلقهٔ بستهٔ دقیق می‌دهند؛ بلوک و زیرسامانهٔ دلخواه
و جایگزینی بلوک و کاهش حالت نیست و کپی ss alias
است و سنجاق دارد. D3 نیمه‌بسته: مشخصهٔ تودرتوی
Inputs و States و Outputs با Known و u و x و y و
Min/Max و dxMin/dxMax و SteadyState هست و findop
آن را می‌خواند و کران ورودی و خروجی و حالت و
dx=0 را اجرا می‌کند و حالت معلوم ورودی تریم را
تعیین می‌کند و میدان‌های تخت گام ۷۵۴ همچنان کار
می‌کنند و به تودرتو همگام می‌شوند؛ خواندن تخت U
پس از نوشتن تودرتو کهنه می‌ماند و سنجاق دارد. D4
نیمه‌بسته: frestimate ورودی struct سین‌استریم با
Frequency و linio و گزینه می‌گیرد و frd با
ResponseData و Frequency و Ts و Magnitude و Phase
و simout دوم می‌دهد؛ frest.Sinestream نقطه‌دار و
شبیه‌سازی واقعی نیست و سنجاق دارد. D5 نیمه‌بسته:
addPoint و addOpening و removeOpening و removePoint
و removeAllPoints و removeAllOpenings و addBlock و
removeBlock و writeBlockValue و setBlockValue و
setTunedValue و setBlockParam هندل را درجا عوض
می‌کنند و فراخوانی بی‌تخصیص اثر دارد و getPoints و
getOpenings فهرست را می‌دهند. D6 نیمه‌بسته:
evalGoal و viewGoal هدف struct حساسیت با
MaxSensitivity و کران اسکالر گام ۷۵۴ می‌گیرند و
systune روی st بهرهٔ K را با جست‌وجوی قطعی
شبکه‌ای و پالایش موضعی و جریمهٔ ناپایداری حلقهٔ
بسته کمینه می‌کند و systuneOptions با Display و
RandomStart و UseParallel هست و st اصلی دست‌نخورده
می‌ماند؛ TuningGoal.* نقطه‌دار و نمودار viewGoal و
هدف‌های زمانی و بسامدی دیگر نیست و سنجاق دارد. D7
نیمه‌بسته: ssInterpolant(grid,{sys...}) شیء lpvss
می‌سازد و sample آن A و B و C و D و offsetهای
X0 و U0 و Y0 را با روش linear و pchip و spline و
nearest درون‌یابی می‌کند و فرم اسکالر گام ۷۵۴
دست‌نخورده ماند؛ آرایهٔ ss واقعی و برنامه‌ریزی
بهرهٔ سیمولینک نیست و سنجاق دارد. D8 نیمه‌بسته:
writeBlockValue بهرهٔ هر بلوک را در رجیستری مدل
شبیه‌سازی‌شده می‌نشاند و get_param و set_param روی
'model/block' با 'Gain' آن را می‌خوانند و می‌نویسند
و getOpenings و setBlockParam و getBlockParam و
getTunedValue و setTunedValue و showTunable هست و
fastRestartForLinearAnalysis پرچم را ثبت می‌کند؛
مدل واقعی و Model Linearizer و Steady State
Manager و frest.* و TuningGoal.* نیست و سنجاق
دارد. حدس‌های برچسب‌خورده در docstring فایل‌اند:
نام بلوک‌های States و Inputs و Outputs، فهرست
properties و methods هر کلاس، شکل opreport و info
خطی‌سازی و simout، بهرهٔ هر بلوک تنظیم
(حاصل‌ضربشان K است و بلوک نخست K و بقیه ۱)،
پارامتر پیش‌فرض بلوک realp، علامت getLoopTransfer،
SamplingGrid.p در lpvss، کران جست‌وجوی بهرهٔ
systune، و struct بودن هدف TuningGoal و ورودی
frest به‌جای سازندهٔ نقطه‌دار. هیچ معنای ساختگی
تمام‌بسته اعلام نشد.

۶ پین test_fuzz754 برداشته شد (D1 و D2 و D3 و D4 و
D5 و D8) و ۲ پین ماند (D6 نمودار viewGoal و D7
کلاس ssInterpolant)؛ آن نگهبان اکنون ۷ تست دارد.
فازینگ خود گام: ۱۸۰ کیس و ۵٬۲۲۰ عنصر، ناهمخوانی
۰، سه بذر ۷۵۷/۱۷۵۷/۲۷۵۷، در برابر مرجع مستقل
SciPy fsolve برای تریم تودرتو و حالت معلوم و فرم
بستهٔ ژاکوبین و Numerator/Denominator و پاسخ
بسامدی و تحقق حساسیت و قلهٔ حساسیت در بهرهٔ
systune و درون‌یابی lpvss؛ بازاجرای سبد ۷۵۴: ۲۷۰
کیس و ۹٬۷۲۰ عنصر، ناهمخوانی ۰. نگهبان
test_compat757: ۲۲ تست (۹ سنجاق مانده: مدل واقعی
سیمولینک، frest نقطه‌دار، TuningGoal نقطه‌دار،
نمودار viewGoal، کلاس ssInterpolant، خواندن تخت
کهنه، alias کپی ss، نحو متدی پس از ویرایش تودرتو،
دسترسی پس از delete) و test_fuzz754: ۷ تست (۲
سنجاق). نگهبان‌های test_compat753 و test_fuzz750 و
test_compat749 و test_fuzz746 و test_compat745 و
test_fuzz742 نیز سبز ماندند (مجموع ۹۴ تست، ۳۴
سنجاق؛ فازینگ ۱۸۰ کیس و ۳٬۴۲۰ عنصر و ۲۷۰ کیس و
۱۳٬۲۳۰ عنصر و ۱۸۰ کیس و ۹٬۳۶۰ عنصر و ۲۷۰ کیس و
۶٬۴۸۰ عنصر و ۱۸۰ کیس و ۳٬۷۸۰ عنصر و ۲۷۰ کیس و
۵٬۱۳۰ عنصر، ناهمخوانی ۰) تا تداخل hookها و
overrideهای عمومی سنجیده شود. اجرای
test_compat605 و test_compat673 و test_compat713
نیز ۶۹ تست با ۱۹ سنجاق و ۱ خطا داد؛ خطای
test_d5_blocks گام ۷۱۳ (opc.ua.QualityID) بدون
فایل این گام نیز بازتولید شد و پیشین و بی‌ربط است.
