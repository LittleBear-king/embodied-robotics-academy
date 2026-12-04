"""BF263: symbolic turn replay; no real speech, people, playback or hardware."""
import argparse
import csv
from pathlib import Path

CASES={
 'pause_then_resume':('begin','prepare','silence','silence','resume','finish','tick'),
 'finish_without_pause':('begin','prepare','finish','tick'),
 'never_yields':('begin','prepare','silence','silence','resume','silence','tick'),
 'stale_finish':('begin','prepare','silence','silence','stale_finish','resume','finish','tick'),
 'invalidated_prepare':('begin','prepare','silence','cancel','finish','prepare','tick'),
 'duplicate_terminal':('begin','prepare','finish','finish','prepare','tick'),
}
# Independent fictional scene oracle; no response requested at any other tick.
ORACLE={'pause_then_resume':(5,),'finish_without_pause':(2,),'never_yields':(),
        'stale_finish':(6,),'invalidated_prepare':(5,),'duplicate_terminal':(2,)}


def execute(scene):
    ready=ended=fired=False
    silence=0
    naive_fired=False
    for t,event in enumerate(scene):
        if event=='prepare':
            ready=True
        elif event=='cancel':
            ready=False
        elif event=='finish':
            ended=True
        if event=='silence':
            silence+=1
        else:
            silence=0
        permitted=ready and ended and not fired
        if permitted:
            fired=True
        naive_start=ready and not naive_fired and (silence>=2 or ended)
        if naive_start:
            naive_fired=True
        yield (t,event,ready,ended,permitted,permitted,naive_start,naive_start)


def run():
    events,oracle,results=[],[],[]
    for case,scene in CASES.items():
        rows=list(execute(scene))
        events.extend((case,*r) for r in rows)
        allowed=set(ORACLE[case])
        oracle.extend((case,t,t in allowed) for t in range(len(scene)))
        formal={r[0] for r in rows if r[4]}
        formal_lip={r[0] for r in rows if r[5]}
        baseline={r[0] for r in rows if r[6]}
        baseline_lip={r[0] for r in rows if r[7]}
        results.append((case,len(scene),len(allowed),len(formal-allowed),len(formal_lip-allowed),
                        len(allowed-formal),len(allowed-formal_lip),len(baseline-allowed),
                        len(baseline_lip-allowed),len(allowed-baseline),len(allowed-baseline_lip)))
    if any(any(r[3:7]) for r in results):
        raise RuntimeError('formal turn policy violates scene oracle')
    if [r[7:] for r in results]!=[(1,1,1,1),(0,0,0,0),(1,1,0,0),
                                  (1,1,1,1),(0,0,0,0),(0,0,0,0)]:
        raise RuntimeError('negative baseline lost')
    return {
      'events.csv':('case,tick,input,prepared,confirmed_end,speech_start,lip_start,baseline_speech_start,baseline_lip_start',events),
      'oracle.csv':('case,tick,start_permitted',oracle),
      'summary.csv':('case,ticks,expected_starts,speech_early,lip_early,speech_missed,lip_missed,baseline_speech_early,baseline_lip_early,baseline_speech_missed,baseline_lip_missed',results),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,record) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(record)
    print('BF263: 6 synthetic scenes; prepared is not a turn; no real speech or lip execution')
