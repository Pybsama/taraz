# گام ۴۹۷ — بستن نقص‌های D1 تا D8 هستهٔ نقطهٔ ثابت (Lane 1)

منبع نقص‌ها: `fuzz494-fa.md`. سند هر حکم صفحه‌های رسمی
MathWorks خوانده‌شده در ۲۰۲۶-۱۲-۲۶ است: Performing
Fixed-Point Arithmetic و fimath Properties Usage و
`quantizer` و `quantize` و `range` و `fipref` و Data Type
Override و `removeglobalfimathpref` و `numerictype` و
ویژگی‌های `fi` و `storedInteger` و فهرست توابع Fixed-Point
Designer و Custom Float و `acotd` و `acot`. کار در
`ext_compat497.py` است؛ ثبت خودکار ext_compat است و این
ماژول پس از `ext_fuzz494` و `ext_compat493` بار می‌شود،
۴۰ نام را بازنویسی می‌کند و ۱۸ نام تازه می‌افزاید. در
`mr.py` دو دست‌کاری کوچک شد: هوک ترانهادهٔ
`_FIXED_TRANSPOSE_HOOK` و اصلاح `acotd`. عددها از اجرای
واقعی‌اند.

## حکم هر نقص

- **D1 — بسته.** نام‌های اشغال‌شده با dispatch بر
  `FixedKind` گشوده شد: `double` و `single` و `logical` و
  `eps` و `range` (با صورت دوخروجی) و `num2hex` و
  `hex2num` و `realmax` و `realmin` و `cast` و `rescale`
  و `abs` برای fi و quantizer کار می‌کنند و بیرون از آن‌ها
  معنای هسته‌ای‌شان دست‌نخورده ماند. در نگهبان،
  `double(fi(pi,1,8,3))` برابر 3.125 و `eps` آن 0.125 و
  `range` آن ‎[-16, 15.875] و `range` کوانتایزر fixed با
  فرمت [4 2] برابر ‎[-2, 1.75] و `num2hex(q,-0.25)` برابر
  `F` و وارونش ‎-0.25 شد.
- **D2 — نیمه‌بسته.** اکنون `class` برای fi برابر `fi` و
  برای بقیه `embedded.numerictype` و `embedded.fimath` و
  `embedded.quantizer` و `embedded.fipref` است، `isa`
  درست می‌گوید، `size` و `numel` و ترانهاده از شکل دادهٔ
  fi پیروی می‌کنند و انتساب ویژگی (`a.WordLength=4`)
  مقدار را در نوع تازه بازکوانتیزه می‌کند. ماندهٔ صادقانه:
  شیء ساختار-پشتوانه با فیلد نشانهٔ `FixedKind` است،
  نمایه‌سازی عنصری `a(1)` و چسباندن `[a b]` fi-آگاه نیست
  و کپی معنای ساختاری دارد.
- **D3 — نیمه‌بسته.** جمع و تفریق و ضرب عنصری و ماتریسی و
  مقایسه و منفی یکانی و `abs` با حساب دقیق کسری از عدد
  ذخیره‌شده اجرا می‌شود؛ جدول رشد بیت FullPrecision و
  KeepLSB و KeepMSB و SpecifyPrecision و CastBeforeSum و
  سقف MaxProductWordLength و MaxSumWordLength و گزینش
  fimath محلی/سراسری طبق سند است. مثال‌های رسمی در
  نگهبان: `fi(0.234375,0,4,6)` با خودش WordLength 5 و
  FractionLength 6 و bin برابر `11110` داد، جمع
  `fi(pi,1,16,13)` و `fi(0.1,1,12,14)` نوع 18/14 گرفت،
  ضرب `fi(pi,1,20)` در `fi(exp(1),1,16)` نوع 36/30 گرفت
  و `0.5*fi(pi)` نوع 32/28. مانده: تقسیم و توان و حساب
  slope-bias با خطای نام‌دار می‌ایستد و `sum` dispatch
  نمی‌شود.
