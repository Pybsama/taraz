# گام ۸۲۱ — سازگاری Financial Instruments Toolbox (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz818-fa.md در
ext_compat821.py نیمه‌بسته شدند: ۸ نام تازهٔ مستند رسمی
MathWorks (instasian و instbarrier و instswaption و
instadd و instfind و instselect و intenvset و
intenvget، از بیست‌ویک نام سادهٔ مستند ساخته‌نشدهٔ
کاتالوگ گام ۸۱۸؛ غیبت هر بیست‌ویک نام پیش از ساخت در
برابر mr.BUILTINS با جمع کل ۶۴۸۱ راستی‌آزمایی شد و جمع
با لاین‌های موازی در حرکت است — هنگام بازاجرا ۶۴۹۷ بود
و لاین موازی ext_fuzz822 نیز حاضر است؛ افزودهٔ این
فایل دقیقاً ۸ است) و ۸ override (هر ۸ نام گام ۸۱۸)؛
ثبت با glob خودکار ext_compat* پس از ext_fuzz818،
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد. منابع
رسمی هر هشت نام تازه (خوانده‌شده ۲۰۲۶-۱۲-۲۸):
https://nl.mathworks.com/help/fininst/portfolio-management.html
(سازنده‌های instasian و instbarrier و instswaption و
کارکرد instadd و instfind و instselect)؛
https://nl.mathworks.com/help/fininst/instasian.html و
https://au.mathworks.com/help/fininst/instbarrier.html و
https://www.mathworks.com/help/releases/R2022a/fininst/instswaption.html و
https://www.mathworks.com/help/releases/R2022a/fininst/instadd.html و
https://www.mathworks.com/help/releases/R2022a/fininst/intenvset.html
(قرارداد آرگومان‌ها)؛ و
https://se.mathworks.com/help/fininst/modeling-the-interest-rate-term-structure.html
(intenvset سازنده و intenvget خوانندهٔ RateSpec).
سبد فازینگ گام ۸۱۸ عیناً حفظ شد و در بازاجرا ۲۷۰ کیس
و ۳۲٬۴۰۰ عنصر و ناهمخوانی ۰ داد؛ فقط رفتار واقعیِ
قابل‌سنجش و میدان‌های صادقانه افزوده شد. هیچ قیمتی
محاسبه نشد، هیچ حساسیتی گرفته نشد و هیچ پوششی ساخته
نگردید و هیچ موفقیتی جعل نشد: Priced و Hedged همیشه
صفرند. هستهٔ واقعی رجیستری سازگاری و محیط درحافظه
است: نشاندن‌ها واقعاً در آن‌ها ذخیره می‌شوند (Stored
یک و NumCompatSettings شمار همان جفت تاریخ و
TotalNumInstruments جمع NumInstruments اصلی و آن
شمار و NumEnvSettings شمار ویژگی‌های محیط) و instfind
و instselect و intenvget همان رجیستری‌ها را می‌خوانند
(HasCompatInst و Found و NumSelected و HasEnv و
Value)، با Simulated یک.

