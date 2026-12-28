# گام ۷۸۱ — سازگاری MATLAB Unit Testing متلب (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz778-fa.md در
ext_compat781.py رسیدگی شد: ۴۱ نام تازهٔ مستند رسمی
MathWorks (localfunctions و ۴۰ همتای assume و assert و
fatalAssert برای سیزده پایهٔ verify گام ۷۷۸ و False که
غایب بودند — assume چهارده، assert دوازده، fatalAssert
چهارده؛ غیبت هر ۴۱ پیش از ساخت در برابر mr.BUILTINS با
جمع کل ۶۳۰۱ راستی‌آزمایی شد و جمع با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۴۱ است) و ۲۴ override
(هر ۲۴ نام گام ۷۷۸)؛ ثبت با glob خودکار ext_compat* پس از
ext_fuzz778، mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.
سبد فازینگ گام ۷۷۸ عیناً حفظ شد و در بازاجرا ۲۷۰ کیس و
۱۲٬۱۵۰ عنصر و ناهمخوانی ۰ داد؛ فقط رفتار واقعیِ قابل‌سنجش
و میدان‌های صادقانه افزوده شد. ارزیابی هر صلاحیت از همتای
verify خودش می‌آید تا معنای چهار نوع یکی بماند: verify و
assume خروجی [ok, msg] می‌دهند و assert و fatalAssert
هنگام شکست خطا می‌اندازند. هیچ موفقیتی جعل نشد: Ran و
Measured همیشه صفرند.

D1 نیمه‌بسته: صلاحیت‌ها آرگومان نخست testCase ساختاری
می‌پذیرند و نتیجه را واقعاً روی همان ساختار ثبت می‌کنند
(NumQualifications و Passed و Failed و Incomplete و
LastOk و LastKind و LastDiagnostic؛ شکست assume در
Incomplete می‌نشیند نه Failed) و شمار نشست در testrunner
دیده می‌شود؛ شیء واقعی matlab.unittest.TestCase و
TestResult نیست و سنجاق ماند. D2 نیمه‌بسته: functiontests
میدان Name و TestNames و FixtureNames و SetupCount و
TeardownCount و Discovered و Executed صفر دارد و testsuite
میدان Name و NumExistingSources و AllSourcesExist و
Discovered و Executed صفر دارد؛ آرایهٔ واقعی Test و کشف
فایل تست نیست و Ran صفر ماند و سنجاق ماند. D3 نیمه‌بسته:
runperf میدان‌های صادقانهٔ MeasuredSeconds و
ActualWarmupRuns و ActualMeasurements صفر و
ClockResolutionSeconds واقعی ساعت perf_counter و
TimingMethod برابر none دارد؛ هیچ زمانی اندازه‌گیری
نمی‌شود و Measured و Ran صفر ماندند و سنجاق ماند. D4
نیمه‌بسته: شکست assume در شمار Incomplete نشست و testCase
ثبت می‌شود و assert و fatalAssert در شمار جدا و
FatalAssertTrips ثبت می‌شوند؛ بدنهٔ تست فیلتر و متوقف
نمی‌شود و نشست واقعاً نمی‌ایستد و سنجاق ماند. D5
نیمه‌بسته: verifyThat و همتایانش قید متنی با کران صریح
(IsGreaterThan و IsLessThan و IsEqualTo و IsOfClass با
آرگومان سوم) و قید بی‌کران (IsTrue و IsFalse و IsEmpty) و
ساختار قید با میدان‌های Constraint و Bound می‌پذیرند؛ شیء
قید matlab.unittest.constraints.* نیست و صورت متنی
بی‌کران IsGreaterThan همچنان خطاست و سنجاق ماند. D6
نیمه‌بسته: localfunctions سلول دستگیرهٔ توابع کاربر
ثبت‌شده در مفسر را برمی‌گرداند و گردش‌کار مستند
functiontests(localfunctions) ممکن شد؛ دامنه‌اش توابع
ثبت‌شدهٔ نشست است نه فقط توابع محلی فایل جاری و سنجاق
ماند. D7 نیمه‌بسته: آرگومان تشخیص متنی پایانی صلاحیت‌ها
پذیرفته می‌شود و هنگام شکست به پیام افزوده و در نشست و
testCase ثبت می‌شود و testrunner پلاگین‌های داده‌شده را
می‌شمارد (NumPlugins و PluginNames) با PluginExecuted
صفر؛ پلاگین واقعی اجرا نمی‌شود و سنجاق ماند. D8
نیمه‌بسته: چهل همتای assume و assert و fatalAssert و
localfunctions ساخته شد؛ نحو نقطه‌دار
matlab.unittest.TestSuite.fromFile و
matlab.unittest.TestCase و matlab.perftest.* و
matlab.mock.* نیست و سنجاق ماند. حدس‌های برچسب‌خورده در
docstring فایل‌اند: ساختار testCase به جای شیء TestCase و
شمارش Passed و Failed و Incomplete روی آن، تشخیص testCase
از شمار آرگومان و نوع ورودی نخست، سلول Name به جای خاصیت
Name آرایهٔ Test، صورت متنی و ساختاری قید verifyThat به
جای شیء قید، دامنهٔ localfunctions برابر توابع ثبت‌شدهٔ
نشست، شمارش پلاگین testrunner از آرگومان‌های پس از mode،
و میدان‌های شبیه‌سازی Discovered و Executed و
NumExistingSources و AllSourcesExist و MeasuredSeconds و
ActualWarmupRuns و ActualMeasurements و
ClockResolutionSeconds و TimingMethod و PluginNames و
PluginExecuted و شمارهای نشست. هیچ معنای ساختگی
تمام‌بسته اعلام نشد.

۴ پین test_fuzz778 برداشته شد (D1 ثبت روی testCase و D2
سلول Name و D6 localfunctions و D7 آرگومان تشخیص، چون
رفتار تازه واقعاً برآورده‌شان می‌کند) و ۴ پین ماند (D3 و
D4 و D5 و D8)؛ آن نگهبان اکنون ۹ تست دارد. فازینگ خود
گام: ۱۸۰ کیس و ۶٬۱۲۰ عنصر، ناهمخوانی ۰، سه بذر ۷۸۱ و
۱۷۸۱ و ۲۷۸۱، در برابر مرجع مستقل شمارش تست و فیکسچر و
طول Name و شمار پلاگین و صفرهای Ran و Measured و نتیجهٔ
همتایان تازه و ثبت روی testCase و پیام تشخیص؛ بازاجرای
سبد ۷۷۸: ۲۷۰ کیس و ۱۲٬۱۵۰ عنصر، ناهمخوانی ۰. نگهبان
test_compat781: ۲۱ تست (۸ سنجاق مانده: شیء واقعی
TestCase، آرایهٔ واقعی Test، اندازه‌گیری واقعی، فیلتر
assume، شیء قید، دامنهٔ فایلی localfunctions، اجرای
پلاگین، رابط نقطه‌دار matlab.unittest.*) و
test_fuzz778: ۹ تست (۴ سنجاق)؛ مجموع هر دو ۳۰ تست سبز با
۱۲ سنجاق، و بازاجرای دوم نیز همان نتیجه را داد.
