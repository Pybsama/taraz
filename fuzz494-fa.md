# گام ۴۹۴ — فازینگ هستهٔ Fixed-Point Designer (Lane 2)

## شاهد و روش

خانواده‌های نام‌برده در دستور لاین (RL و MPC و vehicle و
mapping و bbox و radar و lidar و sensor-fusion و text-analytics
و bioinformatics و audio و curve-fitting و financial و sysid و
robotics) همه ساخته بودند. چند نامزد دیگر نیز وارسی شد:
آنتنی (`dipole` و مانندش)، آرایهٔ فازی (`steervec` و
`musicdoa`)، یادگیری عمیق (`trainNetwork` و `layerGraph`)،
ماهواره (`satelliteScenario`)، پهپاد (`uavScenario`)،
تصویربرداری پزشکی (`dicomread`)، موازی (`parpool`) و ابزار
دقیق (`tcpclient`) غایب بودند، اما هستهٔ Fixed-Point Designer
هم غایب بود و قرارداد عددی خالص و فازپذیر دارد؛ پس این لاین
آن را برگزید. در آغاز لاین شمار builtinها ۳٬۷۷۲ بود و هر ۳۹
نام ساخته‌شده در `mr.BUILTINS` غایب بودند و در `PHASES-fa.md`
و `ext_*.py` اثری از `fimath` و `numerictype` و `quantizer`
نبود (واژهٔ `fi` در چند فایل فقط متغیر محلی بود).

سند هر نام پیش از ساخت از صفحه‌های رسمی MathWorks خوانده شد
(صفحه‌های `fi` و `sfi` و `fimath` و `numerictype` و
`quantizer` و `quantize` و `quantizenumeric` و `fipref` و
`storedInteger` و `num2bin` و فهرست تابع‌های Fixed-Point
Designer):

- `fi` بی‌ورودی علامت‌دار ۱۶ بیت با FractionLength=15 و بی‌
  مقدار است؛ `fi(v)` و `fi(v,s)` و `fi(v,s,w)` FractionLength
  بهترین دقت می‌گیرند (مثال‌های مستند: `fi(pi)` ‏۱۳ و
  `fi(pi,0)` ‏۱۴ و `fi(pi,1,8)` ‏۵ با مقدار 3.1562 و
  `fi(pi,1,8,3)` برابر 3.125)؛ `fi(v,s,w,slope,bias)` و
  `fi(v,s,w,slopeadjustmentfactor,fixedexponent,bias)` مقیاس
  شیب و بایاس‌اند و مقدار واقعی slope×integer+bias است
  (`fi(pi,1,16,3,2)` برابر ۲). WordLength علامت‌دار ۲ تا
  ۶۵۵۳۵ و FractionLength میان ‎-65535 و 65535 است. ساخت fi
  بی‌fimath صریح همیشه Nearest و Saturate است؛ NaN به صفر و
  Inf در Saturate به کران و در Wrap به صفر می‌نشیند و مقدار
  نامتناهی numerictype کامل می‌خواهد.
- `numerictype` پیش‌فرض علامت‌دار ۱۶/۱۵ نقطهٔ دودویی است؛
  `numerictype(s)` و `numerictype(s,w)` مقیاس نامشخص‌اند.
- `fimath` پیش‌فرض RoundingMethod=Nearest (تساوی به سوی
  ‎+Inf) و OverflowAction=Saturate و ProductMode و SumMode
  برابر FullPrecision و Product/Sum WordLength=32 و
  FractionLength=30 و FixedExponent=-30 و
  MaxProduct/MaxSumWordLength=65535 است؛ روش‌های گردکردن
  Nearest و Ceiling و Convergent (تساوی به زوج) و Zero و
  Floor و Round (تساوی دور از صفر)‌اند.
- `quantizer` پیش‌فرض DataMode=fixed و RoundMode=floor و
  OverflowMode=saturate و Format=[16 15] است؛ در حالت ثابت
  wordlength دست‌کم ۲ و fractionlength میان ۰ و
  wordlength-1 است و مقدارها بی‌نام نیز پذیرفته می‌شوند.
