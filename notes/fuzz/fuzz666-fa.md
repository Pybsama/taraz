# گام ۶۶۶ — هستهٔ Stateflow (لاین ۲)

## شاهد

نامزد نخست فهرست لاین Simscape بود، اما نام‌های سطح‌بالای
قابل‌ساختش به ۲۰ نمی‌رسید: صفحهٔ رسمی استقرار فایل Simscape
۱۴ نام دارد که سه‌تای آن فضای‌نامی `simscape.dependency.*` است
و بخش لاگ داده بیشتر فضای‌نامی `simscape.logging.*` است و
تخت‌کردن آن‌ها با نام‌های موجود برخورد می‌کند؛ پس نامزد بعدی،
Stateflow، برداشته شد که دست‌کم ۲۰ نام مستند غایب داشت. در
آغاز لاین شمار builtinها ۵۲۳۸ بود و هر ۲۰ نام زیر پیش از ساخت
با مفسر غایب راستی‌آزمایی شد؛ افزودهٔ این فایل دقیقاً ۲۰ است
(پس از ساخت ۵۲۵۸). قراردادها از صفحهٔ رسمی توابع Stateflow و
صفحهٔ هر نام در MathWorks خوانده شد: sfnew مدل سیمولینک با
بلوک Stateflow خالی می‌سازد و صورت‌های `sfnew -C` (زبان کنش
C؛ پیش‌فرض MATLAB) و `sfnew -STT myModel` (جدول گذار حالت)
مستند است؛ sflib کتابخانهٔ بلوک (Chart و State Transition
Table و Truth Table) و stateflow صفحهٔ قالب و sfhelp مستندات
و sfdebugger پنجرهٔ Breakpoints and Watch و sfexplr همان
Model Explorer را باز می‌کند؛ sfopen مدل و sfclose نمودار را
می‌بندد و sfsave صورت‌های `sfsave` و `sfsave(modelname)` و
`sfsave('defaults')` و `sfsave(machineId,'saveasname')` را
دارد و نام پیش‌فرض مدل تازه untitled است؛
`sfprint(objects,format,outputOption,printEntireChart)` با
format از default/ps/psc/eps/epsc/tif/jpg/png/meta/bitmap و
پیش‌فرض ps و printEntireChart پیش‌فرض ۱؛ sfpref ترجیح‌ها را
می‌نشاند و نمونه‌های رسمی `sfpref(ActionLanguage="C")` و
`sfpref(EnableLabelAutoCorrectionForMAL=false)` و
`sfpref(PatternWizardCustomDir=...)` و صورت جفتی و خواندن
تک‌نامی است و صورت name=value اینجا هم کار می‌کند؛ sfroot شیء
ریشه و sfclipboard شیء کلیپ‌برد و sfgco اشیای برگزیدهٔ اخیر را
می‌دهد و بی‌گزینش ماتریس تهی برمی‌گرداند؛ convertToChart جدول
گذار را نمودار و convertToSTT نمودار را جدول گذار می‌کند؛
exportAsStruct محتوای جدول را آرایهٔ ساختار با یازده فیلد
مستند rowText/depth/rowType/isDefaultTransitionOwner/
isWhenState/hasHistory/isExpanded/outlinedTransitionIdxs/
sfObjectInfo/aslInfo/decompositionInfo می‌دهد (مثال رسمی: دو
حالت بالایی و سه زیرحالت، 1×5، عمق بالایی ۱ و فرزند ۲)؛
disableInstrumentation پویانمایی و نقطه‌های توقف را خاموش
می‌کند؛ `Stateflow.exportToVersion(source,file_name,version)`
فقط R2019a و پس از آن را می‌پذیرد و
`Stateflow.exportAsClass(source[,destination])` نمودار مستقل
را فایل کلاس MATLAB می‌کند (هر دو اینجا تخت شده‌اند، D5).
وابستگی تازه‌ای افزوده نشد.

فاز: سه بذر (666666 و 2718 و 42)، هر یک ۱۲ دور، در برابر
مرجع‌های مستقل در `test_fuzz666.py`: جدول گذار ماشین حالت
متناهی تصادفی (۲ تا ۸ حالت، ۱ تا ۴ ورودی) در مفسر پیموده و
مسیر ۲۰ گامی و دسترس‌پذیری از حالت آغاز در پایتون خالص
بازحساب شد، رفت‌وبرگشت convertToSTT/convertToChart و عمق‌ها
و isExpanded و outlinedTransitionIdxs خروجی exportAsStruct
از روی جدول بازحساب شد، و sfpref و sfprint و sfsave و کف
نسخهٔ exportToVersion رفت‌وبرگشت خوردند.