- **D4 — بسته.** `quantize` حالت quantizer را درجا
  به‌روز می‌کند: Max و Min از مقدار کوانتیزه‌شده (مثال
  رسمی `q.max == max(y)` داوری کرد، نه متن ویژگی)،
  NOperations به شمار عنصرها (مختلط دوبرابر)، NOverflows
  و NUnderflows طبق تعریف سند. مقدار آغازین و بازنشانی
  مستند است: Max برابر ‎-realmax و Min برابر realmax.
  نام‌های `noverflows` و `nunderflows` و `noperations` و
  `maxlog` و `minlog` و `resetlog` ساخته شد و `reset(q)`
  و `reset(fipref)` dispatch می‌شود. در نگهبان،
  `quantize(q,[100 -100 0.01])` با فرمت [4 3] شمارها را
  ۲ و ۱ و ۳ و Max را 0.875 داد.
- **D5 — نیمه‌بسته.** `numerictype('double')` و
  `'single'` و `'boolean'` و scaled-double (نام-مقدار
  DataType و DataTypeMode) و ساخت fi بر آن‌ها ساخته شد؛
  `isfixed` برایشان نادرست است و `isnumerictype` و
  `isscaleddouble` و `isboolean` افزوده شد. ماندهٔ
  صادقانه: فیلدهای اضافهٔ `Data` و `StoredInteger` و
  `FixedKind` و `HasLocalFimath` می‌مانند، چون
  `fuzz_494.py` فیلد `Data` را می‌سنجد و تغییر قرارداد
  فازر بیرون از این لاین است؛ پین D5 expectedFailure
  می‌ماند. کوانتیزه‌کردن quantizer شناور نیز طبق همان
  قرارداد فازر خطا می‌ماند، هرچند ویژگی‌هایش (range و
  eps و realmax و realmin و exponentlength و
  exponentbias) ساخته شد.
- **D6 — نیمه‌بسته.** `Value` اکنون مقدار واقعی دقیق
  با دقت کامل است (`fi(0.1,1,16,15).Value` برابر
  `0.100006103515625`) و ویژگی‌های مستند `data` و `int`
  افزوده شد. مانده: هسته ماتریس نویسه‌ای چندسطری ندارد،
  پس `bin` آرایهٔ fi ستون سلولی می‌ماند و پین D6
  expectedFailure می‌ماند؛ فیلدهای نمایشی آرایه تنها
  عنصر نخست را نشان می‌دهند.
- **D7 — نیمه‌بسته.** `globalfimath` و
  `resetglobalfimath` و `removeglobalfimathpref` و
  `savefipref` ساخته شد؛ `fimath()` سراسری جاری را
  می‌دهد، ساخت fi بی fimath صریح از سراسری پیروی
  می‌کند، `fipref` در نشست می‌ماند و DataTypeOverride
  (TrueDoubles و TrueSingles و ScaledDoubles) هنگام ساخت
  fi اعمال می‌شود. در نگهبان، سراسری Floor مقدار 1.99
  را در 8/3 به 1.875 رساند و پس از بازنشانی ۲ شد و
  TrueDoubles مقدار `fi(pi,1,8,3)` را pi نگه داشت.
  مانده: ذخیره‌سازی روی دیسک میان نشست‌ها نیست
  (`savefipref` و `removeglobalfimathpref` تنها خانهٔ
  درون‌پردازشی‌اند) و انتساب ویژگی بر دستگیرهٔ
  برگشتی `globalfimath` به سراسری بازنمی‌نویسد.
- **D8 — نیمه‌بسته، پین خلاف فیزیک ورودی است.**
  `unitquantize` و `assignmentquantizer` و
  `exponentlength` و `exponentbias` و `tostring` ساخته
  شد و ساخت صریح با WordLength بیش از ۵۳ بیت دقیق است:
  `fi(2^54+4,0,60,0)` مقدار dec برابر
  `18014398509481988` و bin شصت‌نویسه‌ای پایان‌یافته به
  `100` داد. پین کاتالوگ `fi(2^54+1,0,60,0)` نمی‌تواند
  بگذرد، چون ورودی double پیش از رسیدن به fi به 2^54
  گرد شده است و در متلب نیز چنین است؛ پین
  expectedFailure می‌ماند. مانده: معنای مرزی
  `unitquantize` و قالب `tostring` برای fi و fimath و
  numerictype در سند صریح یافت نشد و استنباط این لاین
  است (قالب quantizer از مثال رسمی گرفته شد) و
  بهترین‌دقت برای مقدار صفر حدس گام ۴۹۴ می‌ماند.

