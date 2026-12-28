# گام ۶۲۶ — ماندهٔ مستند Phased Array / Radar (لاین ۲)

## شاهد

هستهٔ آرایهٔ فازی پیش‌تر پوشش یافته بود (`steervec` و
`sensorcov` و برآوردگرهای DOA و `radareqpow` و
`radareqrng` و `radareqsnr` حاضر بودند) و دوباره ساخته
نشد؛ ماندهٔ محاسباتی Phased Array System Toolbox و Radar
Toolbox غایب بود: در آغاز لاین شمار builtinها ۴۹۸۰ بود و
هر ۲۴ نام زیر پیش از ساخت، با مفسر غایب راستی‌آزمایی شد؛
پس از ساخت ۵۰۰۴ است (+۲۴). قراردادها از صفحه‌های رسمی
MathWorks خوانده شد.

فاز: سه بذر (626626 و 2718 و 42) در برابر مرجع‌های
مستقلِ جداگانه‌نوشته‌شده در `test_fuzz626.py`: توزیع‌های
دقیق آشکارسازی (SciPy `ncx2` و `gamma` و `erfc` و
انتگرال‌گیری تطبیقی `quad` روی عامل RCS برای Swerling 1
و 3)، وارون‌سازی دقیق SNR با دوبخشی برای تقریب‌های
آلبرسهایم (رواداری 0.45 dB) و شنیدمن (رواداری 1.0 dB)،
و فرمول‌های تحلیلی هندسه و انتشار.

نتیجه: `cases=150 elements=1224 mismatches=0` (پیش از
ساخت هر ۲۴ نام غایب بود). گارد: ۳ تست سبز و ۸
expectedFailure (D1 تا D8). در مسیر ساخت دو نقص واقعی
گرفته و اصلاح شد: پخش‌نشدن ابعاد در `rocpfa` با Pfa
اسکالر، و تفسیر نادرست بردار سطری در `rocinterp`؛ و
کوادراتور گاوس-لاگر برای Swerling 1 و 3 در گره‌های بزرگ
NaN می‌داد و با سیمپسون روی `log(s)` جایگزین شد.

مثال‌های مستند پین‌شده: `albersheim(0.9,1e-6)=13.11`،
`npwgnthresh(0.01,1,'real')=7.3335`،
`effearthradius()=8.4774e6` و
`effearthradius(-40e-9)=8.5498e6`،
`noisepow(10e3,1,300)=5.2144e-17`،
`matchinggain(100e-6,5e6,1.3)=25.6897`،
`rangeangle([1000;2000;50])` با برد 2236.6 و زاویهٔ
[63.4349;1.2810] و با مرجع [100;100;10] برد 2102.8 و
زاویهٔ [64.6538;1.0900]، و `azel2uv([30;0])=[0.5;0]`.

## نام‌های افزوده (۲۴)

`albersheim shnidman rocsnr rocpfa rocinterp
npwgnthresh pulsint fspl aperture2gain gain2aperture
effearthradius horizonrange azel2uv uv2azel
azel2phitheta phitheta2azel phitheta2uv uv2phitheta
cart2sphvec sph2cartvec azelaxes rangeangle matchinggain
noisepow`

- `albersheim`: معادلهٔ آلبرسهایم، SNR لازم هر پالس (dB)
  برای Pd و Pfa و N پالس ناهمدوس؛ Pd و Pfa آرایه‌ای.
- `shnidman`: معادلهٔ شنیدمن برای Swerling 0 تا 4
  (تصحیح C2 بازسازی‌شده، D2).
- `rocsnr`: منحنی ROC بر حسب SNR؛ شش SignalType
  (NonfluctuatingCoherent و NonfluctuatingNoncoherent و
  Swerling1 تا 4) با توزیع دقیق، `MinPfa` و `NumPoints`
  و `NumPulses`؛ Pfa لگاریتمی از MinPfa تا 1.
- `rocpfa`: منحنی ROC بر حسب Pfa؛ SNR پیش‌فرض 101 نقطهٔ
  یکنواخت از 0 تا 20 dB، با `MinSNR` و `MaxSNR` و
  `NumPoints` و `NumPulses` و `SignalType`.
- `rocinterp`: درون‌یابی خطی هر ستون منحنی ROC با چهار
  نوع `snr-pd` و `pd-snr` و `pfa-pd` و `pd-pfa`؛ بیرون
  بازه NaN است.
- `npwgnthresh`: آستانهٔ SNR نیومن-پیرسون برای
  `real` و `coherent` و `noncoherent`، خروجی `db`
  (پیش‌فرض) یا `linear`.