نتیجه: `cases=36 elements=2594 mismatches=0`. گارد: ۴ تست
سبز و ۷ expectedFailure (D1 تا D7) و هر ۲۰ مثال راهنما اجرا
شد.

## نام‌های افزوده (۲۰)

`stateflow sflib sfnew sfopen sfclose sfsave sfprint sfpref
sfhelp sfdebugger sfexplr sfroot sfclipboard sfgco
convertToChart convertToSTT exportAsStruct
disableInstrumentation exportToVersion exportAsClass`

مدل ساختار است و فیلدهای States و Depths و Transitions آن
جدول گذار را نگه می‌دارد تا تبدیل و exportAsStruct و پیمایش
جدول روی همان ساختار کار کنند (نام این فیلدها حدس است، D8).

## نام‌های ردشده (۱۲)

`sfNew stateFlow sfRoot sfLib sfPrint sfSave sfOpen sfClose
convertToStt exportasstruct sfPref sfGco`
— نام مستند نیستند (صورت درستشان حروف کوچک/بزرگ دیگری دارد) و
ساخته نشدند؛ در گارد پین شده‌اند.

## انحراف‌ها D1 تا D8

- D1: سازنده‌های کلاس فضای‌نامی Stateflow API
  (`Stateflow.State(parent)` و مانندشان) و درخت اشیای نمودار
  نیست؛ فقط نام‌های سطح‌بالا هستند.
- D2: بازکننده‌های گرافیکی sflib و stateflow و sfhelp و
  sfdebugger و sfexplr پنجره‌ای باز نمی‌کنند و برخلاف سند
  (بی‌خروجی) ساختار توصیفی برمی‌گردانند.
- D3: sfnew مدل سیمولینک واقعی نمی‌سازد و برخلاف سند
  (بی‌خروجی) ساختار مدل برمی‌گرداند؛ sfopen و sfclose و
  sfsave نیز فایلی باز و بسته و ذخیره نمی‌کنند.
- D4: صورت مستند convertToChart و convertToSTT و
  exportAsStruct تابع شیء است (`table.convertToChart()`)؛
  dispatch متدی روی شیء نیست و تبدیل بلوکی در مدل نمی‌سازد.
- D5: پیشوند فضای‌نامی `Stateflow.` در exportToVersion و
  exportAsClass حل نمی‌شود؛ نام‌ها تخت‌اند و فایل صادرشده‌ای
  هم نوشته نمی‌شود.
- D6: sfpref بی‌آرگومان در سند همهٔ ترجیح‌ها را نمایش می‌دهد
  و خروجی ندارد؛ اینجا ساختار ترجیح‌ها برمی‌گردد و ماندگاری
  میان نشست‌ها نیست (فقط سه ترجیح مستند نمونه‌ها شناخته است).
- D7: معنای اجرای نمودار نیست: عملگرهای زبان کنش و زمانی
  (`after` و `tick` و `in` و `send` و مانندشان) و شبیه‌سازی
  ماشین حالت در موتور سیمولینک اجرا نمی‌شوند؛ جدول گذار فقط
  داده است.
- D8: صادقانه: مدل و ریشه و کلیپ‌برد و کار چاپ ساختارهای
  بی‌جان‌اند؛ نام فیلدهای ساختار مدل (States و Depths و
  Transitions و IsOpen و IsSaved و Instrumentation و
  SFClass) و مقدارهای exportAsStruct بیرون از فیلدهای مستند
  (rowText رشتهٔ ساده به‌جای سلول تودرتوی مثال رسمی،
  isDefaultTransitionOwner فقط برای نخستین ردیف عمق ۱،
  sfObjectInfo و aslInfo و decompositionInfo تهی) حدس‌اند؛
  sfprint فرمت pdf را هم می‌پذیرد هرچند فهرست قدیمی سند آن را
  ندارد؛ پیش‌فرض PatternWizardCustomDir تهی گذاشته شد؛ و
  تولید کد برای نمودار نیست.
