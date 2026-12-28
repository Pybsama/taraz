# گام ۵۹۷ — سازگاری Risk Management Toolbox: باقی‌مانده‌های گام ۵۹۴

## حکم

باقی‌مانده‌های D1 تا D8 گام ۵۹۴ در `ext_compat597.py`
رسیدگی شد. شش پین `test_fuzz594.py` برداشته شد (D1 و D2 و
D3 و D4 و D5 و D7)، چون گزارهٔ هر پین اکنون به‌راستی
برقرار است؛ پین D6 ماند، زیرا انتظار خودش
(`LatestDiagonal(1)` برابر ۱۰۰) با مقدار مستند
LatestDiagonal برای همان داده (۱۵۰، آخرین مقدار دورهٔ
مبدأ یکم) ناسازگار است و پین اکنون سند همین ناسازگاری
است، نه نقص. هر هشت مورد **نیمه‌بسته** داوری می‌شود، زیرا
برای هر یک باقی‌ماندهٔ نام‌برده‌ای می‌ماند. نام تازه:
**دو** (`makedist` و `unconditional`)؛ شمار builtinها از
۴٬۷۴۸ به ۴٬۷۵۰ رسید.

## شاهد عددی

- بازاجرای کامل `test_fuzz594.py`: **۱۲۳ کیس، ۷٬۹۵۱
  عنصر، صفر ناهمخوانی**؛ ۱۲ آزمون، ۱۱ سبز و ۱ پین
  expectedFailure (D6) مانده است.
- نگهبان `test_compat597.py`: **۳۰ آزمون، ۲۰ سبز و ۱۰
  پین expectedFailure** برای باقی‌مانده‌ها.
- هستهٔ `test_mr.py`: ۱۰۴۵ چک نخست سبز شد و سپس چک
  «DOCS-fa.md: index names every builtin» ایستاد، چون
  ۳۶ نام تازهٔ لاین‌های موازی این اجرا (از جمله
  `makedist` و `unconditional` این لاین) هنوز در شاخص
  DOCS-fa.md نیست؛ همگام‌سازی شاخص کار هماهنگ‌کننده در
  یکپارچه‌سازی است و این لاین DOCS-fa.md را دست نزد.
- برابری‌های دقیق نگهبان: VaR شیء `makedist('Normal')`
  در 0.95 برابر 1.6448536269514722؛ ECL سناریویی عددی
  5.28 و بلوکی 18.4 و جدولی 52 (سهم وام‌ها ۱۲ و ۴۰)؛
  شدت ES موردانتظار 4/3 و مشاهده‌شده 1.5؛ جدول
  `transprob` متنی با ماتریس عددی معادلش در 1e-12
  یکسان؛ میانگین زیان شبیه‌سازی کوپولا با بذر ثابت
  تکرارپذیر و نزدیک زیان موردانتظار تحلیلی 3.8.

## داوری موردبه‌مورد

- **D1 نیمه‌بسته.** پروتکل شیء برای هر یازده نوع ریسک
  (دو کوپولا، چهار بک‌تست، مثلث توسعه و چهار روش
  برآورد) و pdobj هست: `class` و `isa` و `isobject` و
  `properties` و `fieldnames` (بی میدان درونی Type594)
  و `isprop` و `methods` (فهرست مستندِ پیاده‌شده) و
  `disp` و `length` و `size` و `isempty` و `get` و
  `set`؛ برای دیگر ورودی‌ها به نسخهٔ پیشین می‌سپارد.
  جدول `Portfolio` کوپولاها با ستون‌های مستند
  (ID و EAD و PD و LGD و Weights؛ و
  migrationValues و ratings و LGD و Weights) و
  `RatingLabels` و `UseParallel` برابر "off" افزوده
  شد؛ نشاندن `VaRLevel` و `UseParallel` و
  `PortfolioID` و `VaRID` و ویژگی‌های مثلث از قلاب
  انتساب با اعتبارسنجی می‌گذرد و ویژگی‌های
  فقط‌خواندنی خطای نام‌دار می‌دهند. باقی‌مانده: میدان‌های
  اضافی EAD و PD و LGD و Weights و مانند آن‌ها در
  `properties` دیده می‌شوند و مجموعهٔ دقیق مستند نیست
  (پین)، و دیسپچ متدهای pdobj مانند `pdf(pd,x)` نیست
  (پین).
