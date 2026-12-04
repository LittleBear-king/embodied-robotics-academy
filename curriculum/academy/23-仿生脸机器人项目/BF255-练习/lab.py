"""BF255: isolated, rational-valued symbolic envelopes, never actuator commands."""
import argparse
import csv
from fractions import Fraction
from pathlib import Path

# peak, onset duration, hold duration, release duration, time origin
CASES={
 'reference':(6,2,2,2,0),
 'long_hold':(6,2,5,2,0),
 'slow_onset':(6,4,2,2,0),
 'slow_release':(6,2,2,4,0),
 'shifted_hold':(6,2,5,2,7),
 'zero_hold':(6,2,0,2,0),
 'zero_onset':(6,0,2,2,0),
 'negative_release':(6,2,2,-1,0),
 'invalid_peak':(0,2,2,2,0),
}


def build(peak,a,h,r,start):
    if peak<=0:return 'invalid_peak',[]
    if a<=0:return 'invalid_onset',[]
    if h<0:return 'invalid_hold',[]
    if r<=0:return 'invalid_release',[]
    frames=[]
    for t in range(a+h+r+1):
        if t<a: phase,value='onset', Fraction(peak*t,a)
        elif t<a+h: phase,value='hold', Fraction(peak)
        elif t<a+h+r: phase,value='release', Fraction(peak*(a+h+r-t),r)
        else: phase,value='end', Fraction(0)
        frames.append((t,start+t,phase,value))
    return 'draft_only',frames


def run():
    params,frames,summaries=[],[],[]
    for case,(p,a,h,r,start) in CASES.items():
        params.append((case,p,a,h,r,start))
        status,states=build(p,a,h,r,start)
        frames.extend((case,i,t,phase,v.numerator,v.denominator) for i,t,phase,v in states)
        if states:
            slopes=(Fraction(p,a), Fraction(-p,r))
            area=sum((left[-1]+right[-1])/2 for left,right in zip(states,states[1:]))
            summaries.append((case,status,start+a,start+a+h,start+a+h+r,p,
                              sum(s[-1]==p for s in states),str(slopes[0]),str(slopes[1]),str(area)))
        else:
            summaries.append((case,status,'','','','','','','',''))
    want=[('draft_only',6,3,'3','-3','24'),
          ('draft_only',6,6,'3','-3','42'),
          ('draft_only',6,3,'3/2','-3','30'),
          ('draft_only',6,3,'3','-3/2','30'),
          ('draft_only',6,6,'3','-3','42'),
          ('draft_only',6,1,'3','-3','12')]
    if [(s[1],*s[5:]) for s in summaries[:6]] != want:
        raise RuntimeError('metric or phase mismatch')
    if [s[1] for s in summaries[6:]] != ['invalid_onset','invalid_release','invalid_peak']:
        raise RuntimeError('invalid plans not blocked')
    return {
      'parameters.csv':('case,peak,onset_duration,hold_duration,release_duration,start',params),
      'frames.csv':('case,local_tick,tick,phase,numerator,denominator',frames),
      'summary.csv':('case,status,peak_reached,release_start,end,peak,peak_samples,onset_slope,release_slope,area',summaries),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for n,(h,rows) in out.items():
            with (a.new_dir/n).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n'); w.writerow(h.split(','));w.writerows(rows)
    print('BF255: 9 plans, 6 drafts, 3 rejected; exact units only')
