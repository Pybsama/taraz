# گام ۵۴۲ — هستهٔ Robotics System Toolbox (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، هستهٔ درخت جسم صلب Robotics System
Toolbox، در تراز پوشش نیافته بود: جست‌وجو در
`PHASES-fa.md` و `ext_*.py` برای `rigidBody` و
`geometricJacobian` هیچ ساختی نشان نداد و هیچ‌یک از
شانزده نام `rigidBodyTree` و `rigidBody` و
`rigidBodyJoint` و `addBody` و `getBody` و
`replaceJoint` و `replaceBody` و `removeBody` و
`subtree` و `addSubtree` و `setFixedTransform` و
`homeConfiguration` و `randomConfiguration` و
`getTransform` و `geometricJacobian` و `centerOfMass`
در آغاز لاین builtin نبود. شمار builtin در آغاز لاین
۴٬۱۶۲ بود و با سهم این لاین شانزده نام افزوده شد
(۴٬۱۷۸، پیش از سهم لاین‌های موازی همان اجرا).

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `rigidBodyTree` با `BaseName`
پیش‌فرض `'base'` و `Gravity` پیش‌فرض `[0 0 0]` و
`DataFormat` پیش‌فرض `'struct'` و صورت نام-مقدار
`MaxNumBodies` و `DataFormat`؛ `rigidBody(name)` با
مفصل `fixed` پیش‌فرض و `Mass` برابر 1 و
`CenterOfMass` برابر `[0 0 0]` و `Inertia` برابر
`[1 1 1 0 0 0]`؛ `rigidBodyJoint(jname)` مفصل fixed و
`(jname,jtype)` با jtype از fixed و revolute و
prismatic و `PositionLimits` پیش‌فرض `[NaN NaN]` و
`[-pi pi]` و `[-0.5 0.5]` و `HomePosition` پیش‌فرض 0
و `JointAxis` پیش‌فرض `[0 0 1]` برای مفصل‌های متحرک و
`[NaN NaN NaN]` برای fixed؛ `setFixedTransform` در
صورت tform تبدیل `JointToParentTransform` را می‌نشاند
و `ChildToJointTransform` همانی می‌شود، صورت `'dh'` با
`[a alpha d theta]` تبدیل `ChildToJointTransform` را
از پارامترهای Denavit-Hartenberg می‌سازد و theta برای
revolute و d برای prismatic نادیده گرفته می‌شود و
صورت `'mdh'` تبدیل `JointToParentTransform` را
می‌نشاند؛ `homeConfiguration` فهرست مرتب
`HomePosition` مفصل‌های غیرfixed است، ساختار
`JointName` و `JointPosition` یا بردار سطری/ستونی به
`DataFormat`؛ `randomConfiguration` درون
`PositionLimits` می‌ماند؛ `getTransform(robot,config,
body)` نقطه‌های قاب بدن را به قاب پایه می‌برد و صورت
چهارآرگومانی از بدنهٔ مبدأ به مقصد است؛
`geometricJacobian` ماتریس 6-by-n با `[omega; v]`
نسبت به پایه است؛ `centerOfMass` با `DataFormat`
سطری یا ستونی مرکز جرم `[x y z]` و ژاکوبین 3-by-n
می‌دهد؛ `removeBody` و `subtree` زیر‌درخت را با
`BaseName` برابر نام والد برمی‌گردانند و `addSubtree`
پایهٔ زیر‌درخت را نمی‌افزاید. شیءها ساختار خانه‌اند با
میدان کلاس درونی `RobClass542` و فهرست درونی بدن‌ها و
والدها؛ جهش‌ها درجا روی همان شیء انجام می‌شود. لنگرهای
مستند عیناً در نگهبان سنجیده شدند: مثال رسمی b1 با
مفصل revolute و افزودن به `rbtree.BaseName`؛ ساخت
شش‌بدنی Puma با پارامترهای DH رسمی و تبدیل
`getTransform` در `q = [pi/2 0 0 0 -pi/4 0]` برابر
ماتریس منتشرشده با درایه‌های 0.1501 و 0.4521 و
0.4318؛ ساختار پیکربندی خانهٔ 1×6 با `JointName`
برابر `'jnt1'` و `JointPosition` برابر 0؛ مثال رسمی
`replaceJoint` با `rigidBodyJoint('prismatic')` که نام
مفصل `'prismatic'` و گونه‌اش `fixed` است؛ الگوی
`removeBody` با `BodyNames` زیر‌درخت و `BaseName`
برابر نام والد؛ و لنگر تحلیلی مرکز جرم دو حلقهٔ واحد
با جرم‌های 1 و 20 پس از `replaceBody`. ثبت ماژول با
glob خودکار `ext_*.py` در `mr.py` است؛ `mr.py` و
`PHASES-fa.md` و `DOCS-fa.md` و `aot.py` دست نخوردند
و `copy` موجود override نشد.

