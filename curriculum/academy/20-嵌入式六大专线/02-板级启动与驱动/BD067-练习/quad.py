"""Paper four-state model: inputs are already scoped and ordered."""
ORDER = ((0, 0), (1, 0), (1, 1), (0, 1))


def rank(state):
    if (not isinstance(state, tuple) or len(state) != 2
            or any(type(x) is not int or x not in (0, 1) for x in state)):
        raise ValueError("invalid state")
    return ORDER.index(state)


def delta(before, after):
    return (0, 1, None, -1)[(rank(after)-rank(before)) % 4]


def audit(states, complete):
    states = tuple(states)
    if not states or (complete is not None and type(complete) is not bool):
        raise ValueError("invalid segment contract")
    rank(states[0])
    steps = tuple(delta(a, b) for a, b in zip(states, states[1:]))
    invalid = steps.count(None)
    subtotal = sum(d for d in steps if d is not None)
    accepted = subtotal if steps and invalid == 0 and complete is True else None
    return subtotal, invalid, len(steps), accepted
