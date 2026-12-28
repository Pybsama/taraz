# گام ۶۸۶ — هستهٔ Instrument Control Toolbox (لاین ۲)

## شاهد

نامزدها پیش از انتخاب در PHASES-fa.md سنجیده شدند: Simulink
Real-Time و Powertrain و Vehicle Dynamics و Instrument
Control و Data Acquisition و Image Acquisition و DSP System
و RF PCB و Mixed-Signal و SerDes و Signal Integrity و Motor
Control و Battery و Hydro و Aerospace Blockset همگی صفر بار
آمده‌اند و Simscape (۲) و Automated Driving (۲) و ROS (۳۷) و
OPC (۶) و Audio (۱۲) و Communications (۳) و Antenna (۳) و
Mapping (۵) و Lidar (۸) و Radar (۴) در PHASES هستند
(هستهٔ فازینگ شده‌اند)؛ Instrument Control با صفر بار
برداشته شد. در آغاز لاین شمار builtinها ۵۳۸۷ بود و غیبت هر
۳۴ نام زیر پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد؛
افزودهٔ این فایل دقیقاً ۳۴ است و پس از ساخت شمار کل ۵۴۲۱ شد
(لاین‌های موازی جمع کل را جابه‌جا می‌کنند). قراردادها از
صفحات رسمی MathWorks خوانده شد: visadev(resourceName) اتصال
VISA می‌سازد و visadevlist منابع را فهرست می‌کند
(https://uk.mathworks.com/help/instrument/visadev.html)؛
readline تا نخستین terminator می‌خواند و آن را برمی‌دارد و
writeline terminator را خودکار می‌افزاید و پیش‌فرض LF است و
configureTerminator(v,"CR/LF") صورت مستند است
(https://uk.mathworks.com/help/instrument/visadev.readline.html)؛
serialport(port,baudrate,Name,Value) با DataBits پیش‌فرض ۸ و
Terminator پیش‌فرض "LF" (یا "CR" و "CR/LF" و ۰ تا ۲۵۵) و
BytesAvailableFcnMode از configureCallback و getpinstatus و
setDTR و setRTS و serialbreak
(https://in.mathworks.com/help/instrument/serialport.html)؛
spi(vendor,boardIndex,port) با vendor از aardvark یا ni845x
و writeAndRead تمام‌دوطرفه است
(https://Se.mathworks.com/help/instrument/spi.html)؛
i2c(vendor,boardIndex,remoteAddress) با نشانی ۰ تا ۱۲۷ یا
صورت hex چون '50h'
(https://www.mathworks.com/help/instrument/i2c.html)؛ قالب
binblock همان IEEE 488.2 definite-length یعنی #N<D><bytes>
است
(https://in.mathworks.com/matlabcentral/answers/1598789-what-is-the-data-format-used-by-readbinblock-and-writebinblock-functions-in-instrument-control-toolb).
هستهٔ واقعی: تجزیهٔ رشتهٔ منبع VISA (GPIB/USB/TCPIP/ASRL و
نام مستعار COM)، رجیستری حالت با بافر ورودی، قاب‌بندی
terminator خواندن/نوشتن جدا، کدگذاری/گشودن binblock با
precision (uint8 تا double) و ByteOrder هر دو سو، نوشتن
باینری با precision و اعتبارسنجی بازه، پاسخ SCPI برای *IDN?
و echo حلقهٔ بازگشتی برای بقیه، پین‌های سریال با منطق
loopback (CTS پیرو RTS و DSR/DCD پیرو DTR)، اعتبارسنجی
پورت و baud و DataBits و StopBits و Parity و FlowControl و
نشانی I2C. شیء ساختار با InstrClass و InstrId است و حالت در
رجیستری می‌ماند (D1)؛ سخت‌افزار واقعی نیست (D3). وابستگی
تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۶۸۶ و ۱۶۸۶ و ۲۶۸۶) در برابر مرجع
مستقل پایتون خالص اجرا شد: توکن تصادفی با هر سه terminator
(LF و CR و CR/LF) نوشته و خوانده شد، binblock با دست و با
struct پایتون در هر دو ByteOrder و پنج precision قاب‌بندی
و با write فرستاده و با readbinblock گشوده شد،
writebinblock رفت‌وبرگشت شد، writeAndRead اسپای، وضعیت
پین‌ها پس از setDTR/setRTS تصادفی و تجزیهٔ نشانی I2C همگی
در برابر مرجع. نتیجه: cases=360 elements=8810
mismatches=0. هر ۳۴ مثال راهنما دو دور پیاپی در یک فرایند
(بازاجراامن) و مثال‌های مستند (تجزیهٔ GPIB0::2::INSTR و
COM4، terminator ‏CR/LF با شمار بایت ۷، پاسخ *IDN? از
TCPIP0::192.168.1.5::5025::SOCKET، پیش‌فرض‌های serialport،
سرآیند binblock شش‌بایتی برای [1 2 3]، نشانی '50h' برابر
۸۰، پین loopback، flush و فهرست‌های کشف) نیز اجرا شد. تست
نگهبان ۱۲ تست دارد: ۵ سبز و ۷ expectedFailure برای D1 تا
D7.

## نام‌های افزوده (۳۴)

visadev، visadevlist، visadevfind، visastatus،
visatrigger، tcpclient، tcpserver، tcpclientfind، udpport،
udpportfind، serialport، serialportlist، serialportfind،
writeline، readline، write، writebinblock، readbinblock،
writeread، configureTerminator، configureCallback، flush،
spi، i2c، aardvark، ni845x، device، instrhwinfo،
instrfind، getpinstatus، setDTR، setRTS، serialbreak،
writeAndRead.

## نام‌های ردشده (۲۳، بی‌سند و پین‌شده در تست)

VisaDev، visadevList، VISASTATUS، tcpClient، tcpServer،
udpPort، serialPort، serialportList، writeLine، readLine،
writeBinBlock، readBinBlock، configureterminator،
ConfigureTerminator، Flush، SPI، I2C، Aardvark، NI845x،
instrHwInfo، getPinStatus، setRts، setDtr — صورت‌های غلط از
نظر بزرگی/کوچکی حروف‌اند و در MATLAB مستند نیستند؛ غیبتشان
در تست نگهبان پین شده است. نام‌های نقطه‌دار و متد شیء
(obj.readline) نیز رد شدند چون به BUILTINS نمی‌رسند (D8).

## انحراف‌ها D1 تا D8

- D1: شیء ساختار است (InstrClass و InstrId و فیلدهای
  ویژگی)، نه handle؛ حالت در رجیستری با InstrId می‌ماند،
  پس کپی ساختار به همان حالت اشاره می‌کند ولی نشاندن
  مستقیم ویژگی (v.Terminator='CR') بر رجیستری اثر ندارد و
  NumBytesAvailable و NumBytesWritten عکس لحظهٔ ساخت/بازگشت
  تابع‌اند و زنده به‌روز نمی‌شوند.
- D2: نام read از پیش معنای دیگری دارد و dispatch ابزار روی
  آن نیست؛ خواندن باینری خام نام ندارد و فقط readline و
  readbinblock و writeread خواننده‌اند. fopen/fclose قدیمی
  و delete روی این شیءها نیز کار نمی‌کند. اصلاحش کار لاین
  سازگاری است.
- D3: سخت‌افزار و شبکهٔ واقعی نیست: هر اتصال حلقهٔ بازگشتی
  است (نوشته echo می‌شود و *IDN? پاسخ ثابت
  Taraz,LoopbackInstrument,686,1.0 می‌گیرد)، tcpclient به
  هیچ سروری وصل نمی‌شود و serialport هر نام پورتی را
  می‌پذیرد و visadevlist و serialportlist شیءهای ساخته‌شده
  را فهرست می‌کنند نه سخت‌افزار سیستم را.
- D4: صورت خروجی چند نام با MATLAB فرق دارد: writeline و
  write و writebinblock و flush و visatrigger و setDTR و
  setRTS و serialbreak مقدار عددی برمی‌گردانند (در MATLAB
  خروجی ندارند)، configureTerminator و configureCallback
  ساختار به‌روز برمی‌گردانند، visadevlist و serialportlist
  و خانوادهٔ find سلول‌اند نه جدول/آرایهٔ شیء، visastatus
  رشتهٔ 'open' است و instrhwinfo زیرمجموعهٔ ساختاری است.
- D5: callback فقط ثبت می‌شود و هرگز صدا زده نمی‌شود؛
  Timeout اجرا نمی‌شود و readline بی‌terminator بی‌درنگ
  خطای timeout می‌دهد و منتظر نمی‌ماند.
- D6: زیرمجموعهٔ واسط‌هاست: درایور IVI و icdevice و بلوک
  Simulink نیست، تجزیهٔ منبع VISA به GPIB/USB/TCPIP/ASRL/
  VXI/PXI و نام مستعار COM محدود است، spi و i2c و aardvark
  و ni845x و device حلقهٔ بازگشتی بی‌رجیسترند (writeAndRead
  همان داده را برمی‌گرداند) و tcpserver اتصال ورودی
  نمی‌پذیرد.
- D7: binblock فقط definite-length است و صورت نامعین #0
  پشتیبانی نمی‌شود؛ precision پیش‌فرض write و binblock
  برابر uint8 است؛ ByteOrder و Terminator فقط هنگام ساخت
  یا با configureTerminator عوض می‌شوند و terminator به
  LF و CR و CR/LF و یک نویسه یا عدد ۰ تا ۲۵۵ محدود است.
- D8 (مرز واقعی موتور): متد نقطه‌ای شیء (obj.readline) و
  نام‌های کلاسی به BUILTINS نمی‌رسند، رویداد و delete
  (serialportfind) مدل نشده و رجیستری در طول فرایند رشد
  می‌کند و پاک‌سازی خودکار ندارد.
