# گام ۵۳۰ — هستهٔ Predictive Maintenance Toolbox (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، هستهٔ Predictive Maintenance Toolbox،
در لاین فازینگ دست نخورده بود: جست‌وجوی
`predmaint` و `predictive maintenance` و نام‌های خانواده
در همهٔ گزارش‌های fuzz هیچ نتیجه‌ای نداد و نه نام
`bearingFaultBands` و `gearMeshFaultBands` و `faultBands`
و `faultBandMetrics` و `gearConditionMetrics` و
`phaseSpaceReconstruction` و `approximateEntropy` و
`correlationDimension` و `lyapunovExponent` هیچ‌یک builtin
نبودند. قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های
رسمی MathWorks خوانده شد: باندهای یاتاقان با Width
پیش‌فرض ده درصد FR و Harmonics پیش‌فرض 1 و Sidebands
پیش‌فرض 0 و Domain پیش‌فرض `'frequency'` و فرکانس‌های
مشخصهٔ Fo و Fi و Fb و Fc از بخش Algorithms همان صفحه،
با باند جانبی Fi در FR و Fb در Fc؛ باندهای چرخ‌دنده با
Fi و Fo و Fa و Fm و باند جانبی Fm در Fi و Fo؛
`faultBands` با Width پیش‌فرض پنج درصد F0 و F1 پیش‌فرض
ده درصد F0 و Type پیش‌فرض `'additive'` و صورت
`'multiplicative'`؛ `faultBandMetrics` با سه سنجهٔ
PeakAmplitude و PeakFrequency و BandPower برای هر باند
و TotalBandPower در پایان و صورت سلولی X؛
`gearConditionMetrics` با نه سنجهٔ RMS و Kurtosis و
CrestFactor و FM4 و M6A و M8A و FM0 و EnergyRatio و
NA4 و NaN برای سیگنال غایب؛ `phaseSpaceReconstruction`
با HistogramBins پیش‌فرض 10 و MaxLag پیش‌فرض 10 و
PercentFalseNeighbors پیش‌فرض 0.1 و DistanceThreshold
پیش‌فرض 10 و MaxDim پیش‌فرض 5 و برآورد eLag با AMI و
eDim با FNN؛ `approximateEntropy` با Radius پیش‌فرض
0.2*std(X) برای تک‌ستونی و 0.2*sqrt(trace(cov(X))) برای
چندستونی؛ `correlationDimension` با Dimension پیش‌فرض 2
و Lag پیش‌فرض 1 و MaxRadius پیش‌فرض
0.2*sqrt(trace(cov(X))) و MinRadius پیش‌فرض MaxRadius/1000
و NumPoints پیش‌فرض 10 و شعاع‌های لگاریتمی
exp(linspace(log(rmin),log(rmax),N))؛ `lyapunovExponent`
با Dimension پیش‌فرض 2 و Lag پیش‌فرض 1 و ExpansionRange
پیش‌فرض [1 5] و MinSeparation پیش‌فرض
ceil(fs/max(meanfreq(X,fs))) و روش Rosenstein. مثال‌های
رسمی صفحه‌ها عیناً در نگهبان سنجیده شدند: باند یاتاقان
82.6512 تا 9.2377، باند مرتبه‌ای با برچسب‌های
`1Fo` تا `1Fc`، باند چرخ‌دنده با Fm تکراری، باندهای
60 هرتز faultBands و approximateEntropy سیگنال منظم
5.1016e-05. نه نام ساخته شد و شمار builtin از ۴٬۰۵۹
آغاز لاین با سهم این لاین نه نام افزوده شد. ثبت ماژول با
glob خودکار `ext_*.py` در `mr.py` است؛ `mr.py` دست
نخورده و فعال‌سازی نگهبان فقط
`python3 -m unittest test_fuzz530` است و نمایهٔ DOCS در
الگوی گام‌های پیشین ورودی فازینگ ندارد، پس دست نخورد.

