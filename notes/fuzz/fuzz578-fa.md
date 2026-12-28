# گام ۵۷۸ — ماندهٔ مستند Wavelet Toolbox (لاین ۲)

## شاهد و روش

هستهٔ Wavelet Toolbox پیش‌تر پوشش یافته بود و دوباره ساخته
نشد: در آغاز این لاین شمار builtinها ۴٬۵۴۳ بود و هر شصت‌وهفت
نام `dwt` و `idwt` و `dwt2` و `idwt2` و `cwt` و `icwt` و
`cwtft` و `wavedec` و `waverec` و `wavedec2` و `waverec2` و
`modwt` و `imodwt` و `modwtmra` و `swt` و `iswt` و `swt2` و
`iswt2` و `wdenoise` و `wdenoise2` و `wthresh` و `wthcoef` و
`wthcoef2` و `wenergy` و `wenergy2` و `detcoef` و `detcoef2`
و `appcoef` و `appcoef2` و `wrcoef` و `wrcoef2` و `upcoef` و
`upcoef2` و `upwlev` و `upwlev2` و `wpdec` و `wprec` و
`wpcoef` و `wpdec2` و `wprec2` و `wpjoin` و `wpsplt` و
`wavefun` و `wavefun2` و `wfilters` و `centfrq` و `scal2frq`
و `wmaxlev` و `wkeep` و `wdcbm` و `wdcbm2` و `ddencmp` و
`wnoise` و `dwtmode` و `waveinfo` و `wavemngr` و `wcodemat`
و `wsst` و `iwsst` و `wscalogram` و `wcoherence` و `thselect`
و `wbmpen` و `wnoisest` و `wextend` و `wentropy` و
`cwtfilterbank` و `dwtfilterbank` و `wden` و `wdencmp`
builtin بودند و دست نخوردند؛ پس چرخش به جعبه‌ابزار دیگر
لازم نیامد، زیرا ماندهٔ مستند و غایب موجک از ده نام بسی
بیشتر بود. این گام بیست‌وهشت نام ساخت: `dwt3` و `idwt3` و
`wavedec3` و `waverec3` و `modwtvar` و `modwtcorr` و
`modwtxcorr` و `dualtree` و `idualtree` و `dddtree` و
`idddtree` و `haart` و `ihaart` و `dwpt` و `idwpt` و
`dwtleader` و `wfbm` و `wfbmesti` و `wvarchg` و
`wmpdictionary` و `wmpalg` و `wfusimg` و `wfusmat` و
`frq2scal` و `wkeep1` و `wnoise2` و `wentropy2` و
`wmspca`؛ سهم این لاین +۲۸ نام، پیش از سهم لاین‌های موازی
همان اجرا.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `dwt3` با ساختار `wt` دارای `sizeINI`
و `filters` و `mode` و `dec` سلولی 2x2x2 و پیش‌فرض `sym` و
مثال `reshape(1:64,4,4,4)` با `db1` و فیلترهای `db2` برابر
`LoD=[-0.1294 0.2241 0.8365 0.4830]` و
`HiD=[-0.4830 0.8365 -0.2241 -0.1294]`؛ `wavedec3` با `dec`
سلولی شمار `7*level+1` و ترتیب `HLL` و `LHL` و `HHL` و
`LLH` و `HLH` و `LHH` و `HHH` در هر سطح از درشت به ریز و
`waverec3` با صورت `TYPE` سه‌حرفی؛ `dualtree` و
`idualtree` با `[a,d]` و `d` سلولی مختلط و `LevelOneFilter`
و `FilterLength` از مجموعهٔ 6 و 10 و 14 و 16 و 18؛
`dddtree` با `typetree` و ساختار دارای `type` و `level` و
`filters` و `cfs`؛ `haart` و `ihaart` با سطح پیش‌فرض
`log2(n)` برای طول توان دو و `floor(log2(n/2))` جز آن و
پرچم `integer`؛ `dwpt` و `idwpt` با گره‌های پایانی
sequency و bookkeeping و `packetlevels` و بسامد مرکزی
باندها و `Level` پیش‌فرض `floor(log2(Ns))` و موجک پیش‌فرض
`fk18`؛ `wmpdictionary` با پیش‌فرض
`{{'sym4',5},{'wpsym4',5},'dct','sin'}` و خروجی‌های
`nbvect` و `lst` و `longs` و مثال
`lstcpt={'dct','RnIdent'}`؛ `wfusimg` با
`(X1,X2,wname,level,afusmeth,dfusmeth)` و روش‌های `max` و
`min` و `mean` و `img1` و `img2` و `rand`؛ `wfbm(H,len)` و
`wfbmesti` با خروجی 1x3 و مثال `H=0.6` و `len=10000`؛ و
فهرست رسمی توابع Signal Analysis برای `modwtvar` و
`modwtcorr` و `modwtxcorr` و `dwtleader` و `wvarchg`.
لنگرهای مستند عیناً در نگهبان سنجیده شدند: فیلترهای مثال
`dwt3` برای `db1` و `db2` و زیرباند `LLL` تحلیلی Haar و
شکل مثال `wmpdictionary(100,'lstcpt',{'dct','RnIdent'})`
برابر 100x200 و `haart` تحلیلی سطح یک و وارونگی
`frq2scal` و `scal2frq`. ثبت ماژول با glob خودکار
`ext_*.py` در `mr.py` است؛ `mr.py` و `aot.py` دست نخوردند
و هیچ نام موجودی override نشد.

