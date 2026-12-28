# گام ۶۹۰ — هستهٔ Data Acquisition Toolbox (لاین ۲)

## شاهد

در PHASES-fa.md عبارت Data Acquisition صفر بار آمده است
(Instrument Control گام ۶۸۶ بود). در آغاز لاین شمار
builtinها ۵۴۲۵ بود و غیبت هر ۲۴ نام زیر پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد؛ افزودهٔ این فایل دقیقاً
۲۴ است و پس از ساخت شمار کل ۵۴۴۹ شد (لاین‌های موازی جمع
کل را جابه‌جا می‌کنند). قراردادها از صفحات رسمی MathWorks
خوانده شد: daq(vendor) شیء DataAcquisition می‌سازد و Rate
پیش‌فرض ۱۰۰۰ اسکن بر ثانیه است و read(d) یک اسکن و
read(d,n) n اسکن و read(d,seconds(1)) جدول زمانی با
ارتفاع شمار اسکن و پهنای شمار کانال می‌دهد
(https://www.mathworks.com/help/daq/daq.interfaces.dataacquisition.read.html
و https://in.mathworks.com/help/daq/acquire-data-using-ni-devices.html)؛
addinput و addoutput و addbidirectional کانال می‌افزایند و
readwrite هم‌زمان می‌نویسد و می‌خواند و preload دادهٔ
خروجی را صف می‌کند و daqlist دستگاه‌ها و daqvendorlist
فروشنده‌ها و daqreset بازنشانی و addtrigger و addclock
اتصال تریگر/کلاک و removechannel حذف کانال است
(https://www.mathworks.com/add-ons/DA/ و
https://in.mathworks.com/help/daq/digital-input-and-output.html و
https://se.mathworks.com/help/daq/acquire-data-and-generate-signals-at-the-same-time.html).
نام‌های قدیمی session-based (inputSingleScan و
outputSingleScan و queueOutputData و startBackground و
getscandata و addAnalogInputChannel و addAnalogOutputChannel
و addDigitalChannel و addCounterInputChannel و
addAudioInputChannel و trigger) نیز مستندند ولی واسط
DataAcquisition از R2020a توصیه می‌شود. هستهٔ واقعی:
رجیستری حالت با شمارندهٔ اسکن و صف خروجی، اعتبارسنجی
فروشنده (ni و mcc و digilent) و شناسهٔ کانال (ai و ao و
port/line و ctr) و جهت کانال و نوع اندازه‌گیری و تکراری
نبودن کانال و پهنای دادهٔ خروجی و دیجیتال بودن ۰/۱،
سیگنال تحلیلی قطعی به‌جای سخت‌افزار (کانال ورودی j در
اسکن i و زمان t=i/Rate: آنالوگ sin(2π(j+1)t)، جریان
هزارم آن، دما 25+5sin، دیجیتال موج مربعی، شمارنده
i(j+1))، حلقهٔ بازگشتی readwrite (ورودی j همان خروجی j)
و صف preload و queueOutputData. شیء ساختار با DaqId است
و Rate از فیلد ساختار همگام می‌شود (D1)؛ سخت‌افزار واقعی
نیست (D3). وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۶۹۰ و ۱۶۹۰ و ۲۶۹۰) در برابر مرجع
مستقل تحلیلی پایتون خالص و حقیقت کاشتهٔ حلقهٔ بازگشتی
اجرا شد: فروشنده و Rate و ۱ تا ۴ کانال ورودی از پنج نوع
(Voltage و Current و Thermocouple و Digital و Counter) و
۱ تا ۳ کانال خروجی تصادفی، getscandata با اسکن‌های
۰ تا n-1، readwrite با ماتریس تصادفی و inputSingleScan
با ادامهٔ شمارندهٔ اسکن همگی در برابر مرجع. نتیجه:
cases=360 elements=10102 mismatches=0 (از نخستین اجرا؛
ناسازگاری پیشین صفر بود). هر ۲۴ مثال راهنما و مثال‌های
مستند (Rate پیش‌فرض ۱۰۰۰، شکل اسکن×کانال، همگام‌سازی
Rate=4 با sin، حلقهٔ بازگشتی readwrite، صف preload،
removechannel و addtrigger و addclock و پنج خطای
اعتبارسنجی) نیز اجرا شد. تست نگهبان ۱۲ تست دارد: ۵ سبز
و ۷ expectedFailure برای D1 تا D7.

## نام‌های افزوده (۲۴)

daq، daqlist، daqvendorlist، daqreset، daqchannellist،
addinput، addoutput، addbidirectional، addtrigger،
addclock، removechannel، readwrite، preload، getscandata،
inputSingleScan، outputSingleScan، queueOutputData،
startBackground، trigger، addAnalogInputChannel،
addAnalogOutputChannel، addDigitalChannel،
addCounterInputChannel، addAudioInputChannel.

## نام‌های ردشده (۱۹، بی‌سند و پین‌شده در تست)

DAQ، Daq، daqList، daqVendorList، daqReset،
addBidirectional، addTrigger، addClock، removeChannel،
readWrite، preLoad، getScanData، inputSinglescan،
outputSinglescan، queueoutputdata، startbackground،
createSession، getDevices، daqread — صورت‌های غلط از نظر
بزرگی/کوچکی حروف یا نام‌های نقطه‌دار قدیمی
(daq.createSession و daq.getDevices) که به‌صورت تابع
مستقل مستند نیستند؛ غیبتشان در تست نگهبان پین شده است.
addInput و addOutput از پیش در BUILTINS بودند (معنای
دیگر) و در فهرست ردشده نیستند.

## انحراف‌ها D1 تا D8

- D1: شیء ساختار است (DaqId و فیلدهای ویژگی)، نه handle؛
  حالت در رجیستری می‌ماند. فقط Rate از فیلد ساختار به
  رجیستری همگام می‌شود؛ NumScansAcquired و Running و
  مانند آن عکس لحظهٔ ساخت/بازگشت تابع‌اند و زنده به‌روز
  نمی‌شوند و نشاندن مستقیم ویژگی‌های دیگر اثر ندارد.
- D2: نام‌های read و write و start و stop و flush از پیش
  معنای دیگری دارند و dispatch DAQ روی آن‌ها نیست؛
  خواندن از getscandata و inputSingleScan و readwrite
  می‌گذرد و توقف اجرای پس‌زمینه نام ندارد. اصلاحش کار
  لاین سازگاری است.
- D3: سخت‌افزار واقعی نیست: سیگنال ورودی تحلیلی قطعی است
  (sin و موج مربعی و شمارنده و دما)، readwrite حلقهٔ
  بازگشتی است (ورودی همان خروجی نوشته‌شده)، daqlist
  دستگاه شبیه‌سازی‌شدهٔ Dev1 برای هر فروشنده می‌دهد نه
  سخت‌افزار سیستم را و هر شناسهٔ دستگاهی پذیرفته می‌شود.
- D4: صورت خروجی چند نام با MATLAB فرق دارد: getscandata
  و inputSingleScan و readwrite ماتریس عددی اسکن×کانال
  می‌دهند نه timetable با ستون Time و متغیر کانال،
  daqlist و daqvendorlist و daqchannellist سلول‌اند نه
  جدول، preload و queueOutputData و outputSingleScan و
  addtrigger و addclock و startBackground و trigger و
  daqreset مقدار عددی برمی‌گردانند (در MATLAB خروجی
  ندارند) و removechannel ساختار به‌روز می‌دهد.
- D5: اجرای پس‌زمینه واقعی و callback نیست:
  startBackground(d,n) هم‌زمان n اسکن می‌گیرد و تمام
  می‌شود، startBackground(d) فقط Running را می‌نشاند و
  داده‌ای تولید نمی‌کند، ScansAvailableFcn صدا زده
  نمی‌شود و trigger فقط وضعیت را می‌سنجد.
- D6: زیرمجموعهٔ واسط‌هاست: daq.createSession و
  daq.getDevices نقطه‌دار و بلوک Simulink و پشتیبانی
  فروشنده‌های دیگر (audio و directsound) نیست،
  addtrigger و addclock فقط ثبت می‌شوند و بر اکتساب اثر
  ندارند و نوع‌های اندازه‌گیری به فهرست ثابت محدودند.
- D7: بازهٔ کانال و RateLimit اعتبارسنجی نمی‌شود (خروجی
  ۹۹ ولت پذیرفته می‌شود)، Rate فقط مثبت بودن سنجیده
  می‌شود و صف preload هرگز به‌خودی‌خود خالی نمی‌شود و
  NumScansAvailable طول صف خروجی است نه اسکن ورودی آماده.
- D8 (مرز واقعی موتور): متد نقطه‌ای شیء (d.read و
  ch.Range) و نام‌های کلاسی به BUILTINS نمی‌رسند، رویداد
  و delete مدل نشده و رجیستری در طول فرایند رشد می‌کند و
  daqreset همهٔ شیءها را پاک می‌کند.
