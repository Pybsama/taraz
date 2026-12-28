# گام ۸۱۷ — سازگاری Datafeed Toolbox (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz814-fa.md در
ext_compat817.py نیمه‌بسته شدند: ۸ نام تازهٔ مستند رسمی
MathWorks (bloombergEMSX و haverdirect و wds و
datascopeSelect و quandl و history و realtime و
createOrder، از هفده نام سادهٔ مستند ساخته‌نشدهٔ
کاتالوگ گام ۸۱۴؛ غیبت هر هفده نام پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۶۴۴۹ راستی‌آزمایی شد و جمع با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۸
است) و ۸ override (هر ۸ نام گام ۸۱۴)؛ ثبت با glob
خودکار ext_compat* پس از ext_fuzz814، mr.py دست نخورد
و وابستگی تازه‌ای افزوده نشد. سبد فازینگ گام ۸۱۴ عیناً
حفظ شد و در بازاجرا ۲۷۰ کیس و ۳۲٬۴۰۰ عنصر و
ناهمخوانی ۰ داد؛ فقط رفتار واقعیِ قابل‌سنجش و
میدان‌های صادقانه افزوده شد. هیچ اتصالی به هیچ
ارائه‌دهنده‌ای برقرار نشد، هیچ داده‌ای گرفته نشد و
هیچ سفارشی ثبت نگردید و هیچ موفقیتی جعل نشد:
Connected و Fetched و Ordered و Created و Subscribed
همیشه صفرند. هستهٔ واقعی رجیستری سازگاری درحافظه است:
نشاندن‌ها واقعاً در آن ذخیره می‌شوند (Stored یک و
NumCompatSettings شمار همان برچسب و
TotalNumConnections جمع NumConnections اصلی و آن شمار)
و history و realtime همان رجیستری را می‌خوانند
(HasCompatConn و NumCompatSettings)، با Simulated یک.
گذرواژه و کلید و اعتبارنامه نه در میدان خروجی می‌آیند
و نه در رجیستری سازگاری ذخیره می‌شوند؛ فقط طولشان
(SecretLength و ApiKeyLength و CredentialLength) و
چک‌سام سنجیده می‌شود و کلید رجیستری سازگاری برای
fredrs و bloombergHypermedia و quandl چک‌سام است، نه
خود مقدار محرمانه (کلید رجیستری اصلی گام ۸۱۴ برای حفظ
سبدش دست‌نخورده ماند).

