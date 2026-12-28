# گام ۵۴۹ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ SLAM لایدار گام ۵۴۶

قراردادها و مثال‌ها از صفحه‌های رسمی MathWorks خوانده شد.
همهٔ کار در `ext_compat549.py` است؛ `mr.py` دست نخورده.
ثبت با glob خودکار `ext_*.py` و overrideها برای حالت‌های
غیرSLAM به پیاده‌سازی پیشین واگذار می‌کنند.

## حکم هر نقص

- **D1 نیمه‌بسته، پین برداشته شد:** هر هشت نام ساخته شد:
  `poseGraph3D` و `trimLoopClosures` و
  `poseGraphSolverOptions` و `lidarscanmap` و
  `detectLoopClosure` و `addLoopClosure` و
  `deleteLoopClosure` و `addLandmarkPose`؛ و توابع گراف
  (`addRelativePose` و `addPointLandmark` و
  `nodeEstimates` و `edgeNodePairs` و `edgeConstraints`
  و `findEdgeID` و `removeEdges` و `edgeResidualErrors`
  و `optimizePoseGraph`) برای گراف سه‌بعدی با پوز
  `[x y z qw qx qy qz]` و infoMat بیست‌ویک‌عضوی کار
  می‌کند و `addScan` و `poseGraph(scanMapObj)` برای
  نقشهٔ اسکن ساخته شد. مانده‌های برچسب‌خورده: پیش‌فرض‌های
  `GridResolution` و `MaxLidarRange` نقشهٔ اسکن (20 و 8،
  مقدار مثال رسمی) و پیش‌فرض‌های `detectLoopClosure` و
  `trimLoopClosures` در صفحه‌های خوانده‌شده نیامد و مقدار
  این پیاده‌سازی است؛ ویژگی‌های جدولی `lidarscanmap`
  (`ScanAttributes` و `ConnectionAttributes` و
  `LoopClosureIDs`) ساختار است نه table؛ ترتیب بردار
  خطای سه‌بعدی `[انتقال؛ چرخش]` و infoMat شش‌عضوی
  نشانهٔ نقطهٔ سه‌بعدی و صورت `addLandmarkPose` (به قیاس
  `addRelativePose`) انتخاب این پیاده‌سازی است؛
  `findPose` و `updateScanPoses` ساخته نشد.
- **D2 پین ماند:** سازندهٔ بی‌پرانتز (`pg = poseGraph`)
  بدون تغییر `mr.py` ممکن نیست.
- **D3 پین ماند:** نحو متدی (`pg.addRelativePose(...)`)
  بدون تغییر `mr.py` ممکن نیست؛ صورت تابعی کار می‌کند.
- **D4 نیمه‌بسته، پین برداشته شد:** `copy` برای گراف
  دوبعدی و سه‌بعدی و `lidarSLAM` و `lidarscanmap` ژرف
  است و `show` گزینه‌های مستند (`IDs` و `Poses` و
  `ShowTrajectory`) را اعتبارسنجی می‌کند. مانده: رندر
  گرافیکی و خروجی axes ندارد.
- **D5 نیمه‌بسته، پین برداشته شد:**
  `ScanRegistrationMethod` از گونهٔ `'PhaseCorrelation'`
  با همبستگی فازی FFT روی شبکهٔ اشغال (جست‌وجوی چرخش و
  قلهٔ انتقال) برآورد می‌شود و `relPoseEst` طبق سند
  نادیده گرفته می‌شود. مانده: برآورد همبستگی فازی بذر
  تطبیق اسکن موجود است، نه پوز خام آن؛ `OptimizationFcn`
  در صفحه‌های خوانده‌شده یافت نشد و قرارداد این
  پیاده‌سازی است: اگر کاربر آن را بنشاند، هنگام
  بهینه‌سازی بستن حلقه با گراف پوز فراخوانده و
  خروجی‌اش نصب می‌شود.
- **D6 نیمه‌بسته، پین برداشته شد:** `nodes` و `edges`
  برای گراف پوز نام‌های پیشین مستند `nodeEstimates` و
  `edgeNodePairs`‌اند؛ `edges` برای بقیه به پیاده‌سازی
  پیشین واگذار می‌شود.
