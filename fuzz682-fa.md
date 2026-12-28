# گام ۶۸۲ — هستهٔ Symbolic Math Toolbox (لاین ۲)

## شاهد

نامزدها پیش از انتخاب در PHASES-fa.md سنجیده شدند: RF و
Antenna و Phased Array و Radar و WLAN و 5G و Vehicle
Network و UAV و Robotics System و Navigation و Sensor
Fusion و Medical Imaging و Bioinformatics و Financial و
Econometrics و Risk Management و Wavelet و Curve Fitting
و Global Optimization همگی در PHASES هستند (هستهٔ فازینگ
شده‌اند)؛ Symbolic در PHASES صفر بار آمده بود و برداشته
شد. در آغاز لاین شمار builtinها ۵۳۴۲ بود و غیبت هر ۴۵ نام
زیر پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد؛
افزودهٔ این فایل دقیقاً ۴۵ است (لاین‌های موازی جمع کل را
جابه‌جا می‌کنند). قراردادها از صفحات رسمی MathWorks خوانده
شد: solve(eqn,var) معادله را حل می‌کند و اگر eqn عبارت
باشد سمت راست صفر فرض می‌شود و دستگاه با خروجی ساختار
برمی‌گردد
(https://au.mathworks.com/help/symbolic/sym.solve.html)؛
taylor(f,var) بسط تا مرتبهٔ پنجم در صفر است و پیش‌فرض
Order برابر ۶ و ExpansionPoint نقطهٔ بسط است، مثال رسمی
taylor(log(x),x,'ExpansionPoint',1)
(https://in.mathworks.com/help/symbolic/sym.taylor.html)؛
symsum(f,k,a,b) جمع سری از a تا b و صورت کران برداری
[a b] هم‌ارز است
(https://www.mathworks.com/help/releases/R2023a/symbolic/sym.symsum.html)؛
expand و collect و children و rewrite و partfrac و horner
و numden ابزار بازآرایی عبارت‌اند
(https://in.mathworks.com/help/symbolic/choose-function-to-rearrange-expression.html)؛
coeffs ضرایب را صعودی می‌دهد، برخلاف قرارداد نزولی
چندجمله‌ای‌های عددی (و sym2poly نزولی است). هستهٔ واقعی:
تجزیه‌گر عبارت (عملگر و تابع و رابطه و piecewise)، بسط
دقیق چندجمله‌ای با کسر دقیق Fraction، عبارت گویای
تک‌متغیره با کاهش عامل مشترک، مشتق قاعده‌ای درونی برای
jacobian و hessian و taylor، حل چندجمله‌ای (ریشهٔ گویا و
درجه‌دو دقیق) و دستگاه خطی، حد گویا با حذف عامل مشترک،
لاپلاس و عکس آن و تبدیل Z، جمع چندجمله‌ای با درون‌یابی
دقیق. عبارت نمادین ساختار با فیلدهای SymExpr و SymVars و
SymClass و SymValue است (D1). وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۶۸۲ و ۱۶۸۲ و ۲۶۸۲) در برابر مرجع
مستقل پایتون خالص اجرا شد: چندجمله‌ای تصادفی درجهٔ ۱ تا ۵
با ضرایب صحیح، coeffs صعودی و polynomialDegree و subs و
symvar و مقدار تیلور مرتبهٔ ۴ و symsum و لاپلاس در s=2 و
ریشه‌های درجه‌دو ساخته‌شده از ریشه‌های معلوم و حد گویای
(p(x)-p(a))/(x-a) همگی در برابر مرجع. نتیجه:
cases=360 elements=4660 mismatches=0. هر ۴۵ مثال راهنما
و مثال‌های مستند (coeffs صعودی، solve عبارت و دستگاه،
تیلور log در ۱، symsum مربع‌ها ۳۸۵، لاپلاس sin(2t) و عکس
آن، partfrac، symvar الفبایی، heaviside(0)=1/2،
assumptions با assume/assumeAlso، equationsToMatrix) نیز
اجرا شد. تست نگهبان ۱۲ تست دارد: ۵ سبز و ۷ expectedFailure
برای D1 تا D7.

## نام‌های افزوده (۴۵)

sym، syms، str2sym، symvar، expand، collect، horner،
coeffs، polynomialDegree، numden، partfrac، subs، solve،
taylor، limit، laplace، ilaplace، ztrans، jacobian،
hessian، symsum، symprod، vpa، digits، poly2sym، sym2poly،
resultant، discriminant، children، rewrite، pretty،
latex، matlabFunction، symfun، assumptions، assume،
assumeAlso، sympref، symType، isSymType، piecewise،
heaviside، dirac، kroneckerDelta، equationsToMatrix.

## نام‌های ردشده (۲۲، بی‌سند و پین‌شده در تست)

Sym، SYMS، str2Sym، symVar، Expand، Solve، Taylor،
Laplace، iLaplace، Jacobian، Hessian، symSum، VPA،
poly2Sym، sym2Poly، matlabfunction، Heaviside، Dirac،
Piecewise، Assume، Symfun، zTrans — صورت‌های غلط از نظر
بزرگی/کوچکی حروف‌اند و در MATLAB مستند نیستند؛ غیبتشان در
تست نگهبان پین شده است. نام‌های نقطه‌دار (sym.*) نیز رد
شدند چون به BUILTINS نمی‌رسند (D8).

## انحراف‌ها D1 تا D8

- D1: عبارت نمادین ساختار است (SymExpr و SymVars و
  SymClass و SymValue)، نه شیء sym؛ حساب x+1 و مقایسه و
  صورت دستوری syms x و double(sym) به این هسته نمی‌رسد و
  خروجی‌های برداری (solve و coeffs نمادین و symvar و
  jacobian و hessian) سلول‌اند نه آرایهٔ sym. ورودی از
  رشته یا ساختار خوانده می‌شود و SymExpr بازتجزیه می‌شود،
  پس صورت بسط‌نیافته (مثل (x+1)^2) در children نمی‌ماند.
- D2: نام‌های diff و int و gradient و factor و simplify
  از پیش معنای عددی/گرافی/اول دارند و dispatch نمادین روی
  آن‌ها نیست؛ مشتق فقط درونی است (jacobian و hessian و
  taylor) و انتگرال نمادین و ساده‌سازی و فاکتورگیری
  چندجمله‌ای نام ندارند. اصلاحشان کار لاین سازگاری است.
- D3: زیرمجموعهٔ CAS است: چندجمله‌ای/گویا با اتم‌های
  sin و cos و exp و log و sqrt و مانند آن؛ ساده‌سازی
  همانی (sin^2+cos^2) و dsolve و حل غیرخطی دستگاه و
  solve درجهٔ بالای ۲ با ریشهٔ ناگویا (عدد دهدهی) و
  symsum تا بی‌نهایت و حد غیرگویا (تقریب عددی برچسب‌خورده)
  بیرون آن است.
- D4: صورت خروجی چند نام با MATLAB فرق دارد:
  matlabFunction رشتهٔ @(x) برمی‌گرداند نه دستهٔ تابع،
  pretty رشته برمی‌گرداند نه نمایش دوبعدی، assume و
  assumeAlso سلول فرض‌ها برمی‌گردانند، sympref ساختار
  برمی‌گرداند و solve دستگاه ساختار رشته‌هاست نه sym.
- D5: فرض‌ها فقط در رجیستری نام ثبت می‌شوند و بر solve و
  limit و ساده‌سازی اثر نمی‌گذارند؛ sympref فقط
  FloatingPointOutput و PolynomialDisplayStyle
  (ascend/descend) را می‌شناسد.
- D6: vpa و digits دقت دلخواه واقعی نیستند: تقریب از
  float ساخته می‌شود و رقم‌های پس از حدود ۱۵ رقم معنادار
  معتبر نیستند؛ digits فقط رجیستری دقت پیش‌فرض است.
- D7: تبدیل‌ها زیرمجموعه‌اند: laplace برای چندجمله‌ای و
  exp و sin و cos و heaviside و dirac خطی، ilaplace برای
  گویای با عامل‌های خطی گویا و یک درجه‌دو s^2+w^2،
  ztrans برای چندجمله‌ای در n؛ fourier و ifourier و
  iztrans ساخته نشدند.
- D8 (مرز واقعی موتور): نام‌های نقطه‌دار (sym.*) به
  BUILTINS نمی‌رسند؛ شرط piecewise رشته است نه نامعادلهٔ
  sym، symfun فراخوانی‌پذیر نیست (f(2) کار نمی‌کند) و
  matlabFunction فایل نمی‌نویسد و گزینهٔ File ندارد.
