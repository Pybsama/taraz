#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 665 SimEvents compat.

D1-D8 of step 662 (fuzz662-fa.md) addressed in
ext_compat665.py: 26 overrides and 6 new documented Simulink
names (new_system, add_block, add_line, set_param, get_param,
close_system).  Witnesses: documented MathWorks contracts
(obj.method on a matlab.DiscreteEventSystem subclass, simevents
with no output, entityType datatype/dimensions/complexity,
event location field, entry/testEntry/iterate/setupEvents
signatures, Entity Generator Period/GenerateEntityAtSimulation-
Start/EntityPriority defaults, Entity Server Capacity/
ServiceTimeValue, Queue Capacity/QueueType), independent
recomputation (D/D/1 queue departures in pure Python, resource
pool timeline, LIFO departure order, priority-queue iterate
order), and the official CustomEntityStorageBlock shape
(Capacity 1, Delay 4, CarEntry forwards to output).
One expectedFailure pin per defect for the unverified
remainder.  The step-662 fuzz basket still reports
cases=36 elements=2507 mismatches=0; its D2/D5 pins now pass
(unexpected success, to be removed by the coordinator) and
its D1/D4/D6/D7 pins use undocumented forms (struct object,
missing model, numeric class value, struct first argument)
so they stay expected failures until corrected there.
"""
import unittest

import numpy as np

import mr

OVERRIDES = ("simevents entityType queueFIFO queueLIFO "
             "queuePriority queueSysPriority eventGenerate "
             "eventIterate eventTimer eventForward eventDestroy "
             "eventTestEntry eventAcquireResource "
             "eventReleaseResource eventReleaseAllResources "
             "cancelDestroy cancelForward cancelGenerate "
             "cancelIterate cancelTimer cancelAcquireResource "
             "resourceType resourceSpecification "
             "initResourceArray initEventArray sim").split()
NEW = ("new_system add_block add_line set_param get_param "
       "close_system").split()

CUSTOM_STORAGE = """
classdef CustomStorage665 < matlab.DiscreteEventSystem
 properties
  Capacity = 1;
  Delay = 4;
 end
 methods (Access=protected)
  function entityTypes = getEntityTypesImpl(obj)
   entityTypes = obj.entityType('Car');
  end
  function [inputTypes,outputTypes] = getEntityPortsImpl(obj)
   inputTypes = {'Car'};
   outputTypes = {'Car'};
  end
  function [storageSpecs, I, O] = getEntityStorageImpl(obj)
   storageSpecs = obj.queueFIFO('Car', obj.Capacity);
   I = 1;
   O = 1;
  end
 end
 methods
  function [entity,event] = CarEntry(obj,storage,entity,source)
   event = obj.eventForward('output', 1, obj.Delay);
  end
  function t = makeType(obj)
   t = obj.entityType('Car','double',[2 3],true);
  end
 end
end
"""


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


class TestCompat665(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(OVERRIDES), 26)
        self.assertEqual(len(NEW), 6)
        for n in OVERRIDES + NEW:
            self.assertIn(n, mr.BUILTINS, n)

    def test_help_examples_run(self):
        for n in OVERRIDES + NEW:
            help_text = mr.BUILTIN_HELP[n]
            self.assertIn("مثال:", help_text, n)
            example = help_text.split("مثال:", 1)[1].strip()
            mr.run_source(example)

    # ----- D1/D6: class and obj.method dispatch -----
    def test_d1_d6_subclass_dispatch(self):
        e = env(CUSTOM_STORAGE + """
o = CustomStorage665();
t = o.makeType();
ent = struct('sys',struct('id',1,'priority',300),'data',5);
srcp = struct('type','input','index',1);
[e1,ev1] = o.CarEntry(1,ent,srcp);
[e2,ev2] = entry(o,1,ent,srcp);
s = [t.size t.complexity ev1.delay ev1.location.index ...
     isempty(ev2) isa(o,'matlab.DiscreteEventSystem') ...
     isa(o,'matlab.System') isa(o,'handle') isobject(o)];
