#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 494 differential fuzzer: Fixed-Point Designer core
(fi/sfi/ufi, fimath, numerictype, quantizer, fipref, quantize,
quantizenumeric, storedInteger, bin/hex/oct/dec/sdec,
lowerbound/upperbound, lsb, getlsb/getmsb, predicates,
setfimath/removefimath, num2bin/bin2num/num2int/int2num,
wordlength/fractionlength).  All 39 built names were absent at
lane start (3,772 builtins).

Three seeds (494494, 2718, 42).  The reference is independent:
per-element exact rational arithmetic (fractions.Fraction) for
rounding (Nearest ties to +Inf, Round ties away from zero,
Convergent ties to even, Ceiling/Floor/Zero), saturate/wrap
overflow on the stored-integer range, real-world value
slope*stored+bias, brute-force descending search for the
documented best-precision fraction length, and the documented
MathWorks defaults (fi signed 16-bit best precision, numerictype
signed 16/15, fimath Nearest/Saturate/FullPrecision with
product/sum word 32 fraction 30, quantizer fixed/floor/
saturate/[16 15], fipref RealWorldValue/full/full/Off/
ForceOff).  It never calls the implementation.  Invalid inputs
pass only on EvalError without an undefined marker.
"""
import math
from fractions import Fraction

import numpy as np

import mr

SEEDS = (494494, 2718, 42)
stats = {}


def rec(section, n_cases, n_elem, bad):
    c, e, b = stats.get(section, (0, 0, 0))
    stats[section] = (c + n_cases, e + n_elem, b + bad)


def lit(a):
    a = np.asarray(a, dtype=float)
    if a.ndim == 0:
        a = a.reshape(1, 1)
    if a.ndim == 1:
        a = a.reshape(1, -1)
    return "[" + ";".join(" ".join("%.17g" % x for x in row)
                          for row in a) + "]"


def run(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


def cmp(section, got, want, n_cases=1, tol=1e-12):
    got = np.asarray(got, dtype=float)
    want = np.asarray(want, dtype=float)
    if got.shape != want.shape:
        rec(section, n_cases, want.size, want.size)
        return
    bad = int(np.sum(np.abs(got - want) >
                     tol * np.maximum(1.0, np.abs(want))))
    rec(section, n_cases, want.size, bad)


def cmp_text(section, got, want):
    rec(section, 0, 1, 0 if got == want else 1)


def invalid(section, src):
    try:
        run(src)
        rec(section, 1, 1, 1)
    except mr.EvalError as e:
        rec(section, 1, 1, 1 if "تعریف‌نشده" in str(e) else 0)


# ---------- independent exact reference ----------
def ref_round(t, mode):
    """t: Fraction -> int stored, documented rounding rules."""
    fl = math.floor(t)
    frac = t - fl
    if mode in ("floor",):
        return fl
    if mode in ("ceiling", "ceil"):
        return fl if frac == 0 else fl + 1
    if mode in ("zero", "fix"):
        return fl if t >= 0 or frac == 0 else fl + 1
    if mode == "nearest":  # ties to +Inf
        return fl + 1 if frac >= Fraction(1, 2) else fl
    if mode == "round":  # ties away from zero
        if frac > Fraction(1, 2):
            return fl + 1
        if frac < Fraction(1, 2):
            return fl
        return fl + 1 if t >= 0 else fl
    if mode == "convergent":  # ties to even
        if frac > Fraction(1, 2):
            return fl + 1
        if frac < Fraction(1, 2):
            return fl
        return fl if fl % 2 == 0 else fl + 1
    raise AssertionError(mode)


def ref_stored(v, signed, w, slope, bias, rounding, overflow):
    lo = -(2 ** (w - 1)) if signed else 0
    hi = 2 ** (w - 1) - 1 if signed else 2 ** w - 1
    if math.isnan(v):
        return 0
    if math.isinf(v):
        if overflow == "wrap":
            return 0
        return hi if v > 0 else lo
    t = (Fraction(v) - Fraction(bias)) / Fraction(slope)
    s = ref_round(t, rounding)
    if overflow == "wrap":
        return lo + (s - lo) % (2 ** w)
    return min(hi, max(lo, s))


def ref_quant(values, signed, w, f, rounding="nearest",
              overflow="saturate"):
    slope = Fraction(1, 2 ** f) if f >= 0 else Fraction(2 ** -f)
    stored = np.array(
        [ref_stored(float(v), signed, w, slope, 0, rounding,
                    overflow) for v in np.ravel(values)],
        dtype=float).reshape(np.shape(values))
    return stored, stored * float(slope)


def ref_best_fraction(values, signed, w):
    vals = [float(v) for v in np.ravel(values)]
    if all(v == 0 for v in vals):
        return w - 1 if signed else w
    lo = -(2 ** (w - 1)) if signed else 0
    hi = 2 ** (w - 1) - 1 if signed else 2 ** w - 1
    for f in range(80, -81, -1):
        ok = True
        for v in vals:
            s = ref_round(Fraction(v) * (2 ** f), "nearest") \
                if f >= 0 else ref_round(
                    Fraction(v) / (2 ** -f), "nearest")
            if not lo <= s <= hi:
                ok = False
                break
        if ok:
            return f
    raise AssertionError("no fraction length")


FM_NAME = {"nearest": "Nearest", "ceiling": "Ceiling",
           "convergent": "Convergent", "zero": "Zero",
           "floor": "Floor", "round": "Round"}


def main():
    for seed in SEEDS:
        rng = np.random.default_rng(seed)

        # ---- fi binary-point, all fimath rounding/overflow ----
        for _ in range(90):
            signed = int(rng.random() < 0.6)
            w = int(rng.integers(2 if signed else 1, 25))
            f = int(rng.integers(-4, w + 6))
            rounding = str(rng.choice(list(FM_NAME)))
            overflow = str(rng.choice(["saturate", "wrap"]))
            scale = 2.0 ** (w - f)
            v = rng.normal(0, scale, (3, 4))
            if rng.random() < 0.4:  # exact ties
                v = (np.round(v * 2 ** f) + 0.5) * 2.0 ** (-f) \
                    if f >= 0 else v
            src = (f"F=fimath('RoundingMethod',"
                   f"'{FM_NAME[rounding]}','OverflowAction',"
                   f"'{overflow.capitalize()}');"
                   f"a=fi({lit(v)},{signed},{w},{f},F);"
                   "d=a.Data;s=storedInteger(a);wl=a.WordLength;"
                   "fl=a.FractionLength;sg=a.Signed;")
            e = run(src)
            stored, data = ref_quant(v, signed, w, f, rounding,
                                     overflow)
            cmp("fi_binary", arr(e, "d"), data)
            cmp("fi_binary", arr(e, "s"), stored, n_cases=0)
            cmp("fi_binary",
                [[arr(e, "wl")[0, 0], arr(e, "fl")[0, 0],
                  arr(e, "sg")[0, 0]]], [[w, f, signed]],
                n_cases=0)

        # ---- fi best-precision fraction length ----
        for _ in range(70):
            signed = int(rng.random() < 0.6)
            w = int(rng.integers(4, 33))
            v = rng.normal(0, 10 ** rng.uniform(-3, 3), (2, 3))
            ctor = str(rng.choice(["fi", "sfi", "ufi"]))
            if ctor == "fi":
                src = f"a=fi({lit(v)},{signed},{w});"
            else:
                signed = 1 if ctor == "sfi" else 0
                src = f"a={ctor}({lit(v)},{w});"
            src += "d=a.Data;fl=a.FractionLength;s=storedInteger(a);"
            e = run(src)
            f = ref_best_fraction(v, signed, w)
            stored, data = ref_quant(v, signed, w, f)
            cmp("fi_best", [[arr(e, "fl")[0, 0]]], [[f]])
            cmp("fi_best", arr(e, "d"), data, n_cases=0)
            cmp("fi_best", arr(e, "s"), stored, n_cases=0)

        # ---- fi slope-and-bias scaling ----
        for _ in range(50):
            signed = int(rng.random() < 0.6)
            w = int(rng.integers(4, 21))
            slope = float(rng.uniform(0.01, 5))
            bias = float(rng.normal(0, 2))
            v = rng.normal(0, 5, (2, 3))
            src = (f"a=fi({lit(v)},{signed},{w},{slope:.17g},"
                   f"{bias:.17g});d=a.Data;s=storedInteger(a);"
                   "sl=a.Slope;bi=a.Bias;")
            e = run(src)
            stored = np.array(
                [ref_stored(float(x), signed, w, slope, bias,
                            "nearest", "saturate")
                 for x in v.ravel()]).reshape(v.shape)
            cmp("fi_slopebias", arr(e, "d"), slope * stored + bias)
            cmp("fi_slopebias", arr(e, "s"), stored, n_cases=0)
            cmp("fi_slopebias",
                [[arr(e, "sl")[0, 0], arr(e, "bi")[0, 0]]],
                [[slope, bias]], n_cases=0)

        # ---- numerictype / fimath defaults and name-value ----
        for _ in range(40):
            signed = int(rng.random() < 0.5)
            w = int(rng.integers(2 if signed else 1, 33))
            f = int(rng.integers(-2, w + 3))
            pw = int(rng.integers(8, 65))
            src = ("T=numerictype();tw=T.WordLength;"
                   "tf=T.FractionLength;ts=T.Signed;"
                   f"T2=numerictype({signed},{w},{f});"
                   "t2w=T2.WordLength;t2f=T2.FractionLength;"
                   "t2s=T2.Signed;t2sl=T2.Slope;"
                   "F=fimath();mpw=F.MaxProductWordLength;"
                   "msw=F.MaxSumWordLength;ppw=F.ProductWordLength;"
                   "ppf=F.ProductFractionLength;"
                   "psw=F.SumWordLength;psf=F.SumFractionLength;"
                   f"F2=fimath('ProductWordLength',{pw});"
                   "p2w=F2.ProductWordLength;"
                   f"a=fi(pi,T2);ad=a.Data;")
            e = run(src)
            got = [arr(e, k)[0, 0] for k in
                   "tw tf ts t2w t2f t2s mpw msw ppw ppf psw psf "
                   "p2w".split()]
            want = [16, 15, 1, w, f, signed, 65535, 65535, 32, 30,
                    32, 30, pw]
            cmp("nt_fm", [got], [want])
            cmp("nt_fm", arr(e, "t2sl"), [[2.0 ** (-f)]],
                n_cases=0)
            cmp("nt_fm", arr(e, "ad"),
                ref_quant([[math.pi]], signed, w, f)[1],
                n_cases=0)
            cmp_text("nt_fm", e["F"].data[0][0]["RoundingMethod"],
                     "Nearest")
            cmp_text("nt_fm", e["F"].data[0][0]["OverflowAction"],
                     "Saturate")
            cmp_text("nt_fm", e["T"].data[0][0]["DataTypeMode"],
                     "Fixed-point: binary point scaling")

        # ---- quantizer object ----
        for _ in range(70):
            mode = str(rng.choice(["fixed", "ufixed"]))
            signed = 1 if mode == "fixed" else 0
            w = int(rng.integers(2, 21))
            f = int(rng.integers(0, w))
            rounding = str(rng.choice(
                ["ceil", "convergent", "fix", "floor", "nearest",
                 "round"]))
            overflow = str(rng.choice(["saturate", "wrap"]))
            v = rng.normal(0, 2.0 ** (w - f), (2, 4))
            src = (f"q=quantizer('{mode}','{rounding}',"
                   f"'{overflow}',[{w} {f}]);"
                   f"y=quantize(q,{lit(v)});"
                   f"yi=num2int(q,{lit(v)});"
                   "wl=wordlength(q);fl=fractionlength(q);"
                   "fmt=q.Format;")
            e = run(src)
            stored, data = ref_quant(v, signed, w, f, rounding,
                                     overflow)
            cmp("quantizer", arr(e, "y"), data)
            cmp("quantizer", arr(e, "yi"), stored, n_cases=0)
            cmp("quantizer",
                [[arr(e, "wl")[0, 0], arr(e, "fl")[0, 0]]],
                [[w, f]], n_cases=0)
            cmp("quantizer", arr(e, "fmt"), [[w, f]], n_cases=0)
            cmp_text("quantizer", e["q"].data[0][0]["DataMode"],
                     mode)
            cmp_text("quantizer", e["q"].data[0][0]["RoundMode"],
                     rounding)

        # ---- quantizer bin/int round trips (scalar) ----
        for _ in range(60):
            signed = int(rng.random() < 0.6)
            mode = "fixed" if signed else "ufixed"
            w = int(rng.integers(2, 17))
            f = int(rng.integers(0, w))
            lo = -(2 ** (w - 1)) if signed else 0
            hi = 2 ** (w - 1) - 1 if signed else 2 ** w - 1
            s = int(rng.integers(lo, hi + 1))
            v = s * 2.0 ** (-f)
            bits = format(s % (2 ** w), f"0{w}b")
            src = (f"q=quantizer('{mode}','floor','saturate',"
                   f"[{w} {f}]);b=num2bin(q,{v:.17g});"
                   f"x=bin2num(q,'{bits}');"
                   f"z=int2num(q,{s});")
            e = run(src)
            cmp_text("q_roundtrip", e["b"], bits)
            rec("q_roundtrip", 1, 0, 0)
            cmp("q_roundtrip", arr(e, "x"), [[v]], n_cases=0)
            cmp("q_roundtrip", arr(e, "z"), [[v]], n_cases=0)

        # ---- quantizenumeric, every rounding mode with ties --
        for _ in range(70):
            signed = int(rng.random() < 0.6)
            w = int(rng.integers(2 if signed else 1, 21))
            f = int(rng.integers(-3, w + 4))
            rounding = str(rng.choice(
                ["nearest", "ceil", "ceiling", "convergent",
                 "fix", "floor", "round", "zero"]))
            overflow = str(rng.choice(["saturate", "wrap"]))
            base = rng.integers(-2 ** (w - 1), 2 ** (w - 1),
                                (2, 5)).astype(float)
            v = (base + rng.choice([0.0, 0.5, -0.5],
                                   base.shape)) * 2.0 ** (-f)
            src = (f"y=quantizenumeric({lit(v)},{signed},{w},{f},"
                   f"'{rounding}','{overflow}');")
            e = run(src)
            cmp("quantizenumeric", arr(e, "y"),
                ref_quant(v, signed, w, f, rounding, overflow)[1])

        # ---- bounds, lsb, representations, bits ----
        for _ in range(60):
            signed = int(rng.random() < 0.6)
            w = int(rng.integers(2 if signed else 1, 25))
            f = int(rng.integers(-3, w + 4))
            lo = -(2 ** (w - 1)) if signed else 0
            hi = 2 ** (w - 1) - 1 if signed else 2 ** w - 1
            s = int(rng.integers(lo, hi + 1))
            v = s * 2.0 ** (-f)
            u = s % (2 ** w)
            src = (f"T=numerictype({signed},{w},{f});"
                   "lb=lowerbound(T);ub=upperbound(T);"
                   "lbd=lb.Data;ubd=ub.Data;"
                   f"a=fi({v:.17g},{signed},{w},{f});"
                   "l=lsb(a);gl=getlsb(a);gm=getmsb(a);"
                   "bn=bin(a);hx=hex(a);oc=oct(a);dc=dec(a);"
                   "sd=sdec(a);")
            e = run(src)
            cmp("bounds_repr",
                [[arr(e, "lbd")[0, 0], arr(e, "ubd")[0, 0],
                  arr(e, "l")[0, 0], arr(e, "gl")[0, 0],
                  arr(e, "gm")[0, 0]]],
                [[lo * 2.0 ** (-f), hi * 2.0 ** (-f),
                  2.0 ** (-f), u & 1, (u >> (w - 1)) & 1]])
            cmp_text("bounds_repr", e["bn"], format(u, f"0{w}b"))
            cmp_text("bounds_repr", e["hx"],
                     format(u, f"0{(w + 3) // 4}X"))
            cmp_text("bounds_repr", e["oc"],
                     format(u, f"0{(w + 2) // 3}o"))
            cmp_text("bounds_repr", e["dc"], str(u))
            cmp_text("bounds_repr", e["sd"], str(s))

        # ---- predicates, fipref, set/remove fimath ----
        for _ in range(30):
            src = ("a=fi(pi,1,8,3);F=fimath();q=quantizer();"
                   "P=fipref();T=numerictype(0,8,4);"
                   "p1=isfi(a);p2=isfi(q);p3=isfimath(F);"
                   "p4=isquantizer(q);p5=isfipref(P);"
                   "p6=isfimathlocal(a);a2=setfimath(a,F);"
                   "p7=isfimathlocal(a2);a3=removefimath(a2);"
                   "p8=isfimathlocal(a3);p9=issigned(a);"
                   "p10=issigned(T);p11=isfixed(a);"
                   "p12=isscalingbinarypoint(a);"
                   "p13=isslopebiasscaled(a);"
                   "a4=fi(pi,1,16,3,2);p14=isslopebiasscaled(a4);")
            e = run(src)
            got = [float(arr(e, f"p{i}")[0, 0])
                   for i in range(1, 15)]
            want = [1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 0, 1]
            cmp("predicates", [got], [want])
            pd = e["P"].data[0][0]
            for key, val in (("NumberDisplay", "RealWorldValue"),
                             ("NumericTypeDisplay", "full"),
                             ("FimathDisplay", "full"),
                             ("LoggingMode", "Off"),
                             ("DataTypeOverride", "ForceOff")):
                cmp_text("predicates", pd[key], val)
            qd = e["q"].data[0][0]
            cmp_text("predicates", qd["DataMode"], "fixed")
            cmp_text("predicates", qd["RoundMode"], "floor")
            cmp_text("predicates", qd["OverflowMode"], "saturate")
            cmp("predicates", np.asarray(qd["Format"], float),
                [[16, 15]], n_cases=0)

        # ---- complex quantizenumeric (documented support) ----
        for _ in range(30):
            signed = int(rng.random() < 0.5)
            w = int(rng.integers(4, 17))
            f = int(rng.integers(0, w))
            re = rng.normal(0, 2, (1, 4))
            im = rng.normal(0, 2, (1, 4))
            src = (f"y=quantizenumeric({lit(re)}+1i*{lit(im)},"
                   f"{signed},{w},{f});yr=real(y);yi=imag(y);")
            e = run(src)
            cmp("complex", arr(e, "yr"),
                ref_quant(re, signed, w, f)[1])
            cmp("complex", arr(e, "yi"),
                ref_quant(im, signed, w, f)[1], n_cases=0)

    # ---- documented non-finite fi mapping (once) ----
    e = run("a=fi([inf -inf nan],1,8,4);d=a.Data;"
            "F=fimath('OverflowAction','Wrap');"
            "b=fi([inf -inf nan],1,8,4,F);d2=b.Data;")
    cmp("nonfinite", arr(e, "d"),
        [[127 * 2.0 ** -4, -128 * 2.0 ** -4, 0]])
    cmp("nonfinite", arr(e, "d2"), [[0, 0, 0]], n_cases=0)

    # ---- invalid inputs (once, seed-independent) ----
    for src in (
            "a=fi(pi,1,1,0);",
            "a=fi(pi,1,0,0);",
            "a=fi(pi,2,8,3);",
            "a=fi(pi,1,8,70000);",
            "a=fi(pi,1,16,-3,2);",
            "a=fi(pi,1,16,2.5,1,2);",
            "a=fi(inf);",
            "T=numerictype(1,8,3,'WordLength',0);",
            "F=fimath('RoundingMethod','Bankers');",
            "F=fimath('OverflowAction','Error');",
            "F=fimath('ProductMode','KeepAll');",
            "q=quantizer('fixed','floor','saturate',[4 4]);",
            "q=quantizer('fixed','bankers','saturate',[4 3]);",
            "q=quantizer('bogus');",
            "y=quantize(quantizer('float','floor',[6 3]),1);",
            "y=quantizenumeric(pi,1,8,3,'bankers');",
            "y=quantizenumeric(pi,1,8,3,'nearest','error');",
            "x=bin2num(quantizer([3 2]),'1111');",
            "x=bin2num(quantizer([3 2]),'112');",
            "x=int2num(quantizer([3 2]),99);",
            "s=storedInteger(fi(1,0,65,0));",
            "y=lowerbound(numerictype(1,8));",
            "P=fipref('NumberDisplay','roman');",
            "a=setfimath(fi(pi),quantizer());",
            "y=lsb(3);",
    ):
        invalid("invalid", src)

    total_c = total_e = total_b = 0
    print("| section | cases | elements | mismatches |")
    print("|---|---:|---:|---:|")
    for section in sorted(stats):
        c, e, b = stats[section]
        total_c += c
        total_e += e
        total_b += b
        print(f"| {section} | {c} | {e} | {b} |")
    print(f"| **total** | **{total_c}** | **{total_e}** | "
          f"**{total_b}** |")


if __name__ == "__main__":
    main()
