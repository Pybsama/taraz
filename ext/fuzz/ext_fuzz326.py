"""گام ۳۲۶ — همراهان مستندِ پردازش تصویر که در هسته نبودند.

شاهد (fuzz326_scratch.py، سه بذر 326326 و 2718 و 42): 787861
عنصر؛ پیش از این ماژول 114918 ناهمخوانی، پس از آن 77142؛
دلتا 37776 دقیقاً عنصرهای چهارده نام تازه است و هیچ بخش
پیشین بدتر نشد. مرجع‌ها: scipy.ndimage و فرمول‌های بسته و
قرارداد مستند MathWorks.

نام‌های تازه (۱۴): imsplit و convmtx2 و integralImage3 و
medfilt3 و imadjustn و imboxfilt3 و imgaussfilt3 و
imgradient3 و imgradientxyz و imref3d و getheight و
ordfiltn و intlut و impixel.

نقص‌های هسته که ماندند در fuzz326-fa.md فهرست‌اند (D1..D11):
کلاس‌های صحیح تصویر مقیاس/اشباع نمی‌شوند، edge روی تصویر
ثابت و نبود approxcanny، مرکزیت fspecial با اندازهٔ زوج،
strel('cube'/'sphere'/ماتریس همسایگی) و نادیده‌گرفتن n در
disk، هسته‌های نام‌بردهٔ imresize و پیش‌فرض Antialiasing و
روش پیش‌فرض imrotate و نبود bicubic در آن، روش جایگاهی و
cubic در imtranslate، نادیده‌گرفتن انتقال در نمای کامل
imwarp، medfilt2 با همسایگی زوج و فرم indexed، نبود
checkerboard() پیش‌فرض، و چند ورودی نامعتبر که پذیرفته می‌شوند یا خطای خام نشت می‌دهند.
"""

import numpy as np
from scipy import ndimage as _ndi


