# گام ۶۳۸ — هستهٔ محاسباتی LTE Toolbox (لاین ۲)

## شاهد

هستهٔ محاسباتی LTE Toolbox پیش‌تر پوشش نیافته بود (Vehicle
Network در گام ۵۵۸ بسته شده بود و هیچ نام `lte*` در مفسر
نبود): در آغاز لاین شمار builtinها ۵۰۵۸ بود و هر ۲۴ نام
زیر پیش از ساخت، با مفسر غایب راستی‌آزمایی شد؛ پس از
ساخت ۵۰۸۲ است (+۲۴). قراردادها از صفحه‌های رسمی
MathWorks و TS 36.211/36.212 خوانده شد.
`lteTransmitDiversityPrecode` نام مستندی نیست —
پیش‌کدگذاری تنوع ارسال در `lteDLPrecode` است — و ساخته
نشد؛ در فهرست ردشده‌ها پین شده است.

فاز: سه بذر (638638 و 2718 و 42) در برابر مرجع‌های
مستقلِ جداگانه‌نوشته‌شده در `test_fuzz638.py`: فرمول‌های
صریح تودرتوی صورت فلکی برای هر مدولاسیون، تقسیم
چندجمله‌ای عددی CRC، کانولوشن چرخه‌ای برای کد
کانولوشنال دم‌پیچ، درهم‌تنندهٔ زیربلوکی ماتریسی برای
تطبیق نرخ، ساخت زادوف‌چو و m-sequence، رفت‌وبرگشت
تحلیلی OFDM/SC-FDMA، فرمول موقعیت و دنبالهٔ CRS، و شاهد
OSFBC با کانال معلوم مصنوعی و دو آنتن گیرنده.

نتیجه: `cases=501 elements=100411 mismatches=0` (پیش از
ساخت هر ۲۴ نام غایب بود). گارد: ۳ تست سبز و ۸
expectedFailure (D1 تا D8) و هر ۲۴ مثال راهنما اجرا شد.
در مسیر ساخت سه نقص گرفته و اصلاح شد: بازنویسی
backpointer ویتربی روی هدف‌های تکراری (دو حالت پیشین به
یک حالت می‌رسند و آخرین برنده می‌شد، نه بهترین)، جای
ضربه‌های LFSR در CRC یک واحد جابه‌جا بود، و نویز تست
سخت برای 1024QAM با فاصلهٔ صورت فلکی مقیاس نشده بود.

مثال‌های مستند پین‌شده عیناً: `lteOFDMInfo` برای ۵۰
بلوک منبع (SamplingRate ‏15360000 و Nfft ‏1024 و
Windowing ‏6 و طول‌های CP ‏[80 72…])، `lteSCFDMAInfo`
برای ۵۰ بلوک (15360000)، اندازهٔ شبکهٔ ۹ بلوک در CP
عادی و گسترده (108×14 و 108×12)، `ltePRBS(162,4)` برابر
1011 و صورت signed آن ‎-1,1,-1,-1 و پنج خروجی نخست با
cinit صفر، مثال CRC ماسک‌دار (err برابر 8 بی‌ماسک و 0 با
ماسک)، مثال دمدولاسیون سخت QPSK، شاخص‌های PSS/SSS در
زیرقاب ۰ و تهی‌بودن PSS بیرون زیرقاب‌های ۰ و ۵، شمار
CRS (پورت ۰ ‏48 و پورت ۲ ‏24 در ۶ بلوک)، و طول موج OFDM
شش بلوک (1920 نمونه).

## نام‌های افزوده (۲۴)

`lteDLResourceGridSize lteOFDMInfo lteOFDMModulate
lteOFDMDemodulate lteSCFDMAInfo lteSCFDMAModulate
lteSCFDMADemodulate ltePSS lteSSS lteCellRS
lteCellRSIndices ltePSSIndices lteSSSIndices ltePRBS
lteSymbolModulate lteSymbolDemodulate lteCRCEncode
lteCRCDecode lteConvolutionalEncode
lteConvolutionalDecode lteRateMatchConvolutional
lteRateRecoverConvolutional lteDLPrecode
lteTransmitDiversityDecode`

