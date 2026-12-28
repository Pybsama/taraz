# گام ۷۵۸ — هستهٔ Simulink 3D Animation (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها سنجیده شدند: MATLAB Support Package for
Raspberry Pi Hardware هجده نام سادهٔ مستند غایب داشت و
Image Processing Toolbox هشت و Simulink Design
Verifier پانزده و Simulink Coder یازده و HDL Verifier
هشت و LEGO MINDSTORMS EV3 دوازده و Signal Integrity
Toolbox شش و Motor Control Blockset هفت و Simscape
Multibody هشت و Financial Instruments Toolbox دوازده و
Spreadsheet Link ده و ThingSpeak هشت و Parrot/Ryze
Drone یازده و BeagleBone Black پانزده و Datafeed
Toolbox هفت نام سادهٔ مستند غایب داشتند و MATLAB
Coder و Simulink Test و API کنونی sim3d نقطه‌دارند
(coder.* و sltest.* و sim3d.*)؛ هر هفده گروه رد شدند و
Simulink 3D Animation (رابط قدیمی VRML/X3D) برگزیده شد
که در هیچ فاز پیشین فازینگ نشده بود. غیبت هر ۳۲ نام
زیر پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل هنگام بررسی ۶۰۶۱ بود و با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۳۲ است). قرارداد هر
نام از صفحه‌های رسمی MathWorks خوانده شد: فهرست
تابع‌های VRML/X3D در یادداشت انتشار R2023b (vredit تا
vrview) و vrworld('robot_scene','new') و
[node,W,tforms]=vrinsertrobot(w,RBT) و
vrupdaterobot(RBT,tforms,config) و vrphysmod(
'my world.wrl','my model') و vrsetpref('DefaultViewer',
'web'/'factory') و vrview('filename','-internal'/'-web')
و r=vrrotmat2vec(m) و m=vrrotvec2mat(r) با
options.epsilon پیش‌فرض 1e-12 و رابطهٔ مختصات
[xm,ym,zm]=[xv,-zv,yv] و ویژگی‌های vrworld (Clients و
Figures و Nodes و Viewpoints). موتور واقعی
Simulink/Unreal نیست: صحنهٔ شبیه‌سازی‌شدهٔ struct با
هستهٔ تحلیلی است (تبدیل مختصات جایگشتی [x,-z,y] و
وارونش [x,z,-y]، چرخش محور-زاویهٔ رودریگز و وارونش با
رد ماتریس، چرخش میان دو بردار، جهت دید از پیش‌فرض
[0 0 -1]، ترکیب تبدیل گرهٔ والد و فرزند با چرخش و
مقیاس والد، IndexedFaceSet و patch با شاخص صفرمبنا و
جداکنندهٔ ‎-1، حجم و مساحت مش با قضیهٔ واگرایی،
پاک‌سازی CAD با حذف رأس تکراری و وجه تبهگن، سینماتیک
مستقیم زنجیرهٔ صفحه‌ای ربات، برش و ناحیهٔ مردهٔ
محورهای جوی‌استیک و SpaceMouse) و هیچ جهان VRML/X3D و
بیننده و دستگاه واقعی در کار نیست؛ این مرز در D1 تا
D8 ثبت است و هیچ عددی ساخته نشد. سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۵۸ و ۱۷۵۸ و ۲۷۵۸) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس نقطه و محور و
زاویهٔ چرخش و دو بردار و جهت دید و تبدیل گرهٔ والد و
فرزند و مش شش‌رأسی و طول و زاویهٔ لینک‌های ربات و
محورهای دستگاه و قاب پخش تصادفی ساخته شد و تبدیل
مختصات و رفت‌وبرگشت آن و ماتریس چرخش و وارونش و چرخش
میان دو بردار و جهت‌گیری و جهت دید و موقعیت جهانی
گره و حجم و مساحت و جعبهٔ مرزی مش و پاک‌سازی CAD و
تبدیل IndexedFaceSet و patch و سینماتیک ربات و
محورهای پردازش‌شده و مدت پخش سنجیده شد؛ مرجع چرخش
SciPy Rotation و بقیه فرم بستهٔ مستقل است. نتیجه:
cases=270 elements=23220 mismatches=0
(پیش از ساخت هر ۳۲ نام غایب بود، پس ناهمخوانی ۲۳٬۲۲۰
به ۰ رسید). جریان مستند جهان و ربات و بیننده و ترجیح
و ده خطای اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست
دارد: ۵ سبز و ۸ expectedFailure برای D1 تا D8.
نگهبان گام ۷۵۴ نیز پس از این فایل سبز ماند (ناهمخوانی
۰ از ۹٬۷۲۰).

