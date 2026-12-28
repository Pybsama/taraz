# گام ۸۱۴ — هستهٔ Datafeed Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

Datafeed Toolbox در PHASES-fa.md و DOCS-fa.md صفر بار
آمده و هرگز ساخته نشده بود. نامزدهای صادقانه ردشده:
MATLAB Coder و Simulink Compiler و DDS Blockset و
Simulink Check و Simulink Design Optimization چون
API اصلی‌شان نقطه‌دار است (coder.* و compiler.build.*
و dds.* و ModelAdvisor.* و sdo.*) و نام سادهٔ مستندشان
به هشت نمی‌رسد؛ Simscape Multibody با پنج نام سادهٔ
smimport و smexport و smwritevideo و smreadvideo و
smupdate کمتر از هشت است؛ Spreadsheet Link نیز
تابع‌هایش سمت اکسل (ML*) است و نام سادهٔ متلبی‌اش به
هشت نمی‌رسد. در برابر، از فهرست رسمی توابع Datafeed
Toolbox در MathWorks دست‌کم بیست‌وپنج نام سادهٔ مستند
شمرده شد و غیبت هر بیست‌وپنج نام پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۴۴۹
بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل
دقیقاً ۸ است). این گام هشت سازندهٔ هسته را می‌سازد و
هفده نام مستند دیگر غایب و در مانده‌اند و ساخته
نشدند: bloombergEMSX و emsx و haverdirect و xtrader
و wds و datascopeSelect و quandl و bpipe و blpsrv و
history و realtime و createOrder و createInstrument
و createNotifier و startUp و currencies و databases؛
چهار نام fetch و getdata و series و category از پیش
حاضر بودند و ساخته نشدند. قرارداد هر نام از مستندات
رسمی MathWorks خوانده شد: bloomberg و blp اتصال
Bloomberg Desktop می‌سازند؛
bloombergHypermedia(credentials) اتصال Hypermedia؛
fredrs اتصال REST به FRED؛ haver(path) اتصال پایگاه
محلی Haver Analytics؛ haverview(user,password) اتصال
ابری HaverView؛ datastreamws(user,password) اتصال
Datastream Web Services؛ cqg اتصال CQG می‌سازد.
موتور واقعی نیست: هیچ اتصالی به هیچ ارائه‌دهنده‌ای
برقرار نمی‌شود، هیچ داده‌ای گرفته نمی‌شود و هیچ
سفارشی ثبت نمی‌گردد و Connected و Fetched و Ordered
همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ واقعی حالت
و رجیستری درحافظه است: هر سازنده واقعاً در رجیستری
این فرایند ذخیره می‌شود (Stored یک و NumConnections
شمار اتصال‌های همان برچسب و NumProvider شمار همان
ارائه‌دهنده برای آن برچسب) و گذرواژه و کلید فقط با
طول و چک‌سام سنجیده می‌شوند و مقدارشان ذخیره نمی‌شود،
با Simulated یک. این مرز در D1 تا D8 ثبت است.
سیم‌کشی با glob خودکار ext_*.py در mr.py است؛ mr.py
دست نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۸۱۴ و ۱۸۱۴ و ۲۸۱۴) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس برچسب تازه و
گذرواژه و دو درگاه و پیشوند مسیر Haver تصادفی ساخته
شد و هر هشت سازنده با کد ارائه‌دهنده و طول و برگ و
عمق مسیر و چک‌سام و شمارهای رجیستری سنجیده شد؛ مرجع
فرم بستهٔ مستقل پایتون خالص است. نتیجه:
cases=270 elements=32400 mismatches=0
(پیش از ساخت هر ۸ نام غایب بود، پس ناهمخوانی
۳۲٬۴۰۰ به ۰ رسید). جریان مستند و شانزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۸)

bloomberg، blp، bloombergHypermedia، fredrs، haver،
haverview، datastreamws، cqg.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

bloombergs و blps و bloombergHypermedias و fredr و
havers و haverviews و datastreamw و cqgs و Bloomberg
و Fredrs و Haver و CQG؛ غیبتشان در تست نگهبان پین
شده است. نام‌های مستند ساخته‌نشده (هفده نام
bloombergEMSX و emsx و haverdirect و xtrader و wds و
datascopeSelect و quandl و bpipe و blpsrv و history
و realtime و createOrder و createInstrument و
createNotifier و startUp و currencies و databases)
در مانده می‌مانند و چهار نام fetch و getdata و
series و category از پیش حاضر بودند و ساخته نشدند.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار رجیستری است؛ شیء اتصال زنده
  برنمی‌گردد و Connected صفر است.
- D2: bloomberg و blp هیچ اتصال Bloomberg Desktop
  واقعی‌ای برقرار نمی‌کنند؛ Connected صفر است.
- D3: bloombergHypermedia فقط در رجیستری می‌نشیند
  و هیچ داده‌ای از Hypermedia گرفته نمی‌شود؛
  Fetched صفر است.
- D4: fredrs فقط در رجیستری می‌نشیند و هیچ سری
  FRED گرفته نمی‌شود؛ Fetched صفر است.
- D5: haver هیچ پایگاه محلی Haver Analytics
  نمی‌گشاید؛ Connected صفر است.
- D6: haverview و datastreamws هیچ اتصال ابری‌ای
  برقرار نمی‌کنند؛ Connected صفر است و گذرواژه
  ذخیره نمی‌شود.
- D7: cqg فقط در رجیستری می‌نشیند و هیچ سفارشی
  ثبت نمی‌شود؛ Ordered صفر است.
- D8 (مرز واقعی موتور): هفده نام مستند
  bloombergEMSX و emsx و haverdirect و xtrader و
  wds و datascopeSelect و quandl و bpipe و blpsrv و
  history و realtime و createOrder و
  createInstrument و createNotifier و startUp و
  currencies و databases ساخته نشدند و هیچ دادهٔ
  واقعی‌ای گرفته نمی‌شود؛ Fetched صفر است و هیچ‌یک
  شبیه‌سازی نشدند و صادقانه غایب‌اند.
