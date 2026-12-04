"""BF265: fictional target coordinate contracts; no camera, people, or device output."""
import argparse
import csv
from pathlib import Path

# observation value, fresh usable observation, explicitly scripted shift (None = not requested)
CASES={
 'brief_loss':((4,True,None),(None,False,None),(None,False,None),(5,True,None)),
 'explicit_shift':((4,True,None),(None,False,0),(None,False,None),(5,True,None)),
 'shift_visible':((4,True,None),(7,True,-2),(5,True,None)),
 'persistent_loss':((4,True,None),(None,False,None),(None,False,None),(None,False,None),(None,False,None),(5,True,None)),
 'stale_precise':((4,True,None),(9,False,None),(9,False,None),(9,False,None),(5,True,None)),
 'unseeded':((None,False,None),(9,False,None),(5,True,None)),
}
BUDGET=2


def replay(rows):
    last=None
    blind=0
    for t,(value,fresh,shift) in enumerate(rows):
        qualified=fresh and value is not None
        if shift is not None:
            kind,position,locked='explicit_shift',shift,False
            last=None
            blind=0
        elif qualified:
            last=value
            blind=0
            kind,position,locked='observed_target',value,True
        else:
            blind+=1
            if last is not None and blind<=BUDGET:
                kind,position,locked='held_unverified',last,False
            else:
                kind,position,locked='baseline_unverified',0,False
                last=None
        naive=shift if shift is not None else value if qualified else 0
        yield (t,kind,position,locked,blind,naive)


def run():
    inputs,outputs,summary=[],[],[]
    for case,frames in CASES.items():
        inputs.extend((case,t,*r) for t,r in enumerate(frames))
        output=list(replay(frames))
        outputs.extend((case,*r) for r in output)
        summary.append((case,len(output),sum(r[1]=='held_unverified' for r in output),
                        sum(r[1]=='explicit_shift' for r in output),
                        sum(r[1]=='baseline_unverified' for r in output),
                        sum(r[3] for r in output)))
    if [r[2:] for r in summary]!=[(2,0,0,2),(0,1,1,2),(0,1,0,2),
                                  (2,0,2,2),(2,0,1,2),(0,0,2,1)]:
        raise RuntimeError('semantic evidence changed')
    return {
      'inputs.csv':('case,tick,synthetic_observation,fresh,scripted_shift',inputs),
      'drafts.csv':('case,tick,source,position,observed_lock,missing_run,immediate_neutral_baseline',outputs),
      'summary.csv':('case,ticks,held,explicit_shift,unverified_baseline,observed',summary),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(rows)
    print('BF265: 6 fictional target sequences; holding, explicit shift, and baseline are distinct')
