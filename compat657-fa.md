# گام ۶۵۷ — سازگاری Fuzzy Logic Toolbox: نقص‌های D1 تا D8

شاهد نخست: نگهبان `test_compat657.py` با ۲۰ آزمون سبز است
(۱۲ گذر و ۸ شکست موردانتظار سنجاق، یکی برای هر نقص) و مثال
راهنمای هر ۱۸ override و ۲ نام تازه اجرا و سبز شد. مجموعهٔ
`test_fuzz654.py` خط فاز
`cases=36 elements=55548 mismatches=0` را عیناً مانند گام
۶۵۴ داد؛ هفت سنجاق D2 تا D8 آن برداشته شد، چون صورت‌های
مستند اکنون می‌گذرند، و سنجاق D1 ماند (۱۲ آزمون: ۱۱ گذر و
۱ سنجاق). آزمون‌های فازی پیشین `test_compat413.py` و
`test_compat513.py` و `test_fuzz410.py` و `test_fuzz510.py`
نیز سبزند (۶۴ آزمون، ۳ سنجاق قدیمی). هجده override و دو نام
تازهٔ مستند (`getTunableValues` و `setTunableValues`) در
`ext_compat657.py` ثبت شد؛ شمار builtin در آغاز لاین ۵۱۷۹
بود و این لاین دقیقاً ۲ افزود (۵۱۸۱ به‌تنهایی)؛ شمار جاری
هنگام شمارش ۵۲۰۶ است و افزایش دیگر از لاین‌های موازی آمده
است. `mr.py` و `ext_fuzz654.py` دست نخورد و صورت‌های
استاندارد گام ۶۵۴ تا حد امکان به نسخهٔ اصلی سپرده می‌شوند.
هر هشت نقص نیمه‌بسته‌اند مگر D1 که سنجاق ماند.

## حکم هر نقص

### D1 — راه‌اندازهای GUI: سنجاق

هفت راه‌انداز `fuzzy` و `mfedit` و `ruleedit` و `ruleview`
و `surfview` و `anfisedit` و `findcluster` همچنان توصیف‌گر
ساختاری با `Type='gui'` برمی‌گردانند و پنجره‌ای باز
نمی‌شود؛ سنجاق شکل پنجره در نگهبان ماند.

### D2 — روش‌های tunefis و آموزش قاعده: نیمه‌بسته

هر پنج روش مستند واقعاً اجرا می‌شود: `ga` و `particleswarm`
و `patternsearch` و `simulannealbnd` با بهینه‌ساز قطعی
بذردار همین ماژول (سقف ۴۰۰ ارزیابی) و `anfis` با سپردن به
`anfis` موجود، فقط برای سوگنوی نوع یک تک‌خروجی و فقط
`tuning` و `rmse` طبق سند. شاهد روی دادهٔ `sin(x)` با
FIS سوگنوی ۲ قاعده‌ای: RMSE از ۰٫۱۵۵۷ به ترتیب به
۰٫۱۰۴۶ (ga، ۴۲۰ ارزیابی) و ۰٫۱۳۴۳ (particleswarm، ۳۸۴)
و ۰٫۰۶۴۹ (patternsearch، ۴۰۰) و ۰٫۰۷۱۸
(simulannealbnd، ۴۰۰) و ۰٫۱۳۶۳ (anfis، ۱۰ دوره) رسید و
خلاصه `Method` واقعی را می‌دهد.
`OptimizationType='learning'` قاعده‌ها را تا `NumMaxRules`
می‌آموزد و قاعده‌های با پیش‌فرض یکسان حذف می‌شوند؛ شاهد:
FIS ممدانی با پیامدهای وارونه و `NumMaxRules=3` از RMSE
۰٫۶۰۰۶ به ۰٫۱۱۷۸ رسید و ۳ قاعده ماند. `DistanceMetric`
هر سه مقدار `rmse` و `norm1` و `norm2` را دارد و هزینهٔ
خلاصه با همان سنجه است. نیمهٔ باز: شیء `MethodOptions` هر
روش و `KFoldValue` و اعتبارسنجی ساخته نشد و `UseParallel`
پذیرفته ولی سری اجرا می‌شود؛ سنجاق `MethodOptions` ماند.

### D3 — mf2mf: نیمه‌بسته