- `quantizenumeric(x,s,w,f,r,o)` پیش‌فرض nearest و saturate
  دارد و مختلط را نگه می‌دارد؛ خروجی همیشه double هم‌اندازهٔ
  ورودی است.
- `fipref` پیش‌فرض NumberDisplay=RealWorldValue و
  NumericTypeDisplay=full و FimathDisplay=full و
  LoggingMode=Off و DataTypeOverride=ForceOff است.
- `storedInteger` برای WordLength بیش از ۶۴ خطاست؛ `bin` و
  `hex` و `oct` و `dec` نمایش بی‌علامت و `sdec` نمایش
  علامت‌دار عدد ذخیره‌شده‌اند (`fi(-0.5,1,3,1)` ذخیرهٔ ‎-1 و
  bin برابر '111')؛ `lowerbound` و `upperbound` کران‌های
  numerictype یا fi را به صورت fi می‌دهند.

سی‌ونه نام ساخته شد: `fi` و `sfi` و `ufi` و `fimath` و
`numerictype` و `quantizer` و `fipref` و `isfi` و `isfimath`
و `isquantizer` و `isfipref` و `isfimathlocal` و `issigned` و
`isfixed` و `isscalingbinarypoint` و `isslopebiasscaled` و
`setfimath` و `removefimath` و `quantize` و
`quantizenumeric` و `num2bin` و `bin2num` و `num2int` و
`int2num` و `storedInteger` و `storedIntegerToDouble` و `int`
و `lsb` و `bin` و `hex` و `oct` و `dec` و `sdec` و
`lowerbound` و `upperbound` و `getlsb` و `getmsb` و
`wordlength` و `fractionlength`. شمار builtinها از ۳٬۷۷۲
آغاز لاین با این ۳۹ نام به ۳٬۸۱۱ می‌رسد (جمع زندهٔ دیسک
۳٬۸۱۸ است، چون لاین همسایهٔ گام ۴۹۳ هم‌زمان ۷ نام افزوده
است).

شاهد `fuzz_494.py` بازاجرا‌پذیر است با سه بذر 494494 و 2718 و
42: ‏۱٬۷۳۶ کیس و ۲۶٬۲۵۱ عنصر. مرجع مستقل حساب گویای دقیق
(`fractions.Fraction`) عنصربه‌عنصر است: گردکردن‌های مستند با
تساوی‌های دقیق، سرریز saturate و wrap روی بازهٔ عدد
ذخیره‌شده، مقدار واقعی slope×stored+bias، جست‌وجوی نزولی
فراگیر برای FractionLength بهترین دقت، و پیش‌فرض‌های مستند
بالا؛ پیاده‌سازی را صدا نمی‌زند. ورودی نامعتبر فقط وقتی گذر
می‌کند که `EvalError` بی‌نشانهٔ «تعریف‌نشده» برخیزد.

| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |
|---|---:|---:|---:|---:|
| bounds_repr | ۱۸۰ | ۱٬۸۰۰ | ۱٬۸۰۰ | ۰ |
| complex | ۹۰ | ۷۲۰ | ۷۲۰ | ۰ |
| fi_best | ۲۱۰ | ۲٬۷۳۰ | ۲٬۷۳۰ | ۰ |
| fi_binary | ۲۷۰ | ۷٬۲۹۰ | ۷٬۲۹۰ | ۰ |
| fi_slopebias | ۱۵۰ | ۲٬۱۰۰ | ۲٬۱۰۰ | ۰ |
| invalid | ۲۵ | ۲۵ | ۲۵ | ۰ |
| nonfinite | ۱ | ۶ | ۶ | ۰ |
| nt_fm | ۱۲۰ | ۲٬۱۶۰ | ۲٬۱۶۰ | ۰ |
| predicates | ۹۰ | ۲٬۱۶۰ | ۲٬۱۶۰ | ۰ |
| q_roundtrip | ۱۸۰ | ۵۴۰ | ۵۴۰ | ۰ |
| quantizenumeric | ۲۱۰ | ۲٬۱۰۰ | ۲٬۱۰۰ | ۰ |
| quantizer | ۲۱۰ | ۴٬۶۲۰ | ۴٬۶۲۰ | ۰ |
| **جمع** | **۱٬۷۳۶** | **۲۶٬۲۵۱** | **۲۶٬۲۵۱** | **۰** |

