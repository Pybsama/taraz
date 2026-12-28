# گام ۶۹۳ — سازگاری Data Acquisition Toolbox (لاین ۱)

## شاهد

نقص‌های D1 تا D8 گام ۶۹۰ (fuzz690-fa.md) در
ext_compat693.py رسیدگی شد: ۳۸ override و ۴ نام تازه
(daqhelp و daqsupport و resetcounters و
startForeground)؛ mr.py دست نخورد و ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz690 و ext_compat689 است.
غیبت هر ۴ نام تازه پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل آن لحظه ۵۴۸۹ و پس از ساخت
۵۴۹۳؛ افزودهٔ این لاین دقیقاً همان ۴ نام است و
لاین‌های موازی جمع کل را جابه‌جا می‌کنند). هر override
درون هستهٔ ۶۹۰ را از closure می‌خواند تا سبد فازینگ
۶۹۰ صفر بماند. قراردادها از صفحات رسمی MathWorks
خوانده شد: read(d) یک اسکن و read(d,span) span
اسکن/مدت/'all' و خروجی پیش‌فرض timetable با ستون Time
و متغیر Device_channel و OutputFormat='Matrix' ماتریس
و [data,timestamps,triggerTime] و readwrite پیش‌فرض
timetable
(https://www.mathworks.com/help/daq/daq.interfaces.dataacquisition.read.html
و https://es.mathworks.com/help/daq/daq.interfaces.dataacquisition.readwrite.html)؛
daqlist جدول VendorID/DeviceID/Description/Model/
DeviceInfo و با فروشنده DeviceID/Description/Model/
DeviceInfo و daqvendorlist جدول ID/FullName/
AdaptorVersion/DriverVersion
(https://UK.mathworks.com/help/releases/R2022b/daq/troubleshooting-tips.html)؛
ویژگی‌های DataAcquisition و start(d,'Continuous') و
callback با (src,evt) و خواندن و stop از درون callback
(https://www.mathworks.com/help/daq/acquire-data-from-same-device-at-different-rates.html)؛
کانال Range پیش‌فرض ‎-10 تا +10 ولت و Coupling و
TerminalConfig و Name به صورت Dev1_ai1 و get/set
(https://se.mathworks.com/help/daq/channel-properties.html)؛
resetcounters
(https://au.mathworks.com/help/daq/acquire-counter-input-data.html)؛
daqhelp و daqsupport در فهرست توابع کشف سخت‌افزار.
حدس‌های برچسب‌خورده: ScansAvailableFcnCount پیش‌فرض
Rate/10، DigitalTriggerTimeout پیش‌فرض ۱۰، start(d)
بی‌آرگومان Continuous، بازهٔ پیش‌فرض RTD و Audio و
Counter و نام کلاس کانال daq.Channel. وابستگی تازه‌ای
افزوده نشد.

فازینگ سه‌بذری (بذرهای ۶۹۳ و ۱۶۹۳ و ۲۶۹۳) در برابر
مرجع مستقل تحلیلی پایتون خالص اجرا شد: فروشنده و Rate
و ۱ تا ۴ کانال ورودی از پنج نوع، read ماتریسی با
timestamps، start محدود با callback شمارنده و خواندن
'all' از بافر، شمار callback برابر floor(bg/count) و
تخلیهٔ بافر همگی در برابر مرجع. نتیجه:
cases=360 elements=23235 mismatches=0. سبد فازینگ ۶۹۰
نیز دوباره اجرا شد: cases=360 elements=10102
mismatches=0. تست نگهبان test_compat693.py نوزده تست
دارد: ۱۱ سبز و ۸ expectedFailure (یک سنجاق برای هر
نقص). در test_fuzz690.py سنجاق‌های D2 و D7 برداشته شد
چون آن قراردادها اکنون می‌گذرند و مثال مستند daqlist
با height به‌جای numel سنجیده می‌شود چون خروجی جدول
شد (D4)؛ سنجاق‌های D1 و D3 و D4 و D5 و D6 ماند و آن
فایل ۱۰ تست با ۵ expectedFailure سبز است. رگرسیون
همسایه‌ها نیز سبز ماند: test_compat689 و test_fuzz686
روی هم ۳۰ تست با ۱۱ expectedFailure و
fuzz686 mismatches=0.

## سرنوشت D1 تا D8

- D1 نیمه‌بسته: انتساب ویژگی با قلاب
  _HANDLE_STRUCT_ASSIGN_HOOK (زنجیرهٔ PREV حفظ شد)
  اعتبارسنجی و به رجیستری همگام می‌شود و عکس تازه
  برمی‌گردد؛ ویژگی خواندنی‌تنها و ناشناخته خطاست. get
  و set مقدار زنده می‌دهند و class و isa و isvalid و
  properties و methods و fieldnames و isobject روی
  شیء DAQ و کانال کار می‌کنند و رجیستری مرجع است (عکس
  کهنه Rate را برنمی‌گرداند). ماندهٔ سنجاق: خواندن
  مستقیم d.NumScansAcquired عکس لحظه‌ای است، چون قلاب
  خواندن فیلد در موتور نیست.
- D2 نیمه‌بسته: read و write و start و stop و flush
  روی شیء DAQ dispatch می‌شوند و روی ورودی دیگر معنای
  پیشین را دارند (شاهد: read/write ابزار ۶۸۹ سبز).
  read span عددی/مدت/'all' و OutputFormat و چندخروجی
  دارد. سنجاق D2 گام ۶۹۰ برداشته شد. ماندهٔ سنجاق:
  write در MATLAB خروجی ندارد و این‌جا شمار اسکن
  برمی‌گرداند.
- D3 نیمه‌بسته: سخت‌افزار واقعی نیست و ساختگی ادعا
  نمی‌شود: میدان Transport='simulated-analytic' در هر
  عکس آشکار است و daqlist فقط Dev1 شبیه‌سازی‌شدهٔ هر
  فروشنده را با Description آشکار
  'Simulated device (no hardware)' می‌آورد. ماندهٔ
  سنجاق: فهرست سخت‌افزار واقعی سیستم.
- D4 نیمه‌بسته: read timetable با Time و متغیر
  Device_channel می‌دهد و daqlist و daqvendorlist
  جدول با ستون‌های مستندند (مقدار نسخه تهی، عدد ساخته
  نمی‌شود) و Channels ساختار کانال‌هاست و readwrite
  با OutputFormat='Timetable' جدول زمانی می‌دهد.
  ماندهٔ سنجاق: getscandata و inputSingleScan و
  readwrite پیش‌فرض ماتریس ماندند چون سبد فازینگ ۶۹۰
  همان را می‌سنجد و خروجی عددی preload و مانند آن و
  سلولی daqchannellist ماند.
- D5 نیمه‌بسته: ScansAvailableFcn واقعاً صدا زده
  می‌شود: start محدود اسکن‌ها را در بافر می‌نشاند و
  به‌ازای هر ScansAvailableFcnCount اسکن تولیدشده یک
  بار callback با (src,evt) اجرا می‌شود (شاهد: ۳۰
  اسکن و شمار ۱۰ یعنی ۳ فراخوانی، با تخلیه و بی‌تخلیه)
  و callback می‌تواند read و stop کند و start
  Continuous یک دسته تولید می‌کند و هر read
  تخلیه‌کننده دستهٔ بعد را می‌سازد تا stop.
  ScansRequiredFcn در RepeatOutput و ErrorOccurredFcn
  هنگام خطای callback صدا زده می‌شوند و خطا در
  LastCallbackError ثبت می‌شود. ماندهٔ سنجاق: تولید
  هم‌زمان و قطعی است نه نخ دیواری واقعی.
- D6 نیمه‌بسته: daqhelp و daqsupport و resetcounters
  و startForeground افزوده شد و فروشنده‌های audio و
  directsound پذیرفته می‌شوند و addtrigger/addclock
  ثبت می‌شوند. ماندهٔ سنجاق: daq.createSession
  نقطه‌دار و بلوک Simulink نیست و تریگر/کلاک بر
  اکتساب اثر ندارند.
- D7 نیمه‌بسته: بازهٔ کانال سنجیده می‌شود (Voltage
  ‎[-10 10] و Current ‎[-0.1 0.1] و Thermocouple
  ‎[-210 1200] مستند و دیجیتال ۰/۱ و بقیه حدس
  برچسب‌خورده) و ch.Range با انتساب عوض و همان بازهٔ
  تنگ‌شده اجرا می‌شود و خروجی بیرون بازه در write و
  outputSingleScan و preload و readwrite خطاست و
  NumScansAvailable اسکن ورودی آمادهٔ بافر و
  NumScansQueued طول صف خروجی است و flush هر دو را
  خالی می‌کند و RateLimit تهی است (نامعلوم، ساخته
  نمی‌شود). سنجاق D7 گام ۶۹۰ برداشته شد. ماندهٔ
  سنجاق: کران واقعی Rate سخت‌افزار سنجیده نمی‌شود.
- D8 نیمه‌بسته: delete شیء را از رجیستری برمی‌دارد و
  tombstone می‌گذارد و isvalid پس از آن نادرست است و
  خواندن از شیء حذف‌شده خطاست و daqreset همه را
  tombstone و پاک می‌کند و رویداد callback هست.
  ماندهٔ سنجاق: متد نقطه‌ای d.read مرز موتور است و
  به BUILTINS نمی‌رسد.
