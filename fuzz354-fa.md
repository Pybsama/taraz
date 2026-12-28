# گام ۳۵۴ — فازینگ خانوادهٔ تاریخ و مدت (Lane 2)

## شاهد و روش

`fuzz354_scratch.py` با سه بذر 354354 و 2718 و 42، شمارش
عنصری، در برابر حساب تقویمی مستقل پایتون (datetime و calendar)
و فرم‌های بسته (datenum برابر ordinal به‌علاوهٔ 366، آفست‌های
posixtime و juliandate و اکسل، هفتهٔ سال با هفتهٔ ۱ حاوی
۱ ژانویه و هفته‌های بعد از یکشنبه، هفتهٔ ISO، between حریصانهٔ
تقویمی) و قرارداد مستند MathWorks (صفحهٔ Dates and Time نسخهٔ
R2026b و صفحات datenum و week و second و isregular و
convertTo و exceltime). شکل نادرست یا خطا در فراخوانی معتبر
همهٔ عنصرهای مرجع را ناهمخوان می‌شمارد و ورودی ساختاری نامعتبر
یک عنصر است و باید `EvalError` بدهد (نشت خام پایتون ناهمخوان
است). ثانیهٔ بخش زمانی between و caldiff با تلرانس 1e-4 سنجیده
شد، چون ذخیرهٔ datenum اعشاری نویز حدود 1e-5 ثانیه دارد.

دو اصلاح مرجع در راه ثبت شد و ادعای نادرست کنار رفت:
`dateshift(t,'end','month')` نیم‌شب آخرین روز ماه است، نه
23:59:59 (آن صورت مال `'end','day'` است)؛ و `week` پیش‌فرض
ISO نیست، هفتهٔ ۱ از ۱ ژانویه آغاز می‌شود و هفته‌های بعد
یکشنبه، و ISO فقط با `'iso-weekofyear'` است — هر سه صورت در
تراز درست بود.

## موجودی و نام‌های تازه

از نام‌های مستند خانواده، datetime و duration و
calendarDuration و years و days و hours و minutes و seconds و
milliseconds و calyears و calquarters و calmonths و calweeks و
caldays و year و quarter و month و week و day و hour و minute
و second و weekday و between و caldiff و dateshift و isdst و
tzoffset و posixtime و juliandate و timeofday و isdatetime و
isduration و iscalendarduration و isnat و NaT و ymd و hms و
convertTo و datenum و datestr و datevec و eomday و eomdate و
clock و date و now و today و etime و calendar و isweekend و
isbetween موجود بودند. یازده نام به‌کلی نبود و در
`ext_fuzz354.py` ساخته شد: `exceltime` و `yyyymmdd` و
`m2xdate` و `x2mdate` و `addtodate` و `months` و `lweekdate` و
`nweekdate` و `weeknum` و `isregular` و `time`. شمار توابع
داخلی از 3005 به 3016 رسید.

ساخته نشد (ماندهٔ صادقانه): `timezones` جدول نام منطقه‌های
زمانی است و `datetick` گرافیک محورهاست و قرارداد عددی ندارد؛
هیچ‌یک در شمارش نیامد. `split` موجود است (رشته‌ای) و صورت
duration و calendarDuration آن نقص هسته است (D6)، چون ماژول
ext_fuzz نام موجود را override نمی‌کند.

قراردادهای نام‌های تازه: exceltime سریال اکسل با سامانهٔ 1900
(29 فوریهٔ ساختگی: 1 و 59 و 61 برای 1 ژانویه و 28 فوریه و
1 مارس 1900) یا `'1904'`؛ yyyymmdd عدد YYYYMMDD؛ m2xdate و
x2mdate با DateType صفر و یک و خروجی `'datetime'` در x2mdate؛
addtodate با میدان‌های year تا millisecond و گیرهٔ پایان ماه
در سال و ماه؛ months ماه‌های کامل با علامت؛ lweekdate و
nweekdate سریال آخرین یا Nامین روز هفتهٔ ماه (1 یکشنبه،
پخش اسکالر روی سال و ماه)؛ weeknum با W صفر آغاز یکشنبه و یک
آغاز دوشنبه؛ isregular با واحدهای years تا time و
endofmonth و endofquarter و خروجی دوم گام (duration یا
calendarDuration، NaN اگر نامنظم)؛ time بخش زمانی
calendarDuration به‌صورت duration.

ماندهٔ صادقانهٔ نام‌های تازه: x2mdate برای سریال اکسل 60
(29 فوریهٔ ساختگی) همان سریال 1 مارس 1900 را می‌دهد؛
nweekdate با N پنجمِ ناموجود خطای نام‌دار می‌دهد؛ isregular
ورودی timetable نمی‌گیرد و بردار را خطی می‌خواند.

## شمار پیش و پس

| | عنصر | ناهمخوانی |
|---|---|---|
| پیش از `ext_fuzz354` | 3870 | 1125 |
| پس از آن | 3870 | 642 |
| دلتا | — | 483 |

دلتا دقیقاً عنصرهای بخش‌های یازده نام تازه است؛ هیچ بخش پیشین
بدتر نشد. 642 ناهمخوانی مانده همه زیر D1 تا D8 است.

بخش‌های پاک، از جمله: ساخت datetime برداری و ماتریسی و
ConvertFrom از datenum، استخراج year و quarter و month و day
و hour و minute و second و weekday و نام روز هفته، هر سه صورت
week، ymd و hms، eomday و calendar، هر شش واحد duration در هر
دو جهت و duration(H,M,S) و حساب datetime و duration و
timeofday و etime، هر پنج cal* و calendarDuration و افزودن
تقویمی با گیره، between و caldiff با مؤلفه‌ها، dateshift آغاز
روز و ماه و فصل و سال و پایان ماه، posixtime و juliandate و
convertTo با datenum و excel و posixtime، isdst و tzoffset
بی‌منطقه، isnat و سه is* و هر 22 ورودی ساختاری نامعتبر در سه
بذر با EvalError.

