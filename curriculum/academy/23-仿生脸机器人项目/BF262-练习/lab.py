"""BF262: symbolic head, eye and lip tracks only; no speech, people, or drivers."""
import argparse
import csv
from pathlib import Path

TEXT='把方格放在蓝线旁。'
# A fully synthetic lip track; no correspondence to actual speech sounds.
LIP=(1,3,0,2,4,2,0,1,0)
CLOSED={2,6}
FOCUS_WINDOW={3,4,5}
# The script designer supplies explicit focus. Equal fictional levels across cases.
LEVEL=(5,5,5,5,5,5,5,5,5)
CASES={
 'explicit_focus':('marked',4,False,0),
 'explicit_none':('none',None,False,0),
 'unknown_focus':('unknown',None,False,0),
 'alias_into_lip':('marked',4,True,0),
 'late_gesture':('marked',4,False,3),
}


def run():
    requests,tracks,summaries=[],[],[]
    for case,(intent,anchor,bad,lag) in CASES.items():
        requests.append((case,TEXT,intent,anchor,'lip-v1'))
        marks=[]; violations=[]; changes=[]; leaks=[]
        complete=intent!='unknown'
        for t,gap in enumerate(LIP):
            # Maximal symbolic focal point at anchor, neighbors have eye-only movement.
            if intent=='marked':
                eye=int(abs(t-(anchor+lag))<=1)
                head=int(t==anchor+lag)
            elif complete:
                eye=head=0
            else:
                eye=head=None
            if eye or head: marks.append(t)
            if (eye or head) and t not in FOCUS_WINDOW: violations.append(t)
            coupled=gap+int(bad and anchor is not None and abs(t-anchor)<=2)
            if coupled!=gap:changes.append(t)
            if t in CLOSED and coupled!=0:leaks.append(t)
            tracks.append((case,t,LEVEL[t],gap,coupled,eye,head,t in CLOSED,t in FOCUS_WINDOW))
        verdict=('focus_unknown' if not complete else 'hold' if changes or leaks or violations else 'track_check_pass')
        summaries.append((case,len(marks) if complete else None,len(violations) if complete else None,
                          len(changes),len(leaks),verdict))
    if [r[1:] for r in summaries]!=[
        (3,0,0,0,'track_check_pass'),(0,0,0,0,'track_check_pass'),
        (None,None,0,0,'focus_unknown'),(3,0,5,2,'hold'),(3,3,0,0,'hold')]:
        raise RuntimeError('track ablations')
    return {
      'script.csv':('case,fictional_text,focus_status,anchor,lip_asset',requests),
      'tracks.csv':('case,tick,synthetic_level,lip_reference,lip_draft,eye_draft,head_draft,required_closed,focus_window',tracks),
      'summary.csv':('case,active_gesture_ticks,gesture_outside,lip_changes,closure_failures,result',summaries),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for n,(h,rr) in out.items():
            with (a.new_dir/n).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(h.split(','));w.writerows(rr)
    print('BF262: 5 fictional read-throughs; shared lips, independent focus; timing and coupling faults caught')
