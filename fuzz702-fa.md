# گام ۷۰۲ — هستهٔ Radar Toolbox (لاین ۲)

## شاهد

در PHASES-fa.md عبارت Radar Toolbox صفر بار آمده است؛
بخش‌هایی از رادار پیش‌تر در گام‌های ۴۷۰/۴۷۳/۶۲۶ ساخته
شده بود (radareqpow و radareqrng و radareqsnr و
albersheim و shnidman و rocsnr و مانند آن در BUILTINS
بودند) و این لاین ماندهٔ مستند را بست. در آغاز لاین شمار
builtinها ۵۵۱۷ بود و غیبت هر ۲۴ نام زیر پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد و افزودهٔ این فایل
دقیقاً ۲۴ است و پس از ساخت شمار کل ۵۵۴۱ شد (لاین‌های
موازی جمع کل را جابه‌جا می‌کنند). قراردادها از فهرست رسمی
MathWorks Radar Toolbox
(https://www.mathworks.com/add-ons/RA/) و صفحات رسمی هر
تابع خوانده شد: معادلهٔ SAR با
radareqsarsnr(r,lambda,pt,tau,rnggain,azgain) و
radareqsarpow و radareqsarrng و مثال‌های مستند 34.5704 و
17.4555 و 205.6978 km؛ معادلهٔ جست‌وجو با مخرج 4π و
radareqsearchsnr(range,pap,omega,tsearch) و
radareqsearchrng و radareqsearchpap و مثال‌های 13.8182 و
80.7673 km و 2.3689e4؛ solidangle با مثال
0.3925/0.1792/0.8236؛ sarazgain با مثال 31.8103؛ هندسهٔ
SAR از مثال رسمی Airborne SAR System Design
(sarlen و sarazres و sarbeamwidth و sarinttime و
sarintang و sarchirprate و sarpointdopbw و sarscenedopbw
و sarbeamcompratio و sarprf و sarmaxswath و
sarmaxcovrate)؛ aperture2swath با مثال
119.6776/44.8791؛ beamloss با 1.2338 یک‌بعدی و 2.4677
دوبعدی؛ eclipsingfactor(R,duty,PRF)؛ grazingang با مثال
17.4544 و Flat برابر 30. هسته تحلیلی است: معادلهٔ برد
رادار با k=1.380649e-23 و بهره‌های پردازش SAR و هندسهٔ
روزنهٔ مصنوعی؛ موتور موج و سخت‌افزار و سناریو نیست (مرز
صریح D7). وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۰۲ و ۱۷۰۲ و ۲۷۰۲) در برابر مرجع
مستقل تحلیلی پایتون خالص اجرا شد: برد و طول موج و توان و
پهنای پالس و بهره‌ها و RCS و دما و تلف و pap و omega و
سرعت و تفکیک و روزنه و PRF و صحنه و زاویهٔ چرا و ارتفاع
و duty تصادفی، و SNR معادلهٔ SAR و جست‌وجو و تفکیک و
چیرپ و پهنای باند داپلر و پرتو و PRF و نوار و پوشش و
زاویهٔ چرا و گرفتگی و بهرهٔ آزیموتی و ابعاد نوار همگی در
برابر مرجع. نتیجه:
cases=360 elements=5760 mismatches=0. هر ۲۴ مثال راهنما
و مثال‌های مستند بالا و هندسهٔ مثال طراحی SAR و هشت
خطای اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد: ۵
سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۲۴)

radareqsarsnr، radareqsarpow، radareqsarrng،
radareqsearchsnr، radareqsearchrng، radareqsearchpap،
solidangle، sarazgain، sarazres، sarlen، sarchirprate،
sarpointdopbw، sarscenedopbw، sarbeamcompratio،
sarbeamwidth، sarinttime، sarintang، sarprf،
sarmaxswath، sarmaxcovrate، aperture2swath، beamloss،
eclipsingfactor، grazingang.

## نام‌های ردشده (۲۰، بی‌سند/نامطمئن و پین‌شده در تست)

radareqsar و radargain و radareqsearch و radareqgmti و
stretchproc و roc و pd2snr و snr2pd و range2pow و
pow2range و pulselength و sarimage و radareqjamming
(نام حدسی؛ در فهرست رسمی Radar Toolbox نبودند و ساخته
نشدند) و صورت‌های غلط از نظر بزرگی/کوچکی حروف:
radareqSarSnr، radarEqSarSnr، sarAzGain، solidAngle،
beamLoss، grazingAng، eclipsingFactor؛ غیبتشان در تست
نگهبان پین شده است. radareqpow و radareqrng و
radareqsnr و pulstran و beat2range و range2beat و
dop2speed و speed2dop و aperture2gain و gain2aperture و
albersheim و shnidman و rocsnr از پیش در BUILTINS بودند
و در فهرست ردشده نیستند.

## انحراف‌ها D1 تا D8

- D1: پخش و شکل خروجی ساده شده است: aperture2swath فقط
  r برداری با lambda اسکالر می‌گیرد و خروجی ماتریسی
  r×lambda ندارد؛ معادله‌ها خروجی ستونی J×1 می‌دهند و
  پخش دوبعدی کامل MATLAB نیست.
- D2: زیرمجموعهٔ واسط‌هاست: sarlen فقط
  (r,lambda,daz) و (r,'CoherentIntegrationAngle',ang)
  است و صورت sarlen(v,t) مثال فضایی ساخته نشد؛ گزینه‌های
  نام-مقدار فقط زیرمجموعهٔ مستند پیاده‌شده‌اند و beamloss
  بی‌پرانتز (Lb=beamloss) در موتور متغیر تعریف‌نشده است و
  beamloss() لازم است.
- D3: عامل زاویهٔ مخروط تقریبی و وریفای‌نشده با متلب
  زنده است: sarchirprate و sarscenedopbw با sin^2(cone)
  و sarazgain و sarprf با sin(cone)؛ توان دقیق سند در
  صفحات خوانده‌شده نیامده بود.
- D4: beamloss فقط ثابت مستند گاوسی است (1.2338 و
  2.4677) و الگوی آنتن و نرخ اسکن نمی‌گیرد؛
  eclipsingfactor کسر خطی انرژی است و توان دقیق آن
  (خطی یا مربعی) با متلب زنده وریفای نشده است.
- D5: grazingang شعاع مؤثر زمین را 4/3×6371 km ثابت
  می‌گیرد و TargetHeight فقط نام-مقدار است و صورت موضعی
  پنجم ساخته نشد؛ مدل فقط Flat/Curved است.
- D6: aperture2swath زمین تخت است و انحنای زمین و
  مدل‌های دیگر ندارد؛ d فقط اسکالر یا [el az] است.
- D7 (مرز واقعی موتور): سناریو و سکو و فرستنده-گیرنده و
  پردازش موج نیست (radarScenario و platform و
  radarTransceiver و stretch/dechirp ساخته نشدند)؛ فقط
  معادله و هندسهٔ تحلیلی است و هیچ سخت‌افزاری در کار
  نیست.
- D8: جمله‌های مسیر AtmosphericLoss و PropagationFactor
  و CustomFactor فقط اسکالر یا بردار طول J‌اند (یک‌طرفه و
  دوبرابر) و صورت J×2 ارسال/دریافت ساخته نشد؛
  CustomFactor عامل علامت‌دار افزایشی است (مثال مستند
  SAR مقدار -Lb-customLoss می‌دهد).
