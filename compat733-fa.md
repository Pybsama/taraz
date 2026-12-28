# گام ۷۳۳ — سازگاری OPC / Industrial Communication Toolbox (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz730-fa.md در
ext_compat733.py رسیدگی شد: ۳ نام تازهٔ مستند
(removenode و cleareventlog و flatnamespace؛ غیبت هر ۳
پیش از ساخت در برابر mr.BUILTINS با جمع کل ۵۸۵۴
راستی‌آزمایی شد) و ۶۰ override (۳۶ نام گام ۷۳۰ روی
رجیستری کناری با IDهای همان گام، و ۲۴ نام عمومی
connect و disconnect و read و write و delete و class
و isa و isobject و properties و methods و refresh و
start و stop و invoke و resample و double و addnode و
copyobj و obj2mfile و isvalid و propinfo و get و set
و opchelp با واگذاری به رفتار پیشین برای غیرOPC)؛ ثبت
با glob خودکار ext_compat*، mr.py دست نخورد.
isBad و isUncertain و isCalculated و unsubscribe و
cancelSubscription و callMethod در صفحه‌های رسمی
MathWorks یافت نشدند و ساخته نشدند و ردشان در نگهبان
پین است؛ addnode نام موجود گراف بود و override شد.

D1 نیمه‌بسته: آغاز DA و HDA با Status برابر
'disconnected' و UA با 'Disconnected' و ServerState
برابر '<Not connected>' است، connect و disconnect و
گردش‌کار مستند read(itm) با ساختار ItemID و Value و
Quality متنی 'Good: Non-specific' و TimeStamp بردار
تاریخ شش‌عنصری و write(itm,v) و write گروه کار
می‌کند و پس از disconnect صریح عملیات خطا می‌دهد و
connect به میزبان غیرمحلی خطا می‌دهد؛ ماندهٔ
برچسب‌خورده این است که نخستین عملیات سروری روی
کلاینت تازه خودکار وصل می‌کند (برای نشکستن سبد گام
۷۳۰) حال آنکه سند connect صریح می‌خواهد و سنجاق
دارد. D2 نیمه‌بسته: class نام‌های مستند opcda و
dagroup و daitem و opchda و opc.ua.Client و
opc.ua.Node و opc.ua.Subscription و opc.ua.QualityID
و opc.hda.Data و opc.hda.AggregateTypes و
opc.hda.ItemAttributes و opc.ua.ServerInfo را می‌دهد،
نحو متدی da.addgroup و g.additem و i.read() و
h.readRaw و ua.readValue و n.writeValue با فیلد
handle برقرار است، delete و isvalid و get و set و
propinfo و copyobj و obj2mfile کار می‌کند، Active
با 'on' و 'off' است و ویژگی فقط‌خواندنی با hook
انتساب خطا می‌دهد؛ شیء واقعی کلاس نیست و دسترسی
ویژگی پس از delete خطا نمی‌دهد و سنجاق دارد. D3
نیمه‌بسته: flatnamespace و cleareventlog افزوده شد
و connect غیرمحلی خطا می‌دهد؛ کشف سرور واقعی نیست،
opcserverinfo میزبان دیگر خالی می‌دهد و هر ServerID
روی localhost پذیرفته می‌شود و سنجاق ماند. D4
نیمه‌بسته: flatnamespace فضای نام DA را ۱۲ آیتم و
درخت UA را ۱۲ گره تخت می‌کند؛ فضای نام ثابت
دوازده‌آیتمی و شاخص فضای نام StaticData دو است نه
سهٔ مثال مستند Prosys و browseها GUI ندارند و سنجاق
ماند. D5 نیمه‌بسته: کیفیت readValue شیء
opc.ua.QualityID با Value و Name شد و isGood و
isRaw و isInterpolated روی آن و روی کد عددی کار
می‌کند، resample با linear و hold و nearest و
spline و pchip و double روی دادهٔ تاریخی ساخته شد و
ورودی datetime و duration در خواندن‌های تاریخی
پذیرفته می‌شود؛ timestamp خروجی هنوز datenum است نه
datetime و tsunion و tsintersect بردار timestamp
می‌دهند نه شیء دادهٔ مستند و هر دو سنجاق دارند. D6
نیمه‌بسته: da.Group و g.Item و Status و Value آیتم
و شمار اشتراک درجا به‌روز می‌شوند، alias همان شیء
را می‌بیند و writeValue و opcregister و
setSecurityModel و opcreset با arity صفر خروجی
ندارند؛ موتور انتساب فراخوانی بی‌خروجی را خطا
نمی‌دهد و opcreset تاریخچهٔ شبیه‌سازی‌شده را هم پاک
می‌کند و سنجاق دارد. D7 نیمه‌بسته: class و نحو
متدی h.Aggregates.getDescription و getIDFromName و
getNameList و getIDList برقرار است؛ اشیای نقطه‌دار
opc.ua.Client و opc.hda.* ساخته نمی‌شوند و سنجاق
ماند. D8 نیمه‌بسته: subscribe با dataChangeFcn و
PublishInterval پیش‌فرض ۱ ثانیه callback را هنگام
نوشتن روی گره با (subscription, notification) صدا
می‌زند، addnode و removenode و delete اشتراک کار
می‌کند، DataChangeFcn گروه و start و stop لاگ گروه
برقرار است و invoke روی گرهٔ غیرMethod خطای مستند
می‌دهد؛ شبکه و DCOM ویندوزی و پروتکل باینری OPC UA
و گواهی امنیت و بلوک Simulink و گرهٔ Method واقعی
نیست و سنجاق دارد. حدس‌های برچسب‌خورده در docstring
فایل‌اند: محتوای EventLog، فیلدهای propinfo،
DataChangeCount اشتراک و بازگشت set(obj) و
obj2mfile بی‌نام‌فایل.

۵ پین test_fuzz730 برداشته شد (D1 و D2 و D5 و D6 و
D8) و ۳ پین ماند (D3 و D4 و D7)؛ آن نگهبان اکنون ۸
تست دارد. فازینگ خود گام: ۱۸۰ کیس و ۱۶٬۵۶۰ عنصر،
ناهمخوانی ۰، سه بذر ۷۳۳/۱۷۳۳/۲۷۳۳؛ بازاجرای سبد
۷۳۰: ۲۷۰ کیس و ۴۶٬۶۷۲ عنصر، ناهمخوانی ۰. نگهبان
test_compat733: ۲۱ تست (۹ سنجاق مانده: connect
صریح کلاینت تازه، دسترسی پس از delete، ServerID
ناشناخته، شاخص فضای نام، timestamp از نوع datetime،
tsunion شیء داده، انتساب خروجی صفر، سازندهٔ
نقطه‌دار، امنیت گواهی) و test_fuzz730: ۸ تست (۳
سنجاق). هیچ معنای ساختگی تمام‌بسته اعلام نشد.
