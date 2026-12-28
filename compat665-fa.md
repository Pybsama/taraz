# گام ۶۶۵ — سازگاری SimEvents: نقص‌های D1 تا D8 گام ۶۶۲

شاهد نخست: نگهبان `test_compat665.py` با ۲۴ آزمون سبز است
(۱۶ گذر و ۸ شکست موردانتظار سنجاق، یکی برای هر نقص) و مثال
راهنمای هر ۲۶ override و ۶ نام تازه اجرا و سبز شد. سبد فاز
`test_fuzz662.py` خط `cases=36 elements=2507 mismatches=0`
را عیناً مانند گام ۶۶۲ داد و مثال‌های مستند و نام‌های ردشدهٔ
آن نیز سبز ماند؛ سنجاق‌های D2 و D5 آن اکنون می‌گذرند
(unexpected success) و باید برداشته شوند، و سنجاق‌های D1 و
D4 و D6 و D7 صورت نامستند دارند و تا اصلاح صورتشان در همان
فایل سنجاق می‌مانند (جزئیات در پایان). نگهبان‌های مجاور
`test_compat661.py` و `test_fuzz658.py` نیز سبزند (۳۹ آزمون،
۱۱ سنجاق، `mismatches=0`). بیست‌وشش override و شش نام تازهٔ
مستند سیمولینک (`new_system` و `add_block` و `add_line` و
`set_param` و `get_param` و `close_system`، هر شش پیش از
ساخت با مفسر غایب وارسی شدند) در `ext_compat665.py` ثبت شد؛
این لاین دقیقاً ۶ نام افزود و شمار جاری builtin هنگام شمارش
۵۲۶۴ است (لاین‌های موازی شمار کل را جابه‌جا می‌کنند).
`mr.py` و `ext_fuzz662.py` و `test_fuzz662.py` دست نخورد و
وابستگی تازه‌ای افزوده نشد. حکم: D1 تا D8 همگی نیمه‌بسته‌اند؛
هیچ‌یک بستهٔ کامل نیست و در هر یک ماندهٔ سنجاق صریح است.

## حکم هر نقص

### D1 — dispatch متدی obj.method: نیمه‌بسته

صورت مستند روی نمونهٔ زیرکلاس
`matlab.DiscreteEventSystem` برای هر ۲۴ متد خدمتی
(`entityType` و چهار `queue*` و نه `event*` و شش `cancel*` و
`resourceType` و `resourceSpecification` و دو `init*Array`) و
کنش‌های پیش‌فرض کار می‌کند و صورت تابعی `entry(obj,...)` نیز
dispatch می‌شود. شاهد نگهبان: زیرکلاس شکل مثال رسمی
CustomEntityStorageBlock با `Capacity=1` و `Delay=4`،
`t=o.makeType()` اندازهٔ `[2 3]` و پیچیدگی ۱ داد و
`CarEntry` رویداد فرستادن با `delay=4` و
`location.index=1` برگرداند. ماندهٔ سنجاق: `step` و
`stepImpl` و درگاه‌های سیگنال `matlab.System` نیست و سطح
دسترسی متدهای خدمتی از بیرون کلاس وارسی نشده است.

### D2 — simevents بی‌خروجی: نیمه‌بسته

`simevents` طبق سند کتابخانهٔ اصلی را باز می‌کند و خروجی
ندارد؛ اینک درخواست خروجی خطاست و فراخوانی برهنه بی‌صدا
می‌گذرد. شاهد: `lib=simevents();` خطا داد و `simevents;`
گذشت. ماندهٔ سنجاق: پنجرهٔ گرافیکی کتابخانه باز نمی‌شود.

### D3 — وارسی datatype: نیمه‌بسته

سند می‌گوید datatype باید نوع داخلی یا شیء باس باشد و مثال
رسمی `entityType('type2','mybus')` را بی‌تعریف باس در همان
قطعه نشان می‌دهد؛ پس وارسی باس در کامپایل مدل است، نه هنگام
ساخت ساختار. اینک datatype باید شناسهٔ معتبر باشد
(`'double!'` و `'123abc'` خطا می‌دهند) و نام باس مانند
`mybus` پذیرفته می‌شود. ماندهٔ سنجاق: نام بیگانهٔ
`noSuchBusObject665` هنگام ساخت هنوز پذیرفته می‌شود؛ بستن
کامل آن مثال مستند `mybus` در فازینگ ۶۶۲ را می‌شکند.

### D4 — بلاک‌های SimEvents: نیمه‌بسته

مدل برنامه‌نویسی سیمولینک ساخته شد: `new_system` و
`add_block` و `add_line` و `set_param` و `get_param` و
`close_system` و `sim`، برای هشت بلاک Entity Generator و
Queue و Entity Server و Entity Terminator و Resource Pool و
Resource Acquirer و Resource Releaser و MATLAB
Discrete-Event System، با پیش‌فرض‌های مستند (`Period=1` و
تولید در آغاز شبیه‌سازی و `EntityPriority=300` برای مولد،
`Capacity=1` و `ServiceTimeValue=1.0` برای سرور،
`Capacity=25` و `QueueType=FIFO` برای صف). مسیر کتابخانهٔ
رسمی `sldelib/...` است و `simevents/...` نیز نام مستعار
پذیرفته می‌شود؛ افزودن به مدل ناساخته و پارامتر ناشناخته
خطاست و `add_block` handle عددی برمی‌گرداند. ماندهٔ سنجاق:
بلاک‌های دیگر (مانند Entity Replicator) و ذخیرهٔ مدل و GUI
نیست.

