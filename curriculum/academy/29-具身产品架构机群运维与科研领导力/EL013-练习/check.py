from itertools import combinations

FIELDS = ("card","run","station","kind","mark","covered","note")
WORLDS = {
    "not-arrived":      ("P",2,False,False,False,False,"fixed"),
    "arrived-not-marked":("P",2,True,False,False,False,"fixed"),
    "marked-uncopied":  ("P",2,True,True,False,False,"fixed"),
    "copied-not-shown": ("P",2,True,True,True,False,"fixed"),
    "shown":             ("P",2,True,True,True,True,"fixed"),
}
SIGNALS = ("arrival","marking","indexing","display")
TEST_ROWS = [
    ("P",2,"tray","mark","blue",True,"decorative"),
    ("P",1,"tray","mark","yellow",True,"old"),
    ("Q",2,"tray","mark","yellow",True,"other"),
    ("P",2,"poster","mark","yellow",True,"other position"),
]


def groups(rows, cols):
    classes = {}
    for k,r in rows.items():
        key = tuple(r[i] for i in cols)
        classes.setdefault(key,[]).append(k)
    return sorted(tuple(sorted(names)) for names in classes.values())


def minimal_signals(rows):
    candidates = tuple(range(2,6))
    for count in range(len(candidates)+1):
        found = [c for c in combinations(candidates,count)
                 if len(groups(rows,c))==len(rows)]
        if found:
            return [tuple(SIGNALS[i-2] for i in group) for group in found]
    return []


def trace(rows, card, run, station, kind):
    selection = [r for r in rows if r[:4] == (card,run,station,kind)]
    marks = {r[4] for r in selection if r[4] is not None}
    if len(marks)>1:
        return "conflict"
    if marks:
        return next(iter(marks))
    return "verified-no-mark" if any(r[5] for r in selection) else "unknown"


def check(label, got, want):
    if got != want:
        raise AssertionError(f"{label}: {got!r} != {want!r}")
    print(f"{label}: {got}")


def run():
    check("single final field collapses four worlds",groups(WORLDS,(5,)),
          [("arrived-not-marked","copied-not-shown","marked-uncopied","not-arrived"),("shown",)])
    check("minimum signals for this deliberately chosen catalog",minimal_signals(WORLDS),
          [("arrival","marking","indexing","display")])
    check("arrival deletion hides one mechanism",("arrived-not-marked","not-arrived") in groups(WORLDS,(3,4,5)),True)
    check("marking deletion hides one mechanism",("arrived-not-marked","marked-uncopied") in groups(WORLDS,(2,4,5)),True)
    check("copy deletion hides one mechanism",("copied-not-shown","marked-uncopied") in groups(WORLDS,(2,3,5)),True)
    check("display deletion hides end completion",("copied-not-shown","shown") in groups(WORLDS,(2,3,4)),True)
    check("decorative note does not increase discrimination",groups(WORLDS,(5,6)),groups(WORLDS,(5,)))
    check("identity run and source bind the fact",trace(TEST_ROWS,"P",2,"tray","mark"),"blue")
    check("permutation and duplicates preserve presence",
          trace(TEST_ROWS[::-1]+TEST_ROWS,"P",2,"tray","mark"),"blue")
    check("no observation is not known absence",trace([],"P",2,"tray","mark"),"unknown")
    checked = [("P",2,"tray","mark",None,True,"full specified paper check")]
    check("explicit coverage can establish scoped absence",trace(checked,"P",2,"tray","mark"),"verified-no-mark")
    check("unverified check cannot establish absence",
          trace([("P",2,"tray","mark",None,False,"unverified")],"P",2,"tray","mark"),"unknown")
    check("contradictory witnessed mark not silently resolved",
          trace(TEST_ROWS+[("P",2,"tray","mark","yellow",True,"conflict")],"P",2,"tray","mark"),"conflict")

if __name__ == "__main__":
    run()
