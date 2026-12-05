from itertools import product

PUBLIC=("topic","level")
HIDDEN=("memo","draft")
AUDIENCES=("class","review")
RULES={"class":frozenset(("topic",)), "review":frozenset(PUBLIC)}

def project(audience,category,state):
    if category!="lesson" or audience not in RULES:
        return ("not-available",())
    return ("lesson",tuple((name,state[name]) for name in PUBLIC if name in RULES[audience]))

def witness(audience,category,public):
    if category=="lesson":
        if audience=="class":
            return "lesson",(("topic",public[0]),)
        if audience=="review":
            return "lesson",(("topic",public[0]),("level",public[1]))
    return "not-available",()

def provenance(name,leaves,graph,active=()):
    if name in active:
        raise ValueError("cycle")
    if name in leaves:
        return frozenset((name,))
    if name not in graph:
        raise ValueError("unknown source")
    return frozenset().union(*(provenance(x,leaves,graph,active+(name,)) for x in graph[name]))

def eligible(dep, audience):
    return audience in RULES and dep<=RULES[audience]

def require(ok,reason):
    if not ok:raise SystemExit(reason)

def main():
    subjects=(*AUDIENCES,"unknown")
    kinds=("lesson","unclassified")
    visible=tuple(product(range(3),repeat=2))
    private=tuple(product(range(3),repeat=2))
    anchors=0
    noninterference=0
    for auditor,kind,p in product(subjects,kinds,visible):
        views=[project(auditor,kind,dict(zip(PUBLIC+HIDDEN,p+h))) for h in private]
        require(all(x==witness(auditor,kind,p) for x in views),"role-specific projection")
        anchors+=len(views)
        for x,y in product(views,repeat=2):
            require(x==y,"private changes cannot alter public view")
            noninterference+=1
    allnames=PUBLIC+HIDDEN
    more=0
    for bits in product((0,1),repeat=4):
        called=tuple(k for on,k in zip(bits,allnames) if on)
        middle=called[:2]
        graph={"outer":("middle",)+called[2:],"middle":middle}
        sources=provenance("outer",allnames,graph)
        for aud in subjects:
            by_types=all(k=="topic" or (k=="level" and aud=="review") for k in called) and aud in AUDIENCES
            require(eligible(sources,aud)==by_types,"provenance witness")
            more+=1
    for graph in ({"outer":("unclassified",)},{"outer":("middle",),"middle":("outer",)}):
        try: provenance("outer",allnames,graph)
        except ValueError: pass
        else: raise SystemExit("unknown or cycle")
    print("explicit release class=topic review=topic+level; unknown refused")
    print("direct witnesses",anchors,"paired noninterference",noninterference,"provenance",more)
    print("no model, external inputs, actual credentials, or unauthorized actions")
if __name__=="__main__":
    main()
