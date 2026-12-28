# گام ۷۱۷ — سازگاری Curve Fitting Toolbox (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz714-fa.md در ext_compat717.py
رسیدگی شد: ۳ نام تازهٔ مستند (fnplt، slvblk، rpmak؛
غیبت هر سه پیش از ساخت با جمع کل ۵۶۶۲ راستی‌آزمایی شد)
و ۱۴ override (fnval، fnder، spapi، spap2، spaps،
cscvn، fnbrk، fn2fm، fncmb، fnint، fnzeros، fnrfn،
fnxtr، spcol)؛ ثبت با glob خودکار ext_compat*.py،
mr.py دست نخورد. هر هشت نقص نیمه‌بسته با ماندهٔ
برچسب‌خورده؛ ۷ پین test_fuzz714 برداشته و ۱ پین ماند
(D7 شمار نقاط spcrv). فازینگ خود گام: ۲۴۰ کیس و
۱۱٬۳۰۰ عنصر، ناهمخوانی ۰، سه بذر ۷۱۷/۱۷۱۷/۲۷۱۷ در
برابر BSpline و CubicSpline SciPy و فرم بسته؛
بازاجرای پیکرهٔ ۷۱۴: ۰ از ۷۱٬۱۰۷ (۳۶۰ کیس). نگهبان
test_compat717: ۱۸ تست (۶ پین مانده: stform، tpapi،
bkbrk، شمار spcrv، مشتق rB، تقسیم dim>1) و
test_fuzz714: ۶ تست (۱ پین). حدس‌های برچسب‌خورده:
جهت‌گیری مقدارهای شبکه‌ای، چیدمان دقیق slvblk، پهنای
دقیق براکت fnzeros، شمار پیش‌فرض fnplt، مقیاس rho در
spaps، گره‌های spap2(l,...) و معنای مرتبهٔ fnxtr.
جزئیات مانده‌ها در گزارش لاین و پین‌های نگهبان است؛
هیچ معنای ساختگی تمام‌بسته اعلام نشد.
