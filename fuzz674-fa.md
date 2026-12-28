# گام ۶۷۴ — هستهٔ Fixed-Point Designer: حساب fi و quantizer (لاین ۲)

## شاهد

نامزدها پیش از انتخاب سنجیده شدند: شبیه‌سازی سیمولینک sim را
از پیش داشت و فقط نام‌های نقطه‌دار SimulationInput و
SimulationOutput غایب بودند؛ MATLAB Coder و Simulink Test و
Requirements Toolbox و System Composer تقریباً همه نقطه‌دارند
(coder.typeof و sltest.harness.create و slreq.new و
systemcomposer.createModel) و فراخوانی نقطه‌دار در این موتور
به BUILTINS نمی‌رسد (coder.typeof(1) خطای «متغیر تعریف‌نشده:
coder» می‌دهد) و ساختن صورت ساختگی coder().typeof قرارداد
جعلی بود و رد شد؛ HDL Coder پانزده نام سادهٔ مستند داشت و
هستهٔ محاسباتی‌اش ضعیف‌تر بود؛ Fixed-Point Designer
۲۴ نام سادهٔ مستند غایب داشت و برداشته شد. در آغاز لاین شمار
builtinها ۵۲۹۱ بود و غیبت هر ۲۴ نام زیر پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد؛ افزودهٔ این فایل دقیقاً ۲۴ است
(لاین‌های موازی جمع کل را جابه‌جا می‌کنند). قراردادها از
فهرست رسمی توابع Fixed-Point Designer و صفحهٔ هر نام در
MathWorks خوانده شد
(https://www.mathworks.com/help/releases/R2024b/fixedpoint/referencelist.html):
accumpos(a,b[,RoundingMethod[,OverflowAction]]) و accumneg با
نوع a حساب می‌کنند و b به نوع a ریخته می‌شود و پیش‌فرض برای
fi گردکردن Floor و سرریز Wrap است و fimath ورودی‌ها نادیده
گرفته می‌شود؛ bitconcat بیت‌های fiها را می‌چسباند و خروجی
بی‌علامت با WordLength برابر جمع و FractionLength صفر است
(مثال رسمی fi(5,0,4,0) و fi(10,0,4,0) به 01011010 یعنی ۹۰
می‌رسد) و صورت تک‌ورودی عناصر بردار را می‌چسباند؛
cast64BitFiToInt فقط fi با WordLength شصت‌وچهار و
FractionLength صفر را int64/uint64 می‌کند و جز آن ورودی
دست‌نخورده برمی‌گردد
(https://in.mathworks.com/help/fixedpoint/ref/cast64bitfitoint.html)
و castFiToInt همین را برای طول‌های معادل عدد صحیح می‌کند
(مثال رسمی fi(25,1,16,0) به int16(25)) و castIntToFi عدد
صحیح را fi هم‌علامت و هم‌طول با FractionLength صفر می‌کند؛
ceilDiv و fixDiv و floorDiv و nearestDiv خارج‌قسمت را
به‌ترتیب به سوی مثبت بی‌نهایت و صفر و منفی بی‌نهایت و
نزدیک‌ترین عدد صحیح گرد می‌کنند؛ divide(T,a,b) تقسیم عنصری
با numerictype خروجی T است؛ mpy(F,a,b) و sub(F,a,b) عملیات
fimath داده‌شده‌اند و خروجی fimath محلی ندارد و حالت‌های
ProductMode و SumMode (FullPrecision و KeepLSB و KeepMSB و
SpecifyPrecision) پیاده شده‌اند؛ fixdt صورت‌های
fixdt(Signed,WordLength) و fixdt(Signed,WordLength,
FractionLength) و fixdt(Signed,WordLength,TotalSlope,Bias) و
fixdt(Signed,WordLength,SlopeAdjustmentFactor,FixedExponent,
Bias) و fixdt(name) را دارد و رابطهٔ slope-bias آن
realWorldValue = slope*integer + bias است
(https://in.mathworks.com/help/simulink/slref/simulink.numerictype.fixdt.html)؛
fixptbestexp نمای بهترین دقت و fixptbestprec بیشینهٔ دقت
نمایش نقطهٔ ثابت مقدار است؛ isdouble نوع double را می‌شناسد؛
ispropequal برابری ویژگی‌های دو fi است؛
reinterpretcast(a,T) بی‌تغییر دادهٔ زیرین و با WordLength
برابر به نوع T می‌رود (مثال رسمی fi([-1 pi/4],1,8,7) با
numerictype(0,8,0) به [128 101] می‌رسد)
(https://in.mathworks.com/help/fixedpoint/ref/embedded.fi.reinterpretcast.html)؛
cordicsigmoid(X[,N]) سیگموید را در بازهٔ صفر تا یک می‌دهد و
برای ورودی fi خروجی علامت‌دار هم‌طول با FractionLength دو
کمتر از WordLength است و N از WordLength-1 بزرگ‌تر نمی‌شود
(https://au.mathworks.com/help/fixedpoint/ref/cordicsigmoid.html)؛
copyobj نسخهٔ مستقل quantizer است؛ denormalmax و
denormalmin بزرگ‌ترین و کوچک‌ترین عدد دنرمال quantizer
شناورند و از قالب [WordLength ExponentLength] تحلیلی حساب
می‌شوند. fi و numerictype و quantizer و fimath همان
ساختارهای موجود موتورند و روی آن‌ها سوار شدیم. وابستگی
تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۶۷۴ و ۱۶۷۴ و ۲۶۷۴) در برابر مرجع
مستقل stored-integer پایتون خالص اجرا شد: accumpos/accumneg
با Floor/Wrap، bitconcat/bitreplicate، چهار تقسیم گردکننده،
divide، mpy/sub تمام‌دقت، reinterpretcast، cordicsigmoid
double و fi، fixptbestexp/fixptbestprec، denormalmax/
denormalmin و رفت‌وبرگشت cast. نتیجه: cases=312
elements=3384 mismatches=0. هر ۲۴ مثال راهنما نیز اجرا شد.
تست نگهبان ۱۲ تست دارد: ۵ سبز و ۷ expectedFailure برای
D1 تا D7.

## نام‌های افزوده (۲۴)

accumpos، accumneg، bitconcat، bitreplicate،
cast64BitFiToInt، castFiToInt، castIntToFi، ceilDiv، fixDiv،
floorDiv، nearestDiv، divide، mpy، sub، fixdt،
fixptbestexp، fixptbestprec، isdouble، ispropequal،
reinterpretcast، cordicsigmoid، copyobj، denormalmax،
denormalmin.

## نام‌های ردشده (۱۲، بی‌سند و پین‌شده در تست)

accumPos، accumNeg، bitConcat، bitReplicate، ceildiv،
fixdiv، floordiv، nearestdiv، isDouble، isPropEqual،
reinterpretCast، cordicSigmoid — صورت‌های غلط از نظر
بزرگی/کوچکی حروف‌اند و در MATLAB مستند نیستند؛ غیبتشان در
تست نگهبان پین شده است.

## انحراف‌ها D1 تا D8

- D1: cordicsigmoid جدول CORDIC را بیت‌به‌بیت بازسازی
  نمی‌کند؛ سیگموید دقیق حساب و به نوع خروجی مستند کوانتیزه
  می‌شود. برای double مقدار دقیق برمی‌گردد، نه تقریب CORDIC.
- D2: ترتیب آرگومان fixptbestexp و fixptbestprec
  (value,Signed,WordLength) از نام و شرح رسمی برآمده و
  حدسِ برچسب‌خورده است؛ صورت‌های دیگر (مثلاً با numerictype)
  پذیرفته نمی‌شوند. bitreplicate(a,n) نیز همین وضع را دارد.
- D3: نوع خروجی چهار تابع *Div برای ورودی fi در صفحات
  خوانده‌شده پین نشد؛ fi هم‌علامت و هم‌طول با FractionLength
  صفر و Saturate برگردانده می‌شود (حدس برچسب‌خورده).
- D4: WordLength خروجی بالای ۶۴ در bitconcat و
  bitreplicate و mpy و sub رد می‌شود، چون stored integer در
  double نگه داشته می‌شود.
- D5: خروجی دوم fixdt یعنی IsScaledDouble برگردانده
  نمی‌شود؛ گزینهٔ 'DataTypeOverride','Off' فقط در ساختار
  ثبت می‌شود و اثری بر نوع ندارد.
- D6: denormalmax و denormalmin برای quantizer ثابت صفر
  برمی‌گردانند، نه خطای مستند؛ copyobj فقط quantizer
  می‌پذیرد.
- D7: صورت fimath-object در accumpos/accumneg و صورت
  دوآرگومانی divide و mpy و sub حدسی‌اند؛ صورت مستند
  رشته‌ای RoundingMethod/OverflowAction و divide(T,a,b) و
  mpy(F,a,b) و sub(F,a,b) پیاده شده‌اند. حالت‌های KeepMSB
  در mpy/sub با فرمول بیت صحیح پیاده شده‌اند و ممکن است با
  MATLAB در لبه‌ها فرق کنند.
- D8 (مرز واقعی موتور): کلاس عدد صحیح و single در انتساب
  گم می‌شود — u=int16(25) سپس class(u) برابر 'double' و
  isa(u,'int16') برابر ۰ است، هرچند صورت درون‌خطی
  isa(int16(25),'int16') برابر ۱ است؛ از این رو castIntToFi
  و castFiToInt فقط در صورت درون‌خطی کلاس را نگه می‌دارند و
  isdouble(single(1.5)) در این موتور ۱ است. نام‌های نقطه‌دار
  (coder.typeof و مانند آن) به BUILTINS نمی‌رسند و
  stored integer در double است، پس دقت WordLength
  شصت‌وچهار در بیت‌های پایین تضمین نمی‌شود.
