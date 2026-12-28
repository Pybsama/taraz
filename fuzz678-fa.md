# گام ۶۷۸ — هستهٔ HDL Coder: پارامتر و بررسی و تولید RTL (لاین ۲)

## شاهد

نامزدها پیش از انتخاب سنجیده شدند: Sensor Fusion and
Tracking و Navigation و Robotics System و UAV و Antenna و
RF و Medical Imaging در گام‌های ۴۶۲ و ۵۳۸ و ۵۴۲ و ۵۵۴ و
۵۱۴ و ۵۱۸ و ۵۷۰ پوشیده‌اند؛ Simscape و AUTOSAR Blockset و
SoC Blockset و DDS Blockset و IEC Certification Kit تقریباً
همه نقطه‌دارند (simscape.Value و autosar.api و مانند آن) و
فراخوانی نقطه‌دار در این موتور به BUILTINS نمی‌رسد و صورت
ساختگی قرارداد جعلی بود و رد شد؛ HDL Coder در گام ۶۷۴ با
پانزده نام سادهٔ مستند کنار گذاشته شد و اکنون نوزده نام
سادهٔ مستند غایب داشت و برداشته شد. در آغاز لاین شمار
builtinها ۵۳۲۱ بود و غیبت هر ۱۹ نام زیر پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد؛ افزودهٔ این فایل دقیقاً
۱۹ است (لاین‌های موازی جمع کل را جابه‌جا می‌کنند).
قراردادها از صفحهٔ رسمی Programmatic Workflow و صفحهٔ هر
نام در MathWorks خوانده شد
(https://www.mathworks.com/help/hdlcoder/programmatic-workflow.html):
makehdl(dut[,Name,Value]) کد RTL و makehdltb تست‌بنچ
می‌سازد و TargetLanguage از VHDL و Verilog و
TargetDirectory پیش‌فرض hdlsrc و HDLSubsystem زیرسیستم
DUT است
(https://www.mathworks.com/help/releases/R2023a/hdlcoder/ref/makehdl.html)؛
checkhdl گزارش system_report.html در پوشهٔ هدف می‌سازد و
با خروجی ساختار 1xN با فیلدهای path و type و message و
level برمی‌گرداند و سه سطح Error و Warning و Message دارد
(https://ch.mathworks.com/help/hdlcoder/ref/checkhdl.html)؛
hdlsetup(model) پارامترها را می‌نشاند: Solver برابر
FixedStepDiscrete و FixedStep برابر auto و
AlgebraicLoopMsg برابر error و DefaultParameterBehavior
برابر Inlined
(https://au.mathworks.com/help/hdlcoder/ref/hdlsetup.html)؛
hdlset_param(path,Name,Value) پارامتر مدل یا بلاک و
hdlget_param(path,Name) مقدار آن و hdlget_param(path,'all')
سلول همهٔ پارامترهاست و hdlsaveparams پارامترهای
غیرپیش‌فرض را به صورت فراخوانی hdlset_param در فایل
می‌نویسد و hdlrestoreparams همان را برمی‌گرداند و
hdldispmdlparams و hdldispblkparams غیرپیش‌فرض‌ها و با
'all' همه را نشان می‌دهند؛ hdlsetuptoolpath('ToolName',T,
'ToolPath',P) مسیر ابزار سنتز را برمی‌گرداند
(https://in.mathworks.com/help/hdlcoder/ref/hdlsetuptoolpath.html)
و hdlsetuphlstoolpath همین را برای HLS می‌کند؛
importhdl(FileNames) از Verilog و VHDL مدل سیمولینک
می‌سازد و مدل هم‌نام ماژول بالاست
(https://in.mathworks.com/help/hdlcoder/ref/importhdl.html)؛
genhdltdb(Name=Value) پایگاه زمان‌بندی دستگاه هدف را به
MAT در TimingDatabaseDirectory صادر می‌کند
(https://in.mathworks.com/help/hdlcoder/ref/genhdltdb.html).
مدل‌ها همان رجیستری new_system/add_block گام‌های ۶۶۵ و
۶۷۳‌اند و روی آن‌ها سوار شدیم. وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۶۷۸ و ۱۶۷۸ و ۲۶۷۸) در برابر مرجع
مستقل پایتون خالص اجرا شد: مدل تصادفی ۱ تا ۸ بلاک از ۱۴
نوع، پارامترهای تصادفی مدل و بلاک، خطوط hdlsaveparams در
برابر مرجع، سطح‌های checkhdl در برابر مرجع، و makehdl
فقط وقتی بلاک Error نیست فایل می‌سازد و نام هر بلاک در
فایل هست. نتیجه: cases=360 elements=5092 mismatches=0.
هر ۱۹ مثال راهنما و مثال‌های مستند (makehdl وریلاگ،
checkhdl با Integrator، SharingFactor و Architecture،
رفت‌وبرگشت save/restore روی فایل واقعی، hdlsetup،
importhdl مقایسه‌گر) نیز اجرا شد. تست نگهبان ۱۲ تست دارد:
۵ سبز و ۷ expectedFailure برای D1 تا D7.

## نام‌های افزوده (۱۹)

makehdl، makehdltb، checkhdl، importhdl، hdlsetup،
hdlsetuptoolpath، hdlsetuphlstoolpath، hdlset_param،
hdlget_param، hdlsaveparams، hdlrestoreparams،
hdldispmdlparams، hdldispblkparams، hdlcleanup،
genhdltdb، hdladvisor، hdlcodeadvisor، hdllib، hdlcoder.

## نام‌های ردشده (۱۲، بی‌سند و پین‌شده در تست)

makeHDL، makeHdlTb، checkHDL، importHDL، hdlSetup،
hdlsetupToolPath، hdlSet_param، hdlgetParam،
hdlSaveParams، hdlAdvisor، hdlLib، genHdlTdb — صورت‌های
غلط از نظر بزرگی/کوچکی حروف‌اند و در MATLAB مستند نیستند؛
غیبتشان در تست نگهبان پین شده است. نام‌های نقطه‌دار
(coder.config و coder.hdl.* و hdlcoder.TimingGenerator)
نیز رد شدند چون به BUILTINS نمی‌رسند (D8).

## انحراف‌ها D1 تا D8

- D1: RTL تولیدی اسکلت است: entity/module و سیگنال هر
  بلاک و انتساب Constant، بی‌درگاه و ساعت و ریست و
  استنتاج نوع و مدل تولیدی؛ سنتزپذیر کامل نیست.
- D2: makehdl و makehdltb و hdlsetup و hdladvisor و
  hdlcodeadvisor و hdlcoder ساختار برمی‌گردانند، حال آنکه
  در MATLAB خروجی ندارند یا پنجره باز می‌کنند؛ GUI نیست.
- D3: کاتالوگ پارامتر زیرمجموعه است (۱۸ مدل و ۸ بلاک) و
  پارامتر مستند بیرون آن (مثل TargetFrequency) خطا
  می‌دهد؛ پیش‌فرض‌های SharingFactor و OutputPipeline و
  مانند آن حدس برچسب‌خورده‌اند.
- D4: checkhdl همیشه هم ساختار برمی‌گرداند و هم گزارش
  می‌نویسد، حال آنکه با خروجی در MATLAB گزارش ساخته
  نمی‌شود؛ سطح‌ها از مجموعهٔ کوچک پشتیبانی این موتورند
  (Integrator و TransferFcn خطا، Scope و Sin هشدار).
- D5: hdlsaveparams بی‌نام فایل سلول خطوط برمی‌گرداند،
  حال آنکه در MATLAB نمایش می‌دهد؛ آرگومان force و
  جایگزینی کامل حالت در restore حدسی‌اند و restore فقط
  خطوط hdlset_param همین قالب را می‌خواند.
- D6: hdlsetuptoolpath و hdlsetuphlstoolpath مسیر را
  ثبت و برمی‌گردانند، بی‌تغییر PATH و محیط و بی‌راستی‌آزمایی
  وجود ابزار؛ فهرست نام ابزارها زیرمجموعه است.
- D7: genhdltdb فایل جای‌نگهدار می‌نویسد و سنتز و
  مشخصه‌یابی نمی‌کند؛ importhdl فقط نام module/entity و
  درگاه‌ها را می‌خواند و بلاک Inport/Outport می‌سازد و
  عملگر و شمارنده استنتاج نمی‌کند.
- D8 (مرز واقعی موتور): نام‌های نقطه‌دار (coder.config و
  coder.hdl.*) به BUILTINS نمی‌رسند؛ رجیستری مدل از
  closure گام‌های ۶۶۵ و ۶۷۳ خوانده می‌شود و hdlcleanup
  فقط حالت همین فایل را پاک می‌کند، نه مدل‌ها را.
