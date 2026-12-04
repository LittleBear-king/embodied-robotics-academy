"""BF257: fictional unitless plans and closure oracle; no devices or media."""
import argparse
import csv
from pathlib import Path

# tick: speech base gap, smile request, contextual non-mouth accent
FLOW=((3,0,0),(2,2,1),(0,4,1),(0,3,1),(2,4,1),(1,2,0),(0,0,0))
# The oracle is a separate annotation keyed by event identity, not by gap value.
MUST_CLOSE={2,3}
CASES={
 'matched':(FLOW,{2:'close',3:'close'},True),
 'missing_semantics':(FLOW,{2:'close'},True),
 'stale_ownership':(FLOW,{2:'close',3:'close'},False),
 'infeasible_base':(FLOW[:3]+((1,3,1),)+FLOW[4:],{2:'close',3:'close'},True),
}


def choose(speech,smile,accent,close,compatible):
    if not compatible:
        return 'ownership_unknown',None,None,accent
    if close and speech:
        return 'closure_infeasible',None,None,accent
    kept=0 if close else smile
    return 'closure_priority' if close else 'normal_draft',kept,speech+kept,accent


def run():
    prompts,oracle,frames,totals=[],[],[],[]
    for case,(seq,labels,ok) in CASES.items():
        leak=naive_leak=missing=evaluated=0
        for t,(speech,smile,accent) in enumerate(seq):
            prompts.append((case,t,speech,smile,accent,labels.get(t),ok))
            oracle.append((case,t,t in MUST_CLOSE))
            status,kept,gap,retained=choose(speech,smile,accent,labels.get(t)=='close',ok)
            naive=speech+smile
            if t in MUST_CLOSE:
                naive_leak+=naive>0
                if gap is None: missing+=1
                else:
                    evaluated+=1
                    leak+=gap>0
            frames.append((case,t,status,kept,gap,retained,naive,
                           speech if ok else None)) # competing full-smile-mute ablation
        totals.append((case,len(MUST_CLOSE),evaluated,leak,missing,naive_leak,
                       'hold' if missing or leak else 'closure_check_pass'))
    if [r[2:] for r in totals]!=[(2,0,0,2,'closure_check_pass'),(2,1,0,2,'hold'),
                               (0,0,2,2,'hold'),(1,0,1,2,'hold')]:
        raise RuntimeError('closure evidence changed')
    if any(r[5]!=CASES[r[0]][0][r[1]][2] for r in frames):
        raise RuntimeError('independent channel overwritten')
    return {
     'inputs.csv':('case,tick,speech_gap,smile_request,accent,closure_message,compatible_ownership',prompts),
     'oracle.csv':('case,tick,required_closed',oracle),
     'drafts.csv':('case,tick,status,smile_kept,predicted_gap,accent_kept,naive_sum,full_smile_mute_gap',frames),
     'summary.csv':('case,required,evaluated,leaks,unknown,naive_leaks,result',totals),
    }


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--new-dir',type=Path);a=p.parse_args()
    out=run()
    if a.new_dir:
        a.new_dir.mkdir()
        for name,(h,rows) in out.items():
            with (a.new_dir/name).open('x',encoding='utf-8',newline='') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow(h.split(','));w.writerows(rows)
    print('BF257: 4 synthetic combinations; 1 closure check pass, 3 holds')
