# گام ۵۱۳ — بستن نقص‌های Fuzzy Logic فازینگ ۵۱۰ (D1 تا D6)

لاین ۱ (سازگاری). قرارداد هر حکم پیش از ساخت از صفحهٔ رسمی
MathWorks خوانده شد؛ آن‌چه سند ندارد ساخته نشد. قاعدهٔ
ضدتوهم PLAN-2-fa.md حاکم است: شاهد، قرارداد مستندِ
بازتولیدشده و همانی تحلیلی است، نه شمارش تابع.

**حکم کلی: بستهٔ کامل ۵ (D1 تا D5)، نیمه‌بسته ۱ (D6)،
ماندهٔ بی‌حرکت ۰.** شش نام تازه ساخته شد: `fisrule` و
`sugfistype2` و `fismftype2` و `convertToType1` و
`convertToType2` و `writeFIS`. شمار builtin آغاز لاین ۳۹۷۵
بود و سهم این لاین ۶ نام است؛ شمار اندازه‌گیری‌شده هنگام
تحویل ۳۹۹۲ است که ۱۱ نام آن از لاین‌های موازی آمده است.
نگهبان `test_compat513.py`: ‏۱۸ آزمون، ۱۶ گذر و ۲ شکست
مورد انتظار (پین `readFIS` و پین پیش‌فرض‌های نوع دوم
`mamfistype2` گام ۴۱۳). نگهبان فازینگ ۵۱۰: ۱۴ آزمون،
۸ گذر، ۱ شکست مورد انتظار (D6) و ۵ موفقیت غیرمنتظره —
همان پنج پین D1 تا D5 که اکنون می‌گذرند و برداشتنشان از
expectedFailure با هماهنگ‌کننده است، چون این لاین جز
فایل‌های خود دست نمی‌برد. نگهبان‌های همسایه
`test_compat413.py` (۲۱ آزمون) و `test_fuzz410.py`
(۱۱ آزمون) سبز ماندند. در `mr.py` فقط دو سطر به فهرست
صورت برهنهٔ سازنده‌ها افزوده شد (`sugfistype2` و `fismf`
و `fisvar` و `fisrule` و `fismftype2`).

## D1 — کلاس سازنده‌ها — بسته

`class(fismf())` اکنون `'fismf'` و `class(fisvar([0 1]))`
‏`'fisvar'` است؛ همین برای `fisrule` و `fismftype2` و
`sugfistype2` و بردارهایشان (مانند
`class(fis.Inputs(1).MembershipFunctions)`)، و `isa` و
`isobject` هم‌خوان‌اند. نمایش زیرین همان struct گام‌های
پیشین است و دسترسی نقطه‌ای دست‌نخورده ماند. نام پیش‌فرض
مستند `fisvar` یعنی `"var"` (پیش‌تر رشتهٔ تهی بود) و بازهٔ
`[0 1]` نشست و صورت‌های برهنهٔ مستند (`mf = fismf` و
`var = fisvar` و `rule = fisrule` و مانندشان) کار می‌کنند.
ماندهٔ صادقانه: struct دست‌ساز کاربر با همان فیلدها نیز
همان کلاس را می‌گیرد؛ این ابهام در نمایش struct گریزناپذیر
است و در گام ۴۱۳ برای خود FIS نیز هست.

## D2 — صورت شیئی evalmf — بسته

`y = evalmf(mf,x)` برای `fismf` تکی (هم‌اندازهٔ `x`) و
بردار MF (ماتریس M×N مستند) و
`[yUpper,yLower] = evalmf(mf,x)` برای `fismftype2` ساخته
شد؛ صورت قدیمی `evalmf(x,params,type)` دست‌نخورده ماند و
برابری دو صورت روی شبکهٔ آزموده تا 1e-12 شاهد است. مثال
مستند `fismftype2("trimf",[5 7 9],'LowerLag',0.3,
'LowerScale',0.8)`: در ۷ مقدار بالا ۱ و پایین ۰٫۸ و در ۶
مقدار بالا ۰٫۵ و پایین 0.8×0.2/0.7 است؛ با
`LowerLag=0` و `LowerScale=1` پایین و بالا یکی‌اند.
ماندهٔ صادقانه: فرمول دقیق تابع عضویت پایینی در سند
نیامده است؛ خوانش این لاین از معنای مستند دو پارامتر است
(پایینی از جایی مثبت می‌شود که بالایی به lag برسد و
بیشینه‌اش scale است) و برای lag برداری، مرز چپ و راست
مرکز MF گرفته شد — هر دو حدس برچسب‌دارند، سازگار با
خوانش گام ۴۱۳. خروجی تکی برای نوع دوم مقدار بالایی را
می‌دهد؛ سند فقط صورت دوخروجی را می‌گوید.

