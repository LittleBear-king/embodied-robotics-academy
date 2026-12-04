"""Pure paper mapping and attribution ledger; no external reads."""
import json
from fractions import Fraction as F
from itertools import product
from sys import argv

def account(pages, subjects):
    rss = dict.fromkeys(subjects, 0)
    pss = dict.fromkeys(subjects, F())
    unique = 0
    for size, refs in pages:
        if type(size) is not int or size < 1 or not refs:
            raise ValueError("invalid page")
        if len(set(refs)) != len(refs):
            raise ValueError("duplicate reference")
        if any(owner not in subjects for owner, _ in refs):
            raise ValueError("unknown subject")
        seen = [owner for owner, _ in refs]
        unique += size
        for owner in seen:
            rss[owner] += size
            pss[owner] += F(size, len(refs))
    return rss, pss, unique

def release_upper(pages, removing):
    return sum(size for size, refs in pages
               if all(owner in removing for owner, _ in refs))

def report():
    def need(condition, message):
        if not condition:
            raise ValueError(message)
    owner = ("A", "B", "X")
    base = [(4,(("A","a"),)),(4,(("A","b"),("B","b")))]
    wider = [(4,(("A","a"),)),(4,(("A","b"),("B","b"),("X","b")))]
    out = {}
    for name, pages in (("base",base),("wider",wider)):
        r,p,u=account(pages,owner)
        out[name] = dict(rss=r, pss={o:str(p[o]) for o in owner},
                         unique=u, mapped_only_ceiling_remove_A=release_upper(pages,{"A"}),
                         ab_proportional=str(p["A"]+p["B"]))
    need(out=={
        "base":{"rss":{"A":8,"B":4,"X":0},"pss":{"A":"6","B":"2","X":"0"},
                "unique":8,"mapped_only_ceiling_remove_A":4,"ab_proportional":"8"},
        "wider":{"rss":{"A":8,"B":4,"X":4},"pss":{"A":"16/3","B":"4/3","X":"4/3"},
                "unique":8,"mapped_only_ceiling_remove_A":4,"ab_proportional":"20/3"}}, "manual")
    r,p,u=account([(4,(("A","a"),("A","b"),("B","b")))],owner)
    need((r["A"],p["A"],u)==(8,F(8,3),4), "alias")
    rejects = 0
    for case in [(0,(("A","a"),)),(4,()),(4,(("A","a"),("A","a"))),
                 (4,(("Z","a"),)),(True,(("A","a"),))]:
        try:
            account([case],owner)
        except ValueError:
            rejects += 1
    need(rejects==5, "rejects")
    grid=0
    for counts in product(range(4),repeat=3):
        n=sum(counts)
        if not n:
            continue
        refs=tuple((o,str(i)) for o,k in zip(owner,counts) for i in range(k))
        for size in (1,4,9):
            r,p,u=account([(size, refs)],owner)
            need(u==size and sum(p.values())==size and sum(r.values())==size*n,"totals")
            for o,k in zip(owner,counts):
                need(r[o]==k*size and p[o]*n==k*size,"per subject")
            need(release_upper([(size,refs)],{"A","B"})==(0 if counts[-1] else size),"ceiling")
            grid+=1
    return {"cases":out, "alias_pss_A":str(F(8,3)), "rejected":rejects,"grids":grid}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
