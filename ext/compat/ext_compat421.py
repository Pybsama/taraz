"""Plan-2 step 421 (Lane 1): Communications defects D1-D5 of
fuzz418-fa.md, adjudicated against the documented MathWorks
contract (fuzz418_comm.py is the witness; 1,658/32,526
mismatched before).

- D1 genqammod/genqamdemod: MathWorks syntax is
  genqammod(X,const) with only an InputType option -- there
  is no symorder argument and symbol x maps directly to
  const(x+1).  The core applied a Gray permutation by
  default.  Fixed: direct mapping by default (and for an
  explicit 'bin'); an explicit 'gray' or custom vector is
  kept as a recorded Taraz extension, not MATLAB syntax.
- D2/D3 bit input pskmod/qammod: the catalogue claim is
  REJECTED as stated.  MathWorks: for bit input the number
  of ROWS must be a multiple of log2(M), groups of log2(M)
  bits in a column map to a symbol (first bit MSB), columns
  are independent channels, and the output has rows/log2(M)
  rows.  The fuzzer fed one symbol per ROW and expected a
  column of symbols, which contradicts the documented
  contract (the values it called wrong are exactly the
  column-channel values flattened).  The real defect was
  shape: multi-channel bit input was flattened to one
  column.  Fixed for pam/psk/qam/genqam bit input and bit
  output: channels preserved, rows grouped by log2(M).
- D4 cross/rectangular QAM: qammod/qamdemod now accept
  every power-of-two M.  k=1 rectangle 2x1, k=3 rectangle
  4x2, even k square (unchanged), odd k>=5 cross
  (6x6 minus corners for 32, 12x12 minus 2x2 corners for
  128, and so on), minimum distance 2, odd coordinates.
  'bin' and custom order run down column-wise from the
  upper-left point, as documented.  'gray' for square and
  rectangle is the per-axis Gray code (neighbours differ
  in one bit); for cross it is a quasi-Gray labelling
  (quadrant sign bits over a magnitude code: inner square
  per-axis Gray, outer arms coded so every nearest
  neighbour pair differs in one or two bits, the
  documented property; guard-verified by brute force for
  M=32/128/512).  The exact MATLAB cross labelling is not
  published in the accessible documentation, so the cross
  Gray labelling is a recorded definition, not a claim of
  MATLAB identity.
- D5 biterr third output: the catalogue claim (error
  indices) is REJECTED.  MathWorks: [number,ratio,
  individual] returns individual, the matrix of per-element
  bit-difference counts, sized as the larger input.
  Implemented for biterr and symerr, together with the
  documented companions the core lacked: k defaults to the
  bits needed for the largest element (binary inputs are
  not required without k), k may be [] before a flag, and
  a matrix compared with a row/column vector broadcasts
  (column-wise / row-wise by default respectively).
"""


