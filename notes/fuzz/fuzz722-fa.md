# گام ۷۲۲ — ماندهٔ SerDes Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

RF Toolbox در گام‌های ۴۳۰ (تبدیل‌های پارامتر شبکه) و ۵۱۸
(عناصر مدار) بسته شده بود، پس طبق دستور ماندهٔ
Mixed-Signal/SerDes برگزیده شد؛ نام SerDes و Mixed-Signal
در PHASES-fa.md و fuzz*-fa.md فقط اشارهٔ گام ۶۸۶ بود و
هیچ گام فازینگی نداشت. غیبت هر ۲۴ نام زیر پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی
۵۶۸۹ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این
فایل دقیقاً ۲۴ است). قرارداد هر نام از صفحه‌های رسمی
MathWorks SerDes Toolbox خوانده شد: impulse2step و
impulse2pulse و step2impulse (سطرهای خروجی یکی کمتر از
ورودی، مستند) و pulse2impulse (مشتق پاسخ پلهٔ بازسازی‌شده)
و pulse2wave (کانولوشن دایره‌ای مستند) و wave2pulse (با
K اختیاری و طول N·K مستند) و pulse2pda؛ optPulseMetric با
الگوریتم مثال رسمی (مرتب‌سازی قدرمطلق پالس در هر فاز،
nBER از BER هدف، افزایش BER تا باز شدن چشم) و ده فیلد
struct مستند و COM=20log10(Signal/Noise)؛ prbs با
خروجی‌های pattern و seed و tapPosition و صورت reverse؛
eyeMask و eyeMaskRectangle و eyeMaskDiamond و
eyeMaskHexagon با صورت‌های ساخت مستند؛ و یازده تابع
jitter و timingError و timeIntervalError با تعریف‌های
صفحهٔ رسمی jitter: TJ مستقیم از دنبالهٔ خطای زمانی، DCD
اختلاف میانگین لبه‌های زوج و فرد، DDJ ترکیب ISI و DCD،
DJ افزودن SJ، RJ مانده پس از جبران DJ و فیلدهای struct
مثال رسمی jitter. هیچ عددی ساخته نشد: نام‌هایی که
پیش‌فرض یا قرارداد عددی‌شان از سند رسمی قطعی درنمی‌آمد
(از جمله pulse2stateye با بین‌بندی Hula-Hoop نامستند و
eyeDiagramSI و eyeContour و SParameterChannel با
پیش‌فرض‌های نامشهود و خانوادهٔ سنجش چشم وابسته به آن‌ها)
ساخته نشدند و در مانده می‌مانند. سیم‌کشی با glob خودکار
ext_*.py در mr.py است؛ mr.py دست نخورد و وابستگی تازه‌ای
افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۲۲ و ۱۷۲۲ و ۲۷۲۲) در برابر مرجع
تحلیلی مستقل در تست اجرا شد: در هر کیس پاسخ ضربهٔ تصادفی
میرا، الگوی دادهٔ تصادفی، مرتبهٔ prbs و ابعاد ماسک تصادفی
و موج NRZ با آفست لبه‌های معلوم ساخته شد و همهٔ خروجی‌ها
(تبدیل‌ها و رفت‌وبرگشت pulse2wave/wave2pulse و
impulse2pulse/pulse2impulse، فیلدهای optPulseMetric،
هندسهٔ ماسک‌ها، خطای زمانی و TJ و DCD بازیابی‌شده از
آفست‌های معلوم) با مرجع سنجیده شد. نتیجه:
cases=270 elements=88622 mismatches=0
(پیش از ساخت هر ۲۴ نام غایب بود، پس ناهمخوانی ۸۸٬۶۲۲ به
۰ رسید). مثال مستند prbs (برابری الگوی یک‌جا و بیت‌به‌بیت
با seed)، مثال رأس‌های eyeMask و Position، فیلدهای
struct مستند optPulseMetric و jitter و دوازده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد: ۵ سبز و
۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۲۴)

