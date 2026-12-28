# گام ۷۶۱ — سازگاری Simulink 3D Animation (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz758-fa.md در
ext_compat761.py رسیدگی شد: ۷ نام تازهٔ مستند رسمی
MathWorks (vrinstall و fields و capture و open و
reload و edit و sync؛ غیبت هر ۷ پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۶۱۰۲ راستی‌آزمایی شد و جمع با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۷
است) و ۴۴ override (۲۶ نام گام ۷۵۸: vredit و
vrgetpref و vrsetpref و vrcadcleanup و vrimport و
vrphysmod و vrinsertrobot و vrupdaterobot و
vrjoystick و vrspacemouse و vrrotmat2vec و
vrrotvec2mat و vrworld و vrdrawnow و vrnode و vrclear
و vrwho و vrwhos و vrfigure و vrgcf و vrgcbf و vrclose
و vrifs2patch و vrpatch2ifs و vrplay و vrview؛ شش نام
vrlib و vrcoordm2vr و vrcoordvr2m و vrdir2ori و
vrori2dir و vrrotvec دست‌نخورده ماندند؛ ۱۲ نام عمومی
class و isa و isobject و properties و methods و get و
set و isvalid و eq و ne و delete و copyobj؛ و
getfield و setfield و nodes و close و view و
interpolate با واگذاری به رفتار پیشین برای ورودی
غیر-VR)؛ ثبت با glob خودکار ext_compat* پس از
ext_fuzz758 و ext_compat757، mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد. قراردادها از صفحه‌های
رسمی MathWorks خوانده شد: ویژگی‌های vrworld در
vrworld/get (Clients و ClientUpdates و Canvases و
Description و Figures و FileName و Nodes و Open و
Record3D و Record3DFileName و Recording و RecordMode
و RecordInterval و RemoteView و Rendering و Time و
TimeSource و View و Viewpoints، با خواندنی/نوشتنی
بودن هر یک و بی‌حساسیت به حروف)، open(vrworld) با
شمارش باز و بستهٔ متناظر، getfield(vrnode,'field') و
translation_abs و rotation_abs گرهٔ Transform،
interpolate(Node,FieldName,NewValue,Shape,Duration,
FPS)، ویژگی‌های vrfigure (Antialiasing و CameraBound
و CameraDirection و CameraPosition و CaptureFileFormat
و CaptureFileName و ExaminePivotPoint و Record2D و
Rendering و Viewpoint و Wireframe و World)،
[node,W,tforms]=vrinsertrobot(parent,RBT) با node از
نوع vrnode و tforms سلولی و vrupdaterobot(RBT,tforms,
config) بی‌خروجی و درجا، و فهرست روش‌های vrworld و
vrnode و vrfigure (capture و close و delete و edit و
fields و get و getfield و isvalid و nodes و open و
reload و save و set و setfield و sync و view).
نام‌های غلط‌حروف گام ۷۵۸ همچنان غایب و پین‌اند و ۱۲
نام غلط‌حروف تازه نیز در نگهبان پین شد.

