from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from json import dumps
from pathlib import Path

N=8
CASES=(
 ('boundary','rate_at_least','frozen-v1','slot',2,0,2,True),
 ('confirmed_negative','rate_at_least','frozen-v1','slot',1,0,2,True),
 ('interval_mixed','rate_at_least','frozen-v1','slot',1,2,2,True),
 ('missing_but_confirmed','rate_at_least','frozen-v1','slot',2,2,2,True),
 ('wrong_unit','rate_at_least','frozen-v1','frame',2,0,2,True),
 ('wrong_scope','rate_at_least','frozen-v2','slot',2,0,2,True),
 ('future_probability','future_rate','frozen-v1','slot',2,0,2,True),
 ('cause_question','cause','frozen-v1','slot',2,0,2,True),
 ('permitted_summary_missing','rate_at_least','frozen-v1','slot',2,0,2,False),
 ('invalid_counts','rate_at_least','frozen-v1','slot',7,2,2,True),
 ('all_unknown','rate_at_least','frozen-v1','slot',0,8,2,True),
 ('upper_on_edge','rate_at_least','frozen-v1','slot',1,1,2,True),
 ('guard_changed','cost_compare','frozen-v1','slot',2,0,2,True),
)
NEXT={
 'supported':'state_frozen_hit',
 'refuted':'state_frozen_miss',
 'unresolved':'request_minimal_missing_witness',
 'incomparable':'clarify_contract_without_scoring',
 'unsupported_question':'limit_claim_or_open_new_design',
 'permission_missing':'seek_approved_summary_not_raw_data',
 'invalid_input':'return_for_data_correction',
}

def respond(card):
    name,q,scope,unit,seen,missing,cut,allowed=card
    out={'id':name,'disposition':None,'interval':None,'passing_count_witness':None,
         'failing_count_witness':None,'next':None}
    if q!='rate_at_least':
        out['disposition']='unsupported_question'
    elif scope!='frozen-v1' or unit!='slot':
        out['disposition']='incomparable'
    elif not allowed:
        out['disposition']='permission_missing'
    elif any(type(x) is not int for x in (seen,missing,cut)) or not 0<=seen<=seen+missing<=N or not 0<=cut<=N:
        out['disposition']='invalid_input'
    else:
        hi=seen+missing
        out['interval']=[str(Q(seen,N)),str(Q(hi,N))]
        out['passing_count_witness']=max(cut,seen) if hi>=cut else None
        out['failing_count_witness']=seen if seen<cut else None
        out['disposition']='supported' if seen>=cut else 'refuted' if hi<cut else 'unresolved'
    out['next']=NEXT[out['disposition']]
    return out

def whole():
    cards=[respond(c) for c in CASES]
    return {'answers':cards,'counts':dict(Counter(x['disposition'] for x in cards))}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    result=whole()
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
