# گام ۶۴۶ — هستهٔ محاسباتی Satellite Communications Toolbox (لاین ۲)

## شاهد

هستهٔ Satellite Communications پیش‌تر پوشش نیافته بود:
در آغاز لاین شمار builtinها ۵۱۰۶ بود و هر ۲۴ نام زیر پیش
از ساخت، با مفسر غایب راستی‌آزمایی شد؛ پس از ساخت ۵۱۳۰
است (+۲۴). قراردادها از صفحه‌های رسمی MathWorks خوانده
شد. اشیا ساختارند و زمان‌ها ثانیه از آغاز سناریو‌اند.

فاز: سه بذر (646646 و 2718 و 42) در برابر مرجع‌های
مستقلِ جداگانه‌نوشته‌شده در `test_fuzz646.py`: حل کپلر با
دونیم‌سازی و ماتریس‌های چرخش محوری جدا، زاویه‌های دید
ENU از مختصات ژئودتیک WGS84، فرمول‌های مستند بودجهٔ
لینک `satelliteCNR`، زنجیرهٔ FSPL و Eb/No، هندسهٔ
دسترسی، و هندسهٔ حلقه‌های APSK.

نتیجه: `cases=228 elements=2685 mismatches=0`. گارد:
۳ تست سبز و ۸ expectedFailure (D1 تا D8) و هر ۲۴ مثال
راهنما اجرا شد. در مسیر ساخت یک نقص گرفته و اصلاح شد:
سرعت perifocal با `sqrt(mu*p)/r` نوشته شده بود و فاز
۴۲ ناهمخوانی داد؛ صورت درست `sqrt(mu/p)` است و پس از
اصلاح ناهمخوانی صفر شد.

مثال‌های مستند پین‌شده عیناً: مثال کامل `satelliteCNR`
(cn ‏18.4440 و EIRP ‏46 و FSPL ‏205.3634 و
ReceivedIsotropicPower ‏-165.3737 و C/No ‏86.2255 و
Eb/No و Es/No ‏16.2255)، پیش‌فرض‌های `satelliteCNRConfig`
(توان 10 و بهره 10 و فاصله 3786 km و بسامد 14 GHz و
BitRate و SymbolRate ‏10 و Bandwidth ‏6)، پیش‌فرض‌های
`p618Config` (بسامد 14.25e9 و ارتفاع 31.0769 و عرض
51.5 و طول -0.14 و هر پنج exceedance ‏1 و قطر آنتن 1 و
بازده 0.5)، پیش‌فرض `groundStation` (‏42.3001 و
‏-71.3504 و ارتفاع 0 و MinElevationAngle ‏0)،
SampleTime پیش‌فرض 60 ثانیه، RequiredEbNo پیش‌فرض 10،
پیش‌فرض‌های DVB-S2/S2X (RolloffFactor ‏0.35 و
FilterSpanInSymbols ‏10 و SamplesPerSymbol ‏4 و
HasPilots ‏0)، و Eb/No برابر ‎-Inf زیر افق.

## نام‌های افزوده (۲۴)

`satelliteScenario satellite groundStation states aer
access accessStatus accessIntervals accessPercentage
conicalSensor gimbal transmitter receiver link ebno
p618Config p618PropagationLosses
p618SiteDiversityOutage satelliteCNRConfig satelliteCNR
dvbs2WaveformGenerator dvbs2xWaveformGenerator
dvbsapskmod dvbsapskdemod`

انتشار مداری دوجسمی کپلری است (mu ‏3.986004418e14)؛
زاویه‌های دید با چرخش زمین 7.2921150e-5 rad/s و
ژئودتیک WGS84؛ دسترسی ماهواره-ایستگاه با
MinElevationAngle و ماهواره-ماهواره با سد زمین؛
Eb/No با FSPL و EIRP و G/T و ثابت بولتزمن؛ APSK
‏16/32 با نسبت شعاع حلقه‌های ETSI و توان میانگین یک.

## نام‌های ردشده (۱۲)

`satcomLinkBudget satelliteLinkBudget linkBudget eirp
gtRatio dopplerShift slantRange lookAngles orbitalPeriod
keplerPropagate satellitePER rainAttenuation` — نام
مستند نیستند و ساخته نشدند؛ در گارد پین شده‌اند.
(`fspl` از پیش در مفسر بود و در فهرست نیامد.)

## انحراف‌ها D1 تا D8

- D1: مقادیر دقیق مثال مستند `p618PropagationLosses`
  (Ag ‏0.2269 و Ac ‏0.4552 و Ar ‏6.7981 و As ‏0.2633 و
  At ‏15.6091 و xpd ‏32.8876 و tsky ‏267.4689) به
  نقشه‌های رقمی ITU نیاز دارد و در دسترس نیست؛ مدل
  کنونی تقریبی و صریح است، نه P.618 کامل. همین حکم بر
  `p618SiteDiversityOutage` (استقلال دو مکان) جاری است.
- D2: ساخت ماهواره از فایل TLE/OMM/SEM پشتیبانی نمی‌شود؛
  فقط عناصر کپلری.
- D3: زمان‌ها ثانیه‌اند، نه datetime؛ SampleTime
  پیش‌فرضِ (Stop-Start)/99 هنگام حذف آرگومان سوم
  اعمال نمی‌شود (پیش‌فرض ثابت 60).
- D4: انتشارگر SGP4/SDP4 و فیلد OrbitPropagator نیست؛
  فقط دوجسمی کپلری، بی‌درگ و بی‌J2.
- D5: `dvbs2WaveformGenerator` و `dvbs2xWaveformGenerator`
  فقط پیکربندی‌اند؛ تولید موج (LDPC و PL frame) نیست.
  پیش‌فرض MODCOD و DFL و G/T در satelliteCNRConfig و
  پیش‌فرض‌های transmitter/conicalSensor از سند
  راستی‌آزمایی نشد و پین نشده‌اند.
- D6: APSK فقط 16 و 32 است؛ 8/64/128/256 و نگاشت دقیق
  بیت ETSI نیست (رفت‌وبرگشت و هندسهٔ حلقه درست است).
- D7: دسترسی حسگر مخروطی با قید میدان دید اعمال
  نمی‌شود؛ access فقط ماهواره/ایستگاه را می‌شناسد.
- D8: ماسک زمین (MaskElevationAngle) و آنتن گاوسی با
  افت نشانه‌روی در ebno نیست؛ بهرهٔ فرستنده اسکالر است.
