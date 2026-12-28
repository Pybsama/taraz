# گام ۶۳۰ — هستهٔ محاسباتی 5G Toolbox (لاین ۲)

## شاهد

هستهٔ محاسباتی 5G Toolbox پیش‌تر پوشش نیافته بود: در آغاز
لاین شمار builtinها ۵۰۰۸ بود و هر ۲۴ نام زیر پیش از ساخت،
با مفسر غایب راستی‌آزمایی شد؛ پس از ساخت ۵۰۳۲ است (+۲۴).
قراردادها از صفحه‌های رسمی MathWorks و TS 38.211 و
TS 38.212 و TS 38.214 خوانده شد. `nrNoiseEstimate` نام
مستندی نیست (برآورد نویز خروجی دوم `nrChannelEstimate`
است) و ساخته نشد؛ در فهرست ردشده‌ها پین شده است.

فاز: سه بذر (630630 و 2718 و 42) در برابر مرجع‌های
مستقلِ جداگانه‌نوشته‌شده در `test_fuzz630.py`: جدول‌های
صورت فلکی TS 38.211، تقسیم چندجمله‌ای برای CRC، بازگشت
دنبالهٔ Gold، فرمول‌های تحلیلی CP و OFDM، ساخت مجموعه‌ای
شاخص‌های RE، کانال معلوم خطی برای برآورد کانال، تأخیر
معلوم برای برآورد زمان، حل تحلیلی MMSE و فرمول‌های
TS برای TBS و DL/UL-SCH.

نتیجه: `cases=360 elements=40933 mismatches=0` (پیش از
ساخت هر ۲۴ نام غایب بود). گارد: ۳ تست سبز و ۸
expectedFailure (D1 تا D8). در مسیر ساخت سه نقص واقعی
گرفته و اصلاح شد: `it` گمشده در مسیر شاخص‌ها، پنجرهٔ
دمدولاسیون OFDM که CP را دربرمی‌گرفت، و دو نقص در خود
تست (قالب لفظ مختلط و انتساب مختلط به آرایهٔ حقیقی).

مثال‌های مستند پین‌شده عیناً: پیش‌فرض‌های
`nrCarrierConfig` (‏52 RB و 15 kHz و 14 نماد) و
`nrPDSCHConfig`/`nrPUSCHConfig` (‏QPSK و یک لایه و
PRBSet ‏0:51 و SymbolAllocation ‏[0 14])،
`nrOFDMInfo` با NSizeGrid=25 ‏(Nfft=512 و
SampleRate=7680000 و CP ‏[40 36 … 40 36 …] و
SymbolLengths ‏[552 548 …])، مثال CP گسترش‌یافتهٔ
`nrOFDMModulate` ‏(SCS=60 و Nfft=1024 و
SampleRate=61440000 و CP=256 و SymbolsPerSlot=12 و
SlotsPerSubframe=4 و SlotsPerFrame=40)، مثال
`nrPDSCHIndices` ‏(ind ‏3900×3 و G=15600 و Gd=3900 و
NREPerPRB=156 و DMRSSymbolSet=2 و سطرهای نخست
[1 1 1] و [2 1 1])، مثال `nrDLSCHInfo` و
`nrULSCHInfo` ‏(8456 و 517/1024 ← L=24 و BGN=1 و C=2 و
Lcb=24 و F=312 و Zc=208 و K=4576 و N=13728)، مثال ماسک
`nrCRCDecode` ‏(err1=12 و err2=0)، مثال‌های
`nrLayerMap(ones(40,1),4)` با اندازهٔ [10 4] و
رفت‌وبرگشت `nrLayerDemap`، و مثال کاری بیرونی TBS
‏(`nrTBS('16QAM',2,20,132,658/1024)=13576`).

## نام‌های افزوده (۲۴)

`nrCarrierConfig nrPDSCHConfig nrPUSCHConfig
nrSymbolModulate nrSymbolDemodulate nrCRCEncode
nrCRCDecode nrLayerMap nrLayerDemap nrPRBS
nrResourceGrid nrOFDMModulate nrOFDMDemodulate nrOFDMInfo
nrPDSCHIndices nrPDSCHDMRSIndices nrPUSCHIndices
nrPUSCHDMRSIndices nrChannelEstimate nrTimingEstimate
nrEqualizeMMSE nrTBS nrDLSCHInfo nrULSCHInfo`

- سه شیء پیکربندی به صورت ساختار با فیلد `Type` و
  ویژگی‌های مستند و پیش‌فرض‌های رسمی؛ جفت‌های نام-مقدار
  پذیرفته است و ویژگی‌های خواندنی مشتق (SymbolsPerSlot و
  NumCodewords و مانند آن) هنگام ساخت پر می‌شود.
- `nrSymbolModulate`/`nrSymbolDemodulate`: هفت طرح
  pi/2-BPSK تا 1024QAM بخش 5.1؛ دمدولاسیون نرم LLR دقیق
  لگاریتم-مجموع-نما (مثبت یعنی بیت ۰) و سخت نزدیک‌ترین
  نقطه؛ `nVar` پیش‌فرض 1e-10.
