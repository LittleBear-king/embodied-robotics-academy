"""Paper age evidence and recovery only; no stop/drive action or live timer."""
import json
import sys
import unittest
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Card:
    now: int
    heartbeat: bool
    seq: int | None = None
    earliest: int | None = None
    latest: int | None = None
    explicit_resume: bool = False
    epoch: str = 'paper-session-v2'
    units: str = 'paper-ms-v1'

CARDS = (Card(10,True,0,5,5), Card(13,True,1,5,9),
         Card(16,True,1,5,9), Card(17,True,2,15,15),
         Card(18,True,3,17,17), Card(19,True,3,17,17,True),
         Card(20,True,4,19,19,True))

def status(now, a, b, deadline):
    ages = (now-b,now-a)
    if ages[1] <= deadline:
        return 'fresh',ages
    if ages[0] > deadline:
        return 'expired',ages
    return 'uncertain-age',ages

def replay(cards, deadline=6, required=2):
    if type(deadline) is not int or deadline<0 or type(required) is not int or required<1:
        raise ValueError('settings')
    modes, last_now, state, streak, last_seq, last_span = [], None, 'nominal', 0, None, None
    for c in cards:
        if (type(c.now) is not int or c.now<0 or (last_now is not None and c.now<=last_now)
            or type(c.heartbeat) is not bool or type(c.explicit_resume) is not bool
            or c.epoch!='paper-session-v2' or c.units!='paper-ms-v1'):
            raise ValueError('card')
        if c.seq is None:
            if c.earliest is not None or c.latest is not None:
                raise ValueError('sample')
            x, ages = 'missing',None
        else:
            if (type(c.seq) is not int or c.seq<0 or type(c.earliest) is not int
                or type(c.latest) is not int or not 0<=c.earliest<=c.latest<=c.now):
                raise ValueError('sample')
            span = (c.earliest,c.latest)
            if last_seq is not None and (c.seq<last_seq or (c.seq==last_seq and span!=last_span)):
                raise ValueError('order')
            x, ages = status(c.now,*span,deadline)
        fresh_new = x=='fresh' and c.seq!=last_seq
        if x!='fresh':
            state, streak = 'degraded',0
        elif state=='degraded':
            if fresh_new:
                streak+=1
            if fresh_new and streak>=required and c.explicit_resume:
                state, streak = 'nominal',0
        if c.seq is not None:
            last_seq, last_span = c.seq, span
        modes.append({'tick_ms':c.now,'sample':x,'ages_ms':ages,
                      'heartbeat':c.heartbeat, 'paper_mode':state,'recovery_streak':streak,
                      'fresh_new':fresh_new})
        last_now=c.now
    return {'synthetic':True,'device_observed':False,'timeline':modes}

def report():
    return {'base':replay(CARDS), 'no_resume':replay(CARDS[:-1]+(replace(CARDS[-1],explicit_resume=False),)),
            'no_data':replay((Card(5,True),))}

class Tests(unittest.TestCase):
    def test_main(self):
        rows=report()['base']['timeline']
        self.assertEqual([x['sample'] for x in rows],
                         ['fresh','uncertain-age','expired','fresh','fresh','fresh','fresh'])
        self.assertEqual([x['paper_mode'] for x in rows],
                         ['nominal','degraded','degraded','degraded','degraded','degraded','nominal'])
        self.assertEqual(rows[1]['ages_ms'],(4,8))
        self.assertEqual(rows[2]['ages_ms'],(7,11))
    def test_recovery(self):
        rows=report()['base']['timeline']
        self.assertEqual([r['recovery_streak'] for r in rows[3:6]],[1,2,2])
        self.assertFalse(rows[5]['fresh_new'])
        self.assertEqual(report()['no_resume']['timeline'][-1]['paper_mode'],'degraded')
    def test_missing(self):
        r=report()['no_data']['timeline'][0]
        self.assertEqual((r['sample'],r['ages_ms'],r['paper_mode']),('missing',None,'degraded'))
        q=replay((Card(1,True,0,0,0),Card(2,True),Card(3,True,0,0,0)))
        self.assertEqual(q['timeline'][-1]['recovery_streak'],0)
    def test_independent_age_grid(self):
        n=0
        for now,early,late,b in product(range(6),range(6),range(6),range(5)):
            if not early<=late<=now:
                continue
            flags={now-t<=b for t in range(early,late+1)}
            want='fresh' if flags=={True} else 'expired' if flags=={False} else 'uncertain-age'
            self.assertEqual(status(now,early,late,b)[0],want)
            n+=1
        self.assertEqual(n,280)
    def test_bad_evidence(self):
        f=CARDS[0]
        for rows in ((f,f),(replace(f,epoch='old'),),(replace(f,units='s'),),
                    (replace(f,latest=11),),(replace(f,earliest=6),),
                    (f,replace(f,now=11,latest=6)),(CARDS[1],replace(f,now=14))):
            with self.assertRaises(ValueError):
                replay(rows)
    def test_no_effect(self):
        self.assertTrue(all(not r['device_observed'] for r in report().values()))
        a=replay((Card(5,False,0,0,0),))
        self.assertEqual(a['timeline'][0]['sample'],'fresh')

if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == 'report':
        print(json.dumps(report(), sort_keys=True))
    else:
        unittest.main()
