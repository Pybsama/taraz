# گام ۳۵۰ — فازینگ خانوادهٔ مالی (Lane 2)

## شاهد و روش

`fuzz350_scratch.py` با سه بذر 350350 و 2718 و 42، شمارش
عنصری، در برابر فرم‌های بستهٔ مستقل (عامل سالیانه، بازیابی
سرمایه، جدول‌های استهلاک، روز‌شمار و قیمت اوراق SIA، واریانس
سبد و تعریف‌های شارپ و افت)، ریشهٔ `brentq` اسکای‌پای برای
annurate و xirr، ریشه‌های چندجمله‌ای برای irr و قرارداد
مستند MathWorks (صفحات R2026b خانوادهٔ Cash Flows و
cfamounts و cftimes و bndprice و maxdrawdown). شکل نادرست یا
خطا در فراخوانی معتبر همهٔ عنصرهای مرجع را ناهمخوان می‌شمارد
و ورودی ساختاری نامعتبر یک عنصر است و باید `EvalError` بدهد
(نشت خام پایتون ناهمخوان است).

دو اصلاح مرجع در راه ثبت شد و ادعای نادرست کنار رفت: `npv`
نام خود تراز است و قراردادش (گام ۲۸۲) جریان نخست در زمان صفر
است، نه قرارداد اکسل؛ و امضای مستند cfprice و cfyield
`(CFlowAmounts,CFlowDates,Yield/Price,Settle)` است و توان
تنزیل `CompoundingFrequency × yearfrac` است، نه عامل زمانی
نیم‌ساله. همچنین از مثال مستند cfamounts خوانده شد که عامل
زمانی هر جریان با برنامهٔ شبه‌کوپن نیم‌سالهٔ لنگرگرفته بر
همان تاریخ جریان حساب می‌شود (ردیف فصلی مثال: 0.2404 و
0.7403 و 1.2404، نه گام‌های دقیق نیم)، و از صفحهٔ bndprice
که مبنای تنزیل پیش‌فرض برای مبناهای SIA واقعی/واقعی است و
Basis فقط بهرهٔ انباشته را تعیین می‌کند.

## موجودی و نام‌های تازه

از نام‌های مستند خانواده، pvfix و fvfix و payper و annurate و
annuterm و amortize و effrr و nomrr و irr و mirr و xirr و
pvvar و fvvar و depstln و depfixdb و depgendb و depsoyd و
deprdv و yearfrac و bndprice و bndyield و cfprice و cfyield و
discrate و prdisc و fvdisc موجود بودند. ده نام به‌کلی نبود و
در `ext_fuzz350.py` ساخته شد: `accrfrac` و `daysact` و
`days360` و `sharpe` و `maxdrawdown` و `portvar` و `portstd`
و `cfamounts` و `cftimes` و `cfdates`. شمار توابع داخلی از
2995 به 3005 رسید.

نام‌های بریف که نام MathWorks نیستند و ساخته نشدند (سابقهٔ
گام ۲۸۲): fv و pv و pmt و nper و rate (اکسل؛ معادل مستندشان
fvfix و pvfix و payper و annuterm و annurate است و همان‌ها
فاز شدند)، deprdb و deprsl و deprsoyd (معادلشان depfixdb و
depstln و depsoyd)، و sortino (فقط File Exchange است، نه
جعبه‌ابزار مالی). portstd همراه جذر portvar است و با همان
امضا ساخته شد.

قراردادهای نام‌های تازه: accrfrac کسر دورهٔ کوپن پیش از
تسویه با Basis صفر تا شش (هفت تا سیزده خطای نام‌دار)؛
daysact روزهای واقعی و days360 با Method صفر آمریکایی و یک
اروپایی، هر دو عنصر‌به‌عنصر با پخش اسکالر؛ sharpe میانگین
بازده مازاد بر انحراف معیار آن به‌ازای هر ستون (Cash اسکالر
یا بردار یا هم‌اندازه)؛ maxdrawdown با قالب‌های return
(پیش‌فرض) و arithmetic و geometric و شاخص [قله؛ حضیض] و
NaN در نبود افت؛ portvar واریانس `w'Σw` هر سطر وزن (بی وزن،
وزن برابر) و portstd جذر آن، هر دو با خروجی دوم بازده؛
cfamounts با پنج خروجی مبلغ و تاریخ datenum و عامل زمانی و
پرچم و اصل و NaN برای ردیف‌های کوتاه‌تر (مثال مستند دو
اوراقی تا چهار رقم اعشاری دقیق)؛ cftimes فقط عامل‌های
جریان‌های آتی و cfdates همان تاریخ‌های cfamounts.

