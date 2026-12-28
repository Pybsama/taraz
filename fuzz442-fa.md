# گام ۴۴۲ — فازینگ هستهٔ Financial Toolbox: اختیار و اوراق و جریان نقدی (Lane 2)

## شاهد و روش

این گذر بر خانواده‌ای است که گذرهای مالی پیشین
(`fuzz350` جریان نقدی و شمارش روز، `ext_compat353` قرارداد
Basis، فاز ۳۶۸ بلک-شولز) هسته‌اش را ساخته بودند و پیرامونش
را نه: قیمت و یونانی‌های بلک-شولز (`blsprice` و `blsdelta`
و `blsgamma` و `blsvega` و `blstheta` و `blsrho`) و
`bndprice` و `bndyield` و `cfamounts` و `cfdates` و
`cfprice` و `cfyield` و `yearfrac` و `daysact` و `days360`
و `accrfrac` از پیش بودند و در فازر سطح رگرسیون‌اند؛ هر ۲۶
نام زیر غایب بودند (`exist` صفر؛ شمار builtin در آغاز گام
۳۳۶۶ بود): `blsimpv` و `blslambda` و `binprice` و
`bnddurp` و `bnddury` و `bndconvp` و `bndconvy` و `cfdur`
و `cfconv` و `cfport` و `tbillprice` و `tbillyield` و
`tbillrepo` و `tbillval01` و `tbilldisc2yield` و
`tbillyield2disc` و `disc2rate` و `rate2disc` و `cpncount`
و `cpndaten` و `cpndatep` و `cpndatenq` و `cpndatepq` و
`cpndaysn` و `cpndaysp` و `cpnpersz` و `daysdif`.
نام‌های نامزد `bndaccrued` و `cpnfrac` و `cpndates` و
`bndconp` و `bndcony` نام MathWorks نیستند — جفت تحدب
مستند `bndconvp` و `bndconvy` است، بهرهٔ انباشته از
`bndprice` و `cfamounts` می‌آید و خانوادهٔ کوپن همان
هشت نام بالاست — و ساخته نشدند.

`fuzz442_fin.py` با سه بذر 442442 و 2718 و 42، شمارش
۱٬۹۰۲ کیس و ۲۳٬۵۳۲ عنصر، در برابر قرارداد مستند
MathWorks خوانده‌شده در همین گام (امضای `binprice` با
ماتریس‌های درخت و سود گسستهٔ escrowed و ExDiv به واحد
دوره و مثال عددی دقیق آن؛ `blsimpv` با گزینه‌های Limit و
Yield و Tolerance و Class و NaN بیرون بازهٔ بدون
آربیتراژ؛ کشسانی `blslambda`؛ مثال‌های `bnddury` و
`bndconvy` و `bndconvp` با بازده‌های ‎[0.04;0.055;0.06]‎
و کوپن 0.055 و تسویهٔ 02-Aug-1999 و سررسید 15-Jun-2004؛
`cfdur` و `cfconv` دوره‌ای با مثال‌های 8.9709/8.7521 و
90.4493؛ مثال نگاشت `cfport`؛ امضاهای اسناد خزانه —
`tbillprice(Rate,Settle,Maturity,Type)` با Type یک و دو
و سه، `tbillyield` با سه خروجی MMYield و BEYield و
Discount، `tbilldisc2yield` با ترتیب BEYield و MMYield،
`tbillyield2disc` با Type یک و دو، `tbillrepo` و
`tbillval01` با مثال‌های عددی؛ `disc2rate` و `rate2disc`
با Compounding در ‎{-1,0,1,2,3,4,6,12,365}‎ و فرمول‌های
مستند عامل تنزیل؛ خانوادهٔ تاریخ کوپن با کوپن بعدی اکیداً
پس از تسویه و کوپن پیشین در تسویه یا پیش از آن و مثال
پایان‌ماه `cpndaten('30-May-1997','30-Nov-2002')` برابر
31-May-1997) و مرجع‌های مستقل از اصول نخستین:
بلک-شولز و یونانی‌ها با `scipy.stats.norm`، درخت
Cox-Ross-Rubinstein بازگشتی، تنزیل دستی جریان کوپن و
مدت و تحدب به صورت مشتق قیمت، جبر اسناد خزانه با شاخهٔ
درجه‌دوم بازده معادل اوراق برای بیش از ۱۸۲ روز، و جدول
کوپن از سررسید به عقب. بازه‌های تصادفی لبه‌ها را نیز
دارد: اختیار عمیقاً در پول و بیرون پول، نوسان 0.03 تا
1.2، زمان تا سررسید از 0.01، بازده اوراق منفی تا ‎-0.01‎،
Period از 1 تا 12، Basis از 0 تا 6، سررسید سند خزانه از
۷ تا ۳۶۴ روز با مرز ۱۸۲ و ۱۸۳، و تاریخ‌های سال کبیسه و
لبهٔ فوریهٔ 30/360. یک عنصر یک اسکالر سنجیده است (مقدار
یا درایهٔ شکل) و خطا به‌جای مقدار همهٔ عناصر را ناهمخوان
می‌کند؛ ۷۸ ورودی نامعتبر (۲۶ در هر بذر) باید `EvalError`
بدهند و پیام «تعریف‌نشده» در شمارش خطای معتبر نمی‌آید تا
اجرای پیش از ساخت کاذب سبز نشود. تلرانس 1e-8 نسبی است،
جز مثال‌های مستند گرد‌شده (2e-4) و وارون‌سازی‌ها (1e-7
تا 1e-6).

