# گام ۷۱۸ — ماندهٔ Antenna Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

هستهٔ آنتن در گام ۵۱۴ ساخته شد (dipole و monopole و
monopoleCylindrical و dipoleMeander و helix و
spiralArchimedean و patchMicrostrip و lumpedElement و سه
تابع تحلیلی) و نقص‌هایش در گام ۵۱۷ رسیدگی شد؛ نام Antenna
در PHASES-fa.md فقط در همان دو گام و اشارهٔ گام ۶۴۹ آمده
است و گام‌های اخیر لاین ۲ (Curve Fitting در ۷۱۴، Control
در ۷۱۰، Sensor Fusion در ۷۰۶، Radar در ۷۰۲ و پیش از آن‌ها)
به جعبه‌ابزارهای دیگر پرداخته‌اند، پس ماندهٔ کاتالوگ آنتن
از گام ۵۱۷ دست‌نخورده مانده بود. از فهرست آزمایشی نخست ۴۶
نام مستند در mr.BUILTINS غایب بود، بیش از نامزدهای دیگر
(Text Analytics با ۸ نام غایب، Image Processing با ۱۱،
Predictive Maintenance با ۸)؛ غیبت هر ۲۴ نام زیر پیش از
ساخت راستی‌آزمایی شد (جمع کل هنگام بررسی نهایی ۵۶۶۵ بود و
با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۲۴
است). قرارداد و پیش‌فرض هر نام از صفحه‌های رسمی MathWorks
Antenna Toolbox خوانده شد: rectangularArray با Size=[2 2]
و فاصله‌های 2 و Lattice='Rectangular' و Element دوقطبی؛
circularArray با NumElements=6 و Radius=1؛ conformalArray
با ElementPosition=[0 0 0;0 0 0.15] و Reference='feed'؛
infiniteArray با ScanAzimuth=0 و ScanElevation=90 و
Element بازتابنده؛ شش پچ patchMicrostripCircular و
Elliptical و Triangular و Insetfed و Enotch و Hnotch با
ابعاد مستند هر یک؛ dipoleCycloid؛ dipoleHelixMultifilar و
helixMultifilar با NumArms فقط ۲ یا ۴؛ wireStack با
Name='Dipole' و FeedLocation=[0 0 0] و FeedVoltage=1 و
FeedPhase=0؛ monopoleRadial و invertedL با قید مستند
Height/1001<Width<Height/4؛ invertedLcoplanar و
invertedFcoplanar؛ reflector با صفحهٔ 0.2x0.2 و
Spacing=0.075 و مجاز بودن Inf و صفر برای صفحهٔ زمین؛
reflectorCorner با صفحهٔ 0.2x0.4 و CornerAngle=90؛
reflectorCylindrical با قید مستند
Depth<=GroundPlaneLength/2؛ quadCustom با سه مدیر و
DirectorSpacing=0.0423 و ReflectorSpacing=0.0308 و
BoomLength=0.18؛ bicone و monocone با پیش‌فرض‌های مستند.
اشیا struct با فیلدهای مستندند؛ ویژگی نامستند و مقدار
ناسازگار با قید مستند خطای صریح می‌دهد و هیچ عددی ساخته
نشد: pifa (پیش‌فرض Height وریفای نشد) و coneangle2size
(فرمول از یک مثال گرد‌شدهٔ مستند قطعی درنمی‌آمد) و discone
و dipoleBlade و biquad و loopCircular و loopRectangular و
cloverleaf و dipoleCrossed و dipoleJ و dipoleVee و
bowtieRounded و lpda و rhombic و cassegrain و cavity و
مانند آن‌ها ساخته نشدند و در ماندهٔ کاتالوگ می‌مانند.
سیم‌کشی با glob خودکار ext_*.py در mr.py است؛ mr.py دست
نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۱۸ و ۱۷۱۸ و ۲۷۱۸) در برابر مرجع
مستقل اجرا شد: در هر کیس چهار سازنده با زیرمجموعهٔ تصادفی
از ویژگی‌های مستند و مقادیر معتبر بازنویسی شد (مقادیر
قیددار مانند Width نسبت به Height و Depth نسبت به طول
صفحه در بازهٔ مستند تولید شدند) و همهٔ فیلدهای عددی و
متنی خروجی با جدول پیش‌فرض مستند در تست سنجیده شد. نتیجه:
cases=360 elements=16658 mismatches=0
(پیش از ساخت هر ۲۴ نام غایب بود، پس ناهمخوانی ۱۶٬۶۵۸ به ۰
رسید). هر ۲۴ مثال راهنما و مثال‌های مستند (آرایهٔ
مستطیلی با عنصر bowtie، بازتابنده با صفحهٔ بی‌نهایت،
نمایش پیش‌فرض quadCustom و bicone و monocone و wireStack،
مثال invertedLcoplanar) و دوازده خطای اعتبارسنجی نیز اجرا
شد. تست نگهبان ۱۳ تست دارد: ۵ سبز و ۸ expectedFailure
برای D1 تا D8.

