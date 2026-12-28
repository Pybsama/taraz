# گام ۴۵۳ — بستن نقص‌های صوتی D1 تا D5 (Lane 1)

## شاهد و حکم

کاتالوگ در `fuzz450-fa.md` بود. هر پنج نقص بسته شد؛ هیچ
نقصی رد نشد. پروب‌های کمینهٔ کاتالوگ پیش از ساخت: D1 و D3
و D5 خطا و D2 مقدار `[0 1]` به‌جای `[1 14]` و D4 مقدار
`[0 0 0]` به‌جای `[5 5 5]` می‌دادند؛ پس از ساخت هر پنج
پروب درست است. نگهبان `test_compat453.py` ‏۱۳ تست دارد و
هر ۱۳ سبز است. `test_fuzz450.py` ده تست سبز و پنج
`unexpected success` دارد که همان پروب‌های D1 تا D5‌اند
که اکنون می‌گذرند؛ برداشتن `expectedFailure` آن‌ها با
هماهنگ‌کننده است. `test_compat217.py` و
`test_compat449.py` جمعاً ۴۷ تست سبز و
`test_ext_phase574.py` سبز ماند. شمار builtin از ۳۴۵۸ به
۳۴۶۱ رسید؛ دلتای این لاین ‎+3‎ نام است (`gtcc` و
`audioDelta` و `designAuditoryFilterBank`) و پنج نام
موجود override شدند (`extract` و `zerocrossrate` و
`setExtractorParameters` و `info` و
`audioFeatureExtractor`) با دلتای صفر.

## هر نقص چه شد

- **D1 — `extract(aFE,x)`:** دیسپچ بر نوع ورودی نخست است؛
  `extract` رشته‌ای برای ورودی غیراستخراج‌گر دست‌نخورده
  می‌ماند. خروجی قاب در `FeatureVectorLength` در کانال و
  ترتیب ستون‌ها همان ترتیب `info` است. هر ۲۵ ویژگی ساخته
  می‌شود: طیف خطی/مل/بارک/ERB با پارامترهای
  `setExtractorParameters` خودشان، `mfcc` از طیف مل و
  `gtcc` از طیف ERB با DCT-II متعامدبهنجار پس از
  Rectification و دلتا و دلتا-دلتا با `audioDelta`، یازده
  توصیف‌گر روی `SpectralDescriptorInput` با فرمول‌های گام
  ۴۵۰، و `pitch` و `harmonicRatio` و `zerocrossrate` با
  پنجره و هم‌پوشانی استخراج‌گر و `shortTimeEnergy` با
  فرمول مستند `sum(xbw.^2,1)`. مثال مستند ۴۳ ستونی
  (mfcc تا shortTimeEnergy) و همه‌روشن پیش‌فرض ۷۱۳ ستونی
  در نگهبان وارسی شد.
- **D2 — handle:** `setExtractorParameters` درجا می‌نشیند؛
  بی‌انتساب هم می‌ماند و نام مستعار (`b=a`) همان تغییر را
  می‌بیند. انتساب ویژگی `a.mfcc=true` از قلاب کمینهٔ
  `_HANDLE_STRUCT_ASSIGN_HOOK` در `mr.py` می‌گذرد: مقدار
  وارسی، درجا نوشته و `FeatureVectorLength` همان دم
  بازحساب می‌شود. `FeatureVectorLength` فقط‌خواندنی و
  ویژگی ناشناخته خطای نام‌دار است و ساختار عادی همچنان
  copy-on-write است (در نگهبان پین شد).
- **D3 — سازندهٔ بی‌پرانتز:** `a=audioFeatureExtractor`
  شیء پیش‌فرض می‌دهد؛ نام به فهرست نام‌های برهنهٔ `mr.py`
  افزوده شد، به الگوی `fitoptions` گام ۴۴۹.
