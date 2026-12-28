#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 701 ROS Toolbox compat.

D1-D8 of step 698 (fuzz698-fa.md) addressed in
ext_compat701.py: 40 overrides and 28 new documented
names (absence verified against mr.BUILTINS, 5517
names, before building; candidate names latestmessage,
getparam, setparam, ros2serviceclient,
ros2serviceserver, sendgoal, cancelgoal, waitforserver,
runNode and stopNode had no documented MathWorks
contract in the consulted official pages and stay
absent), mr.py untouched.  Witnesses are documented
MathWorks contracts: rossubscriber LatestMessage /
NewMessageFcn / BufferSize and receive; sendGoal /
cancelGoal / cancelAllGoals / sendGoalAndWait /
waitForServer / rosaction; ParameterTree get / set /
has / search / del; call / isServerAvailable;
rosbagreader / select / readMessages; getTransform /
canTransform / waitForTransform / sendTransform /
transform; the ROS 2 names ros2node / ros2publisher /
ros2subscriber / ros2message / ros2svcclient /
ros2svcserver / ros2actionclient / ros2actionserver /
ros2param / ros2rate / ros2genmsg / ros2bagreader;
rosShowDetails.  No real ROS network or hardware is
faked: Transport is 'simulated-analytic' in every
snapshot and rosdevice stays disconnected.  One
expectedFailure pin per defect for the unverified
remainder.  The step-698 fuzz basket still reports
cases=360 elements=6013 mismatches=0; its D2/D3/D4/D7
pins and the rosbagreader absence pin (documented
since R2021b) were removed because those contracts now
pass, D1/D5/D6/D8 stay.
"""
import os
import random
import tempfile
import unittest

import numpy as np

import mr

OVERRIDES = ("rosinit rosshutdown rospublisher "
             "rossubscriber send rosmessage rosmsg "
             "rostopic rosnode rosparam rossvcserver "
             "rossvcclient call rosservice "
             "rosactionserver rosactionclient rosrate "
             "waitfor rostime rosduration rosbag "
             "rosdevice rosgenmsg rostf receive "
             "readMessages select getTransform "
             "showdetails get set class isa isvalid "
             "isobject properties methods fieldnames "
             "delete reset").split()
NEW = ("has search del isServerAvailable sendGoal "
       "sendGoalAndWait cancelGoal cancelAllGoals "
       "waitForServer rosaction canTransform "
       "waitForTransform sendTransform transform "
       "rosbagreader ros2node ros2publisher "
       "ros2subscriber ros2message ros2svcclient "
       "ros2svcserver ros2actionclient ros2actionserver "
       "ros2param ros2rate ros2genmsg ros2bagreader "
       "rosShowDetails").split()
REJECTED = ("latestmessage getparam setparam "
            "ros2serviceclient ros2serviceserver sendgoal "
            "cancelgoal waitforserver runNode "
            "stopNode").split()
R = "rosshutdown(); rosinit(); "


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def vec(vals):
    return "[" + " ".join(repr(float(v)) for v in vals) + "]"


class TestCompat701(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(OVERRIDES), 40)
        self.assertEqual(len(NEW), 28)
        for n in OVERRIDES + NEW:
            self.assertIn(n, mr.BUILTINS, n)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS, n)

    def test_help_examples_run_twice(self):
        for _trial in (1, 2):
            for n in OVERRIDES + NEW:
                ex = [l for l in mr.BUILTIN_HELP[n]
                      .splitlines()
                      if l.startswith("مثال:")]
                self.assertEqual(len(ex), 1, n)
                e = env(ex[0][len("مثال:"):].strip())
                self.assertIn("s", e, n)

    # ----- D1: property sync, live get/set, protocol -----
    def test_d1_property_sync_and_protocol(self):
        e = env(R + "pub=rospublisher('/v',"
                "'std_msgs/Float64'); "
                "sub=rossubscriber('/v','std_msgs/Float64'); "
                "old=sub; sub.BufferSize=5; "
                "m=rosmessage(pub); m.Data=7; send(pub,m); "
                "s=[get(old,'BufferSize') "
                "get(sub,'LatestSeq') get(sub,'NumQueued') "
                "isa(pub,'ros.Publisher') isa(pub,'handle') "
                "isobject(pub) isvalid(pub) "
                "strcmp(class(pub),'ros.Publisher') "
                "numel(properties(pub))>0 "
                "numel(methods(sub))>0 "
                "numel(fieldnames(pub))>0 "
                "strcmp(get(pub,'Transport'),"
                "'simulated-analytic')];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [5, 1, 1] + [1] * 9)
        e = env(R + "sub=set(rossubscriber('/v',"
                "'std_msgs/Float64'),'BufferSize',4); "
                "s=[sub.BufferSize "
                "numel(set(sub))>0];")
        np.testing.assert_allclose(get(e).ravel(), [4, 1])
        with self.assertRaises(Exception):
            env(R + "pub=rospublisher('/v',"
                "'std_msgs/Float64'); pub.TopicName='/x'; "
                "s=1;")
        with self.assertRaises(Exception):
            env(R + "pub=rospublisher('/v',"
                "'std_msgs/Float64'); pub.NoSuchProp=3; "
                "s=1;")

    @unittest.expectedFailure
    def test_d1_pin_live_field_read(self):
        # Engine boundary: no field-read hook, so the
        # direct field is still a snapshot (get is live).
        e = env(R + "pub=rospublisher('/v',"
                "'std_msgs/Float64'); "
                "sub=rossubscriber('/v','std_msgs/Float64'); "
                "m=rosmessage(pub); m.Data=1; send(pub,m); "
                "s=sub.LatestSeq;")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D2: shared-name dispatch -----
    def test_d2_dispatch(self):
        e = env(R + "pub=rospublisher('/v',"
                "'std_msgs/Float64'); "
                "sub=rossubscriber('/v','std_msgs/Float64'); "
                "m=rosmessage(pub); m.Data=7; send(pub,m); "
                "r=receive(sub); "
                "s=[r.Data get(sub,'NumQueued')];")
        np.testing.assert_allclose(get(e).ravel(), [7, 0])
        # non-ROS meanings preserved (neighbours)
        e = env("pc=pointCloud([0 0 0;1 0 0;0 1 0;1 1 0;"
                "0.5 0.5 0]); q=select(pc,[1 3]); "
                "s=size(q.Location,1);")
        np.testing.assert_allclose(get(e).ravel(), [2])
        e = env("v=videoinput('winvideo',1,'Mono8_8x6'); "
                "s=[isvalid(v) "
                "get(v,'FramesPerTrigger')>0]; "
                "delete(v); s=[s isvalid(v)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 1, 0])
        e = env("r=rosrate(4); waitfor(r); reset(r); "
                "s=get(r,'TotalElapsedTime');")
        np.testing.assert_allclose(get(e).ravel(), [0])

    @unittest.expectedFailure
    def test_d2_pin_dotted_receive(self):
        e = env(R + "pub=rospublisher('/v',"
                "'std_msgs/Float64'); "
                "sub=rossubscriber('/v','std_msgs/Float64'); "
                "m=rosmessage(pub); m.Data=7; send(pub,m); "
                "r=sub.receive(); s=r.Data;")
        np.testing.assert_allclose(get(e).ravel(), [7])

    # ----- D3: honest simulated transport -----
    def test_d3_honest_transport(self):
        with self.assertRaises(Exception):
            env("rosshutdown(); "
                "rosinit('256.256.256.256',11311);")
        with self.assertRaises(Exception):
            env(R + "rosinit('192.168.1.20',11311); s=1;")
        e = env(R + "d=rosdevice('192.168.1.10','ubuntu',"
                "'secret701'); "
                "s=[d.IsConnected "
                "strcmp(get(d,'Transport'),"
                "'simulated-analytic')];")
        np.testing.assert_allclose(get(e).ravel(), [0, 1])
        # service callback really runs (not Data+1)
        e = env(R + "rossvcserver('/dbl','example_srvs/Dbl',"
                "@(req) req.Data*2); c=rossvcclient('/dbl'); "
                "req=rosmessage('std_msgs/Float64'); "
                "req.Data=21; resp=call(c,req,'Timeout',5); "
                "s=[resp.Data isServerAvailable(c) "
                "waitForServer(c)];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [42, 1, 1])

    @unittest.expectedFailure
    def test_d3_pin_unreachable_host(self):
        # A valid but unreachable master must fail in
        # MATLAB; the simulated network accepts it.
        with self.assertRaises(Exception):
            env("rosshutdown(); "
                "rosinit('192.0.2.1',11311);")

    # ----- D4: nested message fields, time algebra -----
    def test_d4_nested_fields(self):
        e = env(R + "pub=rospublisher('/cmd',"
                "'geometry_msgs/Twist'); "
                "sub=rossubscriber('/cmd',"
                "'geometry_msgs/Twist'); "
                "m=rosmessage(pub); m.Linear.X=2; "
                "m.Angular.Z=-1; send(pub,m); "
                "r=receive(sub); "
                "s=[r.Data r.Linear.X r.Angular.Z];")
        np.testing.assert_allclose(
            get(e).ravel(), [2, 0, 0, 0, 0, -1, 2, -1])
        e = env("m=rosmessage('geometry_msgs/Pose'); "
                "m.Data=[1 2 3 0 0 0 1]; "
                "info=rosmsg('show','geometry_msgs/Twist'); "
                "t=rostime(2)+rosduration(1); "
                "d=rostime(5)-rostime(2); "
                "s=[m.Position.X m.Orientation.W "
                "numel(info.Definition)>0 t.Total d.Total "
                "rostime(3)>rostime(2) "
                "numel(rosShowDetails(m))>0];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1, 1, 3, 3, 1, 1])
        e = env(R + "rossvcserver('/reset',"
                "'std_srvs/Empty'); "
                "[c,req]=rossvcclient('/reset'); "
                "s=strcmp(req.MessageType,'std_srvs/Empty');")
        np.testing.assert_allclose(get(e).ravel(), [1])

    @unittest.expectedFailure
    def test_d4_pin_time_object_class(self):
        e = env("t=rostime(1); s=isa(t,'ros.Time');")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D5: receive consumption, callbacks, goals -----
    def test_d5_callbacks_and_goals(self):
        e = env(R + "pub=rospublisher('/v',"
                "'std_msgs/Float64'); "
                "sub=rossubscriber('/v','std_msgs/Float64',"
                "@(src,msg) rosparam('set','/cb',msg.Data)); "
                "m=rosmessage(pub); m.Data=9; send(pub,m); "
                "s=[rosparam('get','/cb') "
                "get(sub,'CallbackCount')];")
        np.testing.assert_allclose(get(e).ravel(), [9, 1])
        with self.assertRaises(Exception):
            env(R + "sub=rossubscriber('/idle701',"
                    "'sensor_msgs/LaserScan'); "
                    "r=receive(sub,1);")
        e = env(R + "sub=rossubscriber('/idle701',"
                "'sensor_msgs/LaserScan'); "
                "[r,status,txt]=receive(sub,1); "
                "s=[status numel(txt)>0];")
        np.testing.assert_allclose(get(e).ravel(), [0, 1])
        e = env(R + "srv=rosactionserver('/fib',"
                "'example_msgs/Fibonacci'); "
                "srv.ExecuteGoalFcn=@(src,goal) "
                "goal.Data+10; "
                "c=rosactionclient('/fib',"
                "'example_msgs/Fibonacci'); "
                "g=rosmessage(c); g.Data=4; "
                "h=sendGoal(c,g); q=cancelGoal(c); "
                "[r,state]=sendGoalAndWait(c,g); "
                "s=[h.GoalId q r.Data "
                "strcmp(state,'succeeded') "
                "numel(rosaction('list'))>=1];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 1, 14, 1, 1])

    @unittest.expectedFailure
    def test_d5_pin_idle_echo_waits(self):
        # The step-698 fuzz basket pins analytic idle
        # echo; a real network would wait instead.
        with self.assertRaises(Exception):
            env(R + "sub=rossubscriber('/scan',"
                    "'sensor_msgs/LaserScan'); "
                    "e=rostopic('echo','/scan');")

    # ----- D6: ROS 2 names, custom messages -----
    def test_d6_ros2_and_custom(self):
        e = env("node=ros2node('/n701'); "
                "pub=ros2publisher(node,'/v',"
                "'std_msgs/Float64'); "
                "sub=ros2subscriber(node,'/v',"
                "'std_msgs/Float64'); "
                "m=ros2message(pub); m.Data=3; send(pub,m); "
                "r=receive(sub); "
                "p=ros2param(node); set(p,'gain',5); "
                "rate=ros2rate(node,10); waitfor(rate); "
                "s=[r.Data sub.Depth get(p,'gain') "
                "has(p,'gain') get(rate,'TotalElapsedTime')];")
        np.testing.assert_allclose(
            get(e).ravel(), [3, 10, 5, 1, 0.1])
        e = env("node=ros2node('/n701'); "
                "ros2svcserver(node,'/reset',"
                "'std_srvs/Empty'); "
                "c=ros2svcclient(node,'/reset'); "
                "ros2actionserver(node,'/fib',"
                "'example_msgs/Fibonacci'); "
                "ac=ros2actionclient(node,'/fib',"
                "'example_msgs/Fibonacci'); "
                "s=[isServerAvailable(c) "
                "isServerAvailable(ac)];")
        np.testing.assert_allclose(get(e).ravel(), [1, 1])
        with tempfile.TemporaryDirectory() as td:
            pkg = os.path.join(td, "custom_msgs", "msg")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "Foo701.msg"),
                      "w") as fh:
                fh.write("float64 x\nfloat64 y\n")
            e = env(f"g=rosgenmsg('{td}'); "
                    "m=rosmessage('custom_msgs/Foo701'); "
                    "m.x=4; s=[g.NumGenerated m.Data]; "
                    "rosshutdown();")
            np.testing.assert_allclose(get(e).ravel(),
                                       [1, 4, 0])
        with self.assertRaises(Exception):
            env("g=rosgenmsg('/no/such/folder701'); s=1;")

    @unittest.expectedFailure
    def test_d6_pin_ros2_command_function(self):
        e = env("topics=ros2('topic','list'); "
                "s=numel(topics)>=0;")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- D7: params, bag, tf -----
    def test_d7_params_bag_tf(self):
        e = env(R + "ptree=rosparam(); "
                "set(ptree,'/list',{1,'a'}); "
                "set(ptree,'/dict',struct('x',5)); "
                "c=get(ptree,'/list'); d=get(ptree,'/dict'); "
                "s=[c{1} d.x has(ptree,'/list') "
                "numel(search(ptree,'list'))>0]; "
                "del(ptree,'/list'); "
                "s=[s has(ptree,'/list')];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 5, 1, 1, 0])
        with tempfile.TemporaryDirectory() as td:
            bag = os.path.join(td, "run701.bag")
            with open(bag, "wb") as fh:
                fh.write(b"#ROSBAG V2.0\n")
            e = env(f"bag=rosbag('{bag}'); "
                    "sel=select(bag,'Topic','/scan'); "
                    "msgs=readMessages(sel); "
                    "s=[bag.NumMessages sel.NumMessages "
                    "numel(msgs) msgs{1}.Seq];")
            s = get(e).ravel()
            self.assertGreater(s[0], 0)
            self.assertEqual(s[1], s[2])
            self.assertEqual(s[3], 2)
            with self.assertRaises(Exception):
                env(f"bag=rosbag('{td}/missing701.bag'); "
                    "s=1;")
        e = env(R + "tf=rostf(); "
                "t=getTransform(tf,'/map','/base_link'); "
                "p=rosmessage('geometry_msgs/Point'); "
                "p.Data=[1 2 3]; "
                "q=transform(tf,'/map',p); "
                "s=[canTransform(tf,'/map','/base_link') "
                "canTransform(tf,'/map','/nope701') "
                "t.Transform.Translation.X "
                "t.Transform.Translation.Y q.Data];")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 0, 1, 1, 2, 3, 3])

    @unittest.expectedFailure
    def test_d7_pin_real_bag_parsing(self):
        # A header-only bag has zero messages in MATLAB;
        # the simulated count comes from the file name.
        with tempfile.TemporaryDirectory() as td:
            bag = os.path.join(td, "run701.bag")
            with open(bag, "wb") as fh:
                fh.write(b"#ROSBAG V2.0\n")
            e = env(f"bag=rosbag('{bag}'); "
                    "s=bag.NumMessages;")
            np.testing.assert_allclose(get(e).ravel(), [0])

    # ----- D8: delete / tombstone -----
    def test_d8_delete(self):
        e = env(R + "pub=rospublisher('/v',"
                "'std_msgs/Float64'); "
                "sub=rossubscriber('/v','std_msgs/Float64'); "
                "s=[isvalid(pub) get(pub,'NumSubscribers')]; "
                "delete(sub); "
                "s=[s isvalid(sub) "
                "get(pub,'NumSubscribers')];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 1, 0, 0])
        with self.assertRaises(Exception):
            env(R + "pub=rospublisher('/v',"
                    "'std_msgs/Float64'); delete(pub); "
                    "m=rosmessage('std_msgs/Float64'); "
                    "send(pub,m); s=1;")
        e = env(R + "pub=rospublisher('/v',"
                "'std_msgs/Float64'); rosshutdown(); "
                "s=isvalid(pub);")
        np.testing.assert_allclose(get(e).ravel(), [0])

    @unittest.expectedFailure
    def test_d8_pin_dotted_method(self):
        e = env(R + "pub=rospublisher('/v',"
                "'std_msgs/Float64'); "
                "m=rosmessage(pub); m.Data=3; pub.send(m); "
                "s=1;")
        np.testing.assert_allclose(get(e).ravel(), [1])

    # ----- seeded fuzz vs analytic reference -----
    def test_fuzz_three_seeds(self):
        types = [("std_msgs/Float64", 1),
                 ("geometry_msgs/Point", 3),
                 ("geometry_msgs/Twist", 6),
                 ("std_msgs/Float64MultiArray", None),
                 ("sensor_msgs/LaserScan", None)]
        cases = elements = mismatches = 0
        for seed in (701, 1701, 2701):
            rng = random.Random(seed)
            for case in range(120):
                mtype, fixed = rng.choice(types)
                length = fixed if fixed else \
                    rng.randint(2, 6)
                n = rng.randint(1, 5)
                buf = rng.randint(1, 4)
                hz = rng.choice([2, 4, 5, 10])
                ticks = rng.randint(0, 5)
                goal = round(rng.uniform(-5, 5), 3)
                msgs = [[round(rng.uniform(-5, 5), 3)
                         for _ in range(length)]
                        for _ in range(n)]
                sends = "".join(
                    f"m.Data={vec(d)}; send(pub,m); "
                    for d in msgs)
                receives = "".join(
                    f"r{i}=receive(sub); "
                    for i in range(min(n, buf)))
                kept = msgs[-buf:] if n > buf else msgs
                e = env(
                    R + f"pub=rospublisher('/t{case}',"
                    f"'{mtype}'); "
                    f"sub=rossubscriber('/t{case}',"
                    f"'{mtype}','BufferSize',{buf}); "
                    "m=rosmessage(pub); " + sends +
                    "latest=get(sub,'LatestMessage'); "
                    "queued=get(sub,'NumQueued'); " +
                    receives +
                    "rosactionserver('/fib',"
                    "'example_msgs/Fibonacci'); "
                    "c=rosactionclient('/fib',"
                    "'example_msgs/Fibonacci'); "
                    "g=rosmessage(c); "
                    f"g.Data={goal!r}; "
                    "res=sendGoalAndWait(c,g); "
                    f"r=rosrate({hz}); " +
                    "waitfor(r); " * ticks +
                    "t=rostime('now'); "
                    "s=[latest.Seq queued t.Total "
                    "res.Data]; d=latest.Data; " +
                    " ".join(f"d{i}=r{i}.Data;"
                             for i in range(len(kept))))
                cases += 1
                checks = [
                    (get(e), np.array(
                        [n, len(kept), ticks / hz,
                         goal + 1.0])),
                    (get(e, "d"), np.array(msgs[-1])),
                ] + [(get(e, f"d{i}"), np.array(kept[i]))
                     for i in range(len(kept))]
                for got, want in checks:
                    elements += want.size
                    if got.size != want.size or \
                            not np.allclose(got.ravel(),
                                            want):
                        mismatches += 1
        print(f"fuzz701 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)


if __name__ == "__main__":
    unittest.main()
