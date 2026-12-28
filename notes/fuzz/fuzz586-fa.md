# گام ۵۸۶ — ماندهٔ مستند Financial Toolbox: بهینه‌سازی سبد (لاین ۲)

## شاهد و روش

هستهٔ Financial Toolbox پیش‌تر پوشش یافته بود (گام ۴۴۲ و
۴۴۵: بلک-شولز و اوراق و جریان نقدی) و دوباره ساخته نشد؛
خانوادهٔ بهینه‌سازی سبد به‌کلی غایب بود: در آغاز این لاین
شمار builtinها ۴٬۶۱۷ بود و هر سی‌وچهار نام این گام غایب
بودند. این گام ساخت: `Portfolio` و `PortfolioCVaR` و
`PortfolioMAD` و `setAssetList` و `setInitPort` و
`setDefaultConstraints` و `setAssetMoments` و `setBounds` و
`setBudget` و `setEquality` و `setInequality` و
`setTurnover` و `setOneWayTurnover` و `setMinMaxNumAssets` و
`setProbabilityLevel` و `setScenarios` و `getBounds` و
`getBudget` و `getScenarios` و `getAssetMoments` و
`checkFeasibility` و `estimateBounds` و
`estimateAssetMoments` و `estimateScenarioMoments` و
`estimatePortReturn` و `estimatePortRisk` و
`estimatePortStd` و `estimatePortVaR` و
`estimatePortMoments` و `estimateFrontier` و
`estimateFrontierByReturn` و `estimateFrontierByRisk` و
`estimateFrontierLimits` و `estimateMaxSharpeRatio`؛ سهم
این لاین +۳۴ نام، پیش از سهم لاین‌های موازی همان اجرا، و
شمار builtinها از ۴٬۶۱۷ به ۴٬۶۵۱ رسید.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `Portfolio` میانگین-واریانس مارکویتز با
`AssetMean` و `AssetCovar` و `RiskFreeRate`؛ `PortfolioCVaR`
با سناریوهای سطری (هر سطر یک سناریو) و `ProbabilityLevel` و
ریسک CVaR در آن سطح؛ `PortfolioMAD` با ریسک میانگین انحراف
مطلق از میانگین؛ `setDefaultConstraints` یعنی وزن نامنفی و
مجموع یک (کران پایین صفر و بودجهٔ یک و کران بالا ضمنی)؛
`setBounds` با `BoundType` از `Simple` و `Conditional`
(نیمه‌پیوسته: وزن صفر یا میان دو کران)؛ `setBudget` و
`setEquality` و `setInequality` و `setTurnover` و
`setOneWayTurnover` و `setMinMaxNumAssets` قیدهای بودجه و
خطی و گردش و کاردینالیتی؛ `estimateFrontier` با `NumPorts`
پیش‌فرض ۱۰؛ `estimateFrontierLimits` با `Choice` از `Both`
و `Min` و `Max`؛ `estimateFrontierByReturn` و
`estimateFrontierByRisk` با هدف بازده و ریسک؛
`estimateMaxSharpeRatio` با `RiskFreeRate` پیش‌فرض صفر؛
`estimatePortMoments` با خروجی `[ریسک، بازده]`؛ و خروجی‌های
`[pwgt,pbuy,psell]` در برآوردگرهای مرز. فرمول CVaR از
Rockafellar-Uryasev و MAD از Konno-Yamazaki و بیشینهٔ شارپ
از تبدیل Charnes-Cooper است؛ QP میانگین-واریانس با نقطهٔ
درونی پریمال-دوگان Mehrotra و پولیش برابری، LPها با HiGHS
(scipy) و کاردینالیتی و `Conditional` با شمارش زیرمجموعهٔ
دقیق حل می‌شوند. ثبت ماژول با glob خودکار `ext_*.py` در
`mr.py` است؛ `mr.py` و `aot.py` دست نخوردند و هیچ نام
موجودی override نشد.

