import sys,json
from pathlib import Path
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
E={
"normal":(["known",7,-1],["known",10,0]),
"reverse":(["known",7,-1],["known",10,0]),
"no_terminal":(["missing",7,None],["known",10,0]),
"old_terminal":(["missing",7,None],["known",10,0]),
"hidden_terminal":(["missing",7,None],["known",10,0]),
"conflict":(["conflict",7,None],["known",10,0]),
"identical_duplicate":(["known",7,-1],["known",10,0]),
"no_hold":(["empty",None,None],["known",10,0]),
"no_return":(["known",7,-1],["empty",None,None]),
"inverted":None,
"rebound":(["known",7,-1],["known",10,2]),
"terminal_zero":(["known",7,-8],["known",10,0]),
"missing_return":(["known",7,-1],["missing",10,None]),
}
if set(E)!=set(d["raw"]) or set(E)!=set(d["result"]):
    raise SystemExit("card mismatch")
for k,v in E.items():
    r=d["result"][k]
    if v is None:
        if r!={"error":"nonmonotonic"}:
            raise SystemExit("invalid bounds accepted")
        continue
    if [r["action"],r["neutral"]]!=list(v):
        raise SystemExit("terminal error: "+k)
    (a,b,c,e),raw=d["raw"][k]
    for name,accept in zip(("pre","move","hold","return","post"),
                           (lambda t:t<a, lambda t:a<=t<b, lambda t:b<=t<c,
                            lambda t:c<=t<e, lambda t:e<=t)):
        keep=[(t,v) for t,v,g,ok in raw if g=="r1" and ok and accept(t)]
        expect=[[t,sorted({v for u,v in keep if u==t})] for t in sorted({t for t,v in keep})]
        if r["bins"][name]!=expect:
            raise SystemExit("split error: "+k+":"+name)
print("PASS BF046: 13 synthetic cases, direct predicates and fixed terminal checks")
