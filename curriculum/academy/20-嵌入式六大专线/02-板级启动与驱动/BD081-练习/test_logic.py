import itertools
import unittest
from functools import partial
from dataclasses import replace
from logic import Intent, Snapshot, evaluate, relay

class TestLogic(unittest.TestCase):
    def test_independent_grid(self):
        n=0
        for wanted,observed,ready,now,deadline in itertools.product(
            ('G','H'),('G','H'),(None,False,True),range(3),range(3)):
            req=Intent(wanted,deadline,'ticket')
            snap=Snapshot(observed,ready,now)
            allowed=(wanted==observed and now<=deadline and ready is True)
            reason=('scope' if wanted!=observed else 'expired' if now>deadline
                    else 'unknown' if ready is None else 'wait' if not ready else 'planned')
            self.assertEqual(evaluate(req,snap),(reason,(wanted,'ticket') if allowed else None))
            n+=1
        self.assertEqual(n,108)

    def test_interchangeable_ports(self):
        req=Intent('G',2,'ticket')
        plan=evaluate(req,Snapshot('G',True,2))
        class Recorder:
            def __init__(self):
                self.calls=[]
            def send(self,note):
                self.calls.append(note)
        one=Recorder()
        two=[]
        self.assertEqual(relay(plan,one.send),'handed')
        self.assertEqual(relay(plan,partial(list.append,two)),'handed')
        self.assertEqual(one.calls,two)
        self.assertEqual(two,[('G','ticket')])

    def test_negative_and_sink_error(self):
        req=Intent('G',2,'ticket')
        def forbidden(_):
            self.fail('non-plan reached sink')
        self.assertEqual(relay(evaluate(req,Snapshot('G',None,1)),forbidden),'no-handoff')
        def reject(_):
            raise RuntimeError('synthetic rejection')
        self.assertEqual(relay(evaluate(req,Snapshot('G',True,1)),reject),'sink-error')

    def test_snapshot_immutable_and_malformed(self):
        req=Intent('G',2,'ticket')
        snap=Snapshot('G',False,1)
        self.assertEqual(evaluate(req,snap),('wait',None))
        self.assertEqual(evaluate(req,replace(snap,ready=True)),('planned',('G','ticket')))
        self.assertEqual(evaluate(req,snap),('wait',None))
        with self.assertRaises(ValueError):
            evaluate(req,Snapshot('G',1,1))
