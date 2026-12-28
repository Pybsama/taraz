# گام ۶۷۳ — سازگاری سیمولینک: نقص‌های D1 تا D8 گام ۶۷۰

شاهد نخست: نگهبان `test_compat673.py` با ۲۵ آزمون سبز است
(۱۷ گذر و ۸ شکست موردانتظار سنجاق، یکی برای هر نقص) و مثال
راهنمای هر ۲۹ override و ۶ نام تازه اجرا و سبز شد. سبد فاز
`test_fuzz670.py` خط `cases=36 elements=2742 mismatches=0`
را عیناً مانند گام ۶۷۰ داد؛ سنجاق‌های D2 تا D7 آن (۶ سنجاق)
اکنون قرارداد مستند را می‌گذرانند و برداشته شدند و سنجاق D1
ماند. نگهبان‌های مجاور `test_compat665.py` و
`test_fuzz662.py` و `test_compat669.py` و `test_fuzz666.py`
نیز سبزند (۷۳ آزمون، ۱۹ سنجاق، هر دو فاز `mismatches=0`).
بیست‌ونه override و شش نام تازهٔ مستند مجموعهٔ پیکربندی
(`getActiveConfigSet` و `getConfigSet` و `getConfigSets` و
`attachConfigSet` و `detachConfigSet` و
`setActiveConfigSet`، هر شش پیش از ساخت با مفسر غایب وارسی
شدند) و شیء `Simulink.ConfigSet` در `ext_compat673.py` ثبت
شد؛ این لاین دقیقاً ۶ نام افزود (شمار جاری builtin هنگام
شمارش ۵۳۲۱ بود و لاین موازی گام ۶۷۴ جمع را جابه‌جا می‌کند).
`mr.py` و `ext_fuzz670.py` و `ext_compat665.py` دست نخورد و
وابستگی تازه‌ای افزوده نشد. حکم: D1 تا D8 همگی نیمه‌بسته‌اند؛
هیچ‌یک بستهٔ کامل نیست و در هر یک ماندهٔ سنجاق صریح است.
هشدار عملی: `save_system` اینک فایل واقعی می‌نویسد و اجرای
فازینگ ۶۷۰ در پوشهٔ جاری ۳۷ فایل `.slx` می‌سازد؛ `.gitignore`
هنوز `*.slx` ندارد و افزودنش با هماهنگ‌کننده است.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
`save_system(sys,Name,Value)` و `newsys=[]` و گزینه‌های
AllowPrompt و ErrorIfShadowed و ExportToXML و
SaveDirtyReferencedModels
(https://se.mathworks.com/help/releases/R2022b/simulink/slref/save_system.html)؛
`close_system(sys,saveflag)` و `close_system(sys,newsys)` و
خطای بستن مدل تغییرکردهٔ جاری
(https://se.mathworks.com/help/releases/R2022b/simulink/slref/close_system.html)؛
قیدهای `find_system` چون SearchUnderMasks و
SearchInsideLibraryLinks و MatchFilter
(https://in.mathworks.com/help/simulink/slref/find_system.html)؛
صورت پارامتر-مقدار `replace_block` و مثال Amplitude
(https://se.mathworks.com/help/simulink/slref/replace_block.html)؛
گردش‌کار مجموعهٔ پیکربندی با `getActiveConfigSet` و
`copy` و `attachConfigSet` و `setActiveConfigSet` و نام
پیش‌فرض Configuration
(https://in.mathworks.com/help/simulink/ug/configuration-set-api.html)؛
`new_system(name,"Library")` و `new_system(name,"Subsystem")`
و نام‌های untitled و untitled1 و ممنوعیت نام simulink
(https://in.mathworks.com/help/simulink/slref/new_system.html)؛
`get_param(0,'CurrentSystem')`
(https://in.mathworks.com/help/simulink/slref/get_param.html)؛
پیش‌فرض Gain برابر `'1'` و InitialCondition اینتگراتور
`'0'` (https://www.mathworks.com/help/simulink/slref/gain.html).

## حکم هر نقص

### D1 — بارگذاری از فایل: نیمه‌بسته

`save_system` فایل واقعی روی دیسک می‌نویسد و `load_system` و
`open_system` و `getSimulinkBlockHandle(path,true)` مدل را پس
از `bdclose` از همان فایل بازمی‌خوانند: بلاک و خط و پارامتر
مدل و پارامتر افزوده و نوع مدل و مجموعه‌های پیکربندی.
شاهد نگهبان: مدل با ۲ بلاک و ۱ خط و MyParam و StopTime=42
ذخیره و بسته و بارگذاری شد و هر چهار شمار و مقدار عیناً
برگشت و `bdIsDirty` صفر بود. ماندهٔ سنجاق: قالب فایل JSON
تراز است نه SLX زیپ/XML متلب و `load_system('simulink')`
کتابخانهٔ سیمولینک را نمی‌یابد؛ سنجاق D1 فازینگ ۶۷۰ ماند.

### D2 — پنجره و خروجی: نیمه‌بسته

`simulink` و `start_simulink` و `open_system` و `bdclose` و
`delete_block` و `add_param` و `delete_param` طبق سند
بی‌خروجی‌اند و درخواست خروجی از هر هفت خطاست؛ سنجاق D2
فازینگ ۶۷۰ برداشته شد. ماندهٔ سنجاق: پنجره‌ای باز نمی‌شود و
`delete_line` و `addterms` و `hilite_system` هنوز شمار یا
ساختار برمی‌گردانند، چون سبد فازینگ ۶۷۰ آن خروجی‌ها را
می‌خواهد و دست‌نخورده ماندن آن قانون این گام بود.

### D3 — ذخیره: نیمه‌بسته

فایل نوشته می‌شود و گزینه‌های مستند `save_system` و
`close_system` (AllowPrompt و BreakAllLinks و
ErrorIfShadowed و SaveDirtyReferencedModels و
SaveModelWorkspace و OverwriteIfChangedOnDisk و
closeReferencedModels) و صورت `newsys=[]` و
`close_system(sys,0/1)` و `close_system(sys,newsys)` کار
می‌کند و بستن بی‌آرگومان مدل جاری تغییرکرده خطاست؛ سنجاق D3
فازینگ برداشته شد. شاهد: `save_system(m,'max',
'ErrorIfShadowed',true)` مانند مثال رسمی خطا داد.
ماندهٔ سنجاق: `ExportToXML` خطای صادقانه می‌دهد و قالب فایل
متلب نیست.

### D4 — سلسله‌مراتب: نیمه‌بسته

`new_system(name,'Library'/'Subsystem'/'Model')` نوع مدل را
می‌نشاند و `bdIsLibrary` و `bdIsSubsystem` آن را می‌خوانند و
نام بی‌آرگومان untitled و untitled1 است. بلاک SubSystem
فرزند و خط درونی می‌گیرد و مسیر تودرتوی model/sub/block در
`add_block` و `add_line` و `get_param` و `set_param` و
`find_system` (با SearchDepth) و `getfullname` و
`getSimulinkBlockHandle` و `delete_block` و `open_system` و
`gcb` حل می‌شود و `getfullname` روی handle خط مسیر سیستم
دربرگیرنده را می‌دهد؛ سنجاق D4 فازینگ برداشته شد.
`new_system(name,'Model',subsys)` مدل را از زیرسیستم
می‌سازد. ماندهٔ سنجاق: پیوند کتابخانه و ماسک و قالب دقیق
مسیر خط و درگاه و حاشیه در `find_system` نیست.

### D5 — پارامتر و جست‌وجو: نیمه‌بسته

`set_param` روی پارامتر افزوده‌شده با `add_param` کار می‌کند
(سنجاق D5 فازینگ برداشته شد) و قیدهای SearchUnderMasks و
LookUnderMasks و FollowLinks و SearchInsideLibraryLinks با
وارسی مقدار پذیرفته می‌شوند و MatchFilter با دستهٔ تابع
کاربر واقعاً پالایش می‌کند (شاهد نگهبان: پالایهٔ
`@(h) h==ha` از ۲ بلاک یکی را برگرداند). چون ماسک و پیوندی
در مدل نیست، سه قید نخست اثر مشاهده‌پذیری ندارند و این
صادقانه ثبت است. ماندهٔ سنجاق: `Simulink.match.*` نیست.

### D6 — سیستم و بلاک جاری: نیمه‌بسته

`new_system` مدل تازه و `add_block` مدل و بلاک افزوده‌شده را
جاری می‌کند و `get_param(0,'CurrentSystem')` و
`set_param(0,'CurrentSystem',sys)` هست؛ سنجاق D6 فازینگ
برداشته شد و معنای بارگذاری دوم فازینگ (جاری نمی‌کند) با
نشاندن مدل بارگذاری‌شده در مجموعهٔ بازها حفظ شد.
ماندهٔ سنجاق: گزینش ویرایشگر و پارامتر ریشهٔ CurrentBlock
نیست.

### D7 — جایگزینی و درگاه: نیمه‌بسته

`replace_block` صورت پارامتر-مقدار
(`replace_block(sys,'Gain','2','Sin','noprompt')`) و قید
BlockType و SearchDepth را دارد و نوع‌های داخلی Gain و
Integrator و Constant و Sum و Product و TransferFcn و Math
و Sin و Inport و Outport و Scope و SubSystem و Terminator
و Ground با `add_block('built-in/...')` و مسیر کتابخانه‌ای
چون `simulink/Math Operations/Sum` ساخته می‌شوند؛ سنجاق D7
فازینگ (Integrator به Gain) برداشته شد. `addterms` شمار
درگاه نوع‌های داخلی را می‌شناسد (شاهد: Constant و Gain و
Scope با یک خط، دقیقاً ۲ افزوده). ماندهٔ سنجاق: بی
`'noprompt'` دیالوگ انتخاب نیست و خطاست.

### D8 — صادقانه و پیکربندی: نیمه‌بسته

`bdIsDirty` پس از نخستین بارگذاری یا بازکردن یا ذخیره، تغییر
`add_block` و `add_line` و `set_param` را می‌بیند و
`get_param(model,'Dirty')` و `'FileName'` هست و خروجی‌های
`bdIsLoaded` و `bdIsDirty` و `bdIsLibrary` و
`bdIsSubsystem` و `isSimulinkStarted` منطقی‌اند. مجموعهٔ
پیکربندی با شش نام تازه و شیء `Simulink.ConfigSet` و
گردش‌کار رسمی کپی و پیوست و فعال‌سازی کار می‌کند و StopTime
مدل از مجموعهٔ فعال می‌آید و جدا کردن مجموعهٔ فعال خطاست و
`attachConfigSet` با allowRename نام را شماره‌دار می‌کند.
ماندهٔ سنجاق: آلودگی مرحلهٔ ساخت پیش از نخستین بارگذاری
مدل نشده است (سبد فازینگ ۶۷۰ پس از ساخت و بارگذاری صفر
می‌خواهد) و مجموعهٔ کامل پارامترهای پیکربندی و
ConfigSetRef و موتور شبیه‌سازی سیمولینک نیست و رجیستری مدل
همچنان از closure گام‌های ۶۶۵ و ۶۷۰ خوانده می‌شود.
