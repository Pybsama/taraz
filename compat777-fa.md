# گام ۷۷۷ — سازگاری MATLAB Compiler و Deployment متلب (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz774-fa.md در
ext_compat777.py رسیدگی شد: ۲ نام تازهٔ مستند رسمی
MathWorks (cppSharedLibraryCompiler، که در گام ۷۷۴
وارسی‌نشده بود و این‌جا از صفحهٔ رسمی MathWorks وارسی شد،
و productionServerArchiveCompiler از R2025a؛ غیبت هر ۲
پیش از ساخت در برابر mr.BUILTINS با جمع کل ۶۲۷۵
راستی‌آزمایی شد و جمع با لاین‌های موازی در حرکت است؛
افزودهٔ این فایل دقیقاً ۲ است) و ۲۴ override (هر ۲۴ نام
گام ۷۷۴)؛ ثبت با glob خودکار ext_compat* پس از
ext_fuzz774 و ext_compat773، mr.py دست نخورد و وابستگی
تازه‌ای افزوده نشد. سبد فازینگ گام ۷۷۴ عیناً حفظ شد و در
بازاجرا ۲۷۰ کیس و ۱۷٬۳۶۲ عنصر و ناهمخوانی ۰ داد؛ فقط
میدان‌های صادقانه و رفتار واقعیِ قابل‌سنجش افزوده شد.
قراردادها از صفحه‌های رسمی MathWorks خوانده شد: mcc با
-m و -e و -l و -W و -o و -a و -d، mbuild با -setup،
deploytool با -build و -package، createDeploymentScript
از فایل PRJ، ctfroot و isdeployed و ismcc، mcrversion و
mcrinstaller، اپ‌های کامپایلر با نام پروژهٔ اختیاری،
componentinfo و figToImStream با قالب تصویر و
getmcruserdata و setmcruserdata با کلید و مقدار.
نام‌های غلط‌حروف گام ۷۷۴ همچنان غایب و پین‌اند و ۶ نام
غلط‌حروف تازه نیز در نگهبان پین شد. هیچ موفقیتی جعل نشد:
Built و AppOpen و Created همیشه صفرند و isdeployed و
ismcc صادقانه صفرند.