شاهد، فازینگ بذردار سه‌بذری (542542 و 2718 و 42، در
خود نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است:
۴۲۰ کیس و ۱۸٬۶۱۸ عنصر و ناهمخوانی از ۱۸٬۶۱۸ (نبود
نام) به صفر. بخش‌ها در هر بذر: ۶۰ درخت تصادفی
(۱ تا ۶ بدن، شاخه‌ای و زنجیره‌ای، مفصل revolute و
prismatic و fixed با محور یکهٔ تصادفی، تبدیل ثابت
tform تصادفی و پارامتر DH، جرم و مرکز جرم تصادفی؛
`getTransform` همهٔ بدن‌ها و `geometricJacobian` و
`centerOfMass` و ژاکوبینش و `homeConfiguration` و
کران `randomConfiguration` و `NumBodies`، در برابر
سینماتیک مستقیم با `scipy.spatial.transform.Rotation`
و ژاکوبین‌های تفاضل محدود مرکزی)؛ ۴۰ رفت‌وبرگشت
`subtree` و `removeBody` و `addSubtree` زنجیرهٔ
تصادفی؛ و ۴۰ کیس ورودی نامعتبر قیدشکن. دوازده نام
بی‌سند رد شد و `exist` صفر می‌دهند: `rigidBodyModel`
و `robotModelTree` و `addRigidBody` و
`removeRigidBody` و `getRigidBody` و
`replaceRigidBody` و `homeJointConfiguration` و
`randomJointConfiguration` و
`computeGeometricJacobian` و `bodyTransform` و
`setJointFixedTransform` و `centreOfMass`. نگهبان
`test_fuzz542.py` دوازده تست دارد: پنج گذر و هفت
شکست مورد انتظار. مثال راهنمای هر شانزده نام خودبسنده
اجرا شد. سوئیت هسته `test_mr.py` با کد خروج صفر گذشت.

## کاتالوگ انحراف‌ها

- D1: سینماتیک معکوس و دینامیک و برخورد و نمایش و
  واردات ساخته نشده است: `inverseKinematics` و
  `generalizedInverseKinematics` و `forwardDynamics`
  و `inverseDynamics` و `massMatrix` و
  `gravityTorque` و `velocityProduct` و
  `externalForce` و `checkCollision` و `showdetails`
  و `loadrobot` و `importrobot`. نگهبان دارد.
- D2: مفصل `floating` شش‌درجهٔ سندهای تازه ساخته
  نشده است و خطای صریح می‌دهد؛ فقط fixed و revolute
  و prismatic ساخته شد. نگهبان دارد.
- D3: ژاکوبین نسبت به قاب مرجع غیرپایه
  (`geometricJacobian(...,referenceframe)`) ساخته
  نشده است و خطای صریح می‌دهد؛ مرجع پایه کار می‌کند.
  نگهبان دارد.
- D4: هندسهٔ دیداری و برخورد و قاب‌های افزوده ساخته
  نشده است: `addVisual` و `addCollision` و
  `clearCollision` و `collisionBox` و
  `collisionCylinder` و `collisionSphere`. نگهبان
  دارد.
- D5: `copy` عمیق ربات و `writeAsFunction` ساخته
  نشده است؛ `copy` موجود عمومی است و کپی عمیق
  درخت نمی‌سازد. نگهبان دارد.
- D6: سازندهٔ بی‌پرانتز سند (`robot = rigidBodyTree`)
  ساخته نشده است؛ صورت پرانتزی کار می‌کند. نگهبان
  دارد.
- D7: شیء ساختار خانه است: نام مستعار با انتساب
  (`r2 = r`) جهش handle را کامل نمی‌بیند، `class(r)`
  برابر `'struct'` است نه `'rigidBodyTree'`،
  `Parent` و `Children` عکس لحظه‌ای‌اند نه handle
  زنده، انتساب ویژگی پس از واگذاری
  (`body.Joint = j; j.JointAxis = ...`) به بدن
  نمی‌رسد، تغییر `BaseName` نام `Base.Name` را
  به‌روز نمی‌کند و ویژگی‌های فقط‌خواندنی سند
  (`NumBodies` و `Type` و تبدیل‌های ثابت) از
  انتساب مستقیم محافظت نمی‌شوند. نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): چند مرز در سند روشن نیست
  و همان‌سان که سند می‌گوید گرفته شد: صفحهٔ
  `setFixedTransform` در شرح، tform را
  `JointToParentTransform` و در بخش ورودی‌ها
  `ChildToJointTransform` می‌خواند؛ خوانش شرح و
  معنای مثال‌ها گرفته شد. در `replaceJoint` تبدیل‌های
  ثابت پیشین فقط وقتی می‌مانند که مفصل تازه هر دو
  همانی پیش‌فرض را داشته باشد؛ سند «هندسهٔ
  پایین‌دست دست‌نخورده» و «setFixedTransform اگر
  لازم است» را با هم می‌گوید و این خوانش هر دو را
  نگه می‌دارد. جرم و مرکز جرم پایه در `centerOfMass`
  شمرده نمی‌شود و سند این را صریح نمی‌گوید.
  `randomConfiguration` یکنواخت درون کران‌هاست و به
  `rng` متلب بسته نیست. `JointAxis` هنگام کاربرد
  یکه‌سازی و `PositionLimits` و `HomePosition`
  هنگام کاربرد وارسی می‌شوند، نه در نشاندن ویژگی.
  `replaceBody` نام هم‌نام می‌خواهد و گزینهٔ
  `ReplaceBase` در `addSubtree` ساخته نشده است.
  ساختار پیکربندی خانه مفصل‌های fixed را ندارد،
  هرچند یک جملهٔ سند «همهٔ بدن‌ها» می‌گوید. خروجی
  4-by-4-by-1 تابع موجود `trvec2tform` هنگام ورود
  فشرده می‌شود. برابری عددی با MATLAB زنده وارسی
  نشده است.