- **D4 — نام‌های همسایه:** `gtcc` هم‌قرارداد `mfcc` مستند
  است (`[coeffs,delta,deltaDelta,loc]`، پنجرهٔ پیش‌فرض
  `hamming(round(0.03*fs),'periodic')`، هم‌پوشانی
  `round(0.02*fs)`، `NumCoeffs` پیش‌فرض 13، `LogEnergy`
  پیش‌فرض `'append'`، `Rectification` پیش‌فرض `'log'`،
  `DeltaWindowLength` پیش‌فرض 9) با بانک گاماتون ERB روی
  `FrequencyRange` پیش‌فرض `[50,min(8000,fs/2)]` و شمار
  باند `ceil(hz2erb(hi)-hz2erb(lo))`. `audioDelta`
  قرارداد علّی مستند را دارد: تأخیر `floor(W/2)` و ضریب
  ۲ برابر شیب کمترین‌مربعات کتابی و حالت آغازین صفر و
  `finalCondition` آخرین `W-1` نمونهٔ حالت؛ در نگهبان با
  فرمول مستقل و جریان تکه‌ای وارسی شد.
  `designAuditoryFilterBank` پیش‌فرض mel با ۳۲ باند مثلثی
  نیم‌هم‌پوشان و `FFTLength` برابر 1024 و ۵۱۳ نقطهٔ
  یک‌سویه و `Normalization` پیش‌فرض `'bandwidth'` و
  خروجی‌های `Fc` و `BW` دارد؛ bark مثلثی روی مقیاس
  Traunmüller و erb گاماتون با مرکز هم‌فاصله روی مقیاس
  ERB و شمار باند پیش‌فرض
  `ceil(hz2erb(hi)-hz2erb(lo))` و مقیاس ×۲ یک‌سویهٔ
  R2020b است.
- **D5 — timetable:** `zerocrossrate(TT)` هر ستون عددی
  timetable را کانال مستقل می‌گیرد و گزینه‌های مستند به
  هستهٔ گام ۴۵۰ می‌رسند؛ پروب کاتالوگ 0.875 می‌دهد.
  `table` غیرزمانی و ستون غیرعددی خطای نام‌دار است.

`mr.py` فقط دو قلاب کمینه گرفت: نام برهنهٔ D3 و قلاب
انتساب D2. `PHASES-fa.md` و `BACKLOG-fa.md` و
`DOCS-fa.md` و `aot.py` و فایل‌های لاین‌های دیگر دست
نخوردند و کامیت با هماهنگ‌کننده است.

## قراردادهای پین‌شده و مانده‌های صادقانه

قاب‌بندی از نمونهٔ صفر و فقط قاب‌های کامل و بردار سطری
یک کانال است و سیگنال کوتاه‌تر از پنجره صفر قاب می‌دهد.
طیف خطی `|X|/sum(Window)` با `WindowNormalization` و
توان مربع آن در `SpectrumType='power'` است و `ApplyLog`
یعنی `log10` با کف eps. بانک مل/بارک مثلث نیم‌هم‌پوشان
با لبه‌های هم‌فاصله روی مقیاس و مرکز لبه‌های درونی و
`BW` پهنای مثلث بر حسب Hz است؛ `'bandwidth'` تقسیم بر
`BW` و `'area'` تقسیم بر مساحت گسسته است و
`FilterBankDesignDomain='warped'` مثلث را در دامنهٔ
مقیاس می‌سازد. مل oshaughnessy برابر
`2595*log10(1+f/700)` و slaney خطی زیر 1000 Hz با شیب
`3/200` و لگاریتمی بالای آن است؛ بارک Traunmüller برابر
`26.81/(1+1960/f)-0.53` است. گاماتون ERB پاسخ بزرگی
`(1+((f-fc)/b)^2)^-2` با `b=1.019*24.7*(1+4.37*fc/1000)`
دارد. کپسترال DCT-II متعامدبهنجار است، `'log'` با کف
`1e-12` و log-energy برابر `log(sum((x.*Window).^2))` با
همان کف است و شار طیفی قاب نخست صفر است. هیچ‌یک با
MATLAB زنده وارسی نشده است. مانده‌ها: صورت datastore و
gpuArray در `extract` (خطای نام‌دار)، ورودی مختلط `gtcc`
با `loc` شمار قاب، رسم بی‌خروجی، و برابری عددی مقیاس
طیف و کپسترال و گاماتون با MATLAB زنده.

## منابع قرارداد

- audioFeatureExtractor: https://www.mathworks.com/help/releases/R2023b/audio/ref/audiofeatureextractor.html
- extract: https://uk.mathworks.com/help/audio/ref/audiofeatureextractor.extract.html
- mfcc (قرارداد هم‌خانوادهٔ gtcc): https://www.mathworks.com/help/releases/R2022a/audio/ref/mfcc.html
- audioDelta: https://www.mathworks.com/help/audio/ref/audiodelta.html
- designAuditoryFilterBank: https://www.mathworks.com/help/releases/R2022a/audio/ref/designauditoryfilterbank.html
- zerocrossrate: https://www.mathworks.com/help/releases/R2022b/signal/ref/zerocrossrate.html
