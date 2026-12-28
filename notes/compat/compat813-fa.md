# گام ۸۱۳ — سازگاری Requirements Toolbox (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz810-fa.md در
ext_compat813.py نیمه‌بسته شدند: ۸ نام تازهٔ مستند رسمی
MathWorks (createReferences و inspectAttribute و
profiles و removeProfile و saveProfileMapping و
updateAttribute و updateImplementationStatus و
updateVerificationStatus، از شانزده نام سادهٔ مستند
ساخته‌نشدهٔ کاتالوگ گام ۸۱۰؛ غیبت هر شانزده نام پیش
از ساخت در برابر mr.BUILTINS با جمع کل ۶۴۴۹
راستی‌آزمایی شد و جمع با لاین‌های موازی در حرکت است؛
افزودهٔ این فایل دقیقاً ۸ است) و ۸ override (هر ۸ نام
گام ۸۱۰)؛ ثبت با glob خودکار ext_compat* پس از
ext_fuzz810، mr.py دست نخورد و وابستگی تازه‌ای افزوده
نشد. سبد فازینگ گام ۸۱۰ عیناً حفظ شد و در بازاجرا
۲۷۰ کیس و ۲۵٬۳۸۰ عنصر و ناهمخوانی ۰ داد؛ فقط رفتار
واقعیِ قابل‌سنجش و میدان‌های صادقانه افزوده شد. هیچ
مجموعهٔ نیازمندی واقعی‌ای ساخته و خوانده نشد، هیچ
ویرایشگری گشوده نشد، هیچ پروفایلی خوانده و نشانده و
ذخیره نشد و هیچ آزمونی اجرا نشد و هیچ موفقیتی جعل
نشد: Opened و Created و Deleted و Imported و
Assigned و Queried و TestsRun و NumPass و NumFail و
Total و Implemented و Verified و Justified و
NoneCount و Updated و Saved و Removed و Inspected و
NumReferences همیشه صفرند. هستهٔ واقعی رجیستری
سازگاری درحافظه است: نشاندن‌ها واقعاً در آن ذخیره
می‌شوند (Stored یک و NumCompatSettings شمار همان
مجموعه) و deleteAttribute و removeProfile همان
رجیستری را واقعاً کم می‌کنند (CompatRemoved و
RegistryRemoved) و خواندن‌ها همان رجیستری را
می‌خوانند (HasCompatReqSet و TotalNumSettings)، با
Simulated یک.

