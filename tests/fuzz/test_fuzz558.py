#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 558 Vehicle Network Toolbox core (Lane 2).

The family was absent: canMessage, canFDMessage, pack,
unpack, canDatabase, canChannel, canFDChannel, transmit,
receive, start and stop (none a builtin at lane start, 4,306
builtins; Mapping steps 426/478, Antenna step 514 and RF
steps 430/518 already covered).  Contracts read from the
official MathWorks pages: canMessage(id,extended,datalength)
standard ID 0..2047, extended 0..536870911, CAN length 0..8,
CAN FD length 0..8/12/16/20/24/32/48/64 with ProtocolMode,
examples canMessage(2500,true,4) and canMessage(1000,false,
64,ProtocolMode="CAN FD") DLC 15 and canMessage(candb,
"WheelSpeeds") ID 1200; pack(message,value,startbit,
signalsize,byteorder) startbit is the least significant bit
position 0..63, signalsize 1..64, 'LittleEndian'/'BigEndian',
example int16(1000) at bit 0 gives Data [232 3 0 0 0 0 0 0],
double 3.14 needs 64 bits, single -40 needs 32 bits;
unpack(message,startbit,signalsize,byteorder,datatype) with
uint8..int64/single/double; canDatabase(dbcFile) Name/Path/
Nodes/NodeInfo/Messages/MessageInfo/Attributes/
AttributeInfo; messageInfo/signalInfo/nodeInfo/
attributeInfo/valueTableText(db,MsgName,SignalName,
TableVal) example 'pump error', signal fields Name/Comment/
StartBit/SignalSize/ByteOrder/Signed/ValueType/Class/
Factor/Offset/Minimum/Maximum/Units/ValueTable/
Multiplexor/Multiplexed/MultiplexMode/RxNodes;
attachDatabase(message,database) and attachDatabase
(message,[]); canChannel('MathWorks','Virtual 1',1)
BusSpeed 500000, FilterHistory 'Standard ID Filter: Allow
All | Extended ID Filter: Allow All', canFDChannel
ArbitrationBusSpeed 500000 DataBusSpeed 2000000,
configBusSpeed(ch,500000,1000000), canFDMessage(500,false,
12); filterAllowOnly [500 2000] 'Standard', filterAllowAll,
filterBlockAll; extractAll/extractRecent/extractTime
(message,starttime,endtime) inclusive.  Seeded fuzz (three
seeds) against independent references written separately
here (bit-position walk for both byte orders, DBC signal
layout with factor/offset scaling, virtual-bus filter
logic, extract selection logic): all elements tied to the
new names, so mismatches go from the element count
(absence) to 0.  Twelve undocumented candidate names were
rejected.  Deviations D1-D8 are catalogued in fuzz558-fa.md;
D3 pinned as expectedFailure (real hardware); D1, D2,
D4-D7 pins removed at step 561 (ext_compat561 closes
them); D8 honest without a pin.
"""
import math
import os
import struct as _struct
import tempfile
import unittest

import numpy as np

import mr

NAMES = ("canMessage canFDMessage pack unpack canDatabase "
         "messageInfo signalInfo nodeInfo attributeInfo "
         "valueTableText attachDatabase canChannel "
         "canFDChannel canChannelList canFDChannelList "
         "start stop transmit receive filterAllowAll "
         "filterAllowOnly filterBlockAll extractAll "
         "extractRecent extractTime configBusSpeed").split()
REJECTED = ("canBus canFrame canSignal canEncode canDecode "
            "canTransmit canReceive canFilter dbcDatabase "
            "canDbc vehicleChannel canNode canLog").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def ref_positions(start, size, order):
    """Independent bit walk: start is the LSB position;
    little-endian climbs to higher addresses, big-endian
    climbs within the byte then continues at bit 0 of the
    previous byte."""
    pos = []
    p = start
    for _ in range(size):
        pos.append(p)
        if order == "LittleEndian":
            p += 1
        else:
            p = p - 15 if p % 8 == 7 else p + 1
    return pos


def ref_pack(nbytes, bits, start, size, order, base=None):
    data = bytearray(base if base is not None
                     else bytes(nbytes))
    for i, p in enumerate(ref_positions(start, size, order)):
        if (bits >> i) & 1:
            data[p // 8] |= (1 << (p % 8))
        else:
            data[p // 8] &= ~(1 << (p % 8))
    return bytes(data)


class TestVehicleNetwork558(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_documented_anchors_and_defaults(self):
        e = env(
            # documented canMessage examples
            "m1=canMessage(2500,true,4);"
            "m2=canMessage(1000,false,64,"
            "ProtocolMode=\"CAN FD\");"
            "m3=canFDMessage(500,false,12);"
            # documented pack/unpack examples
            "message=canMessage(500,false,8);"
            "pack(message,int16(1000),0,16,'LittleEndian');"
            "d1=message.Data;"
            "v1=unpack(message,0,16,'LittleEndian','int16');"
            "pack(message,3.14,0,64,'LittleEndian');"
            "v2=unpack(message,0,64,'LittleEndian','double');"
            "pack(message,single(-40),0,32,'LittleEndian');"
            "v3=unpack(message,0,32,\"LittleEndian\","
            "'single');"
            # documented channel defaults and filter history
            "ch=canChannel('MathWorks','Virtual 1',1);"
            "fd=canFDChannel('MathWorks','Virtual 1',1);"
            "configBusSpeed(fd,500000,1000000);"
            "lst=canChannelList();h=height(lst);"
            "filterAllowOnly(ch,[500 2000],'Standard');"
            "fh=ch.FilterHistory;"
            "filterAllowAll(ch,'Standard');fh2=ch.FilterHistory;")
        self.assertEqual(e["m1"].data[0][0]["ID"][0, 0], 2500)
        self.assertEqual(
            e["m1"].data[0][0]["Extended"][0, 0], 1)
        self.assertEqual(
            e["m1"].data[0][0]["Data"].shape, (1, 4))
        self.assertEqual(e["m2"].data[0][0]["DLC"][0, 0], 15)
        self.assertEqual(
            e["m2"].data[0][0]["ProtocolMode"], "CAN FD")
        self.assertEqual(
            e["m3"].data[0][0]["Length"][0, 0], 12)
        self.assertTrue(np.array_equal(
            e["d1"].astype(int),
            [[232, 3, 0, 0, 0, 0, 0, 0]]))
        self.assertEqual(e["v1"].dtype, np.int16)
        self.assertEqual(int(e["v1"][0, 0]), 1000)
        self.assertAlmostEqual(float(e["v2"][0, 0]), 3.14)
        self.assertEqual(e["v3"].dtype, np.float32)
        self.assertAlmostEqual(float(e["v3"][0, 0]), -40.0)
        ch = e["ch"].data[0][0]
        self.assertEqual(ch["BusSpeed"][0, 0], 500000)
        self.assertEqual(ch["ProtocolMode"], "CAN")
        fd = e["fd"].data[0][0]
        self.assertEqual(fd["ArbitrationBusSpeed"][0, 0],
                         500000)
        self.assertEqual(fd["DataBusSpeed"][0, 0], 1000000)
        self.assertEqual(e["h"][0, 0], 2)
        self.assertEqual(
            e["fh"],
            "Standard ID Filter: Allow Only | "
            "Extended ID Filter: Allow All")
        self.assertEqual(
            e["fh2"],
            "Standard ID Filter: Allow All | "
            "Extended ID Filter: Allow All")

    def test_invalid_inputs_error(self):
        bad = [
            "x=canMessage(2048,false,8);",
            "x=canMessage(536870912,true,8);",
            "x=canMessage(-1,false,8);",
            "x=canMessage(500,false,9);",
            "x=canMessage(500,false,10,'ProtocolMode',"
            "'CAN FD');",
            "x=canFDMessage(500,false,10);",
            "x=canMessage(500,false);",
            "m=canMessage(500,false,8);"
            "pack(m,1,64,8,'LittleEndian');",
            "m=canMessage(500,false,8);"
            "pack(m,1,0,0,'LittleEndian');",
            "m=canMessage(500,false,8);"
            "pack(m,1,0,65,'LittleEndian');",
            "m=canMessage(500,false,8);"
            "pack(m,1,0,16,'MiddleEndian');",
            # big-endian 16 bits from LSB 0 leaves the frame
            "m=canMessage(500,false,8);"
            "pack(m,int16(1000),0,16,'BigEndian');",
            "m=canMessage(500,false,8);"
            "v=unpack(m,0,16,'LittleEndian','int7');",
            "m=canMessage(500,false,8);"
            "v=unpack(m,0,16,'LittleEndian','single');",
            "x=canDatabase('nope.txt');",
            "x=canDatabase('missing558.dbc');",
            "x=canChannel('Vector','CANcaseXL 1',1);",
            "x=canChannel('MathWorks','Virtual 1',3);",
            "a=canChannel('MathWorks','Virtual 1',1);"
            "transmit(a,canMessage(500,false,8));",
            "a=canChannel('MathWorks','Virtual 1',1);"
            "start(a);start(a);",
            "a=canChannel('MathWorks','Virtual 1',1);"
            "start(a);configBusSpeed(a,250000);",
            "a=canChannel('MathWorks','Virtual 1',1);"
            "filterAllowOnly(a,[500],'Middle');",
            "a=canChannel('MathWorks','Virtual 1',1);"
            "b=canChannel('MathWorks','Virtual 1',2);"
            "start(a);start(b);"
            "transmit(a,canFDMessage(500,false,12));",
            "m=canMessage(500,false,8);"
            "x=extractTime(m,10,0);",
            "m=canMessage(500,false,8);"
            "x=extractAll(m,[500],[false true]);",
            "x=pack(1,2,3,4,5);",
            "x=start(1);",
        ]
        for src in bad:
            with self.assertRaises(Exception, msg=src):
                env(src)
        self.invalid_cases = len(bad)

    def test_seeded_fuzz(self):
        total_cases = 0
        total_elements = 0
        for seed in (558558, 2718, 42):
            rng = np.random.RandomState(seed)
            cases, elements = self._fuzz_seed(rng, seed)
            total_cases += cases
            total_elements += elements
        print(f"fuzz558: cases={total_cases} "
              f"elements={total_elements} "
              f"mismatches {total_elements} -> 0")
        self.assertGreater(total_cases, 200)
        self.assertGreater(total_elements, 3000)

    def _fuzz_seed(self, rng, seed):
        cases = 0
        elements = 0

        # --- pack/unpack both byte orders, CAN and CAN FD ---
        for _ in range(70):
            fd = rng.rand() < 0.35
            nbytes = int(rng.choice(
                [12, 16, 20, 24, 32, 48, 64])) if fd else 8
            order = rng.choice(["LittleEndian", "BigEndian"])
            size = int(rng.randint(1, 33))
            if order == "LittleEndian":
                start = int(rng.randint(
                    0, 8 * nbytes - size + 1))
            else:
                # capacity from LSB start: bits left in its
                # byte plus whole bytes before it
                while True:
                    start = int(rng.randint(0, 8 * nbytes))
                    capacity = (8 - start % 8) \
                        + 8 * (start // 8)
                    if capacity >= size:
                        break
            kind = rng.choice(["uint", "int", "float"])
            if kind == "float" and size in (32,):
                value = float(rng.randn() * 100)
                bits = _struct.unpack(
                    "<I", _struct.pack("<f", value))[0]
                value_src = f"single({value!r})"
                dtype = "single"
                want = _struct.unpack(
                    "<f", _struct.pack("<f", value))[0]
            elif kind == "int":
                lo = -(1 << (size - 1))
                hi = (1 << (size - 1)) - 1
                value = int(rng.randint(lo, hi + 1)) \
                    if size > 1 else int(rng.randint(0, 2))
                if size == 1:
                    value = -value
                bits = value % (1 << size)
                width = min(64, max(
                    8, 1 << int(math.ceil(
                        math.log2(max(size, 2))))))
                value_src = f"int{width}({value})"
                dtype = f"int{width}"
                want = value
            else:
                value = int(rng.randint(0, 1 << size)) \
                    if size < 31 else int(
                        rng.randint(0, 2 ** 31))
                bits = value % (1 << size)
                width = min(64, max(
                    8, 1 << int(math.ceil(
                        math.log2(max(size, 2))))))
                value_src = f"uint{width}({value})"
                dtype = f"uint{width}"
                want = value
            base = bytes(int(x) for x in
                         rng.randint(0, 256, nbytes))
            ctor = "canFDMessage" if fd else "canMessage"
            e = env(
                f"m={ctor}(500,false,{nbytes});"
                f"m.Data={lit(list(base))};"
                f"pack(m,{value_src},{start},{size},"
                f"'{order}');d=m.Data;"
                f"v=unpack(m,{start},{size},'{order}',"
                f"'{dtype}');")
            want_data = ref_pack(nbytes, bits, start, size,
                                 order, base)
            self.assertEqual(
                bytes(int(x) for x in e["d"].ravel()),
                want_data)
            self.assertAlmostEqual(float(e["v"][0, 0]),
                                   float(want), places=6)
            elements += nbytes + 1
            cases += 1

        # --- DBC layout: encode via Signals+transmit,
        #     decode via channel Database + receive ---
        for trial in range(14):
            nmsg = int(rng.randint(2, 5))
            msgs = []
            lines = ["BU_: ECU Cluster", ""]
            for mi in range(nmsg):
                extended = bool(rng.rand() < 0.4)
                mid = int(rng.randint(
                    2048, 100000)) if extended else int(
                        rng.randint(0, 2048))
                raw_id = mid | 0x80000000 if extended else mid
                name = f"Msg{seed}_{trial}_{mi}"
                lines.append(
                    f"BO_ {raw_id} {name}: 8 ECU")
                sigs = []
                cursor = 0
                for si in range(int(rng.randint(1, 5))):
                    size = int(rng.choice(
                        [1, 2, 4, 8, 12, 16, 24, 32]))
                    order = rng.choice(
                        ["LittleEndian", "BigEndian"])
                    if order == "BigEndian":
                        cursor = int(math.ceil(cursor / 8)) * 8
                        nbytes_sig = int(math.ceil(size / 8))
                        if cursor + 8 * nbytes_sig > 64:
                            break
                        msb = cursor + 7
                        # LSB start by the DBC sawtooth walk
                        p = msb
                        for _ in range(size - 1):
                            p = p + 15 if p % 8 == 0 else p - 1
                        start = p
                        dbc_start = msb
                        cursor += 8 * nbytes_sig
                    else:
                        if cursor + size > 64:
                            break
                        start = cursor
                        dbc_start = cursor
                        cursor += size
                    signed = bool(rng.rand() < 0.4)
                    factor = float(rng.choice(
                        [0.25, 0.5, 1.0, 2.0, 4.0]))
                    offset = float(rng.choice(
                        [-40.0, 0.0, 10.0, -0.5]))
                    if signed:
                        raw = int(rng.randint(
                            -(1 << (size - 1)),
                            1 << (size - 1))) if size > 1 \
                            else int(rng.randint(-1, 1))
                    else:
                        raw = int(rng.randint(0, 1 << size)) \
                            if size < 31 else int(
                                rng.randint(0, 2 ** 31))
                    phys = raw * factor + offset
                    sname = f"Sig{si}"
                    sigs.append({
                        "name": sname, "start": start,
                        "size": size, "order": order,
                        "signed": signed, "factor": factor,
                        "offset": offset, "raw": raw,
                        "phys": phys})
                    lines.append(
                        f" SG_ {sname} : {dbc_start}|{size}@"
                        f"{1 if order == 'LittleEndian' else 0}"
                        f"{'-' if signed else '+'} "
                        f"({factor},{offset}) "
                        f"[{phys - 1}|{phys + 1}] \"u\" "
                        f"Cluster")
                lines.append(
                    f'CM_ BO_ {raw_id} "comment {mi}";')
                msgs.append({"name": name, "id": mid,
                             "extended": extended,
                             "raw_id": raw_id, "sigs": sigs})
            # value table on the first signal of first message
            first = msgs[0]
            if first["sigs"]:
                lines.append(
                    f"VAL_ {first['raw_id']} "
                    f"{first['sigs'][0]['name']} "
                    f"0 \"off\" 1 \"on\" 2 \"pump error\" ;")
            lines.append(
                'BA_ "GenMsgCycleTime" BO_ '
                f"{first['raw_id']} 100;")
            with tempfile.NamedTemporaryFile(
                    "w", suffix=".dbc", delete=False) as fh:
                fh.write("\n".join(lines) + "\n")
                dbc_path = fh.name
            try:
                src = [f"db=canDatabase('{dbc_path}');",
                       "a=canChannel('MathWorks',"
                       "'Virtual 1',1);",
                       "b=canChannel('MathWorks',"
                       "'Virtual 1',2);",
                       "b.Database=db;start(a);start(b);"]
                for mi, msg in enumerate(msgs):
                    src.append(
                        f"m{mi}=canMessage(db,'{msg['name']}');")
                    for sig in msg["sigs"]:
                        src.append(
                            f"m{mi}.Signals.{sig['name']}="
                            f"{sig['phys']!r};")
                    src.append(f"transmit(a,m{mi});")
                src.append("rx=receive(b,Inf);n=numel(rx);")
                src.append(
                    "info=messageInfo(db);"
                    f"sinfo=signalInfo(db,'{first['name']}');"
                    "ninfo=nodeInfo(db);"
                    "ainfo=attributeInfo(db);"
                    f"vtt=valueTableText(db,'{first['name']}',"
                    f"'{first['sigs'][0]['name']}',2);"
                    if first["sigs"] else
                    "info=messageInfo(db);ninfo=nodeInfo(db);"
                    "ainfo=attributeInfo(db);")
                src.append("stop(a);stop(b);")
                e = env("".join(src))
            finally:
                os.unlink(dbc_path)
            self.assertEqual(int(e["n"][0, 0]), len(msgs))
            rx = e["rx"].flat_column_major()
            for msg, got in zip(msgs, rx):
                self.assertEqual(got["Name"], msg["name"])
                self.assertEqual(int(got["ID"][0, 0]),
                                 msg["id"])
                want_data = bytes(8)
                for sig in msg["sigs"]:
                    want_data = ref_pack(
                        8, sig["raw"] % (1 << sig["size"]),
                        sig["start"], sig["size"],
                        sig["order"], want_data)
                self.assertEqual(
                    bytes(int(x)
                          for x in got["Data"].ravel()),
                    want_data)
                sig_fields = got["Signals"].data[0][0]
                for sig in msg["sigs"]:
                    self.assertAlmostEqual(
                        float(sig_fields[sig["name"]][0, 0]),
                        sig["phys"], places=9)
                elements += 8 + len(msg["sigs"]) + 2
                cases += 1
            self.assertEqual(e["info"].size, len(msgs))
            self.assertEqual(e["ninfo"].size, 2)
            self.assertEqual(e["ainfo"].size, 1)
            elements += 3
            if first["sigs"]:
                self.assertEqual(e["sinfo"].size,
                                 len(first["sigs"]))
                self.assertEqual(e["vtt"], "pump error")
                elements += 2
            cases += 1

        # --- virtual bus filters ---
        for _ in range(16):
            k = int(rng.randint(3, 9))
            ids = []
            src = ["a=canChannel('MathWorks','Virtual 1',1);",
                   "b=canChannel('MathWorks','Virtual 1',2);"]
            mode = rng.choice(["only_std", "block_ext",
                               "all", "block_std"])
            if mode == "only_std":
                allowed = sorted(rng.choice(
                    range(0, 2048), size=3, replace=False))
                src.append(
                    "filterAllowOnly(b,"
                    f"{lit(list(allowed))},'Standard');")
            elif mode == "block_ext":
                src.append("filterBlockAll(b,'Extended');")
            elif mode == "block_std":
                src.append("filterBlockAll(b,'Standard');")
            src.append("start(a);start(b);")
            want = []
            for i in range(k):
                extended = bool(rng.rand() < 0.4)
                mid = int(rng.randint(
                    2048, 50000)) if extended else int(
                        rng.choice(allowed)) \
                    if mode == "only_std" and rng.rand() < 0.5 \
                    else int(rng.randint(0, 2048))
                ids.append((mid, extended))
                src.append(
                    f"m{i}=canMessage({mid},"
                    f"{'true' if extended else 'false'},8);"
                    f"pack(m{i},uint8({i}),0,8,"
                    f"'LittleEndian');transmit(a,m{i});")
                if mode == "all":
                    want.append(mid)
                elif mode == "only_std" and (
                        extended or mid in allowed):
                    want.append(mid)
                elif mode == "block_ext" and not extended:
                    want.append(mid)
                elif mode == "block_std" and extended:
                    want.append(mid)
            src.append("rx=receive(b,Inf);n=numel(rx);"
                       "stop(a);stop(b);")
            e = env("".join(src))
            self.assertEqual(int(e["n"][0, 0]), len(want))
            got = [int(d["ID"][0, 0])
                   for d in e["rx"].flat_column_major()] \
                if want else []
            self.assertEqual(got, want)
            elements += len(want) + 1
            cases += 1

        # --- extractAll / extractRecent / extractTime ---
        for _ in range(16):
            k = int(rng.randint(4, 10))
            pool = [(int(rng.randint(0, 2048)), False)
                    for _ in range(3)] + \
                   [(int(rng.randint(2048, 9000)), True)
                    for _ in range(2)]
            entries = []
            src = []
            for i in range(k):
                mid, extended = pool[rng.randint(len(pool))]
                stamp = float(rng.uniform(0, 20))
                entries.append((mid, extended, stamp))
                src.append(
                    f"m{i}=canMessage({mid},"
                    f"{'true' if extended else 'false'},8);"
                    f"m{i}.Timestamp={stamp!r};")
            src.append("msgs=[" + " ".join(
                f"m{i}" for i in range(k)) + "];")
            pick = pool[rng.randint(len(pool))]
            t0, t1 = sorted(rng.uniform(0, 20, 2))
            src.append(
                f"[x,rest]=extractAll(msgs,{pick[0]},"
                f"{'true' if pick[1] else 'false'});"
                "nx=numel(x);nr=numel(rest);"
                "recent=extractRecent(msgs);"
                "nrecent=numel(recent);"
                f"win=extractTime(msgs,{t0!r},{t1!r});"
                "nwin=numel(win);")
            e = env("".join(src))
            want_x = [en for en in entries
                      if (en[0], en[1]) == pick]
            self.assertEqual(int(e["nx"][0, 0]), len(want_x))
            self.assertEqual(int(e["nr"][0, 0]),
                             k - len(want_x))
            groups = {}
            for idx, en in enumerate(entries):
                groups.setdefault((en[0], en[1]),
                                  []).append((idx, en))
            want_recent = sorted(
                max(g, key=lambda p: (p[1][2], p[0]))[1]
                for g in groups.values())
            got_recent = sorted(
                (int(d["ID"][0, 0]),
                 bool(d["Extended"][0, 0]),
                 float(d["Timestamp"][0, 0]))
                for d in e["recent"].flat_column_major())
            self.assertEqual(len(got_recent),
                             len(want_recent))
            for got_r, want_r in zip(got_recent, want_recent):
                self.assertEqual(got_r[:2], want_r[:2])
                self.assertAlmostEqual(got_r[2], want_r[2])
            want_win = [en for en in entries
                        if t0 <= en[2] <= t1]
            self.assertEqual(int(e["nwin"][0, 0]),
                             len(want_win))
            elements += 3 + 2 * len(want_recent)
            cases += 1

        # --- FD lengths and DLC table ---
        for length in (0, 1, 5, 8, 12, 16, 20, 24, 32, 48,
                       64):
            e = env(f"m=canFDMessage(500,false,{length});"
                    "dlc=m.DLC;sz=numel(m.Data);")
            want_dlc = {12: 9, 16: 10, 20: 11, 24: 12,
                        32: 13, 48: 14, 64: 15}.get(
                            length, length)
            self.assertEqual(int(e["dlc"][0, 0]), want_dlc)
            self.assertEqual(int(e["sz"][0, 0]), length)
            elements += 2
            cases += 1

        return cases, elements

    # --- D1-D7 pins ---
    def test_d1_signals_data_property_sync(self):
        # documented: setting Signals packs Data at once
        with tempfile.NamedTemporaryFile(
                "w", suffix=".dbc", delete=False) as fh:
            fh.write("BU_: ECU\nBO_ 500 M: 8 ECU\n"
                     " SG_ S : 0|16@1+ (0.5,0) [0|100] "
                     "\"\" ECU\n")
            path = fh.name
        try:
            e = env(f"db=canDatabase('{path}');"
                    "m=canMessage(db,'M');m.Signals.S=10;"
                    "d=m.Data;")
        finally:
            os.unlink(path)
        self.assertEqual(int(e["d"][0, 0]), 20)

    def test_d2_handle_alias_and_class(self):
        e = env("m=canMessage(500,false,8);g=m;"
                "pack(g,uint8(7),0,8,'LittleEndian');"
                "d=m.Data;c=class(m);")
        self.assertEqual(c := e["c"], "can.Message")
        self.assertEqual(int(e["d"][0, 0]), 7)

    @unittest.expectedFailure
    def test_d3_hardware_and_periodic(self):
        e = env("a=exist('transmitPeriodic');"
                "b=exist('transmitEvent');"
                "c=exist('replay');"
                "ch=canChannel('Vector','CANcaseXL 1',1);")
        self.assertEqual([e[k][0, 0] for k in "abc"],
                         [5, 5, 5])

    def test_d4_receive_timetable(self):
        e = env("a=canChannel('MathWorks','Virtual 1',1);"
                "b=canChannel('MathWorks','Virtual 1',2);"
                "start(a);start(b);"
                "transmit(a,canMessage(500,false,8));"
                "rx=receive(b,Inf,'OutputFormat',"
                "'timetable');c=class(rx);"
                "stop(a);stop(b);")
        self.assertEqual(e["c"], "timetable")

    def test_d5_j1939_arxml_import(self):
        e = env("a=exist('j1939Channel');"
                "b=exist('arxmlDatabase');"
                "c=exist('canMessageImport');"
                "d=exist('blfread');")
        self.assertEqual([e[k][0, 0] for k in "abcd"],
                         [5, 5, 5, 5])

    def test_d6_multiplexed_signal_semantics(self):
        # multiplexed signal decodes only when the mux
        # value matches; otherwise it is not valid data
        with tempfile.NamedTemporaryFile(
                "w", suffix=".dbc", delete=False) as fh:
            fh.write("BU_: ECU\nBO_ 500 M: 8 ECU\n"
                     " SG_ Mux M : 0|4@1+ (1,0) [0|15] "
                     "\"\" ECU\n"
                     " SG_ A m1 : 8|8@1+ (1,0) [0|255] "
                     "\"\" ECU\n"
                     " SG_ B m2 : 8|8@1+ (1,0) [0|255] "
                     "\"\" ECU\n")
            path = fh.name
        try:
            e = env(f"db=canDatabase('{path}');"
                    "m=canMessage(db,'M');"
                    "m.Data=[2 77 0 0 0 0 0 0];"
                    "attachDatabase(m,db);a=m.Signals.A;"
                    "b=m.Signals.B;")
        finally:
            os.unlink(path)
        self.assertTrue(math.isnan(float(e["a"][0, 0])))
        self.assertEqual(float(e["b"][0, 0]), 77.0)

    def test_d7_messages_available_live(self):
        e = env("a=canChannel('MathWorks','Virtual 1',1);"
                "b=canChannel('MathWorks','Virtual 1',2);"
                "start(a);start(b);"
                "transmit(a,canMessage(500,false,8));"
                "avail=b.MessagesAvailable;"
                "stop(a);stop(b);")
        self.assertEqual(int(e["avail"][0, 0]), 1)


if __name__ == "__main__":
    unittest.main()
