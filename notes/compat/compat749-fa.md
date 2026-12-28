# گام ۷۴۹ — سازگاری MATLAB Support Package for Arduino Hardware (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz746-fa.md در
ext_compat749.py رسیدگی شد: ۱۸ نام تازهٔ مستند رسمی
MathWorks (readRegister و writeRegister و writeSpeed
و readAngularPosition و writeAngularPosition و
lsm9ds1 و bno055 و apds9960 و hts221 و lps22hb و
readAcceleration و readAngularVelocity و
readMagneticField و readOrientation و
readTemperature و readHumidity و readPressure و
readProximity؛ غیبت هر ۱۸ پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۵۹۸۴ راستی‌آزمایی شد و جمع با
لاین‌های موازی در حرکت است) و ۴۷ override (۲۶ نام
گام ۷۴۶ روی رجیستری کناری، و ۲۱ نام عمومی device و
read و write و reset و start و stop و move و
release و flush و class و isa و isobject و
properties و methods و get و set و isvalid و eq و
ne و delete و copyobj با واگذاری به رفتار پیشین
برای ورودی غیرآردوینو)؛ ثبت با glob خودکار
ext_compat* پس از ext_fuzz746 و ext_compat745،
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
device با I2CAddress اجباری و Bus پیش‌فرض ۰ و
BitRate پیش‌فرض 100000 و readRegister و
writeRegister رجیستر I2C، shiftRegister با read و
write و reset و نبود read برای 74HC595، stepper با
move و release و dcmotor با start و stop، pidMotor
با writeSpeed و readSpeed و writeAngularPosition و
readAngularPosition، حسگرهای lsm9ds1 و bno055 و
apds9960 و hts221 و lps22hb، و ultrasonic سه‌پین و
چهارپین با OutputFormat. نام‌های gpsdev و mpu9250 و
mpu6050 و readColor و readGesture و
readCalibrationStatus و writeBytes و writeRead
ساخته نشدند و صادقانه غایب و در نگهبان پین‌اند و
نام‌های غلط‌حروف گام ۷۴۶ همچنان غایب و پین‌اند.