دو اصلاح مرجع در همین گام ثبت می‌شود تا عدد پیشین صادق
بماند: مرجع نخست `cfprice` کسر سال خانه را به کار می‌برد
و با خواندن مثال مستند معلوم شد عامل درست، عامل زمانی
نیم‌سالهٔ شبه‌کوپنی است (نقص D8)؛ و دادهٔ مثال `cfport`
نخست یک ستون و یک مبلغ اضافی داشت و به صورت مستند
۲×۵ درآمد. هر دو اصلاح پیش از ساخت `ext_fuzz442.py`
نشستند و اجرای «پیش» با فازر اصلاح‌شده گرفته شد.

نتیجهٔ نخست ۲۰٬۹۱۳ از ۲۳٬۵۳۲ عنصر ناهمخوان بود؛ هر عنصر
۲۶ نام تازه ناهمخوان بود و ۸۱ عنصر از دو نقص نام‌های
موجود می‌آمد. پس از ساخت هر ۲۶ نام در `ext_fuzz442.py`
به ۸۱ از ۲۳٬۵۳۲ رسید: هر بخشِ نام‌های تازه صفر است و
باقی‌مانده فقط D7 (۳۳ عنصر) و D8 (۴۸ عنصر) است که این
ماژول حق override نام موجود را ندارد (لودر فقط
`ext_compat*` را به override راه می‌دهد). دلتای این لاین
‎+26‎ نام است؛ شمار کل builtin هنگام اجرای پسین ۳۴۰۹ بود
چون لاین‌های موازی هم‌زمان نام افزوده بودند. `mr.py` و
`PHASES-fa.md` و `BACKLOG-fa.md` و `DOCS-fa.md` و فایل‌های
لاین‌های دیگر دست نخوردند؛ ثبت خودکار از glob ‏`ext_*.py`
است و کامیت با هماهنگ‌کننده است. نگهبان `test_fuzz442.py`
۲۲ تست دارد (۱۴ گذرنده و ۸ `expectedFailure`).

| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |
| --- | ---: | ---: | ---: | ---: |
| binprice | ۶۶ | ۱۵٬۰۴۲ | ۱۵٬۰۴۲ | ۰ |
| bls_existing | ۴۵ | ۱٬۵۴۵ | ۰ | ۰ |
| blsimpv | ۱۸ | ۲۶۴ | ۲۶۴ | ۰ |
| blslambda | ۶ | ۲۲۸ | ۲۲۸ | ۰ |
| bond_analytics | ۱۸۰ | ۸۵۲ | ۸۵۲ | ۰ |
| bond_existing | ۸۷ | ۳۰۶ | ۳۳ | ۳۳ |
| cf_existing | ۵۱ | ۱۵۹ | ۴۸ | ۴۸ |
| cf_new | ۸۴ | ۴۱۱ | ۴۱۱ | ۰ |
| coupon | ۳۹۰ | ۱٬۱۷۰ | ۱٬۱۷۰ | ۰ |
| daycount | ۴۸۰ | ۱٬۴۴۰ | ۷۵۶ | ۰ |
| disc_rate | ۹۹ | ۸۳۱ | ۸۳۱ | ۰ |
| invalid | ۷۸ | ۷۸ | ۷۲ | ۰ |
| tbill | ۳۱۸ | ۱٬۲۰۶ | ۱٬۲۰۶ | ۰ |
| **جمع** | **۱٬۹۰۲** | **۲۳٬۵۳۲** | **۲۰٬۹۱۳** | **۸۱** |

## نام‌های ساخته‌شده (۲۶)

اختیار: `blsimpv(Price,Strike,Rate,Time,Value,...)` نوسان
ضمنی را با دوبخشی روی ‎[0,Limit]‎ تا Tolerance می‌یابد؛
گزینه‌های نام-مقدار Limit (پیش‌فرض 10) و Yield و
Tolerance (پیش‌فرض 1e-6) و Class (`'call'` پیش‌فرض،
`'put'`، true و false، سلول و بردار هم‌ابعاد) و صورت
جایگاهی قدیمی ‎(Limit,Yield,Tolerance,Class)‎ هر دو
هستند و قیمت بیرون بازهٔ بدون آربیتراژ یا نیازمند نوسان
بالای Limit مقدار NaN می‌دهد. `blslambda` کشسانی
‎delta*S/price‎ را برای هر دو سو می‌دهد و دم‌های دور را
با صورت erfc نگه می‌دارد تا قیمت‌های ‎1e-10‎ در اختیار
عمیقاً در پول از لغو عددی نمی‌میرند. `binprice` درخت
آمریکایی Cox-Ross-Rubinstein را با سود پیوسته یا سود
گسستهٔ escrowed می‌سازد و دو ماتریس مثلثی بالای
AssetPrice و OptionValue را برمی‌گرداند؛ Increment چنان
تنظیم می‌شود که شمار گام صحیح شود.

اوراق: `bnddury` و `bnddurp` مدت تعدیل‌شده و سالی و
دوره‌ای و `bndconvy` و `bndconvp` تحدب سالی و دوره‌ای را
می‌دهند؛ صورت p نخست بازده را از قیمت پاک با حل لگاریتمی
پایدار می‌یابد (برخلاف D7). معنای خانهٔ `ext_compat353`
حفظ شده است: جدول از سررسید به عقب، بهرهٔ انباشته با
Basis، کسر تنزیل ‎w = 1 - accrfrac(DiscountBasis)‎ با
DiscountBasis پیش‌فرض 0، CompoundingFrequency پیش‌فرض
2، Face پیش‌فرض 100، گزینه‌های جایگاهی Period و Basis و
EndMonthRule و نام-مقدارهای همان‌ها و Face و
CompoundingFrequency و DiscountBasis، ورودی اسکالر یا
بردار هم‌طول و خروجی ستونی. مدت سالی میانگین موزون
‎τ=(k+w)/Period‎ با وزن ارزش فعلی است، مدت تعدیل‌شده
تقسیم بر ‎(1+Yield/freq)‎، مدت دوره‌ای ضرب در freq،
تحدب سالی ‎Στ(τ+1/freq)·PV/(Dirty·(1+Yield/freq)²)‎ و
تحدب دوره‌ای ضرب در ‎freq²‎.

جریان نقدی: `cfdur` مدت و مدت تعدیل‌شدهٔ جریان دوره‌ای
را برای بردار یا ستون‌های ماتریس با Yield اسکالر یا
بردار می‌دهد و `cfconv` تحدب همان را. `cfport` جریان‌ها
را روی تاریخ‌های یکتای مرتب می‌نشاند: `CFBondDate` با
صفر در تاریخ بی جریان، `AllDates` ستونی (datetime اگر
ورودی datetime باشد)، `AllTF` از TFactors یا بی آن روز
از نخستین تاریخ، و `IndByBond` با NaN در خانه‌های خالی.

