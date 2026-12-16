"""DH090: fictional catalogue evidence, finite least closure, offline only."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import product


BASE=("id","manifest","schema","replay","review")
STAGES=("received","checked","reproduced","accepted")
UNIVERSE=BASE+STAGES
RULES=(
    (frozenset(("id","manifest")),"received"),
    (frozenset(("received","schema")),"checked"),
    (frozenset(("checked","replay")),"reproduced"),
    (frozenset(("reproduced","review")),"accepted"),
)
OBJECT="paper-catalogue-A"


@dataclass(frozen=True)
class Card:
    kind: str
    version: str
    obj: str=OBJECT
    reviewer: str="independent"


def check(ok, why):
    if not ok:
        raise ValueError(why)


def admit(cards):
    seeds=set()
    conflicts=[]
    optional="not-submitted"
    for card in cards:
        if card.kind=="cover":
            optional=("valid" if card.obj==OBJECT and card.version=="v2"
                      else "isolated")
            continue
        if card.kind not in BASE:
            conflicts.append((card.kind,"not a primitive fact"))
            continue
        if card.kind in seeds:
            conflicts.append((card.kind,"duplicate"))
            continue
        if card.obj!=OBJECT:
            conflicts.append((card.kind,"wrong object"))
        elif not (card.version=="v2" or
                  (card.version=="v1" and card.kind in ("id","manifest"))):
            conflicts.append((card.kind,"unsupported version"))
        elif card.kind=="review" and card.reviewer!="independent":
            conflicts.append((card.kind,"review role"))
        else:
            seeds.add(card.kind)
    return frozenset(seeds),tuple(sorted(conflicts)),optional


def iterate(seeds,rules):
    given=set(seeds)
    while True:
        expanded = given | {q for pre,q in rules if pre<=given}
        if expanded==given:
            return frozenset(given)
        given=expanded


@lru_cache(None)
def closed_candidates(universe,rules):
    result=[]
    for bits in product((False,True),repeat=len(universe)):
        world=frozenset(x for flag,x in zip(bits,universe) if flag)
        if all(not pre<=world or q in world for pre,q in rules):
            result.append(world)
    return tuple(result)


def quantifier(seeds,universe,rules):
    return frozenset.intersection(*(world for world in closed_candidates(universe,rules)
                                    if seeds<=world))


def core(cards):
    seeds,conflicts,optional=admit(cards)
    a=iterate(seeds,RULES)
    b=quantifier(seeds,UNIVERSE,RULES)
    check(a==b,"least closure and closed-world intersection differ")
    reached=tuple(x for x in STAGES if x in a)
    check(reached==STAGES[:len(reached)],"prefix phases")
    return ("rejected" if conflicts else "accepted" if "accepted" in a else "pending",
            reached,conflicts,optional)


def main():
    good=tuple(Card(k,"v2") for k in BASE)
    many=core(good)
    check(many==("accepted",STAGES,(),"not-submitted"),"full without cover")
    check(core(good+(Card("cover","v2"),))[:-1]==many[:-1],"optional present")
    bad_cover=core(good+(Card("cover","v1"),))
    check(bad_cover[:-1]==many[:-1] and bad_cover[-1]=="isolated","optional incompatible")
    without=tuple(c for c in good if c.kind!="replay")
    check(core(without)[:2]==("pending",("received","checked")),"review cannot replace replay")
    wrong=core((Card("id","v2","other-catalogue"),)+good[1:])
    check(wrong[0]=="rejected" and wrong[2]==(("id","wrong object"),),"wrong catalogue")
    check(core((Card("id","v1"),)+good[1:])[0]=="accepted","explicit version migration")
    ver=core(good[:3]+(Card("replay","v1"),)+good[4:])
    check(ver[0]=="rejected" and ver[2]==(("replay","unsupported version"),),"not transitive")
    check(core(good[:-1]+(Card("review","v2",reviewer="same-author"),))[2]
          ==(("review","review role"),),"independent review role")
    check(core((Card("accepted","v2"),))[0]=="rejected","derived status not allowed as input")
    check(core(())[:2]==("pending",()),"empty submitted evidence")
    cycle=((frozenset(("tag1",)),"tag2"),(frozenset(("tag2",)),"tag1"))
    uv=("tag1","tag2")
    for src in (frozenset(),frozenset(("tag1",))):
        achieved=iterate(src,cycle)
        check(achieved==quantifier(src,uv,cycle) and
              achieved==(frozenset(uv) if src else frozenset()),"grounded cycle")

    seen=0
    counts={"accepted":0,"pending":0,"rejected":0}
    for combo in product((None,"v0","v1","v2"),repeat=5):
        for cover in (None,"v1","v2","v3"):
            data=tuple(Card(k,v) for k,v in zip(BASE,combo) if v is not None)
            if cover is not None:
                data+=(Card("cover",cover),)
            outcome,_,_,_=core(data)
            counts[outcome]+=1
            seen+=1
    print(f"paper-only dossiers={seen} accepted={counts['accepted']} pending={counts['pending']} "
          f"rejected={counts['rejected']} named=11")
    print("core-missing-replay=checked optional-cover=not-a-gate least-empty-cycle=empty")


if __name__=="__main__":
    main()
