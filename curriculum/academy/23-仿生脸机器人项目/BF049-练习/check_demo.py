import json,sys
from pathlib import Path
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
rs={r["id"]:r for r in d["rows"]}
if len(rs)!=32 or len(d["rows"])!=32: raise SystemExit("row counts")
W={"frame_proxy":(16,"ABCD",14),"group_proxy":(4,"",0),
   "group_signal":(16,"",0),"frame_signal":(16,"ABCD",14)}
if set(d["runs"])!=set(W): raise SystemExit("run identities")
for name,(count,groups,nadj) in W.items():
    rec=d["runs"][name]
    test=set(rec["test"]); train=set(rs)-test
    result=rec["result"]
    if len(test)!=16 or not test<=set(rs) or len(rec["test"])!=16 or result["counts"]!=[count,16]:
        raise SystemExit("counts: "+name)
    if result["shared"]!=list(groups) or result["adjacent"]!=nadj:
        raise SystemExit("fixed grouping: "+name)
    split_g=set(k[0] for k in test)&set(k[0] for k in train)
    edges={(a,b) for a in test for b in train if a[0]==b[0] and abs(int(a[1:])-int(b[1:]))==1}
    if split_g!=set(groups) or len({a for a,b in edges})!=nadj:
        raise SystemExit("independent exposure check: "+name)
    if result["labels_train"]!=[8,8] or result["labels_test"]!=[8,8]:
        raise SystemExit("label support: "+name)
    f=rec["feature"]
    found=set()
    for t,n,c in result["hits"]:
        if t in found or t not in test or n not in train: raise SystemExit("pair identity")
        found.add(t)
        value=rs[t][f]
        if any((abs(rs[q][f]-value),q)<(abs(rs[n][f]-value),n) for q in train):
            raise SystemExit("wrong nearest")
        if c!=int(rs[n]["label"]==rs[t]["label"]): raise SystemExit("bad hit")
    if found!=test or sum(c for t,n,c in result["hits"])!=count: raise SystemExit("score")
if d["all_two_session_holds"]!=[
    ["AB",[8,16],[8,8]],["AC",[4,16],[8,8]],["AD",[0,16],[16,0]],
    ["BC",[0,16],[0,16]],["BD",[4,16],[8,8]],["CD",[8,16],[8,8]]]:
    raise SystemExit("fold sensitivity")
draws=d["stratified_row_draws"]
if [r["seed"] for r in draws]!=[19,31,47,59,73,97]: raise SystemExit("draw seeds")
for r in draws:
    test=set(r["test"])
    if len(r["test"])!=16 or not test<=set(rs) or any(sum(k.startswith(s) for k in test)!=4 for s in "ABCD"):
        raise SystemExit("bad stratified frame draw")
    outside=set(rs)-test
    covered={a for a in test if any(a[0]==b[0] and abs(int(a[1])-int(b[1]))==1 for b in outside)}
    if (r["counts"],r["shared"],r["adjacent"])!=([16,16],list("ABCD"),len(covered)):
        raise SystemExit("draw audit")
print("PASS BF049: 32 synthetic rows, four main contrasts, six group holds, six frame draws")
