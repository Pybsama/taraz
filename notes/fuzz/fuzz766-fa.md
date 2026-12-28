# گام ۷۶۶ — هستهٔ GUIDE و دیالوگ‌های رابط کاربری متلب (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدهای دستور سنجیده شدند: MATLAB Report Generator هفت
نام سادهٔ مستند غایب داشت و Simulink Real-Time یازده و
MATLAB Web App Server چهار و GPU Coder دو و Simulink Test
سه و Requirements Toolbox سه و System Composer دو و
Mixed-Signal Blockset دو؛ API اصلی آن‌ها نقطه‌دار است
(mlreportgen.* و sltest.* و slreq.* و systemcomposer.* و
coder.gpu.*) و هر هشت گروه به کمتر از بیست نام رد شدند.
Database و Text Analytics و Audio و Sensor Fusion و
Navigation و UAV و Robotics و Automated Driving و Lidar و
Radar و Phased Array و Antenna و SerDes و Parallel
Computing و Fixed-Point و HDL Coder در فازهای پیشین بسته
بودند. GUIDE و دیالوگ‌های UI که گام ۷۶۲ واجد شرایط و
برای بعد گذاشته بود برگزیده شد که در هیچ فاز پیشین
فازینگ نشده بود. غیبت هر ۳۲ نام زیر پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۱۴۹ بود
و با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۳۲ است). قرارداد هر نام از صفحه‌های رسمی MathWorks
خوانده شد: msgbox و errordlg و warndlg و helpdlg با
عنوان‌های پیش‌فرض Error Dialog و Warning Dialog و
Help Dialog، questdlg با دکمهٔ پیش‌فرض، inputdlg با پاسخ
پیش‌فرض، listdlg با ListString و InitialValue و
SelectionMode، uigetfile و uiputfile با فیلتر و نام
پیش‌فرض و خروجی سه‌تایی، uigetdir و uigetpref و
uigetcolor و uisetcolor و uisetfont، guide و guidata و
guihandles، uicontrol با Style پیش‌فرض pushbutton و
uipanel و uibuttongroup و uimenu و uicontextmenu و
uitoolbar و uipushtool و uitoggletool و uisplittool و
dialog و uistack و waitbar و uialert و uiconfirm با
Options و DefaultOption و uiprogressdlg با Value.
پنجرهٔ واقعی نیست: هیچ دیالوگ و فایل‌دیالوگ و رندر و
کاربری در کار نیست؛ هستهٔ تحلیلی درحافظه است (ساختار
ویژگی‌ها، انتخاب پیش‌فرض مستند، تجزیهٔ فیلتر و نام فایل،
برش کسر waitbar و uiprogressdlg، نرمال‌سازی Value کنترل
در بازهٔ Min و Max، جایگشت uistack) و این مرز در D1 تا
D8 ثبت است و هیچ عددی ساخته نشد. سیم‌کشی با glob خودکار
ext_*.py در mr.py است؛ mr.py دست نخورد و وابستگی تازه‌ای
افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۶۶ و ۱۷۶۶ و ۲۷۶۶) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس واژه و عنوان و
دکمهٔ پیش‌فرض questdlg و پاسخ‌های inputdlg و انتخاب
listdlg و پسوند فایل و رنگ و اندازهٔ فونت و بازه و مقدار
uicontrol و Position و جایگشت و شاخص و جهت uistack و
کسر waitbar و آیکون uialert و گزینهٔ uiconfirm و مقدار
uiprogressdlg تصادفی ساخته شد و طول پیام و عنوان و
انتخاب‌های پیش‌فرض و شاخص فیلتر و نام و مسیر فایل و رنگ
و نرمال‌سازی و مساحت و جایگشت انباشت و درصد پیشرفت
سنجیده شد؛ مرجع فرم بستهٔ مستقل است. نتیجه:
cases=270 elements=13510 mismatches=0
(پیش از ساخت هر ۳۲ نام غایب بود، پس ناهمخوانی ۱۳٬۵۱۰
به ۰ رسید). جریان مستند دیالوگ‌ها و دوازده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد: ۵ سبز و
۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۳۲)

guide، guidata، guihandles، uigetfile، uiputfile،
uigetdir، uigetpref، uigetcolor، uisetcolor، uisetfont،
msgbox، errordlg، warndlg، helpdlg، questdlg، inputdlg،
listdlg، dialog، uicontrol، uipanel، uibuttongroup،
uimenu، uicontextmenu، uitoolbar، uipushtool،
uitoggletool، uisplittool، uistack، waitbar، uialert،
uiconfirm، uiprogressdlg.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

msgBox و errorDlg و questDlg و inputDlg و listDlg و
uiGetFile و waitBar و guiData و uiControl و uiPanel و
progressbar و messagebox؛ غیبتشان در تست نگهبان پین شده
است. نام‌های مستند ساخته‌نشده (printdlg و pagesetupdlg و
exportsetupdlg و uiaxes و uitable و uitree و API نقطه‌دار
matlab.ui.* و مانند آن‌ها) در مانده می‌مانند و در D8
ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: اشیاء struct‌اند نه هندل گرافیکی؛ class آن‌ها
  struct است و هویت و هندل زنده نیست.
- D2: دیالوگ واقعی و کاربر نیست؛ questdlg و uiconfirm
  همیشه دکمهٔ پیش‌فرض و inputdlg پاسخ پیش‌فرض و listdlg
  مقدار InitialValue را برمی‌گرداند و بستن و لغو نیست.
- D3: فایل‌دیالوگ فایل‌سیستم را نمی‌بیند؛ uigetfile و
  uiputfile نام شبیه‌سازی‌شده از نام پیش‌فرض یا
  untitled و پسوند فیلتر می‌سازند و لغو با ۰ نیست و
  uigetdir مسیر داده‌شده را برمی‌گرداند.
- D4: guidata داده را درجا به شکل نمی‌چسباند و ساختار
  تازه برمی‌گرداند و guihandles فقط فیلدهای ساختار را
  می‌شمارد و هندل واقعی نمی‌سازد.
- D5: guide ویرایشگر GUIDE را باز نمی‌کند و فایل .fig
  را نمی‌خواند؛ فقط نام و پسوند سنجیده می‌شود.
- D6: uicontrol و همتایان رندر و callback ندارند و فقط
  زیرمجموعه‌ای از ویژگی‌ها پذیرفته می‌شود و ویژگی مستند
  بیرون آن (مانند KeyPressFcn) خطای نام‌دار می‌دهد و
  پیش‌فرض‌های Position و فونت شبیه‌سازی‌اند.
- D7: waitbar و uiprogressdlg پویانمایی ندارند و کسر
  بیرون [0,1] بریده می‌شود و Percent گرد شده است.
- D8 (مرز واقعی موتور): printdlg و pagesetupdlg و
  exportsetupdlg و uiaxes و uitable و uitree و نحو
  نقطه‌دار matlab.ui.* نیست؛ هیچ‌یک شبیه‌سازی نشدند و
  صادقانه غایب‌اند.
