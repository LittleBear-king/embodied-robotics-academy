"""Fixed 2D synthetic coverage and swept intervals. No external geometries."""
from pathlib import Path
from fractions import Fraction as F
import copy,json,sys

def fixtures():
    main=["-1/2","1/2","-1","1"]
    upper=["-1/4","1/4","1","3"]
    b=dict(shape="paper-v1",shell={"base":main,"upper":upper},proxy={"base":main},
           probe=["1/4","1/4"],path=["-3","3","2"],samples=["0","1"],
           pair=True)
    V={"hole":{},"covered":{"proxy":{"base":main,"upper":upper}},
       "covered_filtered":{"proxy":{"base":main,"upper":upper},"pair":False},
       "sampled_hit":{"proxy":{"base":main,"upper":upper},"samples":["0","1/2","1"]},
       "tangent":{"path":["-3","3","13/4"]},"miss":{"path":["-3","3","4"]},
       "overconservative":{"path":["-3","3","4"],"proxy":{"large":["-1/2","1/2","-1","5"]}},
       "reverse":{"path":["3","-3","2"]},"unknown_shell":{"shell":None},
       "bad_scope":{"shape":"other"},
       "stationary_inside":{"path":["0","0","2"],"samples":["0","1/2","1"]}}
    return {k:{**copy.deepcopy(b),**v} for k,v in V.items()}

def interval(rect,probe,path):
    l,r,d,u=map(F,rect);hx,hy=map(F,probe);x,z,y=map(F,path)
    if y+hy<d or y-hy>u:return None
    lo,hi=l-hx,r+hx
    deep=d<y+hy and y-hy<u
    if x==z:
        if not lo<=x<=hi:return None
        return (F(0),F(1),deep and lo<x<hi)
    slab=sorted(((lo-x)/(z-x),(hi-x)/(z-x)))
    a,b=max(F(0),slab[0]),min(F(1),slab[1])
    if a>b:return None
    return (a,b,deep and a<b)

def evaluate(r):
    if r["shape"]!="paper-v1":return dict(state="unknown",reason="scope")
    witnesses={}
    for k in ("shell","proxy"):
        rows=r[k]
        if rows is None or (k=="proxy" and not r["pair"]):
            witnesses[k]=None;continue
        w={}
        for n,rect in rows.items():
            a=interval(rect,r["probe"],r["path"])
            if a is not None:
                lo,hi,inside=a
                w[n]=dict(touch=[str(lo),str(hi)],overlap=inside,
                          sampled=[t for t in r["samples"] if lo<=F(t)<=hi])
        witnesses[k]=w
    return dict(state="report",reason=None,**witnesses)

def svg():
    return """<svg xmlns="http://www.w3.org/2000/svg" width="640" height="330" viewBox="0 0 640 330">
<rect width="640" height="330" fill="white"/>
<text x="18" y="26" font-family="sans-serif" font-size="18">BF065: synthetic proxy coverage (planar projection)</text>
<!-- x pixels=320+60*x; y pixels=230-60*y -->
<rect x="290" y="170" width="60" height="120" fill="#a9d6ba" stroke="#126239" stroke-width="3"/>
<rect x="305" y="50" width="30" height="120" fill="#ffc1af" stroke="#a53225" stroke-width="3"/>
<rect x="140" y="95" width="360" height="30" fill="#d8efff" opacity="0.6"/>
<line x1="140" y1="110" x2="500" y2="110" stroke="#224c8c" stroke-width="3" stroke-dasharray="6 5"/>
<rect x="125" y="95" width="30" height="30" fill="none" stroke="#224c8c" stroke-width="2"/>
<rect x="305" y="95" width="30" height="30" fill="none" stroke="#000" stroke-width="2"/>
<rect x="485" y="95" width="30" height="30" fill="none" stroke="#224c8c" stroke-width="2"/>
<text x="365" y="65" font-family="sans-serif">reference only: upper shell</text>
<text x="365" y="195" font-family="sans-serif">proxy + reference: base</text>
<text x="80" y="152" font-family="sans-serif">start</text>
<text x="240" y="152" font-family="sans-serif">overlap at t=1/2</text>
<text x="501" y="152" font-family="sans-serif">end</text>
<text x="18" y="315" font-family="sans-serif">Blue line: centre path; green: enabled proxy; red: uncovered shell.</text>
</svg>
"""

def main():
    r=fixtures();data=json.dumps(dict(raw=r,result={k:evaluate(v) for k,v in r.items()}),
                                sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1:print(data,end="")
    elif len(sys.argv) in (3,4) and sys.argv[1]=="--new-dir" and (len(sys.argv)==3 or sys.argv[3]=="--map"):
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(data,encoding="utf8")
        if len(sys.argv)==4:(p/"coverage.svg").write_text(svg(),encoding="utf8")
    else:raise SystemExit("usage: lab.py [--new-dir NEW_PATH [--map]]")
if __name__=="__main__":main()
