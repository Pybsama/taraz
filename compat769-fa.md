# گام ۷۶۹ — سازگاری GUIDE و دیالوگ‌های رابط کاربری متلب (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz766-fa.md در
ext_compat769.py رسیدگی شد: ۳۴ نام تازهٔ مستند رسمی
MathWorks (printdlg و pagesetupdlg و exportsetupdlg و
uiaxes و uitable و uitree و uiradiobutton و uispinner و
uigauge و uilamp و uiknob و uiswitch و uitab و
uitabgroup و uigridlayout و ishandle و ishghandle و
findobj و gcbf و gcbo و gco و cla و movegui و inspect و
uisave و uiload و addpref و getpref و setpref و rmpref و
ispref و uiwait و uiresume و shg؛ غیبت هر ۳۴ پیش از ساخت
در برابر mr.BUILTINS با جمع کل ۶۱۸۵ راستی‌آزمایی شد و جمع
با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۳۴
است) و ۴۷ override (هر ۳۲ نام گام ۷۶۶؛ ۱۴ نام عمومی
class و isa و isobject و properties و methods و get و
set و isvalid و eq و ne و delete و copyobj و getfield و
setfield؛ و close با واگذاری به رفتار پیشین برای ورودی
غیر-GUI، از جمله اشیای External Interfaces گام ۷۶۵)؛ ثبت
با glob خودکار ext_compat* پس از ext_fuzz766 و
ext_compat765، mr.py دست نخورد و وابستگی تازه‌ای افزوده
نشد. قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
class(msgbox) شکل matlab.ui.Figure و class(uicontrol)
‏matlab.ui.control.UIControl و class(uipanel)
‏matlab.ui.container.Panel و class(uiprogressdlg)
‏matlab.ui.dialog.ProgressDialog است، guidata(fig,data)
داده را درجا به شکل می‌چسباند و guihandles(fig) میدان هر
Tag فرزند را دارد، uicontrol ویژگی‌های مستند KeyPressFcn
و ButtonDownFcn و CreateFcn و DeleteFcn و SliderStep و
ListboxTop و HorizontalAlignment و UserData را می‌پذیرد و
String سلولی را نگه می‌دارد، questdlg با options.Default
و inputdlg با options و numlines به صورت [rows cols]،
uigetfile با MultiSelect سلول نام و فیلتر '*.m;*.mat'
چندالگویی، waitbar(x,h,msg) به‌روز درجا،
addpref/getpref/setpref/rmpref/ispref و ثبت انتخاب
uigetpref در همان رجیستری، ishandle و findobj با جفت
ویژگی-مقدار و gcbf/gcbo بی‌کال‌بک خالی و cla و movegui و
uiwait/uiresume و shg و inspect و printdlg و
pagesetupdlg و exportsetupdlg و uisave و uiload و
کامپوننت‌های برنامه. نام‌های غلط‌حروف گام ۷۶۶ همچنان
غایب و پین‌اند و ۱۲ نام غلط‌حروف تازه نیز در نگهبان پین
شد.

