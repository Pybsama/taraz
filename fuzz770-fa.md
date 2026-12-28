# گام ۷۷۰ — هستهٔ Preferences و Environment متلب (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها سنجیده شدند: MATLAB Coder و Simulink Coder و
Simulink Check و Polyspace هر یک در استخر بررسی‌شده سه
نام ساده و Simulink Design Verifier چهار و Simscape
Battery/Driveline/Fluids چهار و DO/IEC Qualification
چهار و Simulink Design Optimization دو و HDL Verifier
دو (hdlsetup از پیش بود) و Simscape Multibody سه و
بلاک‌ست‌های Motor/Powertrain/Vehicle/Aerospace سه نام
ساده داشتند؛ API اصلی آن‌ها نقطه‌دار (coder.* و sdo.*
و Advisor.*) یا کتابخانهٔ بلوک است و هر ده گروه به
کمتر از بیست نام رد شدند. Preferences/Environment که
گام ۷۶۲ واجد شرایط و برای بعد گذاشته بود برگزیده شد
که در هیچ فاز پیشین فازینگ نشده بود. غیبت هر ۳۲ نام
زیر پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل هنگام بررسی ۶۱۸۵ بود و با لاین‌های موازی در
حرکت است؛ پس از ساخت ۶۲۱۷ = ۶۱۸۵+۳۲ و افزودهٔ این
فایل دقیقاً ۳۲ است؛ پنج نام ترجیح هم‌زمان در لاین ۱
گام ۷۶۹ نیز افزوده شد و نسخهٔ ext_compat769 بر این
فایل override می‌شود و نگهبان با همان قرارداد مستند
addpref سازنده و setpref نیازمند موجود سبز است). قرارداد هر نام از صفحه‌های رسمی
MathWorks خوانده شد: prefdir و getpref/setpref/
addpref/rmpref/ispref با گروه و ترجیح و مقدار
پیش‌فرض، preferences، matlabroot و userpath با reset،
computer با arch و خروجی سه‌تایی maxSize و endian،
ispc/ismac/isunix/islinux، ver و license با
test/checkout/inuse، inmem با خروجی دوتایی، memory با
میدان‌های مستند، maxNumCompThreads با مقدار قبلی،
restoredefaultpath با مسیر قبلی، rehash با
toolbox/toolboxcache/pathreset، matlabrc و path2rc و
savepath با وضعیت صفر، genpath، bench با ماتریس زمان،
whatsnew، opengl با info و save، rendererinfo، more
و beep با on/off و commandwindow. محیط واقعی نیست:
هیچ فایل ترجیح و مسیر جست‌وجوی واقعی و پنجره و GPU و
زمان‌سنجی و صدایی در کار نیست؛ هستهٔ تحلیلی درحافظه
است (رجیستری ترجیح‌ها، ثابت‌های محیط لینوکس
شبیه‌سازی‌شده، مسیر شبیه‌سازی، شمارنده‌های حالت) و
این مرز در D1 تا D8 ثبت است و هیچ عددی به‌نام واقعیت
ساخته نشد. سیم‌کشی با glob خودکار ext_*.py در mr.py
است؛ mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۷۰ و ۱۷۷۰ و ۲۷۷۰) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس گروه و واژه و
مقدار عددی و بردار و پیش‌فرض ترجیح و سقف رشته و شمار
bench و خط‌های more و حالت opengl و پوشهٔ genpath و
ویژگی license تصادفی ساخته شد و خواندن و بودن و
برداشتن ترجیح و طول مسیرها و سکوی شبیه‌سازی و نسبت‌های
memory و زنجیرهٔ مقدار قبلی رشته‌ها و طول مسیر پیش‌فرض
و جمع bench و حالت‌های more/beep سنجیده شد؛ مرجع فرم
بستهٔ مستقل است. نتیجه:
cases=270 elements=16470 mismatches=0
(پیش از ساخت هر ۳۲ نام غایب بود، پس ناهمخوانی ۱۶٬۴۷۰
به ۰ رسید). جریان مستند محیط و سیزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد: ۵ سبز
و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۳۲)

prefdir، getpref، setpref، addpref، rmpref، ispref،
preferences، matlabroot، userpath، computer، ispc،
ismac، isunix، islinux، ver، license، inmem، memory،
maxNumCompThreads، restoredefaultpath، rehash،
matlabrc، path2rc، savepath، genpath، bench،
whatsnew، opengl، rendererinfo، more، beep،
commandwindow.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

prefDir و getPref و setPref و addPref و rmPref و
isPref و matlabRoot و userPath و isPC و isMac و
isUnix و commandWindow؛ غیبتشان در تست نگهبان پین شده
است. نام‌های مستند ساخته‌نشده (doc و lookfor و
helpwin و commandhistory و isstudent و API نقطه‌دار
matlab.* و مانند آن‌ها) در مانده می‌مانند و در D8
ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: prefdir و matlabroot و userpath مسیرهای
  شبیه‌سازی‌شده‌اند و پوشهٔ واقعی روی دیسک نیستند؛
  exist آن‌ها صفر است.
- D2: preferences و whatsnew و commandwindow پنجرهٔ
  واقعی باز نمی‌کنند و فقط ساختار حالت برمی‌گردانند.
- D3: computer و ver و license و memory ثابت‌های
  شبیه‌سازی‌شده‌اند؛ ver عدد نسخه ندارد (simulated) و
  memory که مستنداً ویندوزی است روی این سکوی
  شبیه‌سازی‌شدهٔ لینوکس خطا نمی‌دهد.
- D4: ترجیح‌ها در حافظه‌اند و در فایل زیر prefdir
  ماندگار نمی‌شوند و میان نشست‌ها نمی‌مانند.
- D5: restoredefaultpath و path2rc و savepath و
  genpath مسیر جست‌وجوی واقعی را دست نمی‌زنند و
  genpath زیرپوشه‌ها را اسکن نمی‌کند و فقط خود پوشه
  را برمی‌گرداند.
- D6: bench زمان واقعی نمی‌سنجد (ماتریس واحد
  شبیه‌سازی‌شده) و opengl و rendererinfo GPU واقعی
  ندارند.
- D7: more و beep و setpref و همتایان، برخلاف صورت
  مستند بی‌خروجی، ساختار حالت برمی‌گردانند و اثر
  ترمینال و صدا ندارند.
- D8 (مرز واقعی موتور): doc و lookfor و helpwin و
  commandhistory و isstudent و نحو نقطه‌دار matlab.*
  نیست؛ هیچ‌یک شبیه‌سازی نشدند و صادقانه غایب‌اند.
