# گام ۴۹۳ — بستن نقص‌های D1 تا D8 هستهٔ RL (Lane 1)

منبع نقص‌ها: `fuzz490-fa.md`. سند هر حکم صفحه‌های رسمی
MathWorks خوانده‌شده در ۲۰۲۶-۱۲-۲۶ است: `rlReplayMemory` و
`append` و `allExperiences` و `sample` و `rlQAgent` و راهنمای
Q-Learning Agent و `rlOptimizerOptions` و `rlTrainingOptions` و
`rlDQNAgent` و `rlDQNAgentOptions` و `rlFunctionEnv` و `train` و
`sim` و `rlSimulationOptions` و `rlFiniteSetSpec` و
`rlNumericSpec` و `getMaxQValue` و مثال Compare Agents on Basic
Grid World. همهٔ کار در `ext_compat493.py` است؛ ثبت خودکار
ext_compat است، این ماژول پس از `ext_fuzz490` و `ext_compat489`
بار می‌شود، ۲۲ نام را بازنویسی می‌کند و ۷ نام تازه می‌افزاید و
`mr.py` دست نخورد. عددها از اجرای واقعی‌اند.

## حکم هر نقص

- **D1 — بسته.** سند `append(buffer,experience)` و
  `allExperiences` با خروجی آرایهٔ ساختاری ستونی (مثال رسمی
  10×1) و `sample(buffer,batchSize)` و `resize` را می‌داند و
  بافر را چرخشی می‌داند. نام اشغال‌شده با dispatch بر نوع ورودی
  گشوده شد: بافر RL تجربه را با اعتبارسنجی درجا می‌نشاند و
  `append(tf(1,[1 1]),tf(1,[1 2]))` سامانه‌ای می‌ماند. در
  نگهبان، بافر با `MaxLength=3` پس از ۵ افزودن طول ۳ و
  پاداش‌های [3 4 5] دارد، `allExperiences` اندازهٔ 3×1 و
  `sample(b,4)` پاداش سطری 1×4 و `resize(b,2)` طول ۲ می‌دهد.
  ماندهٔ صادقانه: تجربه‌ها در فیلد اضافهٔ `Experiences` نگه
  داشته می‌شوند و نمونه‌برداری با جایگذاری است، چون سند
  جایگذاری را صریح نمی‌گوید.
- **D2 — نیمه‌بسته.** اکنون `class` و `isa` برای عامل و منتقد
  و مشخصه و بافر و محیط و گزینه‌ها درست است و `learn` و
  `append` و `train` بی‌انتساب درجا به‌روز می‌کنند؛ در نگهبان
  `learn(agent,e)` بی‌انتساب مقدار Q را از ۰ به ۱۰ رساند.
  ماندهٔ صادقانه: شیء ساختار-پشتوانه با فیلد نشانهٔ `RLClass`
  و ذخیرهٔ `RLCritic` است و انتساب `b=agent` کپی می‌سازد، پس
  handle کامل متلب نیست.
- **D3 — نیمه‌بسته.** `rlDQNAgent` و `rlDQNAgentOptions`
  ساخته شد: عامل جدولی با `ExperienceBuffer` و منتقد هدف و
  به‌روزرسانی هموار `TargetSmoothFactor` و Double DQN؛
  پیش‌فرض‌های مستند `ExperienceBufferLength=10000` و
  `UseDoubleDQN=1` و `TargetSmoothFactor=1e-3` و رابطهٔ
  `NumWarmStartSteps=MiniBatchSize` (با `MiniBatchSize=48`
  هر دو ۴۸ شد) و `learn` تجربه را به بافر می‌افزاید (طول
  ۰ به ۱ و Q پایانی ۴). مانده: منتقد شبکه‌ای و مشاهدهٔ پیوسته
  خطا می‌دهد، `rlDDPGAgent` و عامل‌های پیوسته نیستند و
  پیش‌فرض برهنهٔ `MiniBatchSize=64` در صفحهٔ خوانده‌شده
  صریح نبود و وریفای‌نشده است.
- **D4 — نیمه‌بسته.** `rlFunctionEnv(obsInfo,actInfo,stepFcn,
  resetFcn)` با اعتبارسنجی خودکار مستند (یک بازنشانی و گام) و
  `rlSimulationOptions` (پیش‌فرض `MaxSteps=500` و
  `NumSimulations=1`) و `sim` و `train` برای عامل‌های جدولی
  Q و SARSA و DQN ساخته شد. در نگهبانِ جهان قطعی پنج‌حالته،
  `sim` پاداش [0 0 0 1] و مشاهدهٔ [1 2 3 4] و `train` سه
  اپیزود با پاداش [1 1 1] و گام [4 4 4] و مجموع ۱۲ گام داد؛
  معیار توقف `EpisodeReward=1` پس از ۱ اپیزود ایستاد و بافر
  DQN پس از دو اپیزود طول ۸ گرفت. مانده: `rlPredefinedEnv`
  نیست (`exist` آن ۰ است)، ذخیرهٔ عامل روی دیسک و مانیتور
  آموزش و `UseParallel` و ارزیاب نیست و خطا می‌دهند.