## D3 — صورت متغیری addMF — بسته

`varOut = addMF(varIn)` و `addMF(varIn,type,parameters)` و
گزینه‌های `Name` و `LowerScale` و `LowerLag` ساخته شد:
مثال مستند `fisvar` عیناً بازتولید شد (نام‌های `mf1` و
`"large"`؛ و متغیر تهی با `LowerScale` نوع دوم می‌شود و
افزوده‌های بعدی همان نوع را می‌گیرند، با پیش‌فرض‌های
مستند `LowerScale=1` و `LowerLag=[0.2 0.2]`). صورت
متغیری `removeMF` نیز فیلدهای نوع دوم را نگه می‌دارد.
گزینهٔ مستند `VariableType` برای نام مشترک ورودی و خروجی
(مثال `"throttle"` سند) و خودِ هم‌نامی ورودی و خروجی در
`addInput`/`addOutput` نیز باز شد. ماندهٔ صادقانه:
تابع عضویت پیش‌فرض صورت متغیری `trimf` با `[0 0.5 1]`
گرفته شد، از پیش‌فرض مستند آرگومان‌های `type` و
`parameters` در صفحهٔ `addMF`؛ صورت FIS گام ۴۱۳
پیش‌فرض را از بازهٔ متغیر می‌سازد و این ناهم‌خوانی
دست‌نخورده ماند.

## D4 — سازندهٔ fisrule — بسته

هر سه صورت مستند ساخته شد: پیش‌فرض
`"input1==mf1 => output1=mf1 (1)"` با پیش‌فرض و پیامد و
وزن و اتصال ۱؛ صورت متنی نمادین و verbose (با تبدیل
verbose به نمادین مستند، وزن پرانتزی و اتصال `&`/`|`، و
`Antecedent`/`Consequent` تهی تا `update`)؛ و صورت عددی
`fisrule(ruleValues,numInputs)` با `Description` نام‌های
پیش‌فرض — مثال‌های مستند هر سه عیناً بازتولید شدند.
`addRule(fis,rule)` شیء `fisrule` عددی و متنی را نیز
می‌پذیرد و `class(fis.Rules)` اکنون `'fisrule'` است.
ماندهٔ صادقانه: تابع `update(rule,fis)` ساخته نشد (بیرون
از فهرست D4 بود) و قاعده‌های درون FIS فیلد `Description`
ندارند، پس `fis.Rules(1).Description` نیست.

## D5 — ماندهٔ نوع دوم — بسته

