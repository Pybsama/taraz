# گام ۷۹۷ — سازگاری Simulink PLC Coder (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz794-fa.md در
ext_compat797.py رسیدگی شد: ۲ نام تازهٔ مستند رسمی
MathWorks (plccoderdemos و plcgeneraterunnertb، هر دو
همان نام‌های سادهٔ مستند ساخته‌نشدهٔ کاتالوگ گام ۷۹۴؛
غیبت هر ۲ پیش از ساخت در برابر mr.BUILTINS با جمع کل
۶۳۹۳ راستی‌آزمایی شد و جمع با لاین‌های موازی در حرکت
است؛ افزودهٔ این فایل دقیقاً ۲ است) و ۸ override (هر ۸
نام گام ۷۹۴)؛ ثبت با glob خودکار ext_compat* پس از
ext_fuzz794، mr.py دست نخورد و وابستگی تازه‌ای افزوده
نشد. سبد فازینگ گام ۷۹۴ عیناً حفظ شد و در بازاجرا ۲۷۰
کیس و ۱۷٬۲۸۰ عنصر و ناهمخوانی ۰ داد؛ فقط رفتار واقعیِ
قابل‌سنجش و میدان‌های صادقانه افزوده شد. هیچ موفقیتی
جعل نشد: Generated و NumFiles و Opened و Changed و
Imported و Applied و Loaded و Cleared و NumBlocks و
NumTypes و NumDemos و Stored و StoredTypes همیشه
صفرند و هیچ کد Structured Text یا نردبانی (L5X) ساخته
و هیچ تست‌بنچی ساخته نمی‌شود.

D1 نیمه‌بسته: هر ۸ نام Message علت انجام‌نشدن و وجود
واقعی فایل مدل یا ورودی روی دیسک و مسیرهای
برنامه‌ریزی‌شده و وجود واقعی آن‌ها دارند و
plcimportladder با خروجی چندگانه شکل مستند
‎[mdlName,mdlLib,busScript] را با متن‌های تهی صادقانه
می‌دهد؛ تک‌خروجی‌ها همچنان ساختارند نه cell array نام
فایل‌های plcgeneratecode یا مقدار خوانده‌شدهٔ
plccoderpref یا currentState گزینه و سنجاق ماند. D2
نیمه‌بسته: plcgeneratecode وجود واقعی فایل مدل ریشه و
فایل برنامه‌ریزی‌شدهٔ plcsrc و پوشهٔ آن را می‌سنجد؛
هیچ کد Structured Text یا L5X واقعی ساخته نمی‌شود و
Generated و NumFiles صفر ماندند و سنجاق ماند. D3
نیمه‌بسته: plcopenconfigset ریشهٔ مدل و وجود واقعی
فایل آن را می‌سنجد؛ هیچ پنجرهٔ Configuration
Parameters واقعی‌ای گشوده نمی‌شود و Opened صفر ماند و
سنجاق ماند. D4 نیمه‌بسته: plccoderpref پیش‌فرض
کارخانهٔ مستند را به صورت متن واقعی دارد (DefaultIde
برابر codesys23) و Stored صفر صادقانه است؛ هیچ ترجیحی
نشانده و حالتی نگه داشته نمی‌شود و Changed صفر ماند و
سنجاق ماند. D5 نیمه‌بسته: plcimportladder وجود واقعی
فایل ورودی و پسوند L5X آن (IsL5X) و مدل برنامه‌ریزی‌شده
و وجود واقعی فایل آن را می‌سنجد؛ هیچ فایل L5X واقعی‌ای
خوانده و مدل سیمولینکی ساخته نمی‌شود و Imported صفر
ماند و سنجاق ماند. D6 نیمه‌بسته: plcladderlib نام
کتابخانه را به صورت متن واقعی و plcloadtypes و
plccleartypes میدان StoredTypes صفر صادقانه دارند؛
هیچ کتابخانه‌ای گشوده و هیچ گونه‌ای بار یا پاک
نمی‌شود و Opened و Loaded و Cleared و NumBlocks و
NumTypes صفر ماندند و سنجاق ماند. D7 نیمه‌بسته:
plcladderoption گزینه و مقدار را به صورت متن واقعی
(Option و Value) و وجود واقعی فایل مدل ریشه را دارد؛
هیچ گزینهٔ FastSim یا Animation واقعی‌ای بر مدل
نشانده نمی‌شود و Applied صفر ماند و سنجاق ماند. D8
نیمه‌بسته: دو نام سادهٔ مستند مانده ساخته شد؛ صورت جمع
plcladderoptions نیست و سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: فایل
برنامه‌ریزی‌شده با صورت ‎plcsrc/<base>.exp، متن‌های تهی
خروجی سه‌گانهٔ plcimportladder، قرارداد آرگومان
plcgeneraterunnertb (یک متن سامانه؛ در منابع رسمی فقط
در فهرست See Also دیده شد) و تست‌بنچ برنامه‌ریزی‌شده با
پسوند ‎_tb، قرارداد بی‌آرگومان plccoderdemos، و
میدان‌های شبیه‌سازی Message و ModelFileExists و
PlannedFile و PlannedFileExists و OutputDirExists و
ModelRoot و DefaultIde و Stored و FileExists و IsL5X و
PlannedModel و PlannedModelFileExists و Library و
StoredTypes و Option و Value و NumDemos و
PlannedTestBench و PlannedTestBenchExists. هیچ معنای
ساختگی تمام‌بسته اعلام نشد و هیچ D تمام‌بسته نیست؛ هر
هشت نیمه‌بسته‌اند.

هیچ پین test_fuzz794 برداشته نشد (هر ۸ پین D1 تا D8
ماند، چون هیچ‌یک موفقیت غیرمنتظره نداد؛ پین D8 آن
نگهبان بر صورت جمع plcladderoptions است که همچنان
غایب است)؛ آن نگهبان همچنان ۱۳ تست دارد. فازینگ خود
گام: ۱۸۰ کیس و ۹٬۰۰۰ عنصر، ناهمخوانی ۰، سه بذر ۷۹۷ و
۱۷۹۷ و ۲۷۹۷، در برابر مرجع مستقل مسیر برنامه‌ریزی‌شده
و متن پیش‌فرض plccoderpref و گزینه و مقدار نردبانی و
چک‌سام و صفرهای Generated و NumFiles و Opened و
Imported و Applied؛ بازاجرای سبد ۷۹۴: ۲۷۰ کیس و
۱۷٬۲۸۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat797: ۲۱ تست (۱۳ سبز و ۸ سنجاق مانده:
شکل تک‌خروجی، ساخت واقعی کد، پنجرهٔ پیکربندی، ماندگاری
ترجیح، واردسازی نردبانی، کتابخانه و گونه‌ها، اعمال
گزینهٔ نردبانی، صورت جمع plcladderoptions) و
test_fuzz794: ۱۳ تست (۵ سبز و ۸ سنجاق)؛ مجموع هر دو ۳۴
تست با ۱۸ سبز و ۱۶ سنجاق، و بازاجرای دوم نیز همان
نتیجه را داد.
