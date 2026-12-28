# گام ۷۶۵ — سازگاری External Interfaces متلب (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz762-fa.md در
ext_compat765.py رسیدگی شد: ۴ نام تازهٔ مستند رسمی
MathWorks (actxcontrol و actxcontrollist و propedit
و setdatatype؛ غیبت هر ۴ پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۶۱۴۹ راستی‌آزمایی شد و جمع با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۴
است) و ۵۴ override (هر ۴۰ نام گام ۷۶۲؛ ۱۲ نام عمومی
class و isa و isobject و properties و methods و get و
set و isvalid و eq و ne و delete و copyobj؛ و
getfield و setfield با واگذاری به رفتار پیشین برای
ورودی غیر-External-Interfaces، از جمله اشیای VR گام
۷۶۱)؛ ثبت با glob خودکار ext_compat* پس از
ext_fuzz762 و ext_compat761، mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد. قراردادها از صفحه‌های
رسمی MathWorks خوانده شد: libisloaded(libname)
کتابخانهٔ بارگذاری‌شده را با نام می‌بیند و
unloadlibrary(libname) و calllib(libname,funcname,...)
و libfunctions(libname) نام بارگذاری‌شده را
می‌پذیرند، setdatatype(p,datatype) و
setdatatype(p,datatype,dims)، javaaddpath(dpath,
'-end') ماندگار در مسیر کلاس پویا و
javaclasspath('-dynamic') و javaclasspath(dpath)
نشاندن مسیر پویا و javarmpath(dpath)، متدهای
java.util.ArrayList (add و remove و clear و isEmpty و
contains و indexOf و size و get) و java.lang.String
(toUpperCase و toLowerCase و trim و substring صفرمبنا
و equals و startsWith و endsWith و replace) و
java.lang.Math (cbrt و log10 و atan2 و toRadians و
toDegrees و sinh و cosh و tanh و asin و acos و atan)،
registerevent(h,'Open',handler) درجا و
actxcontrol(progID,position) و actxcontrollist و
propedit(h)، pyrun با import math و math.sqrt،
mexhost با فرایند جدا و terminate(pe). نام‌های
غلط‌حروف گام ۷۶۲ همچنان غایب و پین‌اند و ۱۲ نام
غلط‌حروف و بی‌سند تازه نیز در نگهبان پین شد
(addassembly و actxcontrolselect حذف‌شده از جملهٔ
آن‌ها).

