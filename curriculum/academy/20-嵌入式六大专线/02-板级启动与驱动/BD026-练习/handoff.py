"""Fixed paper symbols and order. No actual hardware or external inputs."""


def review(order, held):
    if len(order) != 4 or set(order) != set("ABCD") or type(held) is not bool:
        raise ValueError("expected a permutation and paper hold property")
    old, new, target, prepared = True, False, False, False
    respect = True
    trace = ["1"]
    for action in order:
        if action == "A":
            old = False
        elif action == "B":
            prepared = True
        elif action == "C":
            respect = respect and not old
            target = True
        else:
            respect = respect and not old and target and prepared
            new = True
        enabled = new if target else old
        trace.append(("1" if prepared or not target else "0") if enabled else ("1" if held else "?"))
    status = "wrong-value" if "0" in trace else "unknown" if "?" in trace else "continuous"
    return respect, status, "".join(trace)
