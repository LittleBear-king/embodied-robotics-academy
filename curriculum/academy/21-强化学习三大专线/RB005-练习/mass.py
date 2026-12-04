"""Synthetic inventory: kg, m, kg*m, kg*m², no CAD/devices."""
from dataclasses import dataclass,replace
from fractions import Fraction as F
EXPECTED={'board':{'base'},'shell':{'base'},'battery':{'base'},'shoe':{'foot'}}

@dataclass(frozen=True)
class Part:
    ident:str; owner:str; mass:F; x:F
    units:str='kg,m'; version:str='toy-v1'

def inventory(parts,strict=True):
    ids=set(); total=F(); first=F(); inertia=F(); owners={}
    for p in parts:
        if p.version!='toy-v1' or p.units!='kg,m': raise ValueError('identity or units')
        if p.ident in ids: raise ValueError('duplicate')
        if p.ident not in EXPECTED or p.mass<=0 or (strict and p.owner not in EXPECTED[p.ident]):
            raise ValueError('owner or mass')
        ids.add(p.ident)
        total+=p.mass
        first+=p.mass*p.x
        inertia+=p.mass*p.x*p.x
        owners[p.owner]=owners.get(p.owner,F())+p.mass
    if ids!=set(EXPECTED): raise ValueError('incomplete inventory')
    return total,first/total,inertia,owners

def main():
    rows=[Part('board','base',F(1,10),F(0)),Part('shell','base',F(3,10),F(0)),
          Part('battery','base',F(1,5),F(1,10)),Part('shoe','foot',F(1,10),F(3,10))]
    a=inventory(rows)
    assert a==(F(7,10),F(1,14),F(11,1000),{'base':F(3,5),'foot':F(1,10)})
    wrong=[replace(p,owner='foot',x=F(3,10)) if p.ident=='battery' else p for p in rows]
    b=inventory(wrong,strict=False)
    assert b==(F(7,10),F(9,70),F(27,1000),{'base':F(2,5),'foot':F(3,10)})
    assert a[2]-a[0]*a[1]**2==F(13,1750)
    assert b[2]-b[0]*b[1]**2==F(27,1750)
    assert inventory(rows[::-1])==a
    for bad,expected in [(wrong,'owner or mass'),(rows+rows[:1],'duplicate'),
                         ([replace(rows[0],units='g,mm')]+rows[1:],'identity or units'),
                         (rows[:-1],'incomplete inventory')]:
        try:inventory(bad)
        except ValueError as e:assert str(e)==expected
        else:raise AssertionError(expected)
    print('toy-v1 kg/m: total=7/10 both; COM 1/14 vs 9/70 m; point Iz 11/1000 vs 27/1000 kg*m²; 4 rejects passed')
if __name__=='__main__':main()