ماندهٔ صادقانه: تاریخ‌های خروجی cfamounts و cfdates همیشه
datenum است، حتی با ورودی datetime؛ گزینه‌های
AdjustCashFlowsBasis و BusinessDayConvention و IssueDate و
FirstCouponDate در cfamounts و cftimes نیست و خطای نام‌دار
می‌دهد؛ Basis پنج و شش در accrfrac هر دو 30E/360 گرفته شد
(تفاوت قاعدهٔ فوریهٔ ISDA در فازر از تاریخ‌های مبهم دوری
کرد).

## شمار پیش و پس

| | عنصر | ناهمخوانی |
|---|---|---|
| پیش از `ext_fuzz350` | 11461 | 6661 |
| پس از آن | 11461 | 1346 |
| دلتا | — | 5315 |

دلتا دقیقاً عنصرهای بخش‌های ده نام تازه است؛ هیچ بخش پیشین
بدتر نشد. 1346 ناهمخوانی مانده همه زیر D1 تا D4 است.

بخش‌های پاک، از جمله: pvfix و fvfix و payper و annurate و
annuterm و amortize (هر چهار خروجی، با Due) و effrr و nomrr
و irr (قرارداد ریشه، AllRates و ماتریس ستونی) و mirr و npv و
pvvar و fvvar و xirr با Basis صفر و سه و هر پنج نام استهلاک
(depstln و depfixdb با Period و Month و depgendb و depsoyd و
deprdv) و cfprice و cfyield و fvdisc و yearfrac با Basis دو
و سه و هر 20 ورودی ساختاری نامعتبر در سه بذر با EvalError.

## نقص‌های ماندهٔ هسته

ماژول ext_fuzz نمی‌تواند نام موجود را override کند، پس هر
چهار نقص در نگهبان `expectedFailure` است.

### D1 — نگاشت Basis در yearfrac وارونه و ناقص است (375 عنصر)

مستند: Basis صفر واقعی/واقعی و یک 30/360 SIA است؛ تراز صفر
را 30/360 آمریکایی و یک را واقعی/واقعی می‌خواند و Basis
چهار تا شش را رد می‌کند. صورت برداری تاریخ‌ها نیز نیست
(کاوش جدا، بیرون از شمارش).

```matlab
x=yearfrac(datenum(2023,1,31),datenum(2023,7,31),0)  % مستند 181/365، تراز 0.5
x=yearfrac(datenum(2023,1,31),datenum(2023,7,31),1)  % مستند 0.5، تراز 181/365
x=yearfrac(datenum(2023,1,31),datenum(2023,7,31),4)  % مستند 0.5، تراز خطا
```

### D2 — Basis در bndprice و bndyield نادرست است (942 عنصر)

تراز در Basis صفر کسر انباشته را 30/360 می‌گیرد و در Basis
ناصفر واقعی/واقعی؛ مستند برعکس است: بهرهٔ انباشته با Basis
داده‌شده و تنزیل با واقعی/واقعی پیش‌فرض. هر هفت Basis صفر
تا شش در قیمت و بهرهٔ انباشته و بازده ناهمخوان‌اند (Basis
صفر 44 از 45، بقیه 45 از 45).

```matlab
[a,b]=bndprice(0.04,0.05,datenum(1997,1,20),datenum(2002,6,15),2,0)
% مستند a=104.8106 و b=0.4945؛ تراز a=104.8120 و b=0.4861
```

### D3 — صورت برداری و نام‌مقدار bndprice نیست (21 عنصر)

Yield برداری و گزینه‌های نام‌مقدار Period و Basis مستند است
و تراز هر دو را رد می‌کند.

```matlab
[a,b]=bndprice([0.04;0.05;0.06],0.05,datenum(1997,1,20),datenum(2002,6,15),2,0)
x=bndprice(0.04,0.05,datenum(1997,1,20),datenum(2002,6,15),'Period',2,'Basis',0)
```

### D4 — Basis شش در خانوادهٔ تنزیل نیست (8 عنصر)

discrate و prdisc Basis شش (30/360 اروپایی، مستند) را رد
می‌کنند؛ cfprice و cfyield نیز در کاوش جدا همین‌اند، حال
آنکه fvdisc همان Basis را می‌پذیرد.

```matlab
x=discrate(datenum(2023,1,1),datenum(2023,7,1),100,98,6)  % مستند 0.04، تراز خطا
```

## آزمون‌ها

`test_fuzz350.py`: ۸ آزمون، ۴ سبز و ۴ `expectedFailure`
سنجاق‌شده بر D1 تا D4.

## یادداشت ادغام برای هماهنگ‌کننده

تست هستهٔ DOCS-fa.md ایجاب می‌کند هر تابع داخلی در فهرست
DOCS باشد؛ ده نام تازه (`accrfrac` و `daysact` و `days360` و
`sharpe` و `maxdrawdown` و `portvar` و `portstd` و
`cfamounts` و `cftimes` و `cfdates`) هنوز در آن فهرست نیست و
افزودنشان با هماهنگ‌کننده است. این لاین DOCS-fa.md و
PHASES و BACKLOG و FUNCTIONS را دست نزد و کامیت نکرد.