- **D2 نیمه‌بسته.** `makedist` تازه برای `Normal`
  (mu و sigma، پیش‌فرض 0 و 1) و `tLocationScale`
  (mu و sigma و nu، پیش‌فرض 0 و 1 و 5) شیء می‌سازد؛
  کلاسش `NormalDistribution` و
  `tLocationScaleDistribution` است، پارامترها نشاندنی‌اند
  و `valueAtRisk` و `expectedShortfall` هم pdobj ساختهٔ
  makedist و هم pdobj نرمال `fitdist` را می‌پذیرند.
  باقی‌مانده: دیگر توزیع‌های makedist از جمله
  PiecewiseLinear و kernel ساخته نمی‌شوند (پین) و اصلاح
  نمونهٔ متناهی تجربی مرجع صفحهٔ رسمی همچنان به دست
  نیامد و قرارداد خطی گام ۵۹۴ ماند؛ عددی ساخته نشد.
- **D3 نیمه‌بسته.** `transprob` و `transprobprep` جدول
  ID/Date/Rating با ID و تاریخ و رتبهٔ متنی و data
  سلولی Nx3 را می‌پذیرند و با ماتریس عددی معادل دقیقاً
  یک نتیجه می‌دهند؛ برچسب سفارشی مانند IG و SG و D نیز
  هست. باقی‌مانده: `startDate` و `endDate` و
  `snapsPerYear` نابرابر ۱ خطای نام‌دار می‌دهند و
  پیاده‌سازی نشده‌اند (پین startDate) و شمارش سال
  duration همان 365.25 روز خانه است.
- **D4 نیمه‌بسته.** `simulate(cc,NumScenarios)` برای هر
  دو کوپولا با `Copula` و `DegreesOfFreedom` و
  `BlockSize` دیسپچ می‌شود و بذرش از جریان `rng` مفسر
  می‌آید، چنان‌که `rng(seed)` تکرارپذیرش می‌کند؛
  `getScenarios(cc,indices)` ماتریس طرف‌مقابل در
  سناریو می‌دهد و صورت گزینه‌دار `confidenceBands`
  (RiskMeasure و ConfidenceIntervalLevel و NumPoints)
  جدول مستند NumScenarios و Lower و سنجه و Upper را
  می‌سازد. باقی‌مانده: `PortfolioLosses` بردار سطری
  است، نه ستونی NumScenarios در ۱ مستند (پین)، جریان
  rng با MATLAB یکی نیست و تبدیل کوپولای t همان تقریب
  گام ۵۹۴ است.
- **D5 نیمه‌بسته.** تاریخ‌های پرداخت `cdsrpv01` و
  `cdsspread` عدد صحیح‌اند و `BusinessDayConvention`
  با actual (پیش‌فرض) و follow و previous و
  modifiedfollow و modifiedprevious روی آن‌ها اعمال
  می‌شود؛ مقدارهای RPV01 و اسپرد دست نخورد و شاهد فاز
  گام ۵۹۴ صفر ناهمخوانی ماند. باقی‌مانده: تقویم پرداخت
  از کسر سال ساخته و گرد می‌شود، نه برنامهٔ تقویمی
  cfdates؛ `StartDate` و `CleanRPV01` و
  `ZeroCompounding` و مبنای شمارش روز دقیق اعمال
  نمی‌شوند (پین StartDate).
