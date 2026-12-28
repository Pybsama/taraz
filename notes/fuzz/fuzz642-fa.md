# گام ۶۴۲ — هستهٔ محاسباتی Bluetooth Toolbox (لاین ۲)

## شاهد

هستهٔ محاسباتی Bluetooth Toolbox پیش‌تر پوشش نیافته بود
(LTE در گام ۶۳۸ بسته شده بود و هیچ نام `ble*` یا
`bluetooth*` در مفسر نبود): در آغاز لاین شمار builtinها
۵۰۸۲ بود و هر ۲۴ نام زیر پیش از ساخت، با مفسر غایب
راستی‌آزمایی شد؛ پس از ساخت ۵۱۰۶ است (+۲۴). قراردادها از
صفحه‌های رسمی MathWorks و Bluetooth Core Specification
خوانده شد. `blePER` نام مستندی نیست و ساخته نشد؛ در
فهرست ردشده‌ها پین شده است.

فاز: سه بذر (642642 و 2718 و 42) در برابر مرجع‌های
مستقلِ جداگانه‌نوشته‌شده در `test_fuzz642.py`: تقسیم
چندجمله‌ای عددی CRC-24، LFSR سفیدکننده به صورت فهرستی،
فرمول تحلیلی طول بسته در هر چهار مد LE و بسته‌های
BR/EDR، ساخت بایتی PDU تبلیغاتی/داده و ATT، وارون‌سازی
تلفات مسیر و برد، شاهد IQ با زاویهٔ معلوم مصنوعی، و
هندسهٔ دقیق موقعیت (angulation و lateration و
distance-angle).

نتیجه: `cases=357 elements=9678 mismatches=0` (پیش از
ساخت هر ۲۴ نام غایب بود). گارد: ۳ تست سبز و ۸
expectedFailure (D1 تا D8) و هر ۲۴ مثال راهنما اجرا شد.
در مسیر ساخت سه نقص گرفته و اصلاح شد: نگاشت الگوی S=8
در PHY کدشده با جمع گروه‌ها وارسی می‌شد و هر دو الگو
جمع ۴ دارند (به همبستگی با قالب بدل شد)، متمایزساز
GFSK در SamplesPerSymbol=2 نمونهٔ یکسان را می‌سنجید
(به گام فاز انتگرالی بدل شد)، و payload تهی PDU داده
یک سطر هگز تهی برمی‌گرداند.

مثال‌های مستند پین‌شده عیناً: بیت‌های نشانی دسترسی
پیش‌فرض تبلیغاتی و طول موج LE1M ‏(960 نمونه برای پیام
۸۰بیتی)، رفت‌وبرگشت LE125K با ChannelIndex ‏2 و
ModulationIndex ‏0.49 و PulseLength ‏2، پیش‌فرض‌های
پیکربندی تبلیغاتی (Advertising indication و Algorithm1
و نشانی 0123456789AB) و طول PDU پاسخ اسکن پیش‌فرض
(112 بیت)، مثال PDU داده با payload ‏030004000A0100
(96 بیت و وضعیت 0)، PDUهای ATT مستند (Information
request پنج بایت و Read by type request هفت بایت و
رمزگشایی ناموفق مستند با وضعیت ناصفر)، پیش‌فرض‌های
bluetoothRangeConfig (حساسیت ‎-73 و حاشیهٔ 15 و تلفات
کابل 1.25 و FSPLDistance ‏5.8256 و مدل
TwoRayGroundReflection)، مثال پیکربندی زاویه
(ElementSpacing ‏0.5)، مدت DM1 با ۱۷ بایت (366 نماد)،
و PayloadLength پیش‌فرض موج آزمون (37).

## نام‌های افزوده (۲۴)

`bleWaveformGenerator bleIdealReceiver
bluetoothWaveformGenerator bluetoothWaveformConfig
bluetoothIdealReceiver bluetoothPacketDuration
bluetoothPathLoss bluetoothRange bluetoothRangeConfig
bleAngleEstimate bleAngleEstimateConfig
blePositionEstimate bleCTEIQSample
bleLLAdvertisingChannelPDU
bleLLAdvertisingChannelPDUConfig
bleLLAdvertisingChannelPDUDecode bleLLDataChannelPDU
bleLLDataChannelPDUConfig bleLLDataChannelPDUDecode
bluetoothTestWaveform bluetoothTestWaveformConfig
bleATTPDUConfig bleATTPDU bleATTPDUDecode`

- `bleWaveformGenerator`/`bleIdealReceiver`: هر چهار مد
  LE1M و LE2M و LE500K و LE125K؛ پیش‌درآمد و نشانی
  دسترسی و سفیدکنندهٔ کانال (LFSR ‏x^7+x^4+1) و GFSK با
  BT ‏0.5 و ModulationIndex و PulseLength؛ PHY کدشده با
  کد کانولوشنال نرخ 1/2 و نگاشت الگوی S=2 و S=8 و
  رمزگشایی ویتربی سخت؛ CTE در مدهای بی‌کد با نمونه‌های
  IQ خروجی سوم گیرنده.
- `bluetoothWaveformGenerator`/`bluetoothWaveformConfig`/
  `bluetoothIdealReceiver`: بسته‌های BR ‏(DM و DH و HV و
  FHS و NULL و POLL و AUX1 و EV) و EDR ‏(2-DH و 3-DH و
  2-EV و 3-EV) با سرآیند تکرارسه‌تایی و HEC و CRC-16 و
  FEC ‏(همینگ 15,10 و تکرار 1/3) و سفیدکننده و GFSK؛
  بخش EDR با guard و sync و π/4-DQPSK یا 8-DPSK
  تفاضلی؛ گیرنده بیت‌های بار و ساختار info می‌دهد.