D1 نیمه‌بسته: هر ۸ نام گام ۸۱۸ میدان Message علت
انجام‌نشدن و Kind متن واقعی نوع مستند (Bond و CBond
و Cap و Floor و Fixed و Float و Swap و CashFlow) و
شمارهای رجیستری سازگاری دارند؛ تک‌خروجی‌ها همچنان
ساختار رجیستری‌اند نه ساختار InstSet مستند با FinObj
و IndexTable و Type و Priced صفر ماند و سنجاق ماند.
D2 نیمه‌بسته: instbond میدان CouponRate واقعیِ ورودی
و نشاندن در رجیستری سازگاری را دارد؛ هیچ قیمت Bond از
intenvprice یا bondbyzero گرفته نمی‌شود و Priced صفر
ماند و سنجاق ماند. D3 نیمه‌بسته: instcbond میدان
ConvRatio واقعیِ ورودی و نشاندن سازگاری را دارد؛
قیمت‌گذاری با تبدیل انجام نمی‌شود و Priced صفر ماند
و سنجاق ماند. D4 نیمه‌بسته: instcap و instfloor
میدان Strike واقعیِ ورودی و نشاندن سازگاری را دارند؛
از درخت نرخ قیمت نمی‌گیرند و Priced صفر ماند و سنجاق
ماند. D5 نیمه‌بسته: instfixed میدان CouponRate و
instfloat میدان SpreadBps واقعیِ ورودی و نشاندن
سازگاری را دارند؛ با منحنی صفر قیمت نمی‌گیرند و
Priced صفر ماند و سنجاق ماند. D6 نیمه‌بسته: instswap
میدان LegRate واقعیِ ورودی و نشاندن سازگاری را دارد؛
حساسیت و پوشش ریسک ندارد و Hedged صفر ماند و سنجاق
ماند. D7 نیمه‌بسته: instcf میدان‌های NumCashFlows و
TotalAmount واقعیِ ورودی و نشاندن سازگاری را دارد؛
جریان‌ها تنزیل نمی‌شوند و Priced صفر ماند و سنجاق
ماند. D8 نیمه‌بسته: هشت نام سادهٔ مستند مانده ساخته
شد و نشاننده‌های تازه واقعاً در رجیستری سازگاری یا
محیط می‌نشینند و instfind و instselect و intenvget
همان رجیستری‌ها را می‌خوانند؛ سیزده نام مستند دیگر
(instoptbnd و instcompound و instoptstock و
instaddfield و instdisp و asianbycrr و barrierbybls
و instoptembnd و instoptfloat و instrangefloat و
bondbyzero و swapbyzero و intenvprice) در ماندهٔ
برچسب‌خورده ماندند و ساخته نشدند و هیچ قیمت واقعی‌ای
محاسبه نمی‌شود و Priced و Hedged صفر ماندند و سنجاق
ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: قرارداد
آرگومان ساده‌شدهٔ هر هشت نام تازه (instasian و
instbarrier و instswaption برابر مستندات رسمی‌اند اما
بردار چندابزاری و InstSetOld و فهرست فرادادهٔ
بی‌آرگومان شبیه‌سازی نشد؛ instadd فقط صورت
instadd(TypeString,Rate,Settle,Maturity) را می‌گیرد؛
instfind و instselect به‌جای InstSet مستند جفت تاریخ
می‌گیرند؛ intenvset فقط جفت‌های نام-مقدار اسکالر Rates
و StartDates و EndDates و Compounding و ValuationDate
را می‌گیرد و Disc محاسبه نمی‌شود؛ intenvget به‌جای
RateSpec مستند جفت تاریخ و نام ویژگی می‌گیرد)، و
میدان‌های شبیه‌سازی Message و Kind و CouponRate و
ConvRatio و Strike و SpreadBps و LegRate و
NumCashFlows و TotalAmount و HasCompatInst و
NumCompatSettings و TotalNumInstruments و Found و
NumSelected و Selected و HasEnv و NumEnvSettings و
Value و Property. هیچ معنای ساختگی تمام‌بسته اعلام
نشد و هیچ D تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند.

هیچ پین test_fuzz818 برداشته نشد (هر ۸ پین D1 تا D8
ماند، چون هیچ‌یک موفقیت غیرمنتظره نداد و صفرهای
صادقانهٔ گام ۸۱۸ دست‌نخورده ماندند)؛ آن نگهبان
همچنان ۱۳ تست دارد و فایلش دست نخورد. فازینگ خود
گام: ۱۸۰ کیس و ۵۵٬۴۴۰ عنصر، ناهمخوانی ۰، سه بذر ۸۲۱
و ۱۸۲۱ و ۲۸۲۱، در برابر مرجع تحلیلی مستقل سبد گام
۸۱۸ و متن‌های واقعی نوع و شمارهای رجیستری سازگاری و
محیط و چک‌سام و صفرهای Priced و Hedged؛ بازاجرای سبد
۸۱۸: ۲۷۰ کیس و ۳۲٬۴۰۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat821: ۲۱ تست (۱۳ سبز و ۸ سنجاق
مانده: شکل تک‌خروجی، قیمت‌گذاری Bond، قیمت‌گذاری
CBond، قیمت‌گذاری Cap و Floor، قیمت‌گذاری Fixed و
Float، پوشش Swap، تنزیل CashFlow، مانده و مرز موتور)
و test_fuzz818: ۱۳ تست (۵ سبز و ۸ سنجاق)؛ مجموع هر
دو ۳۴ تست با ۱۸ سبز و ۱۶ سنجاق.
