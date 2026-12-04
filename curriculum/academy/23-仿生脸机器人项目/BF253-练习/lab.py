"""BF253: fictional scene intents and symbolic shape drafts, not person analysis."""
import argparse
import csv
from pathlib import Path

# These are symbolic drafting units, not actuator parameters or calibrated positions.
PLANS={
    'greeting':(0,2,3,1,0),
    'portrait':(0,2,3,3,3,1,0),
}
REQUESTS=(
    ('greeting','微笑','greeting',0),
    ('portrait','微笑','portrait',0),
    ('greeting_shifted','微笑','greeting',5),
    ('portrait_shifted','微笑','portrait',5),
    ('no_context','微笑','',0),
    ('unknown_context','微笑','unknown',0),
    ('conflicting_context','微笑','greeting;portrait',0),
    ('unsupported_command','抬眉','portrait',0),
)


def draft(command,context):
    if command!='微笑': return 'unsupported_command',()
    if not context: return 'needs_context',()
    if ';' in context: return 'conflicting_context',()
    if context not in PLANS: return 'unsupported_context',()
    return 'draft_only',PLANS[context]


def run():
    outcomes,frames,comparison=[],[],[]
    for case,command,context,start in REQUESTS:
        reason,plan=draft(command,context)
        outcomes.append((case,reason,len(plan)))
        for i,u in enumerate(plan):
            frames.append((case,i,start+i,u,u,0,0))
        if plan:
            plateau=sum(v==max(plan) for v in plan)
            comparison.append((case,max(plan),plateau,len(plan)-1,sum(plan),plan[0],plan[-1]))
    if [r[1] for r in outcomes] != ['draft_only']*4+[
        'needs_context','unsupported_context','conflicting_context','unsupported_command']:
        raise RuntimeError('routing regression')
    if [r[1:5] for r in comparison]!=[(3,1,4,6),(3,3,6,12)]*2:
        raise RuntimeError('draft measurements changed')
    if any(a!=b or jaw or brow for _,_,_,a,b,jaw,brow in frames):
        raise RuntimeError('unexpected channel ownership')
    return {
        'requests.csv':('case,command,scene,start',REQUESTS),
        'outcomes.csv':('case,status,frame_count',outcomes),
        'drafts.csv':('case,local_tick,tick,corner_l,corner_r,jaw_delta,brow_delta',frames),
        'comparison.csv':('case,peak,peak_frames,span,corner_area_samples,start_corner,end_corner',comparison),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--new-dir',type=Path)
    a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n')
                w.writerow(header.split(','))
                w.writerows(rows)
    print('BF253: 8 synthetic commands; 4 drafts, 4 holds; no emotion inference or execution')
