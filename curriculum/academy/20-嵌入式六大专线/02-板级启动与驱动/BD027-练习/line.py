"""Fixed paper shared-line classifications; no I/O or electrical controls."""


def evaluate(first, second, bias, settled):
    if first not in ("Z", "L", "H") or second not in ("Z", "L", "H"):
        raise ValueError("invalid classroom symbol")
    if type(bias) is not bool or type(settled) is not bool:
        raise ValueError("paper evidence properties must be Boolean")
    intents = {first, second}
    shared = "H" not in intents
    conflict = {"H", "L"} <= intents
    if conflict:
        return shared, conflict, "conflict"
    if "L" in intents:
        return shared, conflict, "low"
    if "H" in intents or (bias and settled):
        return shared, conflict, "high"
    return shared, conflict, "unknown"
