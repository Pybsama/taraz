# گام ۶۳۴ — هستهٔ محاسباتی WLAN Toolbox ‏(802.11) (لاین ۲)

## شاهد

هستهٔ محاسباتی WLAN Toolbox پیش‌تر پوشش نیافته بود: در آغاز
لاین شمار builtinها ۵۰۳۲ بود و هر ۲۴ نام زیر پیش از ساخت،
با مفسر غایب راستی‌آزمایی شد؛ پس از ساخت ۵۰۵۶ است (+۲۴).
قراردادها از صفحه‌های رسمی MathWorks و IEEE 802.11 خوانده
شد. `wlanSIG` نام مطمئنی نیست و ساخته نشد؛ در فهرست
ردشده‌ها پین شده است.

فاز: سه بذر (634634 و 2718 و 42) در برابر مرجع‌های
مستقلِ جداگانه‌نوشته‌شده در `test_fuzz634.py`: ساخت صورت
فلکی با ترتیب گری صعودی، BCC با ثبات انتقال عددی و ماتریس
پانکچر استاندارد، ویژگی‌های اسکرامبلر (دورهٔ ۱۲۷، توازن
۶۴ یک، رفت‌وبرگشت، خطی‌بودن)، فرمول‌های تحلیلی OFDM و
مدت میدان‌ها، رمزگشایی چیدمان L-SIG و HT-SIG، و شاهد
گیرنده با تأخیر و CFO و کانال معلوم مصنوعی.

نتیجه: `cases=219 elements=16723 mismatches=0` (پیش از
ساخت هر ۲۴ نام غایب بود). گارد: ۳ تست سبز و ۸
expectedFailure (D1 تا D8). در مسیر ساخت سه نقص گرفته و
اصلاح شد: دنبالهٔ L-STF یک صفر کم داشت (۵۲ به‌جای ۵۳
عضو)، جبر خطی‌بودن اسکرامبلر در تست نادرست بود، و فرض
«علامت LLR دقیق همیشه بیت ارسالی است» برای 4096QAM با
noiseVar بزرگ‌تر از مربع فاصلهٔ نقاط نادرست از آب درآمد
(رفتار پیاده‌سازی درست بود؛ نویز تست با فاصلهٔ صورت فلکی
مقیاس شد).

مثال‌های مستند پین‌شده عیناً: پیش‌فرض‌های پنج شیء
پیکربندی (NonHT ‏CBW20 و MCS0 و PSDULength ‏1024؛ VHT
‏CBW80؛ HE ‏APEPLength ‏1024 و GuardInterval ‏0.8 و
LDPC)، `wlanOFDMInfo` برای NonHT ‏(FFT ‏64 و ۵۲ تن و
پایلوت‌های ‎-21,-7,7,21) و HT40 ‏(128 و 114) و VHT80 و
HE20 ‏(256 و 242) و HE160 ‏(2048 و 1992)، شاخص میدان
NonHT پیش‌فرض (L-STF ‏1:160 و L-SIG ‏321:400 و داده
401:27840 با ۳۴۳ نماد)، HT پیش‌فرض (داده 721:26000 با
۳۱۶ نماد) و VHT پیش‌فرض CBW80 (داده 3201:25920 با ۷۱
نماد)، چیدمان L-SIG (نرخ 1101 برای MCS0، طول LSB-نخست،
پاریتهٔ زوج، شش صفر دم) و HT-SIG ‏(۴۸ بیت)، و طول ۱۶۰
نمونه‌ای L-STF و L-LTF.

## نام‌های افزوده (۲۴)

`wlanNonHTConfig wlanHTConfig wlanVHTConfig
wlanHESUConfig wlanEHTSUConfig wlanSymbolModulate
wlanSymbolDemodulate wlanBCCEncode wlanBCCDecode
wlanScramble wlanOFDMInfo wlanOFDMModulate
wlanOFDMDemodulate wlanFieldIndices wlanSampleRate
wlanLSTF wlanLLTF wlanLSIG wlanHTSIG wlanPacketDetect
wlanSymbolTimingEstimate wlanCoarseCFOEstimate
wlanFineCFOEstimate wlanLTFChannelEstimate`

- پنج شیء پیکربندی به صورت ساختار با فیلد `Type` و
  ویژگی‌های هستهٔ مستند و پیش‌فرض‌های رسمی؛ جفت‌های
  نام-مقدار پذیرفته است و پهنای باند و MCS هنگام ساخت
  وارسی می‌شود.
- `wlanSymbolModulate`/`wlanSymbolDemodulate`: هفت طرح
  BPSK تا 4096QAM با نگاشت گری 802.11 (نیمهٔ نخست بیت‌ها
  I و نیمهٔ دوم Q، توان میانگین یکانی)؛ دمدولاسیون نرم
  LLR دقیق لگاریتم-مجموع-نما (مثبت یعنی بیت ۰) و سخت
  نزدیک‌ترین نقطه.
- `wlanBCCEncode`/`wlanBCCDecode`: کد کانولوشنال K=7 با
  مولدهای 133/171 اکتال و پانکچر نرخ‌های 1/2 و 2/3 و 3/4
  و 5/6؛ رمزگشایی ویتربی نرم ۶۴حالته با دی‌پانکچر.
