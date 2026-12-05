from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from json import dumps
from pathlib import Path

KEYS = 'abcdef'
THRESHOLD = Q(1, 3)
CARDS = (
    ('complete_negative','v1',((0,1),(1,0),(0,0),(1,1),(0,1),(1,0))),
    ('bounded_negative','v1',((0,1),(1,0),(0,0),(1,1),(0,0),(0,None))),
    ('edge_open','v1',((0,1),(1,0),(0,0),(1,1),(0,None),(0,None))),
    ('edge_supported','v1',((0,1),(0,1),(0,0),(1,1),(1,None),(0,1))),
    ('negative_direction','v1',((1,0),(1,0),(0,0),(1,1),(1,None),(None,0))),
    ('scope_changed','v2',((0,1),(1,0),(0,0),(1,1),(0,1),(1,0))),
    ('not_run','v1',((None,None),)*6,False),
    ('invalid_flag','v1',((True,1),(1,0),(0,0),(1,1),(0,1),(1,0))),
)

ALLOW = ('claim.txt','contract.txt','limitations.txt','replay.json')
PLAN = (
    ('claim.txt', 'public', 'v1'),
    ('contract.txt', 'public', 'v1'),
    ('limitations.txt', 'public', 'v1'),
    ('replay.json', 'public', 'v1'),
    ('restricted-card.json', 'internal', 'v1'),
)
PLAN_CASES = (
    ('minimal',PLAN),
    ('missing_limitations',PLAN[:2]+PLAN[3:]),
    ('restricted_override',PLAN[:3]+(('replay.json','internal','v1'),)+PLAN[4:]),
    ('unexpected_public',PLAN+(('draft.txt','public','v1'),)),
    ('wrong_revision',PLAN[:-2]+(('replay.json','public','v2'),PLAN[-1])),
    ('duplicate',PLAN+(PLAN[0],)),
)

def bounds(card):
    key, contract, pairs, *execution = card
    actual = execution[0] if execution else True
    out={'id':key, 'interval':None, 'matched_pairs':None, 'status':None}
    if contract!='v1':
        out['status']='scope_mismatch'
        return out
    if len(pairs)!=len(KEYS) or any(x is not None and (type(x) is not int or x not in (0,1)) for pair in pairs for x in pair):
        out['status']='invalid'
        return out
    if not actual:
        out['status']='not_run'
        return out
    lo=sum((b if b is not None else 0)-(a if a is not None else 1) for a,b in pairs)
    hi=sum((b if b is not None else 1)-(a if a is not None else 0) for a,b in pairs)
    l,h=Q(lo,len(KEYS)),Q(hi,len(KEYS))
    out['interval']=[str(l),str(h)]
    out['matched_pairs']=sum(a is not None and b is not None for a,b in pairs)
    out['status']='supported' if l>=THRESHOLD else 'bounded_negative' if h<THRESHOLD else 'unresolved'
    return out

def mock_manifest(entries):
    seen=set()
    included=set()
    reasons=set()
    for name, audience, revision in entries:
        if name in seen:
            reasons.add('duplicate')
        seen.add(name)
        if name in ALLOW:
            if audience!='public':
                reasons.add('required_not_authorized')
            elif revision!='v1':
                reasons.add('wrong_revision')
            else:
                included.add(name)
        elif audience=='public':
            reasons.add('unexpected_public')
    if included!=set(ALLOW):
        reasons.add('missing_required')
    return {'verdict':'reject' if reasons else 'mock_ready',
            'reasons':sorted(reasons),
            'projected_names':[] if reasons else sorted(included)}

def whole():
    cards=[bounds(t) for t in CARDS]
    return {'cases':cards,'counts':dict(Counter(c['status'] for c in cards)),
            'mock_manifest':{k:mock_manifest(rows) for k,rows in PLAN_CASES}}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    out=whole()
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(out,indent=2,sort_keys=True)+'\n',encoding='utf-8')
