"""Paper-only descriptor table ledger. No host resources."""
import json
from itertools import permutations, product
from sys import argv

def replay(events):
    slots, used, handles, counts = {}, {}, set(), []
    prev = -1
    for tick, action, table, fd, gen, handle in events:
        if type(tick) is not int or tick <= prev:
            raise ValueError("order")
        prev=tick
        if not table or type(fd) is not int or fd < 0 or type(gen) is not int or gen < 1:
            raise ValueError("slot shape")
        key = table, fd
        if action in ("open","share"):
            if key in slots or gen != used.get(key,0)+1:
                raise ValueError("slot generation")
            live = any(h==handle for _,h in slots.values())
            if not handle or (action=="open" and handle in handles) or (action=="share" and not live):
                raise ValueError("description identity")
            used[key]=gen
            handles.add(handle)
            slots[key]=(gen,handle)
        elif action=="close":
            if slots.get(key)!=(gen,handle):
                raise ValueError("close mismatch")
            del slots[key]
        else:
            raise ValueError("action")
        counts.append([len(slots),len({h for _,h in slots.values()})])
    return counts, sorted((t,f,g,h) for (t,f),(g,h) in slots.items())

def report():
    def need(ok, label):
        if not ok:
            raise ValueError(label)
    rows=[(1,"open","vision",3,1,"X"),(2,"share","vision",4,1,"X"),
          (3,"share","control",3,1,"X"),(4,"close","vision",3,1,"X"),
          (5,"open","vision",3,2,"Y"),(6,"close","vision",4,1,"X"),
          (7,"close","control",3,1,"X")]
    counts, final=replay(rows)
    need(counts==[[1,1],[2,1],[3,1],[2,1],[3,2],[2,2],[1,1]],"known series")
    need(final==[("vision",3,2,"Y")],"final")
    bad=[rows[:2]+[(3,"close","vision",3,2,"X")],
         rows[:1]+[(2,"open","vision",3,2,"Z")],
         rows[:1]+[(2,"share","vision",4,1,"Z")],
         rows[:4]+[(5,"open","vision",3,1,"Y")],
         rows[:1]+[(1,"share","vision",4,1,"X")],
         rows[:6]+[(7,"close","vision",3,2,"X")],
         rows+[(8,"open","control",3,2,"X")]]
    rejects=0
    for item in bad:
        try:
            replay(item)
        except ValueError:
            rejects+=1
    need(rejects==len(bad),"rejects")
    grids=0
    for states in product((0,1,2),repeat=3):
        for order in permutations(range(3)):
            stream, seen = [], set()
            for slot in order:
                n=states[slot]
                if n:
                    stream.append((len(stream)+1,"share" if n in seen else "open","T",slot,1,str(n)))
                    seen.add(n)
            c,f = replay(stream)
            need(len(f)==sum(x!=0 for x in states),"slots")
            if c:
                need(c[-1][1]==int(1 in states)+int(2 in states),"objects")
            else:
                need(not any(states),"empty")
            grids+=1
    return {"series":counts,"final":final,"negative":rejects,"grids":grids,
            "X_slot_zero_first":7,"host_resource_release":"not_established"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
