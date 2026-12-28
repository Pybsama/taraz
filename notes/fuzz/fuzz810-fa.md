# گام ۸۱۰ — هستهٔ Requirements Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

Requirements Toolbox در PHASES-fa.md و DOCS-fa.md
صفر بار آمده و هرگز ساخته نشده بود. سی‌ویک نام سادهٔ
مستند روش‌های slreq.ReqSet از صفحهٔ رسمی MathWorks
شمرده شد؛ بیست‌وچهار نام غایب و هفت نام (add و
children و close و discard و exportToVersion و find
و save) از پیش حاضر بودند؛ غیبت هر بیست‌وچهار نام
پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل هنگام بررسی ۶۴۳۸ بود و با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۸ است) و چون از
آستانهٔ هشت گذشت، نامزدهای بعدی سنجیده نشدند و
ردشده‌ای در این گام نیست. این گام هشت نام هسته را
می‌سازد و شانزده نام مستند دیگر غایب و در مانده‌اند
و ساخته نشدند: createReferences و getPostLoadFcn و
getPreSaveFcn و importFromDocument و inspectAttribute
و profiles و removeProfile و saveProfileMapping و
setPostLoadFcn و setPreSaveFcn و updateAttribute و
updateImplementationStatus و updateReferences و
updateSrcArtifactUri و updateSrcFileLocation و
updateVerificationStatus. قرارداد هر نام از مستندات
رسمی MathWorks خوانده شد: addAttribute(rs,name,type)
ویژگی سفارشی از نوع Edit یا Checkbox یا Combobox یا
DateTime به مجموعهٔ نیازمندی می‌افزاید؛
addJustification(rs[,...]) توجیهی به مجموعه
می‌افزاید؛ deleteAttribute(rs,name) ویژگی سفارشی را
حذف می‌کند؛ explore(rs) مجموعه را در Requirements
Editor می‌گشاید؛ getImplementationStatus(rs) و
getVerificationStatus(rs) خلاصهٔ وضعیت پیاده‌سازی و
راستی‌آزمایی برمی‌گردانند؛ importProfile(rs,fileName)
پروفایل را به مجموعه می‌نشاند؛ runTests(rs)
آزمون‌های پیوندخورده را اجرا می‌کند. هیچ نام
نقطه‌داری (slreq.ReqSet و slreq.new) شبیه‌سازی نشد.
موتور واقعی نیست: هیچ مجموعهٔ نیازمندی واقعی‌ای
ساخته و خوانده نمی‌شود، هیچ ویرایشگری گشوده نمی‌شود،
هیچ پروفایلی خوانده و نشانده نمی‌شود و هیچ آزمونی
اجرا نمی‌شود و Opened و Created و Deleted و
Imported و Assigned و Queried و TestsRun و NumPass و
NumFail و Total و Implemented و Verified و Justified
و NoneCount همیشه صفرند و هیچ موفقیتی جعل نشد؛
هستهٔ واقعی حالت و رجیستری درحافظه است: افزودن‌ها و
نشاندن پروفایل واقعاً در رجیستری این فرایند ذخیره
می‌شوند (Stored یک و NumSettings و NumAttributes و
NumJustifications شمار همان مجموعه) و deleteAttribute
همان رجیستری را واقعاً کم می‌کند (RegistryRemoved) و
خواندن‌ها همان رجیستری را می‌خوانند (HasReqSet)، با
Simulated یک. این مرز در D1 تا D8 ثبت است. سیم‌کشی
با glob خودکار ext_*.py در mr.py است؛ mr.py دست
نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۸۱۰ و ۱۸۱۰ و ۲۸۱۰) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس مجموعهٔ تازه و
نام و نوع ویژگی و گزینهٔ Description و Summary و
پیشوند مسیر پروفایل تصادفی ساخته شد و هر هشت تابع
با طول و برگ و عمق مسیر و چک‌سام و شمارهای رجیستری
سنجیده شد؛ مرجع فرم بستهٔ مستقل پایتون خالص است.
نتیجه:
cases=270 elements=25380 mismatches=0
(پیش از ساخت هر ۸ نام غایب بود، پس ناهمخوانی
۲۵٬۳۸۰ به ۰ رسید). جریان مستند و شانزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۸)

addAttribute، addJustification، deleteAttribute،
explore، getImplementationStatus،
getVerificationStatus، importProfile، runTests.

## نام‌های ردشده (۲۰، غلط‌حروف و پین‌شده در تست)

addAttributes و addJustifications و deleteAttributes
و explores و getImplementationStatuses و
getVerificationStatuses و importProfiles و runTest و
addAttribut و addJustificatio و deleteAttribut و
getImplementationStatu و getVerificationStatu و
importProfil و AddAttribute و AddJustification و
DeleteAttribute و Explore و RunTests و IMPORTPROFILE؛
غیبتشان در تست نگهبان پین شده است. نام‌های مستند
ساخته‌نشده (شانزده نام createReferences و
getPostLoadFcn و getPreSaveFcn و importFromDocument و
inspectAttribute و profiles و removeProfile و
saveProfileMapping و setPostLoadFcn و setPreSaveFcn و
updateAttribute و updateImplementationStatus و
updateReferences و updateSrcArtifactUri و
updateSrcFileLocation و updateVerificationStatus) در
مانده می‌مانند و هفت نام add و children و close و
discard و exportToVersion و find و save از پیش حاضر
بودند و ساخته نشدند.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار رجیستری است؛ خلاصهٔ وضعیت
  واقعی با شمار نیازمندی‌ها برنمی‌گردد و Total صفر
  است.
- D2: explore هیچ Requirements Editor واقعی‌ای
  نمی‌گشاید؛ Opened صفر است.
- D3: addAttribute فقط در رجیستری می‌نشیند و هیچ
  ویژگی سفارشی واقعی‌ای ساخته نمی‌شود؛ Created صفر
  است.
- D4: addJustification فقط در رجیستری می‌نشیند و
  هیچ توجیه واقعی‌ای ساخته نمی‌شود؛ Created صفر
  است.
- D5: deleteAttribute فقط از رجیستری کم می‌کند و
  از مجموعهٔ واقعی حذف نمی‌شود؛ Deleted صفر و
  RegistryRemoved شمار رجیستری است.
- D6: getImplementationStatus و
  getVerificationStatus هیچ وضعیتی نمی‌سنجند؛
  Total و Implemented و Verified و Justified و
  NoneCount و Queried صفرند و فقط رجیستری خوانده
  می‌شود.
- D7: importProfile و runTests فقط در رجیستری
  می‌نشینند و خوانده می‌شوند؛ هیچ پروفایلی خوانده
  و نشانده و هیچ آزمونی اجرا نمی‌شود و Imported و
  Assigned و TestsRun و NumPass و NumFail صفرند.
- D8 (مرز واقعی موتور): شانزده نام مستند
  createReferences و getPostLoadFcn و getPreSaveFcn
  و importFromDocument و inspectAttribute و profiles
  و removeProfile و saveProfileMapping و
  setPostLoadFcn و setPreSaveFcn و updateAttribute و
  updateImplementationStatus و updateReferences و
  updateSrcArtifactUri و updateSrcFileLocation و
  updateVerificationStatus ساخته نشدند و هیچ مجموعهٔ
  واقعی‌ای سنجیده نمی‌شود؛ Queried صفر است و
  هیچ‌یک شبیه‌سازی نشدند و صادقانه غایب‌اند.