D1 بسته: class نام مستند هر شیء را می‌دهد (arduino و
servo و rotaryEncoder و مانند آن)، نحو متدی و get و
set و properties و methods و isa و isobject و eq و
ne و isvalid و copyobj مستقل و delete برقرار است و
روی آنتن و RF PCB و مقدار ساده به رفتار پیشین
واگذار می‌شود؛ شیء واقعی کلاس handle نیست و دسترسی
ویژگی پس از delete خطا نمی‌دهد و ویرایش تودرتوی
نسخهٔ copyobj بازگشت می‌خورد و هر دو سنجاق دارند و
class دستگاه device حدس برچسب‌خورده است. D2
نیمه‌بسته: رجیستری پورت شبیه‌سازی فقط SIM* و COM4
مستند مثال‌ها را می‌پذیرد و COM999 خطا می‌دهد و
حالت پین و مقدار دیجیتال و PWM و نواخت و میدان‌های
AnalogVoltages و I2CAddresses نگه داشته می‌شوند و
configurePin حالت PWM روی پین غیرPWM و AnalogInput
روی پین دیجیتال را رد می‌کند، ولی سخت‌افزار واقعی و
USB و WiFi و Bluetooth و وقفه و نویز نیست و پورت
واقعی دیگری چون COM6 نیز خطا می‌دهد و سنجاق دارد.
D3 نیمه‌بسته: ultrasonic سه‌پین و OutputFormat و
دما با مقیاس 343*sqrt((273.15+T)/293.15) (در ۲۰
درجه دقیقاً ۳۴۳ گام ۷۴۶؛ تقریب برچسب‌خورده) و
Timeout دارد و EchoTime صفر یعنی پژواک نیست و Inf
می‌دهد و پژواک بزرگ‌تر از Timeout نیز Inf است؛
پژواک واقعی سنجیده نمی‌شود و سنجاق ماند. D4
نیمه‌بسته: ShaftSpeed میدان شبیه‌سازی سرعت محور
است و readCount شمارش پایه به‌علاوهٔ حرکت
شبیه‌سازی ShaftSpeed*ElapsedTime*4*ppr/(2*pi) و
readSpeed دلتای Count با رمزگشایی X4 به‌علاوهٔ
ShaftSpeed می‌دهد؛ وقفهٔ واقعی نیست و انکودر ساکن
سرعت صفر دارد و سنجاق ماند و استقلال ShaftSpeed از
Count حدس برچسب‌خورده است. D5 بسته: write و read و
reset رجیستر شیفت روی شیء آردوینو کار می‌کند
(بیت‌های MSB-first و بردار نویسه‌ای و بایت اسکالر؛
write بردار [1 0 1 0 1 0 1 0] مقدار ۱۷۰ می‌نشاند و
read برای 74HC595 طبق سند خطا می‌دهد و انتساب Bits
مقدار را می‌سازد) و روی ورودی دیگر به رفتار پیشین
واگذار می‌شود؛ زمان‌بندی سریال و لچ واقعی نیست. D6
نیمه‌بسته: writePosition و playTone و
writeDigitalPin و writePWMDutyCycle و
writePWMVoltage و resetCount و writeSpeed و
writeAngularPosition در جملهٔ بی‌خروجی تهی
برمی‌گردانند و چیزی چاپ نمی‌کنند و nargout آن‌ها
صفر است، ولی با انتساب مقدار شبیه‌سازی (پهنای پالس
و دورهٔ موج و مانند آن) برمی‌گردانند تا سبد فازینگ
۷۴۶ نشکند و سنجاق ماند؛ playTone صدا نمی‌سازد. D7
نیمه‌بسته: move و release استپر (move صد گام روی
استپر دویست‌گام موقعیت ۱۰۰ و زاویهٔ ۱۸۰ می‌سازد) و
start و stop موتور DC و حسگر و writeSpeed و
readSpeed و writeAngularPosition و
readAngularPosition موتور PID با حلقهٔ بستهٔ
ایده‌آل شبیه‌سازی (سرعت واقعی برابر هدف) کار
می‌کند و move روی نقشهٔ اشغال به رفتار پیشین
واگذار می‌شود؛ درایور I2C و PWM و چرخش واقعی نیست و
واحد RPM سرعت و درجهٔ زاویهٔ PID و برق‌دارشدن
دوبارهٔ استپر با move پس از release حدس
برچسب‌خورده است. D8 نیمه‌بسته: device I2C با فایل
رجیستر ۲۵۶ بایتی شبیه‌سازی و readRegister و
writeRegister با precision و حسگرهای lsm9ds1 و
bno055 و apds9960 و hts221 و lps22hb با میدان‌های
Simulated* (جهت‌گیری BNO055 نرمال می‌شود) و
arduinosetup به صورت struct اطلاعات راه‌اندازی
شبیه‌سازی هست و scanI2CBus نشانی دستگاه و افزونه و
حسگر را می‌بیند؛ رابط راه‌اندازی و نصب میان‌افزار و
ESP32 و CAN و gpsdev و mpu9250 و readColor و
readGesture نیست و سنجاق دارد. حدس‌های برچسب‌خورده
در docstring فایل‌اند: رجیستری پورت شبیه‌سازی، نام
کلاس device، ترتیب بایت big-endian در precision
رجیستر، واحدهای PID، نشانی I2C نامشخص صفر برای
حسگرها جز lsm9ds1 مستند [0x6A,0x1C]، مقیاس دمای
سرعت صوت، استقلال ShaftSpeed، بازگشت مقدار
شبیه‌سازی با انتساب در توابع بی‌خروجی، برچسب پین
S<n> سرووی شیلد و کریر، و شکل struct خروجی read
حسگر. هیچ معنای ساختگی تمام‌بسته اعلام نشد.

۴ پین test_fuzz746 برداشته شد (D1 و D2 و D5 و D7) و
۴ پین ماند (D3 و D4 و D6 و D8)؛ آن نگهبان اکنون ۱۳
تست دارد. فازینگ خود گام: ۱۸۰ کیس و ۹٬۳۶۰ عنصر،
ناهمخوانی ۰، سه بذر ۷۴۹/۱۷۴۹/۲۷۴۹، در برابر مرجع
مستقل numpy و فرم بستهٔ کوانتش PWM و ADC و پالس
سروو و شمارش و سرعت انکودر با ShaftSpeed و فاصلهٔ
دمادار اولتراسونیک و بیت‌های رجیستر و زاویه و دورهٔ
استپر و رجیستر I2C و بردارهای حسگر و نرمال
کواترنیون؛ بازاجرای سبد ۷۴۶: ۲۷۰ کیس و ۶٬۴۸۰ عنصر،
ناهمخوانی ۰. نگهبان test_compat749: ۲۰ تست (۸
سنجاق مانده: پورت واقعی، پژواک واقعی، انکودر واقعی،
انتساب بی‌خروجی، رابط راه‌اندازی، دسترسی پس از
delete، ویرایش تودرتوی copyobj، برد ESP32) و
test_fuzz746: ۱۳ تست (۴ سنجاق). نگهبان‌های
test_compat745 و test_fuzz742 نیز سبز ماندند (۲۷
تست، ۱۰ سنجاق؛ فازینگ ۱۸۰ کیس و ۳٬۷۸۰ عنصر و ۲۷۰
کیس و ۵٬۱۳۰ عنصر، ناهمخوانی ۰) تا تداخل hookها و
overrideهای عمومی سنجیده شود.
