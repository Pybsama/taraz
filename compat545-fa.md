# گام ۵۴۵ — رسیدگی به کاتالوگ D1 تا D8 رباتیک گام ۵۴۲

قراردادها و مثال‌ها از صفحه‌های رسمی MathWorks خوانده شد.
همهٔ کار در `ext_compat545.py` است؛ `mr.py` دست نخورده.
ثبت با glob خودکار `ext_*.py` و overrideها برای حالت‌های
غیررباتیکی به پیاده‌سازی پیشین واگذار می‌کنند.

## حکم هر نقص

- **D1 نیمه‌بسته، پین برداشته شد:** هر دوازده نام ساخته شد:
  `inverseKinematics`، `generalizedInverseKinematics`،
  `forwardDynamics`، `inverseDynamics`، `massMatrix`،
  `gravityTorque`، `velocityProduct`، `externalForce`،
  `checkCollision`، `showdetails`، `loadrobot`،
  `importrobot`؛ به‌علاوهٔ شش قید GIK مستند
  (`constraintPositionTarget`،
  `constraintOrientationTarget`،
  `constraintCartesianBounds`، `constraintAiming`،
  `constraintJointBounds`، `constraintPoseTarget`).
  مانده‌های برچسب‌خورده: فراخوانی مستقیم `ik(...)` در مفسر
  نمایه‌سازی struct است و اجرا با `step(ik,...)` انجام
  می‌شود؛ مقدارهای پیش‌فرض `SolverParameters` و کدهای
  `ExitFlag` در صفحه‌های خوانده‌شده نبود و مقدار این
  پیاده‌سازی است؛ قیدهای `distance` و حلقهٔ بستهٔ GIK
  ساخته نشد و خطای صریح می‌دهند؛ `loadrobot` فقط
  `puma560` را از پارامترهای DH مستند گام ۵۴۲ می‌سازد و
  نام‌های دیگر کتابخانه (دادهٔ جرمی/هندسی‌شان در سند
  خوانده‌شده نبود) خطای صریح می‌دهند، نه مدل ساخته‌شده؛
  `importrobot` زیرمجموعهٔ URDF است (link/joint/inertial/
  visual/collision اولیه) و SDF/Xacro/Simscape خطای صریح
  می‌دهد؛ `show` ورودی را اعتبارسنجی می‌کند و رندر
  گرافیکی ندارد.
- **D2 نیمه‌بسته، پین برداشته شد:** مفصل `floating` با
  پیکربندی `[qw qx qy qz x y z]`، `PositionLimits` مستند
  `[NaN(4,2); repmat([-5 5],3,1)]` و `HomePosition`
  `[1 0 0 0 0 0 0]` در سینماتیک، ژاکوبین، مرکز جرم،
  دینامیک و برخورد کار می‌کند؛ IK/GIK برایش طبق سند خطا
  می‌دهد. ترتیب سرعت/شتاب شش‌درجه‌ای `[omega; v]` در قاب
  پیشین و `JointAxis` نان‌مانند fixed انتخاب
  برچسب‌خورده است، چون سند خوانده‌شده آن را تصریح نکرد.
- **D3 نیمه‌بسته، پین برداشته شد:**
  `geometricJacobian(robot,config,ee,referenceframe)` برای
  قاب مرجع پایه/بدن با بازبیان مختصات پیچ در قاب مرجع.
  قاب افزودهٔ `addFrame` ساخته نشد.
- **D4 نیمه‌بسته، پین برداشته شد:** `addVisual`،
  `addCollision`، `clearCollision`، `collisionBox`،
  `collisionCylinder`، `collisionSphere` و پشتیبان‌های
  مستند `collisionCapsule` و `collisionMesh`؛
  `checkCollision` با فاصله و نقطه‌های شاهد GJK محدب،
  گزینه‌های `Exhaustive`/`IgnoreSelfCollision`/
  `SkippedSelfCollisions` و اشیای جهان. مانده: Mesh فقط
  از رأس‌ها (پوستهٔ محدب)، انواع تصویری
  RegularExtrusion/GeneralExtrusion/Ellipsoid/
  RevolvedSolid فقط ذخیره می‌شوند، و `Visuals`/
  `Collisions` سلولِ شیء هندسی است نه رشتهٔ توصیفی MATLAB.
- **D5 نیمه‌بسته، پین برداشته شد:** `copy` برای شیءهای
  رباتیک ژرف است و برای بقیه واگذار می‌شود؛
  `writeAsFunction` تابع سازندهٔ `.m` می‌نویسد که در نگهبان
  بار و اجرا شد. مانده: Mesh فایل‌محور در تابع ساخته‌شده
  بازسازی نمی‌شود.
- **D6 پین ماند:** سازندهٔ بی‌پرانتز `robot=rigidBodyTree`
  بدون تغییر `mr.py` ممکن نیست.
