# گام ۷۴۶ — هستهٔ MATLAB Support Package for Arduino Hardware (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها سنجیده شدند: DSP System Toolbox APIاش سراسر
نقطه‌دار است (dsp.* که به BUILTINS نمی‌رسد) و نام سادهٔ
مستند غایبش کمتر از بیست است و Datafeed و Trading و
ThingSpeak نام سادهٔ مستند غایبشان به‌ترتیب حدود ۱۱ و ۹
و ۱۱ است و به دادهٔ بیرونی و ابر وابسته‌اند و Stateflow
و Simulink PLC Coder و HDL Verifier و Motor Control
Blockset و Powertrain Blockset نام سادهٔ مستند غایبشان
کمتر از بیست است (صورت‌های sf و plcsetup و
filProgramFPGA و mcb و autolib) و Spreadsheet Link
هجده نام ML* دارد و به Excel و COM وابسته است و
MATLAB Report Generator APIاش نقطه‌دار است
(mlreportgen.*)؛ هر هشت رد شدند و بستهٔ پشتیبانی
آردوینو برگزیده شد که در هیچ فاز پیشین فازینگ نشده بود.
غیبت هر ۲۶ نام زیر پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۵۹۵۴ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۲۶
است). قرارداد هر نام از صفحه‌های رسمی MathWorks
آردوینو خوانده شد: arduino('COM4','Uno') با
AvailablePins ‏{'D2-D13','A0-A5'} و AvailablePWMPins
‏{'D3','D5-D6','D9-D11'} و AvailableAnalogPins
‏{'A0-A5'} و AvailableI2CBusIDs ‏[0] و Libraries
‏{'I2C','RotaryEncoder','SPI','Servo','ShiftRegister',
'Ultrasonic'} و servo با MinPulseDuration پیش‌فرض
‏5.44e-4 و MaxPulseDuration پیش‌فرض 2.4e-3 و
writePosition میان ۰ و ۱ و rotaryEncoder(a,'D2','D3',ppr)
با readCount و readSpeed و resetCount و shiftRegister
با مدل‌های 74HC165 و 74HC595 و 74HC164 و
stepper(shield,1,200) با StepsPerRevolution و RPM و
StepType پیش‌فرض 'Single' و listArduinoLibraries با نه
کتابخانهٔ مثال مستند و addon شیلد Adafruit/MotorShieldV2
با نشانی I2C ‏0x60. موتور واقعی آردوینو نیست: برد
شبیه‌سازی‌شدهٔ struct با هستهٔ تحلیلی رفتاری است (کوانتش
ADC ده‌بیتی Uno و دوازده‌بیتی Due و PWM هشت‌بیتی، پالس
سروو خطی میان دو کران مستند، سرعت انکودر X4 از شمارش و
زمان شبیه‌سازی، فاصلهٔ اولتراسونیک از زمان پژواک با
سرعت صوت ۳۴۳، زاویه و دورهٔ گام استپر، بیت‌های
MSB-first رجیستر شیفت) و هیچ سخت‌افزاری در کار نیست؛
این مرز در D1 تا D8 ثبت است و هیچ عددی ساخته نشد.
نام‌های موجود device و read و write و reset و start و
stop و move و release از آنِ جعبه‌ابزارهای دیگرند و
override نشدند. سیم‌کشی با glob خودکار ext_*.py در
mr.py است؛ mr.py دست نخورد و وابستگی تازه‌ای افزوده
نشد.

فازینگ سه‌بذری (بذرهای ۷۴۶ و ۱۷۴۶ و ۲۷۴۶) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس چرخهٔ وظیفه و
ولتاژ PWM و ولتاژ آنالوگ و موقعیت و کران‌های پالس سروو
و ppr و شمارش پایه و دلتا و زمان انکودر و زمان پژواک و
گام بر دور و RPM استپر و مقدار رجیستر شیفت و سرعت موتور
DC و مقدار دیجیتال و بسامد نواخت تصادفی ساخته شد و
خروجی کوانتیدهٔ PWM و ADC و پالس و سرعت زاویه‌ای و
فاصله و بیت‌ها و PWMValue و StepAngle و StepPeriod و
دورهٔ نواخت و هویت‌های pulse-Min=pos*(Max-Min) و
StepAngle*sprev=360 سنجیده شد؛ مرجع کوانتش با numpy
مستقل از پیاده‌سازی است. نتیجه:
cases=270 elements=6480 mismatches=0
(پیش از ساخت هر ۲۶ نام غایب بود، پس ناهمخوانی ۶٬۴۸۰
به ۰ رسید). پیش‌فرض‌های مستند Uno و سروو و جریان
مستند پین و سروو و انکودر و شیلد و ده خطای اعتبارسنجی
نیز اجرا شد. تست نگهبان ۱۳ تست دارد: ۵ سبز و ۸
expectedFailure برای D1 تا D8. نگهبان گام ۷۴۲ نیز پس
از این فایل سبز ماند (۱۳ تست، ناهمخوانی ۰ از ۵٬۱۳۰).