- `wlanScramble`: اسکرامبلر x^7+x^4+1 با مقدار آغازین
  عددی ۱..۱۲۷ یا بردار دودویی ۷تایی؛ دورهٔ ۱۲۷.
- `wlanOFDMInfo`: FFTLength و NumTones و شاخص تن‌های
  اشغالی/داده/پایلوت به شمارهٔ زیرحامل نسبی؛ برنامهٔ تن
  NonHT و HT/VHT ‏20/40 و VHT80 و HE20 دقیق است.
- `wlanOFDMModulate`/`wlanOFDMDemodulate`: IFFT یکانی با
  پیشوند چرخه‌ای (Long ‏FFT/4 و Short ‏FFT/8 و HE بر حسب
  GuardInterval)؛ دمدولاسیون وارون دقیق آن است.
- `wlanFieldIndices`: بازهٔ [آغاز پایان] میدان‌ها برای
  NonHT و HT و VHT از مدت‌های استاندارد و شمار نماد داده
  (16 بیت سرویس + PSDU + 6 بیت دم بر N_DBPS)؛ صورت
  ساختار و صورت نام میدان ('L-SIG' و مانند آن).
- `wlanSampleRate`: پهنای باند کانال بر حسب هرتز.
- `wlanLSTF`/`wlanLLTF`: موج زمانی CBW20 از دنباله‌های
  فرکانسی استاندارد (L-STF ده تکرار ۱۶نمونه‌ای، L-LTF
  ‏GI ‏۳۲نمونه‌ای و دو نماد ۶۴نمونه‌ای) با مقیاس یکانی.
- `wlanLSIG`: ۲۴ بیت NonHT با جدول نرخ 802.11a و طول و
  پاریتهٔ زوج. `wlanHTSIG`: ۴۸ بیت HT با CRC-8.
- گیرندهٔ CBW20: `wlanPacketDetect` با خودهمبستگی
  وقفهٔ ۱۶، `wlanSymbolTimingEstimate` با همبستگی قالب
  L-LTF، `wlanCoarseCFOEstimate` از فاز وقفهٔ ۱۶ در
  L-STF، `wlanFineCFOEstimate` از فاز وقفهٔ ۶۴ در L-LTF،
  و `wlanLTFChannelEstimate` با تقسیم LS بر دنبالهٔ
  L-LTF.

## نام‌های ردشدهٔ بی‌سند/نامطمئن (۱۲)

`wlanSIG wlanNoiseEst wlanSymbolMod wlanBCC wlanOFDM
wlanFieldIndex wlanSampleRates wlanLTF wlanHTDataGen
wlanConfig wlanMCSInfo wlanToneIndices`

## انحراف‌ها (D1 تا D8)

- D1: اشیای پیکربندی فقط ویژگی‌های هسته را دارند؛
  ویژگی‌هایی چون `NumExtensionStreams` و
  `CustomSpatialMapping` ساخته نشده و خطا می‌دهند.
  پیش‌فرض‌های EHT نیز با اطمینان کمتر از بقیه‌اند.
- D2: برنامهٔ تن پهناهای بزرگ (VHT160 و HE40 به بالا)
  شمار تن مستند را دارد ولی اشغال پیوسته فرض شده و
  لبه‌های دقیق و جای پایلوت‌ها وارسی نشده است (پین:
  نخستین تن اشغالی VHT160 باید ‎-250 باشد). قرارداد
  شاخص `wlanOFDMInfo` (شمارهٔ زیرحامل نسبی) نیز در
  برابر MathWorks وارسی نشده است.
- D3: `wlanLSTF`/`wlanLLTF` فقط CBW20 ساخته شده و
  مقیاس مطلق موج یکانی است؛ نرمال‌سازی MathWorks و
  تکثیر زیرکانال‌های CBW40 به بالا و CSD ساخته نشده
  است (پین: L-STF در CBW40 باید ۳۲۰ نمونه باشد).
- D4: LLR نرم دقیق لگاریتم-مجموع-نما است؛ تقریب دقیق
  MathWorks و گزینهٔ `NormalizationFactor` وارسی/ساخته
  نشده است. `noiseVar` حذف‌شده پیش‌فرض ۱ می‌گیرد.
- D5: `wlanBCCDecode` فقط حالت truncated با
  traceback کامل است؛ `TerminationMethod` ساخته نشده و
  `tracebackDepth` پذیرفته ولی در نتیجه اثر ندارد.
  قرارداد ترتیب پانکچر از ماتریس استاندارد است و با
  مثال عددی MathWorks وارسی نشده است.
- D6: Windowing در `wlanOFDMModulate`/
  `wlanOFDMDemodulate` ساخته نشده و خطا می‌دهد؛ ورودی
  چندآنتنه (بعد سوم) نیز پذیرفته نیست و مقیاس مطلق موج
  یکانی وارسی‌نشده است.
- D7: برآوردگرهای گیرنده فقط CBW20 و بازسازی تحلیلی‌اند؛
  الگوریتم و آستانهٔ MathWorks بازسازی نشده است (پین:
  CFO درشت CBW40 باید کار کند).
- D8: `wlanFieldIndices` برای HE/EHT و میدان دادهٔ LDPC
  ساخته نشده و خطا می‌دهد؛ `wlanLSIG` فقط NonHT است و
  قرارداد مکمل CRC در HT-SIG و بیت smoothing در برابر
  MathWorks وارسی نشده است.
