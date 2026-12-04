"""BF268: 600 planned seconds of symbolic idle motion; no actual interview or device."""
import argparse
import csv
from collections import Counter
from pathlib import Path

N=600
CANDIDATES=(20,30,40,60,120)
# Each starts a two-sample shape. The number and values of events stay constant.
regular=tuple(range(7,N,30))
offsets=(0,2,-4,5,1,-3,3,-1,4,-5,1,4,-2,5,-5,2,-3,0,3,-4)
variable=tuple(t+q for t,q in zip(regular,offsets))
CASES={'loop':(regular,set()),'spaced_variant':(variable,set()),'late_unobserved':(regular,set(range(540,N)))}
# Teacher-authored parser/handoff probes, not quotes, interview findings or people.
TEXT={
 'loop':('synthetic_locator',247,30),
 'spaced_variant':('synthetic_locator',247,30),
 'late_unobserved':('synthetic_locator',557,30),
}


def run():
    frames,intervals,lags,summary,notes=[],[],[],[],[]
    for case,(starts,missing) in CASES.items():
        hidden={s+i:y for s in starts for i,y in enumerate((1,2))}
        values={t:hidden.get(t,0) for t in range(N) if t not in missing}
        # Event onset requires observing both an active sample and the preceding zero.
        events=[t for t in range(1,N) if values.get(t-1)==0 and (values.get(t) or 0)>0]
        intervals.extend((case,a,b,b-a) for a,b in zip(events,events[1:]))
        note,at,lag=TEXT[case]
        points=(values.get(at),values.get(at+lag))
        result=('unverifiable' if None in points else
                'matching_active_pair' if points[0]==points[1] and points[0]>0 else 'not_supported_locally')
        notes.append((case,note,at,lag,*points,result,'not_collected'))
        positive_lags=[]
        for k in CANDIDATES:
            pairs=[(values[t],values[t+k]) for t in range(N-k)
                   if t in values and t+k in values and (values[t] or values[t+k])]
            matches=sum(a==b for a,b in pairs)
            lags.append((case,k,len(pairs),matches,
                         'exact_on_observed_active_pairs' if pairs and matches==len(pairs) else 'not_exact'))
            if pairs and matches==len(pairs):positive_lags.append(k)
        frames.extend((case,t,values.get(t),'observed_synthetic' if t in values else 'unobserved')
                      for t in range(N))
        summary.append((case,N,len(values),len(events),sum(x>0 for x in values.values()),
                        positive_lags[0] if positive_lags else None,
                        'partial' if missing else 'complete','not_collected'))
    if [(r[2],r[3],r[4],r[5]) for r in summary]!=[(600,20,40,30),(600,20,40,None),(540,18,36,30)]:
        raise RuntimeError('trajectory contract changed')
    if [r[-2] for r in notes]!=['matching_active_pair','not_supported_locally','unverifiable']:
        raise RuntimeError('cross-check contrast')
    return {
       'frames.csv':('case,second,offset,status',frames),
       'events.csv':('case,from_onset,to_onset,interval_seconds',intervals),
       'lags.csv':('case,lag_seconds,active_pair_count,matching_pairs,diagnosis',lags),
       'summary.csv':('case,duration_seconds,observed_samples,verified_onsets,active_samples,shortest_exact_candidate,coverage,interview_status',summary),
       'note-probes.csv':('case,source,reported_second,reported_period,first_offset,second_offset,local_check,interview_status',notes),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(header,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(header.split(','));w.writerows(rows)
    print('BF268: three ten-minute symbolic traces; interview probes are synthetic; no feedback collected')
