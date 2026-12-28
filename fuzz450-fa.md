# گام ۴۵۰ — فازینگ هستهٔ Audio Toolbox (Lane 2)

## شاهد و روش

این گذر بر خانواده‌ای است که در خانه هیچ نامی نداشت: هر ۱۷
نام نامزد غایب بودند (`exist` صفر؛ شمار builtin در آغاز گام
۳۴۳۷ بود). از آن‌ها ۱۶ نام تابع مستند MathWorks‌اند و ساخته
شدند؛ `shortTimeEnergy` تابع مستقل مستند نیست و رد شد (پایین).
دو نام مستند هم‌خانوادهٔ `info` و `setExtractorParameters`
نیز ساخته شدند؛ جمع دلتای این لاین ‎+18‎ نام است و شمار کل
builtin هنگام اجرای پسین ۳۴۵۸ بود چون لاین موازی هم‌زمان
۳ نام افزوده بود.

فازر دیفرانسیلی `fuzz_450.py` با سه بذر 450450 و 2718 و 42،
شمارش ۶۹۰ کیس و ۳۴٬۰۸۷ عنصر، در برابر قرارداد مستند
MathWorks خوانده‌شده در همین گام و مرجع‌های مستقل numpy که
در خود اسکریپت فازر از فرمول‌های مستند پیاده شده‌اند (نه با
صدا زدن کد تراز): توصیف‌گرهای طیفی یازده‌گانه از صفحهٔ
Spectral Descriptors (مرکز `sum(f*s)/sum(s)`، پخش انحراف
معیار حول مرکز، چولگی و کشیدگی گشتاوری نرمال‌شده با توان
پخش، آنتروپی `-sum(p*log(p))/log(N)` با `p=s/sum(s)`، تختگی
میانگین هندسی بر حسابی، crest بیشینه بر میانگین، شار
`(sum|s(t)-s(t-1)|^p)^(1/p)` با تکرار طیف نخست در نبود حالت
آغازین، شیب رگرسیون خطی طیف بر بسامد، کاهش طیفی
`sum((s_k-s_b1)/(k-b1))/sum(s_k)`، نقطهٔ rolloff با آستانهٔ
پیش‌فرض 0.95 و `NormType` پیش‌فرض 2) در هر دو صورت زمانی
(`x,fs` با پنجرهٔ پیش‌فرض `rectwin(round(0.03*fs))` و
هم‌پوشانی `round(0.02*fs)` و `SpectrumType` پیش‌فرض
`power`) و بسامدی (`S,f`)، با خروجی‌های اضافی مستند
`[spread,centroid]` و `[skewness,spread,centroid]` و
`[kurtosis,spread,centroid]` و `[crest,peak,mean]` و
`[flux,finalState]`؛ `melSpectrogram` با بانک فیلتر مثلثی
نیم‌هم‌پوشان روی مقیاس مل oshaughnessy و `NumBands` پیش‌فرض
32 و نرمال‌سازی‌های `bandwidth` و `area` و `none` و
`WindowNormalization`؛ `harmonicRatio` با خودهمبستگی
نرمال‌شده تا تأخیر 40 ms، جست‌وجو پس از نخستین گذر صفر و
درون‌یابی سهموی، پنجرهٔ پیش‌فرض 30 ms Hamming و گام 10 ms؛
`zerocrossrate` با روش‌های `difference` (وزن
`|sign diff|/2` بر طول پنجره) و `comparison` و مثال‌های
مستند 0.95 و 0.90 و گزینه‌های `Level` و `Threshold` و
`TransitionEdge` و `ZeroPositive` و `InitialState` و سه
خروجی rate و count و indices؛ `pitch` هر پنج روش `NCF` و
`PEF` و `CEP` و `LHS` و `SRH` در برابر f0 حقیقی لحن‌های
هارمونیک ساخته‌شده با تلرانس نسبی ۳٪ و `loc` دقیق؛ و
`audioFeatureExtractor` با ترتیب ۲۵ ویژگی و طول‌ها (مثال
مستند mfcc تا shortTimeEnergy برابر 43 و همه‌روشن پیش‌فرض
713) و `info` با صورت `all` و پارامترهای پیش‌فرض و
`setExtractorParameters` با بازنشانی. یک عنصر یک اسکالر
سنجیده است و خطا به‌جای مقدار همهٔ عناصر را ناهمخوان
می‌کند؛ ۹۶ ورودی نامعتبر (۳۲ در هر بذر) باید `EvalError`
بدهند و پیام «تعریف‌نشده» در شمارش خطای معتبر نمی‌آید تا
اجرای پیش از ساخت کاذب سبز نشود. تلرانس بخش‌های فرمولی
1e-8 نسبی و pitch برابر ۳٪ در برابر حقیقت ساخته‌شده است.