- `bluetoothPacketDuration`: مدت و شمار نماد برای مدهای
  LE (با طول CTE) و BR/EDR از روی ساختار بسته.
- `bluetoothPathLoss`/`bluetoothRange`/
  `bluetoothRangeConfig`: چهار محیط Outdoor (دوپرتویی
  با گذر FSPL) و Home و Office (سایه‌اندازی لگ‌نرمال) و
  Industrial (دوشیبهٔ NIST PAP02)؛ برد با وارون‌سازی
  بودجهٔ پیوند و FSPLDistance و PathLossModel مشتق.
- `bleAngleEstimate`/`bleAngleEstimateConfig`: حذف شیب
  فاز تن مرجع و برازش کمترین مربعات فاز آنتن‌ها؛ آرایهٔ
  خطی یک زاویه و آرایهٔ تخت آزیموت و ارتفاع می‌دهد.
- `blePositionEstimate`: سه روش angulation و lateration
  و distance-angle در دو و سه بعد.
- `bleCTEIQSample`: نمونه‌برداری IQ از موج CTE ‏(۸ نمونهٔ
  مرجع و یک نمونه در هر اسلات نمونه‌برداری).
- `bleLLAdvertisingChannelPDU` و پیکربندی و رمزگشای آن:
  شش نوع PDU تبلیغاتی با سرآیند ChSel و TxAdd و RxAdd و
  نشانی کم‌ارزش‌اول و CRC-24 با مقدار آغازین 555555؛
  وضعیت رمزگشایی 0 یا کد منفی.
- `bleLLDataChannelPDU` و پیکربندی و رمزگشای آن:
  LLID و NESN و SequenceNumber و MoreData و طول و
  CRC-24 با CRCInitialization؛ payload هگز.
- `bluetoothTestWaveform`/`bluetoothTestWaveformConfig`:
  الگوهای بار آزمون LE ‏(PRBS9 و PRBS15 و 11110000 و
  10101010 و مانند آن) با سرآیند و CRC و CTE اختیاری.
- `bleATTPDUConfig`/`bleATTPDU`/`bleATTPDUDecode`:
  زیرمجموعهٔ opcodeهای ATT ‏(Information و Read by type
  و Error و Exchange MTU و Read و Write response) با
  وضعیت‌های مستند ‎-401 و ‎-402؛ خروجی سطرهای هگز
  رشته‌ای است، چون ماتریس نویسه‌ای چندسطر در مفسر
  پشتیبانی نمی‌شود.

## نام‌های ردشدهٔ بی‌سند/نامطمئن (۱۲)

`blePER bluetoothPER bleScramble bleWhiten
bluetoothWhitening bleChannelHop bluetoothHop bleCRC
bleGFSKModulate bluetoothModulate blePacketDuration
bluetoothRangeEstimate`

## انحراف‌ها (D1 تا D8)

- D1: نمونه‌برداری CTE با SlotDuration=1 در
  `bleIdealReceiver` ساخته نشده و خطا می‌دهد (پین:
  رفت‌وبرگشت ConnectionCTE با اسلات ۱ میکروثانیه باید
  ۸۰ بیت را برگرداند)؛ جای دقیق نمونه‌های IQ و فاز
  مطلق موج GFSK در برابر MathWorks وارسی نشده است.
- D2: بستهٔ DV ساخته نشده و خطا می‌دهد (پین: موج DV با
  ۱۰ بایت باید ساخته شود)؛ کلمهٔ همگام‌سازی کد دسترسی
  BR/EDR بسط قطعی LAP است، نه ساخت BCH استاندارد، و
  مقدار آغازین HEC/CRC از UAP وارسی نشده است.
- D3: ‏Connection indication ‏(CONNECT_IND با LLData)
  ساخته نشده و خطا می‌دهد (پین: طول PDU باید 288 بیت
  باشد)؛ محتوای پیش‌فرض AdvertisingData و
  ScanResponseData وارسی نشده است.
- D4: opcodeهای ATT بیرون زیرمجموعه (Write request و
  Write command و Read response و Information
  response) ساخته نشده و خطا می‌دهد (پین: Write request
  باید دست‌کم ۳ بایت بدهد).
- D5: موج آزمون BR/EDR ساخته نشده و خطا می‌دهد (پین:
  موج آزمون DH1 باید ساخته شود)؛ نشانی دسترسی و
  سفیدکنندگی بستهٔ آزمون LE وارسی نشده است.
- D6: حساسیت گیرنده به‌ازای مد در
  `bluetoothRangeConfig` جدول‌بندی نشده و همیشه ‎-73
  است (پین: برای LE125K باید کمتر از ‎-73 باشد)؛
  نماهای تلفات مسیر Home و Office و نقطهٔ شکست NIST
  وارسی نشده است.
- D7: برد با SignalPowerType=ReceivedSignalPower ساخته
  نشده و خطا می‌دهد (پین: باید فاصلهٔ مثبت برگرداند) و
  شکل خروجی `bluetoothRange` (اسکالر در برابر بردار)
  وارسی نشده است.
- D8: آرایهٔ سفارشی در `bleAngleEstimate` ساخته نشده و
  خطا می‌دهد (پین: مثال مستند ElementPosition باید دو
  زاویه برگرداند)؛ قرارداد علامت زاویه و مبدأ فاز
  آنتن‌ها در برابر MathWorks وارسی نشده است.
