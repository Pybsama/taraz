# گام ۵۸۹ — سازگاری Financial Toolbox: اشیای سبد

## حکم

باقی‌مانده‌های D1 تا D8 گام ۵۸۶ در `ext_compat589.py` رسیدگی شد.
هر هفت پین `test_fuzz586.py` برداشته شد، چون گزارهٔ هر پین اکنون
به‌راستی برقرار است؛ با این همه هر هشت مورد **نیمه‌بسته** داوری
می‌شود، زیرا برای هر یک باقی‌ماندهٔ نام‌برده‌ای می‌ماند. نام تازه:
**۱۹**. شمار builtins پیش از گام ۴۶۶۱ بود و با این گام ۴۶۸۰
می‌شود (درخت کنونی با lane هم‌زمان ۵۹۰، ۴۷۱۴ است).

## شاهد عددی

- بازاجرای کامل `test_fuzz586.py`: **۲۷۶ مورد، ۱۱۴۵۶ عنصر،
  صفر ناهمخوانی**؛ ۱۱ آزمون سبز (۷ پین برداشته‌شده در شمار آن‌هاست).
- نگهبان `test_compat589.py`: **۱۷ آزمون، ۱۱ سبز و ۶ پین
  expectedFailure** برای باقی‌مانده‌ها.
- همسایه‌ها: `test_compat585.py` سبز (۸ آزمون، ۵ پین) و
  `test_compat565.py` سبز (۲۷ آزمون، ۵ پین)؛ بازنویسی
  `setCosts` و `getCosts` رفتار vehicleCostmap را نشکسته است.
- مراجع مستقل نگهبان: QP با SLSQP برای گروه و نسبت و بودجهٔ
  مشروط و شارپ گردش‌دار، شمارش زیرمجموعه برای بودجهٔ مشروط،
  بهینهٔ تحلیلی قطری برای کاردینالیتهٔ ۳۰ دارایی
  (واریانس ۰٫۰۰۰۸۳۰۶۸۵۱۳۲۲۹۴۲۴۵)، و MILP مستقل scipy برای
  کاردینالیتهٔ بزرگ CVaR.

## داوری موردبه‌مورد

- **D1 نیمه‌بسته.** سه شیء اکنون کلاس‌دارند (`Portfolio` و
  `PortfolioCVaR` و `PortfolioMAD`) و `class` و `isa` و
  `isobject` و `properties` و `fieldnames` و `methods` و `disp`
  و `length` و `size` و `isempty` و `get` و `set` برای آن‌ها
  پروتکل متلب را دارند و برای دیگر ورودی‌ها به نسخهٔ پیشین
  می‌سپارند. میان‌برهای مستند `mean` و `covar` و `budget` و `lb`
  و `ub` و ویژگی‌های گروهی و مشروط و ردیابی در سازنده پذیرفته
  می‌شود. باقی‌مانده: ساخت بی‌پرانتز (`p=Portfolio;`) و نحو
  نقطه‌ای متد و پنهان‌بودن ویژگی `Scenarios` — هر سه پین‌اند؛
  فیلد `Class` برای سازگاری با شاهد ۵۸۶ در شیء می‌ماند ولی در
  `properties` نیست.
- **D2 نیمه‌بسته.** `setGroups` و `addGroups` و `setGroupRatio`
  و `addGroupRatio` و `getGroups` و `getGroupRatio` و
  `setConditionalBudget` ساخته شد؛ پرکردن کران غایب با بی‌نهایت
  در صورت‌های add چنان‌که مستند است. قید گروه و نسبت به ردیف
  `AInequality` مادی می‌شود؛ بودجهٔ مشروط برای Portfolio با
  شمارش زیرمجموعه (سقف ۲۰۰۰۰) و برای کلاس‌های خطی با MILP
  دقیق حل می‌شود و در `checkFeasibility` سنجیده می‌شود.
  باقی‌مانده: بودجهٔ مشروط بزرگ Portfolio (پین) و بودجهٔ مشروط
  MILP با کران پایین منفی (خطای نام‌دار).
- **D3 نیمه‌بسته.** `simulateNormalScenariosByMoments` و
  `simulateNormalScenariosByData` برای CVaR و MAD ساخته شد؛
  با `rng` بذرپذیر است، `DataFormat` از returns و prices، و
  `MissingData` پیش‌فرض نادرست با حذف سطرهای NaN.
  باقی‌مانده: `MissingData` راست در خانه جفت‌کامل است نه ECM
  متلب؛ ورودی timetable و `GetAssetList` راست خطای نام‌دار
  می‌دهد؛ احتمال سناریو سند ندارد و ساخته نشد.
- **D4 نیمه‌بسته.** `addEquality` و `addInequality` و
  `getEquality` و `getInequality` و `getOneWayTurnover` و
  `setTrackingPort` و `setTrackingError` ساخته شد؛
  `setCosts` و `getCosts` برای شیء سبد صورت مستند را دارند
  (هزینهٔ منفی مجاز، گسترش اسکالر، تهی‌کردن) و برای costmap
  رفتار پیشین می‌ماند؛ `setSolver` و `setSolverMINLP` نام
  حل‌گر هر کلاس را می‌سنجند و گزینه‌ها را با پیش‌فرض‌های مستند
  در `solverType` و `solverOptions` و همتایان MINLP ذخیره
  می‌کنند. باقی‌مانده: گزینش حل‌گر الگوریتم خانه را عوض
  نمی‌کند؛ هزینهٔ منفی در مسیر MILP خطای نام‌دار می‌دهد؛
  حل با `TrackingError` ساخته نشد (پین)، هرچند
  `checkFeasibility` آن را می‌سنجد.
