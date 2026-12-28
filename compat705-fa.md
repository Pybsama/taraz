# گام ۷۰۵ — سازگاری Radar Toolbox (لاین ۱)

## شاهد

نقص‌های D1 تا D8 گام ۷۰۲ (fuzz702-fa.md) در
ext_compat705.py رسیدگی شد: ۹ override و ۳ نام
تازهٔ مستند؛ mr.py دست نخورد و ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz702 است. غیبت هر ۳ نام
تازه پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی
شد (جمع کل آن لحظه ۵۵۶۹ و افزودهٔ این لاین دقیقاً
۳ است و پس از ساخت ۵۵۷۲ شد؛ لاین‌های موازی جمع کل
را جابه‌جا می‌کنند). نام‌های platform و
radarTransceiver و eclipsingloss و arrayscanloss و
beamdwellfactor و matchingloss و landroughness و
radarpropfactor و صورت‌های غلط aperture2Swath و
sarLen و depressionAng و radarscenario در این گام
ساخته نشدند و در تست پین‌اند. قراردادها از صفحات
رسمی MathWorks خوانده شد: aperture2swath با r و
lambda برداری و خروجی ماتریسی سطر=r و ستون=lambda و
زمین تخت و مثال 119.6776/44.8791
(https://au.mathworks.com/help/radar/ref/aperture2swath.html)؛
sarlen با sarlen(v,t) ماتریسی سطر=v و ستون=t و
sarlen(r) spotlight و sarlen(r,lambda,daz) stripmap
سطر=r و ستون=daz و مثال AzimuthBroadening برابر
216.6667 (https://se.mathworks.com/help/radar/ref/sarlen.html)؛
sarinttime با sarinttime(v,synlen) و
sarinttime(r,lambda,v,azres) و مثال 1.4990
(https://uk.mathworks.com/help/radar/ref/sarinttime.html)؛
sarpointdopbw با نام-مقدار AzimuthBroadening و
ConeAngle و سطر=v و ستون=azres
(https://UK.mathworks.com/help/radar/ref/sarpointdopbw.html)؛
sarbeamwidth با خروجی دوم synfnbw و مثال
0.0172/0.0191 و سطر=lambda و ستون=synlen
(https://www.mathworks.com/help/radar/ref/sarbeamwidth.html)؛
ap2beamwidth با 180*lambda/(pi*d) و سطر=d و
ستون=lambda
(https://se.mathworks.com/help/phased/ref/ap2beamwidth.html)؛
grazingang و depressionang با (H,R,MODEL,Re) و
TargetHeight فقط نام-مقدار و شعاع مؤثر پیش‌فرض
effearthradius برابر 8.4774e6
(http://in.mathworks.com/help/radar/ref/grazingang.html و
https://UK.mathworks.com/help/radar/ref/depressionang.html)؛
radareqsarsnr با AtmosphericLoss و
PropagationFactor اسکالر یا ستونی J×1 یک‌طرفه یا
1×2 یا J×2 ارسال/دریافت و CustomFactor اسکالر یا
بردار
(https://www.mathworks.com/help/releases/R2022b/radar/ref/radareqsarsnr.html)؛
radarScenario با IsEarthCentered و UpdateRate و
StopTime و SimulationStatus برابر NotStarted
(https://uk.mathworks.com/help/radar/ref/radarscenario.html).
حدس‌های برچسب‌خورده: عامل مخروط 1/sin(cone) در
sarlen و sarinttime و sarbeamwidth و sin(cone) در
sarpointdopbw، پیش‌فرض‌های radarScenario
(UpdateRate=1 و StopTime=Inf و InitialAdvance='Zero')
و Platforms تهی عددی به‌جای سلول شیء. وابستگی
تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۰۵ و ۱۷۰۵ و ۲۷۰۵) در برابر
مرجع مستقل تحلیلی پایتون خالص اجرا شد: ماتریس
aperture2swath و sarlen(v,t) و stripmap با
AzimuthBroadening و sarinttime هر دو صورت و
sarpointdopbw و ap2beamwidth و grazingang و
depressionang خمیده با TargetHeight و خروجی دوم
sarbeamwidth و جملهٔ مسیر J×2 همگی در برابر مرجع.
نتیجه: cases=360 elements=7200 mismatches=0. سبد
فازینگ ۷۰۲ نیز دوباره اجرا شد: cases=360
elements=5760 mismatches=0. تست نگهبان
test_compat705.py سیزده تست دارد: ۵ سبز و ۸
expectedFailure (یک سنجاق برای هر نقص). در
test_fuzz702.py سنجاق‌های D1 و D2 و D7 و D8 برداشته
شد چون آن قراردادها اکنون می‌گذرند و خط اعتبارسنجی
sarlen(10e3,0.03) نیز برداشته شد چون sarlen(v,t)
مستند است و آن فراخوانی اکنون معتبر است؛ سنجاق‌های
D3 و D4 و D5 و D6 ماند و آن فایل ۹ تست با ۴
expectedFailure سبز است. هر دو فایل روی هم ۲۲ تست
با ۱۲ expectedFailure سبزند.

## نام‌های تازه (۳) و overrideها (۹)

تازه: radarScenario، ap2beamwidth، depressionang.
override: aperture2swath، sarlen، sarinttime،
sarpointdopbw، sarbeamwidth، grazingang،
radareqsarsnr، radareqsarpow، radareqsarrng.

## سرنوشت D1 تا D8

- D1 بسته: aperture2swath ماتریس r×lambda می‌دهد
  (سطر=r و ستون=lambda، هر دو خروجی) و سنجاق D1
  گام ۷۰۲ برداشته شد. ماندهٔ سنجاق: معادله‌ها
  خروجی ستونی J×1 مستند می‌دهند و پخش ماتریسی
  r×pt نیست.
- D2 نیمه‌بسته: sarlen(v,t) ماتریسی و spotlight با
  CoherentIntegrationAngle و ConeAngle و stripmap
  با AzimuthBroadening و ConeAngle و sarinttime
  چهارآرگومانی و نام-مقدارهای مستند sarpointdopbw
  و sarbeamwidth و خروجی دوم synfnbw افزوده شد و
  سنجاق D2 گام ۷۰۲ برداشته شد. ماندهٔ سنجاق:
  sarlen(r) بی‌زاویه پیش‌فرض مستند خوانده نشد و
  خطاست و beamloss بی‌پرانتز در موتور متغیر
  تعریف‌نشده است.
- D3 نیمه‌بسته: sin^2(cone) در sarchirprate و
  sarscenedopbw از مشتق فاز داپلر می‌آید (سرعت
  عرضی v*sin(cone) و نرخ چیرپ متناسب مربع آن) و
  عامل‌های مخروط صورت‌های تازه برچسب حدس دارند.
  ماندهٔ سنجاق: سنجاق sin^1 گام ۷۰۲ ماند و وریفای
  با متلب زنده نیست.
- D4 نیمه‌بسته: eclipsingfactor کسر انرژی خطی است
  و مثال رسمی MathWorks آن را با db2pow توان
  می‌خواند (10*log10) و beamloss ثابت مستند گاوسی
  ماند. ماندهٔ سنجاق: سنجاق 20*log10 گام ۷۰۲ ماند
  و eclipsingloss و arrayscanloss و beamdwellfactor
  و matchingloss ساخته نشدند و پین‌اند.
- D5 نیمه‌بسته: depressionang افزوده شد و
  grazingang شعاع مؤثر effearthradius
  (8477361.546) و اعتبارسنجی ابعاد برابر
  H/R/TargetHeight و R>=|H-TargetHeight| گرفت.
  ماندهٔ سنجاق: صورت موضعی پنجم در سند نیست و رد
  می‌شود و سنجاقش ماند؛ مدل فقط Flat/Curved است.
- D6 نیمه‌بسته: aperture2swath زمین تخت مستند است
  و ap2beamwidth با قرارداد ماتریسی افزوده شد.
  ماندهٔ سنجاق: انحنای زمین در سند aperture2swath
  نیست و سنجاق خمیده ماند و d فقط اسکالر یا
  [el az] است.
- D7 نیمه‌بسته: radarScenario عکس ساختاری با
  IsEarthCentered و UpdateRate و StopTime و
  SimulationTime و SimulationStatus و میدان
  Transport='simulated-analytic' است و سنجاق ساخت
  D7 گام ۷۰۲ برداشته شد؛ شبیه‌سازی واقعی ادعا
  نمی‌شود. ماندهٔ سنجاق: platform و
  radarTransceiver و advance و پردازش موج مرز
  موتور است و پین‌اند.
- D8 بسته: جمله‌های مسیر AtmosphericLoss و
  PropagationFactor در هر سه معادلهٔ SAR صورت‌های
  اسکالر و J×1 یک‌طرفه (دوبرابر) و 1×2 و J×2
  ارسال/دریافت را می‌گیرند و سنجاق D8 گام ۷۰۲
  برداشته شد. ماندهٔ سنجاق: معادلهٔ جست‌وجو در سند
  فقط اسکالر یا بردار طول J است و J×2 آن ساخته
  نشد.