اسناد خزانه (ارزش اسمی 100، DSM روز واقعی تسویه تا
سررسید): `tbillprice` با Type یک بازده بازار پول و دو
بازده معادل اوراق و سه نرخ تنزیل؛ `tbillyield` هر سه را
از قیمت می‌دهد؛ `tbilldisc2yield` و `tbillyield2disc`
بدل تنزیل و بازده‌اند؛ `tbillrepo` نرخ تنزیل سربه‌سر
فروش پس از نگهداری با نرخ بازخرید است؛ `tbillval01`
ارزش یک نقطهٔ پایهٔ هر سه نرخ است. شاخهٔ بازده معادل
اوراق برای DSM بیش از ۱۸۲ روز صورت درجه‌دوم مستند را
دارد و رفت‌وبرگشت قیمت و بازده در فازر تا DSM برابر ۳۶۴
روز صفر است.

نرخ و تنزیل: `rate2disc` و `disc2rate` برای Compounding
در ‎{-1,0,1,2,3,4,6,12,365}‎ با فرمول‌های مستند
‎Disc=(1+Z/F)^(-T)‎ و صورت‌های نمایی و ساده؛ ماتریس
Rates یا Disc با زمان‌های آغاز و پایان، و صورت تاریخی
با EndDates و StartDates و ValuationDate و Basis و
EndMonthRule و خروجی زمان‌ها.

کوپن و شمارش روز: `cpndaten` و `cpndatep` و صورت
شبه‌کوپنی `cpndatenq` و `cpndatepq` تاریخ datenum
می‌دهند، `cpncount` شمار کوپن‌های مانده، `cpndaysn` و
`cpndaysp` و `cpnpersz` روز شمرده‌شده با Basis تا کوپن
بعدی و از کوپن پیشین و در دورهٔ جاری، و `daysdif` شمار
روز میان دو تاریخ با Basis. Period پیش‌فرض 2 و Basis
پیش‌فرض 0 و EndMonthRule پیش‌فرض 1 است و ورودی‌ها
اسکالر یا بردار هم‌طول‌اند.

## کاتالوگ نقص‌ها

- **D1 — نرخ منفی در خانوادهٔ بلک-شولز موجود پذیرفته
  می‌شود** (پروب، پین‌شده): مستندات blscheck نرخ بدون
  ریسک منفی را خطا می‌داند و `blsimpv` و `blslambda`
  این گام همان را اجرا می‌کنند، اما نام‌های موجود مقدار
  برمی‌گردانند. بازتولید کمینه:
  `[c,p]=blsprice(100,100,-0.05,1,0.2)` مقدار 5.85928681
  می‌دهد و باید خطا بدهد.
- **D2 — Period صفر (کوپن‌صفر) نیست** (پروب، پین‌شده):
  Period مستند ‎{0,1,2,3,4,6,12}‎ است و خانوادهٔ اوراق
  خانه صفر را رد می‌کند؛ نام‌های این گام نیز همان رد
  نام‌دار را دارند. بازتولید کمینه:
  `bndprice(0.05,0,'01-Jan-2020','01-Jan-2025',0)` خطای
  Period می‌دهد و باید قیمت کوپن‌صفر بدهد.
- **D3 — Basis هفت تا سیزده در اوراق نیست** (پروب،
  پین‌شده): Basis مستند 0 تا 13 است (7 واقعی/365
  ژاپنی، 8 واقعی/واقعی ICMA، 9 و 10 و 11 ICMA، 12
  واقعی/365 ISDA، 13 ‏BUS/252) و خانه فقط 0 تا 6 را
  می‌پذیرد و باقی خطای نام‌دار است، نه تقریب خاموش.
  بازتولید کمینه:
  `bndprice(0.05,0.05,'01-Jan-2020','01-Jan-2025',2,8)`
  خطا می‌دهد و باید قیمت بدهد.