نتیجهٔ نخست ۳۴٬۰۸۷ از ۳۴٬۰۸۷ عنصر ناهمخوان بود؛ پس از
ساخت هر ۱۸ نام در `ext_fuzz450.py` به صفر رسید. در میانهٔ
کار سه اصلاح مرجع/پیاده‌سازی ثبت می‌شود: روش `comparison`
در `zerocrossrate` گذر از حالت آغازین صفر به نمونهٔ نخست
را نمی‌شمارد (مثال مستند 0.90) و مرجع و پیاده‌سازی هر دو
چنین شدند؛ `LHS` با وزن 1/k و کف لگاریتمی یک‌درصد بیشینهٔ
طیف از زیرهارمونیک رها شد؛ و `CEP` با همان کف لگاریتمی به
دقت ۳٪ رسید. `mr.py` و `PHASES-fa.md` و `BACKLOG-fa.md` و
`DOCS-fa.md` و `aot.py` و فایل‌های لاین‌های دیگر دست
نخوردند؛ ثبت خودکار از glob ‏`ext_*.py` است و کامیت با
هماهنگ‌کننده است. نگهبان `test_fuzz450.py` ‏۱۵ تست دارد
(۱۰ گذرنده و ۵ `expectedFailure`).

| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |
| --- | ---: | ---: | ---: | ---: |
| afe | ۱۸ | ۲۷۳ | ۲۷۳ | ۰ |
| harmonic | ۳۶ | ۱٬۷۲۸ | ۱٬۷۲۸ | ۰ |
| invalid | ۹۶ | ۹۶ | ۹۶ | ۰ |
| mel | ۲۱ | ۸٬۱۳۵ | ۸٬۱۳۵ | ۰ |
| pitch | ۲۱ | ۱٬۸۹۰ | ۱٬۸۹۰ | ۰ |
| pitch_loc | ۱۸ | ۸۱۰ | ۸۱۰ | ۰ |
| spectral_freq | ۲۳۴ | ۱٬۷۹۰ | ۱٬۷۹۰ | ۰ |
| spectral_time | ۲۱۰ | ۱۴٬۰۴۶ | ۱۴٬۰۴۶ | ۰ |
| zcr | ۳۶ | ۵٬۳۱۹ | ۵٬۳۱۹ | ۰ |
| **جمع** | **۶۹۰** | **۳۴٬۰۸۷** | **۳۴٬۰۸۷** | **۰** |

## نام ردشده

`shortTimeEnergy` تابع مستقل مستند MathWorks نیست؛ فقط
ویژگی `audioFeatureExtractor` است با فرمول مستند
`sTE = sum(xbw.^2,1)` روی سیگنال قاب‌بندی و پنجره‌شده.
ساخته نشد و `exist('shortTimeEnergy')` صفر می‌ماند (در
نگهبان پین شده است)؛ به همین سان `linearSpectrum` و
`melSpectrum` و `barkSpectrum` و `erbSpectrum` نام ویژگی‌اند
نه تابع و ساخته نشدند.

## نام‌های ساخته‌شده (۱۸)

توصیف‌گرهای طیفی: `spectralCentroid` و `spectralCrest` و
`spectralDecrease` و `spectralEntropy` و `spectralFlatness`
و `spectralFlux` و `spectralKurtosis` و
`spectralRolloffPoint` و `spectralSkewness` و
`spectralSlope` و `spectralSpread`، هر یک با امضای
`(x,f,Name,Value)`؛ `f` اسکالر یعنی سیگنال زمانی با نرخ
نمونه‌برداری و گزینه‌های `Window` و `OverlapLength` و
`FFTLength` و `Range` و `SpectrumType`، و `f` بردار یعنی
طیف `L`-by-`M`-by-`N` با بسامدهای سطرها و نادیده‌گرفتن
گزینه‌های زمانی. `spectralFlux` حالت آغازین جایگاهی و
`NormType` و `spectralRolloffPoint` گزینهٔ `Threshold`
دارد.