- `lteDLResourceGridSize`: ‏[12·NDLRB, ‏14 یا 12, ‏CellRefP]
  از ساختار `enb`.
- `lteOFDMInfo`/`lteSCFDMAInfo`: Nfft کوچک‌ترین توان دوی
  ≥ ‏12·NRB/0.85، نرخ نمونه‌برداری Nfft·15kHz، طول‌های
  CP مقیاس‌شده از مبنای 2048، Windowing پیش‌فرض جدولی
  (128→4 و 256→6 و 512→4 و 1024→6 و 2048→8) و NSCPRB ‏12.
- `lteOFDMModulate`/`lteOFDMDemodulate`: درج DC و IFFT و
  CP و پنجرهٔ کسینوسی برافراشته با هم‌پوشانی چرخه‌ای؛
  دمدولاسیون با cpfraction (پیش‌فرض 0.55) و اصلاح فاز
  جابه‌جایی چرخه‌ای، وارون دقیق مدولاسیون است، با
  پنجره و بی‌پنجره. شبکهٔ سه‌بعدی چندآنتنه پذیرفته است.
- `lteSCFDMAModulate`/`lteSCFDMADemodulate`: همان هسته
  با جابه‌جایی نیم‌زیرحاملی بالاسو.
- `ltePSS`: زادوف‌چوی ۶۲تایی با ریشه‌های 25/29/34 بر
  حسب NCellID mod 3. `lteSSS`: دو m-sequence درهم‌تنیده
  با اسکرامبلرهای c و z بر حسب گروه سلول و زیرقاب ۰/۵.
- `lteCellRS`/`lteCellRSIndices`: دنبالهٔ CRS از PRBS با
  cinit استاندارد و زیرمجموعهٔ مرکزی (m+110−NRB)،
  موقعیت‌ها با v و vshift برای پورت‌های ۰ تا ۳ در CP
  عادی و گسترده؛ صورت خطی و `sub` و `0based`.
- `ltePSSIndices`/`lteSSSIndices`: ۶۲ عنصر مرکزی FDD،
  PSS در آخرین نماد اسلات ۰/۱۰ و SSS نماد پیش از آن؛
  بیرون زیرقاب‌های ۰ و ۵ تهی.
- `ltePRBS`: گلد طول‌۳۱ با Nc ‏1600، صورت `[p n]`
  زیر‌دنباله و نگاشت binary/signed و خروجی دوم cinit.
- `lteSymbolModulate`/`lteSymbolDemodulate`: ‏BPSK تا
  1024QAM با نگاشت تودرتوی گری TS 36.211 (بیت‌های زوج
  I و فرد Q، توان میانگین یکانی)؛ سخت نزدیک‌ترین نقطه
  و نرم با علامت مثبت برای بیت ۱.
- `lteCRCEncode`/`lteCRCDecode`: چهار چندجمله‌ای
  8/16/24A/24B با ماسک XOR و بیت پرکنندهٔ ‎-1 (در
  محاسبه صفر و در خروجی حفظ‌شده)؛ err اختلاف XOR است.
- `lteConvolutionalEncode`/`lteConvolutionalDecode`:
  دم‌پیچ K=7 نرخ 1/3 با مولدهای 133/171/165 اکتال،
  خروجی سه جریان پشت‌سرهم؛ رمزگشایی ویتربی نرم دقیق
  با آزمودن هر ۶۴ حالت آغاز و شرط پایان برابر آغاز.
- `lteRateMatchConvolutional`/
  `lteRateRecoverConvolutional`: درهم‌تنندهٔ زیربلوکی
  ۳۲ستونی با جایگشت استاندارد و بیت‌های ساختگی،
  گردآوری بافر چرخه‌ای (جریان ۰ و درهم‌تنیدهٔ ۱/۲)،
  گزینش با تکرار و بازیابی با جمع نرم تکرارها.
