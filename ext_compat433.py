"""Step 433 (Lane 1): RF defect D2 of fuzz430-fa.md -- the
network-parameter object family that step 430 catalogued as
missing.

Built here, per the documented MathWorks contracts (RF
Toolbox Data Import and Network Parameters function list;
sparameters/yparameters/gparameters/tparameters reference
pages: constructor forms filename / data,freq[,Z0] /
netparamobj[,Z0], properties NumPorts, Frequencies,
Parameters and Impedance for S/T; snp2smp reference page:
object form snp2smp(s_obj,n2m_index,ZT) returns an object;
deembedsparams page: object form returns an object):

- constructors sparameters, yparameters, zparameters,
  abcdparameters, hparameters, gparameters, tparameters
  (data/freq, Touchstone filename, conversion from another
  network-parameter object; port restrictions S/Y/Z any N,
  ABCD even N, H/G/T 2-port; Z0 scalar, default 50, S/T
  only, and never with a filename);
- rfparam(obj,i,j) returning the K-by-1 column over
  frequencies;
- Touchstone 1.x reading (.sNp/.yNp/.zNp/.h2p/.g2p, option
  line units/parameter/format/R with GHz/S/MA/R50 defaults,
  2-port order 11/21/12/22, row-major order otherwise,
  Y/Z/H/G denormalized from the reference resistance,
  trailing 2-port noise block ignored; Touchstone 2.0
  keyword files are an explicit error, as MathWorks
  documents no 2.0 support);
- object forms of cascadesparams, deembedsparams and
  snp2smp (array forms delegate unchanged to ext_fuzz430;
  object forms require identical frequency vectors and
  reference impedances and return an sparameters object);
- two-port analysis gammain, gammaout, gammams, gammaml,
  powergain, stabilityk, stabilitymu on sparameters
  objects, by the standard closed forms (Pozar, Microwave
  Engineering, amplifier gain/stability: GammaIn/GammaOut,
  Rollett K, simultaneous-conjugate-match GammaMS/GammaML
  via B1/C1/B2/C2, transducer/available/operating/
  maximum-available/maximum-stable gain; Edwards-Sinsky
  mu).  GammaMS/GammaML and Gmag are NaN where the network
  is not unconditionally stable (K <= 1 or |Delta| >= 1).

Representation follows the house pattern for toolbox
objects (optimizableVariable in ext_fuzz386.py, RandStream
in ext_compat401.py): a scalar StructArray carrying the
documented properties, plus a Type field naming the object
class (the RandStream Type precedent) so consumers can
tell the seven kinds apart.  Honest remainders: class(obj)
still answers 'struct'; per-port/per-frequency vector
reference impedances (R2023a) are rejected with an explicit
error, scalar Z0 only; RF circuit/data objects as
constructor inputs are not supported; Gmsg returns
|s21/s12| at every K.
"""