sup = superclasses(o);
meth = methods(o);
""")
        np.testing.assert_allclose(
            get(e).ravel(), [2, 3, 1, 4, 1, 1, 1, 1, 1, 1])
        self.assertEqual(
            [r[0] for r in e["sup"].data],
            ["matlab.DiscreteEventSystem", "matlab.System",
             "handle"])
        meth = [r[0] for r in e["meth"].data]
        for m in ("entityType", "queueFIFO", "eventForward",
                  "entry", "testEntry", "setupEvents",
                  "cancelTimer", "initEventArray"):
            self.assertIn(m, meth)

    def test_d1_default_actions(self):
        e = env("""
classdef Plain665 < matlab.DiscreteEventSystem
end
o = Plain665();
ent = struct('sys',struct('id',1,'priority',300),'data',5);
srcp = struct('type','input','index',1);
[e1,ev1] = o.entry(1,ent,srcp);
a = o.testEntry(1,ent,srcp);
ev3 = o.setupEvents();
t = o.entityType('Car');
u = o.queueFIFO('Car',25);
s = [e1.data isempty(ev1) double(a) isempty(ev3) ...
     o.getCurrentTime() u.capacity strcmp(t.name,'Car')];
""")
        np.testing.assert_allclose(
            get(e).ravel(), [5, 1, 1, 1, 0, 25, 1])

    @unittest.expectedFailure
    def test_d1_pin_step_impl(self):
        # documented matlab.System step/stepImpl dispatch on
        # a DiscreteEventSystem object is not implemented
        e = env(CUSTOM_STORAGE + """
o = CustomStorage665();
s = step(o);
""")
        self.assertTrue(np.all(np.isfinite(get(e))))

    # ----- D2: simevents has no output -----
    def test_d2_simevents_no_output(self):
        e = env("simevents; s = 1;")
        self.assertEqual(float(get(e).ravel()[0]), 1.0)
        with self.assertRaises(Exception):
            env("lib = simevents();")

    @unittest.expectedFailure
    def test_d2_pin_library_window(self):
        # documented simevents opens the graphical library;
        # opening it as a system is not implemented
        env("open_system('simevents'); s = 1;")

    # ----- D3/D5: entityType datatype and dimensions -----
    def test_d3_d5_entity_type(self):
        e = env("""
t1 = entityType('type1');
t2 = entityType('type2','mybus');
t3 = entityType('type3','double',[2 3],true);
t4 = entityType('x','double',-1);
t5 = entityType('y','int32',[2 -1],0);
s = [t2.size t2.complexity t3.size t3.complexity ...
     t4.size t5.size t5.complexity ...
     strcmp(t2.dataType,'mybus') isempty(t1.size)];
""")
        np.testing.assert_allclose(
            get(e).ravel(),
            [1, 1, 0, 2, 3, 1, -1, 2, -1, 0, 1, 1])
        for bad in ("entityType('x','double!');",
                    "entityType('x','123abc');",
                    "entityType('x','double',-2);",
                    "entityType('x','double',0);",
                    "entityType('1x');"):
            with self.assertRaises(Exception, msg=bad):
                env(bad)

    @unittest.expectedFailure
    def test_d3_pin_unknown_datatype(self):
        # documented datatype must be built-in or a bus
        # object; bus resolution is at model compile, so an
        # unknown name is still accepted at construction
        with self.assertRaises(Exception):
            env("t = entityType('x','noSuchBusObject665');")

    @unittest.expectedFailure
    def test_d5_pin_inherited_resolved(self):
        # -1 inherited dimension is stored, not resolved
        # against the connected port size
        e = env("t = entityType('x','double',[-1 -1]); "
                "s = t.size;")
        np.testing.assert_allclose(get(e).ravel(), [1, 1])

    # ----- D4/D8: model building and D/D/1 engine -----
    def test_d4_model_programmatic(self):
        e = env("""
h = new_system('prog665');
add_block('sldelib/Entity Generator','prog665/gen', ...
  'Period','2');
add_block('simevents/Queue','prog665/q');
add_block('sldelib/Entity Terminator','prog665/term');
add_line('prog665','gen/1','q/1');
add_line('prog665','q/1','term/1');
set_param('prog665','StopTime','5');
s = [h > 0 strcmp(get_param('prog665/gen','Period'),'2') ...
     strcmp(get_param('prog665/q','Capacity'),'25') ...
     strcmp(get_param('prog665','StopTime'),'5') ...
     strcmp(get_param('prog665/q','BlockType'),'Queue')];