شاهد، فازینگ بذردار سه‌بذری (586586 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است: ۲۷۶ کیس و
۱۱٬۴۵۶ عنصر و ناهمخوانی از ۱۱٬۴۵۶ (نبود نام) به صفر،
به‌علاوهٔ ۲۲ کیس ورودی نامعتبر قیدشکن. بخش‌ها در هر بذر:
۱۸ کیس میانگین-واریانس (شش مسئلهٔ تصادفی با سقف وزن در دو
تای آن‌ها) با مرز و `estimateFrontierByReturn` و
`estimateFrontierByRisk` و شارپ در برابر فرمول‌بندی SLSQP
مستقل و ریسک و بازده و شدنی‌بودن سبدهای تصادفی در برابر
فرمول مستقیم؛ کمینهٔ واریانس تحلیلی
‎Σ⁻¹1/(1'Σ⁻¹1)‎ در حالت درونی؛ `estimateAssetMoments` با و
بی‌`MissingData` در برابر میانگین و کوواریانس نمونه‌ای و
زوج‌کامل NumPy؛ قید نابرابری و `estimateBounds` در برابر LP
مستقل؛ گردش کل در برابر SLSQP (هدف و شدنی‌بودن، چون مرجع
SLSQP در قید نامنرم گردش خودش نادقیق است)؛ کاردینالیتی و
`Conditional` در برابر شمارش زیرمجموعه با SLSQP؛ هزینهٔ
خرید و فروش در بازده خالص در برابر فرمول مستقیم؛ ۳۲ کیس
CVaR و MAD (هر یک چهار مسئلهٔ سناریویی ۸۰ سناریو در چهار
دارایی و `ProbabilityLevel` از ۰٫۹ و ۰٫۹۵) با ریسک در برابر
میانگین دم مرتب‌شدهٔ مستقل (نه کمینه‌سازی نامزد
Rockafellar-Uryasev ماژول) و VaR و انحراف معیار و گشتاور
سناریو مستقیم و مرز و `estimateFrontierByRisk` در برابر LP
با چیدمان متغیر متفاوت و شارپ در برابر بیشینه‌سازی نسبت با
SLSQP؛ و رفت‌وبرگشت setter و getterها. دوازده نام بی‌سند
رد شد و `exist` صفر می‌دهند: `estimatePortCVaR` و
`maxSharpePortfolio` و `efficientFrontierWeights` و
`setRiskFreeRate` و `getRiskFreeRate` و `setAssetMean` و
`setAssetCovar` و `portfolioRisk` و `portfolioReturn` و
`estimateVaR` و `estimateCVaR` و `frontierPortfolios`.
نگهبان `test_fuzz586.py` یازده تست دارد: چهار گذر و هفت
شکست مورد انتظار. مثال راهنمای هر سی‌وچهار نام خودبسنده
اجرا شد و هر سی‌وچهار گذشت.

## کاتالوگ انحراف‌ها

- D1: هر سه شیء به جای کلاس MATLAB ساختار برمی‌گردانند
  (میدان `Class` و ویژگی‌ها به صورت میدان)؛ نمایش شیء و
  روش‌های کلاس نیستند و ساخت بدون پرانتز (`p=Portfolio;`)
  در این مفسر کار نمی‌کند. نگهبان دارد.
- D2: قیدهای گروهی و نسبت گروهی (`setGroups` و
  `setGroupRatio` و `addGroups` و `addGroupRatio` و
  ویژگی‌های `Group*` و بودجهٔ شرطی) ساخته نشدند و ویژگی
  گروهی در سازنده خطای نام‌دار می‌دهد. نگهبان دارد.
- D3: شبیه‌سازی سناریو (`simulateNormalScenariosByData` و
  `simulateNormalScenariosByMoments`) ساخته نشد؛ سناریو
  فقط با `setScenarios` یا ویژگی `Scenarios` می‌نشیند و
  احتمال سناریو پشتیبانی نمی‌شود. نگهبان دارد.
- D4: `addEquality` و `addInequality` و `setSolver` و
  `setSolverMINLP` ساخته نشدند و `setCosts` موجودِ دامنهٔ
  دیگر override نشد؛ هزینهٔ معامله فقط از ویژگی‌های
  `BuyCost` و `SellCost` سازنده می‌نشیند. نگهبان دارد.
- D5: `estimateMaxSharpeRatio` با گردش یا هزینهٔ معامله
  خطای نام‌دار می‌دهد (تبدیل Charnes-Cooper همگن نیست) و
  وقتی بازده اضافی مثبت شدنی نیست نیز خطای نام‌دار است.
  نگهبان دارد.
- D6: `plotFrontier` ساخته نشد؛ مرز فقط عددی برمی‌گردد.
  نگهبان دارد.
- D7: کاردینالیتی و `Conditional` با شمارش دقیق
  زیرمجموعه حل می‌شوند و سقف ۲۰٬۰۰۰ زیرمجموعه دارند؛
  مسئلهٔ MINLP بزرگ (مانند ۳۰ دارایی با
  `MaxNumAssets` برابر ۱۵) خطای نام‌دار می‌دهد. نگهبان
  دارد.
- D8: فاصله‌گذاری `estimateFrontier` (هدف‌های بازده
  خطی میان دو سر مرز در این ماژول) و تعریف آمارهٔ ترتیبی
  VaR و `UpperBound` برابر بی‌نهایتِ ذخیره‌شده در
  `setDefaultConstraints` و پیش‌فرض `MissingData` در
  `estimateAssetMoments` (خطای نام‌دار بر دادهٔ NaN) و
  تلرانس ۱e-8 در `checkFeasibility` و بسط اسکالر در
  `getBounds` و پیش‌فرض ۰٫۹۵ در `ProbabilityLevel` و
  سبد آغازین صفر وقتی هزینه هست و `InitPort` نیست و خطای
  نام‌دار بر هدف ریسک ناشدنی در `estimateFrontierByRisk`
  تعریف ثبت‌شدهٔ همین ماژول‌اند و با MATLAB سنجیده
  نشده‌اند. نگهبان ندارد.