- **D4 — Basis هفت تا سیزده در yearfrac نیست** (پروب،
  پین‌شده): همان مرز D3 در `yearfrac` و به تبع در
  `daysdif` و خانوادهٔ کوپن این گام. بازتولید کمینه:
  `yearfrac('01-Jan-2020','01-Jul-2020',8)` خطا می‌دهد
  و باید کسر سال بدهد.
- **D5 — کوپن نامنظم نخست و آخر نیست** (پروب،
  پین‌شده): گزینه‌های IssueDate و FirstCouponDate و
  LastCouponDate و StartDate مستندند و خانه آن‌ها را
  خطای نام‌دار می‌کند؛ جدول همیشه از سررسید ساخته
  می‌شود و تاریخ شبه‌کوپن برابر کوپن واقعی است.
  بازتولید کمینه:
  `bndprice(0.05,0.05,'01-Jan-2020','01-Jan-2025','IssueDate','01-Jan-2019')`
  خطا می‌دهد و باید قیمت بدهد.
- **D6 — یونانی در T=0 یا sigma=0 وارسی‌نشده است**
  (پروب، پین‌نشده): نام‌های موجود خطا می‌دهند
  (`blsdelta(110,100,0.05,0,0.3)`) و رفتار MATLAB در
  این گام از سند قطعی نشد؛ نقص شمرده نمی‌شود و ماندهٔ
  صادقانه است.
- **D7 — `bndyield` روی اوراق بلند ZeroDivisionError
  خام می‌دهد** (شمرده‌شده، ۳۳ عنصر، پین‌شده): شبکهٔ
  جست‌وجوی بازده در `ext_compat353` از ‎-freq+1e-9‎
  آغاز می‌شود و پایهٔ تنزیل ‎1+y/freq‎ برای جدول بلند
  به صفر زیرریز می‌کند و تقسیم بر صفر خام پایتون بیرون
  می‌زند، نه `EvalError`. در پیمایش جداگانهٔ ۶۰۰ کیس
  تصادفی (۲۰۰ در هر بذر) ۱۸۵ کیس همین خطا را دادند.
  بازتولید کمینه:
  `bndyield(101.49659025461769,0.1013246298395426,datenum('12-Apr-2025'),datenum('29-Nov-2046'),4,6)`
  خطای خام `float division by zero` می‌دهد و باید
  0.1008318574 بدهد. صورت p نام‌های این گام با حل
  لگاریتمی از همین دام نمی‌افتد و در فازر صفر است.
- **D8 — `cfprice` و `cfyield` با عامل زمانی نادرست
  تنزیل می‌کنند** (شمرده‌شده، ۴۸ عنصر، پین‌شده):
  پیاده‌سازی موجود (`ext_cf109`، و `ext_compat353` فقط
  Basis شش را override می‌کند) توان تنزیل را
  ‎freq·yearfrac‎ با کسر سال تقویمیِ بخش‌بندی‌شده بر
  سال‌های میلادی می‌گیرد، حال آنکه مثال مستند
  `cfprice` با عامل زمانی نیم‌سالهٔ شبه‌کوپنی
  (‎Price = Σ CF/(1+Yield/2)^TF‎) خوانده می‌شود و هر
  سه رقم آن را دقیق می‌دهد. بازتولید کمینه:
  `cfprice([30;40;30],[datenum('15-Jul-2004');datenum('15-Jul-2005');datenum('15-Jul-2006')],0.05,datenum('01-Jul-2003'))`
  مقدار ‎[28.4986;36.1694;25.8200]‎ می‌دهد و مستند
  ‎[28.4999;36.1689;25.8195]‎ است. اصلاحش override
  می‌خواهد و کار لاین compat است؛ نگهبان `test_cf109`
  نیز با معنای کهنه نوشته شده و هم‌زمان باید بدل شود.
