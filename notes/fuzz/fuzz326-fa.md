# گام ۳۲۶ — فازینگ پردازش تصویر (Lane 2)

## شاهد و روش

`fuzz326_scratch.py` با سه بذر 326326 و 2718 و 42، شمارش
عنصری، در برابر مرجع‌های مستقل `scipy.ndimage` و فرمول‌های
بسته و قرارداد مستند MathWorks. شکل نادرست یا خطا، همهٔ
عنصرهای مرجع را ناهمخوان می‌شمارد؛ ورودی نامعتبر یک عنصر
است و باید `EvalError` بدهد، نه خطای خام پایتون.

قراردادهای تثبیت‌شدهٔ تراز از گام ۲۵۸ محترم شمرده شدند و
نقص شمرده نشدند: لایی `'symmetric'` آینه‌ای بی‌تکرار پیکسل
لبه است، روش پیش‌فرض `imresize` در تراز bilinear است،
`im2int16` بازهٔ [0,1] را به [0,32767] می‌برد، آستانهٔ
`edge` کسر بیشینهٔ گرادیان است، و مخرج `wiener2`
`max(var,noise)` است.

## موجودی

هستهٔ خانواده از پیش موجود بود: `imfilter` و `filter2` و
`conv2` و `fspecial` و `imresize` و `imrotate` و
`rgb2gray` و `im2double` و `im2uint8` و `im2uint16` و
`im2single` و `im2int16` و `imadjust` و `histeq` و
`imhist` و `edge` و `imdilate` و `imerode` و `imopen` و
`imclose` و `strel` و `getnhood` و `bwlabel` و
`bwconncomp` و `regionprops` و `imcomplement` و
`imadd` و `imsubtract` و `immultiply` و `imdivide` و
`imabsdiff` و `imlincomb` و `medfilt2` و `wiener2` و
`imnoise` و `padarray` و `imcrop` و `imtranslate` و
`imwarp` و `imsharpen` و `imgaussfilt` و `imboxfilt` و
`imgradient` و `imgradientxy` و `imbinarize` و
`graythresh` و `otsuthresh` و `adaptthresh` و `imfill` و
`bwareaopen` و `bwperim` و `bwboundaries` و `bwdist` و
`imtophat` و `imbothat` و `imreconstruct` و `imhmax` و
`imhmin` و `watershed` و `label2rgb` و `ind2rgb` و
`rgb2ind` و `gray2ind` و `ind2gray` و `mat2gray` و
`im2bw` و `integralImage` و `integralBoxFilter` و
`ordfilt2` و `rangefilt` و `stdfilt` و `entropy` و
`entropyfilt` و `checkerboard` و `psf2otf` و `otf2psf` و
`deconvwnr` و `deconvlucy` و `deconvreg` و تبدیل‌های رنگ
(`rgb2hsv` و `hsv2rgb` و `rgb2ycbcr` و `ycbcr2rgb` و
`rgb2xyz` و `xyz2rgb` و `rgb2ntsc` و `ntsc2rgb` و
`rgb2lab`).

چهارده نام مستندِ نبوده در `ext_fuzz326.py` ساخته شد:
`imsplit` و `convmtx2` و `integralImage3` و `medfilt3` و
`imadjustn` و `imboxfilt3` و `imgaussfilt3` و
`imgradient3` و `imgradientxyz` و `imref3d` و
`getheight` و `ordfiltn` و `intlut` و `impixel`.
در `imgradientxyz` علامت `Gz` از وزن‌های مستند صفحه‌های
z گرفته شد: صفحهٔ z-1 مثبت و z+1 منفی است (محور z رو به
بیننده، وارون شمارهٔ صفحه)، و از این رو
`Gelevation = atan2(Gz, hypot(Gx,Gy))` است.

## شمار پیش و پس