- **D7 نیمه‌بسته، پین برداشته شد:**
  `class`/`isa`/`isobject`/`fieldnames`/`properties`/
  `disp` برای شیءهای رباتیک درست شد و snapshotهای
  `Parent`/`Children`/`FrameNames`/`Base.Name` در هر
  فراخوانی رباتیک تازه می‌شوند. مانده: انتساب ویژگی از
  راه alias و حفاظت خواندنی‌بودن ویژگی‌ها در مفسر ممکن
  نیست.
- **D8 جزئی، بی‌پین:** `addSubtree` با `ReplaceBase`
  ساخته شد؛ ابهام شکل `fext` (ردیف به‌ازای بدن در برابر
  درجهٔ سرعت) با خروجی ردیف‌به‌ازای‌بدن و پذیرش هر دو
  شکل در دینامیک برچسب خورد. باقی ابهام‌های گام ۵۴۲ سر
  جایشان‌اند.

## لنگرهای مستند بازتولیدشده با عدد

- `loadrobot('puma560')`: شش بدن `link2` تا `link7`، پایه
  `link1`؛ `getTransform` در `q=[pi/2 0 0 0 -pi/4 0]`
  ماتریس منتشرشده با درایه‌های 0.1501 و 0.4521 و 0.4318.
- مفصل شناور: حدود و HomePosition بالا؛ پیکربندی مثال
  پایهٔ شناور `[0.75 0.4330 0.4330 -0.25 -1.1 0.2 0.3]`
  انتقال `[-1.1 0.2 0.3]` می‌دهد.
- `addVisual` مثال رسمی: جعبهٔ `[0.1 0.1 0.1]` با
  `FaceColor=[1 0 0]` و `FaceAlpha=0.5` در z=-0.2.
- اولیه‌های مثال مدل پایه: استوانهٔ (0.05, 0.04)، جعبهٔ
  (0.01, 0.02, 0.15)، کرهٔ 0.025.
- `showdetails` تک‌بدنه: `Robot: (1 bodies)`، بدن `b1`،
  مفصل `jnt1`، نوع revolute، والد `base(0)`.
- URDF مینیمال رسمی: `NumBodies=0`، `BaseName='L0'`،
  `DataFormat='struct'`؛ تبدیل اینرسی URDF (دربارهٔ مرکز
  جرم) به مبدأ بدن: 0.2 + 2×0.5² = 0.7.
- دینامیک تحلیلی: آونگ محور y با جرم 2 و مرکز جرم
  `[0.5 0 0]`: `massMatrix=0.7`،
  `gravityTorque(0)=-9.81`، `gravityTorque(pi/2)=0`.
- برخورد کره-کره: فاصلهٔ جدایی 0.8 و نقطه‌های شاهد
  `[0.1 0 0]` و `[0.9 0 0]`؛ برخورد با جهان `[0 1]`.

## شمارها و شاهد

- نام تازه: **+27**؛ override: **26**.
- نگهبان `test_compat545.py`: **16 تست، سبز، 1
  expectedFailure** (پین D6).
- فاز گام ۵۴۲ دوباره: **420 کیس، 18,618 عنصر، 0
  ناهمخوانی**؛ نگهبانش 12 تست سبز با 1 expectedFailure
  (فقط D6). در `test_fuzz542.py` پین‌های D1 تا D5 و D7
  برداشته شد و یک گزارهٔ کهنهٔ ورودی نامعتبر
  (`rigidBodyJoint('j','floating')` که اکنون معتبر است)
  به `'floatingg'` بدل شد.
- فاز تازهٔ `fuzz545_compat.py` (بذرهای 545545 و 2718 و
  42؛ مرجع مستقل: FK با SciPy Rotation، ژاکوبین تفاضل
  محدود، دینامیک نیوتن-اویلر با تفاضل زمانی مسیر،
  گرانش از گرادیان انرژی پتانسیل، فاصلهٔ برخورد از دوگان
  تکیه‌گاهی با بهینه‌سازی SciPy، IK با باقیماندهٔ FK):
  **178 کیس، 17,626 عنصر، 0 ناهمخوانی**.
- نگهبان گام ۵۴۱ نیز سبز ماند (واگذاری overrideها).
- مثال help هر 27 نام تازه اجرا شد: بی‌خطا.
- هستهٔ `test_mr.py` تا بررسی نمایهٔ `DOCS-fa.md` پیش رفت
  و همان‌جا ایستاد؛ نمایه با هماهنگ‌کننده است و این لاین
  آن را ویرایش نکرد.

فایل‌ها: `ext_compat545.py`، `test_compat545.py`،
`fuzz545_compat.py`، `compat545-fa.md` ساخته شد و
`test_fuzz542.py` فقط در برداشتن پین‌ها و گزارهٔ کهنهٔ بالا
ویرایش شد. کامیت نشد.
