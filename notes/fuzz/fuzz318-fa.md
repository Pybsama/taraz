# گام ۳۱۸، لاین ۲ — فازینگ خانوادهٔ رگرسیون و مدل خطی

شاهد: `fuzz318_scratch.py`، سه بذر 318318 و 2718 و 42، در
برابر مرجع‌های مستقل ساخته‌شده با `numpy.linalg` و
`scipy.stats` و فرم‌های بسته (statsmodels نیست): معادلات
نرمال OLS برای `regress` و `fitlm`، IRLS از صفر برای
`glmfit` و `fitglm`، بازتولید گام‌به‌گام PEnter و PRemove
برای `stepwisefit`، مجموع مربعات و آزمون بارتلت برای
`anova1` و `anova2` و `manova1` و `canoncorr`، فرم بستهٔ
`ridge`، نزول مختصاتی هدف مستند `lasso` و الاستیک‌نت،
SIMPLS برای `plsregress`، MLE بسته و EM برای `mvregress` و
`scipy least_squares` برای `nlinfit` و `fitnlm` و
`lsqcurvefit`، سازگارشده با قرارداد مستند MathWorks.
شمارش عنصر‌به‌عنصر است؛ شکل نادرست یا خطا به‌جای مقدار، همهٔ
عناصر مرجع را ناهمخوان می‌شمارد، نتیجهٔ رشته‌ای یا ویژگی یک
عنصر و ورودی نامعتبر یک عنصر شمرده می‌شود و نشت خام پایتون
نیز شکست است. تلرانس‌ها: جبر دقیق نسبی 1e-8، برازش تکراری
1e-6 و مقدار p برابر 1e-6.

موجودی نام‌ها: از فهرست گام، `regress` و `fitlm` و `fitglm`
و `robustfit` و `stepwisefit` و `glmfit` و `anova1` و
`anova2` و `manova1` و `polyfit` و `polyval` و `nlinfit` و
`lsqcurvefit` و `ridge` و `lasso` و `canoncorr` موجود بودند
و `fitnlm` و `mvregress` و `plsregress` غایب بودند.
`elasticnet` نام تابع MathWorks نیست؛ الاستیک‌نت همان
`lasso` با `'Alpha'` میان 0 و 1 است و سنجیده شد (48 عنصر،
بی‌ناهمخوانی). سه نام غایب فهرست و سه نام مستند همراه
خانواده در `ext_fuzz318.py` ساخته شدند (شمار builtin از
2878 به 2884، با `len(mr.BUILTINS)`؛ همگام‌سازی DOCS با
هماهنگ‌کننده است): `fitnlm` با ساختار مدل هم‌سبک `fitlm`
(Coefficients و Rsquared و RMSE و Fitted و Residuals و
CoefficientCovariance و ModelFun، گزینهٔ Weights برداری یا
دستگیرهٔ تابعی و حذف سطرهای NaN)، `mvregress` با طرح
ماتریسی و سلولی و سه الگوریتم `mvn` و `ecm` و `cwls` و
پاسخ گمشده با EM، `mvregresslike`، `plsregress` با SIMPLS و
PCTVAR و MSE بازجایگذاری یا اعتبارسنجی kتایی و
stats.W/T2/residuals، و `coefCI` و `coefTest` روی مدل‌های
`fitlm` و `fitglm` و `fitnlm`. `stepwiseglm` و `fitglme` و
`fitnlme` و `aoctool` و `rstool` بیرون فهرست این گام‌اند و
شمرده نشدند.

| | پیش از `ext_fuzz318` | پس از آن |
|---|---|---|
| جمع | 1569 / 2879 | 483 / 2879 |

دلتای ناهمخوانی دقیقاً 1086 عنصر نام‌های تازه است
(`plsregress` ‏612 و `mvregress` ‏282 و `fitnlm` ‏99 و
`coefCI` ‏48 و `mvregresslike` ‏27 و `coefTest` ‏6 و
`fitnlm-coefCI` ‏12)، که پس از ساخت در فازر بی‌ناهمخوانی
شدند.

