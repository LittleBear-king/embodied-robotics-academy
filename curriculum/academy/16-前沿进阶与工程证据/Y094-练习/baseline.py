"""Paper symbols only. No models, hardware, network or external data."""
from collections import Counter
from itertools import product

UNK="unknown"
TRAIN=(("d1","a",0),("d1","a",0),("d1","a",1),
       ("d2","b",0),("d2","b",1),("d2","b",1),
       ("d2","c",0),("d2","c",1))
TEST=(("h1","a",0),("h1","a",1),("h2","b",1),("h2","b",1),
      ("h2","c",0),("h3","z",1))

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def freeze(rows,keys):
    out={}
    for k in keys:
        n=Counter(v for _,x,v in rows if x==k)
        if n[0]!=n[1]:
            out[k]=0 if n[0]>n[1] else 1
    return out

def predict(book,k):
    return book.get(k,UNK)

def oracle(rows,k):
    bucket=tuple(v for _,x,v in rows if x==k)
    if not bucket:
        return UNK
    costs=tuple(sum(v!=p for v in bucket) for p in (0,1))
    return UNK if costs[0]==costs[1] else min(range(2),key=costs.__getitem__)

def main():
    must(not {g for g,_,_ in TRAIN}&{g for g,_,_ in TEST},"split")
    keys=("a","b","c","z")
    book=freeze(TRAIN,keys)
    gold=tuple(v for _,_,v in TEST)
    pred=tuple(predict(book,x) for _,x,_ in TEST)
    must(pred==(0,0,1,1,UNK,UNK),pred)
    must(tuple(sum((p==q,p!=q and p!=UNK,p==UNK)[i] for p,q in zip(pred,gold)) for i in range(3))==(3,1,2),"paper tally")
    must(freeze(TRAIN,keys)==freeze(tuple(reversed(TRAIN)),keys),"reordering")
    for alt in product((0,1),repeat=len(TEST)):
        # Evaluation labels do not enter the fit interface.
        altered=tuple((g,k,v) for (g,k,_),v in zip(TEST,alt))
        must(tuple(predict(book,k) for _,k,_ in altered)==pred,"label leakage")
    n=0
    levels=(("g","a",0),("g","a",1),("g","b",0),("g","b",1))
    for rows in product(levels,repeat=5):
        b=freeze(rows,keys)
        must(all(predict(b,k)==oracle(rows,k) for k in keys),rows)
        n+=1
    print("frozen_lookup=a:0,b:1,c:unknown,z:unknown")
    print("correct=3 wrong=1 abstain=2 coverage=4/6 covered_accuracy=3/4")
    print(f"independent_demo_tables={n} held_label_swaps=64")

if __name__=="__main__":
    main()
