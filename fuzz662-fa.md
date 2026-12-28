# گام ۶۶۲ — هستهٔ SimEvents (لاین ۲)

## شاهد

نامزد نخست فهرست لاین همین جعبه بود و دست‌کم ۲۰ نام مستند
غایب داشت، پس به نامزد بعدی نرفتیم: SimEvents بیشتر کتابخانهٔ
بلاک سیمولینک است، اما هستهٔ برنامه‌نویسی‌اش کلاس
matlab.DiscreteEventSystem و تابع simevents است و هیچ‌یک از
نام‌های آن در مفسر نبود. در آغاز لاین شمار builtinها ۵۲۰۶ بود
و هر ۲۵ نام زیر پیش از ساخت با مفسر غایب راستی‌آزمایی شد؛
افزودهٔ این فایل دقیقاً ۲۵ است (شمار کل را لاین‌های موازی
جابه‌جا می‌کنند). قراردادها از صفحهٔ رسمی کلاس و صفحهٔ هر نام
در MathWorks خوانده شد: entityType با چهار صورت
(name) و (name,datatype) و (name,datatype,dimensions) و
(name,datatype,dimensions,complexity) که datatype تنها اندازهٔ
۱ و حقیقی می‌دهد و complexity برابر false یا 0 حقیقی و true
یا هر عدد مثبت مختلط است؛ queueFIFO و queueLIFO با
(entityType,capacity) و queuePriority با
(entityType,capacity,key,order) و queueSysPriority با
(entityType,capacity,order) و order از ascending (کوچک‌تر
جلوتر) و descending؛ eventGenerate با
(storageID,tag,delay,priority) و priority صحیح مثبت که
کوچک‌ترش مهم‌تر است (مثال رسمی 3 و seed و 0.5 و 200)؛
eventIterate با (storageID,tag,priority) و مثال رسمی
دوآرگومانی (1,'')؛ eventTimer با (tag,delay)؛ eventForward با
(locationType,locationIndex,delay) و locationType از storage
یا output؛ eventDestroy بی‌آرگومان؛ eventTestEntry با
(storageId)؛ eventAcquireResource و eventReleaseResource با
(resourceSpec,tag)؛ eventReleaseAllResources با (tag)؛
لغوها با شناسهٔ رویداد اصلی: cancelDestroy بی‌آرگومان و
cancelForward با (destinationType,destinationID) و
cancelGenerate و cancelIterate با (storageID,tag) و
cancelTimer و cancelAcquireResource با (tag)؛ resourceType
با (entityType,resourceNames)؛ resourceSpecification با
(resource,amount) که بردار ساختار برمی‌گرداند و چند منبع را
هم می‌گیرد و رهاکردن بیش از گرفته‌شده همه را رها می‌کند؛
initResourceArray و initEventArray آرایهٔ خالی برای الحاق؛
و simevents که کتابخانهٔ اصلی را باز می‌کند. فیلدهای رویداد
type و delay و priority و Storage و tag از صفحهٔ رسمی entry
آمده است. وابستگی تازه‌ای افزوده نشد.

فاز: سه بذر (662662 و 2718 و 42)، هر یک ۱۲ دور، در برابر
مرجع‌های مستقل در `test_fuzz662.py`: ترتیب خروج هر چهار
سیاست صف (FIFO و LIFO و اولویت ویژگی و اولویت سیستمی، با
برش ظرفیت) در پایتون خالص بازحساب و با محاسبهٔ مفسر از روی
مشخصه سنجیده شد، فیلدهای رویداد و ترتیب زمان‌بندی بر
(delay,priority) بازحساب شد، بردار مشخصهٔ منبع و مجموع
مقدارها و قاعدهٔ رهاکردن بیش از گرفته‌شده مستقل حساب شد، و
اندازه و پیچیدگی entityType بازحساب گردید.

نتیجه: `cases=36 elements=2507 mismatches=0`. گارد: ۴ تست
سبز و ۷ expectedFailure (D1 تا D7) و هر ۲۵ مثال راهنما اجرا
شد.

## نام‌های افزوده (۲۵)

`simevents entityType queueFIFO queueLIFO queuePriority
queueSysPriority eventGenerate eventIterate eventTimer
eventForward eventDestroy eventTestEntry eventAcquireResource
eventReleaseResource eventReleaseAllResources cancelDestroy
cancelForward cancelGenerate cancelIterate cancelTimer
cancelAcquireResource resourceType resourceSpecification
initResourceArray initEventArray`

ذخیره و رویداد و مشخصهٔ منبع ساختارند و با الحاق آرایه
می‌سازند: `[initEventArray() eventDestroy()]` و
`[initResourceArray() resourceSpecification('Test1',1)]` و
الحاق چند رویداد و چند مشخصه کار می‌کند. نام نوع موجودیت در
صف و resourceType هم رشته و هم ساختار entityType پذیرفته
می‌شود.

## نام‌های ردشده (۱۲)

`simEvents EntityGenerator queueFifo eventforward canceltimer
resourceSpec initEventsArray eventReleaseAllResource
entityTypes simevent discreteEventSystem queuePriorityQueue`
— نام مستند نیستند و ساخته نشدند؛ در گارد پین شده‌اند.
(Entity Generator بلاک است، نه تابع؛ D4.)

## انحراف‌ها D1 تا D8

- D1: صورت مستند obj.method روی نمونهٔ زیرکلاس
  matlab.DiscreteEventSystem است؛ اینجا نام‌ها builtin
  سطح‌بالا هستند و dispatch متدی روی شیء نیست.
- D2: simevents کتابخانهٔ گرافیکی را باز نمی‌کند و برخلاف
  سند (بی‌خروجی) ساختار توصیفی برمی‌گرداند.
- D3: datatype ناشناختهٔ entityType وارسی نمی‌شود؛ سند
  نوع داخلی یا شیء باس می‌خواهد و نام بیگانه اینجا پذیرفته
  می‌شود.
- D4: بلاک‌های SimEvents (Entity Generator و Queue و
  Entity Server و مانندشان) و افزودنشان به مدل سیمولینک
  ساخته نشده است؛ فقط هستهٔ برنامه‌نویسی هست.
- D5: ابعاد ارثی entityType با ‎-1 (قرارداد matlab.System)
  پذیرفته نمی‌شود؛ dimensions فقط صحیح مثبت است.
- D6: خود کلاس matlab.DiscreteEventSystem و ارث‌بری
  classdef از آن نیست؛ نام فضای‌نامی حل نمی‌شود.
- D7: کنش‌های رویداد entry و exit و generate و iterate و
  timer و setupEvents و مانندشان dispatch نمی‌شوند؛
  موتور رویداد گسسته‌ای نیست که با حرکت موجودیت صدایشان
  بزند.
- D8: صادقانه: ذخیره و رویداد و مشخصه ساختارهای بی‌جان‌اند؛
  برگرداندنشان هیچ زمان‌بندی و جریان موجودیت و گرفتن و
  رهاکردن واقعی منبع و استخر منبعی نمی‌سازد. نام فیلدهای
  ساختارها (جز پنج فیلد مستند رویداد) و رشته‌های type و
  فیلد نشانهٔ SEClass حدس‌اند؛ نوع ارثی entityType تهی
  می‌ماند؛ اولویت پیش‌فرض eventIterate دوآرگومانی در سند
  نیست و تهی گذاشته شد؛ capacity صحیح مثبت یا Inf خواسته
  می‌شود هرچند سند فقط double می‌گوید؛ و تولید کد برای
  بلاک MATLAB Discrete-Event System نیست.
