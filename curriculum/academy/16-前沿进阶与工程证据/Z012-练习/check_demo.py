"""Independent paper table; nonuniform derivative checked by Lagrange basis."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

def check(ok,name):
    if not ok: raise ValueError(name)

# Both estimated values and referenced point derivatives were worked on paper.
T=(
 ("quadratic_left","secant","0 1","0 1","0","1","0","1"),
 ("quadratic_mid","secant","0 1","0 1","1/2","1","1","0"),
 ("cubic_center_h1","secant","-1 1","-1 1","0","1","0","1"),
 ("cubic_center_hhalf","secant","-1/2 1/2","-1/8 1/8","0","1/4","0","1/4"),
 ("nonuniform_naive","secant","-1 2","1 4","0","1","0","1"),
 ("nonuniform_weighted","quadratic_at_center","-1 0 2","1 0 4","0","0","0","0"),
 ("nonuniform_cubic","quadratic_at_center","-1 0 2","-1 0 8","0","2","0","2"),
 ("short_quantized","secant","0 1/10","-1/100 11/100","0","6/5","1","1/5"),
 ("long_quantized","secant","0 1","-1/100 101/100","0","51/50","1","1/50"),
)
U=(
 ("wrap_qualified","12/4096","1/100 1/100","0",True,"75/256","75/256 75/256","ready"),
 ("positive_bound","1/10","9/100 11/100","1/50",True,"1","8/11 4/3","ready"),
 ("negative_bound","-1/10","9/100 11/100","1/50",True,"-1","-4/3 -8/11","ready"),
 ("sign_unresolved","0","9/100 11/100","1/50",True,"0","-2/9 2/9","ready"),
 ("time_unordered","1/10","0 1/5","1/50",True,None,None,"time_unordered"),
 ("increment_ambiguous","-1/2 1/2","1/10 1/10","0",True,None,None,"increment_not_unique"),
 ("different_epoch","1/10","1/10 1/10","0",False,None,None,"different_epoch"),
)

def build():
    st=[]; it=[]
    for ident,kind,tt,aa,c,e,r,err in T:
        t=list(map(Q,tt.split())); y=list(map(Q,aa.split())); x=Q(c)
        if len(t)==3:
            # d/dx of (x - u)(x - v) / ((t_i-u)(t_i-v)).
            z=Q(0)
            for i in range(3):
                u,w=[t[j] for j in range(3) if i!=j]
                z+=y[i]*(2*x-u-w)/((t[i]-u)*(t[i]-w))
        else:
            z=(y[1]-y[0])/(t[1]-t[0])
        check(z==Q(e) and z-Q(r)==Q(err),ident)
        st.append(dict(id=ident,method=kind,times=tt.split(),angles=aa.split(),label_time=c,
                  estimate=e,point_reference=r,signed_error=err))
    for ident,inc,tb,exceptn,identity,n,b,stt in U:
        lo,hi=map(Q,tb.split()); ad=list(map(Q,inc.split())); e=Q(exceptn)
        if b is not None:
            x=ad[0]
            lb=(x-e)/(hi if x-e>=0 else lo)
            ub=(x+e)/(lo if x+e>=0 else hi)
            check([str(lb),str(ub)]==b.split(),ident)
            check(x/((lo+hi)/2)==Q(n),ident)
        it.append(dict(id=ident,same_epoch=identity,increment=list(map(str,ad)),time_band=tb.split(),
                  phase_error_bound=exceptn,nominal=n,band=None if b is None else b.split(),status=stt))
    return dict(schema="Z012-paper-differences-v1",unit_angle="turn",unit_time="s",stencils=st,intervals=it)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("report",type=Path)
    want=(json.dumps(build(),indent=2,sort_keys=True)+"\n").encode()
    check(ap.parse_args().report.read_bytes()==want,"paper difference oracle mismatch")
    print("Z012: sixteen cards match hand derivatives and sign-aware interval bounds")

if __name__=="__main__":
    main()

