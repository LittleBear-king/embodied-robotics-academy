from fractions import Fraction as Q
from itertools import product

# Entirely fictional printed duck cards, with a fixed per-card witness mark.
KEYS = tuple((k,'V2','ink-'+k) for k in 'abcdefgh')
REPLAY = (
    ('a','V2','ink-a',1),('a','V2','ink-a',1),
    ('b','V2','ink-b',1),('c','V2','ink-c',1),('c','V2','ink-c',0),
    ('d','V2','ink-d',1),('e','V1','ink-e',1),
    ('f','V2','ink-f',0),('h','V2','ink-h',0),
)
TRUTH = (
    ('a','V2','ink-a',1),('b','V2','ink-b',0),('c','V2','ink-c',1),
    ('e','V2','ink-e',1),('f','V2','ink-f',0),('g','V2','ink-g',1),
    ('h','V2','ink-h',1),
)

def indexed(manifest, hints, answers):
    output = {}
    maps = []
    for rows in (hints,answers):
        values = {}
        for i,v,w,b in rows:
            values.setdefault((i,v,w),set()).add(b)
        maps.append(values)
    for k in manifest:
        p = maps[0].get(k,set())
        y = maps[1].get(k,set())
        if len(p)!=1:
            output[k[0]] = ('prediction-conflict' if p else 'prediction-absent',None)
        elif len(y)!=1:
            output[k[0]] = ('label-conflict' if y else 'label-absent',None)
        else:
            output[k[0]] = ('scored',next(iter(p))==next(iter(y)))
    return output

def scanning(manifest,hints,answers):
    output = {}
    for k in manifest:
        ps = [r[3] for r in hints if r[:3]==k]
        ys = [r[3] for r in answers if r[:3]==k]
        if not ps or min(ps)!=max(ps):
            value=('prediction-conflict' if ps else 'prediction-absent',None)
        elif not ys or min(ys)!=max(ys):
            value=('label-conflict' if ys else 'label-absent',None)
        else:
            value=('scored',ps[0]==ys[0])
        output[k[0]]=value
    return output

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

base=indexed(KEYS,REPLAY,TRUTH)
need(base==scanning(KEYS,REPLAY,TRUTH),'fixture routes')
sv=[v for s,v in base.values() if s=='scored']
need(len(sv)==4 and sum(sv)==2 and Q(sum(sv),len(sv))==Q(1,2),'fixture score')
need([k for k,v in base.items() if v[0]=='prediction-absent']==['e','g'],'unavailable')
need(base['c'][0]=='prediction-conflict' and base['d'][0]=='label-absent','distinct blockers')
need(indexed(KEYS,REPLAY,TRUTH+TRUTH)==base,'deduplicate copies')
need(indexed(KEYS,REPLAY[::-1],TRUTH[::-1])==base,'order not chronology')
stale=tuple(r[:1]+('V2',)+r[2:] if r[0]=='e' else r for r in REPLAY)
need(indexed(KEYS,stale,TRUTH)['e']==('scored',True),'wrong-version negative')
wrong=tuple((r[0],r[1],'ink-h',1) if r[0]=='b' else
            (r[0],r[1],'ink-b',0) if r[0]=='h' else r for r in TRUTH)
bad=indexed(KEYS,REPLAY,wrong)
need(bad==scanning(KEYS,REPLAY,wrong) and all(bad[k][0]=='label-absent' for k in 'bh'),
     'identity witness')
# What a faulty join ignoring the witness would silently do.
naive=indexed(KEYS,REPLAY,tuple((i,v,'ink-'+i,b) for i,v,w,b in wrong))
need(sum(v is True for s,v in naive.values())==4,'composition unchanged, score biased')
choices=((),(0,),(1,),(0,1))
short=KEYS[:2]
n=0
for a,b,c,d in product(choices,repeat=4):
    p=tuple((*k,t) for k,vals in zip(short,(a,b)) for t in vals)
    y=tuple((*k,t) for k,vals in zip(short,(c,d)) for t in vals)
    need(indexed(short,p,y)==scanning(short,p,y),'exhaustive join')
    n+=1
p_count = sum(not s.startswith("prediction") for s,v in base.values())
blank = indexed(KEYS,REPLAY,())
need(blank==scanning(KEYS,REPLAY,()) and not any(s=="scored" for s,v in blank.values()),"empty eligible score set")
need(p_count==5,"conditional attrition")
print("eligible / usable hints / scored / correct:",len(KEYS),p_count,len(sv),sum(sv))
print('checked cases:',n)
print('bad witness case:',bad['b'][0],bad['h'][0])