## نام‌های افزوده (۲۶)

arduino، configurePin، readDigitalPin،
writeDigitalPin، readVoltage، writePWMDutyCycle،
writePWMVoltage، playTone، scanI2CBus، servo،
writePosition، readPosition، rotaryEncoder،
readCount، readSpeed، resetCount، ultrasonic،
readDistance، shiftRegister، addon، dcmotor،
stepper، motorCarrier، pidMotor،
listArduinoLibraries، arduinosetup.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

Arduino و Servo و Ultrasonic و RotaryEncoder و
ShiftRegister و readvoltage و writedigitalpin و
configurepin و playtone و scanI2Cbus و DCMotor و
Stepper؛ غیبتشان در تست نگهبان پین شده است. نام‌های
مستند ساخته‌نشده (device و read و write و reset و
start و stop و move و release و مانند آن‌ها، که نام‌های
موجود جعبه‌ابزارهای دیگرند) در مانده می‌مانند و در D5
و D7 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: اشیاء struct‌اند نه کلاس‌های handle مستند؛
  class نام arduino را نمی‌دهد و نحو متدی و اتصال
  USB و WiFi و Bluetooth و بارگذاری میان‌افزار روی برد
  واقعی نیست و arduino() برد شبیه‌سازی‌شده می‌سازد.
- D2: سخت‌افزار واقعی نیست؛ arduino('COM999','Uno')
  خطا نمی‌دهد و readVoltage از میدان شبیه‌سازی
  AnalogVoltages با کوانتش ADC می‌خواند، نه از پین
  واقعی و نویز و حالت‌های مرجع آنالوگ و وقفه‌ها نیست.
- D3: readDistance پژواک واقعی نمی‌سنجد؛ از میدان
  شبیه‌سازی EchoTime با سرعت صوت ثابت ۳۴۳ حساب
  می‌شود و EchoTime صفر Inf می‌دهد و دما و مهلت زمانی
  و ماشهٔ واقعی نیست.
- D4: انکودر وقفهٔ واقعی ندارد؛ readSpeed از دلتای
  شمارش شبیه‌سازی (Count منهای پایهٔ resetCount) و
  ElapsedTime با رمزگشایی X4 حساب می‌شود و ppr لازم
  است و زمان سپری‌شدهٔ readCount شبیه‌سازی است.
- D5: write و read و reset رجیستر شیفت نام‌های موجود
  جعبه‌ابزارهای دیگرند و override نشدند؛ مقدار فقط با
  نام-مقدار افزونهٔ Value و بیت‌های MSB-first ثبت
  می‌شود و زمان‌بندی سریال و لچ واقعی نیست.
- D6: writePosition و playTone و writeDigitalPin
  مستند خروجی ندارند ولی اینجا پهنای پالس و دورهٔ موج
  و مقدار نوشته‌شده برمی‌گردانند و playTone صدایی
  نمی‌سازد و حالت‌های configurePin زیرمجموعه است.
- D7: addon و dcmotor و stepper و motorCarrier و
  pidMotor درایور I2C و PWM واقعی ندارند و move و
  start و stop نام‌های موجود دیگرند و حلقهٔ بستهٔ PID
  و چرخش واقعی استپر و موتور DC شبیه‌سازی نشدند.
- D8 (مرز واقعی موتور): arduinosetup رابط راه‌اندازی
  و نصب درایور و میان‌افزار ندارد و ۱ برمی‌گرداند و
  scanI2CBus رجیستری شبیه‌سازی است و فهرست کتابخانه‌ها
  ایستاست و ESP32 و CAN و APDS9960 و BNO055 و حسگرهای
  IMU و محیطی نیست؛ هیچ‌یک شبیه‌سازی نشدند و صادقانه
  غایب‌اند.