D1 نیمه‌بسته: هر ۸ نام گام ۸۱۰ میدان Message علت
انجام‌نشدن و متن‌های واقعی یا وجود واقعی روی دیسک
دارند (AttrName و AttrType و Description و Summary و
RsName و ProfileFile و ProfileFileExists)؛
تک‌خروجی‌ها همچنان ساختار رجیستری‌اند نه اشیای
مجموعهٔ واقعی و Total صفر ماند و سنجاق ماند. D2
نیمه‌بسته: explore متن واقعی نام مجموعه و خواندن
رجیستری سازگاری را دارد؛ هیچ Requirements Editor
واقعی‌ای گشوده نمی‌شود و Opened صفر ماند و سنجاق
ماند. D3 نیمه‌بسته: addAttribute متن واقعی نام و نوع
و Description ویژگی را دارد و در رجیستری سازگاری
نیز می‌نشیند؛ هیچ ویژگی سفارشی واقعی‌ای ساخته
نمی‌شود و Created صفر ماند و سنجاق ماند. D4
نیمه‌بسته: addJustification متن واقعی Summary را
دارد و در رجیستری سازگاری نیز می‌نشیند؛ هیچ توجیه
واقعی‌ای ساخته نمی‌شود و Created صفر ماند و سنجاق
ماند. D5 نیمه‌بسته: deleteAttribute متن واقعی نام
ویژگی را دارد و از رجیستری سازگاری نیز واقعاً کم
می‌کند (CompatRemoved)؛ از مجموعهٔ واقعی حذف
نمی‌شود و Deleted صفر ماند و سنجاق ماند. D6
نیمه‌بسته: getImplementationStatus و
getVerificationStatus متن واقعی نام مجموعه و خواندن
رجیستری سازگاری را دارند؛ هیچ وضعیتی سنجیده نمی‌شود
و Total و Implemented و Verified و Justified و
NoneCount و Queried صفر ماندند و سنجاق ماند. D7
نیمه‌بسته: importProfile متن واقعی فایل پروفایل و
وجود واقعی آن روی دیسک را دارد و در رجیستری
سازگاری می‌نشیند و runTests متن واقعی نام مجموعه و
خواندن رجیستری سازگاری را دارد؛ هیچ پروفایلی خوانده
و نشانده و هیچ آزمونی اجرا نمی‌شود و Imported و
Assigned و TestsRun و NumPass و NumFail صفر ماندند و
سنجاق ماند. D8 نیمه‌بسته: هشت نام سادهٔ مستند مانده
ساخته شد و نشاننده‌های تازه واقعاً در رجیستری
سازگاری می‌نشینند و خواننده‌ها و حذف‌کنندهٔ تازه
همان رجیستری را می‌خوانند و کم می‌کنند؛ هشت نام
مستند دیگر (getPostLoadFcn و getPreSaveFcn و
importFromDocument و setPostLoadFcn و setPreSaveFcn و
updateReferences و updateSrcArtifactUri و
updateSrcFileLocation) در ماندهٔ برچسب‌خورده ماندند و
ساخته نشدند و هیچ مرجع و وضعیت و نگاشتی ساخته و
به‌روز و ذخیره نمی‌شود و Created و Updated و Saved و
Removed و Queried صفر ماندند و سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: قرارداد
آرگومان هر هشت نام تازه (در مستندات رسمی روش‌های شیء
مجموعهٔ نیازمندی slreq.ReqSet با آرگومان نخست شیء
مجموعه؛ این‌جا متن یا ساختار دارای Name و شیء
نقطه‌داری شبیه‌سازی نشد)، و میدان‌های شبیه‌سازی
Message و AttrName و AttrType و Description و
Summary و RsName و ProfileFile و ProfileFileExists و
HasCompatReqSet و NumCompatSettings و
TotalNumSettings و CompatRemoved و HasAttribute و
Inspected و NumProfiles و RegistryRemoved و Removed و
MappingFile و MappingFileExists و Saved و Updated و
NumReferences. هیچ معنای ساختگی تمام‌بسته اعلام نشد و
هیچ D تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند.

هیچ پین test_fuzz810 برداشته نشد (هر ۸ پین D1 تا D8
ماند، چون هیچ‌یک موفقیت غیرمنتظره نداد و صفرهای
صادقانهٔ گام ۸۱۰ دست‌نخورده ماندند)؛ آن نگهبان
همچنان ۱۳ تست دارد. فازینگ خود گام: ۱۸۰ کیس و
۴۰٬۳۲۰ عنصر، ناهمخوانی ۰، سه بذر ۸۱۳ و ۱۸۱۳ و ۲۸۱۳،
در برابر مرجع تحلیلی مستقل متن‌های واقعی و وجود
واقعی روی دیسک و شمارهای رجیستری سازگاری و چک‌سام و
صفرهای Opened و Created و Deleted و Total و Queried
و TestsRun و Updated و Saved و Removed؛ بازاجرای سبد
۸۱۰: ۲۷۰ کیس و ۲۵٬۳۸۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat813: ۲۱ تست (۱۳ سبز و ۸ سنجاق
مانده: شکل تک‌خروجی، گشودن ویرایشگر، ساخت ویژگی،
ساخت توجیه، حذف از مجموعهٔ واقعی، شمار وضعیت،
پروفایل و آزمون، مانده و مرز موتور) و
test_fuzz810: ۱۳ تست (۵ سبز و ۸ سنجاق)؛ مجموع هر دو
۳۴ تست با ۱۸ سبز و ۱۶ سنجاق.
