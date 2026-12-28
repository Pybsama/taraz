# گام ۷۴۱ — سازگاری SimBiology (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz738-fa.md در
ext_compat741.py رسیدگی شد: ۷ نام تازهٔ مستند
(addkineticlaw و createSimFunction و sbiodiff و
sbioplot و rmcontent و removedose و getsensmatrix؛
غیبت هر ۷ پیش از ساخت در برابر mr.BUILTINS با جمع کل
۵۹۱۷ راستی‌آزمایی شد) و ۴۴ override (۳۰ نام گام ۷۳۸
روی رجیستری کناری، و ۱۴ نام عمومی addrule و copyobj و
delete و commit و class و isa و isobject و properties
و methods و get و set و isvalid و eq و ne با واگذاری
به رفتار پیشین برای غیر-SimBiology)؛ ثبت با glob
خودکار ext_compat*، mr.py دست نخورد. قراردادها از
صفحه‌های رسمی MathWorks خوانده شد: addrule با
ruleTypeهای initialAssignment و repeatedAssignment و
rate، addkineticlaw با 'MassAction' و
ParameterVariableNames، commit واریانت، copyobj و
delete جزء، کلاس‌های SimBiology.Model و مانند آن،
sbioexport فایل SBML و sbiosaveproject فایل .sbproj،
SolverType برابر 'ssa' برای Gillespie، حساسیت محلی با
SolverOptions.SensitivityAnalysis و getsensmatrix،
createSimFunction با params و observables و dosed،
sbiodiff با Comparisons، sbioplot روی SimData.
نام‌های sbiosobol و sbioelementaryeffects مستندند ولی
ساخته نشدند و در ماندهٔ D7 سنجاق دارند؛ نام‌های
غلط‌حروف گام ۷۳۸ همچنان غایب و پین‌اند.

D1 بسته: addrule روی مدل قاعده می‌نشاند (repeated با
'k = 2' پایان A را 10e^-20 می‌کند و initial و rate
نیز سنجیده شد) و روی FIS به رفتار پیشین واگذار
می‌شود، addkineticlaw MassAction با پارامتر
واکنش‌محور ke نرخ را می‌سازد، copyobj مستقل است،
delete و افزودن دوباره و commit واریانت و removedose
و rmcontent کار می‌کنند. D2 بسته: class نام‌های مستند
SimBiology.Model و Compartment و Species و Reaction
و SimData و configset و ScheduleDose و RepeatDose را
می‌دهد، نحو متدی m.addcompartment و m.sbiosimulate و
get و set و properties و methods و isa و isobject و
eq و isvalid برقرار است، sbioselect چندتایی آرایهٔ
struct برمی‌گرداند و فیلد Species مدل پس از افزودن
جزء تازه می‌شود و ویژگی فقط‌خواندنی با hook انتساب
خطا می‌دهد؛ شیء واقعی کلاس نیست و دسترسی ویژگی پس
از delete خطا نمی‌دهد و سنجاق دارد. D3 بسته: انتساب
rx.ReactionRate پس از addreaction شبیه‌سازی را عوض
می‌کند (B پایانی 10(1-e^-10)) و p.Value و
a.InitialAmount نیز به رجیستری می‌رسند. D4 نیمه‌بسته:
SolverType صریح با RK45 تطبیقی Dormand-Prince و
تلرانس‌های SolverOptions شبکهٔ خروجی متغیر می‌دهد و
پایان تحلیلی را با تلرانس سخت بازمی‌سازد، ولی شبکهٔ
پیش‌فرض ۵۱ نقطه‌ای گام ۷۳۸ ماند چون سبد فازینگ و
مثال‌های مستند آن بر آن بنا شده‌اند و غلظت از ظرفیت
محفظه ساخته نمی‌شود و سنجاق ماند. D5 بسته:
sbioexport فایل SBML واقعی می‌نویسد و sbioimport آن
را می‌خواند و زیرمجموعهٔ SBML بیگانهٔ بی‌annotation
نیز خوانده و شبیه‌سازی شد و sbiosaveproject و
sbioloadproject فایل واقعی .sbproj می‌نویسند و
می‌خوانند و sbiofit چندپارامتری و خروجی دوم
estimatedInfo دارد؛ groupedData مستند و قالب باینری
واقعی .sbproj نیست. D6 نیمه‌بسته: SolverType برابر
'ssa' Gillespie واقعی است (گروه ۴۰تایی با A0=100 و
StopTime=2 میانگین نزدیک 100e^-1 و واریانس مثبت
دارد) و رویداد با یافتن ریشه در زیرگام آتش می‌شود
(گذر A از ۵ با اقدام 'k = 0' پایان را روی ۵ نگه
می‌دارد) و واحدها ثبت می‌شوند؛ تبدیل واحد نیست و
سنجاق دارد و پذیرش نرخ سفارشی در SSA برخلاف سند
MassAction است و برچسب خورد. سنجاق D6 گام ۷۳۸
برداشته شد ولی ادعای خودش از نظر آماری ناسالم بود:
با A0=10 و StopTime=10 مقدار پایانی SSA مستند نیز
معمولاً صفر است و نابرابری دو اجرا شاهد درستی نیست؛
شاهدش در نگهبان این گام با میانگین و واریانس گروهی
جایگزین شد. D7 نیمه‌بسته: حساسیت محلی با تفاضل
متناهی از هر دو مسیر SolverOptions.SensitivityAnalysis
و SensitivityAnalysis مستقیم کار می‌کند (dA/dk در
t=10 برابر ‎-100e^-5‎) و getsensmatrix و
createSimFunction و sbiodiff با Comparisons و
sbioplot ساخته شد؛ Sobol و اثرات ابتدایی و
SimBiology.Scenarios و فراخوانی SimFunction مانند
دسته‌تابع نیست و سنجاق ماند. D8 نیمه‌بسته: sbioaccelerate
فقط پرچم است و برنامهٔ گرافیکی و نمودار مدل و
PKModelDesign نیست و سنجاق ماند. حدس‌های برچسب‌خورده
در docstring فایل‌اند: قالب JSON درون annotation فایل
SBML و فایل .sbproj، شکل Sensitivity و estimatedInfo
و Comparisons، شبکهٔ پیش‌فرض ۵۱ نقطه‌ای، و معنای
rmcontent با شاخص. هیچ معنای ساختگی تمام‌بسته اعلام
نشد.

