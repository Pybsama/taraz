# گام ۷۱۴ — ماندهٔ اسپلاین Curve Fitting Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

هستهٔ fit و fittype و cfit و sfit در گام‌های ۴۴۶ و ۴۴۹
ساخته شده بود و نام «Curve Fitting» در PHASES-fa.md فقط
در همان دو گام و اشارهٔ گام ۶۷۰ آمده است؛ گام ۲۹۸ نیز
نام‌های csapi و fnint و fnplt و spapi را صریحاً «شمرده
نشدند» گذاشته بود، چون قراردادشان در آن اجرا شاهد
مستقل آفلاین نداشت. ماندهٔ محاسباتی مستندِ غایب،
خانوادهٔ اسپلاین B-form و ppform بود: هیچ‌یک از ۲۴ نام
زیر در mr.BUILTINS نبود و غیبت هر ۲۴ پیش از ساخت
راستی‌آزمایی شد (جمع کل هنگام نخستین بررسی ۵۶۲۸ بود و
با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۲۴ است). قراردادها از فهرست‌ها و صفحات رسمی MathWorks
Curve Fitting Toolbox خوانده شد: spmak(knots,coefs) با
order=length(knots)-number و مثال مستند
spmak(1:10,3:8) با order برابر ۴ و number برابر ۶؛
ppmak(breaks,coefs)؛ spapi(knots,x,y) با
k=length(knots)-length(x) و spapi(k,x,y) هم‌ارز
spapi(aptknt(x,k),x,y) و تکرار سایت به معنای شرط مشتق
(مثال مستند اسکولاتوری با گره‌های
[0 0 0 0 1 2 2 2 2] و سایت‌های [0 1 1 1 2])؛
spap2(knots,k,x,y,w) کمترین مربعات وزن‌دار و
spap2(l,k,x,y) با l قطعه؛ spaps(x,y,tol) هموارساز
مکعبی با مجموع وزن‌دار مربع باقیمانده برابر tol و
خروجی‌های [sp,values,rho]؛ csapi درون‌یاب مکعبی
not-a-knot به فرم pp؛ cscvn(points) منحنی مکعبی
پارامتری؛ augknt با چندگانگی دقیق k در دو سر و مثال
مستند augknt([1 2 3 3 3],2)=[1 1 2 3 3]؛ aveknt
میانگین‌های Greville؛ brk2knt و knt2brk و knt2mlt؛
aptknt برابر augknt([tau(1),aveknt(tau,k),tau(end)],k)؛
fnbrk و fn2fm و fncmb (از جمله صورت مستند fncmb(f,-1))
و fnint و fnmin با [minval,minsite] و fnzeros و fnjmp
و fnrfn و fnxtr؛ spcol ماتریس هم‌مکانی با سطر مشتق در
تکرار سایت؛ spcrv نقاط منحنی نقاط کنترل. تک‌متغیره است
با dim برداری در ضرایب؛ چندمتغیرهٔ شبکه‌ای و fnval روی
B-form در هسته نیست (مرز صریح D1 و D8). سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و خط
سیم‌کشی تازه‌ای لازم نیست. وابستگی تازه‌ای افزوده نشد؛
SciPy موجود است.

فازینگ سه‌بذری (بذرهای ۷۱۴ و ۱۷۱۴ و ۲۷۱۴) در برابر
مرجع مستقل اجرا شد: spapi و spap2 و spcol و spcrv در
برابر BSpline و design_matrix SciPy با حل هم‌مکانی و
کمترین مربعات مستقل؛ csapi و cscvn و fncmb و fnrfn و
fnxtr در برابر CubicSpline با bc_type برابر
not-a-knot؛ spaps در برابر make_smoothing_spline با لامبدای دوبخشی تا SSE=tol و
برابری SSE با tol؛ spmak و fn2fm و fnint در برابر
BSpline و antiderivative آن؛ augknt و aveknt و aptknt و
brk2knt و knt2brk و knt2mlt با فرمول بسته؛ fnmin و
fnzeros با ریشه و کمینهٔ بستهٔ درجه‌دو؛ fnjmp و fnbrk
با مقدار بسته. نتیجه:
cases=360 elements=71107 mismatches=0
(پیش از ساخت هر ۲۴ نام غایب بود، پس ناهمخوانی
۷۱٬۱۰۷ به ۰ رسید). هر ۲۴ مثال راهنما و مثال‌های
مستند بالا و هشت خطای اعتبارسنجی نیز اجرا شد. تست
نگهبان ۱۳ تست دارد: ۵ سبز و ۸ expectedFailure برای
D1 تا D8.

