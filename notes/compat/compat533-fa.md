# گام ۵۳۳ — بستن کاتالوگ D1 تا D8 هستهٔ Predictive Maintenance گام ۵۳۰ (لاین ۱، سازگاری)

پیاده‌سازی فقط در `ext_compat533.py` تازه است؛ `mr.py` دست نخورده ماند
(ثبت خودکار ماژول‌های `ext_compat*` کافی بود). هیچ وابستگی تازه‌ای جز
numpy/scipy نیامد. شاهد هر قرارداد، صفحهٔ رسمی MathWorks است که پیش از
ساختن خوانده شد؛ هر جا متن استخراج‌شدهٔ سند جزئی را روشن نکرد،
تفسیر با برچسب «نیمه‌بسته» مانده و عدد بی‌منبع ساخته نشده است.

## حکم هر نقص

- **D1 (ورودی table/timetable/ensemble برای faultBandMetrics و
  gearConditionMetrics) — بسته.** هر سه فرم مستند ساخته شد: جدولِ
  جفت‌سلولی (مثال رسمی bearing: Var1 طیف، Var2 فرکانس)، جدولِ
  جدول‌ها با `DataVariable`، سلولِ جدول‌ها، timetable عددی با ستون
  نام‌دار، و ensemble (workspace و file) با متغیر عضو. خروجی جدول
  با ردیف به شمار ردیف‌های ورودی و `info` با نام‌های واقعی ستون‌ها.
  فرم عددی و سلولِ ماتریس گام ۵۳۰ بی‌تغییر به همان کد پیشین واگذار
  می‌شود (لنگر فاز گام ۵۳۰).
- **D2 (سمت سیگنال) — نیمه‌بسته.** هر هشت نام مستند ساخته شد:
  `envspectrum`، `tsa`، `tachorpm`، `tsaregular`، `tsaresidual`،
  `tsadifference`، `orderspectrum`، `ordertrack`. الگوریتم‌های
  مستند پیاده شد: envspectrum با حذف DC و دو روش demod (ضرب در
  exp(j2πf0t) و فیلتر پایین‌گذر) و hilbert (فیلتر میان‌گذر FIR و
  قدرمطلق سیگنال تحلیلی)؛ tsa با مرز چرخه از پالس و
  PulsesPerRotation و چهار روش linear/spline/pchip/fft؛ tachorpm
  با statelevels و میانگین لبهٔ بالا/پایین؛ خانوادهٔ tsa-filter با
  ماسک FFT و نگه‌داشتن شفت + orderList + هارمونیک‌ها + سایدبندها و
  رابطهٔ مستند Yregular = X − Ydifference؛ orderspectrum با
  بازنمونه‌برداری زاویه‌ای و پنجرهٔ flat-top و دامنهٔ RMS؛
  ordertrack با دمدولاسیون دامنهٔ فاز و میانگین یک دور.
  مانده‌های برچسب‌خورده: پیش‌فرض‌های envspectrum
  (Method='demod'، Band=[fs/4, 3fs/8]، FilterOrder=50) از آینهٔ سند
  MathWorks آمد چون متن استخراج‌شدهٔ صفحهٔ اصلی آن سطرها را بریده
  بود؛ FIRها پنجرهٔ Hamming و اعمال صفر‌فازند (علّی/صفر‌فاز در سند
  استخراج‌شده روشن نبود)؛ شمار نمونهٔ هر دور tsa از کوتاه‌ترین
  قطعه گرفته می‌شود (تفسیر از اندازه‌های مثال رسمی)؛
  PulsesPerRotation غیرصحیح خطای صریح است؛ statelevels خودکار
  tachorpm تقریب صدکی است و FitType='smooth' تقریب میانگین متحرک
  از برازش B-spline مستند است؛ OverlapPercent ناصفر در
  orderspectrum و گزینه‌های نام-مقدار و rpmrefidx در ordertrack
  خطای صریح‌اند، نه رفتار ساختگی؛ rpm اسکالر در orderspectrum
  پذیرفته می‌شود (گسترش برچسب‌خورده)؛ نام متغیر فاز در خروجی
  timetable ‏tsa ‏'Phase' است.
