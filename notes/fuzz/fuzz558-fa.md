# گام ۵۵۸ — هستهٔ Vehicle Network Toolbox (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، هستهٔ Vehicle Network Toolbox، در تراز
پوشش نیافته بود: هیچ‌یک از نام‌های `canMessage` و
`canFDMessage` و `pack` و `unpack` و `canDatabase` و
`canChannel` و `canFDChannel` و `transmit` و `receive` و
`start` و `stop` در آغاز لاین builtin نبود و با
`mr.BUILTINS` و `exist` وارسی شد؛ Mapping در گام‌های
۴۲۶ و ۴۷۸ و Antenna در گام ۵۱۴ و RF در گام‌های ۴۳۰ و ۵۱۸
پیش‌تر پوشش یافته بودند. شمار builtin در آغاز لاین
۴٬۳۰۶ بود و با سهم این لاین بیست‌وشش نام مستند افزوده شد؛
پیش از سهم لاین‌های موازی همان اجرا.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `canMessage(id,extended,datalength)`
با شناسهٔ استاندارد ۰ تا ۲۰۴۷ و گسترده ۰ تا 536870911 و
طول CAN از ۰ تا ۸ و CAN FD از میان ۰ تا ۸ و 12 و 16 و
20 و 24 و 32 و 48 و 64 با `ProtocolMode` و مثال‌های
`canMessage(2500,true,4)` و `canMessage(1000,false,64,
ProtocolMode="CAN FD")` با `DLC` برابر 15 و
`canMessage(candb,"WheelSpeeds")` با ID برابر 1200 و
`canFDMessage(500,false,12)`؛ `pack(message,value,
startbit,signalsize,byteorder)` با startbit جای
کم‌ارزش‌ترین بیت از ۰ تا ۶۳ و signalsize از ۱ تا ۶۴ و
`'LittleEndian'` یا `'BigEndian'` و مثال int16 برابر
1000 در بیت ۰ که Data را `[232 3 0 0 0 0 0 0]` می‌کند و
double برابر 3.14 در ۶۴ بیت و single برابر ‎-40‎ در ۳۲
بیت؛ `unpack(message,startbit,signalsize,byteorder,
datatype)` با گونه‌های uint8 تا int64 و single و double؛
`canDatabase(dbcFile)` با ویژگی‌های `Name` و `Path` و
`Nodes` و `NodeInfo` و `Messages` و `MessageInfo` و
`Attributes` و `AttributeInfo`؛ `messageInfo` و
`signalInfo` و `nodeInfo` و `attributeInfo` و
`valueTableText(db,MsgName,SignalName,TableVal)` با مثال
`'pump error'` و میدان‌های سیگنال `Name` و `Comment` و
`StartBit` و `SignalSize` و `ByteOrder` و `Signed` و
`ValueType` و `Class` و `Factor` و `Offset` و `Minimum`
و `Maximum` و `Units` و `ValueTable` و `Multiplexor` و
`Multiplexed` و `MultiplexMode` و `RxNodes`؛
`attachDatabase(message,database)` و
`attachDatabase(message,[])`؛
`canChannel('MathWorks','Virtual 1',1)` با `BusSpeed`
پیش‌فرض 500000 و `FilterHistory` برابر `'Standard ID
Filter: Allow All | Extended ID Filter: Allow All'` و
`canFDChannel` با `ArbitrationBusSpeed` برابر 500000 و
`DataBusSpeed` برابر 2000000 و
`configBusSpeed(ch,500000,1000000)`؛ `filterAllowOnly`
با `[500 2000]` و `'Standard'` و `filterAllowAll` و
`filterBlockAll`؛ و `extractAll` و `extractRecent` و
`extractTime(message,starttime,endtime)` فراگیر. شیءها
ساختار خانه‌اند با میدان کلاس درونی `VNTClass558` و
جهش‌ها درجا روی همان شیء انجام می‌شود؛ کانال مجازی
MathWorks درون فرایند حلقه‌باز است و دو کانال یک دستگاه
مجازی به هم پیام می‌رسانند و فیلتر گیرنده در رساندن
اعمال می‌شود. پارسر DBC خط‌های `BU_` و `BO_` و `SG_` و
`VAL_` و `CM_` و `BA_` و `SIG_VALTYPE_` را می‌خواند و
شناسهٔ گسترده با بیت ۳۱ و سیگنال big-endian با بیت آغاز
DBC به‌مثابهٔ پرارزش‌ترین بیت برگردانده می‌شود و مقدار
فیزیکی `raw*Factor+Offset` است. لنگرهای مستند عیناً در
نگهبان سنجیده شدند: سه مثال سازندهٔ پیام و DLC برابر
15؛ مثال pack با Data برابر `[232 3 0 0 0 0 0 0]` و
unpackهای int16 و double و single؛ پیش‌فرض‌های کانال و
CAN FD و `configBusSpeed`؛ و `FilterHistory` پس از
`filterAllowOnly` و `filterAllowAll`. ثبت ماژول با glob
خودکار `ext_*.py` در `mr.py` است؛ `mr.py` و
`PHASES-fa.md` و `DOCS-fa.md` دست نخوردند.