def register(H):
    EvalError = H['EvalError']
    text_of = H['text_of']
    multi_out = H['multi_out']
    StructArray = H['StructArray']

    def arr(x, name, ndmin=2):
        a = np.asarray(x, dtype=float)
        if a.ndim < ndmin:
            a = a.reshape(a.shape + (1,) * (ndmin - a.ndim))
        return a

    def vec(x, name, n=None):
        a = np.asarray(x, dtype=float).ravel()
        if n is not None and a.size != n:
            raise EvalError(f"{name}: بردار {n}تایی می‌خواهد")
        return a

    def odd_size(x, name, nd):
        a = vec(x, name)
        if a.size == 1:
            a = np.repeat(a, nd)
        if a.size != nd or np.any(a < 1) or np.any(a != np.round(a)) \
                or np.any(a.astype(int) % 2 == 0):
            raise EvalError(
                f"{name}: اندازه باید {nd} عدد صحیح مثبت فرد باشد")
        return tuple(int(v) for v in a)

    def name_values(args, name):
        if len(args) % 2:
            raise EvalError(f"{name}: جفت نام-مقدار می‌خواهد")
        out = {}
        for i in range(0, len(args), 2):
            out[text_of(args[i]).lower()] = args[i + 1]
        return out

    # ---------------------------------------------------------- imsplit
    def b_imsplit(it, args):
        if len(args) != 1:
            raise EvalError("imsplit: یک آرگومان می‌خواهد")
        a = arr(args[0], 'imsplit')
        if a.ndim < 3:
            return multi_out(it, [a])
        return multi_out(it, [a[:, :, k] for k in range(a.shape[2])])

    # ---------------------------------------------------------- convmtx2
    def b_convmtx2(it, args):
        if len(args) != 3:
            raise EvalError("convmtx2: convmtx2(H,m,n) می‌خواهد")
        h = arr(args[0], 'convmtx2')
        m = vec(args[1], 'convmtx2', 1)[0]
        n = vec(args[2], 'convmtx2', 1)[0]
        if m < 1 or n < 1 or m != int(m) or n != int(n):
            raise EvalError("convmtx2: m و n صحیح مثبت‌اند")
        m, n = int(m), int(n)
        mh, nh = h.shape[:2]
        om, on = m + mh - 1, n + nh - 1
        T = np.zeros((om * on, m * n))
        for j in range(n):
            for i in range(m):
                col = j * m + i
                for v in range(nh):
                    for u in range(mh):
                        T[(j + v) * om + (i + u), col] += h[u, v]
        return T

    # ---------------------------------------------------- integralImage3
    def b_integral_image3(it, args):
        if len(args) != 1:
            raise EvalError("integralImage3: یک آرگومان می‌خواهد")
        a = arr(args[0], 'integralImage3', ndmin=3)
        if a.ndim != 3:
            raise EvalError("integralImage3: حجم سه‌بعدی می‌خواهد")
        J = np.zeros(tuple(s + 1 for s in a.shape))
        J[1:, 1:, 1:] = np.cumsum(np.cumsum(
            np.cumsum(a, axis=0), axis=1), axis=2)
        return J

    # ---------------------------------------------------------- medfilt3
    def b_medfilt3(it, args):
        if not 1 <= len(args) <= 3:
            raise EvalError("medfilt3: medfilt3(V,[m n p],padopt)")
        a = arr(args[0], 'medfilt3', ndmin=3)
        size = (3, 3, 3)
        mode = 'mirror'
        rest = list(args[1:])
        if rest and not isinstance(rest[0], str):
            size = odd_size(rest.pop(0), 'medfilt3', 3)
        if rest:
            pad = text_of(rest.pop(0)).lower()
            modes = {'symmetric': 'mirror', 'replicate': 'nearest',
                     'zeros': 'constant'}
            if pad not in modes:
                raise EvalError(f"medfilt3: padopt ناشناخته '{pad}'")
            mode = modes[pad]
        if rest:
            raise EvalError("medfilt3: آرگومان اضافی")
        return _ndi.median_filter(a, size=size, mode=mode)

    # --------------------------------------------------------- imadjustn
    def _stretch_limits(a):
        v = np.sort(a.ravel())
        if v.size == 0:
            return 0.0, 1.0
        lo = v[min(v.size - 1, int(np.floor(0.01 * v.size)))]
        hi = v[max(0, v.size - 1 - int(np.floor(0.01 * v.size)))]
        return float(lo), float(hi)

    def b_imadjustn(it, args):
        if not 1 <= len(args) <= 4:
            raise EvalError(
                "imadjustn: imadjustn(I,lowhigh,botTop,gamma)")
        a = arr(args[0], 'imadjustn')
        lowhigh = None
        bottop = (0.0, 1.0)
        gamma = 1.0
        if len(args) >= 2 and np.asarray(args[1], float).size:
            lh = np.asarray(args[1], dtype=float)
            if lh.shape not in ((2,), (1, 2), (2, 1), (2, 3)):
                raise EvalError("imadjustn: lowhigh باید ۲تایی باشد")
            lowhigh = lh.reshape(2, -1)
        if len(args) >= 3 and np.asarray(args[2], float).size:
            bt = vec(args[2], 'imadjustn', 2)
            bottop = (float(bt[0]), float(bt[1]))
        if len(args) >= 4:
            gamma = float(vec(args[3], 'imadjustn', 1)[0])
            if gamma <= 0:
                raise EvalError("imadjustn: gamma مثبت است")
        lo_out, hi_out = bottop

        def adjust(plane, lo, hi):
            if hi == lo:
                t = np.where(plane > lo, 1.0, 0.0)
            else:
                t = np.clip((plane - lo) / (hi - lo), 0.0, 1.0)
            return lo_out + (hi_out - lo_out) * t ** gamma

        if lowhigh is not None and lowhigh.shape[1] == 3 \
                and a.ndim == 3 and a.shape[2] == 3:
            return np.stack([adjust(a[:, :, k], lowhigh[0, k],
                                     lowhigh[1, k])
                             for k in range(3)], axis=2)
        if lowhigh is None:
            lo, hi = _stretch_limits(a)
        else:
            lo, hi = float(lowhigh[0, 0]), float(lowhigh[1, 0])
        return adjust(a, lo, hi)

    # --------------------------------------------------------- imboxfilt3
    def _pad_mode(pad, name):
        if isinstance(pad, (int, float)) or \
                (isinstance(pad, np.ndarray) and pad.size == 1
                 and pad.dtype != object):
            return 'constant', float(np.asarray(pad, float).ravel()[0])
        p = text_of(pad).lower()
        modes = {'replicate': 'nearest', 'circular': 'wrap',
                 'symmetric': 'mirror'}
        if p not in modes:
            raise EvalError(f"{name}: Padding ناشناخته '{p}'")
        return modes[p], 0.0

    def b_imboxfilt3(it, args):
        if not args:
            raise EvalError("imboxfilt3: حجم می‌خواهد")
        a = arr(args[0], 'imboxfilt3', ndmin=3)
        size = (3, 3, 3)
        rest = list(args[1:])
        if rest and not isinstance(rest[0], str):
            size = odd_size(rest.pop(0), 'imboxfilt3', 3)
        kv = name_values(rest, 'imboxfilt3')
        mode, cval = 'nearest', 0.0
        norm = None
        for k, v in kv.items():
            if k == 'padding':
                mode, cval = _pad_mode(v, 'imboxfilt3')
            elif k == 'normalizationfactor':
                norm = float(vec(v, 'imboxfilt3', 1)[0])
            else:
                raise EvalError(f"imboxfilt3: گزینهٔ ناشناخته '{k}'")
        out = _ndi.uniform_filter(a, size=size, mode=mode,
                                  cval=cval)
        if norm is not None:
            out = out * (norm * float(np.prod(size)))
        return out

    # ------------------------------------------------------- imgaussfilt3
    def b_imgaussfilt3(it, args):
        if not args:
            raise EvalError("imgaussfilt3: حجم می‌خواهد")
        a = arr(args[0], 'imgaussfilt3', ndmin=3)
        sigma = np.array([0.5, 0.5, 0.5])
        rest = list(args[1:])
        if rest and not isinstance(rest[0], str):
            s = vec(rest.pop(0), 'imgaussfilt3')
            if s.size == 1:
                s = np.repeat(s, 3)
            if s.size != 3 or np.any(s <= 0):
                raise EvalError("imgaussfilt3: sigma مثبت است")
            sigma = s
        kv = name_values(rest, 'imgaussfilt3')
        mode, cval = 'nearest', 0.0
        fsize = None
        for k, v in kv.items():
            if k == 'padding':
                mode, cval = _pad_mode(v, 'imgaussfilt3')
            elif k == 'filtersize':
                fsize = odd_size(v, 'imgaussfilt3', 3)
            else:
                raise EvalError(f"imgaussfilt3: گزینهٔ ناشناخته '{k}'")
        out = a
        for ax in range(3):
            if fsize is None:
                half = int(np.ceil(2 * sigma[ax]))
            else:
                half = fsize[ax] // 2
            x = np.arange(-half, half + 1, dtype=float)
            k = np.exp(-(x ** 2) / (2 * sigma[ax] ** 2))
            k = k / k.sum()
            out = _ndi.convolve1d(out, k, axis=ax, mode=mode,
                                  cval=cval)
        return out

    # ---------------------------------------------- imgradientxyz / 3
    def _grad3(a, method):
        m = method.lower()
        if m == 'sobel':
            smooth = np.array([1., 3., 1.])
            deriv = np.array([-1., 0., 1.])
        elif m == 'prewitt':
            smooth = np.array([1., 1., 1.])
            deriv = np.array([-1., 0., 1.])
        elif m in ('centraldifference', 'central'):
            smooth = None
            deriv = np.array([-0.5, 0., 0.5])
        elif m in ('intermediatedifference', 'intermediate'):
            smooth = None
            deriv = np.array([0., -1., 1.])  # forward difference
        else:
            raise EvalError(f"imgradientxyz: روش ناشناخته '{method}'")

        def along(axis):
            out = a
            for ax in range(3):
                if ax == axis:
                    # correlation: flip kernel for convolve1d
                    out = _ndi.convolve1d(out, deriv[::-1], axis=ax,
                                          mode='nearest')
                elif smooth is not None:
                    out = _ndi.convolve1d(out, smooth, axis=ax,
                                          mode='nearest')
            return out

        gx, gy = along(1), along(0)
        # z toward viewer: documented z-1 plane weights positive
        gz = -along(2)
        return gx, gy, gz

    def b_imgradientxyz(it, args):
        if not 1 <= len(args) <= 2:
            raise EvalError("imgradientxyz: imgradientxyz(V,method)")
        a = arr(args[0], 'imgradientxyz', ndmin=3)
        method = text_of(args[1]) if len(args) == 2 else 'sobel'
        return multi_out(it, list(_grad3(a, method)))

    def b_imgradient3(it, args):
        if len(args) == 3 and all(
                not isinstance(x, str) for x in args):
            gx, gy, gz = (arr(x, 'imgradient3', ndmin=3)
                          for x in args)
            if not (gx.shape == gy.shape == gz.shape):
                raise EvalError(
                    "imgradient3: Gx و Gy و Gz هم‌اندازه‌اند")
        elif 1 <= len(args) <= 2:
            a = arr(args[0], 'imgradient3', ndmin=3)
            method = text_of(args[1]) if len(args) == 2 else 'sobel'
            gx, gy, gz = _grad3(a, method)
        else:
            raise EvalError("imgradient3: imgradient3(V,method) یا "
                            "imgradient3(Gx,Gy,Gz)")
        gmag = np.sqrt(gx ** 2 + gy ** 2 + gz ** 2)
        gaz = np.degrees(np.arctan2(-gy, gx))
        gel = np.degrees(np.arctan2(gz, np.hypot(gx, gy)))
        return multi_out(it, [gmag, gaz, gel])

    # ----------------------------------------------------------- imref3d
    def b_imref3d(it, args):
        if not 1 <= len(args) <= 4:
            raise EvalError(
                "imref3d: imref3d(imageSize,xlim,ylim,zlim)")
        size = vec(args[0], 'imref3d', 3)
        if np.any(size < 1) or np.any(size != np.round(size)):
            raise EvalError("imref3d: imageSize صحیح مثبت است")
        rows, cols, planes = (int(v) for v in size)
        lims = []
        for k, n in enumerate((cols, rows, planes)):
            if len(args) > k + 1:
                lim = vec(args[k + 1], 'imref3d', 2)
                if lim[1] <= lim[0]:
                    raise EvalError("imref3d: حدها افزایشی‌اند")
                lims.append((float(lim[0]), float(lim[1])))
            else:
                lims.append((0.5, n + 0.5))
        (x0, x1), (y0, y1), (z0, z1) = lims
        fields = ['ImageSize', 'XWorldLimits', 'YWorldLimits',
                  'ZWorldLimits', 'PixelExtentInWorldX',
                  'PixelExtentInWorldY', 'PixelExtentInWorldZ',
                  'ImageExtentInWorldX', 'ImageExtentInWorldY',
                  'ImageExtentInWorldZ', 'XIntrinsicLimits',
                  'YIntrinsicLimits', 'ZIntrinsicLimits']
        row = {
            'ImageSize': np.array([[rows, cols, planes]], float),
            'XWorldLimits': np.array([[x0, x1]]),
            'YWorldLimits': np.array([[y0, y1]]),
            'ZWorldLimits': np.array([[z0, z1]]),
            'PixelExtentInWorldX': np.array([[(x1 - x0) / cols]]),
            'PixelExtentInWorldY': np.array([[(y1 - y0) / rows]]),
            'PixelExtentInWorldZ': np.array([[(z1 - z0) / planes]]),
            'ImageExtentInWorldX': np.array([[x1 - x0]]),
            'ImageExtentInWorldY': np.array([[y1 - y0]]),
            'ImageExtentInWorldZ': np.array([[z1 - z0]]),
            'XIntrinsicLimits': np.array([[0.5, cols + 0.5]]),
            'YIntrinsicLimits': np.array([[0.5, rows + 0.5]]),
            'ZIntrinsicLimits': np.array([[0.5, planes + 0.5]]),
        }
        return StructArray(fields, [[row]])

    # ---------------------------------------------------------- getheight
    def b_getheight(it, args):
        if len(args) != 1:
            raise EvalError("getheight: یک آرگومان می‌خواهد")
        se = args[0]
        fields = getattr(se, 'fields', None)
        if fields is None or 'Neighborhood' not in fields:
            raise EvalError("getheight: عنصر ساختاری می‌خواهد")
        row = se.data[0][0]
        if 'Height' in fields:
            return np.asarray(row['Height'], dtype=float)
        nh = np.asarray(row['Neighborhood'])
        return np.zeros(nh.shape, dtype=float)

    # ---------------------------------------------------------- ordfiltn
    def b_ordfiltn(it, args):
        if not 3 <= len(args) <= 5:
            raise EvalError(
                "ordfiltn: ordfiltn(A,order,domain,S,padopt)")
        a = np.asarray(args[0], dtype=float)
        if a.ndim < 2:
            a = a.reshape(a.shape + (1,))
        order = vec(args[1], 'ordfiltn', 1)[0]
        domain = np.asarray(args[2])
        if domain.dtype == bool:
            dom = domain
        else:
            dom = np.asarray(domain, dtype=float) != 0
        if dom.ndim < a.ndim:
            dom = dom.reshape(dom.shape + (1,) * (a.ndim - dom.ndim))
        if order < 1 or order != int(order) or order > int(dom.sum()):
            raise EvalError(
                "ordfiltn: order میان 1 و شمار دامنه است")
        mode = 'constant'
        rest = list(args[3:])
        if rest and not isinstance(rest[0], str):
            rest.pop(0)  # S: additive offsets, flat case only
        if rest:
            pad = text_of(rest.pop(0)).lower()
            modes = {'zeros': 'constant', 'symmetric': 'mirror',
                     'replicate': 'nearest'}
            if pad not in modes:
                raise EvalError(f"ordfiltn: padopt ناشناخته '{pad}'")
            mode = modes[pad]
        # rank_filter rank is 0-based; order 1 = minimum
        return _ndi.rank_filter(a, int(order) - 1,
                                footprint=dom, mode=mode)

    # ------------------------------------------------------------- intlut
    def b_intlut(it, args):
        if len(args) != 2:
            raise EvalError("intlut: intlut(A,lut) می‌خواهد")
        a = arr(args[0], 'intlut')
        lut = np.asarray(args[1], dtype=float).ravel()
        if lut.size != 256:
            raise EvalError("intlut: lut باید 256 عضو داشته باشد")
        if np.any(a != np.round(a)) or np.any(a < 0) \
                or np.any(a > 255):
            raise EvalError(
                "intlut: A صحیح میان 0 و 255 است (uint8)")
        return lut[a.astype(int)]

    # ------------------------------------------------------------ impixel
    def b_impixel(it, args):
        if len(args) not in (1, 3):
            raise EvalError("impixel: impixel(I,c,r) می‌خواهد")
        a = arr(args[0], 'impixel')
        if len(args) == 1:
            raise EvalError(
                "impixel: مختصات c و r لازم است (تعاملی نیست)")
        c = vec(args[1], 'impixel')
        r = vec(args[2], 'impixel')
        if c.size != r.size:
            raise EvalError("impixel: c و r هم‌شمارند")
        ci = np.round(c).astype(int) - 1
        ri = np.round(r).astype(int) - 1
        if np.any(ci < 0) or np.any(ci >= a.shape[1]) \
                or np.any(ri < 0) or np.any(ri >= a.shape[0]):
            raise EvalError("impixel: مختصات بیرون تصویر است")
        if a.ndim == 3:
            return np.stack([a[ri, ci, k]
                             for k in range(a.shape[2])], axis=1)
        return a[ri, ci].reshape(-1, 1)

    CAT = 'پردازش تصویر'
    return {
        'imsplit': (b_imsplit,
                    "کانال‌های تصویر را جدا می‌کند: "
                    "[R,G,B]=imsplit(RGB)\nمثال: [R,G] = imsplit(zeros(2,2,2))",
                    (1, -1), CAT),
        'convmtx2': (b_convmtx2,
                     "ماتریس کانولوشن دوبعدی: T=convmtx2(H,m,n)؛ "
                     "T*A(:) برابر conv2(A,H)(:) است\nمثال: T = convmtx2([1 1],2,2)",
                     (3, 1), CAT),
        'integralImage3': (b_integral_image3,
                           "تصویر انتگرالی حجم: "
                           "J=integralImage3(V) با حاشیهٔ صفر\nمثال: J = integralImage3(ones(2,2,2))",
                           (1, 1), CAT),
        'medfilt3': (b_medfilt3,
                     "فیلتر میانهٔ سه‌بعدی: "
                     "medfilt3(V,[3 3 3],'symmetric')\nمثال: B = medfilt3(ones(3,3,3))",
                     (-1, 1), CAT),
        'imadjustn': (b_imadjustn,
                      "تنظیم شدت nبعدی: "
                      "imadjustn(I,[low high],[bottom top],gamma)\nمثال: J = imadjustn([0 0.5 1])",
                      (-1, 1), CAT),
        'imboxfilt3': (b_imboxfilt3,
                       "فیلتر جعبه‌ای سه‌بعدی: imboxfilt3(V,3)؛ "
                       "گزینه‌های Padding و NormalizationFactor\nمثال: B = imboxfilt3(ones(3,3,3),3)",
                       (-1, 1), CAT),
        'imgaussfilt3': (b_imgaussfilt3,
                         "فیلتر گاوسی سه‌بعدی: "
                         "imgaussfilt3(V,sigma)؛ Padding پیش‌فرض "
                         "replicate\nمثال: B = imgaussfilt3(ones(3,3,3),1)",
                         (-1, 1), CAT),
        'imgradient3': (b_imgradient3,
                        "گرادیان سه‌بعدی: "
                        "[Gmag,Gaz,Gelev]=imgradient3(V,method)\nمثال: G = imgradient3(ones(3,3,3))",
                        (-1, 3), CAT),
        'imgradientxyz': (b_imgradientxyz,
                          "گرادیان‌های جهتی سه‌بعدی: "
                          "[Gx,Gy,Gz]=imgradientxyz(V,method)\nمثال: Gx = imgradientxyz(ones(3,3,3))",
                          (-1, 3), CAT),
        'imref3d': (b_imref3d,
                    "مرجع مکانی سه‌بعدی: "
                    "imref3d(imageSize,xlim,ylim,zlim)\nمثال: R = imref3d([4 5 6])",
                    (-1, 1), CAT),
        'getheight': (b_getheight,
                      "ارتفاع عنصر ساختاری تخت: getheight(SE) "
                      "صفرهای هم‌اندازهٔ همسایگی\nمثال: h = getheight(strel('square',3))",
                      (1, 1), CAT),
        'ordfiltn': (b_ordfiltn,
                     "فیلتر آمارهٔ ترتیبی nبعدی: "
                     "ordfiltn(A,order,domain)\nمثال: B = ordfiltn([1 2;3 4],2,ones(3))",
                     (-1, 1), CAT),
        'intlut': (b_intlut,
                   "جدول جست‌وجوی صحیح: intlut(A,lut) با lut "
                   "256عضوی برای A در 0..255\nمثال: B = intlut([0 1],0:255)",
                   (2, 1), CAT),
        'impixel': (b_impixel,
                    "مقدار پیکسل‌ها: impixel(I,c,r)؛ برای RGB "
                    "هر سطر [R G B] است\nمثال: p = impixel([1 2;3 4],2,1)",
                    (-1, 1), CAT),
    }