## نام‌های افزوده (۲۴)

spmak، ppmak، spapi، spap2، spaps، csapi، cscvn،
augknt، aveknt، brk2knt، knt2brk، knt2mlt، aptknt،
fnbrk، fn2fm، fncmb، fnint، fnmin، fnzeros، fnjmp،
fnrfn، fnxtr، spcol، spcrv.

## نام‌های ردشده (۲۵، بی‌سند/غلط‌حروف و پین‌شده در تست)

fm2fn و fnmax و spval و splinefit و cftool و sftool و
splinetool و spap3 و csap2 و fncmb2 (در فهرست رسمی
Curve Fitting نیستند؛ fn2fm مستند است و fm2fn نیست،
fnmin مستند است و fnmax نیست)؛ SPAPI و Spmak و csApi و
augKnt و fnBRK و spCol و cscVn و ppMak و fnInt و fnMin
و fnZeros و aptKnt و aveKnt و brk2Knt و knt2Brk
(صورت غلط از نظر بزرگی و کوچکی حروف)؛ غیبتشان در تست
نگهبان پین شده است.

## انحراف‌ها D1 تا D8

- D1 (مرز واقعی موتور): چندمتغیرهٔ شبکه‌ای
  (spapi و spap2 با سلول گره و سایت) و فرم‌های
  rational و stform و tensor-product پشتیبانی
  نمی‌شوند و fnval و fnder هسته روی B-form دیسپچ
  نمی‌کنند؛ ارزیابی B-form از راه fn2fm به pp است.
- D2: تبدیل pp به B-form کمینه نیست؛ چندگانگی درونی
  برابر order گرفته می‌شود تا هر قطعه مستقل باشد، پس
  number بزرگ‌تر از متلب است (csapi سه‌سایتی: ۸ در
  برابر ۵). fnrfn و fnint روی B-form نیز از همین راه
  برمی‌گردند. مقدارها دقیق‌اند، گره‌ها نه.
- D3: spaps فقط dim=1 است و مقیاس rho با متلب
  وریفای نشده است؛ گره‌های spap2(l,k,x,y) از شکست‌های
  یکنواخت ساخته می‌شوند، نه aptknt روی زیرتوالی x
  چنان‌که مستندات می‌گوید.
- D4: fnzeros ستون ریشهٔ دقیق [r;r] می‌دهد، نه بازهٔ
  براکت با پهنای مثبت متلب؛ fnxtr(f) بی‌بازه هر سو را
  به اندازهٔ یک قطعه می‌گسترد و صورت مرتبه‌ای آن
  پشتیبانی نمی‌شود.
- D5: fncmb تقسیم دو اسپلاین و ضرب dim>1 را
  پشتیبانی نمی‌کند و خروجی همیشه ppform است، نه فرم
  ورودی.
- D6: spcol با پرچم 'slvblk' همان ماتریس چگال را
  می‌دهد، نه فرم بلوکی تقریباً قطری؛ slvblk و bkbrk
  ساخته نشدند.
- D7: spcrv به‌جای زیرتقسیم‌بندی متلب، منحنی را روی
  شبکهٔ یکنواخت نمونه می‌گیرد؛ شمار نقاط و پارامتر
  نمونه‌ها با متلب یکی نیست، هرچند نقاط روی همان
  منحنی‌اند. پارامتر cscvn طول وتر است و شرط انتهایی
  آن با متلب زنده وریفای نشده است.
- D8: knt2mlt چندگانگی هر ورودی گره را هم‌طول بردار
  گره می‌دهد و این شکل با متلب زنده وریفای نشده است؛
  fnbrk(f) بی‌نام بخش، بخش نخست را برمی‌گرداند، نه
  نام فرم را چنان‌که متلب چاپ می‌کند.