طیف‌نگار و دوره‌ای: `melSpectrogram(audioIn,fs,...)` با سه
خروجی `S` باند در قاب در کانال و `F` مرکز باندها و `T` مرکز
قاب‌ها و گزینه‌های `Window` و `OverlapLength` و
`FFTLength` و `NumBands` و `FrequencyRange` و
`SpectrumType` و `WindowNormalization` و
`FilterBankNormalization` و صورت قدیمی `WindowLength`؛
`pitch(audioIn,fs,...)` با `[f0,loc]` و گزینه‌های `Method`
و `Range` و `WindowLength` و `OverlapLength` (منفی نیز) و
`MedianFilterLength`؛ `harmonicRatio(audioIn,fs,...)` با
`Window` و `OverlapLength`؛ و `zerocrossrate(x,...)` با
`[rate,count,indices]` و گزینه‌های مستندش.

استخراج‌گر: `audioFeatureExtractor(Name,Value)` ساختار با
میدان‌های `Window` (پیش‌فرض `hamming(1024,'periodic')`) و
`OverlapLength` (512) و `SampleRate` (44100) و `FFTLength`
(`[]`) و `SpectralDescriptorInput` (`'linearSpectrum'`) و
`FeatureVectorLength` و ۲۵ ویژگی منطقی از `linearSpectrum`
تا `shortTimeEnergy` و میدان درونی `ExtractorParameters`؛
`info(aFE)` و `info(aFE,'all')` نگاشت ستون‌ها و پارامترها؛
و `setExtractorParameters` با صورت‌های نام-مقدار و ساختار
پارامتر و بازنشانی بی‌پارامتر، که ساختار تازه برمی‌گرداند.
پارامترهای تنظیم‌پذیر ده ویژگی مستند با پیش‌فرض‌هایشان
هستند و پیش‌فرض‌های پویا (`FrequencyRange` و شمار باند
erb با `ceil(hz2erb(fs/2)-hz2erb(0))`) از `SampleRate`
پیروی می‌کنند تا وقتی صریح نشانده شوند.

## کاتالوگ نقص‌ها

- **D1 — `extract(aFE,x)` نیست** (پروب، پین‌شده): صورت
  مستند استخراج ویژگی خطای نام موجود رشته‌ای `extract`
  می‌دهد و این ماژول حق override ندارد. بازتولید کمینه:
  `a=audioFeatureExtractor('mfcc',true); f=extract(a,sin(2*pi*440*(0:7999)'/16000))`
  خطا می‌دهد و باید ماتریس قاب در 13 بدهد.
- **D2 — شیء handle نیست** (پروب، پین‌شده):
  `setExtractorParameters` بی‌انتساب گم می‌شود و
  `FeatureVectorLength` پس از `a.mfcc=true` کهنه می‌ماند،
  چون شیء ساختار است. بازتولید کمینه:
  `a=audioFeatureExtractor(); a.mfcc=true; a.FeatureVectorLength`
  صفر می‌دهد و باید 13 بدهد؛ `info(a)` درست حساب می‌کند.
- **D3 — سازندهٔ بی‌پرانتز نیست** (پروب، پین‌شده): در
  MATLAB ‏`a=audioFeatureExtractor` شیء پیش‌فرض می‌دهد،
  اما تجزیه‌گر خانه نام برهنه را متغیر می‌خواند.
  بازتولید کمینه: `a=audioFeatureExtractor` خطای «متغیر
  تعریف‌نشده» می‌دهد؛ `audioFeatureExtractor()` کار می‌کند.
- **D4 — نام‌های همسایهٔ مستند نیستند** (پروب، پین‌شده):
  `gtcc` و `audioDelta` و `designAuditoryFilterBank`
  مستندند و هر سه غایب‌اند (`exist` صفر). بازتولید کمینه:
  `exist('gtcc')` صفر است و باید 5 باشد.
- **D5 — ورودی timetable در `zerocrossrate` نیست**
  (پروب، پین‌شده): صورت مستند `zerocrossrate(TT)` خطای
  نام‌دار می‌دهد؛ فقط ورودی عددی هست. بازتولید کمینه:
  `TT=timetable(seconds((0:3)'),[1;-1;1;-1]); zerocrossrate(TT)`
  خطا می‌دهد و باید 0.875 بدهد.

