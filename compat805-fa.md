# گام ۸۰۵ — سازگاری Embedded Coder (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz802-fa.md در
ext_compat805.py رسیدگی شد: ۱۴ نام تازهٔ مستند رسمی
MathWorks (getFunction و setFunction و removeSignal و
setSignal و setState و getDataStore و setDataStore و
getInport و getOutport و getModelParameter و
getDataDefault و getFunctionDefault و
setFunctionDefault و getDeploymentType، هر چهارده همان
نام‌های سادهٔ مستند ساخته‌نشدهٔ کاتالوگ گام ۸۰۲ و
مستندبودنشان در فهرست توابع رسمی MathWorks برای
Embedded Coder دوباره وریفای شد؛ غیبت هر ۱۴ پیش از
ساخت در برابر mr.BUILTINS با جمع کل ۶۴۱۶ راستی‌آزمایی
شد و جمع با لاین‌های موازی در حرکت است؛ افزودهٔ این
فایل دقیقاً ۱۴ است) و ۸ override (هر ۸ نام گام ۸۰۲)؛
ثبت با glob خودکار ext_compat* پس از ext_fuzz802،
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد. سبد
فازینگ گام ۸۰۲ عیناً حفظ شد و در بازاجرا ۲۷۰ کیس و
۲۰٬۷۹۰ عنصر و ناهمخوانی ۰ داد؛ فقط رفتار واقعیِ
قابل‌سنجش و میدان‌های صادقانه افزوده شد. هیچ کد
واقعی‌ای ساخته یا بسته‌بندی یا اجرا نشد و هیچ موفقیتی
جعل نشد: Built و Generated و Packaged و Compiled و
Linked و Rebuilt و NumLibraries و NumFiles و
NumProducts و Added و Removed و NumSignals و Known و
ValueLength و Applied و Stored همیشه صفرند و هیچ کد
واقعی‌ای ساخته یا تولید یا بسته‌بندی یا کامپایل یا
پیوند یا بازساخته نمی‌شود، هیچ کتابخانه‌ای ساخته
نمی‌شود و هیچ سیگنالی به نگاشت کد افزوده یا از آن حذف
و هیچ پیکربندی‌ای خوانده یا نشانده نمی‌شود.