### D5 — ابعاد ارثی ‎-1: نیمه‌بسته

`entityType('x','double',-1)` و بردار آمیختهٔ `[2 -1]`
پذیرفته و نگه داشته می‌شود و `-2` و `0` خطاست. شاهد
نگهبان: اندازه‌ها عیناً `-1` و `[2 -1]` ماند. سند
`entityType` خود ‎-1 را نمی‌گوید؛ قرارداد بعد ارثی سیمولینک
‎-1 است و از همین رو حکم نیمه‌بسته است. ماندهٔ سنجاق: ‎-1 در
موتور به اندازهٔ درگاه متصل حل نمی‌شود.

### D6 — خود کلاس matlab.DiscreteEventSystem: نیمه‌بسته

کلاس با ابرکلاس `matlab.System` هست، handle است و ارث‌بری
`classdef X < matlab.DiscreteEventSystem` و `isa` و
`isobject` و `superclasses` و `methods` درست پاسخ می‌دهند؛
شاهد: ابرکلاس‌ها به ترتیب `matlab.DiscreteEventSystem` و
`matlab.System` و `handle` و هر هشت کنش و متدهای خدمتی در
فهرست متدها هستند و `matlab.DiscreteEventSystem()` شیء
می‌سازد. ماندهٔ سنجاق: API کامل `matlab.System` و صورت
`properties (Nontunable)` مثال رسمی نیست.

### D7 — کنش‌های رویداد: نیمه‌بسته

موتور کنش‌های `setupEvents` و `generate` و `entry` و `exit`
و `timer` و `iterate` و `destroy` و `blocked` و
`testEntry` و `modified` و `resourceAcquired` و
`resourceReleased` را با حرکت موجودیت صدا می‌زند، از جمله
صورت نام‌دار نوع موجودیت مانند `CarEntry`، و موجودیت با
فیلدهای مستند `sys.id` و `sys.priority` و `data` و مبدأ با
`type` و `index` می‌رسد. شاهدها: ذخیرهٔ ظرفیت ۱ و تأخیر ۴
با دورهٔ ۱ تا زمان ۹ دقیقاً ۳ ورود و ۲ خروج و ۲ نابودی داد؛
`setupEvents` با برچسب‌های Adam و Eve و تایمر لغوشده فقط
تایمرهای نگه‌داشته‌شده در ۲٫۰ و ۲٫۳ آتش شدند؛ پیمایش صف
اولویت با کلید Diameter ترتیب ۱ و ۲ و ۳ با موقعیت‌های ۱ و ۲
و ۳ داد؛ دروازهٔ `testEntry` با `eventTestEntry` ورودها را
به ۰ و ۲ و ۴ محدود کرد. ماندهٔ سنجاق: درگاه سیگنال و
فراخوانی تابع سیمولینک و `modified` از Entity Find نیست.

### D8 — موتور رویداد گسسته: نیمه‌بسته

ذخیره و رویداد و مشخصه دیگر ساختار بی‌جان نیستند: تقویم
رویداد بر `(time,priority)`، ذخیره‌های FIFO و LIFO و
Priority و SysPriority با ظرفیت و انسداد و ازسرگیری پس از
خالی‌شدن، تولید و فرستادن و نابودی و تایمر و پیمایش و
بازآزمایی ورود، گرفتن و رهاکردن منبع از استخر (رهاکردن بیش
از گرفته‌شده همه را رها می‌کند، طبق سند)، لغوها، و کد اکشن
بلاک‌ها (`GenerateAction` و `IntergenerationTimeAction` با
`dt` و مانندشان) اجرا می‌شود. شاهد مستقل: صف D/D/1 با ورود
هر ۲ و خدمت ۳ تا زمان ۱۲ خروج‌های ۳ و ۶ و ۹ و ۱۲ را در
پایتون خالص بازحساب کرد و موتور همان ۴ خروج و ۷ ورود داد؛
ترتیب خروج LIFO شناسه‌های ۱ و ۳ و ۵ در ۲٫۵ و ۵ و ۷٫۵ شد؛
استخر منبع ۱ با خدمت ۲ گرفتن‌ها را به ۰ و ۲ و ۴ و ۶ و
نابودی‌ها را به ۳ رساند. فیلد مستند `location` با `type` و
`index` به رویداد افزوده شد و `locationType` و
`locationIndex` گام ۶۶۲ برای سازگاری ماند؛ `capacity` طبق
سند double مثبت یا Inf است و موتور کف آن را می‌گیرد.
ماندهٔ سنجاق: اولویت پیش‌فرض `eventIterate` دوآرگومانی در
سند نیست و تهی ماند، فیلدهای آماری خروجی `sim` و نام‌های
پارامتر منبع حدس‌اند، پیش‌دستی سرور و تولید کد برای بلاک
MATLAB Discrete-Event System نیست.