## قراردادهای پین‌شده و مانده‌های صادقانه

قراردادهای پین‌شدهٔ زیر با MATLAB زنده وارسی نشده‌اند و از
اسناد و مرجع‌های مستقل گرفته شده‌اند: قاب‌بندی از نمونهٔ
صفر با گام `Window-Overlap` و فقط قاب‌های کامل (دنبالهٔ
ناقص دور ریخته می‌شود) و بردار سطری یک کانال است؛ طیف
یک‌سویه با نرمال‌سازی پنجره `|X|/sum(Window)` و توان مربع
آن، که مقیاس `spectralFlux` و `spectralSlope` را تعیین
می‌کند؛ `Range` بین‌های درون بازهٔ بسته را نگه می‌دارد و
در ورودی بسامدی گزینه‌های زمانی نادیده گرفته می‌شوند؛ طیف
صفر همهٔ توصیف‌گرها را صفر می‌دهد و آنتروپی بر `log` شمار
بین‌هاست و مخرج کاهش طیفی `k-b1` است؛ حالت
`spectralFlux` طیف درون `Range` به شکل بین در کانال است؛
`pitch` پیش‌فرض `Method` برابر `NCF` و `Range` برابر
`[50 400]` و `WindowLength` برابر `round(0.052*fs)` و گام
10 ms است و پنج روش تقریب‌های مستندند (NCF خودهمبستگی
نرمال‌شده با نخستین قلهٔ بالای ۹۰٪ بیشینه، PEF تابع
تفاضل نرمال‌شده، CEP کپستروم با کف لگاریتمی یک‌درصد، LHS
جمع لگاریتمی وزن‌دار هارمونیک‌ها با همان کف، SRH جمع
هارمونیک منهای زیرهارمونیک وزن‌دار) نه رونوشت بیت‌به‌بیت
MATLAB، و درستی‌شان فقط در برابر f0 حقیقی لحن‌های
هارمونیک با تلرانس ۳٪ سنجیده شده است؛ `harmonicRatio`
سکوت را صفر می‌دهد؛ `melSpectrogram` پنجرهٔ پیش‌فرض
`hamming(round(0.03*fs),'periodic')` دارد و مرکز قاب
`(start+(WindowLength-1)/2)/fs` است و نرمال‌سازی
`bandwidth` تقسیم بر پهنای فیلتر بر حسب Hz و `area` تقسیم
بر مساحت گسستهٔ فیلتر است؛ `zerocrossrate` در روش
`comparison` گذر از صفر درون سیگنال را نمی‌شمارد و حالت
قاب بعد نمونهٔ پیش از گام است؛ پارامترهای صریح استخراج‌گر
در میدان اضافی `ExtractorParameters` می‌نشینند و
`Rectification` پیش‌فرض `log` پین شده است. مانده‌ها: D1 تا
D5، رسم بی‌خروجی توصیف‌گرها و `pitch` و `melSpectrogram`
(در خانه بی‌صدا مقدار برمی‌گردد و شکلی کشیده نمی‌شود)،
ورودی datastore و gpuArray، و برابری عددی روش‌های pitch و
مقیاس طیف با MATLAB زنده.

## منابع قرارداد

- توصیف‌گرهای طیفی: https://in.mathworks.com/help/audio/ug/spectral-descriptors.html
- spectralCentroid: https://in.mathworks.com/help/audio/ref/spectralcentroid.html
- melSpectrogram: https://www.mathworks.com/help/releases/R2022a/audio/ref/melspectrogram.html
- pitch: https://ch.mathworks.com/help/audio/ref/pitch.html
- harmonicRatio: https://se.mathworks.com/help/audio/ref/harmonicratio.html
- zerocrossrate: https://www.mathworks.com/help/releases/R2022b/signal/ref/zerocrossrate.html
- audioFeatureExtractor: https://www.mathworks.com/help/releases/R2023b/audio/ref/audiofeatureextractor.html
- info: https://in.mathworks.com/help/audio/ref/audiofeatureextractor.info.html
- setExtractorParameters: https://www.mathworks.com/help/releases/R2022a/audio/ref/audiofeatureextractor.setextractorparameters.html