بخش‌های بی‌ناهمخوانی پس از اصلاح (شمار عنصر):
`regress` و alpha ‏(264 و 24)، `fitlm` و predict و
بی‌عرض‌از‌مبدأ (63 و 9 و 9)، `glmfit` نرمال و دوجمله‌ای و
probit و کوشش و پواسون و گاما و بی‌ثابت و Offset ‏(57 و 177
و 9 و 9 و 15 و 9 و 6 و 6، جز عنصرهای D4)، `fitglm` صورت
موقعیتی تراز (21)، `robustfit` و ols و بی‌ثابت (18 و 6 و
3)، `stepwisefit` و PEnter ‏(51 و 12)، `anova1` و گروه و
NaN ‏(33 و 3 و 3)، `anova2` و بی‌تکرار (27 و 6)،
`manova1` ‏(15)، `canoncorr` و هویت‌ها (30 و 18)،
`nlinfit` ‏(126)، `lsqcurvefit` زاویهٔ ژاکوبین و exitflag
‏(12)، `ridge` و k برداری (72 و 3)، `lasso` و الاستیک‌نت و
بی‌استانداردسازی (48 و 48 و 15)، `polyfit` delta و mu و
وزن (27 و 15 و 9)، و ورودی‌های نامعتبر (29) — ابعاد
ناهمخوان، alpha بیرون بازه، پاسخ دوجمله‌ای نامعتبر، توزیع و
تابع وزن ناشناخته، تک‌گروه `anova1`، `ncomp` بیرون بازهٔ
`plsregress`، Sigma نامعین `mvregresslike` و مانندشان —
همه خطای EvalError می‌دهند، بی نشت خام.

## نقص‌های باقی‌مانده (هسته؛ ext حق بازتعریف ندارد)

هر هشت در `test_fuzz318.py` با expectedFailure پین شده‌اند.

- **D1 — `regress` با NaN و رتبهٔ ناقص خطا می‌دهد**
  (12+3). قرارداد مستند: سطرهای NaN دادهٔ گمشده شمرده و حذف
  می‌شوند و X رتبه‌ناقص جواب پایه با صفر برای ستون وابسته
  می‌دهد. بازتولید کمینه:
  `b=regress([1;2;NaN;4;5],[ones(5,1) (1:5)'])` باید
  `[0;1]` بدهد؛ خطای «داده‌ها باید متناهی باشند» می‌دهد، و
  `regress([1;2;3;4],[ones(4,1) (1:4)' (1:4)'])` خطای
  وابستگی خطی می‌دهد. وصلهٔ هماهنگ‌کننده: حذف سطر NaN و
  حل QR با محورگیری و صفرگذاری ستون وابسته.
- **D2 — ویژگی‌ها و گزینه‌های `fitlm`** (219+27). قرارداد
  مستند LinearModel: ‏MSE و SSE و SSR و SST و Fitted و
  Residuals.Raw و CoefficientCovariance و NumCoefficients و
  LogLikelihood و ModelCriterion.AIC/BIC و گزینه‌های
  Weights و RobustOpts و صورت modelspec. تراز فقط هفت فیلد
  دارد و جز Intercept گزینه‌ای نمی‌پذیرد. بازتولید کمینه:
  `m=fitlm([1;2;3;4],[2;4;5;8]); m.MSE` خطای «فیلد نیست»
  می‌دهد و `'Weights',[1;1;2;1]` خطای گزینهٔ ناشناخته.
  وصله: افزودن ویژگی‌های مستند به ساختار مدل و گشودن
  گزینه‌ها؛ CoefficientCovariance پیش‌شرط coefTest کلی است.
- **D3 — صورت‌های مستند `fitglm`** (129). قرارداد مستند:
  `fitglm(X,y)` پیش‌فرض normal است، `'Distribution'` جفت
  نام-مقدار است، modelspec ‏`'linear'` پذیرفته است و
  Distribution ساختار با فیلد Name و Fitted و
  CoefficientCovariance هست. بازتولید کمینه:
  `fitglm([1;2;3;4],[2;4;5;8])` خطای «سه ورودی می‌خواهد» و
  `fitglm(X,y,'Distribution','binomial')` خطای «توزیع
  'distribution' شناخته نیست» می‌دهد و `m.Distribution.Name`
  روی رشته می‌نشیند و خطا می‌دهد. وصله: گشودن صورت‌های
  مستند و ساختار Distribution.
