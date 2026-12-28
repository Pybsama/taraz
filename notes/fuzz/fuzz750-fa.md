# گام ۷۵۰ — هستهٔ Simscape Electrical (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها سنجیده شدند: MATLAB Coder و Simulink Test و
Requirements Toolbox و SoC Blockset API نقطه‌دار دارند
(coder.* و sltest.* و slreq.* و soc.*) و نام سادهٔ
مستند غایبشان کمتر از بیست است و Simulink Design
Verifier و Polyspace و Simscape Multibody و Mixed-Signal
Blockset و Signal Integrity Toolbox و Wireless HDL
Toolbox و Vehicle Dynamics Blockset و Simulink Real-Time
نام سادهٔ مستند غایبشان کمتر از بیست است؛ هر هشت رد
شدند و Simscape Electrical برگزیده شد که در هیچ فاز
پیشین فازینگ نشده بود. غیبت هر ۲۶ نام زیر پیش از ساخت
در برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام
بررسی ۵۹۸۴ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ
این فایل دقیقاً ۲۶ است). قرارداد هر نام از صفحه‌های
رسمی MathWorks خوانده شد: power_analyze('sys',
'structure') ساختار sps با circuit و states و A و
Hlin می‌دهد و yss=Hlin*uss و حالت‌ها با پیشوند Uc_ و
Il_ و ورودی‌ها با U_ و I_ و power_lineparam('new')
ساختار هندسهٔ پیش‌فرض و power_lineparam(LDATA)
ماتریس‌های R و L و C بر کیلومتر می‌افزاید و units
پیش‌فرض metric و بسامد نامی و مقاومت زمین ابزار ۶۰ و
۱۰۰ است و [harmonicOrder,harmonicMagnitude,
fundamentalFrequency]=ee_getHarmonics(node) و
thdPercent=ee_calculateThdPercent(harmonicOrder,
harmonicMagnitude) و [F,T,dFdA,...]=
ee_generateIdealPMSMfluxData(PM,Ld,Lq,L0,D,Q,X).
موتور واقعی Simscape/Simulink نیست: مدار سری RLC
شبیه‌سازی‌شدهٔ struct با هستهٔ تحلیلی است (فضای حالت
دقیق [iL;vC]، فازور ماندگار و تشدید و ضریب کیفیت،
پخش بار نیوتنی دوباسه، RLC خط سه‌فاز با روش تصویر و
مقاومت برگشت زمین کارسون، RLC کابل هم‌محور، گورتسل
هارمونیک و THD، تبدیل فاستر به کائر حرارتی با کسر
مسلسل، شار فازی PMSM ایده‌آل با پارک وارون و گشتاور
بر جفت‌قطب) و هیچ مدل سیمولینکی در کار نیست؛ این مرز
در D1 تا D8 ثبت است و هیچ عددی ساخته نشد. سیم‌کشی با
glob خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۵۰ و ۱۷۵۰ و ۲۷۵۰) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس R و L و C و Vs و
بسامد و ولتاژ اسلک و امپدانس خط و بار P/Q و هندسهٔ خط
و کابل و دامنه‌های هارمونیک ۱ و ۳ و ۵ و تلفات و
مرحله‌های فاستر و پارامترهای PMSM و سری ولتاژ تصادفی
ساخته شد و فضای حالت و تشدید و جریان و توان و حالت
آغازین و پخش بار و RLC خط و کابل و اندازهٔ هارمونیک و
THD و بازده و انرژی تلفات و مجموع Rc و شار و گشتاور و
dv/dt سنجیده شد؛ مرجع پخش بار SciPy fsolve و بقیه
فرم بستهٔ مستقل است و برابری امپدانس کائر و فاستر در
سه بسامد جدا وریفای شد. نتیجه:
cases=270 elements=13230 mismatches=0
(پیش از ساخت هر ۲۶ نام غایب بود، پس ناهمخوانی ۱۳٬۲۳۰
به ۰ رسید). ساختار مستند sps و رابطهٔ Hlin و جریان
مستند هارمونیک و THD و پسماند و ده خطای اعتبارسنجی
نیز اجرا شد. تست نگهبان ۱۳ تست دارد: ۵ سبز و ۸
expectedFailure برای D1 تا D8. نگهبان گام ۷۴۶ نیز پس
از این فایل سبز ماند (۱۳ تست، ناهمخوانی ۰ از ۶٬۴۸۰).