D1 نیمه‌بسته: class و isa و isobject و properties و
methods و get و set و isvalid و eq و ne و delete و close
و copyobj مستقل و ishandle و ishghandle و findobj و
والد/فرزند و انتساب ویژگی درجا برقرار است و روی ورودی
دیگر به رفتار پیشین واگذار می‌شود؛ هندل گرافیکی بومی و
رندر نیست و سنجاق دارد. D2 نیمه‌بسته: options مستند
questdlg/inputdlg و رجیستری ترجیح uigetpref/getpref
برقرار است؛ کاربر واقعی نیست و questdlg همیشه پیش‌فرض را
برمی‌گرداند و بستن با '' نیست و سنجاق ماند. D3 نیمه‌بسته:
MultiSelect سلولی و فیلتر چندالگویی و پوشهٔ پیش‌فرض و
uisave/uiload با FileExists واقعی برقرار است؛
فایل‌دیالوگ فایل‌سیستم را نمی‌بیند و لغو با ۰ نیست و
سنجاق ماند. D4 نیمه‌بسته: guidata روی هندل GUI و هندل
عددی شکل درجا اثر می‌گذارد و فراخوانی بی‌تخصیص داده را
نگه می‌دارد و guihandles فرزندان برچسب‌دار را میدان
می‌کند؛ روی ساختار ساده به رفتار پیشین واگذار می‌شود و
هندل بومی نیست و سنجاق دارد. D5 نیمه‌بسته: guide
‏FileExists واقعی و EditorOpen=0 صادقانه دارد و هندل شکل
می‌دهد؛ ویرایشگر GUIDE باز نمی‌شود و فایل .fig خوانده
نمی‌شود و سنجاق ماند. D6 نیمه‌بسته: مجموعهٔ ویژگی مستند
uicontrol و همتایان گسترش یافت (KeyPressFcn و مانند آن) و
get/set و انتساب درجا با به‌روز Area و NormalizedValue
برقرار است؛ رندر و اجرای callback نیست و سنجاق دارد. D7
نیمه‌بسته: waitbar(x,h,msg) درجا به‌روز می‌شود و
RawFraction مقدار داده‌شده را نگه می‌دارد و Fraction
بریدهٔ نمایشی است و uiprogressdlg RawValue دارد؛
پویانمایی نیست و Fraction همچنان بریده است و سنجاق ماند.
D8 نیمه‌بسته: printdlg و pagesetupdlg و exportsetupdlg و
uiaxes و uitable و uitree و کامپوننت‌های برنامهٔ مستند
ساخته شد؛ نحو نقطه‌دار matlab.ui.* نیست و سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: نام کلاس guide
و uialert به صورت matlab.ui.Figure، بازگشت ساختار
شبیه‌سازی‌شده از printdlg/pagesetupdlg/exportsetupdlg/
inspect/uiload، سلول هندل از findobj، ishandle عددی، gco
آخرین کامپوننت ساخته‌شده، پیش‌فرض‌های uispinner و
uigauge و uiknob و uilamp و uiswitch و uiaxes، نام
پیش‌فرض uisave، خطای getpref/setpref/rmpref روی ترجیح
نبوده، و میدان‌های شبیه‌سازی Id و Simulated و
ChildrenIds و RawFraction و EditorOpen و FileExists. هیچ
معنای ساختگی تمام‌بسته اعلام نشد.

۴ پین test_fuzz766 برداشته شد (D1 و D4 و D6 و D8) و ۴ پین
ماند (D2 کاربر واقعی، D3 لغو فایل‌دیالوگ، D5 ویرایشگر
GUIDE، D7 برش Fraction)؛ آن نگهبان اکنون ۹ تست دارد.
فازینگ خود گام: ۱۸۰ کیس و ۵٬۰۴۰ عنصر، ناهمخوانی ۰، سه
بذر ۷۶۹/۱۷۶۹/۲۷۶۹، در برابر مرجع مستقل فرم بستهٔ
NormalizedValue و Area و برش کسر و هویت هندل و guidata
درجا و شمار فرزند و findobj و ترجیح و انتخاب پیش‌فرض؛
بازاجرای سبد ۷۶۶: ۲۷۰ کیس و ۱۳٬۵۱۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat769: ۲۱ تست (۸ سنجاق مانده: هندل
بومی، بستن کاربر واقعی، لغو فایل‌دیالوگ، ویرایشگر GUIDE،
اجرای callback، Fraction خام، رابط نقطه‌دار matlab.ui.*،
چاپگر واقعی) و test_fuzz766: ۹ تست (۴ سنجاق).
نگهبان‌های test_compat765 و test_fuzz762 و
test_compat761 و test_fuzz758 نیز سبز ماندند تا تداخل
hookها و overrideهای عمومی سنجیده شود (۶۰ تست؛ فازینگ
۱۸۰ کیس و ۷٬۷۴۰ عنصر و ۲۷۰ کیس و ۱۶٬۴۷۰ عنصر و ۱۸۰ کیس
و ۷٬۵۶۰ عنصر و ۲۷۰ کیس و ۲۳٬۲۲۰ عنصر، ناهمخوانی ۰).