| | عنصر | ناهمخوانی |
|---|---|---|
| پیش از `ext_fuzz326` | 787861 | 114918 |
| پس از آن | 787861 | 77142 |
| دلتا | — | 37776 |

دلتا دقیقاً عنصرهای چهارده نام تازه است؛ هیچ بخش پیشین
بدتر نشد. شمار توابع داخلی از 2894 به 2908 رسید.
از 180 بخش، 142 بخش پاک است و 38 بخش ناهمخوانی دارد که
همه زیر D1 تا D11 می‌نشینند. دو بخش ویژگی‌محورند نه
عنصری: `checkerboard_default` یک واحد در هر بذر، و
`strel_disk_n4/n8` وقتی n نادیده گرفته شود هر 121 عنصر
همسایگی را ناهمخوان می‌شمارند.

بخش‌های پاک، از جمله: `imfilter` در همهٔ لایی‌ها و
`'conv'` و `'full'` و RGB و لایی عددی، `filter2` و
`conv2`، `fspecial` با اندازهٔ فرد در همهٔ گونه‌ها،
ریخت‌شناسی باز/بسته/tophat/bothat و گشایش و فرسایش
دودویی و خاکستری، `bwlabel` با ترتیب ستونی و هر دو
اتصال، `regionprops` پایه، `imhist` و `graythresh` و
`entropy`، `imgradient` و `imgradientxy`، `imgaussfilt`
و `imsharpen` و `wiener2` و `medfilt2` فرد،
`imresize` صریح bilinear/bicubic/nearest با
`'Antialiasing'` صریح، `imrotate` مضرب ۹۰ و زاویهٔ
دلخواه nearest/bilinear و `'crop'`، `imtranslate`
صحیح و خطی، `imwarp` همانی و مقیاس و نمای `'same'`،
`imnoise` قطعیِ بی‌نویز و آماری، تبدیل‌های رنگ و
رفت‌وبرگشت Lab، `integralImage` و `integralBoxFilter`،
و دلتای PSF در `psf2otf` و `otf2psf` و هر سه واگردانی.

## نقص‌های ماندهٔ هسته

### D1 — کلاس‌های صحیح تصویر مقیاس و اشباع نمی‌شوند (1722 عنصر)

```matlab
im2double(uint8([0 128 255]))      % [0 128 255]، مستند [0 0.502 1]
imcomplement(uint8([0 128 255]))    % [1 -127 -254]، مستند [255 127 0]
imadd(uint8(200),uint8(100))       % 300، مستند 255 (اشباع)
rgb2gray(uint8(cat(3,255,0,0)))    % 76.2195، مستند uint8 برابر 76
stretchlim(uint8([0 128 255]),0)   % [0;255]، مستند [0;1]
```

`im2uint8` و `im2uint16` و `im2single` روی ورودی صحیح،
`imsubtract` و `immultiply` و `imadjust` و `imnoise`
روی uint8 نیز همین ریشه را دارند؛ `imabsdiff` و `imhist`
و `imdivide` روی uint8 درست‌اند.
اشاره به هماهنگ‌کننده: در لایهٔ تبدیل کلاس، ورودی صحیح را
نخست به بازهٔ مستند کلاسش مقیاس کن و خروجی حسابی را به
بازهٔ کلاس اشباع کن؛ راهنمای `im2double` تراز می‌گوید
کلاس صحیح تصویر ندارد، پس یا آن جمله برداشته شود یا این
رفتار مستند شود — اکنون هر دو با هم ناسازگارند.

### D2 — `edge` روی تصویر ثابت و نبود `'approxcanny'` (2844 عنصر)

```matlab
edge(ones(5),'prewitt')                 % همه true، مستند همه false
edge([0 0 1 1;0 0 1 1],'approxcanny')   % خطای روش ناشناخته
```