## نام‌های افزوده (۲۶)

power_new، power_analyze، power_statespace،
power_steadystate، power_init، power_initstates،
power_loadflow، power_report، power_customize،
power_lineparam، power_cableparam، power_hysteresis،
ee_getHarmonics، ee_calculateThdPercent،
ee_plotHarmonics، ee_getEfficiency،
ee_getPowerLossSummary، ee_getPowerLossTimeSeries،
ee_getCauerFromFoster، ee_generateIdealPMSMfluxData،
ee_calculateFluxPartialDerivatives،
ee_getNodeDvDtSummary، ee_getNodeDvDtTimeSeries،
ee_getBillOfMaterials، ee_comtradeDataset،
ee_importDeviceParameters.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

Power_New و powerAnalyze و ee_getharmonics و
ee_calculateTHDPercent و power_loadFlow و
ee_getefficiency و power_lineParam و power_cableParam
و ee_plotHarmonic و ee_getHarmonic و
power_steadystate2 و ee_getPowerLossSummaries؛
غیبتشان در تست نگهبان پین شده است. نام‌های مستند
ساخته‌نشده (spsConversionAssistant و subcircuit2ssc و
ee_updateSolver و ee_loadFlowApp و مانند آن‌ها) در
مانده می‌مانند و در D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: اشیاء struct‌اند نه مدل سیمولینک؛ power_new
  مدل و بلوک Powergui نمی‌سازد و class نام مدل را
  نمی‌دهد و سفارشی‌سازی فقط پرچم Customized است.
- D2: حل‌گر واقعی Simscape/Simulink نیست؛
  power_steadystate و power_analyze نام مدل ('sys')
  نمی‌پذیرند و فقط مدار سری RLC شبیه‌سازی‌شده با
  فازور تحلیلی حل می‌شود و کلید و دیود و ماشین و
  پخش بار نامتعادل نیست.
- D3: ee_getHarmonics گرهٔ لاگ سیم‌اسکیپ و تشخیص
  بسامد اصلی از عبور آستانه ندارد؛ سیگنال عددی با
  fs و f0 داده‌شده گورتسل می‌شود و ee_plotHarmonics
  نمودار نمی‌کشد و درصد هارمونیک برمی‌گرداند.
- D4: power_lineparam و power_cableparam فایل MAT
  نمی‌خوانند و روی بلوک بارگذاری نمی‌کنند و برازش
  وابسته‌به‌بسامد و اثر پوستی نیست؛ RLC از هندسه با
  روش تصویر و کارسون و کابل هم‌محور حساب می‌شود و
  هندسهٔ پیش‌فرض شبیه‌سازی است.
- D5: power_hysteresis ابزار طراحی GUI نیست؛ از
  منحنی عددی i-phi پسماند و وادارندگی و اشباع
  درون‌یابی می‌شود و ویرایش مشخصهٔ هستهٔ اشباع‌پذیر
  نیست.
- D6: ee_comtradeDataset و ee_importDeviceParameters
  فایل COMTRADE و XML نمی‌خوانند؛ اولی ماتریس
  [t,کانال‌ها] و دومی نام-مقدار می‌گیرد و خطا روی
  نام فایل صادقانه است.
- D7: ee_generateIdealPMSMfluxData شبکهٔ جریان و
  زاویه و دادهٔ سه‌بعدی/چهاربعدی FEM نمی‌سازد؛
  اسکالر dq با پارک وارون و گشتاور بر جفت‌قطب است
  و مشتق‌های جزئی diag(Ld,Lq) است.
- D8 (مرز واقعی موتور): ee_getPowerLossSummary و
  ee_getEfficiency و ee_getBillOfMaterials از لاگ
  شبیه‌سازی و مدل واقعی نمی‌خوانند و بردار عددی و
  مدار struct می‌گیرند و spsConversionAssistant و
  subcircuit2ssc و ee_updateSolver و ee_loadFlowApp
  و SPICE و ROM نیست؛ هیچ‌یک شبیه‌سازی نشدند و
  صادقانه غایب‌اند.