- `pulsint`: انتگرال‌گیری پالس؛ `noncoherent`
  (پیش‌فرض) ریشهٔ مجموع مربع قدرمطلق ستون‌ها،
  `coherent` مجموع ستون‌ها؛ ورودی مختلط پذیرفته است.
- `fspl`: تلفات فضای آزاد `20log10(4πR/λ)` با کف صفر
  برای R≤λ/4π؛ خروجی M×N از بردارهای R و lambda.
- `aperture2gain`/`gain2aperture`: تبدیل روزنهٔ مؤثر و
  بهرهٔ dBi با `G=4πA/λ²`.
- `effearthradius`: شعاع مؤثر زمین از گرادیان شکست
  (پیش‌فرض ‎-39e-9‎، حدود 4/3 شعاع زمین) و عامل k؛
  صورت R و ha و ht در D1 است.
- `horizonrange`: برد افق از ارتفاع آنتن و هدف اختیاری
  با شعاع مؤثر پیش‌فرض؛ گزینه‌های نام-مقدار در D5 است.
- `azel2uv`/`uv2azel`: تبدیل آزیموت/ارتفاع و u/v
  (کسینوس‌های جهتی y و z) در نیم‌کرهٔ x≥0.
- `azel2phitheta`/`phitheta2azel`/`phitheta2uv`/
  `uv2phitheta`: تبدیل‌های phi/theta (phi از محور y در
  صفحهٔ yz، theta از محور x) با az/el و u/v.
- `cart2sphvec`/`sph2cartvec`: تبدیل بردار میان پایهٔ
  دکارتی و پایهٔ کروی (e_az و e_el و e_R) در az و el
  اسکالر؛ چندپایه در D6 است.
- `azelaxes`: ماتریس 3×3 پایهٔ کروی با ستون‌های
  [e_R و e_az و e_el] (ترتیب ستون وارسی‌نشده، D7).
- `rangeangle`: برد و زاویهٔ [آزیموت؛ارتفاع] از نقاط
  منبع به مرجع؛ محورهای محلی و مدل دورایی در D3 و D4.
- `matchinggain`: بهرهٔ فیلتر منطبق
  `10log10(pw·bw)-lr` با خروجی سطر pw و ستون bw.
- `noisepow`: توان نویز گیرنده `k·T·NBW·10^(NF/10)`
  با k=1.3806504e-23 و پیش‌فرض‌های NF=0 و T=290.

## نام‌های ردشدهٔ بی‌سند (۱۲)

`albersheim2 shnidmanSNR rocCurve npwgnThreshold
pulseIntegrate fsplDb apertureGain gainAperture
horizonDist azelToUv rangeAngle2 matchingGainDb`

## انحراف‌ها (D1 تا D8)

- D1: صورت `effearthradius(R,ha,ht,...)` (روش شعاع
  انحنای میانگین CRPL با `SurfaceRefractivity` و
  `BreakPointAltitude` و `BreakPointRefractivity`)
  ساخته نشده است؛ ارتفاع‌ها بر نتیجه اثر ندارند و مدل
  گرادیان پیش‌فرض به کار می‌رود.
- D2: تصحیح C2 معادلهٔ شنیدمن برای Pd>0.872
  بازسازی‌شده و تقریبی است؛ مثال مستند
  `shnidman(0.9,1e-6,10,2)=6.1583` در این ساخت 6.1503
  می‌شود (اختلاف 0.008 dB).
- D3: `rangeangle(pos,refpos,refaxes)` با محورهای
  محلی ساخته نشده است.
- D4: مدل انتشار دورایی `rangeangle(...,'TwoRay')`
  ساخته نشده است.
- D5: گزینه‌های نام-مقدار `horizonrange` (از جمله
  `EffectiveEarthRadius`) ساخته نشده است؛ تنها
  `horizonrange(ha,ht)` پذیرفته است.
- D6: `cart2sphvec` و `sph2cartvec` با az و el برداری
  و صفحه‌های سه‌بعدی چندپایه ساخته نشده است؛ تنها یک
  پایهٔ اسکالر پذیرفته است.
- D7: ترتیب ستون‌های `azelaxes` وارسی نشده است؛ این
  ساخت [e_R و e_az و e_el] می‌دهد (همانی در az=el=0)
  و قرارداد [e_az و e_el و e_R] پین شده است.
- D8: `npwgnthresh` با pfa برداری ساخته نشده است و
  خروجی dB برای pfa≥0.5 در dettypeهای real و coherent
  خطا می‌دهد (باید `linear` خواست).
