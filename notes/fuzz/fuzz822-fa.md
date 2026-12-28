# گام ۸۲۲ — هستهٔ Econometrics Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزد نخست Trading Toolbox در PHASES-fa.md و
DOCS-fa.md صفر بار آمده، اما گام ۸۱۸ آن را صادقانه رد
کرده بود: نام‌های هسته‌اش bloombergEMSX و emsx و
xtrader و createOrder همان مانده‌های D8 گام ۸۱۴
Datafeed هستند و سند جاری‌شان زیر Datafeed است، پس
ساختنشان زیر این نام شمارش دوباره بود؛ Risk Management
Toolbox نیز در PHASES-fa.md یک بار آمده و شرط صفر-بار
را ندارد. در برابر، Econometrics Toolbox در هر دو فایل
صفر بار آمده و هرگز ساخته نشده بود. از فهرست رسمی
MathWorks سی‌ودو نام سادهٔ مستند شمرده و پیش از ساخت در
برابر mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی
۶۴۸۱ بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این
فایل دقیقاً ۸ است): بیست‌ودو نام غایب بود و ده نام
arima و garch و egarch و gjr و vecm و ssm و dssm و
regARIMA و bayeslm و conjugateblm از پیش حاضر بودند و
ساخته نشدند. این گام هشت سازندهٔ هسته را می‌سازد و
چهارده نام مستند دیگر غایب و در مانده‌اند و ساخته
نشدند: mixsemiconjugateblm و msVAR و tsVAR و threshold
و sampleroptions و recreg و i10test و gctest و lmctest
و jcontest و lagmatrix و price2ret و ret2price و
fitrepanel. قرارداد هر نام از مستندات رسمی MathWorks
خوانده شد: varm(numseries,numlags) مدل VAR می‌سازد؛
bayesvarm(numseries,numlags) مدل Bayesian VAR با
پیشین پخش؛ normalbvarm(numseries,numlags) مدل
Bayesian VAR با پیشین نرمال همیوغ و کوواریانس ثابت؛ و
semiconjugateblm و diffuseblm و empiricalblm و
customblm و mixconjugateblm هر یک با NumPredictors مدل
رگرسیون خطی بیزی با پیشین خود می‌سازند و بُعد بتا
NumPredictors+1 است (با عرض از مبدأ). موتور برآورد
واقعی نیست: هیچ پارامتری برآورد نمی‌شود، هیچ پیش‌بینی
و شبیه‌سازی پسینی گرفته نمی‌شود و Estimated و
Forecasted همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ
واقعی حالت و رجیستری درحافظه است: هر سازنده واقعاً در
رجیستری این فرایند ذخیره می‌شود (Stored یک و NumModels
شمار مدل‌های همان جفت بُعد و NumType شمار همان نوع
برای آن جفت) و TotalParams و Checksum از ورودی‌ها با
فرم بسته بازمحاسبه می‌شوند، با Simulated یک. این مرز
در D1 تا D8 ثبت است. سیم‌کشی با glob خودکار ext_*.py
در mr.py است؛ mr.py دست نخورد و وابستگی تازه‌ای
افزوده نشد.

فازینگ سه‌بذری (بذرهای ۸۲۲ و ۱۸۲۲ و ۲۸۲۲) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس جفت‌بُعد تازه و
مرتبهٔ وقفهٔ تصادفی ساخته شد و هر هشت سازنده با کد
نوع و بُعدها و TotalParams و چک‌سام و شمارهای رجیستری
سنجیده شد؛ مرجع فرم بستهٔ مستقل پایتون خالص است.
نتیجه: cases=270 elements=25920 mismatches=0
(پیش از ساخت هر ۸ نام غایب بود، پس ناهمخوانی
۲۵٬۹۲۰ به ۰ رسید). جریان مستند و شانزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۸)

varm، bayesvarm، normalbvarm، semiconjugateblm،
diffuseblm، empiricalblm، customblm، mixconjugateblm.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

varms و bayesvarms و normalbvarms و semiconjugateblms
و diffuseblms و empiricalblms و customblms و
mixconjugateblms و Varm و Bayesvarm و Diffuseblm و
Customblm؛ غیبتشان در تست نگهبان پین شده است.
نام‌های مستند ساخته‌نشده (چهارده نام
mixsemiconjugateblm و msVAR و tsVAR و threshold و
sampleroptions و recreg و i10test و gctest و lmctest و
jcontest و lagmatrix و price2ret و ret2price و
fitrepanel) در مانده می‌مانند و ده نام arima و garch و
egarch و gjr و vecm و ssm و dssm و regARIMA و bayeslm
و conjugateblm از پیش حاضر بودند و ساخته نشدند.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار رجیستری است؛ شیء مدل مستند با
  ویژگی‌های نام‌دار برنمی‌گردد و Estimated صفر است.
- D2: varm فقط در رجیستری می‌نشیند و برآورد درست‌نمایی
  بیشینه با estimate انجام نمی‌شود؛ Estimated صفر
  است.
- D3: bayesvarm و normalbvarm فقط در رجیستری
  می‌نشینند و ابرپارامتر پیشین و نمونه‌گیری پسینی
  ندارند؛ Estimated صفر است.
- D4: سازنده‌های BLM فقط در رجیستری می‌نشینند و
  ویژگی‌های پیشین Mu و V و A و B ندارند؛ Estimated
  صفر است.
- D5: empiricalblm مستند BetaDraws و Sigma2Draws
  می‌خواهد؛ این هسته آن‌ها را نمی‌گیرد و Estimated
  صفر است.
- D6: customblm مستند دسته‌تابع LogPDF می‌خواهد؛ این
  هسته آن را نمی‌گیرد و Estimated صفر است.
- D7: هیچ پیش‌بینی و شبیه‌سازی با تابع‌های شیئی انجام
  نمی‌شود؛ Forecasted صفر است.
- D8 (مرز واقعی موتور): چهارده نام مستند
  mixsemiconjugateblm و msVAR و tsVAR و threshold و
  sampleroptions و recreg و i10test و gctest و
  lmctest و jcontest و lagmatrix و price2ret و
  ret2price و fitrepanel ساخته نشدند و هیچ برآورد
  واقعی‌ای انجام نمی‌شود؛ Estimated صفر است و هیچ‌یک
  شبیه‌سازی نشدند و صادقانه غایب‌اند.