شاهد، فازینگ بذردار سه‌بذری (578578 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است: ۵۱۰ کیس و
۴۲۹٬۴۸۳ عنصر و ناهمخوانی از ۴۲۹٬۴۸۳ (نبود نام) به صفر،
به‌علاوهٔ ۳۲ کیس ورودی نامعتبر قیدشکن. بخش‌ها در هر بذر:
۲۵ کیس سه‌بعدی Haar و `db2` با بازسازی `idwt3` و
`waverec3` و پایستگی انرژی Haar؛ ۲۵ کیس `modwtvar` و
`modwtcorr` و `modwtxcorr` در برابر MODWT Haar
جداگانه‌نوشتهٔ نگهبان و بازهٔ اطمینان کران‌دار؛ ۳۰ کیس
بازسازی `dualtree` و `dddtree` و `haart` و `dwpt` با
Parseval بستهٔ Haar و بسامد مرکزی تحلیلی؛ ۱۰ کیس Haar
صحیح با بازیابی دقیق؛ ۲۰ کیس `wmpalg` با بازیابی دقیق
سیگنال تنک کاشته‌شده و یکامتعامدی بلوک DCT فرهنگ؛ ۱۵ کیس
ادغام با میانگین تحلیلی `(X1+X2)/2` و `img1` و `max`؛ ۲۰
کیس ابزارها (`wkeep1` و `frq2scal` و `wentropy2`) در
برابر فرمول تحلیلی؛ ۲۰ کیس `wfbmesti` روی حرکت براونی
کسری دقیق کوواریانسی نگهبان و `wvarchg` کاشته‌شده و
`wmspca` رتبه‌دو با بازیابی دقیق و `wfbm` و `dwtleader`؛
و ۵ کیس `wnoise2` با شکل و اندازه. دوازده نام بی‌سند رد
شد و `exist` صفر می‌دهند: `dwt3d` و `idwt3d` و `cwt2` و
`icwt2` و `wcoef` و `wcoef2` و `centfreq` و `wdenoise3` و
`haart3` و `modwtvar2` و `wmpdict` و `wfusimage`. نگهبان
`test_fuzz578.py` یازده تست دارد: چهار گذر و هفت شکست
مورد انتظار. مثال راهنمای هر بیست‌وهشت نام خودبسنده اجرا
شد و هر بیست‌وهشت گذشت.

## کاتالوگ انحراف‌ها

- D1: فقط `haar` و `db1` و `db2` واقعی‌اند؛ خانواده‌های
  دیگر مستند (`db4` و `sym4` و `coif` و `bior` و جز آن)
  خطای نام‌دار می‌دهند. نگهبان دارد.
- D2: فیلترهای Q-shift Kingsbury در `dualtree` تقریب
  `db2` دو درخت جابه‌جاشده‌اند و `FilterLength` و
  `LevelOneFilter` فقط اعتبارسنجی می‌شوند و ضرایب را عوض
  نمی‌کنند؛ وارون از بخش حقیقی و `a` درخت نخست بازسازی
  دقیق می‌کند و بخش موهومی کمکی است. نگهبان دارد.
- D3: چیدمان `cfs` در `dddtree` صورت مختلط MATLAB نیست؛
  ضرایب دو درخت در دو ستون حقیقی می‌نشینند و وارون از
  درخت نخست دقیق است. نگهبان دارد.
- D4: موجک پیش‌فرض مستند `dwpt` یعنی `fk18` پشتیبانی
  نمی‌شود و پیش‌فرض این پیاده‌سازی `db2` است؛ صورت
  bookkeeping نیز تعریف ثبت‌شدهٔ همین ماژول است و با
  MATLAB سنجیده نشده است. نگهبان دارد.
- D5: بازهٔ اطمینان `modwtvar` و `modwtcorr` با درجهٔ
  آزادی معادل تقریبی `eta=max(1,m/2^level)` و تبدیل
  Fisher ساخته می‌شود؛ برآوردگر دقیق MATLAB سنجیده نشده
  است. نگهبان دارد.
- D6: زیرفرهنگ‌های پیش‌فرض `wmpdictionary` یعنی `sym4` و
  `wpsym4` با `db2` و `wpdb2` جایگزین شده‌اند؛ `dct` و
  `sin` و `RnIdent` دقیق‌اند. نگهبان دارد.
- D7: قرارداد علامت و گردکردن Haar صحیح (`a=floor((e+o)/2)`
  و `d=o-e`) با MATLAB سنجیده نشده است؛ بازیابی داخلی
  دقیق است. نگهبان دارد.
- D8: میدان افزودهٔ `sizes` در `wavedec3` و ساختار درخت
  `wfusimg` به جای کلاس `WDECTREE` و تعریف‌های برآوردگر
  `dwtleader` و `wvarchg` و الگوی پایهٔ `wnoise2` و
  ساختار خروجی `wmspca` تعریف ثبت‌شدهٔ همین ماژول‌اند و
  با MATLAB سنجیده نشده‌اند؛ `wfbm` با کوواریانس دقیق
  fBm ساخته می‌شود نه سنتز موجکی MATLAB. نگهبان ندارد.
