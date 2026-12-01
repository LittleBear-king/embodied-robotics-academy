"""Synthetic timebase and energy windows only; no devices, acquisition or control."""
from fractions import Fraction as F

EL=(("run-A","unit-A","clock-A"),[(F(0),F(2),F(5)),(F(2),F(4),F(10))])
ME=(("run-A","unit-A","clock-B"),[(F(100),F(101),F(3)),(F(101),F(102),F(3)),
                                 (F(102),F(104),F(7))])
MAP={('clock-A','clock-B'):F(-100)}
WINDOW=(F(0),F(4))

def paired(e,m,mapping):
    ek,er=e; mk,mr=m
    if ek[:2]!=mk[:2]:
        return 'different_run_or_boundary',[]
    if (ek[2],mk[2]) not in mapping:
        return 'no_time_map',[]
    b=mapping[(ek[2],mk[2])]
    y=[(lo+b,hi+b,p) for lo,hi,p in mr]
    a,bound=WINDOW
    edges=sorted({a,bound}|{t for lo,hi,_ in er+y for t in (lo,hi) if a<t<bound})
    out=[]
    for lo,hi in zip(edges,edges[1:]):
        def at(rows):
            vals=[p for a,z,p in rows if a<=lo<hi<=z]
            assert len(vals)<=1,'overlap in source table'
            return vals[0] if vals else None
        ee,mm=at(er),at(y)
        if ee is None or mm is None:
            return 'missing_coverage',[]
        out.append((lo,hi,ee,mm))
    return 'synthetic_paired',out

def main():
    st,w=paired(EL,ME,MAP)
    assert st=='synthetic_paired'
    em=sum((hi-lo)*m for lo,hi,_,m in w)
    ee=sum((hi-lo)*e for lo,hi,e,_ in w)
    ref_in=2*5+2*10
    ref_out=2*3+2*7
    loss=2*2+2*3
    assert (ee,em,ee-em,em/ee)==(ref_in,ref_out,loss,F(2,3))
    assert paired(EL,ME,{})[0]=='no_time_map'
    assert paired(EL,(("run-B","unit-A","clock-B"),ME[1]),MAP)[0]=='different_run_or_boundary'
    assert paired(EL,(("run-A","different-boundary","clock-B"),ME[1]),MAP)[0]=='different_run_or_boundary'
    assert paired(EL,(ME[0],ME[1][1:]),MAP)[0]=='missing_coverage'
    e_cut=(EL[0],[(F(1),F(2),F(5)),EL[1][1]])
    assert paired(e_cut,(ME[0],ME[1][1:]),MAP)[0]=='missing_coverage'
    print('PASS: paired exact subwindows and energy, refusal on unknown clock, scope or coverage')
    print('Synthetic paired input/output/loss/ratio:',ee,em,loss,em/ee)
    print('No actual clock adjustment, measurement, safety or performance approval.')

if __name__=='__main__':
    main()