- `nrCRCEncode`/`nrCRCDecode`: شش چندجمله‌ای 6 و 11 و
  16 و 24A و 24B و 24C، ستون‌های مستقل و ماسک XOR.
- `nrPRBS`: مولد Gold بخش 5.2.1 با پیشروی 1600، صورت
  `[p m]` و `MappingType` دودویی/علامت‌دار.
- `nrLayerMap`/`nrLayerDemap`: نگاشت لایهٔ جدول
  7.3.1.3-1 (یک کدواژه تا ۴ لایه، دو کدواژه از ۵ لایه).
- `nrResourceGrid`: شبکهٔ خالی K×SymbolsPerSlot×p.
- `nrOFDMInfo`/`nrOFDMModulate`/`nrOFDMDemodulate`:
  Nfft توانی از دو با اشغال حداکثر ۸۵٪، طول CP نرمال
  (144/2048 و 16/2048 اضافی در نمادهای 0 و 7·2^mu
  زیرفریم) و گسترش‌یافته (Nfft/4)، صورت carrier و صورت
  (grid,scs,initialNSlot)؛ مقیاس مطلق موج یکانی است و
  در برابر MathWorks وارسی نشده است، دمدولاسیون وارون
  دقیق آن است.
- `nrPDSCHIndices`/`nrPUSCHIndices` و DMRS آن‌ها:
  نگاشت A و B، DM-RS نوع ۱ و ۲، طول ۱ و ۲،
  NumCDMGroupsWithoutData، سبک‌های index و subscript،
  مبنای ۱ و ۰ و جهت carrier و bwp؛ info با G و Gd و
  NREPerPRB و DMRSSymbolSet و PTRSSymbolSet و PRBSet.
- `nrChannelEstimate`: LS در REهای مرجع و درون‌یابی
  خطی فرکانس/زمان، صورت refInd/refSym و refGrid، خروجی
  h و nVar؛ الگوریتم دقیق MathWorks بازسازی نشده است.
- `nrTimingEstimate`: همبستگی موج با موج مرجع
  OFDM-مدوله‌شده، خروجی offset و magnitude.
- `nrEqualizeMMSE`: حل MMSE هر RE؛ مقیاس دقیق csi
  وارسی نشده است (1/diag(inv(H^H H+nVar I))).
- `nrTBS`: دستور TS 38.214 بخش 5.1.3.2 با جدول ۹۳
  عضوی، xOh و tbScaling و دو کدواژه.
- `nrDLSCHInfo`/`nrULSCHInfo`: انتخاب CRC و گراف پایه و
  قطعه‌بندی و Zc بخش‌های 7.2 و 6.2.

## نام‌های ردشدهٔ بی‌سند (۱۲)

`nrNoiseEstimate nrSymbolMod nrCRC nrLayerMapping nrOFDM
nrPDSCHIndex nrDMRSIndices nrChannelEst nrTimingEst
nrEqualize nrTBSize nrDLSCHInformation`

## انحراف‌ها (D1 تا D8)

- D1: `DMRSAdditionalPosition>0` ساخته نشده است؛ جدول
  مکان نمادهای اضافی TS اعمال نمی‌شود و خطا داده
  می‌شود (پین: برای ۱۴ نماد نوع A و l0=2 باید
  DMRSSymbolSet برابر [2 11] باشد).
- D2: `VRBToPRBInterleaving=1` ساخته نشده است؛ خطا
  داده می‌شود.
- D3: `ReservedRE` ساخته نشده است؛ RE رزروشده از
  شاخص‌ها و G کم نمی‌شود و خطا داده می‌شود.
- D4: Windowing پیش‌فرض مستند و بازنمونه‌برداری
  SampleRate ساخته نشده است؛ `Windowing` صفر گزارش
  می‌شود (پین مثال مستند: 36) و SampleRate ناهم‌نام با
  Nfft·SCS خطا می‌دهد.
- D5: گزینه‌های `CDMLengths` و `PRGBundleSize` و
  `AveragingWindow` در `nrChannelEstimate` ساخته نشده
  است؛ خطا داده می‌شود.
- D6: گزینه‌های `SampleRate` و `CarrierFrequency` در
  `nrTimingEstimate` (و CarrierFrequency ناصفر در OFDM)
  ساخته نشده است؛ خطا داده می‌شود.
- D7: PT-RS ساخته نشده است؛ `EnablePTRS=1` خطا می‌دهد
  و PTRSSymbolSet همیشه خالی است. `OutputDataType`
  ‏'single' نیز پذیرفته ولی مقادیر double می‌ماند.
- D8: صورت `nrTBS(cfg,tcr)` با شیء پیکربندی ساخته
  نشده است؛ تنها صورت عمومی
  `nrTBS(mod,nlayers,nPRB,NREPerPRB,tcr,...)` پذیرفته
  است.
