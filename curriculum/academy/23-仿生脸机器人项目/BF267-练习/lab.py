"""BF267: three fictional slots, unitless loudness, no audio or hardware."""
import argparse
import csv
from pathlib import Path

IDS=('A','B','C')
# abstract levels for all three slots, independently scripted turn event & generation
STEPS=(
 ((8,1,2),'A',1),
 ((3,9,4),'',None),
 ((3,4,9),'',None),
 ((4,4,4),'',None),
 ((9,2,4),'B',2),
 ((2,3,8),'B',2),  # duplicate acknowledgement, not a new turn
 ((9,3,2),'A',1),  # stale
 ((8,3,2),'C',3),
 ((8,8,1),'',None),
 ((1,8,2),'X',4),  # unknown participant/slot
 ((8,2,1),'',None),
 ((1,2,8),'A',4),
)
EXPECTED=('A','A','A','A','B','B','B','C','C','C','C','A')


def replay(rows):
    slot=None
    current=0
    for t,(levels,proposal,generation) in enumerate(rows):
        if not proposal: reason='retain_turn'
        elif proposal not in IDS:reason='unknown_slot'
        elif generation is None or generation<=current:
            reason='duplicate' if generation==current and proposal==slot else 'stale_or_conflict'
        else:
            slot=proposal;current=generation;reason='valid_turn'
        max_level=max(levels)
        contenders=[x for x,v in zip(IDS,levels) if v==max_level]
        baseline=contenders[0]
        yield (t,slot,current,reason,baseline,len(contenders)>1)


def run():
    results=list(replay(STEPS)); ref=list(EXPECTED)
    formal=[r[1] for r in results]; naive=[r[4] for r in results]
    def switches(seq):
        return sum(a!=b for a,b in zip(seq,seq[1:]))
    def off_turn(seq):
        return sum(a!=b for a,b in zip(seq,ref))
    metrics=[('turn_contract',switches(formal),off_turn(formal)),
             ('loudest_baseline',switches(naive),off_turn(naive))]
    empty=list(replay([((2,8,3),'',None),((9,3,2),'X',90)]))
    if tuple(formal)!=EXPECTED or metrics!=[('turn_contract',3,0),('loudest_baseline',8,10)]:
        raise RuntimeError('main fixture changed')
    if any(r[1] is not None or r[2]!=0 for r in empty):
        raise RuntimeError('initial knowledge was invented')
    return {
      'inputs.csv':('tick,level_a,level_b,level_c,proposal,generation',
                    [(t,*level,p,g) for t,(level,p,g) in enumerate(STEPS)]),
      'oracle.csv':('tick,expected_turn',list(enumerate(ref))),
      'output.csv':('tick,role_target,generation,reason,loudest_target,level_tie',results),
      'unseeded.csv':('tick,role_target,generation,reason,loudest_target,level_tie',empty),
      'summary.csv':('policy,target_switches,off_turn_ticks',metrics),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(rows)
    print('BF267: three fictional slots; turn-based versus loudest comparison')
