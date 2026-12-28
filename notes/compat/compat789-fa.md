# گام ۷۸۹ — سازگاری Polyspace متلب (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz786-fa.md در
ext_compat789.py رسیدگی شد: ۶ نام تازهٔ مستند رسمی
MathWorks (polyspaceBugFinderServer و
polyspaceCodeProverServer و polyspaceAutosar و
pslinkfun و polyspaceArtifact و
pslinkrunCrossRelease، هر شش همان نام‌های سادهٔ مستند
ساخته‌نشدهٔ کاتالوگ گام ۷۸۶ که در صفحه‌های رسمی
MathWorks وارسی شدند؛ غیبت هر ۶ پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۶۳۶۲ راستی‌آزمایی شد و جمع با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً ۶
است) و ۸ override (هر ۸ نام گام ۷۸۶)؛ ثبت با glob
خودکار ext_compat* پس از ext_fuzz786، mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد. سبد فازینگ گام ۷۸۶ عیناً
حفظ شد و در بازاجرا ۲۷۰ کیس و ۲۱٬۶۰۰ عنصر و ناهمخوانی
۰ داد؛ فقط رفتار واقعیِ قابل‌سنجش و میدان‌های صادقانه
افزوده شد. هیچ موفقیتی جعل نشد: Status و Analyzed و
Created و Found و Integrated و Packaged و Generated و
Annotated و Opened و Stopped همیشه صفرند و هیچ تحلیل
ایستایی رانده و هیچ نتیجهٔ تحلیل (نقص و خطای زمان اجرا
و قاعدهٔ کدگذاری) ساخته نمی‌شود.

D1 نیمه‌بسته: runnerها و pslinkrun و polyspacePackNGo
میدان Message علت انجام‌نشدن و مسیرهای برنامه‌ریزی‌شده
و وجود و اندازهٔ واقعی فایل‌ها روی دیسک دارند
(TargetExists و TargetBytes و SourcesExists و ResultsDir
و ResultsDirExists و OptionsFileExists و
PlannedResultsDir و PlannedZip و ZipExists) و
polyspaceAutosar با دو خروجی شکل مستند [status,msg] را
واقعاً می‌دهد (status صفر صادقانه و msg علت انجام‌نشدن)
و pslinkrunCrossRelease با دو خروجی دو مسیر تهی صادقانه
می‌دهد؛ تک‌خروجی‌ها همچنان ساختارند نه status عددی یا
مسیر پوشهٔ مستند و سنجاق ماند. D2 نیمه‌بسته: گزینه‌های
مستند ‎-checkers و ‎-lang و ‎-compiler و ‎-target و
‎-misra3 اعتبارسنجی و پرچم می‌شوند (HasCheckers و
HasLang و HasCompiler و HasTarget و HasMisra) و وجود
واقعی منبع و فایل گزینه سنجیده می‌شود؛ هیچ تحلیل
ایستای واقعی (نقص و خطای زمان اجرا و قواعد کدگذاری)
رانده و رابط کاربری گشوده نمی‌شود و Status و Analyzed
صفر ماندند و سنجاق ماند. D3 نیمه‌بسته:
polyspaceConfigure متن فرمان ساخت (BuildCommand) و مسیر
خروجی برنامه‌ریزی‌شده (OutputFile و OutputExists واقعی)
و پایگاه دادهٔ کامپایل (CompilationDatabase و
CompilationDatabaseExists واقعی) و BuildTraced صفر
دارد؛ هیچ فرمان ساختی ردیابی و پروژه و فایل گزینه‌ای
ساخته یا خوانده نمی‌شود و Created صفر ماند و سنجاق
ماند. D4 نیمه‌بسته: polyspaceroot سکوی واقعی
(Platform) و حضور متغیر محیطی POLYSPACE_ROOT (EnvRoot و
EnvRootPresent) و حضور اجرایی polyspace-bug-finder روی
PATH (BugFinderOnPath) را واقعاً می‌سنجد؛ هیچ نصب
واقعی‌ای یافته نمی‌شود و Root تهی و Found صفر ماند و
سنجاق ماند. D5 نیمه‌بسته: polyspacesetup پوشهٔ
داده‌شده (Folder) و وجود واقعی آن (FolderExists) و
LinkWritten صفر دارد؛ هیچ پیوند نصبی برقرار یا قطع و
پوشه‌ای فهرست نمی‌شود و Integrated صفر ماند و سنجاق
ماند. D6 نیمه‌بسته: pslinkoptions پیش‌فرض‌های مستند را
به صورت متن واقعی دارد (VerificationMode برابر
BugFinder و ResultDir برابر results_$ModelName$ و
VerificationSettings برابر PrjConfig) و Settable صفر
صادقانه است؛ شیء قابل تنظیم نیست و انتساب
VerificationMode کد VerificationModeCode را همگام
نمی‌کند و سنجاق ماند. D7 نیمه‌بسته: pslinkrun وجود
واقعی فایل مدل (ModelFileExists برای ‎.slx و ‎.mdl) و
پوشهٔ نتایج برنامه‌ریزی‌شده و وجود واقعی آن و
polyspacePackNGo مسیر بایگانی برنامه‌ریزی‌شده و وجود
واقعی آن را می‌سنجند و pslinkfun (annotations و
openresults و settemplate و gettemplate و
advancedoptions و enablebacktomodel و help و metrics و
jobmonitor و stop) و polyspaceArtifact و
pslinkrunCrossRelease به صورت تحلیلی با صفرهای صادقانه
ساخته شدند؛ هیچ کد تولیدشده‌ای تحلیل و بایگانی و مصنوعی
ساخته و مدل و S-Function واقعی خوانده نمی‌شود و
Analyzed و Packaged و Generated صفر ماندند و سنجاق
ماند. D8 نیمه‌بسته: شش نام سادهٔ مستند مانده ساخته شد؛
نحو نقطه‌دار polyspace.Project و polyspace.Options و
polyspace.BugFinderResults و
polyspace.CodeProverResults و
polyspace.CodingRulesOptions و
polyspace.GenericTargetOptions و
polyspace.ModelLinkOptions نیست و سنجاق ماند.
حدس‌های برچسب‌خورده در docstring فایل‌اند: مجموعهٔ پرچم
سرورها همان مجموعهٔ runner گام ۷۸۶، پوشهٔ نتایج
برنامه‌ریزی‌شده از پیش‌فرض مستند results_$ModelName$،
بایگانی برنامه‌ریزی‌شده با پسوند ‎.zip کنار نام مدل، متن
تهی pslinkfun('gettemplate') به جای مسیر قالب واقعی، دو
مسیر تهی pslinkrunCrossRelease، و میدان‌های شبیه‌سازی
Message و TargetExists و TargetBytes و Sources و
SourcesExists و ResultsDir و ResultsDirExists و
OptionsFile و OptionsFileExists و HasCheckers و
HasLang و HasCompiler و HasTarget و HasMisra و Server و
BuildCommand و OutputFile و OutputExists و
CompilationDatabase و CompilationDatabaseExists و
BuildTraced و Platform و EnvRoot و EnvRootPresent و
BugFinderOnPath و Folder و FolderExists و LinkWritten و
VerificationMode و ResultDir و VerificationSettings و
Settable و ModelFileExists و PlannedResultsDir و
PlannedZip و ZipExists و ModeCode و ProjectFolder و
ProjectFolderExists و ArxmlDir و SourcesDir و
OutputPlatformProject و Action و ActionCode و
AnnotationType و AnnotationKind و Template و
TemplateExists و Annotated و Opened و Stopped و Model و
HasOpts و AsModelRef و ArtifactsSpecified و Generated و
PathToArtifacts. هیچ معنای ساختگی تمام‌بسته اعلام نشد و
هیچ D تمام‌بسته نیست؛ هر هشت نیمه‌بسته‌اند.