`'canny'` روی ثابت نیز درون را true می‌دهد؛ sobel و
roberts و log و zerocross روی ثابت پاک‌اند و مکان‌یابی
پله در canny درست است.
اشاره: وقتی بیشینهٔ گرادیان صفر است آستانهٔ خودکار باید
هیچ لبه‌ای ندهد (اکنون آستانهٔ صفر همه را می‌گیرد)؛
`'approxcanny'` روش مستند است و باید افزوده شود.

### D3 — مرکزیت `fspecial` با اندازهٔ زوج و سرهای بازهٔ unsharp (258 عنصر)

```matlab
fspecial('gaussian',[2 2],1)  % [[.1425 .235],[.235 .3875]]، مستند همه .25
fspecial('unsharp',0)         % خطا، مستند alpha در [0,1] بسته
```

`'log'` زوج نیز همان ریشه را دارد.
اشاره: مختصات هسته برای اندازهٔ زوج میان پیکسل‌ها مرکز
شود (`(1:n)-(n+1)/2`)، و بازهٔ alpha در unsharp بسته شود.

### D4 — فرم‌های مستند `strel` و نادیده‌گرفتن n در disk (1194 عنصر)

```matlab
strel('cube',3)              % خطای شکل ناشناخته
strel('sphere',2)            % خطای شکل ناشناخته
strel(ones(3))               % خطا؛ فرم ماتریس همسایگی مستند است
sum(getnhood(strel('disk',5,0))(:))  % 81
sum(getnhood(strel('disk',5,4))(:))  % 81؛ مستند تقریب تجزیه‌ای، متفاوت از دقیق
```

پیش‌فرض مستند disk مقدار n=4 است و n=8 نیز تقریب است؛
اکنون هر سه دقیقِ اقلیدسی‌اند.
اشاره: `'cube'` و `'sphere'` و فرم ماتریسی افزوده شوند و
تجزیهٔ disk برای n=4 و n=8 پیاده شود، یا دست‌کم n
بی‌صدا نادیده گرفته نشود.

### D5 — هسته‌های نام‌بردهٔ `imresize` و پیش‌فرض Antialiasing (38826 عنصر)

```matlab
imresize([1 2 3 4 5 6],0.5,'bilinear')  % [1.5 3.5 5.5]، مستند [1.75 3.5 5.25]
imresize([1 2;3 4],2,'lanczos3')        % خطا
```

`'box'` و `'triangle'` و `'linear'` و `'lanczos2'` و
`'lanczos3'` خطا می‌دهند؛ `'cubic'` هست و با مرجع Keys
می‌خواند. با `'Antialiasing',true` صریح، bilinear و
bicubic دقیق‌اند؛ پیش‌فرض مستند هنگام کوچک‌کردن روشن است
و اکنون خاموش است.
اشاره: پیش‌فرض Antialiasing هنگام کوچک‌کردن روشن شود
(برای nearest خاموش می‌ماند) و پنج نام هسته بر همان
ماشین وزن‌دهی موجود سوار شوند.

### D6 — روش پیش‌فرض و bicubic در `imrotate` (12228 عنصر)

```matlab
imrotate([1 2;3 4],30)            % مقادیر کسری؛ مستند پیش‌فرض nearest
imrotate([1 2;3 4],30,'bicubic')  % خطا؛ مستند سه روش
```

اشاره: پیش‌فرض nearest شود (اگر پیش‌فرض bilinear تصمیم
تراز است، در راهنما صریح شود، چون `imresize` چنین
تصریحی دارد و `imrotate` ندارد) و bicubic افزوده شود.

### D7 — روش جایگاهی و cubic در `imtranslate` (9570 عنصر)

```matlab
imtranslate([1 2;3 4],[1 0],'nearest')   % خطا؛ فرم مستند
imtranslate([1 2;3 4],[0.5 0],'cubic')   % خطا
```

فرم نام-مقدار `'Method','nearest'` کار می‌کند.
اشاره: آرگومان متنی جایگاهی سوم به‌مثابه روش پذیرفته شود
و cubic به نمونه‌بردار افزوده شود.