- **D5 نیمه‌بسته.** `estimateMaxSharpeRatio` گزینه‌های `Method`
  و `TolX` را می‌پذیرد؛ با گردش یا هزینه از جست‌وجوی مرز
  (شبکهٔ ۴۱ نقطه‌ای و پالایش سه‌بخشی) حل می‌شود و با بازده
  بیشینه زیر نرخ بدون ریسک، چنان‌که مستند است، سبد بیشینهٔ
  بازده برمی‌گردد. باقی‌مانده: جست‌وجوی مرز گواهی بهینگی
  ندارد و `iterative` همان مسیر را می‌رود.
- **D6 نیمه‌بسته.** `plotFrontier` هر سه صورت مستند را دارد
  (NumPorts، PortWeights، PortRisk و PortReturn با مرتب‌سازی
  صعودی ریسک) و `[prsk,pret]` ستونی برمی‌گرداند و نمودار
  متنی خانه را می‌کشد. باقی‌مانده: محور گرافیکی و گزینهٔ
  `Parent` نیست (پین).
- **D7 نیمه‌بسته.** کاردینالیته و کران Conditional بزرگ در
  کلاس‌های خطی با MILP دقیق (HiGHS) و در Portfolio برای
  هدف‌های خطی با MILP دقیق حل می‌شود؛ کمینهٔ ریسک Portfolio
  با جست‌وجوی محلی تکیه‌گاه (سقف ۶۰۰ ارزیابی) حل می‌شود و در
  نمونهٔ قطری ۳۰ دارایی به بهینهٔ تحلیلی می‌رسد.
  باقی‌مانده: جست‌وجوی تکیه‌گاه گواهی بهینگی ندارد؛ برش
  بیرونی ساده در نمونهٔ آزمایشی کران پایین را از صفر بالا
  نیاورد و کنار گذاشته شد.
- **D8 نیمه‌بسته.** فاصله‌گذاری `estimateFrontier` با سند
  می‌خواند (هدف‌های بازده هم‌فاصله)؛ `setDefaultConstraints`
  آرگومان NumAssets با پیش‌فرض یک دارد و `UpperBound` تهی
  می‌ماند؛ `getBounds` کران تنظیم‌نشده را تهی می‌دهد؛
  `MissingData` پیش‌فرض نادرست با حذف سطر NaN؛
  `ProbabilityLevel` پیش‌فرض تهی است و برآورد نیازمند آن
  خطای نام‌دار می‌دهد؛ InitPort صفر با هزینه با سند می‌خواند.
  باقی‌مانده: تعریف VaR خانه، تلرانس `checkFeasibility`،
  رفتار هدف ریسک ناشدنی، تبدیل prices به بازده ساده
  (راستی‌آزمایی‌نشده)، و تعریف گردش خانه: مجموع قدرمطلق
  اختلاف، حال آنکه سند متلب نصف آن است
  (`1' * 1/2 * |Port - InitPort| <= Turnover`)؛ برای پاس
  شاهد ۵۸۶ دست‌نخورده ماند و این‌جا ثبت شد.

## نام‌های تازه (۱۹)

`setGroups`، `addGroups`، `setGroupRatio`، `addGroupRatio`،
`getGroups`، `getGroupRatio`، `setConditionalBudget`،
`simulateNormalScenariosByData`،
`simulateNormalScenariosByMoments`، `addEquality`،
`addInequality`، `setSolver`، `setSolverMINLP`، `getEquality`،
`getInequality`، `getOneWayTurnover`، `setTrackingPort`،
`setTrackingError`، `plotFrontier`.

نام بی‌سند ساخته نشد؛ دوازده نام ردشدهٔ گام ۵۸۶ و
`getConditionalBudget` و `getInitPort` و `getAssetList` و
`getProbabilityLevel` و `getTurnover` و `getMinMaxNumAssets`
همچنان غایب‌اند و نگهبان نبودنشان را می‌سنجد.

## فایل‌ها

- `ext_compat589.py` — پیاده‌سازی (بازنویسی نام‌های گام ۵۸۶ و
  پروتکل شیء و `setCosts` و `getCosts` از راه الگوی
  ext_compat، با سپردن به نسخهٔ ۵۸۶ هرجا رفتار تازه لازم نیست).
- `test_compat589.py` — نگهبان.
- `test_fuzz586.py` — هفت پین برداشته شد؛ چهار ورودی نامعتبر
  کهنه به‌روز شد (پیش‌فرض `setDefaultConstraints`، حذف سطر
  NaN، شارپ گردش‌دار، شارپ بازده منفی) و دو ورودی تازهٔ
  نامعتبر جای دو تای نخست نشست.

کامیت نشد و `PHASES-fa.md` و `BACKLOG-fa.md` و `DOCS-fa.md`
دست نخورد؛ هماهنگ‌کننده یکپارچه می‌کند.