`sugfistype2` با پیش‌فرض‌های مستند ساخته شد: `prod` و
`probor` و `prod` و `sum` و `wtaver` و
`TypeReductionMethod` پیش‌فرض `"karnikmendel"`؛ ورودی‌ها
تابع عضویت نوع دوم با `LowerScale=1` و `LowerLag=0.2` و
خروجی‌ها `constant` نوع یک یکنواخت روی بازه (مثال مستند
۳ ورودی و ۱ خروجی: ۲۷ قاعده و ثابت‌های ۰ و ۰٫۵ و ۱).
`fismftype2` با پیش‌فرض‌های مستند (`trimf` و `[0 0.5 1]`
و نام `"mf"` و `LowerScale=1` و `LowerLag=[0.2 0.2]`؛
مثال `trapmf` سند عیناً) و رد lag برداری برای نوع‌های
تک‌اسکالر مستند. `convertToType2` هر MF را نوع دو
می‌کند جز خروجی‌های سوگنو (مستند) و `convertToType1`
پارامترها را از تابع عضویت بالایی می‌گیرد (مستند)؛ رفت و
برگشت پارامترها را تا 1e-12 نگه داشت و
`convertToSugeno(mamfistype2)` به `sugfistype2` می‌رسد.
ارزیابی سوگنوی نوع دوم با کاهش نوع Karnik-Mendel روی
بازهٔ آتش قاعده‌هاست؛ شاهد عددی دست‌سنجیده: در x=0.25
بازه‌های آتش [0.6875,0.75] و [0.0625,0.25] با خروجی‌های
۰ و ۱۰، نقطهٔ میانی بازهٔ KM برابر
(10×0.0625/0.8125 + 10×0.25/0.9375)/2 ≈ 1.718 است و
همان به دست آمد، در برابر ۲٫۵ نوع یک و ۵ در x=0.5.
ماندهٔ صادقانه: جای دقیق MFهای یکنواخت و ثابت‌های خروجی
خوانش گام ۴۱۳ است («یکنواخت با هم‌پوشانی تقریبی ۸۰٪»
تنها گفتهٔ سند است)؛ پیش‌فرض‌های `LowerScale=0.8` و
`LowerLag=0.1` در `mamfistype2` گام ۴۱۳ با پیش‌فرض
مستند ۱ و ۰٫۲ نمی‌خواند و پین شکست مورد انتظار دارد —
اصلاحش با هماهنگ‌کننده است، چون تست گام ۴۱۳ همان ۰٫۸ را
می‌خواهد.

## D6 — صورت‌های بزرگ‌نویس — نیمه‌بسته

`writeFIS(fis,fileName)` مستند است (از R2018b، جانشین
`writefis`) و ساخته شد: پسوند `.fis` افزوده می‌شود و نام
ذخیره‌شده با نام فایل یکی می‌گردد (مستند)؛ رفت و برگشت
`writeFIS`/`readfis` برای `mamfis` و `sugfistype2` هر دو
آزموده شد و خواندن فایل سوگنوی نوع دوم، که خوانندهٔ گام
۴۱۳ رد می‌کرد، این‌جا باز شد. اما `readFIS` در سند
MathWorks نیست: صفحهٔ `writeFIS` و فهرست توابع هر دو
خواندن را `readfis` کوچک‌نویس می‌نامند و متلب به بزرگی
حروف حساس است؛ پس `readFIS` ساخته نشد و `exist` آن صفر
می‌ماند — پین D6 فازینگ ۵۱۰، که هر دو را می‌خواست،
هم‌چنان شکست مورد انتظار است و این نیمه‌بستگی صادقانه
ثبت می‌شود. صورت گفت‌وگویی `writeFIS(fis)` خطای صریح
می‌دهد. ماندهٔ صادقانه: چیدمان فایل `.fis` نوع دوم در
برابر متلب راستی‌آزمایی نشده است (همان ماندهٔ گام ۴۱۳).

## منابع

- MathWorks، fismf:
  https://www.mathworks.com/help/releases/R2022a/fuzzy/fismf.html
- MathWorks، fisvar:
  https://www.mathworks.com/help/releases/R2023b/fuzzy/fisvar.html
- MathWorks، fisrule:
  https://www.mathworks.com/help/releases/R2023b/fuzzy/fisrule.html
- MathWorks، evalmf:
  https://www.mathworks.com/help/releases/R2022a/fuzzy/evalmf.html
- MathWorks، addMF:
  https://www.mathworks.com/help/releases/R2023b/fuzzy/mamfis.addmf.html
- MathWorks، sugfistype2:
  https://www.mathworks.com/help/releases/R2023b/fuzzy/sugfistype2.html
- MathWorks، fismftype2:
  https://www.mathworks.com/help/releases/R2023b/fuzzy/fismftype2.html
- MathWorks، convertToType1:
  https://www.mathworks.com/help/releases/R2023b/fuzzy/mamfistype2.converttotype1.html
- MathWorks، convertToType2:
  https://www.mathworks.com/help/releases/R2023b/fuzzy/mamfis.converttotype2.html
- MathWorks، writeFIS:
  https://www.mathworks.com/help/releases/R2023b/fuzzy/mamfis.writefis.html
