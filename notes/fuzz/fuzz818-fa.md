# گام ۸۱۸ — هستهٔ Financial Instruments Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

Financial Instruments Toolbox در PHASES-fa.md و
DOCS-fa.md صفر بار آمده و هرگز ساخته نشده بود.
نامزدهای صادقانه ردشده: Database Toolbox و Instrument
Control Toolbox و Image Acquisition Toolbox و Data
Acquisition Toolbox و Risk Management Toolbox چون نامشان
در PHASES-fa.md یک بار آمده و شرط صفر-بار را ندارند؛
OPC Toolbox با آن‌که صفر بار آمده، از ۲۷ نام مستند
بررسی‌شده فقط چهار نام opcroot و dagroup و daitem و
opcDataAccessExplorer غایب‌اند و بقیه از پیش حاضرند، پس
به هشت نمی‌رسد؛ Trading Toolbox نیز صفر بار آمده اما
نام‌های هسته‌اش (bloombergEMSX و emsx و xtrader و
createOrder) همان مانده‌های D8 گام ۸۱۴ Datafeed هستند
و سند جاری‌شان زیر Datafeed است، پس ساختنشان زیر این
نام شمارش دوباره بود. در برابر، از فهرست رسمی
سازنده‌های ابزار Financial Instruments Toolbox در
MathWorks دست‌کم بیست‌ونه نام سادهٔ مستند شمرده شد و
غیبت هر بیست‌ونه نام پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۴۶۵ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۸
است). این گام هشت سازندهٔ هسته را می‌سازد و بیست‌ویک
نام مستند دیگر غایب و در مانده‌اند و ساخته نشدند:
instasian و instbarrier و instoptbnd و instcompound و
instoptstock و instswaption و instadd و instaddfield و
instdisp و instfind و instselect و intenvset و
intenvget و asianbycrr و barrierbybls و instoptembnd و
instoptfloat و instrangefloat و bondbyzero و swapbyzero
و intenvprice؛ دو نام cfamounts و cfdates از پیش حاضر
بودند و ساخته نشدند. قرارداد هر نام از مستندات رسمی
MathWorks خوانده شد:
instbond(CouponRate,Settle,Maturity) مجموعهٔ Bond
می‌سازد؛ instcbond(CouponRate,Settle,Maturity,
ConvRatio) مجموعهٔ CBond؛ instcap(Strike,Settle,
Maturity) مجموعهٔ Cap و Settle پیش از Maturity؛
instfloor(Strike,Settle,Maturity) مجموعهٔ Floor؛
instfixed(CouponRate,Settle,Maturity) مجموعهٔ Fixed؛
instfloat(Spread,Settle,Maturity) مجموعهٔ Float و
Spread بر حسب نقطهٔ پایه؛ instswap(LegRate,Settle,
Maturity) مجموعهٔ Swap؛ instcf(CFlowAmounts,
CFlowDates,Settle) مجموعهٔ CashFlow. موتور
قیمت‌گذاری واقعی نیست: هیچ قیمتی محاسبه نمی‌شود، هیچ
حساسیتی گرفته نمی‌شود و Priced و Hedged همیشه صفرند و
هیچ موفقیتی جعل نشد؛ هستهٔ واقعی حالت و رجیستری
درحافظه است: هر سازنده واقعاً در رجیستری این فرایند
ذخیره می‌شود (Stored یک و NumInstruments شمار
ابزارهای همان جفت تاریخ و NumType شمار همان نوع برای
آن جفت) و TenorDays و Checksum از ورودی‌ها
بازمحاسبه می‌شوند، با Simulated یک. این مرز در D1 تا
D8 ثبت است. سیم‌کشی با glob خودکار ext_*.py در mr.py
است؛ mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۸۱۸ و ۱۸۱۸ و ۲۸۱۸) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس جفت‌تاریخ تازه و
نرخ‌ها و اسپرد و نسبت تبدیل و مبلغ‌های جریان تصادفی
ساخته شد و هر هشت سازنده با کد نوع و نرخ و تاریخ‌ها و
TenorDays و چک‌سام و شمارهای رجیستری سنجیده شد؛ مرجع
فرم بستهٔ مستقل پایتون خالص است. نتیجه:
cases=270 elements=32400 mismatches=0
(پیش از ساخت هر ۸ نام غایب بود، پس ناهمخوانی
۳۲٬۴۰۰ به ۰ رسید). جریان مستند و شانزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۸)

instbond، instcbond، instcap، instfloor، instfixed،
instfloat، instswap، instcf.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

instbonds و instcbonds و instcaps و instfloors و
instfixeds و instfloats و instswaps و instcfs و
Instbond و Instcap و Instswap و Instcf؛ غیبتشان در تست
نگهبان پین شده است. نام‌های مستند ساخته‌نشده
(بیست‌ویک نام instasian و instbarrier و instoptbnd و
instcompound و instoptstock و instswaption و instadd و
instaddfield و instdisp و instfind و instselect و
intenvset و intenvget و asianbycrr و barrierbybls و
instoptembnd و instoptfloat و instrangefloat و
bondbyzero و swapbyzero و intenvprice) در مانده
می‌مانند و دو نام cfamounts و cfdates از پیش حاضر
بودند و ساخته نشدند.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار رجیستری است؛ ساختار InstSet
  مستند با فیلدهای FinObj و IndexTable و Type
  برنمی‌گردد و Priced صفر است.
- D2: instbond فقط در رجیستری می‌نشیند و هیچ قیمت
  Bond از intenvprice یا bondbyzero گرفته نمی‌شود؛
  Priced صفر است.
- D3: instcbond فقط در رجیستری می‌نشیند و قیمت‌گذاری
  با تبدیل انجام نمی‌شود؛ Priced صفر است.
- D4: instcap و instfloor فقط در رجیستری می‌نشینند و
  از درخت نرخ قیمت نمی‌گیرند؛ Priced صفر است.
- D5: instfixed و instfloat فقط در رجیستری می‌نشینند
  و با منحنی صفر قیمت نمی‌گیرند؛ Priced صفر است.
- D6: instswap فقط در رجیستری می‌نشیند و حساسیت و
  پوشش ریسک ندارد؛ Hedged صفر است.
- D7: instcf فقط در رجیستری می‌نشیند و جریان‌ها
  تنزیل نمی‌شوند؛ Priced صفر است.
- D8 (مرز واقعی موتور): بیست‌ویک نام مستند instasian
  و instbarrier و instoptbnd و instcompound و
  instoptstock و instswaption و instadd و instaddfield
  و instdisp و instfind و instselect و intenvset و
  intenvget و asianbycrr و barrierbybls و instoptembnd
  و instoptfloat و instrangefloat و bondbyzero و
  swapbyzero و intenvprice ساخته نشدند و هیچ قیمت
  واقعی‌ای محاسبه نمی‌شود؛ Priced صفر است و هیچ‌یک
  شبیه‌سازی نشدند و صادقانه غایب‌اند.