- **D3 (اشیای استخراج ویژگی و اپ طراح) — نیمه‌بسته.**
  `signalTimeFeatureExtractor` و `signalFrequencyFeatureExtractor`
  با ویژگی‌های مستند (SampleRate، FrameSize، FrameRate،
  FrameOverlapLength، FeatureFormat) و `extract` با سه خروجی
  [features, info, frameLimits] ساخته شدند. ویژگی‌های زمانی
  Mean/RMS/PeakValue/StandardDeviation/ShapeFactor/CrestFactor/
  ImpulseFactor/ClearanceFactor/Skewness/Kurtosis و ویژگی‌های
  فرکانسی MeanFrequency/MedianFrequency/BandPower/
  OccupiedBandwidth/PowerBandwidth/WelchPSD/PeakAmplitude/
  PeakLocation با فرمول بسته ساخته شدند. مانده‌ها: SNR/SINAD/THD
  به‌عنوان ویژگی پذیرفته ولی هنگام فعال‌سازی خطای صریح‌اند؛ PSD
  تقریب Welch با یک قاب Hann است و مقیاس PeakAmplitude از سند
  استخراج‌شده قطعی نشد؛ ترتیب چیدن چندکاناله feature-major و
  راستی‌آزمایی‌نشده است. `diagnosticFeatureDesigner` اپ گرافیکی
  است و در تراز GUI نیست؛ شیء نشان جلسه برمی‌گرداند و راهنمایش
  صریح می‌گوید پنجره باز نمی‌شود (نیمه‌بستهٔ صادقانه).
- **D4 (ستون نام‌دار طیف/فرکانس و DataVariable) — بسته، با اصلاح
  پین.** سند رسمی: نام ستون فقط برای عضوِ جدول است؛ برای سلولِ
  ماتریس 'Var1','Var2',… یا شمارهٔ ستون. پین گام ۵۳۰ نام
  'Pxx'/'F' را روی سلولِ ماتریس گذاشته بود که بی‌سند است؛ آن فرم
  اکنون خطای صریح فارسی می‌دهد و پین در `test_fuzz530.py` به فرم
  مستند (عضو جدول با ستون‌های 'Pxx'/'F' و DataVariable='spectrum'،
  همان مثال رسمی ensemble) اصلاح شد. نام‌های واقعی در info
  می‌نشینند.
- **D5 (فرم جدولی gearConditionMetrics با SortBy و نام متغیر
  موقعیتی) — بسته.** هر چهار متغیر با نام-مقدار و موقعیتی
  (با [] یا '' برای رد کردن، متریک NaN مستند) و `SortBy` با مرتب
  سازی صعودی پیش از محاسبه (NA4 به ترتیب حساس است) ساخته شد؛
  timetable منفرد یک سلول شمرده می‌شود. مثال رسمی ۱۰×۴ با هر دو
  فرم یک خروجی می‌دهد و در فاز با مرجع حلقه‌ای سنجیده شد.
- **D6 (timetable برای ویژگی‌های غیرخطی) — بسته.** سند Predictive
  Maintenance می‌گوید نشانگرهای سیگنالی روی آرایه یا timetable
  کار می‌کنند. هر چهار تابع phaseSpaceReconstruction،
  approximateEntropy، correlationDimension و lyapunovExponent
  timetable/table می‌پذیرند و به ماتریس عددی همان ستون‌ها واگذار
  می‌شوند؛ lyapunovExponent بدون fs اسکالر، نرخ را از RowTimes
  می‌گیرد. برابری با ورودی عددی در نگهبان و فاز سنجیده شد.
- **D7 (اشیای ensemble) — بسته.** `fileEnsembleDatastore` با پویش
  پوشه بر اساس پسوند، ReadFcn/WriteToMemberFcn و ویژگی‌های مستند
  DataVariables/IndependentVariables/ConditionVariables/
  SelectedVariables/ReadSize/NumMembers/LastMemberRead/Files و
  `workspaceEnsemble` از جدول یا سلولِ جدول‌ها ساخته شدند؛ توابع
  شیء مستند read/readall/reset/hasdata/readMember/writeMember/
  findIndex/refresh/writeToLastMemberRead ساخته شدند و مکان‌نما
  درجا حرکت می‌کند (رفتار handle). ReadFcn با دستهٔ تابع تراز
  فراخوانده می‌شود و باید جدول یک‌ردیفی برگرداند.
- **D8 (مرزهای مبهم سند) — نیمه‌بسته، بی‌پین.** تفسیرهای گام ۵۳۰
  دست نخورده ماندند و این گام شاهد تازه‌ای برایشان نیاورد:
  ترتیب گروه Harmonics>1، برچسب سایدبند چرخ‌دنده، Width در دامنهٔ
  order، مرکز منفی و Folding، BandPower ذوزنقه‌ای بی‌درون‌یابی
  لبه، مقیاس FM0 و ddof ‏NA4، نرم Chebyshev و نابرابری سخت شعاع
  در approximateEntropy، نرمال‌سازی N−1 انتگرال همبستگی،
  MinSeparation پیش‌فرض meanfreq، جزئیات binning ‏AMI و معیار FNN،
  و چیدن چندستونهٔ بازسازی فاز. هر یک در گزارش گام ۵۳۰ برچسب دارد
  و هیچ‌کدام ادعای قطعی نیست.

## نام‌های تازه (۱۸)

