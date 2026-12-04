from dataclasses import dataclass, replace
from itertools import permutations, product

ROUTE = ("A","B","C")
INITIAL = (None,None,"c-note","spare","a-one","a-two",None,None)
LOCAL = {"B-observe":("b-one","b-two"),"C-observe":("c-one",)}
ERA = "paper-map-v1"


@dataclass(frozen=True)
class Window:
    name: str
    node: str
    lo: int
    hi: int
    direction: str


MAP = (Window("A-note","A",4,6,"take"),
       Window("B-observe","B",0,2,"insert"),
       Window("C-note","C",2,3,"take"),
       Window("C-observe","C",6,7,"insert"))


def check_map(width, route, mapping):
    if width <= 0 or not route or len(set(route)) != len(route):
        raise ValueError("invalid topology or width")
    names, covered = set(), set()
    for entry in mapping:
        if (entry.name in names or entry.node not in route or not
                0 <= entry.lo < entry.hi <= width or entry.direction not in ("take","insert")):
            raise ValueError("invalid map entry")
        slots = set(range(entry.lo,entry.hi))
        if slots & covered:
            raise ValueError("overlapping teaching slots")
        names.add(entry.name)
        covered |= slots
    return set(range(width))-covered


def schedule(route,mapping,width,step=2):
    check_map(width,route,mapping)
    if step <= 0:
        raise ValueError("invalid synthetic hop interval")
    head = {node: (i+1)*step for i,node in enumerate(route)}
    windows = {e.name:(head[e.node]+e.lo,head[e.node]+e.hi) for e in mapping}
    home = 2*len(route)*step
    return head,windows,(home,home+width)


def replay(route,mapping,initial,local,visited,returned,map_era=ERA):
    holes = check_map(len(initial),route,mapping)
    if map_era != ERA:
        return "MAP_ERA_MISMATCH",None,{},{}
    if visited != route[:len(visited)] or len(visited) > len(route):
        return "PATH_MISMATCH",None,{},{}
    if returned is True and visited != route:
        return "INCONSISTENT_RETURN",None,{},{}
    slots = list(initial)
    taken, seen = {}, {}
    for node in visited:
        for m in sorted((p for p in mapping if p.node == node),key=lambda p:p.lo):
            content = (tuple(slots[m.lo:m.hi]) if m.direction == "take" else local.get(m.name))
            if content is None or len(content) != m.hi-m.lo or any(v is None for v in content):
                seen[m.name] = "MISSING_FIELD"
                continue
            if m.direction == "take":
                taken[m.name] = content
            else:
                slots[m.lo:m.hi] = content
            seen[m.name] = "OBSERVED"
    assert all(slots[i] == initial[i] for i in holes)
    if returned is not True:
        return ("NO_COMPLETE_RETURN" if returned is False else "RETURN_UNCONFIRMED",
                None,taken,seen)
    status = "TRANSPORT_ONLY" if len(seen) == len(mapping) and all(v == "OBSERVED" for v in seen.values()) else "FIELD_INCOMPLETE"
    return status,tuple(slots),taken,seen


def main():
    fixed = 0
    def eq(got,want):
        nonlocal fixed
        assert got == want,(got,want)
        fixed += 1

    def invalid(fn,message):
        nonlocal fixed
        try:
            fn()
        except ValueError as err:
            assert str(err) == message,str(err)
            fixed += 1
        else:
            raise AssertionError("expected rejection")

    ideal = replay(ROUTE,MAP,INITIAL,LOCAL,ROUTE,True)
    eq(check_map(8,ROUTE,MAP),{3,7})
    eq(ideal[0],"TRANSPORT_ONLY")
    eq(ideal[1],("b-one","b-two","c-note","spare","a-one","a-two","c-one",None))
    eq(ideal[2],{"A-note":("a-one","a-two"),"C-note":("c-note",)})
    eq(ideal[3],{p.name:"OBSERVED" for p in MAP})
    eq(schedule(ROUTE,MAP,8),({"A":2,"B":4,"C":6},
                              {"A-note":(6,8),"B-observe":(4,6),
                               "C-note":(8,9),"C-observe":(12,13)},(12,20)))
    eq(schedule(ROUTE,MAP,9)[2],(12,21))
    eq(schedule((*ROUTE,"D"),MAP,8)[2],(16,24))
    eq(replay(ROUTE,MAP,INITIAL,LOCAL,("A","B"),False),
       ("NO_COMPLETE_RETURN",None,{"A-note":("a-one","a-two")},
        {"A-note":"OBSERVED","B-observe":"OBSERVED"}))
    eq(replay(ROUTE,MAP,INITIAL,LOCAL,ROUTE,None)[:2],("RETURN_UNCONFIRMED",None))
    eq(replay(ROUTE,MAP,INITIAL,LOCAL,("A","B"),True)[0],"INCONSISTENT_RETURN")
    eq(replay(ROUTE,MAP,INITIAL,LOCAL,("A","C"),False)[0],"PATH_MISMATCH")
    eq(replay(ROUTE,MAP,INITIAL,LOCAL,ROUTE,True,"wrong")[0],"MAP_ERA_MISMATCH")
    absent = replay(ROUTE,MAP,INITIAL,{"C-observe":("c-one",)},ROUTE,True)
    eq(absent[0],"FIELD_INCOMPLETE")
    eq(absent[1][:2],(None,None))
    eq(absent[3]["B-observe"],"MISSING_FIELD")
    eq(replay(ROUTE,MAP,INITIAL,{**LOCAL,"B-observe":("short",)},ROUTE,True)[0],"FIELD_INCOMPLETE")
    eq(replay(ROUTE,MAP,INITIAL[:4]+(None,)+INITIAL[5:],LOCAL,ROUTE,True)[3]["A-note"],"MISSING_FIELD")
    invalid(lambda: check_map(8,ROUTE,(*MAP,Window("overlap","A",1,3,"take"))),
            "overlapping teaching slots")
    invalid(lambda: check_map(8,ROUTE,(*MAP,Window("past-end","A",7,9,"take"))),
            "invalid map entry")
    invalid(lambda: check_map(8,ROUTE,(*MAP,Window("foreign","D",7,8,"take"))),
            "invalid map entry")
    invalid(lambda: check_map(8,("A","A"),()),"invalid topology or width")

    contrasts = 0
    for mapping, available_b, available_c, prefix, returned in product(
            permutations(MAP),(False,True),(False,True),range(4),(False,None,True)):
        values = {k:v for k,v in LOCAL.items() if
                  (k == "B-observe" and available_b) or (k == "C-observe" and available_c)}
        status,returned_view,taken,seen = replay(ROUTE,mapping,INITIAL,values,ROUTE[:prefix],returned)
        if returned is True and prefix < 3:
            assert status == "INCONSISTENT_RETURN" and not seen and returned_view is None
        else:
            assert set(seen) == {w.name for w in MAP if ROUTE.index(w.node) < prefix}
            assert set(taken) == {w.name for w in MAP if w.node in ROUTE[:prefix] and w.direction == "take"}
            if returned is True:
                assert returned_view == ((("b-one","b-two") if available_b else (None,None)) +
                    INITIAL[2:6] + ("c-one" if available_c else None,None))
                assert (status == "TRANSPORT_ONLY") == (available_b and available_c)
            else:
                assert returned_view is None
        contrasts += 1
    print("SYNTHETIC ONLY; no frames, interfaces, or devices")
    print("logical traversal: M -> A -> B -> C -> B -> A -> M; return: [12,20)")
    print(f"PASS: {fixed} fixed checks and {contrasts} view/return contrasts")


if __name__ == "__main__":
    main()
