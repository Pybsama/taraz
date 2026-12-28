# گام ۷۷۳ — سازگاری Preferences و Environment متلب (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz770-fa.md در
ext_compat773.py رسیدگی شد: ۵ نام تازهٔ مستند رسمی
MathWorks (doc و lookfor و helpwin و commandhistory و
isstudent؛ غیبت هر ۵ پیش از ساخت در برابر mr.BUILTINS با
جمع کل ۶۲۴۶ راستی‌آزمایی شد و جمع با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۵ است) و ۳۲ override
(هر ۳۲ نام گام ۷۷۰)؛ ثبت با glob خودکار ext_compat* پس
از ext_fuzz770 و ext_compat769، mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد. سبد فازینگ گام ۷۷۰ عیناً حفظ
شد و در بازاجرا ۲۷۰ کیس و ۱۶٬۴۷۰ عنصر و ناهمخوانی ۰ داد؛
فقط میدان‌های صادقانه و رفتار واقعیِ قابل‌سنجش افزوده
شد. قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
prefdir و matlabroot و userpath با reset، computer با
arch و خروجی سه‌تایی maxSize و endian،
ispc/ismac/isunix/islinux، ver و license با
test/checkout/inuse، inmem با خروجی دوتایی، memory با
میدان‌های مستند، maxNumCompThreads با مقدار قبلی،
restoredefaultpath با مسیر قبلی، rehash با
toolbox/toolboxcache/pathreset، matlabrc و path2rc و
savepath با وضعیت صفر، genpath با زیرپوشه‌ها و
excludeDirs، bench با ماتریس زمان، whatsnew، opengl با
info و save، rendererinfo، more و beep با on/off،
commandwindow، و doc و lookfor و helpwin و
commandhistory و isstudent. نام‌های غلط‌حروف گام ۷۷۰
همچنان غایب و پین‌اند و ۶ نام غلط‌حروف تازه نیز در
نگهبان پین شد.

