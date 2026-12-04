"""BF254: abstract symbolic points. No camera, people, evaluator or hardware."""
import argparse
import csv
from pathlib import Path

# Per-tick vertical positive offsets of the actor's LEFT and RIGHT.
ASYM=((0,0),(3,0),(4,1),(2,3),(0,2),(0,0))
SYM=((0,0),(2,2),(3,3),(0,0))
CASES={
 'front_original':(ASYM,'front',False,False),
 'front_reflected':(ASYM,'front',True,False),
 'rear_original':(ASYM,'rear',False,False),
 'wrong_front_alias':(ASYM,'front',False,True),
 'symmetric_wrong_alias':(SYM,'front',False,True),
 'unknown_view':(ASYM,'',False,False),
}


def render(left,right,view,reflect):
    # Role axes: front-facing role LEFT projects to viewer-right.
    screen_left,screen_right=(right,left) if view=='front' else (left,right)
    return (screen_right,screen_left) if reflect else (screen_left,screen_right)


def decode(sl,sr,view,reflected,bad):
    if view not in ('front','rear'):
        return None,None
    if reflected:sl,sr=sr,sl
    if bad:view='rear' if view=='front' else 'front'
    return (sr,sl) if view=='front' else (sl,sr)


def first_nonzero(v):
    return next((t for t,x in enumerate(v) if x>0),None)


def run():
    rows, totals, evidence=[],[],[]
    for case,(seq,view,flip,bad) in CASES.items():
        labels=[]
        for t,(l,r) in enumerate(seq):
            if view:
                sl,sr=render(l,r,view,flip)
                dl,dr=decode(sl,sr,view,flip,bad)
            else:
                sl,sr=render(l,r,'front',flip) # hiding valid metadata in this fixture
                dl,dr=decode(sl,sr,view,flip,bad)
            labels.append((dl,dr))
            rows.append((case,t,view,flip,l,r,sl,sr,dl,dr,
                         '' if dl is None else dl-dr))
        usable=labels[0][0] is not None
        signed=[l-r for l,r in labels] if usable else []
        deviations=sum(x!=y for x,y in zip(seq,labels)) if usable else None
        totals.append((case,'labeled' if usable else 'unknown_view',deviations,
                       first_nonzero([l for l,_ in labels]) if usable else None,
                       first_nonzero([r for _,r in labels]) if usable else None,
                       sum(signed) if usable else None,
                       sum(map(abs,signed)) if usable else None))
        if usable:
            # Independent labeled calibration sample: only role-left points upward.
            sl,sr=render(5,0,view,flip)
            dl,dr=decode(sl,sr,view,flip,bad)
            evidence.append((case,5,0,sl,sr,dl,dr,'pass' if (dl,dr)==(5,0) else 'fail'))
        else:
            evidence.append((case,5,0,None,None,None,None,'unknown'))
    if [r[2] for r in totals]!=[0,0,0,4,0,None]:
        raise RuntimeError('frame mismatch')
    if [r[-1] for r in evidence]!=['pass']*3+['fail','fail','unknown']:
        raise RuntimeError('known-side calibration')
    return {
      'frames.csv': ('case,tick,view,reflected,actor_l,actor_r,screen_l,screen_r,decoded_l,decoded_r,signed_l_minus_r',rows),
      'summary.csv': ('case,status,role_mismatch,l_onset,r_onset,signed_total,absolute_total',totals),
      'side-calibration.csv': ('case,known_l,known_r,screen_l,screen_r,decoded_l,decoded_r,result',evidence),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--new-dir',type=Path); a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for n,(h,rows) in out.items():
            with (a.new_dir/n).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(h.split(','));w.writerows(rows)
    print('BF254: 6 synthetic runs; negative calibration catches alias even on symmetric clip')
