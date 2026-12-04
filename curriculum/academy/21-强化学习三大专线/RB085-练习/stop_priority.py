"""A paper decision machine, not a machine safety function."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from itertools import product

EVENTS = frozenset(('stop','clear','reset','start','motion'))
HISTORY = (
    (0, ('start','motion'), True),
    (5, ('motion','reset','stop','start'), True),
    (9, ('motion',), None),
    (11, ('clear','reset','start','motion'), True),
    (12, ('start',), True),
    (13, ('motion',), True),
)

@dataclass(frozen=True)
class Frame:
    t: int
    events: tuple
    healthy: bool | None
    run: str = 'paper-run-v1'
    unit: str = 'paper-ms-v1'

def decide(phase, frame):
    e, healthy = frozenset(frame.events), frame.healthy is True
    if 'stop' in e:
        return 'latched', 'stop-dominates'
    if phase == 'latched':
        if {'clear','reset'} <= e and healthy:
            return 'idle', 'reset-only'
        return 'latched','latched-hold'
    if not healthy:
        return 'idle','health-unconfirmed'
    if phase == 'idle':
        if 'start' in e:
            return 'run','start-only'
        return 'idle','idle-hold'
    return 'run','motion-eligible' if 'motion' in e else 'no-motion-request'

def replay(rows):
    phase, out = 'idle', []
    last = None
    for f in rows:
        if (type(f.t) is not int or f.t < 0 or last is not None and f.t <= last
            or f.run != 'paper-run-v1' or f.unit != 'paper-ms-v1'
            or f.healthy is not None and type(f.healthy) is not bool
            or len(set(f.events)) != len(f.events) or not set(f.events) <= EVENTS):
            raise ValueError('frame-contract')
        phase, reason = decide(phase, f)
        out.append({'t_ms':f.t,'phase':phase,'reason':reason,
                    'paper_motion_eligible':reason=='motion-eligible'})
        last = f.t
    return {'synthetic':True,'hardware_effect_confirmed':False,'steps':out}

def report():
    rows = tuple(Frame(*row) for row in HISTORY)
    return {'base':replay(rows), 'missing_clear':replay(rows[:3]+(replace(rows[3],events=('reset','start','motion')),)+rows[4:])}

class Tests(unittest.TestCase):
    def test_case(self):
        r = report()['base']
        self.assertEqual([x['phase'] for x in r['steps']], ['run','latched','latched','idle','run','run'])
        self.assertEqual([x['t_ms'] for x in r['steps'] if x['paper_motion_eligible']],[13])
        self.assertFalse(r['hardware_effect_confirmed'])
    def test_unknown_and_reset(self):
        f = Frame(0,('clear','reset','start','motion'),None)
        self.assertEqual(decide('latched', f),('latched','latched-hold'))
        self.assertEqual(decide('latched', replace(f,healthy=True)),('idle','reset-only'))
        self.assertTrue(all(not x['paper_motion_eligible'] for x in report()['missing_clear']['steps']))
    def test_invariant_grid(self):
        n = 0
        for phase, healthy, bits in product(('idle','run','latched'),(None,True,False),product((0,1),repeat=5)):
            e = tuple(x for x,b in zip(sorted(EVENTS),bits) if b)
            f = Frame(0,e,healthy)
            phase2, reason = decide(phase,f)
            self.assertEqual((phase2,reason),decide(phase,replace(f,events=e[::-1])))
            if 'stop' in e:
                self.assertEqual((phase2,reason),('latched','stop-dominates'))
            if reason == 'motion-eligible':
                self.assertEqual((phase,healthy,'motion' in e,'stop' in e),('run',True,True,False))
            if phase == 'latched':
                self.assertNotEqual(phase2,'run')
            n += 1
        self.assertEqual(n,288)
    def test_missing_start_not_inferred(self):
        rows = (Frame(0,('stop',),True), Frame(1,('clear','reset','start'),True), Frame(2,('motion',),True))
        self.assertEqual([r['reason'] for r in replay(rows)['steps']],['stop-dominates','reset-only','idle-hold'])
    def test_health_unknown_from_run(self):
        self.assertEqual(decide('run',Frame(10,('motion',),None)),('idle','health-unconfirmed'))
        self.assertEqual(decide('idle',Frame(11,('motion',),True)),('idle','idle-hold'))
    def test_invalid(self):
        f = Frame(1,('stop',),True)
        for rows in ((f,f),(f,replace(f,t=0)),(replace(f,unit='s'),),(replace(f,run='old'),),
                     (replace(f,events=('stop','stop')),),(replace(f,events=('unknown',)),),
                     (replace(f,healthy=1),)):
            with self.assertRaisesRegex(ValueError,'frame-contract'):
                replay(rows)

if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'report':
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