- **D5 — نیمه‌بسته.** فیلدهای اضافهٔ `Critic` و `RLType` و
  `RLKind` برداشته شد (`isfield` هر سه ۰ است)،
  `rlTrainingOptions` مجموعهٔ کامل ویژگی‌های مستند را با
  پیش‌فرض‌های صفحه دارد (`StopOnError="on"` و
  `SaveAgentDirectory="savedAgents"` و
  `SaveAgentCriteria="none"` و `UseParallel="off"` و
  `ParallelizationOptions.Mode="sync"`) و
  `OptimizerParameters` طبق سند برای `adam` مقدار
  `Momentum="Not applicable"` و برای `sgdm` مقدار
  `Epsilon="Not applicable"` دارد. مانده: `Name` و رشته‌های
  گزینه‌ها نویسه‌ای می‌مانند نه رشتهٔ متلبی، چون فازر ۴۹۰
  `Name` را با رشتهٔ پایتون می‌سنجد و تغییرش فازر را
  می‌شکست؛ فیلد نشانهٔ `RLClass` نیز اضافه است.
- **D6 — نیمه‌بسته.** سند `GradientThreshold` را برش گرادیان
  می‌داند و مثال رسمی برای عامل Q جدولی
  `GradientThreshold=1` می‌نشاند؛ اکنون برش در به‌روزرسانی
  جدول اعمال می‌شود و پین اصلی با آستانهٔ 0.1 و پاداش ۱۰ و
  نرخ ۱ مقدار Q برابر 0.1 می‌دهد. ماندهٔ صادقانه: رابط
  `learn(agent,experience)` و فیلد `NextAction` برای SARSA
  در سند رسمی یافت نشد و حدس گام ۴۹۰ می‌ماند؛ برابری اندازهٔ
  گرادیان با خطای TD استنباط این لاین است و L2 روی مقدارهای
  جدول اعمال نمی‌شود، چون پیش‌فرض 1e-4 در مرجع فازر ۴۹۰
  نیست و سند آن را زوال وزن شبکه می‌داند.
- **D7 — رد شد چون پین خلاف سند است.** سند `Elements` را
  ستونی نشان می‌دهد (مثال رسمی `Elements: [3x1 double]` و
  `[4×1 double]`) و خروجی دسته‌ای `getMaxQValue` را 1×LB
  می‌داند (مثال رسمی اندازهٔ 1×64)؛ جهت کنونی هر دو درست
  است و پین سطری expectedFailure می‌ماند. ماندهٔ ثبت‌شده:
  `allExperiences` تهی 0×0 می‌ماند، چون فازر ۴۹۰ همان را
  می‌سنجد؛ صورت ناتهی ستونی N×1 است.
- **D8 — رد شد چون پین خلاف فرمول مستند است.** سند می‌گوید
  هرگاه `Epsilon` از `EpsilonMin` بزرگ‌تر است،
  `Epsilon = Epsilon*(1-EpsilonDecay)`؛ گیره‌ای به
  `EpsilonMin` در سند نیست و مرجع فازر ۴۹۰ نیز همان فرمول
  بی‌گیره است. در نگهبان، 0.011 با زوال 0.5 به 0.0055 رسید،
  نه 0.01؛ پین expectedFailure می‌ماند. مانده: RNG کاوش
  `numpy` است و شکست تساوی argmax نخستین می‌ماند.

## شمارها

- نام تازهٔ این لاین ‎+۷ است (`resize` و `rlDQNAgentOptions`
  و `rlDQNAgent` و `rlFunctionEnv` و `rlSimulationOptions` و
  `sim` و `train`) و ۲۲ نام بازنویسی شد؛ شمار builtin در
  آغاز لاین ۳٬۷۷۲ و هنگام وارسی درخت ۳٬۸۱۸ بود (لاین موازی
  ۴۹۴ هم‌زمان می‌افزود).
- نگهبان `test_compat493.py`: ‏۷ تست سبز؛ مثال راهنمای هر ۲۹
  نام تازه و بازنویسی‌شده اجرا شد.
- `test_fuzz490.py` ویرایش شد: پین‌های بسته‌شدهٔ D1 تا D6
  برداشته شد؛ اکنون ۱۳ تست، ۱۱ گذر و ۲ پین expectedFailure
  (D7 و D8) است.
- بازاجرای `fuzz_490.py`: ‏۱٬۴۵۸ کیس و ۲۶٬۸۱۴ عنصر و
  ۰ ناهمخوانی در هر ۸ بخش. فازر ویرایش نشد.
- نگهبان‌های همسایهٔ `test_compat489.py` و `test_sys86.py` و
  `test_compat333.py` نیز سبز ماندند (۵۶ تست).