def register(H):
    import math

    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    cat = "سیگنال و FFT"

    def err(msg):
        raise EvalError(msg)

    def gray(p):
        return p ^ (p >> 1)

    # ---------- argument helpers ----------
    def order_m(name, v):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.size != 1 or np.iscomplexobj(a):
            err(f"{name}: M اسکالر عددی است")
        m = float(np.asarray(a, dtype=float).ravel()[0])
        if m < 2 or m != int(m) \
                or int(m) != 2 ** round(math.log2(int(m))):
            err(f"{name}: M توان مثبت 2 است")
        return int(m)

    def scalar_num(name, what, v):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.size != 1 or np.iscomplexobj(a):
            err(f"{name}: {what} اسکالر عددی است")
        return float(np.asarray(a, dtype=float).ravel()[0])

    def parse_tail(name, rest, M):
        """(symorder, opts); symorder 'gray'/'bin'/list/None.

        None means no symorder was given (genqam default)."""
        symorder = None
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]).strip().lower() \
                in ("gray", "bin"):
            symorder = text_of(rest[0]).strip().lower()
            rest = rest[1:]
        elif rest and text_of(rest[0]) is None:
            vec = as_array(rest[0])
            if isinstance(vec, np.ndarray) and vec.size == M \
                    and not np.iscomplexobj(vec) \
                    and vec.size > 0:
                vals = [float(v) for v in vec.ravel()]
                if sorted(vals) != list(range(M)):
                    err(f"{name}: ترتیب سفارشی جایگشت "
                        f"0 تا {M - 1} است")
                symorder = [int(v) for v in vals]
                rest = rest[1:]
        opts = {}
        while rest:
            key = text_of(rest[0])
            if key is None or len(rest) < 2:
                err(f"{name}: گزینهٔ نام‌مقدار ناقص است")
            opts[key.strip().lower()] = rest[1]
            rest = rest[2:]
        return symorder, opts

    def opt_text(name, opts, key, allowed, default):
        if key not in opts:
            return default
        t = text_of(opts[key])
        if t is None or t.strip().lower() not in allowed:
            err(f"{name}: '{key}' یکی از "
                f"{sorted(allowed)} است")
        return t.strip().lower()

    def opt_bool(name, opts, key):
        if key not in opts:
            return False
        v = as_array(opts[key])
        if not isinstance(v, np.ndarray) or v.size != 1:
            err(f"{name}: '{key}' اسکالر منطقی است")
        return bool(np.asarray(v).ravel()[0])

    def check_opts(name, opts, allowed):
        unknown = set(opts) - allowed
        if unknown:
            err(f"{name}: گزینهٔ ناشناخته {sorted(unknown)}")
        if opt_bool(name, opts, "plotconstellation"):
            err(f"{name}: PlotConstellation هنوز نیست")

    # ---------- constellations ----------
    def cross_gray_label(I, Q, k):
        """Quasi-Gray label of a cross-QAM point (odd k>=5).

        Quadrant sign bits over a magnitude code.  With
        cut = 2**((k-5)/2), inner = 2*cut, ib = log2(inner)
        and magnitude indices a=(|I|-1)/2, b=(|Q|-1)/2:
        inner square (a,b < inner) is per-axis Gray;
        the right arm (a >= inner) and top arm (b >= inner)
        carry the top magnitude bit, the right arm also the
        next bit, and the top arm rotates the Gray code of
        a by one bit.  Every nearest-neighbour pair then
        differs in one or two bits (guard-verified)."""
        cut = 2 ** ((k - 5) // 2)
        inner = 2 * cut
        ib = inner.bit_length() - 1
        a = (abs(I) - 1) // 2
        b = (abs(Q) - 1) // 2
        if a < inner and b < inner:
            mag = (gray(a) << ib) | gray(b)
        elif a >= inner:
            mag = (1 << (2 * ib)) | (1 << (2 * ib - 1)) \
                | (gray(a - inner) << ib) | gray(b)
        else:
            ga = gray(a)
            rot = ga if ib == 1 else \
                (((ga << 1) & ((1 << ib) - 1)) | (ga >> (ib - 1)))
            mag = (1 << (2 * ib)) | (rot << (ib - 1)) \
                | gray(b - inner)
        return ((1 if I > 0 else 0) << (k - 1)) \
            | ((1 if Q > 0 else 0) << (k - 2)) | mag

    def qam_constellation(M, symorder):
        """(points by position, label by position).

        Positions run down column-wise from the upper-left
        point (the documented custom-order convention)."""
        k = round(math.log2(M))
        pts = []
        labels = []
        if k % 2 == 0:  # square
            L = int(math.sqrt(M))
            h = k // 2
            for col in range(L):
                for row in range(L):
                    pts.append(complex(2 * col - L + 1,
                                       L - 1 - 2 * row))
                    labels.append(
                        (gray(col) << h) | gray(row)
                        if symorder == "gray"
                        else col * L + row)
        elif k == 1:  # rectangle 2x1
            pts = [complex(-1, 0), complex(1, 0)]
            labels = [0, 1]
        elif k == 3:  # rectangle 4x2
            for col in range(4):
                for row in range(2):
                    pts.append(complex(2 * col - 3, 1 - 2 * row))
                    labels.append(
                        (gray(col) << 1) | gray(row)
                        if symorder == "gray"
                        else col * 2 + row)
        else:  # cross
            cut = 2 ** ((k - 5) // 2)
            L = 6 * cut
            pos = 0
            for col in range(L):
                for row in range(L):
                    if (col < cut or col >= L - cut) \
                            and (row < cut or row >= L - cut):
                        continue
                    I = 2 * col - (L - 1)
                    Q = (L - 1) - 2 * row
                    pts.append(complex(I, Q))
                    labels.append(
                        cross_gray_label(I, Q, k)
                        if symorder == "gray" else pos)
                    pos += 1
        if isinstance(symorder, list):
            labels = symorder
        return np.asarray(pts, dtype=complex), \
            np.asarray(labels, dtype=int)

    def constellation(name, M, phase, symorder):
        if name.startswith("pam"):
            pts = np.array([2 * p - M + 1 for p in range(M)],
                           dtype=complex) * np.exp(1j * phase)
            labels = [gray(p) if symorder == "gray" else p
                      for p in range(M)]
        elif name.startswith("psk"):
            pts = np.exp(1j * (phase
                               + 2 * np.pi * np.arange(M) / M))
            labels = [gray(p) if symorder == "gray" else p
                      for p in range(M)]
        else:
            return qam_constellation(M, symorder)
        if isinstance(symorder, list):
            labels = symorder
        return pts, np.asarray(labels, dtype=int)

    # ---------- symbol / bit conversion ----------
    def symbols_in(name, data, M, bit_in):
        """(symbol matrix, ) honouring column channels."""
        arr = as_array(data)
        if isinstance(arr, str) or not isinstance(arr, np.ndarray) \
                or np.iscomplexobj(arr) or arr.ndim != 2:
            err(f"{name}: ورودی عددی حقیقی است")
        arr = np.asarray(arr, dtype=float)
        if bit_in:
            if M != 2 ** round(math.log2(M)):
                err(f"{name}: ورودی بیتی توان 2 می‌خواهد")
            k = round(math.log2(M))
            if arr.shape[0] % k or np.any((arr != 0)
                                          & (arr != 1)):
                err(f"{name}: ورودی بیتی شمار سطرهای مضرب "
                    f"{k} بیت 0/1 در هر ستون می‌خواهد")
            rows, cols = arr.shape
            grouped = arr.reshape(rows // k, k, cols)
            weights = 2 ** np.arange(k - 1, -1, -1)
            return np.tensordot(grouped, weights,
                                axes=([1], [0])).astype(int)
        if np.any(arr != np.round(arr)) \
                or np.any((arr < 0) | (arr > M - 1)):
            err(f"{name}: نمادها صحیح در [0, {M - 1}] هستند")
        return arr.astype(int)

    def bits_out(syms, M):
        k = round(math.log2(M))
        rows, cols = syms.shape
        bits = (syms[:, None, :]
                >> np.arange(k - 1, -1, -1)[None, :, None]) & 1
        return bits.reshape(rows * k, cols).astype(float)

    def modulate(name, data, pts, labels, opts):
        M = len(pts)
        bit_in = opt_text(name, opts, "inputtype",
                          {"integer", "bit"}, "integer") == "bit"
        syms = symbols_in(name, data, M, bit_in)
        pos_of = np.empty(M, dtype=int)
        pos_of[labels] = np.arange(M)
        return pts[pos_of[syms]]

    def demodulate(name, data, pts, labels, opts):
        M = len(pts)
        arr = as_array(data)
        if isinstance(arr, str) \
                or not isinstance(arr, np.ndarray) \
                or arr.ndim != 2:
            err(f"{name}: ورودی عددی است")
        arr = np.asarray(arr, dtype=complex)
        flat = arr.ravel(order="F")
        dist = np.abs(flat[:, None] - pts[None, :])
        syms = labels[np.argmin(dist, axis=1)] \
            .reshape(arr.shape, order="F")
        bit_out = opt_text(name, opts, "outputtype",
                           {"integer", "bit"},
                           "integer") == "bit"
        if bit_out:
            if M != 2 ** round(math.log2(M)):
                err(f"{name}: خروجی بیتی توان 2 می‌خواهد")
            return bits_out(syms, M)
        return syms.astype(float)

    # ---------- pam / psk / qam ----------
    def dig_builtin(name):
        def builtin(it, a):
            if len(a) < 2:
                err(f"{name} دست‌کم 2 ورودی می‌خواهد")
            M = order_m(name, a[1])
            rest = list(a[2:])
            phase = 0.0
            if name.startswith(("pam", "psk")) and rest \
                    and text_of(rest[0]) is None \
                    and isinstance(as_array(rest[0]), np.ndarray) \
                    and as_array(rest[0]).size == 1:
                phase = scalar_num(name, "phaseoffset", rest[0])
                rest = rest[1:]
            symorder, opts = parse_tail(name, rest, M)
            if symorder is None:
                symorder = "gray"
            check_opts(name, opts,
                       {"inputtype", "outputtype",
                        "unitaveragepower", "plotconstellation"})
            pts, labels = constellation(name, M, phase, symorder)
            if opt_bool(name, opts, "unitaveragepower"):
                if not name.startswith("qam"):
                    err(f"{name}: UnitAveragePower مال QAM است")
                pts = pts / math.sqrt(
                    float(np.mean(np.abs(pts) ** 2)))
            if name in ("pammod", "pskmod", "qammod"):
                return modulate(name, a[0], pts, labels, opts)
            return demodulate(name, a[0], pts, labels, opts)
        return builtin

    # ---------- genqam ----------
    def genqam_builtin(name):
        def builtin(it, a):
            if len(a) < 2:
                err(f"{name} دست‌کم 2 ورودی می‌خواهد")
            constel = as_array(a[1])
            if isinstance(constel, str) \
                    or not isinstance(constel, np.ndarray) \
                    or constel.size < 2:
                err(f"{name}: بردار صورت فلکی دست‌کم 2 نقطه")
            pts = np.asarray(constel, dtype=complex) \
                .ravel(order="F")
            symorder, opts = parse_tail(name, list(a[2:]),
                                        len(pts))
            check_opts(name, opts,
                       {"inputtype", "outputtype"})
            if symorder is None or symorder == "bin":
                labels = np.arange(len(pts))
            elif symorder == "gray":
                if len(pts) != 2 ** round(math.log2(len(pts))):
                    err(f"{name}: ترتیب gray توان 2 می‌خواهد")
                labels = np.array([gray(p)
                                   for p in range(len(pts))])
            else:
                labels = np.asarray(symorder, dtype=int)
            if name == "genqammod":
                return modulate(name, a[0], pts, labels, opts)
            return demodulate(name, a[0], pts, labels, opts)
        return builtin

    # ---------- biterr / symerr ----------
    def err_builtin(name):
        def builtin(it, a):
            if not 2 <= len(a) <= 4:
                err(f"{name} میان 2 و 4 ورودی می‌خواهد")
            x, y = as_array(a[0]), as_array(a[1])
            if isinstance(x, str) or isinstance(y, str) \
                    or not isinstance(x, np.ndarray) \
                    or not isinstance(y, np.ndarray) \
                    or np.iscomplexobj(x) or np.iscomplexobj(y) \
                    or x.ndim != 2 or y.ndim != 2:
                err(f"{name}: ورودی عددی حقیقی است")
            x = np.asarray(x, dtype=float)
            y = np.asarray(y, dtype=float)
            k, flg = None, None
            rest = list(a[2:])
            if name == "biterr" and rest \
                    and text_of(rest[0]) is None:
                v = as_array(rest[0])
                if isinstance(v, np.ndarray) and v.size == 0:
                    rest = rest[1:]  # documented [] placeholder
                else:
                    kv = scalar_num(name, "k", rest[0])
                    if kv < 1 or kv != int(kv):
                        err(f"{name}: k عدد صحیح مثبت است")
                    k = int(kv)
                    rest = rest[1:]
            if rest:
                t = text_of(rest[0])
                if t is None or t.strip().lower() not in (
                        "overall", "row-wise", "column-wise"):
                    err(f"{name}: flg یکی از 'overall' و "
                        f"'row-wise' و 'column-wise' است")
                flg = t.strip().lower()
                rest = rest[1:]
            if rest:
                err(f"{name}: ورودی اضافی")
            # documented size-based comparison / broadcast
            if x.shape == y.shape:
                big_x, big_y = x, y
                default = "overall"
            elif x.shape[0] == y.shape[0] and y.shape[1] == 1 \
                    and x.shape[0] > 1 and x.shape[1] > 1:
                big_x, big_y = x, np.tile(y, (1, x.shape[1]))
                default = "column-wise"
            elif x.shape[1] == y.shape[1] and y.shape[0] == 1 \
                    and x.shape[0] > 1 and x.shape[1] > 1:
                big_x, big_y = x, np.tile(y, (x.shape[0], 1))
                default = "row-wise"
            elif y.shape[0] == x.shape[0] and x.shape[1] == 1 \
                    and y.shape[0] > 1 and y.shape[1] > 1:
                big_x, big_y = np.tile(x, (1, y.shape[1])), y
                default = "column-wise"
            elif y.shape[1] == x.shape[1] and x.shape[0] == 1 \
                    and y.shape[0] > 1 and y.shape[1] > 1:
                big_x, big_y = np.tile(x, (y.shape[0], 1)), y
                default = "row-wise"
            else:
                err(f"{name}: اندازهٔ دو ورودی یکی است یا "
                    f"یکی بردار سطری/ستونی هم‌اندازه است")
            if flg is None:
                flg = default
            if name == "symerr":
                individual = (big_x != big_y).astype(float)
                per = 1.0
            else:
                if np.any(big_x != np.round(big_x)) \
                        or np.any(big_y != np.round(big_y)) \
                        or np.any(big_x < 0) or np.any(big_y < 0):
                    err("biterr: ورودی‌ها صحیح نامنفی هستند")
                if k is None:
                    top = max(big_x.max(initial=0),
                              big_y.max(initial=0))
                    k = max(1, int(top).bit_length())
                elif np.any(big_x >= 2 ** k) \
                        or np.any(big_y >= 2 ** k):
                    err(f"biterr: نمادها صحیح در "
                        f"[0, {2 ** k - 1}]")
                xor = np.bitwise_xor(big_x.astype(int),
                                     big_y.astype(int))
                individual = np.array(
                    [bin(int(v)).count("1")
                     for v in xor.ravel()],
                    dtype=float).reshape(xor.shape)
                per = float(k)
            if flg == "row-wise":
                num = individual.sum(axis=1, keepdims=True)
                rate = num / (per * individual.shape[1])
            elif flg == "column-wise":
                num = individual.sum(axis=0, keepdims=True)
                rate = num / (per * individual.shape[0])
            else:
                num = np.array([[individual.sum()]])
                rate = np.array(
                    [[individual.sum()
                      / (per * individual.size)]])
            return multi_out(it, [num, rate, individual])
        return builtin

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("pammod", dig_builtin("pammod"),
        "y = pammod(x, M, ini_phase, symorder)\n"
        "مدولاسیون دامنهٔ پالسی دیجیتال: سطح‌های 2*m-M+1 با "
        "فاصلهٔ کمینهٔ 2 و چرخش ini_phase؛ symorder پیش‌فرض "
        "'gray' و 'bin' ترتیبی و بردار سفارشی برچسب هر "
        "جایگاه صعودی است. 'InputType','bit' گروه‌های "
        "log2(M) بیتی هر ستون را به نماد می‌برد (ستون‌ها "
        "کانال مستقل و شمار سطرها مضرب log2(M) است).\n"
        "مثال: y = pammod([0 1 2 3], 4)", (-8, 1))
    add("pamdemod", dig_builtin("pamdemod"),
        "z = pamdemod(y, M, ini_phase, symorder)\n"
        "دمدولاسیون PAM با نزدیک‌ترین نقطهٔ صورت فلکی "
        "pammod؛ 'OutputType','bit' بیت‌ها را ستونی و "
        "کانال‌به‌کانال برمی‌گرداند.\n"
        "مثال: z = pamdemod(pammod([0 1 2 3], 4), 4)", (-8, 1))
    add("pskmod", dig_builtin("pskmod"),
        "y = pskmod(x, M, phaseoffset, symorder)\n"
        "مدولاسیون کلیدزنی فاز: نقاط "
        "exp(1i*(phaseoffset+2*pi*pos/M)) پادساعتگرد؛ "
        "symorder پیش‌فرض 'gray' و 'bin' ترتیبی و بردار "
        "سفارشی برچسب هر جایگاه از زاویهٔ phaseoffset است. "
        "'InputType','bit' گروه‌های log2(M) بیتی هر ستون را "
        "به نماد می‌برد (بیت نخست MSB، ستون‌ها کانال مستقل، "
        "سطرهای خروجی سطرهای ورودی تقسیم بر log2(M)).\n"
        "مثال: y = pskmod([0 1 2 3], 4, pi/4)", (-8, 1))
    add("pskdemod", dig_builtin("pskdemod"),
        "z = pskdemod(y, M, phaseoffset, symorder)\n"
        "دمدولاسیون PSK با نزدیک‌ترین نقطهٔ صورت فلکی "
        "pskmod؛ 'OutputType','bit' بیت‌ها را ستونی و "
        "کانال‌به‌کانال برمی‌گرداند.\n"
        "مثال: z = pskdemod(pskmod([0 1 2 3], 4), 4)", (-8, 1))
    add("qammod", dig_builtin("qammod"),
        "y = qammod(x, M, symorder, 'UnitAveragePower', tf, "
        "'InputType', 'bit')\n"
        "مدولاسیون دامنهٔ مربعی برای هر M توان دو: k زوج "
        "مربع، k=1 مستطیل 2x1، k=3 مستطیل 4x2 و k فرد "
        "بزرگ‌تر از 3 صلیب (32 یعنی 6x6 بی‌گوشه‌ها و 128 "
        "یعنی 12x12 بی‌گوشه‌های 2x2)، فاصلهٔ کمینه 2 و "
        "مختصات فرد. 'bin' و بردار سفارشی از گوشهٔ بالا-چپ "
        "ستونی پایین می‌روند؛ 'gray' پیش‌فرض در مربع و "
        "مستطیل هر محور را جدا گری می‌کند و در صلیب "
        "برچسب‌گذاری شبه‌گری است که همسایه‌های نزدیکش یک "
        "یا دو بیت فرق دارند (تعریف ثبت‌شده؛ برچسب دقیق "
        "MATLAB در مستندات دسترس‌پذیر منتشر نشده است). "
        "'UnitAveragePower',true توان میانگین را یک "
        "می‌کند و 'InputType','bit' گروه‌های log2(M) بیتی "
        "هر ستون را به نماد می‌برد.\n"
        "مثال: y = qammod([0 7 15], 16)", (-8, 1))
    add("qamdemod", dig_builtin("qamdemod"),
        "z = qamdemod(y, M, symorder)\n"
        "دمدولاسیون QAM با نزدیک‌ترین نقطهٔ صورت فلکی "
        "qammod (مربع و مستطیل و صلیب)؛ وارون آن است و با "
        "'OutputType','bit' بیت‌ها ستونی و کانال‌به‌کانال "
        "برمی‌گردند.\n"
        "مثال: z = qamdemod(qammod([0 7 15], 16), 16)",
        (-8, 1))
    add("genqammod", genqam_builtin("genqammod"),
        "y = genqammod(x, constel)\n"
        "مدولاسیون QAM عمومی: نماد x مستقیم به "
        "constel(x+1) می‌رود، چنان‌که قرارداد مستند "
        "MathWorks است و آرگومان symorder ندارد؛ 'bin' "
        "صریح همان نگاشت مستقیم است و 'gray' یا بردار "
        "سفارشی افزونهٔ ثبت‌شدهٔ تراز است نه نحو MATLAB. "
        "'InputType','bit' گروه‌های log2(M) بیتی هر ستون "
        "را به نماد می‌برد.\n"
        "مثال: y = genqammod([0 1 2 3], "
        "[1+1i -1+1i -1-1i 1-1i])", (-6, 1))
    add("genqamdemod", genqam_builtin("genqamdemod"),
        "z = genqamdemod(y, constel)\n"
        "دمدولاسیون QAM عمومی با نزدیک‌ترین نقطهٔ بردار "
        "صورت فلکی؛ شاخص نقطهٔ نزدیک منهای یک برگردانده "
        "می‌شود و 'OutputType','bit' بیت‌ها را ستونی و "
        "کانال‌به‌کانال می‌دهد. 'gray' و بردار سفارشی "
        "افزونهٔ ثبت‌شدهٔ تراز است.\n"
        "مثال: z = genqamdemod(genqammod([0 3], "
        "[1+1i -1+1i -1-1i 1-1i]), [1+1i -1+1i -1-1i 1-1i])",
        (-6, 1))
    add("biterr", err_builtin("biterr"),
        "[number, ratio, individual] = biterr(x, y, k, flag)\n"
        "شمارش خطای بیت میان نمایش دودویی عنصرها؛ k بیشینهٔ "
        "بیت هر عنصر است و بی‌آن از بزرگ‌ترین عنصر گرفته "
        "می‌شود و [] جای‌نگهدار مستند پیش از flag است. "
        "flag یکی از 'overall' و 'row-wise' و "
        "'column-wise' است؛ ماتریس در برابر بردار ستونی "
        "ستون‌به‌ستون و در برابر بردار سطری سطر‌به‌سطر "
        "سنجیده می‌شود. individual ماتریس شمار بیت‌های "
        "متفاوت هر جفت عنصر است، به اندازهٔ ورودی بزرگ‌تر "
        "(نه شاخص خطاها). biterr([0 1 1 0],[0 0 1 1]) "
        "برابر 2 خطا و نرخ 0.5 است.\n"
        "مثال: [num, rate] = biterr([0 1 1], [0 0 1])",
        (-4, 3))
    add("symerr", err_builtin("symerr"),
        "[number, ratio, individual] = symerr(x, y, flag)\n"
        "شمارش خطای نماد با flag چون biterr؛ individual "
        "ماتریس 0/1 نابرابری هر جفت عنصر است. "
        "symerr([1 2 3 4],[1 9 3 9]) برابر 2 خطا و نرخ "
        "0.5 است.\n"
        "مثال: [num, rate] = symerr([1 2 3], [1 9 3])",
        (-3, 3))
    return S