impulse2step، impulse2pulse، step2impulse،
pulse2impulse، pulse2wave، wave2pulse، pulse2pda،
optPulseMetric، prbs، eyeMask، eyeMaskRectangle،
eyeMaskDiamond، eyeMaskHexagon، timingError،
timeIntervalError، jitterTotal، jitterDutyCycle،
jitterIntersymbol، jitterDataDependent،
jitterSinusoidal، jitterPeriodic، jitterDeterministic،
jitterRandom، jitter.

## نام‌های ردشده (۲۵، بی‌سند/غلط‌حروف و پین‌شده در تست)

pulse2stateye و eyeDiagramSI و eyeContour و
SParameterChannel و eyeMaskFromFile و eyeHeight و
eyeWidth و eyeArea و eyeAmplitude و eyeLevels و
eyeCrossing و eyeCenter و eyeLinearity و com و vec و
upperContour و lowerContour و closedContour و
serdesSystem (قرارداد عددی یا پیش‌فرضشان از سند رسمی
وریفای نشد یا وابسته به اشیای ساخته‌نشده‌اند)؛
impulse2Pulse و Pulse2Wave و PRBS و EyeMask و jittertotal
و TimingError (صورت غلط از نظر بزرگی و کوچکی حروف)؛
غیبتشان در تست نگهبان پین شده است.

## انحراف‌ها D1 تا D8

- D1: DebounceGain و DebounceHold مستند پذیرفته می‌شوند
  اما هیسترزیس آستانه اعمال نمی‌شود؛ تشخیص لبه فقط با
  آستانهٔ نامی است.
- D2: پیش‌فرض‌های اکتشافی مستند (استنتاج SymbolThresholds
  و SymbolTime و SampleInterval از هیستوگرام و داده)
  ساخته نشد؛ بدون SymbolTime یا موج مرجع خطای صریح
  می‌دهد و آستانهٔ پیش‌فرض میانگین کمینه و بیشینه است،
  نه هیستوگرام رسمی.
- D3: eyeMask struct است؛ Shape به‌صورت struct با X و Y
  نگه داشته می‌شود نه polyshape، class نام کلاس مستند را
  نمی‌دهد و نام فیلدهای Width و Height و Width2 از سند
  رسمی وریفای نشد.
- D4: pulse2stateye ساخته نشد؛ بین‌بندی هیستوگرام
  Hula-Hoop و قرارداد VH و TH از سند رسمی قطعی درنمی‌آمد
  و عدد ساختگی گذاشته نشد.
- D5: اشیای eyeDiagramSI و eyeContour و SParameterChannel
  و خانوادهٔ سنجش چشم وابسته به آن‌ها (eyeHeight و
  eyeWidth و com و vec و مانند آن‌ها) ساخته نشدند؛
  پیش‌فرض ویژگی‌هایشان در سند خوانده‌شده مشهود نبود.
- D6: اشیای پکیج serdes.* (serdes.CTLE و serdes.DFE و
  serdes.FFE و serdes.ChannelLoss و مانند آن‌ها) نیستند؛
  نام تخت معادلشان مستند نیست و ساخته نشد.
- D7: pulse2pda خروجی E را ماتریس دو ستونی بالا و پایین
  می‌دهد، حال آنکه سند آن را بردار می‌خواند؛ مقیاس
  ترازهای مدولاسیون و قرارداد TH نیز از سند قطعی
  وریفای نشد.
- D8 (مرز واقعی موتور): Plot در توابع jitter رسم نمی‌کند،
  تجزیهٔ jitter فقط NRZ با آستانهٔ یگانه و PastSymbols
  پیش‌فرض ۳ (نامستند) است و امضای خروجی jitterPeriodic
  و jitterSinusoidal و jitterRandom از سند خوانده‌شده
  قطعی وریفای نشد؛ شبیه‌سازی کانال و IBIS-AMI نیز در
  تراز نیست و عدد ساختگی ساخته نمی‌شود.
