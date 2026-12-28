# گام ۷۷۸ — هستهٔ MATLAB Unit Testing (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزد نخست دستور سنجیده شد و پیوت لازم نشد:
خانوادهٔ MATLAB Unit Testing پیش‌تر در هیچ
fuzz*-fa.md یا compat*-fa.md فاز نشده بود (grep
سرخط‌ها؛ اشاره‌های incidental به unittest پایتون در
چند گزارش قدیمی خانواده نیست). نامزدهای بعدی یا
نقطه‌دارند و صادقانه رد شدند (Simulink Test با
sltest.* و DDS Blockset با dds.* و بخش اصلی
MATLAB Report Generator با mlreportgen.*) یا پیش‌تر
فاز شده‌اند (Data Acquisition Toolbox گام ۶۹۰،
Instrument Control Toolbox گام ۶۸۶، Vehicle Network
Toolbox گام ۵۵۸، ROS Toolbox گام ۶۹۸). در خود
خانواده، کلاس‌ها نقطه‌دارند (matlab.unittest.TestCase
و TestSuite و TestRunner و constraints و plugins و
selectors و fixtures و matlab.perftest.* و
matlab.mock.*) و غایب می‌مانند؛ اما نام‌های سادهٔ
مستند فراوان‌اند: functiontests و testsuite و
testrunner و runperf و حدود ۲۵ روش صلاحیت‌سنجی برای
هر یک از چهار نوع verify و assume و assert و
fatalAssert (جدول رسمی MathWorks). بخشی پیش‌تر در
ext_phase627 آمده بود (verifyEqual و verifyTrue و
runtests و مانند آن، با دو نام نادرست
verifyGreaterThanOrEqualTo و
verifyLessThanOrEqualTo که صورت مستندشان ...OrEqual
است و این گام صورت درست را افزود). غیبت هر ۲۴ نام
زیر پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی
شد (جمع کل هنگام بررسی ۶۲۷۵ بود و با لاین‌های
موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۲۴ است).
قرارداد هر نام از صفحه‌های رسمی MathWorks خوانده
شد: functiontests از سلول دستگیره‌های تابع محلی
(نام تست با test آغاز یا پایان می‌یابد و setup و
teardown فیکسچرند)، testsuite و testrunner و
runperf (گرم‌کردن ۵ بار و ۴ تا ۲۵۶ اندازه‌گیری در
چارچوب عملکرد)، و صلاحیت‌ها با معنای مستندشان
(verify شکست را ثبت می‌کند و ادامه می‌دهد، assume
تست را فیلتر می‌کند، assert تست جاری و fatalAssert
نشست را می‌ایستاند). چارچوب واقعی نیست: هیچ فایل
تستی کشف و هیچ تستی اجرا و هیچ زمانی اندازه‌گیری
نمی‌شود و Ran و Measured همیشه صفرند و هیچ موفقیتی
جعل نشد؛ هستهٔ تحلیلی درحافظه است (شمارش تست و
فیکسچر از نام‌ها، ساختار تحلیلی suite و runner و
runperf، و صلاحیت‌های مستقل با قرارداد موجود
phase627: verify و assume خروجی [ok, msg] می‌دهند و
assert و fatalAssert هنگام شکست خطا می‌اندازند، بی
آرگومان نخست testCase). این مرز در D1 تا D8 ثبت
است. سیم‌کشی با glob خودکار ext_*.py در mr.py است؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۷۸ و ۱۷۷۸ و ۲۷۷۸) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس نام تست و
پروژه و دو مقدار و کران پایین و بالا و شمار خواسته
و کلاس و شناسهٔ هشدار و آستانه و الگوی منظم تصادفی
ساخته شد و شمار تست و فیکسچر و طول نام functiontests
و testsuite و testrunner و برنامهٔ runperf و نتیجهٔ
پانزده صلاحیت و تهی یا ناتهی بودن پیام شکست و پنج
assert و fatalAssert گذرنده سنجیده شد؛ مرجع فرم
بستهٔ مستقل است. نتیجه:
cases=270 elements=12150 mismatches=0
(پیش از ساخت هر ۲۴ نام غایب بود، پس ناهمخوانی
۱۲٬۱۵۰ به ۰ رسید). جریان مستند چارچوب و سیزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۲۴)

functiontests، testsuite، testrunner، runperf،
verifyNotEqual، verifyLessThanOrEqual،
verifyGreaterThanOrEqual، verifyNumElements،
verifyInstanceOf، verifyWarning، verifyWarningFree،
verifyReturnsTrue، verifyThat، verifyFail،
verifyMatches، verifySameHandle،
verifyNotSameHandle، assertTrue، assertFalse،
assertNotEqual، assumeEqual، assumeTrue،
fatalAssertEqual، fatalAssertTrue.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

FunctionTests و testSuite و testRunner و runPerf و
verifyNotequal و verifyLESSTHANOREQUAL و asserttrue
و assumeequal و fatalassertequal و verifywarningfree
و verifyMatch و testSuites؛ غیبتشان در تست نگهبان
پین شده است. نام‌های مستند ساخته‌نشده (API نقطه‌دار
matlab.unittest.* و matlab.perftest.* و
matlab.mock.* و localfunctions و باقی صلاحیت‌های
assert و assume و fatalAssert) در مانده می‌مانند و
در D5 و D6 و D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: صلاحیت‌ها آرگومان نخست testCase نمی‌گیرند و
  شکست روی هیچ شیء نتیجه‌ای ثبت نمی‌شود؛ verify و
  assume فقط [ok, msg] برمی‌گردانند.
- D2: functiontests و testsuite آرایهٔ واقعی Test
  با خاصیت Name نمی‌سازند و هیچ فایل تستی کشف
  نمی‌شود؛ ساختار تحلیلی شمارش است و Ran صفر است.
- D3: runperf هیچ زمانی اندازه‌گیری نمی‌کند و
  Measured همیشه صفر است؛ اعداد ۵ و ۴ و ۲۵۶ فقط
  برنامهٔ مستند چارچوب عملکردند.
- D4: شکست assume تست را فیلتر و بدنه‌اش را متوقف
  نمی‌کند و اجرا ادامه می‌یابد؛ assert و
  fatalAssert هر دو یکسان خطا می‌اندازند و نشست
  واقعاً نمی‌ایستد.
- D5: verifyThat شیء قید matlab.unittest.constraints.*
  نمی‌گیرد؛ فقط دستگیرهٔ گزاره پذیرفته است.
- D6: localfunctions نیست، پس گردش‌کار مستند
  functiontests(localfunctions) ممکن نیست و سلول
  نام یا دستگیره باید صریح داده شود.
- D7: آرگومان تشخیص (diagnostic) صلاحیت‌ها و
  پلاگین‌های testrunner نیستند؛ NumPlugins همیشه
  صفر است و verifyWarning فقط شناسهٔ lastwarn را
  می‌سنجد.
- D8 (مرز واقعی موتور): API نقطه‌دار
  matlab.unittest.TestSuite.fromFile و
  matlab.unittest.TestCase و matlab.perftest.* و
  matlab.mock.* نیست؛ هیچ‌یک شبیه‌سازی نشدند و
  صادقانه غایب‌اند.
