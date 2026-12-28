"""گام ۴۵۴ — هستهٔ Bioinformatics Toolbox که در خانه نبود (Lane 2).

شاهد (fuzz_454.py، سه بذر 454454 و 2718 و 42): فازینگ
دیفرانسیلی در برابر قراردادهای مستند MathWorks و جدول‌های
استانداردی که بر آن‌ها استوارند و مستقل در اسکریپت فازر
پیاده شده‌اند: ترتیب‌های صحیح آمینواسید و نوکلئوتید از
aminolookup و baselookup، جدول‌های کد ژنتیکی NCBI، ماتریس
BLOSUM50 با واحد 1/3 بیت و مثال‌های مستند swalign،
برنامه‌ریزی پویای Needleman-Wunsch و Smith-Waterman با
جریمهٔ شکاف آفین، بار Henderson-Hasselbalch با pKهای مستند
isoelectric، و ترکیب اتمی باقی‌مانده‌ها. پیش از این گام هر
۲۸ نام زیر غایب بودند و هر ۱۳٬۴۹۳ عنصر (۴۷۴ کیس) ناهمخوان
بود؛ جزئیات و عدد پسین در fuzz454-fa.md.

نام‌ها: aa2int و aa2nt و dna2rna و rna2dna و int2aa و
int2nt و nt2aa و nt2int و seqcomplement و seqrcomplement و
seqreverse و aacount و basecount و codoncount و dimercount
و nmercount و codonbias و cpgisland و seqwordcount و
aminolookup و baselookup و geneticcode و revgeneticcode و
atomiccomp و molweight و isoelectric و nwalign و swalign.
نام‌های base2int و int2base و seqalign تابع مستند
Bioinformatics نیستند و ساخته نشدند؛ صورت مستند nt2int و
int2nt است.

قراردادهای پین‌شده (MATLAB زنده وارسی نشده است): ورودی
رشتهٔ نویسه‌ای یا اسکالر رشته‌ای یا بردار صحیح یا ساختار با
میدان Sequence است و صورت خروجی از صورت ورودی پیروی
می‌کند؛ مکمل A برابر U است اگر U در توالی باشد وگرنه T؛
nt2aa کدون مبهم را اگر همهٔ امکان‌ها یک آمینواسید بدهند
حل می‌کند وگرنه X می‌نهد و کدون ناقص پایانی نادیده است؛
aa2nt برای آمینواسید چندکدونی، چنان‌که مستند است، کدون را
تصادفی برمی‌گزیند و توالی دقیق RNG متلب بازتولید نمی‌شود؛
geneticcode ساختار کدون به آمینواسید و revgeneticcode
ساختار اختصار سه‌حرفی به سلول ستونی کدون‌هاست؛ nmercount
سلول N در 2 از واژه‌های دیده‌شدهٔ مرتب لغت‌نامه‌ای و
شمارش آن‌هاست؛ cpgisland هر پایهٔ پوشیده از پنجرهٔ واجد
شرایط را نشان می‌کند و رشته‌های پیوستهٔ دست‌کم IslandSize
را گزارش می‌دهد؛ هم‌ترازی به جای آرایهٔ نویسه‌ای 3 در N،
که خانه ندارد، سلول 3 در 1 از سه سطر برمی‌گرداند (ماندهٔ
D1 گام ۴۵۷)؛ ماتریس نام‌دار BLOSUM50 و BLOSUM62 و PAM250
و DAYHOFF و GONNET و NUC44 است (گام ۴۵۷، compat457-fa.md)
و NUC44 با قاعدهٔ
مجموعه‌ای مستندش (تطابق 5، ناتطابق ‎-4، عضویت دوتایی ‎+1،
عضویت سه‌تایی ‎-1، N برابر ‎-2) ساخته می‌شود؛ گزینه‌های
نمودار (Chart و Pie و Figure و Plot و Showscore) پذیرفته و
بی‌نمایش‌اند.
"""