هر ۱۳ نوع مستند (`trimf` و `trapmf` و `gaussmf` و
`gauss2mf` و `gbellmf` و `sigmf` و `dsigmf` و `psigmf` و
`pimf` و `smf` و `zmf` و `linsmf` و `linzmf`) با تطابق
تحلیلی گذر نیم‌ارتفاع و سکوی اوج تبدیل می‌شود و برای
`gbellmf` گذر یک‌چهارم‌ارتفاع نیز تطابق می‌یابد تا `b=2`
ثابت نباشد؛ نامتقارنی در هدف‌های نامتقارن حفظ می‌شود.
شاهد با فرمول مستقل پایتون خالص: `trimf [0 2 8]` به
`trapmf [0 2 2 8]` بدل شد و مقدار در هر دو گذر نیم‌ارتفاع
۱ و ۵ دقیقاً ۰٫۵ است؛ `sigmf [2 5]` به `trimf` سه‌پارامتری
بدل شد و تبدیل هر ۱۳ نوع به `gaussmf` متناهی و مثبت بود.
صورت سه‌ورودی قدیمی `mf2mf(params,intype,outtype)` نیز
کار می‌کند. نیمهٔ باز: جدول دقیق تبدیل MathWorks (تابع در
R2024b حذف شده) بازتولید نشده و تغییر `Type` در `fismf`
پارامترها را خودکار تبدیل نمی‌کند؛ سنجاق آن ماند.

### D4 — fistree و ارزیابی درخت: نیمه‌بسته

`fistree` اتصال صریح Nx2 رشته‌ای با صورت «fis/output» و
«fis/input» می‌پذیرد و فیلدهای مستند `Name` (پیش‌فرض
`fistreemodel`) و `FIS` و `Inputs` و `Outputs` و
`DisableStructuralChecks` را دارد؛ پیوند هم‌نام گام ۶۵۴
نیز می‌ماند. `evalfis` درخت را توپولوژیک ارزیابی می‌کند؛
شاهد: درخت دو FIS ممدانی با اتصال
`fis1/output1` به `fis2/input1` روی ورودی
`[0.5 0.2 0.7]` مقدار ۰٫۱۵۵۲۹۶۱۷ داد، عین زنجیرهٔ دستی
`evalfis(f2,[evalfis(f1,[0.5 0.2]) 0.7])`، با ۳ ورودی
بیرونی و ۱ خروجی. نیمهٔ باز: `Connections` همچنان آرایهٔ
ساختار گام ۶۵۴ است، نه ماتریس رشته‌ای Nx2 مستند (سنجاق
ماند) و `FuzzyInferenceSystems` به‌عنوان نام قدیمی کنار
`FIS` نگه داشته شده است.

### D5 — تنظیمات قابل‌تنظیم: نیمه‌بسته

`getTunableSettings` شکل مستند را می‌دهد: `VariableSettings`
با `Type` و `Name` و `MembershipFunctions` و `FISName` و
پارامتر `NumericParameters` با `Minimum=-Inf` و
`Maximum=Inf` و `Free=1` و `RuleSettings` با `Index` و
`Antecedent` و `Consequent` از نوع `ClauseParameters` با
`AllowNot=0` و `AllowEmpty=1` و `Free=1`؛ `class` نام‌های
`fuzzy.tuning.VariableSettings` و
`fuzzy.tuning.RuleSettings` را می‌دهد و `[in;out;rule]`
الحاق می‌شود (شاهد: FIS دوورودی‌تک‌خروجی ۱۲ عنصر داد).
`tunefis` ماسک `Free` و کران `Minimum`/`Maximum` و تنظیم
قاعده را اعمال می‌کند؛ شاهد: `Free(1)=0` سیگما را دقیقاً
ثابت نگه داشت و `Maximum` مرکز را به ۱ بست، و تنظیم
قاعده‌تنها (MFها خاموش با `setTunable`) RMSE را از
۰٫۴۷۷۵ به ۰٫۱۱۷۸ رساند و پیامد قاعدهٔ نخست ۳ شد.
`getTunableValues` و `setTunableValues` مستند افزوده شد و
رفت‌وبرگشت ۲۴ مقداری FIS تک‌ورودی دقیق بود. نیمهٔ باز:
تنظیمات ساختارند نه شیء واقعی (`isstruct` یک است؛ سنجاق
ماند) و کران پیش‌فرض هنگام تنظیم بازهٔ متغیر است.

### D6 — genfis1/2/3: نیمه‌بسته

