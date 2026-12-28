# گام ۷۶۲ — هستهٔ External Interfaces متلب (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها سنجیده شدند: Debug/Profile ده نام سادهٔ مستند
غایب داشت و Simulink core remainder پنج و Tall/Datastore
هشت و Trading Toolbox پنج و Filter Design legacy هشت و
MATLAB Mobile Sensors هفت و Simulink Desktop Real-Time
سه و Simscape base پنج و Model Advisor یک و Simulink
PLC Coder یک و Polyspace یک و Statistics/ML remainder
چهارده و Optimization problem-based پنج و Deep Learning
remainder شش و Unit Test دو نام سادهٔ مستند غایب داشتند
و APIهای NET.addAssembly و py.* و matlab.unittest.* و
Advisor.* نقطه‌دارند؛ هر پانزده گروه رد شدند. GUIDE/UI
dialogs با ۲۶ و Preferences/Environment با ۲۴ نام سادهٔ
غایب نیز واجد شرایط‌اند و برای گام‌های بعد می‌مانند؛
External Interfaces (رابط‌های بیرونی هستهٔ متلب: C و
Java و COM و .NET و Python و MEX) برگزیده شد که در هیچ
فاز پیشین فازینگ نشده بود. غیبت هر ۴۰ نام زیر پیش از
ساخت در برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام
بررسی ۶۱۰۲ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ
این فایل دقیقاً ۴۰ است). قرارداد هر نام از صفحه‌های
رسمی MathWorks خوانده شد: loadlibrary(libname,hfile) و
calllib(lib,func,args) و libisloaded('shrlibsample') و
libpointer/libstruct و فهرست Call Java from MATLAB
(isjava تا jenv) و javaObject('java.util.ArrayList') و
javaMethod('now','java.time.Instant') و
javaaddpath(dpath,'-end') و فهرست Use COM Objects
(actxserver تا isinterface) و h=actxserver(
'Excel.Application') و actxGetRunningServer و
dotnetenv("core") و pyenv/pyrun/pyrunfile/pyargs و
PythonEnvironment و terminate و mex/mexext (پسوند
mexa64 لینوکس) و mexhost. موتور واقعی نیست: هیچ
کتابخانهٔ C و JVM و COM و .NET و مفسر Python و کامپایلر
MEX در کار نیست؛ هستهٔ تحلیلی درحافظه است (برش و پیچش
نوع‌های C با پهنای ثابت و تراز و پدینگ ساختار C، هش
رشتهٔ Java با h=31h+c و پیچش int32 و توابع Math و
ArrayList و String، شمار رویدادهای COM، ارزیابی امن
زیرمجموعهٔ حسابی pyrun با ** و // و %، نام‌گذاری خروجی
MEX با پسوند سکو) و این مرز در D1 تا D8 ثبت است و هیچ
عددی ساخته نشد. سیم‌کشی با glob خودکار ext_*.py در
mr.py است؛ mr.py دست نخورد و وابستگی تازه‌ای افزوده
نشد.

فازینگ سه‌بذری (بذرهای ۷۶۲ و ۱۷۶۲ و ۲۷۶۲) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس مقدارهای اشاره‌گر
int16 و فیلدهای ساختار int8/double/int16 و بردارهای
کتابخانه و واژهٔ Java و عناصر ArrayList و ابعاد آرایهٔ
Java و مسیرهای jar و ضرایب pyargs/pyrun تصادفی ساخته
شد و برش نوع و آفست و اندازه و پدینگ ساختار و توابع
کتابخانهٔ نمونه و هش و طول رشته و get و charAt صفرمبنا
و pow و hypot و شمار و بایت آرایه و طول مسیر کلاس و
شمار رویداد COM و خروجی‌های pyrun و نام خروجی MEX
سنجیده شد؛ مرجع برش NumPy با پهنای ثابت و بقیه فرم
بستهٔ مستقل است. نتیجه:
cases=270 elements=16470 mismatches=0
(پیش از ساخت هر ۴۰ نام غایب بود، پس ناهمخوانی ۱۶٬۴۷۰
به ۰ رسید). جریان مستند shrlibsample و Excel و Java و
دوازده خطای اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست
دارد: ۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۴۰)

loadlibrary، unloadlibrary، calllib، libfunctions،
libfunctionsview، libisloaded، libpointer، libstruct،
isjava، javaaddpath، javaArray، javachk، javaclasspath،
javaMethod، javaMethodEDT، javaObject، javaObjectEDT،
javarmpath، usejava، jenv، JavaEnvironment، actxserver،
actxGetRunningServer، eventlisteners، registerevent،
unregisterevent، iscom، isevent، isinterface،
dotnetenv، NETEnvironment، pyenv، pyrun، pyrunfile،
pyargs، PythonEnvironment، terminate، mex، mexext،
mexhost.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

LoadLibrary و callLib و libPointer و javaobject و
JavaMethod و actxServer و isJava و pyEnv و mexExt و
dotnetEnv و libisLoaded و javaAddPath؛ غیبتشان در تست
نگهبان پین شده است. نام‌های مستند ساخته‌نشده
(NET.addAssembly و NET.unloadAssembly و py.* و
matlab.mex.MexHost و actxcontrol و actxcontrollist و
actxcontrolselect حذف‌شده و مانند آن‌ها) در مانده
می‌مانند و در D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: اشیاء struct‌اند نه شیء کتابخانه/Java/COM؛
  class آن‌ها struct است و هویت و هندل زنده نیست.
- D2: کتابخانهٔ C واقعی بارگذاری نمی‌شود؛ loadlibrary
  هدر نمی‌خواند و calllib فقط توابع نمونهٔ شبیه‌سازی‌شده
  را می‌خواند و libisloaded با نام متن همیشه ۰ است چون
  رجیستری جهانی نیست و خروجی نخست loadlibrary ساختار
  کتابخانه است نه notfound مستند.
- D3: libpointer و libstruct حافظه و آدرس واقعی ندارند؛
  Address همیشه ۰ است و فقط برش نوع و تراز و پدینگ
  تحلیلی سنجیده می‌شود.
- D4: JVM نیست؛ javaObject و javaMethod فقط کلاس‌های
  شبیه‌سازی‌شدهٔ String و ArrayList و Math را می‌شناسند
  و javaaddpath در javaclasspath ماندگار نمی‌شود و
  EDT نخ جدا نیست و usejava همیشه ۱ است.
- D5: COM و .NET ویندوزی نیست؛ actxserver و dotnetenv
  ساختار وضعیت‌اند و registerevent و unregisterevent
  شیء را درجا عوض نمی‌کنند و ساختار تازه برمی‌گردانند.
- D6: مفسر Python نیست؛ pyrun فقط زیرمجموعهٔ حسابی امن
  انتساب را ارزیابی می‌کند و pyrunfile فایل را نمی‌خواند
  و اجرا نمی‌کند و pyenv ماندگار نیست و terminate
  ساختار تازه برمی‌گرداند.
- D7: mex کامپایل نمی‌کند و mexhost فرایندی نمی‌سازد و
  mexext همیشه mexa64 سکوی شبیه‌سازی‌شدهٔ لینوکس است.
- D8 (مرز واقعی موتور): NET.addAssembly و
  NET.unloadAssembly و py.* و matlab.mex.MexHost و
  نحو نقطه‌دار کلاس Java/COM و actxcontrol و
  actxcontrollist و actxcontrolselect حذف‌شده نیست؛
  هیچ‌یک شبیه‌سازی نشدند و صادقانه غایب‌اند.
