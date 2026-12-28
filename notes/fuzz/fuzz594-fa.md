# گام ۵۹۴ — هستهٔ محاسباتی Risk Management Toolbox: بازار و اعتبار و بیمه (لاین ۲)

## شاهد و روش

هستهٔ محاسباتی Risk Management Toolbox غایب بود: در آغاز این
لاین شمار builtinها ۴٬۷۱۴ بود و هر سی‌وچهار نام این گام غایب
بودند (`exist` صفر). این گام ساخت: `valueAtRisk` و
`expectedShortfall` و `asrf` و `concentrationIndices` و
`transprob` و `transprobbytotals` و `transprobgrouptotals` و
`transprobprep` و `cdsbootstrap` و `cdsprice` و `cdsspread`
و `cdsrpv01` و `creditDefaultCopula` و
`creditMigrationCopula` و `portfolioRisk` و
`riskContribution` و `confidenceBands` و `varbacktest` و
`esbacktest` و `esbacktestbysim` و `esbacktestbyde` و
`developmentTriangle` و `chainLadder` و `expectedClaims` و
`bornhuetterFerguson` و `capeCod` و `linkRatios` و
`linkRatioAverages` و `cdfSummary` و `ultimateClaims` و
`unpaidClaims` و `ibnr` و `fullTriangle` و `portfolioECL`؛
سهم این لاین +۳۴ نام و شمار builtinها با این سهم از ۴٬۷۱۴ به
۴٬۷۴۸ رسید (پیش از سهم لاین‌های موازی همان اجرا).

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `valueAtRisk` و `expectedShortfall` از
R2025a با توزیع `normal` و `t` (درجهٔ آزادی دست‌کم ۳) و
`empirical` با `InputData` سطری و خروجی زیان مثبت؛ `asrf` با
`EAD` پیش‌فرض ۱ و `VaRLevel` پیش‌فرض 0.999 و سرمایه برابر
VaR منهای زیان موردانتظار و همبستگی دارایی `R` که جذرش
همبستگی با عامل است؛ `concentrationIndices` با `CRIndex`
پیش‌فرض ۱ و `HKAlpha` پیش‌فرض 0.5 و هفت شاخص CR و Deciles
و Gini و HH و HK و HT و TE و خروجی دوم Lorenz؛ `transprob`
با خروجی درصد و الگوریتم `duration` و `cohort` و برچسب
پیش‌فرض AAA تا D و ساختار totals با `totalsVec` و
`totalsMat` و `algorithm`؛ CDS با `RecoveryRate` پیش‌فرض
0.4 و `Period` پیش‌فرض ۴ و `Basis` پیش‌فرض ۲ (actual/360) و
اسپرد بر حسب نقطهٔ پایه و `cdsbootstrap` از اسپرد یا
upfront و اسپرد استاندارد؛ کوپولای نکول
(`EAD,PD,LGD,Weights`) و مهاجرت
(`migrationValues,ratings,transitionMatrix,LGD,Weights`) با
`VaRLevel` پیش‌فرض 0.95 و `riskContribution` با
`VaRWindow` پیش‌فرض 0.05 و سهم‌هایی که جمعشان سنجهٔ سبد
است؛ بک‌تست VaR و ES با `VaRLevel` پیش‌فرض 0.95 و آمارهٔ
نامشروط Acerbi–Szekely؛ مثلث توسعه با `SelectedLinkRatio`
میانگین سادهٔ پیش‌فرض و `TailFactor` برابر ۱ و چهار روش
chain ladder و expected claims (خسارت آغازین پیش‌فرض
میانگین نهایی گزارش‌شده و پرداخت‌شده) و
Bornhuetter–Ferguson و Cape Cod (نسبت خسارت از حق‌بیمهٔ
مصرف‌شده)؛ و `portfolioECL` از PD حاشیه‌ای و LGD و EAD با
تنزیل نرخ بهرهٔ مؤثر. ثبت ماژول با glob خودکار `ext_*.py`
در `mr.py` است؛ `mr.py` و `aot.py` دست نخوردند و هیچ نام
موجودی override نشد (`simulate` و `getScenarios` و
`summary` موجود از پیش بودند و دست نخوردند).