## سنجاق‌های test_fuzz662.py برای هماهنگ‌کننده

این لاین آن فایل را ویرایش نکرد. سبد فاز و مثال‌های مستند و
نام‌های ردشده سبزند (`cases=36 elements=2507
mismatches=0`) و فقط سنجاق‌ها تعیین تکلیف می‌خواهند:

- D1 (`test_d1_obj_method_dispatch`): صورتش نامستند است؛
  `obj=struct()` نمونهٔ زیرکلاس نیست. اصلاح: زیرکلاس
  `matlab.DiscreteEventSystem` بساز و `o.entityType('Car')`
  را بسنج؛ آنگاه می‌گذرد و سنجاق برداشته شود.
- D2 (`test_d2_simevents_opens_library_no_output`): اکنون
  می‌گذرد (unexpected success)؛ سنجاق برداشته شود.
- D3 (`test_d3_unknown_datatype_rejected`): سنجاق بماند؛
  بستنش مثال مستند `entityType('type2','mybus')` در
  `test_documented_examples` را می‌شکند، چون وارسی باس در
  کامپایل مدل است نه هنگام ساخت.
- D4 (`test_d4_simevents_blocks`): صورتش ناقص است؛ مدل `m`
  ساخته نشده و مسیر رسمی `sldelib/Entity Generator` است
  (`simevents/...` اینجا نام مستعار پذیرفته می‌شود). اصلاح:
  نخست `new_system('m')`، آنگاه `add_block` handle عددی
  متناهی برمی‌گرداند و سنجاق برداشته شود.
- D5 (`test_d5_entitytype_inherited_dimensions`): اکنون
  می‌گذرد (unexpected success)؛ سنجاق برداشته شود.
- D6 (`test_d6_discrete_event_system_class`): صورتش
  نامستند است؛ مقدار کلاس عدد متناهی نیست. اصلاح:
  `o=matlab.DiscreteEventSystem(); s=isa(o,
  'matlab.DiscreteEventSystem');` آنگاه می‌گذرد و سنجاق
  برداشته شود.
- D7 (`test_d7_event_action_callbacks`): صورتش نامستند
  است؛ آرگومان نخست `entry` باید نمونهٔ زیرکلاس باشد نه
  ساختار. اصلاح: نمونهٔ زیرکلاس بساز و
  `[e,ev]=o.entry(1,ent,src)` را بسنج؛ آنگاه می‌گذرد و
  سنجاق برداشته شود.

## فایل‌ها

- `ext_compat665.py` — ساخته شد: ۲۶ override و ۶ نام تازه،
  کلاس `matlab.DiscreteEventSystem` و موتور رویداد گسسته.
- `test_compat665.py` — ساخته شد: نگهبان ۲۴ آزمونی
  (۱۶ گذر و ۸ سنجاق).
- `compat665-fa.md` — همین گزارش.
- هیچ فایل دیگری ویرایش نشد و commit یا push انجام نشد؛
  یکپارچه‌سازی و اصلاح سنجاق‌های فازینگ ۶۶۲ با هماهنگ‌کننده
  است.

منابع (صفحه‌های رسمی MathWorks، خوانده‌شده در ۲۰۲۶-۱۲-۲۷):
کلاس و متدها
https://uk.mathworks.com/help/simevents/ref/matlab.discreteeventsystem-class.html
و entityType
https://uk.mathworks.com/help/simevents/ref/matlab.discreteeventsystem.entitytype.html
و entry
https://uk.mathworks.com/help/simevents/ref/matlab.discreteeventsystem.entry.html
و testEntry
https://uk.mathworks.com/help/simevents/ref/matlab.discreteeventsystem.testentry.html
و iterate
https://uk.mathworks.com/help/simevents/ref/matlab.discreteeventsystem.iterate.html
و generate
https://uk.mathworks.com/help/simevents/ref/matlab.discreteeventsystem.generate.html
و setupEvents
https://uk.mathworks.com/help/simevents/ref/matlab.discreteeventsystem.setupevents.html
و queueFIFO
https://uk.mathworks.com/help/simevents/ref/matlab.discreteeventsystem.queuefifo.html
و eventIterate
https://uk.mathworks.com/help/simevents/ref/matlab.discreteeventsystem.eventiterate.html
و simevents
https://uk.mathworks.com/help/simevents/ref/simevents.html
و Entity Generator
https://se.mathworks.com/help/releases/R2022b/simevents/ref/entitygenerator.html
و Entity Server
https://in.mathworks.com:443/help/releases/R2026b/simevents/ref/entityserver.html
و Queue
https://in.mathworks.com/help/simevents/ref/queue.html
و resourceSpecification
https://it.mathworks.com/help/simevents/ref/matlab.discreteeventsystem.resourcespecification.html
و مدل‌سازی برنامه‌نویسی
https://www.mathworks.com/help/releases/R2023b/simulink/ug/approach-modeling-programmatically.html