D1 نیمه‌بسته: هر ۸ نام گام ۸۱۴ میدان Message علت
انجام‌نشدن و متن واقعی برچسب یا کاربر یا مسیر یا وجود
واقعی روی دیسک یا طول مقدار محرمانه دارند (Label و
User و Path و PathExists و SecretLength و
ApiKeyLength و CredentialLength)؛ تک‌خروجی‌ها همچنان
ساختار رجیستری‌اند نه اشیای اتصال زنده و Connected
صفر ماند و سنجاق ماند. D2 نیمه‌بسته: bloomberg و blp
متن واقعی Label و نشاندن در رجیستری سازگاری را دارند؛
هیچ اتصال Bloomberg Desktop واقعی‌ای برقرار نمی‌شود و
Connected صفر ماند و سنجاق ماند. D3 نیمه‌بسته:
bloombergHypermedia میدان Message و CredentialLength و
نشاندن چک‌سام‌کلید در رجیستری سازگاری را دارد و متن
اعتبارنامه در خروجی نیست؛ هیچ داده‌ای از Hypermedia
گرفته نمی‌شود و Fetched صفر ماند و سنجاق ماند. D4
نیمه‌بسته: fredrs میدان Message و ApiKeyLength و
نشاندن چک‌سام‌کلید در رجیستری سازگاری را دارد و متن
کلید در خروجی نیست؛ هیچ سری FRED گرفته نمی‌شود و
Fetched صفر ماند و سنجاق ماند. D5 نیمه‌بسته: haver
متن واقعی Path و وجود واقعی آن روی دیسک (PathExists)
و نشاندن در رجیستری سازگاری را دارد؛ هیچ پایگاه محلی
Haver Analytics گشوده نمی‌شود و Connected صفر ماند و
سنجاق ماند. D6 نیمه‌بسته: haverview و datastreamws
متن واقعی User و SecretLength و نشاندن در رجیستری
سازگاری را دارند و گذرواژه در خروجی و رجیستری سازگاری
نیست؛ هیچ اتصال ابری‌ای برقرار نمی‌شود و Connected
صفر ماند و سنجاق ماند. D7 نیمه‌بسته: cqg متن واقعی
Label و نشاندن در رجیستری سازگاری را دارد و
createOrder تازه قصد سفارش را واقعاً در همان رجیستری
می‌نشاند؛ هیچ سفارشی ثبت نمی‌شود و Ordered و Created
صفر ماندند و سنجاق ماند. D8 نیمه‌بسته: هشت نام سادهٔ
مستند مانده ساخته شد و نشاننده‌های تازه واقعاً در
رجیستری سازگاری می‌نشینند و history و realtime همان
رجیستری را می‌خوانند؛ نه نام مستند دیگر (emsx و
xtrader و bpipe و blpsrv و createInstrument و
createNotifier و startUp و currencies و databases) در
ماندهٔ برچسب‌خورده ماندند و ساخته نشدند و هیچ دادهٔ
واقعی‌ای گرفته نمی‌شود و Connected و Fetched و
Ordered صفر ماندند و سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: قرارداد
آرگومان هر هشت نام تازه (در مستندات رسمی
bloombergEMSX و haverdirect و wds و datascopeSelect و
quandl سازندهٔ اتصال‌اند و history و realtime و
createOrder روش‌های شیء اتصال با آرگومان نخست شیء
اتصال؛ این‌جا متن برچسب اتصال و شیء نقطه‌داری
شبیه‌سازی نشد؛ bloombergEMSX برچسب و درگاه اختیاری و
haverdirect مسیر و wds و datascopeSelect کاربر و
گذرواژه و quandl کلید و history و realtime و
createOrder برچسب و نماد می‌گیرند)، و میدان‌های
شبیه‌سازی Message و Label و User و Path و PathExists و
SecretLength و ApiKeyLength و CredentialLength و
HasCompatConn و NumCompatSettings و
TotalNumConnections و Security و SecurityLength و
Created و Subscribed. هیچ معنای ساختگی تمام‌بسته اعلام
نشد و هیچ D تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند.

هیچ پین test_fuzz814 برداشته نشد (هر ۸ پین D1 تا D8
ماند، چون هیچ‌یک موفقیت غیرمنتظره نداد و صفرهای
صادقانهٔ گام ۸۱۴ دست‌نخورده ماندند)؛ آن نگهبان
همچنان ۱۳ تست دارد و فایلش دست نخورد. فازینگ خود
گام: ۱۸۰ کیس و ۵۱٬۳۰۰ عنصر، ناهمخوانی ۰، سه بذر ۸۱۷
و ۱۸۱۷ و ۲۸۱۷، در برابر مرجع تحلیلی مستقل متن‌های
واقعی و وجود واقعی روی دیسک و شمارهای رجیستری
سازگاری و چک‌سام و صفرهای Connected و Fetched و
Ordered و Created و Subscribed؛ بازاجرای سبد ۸۱۴:
۲۷۰ کیس و ۳۲٬۴۰۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat817: ۲۱ تست (۱۳ سبز و ۸ سنجاق
مانده: شکل تک‌خروجی، اتصال Bloomberg Desktop، گرفتن
Hypermedia، گرفتن FRED، پایگاه محلی Haver، اتصال‌های
ابری، سفارش CQG، مانده و مرز موتور) و test_fuzz814:
۱۳ تست (۵ سبز و ۸ سنجاق)؛ مجموع هر دو ۳۴ تست با ۱۸
سبز و ۱۶ سنجاق.