D1 نیمه‌بسته: class جهان vrworld و گره vrnode و شکل
vrfigure می‌دهد و ویژگی‌های مستند جهان و get و set و
properties و methods و isa و isobject و eq و ne و
isvalid و copyobj مستقل و delete و open و close با
شمارش و reload و edit و view و nodes برقرار است و روی
ورودی دیگر به رفتار پیشین واگذار می‌شود؛ فایل
VRML/X3D واقعی بارگذاری نمی‌شود و صحنه ثابت
شبیه‌سازی‌شده است و Open عددی گام ۷۵۸ ماند (مستند
'on'/'off' است) و هر دو سنجاق دارند. D2 نیمه‌بسته:
vrnode(world,name) گرهٔ موجود را از رجیستری جهان
می‌خواند و نوشتن Translation و Rotation و Scale و
translation و rotation و scale درجا در جهان دیده
می‌شود و موقعیت جهانی فرزند با حرکت والد به‌روز
می‌شود و fields و getfield و setfield و sync و
interpolate با مسیر خطی هست. D3 نیمه‌بسته: vrfigure
و vrview شیء vrfigure می‌دهند و vrgcf و vrgcbf شکل
کنونی رجیستری را می‌دهند و capture تصویر RGB تحلیلی
از موقعیت گره‌ها می‌سازد و close و vrclose درجا
می‌بندند؛ پنجره و بیننده و پخش‌کننده و ویرایشگر واقعی
باز نمی‌شود و سنجاق دارد. D4 نیمه‌بسته: vrsetpref
ترجیح را در رجیستری ماندگار می‌نشاند و vrgetpref
بی‌ورودی همان را می‌دهد و 'factory' به پیش‌فرض
برمی‌گرداند و vrwho و vrwhos رجیستری جهان‌ها را
می‌شمارند و vrclear جهان‌های بسته را از رجیستری
برمی‌دارد؛ ماندگاری میان نشست‌ها نیست. D5 نیمه‌بسته:
vrupdaterobot حالت ربات را درجا روی گره و tforms عوض
می‌کند و فراخوانی بی‌تخصیص اثر دارد و vrclose و
vrsetpref نیز درجا اثر می‌گذارند؛ ربات rigidBodyTree
واقعی نیست و زنجیرهٔ صفحه‌ای حول محور z است و طول
لینک‌های RBT یک فرض شده و سنجاق دارد. D6 نیمه‌بسته:
vrifs2patch گرهٔ IndexedFaceSet با coordIndex و coord
و vrimport گرهٔ مش واردشده را می‌گیرد و vrpatch2ifs
نام‌های faces و vertices را هم می‌پذیرد؛ فایل CAD
واقعی خوانده نمی‌شود و گرهٔ خالی هندسه ندارد و سنجاق
دارد. D7 نیمه‌بسته: vrjoystick و vrspacemouse
میدان‌های POV و Connected صادقانه (‎-1 و ۰،
بی‌سخت‌افزار) دارند و پردازش محور گام ۷۵۸ ماند؛
دستگاه واقعی خوانده نمی‌شود و شمار محور پیش‌فرض چهار
است و سنجاق دارد. D8 نیمه‌بسته: vrinstall مستند هست
و وضعیت نصب شبیه‌سازی‌شده می‌دهد؛ sim3d.* و vr.canvas
و vr.utils.stereo3d و بلوک‌های VR Sink و VR Source و
هم‌شبیه‌سازی Unreal نیست و سنجاق دارد. حدس‌های
برچسب‌خورده در docstring فایل‌اند: یکتایی جهان هم‌نام
فایل، فهرست properties و methods هر کلاس،
پیش‌فرض‌های ویژگی vrfigure، تصویر capture و فرافکنی
آن، پیش‌فرض‌های interpolate و شکل smooth، معنای
sync، طول یک لینک‌های RBT، میدان‌های tforms افزون بر
سلول تبدیل‌ها، POV و Connected دستگاه، وضعیت
vrinstall، و خطای open و edit روی نام فایل (در متلب
ویرایشگر باز می‌شود). هیچ معنای ساختگی تمام‌بسته
اعلام نشد.

۵ پین test_fuzz758 برداشته شد (D1 و D2 و D3 و D4 و
D5) و ۳ پین ماند (D6 هندسهٔ گرهٔ IndexedFaceSet خالی
و D7 سخت‌افزار جوی‌استیک و D8 sim3d/Unreal)؛ آن
نگهبان اکنون ۱۳ تست دارد. فازینگ خود گام: ۱۸۰ کیس و
۷٬۵۶۰ عنصر، ناهمخوانی ۰، سه بذر ۷۶۱/۱۷۶۱/۲۷۶۱، در
برابر مرجع مستقل SciPy Rotation برای موقعیت و چرخش
جهانی گره و فرم بستهٔ سینماتیک ربات و تبدیل
IndexedFaceSet و patch و فرافکنی capture و مسیر
interpolate و ناحیهٔ مردهٔ جوی‌استیک؛ بازاجرای سبد
۷۵۸: ۲۷۰ کیس و ۲۳٬۲۲۰ عنصر، ناهمخوانی ۰. نگهبان
test_compat761: ۲۰ تست (۸ سنجاق مانده: بارگذاری فایل
واقعی، Open رشته‌ای، پنجرهٔ بومی، هندسهٔ گرهٔ خالی،
سخت‌افزار جوی‌استیک، sim3d/Unreal، edit روی نام
فایل، دسترسی پس از delete) و test_fuzz758: ۱۳ تست
(۳ سنجاق). نگهبان‌های test_compat757 و test_fuzz754
نیز سبز ماندند (مجموع آن دو و سبد ۷۵۸: ۴۲ تست، ۱۴
سنجاق؛ فازینگ ۱۸۰ کیس و ۵٬۲۲۰ عنصر و ۲۷۰ کیس و
۹٬۷۲۰ عنصر، ناهمخوانی ۰) تا تداخل hookها و
overrideهای عمومی سنجیده شود.