شاهد، فازینگ بذردار سه‌بذری (530530 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل است: ۱٬۳۲۰ کیس و ۱۲۲٬۵۷۴
عنصر و ناهمخوانی از ۱۲۲٬۵۷۴ (نبود نام) به صفر. بخش‌ها
در هر بذر: ۱۵۰ کشش باند (یاتاقان و چرخ‌دنده و
faultBands با Sidebands چرخان و Domain فرکانس و مرتبه و
هر دو Type) در برابر فرم بستهٔ فرکانس‌های مشخصه؛ ۱۵۰
کشش سنجه (faultBandMetrics در هر دو صورت psd و سلولی و
gearConditionMetrics با سه مجموعه‌داده) در برابر کاهش
حلقه‌ای جدا و kurtosis از SciPy؛ ۱۰۰ کشش ویژگی غیرخطی
(phaseSpaceReconstruction و approximateEntropy و
correlationDimension با rRange و corInt و
lyapunovExponent با estep و ldiv) در برابر مرجع
cdist از SciPy؛ و ۴۰ کیس ورودی نامعتبر قیدشکن. ده نام
بی‌سند رد شد و `exist` صفر می‌دهند:
`gearMeshFrequencies` و `bearingFrequencies` و
`faultFrequencies` و `approxEntropy` و `apEn` و
`lyapunov` و `corrDim` و `phaseSpace` و `gearMetrics` و
`bearingBands`. نگهبان `test_fuzz530.py` یازده تست
دارد: چهار گذر و هفت شکست مورد انتظار. مثال راهنمای هر
نه نام خودبسنده اجرا شد.

## کاتالوگ انحراف‌ها

- D1: ورودی جدول و timetable و ensemble در
  `faultBandMetrics` و `gearConditionMetrics` ساخته
  نشده است؛ فقط صورت psd و freqGrid و صورت سلولی X.
  نگهبان دارد.
- D2: ماندهٔ سمت سیگنال ساخته نشده است:
  `envspectrum` و `tsa` و `tsadifference` و
  `tsaregular` و `tsaresidual` و `ordertrack` و
  `orderspectrum` و `tachorpm`. نگهبان دارد.
- D3: شیءهای استخراج ویژگی و برنامهٔ طراح ساخته نشده
  است: `signalTimeFeatureExtractor` و
  `signalFrequencyFeatureExtractor` و
  `diagnosticFeatureDesigner`. نگهبان دارد.
- D4: ستون طیف و فرکانس با نام جدولی (مانند `'Pxx'` و
  `'F'`) و DataVariable جدولی در `faultBandMetrics`
  نگاشت نمی‌شود؛ فقط شمارهٔ ستون و `'VarK'`. نگهبان
  دارد.
- D5: صورت جدولی `gearConditionMetrics` با SortBy و
  نام متغیرهای موقعیتی ساخته نشده است. نگهبان دارد.
- D6: ورودی timetable در ویژگی‌های غیرخطی ساخته نشده
  است؛ فقط ماتریس عددی. نگهبان دارد.
- D7: شیءهای ensemble ساخته نشده است:
  `fileEnsembleDatastore` و `workspaceEnsemble`.
  نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): چند مرز در متن استخراج‌شدهٔ
  سند روشن نیست و همان‌سان که سند می‌گوید گرفته شد:
  ترتیب و شمارهٔ گروه Harmonics بزرگ‌تر از 1 در
  باندهای یاتاقان و چرخ‌دنده و برچسب باند جانبی
  چرخ‌دنده (فازینگ هارمونیک 1 را سنجید)؛ Width صریح در
  Domain مرتبه‌ای در واحد مرتبه گرفته شد؛ مرکز منفی
  بی Folding حذف و با Folding قدرمطلق شد و کران پایین
  باند مرکز مثبت می‌تواند منفی بماند؛ BandPower
  انتگرال ذوزنقه‌ای روی نقاط شبکهٔ درون باند است و
  درون‌یابی لبه و باند تک‌نقطه‌ای (توان صفر) سند
  ندارد؛ مقیاس دامنهٔ FM0 جمع |fft(R)|/N و واریانس
  NA4 با مخرج N-1 و Kurtosis با پرچم پیش‌فرض
  kurtosis گرفته شد؛ نرم approximateEntropy چبیشف و
  نابرابری سخت شعاع و پیش‌فرض Dimension=2 و Lag=1 آن
  با مثال رسمی سیگنال منظم وریفای شد، نه با متن
  پیش‌فرض؛ نرمال‌سازی انتگرال همبستگی با N-1 و نرم
  اقلیدسی و حذف corInt صفر از برازش و ستونی‌بودن
  rRange و corInt و estep و ldiv؛ تعریف meanfreq در
  MinSeparation پیش‌فرض centroid طیفی است؛ جزئیات
  سطل‌بندی AMI و معیار FNN در برآورد eLag و eDim؛ و
  چسباندن افقی بازسازی چندستونی با برش به کوتاه‌ترین
  ستون و برآورد از ستون نخست.
