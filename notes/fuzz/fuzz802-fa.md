# گام ۸۰۲ — هستهٔ Embedded Coder (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها سنجیده شدند: Stateflow در گام ۶۶۶ و
SimEvents در گام ۶۶۲ و HDL Coder در گام ۶۷۸ بسته
بودند؛ Simulink Test و Powertrain Blockset فقط در
ردشدن‌های پیشین آمده‌اند؛ Aerospace Blockset و
Vehicle Dynamics Blockset و Simscape Fluids و
Simscape Driveline بیشتر بلاک‌اند و نام سادهٔ مستند
کافی ندادند؛ Simulink Desktop Real-Time فقط هفت نام
سادهٔ غایب داد (sldrtkernel و rtwho و
sldrtconfigset و createTimer و loadExecutable و
loadDriver و sldrtlib؛ stop و wait از پیش حاضرند و
SLDRT.run و RT.* نقطه‌دارند) و به آستانهٔ هشت
نرسید. Embedded Coder در PHASES-fa.md و DOCS-fa.md
صفر بار آمده و هرگز ساخته نشده بود. بیست‌ودو نام
سادهٔ مستند و غایب از صفحه‌های رسمی MathWorks شمرده
شد و این گام هشت نام هسته را می‌سازد. چهارده نام
مستند دیگر غایب و در مانده‌اند و ساخته نشدند:
getFunction و setFunction و removeSignal و
setSignal و setState و getDataStore و setDataStore و
getInport و getOutport و getModelParameter و
getDataDefault و getFunctionDefault و
setFunctionDefault و getDeploymentType. غیبت هر
بیست‌ودو نام پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۴۰۳ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۸ است). قرارداد هر نام از صفحه‌های رسمی MathWorks
خوانده شد: slbuild(model[,buildSpec]) اجرای مستقل
یا هدف مرجع مدل را می‌سازد؛
packNGo(buildInfo[,Name,Value]) کد ساخته‌شده را در
ZIP برای جابه‌جایی بسته‌بندی می‌کند؛
codebuild(buildFolder[,Name,Value]) کد ساخته‌شده را
کامپایل و پیوند می‌دهد؛ rtwrebuild(model) کد
ساخته‌شدهٔ مدل را بازمی‌سازد؛
rtw_precompile_libs(model,build_spec) کتابخانه‌های
مدل را بی‌ساختن خود مدل می‌سازد؛
addSignal(cm,portHandle) سیگنال خروجی بلاک را به
نگاشت کد مدل می‌افزاید؛ getSignal(cm,portHandle
[,property]) پیکربندی کد و کالیبراسیون سیگنال و
getState(cm,blockPath[,property]) همان را برای حالت
بلاک برمی‌گرداند. هیچ نام نقطه‌داری
(coder.mapping.* و RTW.* و coder.make.*) شبیه‌سازی
نشد. موتور واقعی نیست: هیچ کدی ساخته و کامپایل و
بسته‌بندی و بازساخته نمی‌شود، هیچ کتابخانه‌ای ساخته
نمی‌شود و هیچ سیگنالی به نگاشت افزوده و هیچ
پیکربندی‌ای خوانده نمی‌شود و Built و Generated و
Packaged و Compiled و Linked و Rebuilt و
NumLibraries و NumFiles و NumProducts و Added و
NumSignals و Known و ValueLength همیشه صفرند و هیچ
موفقیتی جعل نشد؛ هستهٔ تحلیلی درحافظه است (تجزیهٔ
نام و مسیر و جفت نام-مقدار و دستهٔ درگاه، با
Simulated یک). این مرز در D1 تا D8 ثبت است.
سیم‌کشی با glob خودکار ext_*.py در mr.py است؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۸۰۲ و ۱۸۰۲ و ۲۸۰۲) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس نام مدل و
مشخصهٔ ساخت و پیشوند پوشهٔ ساخت و گونهٔ بسته‌بندی و
روش ساخت و شمار درگاه و ویژگی و مسیر بلاک تصادفی
ساخته شد و هر هشت تابع با طول و برگ و عمق مسیر و
چک‌سام سنجیده شد؛ مرجع فرم بستهٔ مستقل است. نتیجه:
cases=270 elements=20790 mismatches=0
(پیش از ساخت هر ۸ نام غایب بود، پس ناهمخوانی
۲۰٬۷۹۰ به ۰ رسید). جریان مستند و پانزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۸)

slbuild، packNGo، codebuild، rtwrebuild،
rtw_precompile_libs، addSignal، getSignal،
getState.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

Slbuild و slbuilds و packngo و packNGos و
codebuilds و rtwrebuilds و rtw_precompile_lib و
addSignals و getSignals و getStates و slbuil و
packN؛ غیبتشان در تست نگهبان پین شده است. نام‌های
مستند ساخته‌نشده (چهارده نام getFunction و
setFunction و removeSignal و setSignal و setState و
getDataStore و setDataStore و getInport و getOutport
و getModelParameter و getDataDefault و
getFunctionDefault و setFunctionDefault و
getDeploymentType) در مانده می‌مانند.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار تحلیلی است؛ مقدار واقعی
  پیکربندی در getSignal و getState برنمی‌گردد و
  Known و ValueLength صفرند.
- D2: slbuild هیچ کد واقعی‌ای نمی‌سازد و تولید
  نمی‌کند؛ Built و Generated صفرند.
- D3: packNGo هیچ ZIP واقعی‌ای از کد ساخته‌شده
  نمی‌نویسد؛ Packaged و NumFiles صفرند.
- D4: codebuild هیچ کد واقعی‌ای را کامپایل و پیوند
  نمی‌دهد؛ Compiled و Linked و NumProducts صفرند.
- D5: rtwrebuild هیچ کد ساخته‌شدهٔ واقعی‌ای را
  بازنمی‌سازد؛ Rebuilt و Built صفرند.
- D6: rtw_precompile_libs هیچ کتابخانهٔ واقعی‌ای
  نمی‌سازد؛ Built و NumLibraries صفرند.
- D7: addSignal هیچ سیگنالی به نگاشت کد واقعی
  نمی‌افزاید؛ Added و NumSignals صفرند.
- D8 (مرز واقعی موتور): چهارده نام مستند
  getFunction و setFunction و removeSignal و
  setSignal و setState و getDataStore و
  setDataStore و getInport و getOutport و
  getModelParameter و getDataDefault و
  getFunctionDefault و setFunctionDefault و
  getDeploymentType ساخته نشدند و getState هیچ
  پیکربندی واقعی‌ای نمی‌خواند؛ Known صفر است و
  هیچ‌یک شبیه‌سازی نشدند و صادقانه غایب‌اند.