envspectrum، tsa، tachorpm، tsaregular، tsaresidual،
tsadifference، orderspectrum، ordertrack،
signalTimeFeatureExtractor، signalFrequencyFeatureExtractor،
diagnosticFeatureDesigner، fileEnsembleDatastore،
workspaceEnsemble، readMember، writeMember، findIndex، refresh،
writeToLastMemberRead. برای هر یک راهنمای فارسی با مثال خودبسنده
نوشته شد و هر ۱۸ مثال اجرا و خروجی‌اش دیده شد (از جمله قلهٔ
envspectrum ‏0.49987102 در 10 Hz برای مدولاسیون 0.5، و rpm ‏600
در tsa و tachorpm).

## بازنویسی‌ها (۱۵)

faultBandMetrics، gearConditionMetrics،
phaseSpaceReconstruction، approximateEntropy،
correlationDimension، lyapunovExponent، class، isa، isobject،
fieldnames، properties، extract، read، readall، reset، hasdata.
همه برای ورودی نامرتبط دقیقاً به زنجیرهٔ پیشین (گام‌های ۵۳۰/۵۲۹)
واگذار می‌شوند؛ extract با arity سه‌خروجی بازنویسی شد چون
extract مستند سه خروجی دارد.

## نام‌های ردشده (بی‌سند، ساخته نشدند)

envSpectrum، tsaDifference، orderSpectrum، tachoRpm،
signalFeatureExtractor، fileEnsemble، workspaceEnsembleDatastore،
diagnosticDesigner — هر هشت پیش از ساختن exist=0 بودند و پس از
این گام نیز 0 می‌مانند (در نگهبان سنجیده شد). ده نام ردشدهٔ گام
۵۳۰ نیز همچنان 0‌اند.

## تست و فاز (عددهای اندازه‌گیری‌شده)

- `test_compat533.py` تازه: ۹ تست، همه گذشت. فاز بذردار تازه
  (بذر 533533): **۴۴۰ کیس، ۱۴۷٬۲۷۸ عنصر، ۰ ناهمخوانی** — متریک
  جدول/ensemble در برابر مرجع حلقه‌ای، gear با SortBy در برابر
  مرجع مستقل، سمت سیگنال در برابر مؤلفه‌های تحلیلی سینوسی و قلهٔ
  AM و شبکهٔ فاز tsa و دورهٔ دقیق تاکومتر و دامنهٔ order ‏A/√2،
  ویژگی‌های استخراج در برابر فرمول بسته، ensemble و timetable
  غیرخطی، و ۴۰ ورودی نامعتبر.
- بازاجرای فاز گام ۵۳۰: **۱٬۳۲۰ کیس، ۱۲۲٬۵۷۴ عنصر، ۰ ناهمخوانی**؛
  `test_fuzz530.py` اکنون ۱۱ تست، ۱۱ گذشت، ۰ پین expectedFailure
  (هر هفت پین برداشته و پین D4 اصلاح شد).
- نگهبان‌های همسایهٔ زنجیرهٔ بازنویسی: test_compat529 (۸ تست،
  فاز ۵۴۰ کیس/۱۳٬۸۶۹ عنصر/۰ ناهمخوانی)، test_compat217،
  test_compat365، test_compat453، test_fuzz218، test_fuzz450
  گذشتند. سه شکست در test_sys85 (isproper/tfdata/zpkdata، سامانهٔ
  کنترل) دیده شد که این لاین دستش نزده و همزمان لاین‌های دیگر در
  درخت فعال بودند؛ به این گام نسبت داده نمی‌شود.
- شمار builtin: آغاز لاین ۴٬۰۹۸ اندازه‌گیری شد، پس از این گام
  ۴٬۱۱۶ — یعنی +۱۸ از همین لاین (پایه را لاین‌های موازی جابه‌جا
  کرده‌اند).

## فایل‌ها

- ساخته: `ext_compat533.py`، `test_compat533.py`،
  `compat533-fa.md` (همین گزارش).
- ویرایش: `test_fuzz530.py` (برداشتن هفت پین، اصلاح پین D4،
  به‌روز شرح ماژول).
- دست‌نخورده: `mr.py`، `PHASES-fa.md`، `DOCS-fa.md` و فایل‌های
  لاین‌های دیگر. کامیت نشد.

## منابع

صفحه‌های رسمی MathWorks خوانده‌شده پیش از ساختن: faultBandMetrics،
gearConditionMetrics، envspectrum، tsa، tachorpm، tsaregular،
tsaresidual، tsadifference، orderspectrum، ordertrack،
signalTimeFeatureExtractor، signalFrequencyFeatureExtractor،
diagnosticFeatureDesigner، fileEnsembleDatastore،
workspaceEnsemble و صفحهٔ نشانگرهای وضعیت سیگنالی Predictive
Maintenance (مبنای D6). پیش‌فرض‌های envspectrum از آینهٔ سند
MathWorks (Engee) آمد و در D2 برچسب خورد.