close_system('prog665');
""")
        np.testing.assert_allclose(get(e).ravel(), [1] * 5)
        with self.assertRaises(Exception):
            env("add_block('sldelib/Entity Generator',"
                "'noModel665/gen');")
        with self.assertRaises(Exception):
            env("""
new_system('bad665');
add_block('sldelib/Queue','bad665/q','NoSuchParam','1');
""")

    def test_d8_dd1_queue(self):
        # independent D/D/1 recomputation: arrivals every 2
        # from t=0, service 3, FIFO queue, stop 12
        arrivals = list(range(0, 13, 2))
        departures = []
        free_at = 0
        for a in arrivals:
            start = max(a, free_at)
            free_at = start + 3
            if free_at <= 12:
                departures.append(free_at)
        self.assertEqual(departures, [3, 6, 9, 12])
        e = env("""
new_system('dd665');
add_block('sldelib/Entity Generator','dd665/gen', ...
  'Period','2');
add_block('sldelib/Queue','dd665/q');
add_block('sldelib/Entity Server','dd665/srv', ...
  'ServiceTimeValue','3');
add_block('sldelib/Entity Terminator','dd665/term');
add_line('dd665','gen/1','q/1');
add_line('dd665','q/1','srv/1');
add_line('dd665','srv/1','term/1');
set_param('dd665','StopTime','12');
out = sim('dd665');
s = [out.BlockStats(1).Arrived out.BlockStats(3).Departed ...
     out.BlockStats(4).Destroyed ...
     out.BlockStats(2).FinalOccupancy ...
     out.BlockStats(3).FinalOccupancy out.tout(2)];
close_system('dd665');
""")
        np.testing.assert_allclose(
            get(e).ravel(),
            [len(arrivals), len(departures), len(departures),
             2, 1, 12])

    def test_d8_lifo_order(self):
        # LIFO queue before a 2.5 server, period 1: service
        # completions carry ids 1, 3, 5 at 2.5, 5, 7.5
        e = env("""
global LOG665; LOG665 = [];
classdef Rec665 < matlab.DiscreteEventSystem
 methods (Access=protected)
  function entityTypes = getEntityTypesImpl(obj)
   entityTypes = obj.entityType('Entity');
  end
  function [inputTypes,outputTypes] = getEntityPortsImpl(obj)
   inputTypes = {'Entity'}; outputTypes = {'Entity'};
  end
  function [storageSpecs,I,O] = getEntityStorageImpl(obj)
   storageSpecs = obj.queueFIFO('Entity',10); I=1; O=1;
  end
 end
 methods
  function [entity,event] = entry(obj,storage,entity,source)
   global LOG665;
   LOG665 = [LOG665; getCurrentTime(obj) entity.sys.id];
   event = obj.eventForward('output',1,0);
  end
 end
end
new_system('lifo665');
add_block('sldelib/Entity Generator','lifo665/gen', ...
  'Period','1');
add_block('sldelib/Queue','lifo665/q','QueueType','LIFO');
add_block('sldelib/Entity Server','lifo665/srv', ...
  'ServiceTimeValue','2.5');
add_block('sldelib/MATLAB Discrete-Event System', ...
  'lifo665/rec','System','Rec665');
add_block('sldelib/Entity Terminator','lifo665/term');
add_line('lifo665','gen/1','q/1');
add_line('lifo665','q/1','srv/1');
add_line('lifo665','srv/1','rec/1');
add_line('lifo665','rec/1','term/1');
set_param('lifo665','StopTime','8');
out = sim('lifo665');
s = LOG665;
close_system('lifo665');
""")
        np.testing.assert_allclose(
            get(e), [[2.5, 1], [5, 3], [7.5, 5]])

    @unittest.expectedFailure
    def test_d4_pin_other_blocks(self):
        # documented Entity Replicator block is not built
        env("""
new_system('rep665');
add_block('sldelib/Entity Replicator','rep665/rep');
""")

    # ----- D7: engine dispatches event actions -----
    def test_d7_des_storage_block(self):
        # official shape: capacity 1, delay 4, period 1,
        # stop 9 -> entries at 0/4/8, departures at 4/8
        e = env(CUSTOM_STORAGE + """
new_system('store665');
add_block('sldelib/Entity Generator','store665/gen', ...
  'Period','1','EntityTypeName','Car');