D1 نیمه‌بسته: class کتابخانه ExtLibrary و اشاره‌گر
ExtLibPointer و ساختار ExtLibStruct و شیء Java نام
کلاس Java و شیء COM به صورت COM.ProgID و بقیه نام
Type خود را می‌دهند و get و set و properties و
methods و isa و isobject و eq و ne و isvalid و
copyobj مستقل و delete و نحو متدی برقرار است و روی
ورودی دیگر به رفتار پیشین واگذار می‌شود؛ شیء بومی
کتابخانه/Java/COM نیست و سنجاق دارد. D2 نیمه‌بسته:
رجیستری کتابخانه ماندگار است و libisloaded با نام و
alias و calllib و libfunctions با نام و
unloadlibrary با نام کار می‌کند و تخلیه درجا Loaded
را صفر می‌کند؛ کتابخانهٔ C واقعی بارگذاری نمی‌شود و
هدر خوانده نمی‌شود و خروجی نخست loadlibrary ساختار
کتابخانه ماند نه notfound مستند و هر دو سنجاق دارند.
D3 نیمه‌بسته: libpointer و libstruct آدرس
شبیه‌سازی‌شدهٔ ناصفر و یکتا می‌گیرند و انتساب Value
با برش نوع C و به‌روز اندازهٔ بایت درجا اثر می‌گذارد
و setdatatype نوع و ابعاد را عوض می‌کند و
addDoubleRef اشاره‌گر را درجا دوبرابر می‌کند؛ حافظهٔ
واقعی C و آدرس واقعی نیست و سنجاق دارد. D4
نیمه‌بسته: مسیر کلاس پویای Java در رجیستری ماندگار
است و javaaddpath و javarmpath و
javaclasspath('-dynamic'/'-static'/'-all') و نشاندن
با javaclasspath(dpath) برقرار است و متدهای
ArrayList درجا و String و Math گسترش یافت؛ JVM
واقعی نیست و کلاس ناشناخته خطا نمی‌دهد و EDT نخ جدا
نیست و usejava همیشه ۱ است و سنجاق دارد. D5
نیمه‌بسته: registerevent و unregisterevent شیء COM
را درجا عوض می‌کنند و فراخوانی بی‌تخصیص اثر دارد و
actxcontrol و actxcontrollist و propedit هست و
actxGetRunningServer روی نمونهٔ در حال اجرا همان شیء
را می‌دهد؛ COM و .NET ویندوزی واقعی نیست و سنجاق
دارد. D6 نیمه‌بسته: pyrun زیرمجموعهٔ امن
گسترش‌یافته را ارزیابی می‌کند (import math و
from math import و math.* و انتساب مرکب و مقایسه و
فهرست عددی و sum و min و max و len و round و int و
float) و pyrunfile فایل .py موجود را با همان
زیرمجموعه واقعاً می‌خواند و اجرا می‌کند و terminate
درجا اثر می‌گذارد؛ مفسر Python واقعی و importهای
دیگر نیست و pyenv میان فراخوانی‌ها ماندگار نیست و
سنجاق دارد. D7 نیمه‌بسته: mexhost PID
شبیه‌سازی‌شدهٔ مثبت و یکتا و وضعیت running می‌گیرد و
delete آن را نامعتبر می‌کند؛ mex کامپایل نمی‌کند و
فرایند واقعی ساخته نمی‌شود و mexext همیشه mexa64
سکوی شبیه‌سازی‌شدهٔ لینوکس است و سنجاق دارد. D8
بسته نشد: NET.addAssembly و NET.unloadAssembly و
py.* و matlab.mex.MexHost و نحو نقطه‌دار کلاس
Java/COM و actxcontrolselect حذف‌شده نیست و
addassembly سادهٔ بی‌سند ساخته نشد و سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: نام کلاس
ExtLibrary و COM.ProgID، پایهٔ آدرس و PID
شبیه‌سازی‌شده، یکتایی مسیر کلاس تکراری، موقعیت
پیش‌فرض actxcontrol، فهرست actxcontrollist
شبیه‌سازی‌شده، وضعیت running میزبان MEX، خطای
calllib و libfunctions و unloadlibrary روی نام
بارگذاری‌نشده، و بازگشت شیء موجود در
actxGetRunningServer. هیچ معنای ساختگی تمام‌بسته
اعلام نشد.

۷ پین test_fuzz762 برداشته شد (D1 تا D7) و ۱ پین
ماند (D8 رابط نقطه‌دار .NET)؛ آن نگهبان اکنون ۶ تست
دارد. فازینگ خود گام: ۱۸۰ کیس و ۷٬۷۴۰ عنصر،
ناهمخوانی ۰، سه بذر ۷۶۵/۱۷۶۵/۲۷۶۵، در برابر مرجع
مستقل برش NumPy با پهنای ثابت و فرم بستهٔ تراز و
پدینگ ساختار C و هش رشتهٔ Java و متدهای ArrayList و
String و Math و ارزیابی math در پایتون و رجیستری
کتابخانه و مسیر کلاس و رویداد COM درجا؛ بازاجرای
سبد ۷۶۲: ۲۷۰ کیس و ۱۶٬۴۷۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat765: ۲۱ تست (۸ سنجاق مانده:
کتابخانهٔ C واقعی، خروجی notfound، کلاس JVM واقعی،
هندل بومی COM، پایتون کامل، ماندگاری pyenv، کامپایل
MEX، رابط نقطه‌دار .NET) و test_fuzz762: ۶ تست (۱
سنجاق). نگهبان‌های test_compat761 و test_fuzz758 و
test_compat757 و test_fuzz754 نیز سبز ماندند تا
تداخل hookها و overrideهای عمومی سنجیده شود
(فازینگ ۱۸۰ کیس و ۷٬۵۶۰ عنصر و ۲۷۰ کیس و ۲۳٬۲۲۰
عنصر و ۱۸۰ کیس و ۵٬۲۲۰ عنصر و ۲۷۰ کیس و ۹٬۷۲۰
عنصر، ناهمخوانی ۰).
