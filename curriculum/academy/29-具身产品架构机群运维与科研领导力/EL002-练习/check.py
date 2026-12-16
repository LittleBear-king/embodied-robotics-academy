from copy import deepcopy

NODES = {
    "ROOT": ("L", "R", "JOIN"),
    "L": ("KEY", "SLOT"),
    "R": ("TAG",),
    "KEY": (),
    "SLOT": (),
    "TAG": (),
    "JOIN": (),
}
VER = 2
SCENE = "paper-tray"
EVIDENCE = [
    ("KEY", "w1", VER, SCENE, "pass"),
    ("SLOT", "w2", VER, SCENE, "pass"),
    ("TAG", "w3", VER, SCENE, "pass"),
    ("JOIN", "w4", VER, SCENE, "pass"),
]


def closure(nodes, root):
    if root not in nodes:
        raise ValueError("no root")
    active, done = set(), set()

    def visit(node):
        if node in active:
            raise ValueError("cycle")
        if node not in nodes:
            raise ValueError("unknown child")
        if node in done:
            return
        active.add(node)
        for child in nodes[node]:
            visit(child)
        active.remove(node)
        done.add(node)

    visit(root)
    if done != set(nodes):
        raise ValueError("unreachable requirement")
    return {node for node in done if not nodes[node]}


def witnesses(nodes, evidence):
    leaves = closure(nodes, "ROOT")
    scoped = {}
    for node, key, version, scene, outcome in evidence:
        if node not in leaves or not key or outcome not in ("pass", "fail"):
            raise ValueError("invalid leaf evidence")
        if version != VER or scene != SCENE:
            continue
        scoped.setdefault(node, set()).add((key, outcome))
    missing = leaves.difference(scoped)
    failed = {node for node, records in scoped.items() if any(x[1] == "fail" for x in records)}
    return tuple(sorted(missing)), tuple(sorted(failed))


def finish(durations, after):
    if set(durations) != set(after) or any(t < 0 for t in durations.values()):
        raise ValueError("bad task definition")
    t = {}
    while len(t) != len(after):
        before = len(t)
        for node, parents in after.items():
            if node not in t and all(p in t for p in parents):
                t[node] = durations[node] + max((t[p] for p in parents), default=0)
        if len(t) == before:
            raise ValueError("no topological progress")
    return t["OUT"]


def transfer(producer, consumer):
    return set(producer) == set(consumer) and all(producer[k] == consumer[k] for k in producer)


def check(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}: {got!r} vs {expected!r}")
    print(f"{label}: {got}")


def reject(label, fn, expected):
    try:
        fn()
    except ValueError as exc:
        check(label, str(exc), expected)
    else:
        raise AssertionError(f"{label}: malformed fixture accepted")


def run():
    check("leaves", sorted(closure(NODES,"ROOT")), ["JOIN","KEY","SLOT","TAG"])
    check("all current witnesses present", witnesses(NODES,EVIDENCE), ((),()))
    old = [(n,k,1 if n=="JOIN" else v,s,o) for n,k,v,s,o in EVIDENCE]
    check("wrong revision does not close join", witnesses(NODES,old),(("JOIN",),()))
    other = [(n,k,v,"another" if n=="TAG" else s,o) for n,k,v,s,o in EVIDENCE]
    check("out-of-scope evidence does not close leaf", witnesses(NODES,other),(("TAG",),()))
    check("negative witness retained", witnesses(NODES,EVIDENCE+[("JOIN","w5",2,SCENE,"fail")]),
          ((),("JOIN",)))
    check("replay stable", witnesses(NODES,EVIDENCE[::-1]+EVIDENCE),((),()))
    reject("unknown child", lambda: closure(dict(NODES, R=("UNKNOWN",)),"ROOT"),"unknown child")
    reject("cycle", lambda: closure(dict(NODES, TAG=("ROOT",)),"ROOT"),"cycle")
    reject("unused orphan", lambda: closure(dict(NODES, OLD=()),"ROOT"),"unreachable requirement")
    durations = {"IN":1,"LEFT":4,"RIGHT":3,"OUT":2}
    parallel = {"IN":(),"LEFT":("IN",),"RIGHT":("IN",),"OUT":("LEFT","RIGHT")}
    sequential = dict(parallel,RIGHT=("LEFT",))
    check("parallel finish",finish(durations,parallel),7)
    check("shared-worker sequential finish",finish(durations,sequential),10)
    producer = {"slot":"one-based","label":"literal-text"}
    check("matched boundary",transfer(producer,dict(producer)),True)
    check("off-by-one vocabulary mismatch",transfer(producer,{"slot":"zero-based","label":"literal-text"}),False)

if __name__ == "__main__":
    run()
