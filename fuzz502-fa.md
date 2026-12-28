# گام ۵۰۲ — فازینگ هستهٔ Global Optimization Toolbox (Lane 2)

## شاهد و روش

در آغاز لاین شمار builtinها ۳٬۸۴۷ بود. حل‌گرهای اصلی این
جعبه‌ابزار از پیش در هسته بودند و غایب نبودند: `ga` و
`particleswarm` و `simulannealbnd` و `patternsearch` و
`surrogateopt` و `gamultiobj` و `paretosearch` و
`optimoptions` و `gaoptimset` و `saoptimset` و
`createOptimProblem` و `GlobalSearch` و `MultiStart`. پس
نام‌های مستند غایب، عملگرهای آن حل‌گرها بودند و هر ۳۰ نام
ساخته‌شده در `mr.BUILTINS` غایب بودند. سند هر نام پیش از
ساخت از صفحه‌های رسمی MathWorks خوانده شد (Genetic
Algorithm Options و Simulated Annealing Options و صفحه‌های
`ga` و `gamultiobj`):

- ساخت جمعیت
  `Population = f(GenomeLength,problem,options)` است:
  `gacreationuniform` یکنواخت در `InitialPopulationRange`
  (پیش‌فرض ‎[-10;10]‎ و ‎[-9999;10001]‎ برای مسئلهٔ صحیح،
  جابه‌جا و هم‌مقیاس با کران‌های متناهی) و اندازهٔ جمعیت
  پیش‌فرض ۵۰ برای حداکثر ۵ متغیر وگرنه ۲۰۰ است؛
  `gacreationlinearfeasible` جمعیت شدنی نسبت به کران‌ها و
  قیدهای خطی می‌سازد و `InitialPopulationRange` را نادیده
  می‌گیرد؛ `gacreationuniformint` مؤلفه‌های `intcon` را
  صحیح می‌کند.
- مقیاس برازش `expectation = f(scores,nParents)` و جمع
  expectation برابر nParents است: `fitscalingrank` متناسب
  با ‎1/sqrt(rank)‎ (رتبهٔ ۱ بهترین)، `fitscalingprop`
  متناسب با برازش خام، `fitscalingtop` با quantity
  پیش‌فرض ۰٫۴ (کسری از جمعیت یا شمار صحیح؛ برترین‌ها برابر
  و بقیه صفر) و `fitscalingshiftlinear` با rate پیش‌فرض ۲
  (امید بهترین برابر rate برابر میانگین).
- گزینش `parents = f(expectation,nParents,options)` بردار
  سطری شاخص‌هاست: `selectionstochunif` گام‌های برابر روی
  خط تجمعی با گام نخست یکنواخت کمتر از اندازهٔ گام،
  `selectionremainder` بخش صحیح قطعی و رولت روی بخش کسری،
  `selectionroulette` با احتمال متناسب با expectation و
  `selectiontournament` با size پیش‌فرض ۴ (دست‌کم ۲) که
  بهترین بازیکن را برمی‌گزیند؛ برای `gamultiobj` ستون
  نخست expectation منفی رتبه و ستون دوم فاصله است.
- جهش
  `kids = f(parents,options,nvars,problem,state,thisScore,thisPopulation)`
  است: `mutationgaussian` با scale و shrink پیش‌فرض ۱ و
  انحراف آغازین scale برابر پهنای بازهٔ آغازین،
  `mutationuniform` با rate پیش‌فرض ۰٫۰۱ (جایگزینی یکنواخت
  در بازه و وارونگی بیت در bitstring)،
  `mutationadaptfeasible` جهت تصادفی سازگار با نسل موفق یا
  ناموفق پیشین و شدنی نسبت به کران و قید خطی،
  `mutationpower` با فرمول مستند
  ‎child(i)=x(i)-s(x(i)-lb(i))‎ اگر ‎t<r‎ وگرنه
  ‎x(i)+s(ub(i)-x(i))‎ و `mutationpositivebasis` گام‌های
  پایهٔ مثبت شبیه MADS متعامد.
- تقاطع
  `kids = f(parents,options,nvars,problem,thisScore,thisPopulation)`
  است و هر جفت والد یک فرزند می‌دهد: `crossoverscattered`
  بردار دودویی تصادفی، `crossoversinglepoint` نقطهٔ ۱ تا
  nvars، `crossovertwopoint` دو نقطه،
  `crossoverintermediate` با
  ‎child=parent1+rand*ratio*(parent2-parent1)‎ و ratio
  پیش‌فرض ۱، `crossoverarithmetic` میانگین حسابی وزن‌دار
  همیشه شدنی خطی، `crossoverheuristic` با
  ‎child=worse+ratio*(better-worse)‎ و ratio پیش‌فرض ۱٫۲ و
  `crossoverlaplace` با ‎p+bl*abs(p1-p2)‎ و bl لاپلاسی.
  مثال‌های ژنی مستند (والدهای ‎[a b c d e f g h]‎ و
  ‎[1 2 3 4 5 6 7 8]‎) در نگهبان بازتولید شد.