### D8 — نمای کامل `imwarp` انتقال را نادیده می‌گیرد (2829 عنصر)

```matlab
imwarp([1 2 3;4 5 6],affine2d([1 0 0;0 1 0;1 0 1]))
% همان ورودی 2x3؛ مستند نمای کامل 2x4 با ستون پرکنندهٔ چپ
```

با `'OutputView'` صریح و `'same'` انتقال درست است؛
همانی و مقیاس و چرخش ۹۰ درجه نیز درست‌اند.
اشاره: کران‌های نمای کامل از تبدیل گوشه‌های ورودی ساخته
شوند، نه از اندازهٔ ورودی.

### D9 — `medfilt2` با همسایگی زوج و فرم `'indexed'` (7656 عنصر)

```matlab
medfilt2([1 2;3 4],[2 2])       % خطا؛ مستند مجاز، میانه میانگین دو میانی
medfilt2([1 2;3 4],'indexed')   % خطای خام پایتون: could not convert string
```

اشاره: اندازهٔ زوج پذیرفته شود (لنگر و تعریف میانهٔ زوج
مستند است) و `'indexed'` یا پیاده شود یا `EvalError`
فارسی بدهد، نه نشت خطای خام.

### D10 — نبود `checkerboard()` پیش‌فرض (3 واحد ویژگی)

```matlab
checkerboard()  % خطا؛ مستند کاشی 10، شبکهٔ 8x8، خروجی 80x80، گوشهٔ بالا-چپ سفید
```

فرم‌های صریح درست‌اند.
اشاره: آرگومان‌ها پیش‌فرض مستند بگیرند.

### D11 — ورودی‌های نامعتبر پذیرفته یا با خطای خام (12 عنصر)

```matlab
strel('square',2)            % پذیرفته؛ مستند پهنای فرد
strel('disk',3,7)            % پذیرفته؛ مستند n یکی از 0 و 4 و 8
wiener2(ones(3),[3 3],-1)    % پذیرفته؛ نویز منفی نامعتبر
imboxfilt([1 2;3 4],2)       % خطای خام scipy دربارهٔ constant_values
```

اشاره: هر چهار در مرز تابع با `EvalError` فارسی رد شوند؛
90 مورد ورودی نامعتبر دیگر درست رد می‌شوند.

## قراردادهای نامطمئنِ کنارگذاشته

پیاده نشدند و در شمار نیامدند: الگوریتم دقیق `histeq` و
`adapthisteq` فراتر از توصیف هدف تخت (فقط یکنواختی و
بازه و بیشینه آزموده شد)، نمونه‌برداری نقشهٔ رنگ پیش‌فرض
`label2rgb` و کوانتش `rgb2ind`، عملیات جدول‌جست‌وجویی
`bwmorph` و `bwulterode`، مقیاس‌های پیش‌فرض
`graycomatrix` و `graycoprops`، هستهٔ دقیق `impyramid`،
جدول Shepp–Logan در `phantom`، `radon` و `iradon`،
ثبت و آشکارسازهای ویژگی، `regionprops3`، نمایش شیئی
`getsequence` و `integralKernel`، برابری‌های دقیق
`imrotate` در زاویه‌های گره‌خورده به نیم‌پیکسل و گسست
nearest در `imresize` هنگام تساوی دقیق، مقدار دقیق
آستانهٔ خودکار `edge` فراتر از مکان‌یابی پله و خالی‌بودن
تصویر ثابت، و جریان تصادفی دقیق `imnoise` (فقط فرم
بی‌نویز و ویژگی آماری آزموده شد). `im2int8` و
`im2int32` و `im2uint32` نام مستند MathWorks نیستند و
ساخته نشدند.

## آزمون‌ها

`test_fuzz326.py`: 21 آزمون، 10 سبز و 11
`expectedFailure` برای D1 تا D11، بی‌موفقیت نامنتظره.
