def audit(plans, fragments):
    slots = {}
    for parent, cuts in plans:
        if not parent or parent in slots or len(cuts) < 2 or cuts[0] != 0 or any(a >= b for a,b in zip(cuts,cuts[1:])):
            return "plan"
        slots[parent] = list(zip(cuts,cuts[1:]))
    seen = set()
    for parent, index, begin, end in fragments:
        if parent not in slots:
            return "foreign"
        if type(index) != int or not 0 <= index < len(slots[parent]) or (begin,end) != slots[parent][index]:
            return "window"
        if (parent,index) in seen:
            return "duplicate"
        seen.add((parent,index))
    return "ok" if len(seen) == sum(map(len,slots.values())) else "missing"

def main():
    from itertools import permutations
    plans = [("A",[0,2,5]),("B",[0,3])]
    a,b,c = rows = [("A",0,0,2),("A",1,2,5),("B",0,0,3)]
    for actual, expected in [(rows,"ok"),([a,a,c],"duplicate"),([a,c],"missing"),([a,b,("X",0,0,3)],"foreign"),([a,("A",1,1,4),c],"window")]:
        if audit(plans, actual) != expected:
            raise RuntimeError(expected)
    if audit([("A",[0,2,2])],[]) != "plan":
        raise RuntimeError("plan")
    for p in permutations(rows):
        if audit(plans,p) != "ok":
            raise RuntimeError("permutation")
    print("ok=1 rejected=5 permutations=6")
if __name__ == "__main__":
    main()