هیچ پین test_fuzz786 برداشته نشد (هر ۸ پین D1 تا D8
ماند، چون هیچ‌یک موفقیت غیرمنتظره نداد)؛ آن نگهبان
همچنان ۱۳ تست دارد. فازینگ خود گام: ۱۸۰ کیس و ۵٬۹۴۰
عنصر، ناهمخوانی ۰، سه بذر ۷۸۹ و ۱۷۸۹ و ۲۷۸۹، در برابر
مرجع مستقل شمار گزینه و پرچم‌های ‎-checkers و ‎-lang و
حالت polyspaceAutosar و کد عمل pslinkfun و طول مدل و
asModelRef و پوشهٔ نتایج برنامه‌ریزی‌شده و متن
پیش‌فرض‌های pslinkoptions و وجود پوشهٔ setup و صفرهای
Status و Analyzed و Created و Generated و Integrated؛
بازاجرای سبد ۷۸۶: ۲۷۰ کیس و ۲۱٬۶۰۰ عنصر، ناهمخوانی ۰.
نگهبان test_compat789: ۲۱ تست (۱۳ سبز و ۸ سنجاق مانده:
شکل تک‌خروجی، تحلیل واقعی، ردیابی ساخت، نصب واقعی،
پیوند نصب، شیء قابل تنظیم، تحلیل کد تولیدشده و
بسته‌بندی، رابط نقطه‌دار polyspace.*) و test_fuzz786:
۱۳ تست (۵ سبز و ۸ سنجاق)؛ مجموع هر دو ۳۴ تست با ۱۸ سبز
و ۱۶ سنجاق، و بازاجرای دوم نیز همان نتیجه را داد.
