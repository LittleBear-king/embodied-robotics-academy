"""Independent arithmetic from paper normal-force and energy ledger."""
import json
import sys
from pathlib import Path

def h(s,n,p):
    return dict(status=s,normal=n,product=p)
hs=dict(touch_unloaded=h("compatible_static","0","0"),touch_supported=h("compatible_static","5","0"),
        separated=h("separated","0","0"),overlap=h("invalid_geometry",None,None),
        tensile=h("would_require_pull",None,None),unqualified=h("unqualified",None,None))
def s(d,r,n,u,ud,p,l,kind="penalty"):
    return dict(status=kind,delta=d,raw=r,normal=n,stored=u,store_rate=ud,power=p,loss=l)
no=s(None,None,None,None,None,None,None,"unqualified")
inactive=s("0",None,"0","0","0","0","0","inactive_demo_branch")
ss=dict(closing=s("1/2","5","5","3/4","3","-5","2"),
        stationary=s("1/2","3","3","3/4","0","0","0"),
        separating=s("1/2","1","1","3/4","-3","1","2"),
        clamped=s("1/2","-1","0","3/4","-6","0","6"),
        same_depth_stiffer=s("1/2","5","5","5/4","0","0","0"),
        gap=inactive,zero=inactive,unknown=no)
def t(g,v,j,a):
    return dict(end_gap=g,end_velocity=v,impulse=j,step_average=a)
ts=dict(free=t("1","-1","0","0"),arrival=t("0","-2","2","2"),
        touch=t("0","0","6","6"),half_step=t("0","0","6","12"))
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=dict(hard=hs,soft=ss,steps=ts):
    raise SystemExit("Z034 independent measure/type/sign mismatch")
print("Z034 hand-check: hard/soft eligibility, stored energy and impulse versus average")