## نام‌های افزوده (۳۲)

vredit، vrgetpref، vrsetpref، vrcadcleanup، vrimport،
vrphysmod، vrinsertrobot، vrupdaterobot، vrlib،
vrjoystick، vrspacemouse، vrcoordm2vr، vrcoordvr2m،
vrrotmat2vec، vrrotvec2mat، vrworld، vrdrawnow،
vrnode، vrclear، vrwho، vrwhos، vrfigure، vrgcf،
vrgcbf، vrclose، vrdir2ori، vrori2dir، vrrotvec،
vrifs2patch، vrpatch2ifs، vrplay، vrview.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

vrWorld و vrNode و vrFigure و vrDrawNow و vrWho و
vrClear و vrClose و vrRotVec و vrCoordM2VR و
vrgetprefs و vrworlds و vrjoysticks؛ غیبتشان در تست
نگهبان پین شده است. نام‌های مستند ساخته‌نشده
(vrinstall و vr.canvas و vr.utils.stereo3d و
sim3d.* و مانند آن‌ها) در مانده می‌مانند و در D8
ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: اشیاء struct‌اند نه شیء vrworld/vrnode/vrfigure؛
  vrworld فایل VRML/X3D واقعی بارگذاری نمی‌کند و class
  آن vrworld نیست و صحنه ثابت و شبیه‌سازی‌شده است.
- D2: گره هندل زندهٔ جهان نیست؛ نوشتن Translation روی
  گره در جهان دیده نمی‌شود و vrnode(world,name) گرهٔ
  موجود را از صحنه نمی‌خواند و ساختار تازه می‌سازد.
- D3: vrfigure و vrview و vrplay و vredit پنجره و
  بیننده و پخش‌کننده و ویرایشگر واقعی باز نمی‌کنند؛
  ساختار وضعیت با شمار و مدت تحلیلی برمی‌گردانند.
- D4: vrsetpref ترجیح را ماندگار نمی‌کند و vrgetpref
  بی‌ورودی همیشه پیش‌فرض کارخانه را می‌دهد؛ ترجیح فقط
  در ساختار برگشتی می‌نشیند و vrwho/vrwhos/vrclear
  رجیستری جهانی ندارند و فقط ساختار داده‌شده را
  می‌سنجند.
- D5: vrupdaterobot حالت ربات را درجا عوض نمی‌کند و
  vrclose و vrsetpref نیز ساختار تازه برمی‌گردانند؛
  فراخوانی بی‌تخصیص اثری ندارد و ربات rigidBodyTree
  واقعی نیست و زنجیرهٔ صفحه‌ای حول محور z است.
- D6: vrifs2patch و vrpatch2ifs گرهٔ IndexedFaceSet
  نمی‌گیرند؛ coordIndex و coord یا Faces و Vertices
  می‌گیرند و vrimport و vrcadcleanup فایل CAD واقعی
  نمی‌خوانند و مش داده‌شده را تحلیلی می‌سنجند و
  پاک می‌کنند.
- D7: vrjoystick و vrspacemouse دستگاه واقعی
  نمی‌خوانند؛ محورهای داده‌شده را با برش [-1,1] و
  ناحیهٔ مرده و حساسیت پردازش می‌کنند و شمار محور
  پیش‌فرض جوی‌استیک چهار است.
- D8 (مرز واقعی موتور): sim3d.* و vr.canvas و
  vr.utils.stereo3d و vrinstall و بلوک‌های VR Sink و
  VR Source و هم‌شبیه‌سازی Unreal و ضبط پویانمایی
  نیست؛ هیچ‌یک شبیه‌سازی نشدند و صادقانه غایب‌اند.
