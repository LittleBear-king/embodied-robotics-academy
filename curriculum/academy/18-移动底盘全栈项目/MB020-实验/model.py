import json
from fractions import Fraction as Q
from pathlib import Path

ROLES={'chassis':'print','locator':'print','reference':'purchase','spacer':'purchase'}
EDGES=(('freeze','datum'),('freeze','parts'),('parts','overlay'),('datum','overlay'),('overlay','budget'),('budget','review'))

def bom(rows,rev):
    if rows is None or not rev or any(row is None or any(x is None for x in row) for row in rows):
        return 'uncovered'
    roles=[r[0] for r in rows]
    if set(roles)!=set(ROLES) or len(roles)!=len(ROLES):
        return 'role_set_mismatch'
    if any(r[1]!=ROLES[r[0]] or r[2]!=rev for r in rows):
        return 'role_source_or_revision_mismatch'
    return 'paper_role_list_ok'

def sequence(names):
    if names is None:
        return 'uncovered'
    expected={n for pair in EDGES for n in pair}
    if len(names)!=len(expected) or set(names)!=expected:
        return 'stage_set_mismatch'
    idx={n:i for i,n in enumerate(names)}
    return 'paper_order_ok' if all(idx[a]<idx[b] for a,b in EDGES) else 'precedence_mismatch'

def budget(nominal,terms,bounds,minimum,identity=True):
    if not identity or terms is None or bounds is None or nominal is None or minimum is None:
        return 'uncovered',None
    cs={}
    for name,c in terms:
        cs[name]=cs.get(name,0)+Q(c)
    lo=hi=Q(nominal)
    for k,c in cs.items():
        if c==0:
            continue
        if k not in bounds or bounds[k] is None or None in bounds[k]:
            return 'uncovered',None
        a,b=map(Q,bounds[k])
        if a>b:
            return 'invalid_interval',None
        lo+=min(c*a,c*b)
        hi+=max(c*a,c*b)
    threshold=Q(minimum)
    state=('paper_bound_meets' if lo>=threshold else 'paper_bound_excludes' if hi<threshold else 'paper_bound_indeterminate')
    return state,(lo,hi)

def evaluate(row):
    b=bom(row['rows'],row['revision'])
    s=sequence(row['order'])
    q,v=budget(*row['budget'])
    return {'bom':b,'sequence':s,'budget':q,'interval':None if v is None else list(map(str,v)),
            'paper_packet_complete':(b,s,q)==('paper_role_list_ok','paper_order_ok','paper_bound_meets')}

def main():
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    print(json.dumps({'cases':{k:evaluate(v) for k,v in data.items()},'real_parts_accepted':False,'real_release':False},sort_keys=True))
if __name__=='__main__':
    main()
