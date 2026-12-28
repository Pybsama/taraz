# گام ۴۹۰ — فازینگ هستهٔ Reinforcement Learning Toolbox (Lane 2)

## شاهد و روش

خانوادهٔ پیشنهادی، منطق فازی، از پیش ساخته بود: `mamfis` و
`sugfis` و `addInput` و `addOutput` و `addRule` و `addMF` و
`evalfis` و خانوادهٔ `trimf` تا `zmf` در گام ۴۱۰
(`ext_fuzz410.py`) و گام ۴۱۳ هست. پس این لاین خانوادهٔ مستند
دیگری را برگزید که در `PHASES-fa.md` و نام‌های `ext_*.py` اثری
نداشت: هستهٔ Reinforcement Learning Toolbox. در آغاز لاین شمار
builtinها ۳٬۷۴۱ بود و هر ۲۵ نام ساخته‌شده در `mr.BUILTINS`
غایب بودند.

سند هر نام پیش از ساخت از صفحه‌های رسمی MathWorks خوانده شد
(صفحه‌های `rlNumericSpec` و `rlFiniteSetSpec` و `rlTable` و
`rlValueFunction` و `getMaxQValue` و `rlQAgent` و راهنمای
Q-Learning Agent و `rlOptimizerOptions` و `rlTrainingOptions` و
`rlReplayMemory` و `sample` و `allExperiences`):

- `rlNumericSpec(dimension)` کران پیش‌فرض ‎-Inf تا Inf دارد؛
  `rlFiniteSetSpec(elements)` عناصر را ستونی نگه می‌دارد و
  `Dimension` آن `[1 1]` است.
- `rlTable(obsInfo)` جدول مقدار NO×1 و `rlTable(obsInfo,actInfo)`
  جدول Q با NO سطر و NA ستون صفر است.
- عامل Q پیش‌فرض با مشاهدهٔ تک‌کانالهٔ گسسته منتقد جدولی
  می‌گیرد و در غیر این صورت شبکهٔ عمیق؛ `UseExplorationPolicy`
  پیش‌فرض ۰ و `SampleTime` برابر ۱ است.
- الگوریتم مستند Q: هدف پایانی R و در غیر این صورت
  R+γ·max Q(S′,·)؛ به‌روزرسانی جدول با نرخ یادگیری α؛ کاوش
  epsilon-greedy و زوال `Epsilon = Epsilon*(1-EpsilonDecay)` تا
  وقتی Epsilon از EpsilonMin بزرگ‌تر است.
- پیش‌فرض گزینه‌ها: DiscountFactor=0.99 و Epsilon=1 و
  EpsilonMin=0.01 و EpsilonDecay=0.005 و LearnRate=0.01 و
  GradientThreshold=Inf و GradientThresholdMethod برابر
  "l2norm" و L2RegularizationFactor=1e-4 و Algorithm برابر
  "adam" و MaxEpisodes=500 و MaxStepsPerEpisode=500 و
  ScoreAveragingWindowLength=5 و StopTrainingValue=500 و
  MaxLength بافر 10000.
- `getAction(agent,{obs})` سلول برمی‌گرداند؛
  `getMaxQValue(critic,{obs})` بیشینه و اندیس آن را می‌دهد؛
  تجربهٔ بافر فیلدهای Observation و Action و Reward و
  NextObservation و IsDone دارد.

بیست‌وپنج نام ساخته شد: `rlNumericSpec` و `rlFiniteSetSpec` و
`rlTable` و `rlQValueFunction` و `rlVectorQValueFunction` و
`rlValueFunction` و `rlQAgent` و `rlSARSAAgent` و
`rlQAgentOptions` و `rlSARSAAgentOptions` و
`rlOptimizerOptions` و `rlTrainingOptions` و `rlReplayMemory` و
`getObservationInfo` و `getActionInfo` و `getAction` و
`getValue` و `getMaxQValue` و `getCritic` و `setCritic` و
`getModel` و `learn` و `validateExperience` و
`allExperiences` و `sample`.

شاهد `fuzz_490.py` بازاجرا‌پذیر است با سه بذر 490490 و 2718 و
42: ‏۱٬۴۵۸ کیس و ۲۶٬۸۱۴ عنصر. مرجع مستقل دستی با NumPy است:
به‌روزرسانی Q و SARSA (هدف SARSA با NextAction داده‌شده)،
زوال epsilon، argmax حریصانه با شکست تساوی نخستین، و
پیش‌فرض‌های مستند بالا؛ پیاده‌سازی را صدا نمی‌زند. ورودی
نامعتبر فقط وقتی گذر می‌کند که `EvalError` بی‌نشانهٔ
«تعریف‌نشده» برخیزد.

| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |
|---|---:|---:|---:|---:|
| buffer | ۱۲۰ | ۴۸۰ | ۴۸۰ | ۰ |
| critic | ۲۴۰ | ۱۴٬۶۷۷ | ۱۴٬۶۷۷ | ۰ |
| getaction | ۱۸۰ | ۱٬۶۲۰ | ۱٬۶۲۰ | ۰ |
| invalid | ۱۸ | ۱۸ | ۱۸ | ۰ |
| learn_q | ۲۱۰ | ۳٬۱۱۰ | ۳٬۱۱۰ | ۰ |
| learn_sarsa | ۲۱۰ | ۳٬۰۹۴ | ۳٬۰۹۴ | ۰ |
| options | ۱۲۰ | ۱٬۶۸۰ | ۱٬۶۸۰ | ۰ |
| specs | ۳۶۰ | ۲٬۱۳۵ | ۲٬۱۳۵ | ۰ |
| **جمع** | **۱٬۴۵۸** | **۲۶٬۸۱۴** | **۲۶٬۸۱۴** | **۰** |

عدد پیشین از غیبت کامل است: هر ۲۵ نام در آغاز لاین غایب
بودند، پس هر عنصر ناهمخوان بود؛ پس از ساخت ۰ از ۲۶٬۸۱۴ است.

نگهبان `test_fuzz490.py`: ‏۱۳ تست، ۵ گذر و ۸ شکست موردانتظار
(D1 تا D8).

## نام‌های ردشده (۱۱)

نام‌های زیر مستند نیستند، ساخته نشدند و در نگهبان با `exist==0`
پین شدند: `rlQagent` و `rlSarsaAgent` و
`rlNumericSpecification` و `rlFiniteSpec` و `rlQTable` و
`rlValueTable` و `getaction` و `getvalue` و `getmaxqvalue` و
`rlTrainingOption` و `rlReplayBuffer`.

## نقص‌های کاتالوگ‌شده

- **D1 — `append` اشغال است:** نام مستند افزودن تجربه مال
  Control Toolbox است و ثبت `ext_fuzz` بازتعریف builtin را
  خطای سخت می‌کند؛ بافر این گام هرگز تجربه نمی‌گیرد،
  `allExperiences` همیشه خالی و `sample` همیشه خطاست.
- **D2 — handle نیست:** عامل و منتقد و مشخصه ساختارند؛
  `class` برابر `'struct'` است و `learn` بی‌انتساب عامل را
  درجا به‌روز نمی‌کند.
- **D3 — منتقد شبکه‌ای نیست:** مشاهدهٔ پیوسته یا چندکاناله و
  عامل‌های عمیق (`rlDQNAgent` و `rlDDPGAgent` و مانندشان)
  ساخته نشده‌اند و خطا می‌دهند.
- **D4 — آموزش و محیط نیست:** `train` و `sim` و
  `rlFunctionEnv` و `rlPredefinedEnv` و
  `rlSimulationOptions` ساخته نشده‌اند.
- **D5 — ویژگی اضافه و کاسته:** فیلدهای `Critic` و `RLType` و
  `RLKind` اضافه‌اند؛ `rlTrainingOptions` زیرمجموعه است و
  `Name` نویسه‌ای است نه رشتهٔ متلبی؛
  `OptimizerParameters` عددی است نه «Not applicable».
- **D6 — حدس رابط `learn`:** تجربهٔ تکی ساختاری و فیلد
  `NextAction` برای SARSA حدس این لاین است؛ برش گرادیان و
  L2 در به‌روزرسانی جدول نادیده گرفته می‌شود.
- **D7 — حدس جهت:** `Elements` ستونی، خروجی دسته‌ای
  `getValue` سطری و ساختار خالی `allExperiences` اندازهٔ
  0×0 است؛ پین، سطری را می‌سنجد.
- **D8 — حدس زوال epsilon:** زوال پس از گذر از EpsilonMin
  گیره نمی‌شود و RNG کاوش RNG مفسر نیست؛ شکست تساوی argmax
  نخستین است (حدس).