`genfis2` صورت مستند `genfis2(Xin,Xout,radii,xBounds,
options)` را با `radii` برداری به ازای هر بعد و `xBounds`
ماتریس 2×N و `options` قدیمی
`[squash accept reject verbose]` می‌پذیرد و صورت دادهٔ
گام ۶۵۴ با `radii` برداری نیز کار می‌کند؛ شاهد هر دو صورت
۴ قاعده داد. `genfis3` صورت مستند
`genfis3(Xin,Xout,type,numClusters,options)` را با `type`
ممدانی/سوگنو و `numClusters` عدد یا `'auto'` (خوشه‌بندی
کاهشی با radii 0.5 طبق سند) و `options` FCM می‌پذیرد؛
شاهد: ممدانی ۳ خوشه‌ای ۳ قاعدهٔ `gaussmf` و `'auto'`
۴ قاعده داد و نوع MF ورودی طبق سند `gaussmf` ثابت است.
`genfis1` آرگومان چهارم `outmftype` و `inmftype` به ازای
هر ورودی گرفت. نیمهٔ باز: `PartitionMatrix` در
`genfisOptions` خوشه‌بندی FCM ساخته نشد؛ سنجاق ماند.

### D7 — تبدیل نوع دوم: نیمه‌بسته

`convertToStruct` عدم‌قطعیت نوع دوم را نگه می‌دارد:
`UpperParameters` و `LowerScale` و `LowerLag` هر MF و
`TypeReductionMethod` سامانه؛ `convertfis` آن را به FIS
نوع دوم برمی‌گرداند. شاهد: `mamfistype2` تک‌ورودی با
`LowerScale=0.8` و `LowerLag=0.1` رفت‌وبرگشت شد و
بیشینهٔ اختلاف `evalfis` روی سه نقطه دقیقاً صفر بود و
کلاس برگشتی `mamfistype2` است. نیمهٔ باز: پیش‌فرض
`LowerScale` در سازندهٔ موجود ۰٫۸ است، نه ۱ مستند؛ سنجاق
ماند و شکل فیلدهای ساختار قدیمی همچنان تقریبی است.

### D8 — شیء گزینه‌ها: نیمه‌بسته

`evalfis` شیء `evalfisOptions` و صورت نام-مقدار
`'NumSamplePoints'` را واقعاً می‌خواند؛ شاهد: روی FIS
ممدانی با `NumSamplePoints=11` خروجی ۰٫۱۲۸۵۷۱۴۳ شد،
متفاوت از ۰٫۱۵۵۲۹۶۱۷ پیش‌فرض و برابر صورت نام-مقدار.
پیام‌های `EmptyOutputFuzzySetMessage` و
`NoRuleFiredMessage` و `OutOfRangeInputValueMessage` با
سه حالت `warning` و `error` و `none` اعمال می‌شود
(شاهد: حالت `error` روی ورودی بیرون‌بازه خطا داد و حالت
`none` هیچ خروجی هشداری نداد). `gensurf` شیء
`gensurfOptions` مستند را با `InputIndex` و `OutputIndex`
و `NumGridPoints` اسکالر یا بردار دوتایی و
`ReferenceInputs` و `NumSamplePoints=101` می‌خواند؛ شاهد:
سطح دو ورودی با شبکهٔ `[5 7]` ماتریس 7×5 و سطح تک‌ورودی
بردار 5×1 داد. `class` هر دو شیء گزینه را نام می‌برد.
نیمهٔ باز: `plotfis` همچنان توصیف‌گر ساختاری است و شکل
نمی‌کشد؛ سنجاق ماند.

## فایل‌ها

- `ext_compat657.py` تازه: ۱۸ override و ۲ نام تازه.
- `test_compat657.py` تازه: نگهبان ۲۰ آزمونی
  (۱۲ گذر و ۸ سنجاق).
- `test_fuzz654.py`: هفت سنجاق D2 تا D8 برداشته شد؛
  گزاره‌های فاز دست نخورد و ناهمخوانی همچنان 0/55548 است.
- `compat657-fa.md` تازه: همین گزارش.
- هیچ فایل دیگری دست نخورد؛ کامیت و پوش نشد.

منابع قرارداد: صفحه‌های MathWorks برای `tunefisOptions`
(پنج روش و `learning` و `NumMaxRules` و سنجه‌ها) و
`getTunableSettings` و مثال انتخاب پارامترها
(`Minimum=-Inf` و `AllowNot` و `AllowEmpty`) و `evalfis`
(درخت و اتصال رشته‌ای) و مثال تنظیم درخت FIS (فیلدهای
`fistree`) و `genfis2` و `genfis3` (صورت Xin/Xout و
`xBounds` و `'auto'`) و `gensurf` و `gensurfOptions`
(فیلدها و پیش‌فرض‌ها) و حذف `mf2mf` در R2024b. هیچ ادعای
برابری با جدول تبدیل MathWorks، شیء واقعی تنظیمات، ماتریس
رشته‌ای `Connections` و پنجرهٔ GUI نشده است.
