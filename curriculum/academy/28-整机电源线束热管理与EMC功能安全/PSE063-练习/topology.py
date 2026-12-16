"""Pure paper scope graph. Edges are documentation hypotheses, not physical links."""
import numpy as np

nodes = ("source_note", "harness_note", "side_a", "side_b", "seam_role",
         "port_role", "cover_role", "board_observer")
BASE = {("source_note", "harness_note"), ("source_note", "board_observer")}
A = BASE | {("harness_note", "side_a"), ("side_a", "seam_role"),
            ("side_a", "cover_role"), ("cover_role", "port_role")}
B = BASE | {("harness_note", "side_b"), ("side_b", "port_role"),
            ("side_b", "cover_role")}
DANGLING = B | {("side_a", "seam_role")}
fixtures = (
    ("board-scope", BASE, {"board_observer", "harness_note"}),
    ("assembly-A", A, {"board_observer", "harness_note", "side_a", "seam_role",
                       "port_role", "cover_role"}),
    ("assembly-B", B, {"board_observer", "harness_note", "side_b", "port_role",
                       "cover_role"}),
    ("assembly-B-dangling-negative", DANGLING,
     {"board_observer", "harness_note", "side_b", "port_role", "cover_role"}),
)


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def paths(edges, node, seen):
    if node in seen:
        return []
    current = [node]
    return [[node]] + [[node, *tail] for u, v in sorted(edges) if u == node
                       for tail in paths(edges, v, seen | set(current))]


terminal_roles = {"board_observer", "seam_role", "port_role"}
reached = {}
for name, edges, expected in fixtures:
    mat = np.zeros((len(nodes), len(nodes)), dtype=bool)
    for u, v in edges:
        mat[nodes.index(u), nodes.index(v)] = True
    closure = mat.copy()
    for k in range(len(nodes)):
        closure |= closure[:, k, None] & closure[k, None, :]
    start_paths = paths(edges, "source_note", set())
    walk_result = {p[-1] for p in start_paths if len(p) > 1}
    matrix_result = {nodes[i] for i in np.flatnonzero(closure[0])}
    check(matrix_result == walk_result == expected, name)
    reached[name] = {"→".join(p) for p in start_paths if p[-1] in terminal_roles}
    print(name, "routes:", " | ".join(sorted(reached[name])))
a, b = reached["assembly-A"], reached["assembly-B"]
check(len(a-b) == 2 and len(b-a) == 1 and len(a & b) == 1, "path diff counts")
check(reached["assembly-B-dangling-negative"] == b, "isolated edge is not a path")
print("A to B: lost-or-changed=2 gained-or-changed=1 unchanged=1; no magnitude claim")
