from graphlib import CycleError,TopologicalSorter

DAG = {
    "grid":(),
    "symbols":(),
    "fixture":(),
    "oracle":(),
    "label":("grid","symbols"),
    "math":("label","fixture"),
    "crosscheck":("math","oracle"),
    "packet":("crosscheck","label"),
    "alt":("fixture",),
}
SPANS = {"grid":4,"symbols":3,"fixture":2,"oracle":4,"label":2,"math":3,
         "crosscheck":2,"packet":1,"alt":1}


def inspect(graph):
    if any(p not in graph for ps in graph.values() for p in ps):
        raise ValueError("unstated prerequisite")
    if any(len(ps)!=len(set(ps)) for ps in graph.values()):
        raise ValueError("duplicate prerequisite")
    try:
        return list(TopologicalSorter(graph).static_order())
    except CycleError:
        raise ValueError("hard dependency cycle") from None


def ancestors(graph, target):
    inspect(graph)
    if target not in graph:
        raise ValueError("unknown target")
    active = {target}
    processed = set()
    while active:
        node = active.pop()
        processed.add(node)
        active.update(set(graph[node])-processed)
    return processed


def affected(graph, changed):
    order = inspect(graph)
    if not changed <= graph.keys():
        raise ValueError("unknown change")
    dirty = set(changed)
    for node in order:
        if dirty.intersection(graph[node]):
            dirty.add(node)
    return dirty


def closure_oracle(graph, changed):
    edges = [(p,n) for n,parents in graph.items() for p in parents]
    result = set(changed)
    for _ in range(len(graph)):
        result |= {dst for src,dst in edges if src in result}
    return result


def timings(graph, spans, target):
    end = {}
    used = ancestors(graph,target)
    for n in inspect(graph):
        if n in used:
            end[n] = spans[n]+max((end[p] for p in graph[n]),default=0)
    return end[target],sum(spans[n] for n in used)


def audit(graph,target,available):
    return sorted(ancestors(graph,target)-set(available))


def check(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")


def reject(label, fn, expected):
    try:
        fn()
    except ValueError as exc:
        check(label,str(exc),expected)
    else:
        raise AssertionError(f"{label}: invalid fixture accepted")


def run():
    check("target upstream closure",sorted(ancestors(DAG,"packet")),
          ["crosscheck","fixture","grid","label","math","oracle","packet","symbols"])
    check("side branch not required",audit(DAG,"packet",set(DAG)-{"alt"}),[])
    check("independent oracle required",audit(DAG,"packet",set(DAG)-{"oracle"}),["oracle"])
    check("target is also a required artifact",audit(DAG,"packet",set(DAG)-{"packet"}),["packet"])
    check("grid descendants",sorted(affected(DAG,{"grid"})),["crosscheck","grid","label","math","packet"])
    check("fixture affects both branches",sorted(affected(DAG,{"fixture"})),
          ["alt","crosscheck","fixture","math","packet"])
    both = {"grid","oracle"}
    check("forward impact verified by an independent closure",
          sorted(affected(DAG,both)),sorted(closure_oracle(DAG,both)))
    check("mapping order does not change impacted nodes",
          sorted(affected(dict(reversed(list(DAG.items()))),both)),
          sorted(affected(DAG,both)))
    check("unlimited parallel lower bound vs one desk",
          timings(DAG,SPANS,"packet"),(12,21))
    reject("missing hard prereq",lambda: inspect(dict(DAG,grid=("unwritten",))),"unstated prerequisite")
    reject("invalid hard cycle",lambda: inspect(dict(DAG,grid=("packet",))),"hard dependency cycle")
    reject("dup edge",lambda: inspect(dict(DAG,grid=("symbols","symbols"))),"duplicate prerequisite")

if __name__ == "__main__":
    run()
