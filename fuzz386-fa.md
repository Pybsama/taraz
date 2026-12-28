# گام ۳۸۶ — فازینگ حل‌گرهای بهینه‌سازی، گذر سوم (Lane 2)

## شاهد و روش

گذر سوم خانواده است: گام ۲۷۰ مقدارها را پهن و گام ۳۱۴ فهرست
خروجی و KKT و گزینه‌ها را سنجید و حل‌گرهای سراسری را کنار
گذاشت. این گذر مسئله‌های تصادفی بزرگ در برابر مرجع مستقل و
حل‌گرهای سراسری را می‌سنجد. `fuzz386_optim.py` با سه بذر
386386 و 2718 و 42، شمارش ۱٬۳۰۸ کیس و ۵٬۸۹۸ عنصر: `linprog`
در برابر HiGHS ‏SciPy، `quadprog` کران‌دار با شمارش دقیق
مجموعهٔ فعال، `intlinprog` با شمارش فراگیر (از جمله کران
کسری)، `lsqnonneg` در برابر `nnls` و `lsqlin` در برابر
`lsq_linear`، `fminsearch` و `fminunc` و `fmincon` روی
درجهٔ دوم با بهینهٔ تحلیلی و حفظ شکل x0، `fminbnd` در برابر
`minimize_scalar`، `fsolve` و `fzero` با ریشهٔ شناخته‌شده،
`lsqnonlin` و `lsqcurvefit` با پارامتر شناخته‌شده، و
`ga` و `particleswarm` و `patternsearch` و `simulannealbnd`
و `surrogateopt` و `paretosearch` و `gamultiobj` با بهینهٔ
شناخته‌شده و نامغلوبی پارتو، به‌علاوهٔ exitflagهای مستند
‎-2‎ (ناشدنی) و ‎-3‎ (بی‌کران) و ورودی‌های نامعتبر.
تلرانس‌ها: مقدارها 1e-6 تا 1e-7 نسبی، `fmincon` ‏1e-5،
`fminsearch` و `fminbnd` ‏2e-3 (TolX پیش‌فرض)، سراسری‌ها
دروازهٔ fval شل و exitflag ویژگی (0 یا 1 برای ga و
gamultiobj، چون اتمام نسل‌ها قرارداد است نه نقص).

نتیجهٔ نخست ۶۶۱/۵٬۸۹۸ عنصر ناهمخوان بود؛ پس از ساخت نام
غایب optimizableVariable در `ext_fuzz386.py` به ۶۳۱/۵٬۸۹۸
رسید (builtin از 3050 به 3051). همهٔ بخش‌های دیگر صفر
ناهمخوانی داشتند: linprog ‏(674 عنصر)، quadprog ‏(403)،
intlinprog با A ‏(180)، lsqlin ‏(451)، fminsearch و fminunc
‏(453 هر یک)، fmincon ‏(303)، fminbnd ‏(360)، fsolve ‏(375)،
fzero ‏(150)، lsqnonlin و lsqcurvefit ‏(240 هر یک)، سراسری‌ها
‏(72 هر یک و paretosearch و gamultiobj ‏21 هر یک)، exitflagها
‏(15) و نامعتبرها ‏(39). mr.py دست نخورد؛ کامیت با
هماهنگ‌کننده است.

## کاتالوگ نقص‌ها

- D1 (۵۳۶ عنصر، lsqnonneg): علامت residual وارونه است.
  قرارداد مستند MathWorks ‏residual = d - C*x است (بر خلاف
  lsqlin که C*x - d می‌دهد)؛ تراز C*x - d می‌دهد. x و
  resnorm و exitflag درست‌اند. بازتولید:
  `[x,rn,res]=lsqnonneg([1 0;0 1;1 1],[-1;2;0.5])` می‌دهد
  res برابر `[1;-0.75;0.75]` (متلب: `[-1;0.75;-0.75]`).
- D2 (۸۳ عنصر، intlinprog): کران بالای کسری با A تهی خاموش
  جواب صفر می‌دهد و exitflag=1. بازتولید:
  `[x,f,ef]=intlinprog([-1],1,[],[],[],[],[0],[2.5])` می‌دهد
  x=0 و f=0 (درست: x=2 و f=-2). با A ناتهی همان مسئله درست
  حل می‌شود و کران پایین کسری هم درست است؛ نقص فقط مسیر
  ub کسری و A تهی است و هر متغیر را صفر می‌کند.
- D3 (۹ عنصر، optimoptions): سه حل‌گر سراسری مستند شناخته
  نمی‌شوند: `optimoptions('gamultiobj')` و
  `optimoptions('paretosearch')` و
  `optimoptions('surrogateopt')` خطای «حل‌گر ناشناخته»
  می‌دهند، حال آنکه lsqlin و coneprog و fgoalattain و
  fseminf (نقص D7 گام ۳۱۴) اکنون پذیرفته می‌شوند.
- D4 (۳ عنصر، bayesopt): صورت مستند `bayesopt(fun,vars)` با
  vars از optimizableVariable پذیرفته نمی‌شود؛ امضای تراز
  `bayesopt(fun,lb,ub,...)` نامتلبی است و vars ساختاری را با
  خطای «ساختار عدد یا ماتریس نیست» رد می‌کند. بازتولید:
  `v=optimizableVariable('x',[0 5]); bayesopt(@(t)(t.x-2)^2,v)`.

## نام‌های غایب

تنها optimizableVariable بود که ساخته شد: ویژگی‌های Name و
Range و Type ‏('real' پیش‌فرض، 'integer'، 'categorical' با
سلول رده‌ها) و Transform ‏('none' یا 'log') و Optimize
‏(true پیش‌فرض)، با وارسی بازه و نوع. لایهٔ problem-based
‏(optimproblem و optimvar و مانندشان) ماندهٔ ثبت‌شدهٔ گام‌های
۲۷۰ و ۳۱۴ است و در این گذر شمرده نشد.
