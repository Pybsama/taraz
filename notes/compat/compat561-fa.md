# گام ۵۶۱ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ Vehicle Network Toolbox گام ۵۵۸

قراردادها و مثال‌ها از صفحه‌های رسمی MathWorks خوانده شد.
همهٔ کار در `ext_compat561.py` است؛ `mr.py` دست نخورده.
ثبت با glob خودکار `ext_*.py` و overrideها برای
حالت‌های غیر VNT به پیاده‌سازی پیشین واگذار می‌کنند.
۲۱ نام تازه و ۲۷ override. نام بی‌سند یا مستندِ
ساخته‌نشده (`xcpA2L` و `xcpChannel` و `ccpChannel` و
`linChannel` و `j1939ParameterGroupImport` و نام‌های
ردشدهٔ گام ۵۵۸) با `exist` صفر ماند.

## حکم هر نقص

- **D1 بسته، پین برداشته شد:** انتساب `Signals.<signal>`
  و `Signals` کامل و `Data` بی‌درنگ همگام می‌شود؛
  `Speed=10` با ضریب 0.5 دادهٔ 20 می‌سازد و
  `Data=[40 0 ...]` سرعت 20 می‌دهد؛ انتساب نمایه‌ای
  `msgs(1).Signals.Speed` نیز همگام است. هوک انتساب
  به هوک پیشین زنجیر شد و حالت‌های غیر VNT را واگذار
  می‌کند.
- **D2 بسته، پین برداشته شد:** `class` نام‌های
  `can.Message` و `can.Channel` و `can.Database` و
  `j1939.Channel` و `j1939.ParameterGroup` می‌دهد و
  `isa` و `isobject` و `fieldnames` و `properties` و
  `disp` و `copy` و `get` فیلدهای درونی را پنهان
  می‌کنند؛ جهش از راه alias دیده می‌شود.
- **D3 نیمه‌بسته، پین ماند:** `transmitPeriodic`
  (پیش‌فرض 0.5 ثانیه، `Off` متوقف می‌کند؛ دورهٔ 0.05
  در 0.32 ثانیه دست‌کم 4 پیام رساند)، `transmitEvent`
  (نوشتن `Data` پیام ثبت‌شده خودکار می‌فرستد؛ لنگر
  مستند ID 100 و دادهٔ `[250 100 0 0 20 0 0 0]`)،
  `transmitConfiguration` با بخش‌های Periodic و Event
  و دورهٔ سه‌رقمی، و `replay` ساخته شد. ماندهٔ
  برچسب‌خورده: سخت‌افزار واقعی (Vector و NI و Kvaser
  و PEAK-System و SocketCAN) ساخته نشد، از این رو پین
  D3 در `test_fuzz558.py` ماند و پینش در نگهبان این
  گام نیز هست؛ زمان‌بندی دوره‌ای نخ درون فرایند است
  نه زمان‌بندی سخت‌افزار.
- **D4 بسته، پین برداشته شد:** `receive` با
  `OutputFormat='timetable'` ستون‌های مستند Time و ID
  و Extended و Name و Data و Length و Signals و Error
  و Remote می‌دهد و کانال CAN FD پیش‌فرض timetable
  با 12 ستون برمی‌گرداند. مانده: گونهٔ ستون‌ها با
  MATLAB زنده وارسی نشده است.
