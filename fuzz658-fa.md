# گام ۶۵۸ — ماندهٔ هستهٔ Reinforcement Learning Toolbox (لاین ۲)

## شاهد

نامزد نخست فهرست لاین همین جعبه بود و مانده‌اش دست‌کم ۲۰ نام
مستند غایب داشت، پس به نامزد بعدی نرفتیم: هستهٔ جدولی
Q/SARSA/DQN و مشخصه‌ها و بافر تجربه و rlFunctionEnv و
train/sim در گام‌های ۴۹۰ و ۴۹۳ ساخته شده بود، اما عامل‌های
PG/AC/PPO/TRPO/DDPG/TD3/SAC و گزینه‌هایشان و بازیگرهای
تقریب‌گر و محیط‌های MDP و پیش‌تعریف‌شده نبود. در آغاز لاین
شمار builtinها ۵۱۷۹ بود و هر ۲۵ نام زیر پیش از ساخت با مفسر
غایب راستی‌آزمایی شد؛ افزودهٔ این فایل دقیقاً ۲۵ است (شمار کل
را لاین‌های موازی جابه‌جا می‌کنند). قراردادها از فهرست Agents
و Environments و صفحه‌های رسمی هر نام در MathWorks خوانده شد:
PPO با ExperienceHorizon پیش‌فرض 512 و MiniBatchSize برابر
128 و ClipFactor برابر 0.2 و EntropyLossWeight برابر 0.01 و
GAEFactor برابر 0.95 و AdvantageEstimateMethod برابر gae،
AC با NumStepsToLookAhead برابر 32، PG با UseBaseline برابر
true، TRPO با KLDivergenceLimit برابر 0.01 و
ConjugateGradientDamping برابر 0.1 و تکرارهای 10 و 10،
DDPG با نویز OrnsteinUhlenbeck (StandardDeviation برابر 0.3
و MeanAttractionConstant برابر 0.15) و TargetSmoothFactor
برابر 1e-3 و رابطهٔ مستند NumWarmStartSteps برابر
MiniBatchSize، TD3 با PolicyUpdateFrequency برابر 2 و
TargetSmoothFactor برابر 0.005 و نویز گاوسی کاوش sqrt(0.1)
و هموارسازی هدف sqrt(0.2) با کران ±0.5، SAC با MiniBatchSize
برابر 64 و UseCriticTargetEntropy برابر true، مقداردهی با
NumHiddenUnit برابر 256 و UseRNN برابر false، CartPole با
Gravity برابر 9.8 و MassCart برابر 1 و MassPole برابر 0.1
و Length برابر 0.5 و MaxForce برابر 10 و Ts برابر 0.02 و
ThetaThresholdRadians برابر 0.2094 و XThreshold برابر 2.4
و پاداش ۱ و جریمهٔ ‎-5 گسسته و ‎-50 پیوسته و عمل‌های ‎-10 و
10، BasicGridWorld با شروع [2,1] و پرش [2,4] به [4,4] با
‎+5 و پایانهٔ [5,5] با ‎+10 و ‎-1 برای بقیه، بازیگر گسسته با
p=softmax(W'*B) و قطعی با a=W'*B، و ProbabilityTolerance
مدل MDP برابر 8.8818e-16. وابستگی تازه‌ای افزوده نشد.

فاز: سه بذر (658658 و 2718 و 42)، هر یک ۱۲ دور، در برابر
مرجع‌های مستقل در `test_fuzz658.py`: گذارهای جهان شبکه‌ای
با منطق حرکت N/S/E/W و دیوارِ ماندن در پایتون خالص بازحساب
شد، softmax و W'*B و softplus با NumPy مستقل از پیاده‌سازی
حساب شد، مشخصه‌های محیط MDP از شمار حالت و عمل ساخته شد،
رفت‌وبرگشت DiscountFactor و SampleTime هر هفت گزینه و رابطهٔ
NumWarmStartSteps سنجیده شد، و عامل پیش‌فرض گسسته احتمال
یکنواخت و قطعی صفر و گاوسی میانگین صفر و انحراف ln2 داد.

نتیجه: `cases=36 elements=11547 mismatches=0`. گارد: ۴ تست
سبز و ۸ expectedFailure (D1 تا D8) و هر ۲۵ مثال راهنما اجرا
شد.

## نام‌های افزوده (۲۵)

`createMDP createGridWorld rlMDPEnv rlPredefinedEnv
rlDiscreteCategoricalActor rlContinuousGaussianActor
rlContinuousDeterministicActor rlPGAgent rlACAgent
rlPPOAgent rlTRPOAgent rlDDPGAgent rlTD3Agent rlSACAgent
rlPGAgentOptions rlACAgentOptions rlPPOAgentOptions
rlTRPOAgentOptions rlDDPGAgentOptions rlTD3AgentOptions
rlSACAgentOptions rlAgentInitializationOptions getActor
setActor evaluate`

عامل‌ها هر دو صورت مستند را می‌گیرند: (actor,critic,options)
با وارسی سازگاری بازیگر و منتقد، و (observationInfo,actionInfo)
با بازیگر و منتقد پیش‌فرض. evaluate برای بازیگر گسسته
احتمال عمل‌ها، قطعی خود عمل، و گاوسی میانگین و انحراف معیار
را در سلول می‌دهد. getActor و setActor روی عامل‌های تازه
کار می‌کنند و setActor درجا به‌روز می‌کند.

## نام‌های ردشده (۱۲)

`rlPPOagent rlSACagent rlDDPGOptions rlTD3Options
rlACOptions rlPGOptions rlTRPOOptions rlMDPEnvironment
createGridworld rlPredefinedEnvironment getactor setactor`
— نام مستند نیستند و ساخته نشدند؛ در گارد پین شده‌اند.

## انحراف‌ها D1 تا D8

- D1: getCritic و setCritic موجود عامل‌های تازه را
  نمی‌شناسند (dispatch گام ۴۹۳ فقط Q/SARSA/DQN است)؛ منتقد
  در فیلد RLCritic نگه داشته می‌شود. class و isa از راه
  RLClass درست کار می‌کنند.
- D2: getAction و train و sim و learn موجود روی عامل‌های
  تازه و بازیگرها dispatch نمی‌شوند؛ تنها evaluate و
  getActor و setActor این لاین آن‌ها را می‌خوانند. آموزش
  واقعی PG/AC/PPO/TRPO/DDPG/TD3/SAC ساخته نشده است.
- D3: مدل شبکهٔ عمیق بازیگر پذیرفته نمی‌شود؛ فقط مدل
  پایه‌ای مستند {basisFcn,W0} و ماتریس وزن خطی هست.
  بازیگر گاوسی مستند فقط شبکه‌ای است و صورت پایه‌ای اینجا
  میانگین و softplus انحراف را از دو نیمهٔ W می‌سازد.
- D4: عامل پیش‌فرض شبکهٔ عمیق نمی‌سازد؛ بازیگر خطی
  صفر-وزن و منتقد جدولی صفر است و NumHiddenUnit و UseRNN
  گزینهٔ مقداردهی ذخیره ولی به کار نمی‌روند.
- D5: rlPredefinedEnv فقط BasicGridWorld و
  CartPole-Discrete و CartPole-Continuous و
  DoubleIntegrator-Continuous را دارد؛ موانع BasicGridWorld
  (جای سلول‌های مانع در متن رسمی نیست) ساخته نشده و کران
  مشاهدهٔ CartPole بی‌نهایت است.
- D6: چند پیش‌فرض در نمایش مثال رسمی صفحه‌ها نیست و از
  الگوی هم‌خانواده گرفته شده: DiscountFactor عامل‌های
  PG/AC/TRPO برابر 0.99 و MiniBatchSize عامل‌های DDPG/TD3
  برابر 64 و EntropyWeight و LearnRate گزینهٔ آنتروپی SAC
  از مثال ساخت مستند (1 و 3e-4) و TargetEntropy تا ساخت
  عامل تهی می‌ماند، نه ‎-A مستند. شکل InfoToSave تقریبی
  است.
- D7: فیلدهای نشانهٔ RLClass و RLActor و RLCritic و
  RLWeights و RLBasisFcn اضافه‌اند؛ نام پیش‌فرض حالت و عمل
  createMDP (s1 و a1) حدس است و وارسی جمع سطر T هنگام
  انتساب به mdp.T انجام نمی‌شود، فقط در rlMDPEnv.
- D8: reset و step موجود محیط‌های MDP و پیش‌تعریف‌شده را
  نمی‌شناسند و ResetFcn محیط MDP اجرا نمی‌شود؛ دینامیک
  CartPole و DoubleIntegrator فقط ویژگی و مشخصه است و
  گام‌برداری ندارد.
