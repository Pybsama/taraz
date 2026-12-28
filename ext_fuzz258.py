"""Plan-2 step 258 (Lane 2): IMAGE family differential fuzz.

Inventory: 132 image-family names registered (of 2,767
builtins); 75 existing names fuzzed in fuzz258_scratch.py
(seeds 258258/2718/42) against scipy.ndimage (correlate,
median/rank filters, grey/binary morphology, label,
distance transform), closed-form MathWorks contracts
(fspecial kernels, Sobel/Prewitt/central gradients, Otsu on
the 256-bin [0,1] histogram, colour matrices, im2* scaling,
psf2otf FFT, wiener2 local statistics) and brute force
(bwdist metrics, imfill, imreconstruct, bwconvhull,
regionprops moments, bweuler).  Before this module:
1,998 mismatches / 21,260 cases, every one in classes
D1-D15 below.  Exact (0 mismatches) include imfilter
zero/replicate/circular/scalar padding and 'full'/'conv'
(2,700 cases), medfilt2/ordfilt2 all paddings (1,800),
imerode/imdilate binary+grayscale incl. even SEs (2,160),
imopen/imclose/imtophat/imbothat, bwdist 4 metrics (480),
bwperim/bweuler/bwconvhull/bwareaopen/imclearborder,
imgradientxy sobel/prewitt/central/intermediate (360),
graythresh/multithresh N=1/imbinarize (non-constant),
imadjust explicit (240), imresize nearest/bilinear to a
given size (750), imrotate loose multiples of 90 (450),
imtranslate/imcrop, colour conversions + roundtrips (900),
imnoise gaussian/salt&pepper/speckle moments, psf2otf,
strel shapes, stretchlim, entropy/psnr/immse/imquantize.
An ext_fuzz module cannot override an existing name (loader
raises; only ext_compat* may), so D2-D15 are catalogued for
the coordinator; D1's exact-contract subset is fixed here.

Defect classes (minimal repro, expected, actual):
D1. Fifty-nine documented image names undefined (59/59
    probes): checkerboard, phantom, membrane, corr2, mean2,
    std2, ssim, multissim, niqe, brisque, piqe, bwmorph,
    bwpack, bwunpack, bwhitmiss, bwtraceboundary, poly2mask,
    roipoly, rgb2lin, lin2rgb, lab2double, ind2ind, qtdecomp,
    qtgetblk, qtsetblk, radon, iradon, fanbeam, ifanbeam,
    imfindlines, graydist, graydiffweight, imsegkmeans,
    superpixels, activecontour, imfuse, imtile, montage,
    imshowpair, imshow, imagesc, imfinfo, impixel, improfile,
    imcontour, getrect, imref3d, regionprops3, imresize3,
    imrotate3, imgaussfilt3, medfilt3, normxcorr2, deconvblind,
    illuminant, chromadapt, grayconnected, imregister,
    imregtform.  FIXED HERE (12): checkerboard, corr2, mean2,
    std2, ssim, bwhitmiss, poly2mask, rgb2lin, lin2rgb,
    ind2ind, graydiffweight, normxcorr2, membrane is NOT
    fixed (eigenfunction series, no exact short contract);
    the other 47 stay catalogued (display/interactive,
    3-D, registration, radon, no-reference quality metrics).
D2. bwboundaries tracing loops on thin/border objects
    (116/120): BW=[1 1 0 1;1 0 0 0;0 0 1 1] third boundary is
    33 points alternating [3 3]/[3 4] for a 2-pixel object;
    expected the 2 boundary pixels, no repeats.  Catalogue.
D3. bwlabel label order is row-major, MathWorks scans
    column-major (159/240): bwlabel([0 0 1;1 0 0]) labels the
    (1,3) object 1 and (2,1) object 2; expected (2,1)=1,
    (1,3)=2.  Component partition and count are exact.
    Catalogue (also moves regionprops/bwconncomp order).
D4. imhist bins span the data range, not [0,1] (49/75):
    imhist(reshape(0.1:0.1:0.9,3,3)) centres run
    0.1016..0.8984; MathWorks double-image bins are fixed on
    [0,1] (centres approx 0..1).  Help text documents the
    deviation.  Binning is also inconsistent inside the
    family: entropyfilt bins by round(v*255) while
    entropy/imhist/graythresh bin by floor(v*256) (5/72):
    for A=[.041 .0165 .8133;.5436 .935 .8158;.5436 .935
    .8158], entropy(A)=2.197 but entropyfilt centre=2.503.
    Catalogue.
D5. fspecial('disk',r) is binary (12/12): disk(2) is 13
    pixels of 1/13; MathWorks weights are proportional to
    pixel area inside the circle, boundary weights strictly
    fractional.  fspecial('motion',len,theta) errors
    "unknown kernel" (6/6).  Catalogue.
D6. histeq preserves the input range (13/75):
    histeq(reshape(0.1:0.1:0.9,3,3)) returns the input
    unchanged (range 0.1..0.9); MathWorks double output is
    in [0,1] with the top level near 1.  Help documents it.
    Catalogue.
D7. imadjust default clips to the input range (6/9):
    imadjust(reshape(0.1:0.1:0.9,3,3)) endpoints stay
    0.1/0.9; MathWorks maps stretchlim [0.1,0.9] onto
    [0,1], endpoints 0/1.  Explicit-range form is exact.
    Catalogue.
D8. Documented forms missing (each 3/3 or 6/6 probes):
    imbinarize(I,'adaptive'), imgradient(I,'intermediate'),
    imgradientxy(I,'roberts') and ('centraldiff') [Taraz
    spells it 'central'], edge(I,'approxcanny'),
    imnoise(I,'localvar',V), imresize(I,2,'bicubic') [the
    MathWorks default method; Taraz default is bilinear,
    documented], imresize name-values ('Antialiasing'),
    imgaussfilt(I) [MathWorks sigma default 0.5].
    Catalogue.
D9. imdivide by zero gives 0 (3/3): imdivide([1 -1 0],
    [0 0 0]) = [0 0 0]; MathWorks double division gives
    [Inf -Inf NaN].  Help documents the deviation.
    Catalogue.
D10. imfilter 'symmetric' padding repeats the edge pixel
    (535/3,240 correlation and the same 535 in 'conv'
    form), while medfilt2/imboxfilt/imgaussfilt/wiener2
    'symmetric' mirror without repeating: imfilter(A,
    ones(3)/9,'symmetric')(1,1) = 2 for A=reshape(0:24,5,5)'
    (repeat-edge) vs imboxfilt symmetric 4 (mirror).
    MathWorks symmetric padding mirror-reflects across the
    border (no repeat), so imfilter is the outlier.
    imfilter also rejects NaN input (3/3) where MathWorks
    propagates it.  Catalogue.
D11. imresize scale output size rounds half-to-even
    (48/225): imresize(ones(1,5),0.5,'nearest') is 1x2,
    imresize(ones(3),1.5) is 4x4; MathWorks size is
    ceil(scale*size): 1x3 and 5x5.  Catalogue.
D12. imrotate 'crop' centre is wrong when the rotated size
    parity differs (30/450, all non-square/even shapes):
    imrotate([0 1 2;3 4 5],90,'nearest','crop') =
    [2 2 0;0 0 0]; centre crop of the loose rotation
    [2 5;1 4;0 3] is [0 2 5;0 1 4] up to the half-pixel
    convention, never a duplicated column plus zeros.
    Loose form is exact.  Catalogue.
D13. Threshold tie/histogram inconsistencies: otsuthresh
    returns the first maximiser, graythresh averages the
    plateau (83/83): otsuthresh(hist of [0 0 1 1]) = 0,
    graythresh = 127/255; MathWorks graythresh is defined
    through otsuthresh(imhist(I)), so they must agree
    (~0.498).  multithresh N>=2 thresholds are computed on
    a min-max histogram (45/45): 6x6 uniform image,
    multithresh(I,2) is 7-9 bins above the exact 2-level
    Otsu optimum on the [0,1] histogram; N=1 is exact.
    Catalogue.
D14. regionprops: PixelIdxList is row-major unsorted
    (75/75 cases have at least one field off), Perimeter
    counts pixel edges (1x1 -> 4, 2x2 -> 8; MathWorks
    boundary-centre path: 0 and 4), Major/MinorAxisLength
    add the 1/12 pixel-square term (single pixel 1.1547;
    MathWorks point-moment value 0; 2x2 square 2.309 vs 2).
    Area/Centroid/BoundingBox/Extent/EquivDiameter exact.
    Fifteen documented properties error as unknown
    (PixelList, ConvexArea, FilledArea, EulerNumber,
    Extrema, ConvexHull, ConvexImage, FilledImage, Image,
    SubarrayIdx, WeightedCentroid, MeanIntensity,
    MaxIntensity, MinIntensity, PixelValues; 45/48).
    Catalogue.
D15. wiener2 explicit neighbourhood size is broken
    (18/24, and 18/18 with explicit noise): wiener2(A,[3 3])
    and wiener2(A,[5 5]) return the same wrong result
    (noise estimate 0.25 for A=reshape(0:24,5,5)' where the
    default form correctly gives 12.711 and the exact
    local-statistics filter).  Default wiener2(I) is exact.
    Catalogue.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]

    def arr(name, v):
        if H["text_of"](v) is not None:
            raise EvalError(f"{name}: ورودی عددی می‌خواهد، نه رشته")
        try:
            A = H["as_array"](v)
        except EvalError:
            raise EvalError(f"{name}: ورودی عددی می‌خواهد") from None
        A = np.asarray(A, dtype=float)
        if A.ndim not in (2, 3):
            raise EvalError(f"{name}: تصویر دوبعدی یا رنگی می‌خواهد")
        return A

    def scalar(name, v, what):
        x = float(H["scalar"](v))
        if not np.isfinite(x):
            raise EvalError(f"{name}: {what} باید متناهی باشد")
        return x

    def num(x):
        return np.array([[float(x)]])

    # ---------------------------------------------------------- checkerboard
    def checkerboard(it, a):
        if not 1 <= len(a) <= 3:
            raise EvalError("checkerboard: I = checkerboard(n, p, q)")
        n = scalar("checkerboard", a[0], "n")
        if n != int(n) or n < 1:
            raise EvalError("checkerboard: n عدد صحیح مثبت است")
        n = int(n)
        p = q = 8
        if len(a) >= 2:
            p = scalar("checkerboard", a[1], "p")
            if p != int(p) or p < 1:
                raise EvalError("checkerboard: p عدد صحیح مثبت است")
            p = int(p)
        if len(a) == 3:
            q = scalar("checkerboard", a[2], "q")
            if q != int(q) or q < 1:
                raise EvalError("checkerboard: q عدد صحیح مثبت است")
            q = int(q)
        rows = (np.arange(p * n) // n) % 2
        cols = (np.arange(q * n) // n) % 2
        return (rows[:, None] == cols[None, :]).astype(float)

    # ---------------------------------------------------------- mean2/std2/corr2
    def mean2(it, a):
        if len(a) != 1:
            raise EvalError("mean2: m = mean2(A)")
        return num(np.mean(arr("mean2", a[0])))

    def std2(it, a):
        if len(a) != 1:
            raise EvalError("std2: s = std2(A)")
        A = arr("std2", a[0])
        return num(np.std(A, ddof=1) if A.size > 1 else 0.0)

    def corr2(it, a):
        if len(a) != 2:
            raise EvalError("corr2: r = corr2(A, B)")
        A = arr("corr2", a[0])
        B = arr("corr2", a[1])
        if A.shape != B.shape:
            raise EvalError("corr2: A و B هم‌اندازه‌اند")
        x = A.ravel() - A.mean()
        y = B.ravel() - B.mean()
        den = math.sqrt(float(x @ x) * float(y @ y))
        return num(float(x @ y) / den if den else float("nan"))

    # ---------------------------------------------------------- ssim
    def ssim(it, a):
        if len(a) != 2:
            raise EvalError("ssim: [ssimval, ssimmap] = ssim(A, ref)")
        A = arr("ssim", a[0])
        B = arr("ssim", a[1])
        if A.shape != B.shape or A.ndim != 2:
            raise EvalError("ssim: دو تصویر خاکستری هم‌اندازه می‌خواهد")
        # Wang et al. / MathWorks defaults: 11x11 Gaussian
        # window sigma 1.5, K = [0.01 0.03], dynamic range 1
        # for double images; local statistics by correlation
        # with replicate padding so the map is full-size.
        x = np.arange(11) - 5
        k = np.exp(-x ** 2 / (2 * 1.5 ** 2))
        k /= k.sum()

        def blur(M):
            P = np.pad(M, ((5, 5), (0, 0)), mode="edge")
            tmp = np.stack([np.convolve(P[:, j], k, mode="valid")
                            for j in range(M.shape[1])], axis=1)
            P = np.pad(tmp, ((0, 0), (5, 5)), mode="edge")
            return np.stack([np.convolve(P[i, :], k, mode="valid")
                             for i in range(M.shape[0])], axis=0)

        mu_a, mu_b = blur(A), blur(B)
        var_a = np.maximum(blur(A * A) - mu_a ** 2, 0)
        var_b = np.maximum(blur(B * B) - mu_b ** 2, 0)
        cov = blur(A * B) - mu_a * mu_b
        c1, c2 = 0.01 ** 2, 0.03 ** 2
        smap = ((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / \
            ((mu_a ** 2 + mu_b ** 2 + c1) * (var_a + var_b + c2))
        return multi_out(it, [num(smap.mean()), smap])

    # ---------------------------------------------------------- bwhitmiss
    def erode_flat(BW, se):
        # flat erosion with imerode border convention:
        # outside counts as matching (binary erosion pads 1)
        ar = (se.shape[0] - 1) // 2 if se.shape[0] % 2 \
            else se.shape[0] // 2 - 1
        ac = (se.shape[1] - 1) // 2 if se.shape[1] % 2 \
            else se.shape[1] // 2 - 1
        P = np.pad(BW, ((ar, se.shape[0] - 1 - ar),
                        (ac, se.shape[1] - 1 - ac)),
                   constant_values=True)
        out = np.ones(BW.shape, bool)
        for u in range(se.shape[0]):
            for v in range(se.shape[1]):
                if se[u, v]:
                    out &= P[u:u + BW.shape[0], v:v + BW.shape[1]]
        return out

    def bwhitmiss(it, a):
        if len(a) not in (2, 3):
            raise EvalError(
                "bwhitmiss: BW2 = bwhitmiss(BW, SE1, SE2)")
        BW = arr("bwhitmiss", a[0]) != 0
        if BW.ndim != 2:
            raise EvalError("bwhitmiss: BW دوبعدی است")
        if len(a) == 2:
            # interval SE: 1 = foreground, -1 = background,
            # 0 = don't care
            se = arr("bwhitmiss", a[1])
            return (erode_flat(BW, se == 1)
                    & erode_flat(~BW, se == -1))
        se1 = arr("bwhitmiss", a[1]) != 0
        se2 = arr("bwhitmiss", a[2]) != 0
        return erode_flat(BW, se1) & erode_flat(~BW, se2)

    # ---------------------------------------------------------- poly2mask
    def poly2mask(it, a):
        if len(a) != 4:
            raise EvalError(
                "poly2mask: BW = poly2mask(x, y, m, n)")
        x = np.asarray(H["as_array"](a[0]), float).ravel()
        y = np.asarray(H["as_array"](a[1]), float).ravel()
        m = scalar("poly2mask", a[2], "m")
        n = scalar("poly2mask", a[3], "n")
        if x.size != y.size or x.size < 3 or m != int(m) \
                or n != int(n) or m < 1 or n < 1:
            raise EvalError("poly2mask: x و y هم‌طول و m و n مثبت‌اند")
        m, n = int(m), int(n)
        # pixel (i, j) centre at (x=j+1, y=i+1); even-odd rule,
        # boundary centres count as inside
        yy, xx = np.mgrid[1:m + 1, 1:n + 1]
        inside = np.zeros((m, n), bool)
        on = np.zeros((m, n), bool)
        for k in range(x.size):
            x1, y1 = x[k], y[k]
            x2, y2 = x[(k + 1) % x.size], y[(k + 1) % x.size]
            # on-segment (collinear and between)
            cross = (xx - x1) * (y2 - y1) - (yy - y1) * (x2 - x1)
            on |= (np.abs(cross) < 1e-12) \
                & (xx >= min(x1, x2) - 1e-12) \
                & (xx <= max(x1, x2) + 1e-12) \
                & (yy >= min(y1, y2) - 1e-12) \
                & (yy <= max(y1, y2) + 1e-12)
            if y1 == y2:
                continue
            crosses = ((y1 > yy) != (y2 > yy)) & \
                (xx < (x2 - x1) * (yy - y1) / (y2 - y1) + x1)
            inside ^= crosses
        return inside | on

    # ---------------------------------------------------------- rgb2lin/lin2rgb
    def rgb2lin(it, a):
        if len(a) != 1:
            raise EvalError("rgb2lin: lin = rgb2lin(RGB)")
        A = arr("rgb2lin", a[0])
        return np.where(A <= 0.04045, A / 12.92,
                        ((A + 0.055) / 1.055) ** 2.4)

    def lin2rgb(it, a):
        if len(a) != 1:
            raise EvalError("lin2rgb: RGB = lin2rgb(lin)")
        A = arr("lin2rgb", a[0])
        return np.where(A <= 0.0031308, A * 12.92,
                        1.055 * np.power(np.maximum(A, 0), 1 / 2.4)
                        - 0.055)

    # ---------------------------------------------------------- ind2ind
    def ind2ind(it, a):
        if len(a) != 3:
            raise EvalError(
                "ind2ind: X2 = ind2ind(X, map1, map2)")
        X = arr("ind2ind", a[0])
        map1 = arr("ind2ind", a[1])
        map2 = arr("ind2ind", a[2])
        if map1.ndim != 2 or map1.shape[1] != 3 \
                or map2.ndim != 2 or map2.shape[1] != 3:
            raise EvalError("ind2ind: نقشه‌ها m در 3 اند")
        idx = np.clip(np.round(X).astype(int), 0, len(map1) - 1)
        colours = map1[idx]
        # nearest colour in map2 (Euclidean in RGB)
        d = ((colours[..., None, :] - map2) ** 2).sum(-1)
        return np.argmin(d, axis=-1).astype(float)

    # ---------------------------------------------------------- graydiffweight
    def graydiffweight(it, a):
        if not 2 <= len(a) <= 3:
            raise EvalError(
                "graydiffweight: W = graydiffweight(I, mask, method)")
        I = arr("graydiffweight", a[0])
        mask = arr("graydiffweight", a[1]) != 0
        if I.shape != mask.shape or I.ndim != 2:
            raise EvalError("graydiffweight: I و mask هم‌اندازه‌اند")
        method = "euclidean"
        if len(a) == 3:
            method = H["text_of"](a[2])
            if method is None:
                raise EvalError("graydiffweight: method رشته است")
            method = method.strip().lower()
        seed = I[mask]
        if seed.size == 0:
            raise EvalError("graydiffweight: mask تهی است")
        if method == "euclidean":
            # distance in intensity to the seed mean, scaled
            # to [0,1] by the image range (MathWorks form)
            mu = seed.mean()
            rng = I.max() - I.min()
            W = np.abs(I - mu) / rng if rng else np.zeros_like(I)
        elif method == "squared":
            mu = seed.mean()
            W = (I - mu) ** 2
            if W.max():
                W = W / W.max()
        elif method == "log":
            # -log of a Gaussian pdf fitted to the seeds,
            # normalised to [0,1]
            mu, var = seed.mean(), seed.var()
            var = max(var, 1e-12)
            W = 0.5 * (I - mu) ** 2 / var
            W = W / W.max() if W.max() else W
        else:
            raise EvalError(
                "graydiffweight: method یکی از 'euclidean' و "
                "'squared' و 'log' است")
        return np.clip(W, 0, 1)

    # ---------------------------------------------------------- normxcorr2
    def normxcorr2(it, a):
        if len(a) != 2:
            raise EvalError("normxcorr2: C = normxcorr2(template, A)")
        T = arr("normxcorr2", a[0])
        A = arr("normxcorr2", a[1])
        if T.ndim != 2 or A.ndim != 2:
            raise EvalError("normxcorr2: قالب و تصویر خاکستری‌اند")
        # C size: size(A) + size(T) - 1; C(i,j) is the Pearson
        # correlation of T with the A window whose top-left is
        # (i - size(T,1) + 1, j - size(T,2) + 1) in 1-based
        # terms, zero-padded outside A (MathWorks convention,
        # peak at the template's top-left offset + size(T)-1).
        th, tw = T.shape
        ah, aw = A.shape
        P = np.pad(A, ((th - 1, th - 1), (tw - 1, tw - 1)))
        t = T - T.mean()
        t_norm = math.sqrt(float((t * t).sum()))
        C = np.zeros((ah + th - 1, aw + tw - 1))
        for i in range(C.shape[0]):
            for j in range(C.shape[1]):
                W = P[i:i + th, j:j + tw]
                w = W - W.mean()
                den = t_norm * math.sqrt(float((w * w).sum()))
                C[i, j] = float((t * w).sum()) / den if den else 0.0
        return C

    cat = "پردازش تصویر"
    return {
        "checkerboard": (checkerboard,
                         "I = checkerboard(n, p, q)\n"
                         "صفحهٔ شطرنجی: p سطر و q ستون مربع n در n "
                         "(پیش‌فرض 8 در 8 مربع)، مربع بالا-چپ سفید "
                         "(1) و بقیه یک‌درمیان 0 و 1.\n"
                         "مثال: I = checkerboard(2, 2, 2)",
                         (-1, 1), cat),
        "mean2": (mean2,
                  "m = mean2(A)\nمیانگین همهٔ عنصرهای تصویر.\n"
                  "مثال: m = mean2([1 2; 3 4])",
                  (1, 1), cat),
        "std2": (std2,
                 "s = std2(A)\nانحراف معیار همهٔ عنصرهای تصویر "
                 "با نرمال‌سازی N-1.\n"
                 "مثال: s = std2([1 2; 3 4])",
                 (1, 1), cat),
        "corr2": (corr2,
                  "r = corr2(A, B)\nضریب همبستگی پیرسون دو تصویر "
                  "هم‌اندازه؛ 1 یعنی یکسان تا مقیاس و جابه‌جایی.\n"
                  "مثال: r = corr2([1 2; 3 4], [2 4; 6 8])",
                  (2, 1), cat),
        "ssim": (ssim,
                 "[ssimval, ssimmap] = ssim(A, ref)\n"
                 "شباهت ساختاری دو تصویر خاکستری: پنجرهٔ گاوسی "
                 "11 در 11 با sigma برابر 1.5 و K برابر "
                 "[0.01 0.03] و دامنهٔ پویای 1؛ ssimval میانگین "
                 "نقشه است و 1 یعنی یکسان.\n"
                 "مثال: v = ssim(ones(16), ones(16))",
                 (2, 2), cat),
        "bwhitmiss": (bwhitmiss,
                      "BW2 = bwhitmiss(BW, SE1, SE2)\n"
                      "تبدیل hit-or-miss: پیکسلی می‌ماند که SE1 در "
                      "پیش‌زمینه و SE2 در پس‌زمینه جا شود؛ با یک "
                      "عنصر بازه‌ای، 1 پیش‌زمینه و -1 پس‌زمینه و "
                      "0 بی‌تفاوت است.\n"
                      "مثال: BW2 = bwhitmiss([0 0 0; 0 1 0; 0 0 0], "
                      "[-1 -1 -1; -1 1 -1; -1 -1 -1])",
                      (-1, 1), cat),
        "poly2mask": (poly2mask,
                      "BW = poly2mask(x, y, m, n)\n"
                      "نقاب چندضلعی: پیکسل‌هایی از تصویر m در n که "
                      "مرکزشان (ستون x و سطر y) درون چندضلعی "
                      "(x,y) است؛ مرز هم درون شمرده می‌شود.\n"
                      "مثال: BW = poly2mask([1 3 3 1], [1 1 3 3], 3, 3)",
                      (4, 1), cat),
        "rgb2lin": (rgb2lin,
                    "lin = rgb2lin(RGB)\n"
                    "تبدیل sRGB به خطی: زیر 0.04045 تقسیم بر "
                    "12.92 و بالای آن توان 2.4.\n"
                    "مثال: lin = rgb2lin([0.5 0.5 0.5])",
                    (1, 1), cat),
        "lin2rgb": (lin2rgb,
                    "RGB = lin2rgb(lin)\n"
                    "تبدیل خطی به sRGB، وارون rgb2lin.\n"
                    "مثال: RGB = lin2rgb([0.2 0.2 0.2])",
                    (1, 1), cat),
        "ind2ind": (ind2ind,
                    "X2 = ind2ind(X, map1, map2)\n"
                    "تبدیل تصویر شاخصی از نقشهٔ map1 به map2: هر "
                    "رنگ با نزدیک‌ترین رنگ map2 جایگزین و اندیس "
                    "صفرمبنای آن برگردانده می‌شود.\n"
                    "مثال: X2 = ind2ind([0 1], [1 0 0; 0 1 0], "
                    "[0 1 0; 1 0 0])",
                    (3, 1), cat),
        "graydiffweight": (graydiffweight,
                           "W = graydiffweight(I, mask, method)\n"
                           "وزن تفاوت شدت از ناحیهٔ بذر mask در "
                           "[0,1]: method برابر 'euclidean' "
                           "پیش‌فرض یا 'squared' یا 'log'؛ صفر یعنی "
                           "هم‌جنس بذر. برای graydist و بخش‌بندی "
                           "ژئودزیک.\n"
                           "مثال: W = graydiffweight([0 0.5 1], "
                           "[1 0 0] > 0)",
                           (-1, 1), cat),
        "normxcorr2": (normxcorr2,
                       "C = normxcorr2(template, A)\n"
                       "همبستگی متقابل نرمال‌شدهٔ قالب با تصویر: "
                       "اندازهٔ C برابر size(A)+size(template)-1 "
                       "و قلهٔ 1 جای قالب را نشان می‌دهد "
                       "(گوشهٔ بالا-چپ قالب در قله منهای "
                       "size(template)+1).\n"
                       "مثال: C = normxcorr2([1 0; 0 1], "
                       "[0 0 0; 0 1 0; 0 0 1])",
                       (2, 1), cat),
    }