- **D5 نیمه‌بسته، پین برداشته شد:** `j1939Channel` و
  `j1939ParameterGroup` (شناسهٔ 29 بیتی مستند: برای
  `0x18FEF000` اولویت 6 و PGN برابر 65264)،
  `filterBlockOnly` و فیلترهای J1939 و `discard` و
  `extractAll` و `extractRecent` و `extractTime` برای
  گروه پارامتر، `j1939ParameterGroupTimetable` و
  `j1939SignalTimetable`، `canMessageTimetable` و
  `canFDMessageTimetable` و `canSignalTimetable`،
  `canMessageImport` و `canSignalImport` برای Vector
  ASC و Kvaser TXT، `blfread` و `blfwrite` (فقط فایل
  تازه؛ بازنویسی خطاست) و `blfinfo`، `arxmlDatabase`
  (فقط ISignalIPDU) و `linDatabase` و
  `linMessageTimetable` ساخته شد. مانده‌های
  برچسب‌خورده: BLF زیرمجموعهٔ این پیاده‌سازی است و
  خواندن BLF واقعی Vector با فشرده‌سازی یا اشیای
  دیگر تضمین نیست؛ ARXML و LDF و ASC و TXT زیرمجموعه
  است؛ ستون‌های timetable گروه پارامتر انتخاب این
  پیاده‌سازی است؛ XCP و CCP و کانال LIN و
  `j1939ParameterGroupImport` ساخته نشد و پینش در
  نگهبان این گام است.
- **D6 بسته، پین برداشته شد:** سیگنال مالتی‌پلکس‌شدهٔ
  ناهماهنگ با مقدار Multiplexor در رمزگشایی NaN است
  (M=2 و دادهٔ `[2 77 ...]` یعنی A برابر NaN و B
  برابر 77) و در رمزگذاری فقط شاخهٔ هماهنگ نوشته
  می‌شود. مانده: مالتی‌پلکس سلسله‌مراتبی
  (`SG_MUL_VAL_`) و `BA_` پیچیده ساخته نشد.
- **D7 بسته، پین برداشته شد:** شمارنده‌های
  `MessagesAvailable` و `MessagesReceived` و
  `MessagesTransmitted` زنده درجا به‌روز می‌شوند،
  `InitialTimestamp` پیش از start تهی و پس از آن
  `datetime` است، `MessageReceivedFcn` با آستانهٔ
  `MessageReceivedFcnCount` (پیش‌فرض 1) شلیک می‌شود و
  `discard` صف را خالی می‌کند. مانده: خطای callback
  در `ReceiveErrorCount` می‌نشیند و callback نخ
  دوره‌ای هم‌گام با مفسر نیست.
- **D8 نیمه:** بیت آغاز CAN FD تا 511 از سند وارسی شد
  و رفتار گام ۵۵۸ درست بود؛ `MultiplexorName` به
  `signalInfo` و `VFrameFormat` به `messageInfo`
  افزوده شد. بقیهٔ موارد D8 (برابری عددی با MATLAB
  زنده، گونهٔ ستون‌های timetable، `ValueTable` و
  مانند آن) برچسب‌خورده ماند.

## شاهد عددی

- نگهبان `test_compat561.py`: ‏15 تست، 13 گذر و 2
  expectedFailure (سخت‌افزار واقعی؛ XCP و CCP و کانال
  LIN و `j1939ParameterGroupImport`).
- فاز تازهٔ نگهبان: 100 کیس، 599 عنصر، 0 ناهماهنگی
  (بذر 561؛ اوراکل مستقل پایتون برای بسته‌بندی سیگنال
  و ارسال تا timetable).
- فاز گام ۵۵۸ دوباره اجرا شد: 507 کیس، 6447 عنصر،
  ناهماهنگی 6447 به 0؛ 11 تست با 1 expectedFailure
  (فقط پین D3 ماند؛ پین‌های D1 و D2 و D4 و D5 و D6 و
  D7 برداشته شد).
- رگرسیون همسایه: `test_compat557.py` و
  `test_compat453.py` و `test_compat485.py` و
  `test_compat497.py` سبز ماند.
- مثال راهنمای هر 21 نام تازه اجرا شد.

## فایل‌ها

- ساخته: `ext_compat561.py` و `test_compat561.py` و
  `compat561-fa.md`.
- ویرایش: `test_fuzz558.py` (برداشتن 6 پین و اصلاح
  سربرگ).
- `mr.py` و فایل‌های لاین‌های دیگر دست نخورد. کامیت
  نشد؛ هماهنگ‌کننده یکپارچه می‌کند.