add_block('sldelib/MATLAB Discrete-Event System', ...
  'store665/des','System','CustomStorage665');
add_block('sldelib/Entity Terminator','store665/term');
add_line('store665','gen/1','des/1');
add_line('store665','des/1','term/1');
set_param('store665','StopTime','9');
out = sim('store665');
s = [out.BlockStats(1).Arrived out.BlockStats(2).Arrived ...
     out.BlockStats(2).Departed out.BlockStats(3).Destroyed ...
     out.BlockStats(1).FinalOccupancy ...
     out.BlockStats(2).FinalOccupancy];
close_system('store665');
""")
        np.testing.assert_allclose(
            get(e).ravel(), [4, 3, 2, 2, 1, 1])

    def test_d7_setup_generate_timer_cancel(self):
        # setupEvents Adam/Eve shape with a cancelled timer:
        # only the 'keep' timer at t=2 fires, both entities
        # reach the terminator
        e = env("""
global LOG665; LOG665 = [];
classdef Src665 < matlab.DiscreteEventSystem
 methods (Access=protected)
  function entityTypes = getEntityTypesImpl(obj)
   entityTypes = obj.entityType('Part');
  end
  function [inputTypes,outputTypes] = getEntityPortsImpl(obj)
   inputTypes = {}; outputTypes = {'Part'};
  end
  function [storageSpecs,I,O] = getEntityStorageImpl(obj)
   storageSpecs = obj.queueFIFO('Part',10); I=[]; O=1;
  end
 end
 methods
  function events = setupEvents(obj)
   events = [obj.eventGenerate(1,'Adam',0.5,200) ...
             obj.eventGenerate(1,'Eve',0.8,100)];
  end
  function [entity,events] = generate(obj,storage,entity,tag)
   if strcmp(tag,'Adam')
    entity.data.gender = 0;
    entity.sys.priority = 200;
   else
    entity.data.gender = 1;
    entity.sys.priority = 100;
   end
   events = [obj.eventTimer('boom',1) ...
             obj.eventTimer('keep',1.5) ...
             obj.cancelTimer('boom') ...
             obj.eventForward('output',1,2)];
  end
  function [entity,events] = timer(obj,storage,entity,tag)
   global LOG665;
   LOG665 = [LOG665; getCurrentTime(obj) entity.data.gender];
   events = obj.initEventArray();
  end
 end
end
new_system('src665');
add_block('sldelib/MATLAB Discrete-Event System', ...
  'src665/des','System','Src665');
add_block('sldelib/Entity Terminator','src665/term');
add_line('src665','des/1','term/1');
set_param('src665','StopTime','5');
out = sim('src665');
s = [LOG665; out.BlockStats(2).Destroyed 0];
close_system('src665');
""")
        # Adam keep timer at 0.5+1.5=2.0, Eve at 0.8+1.5=2.3
        np.testing.assert_allclose(
            get(e), [[2.0, 0], [2.3, 1], [2, 0]], atol=1e-12)

    def test_d7_iterate_priority_queue(self):
        e = env("""
global LOG665; LOG665 = [];
classdef Iter665 < matlab.DiscreteEventSystem
 methods (Access=protected)
  function entityTypes = getEntityTypesImpl(obj)
   entityTypes = obj.entityType('Wheel');
  end
  function [inputTypes,outputTypes] = getEntityPortsImpl(obj)
   inputTypes = {}; outputTypes = {};
  end
  function [storageSpecs,I,O] = getEntityStorageImpl(obj)
   storageSpecs = obj.queuePriority('Wheel',10, ...
     'Diameter','ascending'); I=[]; O=[];
  end
 end
 methods
  function events = setupEvents(obj)
   events = [obj.eventGenerate(1,'d3',0,10) ...
             obj.eventGenerate(1,'d1',0,10) ...
             obj.eventGenerate(1,'d2',0,10)];
  end
  function [entity,events] = generate(obj,storage,entity,tag)
   entity.data.Diameter = str2double(tag(2));
   events = obj.initEventArray();
   if strcmp(tag,'d2')
    events = obj.eventIterate(1,'scan',5);
   end
  end
  function [entity,events,next] = iterate(obj,storage, ...
      entity,tag,cur)
   global LOG665;
   LOG665 = [LOG665; entity.data.Diameter cur.position ...
             cur.size];
   events = obj.initEventArray();
   next = true;
  end
 end
