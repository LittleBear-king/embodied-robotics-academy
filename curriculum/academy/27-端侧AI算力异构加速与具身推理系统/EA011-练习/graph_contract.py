"""Paper dependency node names only; no training, inference or model."""
from graphlib import CycleError, TopologicalSorter

BASE = {
    "feature": (),
    "weight-read": (),
    "label": (),
    "prediction": ("feature", "weight-read"),
    "score-vs-label": ("prediction", "label"),
    "gradient-note": ("score-vs-label", "weight-read"),
    "updated-state": ("gradient-note", "weight-read"),
}
KNOWN_INPUTS = {"feature", "weight-read", "label", "config"}
FORBIDDEN = {"label", "score-vs-label", "gradient-note", "updated-state"}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def closure(graph, output):
    need(output in graph, "missing output")
    for key, deps in graph.items():
        need(set(deps) <= graph.keys(), "missing dependency")
        need(bool(deps) or key in KNOWN_INPUTS, "undeclared source")
    try:
        tuple(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError("cyclic dependency") from exc
    selected = set()
    todo = [output]
    while todo:
        node = todo.pop()
        if node not in selected:
            selected.add(node)
            todo.extend(graph[node])
    return selected


def prediction_contract(graph):
    dependencies = closure(graph, "prediction")
    roots = {node for node in dependencies if not graph[node]}
    return not (dependencies & FORBIDDEN) and roots == {"feature", "weight-read"}


def main():
    expect_training = set(BASE)
    expect_prediction = {"feature", "weight-read", "prediction"}
    need(closure(BASE, "updated-state") == expect_training, "training-like root")
    need(closure(BASE, "prediction") == expect_prediction, "prediction-like root")
    need(prediction_contract(BASE), "prediction contract")
    need(prediction_contract(dict(reversed(list(BASE.items())))), "ordering")
    forbidden_path = dict(BASE, prediction=("feature", "weight-read", "label"))
    need(not prediction_contract(forbidden_path), "label leaked into prediction")
    hidden_input = dict(BASE, config=(), prediction=("feature", "weight-read", "config"))
    need(not prediction_contract(hidden_input), "extra root")
    pruned = {k: v for k, v in BASE.items() if k in expect_prediction}
    need(prediction_contract(pruned), "closure projection")
    try:
        closure(dict(BASE, prediction=("score-vs-label",)), "prediction")
    except ValueError as err:
        need(str(err) == "cyclic dependency", "wrong cycle message")
    else:
        raise RuntimeError("cycle was accepted")
    print("paper update-state closure: 7 nodes; prediction closure: 3 nodes")
    print("prediction contract remains after pruning other nodes and reordering")
    print("visible label dependency, additional source, and cycle exposed")
    print("symbolic graph only; no numerical model, training, inference or network")


if __name__ == "__main__":
    main()
