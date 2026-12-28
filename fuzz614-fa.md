# گام ۶۱۴ — ماندهٔ مستند Communications Toolbox (لاین ۲)

## شاهد

هستهٔ Communications در گام ۴۱۸ و سازگاری مدولاسیون در گام
۴۲۱ ساخته شده بود؛ این گام ماندهٔ مستند اما غایب همان
جعبه‌ابزار است. در آغاز لاین شمار builtinها ۴۸۷۹ بود و هر
۲۴ نام زیر پیش از ساخت، با مفسر غایب راستی‌آزمایی شد.
قراردادها از صفحه‌های رسمی MathWorks (R2026b) خوانده شد.
سه نام میراثی‌اند و در MATLAB کنونی حذف شده‌اند:
`oqpskmod` و `oqpskdemod` (جایگزین:
`comm.OQPSKModulator` و `comm.OQPSKDemodulator`) و
`randint` (حذف در R2016b، جایگزین `randi` با ترتیب
آرگومان دیگر)؛ برای کد میراثی نگه داشته شدند و انحرافشان
D2 است.

فاز: سه بذر (614614 و 2718 و 42) در برابر مرجع‌های
مستقلِ جداگانه‌نوشته‌شده در `test_fuzz614.py`: ساخت
I/Q-delay برای OQPSK، انتگرال‌گیری عددی امید مستند
`bersync`، منحنی‌های مصنوعی شناخته‌شده برای `berfit`،
مقادیر تحلیلی Q و احتمال بازه برای `semianalytic`،
مقادیر کنترلی کاتالوگ CRC برای «123456789» (XMODEM و
CCITT-FALSE و X25 و Kermit و CRC-32 و CRC-32/BZIP2) و
تقسیم چندجمله‌ای، بررسی brute-force بدویت و رتبه و ریشه
در GF(p)، و راستی‌آزمایی H·c=0 برای LDPC.

نتیجه: `cases=261 elements=6726 mismatches=0`. نخستین
اجرای کامل فاز ۲۰ ناهمخوانی داشت (شکل بردار خطای
`crcDetect` در آزمون و پذیرش چندجمله‌ای CRC بی‌جملهٔ
ثابت) و پس از اصلاح به ۱ و سپس ۰ رسید. در مسیر ساخت نیز
سه نقص واقعی گرفته و اصلاح شد: حلقهٔ gcd در آزمون
تحویل‌ناپذیری Rabin چندجمله‌ای نادرست برمی‌گرداند (هر
چندجمله‌ای بدوی رد می‌شد)، کوادراتور Gauss–Hermite در
`bersync` روی خمیدگی |eps| و در `semianalytic` روی
انتگرال پله‌ای همگرا نمی‌شد (هر دو با انتگرال‌گیری
تطبیقی و احتمال دقیق بازه/گوه جایگزین شدند)، و علامت
نرمال درونی گوهٔ PSK وارونه بود.

مثال‌های مستند پین‌شده: جدول `bersync` با
EbNo=[4 8 12] و timerr=0.2 (5.2073e-02 و 2.0536e-02 و
1.1160e-02)، انتخاب `polyRatio` در مثال بهترین‌برازش
`berfit`، چک‌سام [0 1 0] مثال غیرمستقیم `crcConfig` با
P=x^3+x^2+1، چندجمله‌ای‌های بدوی پیش‌فرض GF(2^4)=19 و
GF(2^5)=37، مثال GF(3) تابع `gflineq` (x=[2;1;0])، و
مثال `genpoly2b` با gf([1 1 6],3) که b=1 و ecode=1
می‌دهد.

## نام‌های افزوده (۲۴)

`oqpskmod oqpskdemod bersync berfit semianalytic bsc
crcConfig crcGenerate crcDetect gf gfprimck gfprimfd
gfrank gfroots gflineq gfrepcov isprimitive genpoly2b
randint randerr randsrc frequencyOffset
ldpcEncoderConfig ldpcEncode`

