# گام ۷۹۴ — هستهٔ Simulink PLC Coder (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

Simulink PLC Coder در PHASES-fa.md صفر بار آمده و
هرگز فاز نشده بود. ده نام سادهٔ مستند و غایب از
صفحه‌های رسمی MathWorks شمرده شد و این گام هشت نام
هسته را می‌سازد. دو نام سادهٔ مستند دیگر غایب و در
مانده‌اند و ساخته نشدند: plccoderdemos و
plcgeneraterunnertb. غیبت هر ده نام پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام
بررسی ۶۳۸۵ بود و با لاین‌های موازی در حرکت است؛
افزودهٔ این فایل دقیقاً ۸ است). قرارداد هر نام از
صفحه‌های رسمی MathWorks خوانده شد:
plcgeneratecode(system) متن ساخت‌یافته یا نردبانی
(L5X) برای زیرسامانهٔ اتمی می‌سازد و cell array نام
فایل‌های ساخته‌شده برمی‌گرداند؛ plcopenconfigset
(system) پنجرهٔ Configuration Parameters زیرسامانه
را می‌گشاید؛ plccoderpref بی آرگومان ترجیح‌ها را
نشان می‌دهد و با directiveهای plctargetide و
plctargetidepaths و plctargetlist می‌خواند و با
مقدار دوم می‌نشاند و پیش‌فرض کارخانهٔ IDE برابر
codesys23 است؛ plcimportladder(file,'OpenModel',
'On') فایل L5X را به مدل سیمولینک وارد می‌کند؛
plcladderlib کتابخانهٔ بلوک‌های نردبانی را می‌گشاید؛
plcladderoption(system,option,value) گزینه‌های
FastSim و Animation را با on و off می‌نشاند؛
plcloadtypes گونه‌های سفارشی نردبانی را بار می‌کند و
plccleartypes آن‌ها را پاک می‌کند. صورت جمع
plcladderoptions که در یک مثال رسمی آمده در برابر
صورت مفرد plcladderoption در فهرست‌های See Also رد
و در D8 ثبت شد و هیچ نام نقطه‌دار یا بی‌سندی
شبیه‌سازی نشد. موتور واقعی نیست: هیچ کدی ساخته،
هیچ فایلی خوانده یا وارد، هیچ پنجره و کتابخانه‌ای
گشوده و هیچ ترجیح و گزینه و گونه‌ای نشانده یا بار
یا پاک نمی‌شود و Generated و Opened و Changed و
Imported و Applied و Loaded و Cleared و NumFiles و
NumBlocks و NumTypes همیشه صفرند و هیچ موفقیتی جعل
نشد؛ هستهٔ تحلیلی درحافظه است (تجزیهٔ مسیر و برگ و
directive و گزینه، با Simulated یک). این مرز در D1
تا D8 ثبت است. سیم‌کشی با glob خودکار ext_*.py در
mr.py است؛ mr.py دست نخورد و وابستگی تازه‌ای
افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۹۴ و ۱۷۹۴ و ۲۷۹۴) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس نام و پیشوند
مسیر و directive و مقدار plccoderpref و OpenModel
plcimportladder و گزینه و مقدار plcladderoption
تصادفی ساخته شد و هر هشت تابع با طول و برگ و عمق
مسیر و کد و چک‌سام سنجیده شد؛ مرجع فرم بستهٔ مستقل
است. نتیجه:
cases=270 elements=17280 mismatches=0
(پیش از ساخت هر ۸ نام غایب بود، پس ناهمخوانی
۱۷٬۲۸۰ به ۰ رسید). جریان مستند و شانزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۸)

plcgeneratecode، plcopenconfigset، plccoderpref،
plcimportladder، plcladderlib، plcladderoption،
plcloadtypes، plccleartypes.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

Plcgeneratecode و plcGenerateCode و plcgeneratecodes
و plcopenconfigsets و plcCoderPref و plccoderprefs و
plcimportladders و plcladderlibs و plcladderoptions
و plcloadtype و plccleartype و plcgeneratecod؛
غیبتشان در تست نگهبان پین شده است. نام‌های مستند
ساخته‌نشده (دو نام سادهٔ plccoderdemos و
plcgeneraterunnertb) در مانده می‌مانند و صورت جمع
plcladderoptions در D8 ثبت است.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار تحلیلی است؛ cell array نام
  فایل‌های plcgeneratecode و خروجی‌های مدل و کتابخانه
  و اسکریپت plcimportladder و مقدار خوانده‌شدهٔ
  plccoderpref برنمی‌گردد.
- D2: هیچ کد متن ساخت‌یافته یا نردبانی (L5X) واقعی
  ساخته نمی‌شود و فایلی نوشته نمی‌شود؛ Generated و
  NumFiles همیشه صفرند.
- D3: plcopenconfigset هیچ پنجرهٔ Configuration
  Parameters واقعی‌ای نمی‌گشاید و مدل واقعی خوانده
  نمی‌شود؛ Opened صفر است.
- D4: plccoderpref هیچ ترجیحی را نمی‌نشاند و حالت
  نگه نمی‌دارد؛ نشاندن و خواندن پس از آن مقدار
  نشانده را برنمی‌گرداند و Changed صفر است و فقط
  پیش‌فرض مستند codesys23 به صورت طول ثبت است.
- D5: plcimportladder هیچ فایل L5X واقعی‌ای را
  نمی‌خواند و مدل سیمولینکی نمی‌سازد؛ Imported صفر
  است.
- D6: plcladderlib هیچ کتابخانه‌ای نمی‌گشاید و
  plcloadtypes و plccleartypes هیچ گونه‌ای بار یا
  پاک نمی‌کنند؛ Opened و Loaded و Cleared و
  NumBlocks و NumTypes صفرند.
- D7: plcladderoption هیچ گزینهٔ FastSim یا
  Animation واقعی‌ای بر مدل نمی‌نشاند؛ Applied صفر
  است و فقط کد گزینه و مقدار ثبت می‌شود.
- D8 (مرز واقعی موتور): دو نام مستند plccoderdemos
  و plcgeneraterunnertb ساخته نشدند و صورت جمع
  plcladderoptions (در یک مثال رسمی، در برابر مفرد
  plcladderoption در See Also) نیست؛ هیچ‌یک
  شبیه‌سازی نشدند و صادقانه غایب‌اند.