## نام‌های افزوده (۲۴)

rectangularArray، circularArray، conformalArray،
infiniteArray، patchMicrostripCircular،
patchMicrostripElliptical، patchMicrostripTriangular،
patchMicrostripInsetfed، patchMicrostripEnotch،
patchMicrostripHnotch، dipoleCycloid،
dipoleHelixMultifilar، helixMultifilar، wireStack،
monopoleRadial، invertedL، invertedLcoplanar،
invertedFcoplanar، reflector، reflectorCorner،
reflectorCylindrical، quadCustom، bicone، monocone.

## نام‌های ردشده (۲۵، بی‌سند/غلط‌حروف و پین‌شده در تست)

patchMicrostripENotch و patchMicrostripHNotch (صورت مستند
Enotch و Hnotch است) و logPeriodic (صورت مستند lpda است)
و pifaAntenna و coneAngle2Size و disconeAntenna و
arrayRectangular و patchCircular و microstripPatch و
antennaArray و yagiQuad و monopoleRadials (در فهرست رسمی
Antenna Toolbox نیستند)؛ RectangularArray و circulararray
و Bicone و Monocone و quadcustom و WireStack و Reflector
و reflectorcorner و dipolecycloid و helixmultifilar و
helixMultiFilar و dipoleHelixMultiFilar و invertedlcoplanar
(صورت غلط از نظر بزرگی و کوچکی حروف)؛ غیبتشان در تست
نگهبان پین شده است.

## انحراف‌ها D1 تا D8

- D1: صورت برهنهٔ بی‌پرانتز سازنده‌های تازه
  (a=rectangularArray) کار نمی‌کند؛ فهرست نام‌های برهنه در
  mr.py صریح است و این لاین آن را لمس نمی‌کند. صورت
  پرانتزی و جفت نام-مقدار کامل است.
- D2: اشیا struct‌اند؛ class نام کلاس مستند را نمی‌دهد
  ('struct' می‌دهد) و isa برای کلاس‌های تازه نادرست است،
  برخلاف ۱۸ کلاس گام‌های ۵۱۴ و ۵۱۷ که در mr.py بسته شدند.
- D3: تبدیل مستند wireStack(libant) ساخته نشد و خطای
  صریح می‌دهد؛ فقط صورت پیش‌فرض و جفت نام-مقدار wireStack
  هست و هیچ تبدیلی جعل نمی‌شود.
- D4: انتساب ویژگی پس از ساخت قید مستند را بازنمی‌سنجد
  (a.Width=10 روی monopoleRadial می‌گذرد)؛ قیدها فقط در
  سازنده اعمال می‌شوند، چون شیء struct است و setter ندارد.
- D5: Name در wireStack مستنداً فقط‌خواندنی است و فقط با
  روش نقطه‌ای عوض می‌شود، اما اینجا انتساب مستقیم
  می‌گذرد.
- D6: Conductor و Substrate به‌صورت نام ('PEC' و 'Air')
  یا struct داده‌شده نگه داشته می‌شوند، نه شیء metal و
  dielectric واقعی؛ پیش‌فرض مستند آن‌ها شیء است.
- D7: عنصر دوم پیش‌فرض conformalArray (bowtieTriangular)
  فیلد Length ندارد، چون پیش‌فرض مستند Length آن وریفای
  نشد و عدد ساختگی گذاشته نشد؛ FlareAngle=90 مستند است.
  پیش‌فرض WindingDirection در helixMultifilar نیز صریح
  وریفای نشد و 'CCW' هم‌خانواده با helix و
  dipoleHelixMultifilar گرفته شد.
- D8 (مرز واقعی موتور): تحلیل الکترومغناطیسی
  (pattern و impedance و design و show و mesh) برای
  عناصر تازه مدل تحلیلی ندارد و خطای صریح می‌دهد؛ حل‌گر
  MoM در تراز نیست و عدد ساختگی ساخته نمی‌شود. ماندهٔ
  کاتالوگ نیز هنوز بزرگ است (pifa و discone و
  dipoleBlade و biquad و حلقه‌ها و cloverleaf و
  coneangle2size و مانند آن‌ها) و برای گام‌های بعد
  می‌ماند.
