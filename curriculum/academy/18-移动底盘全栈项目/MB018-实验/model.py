import json
from fractions import Fraction as Q
from pathlib import Path

def mass_model(parts):
    required={'base','battery','camera'}
    if parts is None or not required.issubset(parts):
        return 'uncovered',None
    if set(parts)!=required:
        return 'invalid',None
    rows=[]
    for role in sorted(required):
        row=parts[role]
        if row is None or any(x is None for x in row):
            return 'uncovered',None
        m,p,g,q,j=row
        if any(x is None for x in (*p,*g)):
            return 'uncovered',None
        m,j=Q(m),Q(j)
        if m<=0 or j<0 or q not in (0,1,2,3):
            return 'invalid',None
        gx,gy,gz=map(Q,g)
        x,y,z=map(Q,p)
        for _ in range(q):
            gx,gy=-gy,gx
        r=(x+gx,y+gy,z+gz)
        rows.append((m,r,j))
    total=sum(m for m,_,_ in rows)
    center=tuple(sum(m*r[k] for m,r,_ in rows)/total for k in range(3))
    j0=sum(j+m*(r[0]**2+r[1]**2) for m,r,j in rows)
    jc=j0-total*(center[0]**2+center[1]**2)
    return 'synthetic_mass_model',(total,*center,j0,jc)

def cable_model(envelopes,keepout,matched=True):
    if not matched or not envelopes or keepout is None:
        return 'uncovered_envelope',None
    cards=(*envelopes,keepout)
    if any(row is None or any(v is None for pair in row for v in pair) for row in cards):
        return 'uncovered_envelope',None
    vals=[tuple(tuple(map(Q,pair)) for pair in row) for row in cards]
    if any(len(row)!=3 for row in vals) or any(a>=b for row in vals for a,b in row):
        return 'invalid_envelope',None
    details=[]
    for box in vals[:-1]:
        gaps=tuple(max(a-d,c-b) for (a,b),(c,d) in zip(box,vals[-1]))
        s=max(gaps)
        details.append('separated' if s>0 else 'outer_touch' if s==0 else 'outer_overlap')
    aggregate=('outer_overlap' if 'outer_overlap' in details else 'outer_touch' if 'outer_touch' in details else 'all_outer_separated')
    return aggregate,tuple(details)

def main():
    root=json.loads(Path(__file__).with_name('cases.json').read_text())
    out={}
    for key,j in root.items():
        mass,m=mass_model(j['parts'])
        cable,cv=cable_model(j['envelopes'],j['keepout'],j.get('matched',True))
        out[key]={'mass_status':mass,'mass':None if m is None else list(map(str,m)),'cable_status':cable,'cable':cv}
    print(json.dumps({'cases':out,'real_part_released':False,'live_sensor_access':False},sort_keys=True))
if __name__=='__main__':
    main()