- تبرید: `temperatureexp` برابر ‎T0*0.95^k‎ و
  `temperaturefast` برابر ‎T0/k‎ و `temperatureboltz`
  برابر ‎T0/log(k)‎ با InitialTemperature پیش‌فرض ۱۰۰ است؛
  `annealingfast` گام با طول دما و `annealingboltz` با طول
  جذر دما و جهت یکنواخت تصادفی است؛ `acceptancesa` بهبود
  را همیشه و بدترشدن را با احتمال
  ‎1/(1+exp(delta/max(T)))‎ می‌پذیرد (میان ۰ و ۱/۲).

سی نام ساخته شد: `gacreationuniform` و
`gacreationlinearfeasible` و `gacreationuniformint` و
`fitscalingrank` و `fitscalingprop` و `fitscalingtop` و
`fitscalingshiftlinear` و `selectionstochunif` و
`selectionremainder` و `selectionuniform` و
`selectionroulette` و `selectiontournament` و
`mutationgaussian` و `mutationuniform` و
`mutationadaptfeasible` و `mutationpower` و
`mutationpositivebasis` و `crossoverscattered` و
`crossoversinglepoint` و `crossovertwopoint` و
`crossoverintermediate` و `crossoverarithmetic` و
`crossoverheuristic` و `crossoverlaplace` و
`temperatureexp` و `temperaturefast` و `temperatureboltz`
و `annealingfast` و `annealingboltz` و `acceptancesa`.
شمار builtinها از ۳٬۸۴۷ آغاز لاین با این ۳۰ نام به ۳٬۸۷۷
می‌رسد.

شاهد بهینهٔ تحلیلی با حل‌گرهای ازپیش‌موجود هسته و بذر ۴۲
سنجیده شد: `ga` روی sphere سه‌بعدی به ‎f=6.726e-08‎
(بهینهٔ ۰)، `particleswarm` روی Rastrigin دوبعدی به
‎f=0‎، `simulannealbnd` روی Ackley دوبعدی به
‎f=1.019e-06‎، `patternsearch` روی Rosenbrock به
‎f=0‎ در ‎(1,1)‎ و `surrogateopt` روی sphere به
‎f=4.909e-22‎ رسید.

شاهد `fuzz_502.py` بازاجرا‌پذیر است با سه بذر 502502 و
2718 و 42: ‏۳٬۶۷۷ کیس و ۱۳۰٬۳۳۹ عنصر. مرجع مستقل NumPy
از فرمول‌ها و خواص مستند است و پیاده‌سازی را صدا نمی‌زند:
فرمول دقیق مقیاس‌ها و دماها و تقاطع heuristic، ساختار
منبع ژن در scattered و singlepoint و twopoint، شدنی‌بودن
فرزندان creation و adaptfeasible و power و positivebasis
نسبت به کران و قید خطی، کران شمار گزینش stochunif و
remainder، بازتولیدپذیری بذری creation و بسامد پذیرش
acceptancesa در برابر احتمال لجستیک (۲٬۰۰۰ کشش در هر
بذر). ورودی نامعتبر فقط وقتی گذر می‌کند که `EvalError`
بی‌نشانهٔ «تعریف‌نشده» برخیزد.

| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |
|---|---:|---:|---:|---:|
| acceptancesa | ۳ | ۶٬۰۰۶ | ۶٬۰۰۶ | ۰ |
| annealingboltz | ۱۲۰ | ۳۵۹ | ۳۵۹ | ۰ |
| annealingfast | ۱۲۰ | ۳۵۹ | ۳۵۹ | ۰ |
| crossoverarithmetic | ۱۵۰ | ۹٬۶۵۸ | ۹٬۶۵۸ | ۰ |
| crossoverheuristic | ۱۵۰ | ۹٬۶۵۸ | ۹٬۶۵۸ | ۰ |
| crossoverintermediate | ۱۵۰ | ۹٬۶۵۸ | ۹٬۶۵۸ | ۰ |
| crossoverlaplace | ۱۵۰ | ۹٬۶۵۸ | ۹٬۶۵۸ | ۰ |
| crossoverscattered | ۱۵۰ | ۹٬۶۵۸ | ۹٬۶۵۸ | ۰ |
| crossoversinglepoint | ۱۵۰ | ۹٬۶۵۸ | ۹٬۶۵۸ | ۰ |
| crossovertwopoint | ۱۵۰ | ۹٬۶۵۸ | ۹٬۶۵۸ | ۰ |
| fitscalingprop | ۱۵۰ | ۲٬۲۱۷ | ۲٬۲۱۷ | ۰ |
| fitscalingrank | ۱۵۰ | ۲٬۲۱۷ | ۲٬۲۱۷ | ۰ |
| fitscalingshiftlinear | ۱۵۰ | ۲٬۲۱۷ | ۲٬۲۱۷ | ۰ |
| fitscalingtop | ۱۵۰ | ۲٬۲۱۷ | ۲٬۲۱۷ | ۰ |
| gacreationlinearfeasible | ۶۰ | ۴٬۴۰۲ | ۴٬۴۰۲ | ۰ |
| gacreationuniform | ۹۰ | ۶٬۲۱۶ | ۶٬۲۱۶ | ۰ |
| gacreationuniformint | ۶۰ | ۳٬۴۰۹ | ۳٬۴۰۹ | ۰ |
| invalid | ۱۴ | ۱۴ | ۱۴ | ۰ |
| mutationadaptfeasible | ۱۲۰ | ۳٬۵۵۱ | ۳٬۵۵۱ | ۰ |
| mutationgaussian | ۱۲۰ | ۳٬۵۵۱ | ۳٬۵۵۱ | ۰ |
| mutationpositivebasis | ۱۲۰ | ۳٬۵۵۱ | ۳٬۵۵۱ | ۰ |
| mutationpower | ۱۲۰ | ۳٬۵۵۱ | ۳٬۵۵۱ | ۰ |
| mutationuniform | ۱۲۰ | ۳٬۵۵۱ | ۳٬۵۵۱ | ۰ |
| selectionremainder | ۱۲۰ | ۲٬۷۸۱ | ۲٬۷۸۱ | ۰ |
| selectionroulette | ۱۲۰ | ۲٬۷۸۱ | ۲٬۷۸۱ | ۰ |
| selectionstochunif | ۱۲۰ | ۲٬۷۸۱ | ۲٬۷۸۱ | ۰ |
| selectiontournament | ۱۲۰ | ۲٬۷۸۱ | ۲٬۷۸۱ | ۰ |
| selectionuniform | ۱۲۰ | ۲٬۷۸۱ | ۲٬۷۸۱ | ۰ |
| temperatureboltz | ۱۲۰ | ۴۸۰ | ۴۸۰ | ۰ |
| temperatureexp | ۱۲۰ | ۴۸۰ | ۴۸۰ | ۰ |
| temperaturefast | ۱۲۰ | ۴۸۰ | ۴۸۰ | ۰ |
| **جمع** | **۳٬۶۷۷** | **۱۳۰٬۳۳۹** | **۱۳۰٬۳۳۹** | **۰** |

عدد پیشین از غیبت کامل است: هر ۳۰ نام در آغاز لاین غایب
بودند، پس هر عنصر ناهمخوان بود؛ پس از ساخت ۰ از ۱۳۰٬۳۳۹
است.

نگهبان `test_fuzz502.py`: ‏۱۴ تست، ۶ گذر و ۸ شکست
موردانتظار (D1 تا D8).

## نام‌های ردشده (۱۲)

نام‌های زیر مستند نیستند، ساخته نشدند و در نگهبان با
`exist==0` پین شدند: `gacrossoverarithmetic` و
`gamutationuniform` و `gaselectiontournament` و
`creationUniform` و `crossoverUniform` و `mutationAdaptive`
و `selectionStochUnif` و `fitScalingRank` و
`temperatureExponential` و `annealingBoltzmann` و
`acceptanceSA` و `gaCreationUniform`.

## نقص‌های کاتالوگ‌شده

- **D1 — فرم fitscalingprop:** سند فقط تناسب با برازش خام
  را می‌گوید؛ فرم این‌جا ‎1/(1+score-min)‎ حدس این لاین
  است.
- **D2 — selectionuniform:** سند فقط می‌گوید از
  expectation و nParents استفاده می‌کند؛ این‌جا یکنواخت
  روی جمعیت است.
- **D3 — مسیر shrink گاوسی:** فرمول بازگشتی مستند تصویر
  بود و خوانا نشد؛ این‌جا انحراف خطی تا ‎(1-shrink)‎
  مقدار آغازین در نسل آخر کم می‌شود.
- **D4 — سازگاری adaptfeasible:** سازگاری با نسل موفق یا
  ناموفق پیشین بازتولید نشده است؛ گام کسری یکنواخت از
  وتر شدنی است و شدنی‌بودن حفظ می‌شود.
- **D5 — پارامترهای power و Laplace و positivebasis:**
  توزیع s در power (این‌جا ‎U^2‎)، مکان و مقیاس Laplace
  (این‌جا ۰ و ۱) و اندازهٔ مش positivebasis (این‌جا
  ۰٫۱ پهنای بازه) حدس این لاین است.
- **D6 — پراکندگی linearfeasible:** سند جمعیت مرزی و
  خوش‌پراکنده با linprog را می‌گوید؛ این‌جا hit-and-run
  از نقطهٔ شدنی linprog است و سهم مرزی بازتولید نشده
  است.
- **D7 — کران در annealing:** مؤلفهٔ نقض‌کننده یکنواخت
  میان کران و نقطهٔ جاری بازکشیده می‌شود (حدس
  sahonorbounds) و قانون جهت برای دمای برداری مقیاس
  مؤلفه‌ای بردار واحد است.
- **D8 — نام‌های خواهر جامانده:** `gacreationsobol` و
  `gacreationnonlinearfeasible` و `distancecrowding` و
  `CustomStartPointSet` و `RandomStartPointSet` و
  `GlobalOptimSolution` و توابع رسم `gaplot*` و `saplot*`
  مستندند اما در این گام ساخته نشده‌اند.
