#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 726 Parallel Computing Toolbox (Lane 2).

Candidates checked by grep in PHASES-fa.md: Powertrain
Blockset, Parallel Computing Toolbox, OPC Toolbox and
ThingSpeak had zero mentions, Video one.  Powertrain
Blockset is documented almost entirely as Simulink blocks
plus the Virtual Vehicle Composer app and does not yield
twenty documented simple names, so it was rejected honestly
and Parallel Computing Toolbox chosen.  Absence of all 55
names below verified against mr.BUILTINS before building
(total 5714 at the check, moving with parallel lanes);
this file adds exactly 55.  Contracts from the official
MathWorks Parallel Computing Toolbox reference pages:
parpool/gcp('nocreate') with Connected/NumWorkers/
AttachedFiles/IdleTimeout/SpmdEnabled, parfeval serial
without a pool with State/fetchOutputs/fetchNext/
afterEach/afterAll, batch/createJob/createTask/submit/
fetchOutputs with pending/finished states, distributed/
codistributed/codistributor1d with Dimension/Partition,
the spmd family and its documented lab/gcat/gop/gplus
renames, ticBytes/tocBytes, parforOptions with
MaxNumWorkers/RangePartitionMethod/SubrangeSize, and
getCurrentTask/getCurrentJob/getCurrentCluster returning
empty double on the client.  Execution is serial: no real
workers, spmd means one client worker.  Seeded fuzz (three
seeds) compares every output against the independent
pure-Python references below.  Deviations D1-D8 in
fuzz726-fa.md; D2/D3/D5/D6 pins removed by step 729
(ext_compat729.py), D1/D4/D7/D8 remain pinned.
"""
import random
import unittest

import numpy as np

import mr

NAMES = ("parpool gcp parcluster parfeval parfevalOnAll "
         "fetchOutputs fetchNext cancel afterEach afterAll "
         "batch createJob createCommunicatingJob createTask "
         "submit distributed codistributed codistributor1d "
         "isdistributed iscodistributed redistribute "
         "spmdIndex spmdSize spmdBarrier spmdBroadcast "
         "spmdSend spmdReceive spmdProbe spmdSendReceive "
         "spmdReduce spmdCat spmdPlus labindex numlabs "
         "labBarrier labBroadcast labSend labReceive "
         "labProbe labSendReceive gcat gop gplus ticBytes "
         "tocBytes parforOptions canUseGPU gputimeit "
         "listAutoAttachedFiles addAttachedFiles "
         "updateAttachedFiles deleteAttachedFiles "
         "getCurrentTask getCurrentJob "
         "getCurrentCluster").split()
REJECTED = ("parPool Parfeval fetchOutput fetchnext "
            "aftereach createjob submitJob distributedArray "
            "codistributedArray codistributor isDistributed "
            "spmdindex spmdsize labIndex numLabs gCat "
            "ticbytes parforoptions canUseGpu gpuTimeit "
            "getcurrenttask parallelPool workerCount "
            "futureState jobState").split()


def env(src):
    return mr.run_source(src).env


def lit(v):
    a = np.asarray(v, dtype=float)
    rows = [" ".join(repr(float(x)) for x in row)
            for row in np.atleast_2d(a)]
    return "[" + ";".join(rows) + "]"


class TestFuzz726(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 55)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 25)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # gcp('nocreate') documented pool-size pattern
        e = env("p=parpool(2); q=gcp('nocreate');"
                " s=q.NumWorkers;")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [2])
        # batch documented example: sqrt of [64 100]
        e = env("j=batch(@sqrt,1,{[64 100]});"
                " r=fetchOutputs(j); s=r{1};")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [8, 10])
        # createJob/createTask/submit documented flow
        e = env("c=parcluster; j=createJob(c,'Name','myjob');"
                " t=createTask(j,@rand,1,{3});"
                " s=j.State;")
        self.assertEqual(e["s"], "pending")
        e = env("j=createJob(parcluster);"
                " createTask(j,@plus,1,{2,3}); submit(j);"
                " r=fetchOutputs(j); s=r{1};")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [5])
        # codistributor1d documented partition example
        e = env("cd=codistributor1d(1,[1,2,3,4]);"
                " s=sum(cd.Partition);")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [10])
        # parfeval/fetchNext documented pattern
        e = env("f1=parfeval(@(x) x+1,1,10);"
                " f2=parfeval(@(x) x+2,1,20); f=[f1 f2];"
                " [i1,v1]=fetchNext(f);"
                " [i2,v2]=fetchNext(f); s=[i1 v1 i2 v2];")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(),
            [1, 11, 2, 22])
        # getCurrent* documented empty double on client
        e = env("s=[isempty(getCurrentTask) "
                "isempty(getCurrentJob) "
                "isempty(getCurrentCluster)];")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [1, 1, 1])
        # validation errors
        for src in (
                "p=parpool(0); s=1;",
                "p=parpool('NoSuchProfile',2); s=1;",
                "p=gcp('create'); s=1;",
                "c=parcluster('NoSuchProfile'); s=1;",
                "f=parfeval(3,1,2); s=1;",
                "f=parfeval(@plus,-1,2,3); s=1;",
                "j=createJob(parcluster);"
                " r=fetchOutputs(j); s=1;",
                "j=createJob(parcluster); submit(j);"
                " submit(j); s=1;",
                "cd=codistributor1d(1,[1,2],[4,4]); s=1;",
                "d=codistributed([1 2;3 4],"
                "codistributor1d(2,[1,2])); s=1;",
                "s=spmdBroadcast(2,[1 2]);",
                "s=spmdReceive(1);",
                "o=parforOptions(parcluster,"
                "'RangePartitionMethod','bogus'); s=1;",
                "j=batch('myscript'); s=1;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0

        def check(got, want, tol=1e-9):
            nonlocal elements, mismatches
            g = np.asarray(got, dtype=float)
            w = np.asarray(want, dtype=float)
            elements += w.size
            if g.shape != w.shape or not np.allclose(
                    g, w, rtol=tol, atol=tol):
                mismatches += 1
                if mismatches <= 3:
                    print("mismatch", g.shape, w.shape,
                          g.ravel()[:4], w.ravel()[:4])

        for seed in (726, 1726, 2726):
            rng = random.Random(seed)
            for case in range(90):
                n = rng.randint(1, 4)
                m = rng.randint(2, 6)
                x = np.array([rng.uniform(-3, 3)
                              for _ in range(m)])
                a = rng.uniform(-5, 5)
                b = rng.uniform(-5, 5)
                part = [m // 2, m - m // 2]
                src = (
                    f"p=parpool({n}); q=gcp('nocreate');"
                    f" x={lit(x)};"
                    f" f=parfeval(@(v) v.^2+({a!r}),1,x);"
                    " y=fetchOutputs(f);"
                    f" fo=parfevalOnAll(@() {a!r},1);"
                    " oc=fetchOutputs(fo);"
                    f" f1=parfeval(@(v) v+({a!r}),1,{b!r});"
                    f" f2=parfeval(@(v) v*2,1,{b!r});"
                    " ff=[f1 f2];"
                    " [i1,v1]=fetchNext(ff);"
                    " [i2,v2]=fetchNext(ff);"
                    " g=afterEach(f,@max,1);"
                    " mx=fetchOutputs(g);"
                    " h=afterAll(f,@(r) sum(r),1);"
                    " sm=fetchOutputs(h);"
                    f" j=batch(@plus,1,{{{a!r},{b!r}}});"
                    " br=fetchOutputs(j);"
                    " jj=createJob(parcluster);"
                    f" createTask(jj,@plus,1,"
                    f"{{{{{a!r},{b!r}}} {{{b!r},{a!r}}}}});"
                    " submit(jj); jr=fetchOutputs(jj);"
                    " d=distributed(x);"
                    f" cd=codistributed(x,"
                    f"codistributor1d(2,[{part[0]},{part[1]}]));"
                    " sr=spmdReduce(@plus,x);"
                    " sc2=spmdCat(x,2); sp=spmdPlus(x);"
                    " go=gop(@plus,x); gc=gcat(x,2);"
                    " gp=gplus(x);"
                    " bc=spmdBroadcast(1,x);"
                    " spmdSend(x,1,7); pr=spmdProbe(1,7);"
                    " rc=spmdReceive(1,7);"
                    " st=ticBytes; by=tocBytes;"
                    f" o=parforOptions(parcluster,"
                    f"'MaxNumWorkers',{n});"
                    " p=addAttachedFiles(p,{'a.m','b.m'});"
                    " p=deleteAttachedFiles(p,'a.m');"
                    " s=1;")
                e = env(src)
                check(e["q"].data[0][0]["NumWorkers"], [[n]])
                check(e["y"], (x ** 2 + a).reshape(1, -1))
                check([[len(e["oc"].data[0])]], [[n]])
                check(e["oc"].data[0][0].data[0][0], [[a]])
                check([[e["i1"].ravel()[0],
                        e["v1"].ravel()[0],
                        e["i2"].ravel()[0],
                        e["v2"].ravel()[0]]],
                      [[1, b + a, 2, 2 * b]])
                check(e["mx"], [[np.max(x ** 2 + a)]])
                check(e["sm"], [[np.sum(x ** 2 + a)]])
                check(e["br"].data[0][0], [[a + b]])
                check(e["jr"].data[0][0], [[a + b]])
                check(e["jr"].data[1][0], [[b + a]])
                check(e["d"].data[0][0]["GlobalSize"],
                      [[1, m]])
                check(e["cd"].data[0][0]["Codistributor"]
                      .data[0][0]["Partition"],
                      [part])
                for key in ("sr", "sc2", "sp", "go", "gc",
                            "gp", "bc", "rc"):
                    check(e[key], x.reshape(1, -1))
                check(e["pr"], [[1]])
                check(e["by"], np.zeros((n, 2)))
                check(e["o"].data[0][0]["MaxNumWorkers"],
                      [[n]])
                check([[len(e["p"].data[0][0]
                             ["AttachedFiles"].data[0])]],
                      [[1]])
                cases += 1
        print(f"fuzz726 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 250)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 pins (expectedFailure) ----

    @unittest.expectedFailure
    def test_d1_real_workers(self):
        # documented pool workers are separate processes;
        # serial core cannot show distinct worker ids
        e = env("p=parpool(2);"
                " f=parfevalOnAll(@() feature('getpid'),1);"
                " c=fetchOutputs(f);"
                " s=double(c{1}~=c{2});")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [1])

    @unittest.expectedFailure
    def test_d4_parfor_spmd_keywords(self):
        # documented spmd language construct (parfor loop
        # already runs in the engine; spmd block does not)
        e = env("spmd, s=spmdIndex; end")
        np.testing.assert_allclose(
            np.asarray(e["s"], float).ravel(), [1])

    @unittest.expectedFailure
    def test_d7_dotted_package_objects(self):
        # documented parallel.pool.DataQueue / Constant
        e = env("q=parallel.pool.DataQueue; s=class(q);")
        self.assertEqual(e["s"], "parallel.pool.DataQueue")

    @unittest.expectedFailure
    def test_d8_cluster_profiles_scheduler(self):
        # documented arbitrary cluster profiles / scheduler
        # job storage survive a new cluster object
        e = env("c=parcluster('MyClusterProfile');"
                " j=createJob(c); submit(j);"
                " c2=parcluster('MyClusterProfile');"
                " s=numel(c2.Jobs);")
        self.assertGreater(
            float(np.asarray(e["s"], float).ravel()[0]), 0)


if __name__ == "__main__":
    unittest.main()