- **D6 نیمه‌بسته.** `developmentTriangle` جدول
  Origin و Development و Claims را با گزینه‌های نام
  ستون می‌پذیرد، `Origin` و `Development` و
  `Description` دارد و LatestDiagonal درست است (برای
  دادهٔ پین گام ۵۹۴: [150;120])؛ نشاندن
  `SelectedLinkRatio` و `TailFactor` عامل‌های CDF را
  به‌روز می‌کند. باقی‌مانده: `linkRatios` و
  `cdfSummary` و `fullTriangle` ماتریس عددی
  برمی‌گردانند، نه جدول برچسب‌دار مستند (پین)، و پین
  D6 گام ۵۹۴ به سبب انتظار نادرست خودش ماند.
- **D7 نیمه‌بسته.** `portfolioECL` وزن‌دهی سناریو را
  دارد: صورت عددی با `ScenarioProbabilities` (ستون‌ها
  بلوک‌های سناریویی هم‌طول) و صورت جدولی IDدار با
  ستون‌های سناریو و `ScenarioNames` و LGD و EAD
  اسکالر-به‌ازای-ID و `InterestRate` اسکالر یا جدولی؛
  جمع احتمال‌ها سنجیده می‌شود و مثال‌ها دقیق نشستند
  (5.28 و 18.4 و 52). باقی‌مانده: خروجی‌ها عدد و بردار
  است، نه جدول‌های totalECL و idECL و periodECL مستند
  (پین).
- **D8 نیمه‌بسته.** `summary` برای هر چهار بک‌تست جدول
  مستند را می‌دهد (برای VaR با FirstFailure و Missing
  و برای ES با ExpectedSeverity و ObservedSeverity با
  تعریف مستند نسبت به VaR در روزهای شکست)؛
  `PortfolioID` پیش‌فرض 'Portfolio' و `VaRID` و `Time`
  برابر 1:NumRows ثبت می‌شود. `unconditional` تازه و
  `runtests(esbacktestbysim)` آزمون نامشروط
  Acerbi–Szekely را با مقدار بحرانی و p-value
  شبیه‌سازی‌شده از توزیع ثبت‌شده اجرا می‌کنند (رد اگر
  آماره از مقدار بحرانی کمتر باشد). باقی‌مانده:
  `runtests` بک‌تست VaR و آزمون‌های جداگانه‌اش (tl و
  bin و pof و tuff و cc و cci و tbf و tbfi) و جدول‌های
  مقدار بحرانی `unconditionalNormal` و
  `unconditionalT` و قید ۲۰۰ تا ۵۰۰۰ مشاهده ساخته
  نشدند و خطای نام‌دار می‌دهند (دو پین)؛ مقدار بحرانی
  وریفای‌نشده‌ای ساخته نشد.

## نام‌های تازه (۲)

`makedist` و `unconditional`. دوازده نام ردشدهٔ گام ۵۹۴
همچنان غایب‌اند و نگهبان نبودنشان را می‌سنجد؛
`unconditionalNormal` و `unconditionalT` و `tl` و
`pof` و `tuff` و `cci` و `tbf` و `tbfi` نیز غایب‌اند.
بازنویسی‌ها هرجا رفتار تازه لازم نیست به نسخهٔ پیشین
می‌سپارند.

## فایل‌ها

- `ext_compat597.py` — پیاده‌سازی، با قلاب انتساب
  `_HANDLE_STRUCT_ASSIGN_HOOK` زنجیره‌شده به قلاب پیشین.
- `test_compat597.py` — نگهبان (۳۰ آزمون، ۱۰ پین).
- `test_fuzz594.py` — شش پین برداشته شد (D1 و D2 و D3 و
  D4 و D5 و D7)؛ پین D6 با شرح ناسازگاری انتظارش ماند و
  سرلوح فایل به‌روز شد.

کامیت نشد و `mr.py` و `aot.py` و فایل‌های لاین‌های دیگر
دست نخورد؛ هماهنگ‌کننده یکپارچه می‌کند.