- **D9 — خانوادهٔ Black و همراهان نیستند** (پین‌شده):
  `blkprice` و `blkimpv` و `blkdelta` و `blkgamma` و
  `blklambda` و `blkrho` و `blktheta` و `blkvega` و
  `cfplot` و `lbusdate` و `fbusdate` و `wrkdydif`
  مستندند و ساخته نشده‌اند. بازتولید کمینه:
  `exist('blkprice')` صفر است و باید 5 باشد.

## قراردادهای پین‌شده و مانده‌های صادقانه

قراردادهای پین‌شدهٔ زیر با MATLAB زنده وارسی نشده‌اند و
از اسناد و مرجع‌های مستقل گرفته شده‌اند: معنای اوراق
خانه (جدول از سررسید، بهرهٔ انباشته با Basis، کسر تنزیل
با DiscountBasis پیش‌فرض 0، CompoundingFrequency
پیش‌فرض 2، مدت و تحدب دوره‌ای روی همان فرکانس)؛ برابری
تاریخ شبه‌کوپن و کوپن واقعی در ساختار هم‌زمان؛ شمارش
روز `cpndaysn` و `cpndaysp` و `cpnpersz` و `daysdif` با
Basis (1 و 4 آمریکایی 30/360 بی قاعدهٔ فوریهٔ SIA و
BMA، 5 و 6 اروپایی 30/360، باقی واقعی)؛ بدل تاریخی
`disc2rate` و `rate2disc` با عامل زمانی نیم‌سالهٔ
شبه‌کوپنی (‎T = TF/2·F‎، برای F=365 روز واقعی، برای
F=0 و ‎-1‎ سال TF/2)؛ Type پیش‌فرض `tbillprice` و
`tbillyield2disc` برابر 1؛ صورت جایگاهی قدیمی `blsimpv`
و NaN آن در Time صفر؛ سقف ۱۰۰۰۰ گام درخت `binprice` و
پذیرش احتمال ریسک‌خنثی بیرون ‎[0,1]‎ بی خطا؛ در
`cfport` جمع مبلغ‌های هم‌تاریخ در یک سطر، شاخص جدا برای
هر خانهٔ ورودی در `IndByBond` و نخستین TFactors هر
تاریخ برای `AllTF` و خطا در NaN یک‌طرفهٔ مبلغ و تاریخ؛
در `cfdur` بردار CashFlow یک جریان است و Yield برداری
برای همان جریان چند بازده می‌دهد. `blsimpv` قیمت برابر
کف بدون آربیتراژ را نوسان صفر می‌خواند. مانده‌ها: Basis
7 تا 13 و کوپن نامنظم و Period صفر (D2 تا D5)، خانوادهٔ
Black و `cfplot` و روزهای کاری (D9)، رفتار یونانی‌ها در
T=0 و sigma=0 (D6)، و اصلاح D7 و D8 که override و
لاین compat می‌خواهد.

## منابع قرارداد

- binprice: https://www.mathworks.com/help/finance/binprice.html
- cfdur: https://www.mathworks.com/help/finance/cfdur.html
- cfconv: https://www.mathworks.com/help/finance/cfconv.html
- cfport: https://www.mathworks.com/help/finance/cfport.html
- cfprice: https://www.mathworks.com/help/finance/cfprice.html
- cftimes: https://www.mathworks.com/help/finance/cftimes.html
- yearfrac: https://ch.mathworks.com/help/finance/yearfrac.html
- bnddury: https://se.mathworks.com/help/finance/bnddury.html
- bndconvy: https://wwW.mathworks.com/help/finance/bndconvy.html
- tbillval01: https://wwW.mathworks.com/help/finance/tbillval01.html
- tbillyield: https://fr.mathworks.com/help/finance/tbillyield.html
- tbillrepo: https://wwW.mathworks.com/help/finance/tbillrepo.html
- disc2rate: https://uk.mathworks.com/help/fininst/disc2rate.html
- rate2disc: https://ch.mathworks.com/help/fininst/rate2disc.html
- cpndaysp: https://www.mathworks.com/help/releases/R2021a/finance/cpndaysp.html
- cpndaysn: http://in.mathworks.com/help/finance/cpndaysn.html
- cpnpersz: https://Se.mathworks.com/help/finance/cpnpersz.html
