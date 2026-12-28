# گام ۶۹۴ — هستهٔ Image Acquisition Toolbox (لاین ۲)

## شاهد

در PHASES-fa.md عبارت Image Acquisition صفر بار آمده است.
در آغاز لاین شمار builtinها ۵۴۶۵ بود و غیبت هر ۲۴ نام زیر
پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد؛ افزودهٔ
این فایل دقیقاً ۲۴ است و پس از ساخت شمار کل ۵۴۸۹ شد
(لاین‌های موازی جمع کل را جابه‌جا می‌کنند). قراردادها از
صفحات رسمی MathWorks خوانده شد: imaqhwinfo اطلاعات
سخت‌افزار موجود و نام adaptorها را می‌دهد و
videoinput(adaptor[,deviceID[,format]]) شیء videoinput
می‌سازد و DeviceID پیش‌فرض ۱ و VideoResolution به‌صورت
[width height] است
(https://www.mathworks.com/help/releases/R2022a/imaq/videoinput.html
و https://www.mathworks.com/help/imaq/acquisition-using-any-hardware.html)؛
getdata فریم‌های اکتساب‌شده را به workspace می‌آورد و
peekdata تازه‌ترین داده و getsnapshot یک فریم فوری و
triggerconfig پیکربندی تریگر immediate/manual/hardware و
triggerinfo پیکربندی‌های موجود و getselectedsource منبع
برگزیده و islogging/isrunning وضعیت و flushdata تخلیهٔ
بافر و imaqmontage مونتاژ توالی و chunkDataInfo از R2024a و
commands فرمان‌های GigE/GenICam است (همان صفحهٔ دوم)؛
imaqfind شیءها و imaqreset قطع و حذف همهٔ شیءها و
imaqregister ثبت adaptor شخص ثالث است
(https://www.mathworks.com/help/releases/R2022a/imaq/device-connection.html)؛
stoppreview/closepreview توقف/بستن پیش‌نمایش و imaqhelp
راهنمای شیء است
(https://ch.mathworks.com/help/imaq/image-preview-and-device-configuration.html)؛
imaqmem حافظهٔ فریم (FrameMemoryLimit و FrameMemoryUsed)
را محدود/نمایش می‌دهد و imaqsupport اطلاعات تشخیصی
می‌دهد و imageAcquisitionExplorer جای imaqtool حذف‌شده در
نسخه‌های تازه را گرفته است و videoinputinfo نام مستندی
نیست. هستهٔ واقعی: رجیستری حالت با شمارندهٔ فریم و بافر،
اعتبارسنجی adaptor (winvideo و linuxvideo و macvideo و
gige و gentl و dcam) و deviceID و format و ROIPosition و
نوع تریگر و منبع تریگر hardware و ReturnedColorSpace،
فریم قطعی شبیه‌سازی‌شده به‌جای سخت‌افزار (پیکسل سطر r ستون
c باند b فریم k صفرمبنا: mod(3(r+1)+5(c+1)+7b+11k,256)) و
برش ROI و بافر getdata/peekdata/flushdata و مونتاژ
imaqmontage. شیء ساختار با ImaqId است و FramesPerTrigger
و TriggerRepeat و ROIPosition و ReturnedColorSpace از
فیلد ساختار همگام می‌شوند (D1)؛ سخت‌افزار واقعی نیست
(D3). وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۶۹۴ و ۱۶۹۴ و ۲۶۹۴) در برابر مرجع
مستقل تحلیلی پایتون خالص اجرا شد: adaptor و format
(Mono8 تک‌باند یا RGB24 سه‌باند) و ابعاد و ROI تصادفی،
getsnapshot فریم ۰ و getdata فریم‌های ۱ تا n و peekdata
فریم‌های n+1 تا n+m از بافر و flushdata با شمار m و
getsnapshot پایانی فریم n+m+1 همگی در برابر مرجع. نتیجه:
cases=360 elements=115310 mismatches=0 (از نخستین اجرا؛
ناسازگاری پیشین صفر بود). هر ۲۴ مثال راهنما و مثال‌های
مستند (شش adaptor، DeviceID پیش‌فرض ۱، VideoResolution
‏۶۴۰×۴۸۰، شکل HxWx3 و HxW تک‌باند، برش ROI، حقیقت
پیکسل فریم ۰، حساب بافر getdata/peekdata/flushdata،
triggerconfig و triggerinfo و getselectedsource و
imaqmem و هشت خطای اعتبارسنجی) نیز اجرا شد. تست نگهبان
۱۳ تست دارد: ۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۲۴)

imaqhwinfo، imaqfind، videoinput، getsnapshot،
stoppreview، closepreview، triggerconfig، triggerinfo،
imaqreset، imaqmem، getdata، peekdata، flushdata،
islogging، isrunning، getselectedsource، imaqmontage،
imaqregister، imageAcquisitionExplorer، imaqhelp،
imaqcallback، chunkDataInfo، commands، imaqsupport.

## نام‌های ردشده (۲۰، بی‌سند و پین‌شده در تست)

videoinputinfo و imaqtool (حذف‌شده در نسخه‌های تازه؛
جایگزینش imageAcquisitionExplorer است) و صورت‌های غلط از
نظر بزرگی/کوچکی حروف: IMAQHWINFO، imaqHwinfo،
videoInput، getSnapshot، stopPreview، closePreview،
triggerConfig، triggerInfo، imaqReset، imaqMem، getData،
peekData، flushData، isLogging، isRunning،
getSelectedSource، imaqMontage، imaqRegister؛ غیبتشان در
تست نگهبان پین شده است. preview و propinfo و obj2mfile و
isvalid و start و stop و trigger و wait و delete از پیش
در BUILTINS بودند (معنای دیگر) و در فهرست ردشده نیستند.

## انحراف‌ها D1 تا D8

- D1: شیء ساختار است (ImaqId و فیلدهای ویژگی)، نه handle؛
  حالت در رجیستری می‌ماند. فقط FramesPerTrigger و
  TriggerRepeat و ROIPosition و ReturnedColorSpace از
  فیلد ساختار به رجیستری همگام می‌شوند؛ FramesAcquired و
  FramesAvailable عکس لحظهٔ ساخت‌اند و زنده به‌روز
  نمی‌شوند و نشاندن مستقیم ویژگی‌های دیگر اثر ندارد.
- D2: نام‌های preview و start و stop و trigger و propinfo
  و obj2mfile و isvalid و wait و delete از پیش معنای
  دیگری دارند و dispatch اکتساب تصویر روی آن‌ها نیست؛
  پیش‌نمایش آغاز نمی‌شود (stoppreview/closepreview فقط
  وضعیت را صفر می‌کنند) و آغاز/توقف/تریگر دستی نام
  ندارد. اصلاحش کار لاین سازگاری است.
- D3: سخت‌افزار واقعی نیست: فریم تحلیلی قطعی است
  (mod(3(r+1)+5(c+1)+7b+11k,256))، imaqhwinfo شش adaptor
  شبیه‌سازی‌شده و یک دستگاه برای هر یک می‌دهد نه
  سخت‌افزار سیستم را، هر deviceID مثبتی پذیرفته می‌شود و
  format فقط از روی نام و ابعادش خوانده می‌شود.
- D4: صورت خروجی چند نام با MATLAB فرق دارد: triggerinfo
  سلول نام‌هاست نه آرایهٔ ساختار پیکربندی، imaqfind بردار
  عددی شناسه‌هاست نه آرایهٔ شیء، imaqmontage ماتریس
  مونتاژ برمی‌گرداند نه نمایش گرافیکی، stoppreview و
  closepreview و flushdata و imaqreset و imaqregister و
  imageAcquisitionExplorer مقدار عددی برمی‌گردانند (در
  MATLAB خروجی ندارند) و imaqhelp متن و imaqsupport و
  chunkDataInfo ساختار ساده‌اند و فریم‌ها double‌اند نه
  uint8/uint16 و getdata فقط فریم می‌دهد نه timestamp و
  metadata.
- D5: اکتساب هم‌زمان و بی‌تریگر است: getdata بی‌درنگ
  فریم تولید می‌کند و از بافر می‌گذراند، تریگر manual و
  hardware فقط ثبت می‌شود و منتظر trigger نمی‌ماند،
  peekdata هنگام خالی بودن بافر فریم تولید می‌کند،
  isrunning و islogging همیشه صفرند و callbackها صدا
  زده نمی‌شوند.
- D6: زیرمجموعهٔ واسط‌هاست: imaq.VideoDevice نقطه‌دار و
  بلوک Simulink و DiskLogger و ویژگی‌های منبع دوربین
  (Exposure و مانند آن) نیست، imageAcquisitionExplorer
  پنجره‌ای نمی‌گشاید، commands و chunkDataInfo فقط برای
  gige/gentl و با فهرست ثابت‌اند و imaqregister فایلی را
  بار نمی‌کند.
- D7: سقف حافظهٔ imaqmem اجرا نمی‌شود (FrameMemoryLimit
  فقط ثبت و FrameMemoryUsed از بافر حساب می‌شود و
  MemoryLoad همیشه صفر است)، نرخ فریم و FrameGrabInterval
  و Timeout مدل نشده و بافر سقف ندارد و ROIPosition فقط
  هنگام فراخوانی تابع سنجیده می‌شود.
- D8 (مرز واقعی موتور): متد نقطه‌ای شیء (vid.getsnapshot
  و vid.FramesPerTrigger به‌معنای متد) و نام‌های کلاسی به
  BUILTINS نمی‌رسند، رویداد و delete شیء مدل نشده و
  رجیستری در طول فرایند رشد می‌کند و imaqreset همهٔ
  شیءها را پاک می‌کند.