- **D7 نیمه‌بسته، پین برداشته شد:** نام مستعار جهش را
  می‌بیند و `class` و `isa` و `isobject` و
  `fieldnames` و `properties` و `disp` برای شیءهای
  SLAM درست شد. مانده: حفاظت فقط‌خواندنی ویژگی‌ها
  (`NumNodes` و مانند آن) و انتساب ویژگی از راه alias
  در مفسر ممکن نیست.
- **D8 جزئی، بی‌پین:** `theta` برابر ‎`-pi` در
  `nodeEstimates` به `pi` برگردانده می‌شود. پیش‌فرض‌های
  وریفای‌نشدهٔ گام ۵۴۶ (`LoopClosureThreshold` و
  مانند آن) برچسب‌خورده سر جایشان‌اند و حدس زده نشدند؛
  برابری عددی با MATLAB زنده وارسی نشده است.

## لنگرهای مستند بازتولیدشده با عدد

- `poseGraph3D`: `NumNodes=1` و `NumEdges=0` و
  `NumLoopClosureEdges=0`؛ infoMat پیش‌فرض
  `[1 0 0 0 0 0 1 0 0 0 0 1 0 0 0 1 0 0 1 0 1]`؛
  زنجیرهٔ `[1 0 0 1 0 0 0]` و چرخش ۹۰ درجه حول z گرهٔ
  سوم `[1 1 0 √½ 0 0 √½]` می‌دهد و نشانهٔ نقطهٔ
  `[1 0 0]` در `[1 2 0]` با کواترنیون `NaN` می‌نشیند.
- بهینه‌سازی سه‌بعدی تحلیلی: دو گام واحد و بستن حلقهٔ
  ‎`-1.8` بهینهٔ `x = 0, 14/15, 28/15` می‌دهد.
- `trimLoopClosures` به صورت مثال رسمی
  (`struct('TruncationThreshold',0.5,'MaxIterations',100)`
  و `poseGraphSolverOptions('g2o-levenberg-marquardt')`):
  بستن حلقهٔ بد `[5 5 0]` در `LoopClosuresToRemove`
  آمد و گراف تازه ۴ یال و ۱ بستن حلقه دارد و اصل دست
  نخورد.
- `lidarscanmap(20,8)`: سه اسکن، `detectLoopClosure`
  با `MatchThreshold` و `SearchRadius` و
  `NumExcludeViews` و `NumMatches` اسکن ۲ و پوز نسبی
  `[0.5 0.5 0.1]` را یافت؛ `addLoopClosure` و
  `deleteLoopClosure` شمار بستن حلقه را ۱ و ۰ کرد و
  `poseGraph(mapObj)` پوزهای مطلق را داد.
- `copy` مثال رسمی: کپی گراف پس از جهش ۳ گره دارد و
  اصل ۲ گره می‌ماند؛ `show(pg,'IDs','off')` گذشت.
- همبستگی فازی: اسکن جابه‌جاشده با `[0.3 -0.2 0.1]` و
  `relPoseEst` ساختگی `[9 9 9]` همان پوز را تا 0.03
  بازیابی کرد.
- `nodes` مثال رسمی گام ۵۴۶: پوزها
  `[0 0 0; 1 1 1.5708; -1 3 2.6180]`.

## شمارها و شاهد

- نام تازه: **+9**؛ override: **20**. شمار builtin از
  ۴٬۲۵۴ به ۴٬۲۶۳ رسید.
- نگهبان `test_compat549.py`: **16 تست، سبز، 2
  expectedFailure** (پین‌های D2 و D3). پیش از ساخت:
  ۳ شکست و ۱۰ خطا و ۲ شکست مورد انتظار.
- فاز گام ۵۴۶ دوباره: **360 کیس، 42,790 عنصر، 0
  ناهمخوانی**؛ نگهبانش 13 تست سبز با 2 expectedFailure
  (فقط D2 و D3). در `test_fuzz546.py` پین‌های D1 و D4
  تا D7 برداشته شد.
- نگهبان گام ۵۴۵ نیز سبز ماند (واگذاری overrideها:
  16 تست، 1 expectedFailure).
- مثال help هر 9 نام تازه اجرا شد: بی‌خطا.

فایل‌ها: `ext_compat549.py` و `test_compat549.py` و
`compat549-fa.md` ساخته شد و `test_fuzz546.py` فقط در
برداشتن پین‌ها ویرایش شد. کامیت نشد.