۶ پین test_fuzz738 برداشته شد (D1 و D2 و D3 و D5 و
D6 و D7) و ۲ پین ماند (D4 و D8)؛ آن نگهبان اکنون ۷
تست دارد. فازینگ خود گام: ۱۸۰ کیس و ۳٬۲۴۸ عنصر،
ناهمخوانی ۰، سه بذر ۷۴۱/۱۷۴۱/۲۷۴۱، در برابر مرجع
ماتریس نمایی با قاعدهٔ مقیاس‌دهندهٔ k1 و انتساب
ReactionRate پس از ساخت؛ بازاجرای سبد ۷۳۸: ۲۷۰ کیس
و ۸٬۹۶۰ عنصر، ناهمخوانی ۰. نگهبان test_compat741:
۱۸ تست (۶ سنجاق مانده: شبکهٔ پیش‌فرض، Scenarios،
Sobol، SimFunction فراخوان‌پذیر، تبدیل واحد، دسترسی
پس از delete) و test_fuzz738: ۷ تست (۲ سنجاق).
نگهبان test_compat737 نیز سبز ماند (۱۷ تست، ۶
سنجاق؛ فازینگ ۱۸۰ کیس و ۱٬۸۶۵ عنصر، ناهمخوانی ۰) تا
تداخل hookها و overrideهای عمومی سنجیده شود.

یادداشت هماهنگ‌کننده: سوئیت هسته در مثال getsensmatrix ایستاد — پس از اجرای ترتیبی هزاران مثال، انتساب عمومی cs.SensitivityAnalysis=1 به رجیستری نرسید و SolverOptions پیش‌فرض صفر آن را خنثی کرد. اصلاح: هر یک از دو مسیر مستند حساسیت را روشن می‌کند و مثال راهنما به مسیر مستند SolverOptions رفت.