شاهد، فازینگ بذردار سه‌بذری (558558 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است: ۵۰۷ کیس
و ۶٬۴۴۷ عنصر و ناهمخوانی از ۶٬۴۴۷ (نبود نام) به صفر،
به‌علاوهٔ ۲۷ کیس ورودی نامعتبر قیدشکن. بخش‌ها در هر
بذر: ۷۰ کیس pack و unpack در هر دو ترتیب بایت و CAN و
CAN FD با دادهٔ پایهٔ تصادفی در برابر راه‌رفتن بیتی
مستقل؛ ۱۴ آزمایش DBC تولیدی با پیام‌ها و سیگنال‌های
تصادفی هر دو ترتیب بایت و علامت و Factor و Offset که
رمزگذاری از راه `Signals` و `transmit` و رمزگشایی از
راه `Database` کانال گیرنده و `receive` در برابر چیدمان
مستقل سنجیده شد و `messageInfo` و `signalInfo` و
`nodeInfo` و `attributeInfo` و `valueTableText` نیز در
همان آزمایش‌ها آمد؛ ۱۶ کیس باس مجازی و فیلتر در برابر
منطق فیلتر مستقل؛ ۱۶ کیس `extractAll` و `extractRecent`
و `extractTime` در برابر گزینش مستقل؛ و ۱۱ طول CAN FD
با جدول DLC. دوازده نام بی‌سند رد شد و `exist` صفر
می‌دهند: `canBus` و `canFrame` و `canSignal` و
`canEncode` و `canDecode` و `canTransmit` و `canReceive`
و `canFilter` و `dbcDatabase` و `canDbc` و
`vehicleChannel` و `canNode` و `canLog`. نگهبان
`test_fuzz558.py` یازده تست دارد: چهار گذر و هفت شکست
مورد انتظار. مثال راهنمای هر بیست‌وشش نام خودبسنده اجرا
شد.

## کاتالوگ انحراف‌ها

- D1: انتساب ویژگی `Signals` پیام Data را بی‌درنگ
  بسته‌بندی نمی‌کند و انتساب `Data` نیز Signals را
  نمی‌گشاید؛ شیء ساختار خانه است و هم‌گامی در `pack` و
  `attachDatabase` و `transmit` و `receive` انجام
  می‌شود. نگهبان دارد.
- D2: شیء ساختار خانه است: نام مستعار با انتساب
  (`g = m`) جهش handle را کامل نمی‌بیند و `class(m)`
  برابر `'struct'` است نه `'can.Message'`. نگهبان دارد.
- D3: سخت‌افزار واقعی (Vector و NI و Kvaser و
  PEAK-System و SocketCAN) ساخته نشده و فقط کانال
  مجازی MathWorks کار می‌کند؛ `transmitPeriodic` و
  `transmitEvent` و `transmitConfiguration` و `replay`
  نیز ساخته نشده‌اند. نگهبان دارد.
- D4: خروجی timetable در `receive` با `OutputFormat`
  برابر `'timetable'` و خروجی پیش‌فرض timetable کانال
  CAN FD ساخته نشده است؛ آرایهٔ پیام برگردانده می‌شود و
  صورت timetable خطای صریح می‌دهد. نگهبان دارد.
- D5: `j1939Channel` و خانوادهٔ J1939 و XCP و CCP و
  LIN و `arxmlDatabase` و وارد و صادرکردن لاگ
  (`canMessageImport` و `canSignalImport` و `blfread` و
  `blfwrite` و timetableهای پیام و سیگنال) ساخته نشده
  است. نگهبان دارد.
- D6: معنای سیگنال چندگانه‌ساز کامل نیست: سیگنال
  multiplexed بی‌توجه به مقدار Multiplexor گشوده و
  بسته می‌شود و نامعتبرشدن آن در ناهمخوانی مقدار mux
  ساخته نشده است؛ ویژگی‌های `BA_` نیز فقط به صورت
  سادهٔ نام و مقدار خوانده می‌شوند. نگهبان دارد.
- D7: ویژگی‌های شمارشی کانال (`MessagesAvailable` و
  `MessagesReceived` و `MessagesTransmitted`) عکس
  لحظه‌ای‌اند و با فرستادن همتا بی‌درنگ تازه نمی‌شوند؛
  `InitialTimestamp` و callbackهای
  `MessageReceivedFcn` ساخته نشده‌اند. نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): چند معنا در متن صفحه‌های
  خوانده‌شده نیامد و وریفای نشده‌اند: `StartBit`
  گزارش‌شده برای سیگنال big-endian جای کم‌ارزش‌ترین
  بیت گرفته شد تا با `pack` هم‌خوان باشد؛ بریدن مقدار
  pack به signalsize پیمانه‌ای است و رمزگذاری سیگنال
  بیرون از بازهٔ خام اشباع می‌شود؛ `receive` با شمار
  متناهی مسدود نمی‌شود و تا شمار در دسترس برمی‌گرداند
  و Timestamp پیام رسیده زمان سپری‌شده از start گیرنده
  است؛ میدان‌های `ValueTable` به صورت `Value` و `Text`
  گرفته شد؛ پیام DBC با طول بیش از ۸ بایت CAN FD شمرده
  می‌شود و ویژگی VFrameFormat خوانده نمی‌شود؛ ردیف‌های
  `canChannelList` دو کانال مجازی MathWorks است؛
  startbit در pack پیام CAN FD تا پایان قاب آزاد است
  حال آنکه صفحهٔ pack بازهٔ ۰ تا ۶۳ می‌گوید؛ و صورت‌های
  پیشرفتهٔ `configBusSpeed` فروشندگان دیگر ساخته نشده
  است. برابری عددی با MATLAB زنده وارسی نشده است.