end
new_system('iter665');
add_block('sldelib/MATLAB Discrete-Event System', ...
  'iter665/des','System','Iter665');
set_param('iter665','StopTime','1');
out = sim('iter665');
s = LOG665;
close_system('iter665');
""")
        np.testing.assert_allclose(
            get(e), [[1, 1, 3], [2, 2, 3], [3, 3, 3]])

    def test_d7_test_entry_gate(self):
        # testEntry accepts one at a time; exit posts
        # eventTestEntry: entries 0/2/4, departures 2/4
        e = env("""
classdef Gate665 < matlab.DiscreteEventSystem
 properties
  Count = 0;
 end
 methods (Access=protected)
  function entityTypes = getEntityTypesImpl(obj)
   entityTypes = obj.entityType('Car');
  end
  function [inputTypes,outputTypes] = getEntityPortsImpl(obj)
   inputTypes = {'Car'}; outputTypes = {'Car'};
  end
  function [storageSpecs,I,O] = getEntityStorageImpl(obj)
   storageSpecs = obj.queueFIFO('Car',10); I=1; O=1;
  end
 end
 methods
  function accept = testEntry(obj,storage,entity,source)
   accept = obj.Count < 1;
  end
  function [entity,event] = entry(obj,storage,entity,source)
   obj.Count = obj.Count + 1;
   event = obj.eventForward('output',1,2);
  end
  function [entity,event] = exit(obj,storage,entity,dst)
   obj.Count = obj.Count - 1;
   event = obj.eventTestEntry(1);
  end
 end
end
new_system('gate665');
add_block('sldelib/Entity Generator','gate665/gen', ...
  'Period','1','EntityTypeName','Car');
add_block('sldelib/MATLAB Discrete-Event System', ...
  'gate665/des','System','Gate665');
add_block('sldelib/Entity Terminator','gate665/term');
add_line('gate665','gen/1','des/1');
add_line('gate665','des/1','term/1');
set_param('gate665','StopTime','5');
out = sim('gate665');
s = [out.BlockStats(1).Arrived out.BlockStats(2).Arrived ...
     out.BlockStats(3).Destroyed ...
     out.BlockStats(1).FinalOccupancy];
close_system('gate665');
""")
        np.testing.assert_allclose(get(e).ravel(), [4, 3, 2, 1])

    @unittest.expectedFailure
    def test_d7_pin_signal_ports(self):
        # documented signal input ports pass in1 to actions;
        # entry with a data input is not dispatched here
        e = env(CUSTOM_STORAGE + """
o = CustomStorage665();
ent = struct('sys',struct('id',1,'priority',300),'data',5);
srcp = struct('type','input','index',1);
[e1,ev1,out1] = o.entry(1,ent,srcp,42);
s = out1;
""")
        self.assertTrue(np.all(np.isfinite(get(e))))

    # ----- D8: resources, block actions, event fields -----
    def test_d8_resource_pool_blocks(self):
        # pool 1, period 1, service 2, stop 7: acquires at
        # 0/2/4/6, terminations at 2/4/6, 4 waiting
        e = env("""
new_system('res665');
add_block('sldelib/Entity Generator','res665/gen', ...
  'Period','1');
add_block('sldelib/Resource Pool','res665/Worker', ...
  'ResourceAmount','1');
add_block('sldelib/Resource Acquirer','res665/acq', ...
  'ResourceName','Worker','ResourceAmount','1');
add_block('sldelib/Entity Server','res665/srv', ...
  'ServiceTimeValue','2');
add_block('sldelib/Resource Releaser','res665/rel');
add_block('sldelib/Entity Terminator','res665/term');
add_line('res665','gen/1','acq/1');
add_line('res665','acq/1','srv/1');
add_line('res665','srv/1','rel/1');
add_line('res665','rel/1','term/1');
set_param('res665','StopTime','7');
out = sim('res665');
s = [out.BlockStats(1).Arrived out.BlockStats(3).Departed ...
     out.BlockStats(6).Destroyed ...
     out.BlockStats(2).ResourceAvailable ...
     out.BlockStats(3).FinalOccupancy];
