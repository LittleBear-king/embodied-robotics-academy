from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import product

FEATURES={
    "pool":lambda scene:tuple(scene.count(a) for a in "AB"),
    "row":lambda scene:tuple(scene[i:i+2].count(a) for i in (0,2) for a in "AB"),
    "col":lambda scene:tuple(scene[i::2].count(a) for i in (0,1) for a in "AB"),
    "ordered":lambda scene:scene,
}
def label(scene):
    return scene.index("A")%2 < scene.index("B")%2

def census(scenes,features):
    rows=defaultdict(Counter)
    for s in scenes:
        rows[features(s)][label(s)]+=1
    return F(sum(max(c.values()) for c in rows.values()),len(scenes))

def witness(scenes,features):
    keys=tuple(dict.fromkeys(features(s) for s in scenes))
    return F(max(sum(dict(zip(keys,guesses))[features(s)]==label(s) for s in scenes)
                 for guesses in product((False,True),repeat=len(keys))),len(scenes))

def desc(words,ordered):
    return tuple(words) if ordered else tuple(sorted(words))

def require(ok,why):
    if not ok: raise SystemExit(why)

def main():
    scenes=tuple("".join(s) for s in product("AB.",repeat=4)
                 if s.count("A")==s.count("B")==1)
    f=tuple(census(scenes,fn) for fn in FEATURES.values())
    require(f==(F(2,3),F(2,3),F(1),F(1)),"manual capacity")
    require(len(scenes)==12 and sum(map(label,scenes))==4,"manual label count")
    p,q="AB..","BA.."
    require(FEATURES["pool"](p)==FEATURES["pool"](q) and label(p)!=label(q),"pool collision")
    require(desc(("A","left","B"),False)==desc(("B","left","A"),False),"text collision")
    require(desc(("A","left","B"),True)!=desc(("B","left","A"),True),"ordered phrase")
    count=0
    for mask in product((0,1),repeat=len(scenes)):
        subset=tuple(s for s,x in zip(scenes,mask) if x)
        if not subset: continue
        for key in ("pool","row","col"):
            fn=FEATURES[key]
            require(census(subset,fn)==witness(subset,fn),"partition oracle")
            count+=1
    print("label positive 4/12; max exact",dict(zip(FEATURES,f)))
    print("image/text pooling collision; column only adequate for stated task")
    print("independent subset-capacity checks",count)
if __name__=="__main__":
    main()
