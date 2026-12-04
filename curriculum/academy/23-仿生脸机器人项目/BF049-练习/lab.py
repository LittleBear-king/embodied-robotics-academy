"""Synthetic frame/session leakage demonstration; no media or ML dependency."""
from pathlib import Path
import json,sys,itertools,random

def rows():
    return [{"id":s+str(i),"session":s,"tick":i,"proxy":100*j+i,"label":y,"signal":4*y}
            for j,(s,y) in enumerate(zip("ABCD",(0,1,1,0))) for i in range(8)]

def evaluate(data, test_ids, feature):
    train=[r for r in data if r["id"] not in test_ids]
    test=[r for r in data if r["id"] in test_ids]
    hits=[]
    for r in test:
        n=min(train,key=lambda t:(abs(t[feature]-r[feature]),t["id"]))
        hits.append([r["id"],n["id"],int(r["label"]==n["label"])])
    counts=[sum(x[2] for x in hits),len(test)]
    sess=set(t["session"] for t in train)&set(t["session"] for t in test)
    adjacency=sum(any(t["session"]==r["session"] and abs(t["tick"]-r["tick"])==1 for t in train)
                  for r in test)
    return dict(hits=hits,counts=counts,shared=sorted(sess),adjacent=adjacency,
                labels_train=[sum(t["label"]==k for t in train) for k in (0,1)],
                labels_test=[sum(t["label"]==k for t in test) for k in (0,1)])

def build():
    rs=rows()
    # Frozen draw: four held-out indices per session from a chosen row-level split.
    frame={s+str(i) for s,ix in zip("ABCD",((0,3,4,7),(1,2,5,7),(0,1,3,6),(1,4,5,6))) for i in ix}
    group={r["id"] for r in rs if r["session"] in "BD"}
    rpt={name:{"test":sorted(test),"feature":f,"result":evaluate(rs,test,f)}
         for name,test,f in [("frame_proxy",frame,"proxy"),("group_proxy",group,"proxy"),
                             ("group_signal",group,"signal"),("frame_signal",frame,"signal")]}
    folds=[]
    for ss in itertools.combinations("ABCD",2):
        t={r["id"] for r in rs if r["session"] in ss}
        v=evaluate(rs,t,"proxy")
        folds.append(["".join(ss),v["counts"],v["labels_test"]])
    draws=[]
    for seed in (19,31,47,59,73,97):
        rng=random.Random(seed)
        test={s+str(i) for s in "ABCD" for i in rng.sample(range(8),4)}
        v=evaluate(rs,test,"proxy")
        draws.append(dict(seed=seed, test=sorted(test), counts=v["counts"],
                          shared=v["shared"], adjacent=v["adjacent"]))
    return dict(rows=rs,runs=rpt,all_two_session_holds=folds, stratified_row_draws=draws)

def main():
    t=json.dumps(build(),indent=2,sort_keys=True)+"\n"
    if len(sys.argv)==1: print(t,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir()
        (p/"report.json").write_text(t,encoding="utf8")
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__": main()