import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    StructArray = H["StructArray"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    cat = "RF و پارامترهای شبکه"

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    # kind letter -> constructor name
    CTOR = {"s": "sparameters", "y": "yparameters",
            "z": "zparameters", "abcd": "abcdparameters",
            "h": "hparameters", "g": "gparameters",
            "t": "tparameters"}
    KIND_OF = {v: k for k, v in CTOR.items()}

    # ---------- object representation ----------

    def make_obj(kind, params, freqs, z0):
        """params: 2-D or 3-D N-by-N-by-K (stored 2-D when
        K == 1, MATLAB trailing-singleton semantics);
        freqs: list of K floats; z0 only S/T."""
        if params.ndim == 3 and params.shape[2] == 1:
            params = params[:, :, 0]
        n = params.shape[0]
        fields = {"NumPorts": np.array([[float(n)]]),
                  "Frequencies": np.array(
                      [[float(f)] for f in freqs]),
                  "Parameters": np.asarray(params,
                                           dtype=complex)}
        if kind in ("s", "t"):
            fields["Impedance"] = np.array([[float(z0)]])
        fields["Type"] = CTOR[kind]
        return StructArray(list(fields), [[fields]])

    def params3(params):
        return params if params.ndim == 3 \
            else params[:, :, None]

    def parse_obj(name, v):
        """(kind, params3d, freqs list, z0 or None) for an RF
        network-parameter object; error otherwise."""
        if not isinstance(v, StructArray) or v.size != 1 \
                or not {"NumPorts", "Frequencies",
                        "Parameters", "Type"} <= set(v.fields):
            err(name, "شیء پارامتر شبکه می‌خواهد: "
                "sparameters یا yparameters یا zparameters یا "
                "abcdparameters یا hparameters یا "
                "gparameters یا tparameters")
        row = v.data[0][0]
        kind = KIND_OF.get(text_of(row["Type"]) or "")
        if kind is None:
            err(name, "شیء پارامتر شبکه می‌خواهد")
        params, _ = stack(name, row["Parameters"])
        n, k = params.shape[0], params.shape[2]
        check_ports(name, kind, n)
        freqs = freq_vector(name, row["Frequencies"], k)
        numports = as_array(row["NumPorts"])
        if not isinstance(numports, np.ndarray) \
                or numports.size != 1 \
                or float(numports.ravel()[0]) != n:
            err(name, "NumPorts با اندازهٔ Parameters نمی‌خواند")
        z0 = None
        if kind in ("s", "t"):
            if "Impedance" not in row:
                err(name, "شیء Impedance ندارد")
            z0 = z0_scalar(name, row["Impedance"])
        return kind, params, freqs, z0

    def is_rf_obj(v):
        return isinstance(v, StructArray) and v.size == 1 \
            and "Type" in v.fields \
            and (text_of(v.data[0][0]["Type"]) or "") in KIND_OF

    # ---------- input parsing ----------

    def stack(name, v):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim not in (2, 3) \
                or a.size == 0 or a.shape[0] != a.shape[1]:
            err(name, "data آرایهٔ مربعی N-by-N یا "
                "N-by-N-by-K باشد")
        a = np.asarray(a, dtype=complex)
        if a.ndim == 2:
            return a[:, :, None], False
        return a, True

    def check_ports(name, kind, n):
        if kind in ("h", "g", "t") and n != 2:
            err(name, "فقط شبکهٔ ۲ پورتی (2-by-2-by-K)")
        if kind == "abcd" and n % 2 != 0:
            err(name, "فقط شبکهٔ 2N پورتی با شمار پورت زوج")

    def freq_vector(name, v, k):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim != 2 \
                or 1 not in a.shape or a.size != k \
                or (np.iscomplexobj(a)
                    and np.any(np.imag(a) != 0)):
            err(name, f"freq بردار حقیقی به‌طول {k} "
                "(شمار نقاط فرکانسی) باشد")
        vals = [float(x) for x in np.real(a).ravel()]
        if any(not math.isfinite(x) or x < 0 for x in vals) \
                or any(vals[i] >= vals[i + 1]
                       for i in range(len(vals) - 1)):
            err(name, "freq نامنفی، متناهی و صعودی باشد")
        return vals

    def z0_scalar(name, v):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.size != 1 \
                or (np.iscomplexobj(a)
                    and np.imag(a.ravel()[0]) != 0):
            err(name, "Z0 اسکالر حقیقی مثبت باشد (بردار "
                "امپدانس مرجع هر پورت پشتیبانی نمی‌شود)")
        z0 = float(np.real(a.ravel()[0]))
        if not math.isfinite(z0) or z0 <= 0:
            err(name, "Z0 مثبت و متناهی باشد")
        return z0

    # ---------- conversion between kinds ----------
    # Through S at a reference impedance, using the array
    # conversions of ext_fuzz430 (which carry the D1
    # singular Inf/NaN behaviour).

    def call_conv(it, fn, params, z0=None):
        args = [params] if z0 is None \
            else [params, np.array([[float(z0)]])]
        return ORIG[fn](it, args)

    def to_s(it, params, frm, z0_src, z0_ref):
        if frm == "s":
            if z0_src == z0_ref:
                return params
            return ORIG["s2s"](it, [params,
                                    np.array([[z0_src]]),
                                    np.array([[z0_ref]])])
        if frm == "g":
            params = call_conv(it, "g2h", params)
            frm = "h"
        if frm == "t":
            params = call_conv(it, "t2s", params)
            if z0_src != z0_ref:
                params = ORIG["s2s"](
                    it, [params, np.array([[z0_src]]),
                         np.array([[z0_ref]])])
            return params
        return call_conv(it, frm + "2s", params, z0_ref)

    def from_s(it, params, to, z0_ref):
        if to == "s":
            return params
        if to == "g":
            return call_conv(it, "h2g",
                             call_conv(it, "s2h", params, z0_ref))
        if to == "t":
            return call_conv(it, "s2t", params)
        return call_conv(it, "s2" + to, params, z0_ref)

    def convert(it, params, frm, to, z0_src, z0_tgt):
        if frm == to:
            if frm == "s" and z0_src != z0_tgt:
                return ORIG["s2s"](it, [params,
                                        np.array([[z0_src]]),
                                        np.array([[z0_tgt]])])
            if frm == "t" and z0_src != z0_tgt:
                s = to_s(it, params, "t", z0_src, z0_tgt)
                return from_s(it, s, "t", z0_tgt)
            return np.array(params, dtype=complex)
        z0_ref = z0_tgt if to in ("s", "t") else (
            z0_src if frm in ("s", "t") else 50.0)
        s = to_s(it, params, frm, z0_src, z0_ref)
        return from_s(it, s, to, z0_ref)

    # ---------- Touchstone ----------

    _UNITS = {"hz": 1.0, "khz": 1e3, "mhz": 1e6, "ghz": 1e9}

    def read_touchstone(name, filename):
        m = re.search(r"\.([syzhg])(\d+)p$", filename, re.I)
        if not m:
            err(name, "نام فایل Touchstone با پسوند .sNp یا "
                ".yNp یا .zNp یا .h2p یا .g2p باشد: "
                f"{filename!r}")
        n = int(m.group(2))
        if n < 1:
            err(name, f"شمار پورت نامعتبر در {filename!r}")
        try:
            with open(filename, encoding="utf-8",
                      errors="replace") as fh:
                lines = fh.read().splitlines()
        except OSError as exc:
            err(name, f"فایل Touchstone خوانده نشد: "
                f"{filename!r} ({exc.strerror or exc})")
        mult, param, fmt, ref = 1e9, "s", "ma", 50.0
        seen_option = False
        records = []
        buffer = []
        noise = False
        rec_size = 1 + 2 * n * n
        for raw in lines:
            line = raw.split("!", 1)[0].strip()
            if not line:
                continue
            if line.startswith("["):
                err(name, "فایل Touchstone 2.0 پشتیبانی "
                    "نمی‌شود (مستند MathWorks نیز چنین است)")
            if line.startswith("#"):
                if seen_option or records or buffer:
                    continue
                seen_option = True
                tokens = line[1:].split()
                i = 0
                while i < len(tokens):
                    tok = tokens[i].lower()
                    if tok in _UNITS:
                        mult = _UNITS[tok]
                    elif tok in ("s", "y", "z", "h", "g"):
                        param = tok
                    elif tok in ("ma", "db", "ri"):
                        fmt = tok
                    elif tok == "r":
                        i += 1
                        if i >= len(tokens):
                            err(name, "خط گزینهٔ Touchstone: "
                                "R مقدار می‌خواهد")
                        try:
                            ref = float(tokens[i])
                        except ValueError:
                            err(name, "خط گزینهٔ Touchstone: "
                                f"R نامعتبر {tokens[i]!r}")
                    else:
                        err(name, "خط گزینهٔ Touchstone: "
                            f"گزینهٔ ناشناخته {tokens[i]!r}")
                    i += 1
                continue
            try:
                vals = [float(t) for t in line.split()]
            except ValueError:
                err(name, f"خط دادهٔ Touchstone نامعتبر: "
                    f"{raw.strip()!r}")
            if noise:
                if len(vals) != 5:
                    err(name, "خط نویز Touchstone پنج عدد "
                        "می‌خواهد")
                continue
            if n == 2 and not buffer and records \
                    and len(vals) == 5 \
                    and vals[0] <= records[-1][0]:
                noise = True
                continue
            buffer += vals
            while len(buffer) >= rec_size:
                records.append(buffer[:rec_size])
                buffer = buffer[rec_size:]
        if buffer:
            err(name, "دادهٔ Touchstone ناقص است: آخرین رکورد "
                f"{rec_size} عدد می‌خواهد")
        if not records:
            err(name, f"در {filename!r} دادهٔ Touchstone نیست")
        if param in ("h", "g") and n != 2:
            err(name, "پارامترهای H و G در Touchstone فقط "
                "۲ پورتی‌اند")
        if not math.isfinite(ref) or ref <= 0:
            err(name, "امپدانس مرجع Touchstone مثبت باشد")
        freqs = [r[0] * mult for r in records]
        if any(f < 0 for f in freqs) or any(
                freqs[i] >= freqs[i + 1]
                for i in range(len(freqs) - 1)):
            err(name, "فرکانس‌های Touchstone نامنفی و "
                "صعودی باشند")
        order = [(0, 0), (1, 0), (0, 1), (1, 1)] if n == 2 \
            else [(i, j) for i in range(n) for j in range(n)]
        params = np.empty((n, n, len(records)), dtype=complex)
        for k, rec in enumerate(records):
            for idx, (i, j) in enumerate(order):
                a, b = rec[1 + 2 * idx], rec[2 + 2 * idx]
                if fmt == "ri":
                    val = a + 1j * b
                elif fmt == "ma":
                    val = a * np.exp(1j * math.radians(b))
                else:
                    val = 10 ** (a / 20.0) \
                        * np.exp(1j * math.radians(b))
                params[i, j, k] = val
        # version-1 normalization: z = Z/R, y = Y*R,
        # h11 = H11/R, h22 = H22*R, g11 = G11*R, g22 = G22/R
        if param == "z":
            params = params * ref
        elif param == "y":
            params = params / ref
        elif param == "h":
            params = params * np.array(
                [[ref, 1.0], [1.0, 1.0 / ref]])[:, :, None]
        elif param == "g":
            params = params * np.array(
                [[1.0 / ref, 1.0], [1.0, ref]])[:, :, None]
        return param, params, freqs, ref

    # ---------- constructors ----------

    def make_ctor(kind):
        name = CTOR[kind]

        def fn(it, a):
            if not a or len(a) > 3:
                err(name, f"{name}(filename) یا "
                    f"{name}(data,freq"
                    + (",Z0" if kind in ("s", "t") else "")
                    + f") یا {name}(netparamobj"
                    + (",Z0" if kind in ("s", "t") else "")
                    + ")")
            first_text = text_of(a[0])
            if first_text is not None:
                if len(a) != 1:
                    err(name, "با نام فایل Touchstone، Z0 "
                        "داده نمی‌شود؛ امپدانس مرجع از خود "
                        "فایل خوانده می‌شود")
                fkind, params, freqs, ref = read_touchstone(
                    name, first_text)
                check_ports(name, kind, params.shape[0])
                z0_tgt = ref if kind in ("s", "t") else None
                out = convert(it, params, fkind, kind,
                              ref, z0_tgt)
                return make_obj(kind, out, freqs, z0_tgt)
            if is_rf_obj(a[0]) or isinstance(a[0], StructArray):
                if len(a) > 2:
                    err(name, f"{name}(netparamobj"
                        + (",Z0" if kind in ("s", "t") else "")
                        + ")")
                skind, params, freqs, z0_src = parse_obj(
                    name, a[0])
                check_ports(name, kind, params.shape[0])
                if len(a) == 2:
                    if kind not in ("s", "t"):
                        err(name, "Z0 فقط برای sparameters و "
                            "tparameters است")
                    z0_tgt = z0_scalar(name, a[1])
                elif kind in ("s", "t"):
                    # same kind: copy keeps its impedance;
                    # conversion: documented default 50
                    z0_tgt = z0_src if skind == kind else 50.0
                else:
                    z0_tgt = None
                out = convert(it, params, skind, kind,
                              z0_src, z0_tgt)
                return make_obj(kind, out, freqs, z0_tgt)
            # data form
            if len(a) < 2:
                err(name, f"{name}(data,freq"
                    + (",Z0" if kind in ("s", "t") else "")
                    + ")؛ freq لازم است")
            if len(a) == 3 and kind not in ("s", "t"):
                err(name, "Z0 فقط برای sparameters و "
                    "tparameters است")
            params, was3d = stack(name, a[0])
            n, k = params.shape[0], params.shape[2]
            check_ports(name, kind, n)
            freqs = freq_vector(name, a[1], k)
            z0 = z0_scalar(name, a[2]) if len(a) == 3 else (
                50.0 if kind in ("s", "t") else None)
            stored = params if was3d else params[:, :, 0]
            return make_obj(kind, stored, freqs, z0)
        return fn

    def rfparam(it, a):
        name = "rfparam"
        if len(a) != 3:
            err(name, "rfparam(obj,i,j)")
        _kind, params, _freqs, _z0 = parse_obj(name, a[0])
        n = params.shape[0]
        idx = []
        for v in a[1:]:
            arr = as_array(v)
            if isinstance(arr, str) \
                    or not isinstance(arr, np.ndarray) \
                    or arr.size != 1 \
                    or np.iscomplexobj(arr) \
                    and np.imag(arr.ravel()[0]) != 0:
                err(name, "i و j شاخص صحیح پورت باشند")
            x = float(np.real(arr.ravel()[0]))
            if x != int(x) or x < 1 or x > n:
                err(name, f"i و j شاخص‌های 1..{n} باشند")
            idx.append(int(x) - 1)
        return params[idx[0], idx[1], :].reshape(-1, 1)

    # ---------- object forms of cascade/de-embed/snp2smp ----------

    def entry(name, fn, note):
        help_text = HELP.get(name)
        help_text = help_text + "\n" + note if help_text else note
        return (fn, help_text, ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, cat))

    def s_objects(name, args):
        objs = [parse_obj(name, v) for v in args]
        for kind, _p, _f, _z in objs:
            if kind != "s":
                err(name, "فقط شیء sparameters می‌پذیرد")
        freqs, z0 = objs[0][2], objs[0][3]
        for _k, _p, f, z in objs[1:]:
            if f != freqs:
                err(name, "بردار فرکانس همهٔ شیءها یکسان باشد")
            if z != z0:
                err(name, "امپدانس مرجع همهٔ شیءها یکسان باشد")
        return objs, freqs, z0

    def cascadesparams_obj(it, a):
        name = "cascadesparams"
        if not any(isinstance(v, StructArray) for v in a):
            return ORIG[name](it, list(a))
        args = list(a)
        kconn = None
        if args and not isinstance(args[-1], StructArray):
            kconn = args[-1]
            args = args[:-1]
        if len(args) < 2:
            err(name, "دست‌کم دو شبکه می‌خواهد")
        objs, freqs, z0 = s_objects(name, args)
        call_args = [o[1] for o in objs]
        if kconn is not None:
            call_args.append(kconn)
        out = ORIG[name](it, call_args)
        return make_obj("s", params3(np.asarray(out)),
                        freqs, z0)

    def deembedsparams_obj(it, a):
        name = "deembedsparams"
        if not any(isinstance(v, StructArray) for v in a):
            return ORIG[name](it, list(a))
        if len(a) != 3:
            err(name, "سه ورودی می‌خواهد: "
                "deembedsparams(s_obj,s1_obj,s3_obj)")
        objs, freqs, z0 = s_objects(name, list(a))
        out = ORIG[name](it, [o[1] for o in objs])
        return make_obj("s", params3(np.asarray(out)),
                        freqs, z0)

    def snp2smp_obj(it, a):
        name = "snp2smp"
        if not a or not isinstance(a[0], StructArray):
            return ORIG[name](it, list(a))
        if len(a) > 3:
            err(name, "snp2smp(s_obj,n2m_index,ZT)")
        kind, params, freqs, z0 = parse_obj(name, a[0])
        if kind != "s":
            err(name, "فقط شیء sparameters می‌پذیرد")
        n2m = a[1] if len(a) >= 2 else np.array([[1.0, 2.0]])
        call_args = [params, np.array([[z0]]), n2m]
        if len(a) == 3:
            call_args.append(a[2])
        out = ORIG[name](it, call_args)
        return make_obj("s", params3(np.asarray(out)),
                        freqs, z0)

    # ---------- two-port analysis ----------

    def s_two_port(name, v):
        kind, params, freqs, z0 = parse_obj(name, v)
        if kind != "s":
            err(name, "فقط شیء sparameters می‌پذیرد")
        if params.shape[0] != 2:
            err(name, "فقط شبکهٔ ۲ پورتی")
        return params, freqs, z0

    def gamma_term(name, v, k, z0):
        a = as_array(v)
        if isinstance(a, str) or not isinstance(a, np.ndarray) \
                or a.dtype == object or a.ndim != 2 \
                or 1 not in a.shape or a.size not in (1, k):
            err(name, "امپدانس پایانه اسکالر یا بردار به‌طول "
                "شمار نقاط فرکانسی باشد")
        z = np.asarray(a, dtype=complex).ravel()
        if z.size == 1:
            z = np.repeat(z, k)
        with np.errstate(all="ignore"):
            gamma = (z - z0) / (z + z0)
        gamma = np.where(np.isinf(z), 1.0 + 0j, gamma)
        return gamma

    def delta_k(params):
        s11, s12 = params[0, 0], params[0, 1]
        s21, s22 = params[1, 0], params[1, 1]
        delta = s11 * s22 - s12 * s21
        with np.errstate(all="ignore"):
            kfac = (1 - np.abs(s11) ** 2 - np.abs(s22) ** 2
                    + np.abs(delta) ** 2) \
                / (2 * np.abs(s12 * s21))
        return s11, s12, s21, s22, delta, kfac

    def column(vals):
        return np.asarray(vals).reshape(-1, 1)

    def gammain(it, a):
        name = "gammain"
        if len(a) != 2:
            err(name, "gammain(s_obj,ZL)")
        params, freqs, z0 = s_two_port(name, a[0])
        gl = gamma_term(name, a[1], len(freqs), z0)
        s11, s12, s21, s22 = (params[0, 0], params[0, 1],
                              params[1, 0], params[1, 1])
        with np.errstate(all="ignore"):
            out = s11 + s12 * s21 * gl / (1 - s22 * gl)
        return column(out)

    def gammaout(it, a):
        name = "gammaout"
        if len(a) != 2:
            err(name, "gammaout(s_obj,ZS)")
        params, freqs, z0 = s_two_port(name, a[0])
        gs = gamma_term(name, a[1], len(freqs), z0)
        s11, s12, s21, s22 = (params[0, 0], params[0, 1],
                              params[1, 0], params[1, 1])
        with np.errstate(all="ignore"):
            out = s22 + s12 * s21 * gs / (1 - s11 * gs)
        return column(out)

    def gamma_match(name, a, source):
        if len(a) != 1:
            err(name, f"{name}(s_obj)")
        params, _freqs, _z0 = s_two_port(name, a[0])
        s11, s12, s21, s22, delta, kfac = delta_k(params)
        if source:
            b = 1 + np.abs(s11) ** 2 - np.abs(s22) ** 2 \
                - np.abs(delta) ** 2
            c = s11 - delta * np.conj(s22)
        else:
            b = 1 + np.abs(s22) ** 2 - np.abs(s11) ** 2 \
                - np.abs(delta) ** 2
            c = s22 - delta * np.conj(s11)
        disc = b ** 2 - 4 * np.abs(c) ** 2
        with np.errstate(all="ignore"):
            root = np.sqrt(np.maximum(disc, 0.0))
            sign = np.where(b < 0, -1.0, 1.0)
            out = (b - sign * root) / (2 * c)
        out = np.where(c == 0, 0.0 + 0j, out)
        stable = (kfac > 1) & (np.abs(delta) < 1)
        out = np.where(stable, out, complex(np.nan, np.nan))
        return column(out)

    def stabilityk(it, a):
        name = "stabilityk"
        if len(a) != 1:
            err(name, "stabilityk(s_obj)")
        params, _f, _z = s_two_port(name, a[0])
        return column(delta_k(params)[5].astype(float))

    def stabilitymu(it, a):
        name = "stabilitymu"
        if len(a) != 1:
            err(name, "stabilitymu(s_obj)")
        params, _f, _z = s_two_port(name, a[0])
        s11, s12, s21, s22, delta, _k = delta_k(params)
        with np.errstate(all="ignore"):
            mu = (1 - np.abs(s11) ** 2) / (
                np.abs(s22 - delta * np.conj(s11))
                + np.abs(s12 * s21))
        return column(mu.astype(float))

    def powergain(it, a):
        name = "powergain"
        if len(a) not in (3, 4):
            err(name, "powergain(s_obj,ZS,ZL,gain_type)؛ "
                "gain_type یکی از Gt و Ga و Gp و Gmag و "
                "Gmsg است (پیش‌فرض Gt)")
        gain_type = "Gt"
        if len(a) == 4:
            text = text_of(a[3])
            match = [g for g in ("Gt", "Ga", "Gp", "Gmag",
                                 "Gmsg")
                     if text is not None
                     and text.strip().lower() == g.lower()]
            if not match:
                err(name, "gain_type یکی از Gt و Ga و Gp و "
                    "Gmag و Gmsg باشد")
            gain_type = match[0]
        params, freqs, z0 = s_two_port(name, a[0])
        gs = gamma_term(name, a[1], len(freqs), z0)
        gl = gamma_term(name, a[2], len(freqs), z0)
        s11, s12, s21, s22, delta, kfac = delta_k(params)
        with np.errstate(all="ignore"):
            if gain_type == "Gt":
                out = np.abs(s21) ** 2 * (1 - np.abs(gs) ** 2) \
                    * (1 - np.abs(gl) ** 2) / np.abs(
                        (1 - s11 * gs) * (1 - s22 * gl)
                        - s12 * s21 * gs * gl) ** 2
            elif gain_type == "Ga":
                gout = s22 + s12 * s21 * gs / (1 - s11 * gs)
                out = np.abs(s21) ** 2 * (1 - np.abs(gs) ** 2) \
                    / (np.abs(1 - s11 * gs) ** 2
                       * (1 - np.abs(gout) ** 2))
            elif gain_type == "Gp":
                gin = s11 + s12 * s21 * gl / (1 - s22 * gl)
                out = np.abs(s21) ** 2 * (1 - np.abs(gl) ** 2) \
                    / (np.abs(1 - s22 * gl) ** 2
                       * (1 - np.abs(gin) ** 2))
            elif gain_type == "Gmsg":
                out = np.abs(s21 / s12)
            else:  # Gmag
                stable = (kfac > 1) & (np.abs(delta) < 1)
                out = np.abs(s21 / s12) * (
                    kfac - np.sqrt(np.maximum(
                        kfac ** 2 - 1, 0.0)))
                unilateral = (s12 == 0) & (np.abs(s11) < 1) \
                    & (np.abs(s22) < 1)
                out = np.where(
                    unilateral,
                    np.abs(s21) ** 2 / (
                        (1 - np.abs(s11) ** 2)
                        * (1 - np.abs(s22) ** 2)),
                    out)
                out = np.where(stable | unilateral, out,
                               np.nan)
        return column(np.asarray(out, dtype=float))

    # ---------- registration ----------

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    ctor_help = {
        "s": ("sobj = sparameters(data,freq,Z0) یا "
              "sparameters(filename) یا "
              "sparameters(netparamobj,Z0)",
              "شیء پارامترهای پراکندگی با ویژگی‌های "
              "NumPorts و Frequencies و Parameters و "
              "Impedance (پیش‌فرض 50 اهم)؛ filename فایل "
              "Touchstone است و Z0 با آن داده نمی‌شود."),
        "y": ("yobj = yparameters(data,freq) یا "
              "yparameters(filename) یا yparameters(netparamobj)",
              "شیء پارامترهای ادمیتانس Y با ویژگی‌های "
              "NumPorts و Frequencies و Parameters."),
        "z": ("zobj = zparameters(data,freq) یا "
              "zparameters(filename) یا zparameters(netparamobj)",
              "شیء پارامترهای امپدانس Z با ویژگی‌های "
              "NumPorts و Frequencies و Parameters."),
        "abcd": ("aobj = abcdparameters(data,freq) یا "
                 "abcdparameters(filename) یا "
                 "abcdparameters(netparamobj)",
                 "شیء پارامترهای ABCD ‏2N پورتی با "
                 "ویژگی‌های NumPorts و Frequencies و "
                 "Parameters."),
        "h": ("hobj = hparameters(data,freq) یا "
              "hparameters(filename) یا hparameters(netparamobj)",
              "شیء پارامترهای هیبرید h ‏۲ پورتی با "
              "ویژگی‌های NumPorts و Frequencies و "
              "Parameters."),
        "g": ("gobj = gparameters(data,freq) یا "
              "gparameters(filename) یا gparameters(netparamobj)",
              "شیء پارامترهای هیبرید g ‏۲ پورتی با "
              "ویژگی‌های NumPorts و Frequencies و "
              "Parameters."),
        "t": ("tobj = tparameters(data,freq,Z0) یا "
              "tparameters(filename) یا "
              "tparameters(netparamobj,Z0)",
              "شیء پارامترهای T زنجیره‌ای ۲ پورتی با "
              "ویژگی‌های NumPorts و Frequencies و "
              "Parameters و Impedance (پیش‌فرض 50 اهم)."),
    }
    ctor_example = {
        "s": "s = sparameters([0.1 0.2;0.8 0.1],1e9)",
        "y": "y = yparameters([0.02 -0.005;-0.005 0.02],1e9)",
        "z": "z = zparameters([60 10;10 60],1e9)",
        "abcd": "a = abcdparameters([1 10;0.001 1],1e9)",
        "h": "h = hparameters([50 0.01;-0.9 0.01],1e9)",
        "g": "g = gparameters([0.02 -0.01;0.9 50],1e9)",
        "t": "t = tparameters([1.2 0.1;0.1 0.8],1e9)",
    }
    for kind, name in CTOR.items():
        sig, desc = ctor_help[kind]
        add(name, make_ctor(kind),
            f"{sig}\n{desc} data آرایهٔ N-by-N-by-K و freq "
            "بردار فرکانس صعودی به‌طول K است؛ تبدیل از شیء "
            "دیگر با همان محدودیت پورت تبدیل‌های آرایه‌ای "
            f"انجام می‌شود.\nمثال: {ctor_example[kind]}",
            (-1, 1))

    add("rfparam", rfparam,
        "p = rfparam(obj,i,j)\nپارامتر (i,j) شیء پارامتر "
        "شبکه در همهٔ فرکانس‌ها، به‌صورت بردار ستونی "
        "K-by-1.\n"
        "مثال: s = sparameters([0.1 0.2;0.8 0.1],1e9); "
        "p = rfparam(s,2,1)", (3, 1))
    add("gammain", gammain,
        "gamma_in = gammain(s_obj,ZL)\nضریب بازتاب ورودی "
        "شبکهٔ ۲ پورتی با بار ZL (اسکالر یا بردار به‌ازای "
        "هر فرکانس)؛ خروجی بردار ستونی به‌ازای هر فرکانس "
        "است.\n"
        "مثال: s = sparameters([0.1 0.05;2 0.2],1e9); "
        "g = gammain(s,100)", (2, 1))
    add("gammaout", gammaout,
        "gamma_out = gammaout(s_obj,ZS)\nضریب بازتاب خروجی "
        "شبکهٔ ۲ پورتی با امپدانس منبع ZS (اسکالر یا "
        "بردار به‌ازای هر فرکانس).\n"
        "مثال: s = sparameters([0.1 0.05;2 0.2],1e9); "
        "g = gammaout(s,25)", (2, 1))
    add("gammams",
        lambda it, a: gamma_match("gammams", a, True),
        "gamma_ms = gammams(s_obj)\nضریب بازتاب منبع برای "
        "تطبیق مزدوج هم‌زمان شبکهٔ ۲ پورتی؛ بیرون از "
        "پایداری بی‌قیدوشرط NaN است.\n"
        "مثال: s = sparameters([0.1 0.05;2 0.2],1e9); "
        "g = gammams(s)", (1, 1))
    add("gammaml",
        lambda it, a: gamma_match("gammaml", a, False),
        "gamma_ml = gammaml(s_obj)\nضریب بازتاب بار برای "
        "تطبیق مزدوج هم‌زمان شبکهٔ ۲ پورتی؛ بیرون از "
        "پایداری بی‌قیدوشرط NaN است.\n"
        "مثال: s = sparameters([0.1 0.05;2 0.2],1e9); "
        "g = gammaml(s)", (1, 1))
    add("powergain", powergain,
        "g = powergain(s_obj,ZS,ZL,gain_type)\nبهرهٔ توان "
        "خطی (نه dB) شبکهٔ ۲ پورتی؛ gain_type یکی از Gt "
        "(ترانسدیوسر، پیش‌فرض) و Ga (در دسترس) و Gp "
        "(عملیاتی) و Gmag (بیشینهٔ در دسترس؛ بیرون از "
        "پایداری بی‌قیدوشرط NaN) و Gmsg (بیشینهٔ پایدار) "
        "است و ZS و ZL اسکالر یا بردار به‌ازای هر "
        "فرکانس‌اند.\n"
        "مثال: s = sparameters([0.1 0.05;2 0.2],1e9); "
        "g = powergain(s,25,100,'Gt')", (-1, 1))
    add("stabilityk", stabilityk,
        "k = stabilityk(s_obj)\nضریب پایداری Rollett ‏K "
        "شبکهٔ ۲ پورتی به‌ازای هر فرکانس.\n"
        "مثال: s = sparameters([0.1 0.05;2 0.2],1e9); "
        "k = stabilityk(s)", (1, 1))
    add("stabilitymu", stabilitymu,
        "mu = stabilitymu(s_obj)\nضریب پایداری μ "
        "Edwards-Sinsky شبکهٔ ۲ پورتی به‌ازای هر فرکانس؛ "
        "μ بزرگ‌تر از 1 یعنی پایداری بی‌قیدوشرط.\n"
        "مثال: s = sparameters([0.1 0.05;2 0.2],1e9); "
        "mu = stabilitymu(s)", (1, 1))

    S["cascadesparams"] = entry(
        "cascadesparams", cascadesparams_obj,
        "صورت شیئی: cascadesparams(s1_obj,s2_obj,...,Kconn) "
        "شیء sparameters برمی‌گرداند و بردار فرکانس و "
        "امپدانس مرجع همهٔ شیءها باید یکسان باشد.")
    S["deembedsparams"] = entry(
        "deembedsparams", deembedsparams_obj,
        "صورت شیئی: deembedsparams(s_obj,s1_obj,s3_obj) "
        "شیء sparameters برمی‌گرداند و بردار فرکانس و "
        "امپدانس مرجع هر سه شیء باید یکسان باشد.")
    S["snp2smp"] = entry(
        "snp2smp", snp2smp_obj,
        "صورت شیئی: snp2smp(s_obj,n2m_index,ZT) شیء "
        "sparameters برمی‌گرداند؛ n2m_index پیش‌فرض [1 2] "
        "و ZT پیش‌فرض امپدانس مرجع شیء است.")
    return S