## نقص‌های ماندهٔ هسته

ماژول ext_fuzz نمی‌تواند نام موجود را override کند، پس هر
هشت نقص در نگهبان `expectedFailure` است.

### D1 — datenum و datevec برداری و ماتریسی و سرریز نیست (423 عنصر)

مستند: مؤلفه‌های datenum آرایه‌اند (یا اسکالر)، ورودی ماتریس
m در 3 یا m در 6 است، و مقدار بیرون از بازه به واحد پیشین
سرریز می‌شود (ماه کمتر از 1، یک گرفته می‌شود). تراز فقط
اسکالر می‌گیرد، ماتریس را غلط می‌خواند و سرریز را رد می‌کند؛
datevec نیز فقط یک سریال می‌گیرد، نه بردار.

```matlab
x=datenum([2023 2024],[1 2],[31 29])  % مستند [738917 739311]، تراز خطا
x=datenum(2023,13,1)                  % مستند datenum(2024,1,1)، تراز خطا
x=datevec([738917;739282])            % مستند ماتریس 2 در 6، تراز خطا
```

### D2 — ConvertFrom و InputFormat و TimeZone در datetime نیست (42 عنصر)

مستند: ConvertFrom با posixtime و excel و juliandate و
yyyymmdd، و InputFormat برای متن، و TimeZone که posixtime و
isdst و tzoffset را معنا می‌دهد. تراز فقط ConvertFrom از
datenum دارد و دو تای دیگر را رد می‌کند.

```matlab
x=datetime(0,'ConvertFrom','posixtime')              % مستند 01-Jan-1970، تراز خطا
x=isdst(datetime(2023,7,1,'TimeZone','America/New_York'))  % مستند 1، تراز خطا
```

### D3 — کدهای قالب datestr ناقص و AM/PM گمشده است (18 عنصر)

کدهای 6 و 23 و 30 و 31 مستند است و تراز رد می‌کند؛ کدهای 14
و 16 باید AM/PM و ساعت 12ساعته بدهند و تراز ساعت 24ساعتهٔ
بی‌نشان می‌دهد.

```matlab
x=datestr(datenum(2023,1,31),23)            % مستند '01/31/2023'، تراز خطا
x=datestr(datenum(2023,1,31,12,30,15),14)   % مستند '12:30:15 PM'، تراز '12:30:15'
```

### D4 — نام ماه و روز، ثانیهٔ کسری و weekday سریالی نیست (48 عنصر)

مستند: month و day با `'name'`، second با بخش کسری و
`'secondofday'`، و weekday روی سریال datenum. تراز هر چهار را
رد می‌کند و ثانیهٔ 1.5 را 2 گرد می‌کند.

```matlab
x=month(datetime(2023,1,31),'name')        % مستند 'January'، تراز خطا
x=second(datetime(2023,1,1,0,0,1.5))       % مستند 1.5، تراز 2
x=weekday(datenum(2023,1,1))               % مستند 1، تراز خطا
```

### D5 — امضای eomdate وارونه است (60 عنصر)

مستند `eomdate(StartDate,Months)` سریال پایان ماهِ Months ماه
پس از StartDate است؛ تراز آن را eomdate(Year,Month) گرفته و
ورودی سریالی را رد می‌کند.

```matlab
x=eomdate(datenum(2023,1,15),1)  % مستند datenum(2023,2,28)، تراز خطا
```

### D6 — Format در duration و split تقویمی نیست (9 عنصر)

مستند: `duration(H,M,S,'Format',...)` و split روی duration و
calendarDuration با چند خروجی. تراز Format را رد می‌کند و
split فقط رشته‌ای و دوخروجی است.

```matlab
x=duration(1,30,0,'Format','hh:mm:ss')  % مستند duration، تراز خطا
[a,b,c]=split(calendarDuration(1,2,3,4,5,6),{'years','months','days'})
```

### D7 — صورت مستند dateshift dayofweek نیست (6 عنصر)

مستند `dateshift(t,'dayofweek',dow,'next'|'previous'|'nearest')`
است و dow می‌تواند نام روز باشد؛ تراز فقط قاعدهٔ عددی
می‌گیرد.

```matlab
x=dateshift(datetime(2023,1,15),'dayofweek',2,'next')
% مستند 16-Jan-2023، تراز خطا
```

### D8 — juliandate با modifiedjuliandate نیست (36 عنصر)

مستند `juliandate(t,'modifiedjuliandate')` است؛ تراز ورودی
دوم را رد می‌کند (convertTo همان را دارد و درست است).

```matlab
x=juliandate(datetime(2023,1,31),'modifiedjuliandate')
% مستند 59975، تراز خطا
```

## آزمون‌ها

`test_fuzz354.py`: ۱۳ آزمون، ۵ سبز و ۸ `expectedFailure`
سنجاق‌شده بر D1 تا D8.

## یادداشت ادغام برای هماهنگ‌کننده

تست هستهٔ DOCS-fa.md ایجاب می‌کند هر تابع داخلی در فهرست DOCS
باشد؛ یازده نام تازه (`exceltime` و `yyyymmdd` و `m2xdate` و
`x2mdate` و `addtodate` و `months` و `lweekdate` و
`nweekdate` و `weeknum` و `isregular` و `time`) هنوز در آن
فهرست نیست و افزودنشان با هماهنگ‌کننده است. این لاین
DOCS-fa.md و PHASES و BACKLOG و FUNCTIONS را دست نزد و کامیت
نکرد.
