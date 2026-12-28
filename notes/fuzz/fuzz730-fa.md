# گام ۷۳۰ — هستهٔ OPC (Industrial Communication Toolbox، لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها با grep در PHASES-fa.md سنجیده شدند: OPC و
ThingSpeak و Video و Industrial Communication هر چهار صفر
اشاره داشتند. نامزد نخست، ThingSpeak، در سند رسمی
MathWorks فقط چند نام ساده دارد (thingSpeakRead و
thingSpeakWrite و مانند آن‌ها، کمتر از بیست) و ماندهٔ
Video نیز نام سادهٔ مستند کافی نمی‌دهد (VideoReader و
VideoWriter و نام‌های نقطه‌دار vision.* که به BUILTINS
نمی‌رسند)؛ هر دو صادقانه رد شدند و OPC برگزیده شد. غیبت
هر ۵۵ نام زیر پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۵۷۸۶ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۵۵
است). قرارداد هر نام از صفحه‌های رسمی MathWorks
Industrial Communication Toolbox خوانده شد: opcserverinfo
با فیلدهای Host و ServerID و ServerDescription و
OPCSpecification و ObjectConstructor و opcda و addgroup و
additem و serveritems با wildcard و serveritemprops و
clonegroup با مثال مستند Dummy.Server و OriginalGroup،
opchdaserverinfo و opchda و readRaw و readModified و
readAtTime و readProcessed و readItemAttributes و
getDescription با مثال مستند TIMEAVERAGE با ID چهار و شش
شرح aggregate و getIDFromName و getIDList و getNameList و
getIndexFromID و tsintersect و tsunion و
arrayHasSameTimeStamp، و opcuaserverinfo و findDescription
و findAuthentication و opcua با host و port و Status و
ServerState و Timeout ده و opcuanode با index و identifier
و گرهٔ مستند ServerCapabilities با شناسهٔ ۲۲۶۸ و
findNodeByName با '-once' و '-partial' و findNodeById و
getAllChildren و getNodeAttributes و isVariableType و
isObjectType و isMethodType و isEmptyNode و readValue با
[value,timestamp,quality] و writeValue و readHistory با
بازهٔ [start,end) و subscribe و setSecurityModel و
getServerStatus و isConnected، و isGood و isRaw و
isInterpolated با بیت‌های کیفیت HDA یعنی RAW و
INTERPOLATED و CALCULATED بر QQSSSSLL. سرور واقعی OPC
نیست: فضای نام شبیه‌سازی‌شدهٔ درون‌حافظه‌ای با نام‌های
مثال مستند (Random.Real8 و Saw-toothed Waves.Real8 و
Triangle Waves.Real8 و Bucket Brigade.Real8 و
StaticData.DoubleDataItem و مانند آن‌ها)، سیگنال تحلیلی
با دورهٔ ۶۰ ثانیه، رجیستر نوشتنی با تبدیل نوع و clamp
int16 و تاریخچهٔ نوشتن است؛ این مرز در D1 تا D8 ثبت است
و هیچ عددی ساخته نشد. نام‌های نقطه‌دار opc.ua.* و
opc.hda.* به BUILTINS نمی‌رسند و ساخته نشدند و نام موجودی
override نشد. سیم‌کشی با glob خودکار ext_*.py در mr.py
است؛ mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۳۰ و ۱۷۳۰ و ۲۷۳۰) در برابر مرجع
مستقل پایتون خالص در تست اجرا شد: در هر کیس opcreset و
کلاینت DA و HDA و UA و گروه و کلون و نوشتن تصادفی در
DoubleDataItem و Int16DataItem و Bucket Brigade و
خواندن چندگرهی و serveritems و readRaw مثلثی و اره‌ای روی
شبکهٔ یک‌ثانیه‌ای و tsunion و tsintersect و readAtTime و
readProcessed با Average و Maximum و TIMEAVERAGE و
تاریخچه و readModified و findNodeByName با '-partial' و
کدهای کیفیت تصادفی با isGood و isRaw و isInterpolated با
مرجع سنجیده شد (رواداری تحلیلی ۲e-6، چون datenum در
۷۳۹۰۰۰ دقت ثانیه‌ای حدود ۱e-5 دارد). نتیجه:
cases=270 elements=46672 mismatches=0
(پیش از ساخت هر ۵۵ نام غایب بود، پس ناهمخوانی ۴۶٬۶۷۲ به
۰ رسید). مثال‌های مستند opcserverinfo و clonegroup و
serveritems و getDescription و opcuanode و writeValue و
findDescription و چهارده خطای اعتبارسنجی نیز اجرا شد.
تست نگهبان ۱۳ تست دارد: ۵ سبز و ۸ expectedFailure برای
D1 تا D8. نگهبان گام ۷۲۶ نیز پس از این فایل سبز ماند
(۹ تست، ۴ expectedFailure، ناهمخوانی ۰ از ۱۶٬۳۹۹).

## نام‌های افزوده (۵۵)

