"""Only abstract paper manifest tuples, no device or file processing."""


def canonical(fields):
    return tuple(sorted(fields.items()))


def compare(contract, generated, run, mode, cards):
    groups = {key: set() for key in contract}
    for round_id, context, key, ready, value in cards:
        if round_id == run and context == mode and key in groups and ready is True:
            groups[key].add(value)

    def observed(key):
        values = groups[key]
        if not values:
            return "missing"
        if len(values) > 1:
            return "conflict"
        return "matches" if contract[key] in values else "differs"

    def planned(key):
        if key not in generated:
            return "missing"
        return "matches" if generated[key] == contract[key] else "differs"

    rows = tuple((key, planned(key), observed(key)) for key, _ in canonical(contract))
    return rows, tuple(sorted(set(generated) - set(contract)))
