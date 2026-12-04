"""Compare synthetic four-bit cards; no hardware or external inputs."""


def value(card, run, moment, mask):
    if card is None:
        return None
    scope, stage, reading, coverage = card
    if scope != run or stage != moment or coverage & mask != mask:
        return None
    return reading


def distinguish(first, second, mask):
    return bool((first ^ second) & mask)


def compare(mode, mask, default, run, post, prior=None):
    if not mask:
        return "not-comparable", None
    if mode == "Q":
        return "unresolved", None
    if mode not in ("D", "K"):
        raise ValueError("unknown classroom mode")
    current = value(post, run, "after", mask)
    if current is None:
        return "no-observation", None
    baseline = default if mode == "D" else value(prior, run, "before", mask)
    if baseline is None:
        return "no-baseline", None
    delta = (baseline ^ current) & mask
    return ("differs" if delta else "agrees"), delta