opcserverinfo، opcda، addgroup، additem، clonegroup،
serveritems، serveritemprops، getnamespace،
browsenamespace، opcfind، opcreset، opcregister، opchelp،
opchdaserverinfo، opchda، readRaw، readModified،
readAtTime، readProcessed، readItemAttributes،
getDescription، getIDFromName، getIDList، getNameList،
getIndexFromID، findDescription، arrayHasSameTimeStamp،
tsintersect، tsunion، getNameSpace، browseNameSpace،
opcuaserverinfo، findAuthentication، opcua، opcuanode،
getNamespace، browseNamespace، getServerStatus،
isConnected، readValue، writeValue، readHistory،
findNodeByName، findNodeById، getAllChildren،
getNodeAttributes، isEmptyNode، isVariableType،
isObjectType، isMethodType، subscribe، setSecurityModel،
isGood، isRaw، isInterpolated.

## نام‌های ردشده (۲۵، بی‌سند/غلط‌حروف و پین‌شده در تست)

opcDA و opcUa و opcUANode و addGroup و addItem و
cloneGroup و serverItems و serverItemProps و opcServerInfo
و opcHdaServerInfo و readvalue و writevalue و readraw و
readhistory و findNodebyName و getallchildren و
isconnected و isgood و opcReset و opcRegister و opcFind و
opcHelp و subscribeNode و securityModel و nodeAttributes؛
غیبتشان در تست نگهبان پین شده است. نام‌های مستند
ساخته‌نشده (isBad و isUncertain و isCalculated و resample
و addnode که نام موجود جعبه‌ابزار دیگری است و مانند آن‌ها)
در مانده می‌مانند و در D5 و D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: connect و disconnect و read و write نام‌های موجود
  جعبه‌ابزارهای دیگرند و ماژول fuzz حق override ندارد؛
  پس کلاینت‌ها از آغاز به سرور شبیه‌سازی‌شده وصل‌اند
  (Status برابر Connected) حال آنکه سند آغاز را
  Disconnected و اتصال را با connect می‌داند و گردش‌کار
  مستند read(itm) و write(itm,v) در DA کار نمی‌کند.
- D2: کلاینت و گروه و آیتم و گره struct‌اند نه opcda و
  dagroup و daitem و opc.ua.Client و opc.ua.Node؛ class
  نام مستند را نمی‌دهد و نحو متدی da.addgroup و
  hda.readRaw نیست و delete(obj) کار نمی‌کند.
- D3: کشف سرور فقط سرورهای شبیه‌سازی‌شدهٔ localhost را
  می‌دهد و میزبان دیگر خالی برمی‌گردد؛ هر host و ServerID
  در opcda و opchda کلاینتی به همان فضای نام شبیه‌سازی‌شده
  می‌سازد و سرور واقعی روی شبکه نیست.
- D4: فضای نام ثابت و دوازده آیتمی است؛ سیگنال‌های
  تحلیلی دوره و دامنهٔ ساخت تراز را دارند و Random.Real8
  هش قطعی ثانیه است و شاخص فضای نام گره‌های StaticData
  دو است نه سهٔ مثال مستند Prosys و browseNamespace و
  browseNameSpace و browsenamespace GUI ندارند و فهرست
  برمی‌گردانند.
- D5: کیفیت کد عددی است نه شیء opc.ua.QualityID و
  timestamp عدد datenum است نه datetime و داده struct با
  فیلدهای ItemID و Value و TimeStamp و Quality است و
  روش‌های کلاس داده (double و resample و مانند آن‌ها)
  نیست و بازهٔ readProcessed فقط ثانیهٔ double است نه
  duration و isBad و isUncertain و isCalculated ساخته
  نشدند.
- D6: structها عکس لحظه‌ای‌اند و da.Group و g.Item و
  ua.Namespace و Value آیتم پس از عملیات بعدی در نسخهٔ
  دست کاربر کهنه می‌مانند؛ حالت زنده در رجیستری با ID
  است و opcreset تاریخچه و مقدارهای شبیه‌سازی‌شده را هم
  پاک می‌کند و writeValue و opcregister برخلاف سند خروجی
  برمی‌گردانند.
- D7: اشیای نقطه‌دار opc.ua.Client و opc.ua.Node و
  opc.hda.AggregateTypes نیستند؛ Aggregates و
  ItemAttributes struct با ID و Kind‌اند و IDهای aggregate
  جز TIMEAVERAGE چهار و IDهای ویژگی آیتم فهرست سرور
  شبیه‌سازی‌شده‌اند و پیش‌فرض‌هایی چون UpdateRate گروه از
  سند قطعی وریفای نشدند.
- D8 (مرز واقعی موتور): شبکه و DCOM ویندوزی و پروتکل
  باینری OPC UA و گواهی امنیت نیست (setSecurityModel فقط
  ثبت می‌کند و findAuthentication فقط anonymous را
  می‌پذیرد)، subscribe اعلان تغییر داده و callback ندارد،
  invoke روش گره و بلوک‌های Simulink نیستند و هشدار حذف
  استاندارد DA صادر نمی‌شود.
