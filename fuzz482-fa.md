# گام ۴۸۲ — فازینگ مدل‌های سینماتیک ربات متحرک (Lane 2)

## شاهد و روش

خانوادهٔ برگزیده مدل‌های سینماتیک Robotics Toolbox است:
`bicycleKinematics` و `ackermannKinematics` و
`differentialDriveKinematics` به‌همراه همسایه‌های مستند
`unicycleKinematics` و `derivative`. پیش از ساخت هر پنج نام در
`mr.BUILTINS` غایب بودند (شمار builtinها در آغاز لاین ۳٬۷۱۹؛
این لاین ۵ نام افزود).

سند هر نام پیش از ساخت با مستندات رسمی MathWorks سنجیده شد
(صفحه‌های هر چهار مدل، صفحهٔ `derivative` و مبحث «Mobile Robot
Kinematics Equations»):

- bicycle: حالت `[x y theta]`؛ ویژگی‌ها `WheelBase` و
  `VehicleSpeedRange` و `MaxSteeringAngle` و
  `MinTurningRadius` (فقط‌خواندنی، `WheelBase/tan(MaxSteeringAngle)`)
  و `VehicleInputs` با دو مقدار `VehicleSpeedSteeringAngle`
  (فرمان `[v psi]`) و `VehicleSpeedHeadingRate` (فرمان
  `[v omega]`)؛ معادله `dtheta=(v/L)tan(psi)`.
- ackermann: حالت `[x y theta psi]`، فرمان `[v psiDot]`،
  خروجی چهارعنصری؛ ویژگی‌ها فقط `WheelBase` و
  `VehicleSpeedRange` است — برخلاف حدس آغاز لاین،
  `TrackWidth` و `MaxSteeringAngle` و `MaxSteeringRate`
  ویژگی این مدل نیستند و در سازنده رد می‌شوند (در فازر و
  نگهبان سنجیده شد). اشباع فرمان در مثال مستند با رویداد
  بیرونی ODE انجام می‌شود، نه با ویژگی مدل.
- differentialDrive: حالت `[x y theta]`؛ ویژگی‌ها
  `VehicleInputs` (`WheelSpeeds` با فرمان `[wheelL wheelR]`
  یا `VehicleSpeedHeadingRate`) و `TrackWidth` و
  `WheelRadius` و `WheelSpeedRange`؛ معادله
  `v=r(wL+wR)/2` و `omega=r(wR-wL)/track`.
- unicycle: ویژگی‌ها `WheelRadius` و `WheelSpeedRange` و
  `VehicleInputs` (`WheelSpeedHeadingRate` با `v=r*phiDot` یا
  `VehicleSpeedHeadingRate`).
- derivative: چند حالت/فرمان با ماتریس‌های N×dim و N×2 و
  خروجی dim×N؛ شمار حالت‌ها ۱ یا برابر شمار فرمان‌ها.

نکتهٔ سندی: صفحهٔ `derivative` فرمان
`VehicleSpeedSteeringAngle` را `[v psiDot]` نوشته، اما صفحهٔ
bicycle و مثال عددی مستند (psi=pi/10) نشان می‌دهد فرمان
`[v psi]` است؛ مثال بر متن صفحه مقدم گرفته شد.

شاهد `fuzz_482.py` بازاجرا‌پذیر است با سه بذر 482482 و 2718 و
42: ‏۳۹٬۳۴۸ کیس مقایسه (هر کیس یک جفت حالت/فرمان) و ۱۲۳٬۰۲۴
عنصر. مرجع‌ها معادلات تحلیلی مستقل در خود فازرند و هیچ‌یک
پیاده‌سازی تراز را صدا نمی‌زنند؛ سرعت صفحه‌ای با نمای مختلط
`v*exp(i*theta)` ساخته می‌شود (پیاده‌سازی مؤلفه‌ای cos/sin
است) و نرخ سمت از روابط مستند می‌آید. سوی تراز فقط از
`mr.run_source` رانده می‌شود. لبه‌ها: سرعت صفر و منفی، فرمان
دقیقاً در `±MaxSteeringAngle`، چرخش درجا در مدل دیفرانسیلی
(`wL=-wR`)، وارونگی جهت با theta بیرون از `[-pi,pi]` و
ناوردایی `theta+2*pi`، پخش ۱ حالت × N فرمان و N حالت × ۱
فرمان. مثال مستند MathWorks کیس ثابت است: bicycle پیش‌فرض،
حالت‌های `[0 0 0;1 1 0;2 2 0;3 3 0]` و فرمان‌های
`v=[0.1 1 5 9]` با `psi=pi/10` خروجی منتشرشدهٔ ۳×۴ را می‌دهد
و پیش‌فرض `WheelBase=1` را نیز شاهد می‌کند. ورودی نامعتبر
فقط وقتی گذر می‌کند که `EvalError` بی‌نشانهٔ «تعریف‌نشده»
برخیزد.

| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |
|---|---:|---:|---:|---:|
| ackermann | ۴٬۶۰۸ | ۱۸٬۴۳۲ | ۱۸٬۴۳۲ | ۰ |
| bicycle_heading | ۴٬۶۰۸ | ۱۳٬۸۲۴ | ۱۳٬۸۲۴ | ۰ |
| bicycle_steer | ۴٬۶۰۸ | ۱۳٬۸۲۴ | ۱۳٬۸۲۴ | ۰ |
| broadcast | ۲٬۳۰۴ | ۶٬۹۱۲ | ۶٬۹۱۲ | ۰ |
| diff_heading | ۴٬۶۰۸ | ۱۳٬۸۲۴ | ۱۳٬۸۲۴ | ۰ |
| diff_wheels | ۴٬۶۰۸ | ۱۳٬۸۲۴ | ۱۳٬۸۲۴ | ۰ |
| example | ۶ | ۱۸ | ۱۸ | ۰ |
| invalid | ۳۰ | ۳۰ | ۳۰ | ۰ |
| properties | ۱۴۴ | ۸۶۴ | ۸۶۴ | ۰ |
| unicycle_heading | ۴٬۶۰۸ | ۱۳٬۸۲۴ | ۱۳٬۸۲۴ | ۰ |
| unicycle_wheel | ۴٬۶۰۸ | ۱۳٬۸۲۴ | ۱۳٬۸۲۴ | ۰ |
| wrap | ۴٬۶۰۸ | ۱۳٬۸۲۴ | ۱۳٬۸۲۴ | ۰ |
| **جمع** | **۳۹٬۳۴۸** | **۱۲۳٬۰۲۴** | **۱۲۳٬۰۲۴** | **۰** |

عدد پیشین از غیبت کامل است: فازر پیش از ساخت
`ext_fuzz482.py` ‏۱۲۳٬۰۲۴ از ۱۲۳٬۰۲۴ ناهمخوان داد؛ پس از
ساخت ۰ از ۱۲۳٬۰۲۴ داد.

نگهبان `test_fuzz482.py`: ‏۱۳ تست، ۵ گذر و ۸ شکست موردانتظار
(D1 تا D8).

## نام‌های ردشده (۸)

نام‌های زیر مستند نیستند، ساخته نشدند و در نگهبان با
`exist==0` پین شدند: `bicycleModel` و `ackermannModel` و
`unicycleModel` و `differentialDriveModel` و
`diffDriveKinematics` و `bicycleKinematicsModel` و
`ackermannKinematicsModel` و
`differentialDriveKinematicsModel`.

## نقص‌های کاتالوگ‌شده

- **D1 — همسایهٔ مستند غایب:**
  `articulatedSteeringKinematics` (حالت `[x y theta gamma]`،
  فرمان `[v gammaDot]`) ساخته نشد؛ معادله و ویژگی‌هایش در
  این گام وریفای نشد و برای گام بعد ماند.
- **D2 — مدل ساختار است نه کلاس:** `class(m)` برابر
  `'struct'` است، `isa` نادرست است، `copy(m)` خطا می‌دهد،
  صورت متدی `m.derivative(...)` کار نمی‌کند و سازندهٔ بی
  پرانتز (`m=bicycleKinematics;`) متغیر تعریف‌نشده است.
- **D3 — ویژگی وابسته/فقط‌خواندنی نگه داشته نمی‌شود:**
  انتساب نقطه‌ای `m.WheelBase=4` مقدار `MinTurningRadius`
  را بازحساب نمی‌کند، انتساب به خود `MinTurningRadius` و
  مقدار نامعتبر (`WheelBase=-1`) و فیلد اضافی پذیرفته
  می‌شود؛ اعتبارسنجی فقط در سازنده و `derivative` است.
- **D4 — حدس خطا در برابر اشباع:** فرمان/سرعت/سرعت‌چرخ
  بیرون از بازه اینجا خطاست؛ سند رفتار را صریح نمی‌کند و
  پین، اشباع (clamp) را به‌عنوان حدس مقابل می‌سنجد.
- **D5 — حدس جهت خروجی تکی:** حالت سطری خروجی سطری و حالت
  ستونی خروجی ستونی می‌دهد؛ پین، خروجی همیشه‌ستونی را
  می‌سنجد.
- **D6 — حدس اعتبارسنجی ضمنی:** در ورودی تعمیم‌یافته
  (`VehicleSpeedHeadingRate`) سرعت چرخ ضمنی و زاویهٔ فرمان
  ضمنی نیز با بازه‌ها سنجیده می‌شود؛ پین، پذیرش بی‌قید را
  می‌سنجد.
- **D7 — ورودی چندفرمانهٔ ترانهاده:** صورت dim×N حالت و
  ۲×N فرمان پذیرفته نمی‌شود.
- **D8 — حدس کران `MaxSteeringAngle`:** کران بالای pi/2
  حدس است (سند فقط می‌گوید pi/2 شعاع چرخش کمینهٔ صفر
  می‌دهد)؛ پین، پذیرش مقدار بزرگ‌تر را می‌سنجد.

پیش‌فرض‌ها: `WheelBase=1` برای bicycle با مثال مستند شاهد
دارد و `MaxSteeringAngle=pi/4` و بازه‌های `[-Inf Inf]` از
صفحهٔ بلوک متناظر Simulink خوانده شد؛ پیش‌فرض‌های ackermann
و differentialDrive و unicycle (۱ و `[-Inf Inf]` و نخستین
مقدار `VehicleInputs`) در متن واکشی‌شدهٔ صفحه‌ها نیامد و
حدس هم‌خانواده است، نه شاهد.
