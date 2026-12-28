# گام ۵۴۶ — هستهٔ SLAM لایدار (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، هستهٔ SLAM لایدار، در تراز پوشش نیافته
بود: هیچ‌یک از شانزده نام `lidarSLAM` و `addScan` و
`scansAndPoses` و `poseGraph` و `addRelativePose` و
`addPointLandmark` و `nodeEstimates` و `edgeNodePairs`
و `edgeConstraints` و `findEdgeID` و `removeEdges` و
`edgeResidualErrors` و `optimizePoseGraph` و
`matchScans` و `matchScansGrid` و `transformScan` در
آغاز لاین builtin نبود و با `mr.run_source` و `exist`
وارسی شد. شمار builtin در آغاز لاین ۴٬۲۱۱ بود و با سهم
این لاین شانزده نام افزوده شد (۴٬۲۲۷، پیش از سهم
لاین‌های موازی همان اجرا). نام‌های نامزد `buildMap` و
`lidarScan` و `occupancyMap` و `binaryOccupancyMap` و
`edges` و `copy` و `show` از پیش builtin بودند و کنار
گذاشته شدند و override نشدند.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `lidarSLAM` با `MapResolution`
پیش‌فرض 20 و `MaxLidarRange` پیش‌فرض 8 و صورت‌های
`(mapResolution,maxLidarRange)` و
`(mapResolution,maxLidarRange,maxNumScans)`؛ `addScan`
با `relPoseEst` اختیاری و خروجی `isAccepted` و
`loopClosureInfo` با `EdgeIDs` و `Edges` و `Scores` و
`optimInfo` با `IsPerformed` و `IsAccepted` و
`ResidualError` و `LoopClosureRemoved` و رد اسکن زیر
`MovementThreshold` (پیش‌فرض همه پذیرفته) و بهینه‌سازی
هنگام بستن حلقه به `OptimizationInterval`؛
`scansAndPoses` اسکن‌ها و پوزهای n-by-3 را با صورت
اختیاری `nodeIDs` می‌دهد؛ `poseGraph` با `NumNodes`
پیش‌فرض 1 و `NumEdges` و `NumLoopClosureEdges` پیش‌فرض
0 و گزینه‌های `MaxNumEdges` و `MaxNumNodes`؛
`addRelativePose` اندازهٔ `[x y theta]` را به آخرین
گرهٔ پوز یا `fromNodeID` می‌چسباند و صورت پنج‌آرگومانی
یال بستن حلقه میان گره‌های موجود است و `infoMat`
شش‌عضوی مثلث بالای ماتریس اطلاعات با پیش‌فرض
`[1 0 0 1 0 1]` است و `[nodePair,edgeID]` برمی‌گرداند؛
`addPointLandmark` اندازهٔ `[x y]` و `infoMat`
سه‌عضوی با پیش‌فرض `[1 1 0]` دارد؛ `nodeEstimates` و
`edgeNodePairs` و `edgeConstraints` فهرست n-by-3 و
n-by-2 و n-by-3/n-by-6 می‌دهند و `theta` و سه عضو
پایانی `infoMat` نشانهٔ زمین `NaN` است؛ `removeEdges`
فقط یال بستن حلقه و نشانه و تکراری را برمی‌دارد؛
`optimizePoseGraph` با حل‌گر پیش‌فرض
`'builtin-trust-region'` و `'g2o-levenberg-marquardt'`
و گزینه‌های `MaxIterations` و `MaxTime` و تلرانس‌ها و
`VerboseOutput` و `LoopClosuresToIgnore` و
`FirstNodePose` و `solutionInfo` با `Iterations` و
`ResidualError` و `ExitFlag`؛ `matchScans` با
`InitialPose` پیش‌فرض `[0 0 0]` و `CellSize` پیش‌فرض 1
و `MaxIterations` پیش‌فرض 400 و `ScoreTolerance`
پیش‌فرض 1e-6 و `stats` با `Score` و `Hessian`؛
`matchScansGrid` با `InitialPose` پیش‌فرض `[0 0 0]` و
`Resolution` پیش‌فرض 20 و `MaxRange` پیش‌فرض 8 و
`TranslationSearchRange` پیش‌فرض `[4 4]` و
`RotationSearchRange` پیش‌فرض `pi/4` و `stats` با
`Score` و `Covariance`؛ `transformScan` نقطه‌ها را با
`R(theta)p+[x y]` می‌برد و صورت ranges/angles هم دارد.
بهینه‌سازی گراف کمترین مربعات وزن‌دار با ماتریس
اطلاعات است و گره نخست ثابت می‌ماند. شیءها ساختار
خانه‌اند با میدان کلاس درونی `SlamClass546` و جهش‌ها
درجا روی همان شیء انجام می‌شود. لنگرهای مستند عیناً در
نگهبان سنجیده شدند: مثال رسمی `nodeEstimates` با
پوزهای `[0 0 0; 1 1 1.5708; -1 3 2.6180;
-2.3660 2.6340 NaN]`؛ ساخت `lidarSLAM(10,19.2)` با
`LoopClosureThreshold` برابر 360 و
`LoopClosureSearchRadius` برابر 8 از مثال رسمی؛ اسکن
کمانی `5*ones(1,300)` با زاویه‌های `linspace(-pi/2,pi/2,300)`
و جابه‌جایی `[0.5 0.2 0]` و تطبیق برگشتی؛ گراف مربعی
با یال بستن 0.8 و گره‌های بهینهٔ منتشرشده تا چهار رقم
اعشاری؛ و زنجیرهٔ `scansAndPoses` به `buildMap` موجود
و ساخت نقشهٔ اشغال. ثبت ماژول با glob خودکار
`ext_*.py` در `mr.py` است؛ `mr.py` و `PHASES-fa.md` و
`DOCS-fa.md` دست نخوردند.