عدد پیشین از غیبت کامل است: هر ۳۹ نام در آغاز لاین غایب
بودند، پس هر عنصر ناهمخوان بود؛ پس از ساخت ۰ از ۲۶٬۲۵۱ است.

نگهبان `test_fuzz494.py`: ‏۱۳ تست، ۵ گذر و ۸ شکست موردانتظار
(D1 تا D8).

## نام‌های ردشده (۱۲)

نام‌های زیر مستند نیستند، ساخته نشدند و در نگهبان با `exist==0`
پین شدند: `fiObject` و `fimathObject` و `numerictypeObject` و
`quantizerObject` و `isFi` و `isFimath` و `storedinteger` و
`lowerBound` و `sFi` و `quantise` و `quantizenumber` و
`bin2number`.

## نقص‌های کاتالوگ‌شده

- **D1 — نام‌های اشغال:** `double` و `eps` و `range` و
  `num2hex` و `hex2num` و `realmax` و `realmin` و `cast` و
  `rescale` مال هسته‌اند و روی ساختار fi و quantizer این گام
  dispatch نمی‌شوند؛ مقدار واقعی fi فقط از فیلد `Data`
  خوانده می‌شود.
- **D2 — کلاس نیست:** fi و numerictype و fimath و quantizer و
  fipref ساختارند؛ `class` برابر `'struct'` است و انتساب
  ویژگی (مانند `a.WordLength=8`) بازکوانتیزه نمی‌کند.
- **D3 — حساب fi نیست:** جمع و ضرب و مانندشان و قواعد
  ProductMode و SumMode و CastBeforeSum اجرا نمی‌شوند؛
  ویژگی‌های fimath فقط ذخیره و در ساخت fi به کار می‌روند.
- **D4 — حالت quantizer به‌روز نمی‌شود:** `Max` و `Min` و
  `NOperations` و `NOverflows` و `NUnderflows` پس از
  `quantize` ثابت می‌مانند (ساختار کپی است) و مقدار آغازین
  Max و Min حدس این لاین است.
- **D5 — ویژگی اضافه و کاسته:** فیلدهای `Data` و
  `StoredInteger` و `FixedKind` و `HasLocalFimath` اضافه‌اند؛
  numerictype شناور و scaled-double و boolean و کوانتیزهٔ
  quantizer شناور و تکی و دوتایی ساخته نشده‌اند و خطا
  می‌دهند.
- **D6 — ماتریس نویسه‌ای نیست:** `bin` و `hex` و `oct` و
  `dec` و `sdec` و `num2bin` برای آرایه سلول ستونی
  برمی‌گردانند نه ماتریس نویسه‌ای؛ فیلدهای دادهٔ fi آرایه‌ای
  فقط عنصر نخست را نشان می‌دهند و `Value` حدس قالب است.
- **D7 — سراسری نیست:** `globalfimath` و
  `resetglobalfimath` و `removeglobalfimathpref` و
  `savefipref` ساخته نشده‌اند و `fipref` در نشست نمی‌ماند و
  DataTypeOverride آن بر ساخت fi اثر ندارد.
- **D8 — فراتر از double و نام‌های جامانده:** عدد ذخیره‌شدهٔ
  WordLength بیش از ۵۳ بیت دقت double را از دست می‌دهد و
  FractionLengthهای کرانه‌ای شیب را زیرریز می‌کنند؛
  `unitquantize` و `assignmentquantizer` و `exponentlength`
  و `exponentbias` و `tostring` ساخته نشده‌اند و
  FractionLength بهترین دقت برای مقدار صفر و تفسیر جست‌وجوی
  بهترین دقت حدس این لاین است.
