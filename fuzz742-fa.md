# گام ۷۴۲ — هستهٔ RF PCB Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها سنجیده شدند: Simulink Test و Requirements و
System Composer و AUTOSAR APIشان سراسر نقطه‌دار است
(sltest.* و slreq.* و systemcomposer.* و autosar.* که به
BUILTINS نمی‌رسند) و Vehicle Dynamics Blockset و
Simscape نام سادهٔ مستند غایبشان کمتر از بیست است
(Simscape فقط sscbuild و sscmirror و sscprotect و
sscclean و sscnew و صورت‌های قدیمی ssc_* و
subsystem2ssc و sl_postprocess) و Simulink Real-Time و
Embedded Coder و MATLAB Coder و GPU Coder و Simulink
Design Verifier و Polyspace در گام‌های پیشین صادقانه رد
شده بودند؛ هر دوازده رد شدند و RF PCB Toolbox برگزیده
شد که در هیچ فاز پیشین فازینگ نشده بود. غیبت هر ۳۰ نام
زیر پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد
(جمع کل هنگام بررسی ۵۹۱۷ بود و با لاین‌های موازی در
حرکت است؛ افزودهٔ این فایل دقیقاً ۳۰ است). قرارداد هر
نام از صفحه‌های رسمی MathWorks RF PCB خوانده شد:
pcbComponent با Name پیش‌فرض 'MyPCB' و BoardThickness
‏۰٫۰۰۱۶ و FeedDiameter ‏۰٫۰۰۲۵ و microstripLine با
Length ‏۰٫۰۲۰۰ و Width ‏۰٫۰۰۵۰ و Height ‏۰٫۰۰۱۶ و
GroundPlaneWidth ‏۰٫۰۳۰۰ و بستر Teflon و
coplanarWaveguide با Length ‏۰٫۰۲۳۱ و
coupledMicrostripLine با Length ‏۰٫۰۲۷۱ و Width
‏۰٫۰۰۵۱ و Spacing ‏۰٫۰۰۴۶ و wilkinsonSplitter با
PortLineLength ‏۰٫۰۰۶۰ و PortLineWidth ‏۰٫۰۰۴۹ و
SplitLineLength ‏۰٫۰۳۰۰ و SplitLineWidth ‏۰٫۰۰۲۸ و
Resistance ‏۱۰۰ و wilkinsonSplitterUnequal و
wilkinsonSplitterWideband با NumSections میان ۲ و ۷ و
couplerBranchline و couplerDirectional و
spiralInductor با InnerDiameter ‏۵e-4 و Width و
Spacing ‏۲٫۵e-4 و NumTurns ‏۴ و شکل‌های
traceRectangular و traceTee و traceCross و traceSpiral
و traceTapered و traceStep و radial و delta و curve و
pcbcascade و getZ0 برای سه خط انتقال و getZEven و
getZOdd و propagationDelay و rlgc و gerberWrite و
gerberRead و PCBReader و PCBWriter و pcbElement. موتور
واقعی RF PCB نیست: اشیاء struct با هستهٔ تحلیلی
رفتاری‌اند (میکرواستریپ Hammerstad-Jensen، CPW نگاشت
همدیس با انتگرال بیضوی کامل از راه AGM، خط کوپل‌شده با
عامل کوپلینگ نمایی exp(-Spacing/Height)، سلف مارپیچ
Wheeler اصلاح‌شده، RLGC بی‌تلف با R=G=0) و Gerber
رجیستری درون‌حافظه‌ای است؛ این مرز در D1 تا D8 ثبت است
و هیچ عددی ساخته نشد. نام‌های موجود dielectric و
metal و sparameters و design و area و show از آنِ
جعبه‌ابزارهای دیگرند و override نشدند. سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۴۲ و ۱۷۴۲ و ۲۷۴۲) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس میکرواستریپ و CPW
و خط کوپل‌شده با Width و Height و EpsilonR و Length و
Spacing تصادفی و سلف مارپیچ با NumTurns و قطر و پهنای
تصادفی و چهار شکل با ابعاد تصادفی ساخته شد و getZ0 و
propagationDelay و [R,L,G,C] و getZEven و getZOdd و
Inductance و OuterDiameter و Areaها و هویت‌های
sqrt(L/C)=Z0 و 1/sqrt(LC)=vp سنجیده شد؛ مرجع CPW با
scipy.special.ellipk مستقل از AGM پیاده‌سازی است.
نتیجه:
cases=270 elements=5130 mismatches=0
(پیش از ساخت هر ۳۰ نام غایب بود، پس ناهمخوانی ۵٬۱۳۰
به ۰ رسید). پیش‌فرض‌های مستند و ویرایش ویژگی روی عکس
لحظه‌ای و pcbcascade و pcbElement و رفت‌وبرگشت Gerber
و ده خطای اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست
دارد: ۵ سبز و ۸ expectedFailure برای D1 تا D8. نگهبان
گام ۷۳۸ نیز پس از این فایل سبز ماند (۱۳ تست،
ناهمخوانی ۰ از ۸٬۹۶۰).