شاهد، فازینگ بذردار سه‌بذری (546546 و 2718 و 42، در
خود نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است:
۳۶۰ کیس و ۴۲٬۷۹۰ عنصر و ناهمخوانی از ۴۲٬۷۹۰ (نبود
نام) به صفر. بخش‌ها در هر بذر: ۳۰ گراف پوز تصادفی
(زنجیره و بستن حلقهٔ آشفته و نشانهٔ زمین و ماتریس
اطلاعات تصادفی نیمه‌معین مثبت؛ `nodeEstimates` و
`edgeNodePairs` و `edgeConstraints` و
`edgeResidualErrors` و شمارش‌ها و `optimizePoseGraph`
در برابر کمترین مربعات SciPy با باقی‌ماندهٔ جداگانه
نوشته‌شده)؛ ۳۰ تطبیق اسکن با حقیقت صلب معلوم
(`matchScans` بازیابی دقیق پوز، `matchScansGrid` درون
سلول شبکه، `transformScan` هر دو صورت)؛ ۲۰ مسیر
`lidarSLAM` پنج‌اسکنی با بازگشت به نزدیکی آغاز و بستن
حلقه و بهینه‌سازی؛ و ۴۰ کیس ورودی نامعتبر قیدشکن.
دوازده نام بی‌سند رد شد و `exist` صفر می‌دهند:
`lidarSLAMObject` و `poseGraph2D` و `addPoseNode` و
`getNodeEstimates` و `getEdgeConstraints` و
`optimizeGraph` و `removeLoopClosure` و
`addLoopClosureEdge` و `matchScan` و
`transformLidarScan` و `scansAndPose` و
`buildOccupancyGrid`. نگهبان `test_fuzz546.py` سیزده
تست دارد: شش گذر و هفت شکست مورد انتظار. مثال راهنمای
هر شانزده نام خودبسنده اجرا شد.

## کاتالوگ انحراف‌ها

- D1: خانوادهٔ سه‌بعدی و هرس و نقشهٔ اسکن ساخته نشده
  است: `poseGraph3D` و `trimLoopClosures` و
  `poseGraphSolverOptions` و `lidarscanmap` و
  `detectLoopClosure` و `addLoopClosure` و
  `deleteLoopClosure` و `addLandmarkPose`. نگهبان دارد.
- D2: سازندهٔ بی‌پرانتز سند (`pg = poseGraph` و
  `slamObj = lidarSLAM`) ساخته نشده است؛ صورت پرانتزی
  کار می‌کند. نگهبان دارد.
- D3: نحو متدی (`pg.addRelativePose(...)`) ساخته نشده
  است؛ صورت تابعی کار می‌کند. نگهبان دارد.
- D4: `copy` عمیق و `show` ویژهٔ گراف و SLAM ساخته
  نشده است؛ `copy` و `show` موجود عمومی‌اند و کپی
  عمیق گراف نمی‌سازند. نگهبان دارد.
- D5: `ScanRegistrationMethod` از گونهٔ
  `'PhaseCorrelation'` و `OptimizationFcn` سفارشی
  ساخته نشده است و خطای صریح می‌دهد؛ روش پیش‌فرض کار
  می‌کند. نگهبان دارد.
- D6: نام‌های کهنهٔ تغییرنام‌یافتهٔ `nodes` و `edges`
  برای گراف پوز کار نمی‌کنند؛ `nodeEstimates` و
  `edgeNodePairs` نام‌های جاری سندند و `edges` موجود
  تابع عمومی گراف است. نگهبان دارد.
- D7: شیء ساختار خانه است: نام مستعار با انتساب
  (`pg2 = pg`) جهش handle را کامل نمی‌بیند،
  `class(pg)` برابر `'struct'` است نه `'poseGraph'` و
  ویژگی‌های فقط‌خواندنی سند (`NumNodes` و `NumEdges`
  و مانند آن) از انتساب مستقیم محافظت نمی‌شوند.
  نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): چند مرز در سند روشن نیست و
  همان‌سان که سند می‌گوید گرفته شد: پیش‌فرض‌های
  `LoopClosureThreshold` و `LoopClosureSearchRadius` و
  `LoopClosureMaxAttempts` و `LoopClosureAutoRollback`
  و `TranslationSearchRange` و `RotationSearchRange`
  در متن صفحهٔ خوانده‌شده نیامد و مقادیر جاری
  (100 و 1 و 1 و true و `[2 2]` و `pi/4`) وریفای
  نشده‌اند؛ `MovementThreshold` صفر از «پیش‌فرض همه
  پذیرفته» و `OptimizationInterval` یک از «بهینه‌سازی
  با هر بستن حلقه» گرفته شد. ترتیب `infoMat` نشانه
  `[xx yy xy]` از پیش‌فرض مستند `[1 1 0]` خوانده شد،
  هرچند مثلث بالای سطری `[1 0 1]` می‌داد.
  `edgeResidualErrors` مربع ماهالانوبیس باقی‌مانده
  است و سند فرمول را صریح نمی‌گوید. `matchScans`
  به‌جای NDT سند، کمترین مربعات نزدیک‌ترین همسایه
  (ICP) است و `Score` و `Hessian` و `Covariance`
  تعریف همین پیاده‌سازی‌اند، نه عدد متلب؛
  `SolverAlgorithm` و `CellSize` و `ScoreTolerance`
  پذیرفته و در الگوریتم بی‌اثرند و جست‌وجوی
  `matchScansGrid` گسسته‌سازی خودش را دارد و پنجرهٔ
  بزرگ را درشت می‌کند. هر دو حل‌گر
  `optimizePoseGraph` یک کمترین مربعات‌اند و گزینه‌های
  تلرانس و زمان پذیرفته و بی‌اثرند؛ گراف بهینه کپی
  تازه است و اصل دست نمی‌خورد. زاویه‌ها به بازهٔ
  `(-pi,pi]` پیچیده می‌شوند (گرهٔ سوم مثال مربعی
  `-pi` است نه `pi` منتشرشده). `findEdgeID` بی‌یال
  خالی برمی‌گرداند. بازگشت خودکار بستن حلقه
  (`LoopClosureAutoRollback`) ساده‌سازی شده و هرگز
  حلقه‌ای را پس نمی‌گیرد. برابری عددی با MATLAB زنده
  وارسی نشده است.