D1 نیمه‌بسته: هر ۸ نام گام ۸۰۲ میدان Message علت
انجام‌نشدن و متن‌های واقعی یا وجود واقعی روی دیسک
دارند (ModelFileExists و PathExists و PackType و
FileName و BuildMethod و BuildVariant و IsNumericPort
و Property و IsDocumentedProperty) و خواننده‌های تازه
نیز Property واقعی و IsDocumentedProperty دارند و
getDeploymentType نوع استقرار پیش‌فرض مستند را به
صورت متن واقعی دارد
(DocumentedDefaultDeploymentType برابر Automatic)؛
تک‌خروجی‌ها همچنان ساختارند نه مقدار واقعی پیکربندی و
Known و ValueLength صفر ماندند و سنجاق ماند. D2
نیمه‌بسته: slbuild وجود واقعی فایل مدل ‎.slx یا ‎.mdl
روی دیسک را می‌سنجد (ModelFileExists)؛ هیچ کد
واقعی‌ای ساخته یا تولید نمی‌شود و Built و Generated
صفر ماندند و سنجاق ماند. D3 نیمه‌بسته: packNGo وجود
واقعی مسیر روی دیسک و متن واقعی گزینه‌های packType و
fileName را دارد؛ هیچ ZIP واقعی‌ای از کد ساخته‌شده
نوشته نمی‌شود و Packaged و NumFiles صفر ماندند و
سنجاق ماند. D4 نیمه‌بسته: codebuild وجود واقعی مسیر
و متن واقعی گزینه‌های BuildMethod و BuildVariant را
دارد؛ هیچ کد واقعی‌ای کامپایل یا پیوند داده نمی‌شود و
Compiled و Linked و NumProducts صفر ماندند و سنجاق
ماند. D5 نیمه‌بسته: rtwrebuild وجود واقعی فایل مدل
را می‌سنجد؛ هیچ کد ساخته‌شدهٔ واقعی‌ای بازساخته
نمی‌شود و Rebuilt و Built صفر ماندند و سنجاق ماند.
D6 نیمه‌بسته: rtw_precompile_libs وجود واقعی فایل
مدل را می‌سنجد؛ هیچ کتابخانهٔ واقعی‌ای ساخته نمی‌شود
و Built و NumLibraries صفر ماندند و سنجاق ماند. D7
نیمه‌بسته: addSignal و removeSignal تازه گونهٔ واقعی
دستهٔ درگاه را می‌سنجند (IsNumericPort و
IsTextPort)؛ هیچ سیگنالی به نگاشت کد واقعی افزوده یا
از آن حذف نمی‌شود و Added و Removed و NumSignals
صفر ماندند و سنجاق ماند. D8 نیمه‌بسته: هر چهارده نام
سادهٔ مستند مانده ساخته شد و getDeploymentType
پیش‌فرض مستند Automatic را به صورت متن واقعی دارد
(بی‌ادعای شناخت نوع استقرار مدل) و getState
میدان‌های Message و Property و
IsDocumentedProperty را دارد؛ هیچ پیکربندی واقعی‌ای
خوانده یا نشانده نمی‌شود (Known و ValueLength و
Applied و Stored صفرند و نشاندن و سپس خواندن چیزی را
نگه نمی‌دارد) و سنجاق ماند؛ setDeploymentType و
setInport و setOutport و setModelParameter و
setDataDefault مستند همچنان ساخته نشده‌اند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: قرارداد
آرگومان هر چهارده نام تازه (در مستندات رسمی روش‌های
شیء نگاشت کد coder.mapping.api.CodeMapping با
آرگومان نخست شیء نگاشت؛ این‌جا متن یا عدد یا ساختار
دارای Name و شیء نقطه‌داری شبیه‌سازی نشد)، الزام
دست‌کم یک جفت نام-مقدار در نشاننده‌ها، فهرست
ویژگی‌های مستند IsDocumentedProperty، و میدان‌های
شبیه‌سازی Message و ModelFileExists و PathExists و
PackType و FileName و BuildMethod و BuildVariant و
IsNumericPort و IsTextPort و Property و
IsDocumentedProperty و
DocumentedDefaultDeploymentType و Applied و Stored و
Removed. هیچ معنای ساختگی تمام‌بسته اعلام نشد و هیچ D
تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند.

هیچ پین test_fuzz802 برداشته نشد (هر ۸ پین D1 تا D8
ماند، چون هیچ‌یک موفقیت غیرمنتظره نداد)؛ آن نگهبان
همچنان ۱۳ تست دارد. فازینگ خود گام: ۱۸۰ کیس و ۳۷٬۰۸۰
عنصر، ناهمخوانی ۰، سه بذر ۸۰۵ و ۱۸۰۵ و ۲۸۰۵، در برابر
مرجع مستقل وجود واقعی فایل مدل و مسیر و متن گزینه‌ها و
گونهٔ دستهٔ درگاه و ویژگی مستند و پیش‌فرض مستند
Automatic و چک‌سام و صفرهای Built و Packaged و
Compiled و Added و Removed و Known و Applied؛ بازاجرای
سبد ۸۰۲: ۲۷۰ کیس و ۲۰٬۷۹۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat805: ۲۱ تست (۱۳ سبز و ۸ سنجاق مانده:
شکل تک‌خروجی، ساخت واقعی، ZIP بسته‌بندی، کامپایل و
پیوند، بازساخت، پیش‌کامپایل کتابخانه، نگاشت سیگنال،
ثبت پیکربندی) و test_fuzz802: ۱۳ تست (۵ سبز و ۸
سنجاق)؛ مجموع هر دو ۳۴ تست با ۱۸ سبز و ۱۶ سنجاق.
