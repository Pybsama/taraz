# گام ۶۹۷ — سازگاری Image Acquisition Toolbox (لاین ۱)

## شاهد

نقص‌های D1 تا D8 گام ۶۹۴ (fuzz694-fa.md) در
ext_compat697.py رسیدگی شد: ۴۱ override و ۰ نام تازه؛
mr.py دست نخورد و ثبت با glob خودکار ext_compat*.py
پس از ext_fuzz694 و ext_compat693 است. نامزدهای
ispreviewing و imaqdisp و setverify در صفحات رسمی
MathWorks سند نداشتند و غیبتشان پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل آن لحظه ۵۴۹۳ و
افزودهٔ این لاین دقیقاً صفر است؛ لاین‌های موازی جمع کل
را جابه‌جا می‌کنند). هر override درون هستهٔ ۶۹۴ را از
closure می‌خواند تا سبد فازینگ ۶۹۴ صفر بماند.
قراردادها از صفحات رسمی MathWorks خوانده شد:
videoinput و imaqhwinfo و imaqfind و imaqreset و
imaqregister و start/stop و delete
(https://www.mathworks.com/help/releases/R2022b/imaq/device-connection.html)؛
getdata و peekdata و getsnapshot و set و islogging و
isrunning و isvalid و wait و flushdata و obj2mfile و
imaqmontage و trigger و triggerconfig و triggerinfo
(https://www.mathworks.com/help/releases/R2022b/imaq/acquisition-using-any-hardware.html)؛
preview و closepreview و stoppreview و propinfo و
getselectedsource و imaqhelp
(https://ch.mathworks.com/help/imaq/image-preview-and-device-configuration.html).
حدس‌های برچسب‌خورده: Timeout پیش‌فرض ۱۰، مهر زمانی
شبیه‌سازی‌شده یک ثانیه بر فریم، پیش‌فرض‌های منبع
(Exposure و Gain و Brightness و Contrast) و بازهٔ
آن‌ها، MemoryLoad درصدی و نام کلاس منبع videosource.
وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۶۹۷ و ۱۶۹۷ و ۲۶۹۷) در برابر
مرجع مستقل تحلیلی پایتون خالص اجرا شد: adaptor و
format (Mono8 تک‌باند یا RGB24 سه‌باند) و ابعاد و ROI
و FramesPerTrigger و TriggerRepeat و
FrameGrabInterval و شمار callback و تریگر
manual/immediate تصادفی، start و trigger و getdata
چندخروجی با time و peekdata و flushdata و getsnapshot
پایانی و شمار callback همگی در برابر مرجع. نتیجه:
cases=360 elements=112930 mismatches=0. سبد فازینگ
۶۹۴ نیز دوباره اجرا شد: cases=360 elements=115310
mismatches=0. تست نگهبان test_compat697.py نوزده تست
دارد: ۱۱ سبز و ۸ expectedFailure (یک سنجاق برای هر
نقص). در test_fuzz694.py سنجاق‌های D2 و D4 و D5 و D7
برداشته شد چون آن قراردادها اکنون می‌گذرند؛ سنجاق‌های
D1 و D3 و D6 و D8 ماند و آن فایل ۹ تست با ۴
expectedFailure سبز است. رگرسیون همسایه نیز سبز ماند:
test_compat693 نوزده تست با ۸ expectedFailure و
fuzz693 mismatches=0. هر سه فایل روی هم ۴۷ تست با ۲۰
expectedFailure سبزند.

## سرنوشت D1 تا D8

- D1 نیمه‌بسته: انتساب ویژگی با قلاب
  _HANDLE_STRUCT_ASSIGN_HOOK (زنجیرهٔ PREV گام ۶۹۳
  حفظ شد) اعتبارسنجی و به رجیستری همگام می‌شود و عکس
  تازه برمی‌گردد؛ ویژگی خواندنی‌تنها و ناشناخته خطاست
  و ROIPosition همان لحظه سنجیده می‌شود. get و set
  مقدار زنده می‌دهند و class و isa و isvalid و
  isobject و properties و methods و fieldnames روی
  شیء و منبع کار می‌کنند و رجیستری مرجع است (عکس کهنه
  FramesPerTrigger را برنمی‌گرداند). ماندهٔ سنجاق:
  خواندن مستقیم v.FramesAcquired عکس لحظه‌ای است،
  چون قلاب خواندن فیلد در موتور نیست.
- D2 نیمه‌بسته: preview و start و stop و trigger و
  wait و propinfo و obj2mfile روی شیء videoinput
  dispatch می‌شوند و روی ورودی دیگر معنای پیشین را
  دارند (شاهد: start/stop ابزار DAQ گام ۶۹۳ سبز).
  سنجاق D2 گام ۶۹۴ برداشته شد. ماندهٔ سنجاق: preview
  مقدار عددی برمی‌گرداند نه دستهٔ گرافیکی.
- D3 نیمه‌بسته: سخت‌افزار واقعی نیست و ساختگی ادعا
  نمی‌شود: میدان Transport='simulated-analytic' در هر
  عکس و imaqhwinfo آشکار است و فقط DeviceID=1
  شبیه‌سازی‌شدهٔ هر adaptor پذیرفته می‌شود و format
  فقط خانواده‌های شناخته‌شده (YUY2 و MJPG و Mono8 و
  Mono16 و RGB24 و RGB32 و Y8 و Y16 و Bayer) را
  می‌پذیرد. ماندهٔ سنجاق: فهرست سخت‌افزار واقعی سیستم.
- D4 نیمه‌بسته: triggerinfo آرایهٔ ساختار پیکربندی
  (TriggerType و TriggerSource و TriggerCondition) و
  imaqfind آرایهٔ ساختار شیءها و فریم‌ها uint8 و
  getdata چندخروجی [frames,time,metadata] با
  FrameNumber و RelativeFrame و TriggerIndex و
  imaqmontage ماتریس uint8 می‌دهد. سنجاق D4 گام ۶۹۴
  برداشته شد. ماندهٔ سنجاق: توابع بی‌خروجی MATLAB
  (flushdata و stoppreview و مانند آن) این‌جا مقدار
  عددی برمی‌گردانند.
- D5 نیمه‌بسته: start و trigger و wait و isrunning و
  islogging حالت واقعی دارند؛ تریگر manual تا trigger
  داده نمی‌دهد و getdata/peekdata در آن حالت خطاست و
  callbackهای StartFcn و StopFcn و TriggerFcn و
  FramesAcquiredFcn (به‌ازای هر FramesAcquiredFcnCount
  فریم) واقعاً با (src,evt) صدا زده می‌شوند و خطای
  callback در LastCallbackError ثبت می‌شود. سنجاق D5
  گام ۶۹۴ برداشته شد. ماندهٔ سنجاق: تولید هم‌زمان و
  قطعی است و تریگر hardware رویدادی ندارد و getdata
  بی‌start در حالت immediate برای سبد فازینگ ۶۹۴
  همچنان فریم می‌سازد.
- D6 نیمه‌بسته: ویژگی‌های منبع دوربین (Exposure و
  Gain و Brightness و Contrast) روی getselectedsource
  با انتساب و get/set کار می‌کنند و LoggingMode
  (memory و disk و memory&disk) و DiskLogger ثبت
  می‌شوند و commands و chunkDataInfo فقط برای
  gige/gentl‌اند و imaqregister فقط پسوندهای
  dll/so/dylib را می‌پذیرد. ماندهٔ سنجاق:
  imaq.VideoDevice نقطه‌دار و بلوک Simulink و پنجرهٔ
  imageAcquisitionExplorer و بارگذاری واقعی adaptor
  نیست و DiskLogger و obj2mfile فایلی نمی‌نویسند
  (obj2mfile متن کد برمی‌گرداند).
- D7 نیمه‌بسته: سقف imaqmem اجرا می‌شود (تولید فریم
  فراتر از FrameMemoryLimit خطاست و FrameMemoryUsed
  و MemoryLoad از بافر حساب می‌شوند) و
  FrameGrabInterval گام شاخص فریم است و Timeout ثبت و
  در خطای انتظار ذکر می‌شود و ROIPosition هنگام
  انتساب سنجیده می‌شود. سنجاق D7 گام ۶۹۴ برداشته شد.
  ماندهٔ سنجاق: نرخ فریم واقعی و انتظار دیواری نیست؛
  wait روی تریگر manual معلق خطا می‌دهد.
- D8 نیمه‌بسته: delete شیء را از رجیستری برمی‌دارد و
  tombstone می‌گذارد و isvalid پس از آن نادرست است و
  خواندن از شیء حذف‌شده خطاست و imaqreset همه را
  tombstone و پاک می‌کند و رویداد callback هست.
  ماندهٔ سنجاق: متد نقطه‌ای v.getsnapshot مرز موتور
  است و به BUILTINS نمی‌رسد.
