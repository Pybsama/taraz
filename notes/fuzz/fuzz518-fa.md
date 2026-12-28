# گام ۵۱۸ — هستهٔ عناصر مدار RF Toolbox (لاین ۲)

## شاهد و روش

خانوادهٔ پیشنهادی تبدیل‌های پارامتر شبکه (`s2z` و `z2s` و
`s2y` و `y2s` و `s2abcd` و `abcd2s` و `s2h` و `h2s` و
`rfparam` و سازنده‌های شیئی) پیش‌تر پوشش داشت: فازینگ
گام ۴۳۰ و بستن نقص‌هایش در گام ۴۳۳، و `s2g` و `g2s` نیز
همان‌جا نامستند شناخته شدند. از این رو خانوادهٔ مستند
دیگری از همان جعبه‌ابزار برگزیده شد: عناصر مدار RF.
جست‌وجوی واژه‌ای `capacitor` و `inductor` و `resistor` و
`seriesRLC` و `shuntRLC` و `attenuator` و
`mutualInductor` و `phaseshift` و `noisefigure` در
`PHASES-fa.md` و همهٔ `fuzz*.md` و `compat*.md` تهی بود و
هیچ‌یک builtin نبود. قرارداد هر نام پیش از ساخت از
صفحه‌های رسمی MathWorks خوانده شد: `capacitor(cvalue[,name])`
با نام پیش‌فرض `'C'` و مقدار اسکالر حقیقی (منفی از R2023a
پذیرفته) و `Terminals={'p' 'n'}`؛ `inductor` همان‌سان با
`'L'`؛ `resistor` با مقدار نامنفی و `'R'`؛ `attenuator` با
`Attenuation=3` dB و `Zin=Zout=50` و `NumPorts=2`؛
`seriesRLC` با `R=L=C=0`؛ `shuntRLC` با `R=L=inf` و `C=0`؛
`mutualInductor` با `Inductance1=Inductance2=1e-6` و
`CouplingCoefficient=0.9` میان ۰ و ۱؛ `phaseshift` با
`Phaseshift=90` درجه؛ و `noisefigure(RLCckt,frequency[,zs])`
با `zs` پیش‌فرض ۵۰ اهم. نه نام ساخته شد و شمار builtin از
۳٬۹۹۲ آغاز لاین با سهم این لاین نه نام افزوده شد و به
۴٬۰۰۱ رسید. ثبت ماژول با glob خودکار `ext_*.py` در
`mr.py` است؛ `mr.py` دست نخورده و فعال‌سازی نگهبان فقط
`python3 -m unittest test_fuzz518` است.

شاهد، فازینگ بذردار (بذر 518518، در خود نگهبان) در برابر
هویت‌های تحلیلی عدد نویز و پیش‌فرض و قید مستند است:
۲٬۵۲۰ کیس و ۷٬۳۴۰ عنصر و ناهمخوانی از ۷٬۳۴۰ (نبود نام) به
صفر. بخش‌ها: ۲٬۰۰۰ کشش `noisefigure` (هزار سری و هزار
موازی، با R و L و C و فرکانس و zs تصادفی) با ۴٬۰۰۰ عنصر —
هویت سری `nf=10*log10(1+R/zs)` و موازی
`nf=10*log10(1+zs/R)` و وارون هر یک برای بازیابی R؛ هر دو
هویت با مثال رسمی صفحه‌ها پین شده‌اند (سری R=2e3 در
۱ GHz برابر 16.1278 و موازی R=60 برابر 2.6324، و بخش
بی‌تلف L و C و فرکانس در هویت حذف می‌شوند) — و ۴۸۰ کیس
سازنده با ۳٬۳۰۰ عنصر (هر یک از هشت سازنده ۶۰ کیس
بازنویسی بذردار با وارسی فیلدها و `NumPorts` و
`Terminals`) و ۴۰ کیس ورودی نامعتبر قیدشکن. ده نام
بی‌سند رد شد و `exist` صفر می‌دهند: `rfCapacitor` و
`rfInductor` و `rfResistor` و `attenuatorElement` و
`capacitorElement` و `phaseShift` و `noiseFigure` و
`mutualinductor` و `seriesRlc` و `shuntRlc`. نگهبان
`test_fuzz518.py` دوازده تست دارد: پنج گذر و هفت شکست
مورد انتظار. مثال راهنمای هر نه نام خودبسنده اجرا شد.

## کاتالوگ انحراف‌ها

- D1: `class(seriesRLC())` رشتهٔ `'struct'` است نه
  `'seriesRLC'`، چون سازنده‌ها روی struct با فیلدهای
  مستند نشسته‌اند؛ همین برای هر هشت سازنده. نگهبان دارد.
- D2: `sparameters(element,frequency)` برای این عناصر سیم
  نشده است (مثال رسمی `attenuator` و `seriesRLC` و
  `phaseshift`) و `groupdelay` غایب است؛ گسترش
  `sparameters` در `ext_compat433.py` لاین سازگاری است و
  این لاین آن را دست نمی‌زند. نگهبان دارد.
- D3: ماندهٔ کاتالوگ ساخته نشده است: `circuit` و `add` و
  `setports` و `clone` و `rfbudget` و `amplifier` و
  `modulator` و `rfelement` و `nport` و `lcladder` و
  `rffilter` و `rfantenna` و خط‌های انتقال `txline*` و
  `groupdelay`. نگهبان دارد.
- D4: هر شیء فیلد نشانگر اضافی `Type` دارد (به الگوی
  `ext_compat433`) تا `noisefigure` سری را از موازی
  بشناسد؛ در سند رسمی چنین فیلدی نیست. نگهبان دارد.
- D5: انتساب ویژگی (`mi.CouplingCoefficient=1.5` پس از
  ساخت) قید مستند را بازنمی‌سنجد و `NumPorts` و
  `Terminals` خواندنی‌تنها نیز نوشتنی‌اند، چون شیء struct
  است؛ قیدها فقط در سازنده اعمال می‌شوند. نگهبان دارد.
- D6: صورت بی‌پرانتز `att=attenuator;` متغیر
  تعریف‌نشده است؛ فقط `attenuator()` کار می‌کند. نگهبان
  دارد.
- D7: املای فیلد شیفت فاز در سربرگ ویژگی رسمی
  `Phaseshift` و در مثال اجراشده `PhaseShift` است؛ این
  لاین هر دو املا را در ساخت می‌پذیرد ولی فیلد را
  `Phaseshift` می‌نشاند، پس `psh.PhaseShift` خطاست.
  نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): سه مرز در سند روشن نیست و
  همان‌سان که سند می‌گوید گرفته شد: علامت `Attenuation`
  (فقط «اسکالر» گفته شده، منفی پذیرفته است)؛ دو سر بازهٔ
  `CouplingCoefficient` («میان ۰ و ۱» با هر دو سر پذیرفته
  شد)؛ و معنای `C=0` در `seriesRLC` (پیش‌فرض مستند است و
  در `noisefigure` اثری ندارد، ولی در تحلیل S-پارامتر
  آینده باید روشن شود). همچنین `noisefigure` خط انتقال
  مستند است ولی چون `txline*` ساخته نشده، خطای صریح
  می‌دهد و عدد ساختگی ساخته نشد.