close_system('res665');
""")
        np.testing.assert_allclose(
            get(e).ravel(), [8, 4, 3, 0, 4])

    def test_d8_des_resource_events(self):
        # acquire on entry, release 5 > acquired 1 releases
        # all (documented): acquires at 0/2/4 for ids 1/2/3
        e = env("""
global LOG665; LOG665 = [];
classdef Res665 < matlab.DiscreteEventSystem
 methods (Access=protected)
  function entityTypes = getEntityTypesImpl(obj)
   entityTypes = obj.entityType('Part');
  end
  function [inputTypes,outputTypes] = getEntityPortsImpl(obj)
   inputTypes = {'Part'}; outputTypes = {'Part'};
  end
  function [storageSpecs,I,O] = getEntityStorageImpl(obj)
   storageSpecs = obj.queueFIFO('Part',10); I=1; O=1;
  end
  function resNames = getResourceNamesImpl(obj)
   resNames = obj.resourceType('Part',{'Worker'});
  end
 end
 methods
  function [entity,events] = entry(obj,storage,entity,source)
   spec = obj.resourceSpecification('Worker',1);
   events = obj.eventAcquireResource(spec,'acq');
  end
  function [entity,events] = resourceAcquired(obj,storage, ...
      entity,resources,tag)
   global LOG665;
   LOG665 = [LOG665; getCurrentTime(obj) entity.sys.id];
   events = obj.eventTimer('done',2);
  end
  function [entity,events] = timer(obj,storage,entity,tag)
   spec = obj.resourceSpecification('Worker',5);
   events = [obj.eventReleaseResource(spec,'rel') ...
             obj.eventForward('output',1,0)];
  end
 end
end
new_system('dres665');
add_block('sldelib/Entity Generator','dres665/gen', ...
  'Period','1','EntityTypeName','Part');
add_block('sldelib/Resource Pool','dres665/Worker', ...
  'ResourceAmount','1');
add_block('sldelib/MATLAB Discrete-Event System', ...
  'dres665/des','System','Res665');
add_block('sldelib/Entity Terminator','dres665/term');
add_line('dres665','gen/1','des/1');
add_line('dres665','des/1','term/1');
set_param('dres665','StopTime','5');
out = sim('dres665');
s = [LOG665; out.BlockStats(4).Destroyed 0];
close_system('dres665');
""")
        np.testing.assert_allclose(
            get(e), [[0, 1], [2, 2], [4, 3], [2, 0]])

    def test_d8_block_actions_and_fields(self):
        e = env("""
new_system('act665');
add_block('sldelib/Entity Generator','act665/gen', ...
  'TimeSource','MATLAB action', ...
  'IntergenerationTimeAction','dt=2;', ...
  'GenerateAction','entity.Attribute1=7;', ...
  'AttributeName','Attribute1', ...
  'AttributeInitialValue','0');
add_block('sldelib/Entity Terminator','act665/term');
add_line('act665','gen/1','term/1');
set_param('act665','StopTime','5');
out = sim('act665');
ev = eventForward('storage',2,0.5);
st = queueFIFO('Car',2.5);
s = [out.BlockStats(1).Arrived out.BlockStats(2).Destroyed ...
     ev.location.index strcmp(ev.location.type,'storage') ...
     st.capacity];
close_system('act665');
""")
        np.testing.assert_allclose(
            get(e).ravel(), [3, 3, 2, 1, 2.5])

    @unittest.expectedFailure
    def test_d6_pin_nontunable(self):
        # documented example form properties (Nontunable)
        env("""
classdef NT665 < matlab.DiscreteEventSystem
 properties (Nontunable)
  Capacity = 1;
 end
end
o = NT665();
s = o.Capacity;
""")

    @unittest.expectedFailure
    def test_d8_pin_code_generation(self):
        # documented SimulateUsing Code generation for the
        # MATLAB Discrete-Event System block is not built;
        # simulation here is always interpreted
        e = env("""
new_system('cg665');
add_block('sldelib/MATLAB Discrete-Event System', ...
  'cg665/des','System','Plain665');
s = strcmp(get_param('cg665/des','SimulateUsing'), ...
           'Interpreted execution');
close_system('cg665');
""")
        self.assertEqual(float(get(e).ravel()[0]), 1.0)


if __name__ == "__main__":
    unittest.main()
