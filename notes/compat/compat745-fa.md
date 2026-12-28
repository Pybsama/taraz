# گام ۷۴۵ — سازگاری RF PCB Toolbox (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz742-fa.md در
ext_compat745.py رسیدگی شد: ۴ نام تازهٔ مستند
(current و charge و layout و feedCurrent؛ غیبت هر ۴
پیش از ساخت در برابر mr.BUILTINS با جمع کل ۵۹۸۰
راستی‌آزمایی شد و جمع با لاین‌های موازی در حرکت است)
و ۵۰ override (۳۰ نام گام ۷۴۲ روی رجیستری کناری، و
۲۰ نام عمومی design و sparameters و area و show و
mesh و add و subtract و intersect و copyobj و class
و isa و isobject و properties و methods و get و set
و isvalid و eq و ne و delete با واگذاری به رفتار
پیشین برای غیر-RF-PCB)؛ ثبت با glob خودکار
ext_compat*، mr.py دست نخورد. قراردادها از صفحه‌های
رسمی MathWorks خوانده شد: کلاس‌های هم‌نام سازنده،
design حول بسامد با Z0 و LineLength، sparameters جزء
در بسامد، gerberWrite و gerberRead فایل Gerber،
Substrate از جنس dielectric و Conductor از جنس
metal، عملگرهای + و - و & شکل‌ها و add و subtract و
intersect و area، و current و charge و layout و
show و mesh و feedCurrent. نام‌های shapes و coupling
و isolation و directivity و inductance و capacitance
به صورت تابع ساخته نشدند (سند تابع‌بودنشان در این گام
قطعی نشد) و صادقانه غایب و در نگهبان پین‌اند؛ coupling
و isolation و directivity ویژگی کوپلرها و Inductance
و Capacitance ویژگی spiralInductor شدند و نام‌های
غلط‌حروف گام ۷۴۲ همچنان غایب و پین‌اند.