- `oqpskmod`/`oqpskdemod`: مدولاسیون OQPSK با دو نمونه
  در نماد؛ نمونهٔ زوج I_k با Q_{k-1} (نخستین Q صفر) و
  نمونهٔ فرد I_k با Q_k؛ فاز آغازین پیش‌فرض pi/4،
  ترتیب نماد gray/bin/دلخواه، ورودی و خروجی بیت یا عدد
  صحیح.
- `bersync`: BER همگام‌سازی BPSK؛ timing با
  E[0.5·Q(s)+0.5·Q(s(1-2|eps|))] و carrier با
  E[Q(s·cos(phi))]، هر دو با انتگرال‌گیری تطبیقی؛
  timerr در [0,0.5].
- `berfit`: برازش exp و exp+const و polyRatio و
  doubleExp+const با کمینهٔ مجموع مربع خطای لگاریتمی و
  قید اعتبار (حقیقی، نزولی، در [0,1])؛ خروجی دوم
  fitprops با fitType و coeffs و sumSqErr و exitState و
  funcCount و iterations. پیش‌فرض سه نوع نخست را
  می‌آزماید، چنان‌که مثال مستند polyRatio برمی‌گزیند.
- `semianalytic`: BER نیمه‌تحلیلی برای pam و psk و qam
  مربعی؛ فیلتر گیرنده با lfilter، نویز گاوسی تحلیلی
  روی هر نماد دریافتی (احتمال دقیق بازه برای pam/qam و
  گوه برای psk)، SER تقسیم بر log2(M) با فرض گری.
- `bsc`: کانال متقارن دودویی با [ndata,err] و بذر
  اختیاری؛ بی‌بذر از RNG خانه.
- `crcConfig`/`crcGenerate`/`crcDetect`: پیکربندی CRC
  از R2024a با Polynomial (رشتهٔ z/x، هگز، بردار ضریب
  یا توان)، InitialConditions، DirectMethod،
  ReflectInputBytes، ReflectChecksums، FinalXOR و
  ChecksumsPerFrame؛ روش مستقیم و غیرمستقیم هر دو، و
  شش مقدار کنترلی کاتالوگ CRC عیناً بازتولید شد.
- `gf`: آرایهٔ GF(2^m) برای m در 1..16 با جدول
  چندجمله‌ای بدوی پیش‌فرض مستند و prim_poly دلخواه
  (عدد، بردار صعودی یا رشتهٔ D).
- `gfprimck`/`isprimitive`/`gfprimfd`: بدویت با آزمون
  تحویل‌ناپذیری Rabin و مرتبهٔ x؛ gfprimfd با
  opt برابر min/max/all یا شمار جمله، برای GF(p^m).
- `gfrank`/`gflineq`/`gfroots`: رتبه، حل Ax=b با
  [x,tf] (بی‌جواب: x تهی و tf=0) و ریشه‌ها در GF(p).
- `gfrepcov`: تبدیل قالب توانی به ضرایب دودویی صعودی
  و وارون آن با پرچم 'exp'.
- `genpoly2b`: توان آغازین b ریشه‌های پیاپی
  alpha^b.. چندجمله‌ای مولد RS و ecode (۰ پیاپی، ۱
  ناپیاپی)؛ مثال مستند عیناً.
- `randint`/`randerr`/`randsrc`: منابع تصادفی میراثی با
  بذر اختیاری؛ randerr با شمار خطای ثابت یا بردار
  [شمار; احتمال]، randsrc با الفبای هم‌احتمال یا
  [مقادیر; احتمال].
- `frequencyOffset`: جابه‌جایی فرکانسی
  x·exp(2j·pi·t·offset) ستون‌به‌ستون، offset اسکالر
  یا بردار هر ستون.
- `ldpcEncoderConfig`/`ldpcEncode`: پیکربندی از ماتریس
  بررسی توازن H با BlockLength و NumInformationBits و
  NumParityCheckBits و CodeRate؛ کدگذاری نظام‌مند
  [پیام; توازن] با حل H2·p=H1·m روی GF(2).

## نام‌های ردشده (۱۲)

`freqoffset blockintrlv blockdeintrlv genintrlv
gendeintrlv par2gen gftuplechk crcGenerator crcDetector
ldpcEncoder ldpcDecoder semianalyticBER`