D1 نیمه‌بسته: رشته‌های prefdir و matlabroot و userpath
عین گام ۷۷۰ ماند و preferences وجود واقعی هر سه را با
os.path.isdir می‌سنجد (PrefDirExists و MatlabRootExists
و UserPathExists، این‌جا صفر صادقانه) و PrefFile مسیر
فایل واقعی ماندگاری است؛ خود پوشه‌ها روی دیسک نیستند و
سنجاق ماند. D2 نیمه‌بسته: preferences و whatsnew و
commandwindow میدان‌های صادقانهٔ DialogOpen و Open و
WindowOpen برابر صفر و Simulated برابر یک دارند؛ پنجرهٔ
واقعی باز نمی‌شود و سنجاق ماند. D3 نیمه‌بسته: computer
و ispc و ismac و isunix و islinux از sys.platform و
platform.machine و sys.byteorder واقعی مشتق می‌شوند
(این ماشین لینوکس x86_64 است، پس GLNXA64 و L، همان سبد
۷۷۰) و ver نسخهٔ واقعی تراز (TarazVersion) و سکو را
کنار Version برابر simulated دارد و memory بایت فیزیکی
واقعی ماشین (os.sysconf) و WindowsOnly برابر یک را
کنار ثابت‌های شبیه‌سازی‌شده می‌نشاند؛ ver عدد نسخهٔ متلب
ندارد و memory روی لینوکس خطا نمی‌دهد و سنجاق ماند.
D4 نیمه‌بسته: ترجیح‌ها در فایل واقعی JSON زیر پوشهٔ موقت
سیستم (taraz_prefs773.json) ماندگار می‌شوند و هنگام ثبت
دوباره خوانده می‌شوند و preferences میدان‌های PrefFile و
Persisted دارد و پنج نام ترجیح نمای یکپارچهٔ رجیستری این
فایل و رجیستری ext_compat769 پشت uigetpref است و
getpref() و getpref(group) مستند برگشت؛ فایل matlab.prf
زیر prefdir شبیه‌سازی‌شده نیست و فقط مقدار متنی و عددی
ماندگار می‌شود و سنجاق ماند. D5 نیمه‌بسته: genpath
پوشهٔ واقعی روی دیسک را واقعاً اسکن می‌کند (زیرپوشه‌ها
با pathsep و بی private و @ و + و excludeDirs) و پوشهٔ
نابوده برگ شبیه‌سازی‌شدهٔ گام ۷۷۰ را برمی‌گرداند و
savepath(file) مسیر را واقعاً در فایل می‌نویسد؛ مسیر
جست‌وجوی واقعی مفسر دست نمی‌خورد و genpath(matlabroot)
برگ می‌ماند و سنجاق ماند. D6 نیمه‌بسته: opengl و
rendererinfo سکوی واقعی و RealGPU برابر صفر صادقانه
دارند و حالت opengl save در فایل ماندگاری D4 می‌نشیند؛
bench همچنان ماتریس واحد شبیه‌سازی‌شده است و زمان واقعی
نمی‌سنجد و سنجاق ماند. D7 نیمه‌بسته: more و beep و
setpref و همتایان میدان‌های صادقانهٔ TerminalEffect و
SoundPlayed برابر صفر و Simulated برابر یک دارند و
setpref همچنان یک برمی‌گرداند؛ صورت مستند بی‌خروجی و اثر
ترمینال و صدا نیست و سنجاق ماند. D8 نیمه‌بسته: doc و
lookfor و helpwin و commandhistory و isstudent ساخته
شد و doc و helpwin بودن و طول راهنمای واقعی نام را در
رجیستری می‌سنجند و lookfor واقعاً در متن راهنماها
می‌جوید و commandhistory خط‌های فایل تاریخچهٔ واقعی را
می‌شمارد؛ پنجرهٔ مرورگر و نحو نقطه‌دار matlab.* نیست و
سنجاق ماند. حدس‌های برچسب‌خورده در docstring فایل‌اند:
بازگشت ساختار شبیه‌سازی‌شده از doc و lookfor و helpwin و
commandhistory، isstudent برابر صفر (تراز نسخهٔ
دانشجویی متلب نیست)، سقف ۲۰ نتیجهٔ lookfor با میدان
Truncated، معنای excludeDirs به صورت نام دقیق پوشه با
جداکنندهٔ ; یا ,، نگاشت سکوی ناشناخته به GLNXA64، فایل
ماندگاری taraz_prefs773.json زیر پوشهٔ موقت به جای
matlab.prf، و میدان‌های شبیه‌سازی Simulated و Persisted
و PrefFile و RealGPU و WindowsOnly و TarazVersion و
WindowOpen و TerminalEffect و SoundPlayed. هیچ معنای
ساختگی تمام‌بسته اعلام نشد.

۱ پین test_fuzz770 برداشته شد (D8، چون doc اکنون هست و
پین موفقیت غیرمنتظره داد) و ۷ پین ماند (D1 تا D7)؛ آن
نگهبان اکنون ۱۲ تست دارد. فازینگ خود گام: ۱۸۰ کیس و
۵٬۴۰۰ عنصر، ناهمخوانی ۰، سه بذر ۷۷۳ و ۱۷۷۳ و ۲۷۷۳، در
برابر مرجع مستقل فرم بستهٔ ترجیح و پیش‌فرض و طول مسیرها
و سکو و نسبت memory و زنجیرهٔ رشته‌ها و bench و حالت
opengl و more و beep و میدان‌های صادقانه و جست‌وجوی
راهنما؛ بازاجرای سبد ۷۷۰: ۲۷۰ کیس و ۱۶٬۴۷۰ عنصر،
ناهمخوانی ۰. نگهبان test_compat773: ۲۱ تست (۸ سنجاق
مانده: پوشهٔ واقعی prefdir، پنجرهٔ واقعی، خطای
ویندوزی memory، فایل matlab.prf، اسکن matlabroot، زمان
واقعی bench، صورت بی‌خروجی beep، رابط نقطه‌دار
matlab.*) و test_fuzz770: ۱۲ تست (۷ سنجاق)؛ مجموع هر دو
۳۳ تست سبز با ۱۵ سنجاق. نگهبان test_compat769 نیز سبز
ماند تا یکپارچگی رجیستری ترجیح با uigetpref سنجیده شود
(۲۱ تست؛ فازینگ ۱۸۰ کیس و ۵٬۰۴۰ عنصر، ناهمخوانی ۰).