## نام‌های افزوده (۳۰)

pcbComponent، microstripLine، coplanarWaveguide،
coupledMicrostripLine، wilkinsonSplitter،
wilkinsonSplitterUnequal، wilkinsonSplitterWideband،
couplerBranchline، couplerDirectional، spiralInductor،
traceRectangular، traceTee، traceCross، traceSpiral،
traceTapered، traceStep، radial، delta، curve،
pcbcascade، getZ0، getZEven، getZOdd،
propagationDelay، rlgc، gerberWrite، gerberRead،
PCBReader، PCBWriter، pcbElement.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

PCBComponent و MicrostripLine و CoplanarWaveguide و
CoupledMicrostripLine و WilkinsonSplitter و
SpiralInductor و TraceRectangular و getz0 و
propagationdelay و GerberWrite و pcbReader و
pcbwriter؛ غیبتشان در تست نگهبان پین شده است. نام‌های
مستند ساخته‌نشده (current و charge و mesh و layout و
shapes و feedCurrent و coupling و isolation و
directivity و inductance و capacitance و مانند آن‌ها)
در مانده می‌مانند و در D5 و D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: اشیاء struct‌اند نه کلاس‌های handle مستند؛
  class نام microstripLine را نمی‌دهد و نحو متدی و
  Layers و FeedLocations و BoardShape واقعی
  pcbComponent نیست و فقط شمار لایه و پورت ثبت می‌شود.
- D2: getZ0 پیش‌فرض مستند ۴۷٫۶۱۴۵ است (MoM/رفتاری
  MathWorks) و هستهٔ Hammerstad اینجا ۵۰٫۸۰ می‌دهد؛
  پراکندگی بسامدی و تلفات هادی و دی‌الکتریک و ضخامت
  فلز در Z0 و propagationDelay نیست.
- D3: gerberWrite و gerberRead و PCBReader و
  PCBWriter فایل واقعی نمی‌نویسند و نمی‌خوانند
  (رجیستری درون‌حافظه‌ای، نه Gerber و نه ODB++ و نه
  Allegro) و gerberRead فایل بیرونی را نمی‌شناسد.
- D4: design نام موجود جعبه‌ابزارهای دیگر است و
  ماژول fuzz حق override ندارد؛ پس design مستند RF
  PCB (طراحی حول بسامد و Z0 و LineLength) کار
  نمی‌کند و ابعاد فقط دستی با نام-مقدار تنظیم می‌شود.
- D5: sparameters نام موجود دیگری است و override
  نشد؛ تحلیل MoM/FEM و پارامتر S جزءها و coupling و
  isolation و directivity ساخته نشدند و rlgc بی‌تلف
  است (R=G=0، نه تلفات واقعی مس و زیرلایه).
- D6: عملگرهای بولی شکل (+ و - و &) و add و subtract
  و intersect مستند کار نمی‌کنند؛ شکل‌ها فقط Area
  تحلیلی ساده دارند و مش و چندضلعی واقعی نیست و
  Center با CenterX و CenterY ساده شده است.
- D7: Substrate و Conductor شیء dielectric و metal
  مستند به Z0 نمی‌رسند؛ فقط EpsilonR عددی اثر دارد و
  کاتالوگ مواد و LossTangent و چندلایهٔ زیرلایه نیست.
- D8 (مرز واقعی موتور): حل‌گر MoM/FEM و current و
  charge و feedCurrent و mesh و layout و show و
  gerber سه‌بعدی و تحلیل SI و PDN و IR-drop نیست؛
  هیچ‌یک شبیه‌سازی نشدند و صادقانه غایب‌اند.