هیچ‌یک تابع مستند MATLAB نیست: نام درست جابه‌جایی
فرکانسی `frequencyOffset` است، نه `freqoffset`؛
درهم‌تنیدگی‌های block/gen در فهرست مستند نیستند
(intrlv و matintrlv و randintrlv و مانند آن هست)؛
`crcGenerator` و `crcDetector` و `ldpcEncoder` و
`ldpcDecoder` نام اشیای Simulink‌اند، نه تابع؛
`par2gen` و `gftuplechk` و `semianalyticBER` ساخته‌اند.
غیاب هر ۱۲ در آزمون نگهبان پین است.

## کاتالوگ نقص‌های باقی‌مانده

- D1: اشیای `gf` و `crcConfig` و `ldpcEncoderConfig`
  ساختارند، نه کلاس MATLAB؛ `class(gf(...))` برابر
  'gf' نیست و حساب GF (مانند gf+gf) رفتار آرایهٔ
  گالوا ندارد. پین expectedFailure.
- D2: سه نام میراثی `oqpskmod` و `oqpskdemod` و
  `randint` اینجا هست و در MATLAB کنونی حذف شده است؛
  مقدار دقیق Q آغازین و فاز پیش‌فرض OQPSK میراثی با
  MATLAB زنده سنجیده نشد. پین expectedFailure.
- D3: `ldpcEncoderConfig()` بی‌آرگومان (ماتریس پیش‌فرض
  WLAN با ابعاد 108×648) ساخته نشد و خطای صریح
  می‌دهد؛ ماندهٔ رمزگشا (`ldpcDecoderConfig` و
  `ldpcDecode` و `ldpcQuasiCyclicMatrix` و `ldpcPCM`)
  غایب است. پین expectedFailure.
- D4: `semianalytic` فقط pam و psk و qam مربعی را
  دارد؛ fsk و msk نیست و مقیاس دقیق فیلتر/نویز MATLAB
  سنجیده نشد. پین expectedFailure.
- D5: `berfit` با BER تجربی صفر خطا می‌دهد (هدف
  لگاریتمی) و رفتار رسم و 'all' و گزینه‌های optimset
  بازتولید نشد. پین expectedFailure.
- D6: قالب ماتریس میدان با نمای توانی در `gflineq` و
  `gfrank` و `gfroots` نیست (فقط p اول) و معنای ecode
  در `genpoly2b` از مثال‌ها استنتاج شد، نه از متن
  صریح. پین expectedFailure.
- D7: مسیر بهینه‌ساز `berfit` (funcCount و iterations
  مثال مستند: 10001 و 6193) بازتولید نمی‌شود؛ برازش
  ما SSE کمتر یا نزدیک می‌دهد اما شمارش فراخوانی
  دیگر است. پین expectedFailure.
- D8 (بی‌پین): جریان بذر توابع تصادفی مقادیر `rand`
  MATLAB را بازتولید نمی‌کند و آرگومان RandStream
  نیست؛ بازهٔ اسکالر `randint` تفسیر [0,irange-1] است؛
  پرچم 'exp' در `gfrepcov` افزونهٔ ماست؛ نوع دادهٔ
  logical/single و سه‌بعدی CRC و OutputFormat در LDPC
  فقط double برمی‌گرداند؛ جای توان در فرمول exp تابع
  berfit از جدول رندرشده خوانده شد؛ چندجمله‌ای موقعیتی
  در crcConfig و InputType/OutputType در OQPSK فراتر
  از نحو میراثی افزونه است؛ صورت بی‌پرانتز صفرآرگومانی
  (مانند `d=crcConfig`) محدودیت مفسر خانه است.

آزمون نگهبان: `test_fuzz614.py` — ۱۰ آزمون، ۳ آزمون
محتوایی سبز و ۷ پین expectedFailure برای D1 تا D7؛
`python3 -m unittest test_fuzz614.py` با
`OK (expected failures=7)` و خط فاز
`cases=261 elements=6726 mismatches=0`.