D1 بسته: class نام مستند هر جزء را می‌دهد
(microstripLine و مانند آن)، نحو متدی m.getZ0 و
m.design و get و set و properties و methods و isa و
isobject و eq و ne و isvalid و copyobj مستقل و
delete برقرار است و pcbComponent فیلدهای Layers و
FeedLocations و BoardShape و FeedViaModel و
ViaLocations و ViaDiameter دارد؛ شیء واقعی کلاس نیست
و دسترسی ویژگی پس از delete خطا نمی‌دهد و سنجاق دارد
و class pcbcascade حدس برچسب‌خورده است. D2
نیمه‌بسته: getZ0 و propagationDelay با بسامد
پراکندگی رفتاری Getsingerگونه دارد (Z0 با بسامد کم و
تأخیر زیاد می‌شود) و rlgc با Substrate و Conductor
صریح تلفات هادی و دی‌الکتریک دارد (R و G مثبت و
هویت sqrt(L/C)=Z0(f))، ولی getZ0 پیش‌فرض مستند
۴۷٫۶۱۴۵ (MoM) با هستهٔ Hammerstad اینجا ۵۰٫۸۰
می‌شود و سنجاق گام ۷۴۲ ماند و شیء پیش‌فرض بی‌مادهٔ
صریح همچنان ایستا و بی‌تلف است چون سبد فازینگ ۷۴۲
بر آن بنا شده است؛ گسستگی دو شاخهٔ Hammerstad در
u=1 با نوار باریک هموار شد تا design هدف‌های درون
پرش را بزند. D3 بسته: gerberWrite فایل واقعی
RS-274X می‌نویسد (FS و MO و ناحیهٔ G36/G37 و
M02) و gerberRead آن و Gerber بیگانهٔ ساده را
می‌خواند (کران و مساحت ناحیه و نوع جزء) و PCBReader
و PCBWriter روی همان فایل کار می‌کنند؛ ODB++ و
Allegro نیست و سنجاق دارد. D4 بسته: design برای
خط‌ها و wilkinson و branchline و couplerDirectional
و spiralInductor ابعاد را از بسامد و Z0 و LineLength
و Coupling و Inductance حل می‌کند (design مستند
میکرواستریپ در ۳ گیگاهرتز و Z0 برابر ۷۰ پهنای
۰٫۰۰۳۰۰۰۵ می‌دهد و اصل دست‌نخورده می‌ماند) و روی
آنتن به رفتار پیشین واگذار می‌شود؛ واحد LineLength
موج‌راهنما حدس برچسب‌خورده است. D5 نیمه‌بسته:
sparameters تحلیلی خط انتقال (ABCD) و شبکهٔ گرهی
wilkinson و branchline و مد زوج/فرد کوپل‌شده و سلف
سری و آبشار است (wilkinson طراحی‌شده در بسامد مرکزی
S11 نزدیک صفر و |S21| برابر ۱/√۲ و ایزولاسیون صفر،
branchline هر دو خروجی ۱/√۲، کوپل‌شده متقابل و
یونیتاری) و روی داده و فایل به رفتار پیشین واگذار
می‌شود، ولی MoM/FEM نیست و coupling و isolation و
directivity ویژگی در بسامد مرکزی‌اند نه تابع. D6
بسته: + و - و & و add و subtract و intersect
شکل‌ها با مساحت دقیق چندضلعی (برش قائم و بازه‌ها؛
اجتماع و تفاضل و اشتراک مستطیل‌های هم‌پوشان دقیق) و
area و Center دوسویه برقرار است و روی polyshape
واگذار می‌شود؛ شکل خمیده چندضلعی تقریبی است و
مساحت بولی آن تقریبی می‌ماند و سنجاق دارد. D7 بسته:
Substrate dielectric و Conductor metal در سازنده و
انتساب و ویرایش تودرتو به Z0 و تلفات می‌رسند
(Teflon به FR4 امپدانس را از ۵۰٫۸۰ به ۳۵٫۱۳
می‌رساند)، سلول چندلایهٔ Substrate میانگین
ضخامت‌وزن گذردهی می‌دهد و Layers چندلایهٔ
pcbComponent گذردهی مؤثر و NumLayers را می‌سازد؛
کاتالوگ مواد و ناهمسانگردی نیست. D8 نیمه‌بسته:
current و charge پروفایل تحلیلی موج رونده (۵۱ نقطه،
|I| ثابت در خط بی‌تلف) و feedCurrent از Zin با
تحریک ۱ ولت حدسی و layout و show خلاصهٔ هندسه است
و mesh بی‌خروجی یادداشت صریح می‌دهد و با خروجی خطای
صادقانه؛ حل‌گر MoM و مش واقعی و نمودار سه‌بعدی نیست
و سنجاق ماند. حدس‌های برچسب‌خورده در docstring
فایل‌اند: شکل خروجی current و charge و layout،
تحریک ۱ ولت feedCurrent، تقریب خط انتقال
pcbComponent در sparameters، فعال‌شدن تلفات فقط با
مادهٔ صریح، واحد LineLength، و نظر G04 در Gerber
برای نوع جزء. هیچ معنای ساختگی تمام‌بسته اعلام نشد.

۷ پین test_fuzz742 برداشته شد (D1 و D3 و D4 و D5 و
D6 و D7 و D8) و ۱ پین ماند (D2)؛ آن نگهبان اکنون ۶
تست دارد. فازینگ خود گام: ۱۸۰ کیس و ۳٬۷۸۰ عنصر،
ناهمخوانی ۰، سه بذر ۷۴۵/۱۷۴۵/۲۷۴۵، در برابر مرجع
مستقل design و ABCD و بولی مستطیلی با فشرده‌سازی
مختصات و RLGC تلفاتی و رفت‌وبرگشت Gerber؛ بازاجرای
سبد ۷۴۲: ۲۷۰ کیس و ۵٬۱۳۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat745: ۲۱ تست (۹ سنجاق مانده: Z0
MoM، مش MoM، ODB++، تابع‌های coupling و inductance
و shapes، دسترسی پس از delete، class آبشار، بولی
خمیدهٔ دقیق) و test_fuzz742: ۶ تست (۱ سنجاق).
نگهبان‌های test_compat741 و test_compat737 نیز سبز
ماندند (۳۵ تست، ۱۲ سنجاق؛ فازینگ ۱۸۰ کیس و ۳٬۲۴۸
عنصر و ۱۸۰ کیس و ۱٬۸۶۵ عنصر، ناهمخوانی ۰) تا تداخل
hookها و overrideهای عمومی سنجیده شود.
