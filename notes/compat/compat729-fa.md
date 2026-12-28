# گام ۷۲۹ — سازگاری Parallel Computing Toolbox (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz726-fa.md در
ext_compat729.py رسیدگی شد: ۱۳ نام تازهٔ مستند
(codistributor2dbc و Composite و getCodistributor و
getLocalPart و globalIndices و findJob و findTask و
demote و promote و recreate و saveProfile و
saveAsProfile و backgroundPool؛ غیبت هر ۱۳ پیش از
ساخت با جمع کل ۵۷۸۶ راستی‌آزمایی شد) و ۴۳ override
(۲۸ نام گام ۷۲۶ روی رجیستری خود این فایل، چون
رجیستری آن گام بسته بود، و ۱۵ نام عمومی class و isa
و isobject و properties و methods و delete و gather
و wait و diary و load و size و numel و isempty و
length و ndims با واگذاری به رفتار پیشین برای
غیرموازی)؛ ثبت با glob خودکار ext_compat*، mr.py
دست نخورد. D1 کارگر واقعی نیست و نمی‌تواند باشد؛
استخر تازه پیشین را قطع می‌کند و شمار پیش‌فرض از CPU
منطقی است نه هستهٔ فیزیکی مستند و سنجاق ماند. D2
class نام‌های مستند parallel.Pool و parallel.Future
و parallel.Job و parallel.Cluster را می‌دهد،
delete(pool/job/task) کار می‌کند، نحو متدی
p.addAttachedFiles و j.submit با فیلد handle برقرار
است و ویژگی فقط‌خواندنی خطا می‌دهد. D3 gather وارون
distributed و codistributed و Composite شد، حساب و
مقایسه و ترانهاده و اندیس‌گذاری عددی و size و numel
روی آرایهٔ توزیع‌شده کار می‌کند و codistributor2dbc
با LabGrid و BlockSize و Orientation و
getCodistributor و getLocalPart و globalIndices با
مثال مستند [6 6 5 5] ساخته شد؛ اندیس colon و
فیلدهای DistributedKind و Data و Values که از سند
نیستند مانده و سنجاق دارند. D4 بلوک کلیدواژه‌ای
spmd نحو موتور می‌خواهد و بی‌دست‌کاری mr.py نمی‌شود
و سنجاق ماند. D5 Future معوق شد: تا fetchOutputs
یا wait اجرا نمی‌شود، State='queued' دیده می‌شود و
cancel پیش از اجرا اثر دارد؛ حالت running و
pause نابندنده در تک‌نخی نمی‌شود و سنجاق دارد. D6
شیء دست کاربر درجا به‌روز می‌شود (j.State پس از
submit همان‌جا finished است و alias هم آن را
می‌بیند) و submit و cancel خروجی برنمی‌گردانند؛
نسخهٔ دوم snapshot از gcp کهنه می‌ماند و سنجاق
دارد. D7 اشیای نقطه‌دار parallel.pool.DataQueue و
parallel.pool.Constant نام تخت مستند ندارند و ساخته
نشدند و سنجاق ماند؛ backgroundPool تخت مستند با
شمار min(8, CPU منطقی) به‌عنوان حدس برچسب‌خورده
ساخته شد. D8 findJob و findTask و promote و
demote و recreate و saveProfile و saveAsProfile
(فقط نشست جاری) و wait و diary و load و صورت
اسکریپتی batch روی فایل .m و پیش‌فرض‌های مستند
parforOptions (MaxNumWorkers=Inf و
RangePartitionMethod='auto' و AttachedFiles و
AdditionalPaths خالی و خطای fixed بی‌SubrangeSize) و
شکل مستند tocBytes (numWorkers در ۲) اعمال شد؛
زمان‌بند و انبار پایدار و پروفایل دلخواه و تحلیل
خودکار listAutoAttachedFiles و GPU واقعی نیست و
سنجاق دارد. ۴ پین test_fuzz726 برداشته شد (D2 و D3
و D5 و D6) و ۴ پین ماند (D1 و D4 و D7 و D8).
فازینگ خود گام: ۱۸۰ کیس و ۳٬۳۷۸ عنصر، ناهمخوانی ۰،
سه بذر ۷۲۹/۱۷۲۹/۲۷۲۹؛ بازاجرای پیکرهٔ ۷۲۶: ۰ از
۱۶٬۳۹۹ (۲۷۰ کیس). نگهبان test_compat729: ۱۹ تست
(۸ پین مانده: کارگر واقعی، بلوک spmd، DataQueue
نقطه‌دار، پروفایل دلخواه و زمان‌بند، حالت running،
snapshot دوم gcp، اندیس colon، تحلیل خودکار
listAutoAttachedFiles) و test_fuzz726: ۹ تست (۴
پین). هیچ معنای ساختگی تمام‌بسته اعلام نشد؛ حدس‌ها
در docstring فایل برچسب خورده‌اند.
