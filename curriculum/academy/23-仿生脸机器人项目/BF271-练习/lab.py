"""BF271: symbolic mouth intent and two in-memory adapter records. No hardware."""
import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

FIELDS={'api','seq','aperture','rounding'}
SCHEMA='mouth-v1'


@dataclass(frozen=True)
class Goal:
    seq: int
    aperture: int
    rounding: int


def semantic(packet):
    if set(packet)!=FIELDS or packet['api']!=SCHEMA:
        return None,'bad_contract'
    if any(type(packet[k]) is not int for k in ('seq','aperture','rounding')):
        return None,'bad_type'
    seq,opening,rounding=(packet[k] for k in ('seq','aperture','rounding'))
    if seq<0 or not(0<=opening<=4 and 0<=rounding<=4 and opening+rounding<=6):
        return None,'outside_symbolic_limits'
    return Goal(seq,opening,rounding),'ok'


# Observer contract is fixed independently of each port's proposed mapping.
OBSERVER={
    'alpha':(('slot-17',100,2),('slot-23',-10,3)),
    'beta':(('fixture-q',50,-5),('fixture-k',240,4)),
}


class FakeAdapter:
    def __init__(self,name,mapping):
        self.name=name
        self.mapping=mapping
        self.history=[]
        self.last_seq=-1

    def submit(self,goal):
        if goal.seq<=self.last_seq:
            return 'stale_or_replay'
        values=(goal.aperture,goal.rounding)
        native=tuple((tag,origin+gain*v) for (tag,origin,gain),v in zip(self.mapping,values))
        self.history.append((goal.seq,native))
        self.last_seq=goal.seq
        return 'accepted_in_memory'

    def observed(self):
        if not self.history:return None
        seq,records=self.history[-1]
        # Synthetic native values can be normalized back to the same logical state.
        by_tag=dict(records)
        if set(by_tag)!={tag for tag,_,_ in OBSERVER[self.name]}:
            return None
        values=[]
        for tag,origin,gain in OBSERVER[self.name]:
            numerator=by_tag[tag]-origin
            if numerator%gain:
                return None
            values.append(numerator//gain)
        return seq,*values


def payload(seq,a,r,**changes):
    return {'api':SCHEMA,'seq':seq,'aperture':a,'rounding':r,**changes}


PACKETS={
 'neutral':payload(0,0,0),
 'articulated':payload(1,2,3),
 'wrong_version':payload(2,1,1,api='other'),
 'driver_id_leak':payload(2,1,1,servo_id=17),
 'invalid_relation':payload(2,4,4),
 'replayed_goal':payload(1,1,1),
 'return':payload(2,0,1),
}


def run():
    ports=[FakeAdapter('alpha',(('slot-17',100,2),('slot-23',-10,3))),
           FakeAdapter('beta',(('fixture-q',50,-5),('fixture-k',240,4)))]
    params=[]; rows=[]; native=[]
    for k,p in PACKETS.items():
        params.append((k,p['api'],p['seq'],p['aperture'],p['rounding'],','.join(sorted(p))))
        goal,reason=semantic(p)
        for port in ports:
            before=len(port.history)
            state=port.submit(goal) if goal is not None else reason
            accepted=len(port.history)>before
            read=port.observed() if accepted else (None,None,None)
            rows.append((k,port.name,state,len(port.history),*read))
            if accepted:
                native.extend((k,port.name,p['seq'],tag,value) for tag,value in port.history[-1][1])
    want=['accepted_in_memory','accepted_in_memory','bad_contract','bad_contract',
          'outside_symbolic_limits','stale_or_replay','accepted_in_memory']
    if [x[2] for x in rows[::2]]!=want or [x[2] for x in rows[1::2]]!=want:
        raise RuntimeError('port verdict mismatch')
    if any(a[3:]!=b[3:] for a,b in zip(rows[::2],rows[1::2])):
        raise RuntimeError('logical parity mismatch')
    if any(a[3:]==b[3:] for a,b in zip(native[::4],native[2::4])):
        raise RuntimeError('adapters are not distinct')
    wrong=FakeAdapter('beta',(('fixture-k',240,4),('fixture-q',50,-5)))
    goal,_=semantic(PACKETS['articulated'])
    wrong.submit(goal)
    if wrong.observed()!=(1,3,2):
        raise RuntimeError('coordinate swap counterexample')
    return {
      'mapping-probe.csv':('probe,expected_aperture,expected_rounding,observed_aperture,observed_rounding',
                           [('swapped_beta',2,3,*wrong.observed()[1:])]),
      'requests.csv':('case,api,seq,aperture,rounding,fields',params),
      'port-results.csv':('case,adapter,status,committed_count,observed_seq,observed_aperture,observed_rounding',rows),
      'native.csv':('case,adapter,seq,synthetic_slot,synthetic_value',native),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    result=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in result.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(rows)
    print('BF271: same logical goals, different synthetic adapters, no hardware')