## acotd

ادعای خلاصهٔ کار — بازهٔ (0,180) و `acotd(-1)=135` — با
سند رسمی نمی‌خواند و رد شد. صفحهٔ `acotd` بازهٔ حقیقی
‎[-90, 90] و مثال `acotd([0 20 Inf])` برابر
‎[90, 2.8624, 0] و `acotd(1+i)` برابر
‎31.7175 - 23.0535i می‌دهد؛ پس `acotd(x) = atand(1/x)` و
`acotd(-1) = -45` است. نقص مفسر (`atan2d(1,1/x)` با
`acotd(0)=0` و `acotd(Inf)=90`) در `mr.py` اصلاح شد و
پین‌های `test_aot_491.py` و `test_elementary39.py` برگشت.
ماندهٔ هم‌خانواده: `acot` رادیانی هنوز `pi/2-atan(z)` با
بازهٔ (0,pi) است و با سند [-pi/2, pi/2] نمی‌خواند، ولی
`aot.py` همان را کامپایل می‌کند و دست‌کاری آن بیرون از
این لاین است؛ نقص برای لاین AOT کاتالوگ شد. `acotd` در
AOT هنوز کامپایل نمی‌شود و توضیح‌های `aot.py` دربارهٔ
نقص مفسر کهنه است.

## شمارها

- نام تازهٔ این لاین ‎+۱۸ است (`globalfimath` و
  `resetglobalfimath` و `removeglobalfimathpref` و
  `savefipref` و `unitquantize` و `assignmentquantizer` و
  `exponentlength` و `exponentbias` و `tostring` و
  `noverflows` و `nunderflows` و `noperations` و `maxlog`
  و `minlog` و `resetlog` و `isnumerictype` و
  `isscaleddouble` و `isboolean`) و ۴۰ نام بازنویسی شد؛
  شمار builtin در آغاز لاین ۳٬۸۱۸ و هنگام وارسی درخت
  ۳٬۸۴۷ بود (لاین موازی ۴۹۸ هم‌زمان ۱۱ نام افزود).
- نگهبان `test_compat497.py`: ‏۱۰ تست سبز؛ مثال راهنمای
  هر ۱۸ نام تازه و ۳۹ نام بازنویسی‌شده اجرا شد
  (مثال `reset` فایل می‌نویسد و در نگهبان اجرا نشد).
- `test_fuzz494.py` ویرایش شد: پین‌های D1 و D2 و D3 و D4
  و D7 برداشته شد؛ اکنون ۱۳ تست، ۱۰ گذر و ۳ پین
  expectedFailure (D5 و D6 و D8) است.
- بازاجرای `fuzz_494.py`: ‏۱٬۷۳۶ کیس و ۲۶٬۲۵۱ عنصر و
  ۰ ناهمخوانی. فازر و قراردادش ویرایش نشد.
- نگهبان‌های همسایهٔ `test_compat493.py` و
  `test_compat489.py` و `test_compat485.py` و
  `test_compat453.py` و `test_compat333.py` سبز ماندند
  (۶۲ تست) و `test_elementary39.py` و `test_aot_491.py`
  (۷ تست) نیز سبز است.
- مجموعهٔ هسته `python3 -m unittest test_mr` است؛ در
  بازاجرا ۱٬۰۴۵ بررسی ok گذشت و در بررسی «DOCS-fa.md:
  index names every builtin» ایستاد، چون ۱۸ نام این لاین
  و ۱۱ نام لاین ۴۹۸ هنوز در DOCS نیست و همگام‌سازی DOCS
  کار هماهنگ‌کننده است.