- **D4 — فیلدهای stats در `glmfit`** (12+3+3). قرارداد
  مستند `stats.sfit` پراکندگی برآوردی، `stats.s` جذر آن یا
  مقدار نظری و `stats.estdisp` پرچم 0/1 است؛ تراز sfit و s
  ندارد و estdisp را مقدار پراکندگی می‌دهد (دوجمله‌ای 1 و
  نرمال 0.35 در مثال کمینه). بازتولید کمینه:
  `[b,d,s]=glmfit([0;0;1;1],[0;1;1;1],'binomial'); s.sfit`
  خطای «فیلد نیست» می‌دهد. وصله: افزودن sfit و s و
  پرچم‌کردن estdisp.
- **D5 — فیلدهای stats در `robustfit`** (12). قرارداد
  مستند `ols_s` و `robust_s` و `mad_s` و `rstud` است؛ تراز
  فقط s و w و dfe و covb و se و t و p و resid دارد.
  بازتولید کمینه:
  `[b,s]=robustfit((1:10)',[3;5;7;9;11;13;15;17;19;100]); s.mad_s`
  خطای «فیلد نیست» می‌دهد. وصله: افزودن چهار فیلد مستند.
- **D6 — ترتیب Lambda و گزینه‌های `lasso`** (36+3+3+3).
  قرارداد مستند: FitInfo.Lambda صعودی است و ستون‌های B
  همان ترتیب را دارند (پیش‌فرض نیز صعودی)، و گزینه‌های
  Intercept و CV با IndexMinMSE و Index1SE هست؛ تراز ترتیب
  ورودی و پیش‌فرض نزولی می‌دهد و دو گزینه را رد می‌کند.
  بازتولید کمینه:
  `[B,i]=lasso([1 0;-1 0;0 1;0 -1],[3;-3;1;-1],'Lambda',[0.5 0.1]); i.Lambda`
  باید `[0.1 0.5]` بدهد؛ `[0.5 0.1]` می‌دهد. وصله:
  مرتب‌سازی Lambda و ستون‌ها و گشودن Intercept و CV.
- **D7 — گزینه‌های `nlinfit` و `statset`** (9). قرارداد
  مستند ورودی options برای `nlinfit` و نام‌های `statset` و
  `statget` است؛ تراز هر دو را رد می‌کند. بازتولید کمینه:
  `statset('nlinfit')` خطای «تابع تعریف‌نشده» می‌دهد و
  `nlinfit(...,struct('TolFun',1e-12))` خطای شمار ورودی.
  وصله: ساخت statset/statget با پیش‌فرض‌های مستند و پذیرش
  options در nlinfit (پیش‌فرض‌های دقیق statset در این گام
  وریفای نشد و به همین سبب در ext ساخته نشد).
- **D8 — predict مدل غیرخطی** (9). قرارداد مستند
  `predict(mdl,Xnew)` و `feval` برای NonlinearModel است؛
  predict هسته فقط صورت خطی Beta/Intercept را می‌شناسد و
  fitnlm عمداً Beta ندارد تا پیش‌بینی خطی خاموش ندهد.
  بازتولید کمینه:
  `m=fitnlm((0:5)',2*exp(0.5*(0:5)'),@(b,X) b(1)*exp(b(2)*X(:,1)),[1;0]); predict(m,[0;1])`
  خطای «mdl مدل fitlm است» می‌دهد. وصله: در predict، مدل
  دارای ModelFun با همان تابع و Coefficients.Estimate
  ارزیابی شود.

## شمرده نشد (قرارداد نامطمئن)

متن دقیق جدول‌های tbl در anova و نمایش مدل‌ها؛ `stepwiseglm`
و `fitglme` و `fitnlme` و رابط‌های گرافیکی `aoctool` و
`rstool`؛ varformat='full' در `mvregress` و
`mvregresslike` (در ext با خطای روشن رد می‌شود) و تفاوت
hessian و fisher با دادهٔ گمشده؛ ترتیب تاشوهای CV در
`lasso` و `plsregress` (تصادفی در MATLAB)؛ درجهٔ polyfit
بیش از شمار داده؛ حفظ کلاس single و ورودی sparse و جدول
ورودی fitlm/fitglm/fitnlm؛ و ErrorModel در fitnlm.
