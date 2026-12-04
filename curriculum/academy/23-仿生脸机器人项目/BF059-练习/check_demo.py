from pathlib import Path
import json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
K=("eye","aperture","seal","corner","owner","labels","naive_conflict")
keep="expression-gap-suppressed"
cap="corner-limited"
E={
"seal_with_blink":(4,0,True,1,"speech-seal",[keep,cap],True),
"open_with_blink":(4,5,False,2,"speech-open",[keep],False),
"silent_present":(4,4,False,2,"expression",[],False),
"declared_zero":(4,0,False,2,"expression",[],False),
"unknown_speech":(4,None,None,None,None,["missing-speech"],False),
"old":(4,None,None,None,None,["generation"],True),
"internal_conflict":(4,None,None,None,None,["contradictory-speech"],True),
"invalid_mode":(4,None,None,None,None,["contradictory-speech"],False),
"open_upper":(4,8,False,3,"speech-open",[keep,"speech-clipped",cap],False),
"eye_lower":(0,0,True,1,"speech-seal",[keep,cap],True),
"missing_eye":(None,0,True,1,"speech-seal",[keep,cap],True),
"corner_debt":(4,0,True,-1,"speech-seal",[keep,cap],True),
"no_blink_with_seal":(1,0,True,1,"speech-seal",[keep,cap],True),
"forbidden_idle_value":(4,None,None,None,None,["contradictory-speech"],False),
"gap_coupling":(4,7,False,1,"expression",[cap],False),
}
if set(E)!=set(d["raw"]) or set(E)!=set(d["results"]): raise SystemExit("case identity")
for k,t in E.items():
    r=d["results"][k]
    if tuple(r[x] for x in K)!=t: raise SystemExit("witness: "+k)
    if r["seal"] and r["aperture"]!=0: raise SystemExit("closure/open conflict")
    if r["owner"]=="expression" and r["aperture"]+abs(r["corner"])>8:
        raise SystemExit("expression interaction bound")
if d["exhaustive"]!=dict(total=4**4,admitted=4*4*(1+1+2),naive_conflicts=4*(2+2+3+4)):
    raise SystemExit("grid")
print("PASS BF059: 15 synthetic frames; 256 combinations, priority and exclusivity gates")