import itertools
import math
import random


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    cat = "بیوانفورماتیک و توالی"

    AA = "ARNDCQEGHILKMFPSTWYVBZX*-"
    AA20 = AA[:20]
    NT_INT = "ACGTRYKMWSBDHVN-"   # integer order 1..16
    NT_CHARS = set(NT_INT) | {"U", "X"}
    BASES = "ACGT"
    AMB = {"R": "AG", "Y": "CT", "K": "GT", "M": "AC",
           "S": "CG", "W": "AT", "B": "CGT", "D": "AGT",
           "H": "ACT", "V": "ACG", "N": "ACGT", "X": "ACGT"}
    COMP = {"A": "T", "C": "G", "G": "C", "T": "A", "U": "A",
            "R": "Y", "Y": "R", "K": "M", "M": "K", "S": "S",
            "W": "W", "B": "V", "D": "H", "H": "D", "V": "B",
            "N": "N", "X": "N", "-": "-"}
    ABBR = ("Ala Arg Asn Asp Cys Gln Glu Gly His Ile Leu Lys "
            "Met Phe Pro Ser Thr Trp Tyr Val Asx Glx Xaa "
            "END GAP").split()
    AANAME = ["Alanine", "Arginine", "Asparagine",
              "Aspartic acid", "Cysteine", "Glutamine",
              "Glutamic acid", "Glycine", "Histidine",
              "Isoleucine", "Leucine", "Lysine", "Methionine",
              "Phenylalanine", "Proline", "Serine",
              "Threonine", "Tryptophan", "Tyrosine", "Valine",
              "Asparagine or Aspartic acid",
              "Glutamine or Glutamic acid", "Any amino acid",
              "Termination codon", "Gap of unknown length"]
    NTNAME = {"A": "Adenine", "C": "Cytosine", "G": "Guanine",
              "T": "Thymine", "U": "Uracil", "R": "Purine",
              "Y": "Pyrimidine", "K": "Keto", "M": "Amino",
              "S": "Strong", "W": "Weak", "B": "Not A",
              "D": "Not C", "H": "Not G", "V": "Not T",
              "N": "Any nucleotide", "-": "Gap"}
    _B1 = "T" * 16 + "C" * 16 + "A" * 16 + "G" * 16
    _B2 = "TTTTCCCCAAAAGGGG" * 4
    _B3 = "TCAG" * 16
    CODONS_NCBI = [a + b + c
                   for a, b, c in zip(_B1, _B2, _B3)]
    GCODES = {
        1: ("FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSS"
            "RRVVVVAAAADDEEGGGG",
            "---M------**--*----M---------------M----------"
            "------------------"),
        2: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIMMTTTTNNKKSS"
            "**VVVVAAAADDEEGGGG",
            "----------**--------------------MMMM--------"
            "--**---M------------"),
        3: ("FFLLSSSSYY**CCWWTTTTPPPPHHQQRRRRIIMMTTTTNNKKSS"
            "RRVVVVAAAADDEEGGGG",
            "----------**----------------------MM---------"
            "------M------------"),
        4: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIIMTTTTNNKKSS"
            "RRVVVVAAAADDEEGGGG",
            "--MM------**-------M------------MMMM---------"
            "------M------------"),
        5: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIMMTTTTNNKKSS"
            "SSVVVVAAAADDEEGGGG",
            "---M------**--------------------MMMM---------"
            "------M------------"),
        6: ("FFLLSSSSYYQQCC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSS"
            "RRVVVVAAAADDEEGGGG",
            "--------------*--------------------M----------"
            "------------------"),
        9: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIIMTTTTNNNKSS"
            "SSVVVVAAAADDEEGGGG",
            "----------**-----------------------M---------"
            "------M------------"),
        10: ("FFLLSSSSYY**CCCWLLLLPPPPHHQQRRRRIIIMTTTTNNKKS"
             "SRRVVVVAAAADDEEGGGG",
             "----------**-----------------------M----------"
             "------------------"),
        11: ("FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKS"
             "SRRVVVVAAAADDEEGGGG",
             "---M------**--*----M------------MMMM---------"
             "------M------------"),
        12: ("FFLLSSSSYY**CC*WLLLSPPPPHHQQRRRRIIIMTTTTNNKKS"
             "SRRVVVVAAAADDEEGGGG",
             "----------**--*----M---------------M----------"
             "------------------"),
        13: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIMMTTTTNNKKS"
             "SGGVVVVAAAADDEEGGGG",
             "---M------**----------------------MM---------"
             "------M------------"),
        14: ("FFLLSSSSYYY*CCWWLLLLPPPPHHQQRRRRIIIMTTTTNNNKS"
             "SSSVVVVAAAADDEEGGGG",
             "-----------*-----------------------M----------"
             "------------------"),
        15: ("FFLLSSSSYY*QCC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKS"
             "SRRVVVVAAAADDEEGGGG",
             "----------*---*--------------------M----------"
             "------------------"),
        16: ("FFLLSSSSYY*LCC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKS"
             "SRRVVVVAAAADDEEGGGG",
             "----------*---*--------------------M----------"
             "------------------"),
        21: ("FFLLSSSSYY**CCWWLLLLPPPPHHQQRRRRIIMMTTTTNNNKS"
             "SSSVVVVAAAADDEEGGGG",
             "----------**-----------------------M---------"
             "------M------------"),
        22: ("FFLLSS*SYY*LCC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKS"
             "SRRVVVVAAAADDEEGGGG",
             "------*---*---*--------------------M----------"
             "------------------"),
        23: ("FF*LSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKS"
             "SRRVVVVAAAADDEEGGGG",
             "--*-------**--*-----------------M--M---------"
             "------M------------"),
    }
    CODE_NAMES = {
        1: "Standard", 2: "Vertebrate Mitochondrial",
        3: "Yeast Mitochondrial",
        4: "Mold Mitochondrial",
        5: "Invertebrate Mitochondrial",
        6: "Ciliate Nuclear", 9: "Echinoderm Mitochondrial",
        10: "Euplotid Nuclear", 11: "Bacterial",
        12: "Alternative Yeast Nuclear",
        13: "Ascidian Mitochondrial",
        14: "Flatworm Mitochondrial",
        15: "Blepharisma Nuclear",
        16: "Chlorophycean Mitochondrial",
        21: "Trematode Mitochondrial",
        22: "Scenedesmus Obliquus Mitochondrial",
        23: "Thraustochytrium Mitochondrial",
    }
    BLOSUM50 = np.array([
        [5, -2, -1, -2, -1, -1, -1, 0, -2, -1, -2, -1, -1, -3, -1, 1, 0, -3, -2, 0, -2, -1, -1, -5],
        [-2, 7, -1, -2, -4, 1, 0, -3, 0, -4, -3, 3, -2, -3, -3, -1, -1, -3, -1, -3, -1, 0, -1, -5],
        [-1, -1, 7, 2, -2, 0, 0, 0, 1, -3, -4, 0, -2, -4, -2, 1, 0, -4, -2, -3, 4, 0, -1, -5],
        [-2, -2, 2, 8, -4, 0, 2, -1, -1, -4, -4, -1, -4, -5, -1, 0, -1, -5, -3, -4, 5, 1, -1, -5],
        [-1, -4, -2, -4, 13, -3, -3, -3, -3, -2, -2, -3, -2, -2, -4, -1, -1, -5, -3, -1, -3, -3, -2, -5],
        [-1, 1, 0, 0, -3, 7, 2, -2, 1, -3, -2, 2, 0, -4, -1, 0, -1, -1, -1, -3, 0, 4, -1, -5],
        [-1, 0, 0, 2, -3, 2, 6, -3, 0, -4, -3, 1, -2, -3, -1, -1, -1, -3, -2, -3, 1, 5, -1, -5],
        [0, -3, 0, -1, -3, -2, -3, 8, -2, -4, -4, -2, -3, -4, -2, 0, -2, -3, -3, -4, -1, -2, -2, -5],
        [-2, 0, 1, -1, -3, 1, 0, -2, 10, -4, -3, 0, -1, -1, -2, -1, -2, -3, 2, -4, 0, 0, -1, -5],
        [-1, -4, -3, -4, -2, -3, -4, -4, -4, 5, 2, -3, 2, 0, -3, -3, -1, -3, -1, 4, -4, -3, -1, -5],
        [-2, -3, -4, -4, -2, -2, -3, -4, -3, 2, 5, -3, 3, 1, -4, -3, -1, -2, -1, 1, -4, -3, -1, -5],
        [-1, 3, 0, -1, -3, 2, 1, -2, 0, -3, -3, 6, -2, -4, -1, 0, -1, -3, -2, -3, 0, 1, -1, -5],
        [-1, -2, -2, -4, -2, 0, -2, -3, -1, 2, 3, -2, 7, 0, -3, -2, -1, -1, 0, 1, -3, -1, -1, -5],
        [-3, -3, -4, -5, -2, -4, -3, -4, -1, 0, 1, -4, 0, 8, -4, -3, -2, 1, 4, -1, -4, -4, -2, -5],
        [-1, -3, -2, -1, -4, -1, -1, -2, -2, -3, -4, -1, -3, -4, 10, -1, -1, -4, -3, -3, -2, -1, -2, -5],
        [1, -1, 1, 0, -1, 0, -1, 0, -1, -3, -3, 0, -2, -3, -1, 5, 2, -4, -2, -2, 0, 0, -1, -5],
        [0, -1, 0, -1, -1, -1, -1, -2, -2, -1, -1, -1, -1, -2, -1, 2, 5, -3, -2, 0, 0, -1, 0, -5],
        [-3, -3, -4, -5, -5, -1, -3, -3, -3, -3, -2, -3, -1, 1, -4, -4, -3, 15, 2, -3, -5, -2, -3, -5],
        [-2, -1, -2, -3, -3, -1, -2, -3, 2, -1, -1, -2, 0, 4, -3, -2, -2, 2, 8, -1, -3, -2, -1, -5],
        [0, -3, -3, -4, -1, -3, -3, -4, -4, 4, 1, -3, 1, -1, -3, -2, 0, -3, -1, 5, -4, -3, -1, -5],
        [-2, -1, 4, 5, -3, 0, 1, -1, 0, -4, -4, 0, -3, -4, -2, 0, 0, -5, -3, -4, 5, 2, -1, -5],
        [-1, 0, 0, 1, -3, 4, 5, -2, 0, -3, -3, 1, -1, -4, -1, 0, -1, -2, -2, -3, 2, 5, -1, -5],
        [-1, -1, -1, -1, -2, -1, -1, -2, -1, -1, -1, -1, -1, -2, -2, -1, 0, -3, -1, -1, -1, -1, -1, -5],
        [-5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, -5, 1],
    ], float)
    FORMULA = {
        "A": (3, 7, 1, 2, 0), "R": (6, 14, 4, 2, 0),
        "N": (4, 8, 2, 3, 0), "D": (4, 7, 1, 4, 0),
        "C": (3, 7, 1, 2, 1), "Q": (5, 10, 2, 3, 0),
        "E": (5, 9, 1, 4, 0), "G": (2, 5, 1, 2, 0),
        "H": (6, 9, 3, 2, 0), "I": (6, 13, 1, 2, 0),
        "L": (6, 13, 1, 2, 0), "K": (6, 14, 2, 2, 0),
        "M": (5, 11, 1, 2, 1), "F": (9, 11, 1, 2, 0),
        "P": (5, 9, 1, 2, 0), "S": (3, 7, 1, 3, 0),
        "T": (4, 9, 1, 3, 0), "W": (11, 12, 2, 2, 0),
        "Y": (9, 11, 1, 3, 0), "V": (5, 11, 1, 2, 0),
    }
    ATOMW = np.array([12.011, 1.00794, 14.0067, 15.9994,
                      32.065])

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct_of(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def scalar(name, v, what):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray)):
            err(name, f"{what} عددی اسکالر است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی اسکالر است")
        if a.size != 1 or not np.all(np.isfinite(a)):
            err(name, f"{what} عددی اسکالر متناهی است")
        return float(a.ravel()[0])

    def bool_opt(name, v, what):
        t = text_of(v)
        if t is not None:
            s = t.strip().lower()
            if s in ("true", "on"):
                return True
            if s in ("false", "off"):
                return False
            err(name, f"{what} منطقی است")
        x = scalar(name, v, what)
        if x not in (0.0, 1.0):
            err(name, f"{what} منطقی اسکالر است")
        return bool(x)

    def text_opt(name, v, what, allowed=None):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        t = t.strip()
        if allowed is not None:
            for a in allowed:
                if t.lower() == a.lower():
                    return a
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " است")
        return t

    def parse_seq(name, v, kind):
        """Return (upper text, form); kind 'aa' or 'nt'."""
        if isinstance(v, StructArray):
            if v.shape != (1, 1) or \
                    "Sequence" not in v.fields:
                err(name, "ساختار میدان Sequence می‌خواهد")
            return parse_seq(name, v.data[0][0]["Sequence"],
                             kind)
        t = text_of(v)
        if t is not None:
            s = t.strip().upper()
            valid = set(AA) if kind == "aa" else NT_CHARS
            bad = [c for c in s if c not in valid]
            if bad:
                err(name, f"نویسهٔ نامعتبر {bad[0]!r} در توالی")
            return s, "char"
        if isinstance(v, CellArray):
            err(name, "توالی رشته یا بردار صحیح یا ساختار است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, "توالی رشته یا بردار صحیح یا ساختار است")
        if a.ndim > 2 or (a.ndim == 2 and 1 not in a.shape) \
                or not np.all(np.isfinite(a)) \
                or np.any(a != np.round(a)):
            err(name, "بردار صحیح توالی برداری از عدد صحیح است")
        hi = 25 if kind == "aa" else 16
        if np.any(a < 1) or np.any(a > hi):
            err(name, f"عدد صحیح توالی میان 1 و {hi} است")
        table = AA if kind == "aa" else NT_INT
        return "".join(table[int(x) - 1]
                       for x in a.ravel()), "int"

    def emit(text, form, kind):
        if form == "int":
            table = AA if kind == "aa" else NT_INT
            vals = []
            for c in text:
                if kind == "nt" and c == "U":
                    vals.append(4)
                elif kind == "nt" and c == "X":
                    vals.append(15)
                else:
                    vals.append(table.index(c) + 1)
            return np.array([vals], float)
        return text

    def need_args(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def code_num(name, v):
        t = text_of(v)
        if t is not None:
            s = t.strip().lower()
            for num, nm in CODE_NAMES.items():
                if s == nm.lower() or \
                        (len(s) >= 2
                         and nm.lower().startswith(s)):
                    return num
            err(name, "نام کد ژنتیکی شناخته‌شده نیست")
        x = scalar(name, v, "GeneticCode")
        if x != int(x) or int(x) not in GCODES:
            err(name, "شمارهٔ کد ژنتیکی معتبر نیست")
        return int(x)

    def code_map(num):
        aas, starts = GCODES[num]
        return ({c: a for c, a in zip(CODONS_NCBI, aas)},
                {c for c, s in zip(CODONS_NCBI, starts)
                 if s == "M"})

    def complement(s):
        rna = "U" in s
        return "".join(
            "U" if c == "A" and rna else COMP[c] for c in s)

    # ---------- conversions ----------

    def make_convert(name, kind, fn):
        def f(it, a):
            need_args(name, a, 1, 1)
            s, form = parse_seq(name, a[0], kind)
            return emit(fn(name, s), form, kind)
        return f

    def b_aa2int(it, a):
        need_args("aa2int", a, 1)
        opts = name_value("aa2int", list(a[1:]), ["Unknown"])
        unknown = None
        if "Unknown" in opts:
            v = opts["Unknown"]
            t = text_of(v)
            if t is not None:
                u = t.strip().upper()
                if len(u) != 1 or u not in AA:
                    err("aa2int", "Unknown یک آمینواسید است")
                unknown = AA.index(u) + 1
            else:
                x = scalar("aa2int", v, "Unknown")
                if x != int(x) or not 1 <= x <= 25:
                    err("aa2int", "Unknown میان 1 و 25 است")
                unknown = int(x)
        t = text_of(a[0])
        if t is None and not isinstance(a[0], StructArray):
            err("aa2int", "ورودی رشته یا ساختار است")
        if isinstance(a[0], StructArray):
            if a[0].shape != (1, 1) or \
                    "Sequence" not in a[0].fields:
                err("aa2int", "ساختار میدان Sequence می‌خواهد")
            t = text_of(a[0].data[0][0]["Sequence"])
            if t is None:
                err("aa2int", "Sequence رشته است")
        s = t.strip().upper()
        vals = []
        for c in s:
            if c in AA:
                vals.append(AA.index(c) + 1)
            elif unknown is not None:
                vals.append(unknown)
            else:
                err("aa2int", f"نویسهٔ نامعتبر {c!r}")
        return np.array([vals], float)

    def b_int2aa(it, a):
        need_args("int2aa", a, 1, 1)
        s, _ = parse_seq("int2aa", a[0], "aa")
        return s

    def b_int2nt(it, a):
        need_args("int2nt", a, 1, 1)
        s, _ = parse_seq("int2nt", a[0], "nt")
        return s

    def b_nt2int(it, a):
        need_args("nt2int", a, 1, 1)
        s, _ = parse_seq("nt2int", a[0], "nt")
        return emit(s, "int", "nt")

    def dna2rna_fn(name, s):
        if "U" in s:
            err(name, "توالی DNA حرف U ندارد")
        return s.replace("T", "U")

    def rna2dna_fn(name, s):
        if "T" in s:
            err(name, "توالی RNA حرف T ندارد")
        return s.replace("U", "T")

    # ---------- translation ----------

    def translate(name, seq, code, frame, alt):
        cmap, starts = code_map(code)
        s = seq.replace("U", "T")[frame - 1:]
        if "-" in s:
            for i in range(0, len(s) - 2, 3):
                cod = s[i:i + 3]
                if "-" in cod and cod != "---":
                    err(name, "شکاف فقط کدون کامل --- است")
        out = []
        for i in range(0, len(s) - 2, 3):
            cod = s[i:i + 3]
            if cod == "---":
                out.append("-")
                continue
            opts = {cmap["".join(p)] for p in
                    itertools.product(
                        *[AMB.get(ch, ch) for ch in cod])}
            aa = opts.pop() if len(opts) == 1 else "X"
            if i == 0 and alt and cod in starts:
                aa = "M"
            out.append(aa)
        return "".join(out)

    def b_nt2aa(it, a):
        need_args("nt2aa", a, 1)
        opts = name_value("nt2aa", list(a[1:]),
                          ["Frame", "GeneticCode",
                           "AlternativeStartCodons"])
        code = code_num("nt2aa", opts["GeneticCode"]) \
            if "GeneticCode" in opts else 1
        alt = bool_opt("nt2aa",
                       opts["AlternativeStartCodons"],
                       "AlternativeStartCodons") \
            if "AlternativeStartCodons" in opts else True
        s, form = parse_seq("nt2aa", a[0], "nt")
        frame = opts.get("Frame", 1)
        t = text_of(frame)
        if t is not None:
            if t.strip().lower() != "all":
                err("nt2aa", "Frame برابر 1 یا 2 یا 3 یا "
                    "'all' است")
            if "-" in s:
                err("nt2aa", "Frame 'all' با شکاف نمی‌آید")
            rows = [[translate("nt2aa", s, code, fr, alt)]
                    for fr in (1, 2, 3)]
            return CellArray(rows)
        x = scalar("nt2aa", frame, "Frame")
        if x not in (1.0, 2.0, 3.0):
            err("nt2aa", "Frame برابر 1 یا 2 یا 3 است")
        aa = translate("nt2aa", s, code, int(x), alt)
        return emit(aa, form, "aa")

    def b_aa2nt(it, a):
        need_args("aa2nt", a, 1)
        opts = name_value("aa2nt", list(a[1:]),
                          ["GeneticCode", "Alphabet"])
        code = code_num("aa2nt", opts["GeneticCode"]) \
            if "GeneticCode" in opts else 1
        alpha = text_opt("aa2nt", opts["Alphabet"],
                         "Alphabet", ["DNA", "RNA"]) \
            if "Alphabet" in opts else "DNA"
        s, form = parse_seq("aa2nt", a[0], "aa")
        cmap, _ = code_map(code)
        by_aa = {}
        for cod in sorted(cmap):
            by_aa.setdefault(cmap[cod], []).append(cod)
        out = []
        for c in s:
            if c == "-":
                out.append("---")
            elif c == "B":
                out.append(random.choice(
                    by_aa[random.choice("ND")]))
            elif c == "Z":
                out.append(random.choice(
                    by_aa[random.choice("QE")]))
            elif c == "X":
                out.append(random.choice(sorted(cmap)))
            else:
                out.append(random.choice(by_aa[c]))
        nt = "".join(out)
        if alpha == "RNA":
            nt = nt.replace("T", "U")
        return emit(nt, form, "nt")

    def b_geneticcode(it, a):
        need_args("geneticcode", a, 0, 1)
        code = code_num("geneticcode", a[0]) if a else 1
        cmap, _ = code_map(code)
        return struct_of({c: cmap[c] for c in sorted(cmap)})

    def b_revgeneticcode(it, a):
        need_args("revgeneticcode", a, 0, 1)
        code = code_num("revgeneticcode", a[0]) if a else 1
        cmap, _ = code_map(code)
        d = {}
        for ch in AA20 + "*":
            codons = [c for c in sorted(cmap)
                      if cmap[c] == ch]
            if codons:
                d[ABBR[AA.index(ch)]] = CellArray(
                    [[c] for c in codons])
        return struct_of(d)

    # ---------- counts ----------

    def amb_mode(name, opts):
        if "Ambiguous" not in opts:
            return "ignore"
        return text_opt(name, opts["Ambiguous"], "Ambiguous",
                        ["ignore", "bundle", "prorate",
                         "individual", "warn"])

    def chart_opt(name, opts, key="Chart"):
        if key in opts:
            text_opt(name, opts[key], key, ["pie", "bar"])

    def b_basecount(it, a):
        need_args("basecount", a, 1)
        opts = name_value("basecount", list(a[1:]),
                          ["Ambiguous", "Gaps", "Chart"])
        chart_opt("basecount", opts)
        mode = amb_mode("basecount", opts)
        gaps = bool_opt("basecount", opts["Gaps"], "Gaps") \
            if "Gaps" in opts else False
        s, _ = parse_seq("basecount", a[0], "nt")
        plain = s.replace("U", "T")
        d = {b: float(plain.count(b)) for b in BASES}
        amb = [c for c in s if c in AMB]
        if mode == "bundle":
            d["Ambiguous"] = float(len(amb))
        elif mode == "prorate":
            for c in amb:
                for b in AMB[c]:
                    d[b] += 1.0 / len(AMB[c])
        elif mode == "individual":
            for c in "RYKMWSBDHVN":
                d[c] = float(s.count(c)
                             + (s.count("X") if c == "N"
                                else 0))
        if gaps:
            d["Gaps"] = float(s.count("-"))
        return struct_of(d)

    def b_aacount(it, a):
        need_args("aacount", a, 1)
        opts = name_value("aacount", list(a[1:]),
                          ["Ambiguous", "Gaps", "Chart"])
        chart_opt("aacount", opts)
        mode = amb_mode("aacount", opts)
        gaps = bool_opt("aacount", opts["Gaps"], "Gaps") \
            if "Gaps" in opts else False
        s, _ = parse_seq("aacount", a[0], "aa")
        d = {c: float(s.count(c)) for c in AA20}
        if mode == "bundle":
            d["Ambiguous"] = float(
                s.count("B") + s.count("Z") + s.count("X"))
        elif mode == "prorate":
            d["N"] += 0.5 * s.count("B")
            d["D"] += 0.5 * s.count("B")
            d["Q"] += 0.5 * s.count("Z")
            d["E"] += 0.5 * s.count("Z")
            for c in AA20:
                d[c] += s.count("X") / 20.0
        elif mode == "individual":
            for c in "BZX":
                d[c] = float(s.count(c))
        if gaps:
            d["Gaps"] = float(s.count("-"))
        return struct_of(d)

    def b_dimercount(it, a):
        need_args("dimercount", a, 1)
        opts = name_value("dimercount", list(a[1:]),
                          ["Chart"])
        chart_opt("dimercount", opts)
        s, _ = parse_seq("dimercount", a[0], "nt")
        plain = s.replace("U", "T")
        dimers = [x + y for x in BASES for y in BASES]
        d = {dm: float(sum(
            1 for i in range(len(plain) - 1)
            if plain[i:i + 2] == dm)) for dm in dimers}
        d["Others"] = float(sum(
            1 for i in range(len(plain) - 1)
            if plain[i:i + 2] not in dimers))
        return struct_of(d)

    def framed_codons(name, a, opts):
        frame = 1
        if "Frame" in opts:
            x = scalar(name, opts["Frame"], "Frame")
            if x not in (1.0, 2.0, 3.0):
                err(name, "Frame برابر 1 یا 2 یا 3 است")
            frame = int(x)
        rev = bool_opt(name, opts["Reverse"], "Reverse") \
            if "Reverse" in opts else False
        s, _ = parse_seq(name, a, "nt")
        s = s.replace("U", "T")
        if rev:
            s = complement(s)[::-1]
        s = s[frame - 1:]
        return [s[i:i + 3] for i in range(0, len(s) - 2, 3)]

    def b_codoncount(it, a):
        need_args("codoncount", a, 1)
        opts = name_value("codoncount", list(a[1:]),
                          ["Frame", "Reverse", "Ambiguous",
                           "Figure", "GeneticCode"])
        if "Figure" in opts:
            bool_opt("codoncount", opts["Figure"], "Figure")
        if "GeneticCode" in opts:
            v = opts["GeneticCode"]
            t = text_of(v)
            if t is None or t.strip().lower() != "none":
                code_num("codoncount", v)
        mode = amb_mode("codoncount", opts)
        if mode in ("individual", "warn"):
            mode = "ignore"
        codons = framed_codons("codoncount", a[0], opts)
        allc = ["".join(p) for p in
                itertools.product(BASES, repeat=3)]
        d = {c: 0.0 for c in allc}
        amb = 0
        for cod in codons:
            if all(ch in BASES for ch in cod):
                d[cod] += 1
            elif mode == "bundle":
                amb += 1
            elif mode == "prorate" and "-" not in cod:
                poss = ["".join(p) for p in itertools.product(
                    *[AMB.get(ch, ch) for ch in cod])]
                for p in poss:
                    d[p] += 1.0 / len(poss)
        if mode == "bundle":
            d["Ambiguous"] = float(amb)
        arr = np.zeros((4, 4, 4))
        for c in allc:
            arr[BASES.index(c[0]), BASES.index(c[1]),
                BASES.index(c[2])] = d[c]
        return multi_out(it, [struct_of(d), arr])

    def b_codonbias(it, a):
        need_args("codonbias", a, 1)
        opts = name_value("codonbias", list(a[1:]),
                          ["GeneticCode", "Frame", "Reverse",
                           "Ambiguous", "Pie"])
        if "Pie" in opts:
            bool_opt("codonbias", opts["Pie"], "Pie")
        mode = amb_mode("codonbias", opts)
        if mode != "ignore":
            err("codonbias", "Ambiguous فقط 'ignore' است")
        code = code_num("codonbias", opts["GeneticCode"]) \
            if "GeneticCode" in opts else 1
        codons = [c for c in framed_codons("codonbias",
                                           a[0], opts)
                  if all(ch in BASES for ch in c)]
        cmap, _ = code_map(code)
        d = {}
        for ch in AA20 + "*":
            mine = [c for c in sorted(cmap)
                    if cmap[c] == ch]
            if not mine:
                continue
            tot = sum(codons.count(c) for c in mine)
            freq = np.array(
                [[100.0 * codons.count(c) / tot if tot
                  else 0.0] for c in mine])
            d[ABBR[AA.index(ch)]] = struct_of({
                "Codon": CellArray([[c] for c in mine]),
                "Freq": freq})
        return struct_of(d)

    def b_nmercount(it, a):
        need_args("nmercount", a, 2, 2)
        x = scalar("nmercount", a[1], "n")
        if x != int(x) or x < 1:
            err("nmercount", "n عدد صحیح مثبت است")
        k = int(x)
        t = text_of(a[0])
        if t is not None:
            s = t.strip().upper()
            if any(c not in set(AA) | NT_CHARS for c in s):
                err("nmercount", "نویسهٔ نامعتبر در توالی")
        elif isinstance(a[0], StructArray):
            s, _ = parse_seq("nmercount", a[0], "nt")
        else:
            err("nmercount", "توالی رشته یا ساختار است")
        if k > len(s):
            err("nmercount", "n از طول توالی بزرگ‌تر است")
        words = sorted({s[i:i + k]
                        for i in range(len(s) - k + 1)})
        rows = [[w, np.array([[float(sum(
            1 for i in range(len(s) - k + 1)
            if s[i:i + k] == w))]])] for w in words]
        return CellArray(rows)

    def b_seqwordcount(it, a):
        need_args("seqwordcount", a, 2, 2)
        s, _ = parse_seq("seqwordcount", a[0], "nt")
        wt = text_of(a[1])
        if wt is None or not wt.strip():
            err("seqwordcount", "واژه رشتهٔ ناتهی است")
        word = wt.strip().upper()
        if any(c not in NT_CHARS for c in word):
            err("seqwordcount", "نویسهٔ نامعتبر در واژه")
        s = s.replace("U", "T")
        word = word.replace("U", "T")
        cnt, i = 0, 0
        while i + len(word) <= len(s):
            ok = True
            for j, wc in enumerate(word):
                wset = set(AMB.get(wc, wc))
                sset = set(AMB.get(s[i + j], s[i + j]))
                if not (wset & sset):
                    ok = False
                    break
            if ok:
                cnt += 1
                i += len(word)
            else:
                i += 1
        return np.array([[float(cnt)]])

    def b_cpgisland(it, a):
        need_args("cpgisland", a, 1)
        opts = name_value("cpgisland", list(a[1:]),
                          ["Window", "IslandSize",
                           "CGThreshold", "RatioThreshold",
                           "Plot"])
        if "Plot" in opts:
            bool_opt("cpgisland", opts["Plot"], "Plot")
        win = 100
        if "Window" in opts:
            x = scalar("cpgisland", opts["Window"], "Window")
            if x != int(x) or x < 1:
                err("cpgisland", "Window عدد صحیح مثبت است")
            win = int(x)
        isl = 200
        if "IslandSize" in opts:
            x = scalar("cpgisland", opts["IslandSize"],
                       "IslandSize")
            if x != int(x) or x < 1:
                err("cpgisland",
                    "IslandSize عدد صحیح مثبت است")
            isl = int(x)
        cg = 0.5
        if "CGThreshold" in opts:
            cg = scalar("cpgisland", opts["CGThreshold"],
                        "CGThreshold")
            if not 0 <= cg <= 1:
                err("cpgisland", "CGThreshold میان 0 و 1 است")
        ratio = 0.6
        if "RatioThreshold" in opts:
            ratio = scalar("cpgisland",
                           opts["RatioThreshold"],
                           "RatioThreshold")
            if not 0 <= ratio <= 1:
                err("cpgisland",
                    "RatioThreshold میان 0 و 1 است")
        s, _ = parse_seq("cpgisland", a[0], "nt")
        s = s.replace("U", "T")
        marked = np.zeros(len(s), bool)
        for i in range(len(s) - win + 1):
            w = s[i:i + win]
            nc, ng = w.count("C"), w.count("G")
            if nc and ng and (nc + ng) / win > cg and \
                    w.count("CG") * win / (nc * ng) > ratio:
                marked[i:i + win] = True
        starts, stops, i = [], [], 0
        while i < len(s):
            if marked[i]:
                j = i
                while j < len(s) and marked[j]:
                    j += 1
                if j - i >= isl:
                    starts.append(i + 1)
                    stops.append(j)
                i = j
            else:
                i += 1
        return struct_of({
            "Starts": np.array([starts], float)
            if starts else np.zeros((1, 0)),
            "Stops": np.array([stops], float)
            if stops else np.zeros((1, 0))})

    # ---------- lookup ----------

    def b_aminolookup(it, a):
        need_args("aminolookup", a, 0, 2)
        if not a:
            return "".join(
                f"{AA[i]}\t{ABBR[i]}\t{AANAME[i]}\n"
                for i in range(25)) + "\n"
        if len(a) == 2:
            key = text_opt("aminolookup", a[0], "گزینه",
                           ["Code", "Integer",
                            "Abbreviation", "Name"])
            if key == "Integer":
                x = scalar("aminolookup", a[1], "Integer")
                if x != int(x) or not 1 <= x <= 25:
                    err("aminolookup",
                        "Integer میان 1 و 25 است")
                i = int(x) - 1
                return f"{AA[i]}\t{ABBR[i]}\t{AANAME[i]}\n\n"
            t = text_of(a[1])
            if t is None:
                err("aminolookup", "مقدار رشته است")
            t = t.strip()
            if key == "Code":
                u = t.upper()
                if len(u) != 1 or u not in AA:
                    err("aminolookup", "Code یک حرف معتبر است")
                i = AA.index(u)
                return f"{ABBR[i]}\t{AANAME[i]}\n\n"
            if key == "Abbreviation":
                for i, ab in enumerate(ABBR):
                    if t.lower() == ab.lower():
                        return f"{AA[i]}\t{AANAME[i]}\n\n"
                err("aminolookup", "اختصار شناخته‌شده نیست")
            for i, nm in enumerate(AANAME):
                if t.lower() == nm.lower() or \
                        t.lower() == nm.split(" (")[0].lower():
                    return f"{AA[i]}\t{ABBR[i]}\n\n"
            err("aminolookup", "نام شناخته‌شده نیست")
        t = text_of(a[0])
        if t is None:
            err("aminolookup", "ورودی رشته است")
        s = t.strip()
        # three-letter form: title-case triplets
        if len(s) % 3 == 0 and s and all(
                s[i].isupper() and s[i + 1:i + 3].islower()
                for i in range(0, len(s), 3)):
            out = []
            for i in range(0, len(s), 3):
                tri = s[i:i + 3]
                if tri not in ABBR:
                    err("aminolookup",
                        f"اختصار نامعتبر {tri!r}")
                out.append(AA[ABBR.index(tri)])
            return "".join(out)
        u = s.upper()
        if any(c not in AA for c in u):
            err("aminolookup", "نویسهٔ نامعتبر در توالی")
        return "".join(ABBR[AA.index(c)] for c in u)

    def b_baselookup(it, a):
        need_args("baselookup", a, 0, 2)
        if not a:
            return "".join(
                f"{c}\t{NTNAME[c]}\t{COMP[c]}\n"
                for c in NT_INT) + "\n"
        if len(a) != 2:
            err("baselookup", "دو ورودی می‌خواهد")
        key = text_opt("baselookup", a[0], "گزینه",
                       ["Complement", "Code", "Integer",
                        "Name"])
        if key == "Complement":
            s, _ = parse_seq("baselookup", a[1], "nt")
            return complement(s)
        if key == "Integer":
            x = scalar("baselookup", a[1], "Integer")
            if x != int(x) or not 1 <= x <= 16:
                err("baselookup", "Integer میان 1 و 16 است")
            c = NT_INT[int(x) - 1]
            return f"{c}\t{NTNAME[c]}\t{COMP[c]}\n\n"
        t = text_of(a[1])
        if t is None:
            err("baselookup", "مقدار رشته است")
        t = t.strip()
        if key == "Code":
            u = t.upper()
            if len(u) != 1 or u not in NTNAME:
                err("baselookup", "Code یک حرف معتبر است")
            return f"{NTNAME[u]}\t{COMP[u]}\n\n"
        for c, nm in NTNAME.items():
            if t.lower() == nm.lower():
                return f"{c}\t{COMP[c]}\n\n"
        err("baselookup", "نام شناخته‌شده نیست")

    # ---------- protein properties ----------

    def protein_seq(name, v):
        s, _ = parse_seq(name, v, "aa")
        if not s or any(c not in AA20 for c in s):
            err(name, "توالی فقط از 20 آمینواسید استاندارد "
                "است")
        return s

    def atomic_tot(s):
        tot = np.zeros(5)
        for c in s:
            tot += FORMULA[c]
        tot -= (len(s) - 1) * np.array([0, 2, 0, 1, 0],
                                       float)
        return tot

    def b_atomiccomp(it, a):
        need_args("atomiccomp", a, 1, 1)
        tot = atomic_tot(protein_seq("atomiccomp", a[0]))
        return struct_of(dict(zip("CHNOS",
                                  [float(v) for v in tot])))

    def b_molweight(it, a):
        need_args("molweight", a, 1, 1)
        tot = atomic_tot(protein_seq("molweight", a[0]))
        return np.array([[float(tot @ ATOMW)]])

    def b_isoelectric(it, a):
        need_args("isoelectric", a, 1)
        opts = name_value("isoelectric", list(a[1:]),
                          ["Charge", "Chart", "PKVals"])
        pk = {"N_term": 8.6, "K": 10.8, "R": 12.5,
              "H": 6.5, "D": 3.9, "E": 4.1, "C": 8.5,
              "Y": 10.1, "C_term": 3.6}
        if "PKVals" in opts:
            # Emboss .pK format: one "name value" per line
            # (N_term, K, R, H, D, E, C, Y, C_term, plus any
            # extra residue letters); 'Emboss.pK' is the
            # documented default table.
            fname = text_opt("isoelectric", opts["PKVals"],
                             "PKVals")
            if fname.lower() != "emboss.pk":
                import os as _os
                if not _os.path.isfile(fname):
                    err("isoelectric",
                        f"فایل PKVals یافت نشد: {fname}")
                try:
                    with open(fname, encoding="utf-8",
                              errors="replace") as fh:
                        lines = fh.readlines()
                except OSError as exc:
                    err("isoelectric",
                        f"فایل PKVals خوانده نشد: {exc}")
                for line in lines:
                    parts = line.split("#")[0].split()
                    if len(parts) < 2:
                        continue
                    try:
                        pk[parts[0]] = float(parts[1])
                    except ValueError:
                        err("isoelectric",
                            "سطر فایل PKVals نادرست است: "
                            + line.strip())
        if "Chart" in opts:
            bool_opt("isoelectric", opts["Chart"], "Chart")
        ph = 7.2
        if "Charge" in opts:
            ph = scalar("isoelectric", opts["Charge"],
                        "Charge")
            if not 0 <= ph <= 14:
                err("isoelectric", "Charge میان 0 و 14 است")
        s, _ = parse_seq("isoelectric", a[0], "aa")
        if not s:
            err("isoelectric", "توالی تهی نیست")

        def charge(p):
            pos = [(pk["N_term"], 1),
                   (pk["K"], s.count("K")),
                   (pk["R"], s.count("R")),
                   (pk["H"], s.count("H"))]
            neg = [(pk["D"], s.count("D")),
                   (pk["E"], s.count("E")),
                   (pk["C"], s.count("C")),
                   (pk["Y"], s.count("Y")),
                   (pk["C_term"], 1)]
            for key, val in pk.items():
                if len(key) == 1 and key not in "KRHDECY":
                    (pos if val >= 7 else neg).append(
                        (val, s.count(key)))
            return (sum(n / (1 + 10 ** (p - pk))
                        for pk, n in pos)
                    - sum(n / (1 + 10 ** (pk - p))
                          for pk, n in neg))

        lo, hi = 0.0, 14.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if charge(mid) > 0:
                lo = mid
            else:
                hi = mid
        return multi_out(it, [np.array([[(lo + hi) / 2]]),
                              np.array([[charge(ph)]])])

    # ---------- alignment ----------

    def nuc44_score(x, y):
        x = "T" if x == "U" else x
        y = "T" if y == "U" else y
        if x in BASES and y in BASES:
            return 5.0 if x == y else -4.0
        if x == "N" or y == "N" or x == "X" or y == "X":
            return -2.0
        xs = set(AMB.get(x, x))
        ys = set(AMB.get(y, y))
        if x in BASES or y in BASES:
            base, other = (x, ys) if x in BASES else (y, xs)
            if base not in other:
                return -4.0
            return 1.0 if len(other) == 2 else -1.0
        return 1.0 if xs & ys else -4.0

    def align_dp(s1, s2, score, gap_open, gap_ext, local,
                 glocal):
        n, m = len(s1), len(s2)
        ext = gap_open if gap_ext is None else gap_ext
        NEG = -1e18
        M = np.full((n + 1, m + 1), NEG)
        X = np.full((n + 1, m + 1), NEG)
        Y = np.full((n + 1, m + 1), NEG)
        M[0, 0] = 0.0
        if local or glocal:
            M[0, :] = 0.0
            M[:, 0] = 0.0
        else:
            for i in range(1, n + 1):
                X[i, 0] = -(gap_open + (i - 1) * ext)
                M[i, 0] = X[i, 0]
            for j in range(1, m + 1):
                Y[0, j] = -(gap_open + (j - 1) * ext)
                M[0, j] = Y[0, j]
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                X[i, j] = max(M[i - 1, j] - gap_open,
                              X[i - 1, j] - ext)
                Y[i, j] = max(M[i, j - 1] - gap_open,
                              Y[i, j - 1] - ext)
                M[i, j] = max(
                    M[i - 1, j - 1] + score(s1[i - 1],
                                            s2[j - 1]),
                    X[i, j], Y[i, j])
                if local:
                    M[i, j] = max(M[i, j], 0.0)
        if local:
            i, j = np.unravel_index(np.argmax(M), M.shape)
            i, j = int(i), int(j)
            best = M[i, j]
        elif glocal:
            cand = [(M[n, j], n, j) for j in range(m + 1)] + \
                   [(M[i, m], i, m) for i in range(n)]
            best, i, j = max(cand, key=lambda t: t[0])
        else:
            i, j, best = n, m, M[n, m]
        r1, r3 = [], []
        while i > 0 or j > 0:
            if local and M[i, j] == 0:
                break
            if glocal and (i == 0 or j == 0):
                break
            if i > 0 and j > 0 and M[i, j] == \
                    M[i - 1, j - 1] + score(s1[i - 1],
                                            s2[j - 1]):
                r1.append(s1[i - 1])
                r3.append(s2[j - 1])
                i -= 1
                j -= 1
            elif i > 0 and M[i, j] == X[i, j]:
                while True:
                    r1.append(s1[i - 1])
                    r3.append("-")
                    done = X[i, j] == M[i - 1, j] - gap_open
                    i -= 1
                    if done:
                        break
            elif j > 0 and M[i, j] == Y[i, j]:
                while True:
                    r1.append("-")
                    r3.append(s2[j - 1])
                    done = Y[i, j] == M[i, j - 1] - gap_open
                    j -= 1
                    if done:
                        break
            else:
                break
        r1 = "".join(reversed(r1))
        r3 = "".join(reversed(r3))
        sym = "".join(
            "|" if x == y else
            ":" if x != "-" and y != "-"
            and score(x, y) >= 0 else " "
            for x, y in zip(r1, r3))
        return best, r1, sym, r3, i + 1, j + 1

    def make_align(name, local):
        def f(it, a):
            need_args(name, a, 2)
            allowed = ["Alphabet", "ScoringMatrix", "Scale",
                       "GapOpen", "ExtendGap", "Showscore"]
            if not local:
                allowed.append("Glocal")
            opts = name_value(name, list(a[2:]), allowed)
            if "Showscore" in opts:
                bool_opt(name, opts["Showscore"], "Showscore")
            alpha = text_opt(name, opts["Alphabet"],
                             "Alphabet", ["AA", "NT"]) \
                if "Alphabet" in opts else "AA"
            kind = "aa" if alpha == "AA" else "nt"
            s1, _ = parse_seq(name, a[0], kind)
            s2, _ = parse_seq(name, a[1], kind)
            if not s1 or not s2 or "-" in s1 or "-" in s2:
                err(name, "توالی ناتهی و بی‌شکاف است")
            gap_open = 8.0
            if "GapOpen" in opts:
                gap_open = scalar(name, opts["GapOpen"],
                                  "GapOpen")
                if gap_open <= 0:
                    err(name, "GapOpen مثبت است")
            gap_ext = None
            if "ExtendGap" in opts:
                gap_ext = scalar(name, opts["ExtendGap"],
                                 "ExtendGap")
                if gap_ext <= 0:
                    err(name, "ExtendGap مثبت است")
            scale = 1.0
            if "Scale" in opts:
                scale = scalar(name, opts["Scale"], "Scale")
                if scale <= 0:
                    err(name, "Scale مثبت است")
            glocal = bool_opt(name, opts["Glocal"],
                              "Glocal") \
                if "Glocal" in opts else False
            # scoring
            base_scale = 1.0
            sm = opts.get("ScoringMatrix")
            if sm is None:
                if alpha == "AA":
                    score = lambda x, y: BLOSUM50[
                        AA.index(x), AA.index(y)]
                    base_scale = 1.0 / 3.0
                else:
                    score = nuc44_score
            elif text_of(sm) is not None:
                nm = text_of(sm).strip().upper()
                if alpha == "AA" and nm in NAMED_MAT:
                    _mat, base_scale = NAMED_MAT[nm]
                    score = lambda x, y, _m=_mat: _m[
                        AA.index(x), AA.index(y)]
                elif nm == "NUC44" and alpha == "NT":
                    score = nuc44_score
                else:
                    err(name, "ماتریس نام‌دار در این خانه: "
                        "BLOSUM50 و BLOSUM62 و PAM250 و "
                        "DAYHOFF و GONNET و NUC44؛ سطح‌های "
                        "دیگر ماندهٔ کاتالوگ است و ماتریس "
                        "عددی راه جایگزین است")
            else:
                try:
                    mat = np.asarray(as_array(sm), dtype=float)
                except Exception:
                    err(name, "ScoringMatrix ماتریس عددی است")
                if alpha == "AA" and mat.shape in \
                        ((20, 20), (24, 24)):
                    order = AA20 if mat.shape == (20, 20) \
                        else AA[:24]
                    if any(c not in order for c in s1 + s2):
                        err(name, "نویسه بیرون از ماتریس است")
                    score = lambda x, y: mat[order.index(x),
                                             order.index(y)]
                elif alpha == "NT" and mat.shape == (4, 4):
                    if any(c not in BASES + "U"
                           for c in s1 + s2):
                        err(name, "ماتریس 4 در 4 فقط ACGT است")
                    score = lambda x, y: mat[
                        BASES.index("T" if x == "U" else x),
                        BASES.index("T" if y == "U" else y)]
                else:
                    err(name, "شکل ScoringMatrix نادرست است")
            best, r1, sym, r3, st1, st2 = align_dp(
                s1, s2, score, gap_open, gap_ext, local,
                glocal)
            return multi_out(it, [
                np.array([[best * base_scale * scale]]),
                CellArray([[r1], [sym], [r3]]),
                np.array([[st1], [st2]], float)])
        return f

    # ---------- step 457: D2 neighbours, D4 matrices ----------
    # Witnesses: MathWorks Bioinformatics pages read 2026-12-25
    # (oligoprop, swalign PAM250 example score 8, seq2regexp
    # examples, restrict HspAI, seqdisp defaults, gonnet table,
    # pam/blosum MatrixInfo fields) and the standard NCBI
    # BLOSUM62 / PAM250 tables.  Pinned remainders are listed
    # in compat457-fa.md (full REBASE/protease databases,
    # matrix levels other than BLOSUM50/62 and PAM250,
    # oligoprop NN sets other than SantaLucia 1998, plot
    # windows: values returned, nothing displayed).

    import re as _re

    BLOSUM62 = np.array([
        [4,-1,-2,-2,0,-1,-1,0,-2,-1,-1,-1,-1,-2,-1,1,0,-3,-2,0,-2,-1,-1,-4],
        [-1,5,0,-2,-3,1,0,-2,0,-3,-2,2,-1,-3,-2,-1,-1,-3,-2,-3,-1,0,-1,-4],
        [-2,0,6,1,-3,0,0,0,1,-3,-3,0,-2,-3,-2,1,0,-4,-2,-3,3,0,-1,-4],
        [-2,-2,1,6,-3,0,2,-1,-1,-3,-4,-1,-3,-3,-1,0,-1,-4,-3,-3,4,1,-1,-4],
        [0,-3,-3,-3,9,-3,-4,-3,-3,-1,-1,-3,-1,-2,-3,-1,-1,-2,-2,-1,-3,-3,-2,-4],
        [-1,1,0,0,-3,5,2,-2,0,-3,-2,1,0,-3,-1,0,-1,-2,-1,-2,0,3,-1,-4],
        [-1,0,0,2,-4,2,5,-2,0,-3,-3,1,-2,-3,-1,0,-1,-3,-2,-2,1,4,-1,-4],
        [0,-2,0,-1,-3,-2,-2,6,-2,-4,-4,-2,-3,-3,-2,0,-2,-2,-3,-3,-1,-2,-1,-4],
        [-2,0,1,-1,-3,0,0,-2,8,-3,-3,-1,-2,-1,-2,-1,-2,-2,2,-3,0,0,-1,-4],
        [-1,-3,-3,-3,-1,-3,-3,-4,-3,4,2,-3,1,0,-3,-2,-1,-3,-1,3,-3,-3,-1,-4],
        [-1,-2,-3,-4,-1,-2,-3,-4,-3,2,4,-2,2,0,-3,-2,-1,-2,-1,1,-4,-3,-1,-4],
        [-1,2,0,-1,-3,1,1,-2,-1,-3,-2,5,-1,-3,-1,0,-1,-3,-2,-2,0,1,-1,-4],
        [-1,-1,-2,-3,-1,0,-2,-3,-2,1,2,-1,5,0,-2,-1,-1,-1,-1,1,-3,-1,-1,-4],
        [-2,-3,-3,-3,-2,-3,-3,-3,-1,0,0,-3,0,6,-4,-2,-2,1,3,-1,-3,-3,-1,-4],
        [-1,-2,-2,-1,-3,-1,-1,-2,-2,-3,-3,-1,-2,-4,7,-1,-1,-4,-3,-2,-2,-1,-1,-4],
        [1,-1,1,0,-1,0,0,0,-1,-2,-2,0,-1,-2,-1,4,1,-3,-2,-2,0,0,-1,-4],
        [0,-1,0,-1,-1,-1,-1,-2,-2,-1,-1,-1,-1,-2,-1,1,5,-2,-2,0,-1,-1,-1,-4],
        [-3,-3,-4,-4,-2,-2,-3,-2,-2,-3,-2,-3,-1,1,-4,-3,-2,11,2,-3,-4,-3,-2,-4],
        [-2,-2,-2,-3,-2,-1,-2,-3,2,-1,-1,-2,-1,3,-3,-2,-2,2,7,-1,-3,-2,-1,-4],
        [0,-3,-3,-3,-1,-2,-2,-3,-3,3,1,-2,1,-1,-2,-2,0,-3,-1,4,-3,-2,-1,-4],
        [-2,-1,3,4,-3,0,1,-1,0,-3,-4,0,-3,-3,-2,0,-1,-4,-3,-3,4,1,-1,-4],
        [-1,0,0,1,-3,3,4,-2,0,-3,-3,1,-1,-3,-1,0,-1,-3,-2,-2,1,4,-1,-4],
        [-1,-1,-1,-1,-2,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-2,-1,-1,-1,-1,-1,-4],
        [-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,-4,1],
    ], float)
    # NCBI PAM250; G-P entry 0 as in the documented MATLAB
    # swalign example (GAWGHE/PAW-HE, GapOpen 5, score 8 bits
    # at the 1/3-bit scale).
    PAM250 = np.array([
        [2,-2,0,0,-2,0,0,1,-1,-1,-2,-1,-1,-4,1,1,1,-6,-3,0,0,0,0,-8],
        [-2,6,0,-1,-4,1,-1,-3,2,-2,-3,3,0,-4,0,0,-1,2,-4,-2,-1,0,-1,-8],
        [0,0,2,2,-4,1,1,0,2,-2,-3,1,-2,-4,-1,1,0,-4,-2,-2,2,1,0,-8],
        [0,-1,2,4,-5,2,3,1,1,-2,-4,0,-3,-6,-1,0,0,-7,-4,-2,3,3,-1,-8],
        [-2,-4,-4,-5,12,-5,-5,-3,-3,-2,-6,-5,-5,-4,-3,0,-2,-8,0,-2,-4,-5,-3,-8],
        [0,1,1,2,-5,4,2,-1,3,-2,-2,1,-1,-5,0,-1,-1,-5,-4,-2,1,3,-1,-8],
        [0,-1,1,3,-5,2,4,0,1,-2,-3,0,-2,-5,-1,0,0,-7,-4,-2,3,3,-1,-8],
        [1,-3,0,1,-3,-1,0,5,-2,-3,-4,-2,-3,-5,0,1,0,-7,-5,-2,0,-1,-1,-8],
        [-1,2,2,1,-3,3,1,-2,6,-2,-2,0,-2,-2,0,-1,-1,-3,0,-2,1,1,-1,-8],
        [-1,-2,-2,-2,-2,-2,-2,-3,-2,5,2,-3,2,1,-2,-1,0,-5,-1,4,-2,-2,-1,-8],
        [-2,-3,-3,-4,-6,-2,-3,-4,-2,2,6,-2,4,2,-3,-3,-2,-2,-1,2,-3,-3,-1,-8],
        [-1,3,1,0,-5,1,0,-2,0,-3,-2,5,0,-5,-1,0,0,-3,-4,-2,1,1,-1,-8],
        [-1,0,-2,-3,-5,-1,-2,-3,-2,2,4,0,6,0,-2,-2,-1,-4,-2,2,-3,-2,-1,-8],
        [-4,-4,-4,-6,-4,-5,-5,-5,-2,1,2,-5,0,9,-5,-3,-3,0,7,-1,-4,-5,-2,-8],
        [1,0,-1,-1,-3,0,-1,0,0,-2,-3,-1,-2,-5,6,1,0,-6,-5,-1,-1,-1,-1,-8],
        [1,0,1,0,0,-1,0,1,-1,-1,-3,0,-2,-3,1,2,1,-2,-3,-1,0,0,0,-8],
        [1,-1,0,0,-2,-1,0,0,-1,0,-2,0,-1,-3,0,1,3,-5,-3,0,0,-1,0,-8],
        [-6,2,-4,-7,-8,-5,-7,-7,-3,-5,-2,-3,-4,0,-6,-2,-5,17,0,-6,-5,-6,-4,-8],
        [-3,-4,-2,-4,0,-4,-4,-5,0,-1,-1,-4,-2,7,-5,-3,-3,0,10,-2,-3,-4,-2,-8],
        [0,-2,-2,-2,-2,-2,-2,-2,-2,4,2,-2,2,-1,-1,-1,0,-6,-2,4,-2,-2,-1,-8],
        [0,-1,2,3,-4,1,3,0,1,-2,-3,1,-3,-4,-1,0,0,-5,-3,-2,3,2,-1,-8],
        [0,0,1,3,-5,3,3,-1,1,-2,-3,1,-2,-5,-1,0,-1,-6,-4,-2,2,3,-1,-8],
        [0,-1,0,-1,-3,-1,-1,-1,-1,-1,-1,-1,-1,-2,-1,0,0,-4,-2,-1,-1,-1,-1,-8],
        [-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,1],
    ], float)
    # Gonnet table as printed on the MathWorks gonnet page.
    GONNET = np.array([
        [2.4,-0.6,-0.3,-0.3,0.5,-0.2,0,0.5,-0.8,-0.8,-1.2,-0.4,-0.7,-2.3,0.3,1.1,0.6,-3.6,-2.2,0.1,-0.5,0,-0.4,-8],
        [-0.6,4.7,0.3,-0.3,-2.2,1.5,0.4,-1.0,0.6,-2.4,-2.2,2.7,-1.7,-3.2,-0.9,-0.2,-0.2,-1.6,-1.8,-2.0,-0.2,1.0,-0.5,-8],
        [-0.3,0.3,3.8,2.2,-1.8,0.7,0.9,0.4,1.2,-2.8,-3.0,0.8,-2.2,-3.1,-0.9,0.9,0.5,-3.6,-1.4,-2.2,2.8,0.9,-0.2,-8],
        [-0.3,-0.3,2.2,4.7,-3.2,0.9,2.7,0.1,0.4,-3.8,-4.0,0.5,-3.0,-4.5,-0.7,0.5,0,-5.2,-2.8,-2.9,3.5,2.2,-0.5,-8],
        [0.5,-2.2,-1.8,-3.2,11.5,-2.4,-3.0,-2.0,-1.3,-1.1,-1.5,-2.8,-0.9,-0.8,-3.1,0.1,-0.5,-1.0,-0.5,0,-2.7,-2.6,-1.1,-8],
        [-0.2,1.5,0.7,0.9,-2.4,2.7,1.7,-1.0,1.2,-1.9,-1.6,1.5,-1.0,-2.6,-0.2,0.2,0,-2.7,-1.7,-1.5,0.6,2.3,-0.1,-8],
        [0,0.4,0.9,2.7,-3.0,1.7,3.6,-0.8,0.4,-2.7,-2.8,1.2,-2.0,-3.9,-0.5,0.2,-0.1,-4.3,-2.7,-1.9,1.8,3.1,-0.4,-8],
        [0.5,-1.0,0.4,0.1,-2.0,-1.0,-0.8,6.6,-1.4,-4.5,-4.4,-1.1,-3.5,-5.2,-1.6,0.4,-1.1,-4.0,-4.0,-3.3,0,-0.8,-1.5,-8],
        [-0.8,0.6,1.2,0.4,-1.3,1.2,0.4,-1.4,6.0,-2.2,-1.9,0.6,-1.3,-0.1,-1.1,-0.2,-0.3,-0.8,2.2,-2.0,0.6,0.9,-0.2,-8],
        [-0.8,-2.4,-2.8,-3.8,-1.1,-1.9,-2.7,-4.5,-2.2,4.0,2.8,-2.1,2.5,1.0,-2.6,-1.8,-0.6,-1.8,-0.7,3.1,-3.5,-2.2,-0.5,-8],
        [-1.2,-2.2,-3.0,-4.0,-1.5,-1.6,-2.8,-4.4,-1.9,2.8,4.0,-2.1,2.8,2.0,-2.3,-2.1,-1.3,-0.7,0,1.8,-3.7,-2.2,-1.0,-8],
        [-0.4,2.7,0.8,0.5,-2.8,1.5,1.2,-1.1,0.6,-2.1,-2.1,3.2,-1.4,-3.3,-0.6,0.1,0.1,-3.5,-2.1,-1.7,0.4,1.5,-0.3,-8],
        [-0.7,-1.7,-2.2,-3.0,-0.9,-1.0,-2.0,-3.5,-1.3,2.5,2.8,-1.4,4.3,1.6,-2.4,-1.4,-0.6,-1.0,-0.2,1.6,-2.8,-1.4,-0.1,-8],
        [-2.3,-3.2,-3.1,-4.5,-0.8,-2.6,-3.9,-5.2,-0.1,1.0,2.0,-3.3,1.6,7.0,-3.8,-2.8,-2.2,3.6,5.1,0.1,-4.0,-3.2,-0.8,-8],
        [0.3,-0.9,-0.9,-0.7,-3.1,-0.2,-0.5,-1.6,-1.1,-2.6,-2.3,-0.6,-2.4,-3.8,7.6,0.4,0.1,-5.0,-3.1,-1.8,-1.0,-0.2,-1.1,-8],
        [1.1,-0.2,0.9,0.5,0.1,0.2,0.2,0.4,-0.2,-1.8,-2.1,0.1,-1.4,-2.8,0.4,2.2,1.5,-3.3,-1.9,-1.0,0.5,0.3,-0.2,-8],
        [0.6,-0.2,0.5,0,-0.5,0,-0.1,-1.1,-0.3,-0.6,-1.3,0.1,-0.6,-2.2,0.1,1.5,2.5,-3.5,-1.9,0,0,0.1,-0.2,-8],
        [-3.6,-1.6,-3.6,-5.2,-1.0,-2.7,-4.3,-4.0,-0.8,-1.8,-0.7,-3.5,-1.0,3.6,-5.0,-3.3,-3.5,14.2,4.1,-2.6,-4.6,-3.5,-1.6,-8],
        [-2.2,-1.8,-1.4,-2.8,-0.5,-1.7,-2.7,-4.0,2.2,-0.7,0,-2.1,-0.2,5.1,-3.1,-1.9,-1.9,4.1,7.8,-1.1,-2.3,-2.1,-0.7,-8],
        [0.1,-2.0,-2.2,-2.9,0,-1.5,-1.9,-3.3,-2.0,3.1,1.8,-1.7,1.6,0.1,-1.8,-1.0,0,-2.6,-1.1,3.4,-2.8,-1.6,-0.5,-8],
        [-0.5,-0.2,2.8,3.5,-2.7,0.6,1.8,0,0.6,-3.5,-3.7,0.4,-2.8,-4.0,-1.0,0.5,0,-4.6,-2.3,-2.8,3.0,1.5,-0.3,-8],
        [0,1.0,0.9,2.2,-2.6,2.3,3.1,-0.8,0.9,-2.2,-2.2,1.5,-1.4,-3.2,-0.2,0.3,0.1,-3.5,-2.1,-1.6,1.5,2.9,-0.2,-8],
        [-0.4,-0.5,-0.2,-0.5,-1.1,-0.1,-0.4,-1.5,-0.2,-0.5,-1.0,-0.3,-0.1,-0.8,-1.1,-0.2,-0.2,-1.6,-0.7,-0.5,-0.3,-0.2,-0.5,-8],
        [-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,-8,1.0],
    ], float)
    NAMED_MAT = {
        "BLOSUM50": (BLOSUM50, 1.0 / 3.0),
        "BLOSUM62": (BLOSUM62, 0.5),
        "PAM250": (PAM250, 1.0 / 3.0),
        "DAYHOFF": (PAM250, 1.0 / 3.0),
        "GONNET": (GONNET, math.log2(10.0) / 10.0),
    }

    def mat_info(name, mat, scale, order):
        # Entropy/expected score from the log-odds definition
        # with standard background frequencies (computed, not
        # copied); pinned in compat457-fa.md.
        freq = np.array([0.087, 0.041, 0.040, 0.047, 0.033,
                         0.038, 0.050, 0.089, 0.034, 0.037,
                         0.085, 0.080, 0.015, 0.040, 0.051,
                         0.070, 0.059, 0.010, 0.030, 0.065])
        freq = freq / freq.sum()
        sub = mat[:20, :20]
        q = np.outer(freq, freq) * 2.0 ** (scale * sub)
        q = q / q.sum()
        ent = float(np.sum(q * np.log2(
            q / np.outer(freq, freq))))
        exp = float(np.sum(np.outer(freq, freq) * sub))
        return struct_of({
            "Name": name, "Scale": np.array([[scale]]),
            "Entropy": np.array([[ent]]),
            "ExpectedScore": np.array([[exp]]),
            "LowestScore": np.array([[float(mat.min())]]),
            "HighestScore": np.array([[float(mat.max())]]),
            "Order": order})

    def matrix_out(it, name, mat, scale, a, opts_from):
        opts = name_value(name, list(a[opts_from:]),
                          ["Order", "Extended"])
        extended = bool_opt(name, opts["Extended"],
                            "Extended") \
            if "Extended" in opts else True
        order = AA[:24] if extended else AA20
        m = mat if extended else mat[:20, :20]
        if "Order" in opts:
            want = text_opt(name, opts["Order"], "Order") \
                .upper()
            if len(want) < 20 or any(c not in AA[:24]
                                     for c in want) or \
                    len(set(want)) != len(want) or \
                    any(c not in want for c in AA20):
                err(name, "Order ترتیب 20 آمینواسید است")
            idx = [AA.index(c) for c in want]
            m = mat[np.ix_(idx, idx)]
            order = want
        return multi_out(it, [np.array(m, float),
                              mat_info(name.upper(), m, scale,
                                       order)])

    def b_blosum(it, a):
        need_args("blosum", a, 1)
        x = scalar("blosum", a[0], "Identity")
        if x == 50:
            return matrix_out(it, "blosum", BLOSUM50,
                              1.0 / 3.0, a, 1)
        if x == 62:
            return matrix_out(it, "blosum", BLOSUM62, 0.5,
                              a, 1)
        err("blosum", "فقط BLOSUM50 و BLOSUM62 در این خانه "
            "است؛ سطح‌های دیگر ماندهٔ کاتالوگ است")

    def b_pam(it, a):
        need_args("pam", a, 1)
        x = scalar("pam", a[0], "N")
        if x != 250:
            err("pam", "فقط PAM250 در این خانه است؛ سطح‌های "
                "دیگر ماندهٔ کاتالوگ است")
        return matrix_out(it, "pam", PAM250, 1.0 / 3.0, a, 1)

    def b_dayhoff(it, a):
        return matrix_out(it, "dayhoff", PAM250, 1.0 / 3.0,
                          a, 0)

    def b_gonnet(it, a):
        return matrix_out(it, "gonnet", GONNET,
                          math.log2(10.0) / 10.0, a, 0)

    def b_nuc44(it, a):
        opts = name_value("nuc44", list(a),
                          ["Order", "Extended"])
        order = NT_INT
        m = np.array([[nuc44_score(x, y) for y in order]
                      for x in order], float)
        if "Order" in opts:
            want = text_opt("nuc44", opts["Order"],
                            "Order").upper()
            if any(c not in NT_INT for c in want) or \
                    len(set(want)) != len(want):
                err("nuc44", "Order از نمادهای نوکلئوتیدی است")
            idx = [NT_INT.index(c) for c in want]
            m = m[np.ix_(idx, idx)]
            order = want
        info = struct_of({
            "Name": "NUC44", "Scale": np.array([[1.0]]),
            "Entropy": np.array([[float("nan")]]),
            "ExpectedScore": np.array([[float(m.mean())]]),
            "LowestScore": np.array([[float(m.min())]]),
            "HighestScore": np.array([[float(m.max())]]),
            "Order": order})
        return multi_out(it, [m, info])

    # ----- sequence-set helpers -----

    def seq_list(name, v, kind=None):
        """List of upper-case sequences from cell/string/struct."""
        if isinstance(v, CellArray):
            out = []
            for x in v.flat_column_major():
                out.extend(seq_list(name, x, kind))
            return out
        if isinstance(v, StringArray):
            return [str(x).strip().upper()
                    for x in v.flat_column_major()
                    if x is not None]
        if isinstance(v, StructArray):
            if "Sequence" not in v.fields:
                err(name, "ساختار میدان Sequence می‌خواهد")
            return [str(d["Sequence"]).strip().upper()
                    if text_of(d["Sequence"]) is not None
                    else parse_seq(name, d["Sequence"],
                                   kind or "nt")[0]
                    for d in v.flat_column_major()]
        t = text_of(v)
        if t is not None:
            return [t.strip().upper()]
        if kind:
            return [parse_seq(name, v, kind)[0]]
        err(name, "توالی یا سلول توالی‌ها است")

    def text_list(name, v):
        if isinstance(v, CellArray):
            return [text_of(x) if text_of(x) is not None
                    else err(name, "سلول رشته‌ها است")
                    for x in v.flat_column_major()]
        if isinstance(v, StringArray):
            return [str(x) for x in v.flat_column_major()]
        t = text_of(v)
        if t is not None:
            return [t]
        err(name, "رشته یا سلول رشته‌ها است")

    def profile_of(name, seqs, alpha, gaps_all):
        symbols = AA20 if alpha == "AA" else BASES
        if not seqs or len({len(s) for s in seqs}) != 1:
            err(name, "توالی‌های هم‌طول می‌خواهد")
        L = len(seqs[0])
        rows = len(symbols) + (1 if gaps_all else 0)
        prof = np.zeros((rows, L))
        for s in seqs:
            for j, c in enumerate(s):
                if c == "-":
                    if gaps_all:
                        prof[-1, j] += 1
                    continue
                if alpha == "AA":
                    if c in AA20:
                        prof[AA20.index(c), j] += 1
                    elif c == "B":
                        prof[AA20.index("N"), j] += 0.5
                        prof[AA20.index("D"), j] += 0.5
                    elif c == "Z":
                        prof[AA20.index("Q"), j] += 0.5
                        prof[AA20.index("E"), j] += 0.5
                    elif c in "X*":
                        prof[:20, j] += 1.0 / 20
                    else:
                        err(name, f"نویسهٔ نامعتبر {c!r}")
                else:
                    cc = "T" if c == "U" else c
                    if cc in BASES:
                        prof[BASES.index(cc), j] += 1
                    elif cc in AMB:
                        for b in AMB[cc]:
                            prof[BASES.index(b), j] += \
                                1.0 / len(AMB[cc])
                    else:
                        err(name, f"نویسهٔ نامعتبر {c!r}")
        return prof

    def alpha_opt(name, opts, seqs):
        if "Alphabet" in opts:
            return text_opt(name, opts["Alphabet"],
                            "Alphabet", ["AA", "NT"])
        joined = "".join(seqs)
        return "NT" if joined and all(
            c in NT_CHARS or c == "-" for c in joined) \
            and any(c in "UT" for c in joined) else \
            ("NT" if joined and all(
                c in "ACGTUN-" for c in joined) else "AA")

    def b_seqprofile(it, a):
        need_args("seqprofile", a, 1)
        opts = name_value("seqprofile", list(a[1:]),
                          ["Alphabet", "Gaps", "Ambiguous",
                           "Counts", "Limits"])
        seqs = seq_list("seqprofile", a[0])
        alpha = alpha_opt("seqprofile", opts, seqs)
        gaps = text_opt("seqprofile", opts["Gaps"], "Gaps",
                        ["all", "none"]) \
            if "Gaps" in opts else "none"
        if "Ambiguous" in opts:
            text_opt("seqprofile", opts["Ambiguous"],
                     "Ambiguous",
                     ["prorate", "bundle", "ignore",
                      "individual", "warn"])
        prof = profile_of("seqprofile", seqs, alpha,
                          gaps == "all")
        if "Limits" in opts:
            lim = np.asarray(as_array(opts["Limits"]),
                             float).ravel()
            if lim.size != 2:
                err("seqprofile", "Limits دو عدد است")
            prof = prof[:, int(lim[0]) - 1:int(lim[1])]
        counts = bool_opt("seqprofile", opts["Counts"],
                          "Counts") if "Counts" in opts \
            else False
        if not counts:
            tot = prof.sum(axis=0, keepdims=True)
            prof = np.divide(prof, tot, out=np.zeros_like(
                prof), where=tot > 0)
        return prof

    def b_seqconsensus(it, a):
        need_args("seqconsensus", a, 1)
        opts = name_value("seqconsensus", list(a[1:]),
                          ["Alphabet", "Gaps", "Ambiguous",
                           "Limits", "ScoringMatrix"])
        # numeric profile input
        if text_of(a[0]) is None and not isinstance(
                a[0], (CellArray, StructArray, StringArray)):
            prof = np.asarray(as_array(a[0]), float)
            if prof.ndim != 2 or prof.shape[0] not in \
                    (4, 5, 20, 21):
                err("seqconsensus", "پروفایل 4 یا 20 سطری است")
            alpha = "NT" if prof.shape[0] <= 5 else "AA"
            seqs = None
        else:
            seqs = seq_list("seqconsensus", a[0])
            alpha = alpha_opt("seqconsensus", opts, seqs)
            gaps = text_opt("seqconsensus", opts["Gaps"],
                            "Gaps", ["all", "none"]) \
                if "Gaps" in opts else "none"
            prof = profile_of("seqconsensus", seqs, alpha,
                              gaps == "all")
            tot = prof.sum(axis=0, keepdims=True)
            prof = np.divide(prof, tot,
                             out=np.zeros_like(prof),
                             where=tot > 0)
        if "Limits" in opts:
            lim = np.asarray(as_array(opts["Limits"]),
                             float).ravel()
            prof = prof[:, int(lim[0]) - 1:int(lim[1])]
        symbols = AA20 if alpha == "AA" else BASES
        base = prof[:len(symbols)]
        sm = opts.get("ScoringMatrix")
        if sm is not None and text_of(sm) is not None:
            nm = text_of(sm).strip().upper()
            if alpha == "AA" and nm in NAMED_MAT:
                mat = NAMED_MAT[nm][0][:20, :20]
            elif alpha == "NT" and nm == "NUC44":
                mat = np.array([[nuc44_score(x, y)
                                 for y in BASES]
                                for x in BASES], float)
            else:
                err("seqconsensus",
                    "ماتریس نام‌دار شناخته نیست")
        elif sm is not None:
            mat = np.asarray(as_array(sm), float)
            if mat.shape != (len(symbols), len(symbols)):
                err("seqconsensus", "شکل ماتریس نادرست است")
        elif alpha == "AA":
            mat = BLOSUM50[:20, :20]
        else:
            mat = np.array([[nuc44_score(x, y) for y in BASES]
                            for x in BASES], float)
        weighted = mat.T @ base
        idx = np.argmax(weighted, axis=0)
        cons = "".join(symbols[i] for i in idx)
        if prof.shape[0] > len(symbols):
            cons = "".join(
                "-" if prof[-1, j] >= base[:, j].max()
                and prof[-1, j] > 0.5 else cons[j]
                for j in range(len(cons)))
        score = np.array([[float(weighted[idx[j], j])
                           for j in range(len(idx))]])
        return multi_out(it, [cons, score])

    # ----- oligoprop / ntdensity -----

    NN98 = {
        "AA": (-7.9, -22.2), "TT": (-7.9, -22.2),
        "AT": (-7.2, -20.4), "TA": (-7.2, -21.3),
        "CA": (-8.5, -22.7), "TG": (-8.5, -22.7),
        "GT": (-8.4, -22.4), "AC": (-8.4, -22.4),
        "CT": (-7.8, -21.0), "AG": (-7.8, -21.0),
        "GA": (-8.2, -22.2), "TC": (-8.2, -22.2),
        "CG": (-10.6, -27.2), "GC": (-9.8, -24.4),
        "GG": (-8.0, -19.9), "CC": (-8.0, -19.9)}

    def oligo_calc(s, salt, temp, primer):
        n = len(s)
        gc_n = sum(c in "GC" for c in s)
        n_n = s.count("N")
        gc_mid = 100.0 * (gc_n + 0.5 * n_n) / n
        gc_delta = 50.0 * n_n / n
        mw_tab = {"A": 313.21, "C": 289.18, "G": 329.21,
                  "T": 304.20}
        mw = sum(mw_tab.get(c, (289.18 + 329.21) / 2)
                 for c in s) - 61.96
        mw_delta = n_n * (329.21 - 289.18) / 2
        # Tm: basic (Marmur) and salt-adjusted (Howley) are
        # the documented formulas; NN rows use SantaLucia
        # 1998 parameters (Thermo row 3 of the documented
        # example matches exactly); other NN sets are a
        # catalogued remainder and reuse these parameters.
        basic = 64.9 + 41.0 * (gc_n + 0.5 * n_n - 16.4) / n \
            if n >= 14 else 2.0 * (n - gc_n - n_n) + \
            4.0 * gc_n + 3.0 * n_n
        salt_tm = 100.5 + 41.0 * gc_mid / 100.0 - 820.0 / n \
            + 16.6 * math.log10(salt)
        # NN with N averaged over the four bases
        def nn_vals(seq):
            h = ss = 0.0
            for i in range(len(seq) - 1):
                pair = seq[i:i + 2]
                if "N" in pair:
                    vals = [NN98[pair.replace("N", b)]
                            for b in BASES
                            if pair.replace("N", b) in NN98]
                    h += np.mean([v[0] for v in vals])
                    ss += np.mean([v[1] for v in vals])
                else:
                    h += NN98[pair][0]
                    ss += NN98[pair][1]
            for end in (seq[0], seq[-1]):
                if end in "GC":
                    h += 0.1
                    ss += -2.8
                elif end == "N":
                    h += (0.1 + 2.3) / 2
                    ss += (-2.8 + 4.1) / 2
                else:
                    h += 2.3
                    ss += 4.1
            return h, ss
        h, ss = nn_vals(s)
        dg = h - (temp + 273.15) * ss / 1000.0
        ss_salt = ss + 0.368 * (n - 1) * math.log(salt)
        tm_nn = h * 1000.0 / (ss_salt + 1.987 *
                              math.log(primer / 4.0)) - 273.15
        tm = np.array([[basic, salt_tm, tm_nn, tm_nn,
                        tm_nn, tm_nn]])
        thermo = np.tile(np.array([[h, ss, dg]]), (4, 1))
        return gc_mid, gc_delta, mw, mw_delta, tm, thermo

    def b_oligoprop(it, a):
        need_args("oligoprop", a, 1)
        opts = name_value("oligoprop", list(a[1:]),
                          ["Salt", "Temp", "Primerconc",
                           "HPBase", "HPLoop", "Dimmerlength",
                           "Dimerlength"])
        s, _ = parse_seq("oligoprop", a[0], "nt")
        if not s or any(c not in "ACGTN" for c in s):
            err("oligoprop", "توالی فقط A و C و G و T و N است")
        salt = scalar("oligoprop", opts["Salt"], "Salt") \
            if "Salt" in opts else 0.05
        temp = scalar("oligoprop", opts["Temp"], "Temp") \
            if "Temp" in opts else 25.0
        primer = scalar("oligoprop", opts["Primerconc"],
                        "Primerconc") \
            if "Primerconc" in opts else 50e-6
        hp_base = int(scalar("oligoprop", opts["HPBase"],
                             "HPBase")) \
            if "HPBase" in opts else 4
        hp_loop = int(scalar("oligoprop", opts["HPLoop"],
                             "HPLoop")) \
            if "HPLoop" in opts else 3
        dim_len = int(scalar(
            "oligoprop",
            opts.get("Dimmerlength",
                     opts.get("Dimerlength", 4)),
            "Dimmerlength")) if ("Dimmerlength" in opts
                                 or "Dimerlength" in opts) \
            else 4
        if salt <= 0 or primer <= 0 or hp_base < 1 or \
                hp_loop < 0 or dim_len < 1:
            err("oligoprop", "گزینهٔ عددی مثبت است")

        def comp_pair(x, y):
            return x == "N" or y == "N" or COMP[x] == y
        # hairpins: maximal stems
        hairpins = []
        n = len(s)
        for i in range(n):
            for j in range(i + hp_loop + 1, n):
                k = 0
                while i - k >= 0 and j + k < n and \
                        comp_pair(s[i - k], s[j + k]):
                    k += 1
                if k >= hp_base:
                    # maximal for this loop centre: keep
                    # only stems that cannot extend inward
                    row = list(s.lower())
                    for t in range(k):
                        row[i - t] = s[i - t]
                        row[j + t] = s[j + t]
                    hairpins.append("".join(row))
        hairpins = sorted(set(hairpins))
        # dimers: seq vs reverse complement shifts, maximal
        # complementary runs
        rc = complement(s)[::-1]
        dimers = []
        for shift in range(-n + 1, n):
            run = []
            runs = []
            for i in range(n):
                j = i - shift
                if 0 <= j < n and (s[i] == "N" or rc[j] == "N"
                                   or s[i] == rc[j]):
                    run.append(i)
                else:
                    if len(run) >= dim_len:
                        runs.append(list(run))
                    run = []
            if len(run) >= dim_len:
                runs.append(list(run))
            for r in runs:
                row = list(s.lower())
                for i in r:
                    row[i] = s[i]
                dimers.append("".join(row))
        dimers = sorted(set(dimers))
        gc, gcd, mw, mwd, tm, thermo = oligo_calc(
            s, salt, temp, primer)
        # deltas from N extremes (GC/MW exact; Tm/Thermo by
        # substituting all N with A then G, midpoint spread)
        if "N" in s:
            lo = oligo_calc(s.replace("N", "A"), salt, temp,
                            primer)
            hi = oligo_calc(s.replace("N", "G"), salt, temp,
                            primer)
            tm_delta = np.abs(hi[4] - lo[4]) / 2
            th_delta = np.abs(hi[5] - lo[5]) / 2
        else:
            tm_delta = np.zeros((1, 6))
            th_delta = np.zeros((4, 3))
        return struct_of({
            "GC": np.array([[gc]]),
            "GCdelta": np.array([[gcd]]),
            "Hairpins": CellArray([[h] for h in hairpins])
            if hairpins else CellArray([], ncols=1),
            "Dimers": CellArray([[d] for d in dimers])
            if dimers else CellArray([], ncols=1),
            "MolWeight": np.array([[mw]]),
            "MolWeightdelta": np.array([[mwd]]),
            "Tm": tm, "Tmdelta": tm_delta,
            "Thermo": thermo, "Thermodelta": th_delta})

    def b_ntdensity(it, a):
        need_args("ntdensity", a, 1)
        opts = name_value("ntdensity", list(a[1:]),
                          ["Window", "CGThreshold"])
        s, _ = parse_seq("ntdensity", a[0], "nt")
        if not s:
            err("ntdensity", "توالی تهی نیست")
        s = s.replace("U", "T")
        w = int(scalar("ntdensity", opts["Window"],
                       "Window")) if "Window" in opts else 100
        if w < 1:
            err("ntdensity", "Window مثبت است")
        w = min(w, len(s))
        thr = scalar("ntdensity", opts["CGThreshold"],
                     "CGThreshold") \
            if "CGThreshold" in opts else 0.5
        dens = {}
        for b in BASES:
            dens[b] = np.array([[
                s[i:i + w].count(b) / w
                for i in range(len(s) - w + 1)]])
        dens["AT"] = dens["A"] + dens["T"]
        dens["CG"] = dens["C"] + dens["G"]
        high = np.array([[i + 1 for i, v in
                          enumerate(dens["CG"].ravel())
                          if v > thr]], float) \
            if np.any(dens["CG"] > thr) else np.zeros((1, 0))
        return multi_out(it, [struct_of(dens), high])

    # ----- randseq / seq2regexp / seqmatch -----

    def b_randseq(it, a):
        need_args("randseq", a, 1)
        opts = name_value("randseq", list(a[1:]),
                          ["Alphabet", "Weights",
                           "FromStructure", "Case",
                           "DataType"])
        n = scalar("randseq", a[0], "SeqLength")
        if n != int(n) or n < 0:
            err("randseq", "طول عدد صحیح نامنفی است")
        n = int(n)
        alpha = text_opt("randseq", opts["Alphabet"],
                         "Alphabet") \
            if "Alphabet" in opts else "dna"
        low = alpha.lower()
        if low in ("dna", "nt"):
            letters = BASES
        elif low == "rna":
            letters = "ACGU"
        elif low in ("amino", "aa", "protein"):
            letters = AA20
        elif all(c.isalpha() for c in alpha) and \
                len(set(alpha.upper())) == len(alpha):
            letters = alpha.upper()
        else:
            err("randseq", "Alphabet شناخته نیست")
        weights = None
        if "Weights" in opts:
            weights = np.asarray(
                as_array(opts["Weights"]), float).ravel()
            if len(weights) == 16 and letters == BASES:
                letters = NT_INT
            elif len(weights) == 25 and letters == AA20:
                letters = AA
            if len(weights) != len(letters) or \
                    np.any(weights < 0) or \
                    weights.sum() <= 0:
                err("randseq", "Weights هم‌طول الفباست")
            weights = weights / weights.sum()
        if "FromStructure" in opts:
            st = opts["FromStructure"]
            if not isinstance(st, StructArray) or \
                    st.shape != (1, 1):
                err("randseq", "FromStructure ساختار است")
            d = st.data[0][0]
            keys = [k for k in d
                    if len(k) == 1 and k in AA + NT_INT]
            if not keys:
                err("randseq",
                    "ساختار شمارش شناخته نیست")
            letters = "".join(keys)
            w = np.array([float(np.asarray(
                as_array(d[k]), float).ravel()[0])
                for k in keys])
            if w.sum() <= 0:
                err("randseq", "وزن ساختار مثبت است")
            weights = w / w.sum()
        case = text_opt("randseq", opts["Case"], "Case",
                        ["upper", "lower"]) \
            if "Case" in opts else "upper"
        dtype = text_opt("randseq", opts["DataType"],
                         "DataType",
                         ["char", "double", "int8", "int16",
                          "int32", "int64", "uint8", "uint16",
                          "uint32", "uint64"]) \
            if "DataType" in opts else "char"
        picks = random.choices(
            range(len(letters)), weights=weights, k=n)
        seq = "".join(letters[i] for i in picks)
        if dtype != "char":
            table = AA if set(letters) <= set(AA) and \
                letters != BASES else NT_INT
            return np.array([[table.index(c) + 1
                              if c in table else 4
                              for c in seq]], float)
        return seq.lower() if case == "lower" else seq

    def b_seq2regexp(it, a):
        need_args("seq2regexp", a, 1)
        opts = name_value("seq2regexp", list(a[1:]),
                          ["Alphabet", "Ambiguous"])
        amb = bool_opt("seq2regexp", opts["Ambiguous"],
                       "Ambiguous") \
            if "Ambiguous" in opts else True
        seqs = seq_list("seq2regexp", a[0])
        s = seqs[0]
        alpha = alpha_opt("seq2regexp", opts, seqs) \
            if "Alphabet" in opts else (
                "AA" if any(c in "EFILPQZ*"
                            for c in s) else "NT")
        out = []
        if alpha == "NT":
            for c in s:
                cc = "T" if c == "U" else c
                if cc in BASES or cc == "-":
                    out.append(cc)
                elif cc in AMB:
                    inside = "".join(
                        b for b in BASES if b in AMB[cc])
                    if amb:
                        inside += "".join(
                            k for k in "RYKMSWBDHVN"
                            if set(AMB[k]) <= set(AMB[cc]))
                    out.append(f"[{inside}]")
                else:
                    err("seq2regexp",
                        f"نویسهٔ نامعتبر {c!r}")
        else:
            aa_amb = {"B": "DN", "Z": "EQ", "X": AA20}
            for c in s:
                if c in AA20 or c == "-":
                    out.append(c)
                elif c in aa_amb:
                    inside = aa_amb[c]
                    if amb:
                        inside += "".join(
                            k for k in "BZX"
                            if set(aa_amb[k]) <=
                            set(aa_amb[c]))
                    out.append(f"[{inside}]")
                else:
                    err("seq2regexp",
                        f"نویسهٔ نامعتبر {c!r}")
        return "".join(out)

    def b_seqmatch(it, a):
        need_args("seqmatch", a, 2)
        opts = name_value("seqmatch", list(a[2:]), ["exact"])
        exact = bool_opt("seqmatch", opts["exact"], "exact") \
            if "exact" in opts else False
        queries = text_list("seqmatch", a[0])
        library = text_list("seqmatch", a[1])
        out = []
        for q in queries:
            hit = 0
            for i, lib in enumerate(library):
                if exact:
                    ok = q.lower() == lib.lower()
                else:
                    try:
                        ok = _re.search(q, lib,
                                        _re.IGNORECASE) \
                            is not None
                    except _re.error:
                        ok = q.lower() in lib.lower()
                if ok:
                    hit = i + 1
                    break
            out.append(hit)
        return np.array([out], float)

    # ----- palindromes / restrict / cleave -----

    def b_palindromes(it, a):
        need_args("palindromes", a, 1)
        rest = list(a[1:])
        min_len = 6
        if rest and text_of(rest[0]) is None:
            min_len = int(scalar("palindromes", rest[0],
                                 "Length"))
            rest = rest[1:]
        opts = name_value("palindromes", rest,
                          ["Length", "MinimumLength"])
        if "Length" in opts:
            min_len = int(scalar("palindromes",
                                 opts["Length"], "Length"))
        if "MinimumLength" in opts:
            min_len = int(scalar("palindromes",
                                 opts["MinimumLength"],
                                 "MinimumLength"))
        s, _ = parse_seq("palindromes", a[0], "nt")
        if min_len < 2:
            err("palindromes", "طول دست‌کم 2 است")
        starts, lengths, seqs = [], [], []
        for i in range(len(s)):
            for L in range(min_len, len(s) - i + 1):
                sub = s[i:i + L]
                if sub == complement(sub)[::-1]:
                    # maximal only: cannot extend both sides
                    if i > 0 and i + L < len(s) and \
                            complement(s[i - 1]) == s[i + L]:
                        continue
                    starts.append(i + 1)
                    lengths.append(L)
                    seqs.append(sub)
        return multi_out(it, [
            np.array([starts], float) if starts
            else np.zeros((1, 0)),
            np.array([lengths], float) if lengths
            else np.zeros((1, 0)),
            CellArray([[x] for x in seqs]) if seqs
            else CellArray([], ncols=1)])

    RESTRICT_ENZYMES = {
        "ecori": ("GAATTC", 1), "bamhi": ("GGATCC", 1),
        "hindiii": ("AAGCTT", 1), "hspai": ("GCGC", 1),
        "noti": ("GCGGCCGC", 2), "xhoi": ("CTCGAG", 1),
        "psti": ("CTGCAG", 5), "smai": ("CCCGGG", 3),
        "kpni": ("GGTACC", 5), "saci": ("GAGCTC", 5),
        "sali": ("GTCGAC", 1), "xbai": ("TCTAGA", 1),
        "ncoi": ("CCATGG", 1), "ndei": ("CATATG", 2),
        "ecorv": ("GATATC", 3), "alui": ("AGCT", 2),
        "haeiii": ("GGCC", 2), "taqi": ("TCGA", 1),
        "mspi": ("CCGG", 1), "hpaii": ("CCGG", 1),
        "bglii": ("AGATCT", 1), "spei": ("ACTAGT", 1),
        "sphi": ("GCATGC", 5), "apai": ("GGGCCC", 5),
        "mlui": ("ACGCGT", 1), "nhei": ("GCTAGC", 1),
        "paci": ("TTAATTAA", 5), "pmei": ("GTTTAAAC", 4),
        "swai": ("ATTTAAAT", 4), "asci": ("GGCGCGCC", 2),
        "fsei": ("GGCCGGCC", 6), "bsai": ("GGTCTC", 7),
        "bsmbi": ("CGTCTC", 7), "saci": ("GAGCTC", 5),
    }
    CLEAVE_ENZYMES = {
        "trypsin": ("[KR](?!P)", 1),
        "chymotrypsin": ("[WYF](?!P)", 1),
        "glu-c": ("[ED](?!P)", 1), "gluc": ("[ED](?!P)", 1),
        "asp-n": ("D", 0), "aspn": ("D", 0),
        "lys-c": ("K(?!P)", 1), "lysc": ("K(?!P)", 1),
        "arg-c": ("R(?!P)", 1), "argc": ("R(?!P)", 1),
        "cnbr": ("M", 1),
        "pepsin": ("[FLWY](?!P)", 1),
        "elastase": ("[AGV](?!P)", 1),
        "thermolysin": ("[AFILMV]", 0),
        "proteinase k": ("[AFILVWY]", 1),
        "proteinasek": ("[AFILVWY]", 1),
        "factor xa": ("IEGR", 4), "factorxa": ("IEGR", 4),
        "thrombin": ("LVPRGS", 4),
        "enterokinase": ("DDDDK", 5),
        "tev": ("ENLYFQ", 6),
    }

    def digest(name, seq, pattern, position, partial,
               regex_pattern):
        if regex_pattern:
            pat = pattern.replace("(?~", "(?!")
            try:
                hits = [m.start() for m in
                        _re.finditer("(?=" + pat + ")", seq)]
            except _re.error:
                err(name, "الگوی برش نامعتبر است")
        else:
            # nucleotide pattern with ambiguous codes, or a
            # regular expression when it contains meta chars
            if any(c in pattern for c in "[]()^$.*+?|\\"):
                try:
                    hits = [m.start() for m in _re.finditer(
                        "(?=" + pattern + ")", seq)]
                except _re.error:
                    err(name, "الگوی برش نامعتبر است")
            else:
                hits = []
                for i in range(len(seq) - len(pattern) + 1):
                    if all(seq[i + j] in AMB.get(
                            pattern[j], pattern[j]) or
                            seq[i + j] == pattern[j]
                            for j in range(len(pattern))):
                        hits.append(i)
        cuts = sorted({h + position for h in hits
                       if 0 < h + position < len(seq)})
        if partial < 1:
            cuts = [c for c in cuts
                    if random.random() < partial]
        bounds = [0] + cuts + [len(seq)]
        frags = [seq[bounds[i]:bounds[i + 1]]
                 for i in range(len(bounds) - 1)]
        return frags, cuts

    def digest_out(it, frags, cuts):
        return multi_out(it, [
            CellArray([[f] for f in frags]),
            np.array([[0] + cuts], float),
            np.array([[len(f) for f in frags]], float)])

    def b_restrict(it, a):
        need_args("restrict", a, 2)
        rest = list(a[2:])
        position = None
        if rest and text_of(rest[0]) is None:
            position = int(scalar("restrict", rest[0],
                                  "Position"))
            rest = rest[1:]
        opts = name_value("restrict", rest, ["PartialDigest"])
        partial = scalar("restrict", opts["PartialDigest"],
                         "PartialDigest") \
            if "PartialDigest" in opts else 1.0
        if not 0 <= partial <= 1:
            err("restrict", "PartialDigest میان 0 و 1 است")
        s, _ = parse_seq("restrict", a[0], "nt")
        key = text_opt("restrict", a[1], "Enzyme")
        if position is None:
            hit = RESTRICT_ENZYMES.get(key.lower())
            if hit is None:
                err("restrict", "آنزیم در زیرمجموعهٔ این خانه "
                    "نیست؛ الگو و Position بده (ماندهٔ "
                    "کاتالوگ: REBASE کامل)")
            pattern, position = hit
        else:
            pattern = key.upper()
        frags, cuts = digest("restrict", s, pattern,
                             position, partial, False)
        return digest_out(it, frags, cuts)

    def b_cleave(it, a):
        need_args("cleave", a, 2)
        rest = list(a[2:])
        position = None
        if rest and text_of(rest[0]) is None:
            position = int(scalar("cleave", rest[0],
                                  "Position"))
            rest = rest[1:]
        opts = name_value("cleave", rest, ["PartialDigest"])
        partial = scalar("cleave", opts["PartialDigest"],
                         "PartialDigest") \
            if "PartialDigest" in opts else 1.0
        if not 0 <= partial <= 1:
            err("cleave", "PartialDigest میان 0 و 1 است")
        s, _ = parse_seq("cleave", a[0], "aa")
        key = text_opt("cleave", a[1], "Enzyme")
        if position is None:
            hit = CLEAVE_ENZYMES.get(key.lower())
            if hit is None:
                err("cleave", "آنزیم در زیرمجموعهٔ این خانه "
                    "نیست؛ الگو و Position بده (ماندهٔ "
                    "کاتالوگ)")
            pattern, position = hit
        else:
            pattern = key
        frags, cuts = digest("cleave", s, pattern, position,
                             partial, True)
        return digest_out(it, frags, cuts)

    def b_cleavelookup(it, a):
        if not a:
            return CellArray([[k] for k in
                              sorted(CLEAVE_ENZYMES)])
        need_args("cleavelookup", a, 1, 1)
        key = text_opt("cleavelookup", a[0], "Enzyme")
        hit = CLEAVE_ENZYMES.get(key.lower())
        if hit is None:
            err("cleavelookup", "آنزیم در زیرمجموعهٔ این "
                "خانه نیست (ماندهٔ کاتالوگ)")
        return struct_of({
            "Enzyme": key, "Pattern": hit[0],
            "Position": np.array([[float(hit[1])]])})

    # ----- localalign / seqshoworfs / display / isotope -----

    def b_localalign(it, a):
        need_args("localalign", a, 2)
        rest = list(a[2:])
        # reuse swalign parsing by delegating per segment:
        # extract NumAlignments first
        num = 10
        cleaned = []
        i = 0
        while i < len(rest):
            if text_of(rest[i]) is not None and \
                    text_of(rest[i]).strip().lower() == \
                    "numalignments":
                num = int(scalar("localalign", rest[i + 1],
                                 "NumAlignments"))
                i += 2
            else:
                cleaned.append(rest[i])
                i += 1
        if num < 1:
            err("localalign", "NumAlignments مثبت است")
        s1, _ = parse_seq("localalign", a[0], "aa") \
            if not any(c in "U" for c in
                       (text_of(a[0]) or "")) else \
            parse_seq("localalign", a[0], "nt")
        # score via swalign on segments of seq1
        sw = make_align("swalign", True)
        segments = [(0, s1)]
        scores, aligns, starts = [], [], []
        for _ in range(num):
            best = None
            for off, seg in segments:
                if not seg:
                    continue
                # call swalign with nout=3 through a shim
                class _Shim:
                    _nout_stack = [3]
                res = sw(_Shim(), [seg, a[1]] + cleaned)
                outs = list(res)
                sc = float(np.asarray(outs[0]).ravel()[0])
                if best is None or sc > best[0]:
                    best = (sc, off, seg, outs)
            if best is None or best[0] <= 0:
                break
            sc, off, seg, outs = best
            al = outs[1]
            st = np.asarray(outs[2], float).ravel()
            scores.append(sc)
            aligns.append(al)
            starts.append([off + st[0], st[1]])
            # mask the used seq1 span
            used_len = len(al.data[0][0].replace("-", ""))
            u0 = off + int(st[0]) - 1
            u1 = u0 + used_len
            new_segments = []
            for o2, seg2 in segments:
                e2 = o2 + len(seg2)
                if e2 <= u0 or o2 >= u1:
                    new_segments.append((o2, seg2))
                else:
                    if o2 < u0:
                        new_segments.append(
                            (o2, seg2[:u0 - o2]))
                    if e2 > u1:
                        new_segments.append(
                            (u1, seg2[u1 - o2:]))
            segments = new_segments
        if not scores:
            return multi_out(it, [
                np.zeros((1, 0)),
                CellArray([], ncols=1), np.zeros((2, 0))])
        return multi_out(it, [
            np.array([scores], float),
            CellArray([[al] for al in aligns]),
            np.array(starts, float).T])

    def b_seqshoworfs(it, a):
        need_args("seqshoworfs", a, 1)
        opts = name_value("seqshoworfs", list(a[1:]),
                          ["Frames", "GeneticCode",
                           "MinimumLength",
                           "AlternativeStartCodons",
                           "Color", "Columns"])
        s, _ = parse_seq("seqshoworfs", a[0], "nt")
        s = s.replace("U", "T")
        code = code_num("seqshoworfs", opts["GeneticCode"]) \
            if "GeneticCode" in opts else 1
        cmap, alt_starts = code_map(code)
        alt = bool_opt("seqshoworfs",
                       opts["AlternativeStartCodons"],
                       "AlternativeStartCodons") \
            if "AlternativeStartCodons" in opts else False
        min_len = int(scalar("seqshoworfs",
                             opts["MinimumLength"],
                             "MinimumLength")) \
            if "MinimumLength" in opts else 30
        if "Frames" in opts:
            fv = opts["Frames"]
            if text_of(fv) is not None:
                frames = [1, 2, 3, -1, -2, -3] \
                    if text_of(fv).strip().lower() == "all" \
                    else err("seqshoworfs",
                             "Frames بردار یا 'all' است")
            else:
                frames = [int(x) for x in np.asarray(
                    as_array(fv), float).ravel()]
        else:
            frames = [1, 2, 3]
        if any(f not in (1, 2, 3, -1, -2, -3)
               for f in frames):
            err("seqshoworfs", "Frames از ±1 تا ±3 است")
        starts_codon = {"ATG"} | (alt_starts if alt
                                  else set())
        rows = []
        for f in frames:
            seq = s if f > 0 else complement(s)[::-1]
            off = abs(f) - 1
            i = off
            while i + 3 <= len(seq):
                codon = seq[i:i + 3]
                if codon in starts_codon:
                    j = i
                    while j + 3 <= len(seq) and \
                            cmap.get(seq[j:j + 3], "X") != "*":
                        j += 3
                    if j + 3 <= len(seq):
                        length = (j + 3 - i) // 3
                        if length >= min_len:
                            if f > 0:
                                rows.append((f, i + 1, j + 3,
                                             length))
                            else:
                                rows.append(
                                    (f, len(s) - (j + 3) + 1,
                                     len(s) - i, length))
                        i = j + 3
                        continue
                i += 3
        return struct_of({
            "Frame": np.array([[r[0] for r in rows]], float)
            if rows else np.zeros((1, 0)),
            "Start": np.array([[r[1] for r in rows]], float)
            if rows else np.zeros((1, 0)),
            "Stop": np.array([[r[2] for r in rows]], float)
            if rows else np.zeros((1, 0)),
            "Length": np.array([[r[3] for r in rows]],
                               float)
            if rows else np.zeros((1, 0))})

    def b_seqdisp(it, a):
        need_args("seqdisp", a, 1)
        opts = name_value("seqdisp", list(a[1:]),
                          ["Row", "Column", "ShowNumbers"])
        row = int(scalar("seqdisp", opts["Row"], "Row")) \
            if "Row" in opts else 60
        col = int(scalar("seqdisp", opts["Column"],
                         "Column")) \
            if "Column" in opts else 10
        show = bool_opt("seqdisp", opts["ShowNumbers"],
                        "ShowNumbers") \
            if "ShowNumbers" in opts else True
        if row < 1 or col < 1 or row % col:
            err("seqdisp", "Row بر Column بخش‌پذیر است")
        seqs = seq_list("seqdisp", a[0])
        lines = []
        for s in seqs:
            for i in range(0, len(s), row):
                chunk = s[i:i + row]
                grouped = " ".join(
                    chunk[j:j + col]
                    for j in range(0, len(chunk), col))
                lines.append(
                    f"{i + 1:6d} {grouped}" if show
                    else grouped)
        return "\n".join(lines)

    def b_seqlogo(it, a):
        need_args("seqlogo", a, 1)
        opts = name_value("seqlogo", list(a[1:]),
                          ["Alphabet", "Gaps", "StartAt",
                           "EndAt", "DisplayLogo"])
        seqs = seq_list("seqlogo", a[0])
        alpha = alpha_opt("seqlogo", opts, seqs)
        prof = profile_of("seqlogo", seqs, alpha, False)
        tot = prof.sum(axis=0, keepdims=True)
        freq = np.divide(prof, tot, out=np.zeros_like(prof),
                         where=tot > 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            ent = -np.nansum(np.where(
                freq > 0, freq * np.log2(freq), 0), axis=0)
        info = np.log2(len(freq)) - ent
        heights = freq * np.maximum(info, 0)
        lo = int(scalar("seqlogo", opts["StartAt"],
                        "StartAt")) - 1 \
            if "StartAt" in opts else 0
        hi = int(scalar("seqlogo", opts["EndAt"], "EndAt")) \
            if "EndAt" in opts else heights.shape[1]
        return heights[:, lo:hi]

    def b_proteinplot(it, a):
        need_args("proteinplot", a, 1)
        s = protein_seq("proteinplot", a[0])
        kd = {"A": 1.8, "R": -4.5, "N": -3.5, "D": -3.5,
              "C": 2.5, "Q": -3.5, "E": -3.5, "G": -0.4,
              "H": -3.2, "I": 4.5, "L": 3.8, "K": -3.9,
              "M": 1.9, "F": 2.8, "P": -1.6, "S": -0.8,
              "T": -0.7, "W": -0.9, "Y": -1.3, "V": 4.2}
        tot = atomic_tot(s)
        return struct_of({
            "Sequence": s,
            "Length": np.array([[float(len(s))]]),
            "MolWeight": np.array([[float(tot @ ATOMW)]]),
            "Hydrophobicity": np.array(
                [[float(np.mean([kd[c] for c in s]))]])})

    ISOTOPES = {
        "C": [(0, 0.9893), (1, 0.0107)],
        "H": [(0, 0.999885), (1, 0.000115)],
        "N": [(0, 0.99636), (1, 0.00364)],
        "O": [(0, 0.99757), (1, 0.00038), (2, 0.00205)],
        "S": [(0, 0.9499), (1, 0.0075), (2, 0.0425),
              (4, 0.0001)],
    }
    MONO = {"C": 12.0, "H": 1.007825, "N": 14.003074,
            "O": 15.994915, "S": 31.972071}
    AVG = dict(zip("CHNOS", [12.011, 1.00794, 14.0067,
                              15.9994, 32.065]))

    def b_isotopicdist(it, a):
        need_args("isotopicdist", a, 1)
        opts = name_value("isotopicdist", list(a[1:]),
                          ["NTerminal", "CTerminal",
                           "Resolution", "FFTResolution",
                           "FFTRange", "FFTLocation",
                           "NoiseThreshold", "ShowPlot",
                           "Charge"])
        if isinstance(a[0], StructArray):
            d = a[0].data[0][0]
            counts = {el: float(np.asarray(
                as_array(d[el]), float).ravel()[0])
                for el in "CHNOS" if el in d}
        elif text_of(a[0]) is not None:
            s = protein_seq("isotopicdist", a[0])
            tot = atomic_tot(s)
            counts = dict(zip("CHNOS", tot))
        else:
            vec = np.asarray(as_array(a[0]), float).ravel()
            if len(vec) > 5:
                err("isotopicdist",
                    "بردار ترکیب حداکثر 5 عنصر CHNOS است")
            counts = dict(zip("CHNOS", vec))
        if any(v < 0 or v != int(v)
               for v in counts.values()) or \
                sum(counts.values()) == 0:
            err("isotopicdist", "شمار اتم صحیح مثبت است")
        dist = np.array([1.0])
        for el, cnt in counts.items():
            cnt = int(cnt)
            if not cnt:
                continue
            poly = np.zeros(max(k for k, _ in
                                ISOTOPES[el]) + 1)
            for k, p in ISOTOPES[el]:
                poly[k] = p
            # polynomial power by repeated squaring (FFT-free
            # convolution; counts here are peptide-scale)
            result = np.array([1.0])
            base = poly
            e = cnt
            while e:
                if e & 1:
                    result = np.convolve(result, base)
                e >>= 1
                if e:
                    base = np.convolve(base, base)
            dist = np.convolve(dist, result)
        mono = sum(MONO[el] * c for el, c in counts.items())
        avg = sum(AVG[el] * c for el, c in counts.items())
        nominal = int(round(mono))
        rel = dist / dist.max()
        thr = scalar("isotopicdist", opts["NoiseThreshold"],
                     "NoiseThreshold") \
            if "NoiseThreshold" in opts else 1e4
        keep = [i for i, v in enumerate(rel)
                if v >= 1.0 / thr]
        md = np.array([[mono + i * 1.00335, rel[i]]
                       for i in keep], float)
        info = struct_of({
            "MonoisotopicMass": np.array([[mono]]),
            "AverageMass": np.array([[avg]]),
            "MostAbundantMass": np.array(
                [[mono + int(np.argmax(dist)) * 1.00335]]),
            "NominalMass": np.array([[float(nominal)]]),
            "Formula": struct_of(
                {el: np.array([[float(counts.get(el, 0))]])
                 for el in "CHNOS"})})
        # density function: Gaussian-broadened grid when a
        # resolution is given, else the nominal peaks
        if "Resolution" in opts:
            res = scalar("isotopicdist", opts["Resolution"],
                         "Resolution")
            if res <= 0:
                err("isotopicdist", "Resolution مثبت است")
            grid = np.arange(md[0, 0] - 2, md[-1, 0] + 2,
                             res / 5.0)
            dens = np.zeros_like(grid)
            sigma = res / 2.3548
            for mass, amp in md:
                dens += amp * np.exp(
                    -0.5 * ((grid - mass) / sigma) ** 2)
            df = np.column_stack([grid, dens])
        else:
            df = md
        return multi_out(it, [md, info, df])


    # ---------- registration ----------

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("aa2int", b_aa2int,
        "int = aa2int(seq) یا aa2int(seq,'Unknown',u)\n"
        "تبدیل آمینواسید به عدد صحیح 1 تا 25 با ترتیب "
        "ARNDCQEGHILKMFPSTWYVBZX*-؛ نویسهٔ ناشناخته فقط با "
        "Unknown پذیرفته می‌شود.\n"
        "مثال: v = aa2int('ARND')", (-1, 1))
    add("aa2nt", b_aa2nt,
        "nt = aa2nt(seq,Name,Value)\n"
        "ترجمهٔ معکوس آمینواسید به کدون؛ برای آمینواسید "
        "چندکدونی کدون تصادفی برگزیده می‌شود. گزینه‌ها: "
        "GeneticCode (پیش‌فرض 1) و Alphabet ('DNA' پیش‌فرض "
        "یا 'RNA').\nمثال: s = aa2nt('MWK')", (-1, 1))
    add("dna2rna", make_convert("dna2rna", "nt", dna2rna_fn),
        "rna = dna2rna(seq)\nتبدیل DNA به RNA با T به U؛ "
        "حرف U در ورودی خطاست.\n"
        "مثال: s = dna2rna('ACGT')", (-1, 1))
    add("rna2dna", make_convert("rna2dna", "nt", rna2dna_fn),
        "dna = rna2dna(seq)\nتبدیل RNA به DNA با U به T؛ "
        "حرف T در ورودی خطاست.\n"
        "مثال: s = rna2dna('ACGU')", (-1, 1))
    add("int2aa", b_int2aa,
        "aa = int2aa(int)\nتبدیل عدد صحیح 1 تا 25 به "
        "آمینواسید.\nمثال: s = int2aa([1 2 3])", (-1, 1))
    add("int2nt", b_int2nt,
        "nt = int2nt(int)\nتبدیل عدد صحیح 1 تا 16 به "
        "نوکلئوتید با ترتیب ACGTRYKMWSBDHVN-.\n"
        "مثال: s = int2nt([1 2 3 4])", (-1, 1))
    add("nt2aa", b_nt2aa,
        "aa = nt2aa(seq,Name,Value)\n"
        "ترجمهٔ نوکلئوتید به آمینواسید. گزینه‌ها: Frame "
        "(1 پیش‌فرض یا 2 یا 3 یا 'all' با سلول 3 در 1) و "
        "GeneticCode (1 پیش‌فرض؛ شماره یا نام) و "
        "AlternativeStartCodons (true پیش‌فرض).\n"
        "مثال: s = nt2aa('ATGGCTTAA')", (-1, 1))
    add("nt2int", b_nt2int,
        "int = nt2int(seq)\nتبدیل نوکلئوتید به عدد صحیح "
        "1 تا 16؛ U برابر 4 و X برابر 15 است.\n"
        "مثال: v = nt2int('ACGT')", (-1, 1))
    add("seqcomplement",
        make_convert("seqcomplement", "nt",
                     lambda name, s: complement(s)),
        "c = seqcomplement(seq)\nمکمل توالی نوکلئوتیدی؛ "
        "مکمل A برابر U است اگر U در توالی باشد وگرنه T.\n"
        "مثال: s = seqcomplement('ATCG')", (-1, 1))
    add("seqrcomplement",
        make_convert("seqrcomplement", "nt",
                     lambda name, s: complement(s)[::-1]),
        "c = seqrcomplement(seq)\nمکمل معکوس توالی "
        "نوکلئوتیدی.\nمثال: s = seqrcomplement('ATCG')",
        (-1, 1))
    add("seqreverse",
        make_convert("seqreverse", "nt",
                     lambda name, s: s[::-1]),
        "r = seqreverse(seq)\nمعکوس توالی نوکلئوتیدی.\n"
        "مثال: s = seqreverse('ATCG')", (-1, 1))
    add("aacount", b_aacount,
        "st = aacount(seq,Name,Value)\n"
        "شمارش 20 آمینواسید در ساختار. گزینه‌ها: Ambiguous "
        "('ignore' پیش‌فرض یا 'bundle' یا 'prorate' یا "
        "'individual' یا 'warn') و Gaps و Chart.\n"
        "مثال: st = aacount('ARNDCQ')", (-1, 1))
    add("basecount", b_basecount,
        "st = basecount(seq,Name,Value)\n"
        "شمارش A و C و G و T در ساختار؛ U در T شمرده "
        "می‌شود. گزینه‌ها: Ambiguous ('ignore' پیش‌فرض یا "
        "'bundle' یا 'prorate' یا 'individual' یا 'warn') "
        "و Gaps و Chart.\n"
        "مثال: st = basecount('TAGCTGGC')", (-1, 1))
    add("codoncount", b_codoncount,
        "[codons,arr] = codoncount(seq,Name,Value)\n"
        "شمارش 64 کدون در ساختار و آرایهٔ 4 در 4 در 4 با "
        "ترتیب A و C و G و T. گزینه‌ها: Frame و Reverse و "
        "Ambiguous و Figure و GeneticCode.\n"
        "مثال: [c,a] = codoncount('ATGGCTTAA')", (-1, 2))
    add("dimercount", b_dimercount,
        "st = dimercount(seq)\nشمارش 16 دایمر هم‌پوشان و "
        "میدان Others برای دایمرهای مبهم یا شکاف‌دار.\n"
        "مثال: st = dimercount('ACGTACGT')", (-1, 1))
    add("nmercount", b_nmercount,
        "t = nmercount(seq,n)\nشمارش n-مرهای هم‌پوشان؛ "
        "سلول N در 2 از واژه‌های دیده‌شدهٔ مرتب و شمارش "
        "آن‌ها.\nمثال: t = nmercount('ACGTACGT',3)",
        (-1, 1))
    add("codonbias", b_codonbias,
        "st = codonbias(seq,Name,Value)\n"
        "بسآمد درصدی کدون‌های هر آمینواسید در میدان‌های "
        "Codon و Freq. گزینه‌ها: GeneticCode و Frame و "
        "Reverse و Ambiguous و Pie.\n"
        "مثال: st = codonbias('ATGGCTGCC')", (-1, 1))
    add("cpgisland", b_cpgisland,
        "st = cpgisland(seq,Name,Value)\n"
        "جزیره‌های CpG با میدان‌های Starts و Stops. "
        "گزینه‌ها: Window (100 پیش‌فرض) و IslandSize (200) "
        "و CGThreshold (0.5) و RatioThreshold (0.6) و "
        "Plot.\nمثال: st = cpgisland('CGCGCGCGCG')", (-1, 1))
    add("seqwordcount", b_seqwordcount,
        "n = seqwordcount(seq,word)\nشمارش ناهم‌پوشان واژه "
        "در توالی؛ نماد مبهم واژه همهٔ امکان‌هایش را "
        "می‌گیرد.\nمثال: n = seqwordcount('ACGTACGT','ACG')",
        (-1, 1))
    add("aminolookup", b_aminolookup,
        "s = aminolookup(seq) یا aminolookup('Code',c) و "
        "'Integer' و 'Abbreviation' و 'Name'\n"
        "تبدیل یک‌حرفی به سه‌حرفی و برعکس (سه‌حرفی با "
        "حرف نخست بزرگ) و جست‌وجوی جدول آمینواسید؛ بی "
        "ورودی جدول کامل است.\n"
        "مثال: s = aminolookup('MWK')", (-1, 1))
    add("baselookup", b_baselookup,
        "s = baselookup('Complement',seq) یا 'Code' و "
        "'Integer' و 'Name'\n"
        "مکمل توالی و جست‌وجوی جدول نوکلئوتید؛ بی ورودی "
        "جدول کامل است.\n"
        "مثال: s = baselookup('Complement','ATCG')",
        (-1, 1))
    add("geneticcode", b_geneticcode,
        "g = geneticcode(code)\nساختار نگاشت 64 کدون به "
        "آمینواسید؛ code شماره یا نام و پیش‌فرض 1 است.\n"
        "مثال: g = geneticcode(1)", (-1, 1))
    add("revgeneticcode", b_revgeneticcode,
        "r = revgeneticcode(code)\nساختار نگاشت معکوس: "
        "اختصار سه‌حرفی هر آمینواسید به سلول ستونی "
        "کدون‌هایش.\nمثال: r = revgeneticcode(1)", (-1, 1))
    add("atomiccomp", b_atomiccomp,
        "st = atomiccomp(seq)\nترکیب اتمی پروتئین با "
        "میدان‌های C و H و N و O و S.\n"
        "مثال: st = atomiccomp('ARNDCQ')", (-1, 1))
    add("molweight", b_molweight,
        "w = molweight(seq)\nوزن مولکولی پروتئین بر حسب "
        "دالتون با جرم‌های اتمی میانگین.\n"
        "مثال: w = molweight('ARNDCQ')", (-1, 1))
    add("isoelectric", b_isoelectric,
        "[pI,charge] = isoelectric(seq,Name,Value)\n"
        "نقطهٔ ایزوالکتریک و بار خالص؛ گزینهٔ Charge pH "
        "بار است (7.2 پیش‌فرض) و Chart پذیرفته و بی‌نمایش "
        "است.\nمثال: [p,c] = isoelectric('ARNDCQ')",
        (-1, 2))
    add("nwalign", make_align("nwalign", False),
        "[score,alignment,start] = nwalign(s1,s2,Name,Value)\n"
        "هم‌ترازی سراسری Needleman-Wunsch؛ alignment سلول "
        "3 در 1 از سه سطر است. گزینه‌ها: Alphabet ('AA' "
        "پیش‌فرض یا 'NT') و ScoringMatrix (BLOSUM50 یا "
        "NUC44 یا ماتریس عددی) و Scale و GapOpen (8 "
        "پیش‌فرض) و ExtendGap و Glocal و Showscore.\n"
        "مثال: [sc,al] = nwalign('HEAGAWGHEE','PAWHEAE')",
        (-1, 3))
    add("swalign", make_align("swalign", True),
        "[score,alignment,start] = swalign(s1,s2,Name,Value)\n"
        "هم‌ترازی موضعی Smith-Waterman؛ alignment سلول "
        "3 در 1 از سه سطر است. گزینه‌ها: Alphabet ('AA' "
        "پیش‌فرض یا 'NT') و ScoringMatrix (BLOSUM50 یا "
        "NUC44 یا ماتریس عددی) و Scale و GapOpen (8 "
        "پیش‌فرض) و ExtendGap و Showscore.\n"
        "مثال: [sc,al] = swalign('HEAGAWGHEE','PAWHEAE')",
        (-1, 3))
    # step 457 neighbours (D2) and matrices (D4)
    add("oligoprop", b_oligoprop,
        "st = oligoprop(seq,Name,Value)\n"
        "ویژگی‌های الیگونوکلئوتید DNA: GC و GCdelta و "
        "Hairpins و Dimers (سلول سطرها) و MolWeight و Tm "
        "شش‌روشی و Thermo چهار در سه. گزینه‌ها: Salt و "
        "Temp و Primerconc و HPBase و HPLoop و "
        "Dimmerlength.\nمثال: st = oligoprop('ACGTAGAGGACGTN')",
        (-1, 1))
    add("ntdensity", b_ntdensity,
        "[st,high] = ntdensity(seq,Name,Value)\n"
        "چگالی لغزان A و C و G و T و AT و CG در ساختار؛ "
        "گزینهٔ Window (100 پیش‌فرض) و CGThreshold.\n"
        "مثال: st = ntdensity('ACGTACGT','Window',4)",
        (-1, 2))
    add("blosum", b_blosum,
        "[M,info] = blosum(identity,Name,Value)\n"
        "ماتریس BLOSUM50 یا BLOSUM62 با ترتیب "
        "ARNDCQEGHILKMFPSTWYVBZX*؛ گزینهٔ Order و "
        "Extended. سطح‌های دیگر ماندهٔ کاتالوگ است.\n"
        "مثال: M = blosum(62)", (-1, 2))
    add("dayhoff", b_dayhoff,
        "[M,info] = dayhoff(Name,Value)\n"
        "ماتریس Dayhoff (PAM250) با ترتیب استاندارد؛ "
        "گزینهٔ Order و Extended.\nمثال: M = dayhoff",
        (-1, 2))
    add("gonnet", b_gonnet,
        "[M,info] = gonnet(Name,Value)\n"
        "ماتریس Gonnet با ترتیب استاندارد؛ گزینهٔ Order "
        "و Extended.\nمثال: M = gonnet", (-1, 2))
    add("nuc44", b_nuc44,
        "[M,info] = nuc44(Name,Value)\n"
        "ماتریس NUC44 نوکلئوتیدی با ترتیب "
        "ACGTRYKMWSBDHVN-؛ گزینهٔ Order.\n"
        "مثال: M = nuc44", (-1, 2))
    add("pam", b_pam,
        "[M,info] = pam(n,Name,Value)\n"
        "ماتریس PAM250؛ گزینهٔ Order و Extended. "
        "سطح‌های دیگر ماندهٔ کاتالوگ است.\n"
        "مثال: M = pam(250)", (-1, 2))
    add("localalign", b_localalign,
        "[scores,alignments,starts] = localalign(s1,s2,"
        "Name,Value)\n"
        "هم‌ترازی‌های موضعی بهینه و زیربهینهٔ "
        "Smith-Waterman؛ گزینهٔ NumAlignments (10 "
        "پیش‌فرض) و گزینه‌های swalign.\n"
        "مثال: [sc,al,st] = localalign('HEAGAWGHEE',"
        "'PAWHEAE','NumAlignments',2)", (-1, 3))
    add("seqconsensus", b_seqconsensus,
        "[c,score] = seqconsensus(seqs,Name,Value)\n"
        "توالی اجماعی از هم‌ترازی چندگانه یا پروفایل؛ "
        "گزینهٔ Alphabet و Gaps و Limits و "
        "ScoringMatrix.\n"
        "مثال: c = seqconsensus({'ACGT','ACCT'})", (-1, 2))
    add("seqprofile", b_seqprofile,
        "p = seqprofile(seqs,Name,Value)\n"
        "پروفایل بسآمدی هر جایگاه (20 یا 4 سطر)؛ "
        "گزینهٔ Alphabet و Gaps و Counts و Limits.\n"
        "مثال: p = seqprofile({'ACGT','ACCT'})", (-1, 1))
    add("palindromes", b_palindromes,
        "[starts,lengths,seqs] = palindromes(seq,Name,Value)\n"
        "پالیندروم‌های مکمل‌معکوس بیشینه؛ گزینهٔ Length "
        "(6 پیش‌فرض).\n"
        "مثال: [p,l] = palindromes('GAATTC','Length',6)",
        (-1, 3))
    add("restrict", b_restrict,
        "[frags,cuts,lengths] = restrict(seq,enzyme) یا "
        "restrict(seq,pattern,position)\n"
        "برش محدودکننده؛ زیرمجموعهٔ آنزیم‌های رایج و "
        "الگوی دلخواه با Position؛ گزینهٔ PartialDigest. "
        "REBASE کامل ماندهٔ کاتالوگ است.\n"
        "مثال: f = restrict('GAATTCGAATTC','EcoRI')",
        (-1, 3))
    add("cleave", b_cleave,
        "[frags,cuts,lengths] = cleave(seq,enzyme) یا "
        "cleave(seq,pattern,position)\n"
        "برش پروتئازی؛ زیرمجموعهٔ آنزیم‌های رایج و "
        "الگوی دلخواه با Position؛ گزینهٔ PartialDigest.\n"
        "مثال: f = cleave('ARNDKQ','trypsin')", (-1, 3))
    add("cleavelookup", b_cleavelookup,
        "st = cleavelookup(enzyme)\n"
        "قاعدهٔ برش آنزیم در ساختار Pattern و Position؛ "
        "بی ورودی فهرست آنزیم‌های این خانه است.\n"
        "مثال: st = cleavelookup('trypsin')", (-1, 1))
    add("randseq", b_randseq,
        "s = randseq(n,Name,Value)\n"
        "توالی تصادفی؛ گزینهٔ Alphabet ('dna' پیش‌فرض یا "
        "'rna' یا 'amino') و Weights و FromStructure و "
        "Case و DataType.\nمثال: s = randseq(20)", (-1, 1))
    add("seq2regexp", b_seq2regexp,
        "r = seq2regexp(seq,Name,Value)\n"
        "تبدیل نمادهای مبهم به عبارت باقاعده؛ گزینهٔ "
        "Alphabet و Ambiguous.\n"
        "مثال: r = seq2regexp('ACWTMAN')", (-1, 1))
    add("seqmatch", b_seqmatch,
        "idx = seqmatch(query,library,Name,Value)\n"
        "شاخص نخستین تطابق هر پرس‌وجو در کتابخانه (0 بی "
        "تطابق)؛ گزینهٔ exact.\n"
        "مثال: i = seqmatch({'chr1'},"
        "{'chr2','chr1'},'exact',true)", (-1, 1))
    add("seqshoworfs", b_seqshoworfs,
        "st = seqshoworfs(seq,Name,Value)\n"
        "چارچوب‌های خوانش باز در ساختار Frame و Start و "
        "Stop و Length؛ گزینهٔ Frames و GeneticCode و "
        "MinimumLength و AlternativeStartCodons.\n"
        "مثال: st = seqshoworfs('ATGGCTTAA',"
        "'MinimumLength',2)", (-1, 1))
    add("proteinplot", b_proteinplot,
        "st = proteinplot(seq)\n"
        "خلاصهٔ ویژگی پروتئین (طول و وزن مولکولی و "
        "آب‌گریزی میانگین)؛ پنجرهٔ نمودار در این خانه "
        "نیست.\nمثال: st = proteinplot('ARNDCQ')", (-1, 1))
    add("isotopicdist", b_isotopicdist,
        "[MD,info,DF] = isotopicdist(seq,Name,Value)\n"
        "توزیع ایزوتوپی پپتید یا ترکیب CHNOS؛ گزینهٔ "
        "Resolution و NoiseThreshold و ShowPlot.\n"
        "مثال: [md,info] = isotopicdist('PEPTIDE')",
        (-1, 3))
    add("seqlogo", b_seqlogo,
        "h = seqlogo(seqs,Name,Value)\n"
        "ارتفاع حروف لوگوی توالی (محتوای اطلاعاتی در "
        "بسآمد)؛ گزینهٔ Alphabet و StartAt و EndAt.\n"
        "مثال: h = seqlogo({'ACGT','ACCT'})", (-1, 1))
    add("seqdisp", b_seqdisp,
        "s = seqdisp(seq,Name,Value)\n"
        "قالب‌بندی توالی در سطرهای Row (60 پیش‌فرض) و "
        "ستون‌های Column (10) با شمارهٔ سطر.\n"
        "مثال: s = seqdisp('ACGTACGTACGT')", (-1, 1))
    return S