شاهد، فازینگ بذردار سه‌بذری (594594 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است: ۱۲۳ کیس و
۷٬۹۵۱ عنصر و ناهمخوانی از ۷٬۹۵۱ (نبود نام) به صفر، به‌علاوهٔ
۲۶ کیس ورودی نامعتبر قیدشکن. مرجع مستقل در نگهبان از این
قرار است: توزیع نرمال و t از scipy و ES توزیعی با انتگرال
عددی چندک و دم تجربی با شمارش کسری؛ فرمول بستهٔ ASRF و
شاخص‌های تمرکز (Gini از اختلاف دوبه‌دو)؛ شمارش مستقیم گذار
و نمایی ماتریسی مولد duration؛ پای حفاظت CDS با کوادراتور
scipy روی قطعه‌های خطر و بوت‌استرپ وارون از اسپردهای ساخته
از خطر معلوم؛ امید تحلیلی کوپولا (زیان موردانتظار
`PD·EAD·LGD` و ارزش موردانتظار مهاجرت از سطر گذار) با
تلرانس شش خطای استاندارد مونت‌کارلو و جمع سهم‌ها برابر
سنجهٔ سبد؛ شمارش شکست و آمارهٔ Z بک‌تست؛ و فرمول‌های بستهٔ
ذخیره‌گیری بیمه و ECL حلقه‌ای. مثال‌های عددی مستند
MathWorks نیز جدا وارسی شدند و همه نشستند: VaR نرمال
استاندارد در 0.95 و 0.975 و 0.99 برابر 1.6449 و 1.9600 و
2.3263؛ ES همان برابر 2.0627 و 2.3378 و 2.6652؛ VaR توزیع
t با پنج درجهٔ آزادی برابر 2.0150 و 2.5706 و 3.3649؛ و
`concentrationIndices` برای سبد کاملاً متنوع پنج‌تایی
CR و HH و HK و HT برابر 0.2 و Gini و TE صفر، و برای سبد
کاملاً متمرکز Gini برابر 0.8 و TE برابر 1.6094 و با
`ScaleIndices` هر پنج شاخص برابر ۱. دوازده نام باورپذیر اما
بی‌سند رد شدند و `exist` صفرشان قید خورد:
`transprobtothresholds` و `thresholdstotransprob` و
`concentrationIndex` و `herfindahlIndex` و
`giniCoefficient` و `kupiecTest` و `christoffersenTest` و
`trafficLightTest` و `cdsHazard` و `defaultThreshold` و
`portfolioVaR` و `expectedCreditLoss`. نگهبان ۱۲ تست دارد:
۵ گذر و ۷ شکست موردانتظار برای نقص‌های D1 تا D7؛ هر ۳۴
مثال راهنما خودبسنده‌اند و اجرا شدند.

## کاتالوگ انحراف‌ها

- **D1 — اشیای ریسک ساختارند، نه کلاس.** کوپولا و بک‌تست و
  مثلث و روش‌های بیمه ساختارند و `isa` و متد و ویژگی
  به‌هم‌پیوستهٔ MATLAB را ندارند؛ جدول‌های خروجی
  (`concentrationIndices` و `portfolioRisk` و
  `riskContribution` و `confidenceBands`) جدول واقعی‌اند.
  نگهبان دارد (شکست موردانتظار).
- **D2 — شیء توزیع `makedist` و اصلاح نمونهٔ متناهی
  تجربی.** `valueAtRisk` و `expectedShortfall` صورت رشته‌ای
  normal و t و empirical و ساختار pdobj را می‌پذیرند، اما
  `makedist` در تراز نیست و توزیع‌های piecewise-linear و
  kernel ساخته نمی‌شوند؛ و VaR تجربی با درون‌یابی خطی چندک
  و ES با میانگین کسری دم است، حال آن‌که MATLAB اصلاح
  نمونهٔ متناهی مرجع [7] صفحهٔ رسمی را اعمال می‌کند که
  صورت دقیقش از صفحه به دست نیامد. نگهبان دارد (شکست
  موردانتظار، برای `makedist`).
- **D3 — ورودی جدولی و متنی `transprob` و شمارش روز.**
  دادهٔ رتبه ماتریس عددی `[id date rating]` یا ساختار
  `prepData` است، نه جدول ID/Date/Rating با رتبهٔ متنی؛
  زمان duration با سال 365.25 روزه شمرده می‌شود و
  `snapsPerYear` در cohort قرارداد ثبت‌شده است (توان
  `transInterval` صحیح). نگهبان دارد (شکست موردانتظار).
- **D4 — دیسپچ `simulate` کوپولا نیست.** `simulate` موجود
  مفسر زنجیرهٔ dtmc است و روی شیء کوپولا نمی‌نشیند؛
  شبیه‌سازی با `NumScenarios` و `Seed` و `Copula` در خود
  سازنده انجام می‌شود و جریان rng با MATLAB یکی نیست و
  تبدیل کوپولای t تقریبی است. نگهبان دارد (شکست
  موردانتظار).
- **D5 — تقویم CDS ساده‌شده است.** تاریخ‌ها به سال کسری
  365.25 روزه بدل می‌شوند؛ `Basis` فقط کسر تعهد را
  تقریب می‌زند و تعدیل روز کاری و تاریخ IMM و
  `StartDate` و `CleanRPV01` و `ZeroCompounding` اعمال
  نمی‌شوند و تاریخ پرداخت کسری است، نه تاریخ کاری صحیح.
  نگهبان دارد (شکست موردانتظار).
- **D6 — مثلث توسعه ماتریس عددی است، نه جدول خسارت.**
  `developmentTriangle` ماتریس مربعی تجمعی با NaN در نیمهٔ
  آینده می‌گیرد، نه جدول Origin/Development/Claims؛ و
  `linkRatios` و `cdfSummary` ماتریس عددی برمی‌گردانند، نه
  جدول برچسب‌دار. نگهبان دارد (شکست موردانتظار).
- **D7 — `portfolioECL` ماتریس عددی است و سناریو ندارد.**
  ورودی‌ها ماتریس وام×دوره‌اند، نه جدول‌های IDدار؛ و
  وزن‌دهی سناریوهای کلان با `ScenarioProbabilities` خطای
  صریح می‌دهد و عدد ساخته نمی‌شود. نگهبان دارد (شکست
  موردانتظار).
- **D8 — بک‌تست‌ها جدول مقدار بحرانی و دیسپچ آزمون
  ندارند.** اشیای `varbacktest` و `esbacktest` و
  `esbacktestbysim` و `esbacktestbyde` شمار شکست و نسبت و
  آمارهٔ Z را در فیلد نگه می‌دارند، اما `runtests` و
  `summary` موجود مفسر روی آن‌ها نمی‌نشینند، جدول‌های
  مقدار بحرانی Acerbi–Szekely و p-value ساخته نمی‌شوند،
  قید ۲۰۰ تا ۵۰۰۰ مشاهده اعمال نمی‌شود و شبیه‌سازی توزیع
  در صورت bysim/byde بازتولید نشده است. نگهبان ندارد؛
  مقدار بحرانی وریفای‌شده‌ای برای قید در دست نیست و عدد
  ساخته نمی‌شود.
