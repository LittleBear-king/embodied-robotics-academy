"""Synthetic board description comparison. No I/O or bus discovery."""


def review(expected, run, adapters, cards):
    ready = {path for scope, path in adapters if scope == run}
    presence, models = set(), {key: set() for key in expected}
    for scope, path, slot, role, value in cards:
        key = path, slot
        if scope != run or key not in expected:
            continue
        if role == "presence":
            presence.add(key)
        elif role == "identity":
            models[key].add(value)
        else:
            raise ValueError("invalid paper evidence role")

    def result(key):
        if key[0] not in ready:
            return "path-unverified"
        choices = models[key]
        if len(choices) > 1:
            return "identity-conflict"
        if choices:
            return "matches" if expected[key] in choices else "differs"
        return "presence-only" if key in presence else "no-evidence"

    return tuple((key, result(key)) for key in sorted(expected))
