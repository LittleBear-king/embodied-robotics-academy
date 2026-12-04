"""Paper dependency checks; no clocks, power or device interfaces."""
NODES = "PCREH"
EDGES = (("P", "R"), ("R", "E"), ("C", "E"), ("E", "H"))


def acyclic(nodes, edges):
    links = {node: set() for node in nodes}
    for source, sink in edges:
        if source not in links or sink not in links:
            raise ValueError("edge outside classroom graph")
        links[sink].add(source)
    while links:
        free = {node for node, prerequisites in links.items() if not prerequisites}
        if not free:
            return False
        links = {node: deps - free for node, deps in links.items() if node not in free}
    return True


def assess(run, cards):
    stages = {node: set() for node in NODES}
    for scope, stage, tick in cards:
        if scope != run:
            continue
        if stage not in stages or type(tick) is not int or tick < 0:
            raise ValueError("invalid classroom observation")
        stages[stage].add(tick)

    def edge(source, sink):
        left, right = stages[source], stages[sink]
        if len(left) > 1 or len(right) > 1:
            return "conflict"
        if not left or not right:
            return "missing"
        return "before" if next(iter(left)) < next(iter(right)) else "not-before"

    rows = tuple((a, b, edge(a, b)) for a, b in EDGES)
    states = {row[-1] for row in rows}
    return ("contradicted" if "not-before" in states else
            "supported" if states == {"before"} else "unresolved"), rows