- `lteDLPrecode`: ‏Port0 و TxDiversity دوآنتنه
  (SFBC، خروجی دوبرابر سطر) و SpatialMux دوآنتنه
  (یک‌لایه PMI ‏0..3 و دولایه PMI ‏0..2)؛ صورت
  `(enb,chs,in)` نیز پذیرفته است.
- `lteTransmitDiversityDecode`: رمزگشایی OSFBC دوآنتنه
  با کانال میانگین جفت و خروجی دوم CSI.

## نام‌های ردشدهٔ بی‌سند/نامطمئن (۱۲)

`lteTransmitDiversityPrecode lteScramble lteDescramble
ltePrecode lteOFDM lteGoldSeq lteZadoffChuSeq
lteMCSInfo lteCellRSInfo ltePSSSeq lteRateMatch
lteConvEncode`

## انحراف‌ها (D1 تا D8)

- D1: فاصلهٔ زیرحامل MBSFN (‏7.5/2.5/1.25/0.37 kHz در
  CP گسترده) و NB-IoT در SC-FDMA ساخته نشده و خطا
  می‌دهد (پین: info با SCS ‏7.5 در ۱۰MHz باید Nfft ‏2048
  و CP ‏512×6 بدهد).
- D2: شاخص همگام‌سازی TDD ساخته نشده و خطا می‌دهد
  (پین: PSS در زیرقاب ۱ TDD باید ۶۲ شاخص بدهد)؛
  دنبالهٔ SSS بیرون زیرقاب‌های ۰ و ۵ نیز با قاعدهٔ
  نیمهٔ قاب برگردانده می‌شود و وارسی نشده است.
- D3: Nfft سفارشی غیرتوان‌دو (مانند 1536 برای ۱۵MHz)
  ساخته نشده است (پین: SamplingRate باید 23040000
  باشد)؛ مقیاس مطلق موج، شکل دقیق taper پنجره، معنای
  cpfraction و فاز جابه‌جایی نیم‌زیرحاملی SC-FDMA در
  برابر MathWorks وارسی نشده است.
- D4: خروجی نرم دمدولاسیون اختلاف فاصلهٔ مقیاس‌شده
  است؛ تقریب خطی‌تکه‌ای MathWorks بازسازی نشده و فقط
  اندازه‌های مستند BPSK/QPSK دقیق‌اند (پین: اندازهٔ
  بیت دامنه در نقطهٔ بیرونی 16QAM باید 3/sqrt(10)
  باشد).
- D5: کد کانولوشنال برای ورودی کوتاه‌تر از ۶ بیت خطا
  می‌دهد (پین: طول خروجی ۴ بیت باید 12 باشد) و
  رمزگشا ML دقیق دم‌پیچ است، نه traceback ‏42 مستند؛
  در نویز شدید ممکن است با MathWorks فرق کند.
- D6: پیش‌کدگذاری فقط زیرمجموعهٔ دوآنتنه است؛
  SpatialMux چهارآنتنه و CDD و TxDiversity چهارآنتنه
  و رمزگشایی OSFBC چهارآنتنه ساخته نشده و خطا می‌دهد
  (پین: مثال مستند eye(3) با ۴ آنتن و PMI ‏1 باید
  0.2887 بدهد) و کتاب‌کد دولایهٔ SpatialMux و مقیاس
  CSI وارسی نشده است.
- D7: قرارداد ستون آنتن در شاخص‌های `sub` وارسی نشده
  است؛ اینجا شمارهٔ صفحهٔ یک‌مبنا برگردانده می‌شود
  (پین: برای پورت ۲ باید خود شمارهٔ پورت، 2، باشد).
- D8: شاخص PSS/SSS پیش‌فرض فقط پورت ۰ را می‌دهد؛
  پوشش همهٔ پورت‌های CRS در حالت پیش‌فرض وارسی نشده
  است (پین: با CellRefP ‏2 باید 124 شاخص برگردد).