D1 نیمه‌بسته: mcc و mbuild وجود واقعی فایل‌های ورودی و
فایل خروجی را با os.path.isfile می‌سنجند
(NumExistingFiles و AllFilesExist و OutputFileExists،
خروجی این‌جا صفر صادقانه) و سکوی واقعی را دارند؛ هیچ
اجرایی و کتابخانه‌ای ساخته نمی‌شود و Built صفر ماند و
سنجاق ماند. D2 نیمه‌بسته: deploytool و سیزده اپ
کامپایلر (یازده اپ گام ۷۷۴ و دو اپ تازه) میدان‌های
صادقانهٔ WindowOpen برابر صفر و وجود واقعی فایل پروژه
(ProjectFileExists) و شمار اپ‌ها (NumCompilerApps
برابر ۱۳) دارند؛ پنجره و پروژهٔ واقعی باز نمی‌شود و
AppOpen صفر ماند و سنجاق ماند. D3 نیمه‌بسته: ctfroot
پوشهٔ واقعی روی دیسک است (/tmp/taraz_ctf_777، هنگام ثبت
و فراخوانی ساخته می‌شود و طولش همان ۱۸ سبد گام ۷۷۴ است)
و mcrversion وجود واقعی آن را می‌سنجد (CtfRootExists)؛
آرشیو مستقر و محتوای CTF نیست و isdeployed و ismcc
صادقانه صفر ماندند و سنجاق پوشهٔ واقعی گام ۷۷۴ برداشته
شد و ماندهٔ آرشیو سنجاق ماند. D4 نیمه‌بسته: mcrversion
و mcrinstaller نسخهٔ واقعی تراز (TarazVersion) و سکوی
واقعی و RuntimeInstalled برابر صفر و وجود واقعی فایل
نصاب (InstallerFileExists، صفر صادقانه) را کنار Version
برابر simulated و Major و Minor صفر دارند؛ نسخه و نصاب
واقعی MATLAB Runtime نیست و عدد نسخه‌ای ساخته نشد و
سنجاق ماند. D5 نیمه‌بسته: createDeploymentScript وجود
واقعی فایل PRJ و فایل اسکریپت را می‌سنجد (PrjFileExists
و ScriptFileExists)؛ فایل اسکریپت نوشته نمی‌شود و
Created صفر ماند و سنجاق ماند. D6 نیمه‌بسته:
figToImStream سرآیند واقعی قالب و ابعاد و چک‌سام
فرم‌بستهٔ گام ۷۷۴ را عیناً نگه می‌دارد؛ تصویر واقعی شکل
رمز نمی‌شود و جریان همان سرآیند و چک‌سام است و سنجاق
ماند. D7 نیمه‌بسته: componentinfo میدان‌های صادقانهٔ
RegistryQueried برابر صفر و سکوی واقعی دارد و userdata
در فایل واقعی JSON زیر پوشهٔ موقت سیستم
(taraz_mcruserdata777.json) ماندگار می‌شود و هنگام ثبت
دوباره خوانده می‌شود و setmcruserdata میدان‌های
Persisted و UserdataFile دارد؛ رجیستری سیستم خوانده
نمی‌شود و Registered صفر ماند و فقط مقدار متنی و عددی
ماندگار می‌شود و سنجاق ماند. D8 نیمه‌بسته:
cppSharedLibraryCompiler و
productionServerArchiveCompiler ساخته شد و هر دو همان
قرارداد اپ‌های گام ۷۷۴ را دارند (هدف cppSharedLibrary و
productionServerArchive، شمارنده و AppOpen و Built
صفر)؛ نحو نقطه‌دار compiler.build.* و
compiler.package.* و compiler.runtime.* و
simulink.compiler.* و mps.* نیست و سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: بازگشت ساختار
شبیه‌سازی‌شده از دو اپ تازه، پوشهٔ ctfroot در
/tmp/taraz_ctf_777 به جای پوشهٔ آرشیو مستقر، فایل
ماندگاری taraz_mcruserdata777.json زیر پوشهٔ موقت،
NumKeys به معنای شمار کلیدهای نشست جاری، نگاشت سکوی
ناشناخته به glnxa64، و میدان‌های شبیه‌سازی WindowOpen و
ProjectFileExists و NumCompilerApps و CtfRootExists و
TarazVersion و RuntimeInstalled و InstallerFileExists و
PrjFileExists و ScriptFileExists و RegistryQueried و
Persisted و UserdataFile و NumExistingFiles و
AllFilesExist و OutputFileExists و Platform. هیچ معنای
ساختگی تمام‌بسته اعلام نشد.

۱ پین test_fuzz774 برداشته شد (D3، چون ctfroot اکنون
پوشهٔ واقعی روی دیسک است و پین موفقیت غیرمنتظره داد) و
۷ پین ماند (D1 و D2 و D4 تا D8)؛ آن نگهبان اکنون ۱۲ تست
دارد. فازینگ خود گام: ۱۸۰ کیس و ۷٬۶۳۲ عنصر، ناهمخوانی
۰، سه بذر ۷۷۷ و ۱۷۷۷ و ۲۷۷۷، در برابر مرجع مستقل هدف و
وجود فایل و میدان‌های صادقانه و پوشهٔ ctfroot و
صفرهای isdeployed و ismcc و Major و Minor و هدف و
شمارندهٔ اپ و بایت‌های figToImStream و خواندن و نوشتن
userdata؛ بازاجرای سبد ۷۷۴: ۲۷۰ کیس و ۱۷٬۳۶۲ عنصر،
ناهمخوانی ۰. نگهبان test_compat777: ۲۱ تست (۸ سنجاق
مانده: ساخت واقعی، پنجرهٔ واقعی اپ، آرشیو مستقر CTF،
نسخهٔ واقعی Runtime، فایل واقعی اسکریپت، جریان واقعی
تصویر، رجیستری واقعی، رابط نقطه‌دار compiler.*) و
test_fuzz774: ۱۲ تست (۷ سنجاق)؛ مجموع هر دو ۳۳ تست سبز
با ۱۵ سنجاق، و بازاجرای دوم نیز همان نتیجه را داد تا
ماندگاری userdata و پوشهٔ ctfroot سبد را نشکند.
