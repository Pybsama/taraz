# گام ۷۱۳ — سازگاری Control System Toolbox (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz710-fa.md در ext_compat713.py
رسیدگی شد: ۱۰ نام تازهٔ مستند (setValue، getBlockValue،
setBlockValue، replaceBlock، nblocks، showTunable،
showBlockValue، getCompSensitivity، pidstd2، connectOptions)
و ۲۷ override؛ ثبت با glob خودکار ext_compat*.py، mr.py
دست نخورد. هر هشت نقص نیمه‌بسته با ماندهٔ برچسب‌خورده؛
۵ پین test_fuzz710 برداشته و ۳ پین ماند (D1، D3، D6).
فازینگ خود گام: ۳۶۰ کیس و ۱۳٬۳۲۰ عنصر، ناهمخوانی ۰،
سه بذر ۷۱۳/۱۷۱۳/۲۷۱۳ در برابر SciPy و فرم بسته و حل
مستقیم معادلات؛ بازاجرای پیکرهٔ ۷۱۰: ۰ از ۲۹٬۳۰۸.
نگهبان test_compat713: ۲۱ تست (۸ پین مانده). ۱۲ نام
بی‌سند یا غلط‌حروف رد شدند. جزئیات مانده‌ها در گزارش
لاین و پین‌های نگهبان است؛ هیچ معنای ساختگی تمام‌بسته
اعلام نشد.
